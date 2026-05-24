import styles from './AlertBanner.module.css'

interface Props {
  confidence: number
}

export default function AlertBanner({ confidence }: Props) {
  const label = confidence > 0.66
    ? '🚨 Severe slouch detected — sit up straight!'
    : confidence > 0.33
    ? '⚠️  Slouching detected — adjust your posture'
    : '💡 Gentle reminder — check your posture'

  return (
    <div
      className={`${styles.banner} ${confidence > 0.66 ? styles.severe : ''}`}
      role="alert"
      aria-live="assertive"
    >
      <span className={styles.label}>{label}</span>
      <span className={styles.hint}>Ear–shoulder–hip angle is below threshold</span>
    </div>
  )
}
