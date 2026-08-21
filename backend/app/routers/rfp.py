from typing import List, Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.rfp import RFPDocument, ExtractedRequirement, MitigationRecommendation
from app.schemas.rfp import RFPDetailOut, RFPListItem, TextUploadIn
from app.services.file_parser import extract_text_from_upload
from app.services.gemini_extractor import extract_rfp_fields
from app.services.risk_engine import score_extraction

router = APIRouter(prefix="/api/rfp", tags=["rfp"])

MAX_CHARS = 200_000


def _process_and_store(db: Session, title: str, text: str, filename: Optional[str]) -> RFPDocument:
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="RFP text is empty.")
    text = text[:MAX_CHARS]

    parsed = extract_rfp_fields(text)
    scored = score_extraction(parsed)

    resolved_title = scored.get("title") or title or "Untitled RFP"

    doc = RFPDocument(
        title=resolved_title,
        source_filename=filename,
        raw_text=text,
        overall_risk_score=scored["overall_risk_score"],
        risk_level=scored["risk_level"],
        summary=scored["summary"],
        status="processed",
    )
    db.add(doc)
    db.flush()  # get doc.id

    requirement_rows: List[ExtractedRequirement] = []
    for req in scored["requirements"]:
        row = ExtractedRequirement(
            rfp_id=doc.id,
            category=req["category"],
            title=req["title"],
            detail=req["detail"],
            value=req["value"],
            is_high_risk=req["is_high_risk"],
            risk_reason=req["risk_reason"],
            risk_weight=req["risk_weight"],
        )
        db.add(row)
        requirement_rows.append(row)
    db.flush()  # get requirement ids

    for rec in scored["recommendations"]:
        idx = rec["requirement_index"]
        requirement_id = requirement_rows[idx].id if idx is not None else None
        db.add(MitigationRecommendation(
            rfp_id=doc.id,
            requirement_id=requirement_id,
            priority=rec["priority"],
            recommendation=rec["recommendation"],
        ))

    db.commit()
    db.refresh(doc)
    return doc


@router.post("/upload", response_model=RFPDetailOut)
async def upload_rfp_file(
    file: Optional[UploadFile] = File(None),
    title: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    if file is None:
        raise HTTPException(status_code=400, detail="No file provided.")
    raw_bytes = await file.read()
    text = extract_text_from_upload(file, raw_bytes)
    doc = _process_and_store(db, title or file.filename or "Untitled RFP", text, file.filename)
    return doc


@router.post("/upload-text", response_model=RFPDetailOut)
def upload_rfp_text(payload: TextUploadIn, db: Session = Depends(get_db)):
    doc = _process_and_store(db, payload.title or "Pasted RFP", payload.text, None)
    return doc


@router.get("", response_model=List[RFPListItem])
def list_rfps(db: Session = Depends(get_db)):
    return db.query(RFPDocument).order_by(RFPDocument.created_at.desc()).all()


@router.get("/{rfp_id}", response_model=RFPDetailOut)
def get_rfp(rfp_id: str, db: Session = Depends(get_db)):
    doc = (
        db.query(RFPDocument)
        .options(joinedload(RFPDocument.requirements), joinedload(RFPDocument.recommendations))
        .filter(RFPDocument.id == rfp_id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="RFP not found.")
    return doc


@router.delete("/{rfp_id}")
def delete_rfp(rfp_id: str, db: Session = Depends(get_db)):
    doc = db.query(RFPDocument).filter(RFPDocument.id == rfp_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="RFP not found.")
    db.delete(doc)
    db.commit()
    return {"ok": True}
