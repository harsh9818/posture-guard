import styles from './Header.module.css'

export default function Header() {
  return (
    <header className={styles.header}>
      <div className={styles.brand}>
        <svg width="28" height="28" viewBox="0 0 28 28" fill="none" aria-hidden="true">
          <rect width="28" height="28" rx="8" fill="var(--accent)" fillOpacity="0.15"/>
          <path d="M14 6C14 6 9 9 9 14.5C9 17.5 11.5 20 14 20C16.5 20 19 17.5 19 14.5C19 9 14 6 14 6Z"
                stroke="var(--accent)" strokeWidth="1.5" fill="none" strokeLinejoin="round"/>
          <circle cx="14" cy="14.5" r="2.5" fill="var(--accent)"/>
          <line x1="14" y1="20" x2="14" y2="23" stroke="var(--accent)" strokeWidth="1.5" strokeLinecap="round"/>
          <line x1="10" y1="22" x2="18" y2="22" stroke="var(--accent)" strokeWidth="1.5" strokeLinecap="round"/>
        </svg>
        <span className={styles.name}>PostureGuard</span>
        <span className={styles.tag}>v1.0</span>
      </div>
      <p className={styles.tagline}>Real-time posture monitoring — sit tall, stay sharp.</p>
    </header>
  )
}
