from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict


class RequirementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category: str
    title: str
    detail: Optional[str] = None
    value: Optional[str] = None
    is_high_risk: bool
    risk_reason: Optional[str] = None
    risk_weight: int


class RecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    requirement_id: Optional[str] = None
    priority: str
    recommendation: str


class RFPListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    source_filename: Optional[str] = None
    overall_risk_score: Optional[float] = None
    risk_level: Optional[str] = None
    status: str
    created_at: datetime


class RFPDetailOut(RFPListItem):
    summary: Optional[str] = None
    requirements: List[RequirementOut] = []
    recommendations: List[RecommendationOut] = []


class TextUploadIn(BaseModel):
    title: Optional[str] = "Pasted RFP"
    text: str
