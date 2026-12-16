import email
import email.policy
import email.utils
import hashlib
import html
import io
import re
import unicodedata
from datetime import datetime

import extract_msg


def _strip_html(raw: str) -> str:
    raw = re.sub(r'<(script|style).*?</\1>', ' ', raw, flags=re.S | re.I)
    raw = re.sub(r'<[^>]+>', ' ', raw)
    raw = html.unescape(raw)
    return re.sub(r'\s+', ' ', raw).strip()


def parse_eml(file_bytes: bytes) -> dict:
    msg = email.message_from_bytes(file_bytes, policy=email.policy.default)
    subject = str(msg.get("subject", "") or "")
    sender = str(msg.get("from", "") or "")
    date_str = str(msg.get("date", "") or "")

    body = ""
    part = msg.get_body(preferencelist=("plain",))
    if part is not None:
        try:
            body = part.get_content()
        except Exception:
            body = ""
    if not body:
        part = msg.get_body(preferencelist=("html",))
        if part is not None:
            try:
                body = _strip_html(part.get_content())
            except Exception:
                body = ""

    return {"subject": subject, "sender": sender, "date": date_str, "body": body or ""}


def parse_msg(file_bytes: bytes) -> dict:
    msg = extract_msg.Message(io.BytesIO(file_bytes))
    return {
        "subject": msg.subject or "",
        "sender": msg.sender or "",
        "date": msg.date or "",
        "body": msg.body or "",
    }


def _norm(s: str) -> str:
    """Lowercase and strip diacritics so 'parolă' matches 'parola'."""
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def classify_email(subject: str, body: str, categories_list) -> int | None:
    text = _norm(f"{subject} {body}")
    for cat in categories_list:
        keywords = [_norm(k).strip() for k in (cat.keywords or "").split(",")]
        if any(k and k in text for k in keywords):
            return cat.id
    return None


def compute_hash(subject: str, sender: str, date: str, body: str) -> str:
    s = f"{subject}|{sender}|{date}|{body}"
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def parse_date(date_val) -> datetime:
    """Return a naive datetime from a datetime or an RFC 2822 date string."""
    if isinstance(date_val, datetime):
        return date_val.replace(tzinfo=None)
    if isinstance(date_val, str) and date_val.strip():
        try:
            return email.utils.parsedate_to_datetime(date_val).replace(tzinfo=None)
        except Exception:
            pass
    return datetime.now()


def extract_month(date_val) -> str:
    return parse_date(date_val).strftime("%Y-%m")


def extract_firma_loc(subject: str, body: str, companies: list, locations: list) -> tuple[str, str]:
    text = f"{subject} {body}".upper()
    firma = ""
    loc = ""

    for c in companies:
        if re.search(r"\b" + re.escape(c.code.upper()) + r"\b", text):
            firma = c.code
            break

    for l in locations:
        if re.search(r"\b" + re.escape(l.code.upper()) + r"\b", text):
            loc = l.code
            break

    return firma, loc
