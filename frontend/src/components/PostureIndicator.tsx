import type { PostureResult, SessionStatus } from '../utils/types'
import styles from './PostureIndicator.module.css'

interface Props {
  result: PostureResult | null
  status: SessionStatus
}

export default function PostureIndicator({ result, status }: Props) {
  const angle = result?.ear_shoulder_hip_angle ?? null
  const isSlouching = result?.is_slouching ?? false
  const confidence = result?.slouch_confidence ?? 0
  const isActive = status === 'connected'

  // Gauge: 0–180°, threshold at ~160°
  const MAX_ANGLE = 180
  const THRESHOLD = 160
  const pct = angle !== null ? Math.min(100, (angle / MAX_ANGLE) * 100) : 0

  const statusLabel = !isActive
    ? 'Not monitoring'
    : angle === null
    ? 'No person detected'
    : isSlouching
    ? 'Slouch detected!'
    : 'Good posture ✓'

  const statusColor = !isActive || angle === null
    ? 'var(--text-hint)'
    : isSlouching
    ? 'var(--warn)'
    : 'var(--accent)'

  return (
    <div className={`${styles.card} ${isSlouching && isActive ? styles.bad : ''}`}>
      <h2 className={styles.title}>Posture Status</h2>

      {/* Big status label */}
      <div className={styles.status} style={{ color: statusColor }}>
        {statusLabel}
      </div>

      {/* Angle gauge */}
      <div className={styles.gaugeWrap} role="img" aria-label={`Ear-shoulder-hip angle: ${angle?.toFixed(0) ?? 'unknown'} degrees`}>
        <div className={styles.gaugeTrack}>
          <div
            className={styles.gaugeFill}
            style={{
              width: `${pct}%`,
              background: isSlouching && angle !== null
                ? 'linear-gradient(90deg, var(--warn-dim), var(--warn))'
                : 'linear-gradient(90deg, var(--accent-dim), var(--accent))',
            }}
          />
          {/* Threshold marker */}
          <div
            className={styles.thresholdLine}
            style={{ left: `${(THRESHOLD / MAX_ANGLE) * 100}%` }}
            title={`Threshold: ${THRESHOLD}°`}
          />
        </div>
        <div className={styles.gaugeLabels}>
          <span>0°</span>
          <span className={styles.currentAngle}>{angle !== null ? `${angle.toFixed(0)}°` : '—'}</span>
          <span>180°</span>
        </div>
      </div>

      {/* Slouch confidence bar */}
      {isSlouching && isActive && (
        <div className={styles.confWrap}>
          <span className={styles.confLabel}>Slouch severity</span>
          <div className={styles.confTrack}>
            <div
              className={styles.confFill}
              style={{ width: `${confidence * 100}%` }}
            />
          </div>
          <span className={styles.confPct}>{Math.round(confidence * 100)}%</span>
        </div>
      )}

      {/* Metrics row */}
      <div className={styles.metrics}>
        <Metric label="Angle" value={angle !== null ? `${angle.toFixed(1)}°` : '—'} />
        <Metric label="Shoulder tilt" value={result?.shoulder_tilt_deg !== null && result?.shoulder_tilt_deg !== undefined ? `${result.shoulder_tilt_deg.toFixed(1)}°` : '—'} />
        <Metric label="Head forward" value={result?.head_forward_ratio !== null && result?.head_forward_ratio !== undefined ? `${(result.head_forward_ratio * 100).toFixed(0)}%` : '—'} />
      </div>
    </div>
  )
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className={styles.metric}>
      <span className={styles.metricValue}>{value}</span>
      <span className={styles.metricLabel}>{label}</span>
    </div>
  )
}
