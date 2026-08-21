-- Reference schema for the RFP Risk & Compliance Auditor.
-- The FastAPI app also creates these automatically on startup via SQLAlchemy
-- (Base.metadata.create_all), so running this file manually is optional --
-- it's provided for documentation and for anyone who wants to inspect/seed
-- the schema directly with psql.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS rfp_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(500) NOT NULL DEFAULT 'Untitled RFP',
    source_filename VARCHAR(500),
    raw_text TEXT NOT NULL,
    overall_risk_score FLOAT,
    risk_level VARCHAR(20),
    summary TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'processed',
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS extracted_requirements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rfp_id UUID NOT NULL REFERENCES rfp_documents(id) ON DELETE CASCADE,
    category VARCHAR(20) NOT NULL CHECK (category IN ('budget', 'timeline', 'penalty', 'skill')),
    title VARCHAR(500) NOT NULL,
    detail TEXT,
    value VARCHAR(500),
    is_high_risk BOOLEAN DEFAULT FALSE,
    risk_reason TEXT,
    risk_weight INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS mitigation_recommendations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rfp_id UUID NOT NULL REFERENCES rfp_documents(id) ON DELETE CASCADE,
    requirement_id UUID REFERENCES extracted_requirements(id) ON DELETE SET NULL,
    priority VARCHAR(20) DEFAULT 'medium',
    recommendation TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_requirements_rfp_id ON extracted_requirements(rfp_id);
CREATE INDEX IF NOT EXISTS idx_recommendations_rfp_id ON mitigation_recommendations(rfp_id);
