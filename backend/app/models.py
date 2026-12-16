from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from .database import Base

class Company(Base):
    __tablename__ = 'companies'
    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(10), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    created_at = Column(DateTime, default=func.now())

class Location(Base):
    __tablename__ = 'locations'
    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(10), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    created_at = Column(DateTime, default=func.now())

class Category(Base):
    __tablename__ = 'categories'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    keywords = Column(String(500), default='')
    created_at = Column(DateTime, default=func.now())

class UploadBatch(Base):
    __tablename__ = 'upload_batches'
    id = Column(Integer, primary_key=True, autoincrement=True)
    uploaded_at = Column(DateTime, default=func.now())
    total_files = Column(Integer, default=0)
    new_count = Column(Integer, default=0)
    duplicate_count = Column(Integer, default=0)
    unclassified_count = Column(Integer, default=0)
    errors_json = Column(Text, default='[]')
    
    raw_emails = relationship("RawEmail", back_populates="batch", cascade="all, delete-orphan")

class RawEmail(Base):
    __tablename__ = 'raw_emails'
    id = Column(Integer, primary_key=True, autoincrement=True)
    upload_batch_id = Column(Integer, ForeignKey('upload_batches.id'))
    filename = Column(String(500))
    subject = Column(String(1000))
    sender = Column(String(500))
    received_date = Column(DateTime)
    body_text = Column(Text)
    category_id = Column(Integer, ForeignKey('categories.id'), nullable=True)
    month = Column(String(7))
    firma_code = Column(String(10), nullable=True)
    loc_code = Column(String(10), nullable=True)
    is_duplicate = Column(Boolean, default=False)
    content_hash = Column(String(64))
    processed_at = Column(DateTime)
    
    # New fields for assignee tracking
    assignee = Column(String(200), nullable=True)
    conversation_id = Column(String(200), nullable=True)
    
    batch = relationship("UploadBatch", back_populates="raw_emails")
    category = relationship("Category")


class SyncState(Base):
    """Small key/value store (mailbox sync cursor, last sync status)."""
    __tablename__ = 'sync_state'
    key = Column(String(50), primary_key=True)
    value = Column(Text, default='')
