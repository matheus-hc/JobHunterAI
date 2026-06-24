from datetime import datetime
import uuid
from sqlalchemy import Column, String, Integer, Text, Numeric, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    phone = Column(String(50), nullable=True)
    base_profile_markdown = Column(Text, nullable=False)
    salary_min = Column(Numeric(12, 2), nullable=True)
    salary_target = Column(Numeric(12, 2), nullable=True)
    english_level = Column(String(50), nullable=True)          # Ex: Basic, Intermediate, Advanced, Fluent
    availability = Column(String(100), nullable=True)           # Ex: Immediate, 15 days, 30 days
    location_preference = Column(String(100), nullable=True)     # Ex: Remote, Hybrid, On-site
    rules_json = Column(JSONB, nullable=True)                    # Diretrizes e respostas personalizadas
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    platform = Column(String(50), nullable=False)                # Ex: linkedin, gupy, indeed, remotar, programathor
    platform_job_id = Column(String(255), nullable=False)
    title = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    url = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    location = Column(String(255), nullable=True)
    salary_range = Column(String(255), nullable=True)
    scraped_at = Column(DateTime, default=datetime.utcnow)
    alignment_score = Column(Integer, nullable=True)
    alignment_rationale = Column(Text, nullable=True)
    status = Column(String(50), default="scraped")              # scraped, analyzed, approved_l1, filling_in_progress, pending_final_confirmation, applied, skipped, rejected
    
    application = relationship("Application", back_populates="job", uselist=False, cascade="all, delete-orphan")

class Application(Base):
    __tablename__ = "applications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), unique=True)
    customized_cv_path = Column(Text, nullable=True)
    customized_cover_letter = Column(Text, nullable=True)
    form_answers_json = Column(JSONB, nullable=True)             # Respostas mapeadas/geradas para formulários
    screenshot_paths = Column(JSONB, default=list)               # Lista de prints das etapas da candidatura
    logs = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    job = relationship("Job", back_populates="application")
