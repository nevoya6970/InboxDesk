from sqlalchemy.orm import Session
from sqlalchemy import func
from app import models, schemas
import json
from collections import Counter


def clean_sender_name(sender_str: str) -> str:
    if not sender_str:
        return "Necunoscut"
    s = sender_str.strip()
    if "<" in s:
        name_part = s.split("<")[0].strip().strip('"').strip("'")
        if name_part:
            return name_part
        email_part = s.split("<")[1].split(">")[0].strip()
        return email_part
    return s


def get_summary(db: Session, month: str, firma: str = None, loc: str = None):
    q = db.query(models.RawEmail).filter(models.RawEmail.is_duplicate == False)
    if month and month != "toate":
        q = q.filter(models.RawEmail.month == month)
        
    total_emails = q.count()
    unclassified_count = q.filter(models.RawEmail.category_id == None).count()
    
    # By Category
    cat_q = db.query(models.Category.name, func.count(models.RawEmail.id)).outerjoin(
        models.RawEmail, (models.RawEmail.category_id == models.Category.id) & (models.RawEmail.is_duplicate == False)
    )
    if month and month != "toate":
        cat_q = cat_q.filter((models.RawEmail.month == month) | (models.RawEmail.id == None))
    by_category_raw = cat_q.group_by(models.Category.name).all()
    by_category = {row[0]: row[1] for row in by_category_raw}
    if unclassified_count > 0:
        by_category["Necategorizat"] = unclassified_count

    # By Assignee (Responsabil IT)
    assignee_q = db.query(models.RawEmail.assignee, func.count(models.RawEmail.id)).filter(
        models.RawEmail.assignee != None, models.RawEmail.assignee != "", models.RawEmail.is_duplicate == False
    )
    if month and month != "toate":
        assignee_q = assignee_q.filter(models.RawEmail.month == month)
    by_assignee = {row[0]: row[1] for row in assignee_q.group_by(models.RawEmail.assignee).all()}
    
    # Top 10 Users by email volume
    senders_rows = q.with_entities(models.RawEmail.sender).all()
    counter = Counter()
    for (s,) in senders_rows:
        counter[clean_sender_name(s)] += 1

    top_users = [schemas.TopUser(name=name, count=count) for name, count in counter.most_common(10)]

    kpis = [
        {"label": "Total e-mailuri", "value": total_emails, "variant": "ok"},
        {"label": "Necategorizate", "value": unclassified_count, "sub": "de categorisit manual în Rapoarte", "variant": "warn" if unclassified_count else "ok"},
    ]
    
    return schemas.DashboardSummary(
        kpis=kpis,
        top_issues=[],
        by_category=by_category,
        by_company={},
        by_location={},
        by_assignee=by_assignee,
        top_users=top_users,
    )

def get_reports(db: Session, month: str, firma: str = None, loc: str = None):
    q = db.query(
        models.RawEmail.id, models.RawEmail.filename, models.RawEmail.subject, models.RawEmail.sender,
        models.RawEmail.received_date, models.RawEmail.firma_code, models.RawEmail.loc_code,
        models.RawEmail.category_id, models.Category.name.label("category_name"), models.RawEmail.assignee
    ).outerjoin(models.Category, models.RawEmail.category_id == models.Category.id).filter(models.RawEmail.is_duplicate == False)
    if month and month != "toate":
        q = q.filter(models.RawEmail.month == month)
    if firma:
        q = q.filter(models.RawEmail.firma_code == firma)
    if loc:
        q = q.filter(models.RawEmail.loc_code == loc)
    records = q.order_by(models.RawEmail.received_date.desc()).all()
    reports = [schemas.ReportRow(id=r.id, filename=r.filename or "", subject=r.subject or "", sender=r.sender or "", received_date=r.received_date, category_name=r.category_name, category_id=r.category_id, firma_code=r.firma_code, loc_code=r.loc_code, assignee=r.assignee) for r in records]
    return schemas.DashboardReports(reports=reports)
