from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

AgeBand = Literal["0-2", "2-5", "6-11", "12-17", "18-29", "30-44", "45-59", "60-74", "75+"]
SexConfig = Literal["unspecified", "female", "male", "custom"]
StyleTarget = Literal["realistic-proxy", "animation", "game", "anime"]
EvidenceClass = Literal["observed", "supplied", "derived", "inferred", "unknown"]

class SubjectInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    height_cm: float = Field(ge=30, le=250, allow_inf_nan=False)
    age_band: AgeBand
    sex: SexConfig = "unspecified"
    style: StyleTarget = "realistic-proxy"
    notes: str = Field(default="", max_length=4000)

class EvidenceValue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    value: float | str | None = Field(allow_inf_nan=False)
    unit: str | None = Field(default=None, max_length=20)
    evidence_class: EvidenceClass
    confidence: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)
    provenance: str = Field(min_length=1, max_length=500)
