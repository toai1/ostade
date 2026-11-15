from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, JSON
from sqlalchemy.sql import func
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    # lawyer = licensed member; guest = person/company who can read the feed and message lawyers
    role = Column(String(20), default="lawyer", server_default="lawyer")
    # Lawyer profile
    headline = Column(String(200))
    bio = Column(String(2000))
    bar_number = Column(String(100))
    jurisdiction = Column(String(100))
    # ISO 3166-1 alpha-2 code, resolved from the jurisdiction chosen at sign-up.
    # It decides which law the assistant answers under by default.
    country = Column(String(2))
    location = Column(String(150))
    practice_areas = Column(String(300))
    organization = Column(String(200))    # guest: person or company
    firm_name = Column(String(200))       # lawyer: firm or cabinet
    languages = Column(String(200))
    years_experience = Column(Integer, nullable=True)
    website = Column(String(300))
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    plan = Column(String(50), default="free")  # free, trial, basic, pro, enterprise
    trial_ends_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    daily_conversions = Column(Integer, default=0)
    daily_conversion_date = Column(DateTime, nullable=True)
    total_ocr_pages = Column(Integer, default=0)
    ocr_pages_month = Column(Integer, default=0)
    ocr_reset_date = Column(DateTime, nullable=True)


class ConversionJob(Base):
    __tablename__ = "conversion_jobs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    original_filename = Column(String(500))
    original_file_path = Column(String(1000))
    output_filename = Column(String(500))
    output_file_path = Column(String(1000))
    conversion_type = Column(String(100))
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    file_size = Column(Integer)
    output_file_size = Column(Integer)
    error_message = Column(String(1000), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    completed_at = Column(DateTime, nullable=True)


class UsageLog(Base):
    __tablename__ = "usage_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer)
    action = Column(String(100))
    details = Column(JSON)
    created_at = Column(DateTime, server_default=func.now())