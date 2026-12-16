from datetime import datetime
from sqlalchemy.orm import Session
from app import models
from app.config import ignored_senders
from app.services.email_parser import classify_email, extract_month, extract_firma_loc


def is_ignored_sender(sender: str) -> bool:
    s = (sender or "").lower()
    return any(ign in s for ign in ignored_senders())


def ingest_email(
    db: Session,
    *,
    batch_id: int,
    filename: str,
    subject: str,
    sender: str,
    body: str,
    received: datetime,
    chash: str,
    categories: list,
    companies: list,
    locations: list,
    store_duplicates: bool = True,
    conversation_id: str | None = None,
    assignee: str | None = None,
) -> str:
    """Store one email. Returns 'ignored', 'duplicate', 'new' or 'uncategorized' (new, but no category matched).

    With store_duplicates=False a duplicate is skipped entirely (used by the mailbox sync,
    which re-reads the newest message on every poll).
    """
    if is_ignored_sender(sender):
        return "ignored"

    existing = db.query(models.RawEmail.id).filter(
        models.RawEmail.content_hash == chash,
        models.RawEmail.is_duplicate == False,
    ).first() is not None

    if existing and not store_duplicates:
        return "duplicate"

    cat_id = classify_email(subject, body, categories)
    firma, loc = extract_firma_loc(subject, body, companies, locations)

    db.add(models.RawEmail(
        upload_batch_id=batch_id,
        filename=(filename or "")[:500],
        subject=(subject or "")[:1000],
        sender=(sender or "")[:500],
        received_date=received,
        body_text=body,
        category_id=cat_id,
        month=extract_month(received),
        firma_code=firma,
        loc_code=loc,
        is_duplicate=existing,
        content_hash=chash,
        processed_at=datetime.now(),
        conversation_id=conversation_id,
        assignee=assignee,
    ))
    db.commit()

    if existing:
        return "duplicate"
    return "new" if cat_id else "uncategorized"
