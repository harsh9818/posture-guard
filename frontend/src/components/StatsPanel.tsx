import type { PostureStats, SessionStatus } from '../utils/types'
import styles from './StatsPanel.module.css'

interface Props {
  stats: PostureStats
  status: SessionStatus
}

function formatDuration(ms: number): string {
  const s = Math.floor(ms / 1000)
  const m = Math.floor(s / 60)
  const h = Math.floor(m / 60)
  if (h > 0) return `${h}h ${m % 60}m`
  if (m > 0) return `${m}m ${s % 60}s`
  return `${s}s`
}

function formatStreak(s: number): string {
  if (s < 60) return `${s}s`
  return `${Math.floor(s / 60)}m ${s % 60}s`
}

export default function StatsPanel({ stats, status }: Props) {
  const isActive = status === 'connected'
  const sessionDuration = stats.sessionStartTime ? Date.now() - stats.sessionStartTime : 0
  const goodPct = stats.totalFrames > 0
    ? Math.round(((stats.totalFrames - stats.slouchFrames) / stats.totalFrames) * 100)
    : 0

  return (
    <div className={styles.card}>
      <h2 className={styles.title}>Session Stats</h2>

      {!isActive && stats.totalFrames === 0 ? (
        <p className={styles.empty}>Start a session to see your stats.</p>
      ) : (
        <>
          {/* Good posture ring */}
          <div className={styles.ringWrap}>
            <svg width="96" height="96" viewBox="0 0 96 96" aria-label={`Good posture ${goodPct}%`}>
              <circle cx="48" cy="48" r="38" fill="none" stroke="var(--bg-elevated)" strokeWidth="7"/>
              <circle
                cx="48" cy="48" r="38"
                fill="none"
                stroke={goodPct >= 70 ? 'var(--accent)' : goodPct >= 40 ? '#f5c518' : 'var(--warn)'}
                strokeWidth="7"
                strokeLinecap="round"
                strokeDasharray={`${2 * Math.PI * 38}`}
                strokeDashoffset={`${2 * Math.PI * 38 * (1 - goodPct / 100)}`}
                style={{ transform: 'rotate(-90deg)', transformOrigin: '48px 48px', transition: 'stroke-dashoffset 0.5s var(--ease), stroke 0.3s' }}
              />
              <text x="48" y="46" textAnchor="middle" dominantBaseline="central"
                    style={{ fontFamily: 'var(--font-mono)', fontSize: 20, fontWeight: 600, fill: 'var(--text-primary)' }}>
                {goodPct}%
              </text>
              <text x="48" y="64" textAnchor="middle"
                    style={{ fontFamily: 'var(--font-sans)', fontSize: 9, fill: 'var(--text-hint)', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
                good posture
              </text>
            </svg>
          </div>

          <div className={styles.grid}>
            <Stat label="Session time"     value={isActive ? formatDuration(sessionDuration) : '—'} />
            <Stat label="Good streak"      value={formatStreak(stats.currentStreak)} accent />
            <Stat label="Alerts fired"     value={String(stats.alertsFired)} warn={stats.alertsFired > 3} />
            <Stat label="Frames analysed" value={String(stats.totalFrames)} />
          </div>
        </>
      )}
    </div>
  )
}

function Stat({ label, value, accent, warn }: { label: string; value: string; accent?: boolean; warn?: boolean }) {
  const color = warn ? 'var(--warn)' : accent ? 'var(--accent)' : 'var(--text-primary)'
  return (
    <div className={styles.stat}>
      <span className={styles.statValue} style={{ color }}>{value}</span>
      <span className={styles.statLabel}>{label}</span>
    </div>
  )
}
