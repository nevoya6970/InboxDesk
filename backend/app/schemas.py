from typing import List, Optional, Dict
from pydantic import BaseModel
from datetime import datetime

class CompanyCreate(BaseModel):
    code: str
    name: str

class CompanyOut(BaseModel):
    id: int
    code: str
    name: str

class LocationCreate(BaseModel):
    code: str
    name: str

class LocationOut(BaseModel):
    id: int
    code: str
    name: str

class CategoryCreate(BaseModel):
    name: str
    keywords: str

class CategoryOut(BaseModel):
    id: int
    name: str
    keywords: str

class UploadResult(BaseModel):
    total: int
    new: int
    duplicate: int
    unclassified: int
    errors: List[str]

class KPI(BaseModel):
    label: str
    value: str | int
    sub: Optional[str] = None
    variant: Optional[str] = None

class TopUser(BaseModel):
    name: str
    count: int

class DashboardSummary(BaseModel):
    kpis: List[KPI]
    top_issues: List[dict] = []
    by_category: Dict[str, int]
    by_assignee: Dict[str, int]
    top_users: List[TopUser]
    by_company: Optional[Dict[str, int]] = {}
    by_location: Optional[Dict[str, int]] = {}

class ReportRow(BaseModel):
    id: int
    filename: str
    subject: str
    sender: str
    received_date: Optional[datetime]
    category_name: Optional[str]
    category_id: Optional[int]
    firma_code: Optional[str]
    loc_code: Optional[str]
    assignee: Optional[str]

class DashboardReports(BaseModel):
    reports: List[ReportRow]

class EmailCategoryUpdate(BaseModel):
    category_id: Optional[int]

class EmailAssigneeUpdate(BaseModel):
    assignee: Optional[str]
