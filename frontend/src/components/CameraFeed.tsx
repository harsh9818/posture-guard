import { RefObject } from 'react'
import type { PostureResult, SessionStatus } from '../utils/types'
import styles from './CameraFeed.module.css'

interface Props {
  videoRef: RefObject<HTMLVideoElement>
  canvasRef: RefObject<HTMLCanvasElement>
  result: PostureResult | null
  status: SessionStatus
}

export default function CameraFeed({ videoRef, canvasRef, result, status }: Props) {
  const isActive = status === 'connected'

  return (
    <div className={`${styles.wrap} ${result?.is_slouching ? styles.slouching : ''}`}>
      {/* Live video (hidden when showing annotated overlay) */}
      <video
        ref={videoRef}
        className={styles.video}
        autoPlay
        playsInline
        muted
        style={{ opacity: result?.annotated_frame_b64 ? 0 : 1 }}
      />

      {/* Annotated frame from backend (skeleton overlay) */}
      {result?.annotated_frame_b64 && (
        <img
          className={styles.overlay}
          src={`data:image/jpeg;base64,${result.annotated_frame_b64}`}
          alt="Annotated posture feed"
        />
      )}

      {/* Idle / connecting placeholder */}
      {!isActive && (
        <div className={styles.placeholder}>
          {status === 'connecting' && (
            <div className={styles.spinner} aria-label="Connecting…" />
          )}
          {status === 'idle' && (
            <div className={styles.idleMsg}>
              <CameraIcon />
              <p>Camera preview will appear here</p>
              <p className={styles.hint}>Click <strong>Start session</strong> to begin monitoring</p>
            </div>
          )}
          {status === 'error' && (
            <div className={styles.idleMsg}>
              <ErrorIcon />
              <p>Connection failed</p>
              <p className={styles.hint}>Check camera permissions and that the backend is running</p>
            </div>
          )}
          {status === 'disconnected' && (
            <div className={styles.idleMsg}>
              <CameraIcon />
              <p>Session ended</p>
            </div>
          )}
        </div>
      )}

      {/* Slouch pulse border */}
      {result?.is_slouching && <div className={styles.pulseRing} aria-hidden="true" />}

      {/* Hidden canvas used for frame capture */}
      <canvas ref={canvasRef} style={{ display: 'none' }} />
    </div>
  )
}

function CameraIcon() {
  return (
    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="var(--text-hint)" strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M23 19a2 2 0 01-2 2H3a2 2 0 01-2-2V8a2 2 0 012-2h4l2-3h6l2 3h4a2 2 0 012 2z"/>
      <circle cx="12" cy="13" r="4"/>
    </svg>
  )
}

function ErrorIcon() {
  return (
    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="var(--warn)" strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10"/>
      <line x1="12" y1="8" x2="12" y2="12"/>
      <line x1="12" y1="16" x2="12.01" y2="16"/>
    </svg>
  )
}
