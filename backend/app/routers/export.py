from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.services.pdf_export import generate_pdf
import io

router = APIRouter(prefix="/export", tags=["export"])

@router.get("/pdf")
def export_pdf(month: str, firma: Optional[str] = "", loc: Optional[str] = "", db: Session = Depends(get_db)):
    pdf_bytes = generate_pdf(db, month, firma, loc)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=raport_{month}.pdf"}
    )
