"""
Smoke tests for PostureGuard backend.
Run with: pytest backend/tests/ -v
"""
import base64
import io
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _make_fake_jpeg(width=320, height=240) -> bytes:
    """Return minimal valid JPEG bytes (solid grey frame)."""
    import cv2
    frame = np.full((height, width, 3), 128, dtype=np.uint8)
    _, buf = cv2.imencode(".jpg", frame)
    return buf.tobytes()


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_stats():
    resp = client.get("/api/stats")
    assert resp.status_code == 200
    assert "active_sessions" in resp.json()


def test_analyse_rest_valid_frame():
    """
    Send a real (if boring) JPEG frame and check the response shape.
    MediaPipe won't find a person in a grey image — that's fine,
    we're testing the HTTP pipeline.
    """
    jpeg = _make_fake_jpeg()
    resp = client.post(
        "/api/analyse",
        files={"frame": ("frame.jpg", io.BytesIO(jpeg), "image/jpeg")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "is_slouching" in data
    assert "alert" in data
    assert "annotated_frame_b64" in data
    # Verify base64 is valid
    decoded = base64.b64decode(data["annotated_frame_b64"])
    assert len(decoded) > 0


def test_analyse_rest_empty_frame():
    resp = client.post(
        "/api/analyse",
        files={"frame": ("frame.jpg", io.BytesIO(b""), "image/jpeg")},
    )
    assert resp.status_code in (400, 422)
