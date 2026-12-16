from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app import models, schemas
from app.services import aggregator
from app.services.email_parser import classify_email
from sqlalchemy import distinct
import json
from app.auth import require_admin

router = APIRouter(tags=["dashboard"])

# These must be at /api/months and /api/last-run (no /dashboard prefix)

@router.get("/months")
def get_months(db: Session = Depends(get_db)):
    months = db.query(models.RawEmail.month).filter(models.RawEmail.month != None).distinct().order_by(models.RawEmail.month.desc()).all()
    res = []
    for m in months:
        val = m[0]
        res.append({"id": val, "label": val})
    return res

@router.get("/last-run")
def get_last_run(db: Session = Depends(get_db)):
    batch = db.query(models.UploadBatch).order_by(models.UploadBatch.uploaded_at.desc()).first()
    if not batch:
        return {"at": None, "new": 0, "duplicate": 0, "unclassified": 0, "errors": [], "per_type": {}}
    errors = []
    try:
        errors = json.loads(batch.errors_json) if batch.errors_json else []
    except Exception:
        pass
    return {
        "at": batch.uploaded_at.isoformat() if batch.uploaded_at else None,
        "new": batch.new_count or 0,
        "duplicate": batch.duplicate_count or 0,
        "unclassified": batch.unclassified_count or 0,
        "errors": errors,
        "per_type": {}
    }

@router.get("/dashboard/sumar", response_model=schemas.DashboardSummary)
def get_summary(
    month: Optional[str] = Query("toate"),
    firma: Optional[str] = Query(None),
    loc: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    return aggregator.get_summary(db, month, firma, loc)

@router.get("/dashboard/reports", response_model=schemas.DashboardReports)
def get_reports(
    month: Optional[str] = Query("toate"),
    firma: Optional[str] = Query(None),
    loc: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    return aggregator.get_reports(db, month, firma, loc)


@router.put("/emails/{email_id}/category")
def set_email_category(email_id: int, body: schemas.EmailCategoryUpdate, db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    email = db.query(models.RawEmail).filter(models.RawEmail.id == email_id).first()
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    if body.category_id is not None:
        if not db.query(models.Category).filter(models.Category.id == body.category_id).first():
            raise HTTPException(status_code=404, detail="Category not found")
    email.category_id = body.category_id
    db.commit()
    return {"status": "ok"}


@router.post("/emails/reclassify")
def reclassify_uncategorized(db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    """Re-run keyword matching on emails that have no category (e.g. after editing keywords)."""
    categories = db.query(models.Category).order_by(models.Category.id).all()
    emails = db.query(models.RawEmail).filter(models.RawEmail.category_id == None).all()
    updated = 0
    for e in emails:
        cid = classify_email(e.subject or "", e.body_text or "", categories)
        if cid:
            e.category_id = cid
            updated += 1
    db.commit()
    return {"updated": updated}


@router.delete("/emails")
def delete_all_emails(db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    """Remove every imported email and upload history. Companies, locations and categories are kept.
    Also resets the mailbox cursor so a connected mailbox is re-read from scratch."""
    deleted = db.query(models.RawEmail).delete()
    db.query(models.UploadBatch).delete()
    db.query(models.SyncState).filter(
        models.SyncState.key.in_(["mail_cursor", "mail_status", "sent_cursor"])
    ).delete(synchronize_session=False)
    db.commit()
    return {"deleted": deleted}


@router.put("/emails/{email_id}/assignee")
def set_email_assignee(email_id: int, body: schemas.EmailAssigneeUpdate, db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    email = db.query(models.RawEmail).filter(models.RawEmail.id == email_id).first()
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    email.assignee = body.assignee
    db.commit()
    return {"status": "ok"}
