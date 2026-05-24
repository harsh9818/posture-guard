# Deploying PostureGuard to GitHub & the Cloud

## Step 1 — Push to GitHub

```bash
# From the posture-guard/ root directory
git init
git add .
git commit -m "feat: initial PostureGuard production release"

# Create a new repo on GitHub (github.com → New repository → posture-guard)
git remote add origin https://github.com/YOUR_USERNAME/posture-guard.git
git branch -M main
git push -u origin main
```

The GitHub Actions workflow (`.github/workflows/ci.yml`) will automatically:
- Run backend pytest on every push
- Type-check and build the frontend
- Build Docker images on merges to main

---

## Step 2 — Deploy (choose one)

### Option A — Railway (easiest, free tier)
1. Go to https://railway.app → New Project → Deploy from GitHub repo
2. Add two services: **backend** (root: `backend/`) and **frontend** (root: `frontend/`)
3. Set environment variable on the backend service:
   ```
   CORS_ORIGINS=https://your-frontend.railway.app
   ```
4. Set environment variable on the frontend service (build arg):
   ```
   VITE_API_URL=https://your-backend.railway.app
   ```

### Option B — Render (free tier available)
1. New Web Service → Connect GitHub → Root: `backend/`
2. Build command: `pip install -r requirements.txt`
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. New Static Site → Root: `frontend/` → Build: `npm ci && npm run build` → Publish: `dist/`
5. Add a Render rewrite rule: `/* → /index.html` (200 status)

### Option C — VPS (DigitalOcean / EC2 / Hetzner)
```bash
# On the server
git clone https://github.com/YOUR_USERNAME/posture-guard.git
cd posture-guard
# Edit backend/.env: set CORS_ORIGINS to your domain
docker compose up -d --build
```
Point your domain's A record to the server IP. Add nginx/Caddy on the host for HTTPS.

### Option D — Docker Hub (for team sharing)
```bash
docker build -t yourname/postureguard-backend:latest ./backend
docker build -t yourname/postureguard-frontend:latest ./frontend
docker push yourname/postureguard-backend:latest
docker push yourname/postureguard-frontend:latest
```

---

## Environment Variables Reference

| Service | Variable | Example |
|---|---|---|
| backend | `CORS_ORIGINS` | `https://postureguard.yourdomain.com` |
| backend | `SLOUCH_ANGLE_THRESHOLD` | `160.0` |
| backend | `ALERT_COOLDOWN_SEC` | `30.0` |
| frontend (build-time) | `VITE_API_URL` | *(leave blank if using nginx proxy)* |

---

## HTTPS + WebSockets note

WebSockets over HTTPS require `wss://` (not `ws://`). The frontend hook
(`usePostureSession.ts`) automatically selects `wss://` when the page is served
over HTTPS — no config needed.

Make sure your reverse proxy (nginx / Caddy / Railway) forwards the `Upgrade`
header correctly. The provided `nginx.conf` does this out of the box.
