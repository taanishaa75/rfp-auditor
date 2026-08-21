import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Text, Float, Boolean, DateTime, ForeignKey, Enum, Integer
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class RequirementCategory(str, enum.Enum):
    budget = "budget"
    timeline = "timeline"
    penalty = "penalty"
    skill = "skill"


class RiskLevel(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class RFPDocument(Base):
    __tablename__ = "rfp_documents"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    title = Column(String(500), nullable=False, default="Untitled RFP")
    source_filename = Column(String(500), nullable=True)
    raw_text = Column(Text, nullable=False)
    overall_risk_score = Column(Float, nullable=True)  # 0-100
    risk_level = Column(Enum(RiskLevel), nullable=True)
    summary = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="processed")
    created_at = Column(DateTime, default=datetime.utcnow)

    requirements = relationship(
        "ExtractedRequirement", back_populates="rfp", cascade="all, delete-orphan"
    )
    recommendations = relationship(
        "MitigationRecommendation", back_populates="rfp", cascade="all, delete-orphan"
    )


class ExtractedRequirement(Base):
    __tablename__ = "extracted_requirements"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    rfp_id = Column(UUID(as_uuid=False), ForeignKey("rfp_documents.id"), nullable=False)
    category = Column(Enum(RequirementCategory), nullable=False)
    title = Column(String(500), nullable=False)
    detail = Column(Text, nullable=True)
    value = Column(String(500), nullable=True)  # e.g. "$250,000", "45 days", "AWS/Kubernetes"
    is_high_risk = Column(Boolean, default=False)
    risk_reason = Column(Text, nullable=True)
    risk_weight = Column(Integer, default=0)  # contribution to overall score

    rfp = relationship("RFPDocument", back_populates="requirements")


class MitigationRecommendation(Base):
    __tablename__ = "mitigation_recommendations"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    rfp_id = Column(UUID(as_uuid=False), ForeignKey("rfp_documents.id"), nullable=False)
    requirement_id = Column(UUID(as_uuid=False), ForeignKey("extracted_requirements.id"), nullable=True)
    priority = Column(String(20), default="medium")  # low/medium/high
    recommendation = Column(Text, nullable=False)

    rfp = relationship("RFPDocument", back_populates="recommendations")
