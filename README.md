# PostureGuard 🧍‍♂️

Real-time posture monitoring using your webcam — built with FastAPI + OpenCV + MediaPipe + React.

When the camera detects you slouching (ear–shoulder–hip angle drops below threshold), it fires an audio beep, an on-screen alert, and an optional browser notification.

---

## Architecture

```
posture-guard/
├── backend/           FastAPI + OpenCV + MediaPipe (Python 3.11)
│   ├── app/
│   │   ├── main.py                  App entry point
│   │   ├── core/config.py           Settings via pydantic-settings
│   │   ├── api/router.py            WebSocket + REST endpoints
│   │   ├── services/
│   │   │   ├── posture_service.py   OpenCV / MediaPipe analysis
│   │   │   └── session_manager.py  Per-client session state
│   │   └── models/schemas.py        Pydantic response models
│   ├── tests/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
│
├── frontend/          React 18 + TypeScript + Vite
│   ├── src/
│   │   ├── hooks/usePostureSession.ts   WebSocket + webcam lifecycle
│   │   ├── components/                  CameraFeed, PostureIndicator, etc.
│   │   ├── pages/Dashboard.tsx
│   │   └── styles/global.css
│   ├── Dockerfile
│   ├── nginx.conf
│   └── vite.config.ts
│
├── docker-compose.yml
└── .github/workflows/ci.yml
```

**Data flow:**
1. Browser captures a JPEG frame from the webcam every ~167ms (6 FPS).
2. Frame is sent as a binary blob over a WebSocket.
3. Backend decodes the frame, runs MediaPipe Pose, computes the ear–shoulder–hip angle.
4. A JSON response (keypoints, angle, is_slouching, alert, annotated_frame_b64) is sent back.
5. Frontend renders the annotated frame and fires alerts as needed.

---

## Quick Start (local dev)

### Prerequisites
- Python ≥ 3.11
- Node.js ≥ 20
- A webcam

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173

---

## Docker (production)

```bash
docker compose up --build
```

App: http://localhost  
API: http://localhost/api  
Health: http://localhost/health

---

## Configuration

Edit `backend/.env` to tune the posture engine:

| Variable | Default | Description |
|---|---|---|
| `SLOUCH_ANGLE_THRESHOLD` | `160.0` | Ear–shoulder–hip angle below which slouch is flagged (degrees) |
| `SLOUCH_GRACE_PERIOD_SEC` | `3.0` | Seconds before grace period expires and alert fires |
| `ALERT_COOLDOWN_SEC` | `30.0` | Minimum seconds between repeated alerts |
| `MEDIAPIPE_MODEL_COMPLEXITY` | `1` | 0=fast/lite, 1=balanced, 2=accurate |

**Calibration:** Click the **Calibrate** button while sitting in your ideal posture. This stores your shoulder baseline so the algorithm adapts to your body.

---

## How slouch detection works

MediaPipe Pose gives us 33 landmarks. PostureGuard uses three:

```
  👂  ← ear
   \
    \   ← ear–shoulder–hip angle (should be ~170°+)
     🫱 ← shoulder
     |
     |
     🩲 ← hip
```

Two metrics are checked independently:

1. **Ear–shoulder–hip angle** — drops below `SLOUCH_ANGLE_THRESHOLD` when the upper back rounds.
2. **Head-forward ratio** — horizontal distance of ear vs shoulder, catches forward head posture.

Either metric triggering counts as a slouch. Alerts respect a **grace period** (avoids false positives from momentary movement) and a **cooldown** (avoids nagging).

---

## Tests

```bash
cd backend
pytest tests/ -v
```

---

## Deploying to the cloud

The project is fully containerised. Deploy to any platform that supports Docker Compose:

- **Railway / Render:** push the repo, configure `CORS_ORIGINS` env var to your frontend URL.
- **EC2 / DigitalOcean droplet:** clone repo, run `docker compose up -d --build`.
- **Fly.io:** use `fly launch` in each service directory with the provided Dockerfiles.

Set `CORS_ORIGINS=https://yourdomain.com` in the backend environment.

---

## License

MIT — see LICENSE.
