from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app import models, schemas
from app.services.email_parser import parse_eml, parse_msg, compute_hash, parse_date
from app.services.ingest import ingest_email
from app.auth import require_admin
import json

router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("", response_model=schemas.UploadResult)
async def upload_files(files: List[UploadFile] = File(...), db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    batch = models.UploadBatch(total_files=len(files))
    db.add(batch)
    db.commit()
    db.refresh(batch)

    companies = db.query(models.Company).all()
    locations = db.query(models.Location).all()
    categories = db.query(models.Category).order_by(models.Category.id).all()

    new = 0
    duplicate = 0
    unclassified = 0
    errors = []

    for f in files:
        try:
            content = await f.read()
            if (f.filename or "").lower().endswith(".msg"):
                parsed = parse_msg(content)
            else:
                parsed = parse_eml(content)

            status = ingest_email(
                db,
                batch_id=batch.id,
                filename=f.filename,
                subject=parsed["subject"],
                sender=parsed["sender"],
                body=parsed["body"],
                received=parse_date(parsed["date"]),
                chash=compute_hash(parsed["subject"], parsed["sender"], str(parsed["date"]), parsed["body"]),
                categories=categories,
                companies=companies,
                locations=locations,
                store_duplicates=True,
            )
            if status == "ignored":
                continue
            elif status == "duplicate":
                duplicate += 1
            else:
                new += 1
                if status == "uncategorized":
                    unclassified += 1
        except Exception as e:
            db.rollback()
            errors.append(f"{f.filename}: {str(e)}")

    batch.new_count = new
    batch.duplicate_count = duplicate
    batch.unclassified_count = unclassified
    batch.errors_json = json.dumps(errors)
    db.commit()

    return schemas.UploadResult(
        total=len(files),
        new=new,
        duplicate=duplicate,
        unclassified=unclassified,
        errors=errors,
    )


@router.get("/history")
def list_history(db: Session = Depends(get_db)):
    return db.query(models.UploadBatch).order_by(models.UploadBatch.uploaded_at.desc()).all()
