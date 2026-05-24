"""
PostureService v6 — Shape-Based Slouch Detection
=================================================
Core insight from user's hand-drawn shapes:

GOOD POSTURE — M shape:
  Left eye (high) — nose valley (medium) — right eye (high)
  Two U-curves on outer sides (cheeks/ears curve upward)
  Mouth forms heart base below, WELL BELOW shoulder line
  The overall contour is WIDE and FLAT with gentle curves

SLOUCHING shapes (3 variants observed):

  Shape 1 — SEVERE SLOUCH (left drawing):
    Deep V at bottom = nose plunges down
    U curves on sides become DEEP (head tilting, ears drop)
    Shoulder line flat but mouth approaches it
    Overall contour is TALL and NARROW (face compressed vertically)

  Shape 2 — MODERATE SLOUCH (middle drawing):
    M shape partially collapses
    V deepens, U curves less pronounced
    Width-to-height ratio of face landmark polygon changes

  Shape 3 — SEVERE FORWARD LEAN (right drawing):
    Almost flat line = shoulders and mouth at SAME level
    Small V = nose still visible but everything compressed
    This is the "face close to screen" case

KEY GEOMETRIC METRICS derived from these shapes:

  M1. V-DEPTH SCORE (35% weight)
      How deep the nose drops below the eye-midline.
      GOOD: nose slightly below eyes (shallow V) = M shape
      SLOUCH: nose drops sharply (deep V) = severe slouch shape
      BUT ALSO: when face is very close, nose RISES relative to eyes
      So we track CHANGE from baseline in both directions.

  M2. U-CURVE WIDTH (25% weight)
      Width between outer eye corners / face height ratio.
      GOOD: face is WIDE relative to height (flat M shape)
      SLOUCH: face appears TALLER and NARROWER (deep V shape)
      face_width / face_height — DECREASES when slouching

  M3. MOUTH-SHOULDER PROXIMITY (25% weight)
      Your key insight: mouth rising toward shoulder = slouch
      shoulder_y - mouth_y — DECREASES (mouth approaches shoulder level)
      Right drawing = near zero = severe slouch

  M4. NOSE-V SHARPNESS (10% weight)
      The angle at the nose tip in the eye-nose-eye triangle.
      GOOD posture M: obtuse angle (wide, flat triangle)
      SLOUCH V: acute angle (narrow, deep triangle)
      Angle at nose vertex DECREASES when slouching

  M5. FACE PROXIMITY (5% weight)
      eye_distance / shoulder_width
      Face closer to camera = ratio increases

All relative to personal calibrated baseline.
"""

from __future__ import annotations

import base64
import logging
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

import cv2
import mediapipe as mp
import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)

_mp_pose   = mp.solutions.pose
_mp_draw   = mp.solutions.drawing_utils
_mp_styles = mp.solutions.drawing_styles
LM = _mp_pose.PoseLandmark

SMOOTH_WINDOW     = 8
MIN_SH_VIS        = 0.38
AUTO_CALIB_FRAMES = 50


@dataclass
class Keypoint:
    x: float
    y: float
    visibility: float


@dataclass
class PostureResult:
    keypoints: Dict[str, Keypoint]
    ear_shoulder_hip_angle: Optional[float]
    shoulder_tilt_deg: Optional[float]
    head_forward_ratio: Optional[float]
    neck_inclination: Optional[float]
    shoulder_elevation: Optional[float]
    is_slouching: bool
    slouch_confidence: float
    alert: bool
    calibrated: bool
    annotated_frame_b64: str


@dataclass
class Baseline:
    v_depth:          float = 0.08   # nose_y - eye_mid_y (normalised by face_h)
    u_width_ratio:    float = 2.20   # face_width / face_height
    mouth_sh_gap:     float = 0.22   # shoulder_y - mouth_y
    nose_angle:       float = 95.0   # angle at nose in eye-nose-eye triangle (degrees)
    face_proximity:   float = 0.24   # eye_dist / sh_width
    locked:           bool  = False


@dataclass
class State:
    slouch_start: Optional[float] = None
    last_alert:   float = 0.0
    frame_count:  int   = 0
    # smoothing
    m1_buf: deque = field(default_factory=lambda: deque(maxlen=SMOOTH_WINDOW))
    m2_buf: deque = field(default_factory=lambda: deque(maxlen=SMOOTH_WINDOW))
    m3_buf: deque = field(default_factory=lambda: deque(maxlen=SMOOTH_WINDOW))
    m4_buf: deque = field(default_factory=lambda: deque(maxlen=SMOOTH_WINDOW))
    m5_buf: deque = field(default_factory=lambda: deque(maxlen=SMOOTH_WINDOW))
    # auto-calib
    c1: deque = field(default_factory=lambda: deque(maxlen=AUTO_CALIB_FRAMES))
    c2: deque = field(default_factory=lambda: deque(maxlen=AUTO_CALIB_FRAMES))
    c3: deque = field(default_factory=lambda: deque(maxlen=AUTO_CALIB_FRAMES))
    c4: deque = field(default_factory=lambda: deque(maxlen=AUTO_CALIB_FRAMES))
    c5: deque = field(default_factory=lambda: deque(maxlen=AUTO_CALIB_FRAMES))


def _angle_at_vertex(a, v, b) -> float:
    """Angle at vertex v in triangle a-v-b (degrees)."""
    va = np.array([a[0]-v[0], a[1]-v[1]])
    vb = np.array([b[0]-v[0], b[1]-v[1]])
    cos_a = np.dot(va, vb) / (np.linalg.norm(va) * np.linalg.norm(vb) + 1e-9)
    return float(np.degrees(np.arccos(np.clip(cos_a, -1, 1))))


def _extract_signals(lms) -> Optional[Tuple[float,float,float,float,float]]:
    """Extract all 5 shape-based signals. Returns None if not enough landmarks."""
    l_sho = lms[LM.LEFT_SHOULDER]
    r_sho = lms[LM.RIGHT_SHOULDER]
    if min(l_sho.visibility, r_sho.visibility) < MIN_SH_VIS:
        return None

    # Landmark positions (normalised 0-1)
    def pt(idx):
        p = lms[idx]
        return (p.x, p.y)

    l_eye  = pt(LM.LEFT_EYE)
    r_eye  = pt(LM.RIGHT_EYE)
    nose   = pt(LM.NOSE)
    l_ear  = pt(LM.LEFT_EAR)
    r_ear  = pt(LM.RIGHT_EAR)
    l_mth  = pt(LM.MOUTH_LEFT)
    r_mth  = pt(LM.MOUTH_RIGHT)
    l_sh   = (l_sho.x, l_sho.y)
    r_sh   = (r_sho.x, r_sho.y)

    # Derived geometry
    eye_mid_x   = (l_eye[0] + r_eye[0]) / 2
    eye_mid_y   = (l_eye[1] + r_eye[1]) / 2
    mouth_mid_y = (l_mth[1] + r_mth[1]) / 2
    mouth_mid_x = (l_mth[0] + r_mth[0]) / 2
    sh_mid_y    = (l_sh[1]  + r_sh[1])  / 2
    sh_width    = abs(r_sh[0] - l_sh[0])

    # Face dimensions
    eye_dist    = float(np.sqrt((l_eye[0]-r_eye[0])**2 + (l_eye[1]-r_eye[1])**2))
    # Use ear-to-ear as face width (captures U-curve width)
    ear_dist    = float(np.sqrt((l_ear[0]-r_ear[0])**2 + (l_ear[1]-r_ear[1])**2))
    # Face height = eyes to mouth
    face_height = abs(mouth_mid_y - eye_mid_y)

    # ── M1: V-depth — nose drop below eye midline ──────────────────────
    # Normalised by face height so it's scale-invariant
    # Positive = nose below eyes (good M shape)
    # When slouching toward screen: nose can RISE (face tilts)
    # When slouching backward/down: nose drops more = deeper V
    v_depth = (nose[1] - eye_mid_y) / max(face_height, 0.01)

    # ── M2: U-curve width ratio ────────────────────────────────────────
    # ear_dist / face_height
    # GOOD posture = wide face (large ratio = flat M)
    # SLOUCH = face taller/narrower (smaller ratio = deep V shape)
    u_width_ratio = ear_dist / max(face_height, 0.01)

    # ── M3: Mouth-shoulder gap ─────────────────────────────────────────
    # shoulder_y - mouth_y (image coords: Y increases downward)
    # POSITIVE and LARGE = mouth well above shoulders = good
    # SHRINKS toward zero = mouth approaching shoulder = severe slouch
    mouth_sh_gap = sh_mid_y - mouth_mid_y

    # ── M4: Nose angle in eye-nose-eye triangle ────────────────────────
    # Good M shape = obtuse angle at nose (wide, flat)
    # Slouch V shape = acute angle at nose (narrow, deep)
    nose_angle = _angle_at_vertex(l_eye, nose, r_eye)

    # ── M5: Face proximity (eye distance / shoulder width) ─────────────
    # Increases when face comes closer to camera
    face_proximity = eye_dist / max(sh_width, 0.01)

    return v_depth, u_width_ratio, mouth_sh_gap, nose_angle, face_proximity


class PostureService:
    def __init__(self) -> None:
        self._pose = _mp_pose.Pose(
            model_complexity=settings.MEDIAPIPE_MODEL_COMPLEXITY,
            smooth_landmarks=True,
            enable_segmentation=False,
            min_detection_confidence=settings.MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=settings.MIN_TRACKING_CONFIDENCE,
        )
        self._state    = State()
        self._baseline = Baseline()
        logger.info("PostureService v6 (shape-based) initialised.")

    # ── Public API ──────────────────────────────────────────────────────────

    def analyse_frame(self, frame_bytes: bytes) -> PostureResult:
        arr = np.frombuffer(frame_bytes, dtype=np.uint8)
        bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError("Cannot decode frame.")

        h, w = bgr.shape[:2]
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        res = self._pose.process(rgb)
        rgb.flags.writeable = True
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

        keypoints: Dict[str, Keypoint] = {}
        m1 = m2 = m3 = m4 = m5 = None
        is_slouching = False
        confidence   = 0.0
        sh_tilt      = None

        if res.pose_landmarks:
            lms = res.pose_landmarks.landmark

            for name, idx in {
                "nose": LM.NOSE, "left_eye": LM.LEFT_EYE,
                "right_eye": LM.RIGHT_EYE, "left_ear": LM.LEFT_EAR,
                "right_ear": LM.RIGHT_EAR, "left_shoulder": LM.LEFT_SHOULDER,
                "right_shoulder": LM.RIGHT_SHOULDER,
                "mouth_left": LM.MOUTH_LEFT, "mouth_right": LM.MOUTH_RIGHT,
            }.items():
                p = lms[idx]
                keypoints[name] = Keypoint(x=p.x, y=p.y, visibility=p.visibility)

            sigs = _extract_signals(lms)

            if sigs is not None:
                raw_m1, raw_m2, raw_m3, raw_m4, raw_m5 = sigs

                self._state.m1_buf.append(raw_m1)
                self._state.m2_buf.append(raw_m2)
                self._state.m3_buf.append(raw_m3)
                self._state.m4_buf.append(raw_m4)
                self._state.m5_buf.append(raw_m5)

                m1 = float(np.mean(self._state.m1_buf))
                m2 = float(np.mean(self._state.m2_buf))
                m3 = float(np.mean(self._state.m3_buf))
                m4 = float(np.mean(self._state.m4_buf))
                m5 = float(np.mean(self._state.m5_buf))

                ls = lms[LM.LEFT_SHOULDER]
                rs = lms[LM.RIGHT_SHOULDER]
                sh_tilt = float(np.degrees(
                    np.arctan2(rs.y - ls.y, rs.x - ls.x)
                ))

                if not self._baseline.locked:
                    self._auto_calibrate(m1, m2, m3, m4, m5)

                if self._baseline.locked:
                    confidence, is_slouching = self._compute_slouch(m1, m2, m3, m4, m5)

            _mp_draw.draw_landmarks(
                bgr, res.pose_landmarks, _mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=_mp_styles.get_default_pose_landmarks_style(),
            )

            # Draw shape geometry overlay
            self._draw_shape_overlay(bgr, keypoints, w, h, is_slouching, confidence)
            self._draw_status(bgr, is_slouching, confidence, m1, m2, m3, w, h)

        else:
            cv2.putText(bgr, "Move back — show face + shoulders", (10, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)

        alert = self._should_alert(is_slouching)
        _, buf = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 80])
        b64 = base64.b64encode(buf.tobytes()).decode()
        self._state.frame_count += 1

        return PostureResult(
            keypoints=keypoints,
            ear_shoulder_hip_angle=m3,      # mouth-shoulder gap
            shoulder_tilt_deg=sh_tilt,
            head_forward_ratio=m5,          # face proximity
            neck_inclination=m1,            # V-depth
            shoulder_elevation=m2,          # U-width ratio
            is_slouching=is_slouching,
            slouch_confidence=confidence,
            alert=alert,
            calibrated=self._baseline.locked,
            annotated_frame_b64=b64,
        )

    def calibrate(self, frame_bytes: bytes) -> None:
        arr = np.frombuffer(frame_bytes, dtype=np.uint8)
        bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if bgr is None:
            return
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        res = self._pose.process(rgb)
        if not res.pose_landmarks:
            logger.warning("Calibration failed — no landmarks.")
            return

        sigs = _extract_signals(res.pose_landmarks.landmark)
        if sigs is None:
            logger.warning("Calibration failed — shoulders not visible.")
            return

        m1, m2, m3, m4, m5 = sigs
        self._baseline.v_depth        = m1
        self._baseline.u_width_ratio  = m2
        self._baseline.mouth_sh_gap   = m3
        self._baseline.nose_angle     = m4
        self._baseline.face_proximity = m5
        self._baseline.locked = True
        self._state = State()

        logger.info(
            "Manual calib: v_depth=%.3f u_width=%.3f mouth_gap=%.3f "
            "nose_angle=%.1f face_prox=%.3f",
            m1, m2, m3, m4, m5
        )

    def reset_state(self) -> None:
        self._state    = State()
        self._baseline = Baseline()

    # ── Internal ────────────────────────────────────────────────────────────

    def _auto_calibrate(self, m1, m2, m3, m4, m5):
        self._state.c1.append(m1)
        self._state.c2.append(m2)
        self._state.c3.append(m3)
        self._state.c4.append(m4)
        self._state.c5.append(m5)

        if len(self._state.c1) < AUTO_CALIB_FRAMES:
            return

        # Require user to be still: low std in mouth-shoulder gap
        if np.std(self._state.c3) > 0.025:
            for buf in [self._state.c1, self._state.c2, self._state.c3,
                        self._state.c4, self._state.c5]:
                buf.clear()
            return

        self._baseline.v_depth        = float(np.mean(self._state.c1))
        self._baseline.u_width_ratio  = float(np.mean(self._state.c2))
        self._baseline.mouth_sh_gap   = float(np.mean(self._state.c3))
        self._baseline.nose_angle     = float(np.mean(self._state.c4))
        self._baseline.face_proximity = float(np.mean(self._state.c5))
        self._baseline.locked = True

        logger.info(
            "Auto-calib: v_depth=%.3f u_width=%.3f mouth_gap=%.3f "
            "nose_angle=%.1f face_prox=%.3f",
            self._baseline.v_depth, self._baseline.u_width_ratio,
            self._baseline.mouth_sh_gap, self._baseline.nose_angle,
            self._baseline.face_proximity,
        )

    def _compute_slouch(self, m1, m2, m3, m4, m5) -> Tuple[float, bool]:
        b = self._baseline

        # M1: V-depth changed from baseline
        # Both deeper AND shallower are bad (face tilting either way)
        v_change = abs(m1 - b.v_depth) / max(abs(b.v_depth), 0.01)
        score_m1 = min(1.0, max(0.0, v_change - 0.15) / 0.30)

        # M2: U-width ratio DECREASED (face taller/narrower = deep V shape)
        u_drop = (b.u_width_ratio - m2) / max(b.u_width_ratio, 0.01)
        score_m2 = min(1.0, max(0.0, u_drop - 0.08) / 0.20)

        # M3: Mouth-shoulder gap DECREASED (mouth approaching shoulder level)
        gap_drop = (b.mouth_sh_gap - m3) / max(abs(b.mouth_sh_gap), 0.01)
        score_m3 = min(1.0, max(0.0, gap_drop - 0.10) / 0.25)

        # M4: Nose angle DECREASED (M→V, angle becomes more acute)
        angle_drop = (b.nose_angle - m4) / max(b.nose_angle, 1.0)
        score_m4 = min(1.0, max(0.0, angle_drop - 0.08) / 0.20)

        # M5: Face proximity INCREASED (face closer to camera)
        prox_inc = (m5 - b.face_proximity) / max(b.face_proximity, 0.01)
        score_m5 = min(1.0, max(0.0, prox_inc - 0.10) / 0.25)

        confidence = (
            0.35 * score_m1 +   # V-depth change
            0.25 * score_m2 +   # U-width narrowing
            0.25 * score_m3 +   # mouth-shoulder gap
            0.10 * score_m4 +   # nose angle
            0.05 * score_m5     # face proximity
        )

        return confidence, confidence >= settings.SLOUCH_CONFIDENCE_THRESHOLD

    def _should_alert(self, is_slouching: bool) -> bool:
        now = time.monotonic()
        if is_slouching:
            if self._state.slouch_start is None:
                self._state.slouch_start = now
            if (now - self._state.slouch_start >= settings.SLOUCH_GRACE_PERIOD_SEC
                    and now - self._state.last_alert >= settings.ALERT_COOLDOWN_SEC):
                self._state.last_alert = now
                return True
        else:
            self._state.slouch_start = None
        return False

    def _draw_shape_overlay(self, frame, kp, w, h, is_slouching, confidence):
        """
        Draw the M/V shape geometry directly on the frame so you can
        SEE what the algorithm is measuring in real time.
        """
        if not all(n in kp for n in [
            "left_eye", "right_eye", "nose",
            "left_ear", "right_ear", "mouth_left", "mouth_right",
            "left_shoulder", "right_shoulder"
        ]):
            return

        c_good  = (0, 220, 80)
        c_bad   = (0, 0, 220)
        color   = c_bad if is_slouching else c_good

        def px(name):
            k = kp[name]
            return (int(k.x * w), int(k.y * h))

        le   = px("left_eye")
        re   = px("right_eye")
        ns   = px("nose")
        lear = px("left_ear")
        rear = px("right_ear")
        lm   = px("mouth_left")
        rm   = px("mouth_right")
        ls   = px("left_shoulder")
        rs   = px("right_shoulder")

        sh_mid  = ((ls[0]+rs[0])//2, (ls[1]+rs[1])//2)
        mth_mid = ((lm[0]+rm[0])//2, (lm[1]+rm[1])//2)

        # Draw M/V shape: ear → eye → nose → eye → ear
        pts = [lear, le, ns, re, rear]
        for i in range(len(pts)-1):
            cv2.line(frame, pts[i], pts[i+1], color, 2)

        # Draw mouth line
        cv2.line(frame, lm, rm, color, 2)

        # Draw vertical gap line: mouth to shoulder level
        cv2.line(frame, mth_mid, (mth_mid[0], sh_mid[1]), color, 1)

        # Draw shoulder line
        cv2.line(frame, ls, rs, color, 2)

        # Highlight key points
        for pt in [le, re, ns, lm, rm]:
            cv2.circle(frame, pt, 4, color, -1)

        # Label the shape type
        if self._baseline.locked:
            shape = "V-SHAPE" if is_slouching else "M-SHAPE"
            cv2.putText(frame, shape, (w-110, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

    def _draw_status(self, frame, is_slouching, confidence, m1, m2, m3, w, h):
        color = (0, 0, 180) if is_slouching else (0, 140, 0)
        label = f"SLOUCH  {confidence:.0%}" if is_slouching else "GOOD POSTURE"
        ov = frame.copy()
        cv2.rectangle(ov, (0, 0), (w, 42), color, -1)
        cv2.addWeighted(ov, 0.55, frame, 0.45, 0, frame)
        cv2.putText(frame, label, (10, 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255, 255, 255), 2)

        if not self._baseline.locked:
            done = len(self._state.c1)
            txt = f"Calibrating {done}/{AUTO_CALIB_FRAMES}  sit straight & still"
            cv2.putText(frame, txt, (10, h-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 165, 255), 1)
        else:
            cv2.putText(frame, "CALIBRATED", (10, h-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 220, 100), 1)
            if m3 is not None:
                b = self._baseline
                lines = [
                    f"V-depth:  {m1:.3f}  base:{b.v_depth:.3f}",
                    f"U-width:  {m2:.2f}  base:{b.u_width_ratio:.2f}",
                    f"Mouth-Sh: {m3:.3f}  base:{b.mouth_sh_gap:.3f}",
                ]
                for i, line in enumerate(lines):
                    c = (0, 0, 220) if is_slouching else (0, 180, 80)
                    cv2.putText(frame, line, (10, h-90+i*26),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.44, c, 1)
