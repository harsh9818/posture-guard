"""
API Router — WebSocket + REST endpoints + audio alert endpoint
"""
from __future__ import annotations

import logging
import os

from fastapi import APIRouter, File, HTTPException, Path, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

from app.core.config import settings
from app.models.schemas import CalibrationResponse, PostureResponse, StatsResponse
from app.services.posture_service import PostureService
from app.services.session_manager import session_manager

logger = logging.getLogger(__name__)
api_router = APIRouter()


# ── WebSocket ──────────────────────────────────────────────────────────────

@api_router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str = Path(...)):
    await websocket.accept()
    logger.info("WS connected: %s", session_id)
    svc = await session_manager.get_or_create(session_id)

    try:
        while True:
            frame_bytes = await websocket.receive_bytes()
            try:
                result = svc.analyse_frame(frame_bytes)
                payload = PostureResponse(
                    keypoints={k: {"x": v.x, "y": v.y, "visibility": v.visibility}
                               for k, v in result.keypoints.items()},
                    ear_shoulder_hip_angle=result.ear_shoulder_hip_angle,
                    shoulder_tilt_deg=result.shoulder_tilt_deg,
                    head_forward_ratio=result.head_forward_ratio,
                    neck_inclination=result.neck_inclination,
                    shoulder_elevation=result.shoulder_elevation,
                    is_slouching=result.is_slouching,
                    slouch_confidence=result.slouch_confidence,
                    alert=result.alert,
                    calibrated=result.calibrated,
                    annotated_frame_b64=result.annotated_frame_b64,
                )
                await websocket.send_json(payload.model_dump())
            except Exception as exc:
                logger.error("Frame error for %s: %s", session_id, exc)
                await websocket.send_json({"error": str(exc)})
    except WebSocketDisconnect:
        logger.info("WS disconnected: %s", session_id)
    finally:
        await session_manager.remove(session_id)


# ── Audio alert file ───────────────────────────────────────────────────────

@api_router.get("/alert-audio", tags=["audio"])
async def get_alert_audio():
    """
    Serve the configured alert audio file to the frontend.
    Frontend fetches this once and plays it when alert=true.
    """
    audio_path = settings.ALERT_AUDIO_PATH
    if not os.path.isabs(audio_path):
        # Resolve relative to backend/ directory
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        audio_path = os.path.join(base_dir, audio_path)

    if not os.path.exists(audio_path):
        raise HTTPException(
            status_code=404,
            detail=f"Audio file not found at {audio_path}. "
                   "Place your mp3/wav at backend/audio/alert.mp3 "
                   "or update ALERT_AUDIO_PATH in .env"
        )

    ext = os.path.splitext(audio_path)[1].lower()
    media_type = "audio/mpeg" if ext == ".mp3" else "audio/wav"
    return FileResponse(audio_path, media_type=media_type)


# ── REST fallback ──────────────────────────────────────────────────────────

@api_router.post("/analyse", response_model=PostureResponse, tags=["posture"])
async def analyse_frame_rest(frame: UploadFile = File(...)):
    frame_bytes = await frame.read()
    if not frame_bytes:
        raise HTTPException(status_code=400, detail="Empty frame.")
    svc = PostureService()
    try:
        result = svc.analyse_frame(frame_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    return PostureResponse(
        keypoints={k: {"x": v.x, "y": v.y, "visibility": v.visibility}
                   for k, v in result.keypoints.items()},
        ear_shoulder_hip_angle=result.ear_shoulder_hip_angle,
        shoulder_tilt_deg=result.shoulder_tilt_deg,
        head_forward_ratio=result.head_forward_ratio,
        neck_inclination=result.neck_inclination,
        shoulder_elevation=result.shoulder_elevation,
        is_slouching=result.is_slouching,
        slouch_confidence=result.slouch_confidence,
        alert=result.alert,
        calibrated=result.calibrated,
        annotated_frame_b64=result.annotated_frame_b64,
    )


# ── Calibration ────────────────────────────────────────────────────────────

@api_router.post("/calibrate/{session_id}", response_model=CalibrationResponse, tags=["posture"])
async def calibrate(frame: UploadFile = File(...), session_id: str = Path(...)):
    frame_bytes = await frame.read()
    svc = await session_manager.get_or_create(session_id)
    svc.calibrate(frame_bytes)
    return CalibrationResponse(success=True, message="Calibration saved.")


# ── Stats ──────────────────────────────────────────────────────────────────

@api_router.get("/stats", response_model=StatsResponse, tags=["monitoring"])
async def get_stats():
    return StatsResponse(active_sessions=session_manager.active_count)
