import type { SessionStatus } from '../utils/types'
import styles from './ControlBar.module.css'

interface Props {
  status: SessionStatus
  audioEnabled: boolean
  notificationsEnabled: boolean
  onStart: () => void
  onStop: () => void
  onCalibrate: () => void
  onToggleAudio: () => void
  onRequestNotifications: () => void
  error: string | null
}

export default function ControlBar({
  status,
  audioEnabled,
  notificationsEnabled,
  onStart,
  onStop,
  onCalibrate,
  onToggleAudio,
  onRequestNotifications,
  error,
}: Props) {
  const isConnected = status === 'connected'
  const isConnecting = status === 'connecting'

  return (
    <div className={styles.bar}>
      {/* Primary CTA */}
      {isConnected ? (
        <button className={`${styles.btn} ${styles.stop}`} onClick={onStop}>
          <StopIcon />
          Stop session
        </button>
      ) : (
        <button
          className={`${styles.btn} ${styles.start}`}
          onClick={onStart}
          disabled={isConnecting}
        >
          {isConnecting ? <SpinnerIcon /> : <PlayIcon />}
          {isConnecting ? 'Connecting…' : 'Start session'}
        </button>
      )}

      {/* Calibrate — only during active session */}
      <button
        className={`${styles.btn} ${styles.secondary}`}
        onClick={onCalibrate}
        disabled={!isConnected}
        title="Sit straight and click to calibrate your baseline posture"
      >
        <CalibrateIcon />
        Calibrate
      </button>

      {/* Audio toggle */}
      <button
        className={`${styles.btn} ${styles.icon} ${audioEnabled ? styles.active : ''}`}
        onClick={onToggleAudio}
        title={audioEnabled ? 'Mute audio alerts' : 'Unmute audio alerts'}
        aria-pressed={audioEnabled}
      >
        {audioEnabled ? <SoundOnIcon /> : <SoundOffIcon />}
      </button>

      {/* Notifications */}
      <button
        className={`${styles.btn} ${styles.icon} ${notificationsEnabled ? styles.active : ''}`}
        onClick={onRequestNotifications}
        title="Enable browser notifications for slouch alerts"
        aria-pressed={notificationsEnabled}
      >
        <BellIcon />
      </button>

      {/* Error message */}
      {error && (
        <span className={styles.error} role="alert">{error}</span>
      )}
    </div>
  )
}

// ── Inline SVG icons ─────────────────────────────────────────────────────────

const PlayIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
    <path d="M5 3l14 9-14 9V3z"/>
  </svg>
)

const StopIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
    <rect x="4" y="4" width="16" height="16" rx="2"/>
  </svg>
)

const SpinnerIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" aria-hidden="true" className={styles.spin}>
    <path d="M12 2a10 10 0 0 1 0 20A10 10 0 0 1 12 2z" opacity="0.2"/>
    <path d="M12 2a10 10 0 0 1 10 10"/>
  </svg>
)

const CalibrateIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
    <circle cx="12" cy="12" r="3"/>
    <path d="M12 2v4M12 18v4M2 12h4M18 12h4"/>
  </svg>
)

const SoundOnIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
    <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>
    <path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>
    <path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>
  </svg>
)

const SoundOffIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
    <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>
    <line x1="23" y1="9" x2="17" y2="15"/>
    <line x1="17" y1="9" x2="23" y2="15"/>
  </svg>
)

const BellIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
    <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/>
    <path d="M13.73 21a2 2 0 0 1-3.46 0"/>
  </svg>
)
