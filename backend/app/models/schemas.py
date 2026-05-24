"""API data models (Pydantic v2)."""
from typing import Dict, Optional
from pydantic import BaseModel, Field


class KeypointModel(BaseModel):
    x: float
    y: float
    visibility: float


class PostureResponse(BaseModel):
    keypoints: Dict[str, KeypointModel]
    ear_shoulder_hip_angle: Optional[float] = None
    shoulder_tilt_deg: Optional[float] = None
    head_forward_ratio: Optional[float] = None
    neck_inclination: Optional[float] = None
    shoulder_elevation: Optional[float] = None
    is_slouching: bool
    slouch_confidence: float = Field(ge=0.0, le=1.0)
    alert: bool
    calibrated: bool = False
    annotated_frame_b64: str


class CalibrationResponse(BaseModel):
    success: bool
    message: str


class StatsResponse(BaseModel):
    active_sessions: int
    version: str = "1.0.0"
