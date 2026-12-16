import os
import unicodedata
from datetime import datetime

from fpdf import FPDF
from sqlalchemy.orm import Session

from app.services.aggregator import get_summary, get_reports

# The core PDF fonts only cover Latin-1, so "ă", "ș", "ț" would crash the export.
# Use a Unicode TrueType font when one is available (the Docker image installs DejaVu),
# otherwise fall back to the core font with the diacritics stripped.
FONT_CANDIDATES = [
    os.getenv("PDF_FONT_PATH", ""),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "C:/Windows/Fonts/arial.ttf",
]


def _unicode_font_path() -> str | None:
    return next((p for p in FONT_CANDIDATES if p and os.path.exists(p)), None)


def _to_latin1(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.encode("latin-1", "replace").decode("latin-1")


class PDF(FPDF):
    def __init__(self):
        super().__init__()
        self.title_text = ""
        path = _unicode_font_path()
        if path:
            self.add_font("body", "", path)
            self.font_family_name = "body"
        else:
            self.font_family_name = "helvetica"

    def use_font(self, size: float, bold: bool = False):
        # A single TTF has no bold face; the core font does.
        style = "B" if bold and self.font_family_name == "helvetica" else ""
        self.set_font(self.font_family_name, style, size)

    def normalize_text(self, text):
        if self.font_family_name == "helvetica":
            text = _to_latin1(text)
        return super().normalize_text(text)

    def header(self):
        self.use_font(15, bold=True)
        self.cell(0, 10, self.title_text, new_x="LMARGIN", new_y="NEXT", align="C")
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.use_font(8)
        self.cell(0, 10, f"Pagina {self.page_no()}", align="C")

def generate_pdf(db: Session, month: str, firma: str, loc: str) -> bytes:
    summary = get_summary(db, month, firma, loc)
    reports_data = get_reports(db, month, firma, loc)
    
    pdf = PDF()
    pdf.title_text = f"Raport InboxDesk - {month}"
    if firma or loc:
        pdf.title_text += f" (Firma: {firma or 'Toate'}, Loc: {loc or 'Toate'})"
        
    pdf.add_page()
    
    pdf.use_font(10)
    pdf.cell(0, 10, f"Generat la: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", new_x="LMARGIN", new_y="NEXT")
    
    # KPI Summary
    pdf.use_font(12, bold=True)
    pdf.cell(0, 10, "Sumar KPI", new_x="LMARGIN", new_y="NEXT")
    pdf.use_font(10)
    for k in summary.kpis:
        pdf.cell(0, 8, f"- {k.label}: {k.value}", new_x="LMARGIN", new_y="NEXT")
        
    # By Category
    pdf.ln(5)
    pdf.use_font(12, bold=True)
    pdf.cell(0, 10, "Pe Categorie", new_x="LMARGIN", new_y="NEXT")
    pdf.use_font(10)
    for name, count in summary.by_category.items():
        pdf.cell(0, 8, f"  {name}: {count}", new_x="LMARGIN", new_y="NEXT")
    
    # By Company
    pdf.ln(5)
    pdf.use_font(12, bold=True)
    pdf.cell(0, 10, "Pe Firma", new_x="LMARGIN", new_y="NEXT")
    pdf.use_font(10)
    for name, count in summary.by_company.items():
        pdf.cell(0, 8, f"  {name}: {count}", new_x="LMARGIN", new_y="NEXT")

    # By Location
    pdf.ln(5)
    pdf.use_font(12, bold=True)
    pdf.cell(0, 10, "Pe Locatie", new_x="LMARGIN", new_y="NEXT")
    pdf.use_font(10)
    for name, count in summary.by_location.items():
        pdf.cell(0, 8, f"  {name}: {count}", new_x="LMARGIN", new_y="NEXT")
    
    # Email table
    pdf.ln(10)
    pdf.use_font(12, bold=True)
    pdf.cell(0, 10, "Emails Procesate", new_x="LMARGIN", new_y="NEXT")
    
    col_widths = [50, 50, 45, 45]
    th_height = 8
    
    pdf.use_font(9, bold=True)
    pdf.cell(col_widths[0], th_height, "Subiect", border=1)
    pdf.cell(col_widths[1], th_height, "Expeditor", border=1)
    pdf.cell(col_widths[2], th_height, "Categorie", border=1)
    pdf.cell(col_widths[3], th_height, "Firma", border=1)
    pdf.ln(th_height)
    
    pdf.use_font(8)
    for r in reports_data.reports[:100]:  # limit to 100 rows for PDF
        pdf.cell(col_widths[0], th_height, str(r.subject or '')[:30], border=1)
        pdf.cell(col_widths[1], th_height, str(r.sender or '')[:30], border=1)
        pdf.cell(col_widths[2], th_height, str(r.category_name or 'N/A')[:25], border=1)
        pdf.cell(col_widths[3], th_height, str(r.firma_code or 'N/A')[:25], border=1)
        pdf.ln(th_height)
        
    return pdf.output()
