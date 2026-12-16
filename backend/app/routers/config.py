from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app import models, schemas
from app.auth import require_admin

router = APIRouter(prefix="/config", tags=["config"])


def _commit(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Există deja o intrare cu aceste date")


def _create(db: Session, obj):
    db.add(obj)
    _commit(db)
    db.refresh(obj)
    return obj


def _update(db: Session, model, id: int, data: dict, label: str):
    obj = db.query(model).filter(model.id == id).first()
    if not obj:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    for k, v in data.items():
        setattr(obj, k, v)
    _commit(db)
    db.refresh(obj)
    return obj


def _delete(db: Session, model, id: int, label: str):
    obj = db.query(model).filter(model.id == id).first()
    if not obj:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    return obj


# ---- Companies ----
@router.get("/companies", response_model=List[schemas.CompanyOut])
def list_companies(db: Session = Depends(get_db)):
    return db.query(models.Company).all()


@router.post("/companies", response_model=schemas.CompanyOut)
def create_company(comp: schemas.CompanyCreate, db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    return _create(db, models.Company(**comp.model_dump()))


@router.put("/companies/{id}", response_model=schemas.CompanyOut)
def update_company(id: int, comp: schemas.CompanyCreate, db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    return _update(db, models.Company, id, comp.model_dump(), "Company")


@router.delete("/companies/{id}")
def delete_company(id: int, db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    db.delete(_delete(db, models.Company, id, "Company"))
    db.commit()
    return {"status": "ok"}


# ---- Locations ----
@router.get("/locations", response_model=List[schemas.LocationOut])
def list_locations(db: Session = Depends(get_db)):
    return db.query(models.Location).all()


@router.post("/locations", response_model=schemas.LocationOut)
def create_location(loc: schemas.LocationCreate, db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    return _create(db, models.Location(**loc.model_dump()))


@router.put("/locations/{id}", response_model=schemas.LocationOut)
def update_location(id: int, loc: schemas.LocationCreate, db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    return _update(db, models.Location, id, loc.model_dump(), "Location")


@router.delete("/locations/{id}")
def delete_location(id: int, db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    db.delete(_delete(db, models.Location, id, "Location"))
    db.commit()
    return {"status": "ok"}


# ---- Categories ----
@router.get("/categories", response_model=List[schemas.CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.query(models.Category).order_by(models.Category.id).all()


@router.post("/categories", response_model=schemas.CategoryOut)
def create_category(cat: schemas.CategoryCreate, db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    return _create(db, models.Category(**cat.model_dump()))


@router.put("/categories/{id}", response_model=schemas.CategoryOut)
def update_category(id: int, cat: schemas.CategoryCreate, db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    return _update(db, models.Category, id, cat.model_dump(), "Category")


@router.delete("/categories/{id}")
def delete_category(id: int, db: Session = Depends(get_db), _admin: dict = Depends(require_admin)):
    c = _delete(db, models.Category, id, "Category")
    # Emails of a deleted category become uncategorized
    db.query(models.RawEmail).filter(models.RawEmail.category_id == id).update({"category_id": None})
    db.delete(c)
    db.commit()
    return {"status": "ok"}
