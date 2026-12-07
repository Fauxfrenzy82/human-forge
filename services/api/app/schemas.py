from typing import Literal
from pydantic import BaseModel, Field

AgeBand = Literal["0-2", "2-5", "6-11", "12-17", "18-29", "30-44", "45-59", "60-74", "75+"]
SexConfig = Literal["unspecified", "female", "male", "custom"]
StyleTarget = Literal["realistic-proxy", "animation", "game", "anime"]

class SubjectInput(BaseModel):
    height_cm: float = Field(gt=30, le=250)
    age_band: AgeBand
    sex: SexConfig = "unspecified"
    style: StyleTarget = "realistic-proxy"
    notes: str = Field(default="", max_length=4000)

class EvidenceValue(BaseModel):
    name: str
    value: float | str | None
    unit: str | None = None
    evidence_class: Literal["observed", "supplied", "derived", "inferred", "unknown"]
    confidence: float = Field(ge=0, le=1)
    provenance: str
