"""Fetch emails from a Microsoft 365 mailbox through the Microsoft Graph API.

Uses app-only (client credentials) auth with the Mail.Read *application* permission.
The mailbox is only read - nothing is marked as read, moved or deleted. Progress is tracked
with a "received since" cursor, and duplicates are skipped by message id, so it is safe to
re-run at any time.
"""
import base64
import hashlib
import json
import logging
import os
import threading
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
from zoneinfo import ZoneInfo

import httpx
import msal
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app import models
from app.config import ignored_senders, it_staff
from app.services.email_parser import compute_hash
from app.services.ingest import ingest_email

log = logging.getLogger("mail_sync")

GRAPH = "https://graph.microsoft.com/v1.0"
_lock = threading.Lock()
_msal_app = None


def _thumbprint_from_pem(cert_pem: str) -> str:
    lines = [line.strip() for line in cert_pem.splitlines() if not line.strip().startswith("-----")]
    der = base64.b64decode("".join(lines))
    return hashlib.sha1(der).hexdigest().upper()


def settings() -> dict:
    key_path = os.getenv("MS_KEY_PATH", "").strip()
    cert_path = os.getenv("MS_CERT_PATH", "").strip()

    # Automatic fallback if default mount paths exist
    if not key_path and os.path.exists("/app/certs/graph.key"):
        key_path = "/app/certs/graph.key"
    if not cert_path and os.path.exists("/app/certs/graph.crt"):
        cert_path = "/app/certs/graph.crt"

    return {
        "tenant_id": os.getenv("MS_TENANT_ID", "").strip(),
        "client_id": os.getenv("MS_CLIENT_ID", "").strip(),
        "client_secret": os.getenv("MS_CLIENT_SECRET", "").strip(),
        "key_path": key_path,
        "cert_path": cert_path,
        "cert_thumbprint": os.getenv("MS_CERT_THUMBPRINT", "").strip(),
        "mailbox": os.getenv("MAILBOX_USER", "").strip(),
        "folder": os.getenv("MAILBOX_FOLDER", "inbox").strip() or "inbox",
        "interval_minutes": int(os.getenv("MAIL_POLL_MINUTES", "5") or 0),
        "initial_days": int(os.getenv("MAIL_INITIAL_DAYS", "365") or 365),
        "timezone": os.getenv("MAIL_TIMEZONE", "Europe/Bucharest"),
    }


def is_configured() -> bool:
    s = settings()
    has_secret = bool(s.get("client_secret"))
    has_cert = bool(s.get("key_path")) and os.path.exists(s["key_path"])
    return bool(s.get("tenant_id") and s.get("client_id") and s.get("mailbox") and (has_secret or has_cert))


def _get_state(db: Session, key: str) -> str | None:
    row = db.get(models.SyncState, key)
    return row.value if row else None


def _set_state(db: Session, key: str, value: str):
    row = db.get(models.SyncState, key)
    if row:
        row.value = value
    else:
        db.add(models.SyncState(key=key, value=value))
    db.commit()


def last_status(db: Session) -> dict | None:
    raw = _get_state(db, "mail_status")
    return json.loads(raw) if raw else None


def _token(s: dict) -> str:
    global _msal_app
    if _msal_app is None:
        client_cred = None
        if s.get("key_path") and os.path.exists(s["key_path"]):
            with open(s["key_path"], "r", encoding="utf-8") as f:
                private_key = f.read()

            cred_dict = {"private_key": private_key}
            thumbprint = s.get("cert_thumbprint")

            if s.get("cert_path") and os.path.exists(s["cert_path"]):
                with open(s["cert_path"], "r", encoding="utf-8") as f:
                    public_cert = f.read()
                cred_dict["public_certificate"] = public_cert
                if not thumbprint:
                    try:
                        thumbprint = _thumbprint_from_pem(public_cert)
                    except Exception as ex:
                        log.warning("Could not extract thumbprint from cert: %s", ex)

            if thumbprint:
                cred_dict["thumbprint"] = thumbprint

            client_cred = cred_dict
            log.info("MSAL configured using certificate auth (thumbprint: %s)", thumbprint or "auto")
        elif s.get("client_secret"):
            client_cred = s["client_secret"]
            log.info("MSAL configured using client_secret auth")
        else:
            raise RuntimeError("Niciun secret sau certificat configurat pentru Microsoft Graph.")

        _msal_app = msal.ConfidentialClientApplication(
            s["client_id"],
            authority=f"https://login.microsoftonline.com/{s['tenant_id']}",
            client_credential=client_cred,
        )
    result = _msal_app.acquire_token_for_client(scopes=["https://graph.microsoft.com/.default"])
    if "access_token" not in result:
        raise RuntimeError(f"Autentificare Microsoft eșuată: {result.get('error_description') or result.get('error')}")
    return result["access_token"]


def _parse_graph_dt(value: str, tz: ZoneInfo) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt.astimezone(tz).replace(tzinfo=None)


def _detect_it_technician(addr_dict: dict, full_sender: str = "") -> str | None:
    """Return the technician's display name if the mail comes from someone listed in IT_STAFF."""
    staff = it_staff()
    addr = (addr_dict.get("address") or "").lower().strip()
    for it_email, name in staff.items():
        if it_email in addr:
            return name

    combined = f"{addr_dict.get('name') or ''} {full_sender}".lower()
    for it_email, name in staff.items():
        tokens = name.lower().split()
        if it_email in combined or (tokens and all(t in combined for t in tokens)):
            return name
    return None


def _is_ignored_sender(addr_dict: dict, full_sender: str = "") -> bool:
    addr = (addr_dict.get("address") or "").lower().strip()
    full = full_sender.lower()
    return any(ign in addr or ign in full for ign in ignored_senders())


def _cleanup_database_records(db: Session):
    """Purge ignored senders and convert any erroneously stored IT replies into ticket assignees."""
    try:
        # 1. Delete emails from ignored senders
        for ign in ignored_senders():
            db.query(models.RawEmail).filter(models.RawEmail.sender.ilike(f"%{ign}%")).delete(synchronize_session=False)

        # 2. IT staff replies previously stored as tickets: move them to the assignee of their conversation
        staff = it_staff()
        patterns = [*staff.keys(), *staff.values()]
        it_rows = db.query(models.RawEmail).filter(
            or_(*[models.RawEmail.sender.ilike(f"%{p}%") for p in patterns])
        ).all() if patterns else []

        for it_row in it_rows:
            tech = _detect_it_technician({}, it_row.sender or "")
            if not tech:
                continue
            if it_row.conversation_id:
                user_emails = db.query(models.RawEmail).filter(
                    models.RawEmail.conversation_id == it_row.conversation_id,
                    models.RawEmail.id != it_row.id,
                ).all()
                for ue in user_emails:
                    if not ue.assignee:
                        ue.assignee = tech
            db.delete(it_row)

        db.commit()
    except Exception as e:
        db.rollback()
        log.warning("Database cleanup failed: %s", e)


def _fetch_and_store(db: Session, s: dict) -> dict:
    tz = ZoneInfo(s["timezone"])
    if _get_state(db, "cursor_365_force_v4") != "true":
        _set_state(db, "mail_cursor", "")
        _set_state(db, "cursor_365_force_v4", "true")
    cursor = _get_state(db, "mail_cursor")
    initial_days = s.get("initial_days", 365)
    since = (
        datetime.fromisoformat(cursor)
        if cursor
        else datetime.now(timezone.utc) - timedelta(days=initial_days)
    )
    since_iso = since.strftime("%Y-%m-%dT%H:%M:%SZ")
    log.warning("[Sync Inbox] Pornire scanare inbox de la %s (istoric %d zile)...", since_iso, initial_days)

    headers = {
        "Authorization": f"Bearer {_token(s)}",
        "Prefer": 'outlook.body-content-type="text"',
    }
    url = f"{GRAPH}/users/{quote(s['mailbox'])}/mailFolders/{quote(s['folder'])}/messages"
    params = {
        "$filter": f"receivedDateTime ge {since_iso}",
        "$orderby": "receivedDateTime asc",
        "$top": "50",
        "$select": "id,subject,from,sender,receivedDateTime,body,internetMessageId,conversationId",
    }

    companies = db.query(models.Company).all()
    locations = db.query(models.Location).all()
    categories = db.query(models.Category).order_by(models.Category.id).all()

    batch = None
    new = duplicate = uncategorized = 0
    errors: list[str] = []
    newest = since_iso
    page = 0

    with httpx.Client(timeout=60) as client:
        while url:
            page += 1
            r = client.get(url, headers=headers, params=params)
            params = None  # nextLink already contains the query
            if r.status_code >= 400:
                try:
                    msg = r.json().get("error", {}).get("message", r.text)
                except Exception:
                    msg = r.text
                raise RuntimeError(f"Graph API {r.status_code}: {msg}")
            data = r.json()
            messages = data.get("value", [])
            log.warning("[Sync Inbox] Pagina %d primita (%d mesaje de procesat)...", page, len(messages))

            for m in messages:
                newest = max(newest, m["receivedDateTime"])
                msg_key = m.get("internetMessageId") or m["id"]
                cid = m.get("conversationId")

                addr = (m.get("from") or {}).get("emailAddress") or {}
                sender_addr = (m.get("sender") or {}).get("emailAddress") or {}
                sender = f"{addr.get('name', '')} <{addr.get('address', '')}>".strip() if addr else ""

                # 1. Ignore automated senders (IGNORED_SENDERS)
                if _is_ignored_sender(addr, sender) or _is_ignored_sender(sender_addr, sender):
                    log.info("Ignoring automated mail from %s", sender)
                    continue

                # 2. Check if this is an IT technician responding (IT_STAFF)
                it_tech = _detect_it_technician(addr, sender) or _detect_it_technician(sender_addr, sender)
                if it_tech:
                    log.info("IT reply detected from %s for conversation %s", it_tech, cid)
                    if cid:
                        matched = db.query(models.RawEmail).filter(
                            models.RawEmail.conversation_id == cid
                        ).all()
                        for me in matched:
                            if not me.assignee:
                                me.assignee = it_tech
                        if matched:
                            db.commit()
                    # Do not ingest IT reply as a ticket
                    continue

                chash = compute_hash("graph", msg_key, "", "")

                # Already imported?
                existing_row = db.query(models.RawEmail).filter(models.RawEmail.content_hash == chash).first()
                if existing_row:
                    duplicate += 1
                    if cid and not existing_row.conversation_id:
                        existing_row.conversation_id = cid
                        db.commit()
                    continue

                try:
                    if batch is None:
                        batch = models.UploadBatch(total_files=0)
                        db.add(batch)
                        db.commit()
                        db.refresh(batch)

                    status = ingest_email(
                        db,
                        batch_id=batch.id,
                        filename=f"mailbox:{msg_key}",
                        subject=m.get("subject") or "",
                        sender=sender,
                        body=(m.get("body") or {}).get("content") or "",
                        received=_parse_graph_dt(m["receivedDateTime"], tz),
                        chash=chash,
                        categories=categories,
                        companies=companies,
                        locations=locations,
                        store_duplicates=False,
                        conversation_id=cid,
                    )
                except Exception as e:
                    db.rollback()
                    log.exception("Failed to import message %s", msg_key)
                    errors.append(f"{m.get('subject') or msg_key}: {e}")
                    continue

                batch.total_files += 1
                if status == "ignored":
                    continue
                elif status == "duplicate":
                    duplicate += 1
                else:
                    new += 1
                    if status == "uncategorized":
                        uncategorized += 1

            url = data.get("@odata.nextLink")

    if batch is not None:
        batch.new_count = new
        batch.duplicate_count = duplicate
        batch.unclassified_count = uncategorized
        batch.errors_json = json.dumps(errors)
        db.commit()

    _set_state(db, "mail_cursor", newest.replace("Z", "").split(".")[0])
    log.warning(
        "[Sync Inbox] Finalizat! %d mesaje noi importate, %d duplicate ignorate, %d erori.",
        new, duplicate, len(errors)
    )
    result = {"new": new, "duplicate": duplicate, "uncategorized": uncategorized}
    if errors:
        result["error"] = f"{len(errors)} mesaje nu au putut fi importate: " + "; ".join(errors[:3])
    return result


def _sync_sent_items(db: Session, s: dict) -> int:
    """Read sent items to match replies with their original requests by conversationId."""
    tz = ZoneInfo(s["timezone"])
    if _get_state(db, "sent_cursor_365_force_v4") != "true":
        _set_state(db, "sent_cursor", "")
        _set_state(db, "sent_cursor_365_force_v4", "true")
    cursor = _get_state(db, "sent_cursor")
    initial_days = s.get("initial_days", 365)
    since = (
        datetime.fromisoformat(cursor)
        if cursor
        else datetime.now(timezone.utc) - timedelta(days=initial_days)
    )
    since_iso = since.strftime("%Y-%m-%dT%H:%M:%SZ")
    log.warning("[Sync Sent] Pornire scanare mesaje trimise de la %s (istoric %d zile)...", since_iso, initial_days)

    headers = {"Authorization": f"Bearer {_token(s)}"}
    url = f"{GRAPH}/users/{quote(s['mailbox'])}/mailFolders/sentitems/messages"
    params = {
        "$filter": f"receivedDateTime ge {since_iso}",
        "$orderby": "receivedDateTime asc",
        "$top": "50",
        "$select": "id,from,sender,receivedDateTime,conversationId"
    }

    updated = 0
    newest = since_iso

    with httpx.Client(timeout=60) as client:
        while url:
            r = client.get(url, headers=headers, params=params)
            params = None
            if r.status_code >= 400:
                log.error("Failed to sync sent items: %s", r.text)
                break
            data = r.json()

            for m in data.get("value", []):
                newest = max(newest, m["receivedDateTime"])
                cid = m.get("conversationId")
                addr = (m.get("from") or {}).get("emailAddress") or {}
                sender_addr = (m.get("sender") or {}).get("emailAddress") or {}

                # Reply from a known technician? Otherwise use the sender's display name.
                tech = _detect_it_technician(sender_addr) or _detect_it_technician(addr)
                if not tech:
                    tech = sender_addr.get("name") or addr.get("name") or ""

                if cid and tech:
                    emails = db.query(models.RawEmail).filter(
                        models.RawEmail.conversation_id == cid,
                        models.RawEmail.assignee == None
                    ).all()
                    for e in emails:
                        e.assignee = tech
                        updated += 1
            url = data.get("@odata.nextLink")
            db.commit()

    _set_state(db, "sent_cursor", newest.replace("Z", "").split(".")[0])
    log.warning("[Sync Sent] Finalizat! %d tichete atribuite tehnicienilor.", updated)
    return updated


def run_sync(db: Session) -> dict:
    """Run one sync and record the outcome. Never raises."""
    s = settings()
    if not is_configured():
        return {"ok": False, "error": "Mailbox neconfigurat", "configured": False}
    if not _lock.acquire(blocking=False):
        return {"ok": False, "error": "O sincronizare este deja în desfășurare", "busy": True}
    try:
        try:
            _cleanup_database_records(db)
            result = _fetch_and_store(db, s)
            sent_updated = _sync_sent_items(db, s)
            tz = ZoneInfo(s["timezone"])
            now_iso = datetime.now(tz).isoformat(timespec="seconds")
            status = {"ok": "error" not in result, "at": now_iso, **result}
        except Exception as e:
            db.rollback()
            log.exception("Mailbox sync failed")
            tz = ZoneInfo(s["timezone"])
            now_iso = datetime.now(tz).isoformat(timespec="seconds")
            status = {"ok": False, "at": now_iso, "error": str(e)}
        _set_state(db, "mail_status", json.dumps(status))
        return status
    finally:
        _lock.release()

