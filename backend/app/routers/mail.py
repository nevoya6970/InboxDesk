from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.services import mail_sync
from app.auth import require_admin

router = APIRouter(prefix="/mail", tags=["mail"])


@router.get("/status")
def mail_status(db: Session = Depends(get_db)):
    s = mail_sync.settings()
    return {
        "configured": mail_sync.is_configured(),
        "mailbox": s["mailbox"],
        "folder": s["folder"],
        "interval_minutes": s["interval_minutes"],
        "last": mail_sync.last_status(db),
    }


@router.post("/sync")
def mail_sync_now(db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    # Plain `def`: FastAPI runs it in a worker thread, so the blocking Graph calls don't stall the server.
    return mail_sync.run_sync(db)
