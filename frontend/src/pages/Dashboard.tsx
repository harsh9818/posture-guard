import { usePostureSession } from '../hooks/usePostureSession'
import CameraFeed from '../components/CameraFeed'
import PostureIndicator from '../components/PostureIndicator'
import StatsPanel from '../components/StatsPanel'
import ControlBar from '../components/ControlBar'
import AlertBanner from '../components/AlertBanner'
import Header from '../components/Header'
import styles from './Dashboard.module.css'

export default function Dashboard() {
  const session = usePostureSession()

  return (
    <div className={styles.root}>
      <Header />

      {/* Full-width alert banner (only visible when slouching) */}
      {session.result?.is_slouching && (
        <AlertBanner confidence={session.result.slouch_confidence} />
      )}

      <main className={styles.main}>
        {/* Left column: camera */}
        <section className={styles.camera}>
          <CameraFeed
            videoRef={session.videoRef}
            canvasRef={session.canvasRef}
            result={session.result}
            status={session.status}
          />
          <ControlBar
            status={session.status}
            audioEnabled={session.audioEnabled}
            notificationsEnabled={session.notificationsEnabled}
            onStart={session.start}
            onStop={session.stop}
            onCalibrate={session.calibrate}
            onToggleAudio={session.toggleAudio}
            onRequestNotifications={session.requestNotifications}
            error={session.error}
          />
        </section>

        {/* Right column: posture + stats */}
        <section className={styles.sidebar}>
          <PostureIndicator result={session.result} status={session.status} />
          <StatsPanel stats={session.stats} status={session.status} />
        </section>
      </main>
    </div>
  )
}
