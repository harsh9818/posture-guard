/**
 * usePostureSession — WebSocket + webcam lifecycle hook
 * Connects directly to backend on port 8000 (bypasses Vite proxy for WS)
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import type { PostureResult, PostureStats, SessionStatus } from '../utils/types'

const TARGET_FPS = 6
const FRAME_INTERVAL_MS = 1000 / TARGET_FPS
const BACKEND_URL = 'http://localhost:8000'
const WS_URL = 'ws://localhost:8000'

function generateSessionId(): string {
  return `pg-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

export function usePostureSession() {
  const videoRef   = useRef<HTMLVideoElement>(null)
  const canvasRef  = useRef<HTMLCanvasElement>(null)
  const wsRef      = useRef<WebSocket | null>(null)
  const sessionId  = useRef<string>(generateSessionId())
  const captureRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const streakRef  = useRef<ReturnType<typeof setInterval> | null>(null)
  const streamRef  = useRef<MediaStream | null>(null)
  const audioRef   = useRef<HTMLAudioElement | null>(null)
  const streakSec  = useRef(0)

  const [status,   setStatus]   = useState<SessionStatus>('idle')
  const [result,   setResult]   = useState<PostureResult | null>(null)
  const [error,    setError]    = useState<string | null>(null)
  const [audioEnabled, setAudioEnabled] = useState(true)
  const [notificationsEnabled, setNotificationsEnabled] = useState(false)
  const [audioLoaded, setAudioLoaded] = useState(false)
  const [stats, setStats] = useState<PostureStats>({
    totalFrames: 0,
    slouchFrames: 0,
    alertsFired: 0,
    sessionStartTime: null,
    currentStreak: 0,
  })

  // ── Load audio file from backend ─────────────────────────────────────────
  const loadAudio = useCallback(async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/alert-audio`)
      if (!res.ok) {
        console.warn('No custom audio file — will use beep fallback.')
        return
      }
      const blob = await res.blob()
      const url  = URL.createObjectURL(blob)
      const audio = new Audio(url)
      audio.volume = 0.85
      audioRef.current = audio
      setAudioLoaded(true)
      console.log('Alert audio loaded!')
    } catch {
      console.warn('Could not load alert audio — using beep fallback.')
    }
  }, [])

  useEffect(() => { loadAudio() }, [loadAudio])

  // ── Fallback beep ─────────────────────────────────────────────────────────
  const playBeep = useCallback(() => {
    try {
      const ctx  = new (window.AudioContext || (window as any).webkitAudioContext)()
      const osc  = ctx.createOscillator()
      const gain = ctx.createGain()
      osc.connect(gain)
      gain.connect(ctx.destination)
      osc.frequency.value = 660
      osc.type = 'sine'
      gain.gain.setValueAtTime(0.35, ctx.currentTime)
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.6)
      osc.start(ctx.currentTime)
      osc.stop(ctx.currentTime + 0.6)
      osc.onended = () => ctx.close()
    } catch { /* silent fail */ }
  }, [])

  // ── Fire alert ────────────────────────────────────────────────────────────
  const fireAlert = useCallback(() => {
    if (!audioEnabled) return
    if (audioRef.current && audioLoaded) {
      audioRef.current.currentTime = 0
      audioRef.current.play().catch(() => playBeep())
    } else {
      playBeep()
    }
    if (notificationsEnabled && document.visibilityState === 'hidden') {
      new Notification('PostureGuard', {
        body: "Seedha baith! Jhukne wala nahi hoon main!",
        icon: '/favicon.svg',
      })
    }
  }, [audioEnabled, audioLoaded, notificationsEnabled, playBeep])

  const requestNotifications = useCallback(async () => {
    if ('Notification' in window) {
      const p = await Notification.requestPermission()
      setNotificationsEnabled(p === 'granted')
      return p === 'granted'
    }
    return false
  }, [])

  // ── Capture frame ─────────────────────────────────────────────────────────
  const captureAndSend = useCallback(() => {
    const video  = videoRef.current
    const canvas = canvasRef.current
    const ws     = wsRef.current
    if (!video || !canvas || !ws || ws.readyState !== WebSocket.OPEN) return
    if (video.readyState < 2) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    canvas.width  = video.videoWidth  || 640
    canvas.height = video.videoHeight || 480
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
    canvas.toBlob(blob => {
      if (blob && ws.readyState === WebSocket.OPEN) ws.send(blob)
    }, 'image/jpeg', 0.72)
  }, [])

  // ── Start ─────────────────────────────────────────────────────────────────
  const start = useCallback(async () => {
    setError(null)
    setStatus('connecting')

    // Camera
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' },
        audio: false,
      })
      streamRef.current = stream
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        await videoRef.current.play()
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Camera permission denied.')
      setStatus('error')
      return
    }

    // WebSocket — connect DIRECTLY to backend port 8000 (not through Vite proxy)
    const ws = new WebSocket(`${WS_URL}/api/ws/${sessionId.current}`)
    wsRef.current = ws

    ws.onopen = () => {
      setStatus('connected')
      setStats(s => ({ ...s, sessionStartTime: Date.now() }))
      captureRef.current = setInterval(captureAndSend, FRAME_INTERVAL_MS)
      streakRef.current  = setInterval(() => {
        setStats(s => ({ ...s, currentStreak: streakSec.current }))
      }, 1000)
    }

    ws.onmessage = (evt) => {
      try {
        const data: PostureResult = JSON.parse(evt.data)
        setResult(data)
        setStats(s => ({
          ...s,
          totalFrames:  s.totalFrames  + 1,
          slouchFrames: s.slouchFrames + (data.is_slouching ? 1 : 0),
          alertsFired:  s.alertsFired  + (data.alert ? 1 : 0),
        }))
        if (data.is_slouching) { streakSec.current = 0 }
        else { streakSec.current += Math.round(FRAME_INTERVAL_MS / 1000) }
        if (data.alert) fireAlert()
      } catch { /* malformed JSON */ }
    }

    ws.onerror = () => {
      setError('WebSocket error. Is the backend running on port 8000?')
      setStatus('error')
    }

    ws.onclose = (evt) => {
      console.log('WS closed:', evt.code, evt.reason)
      clearInterval(captureRef.current!)
      clearInterval(streakRef.current!)
      if (evt.code !== 1000) {
        setStatus('error')
        setError(`Connection closed (code ${evt.code}). Restart the backend and try again.`)
      }
    }
  }, [captureAndSend, fireAlert])

  // ── Stop ──────────────────────────────────────────────────────────────────
  const stop = useCallback(() => {
    clearInterval(captureRef.current!)
    clearInterval(streakRef.current!)
    wsRef.current?.close(1000, 'user stopped')
    streamRef.current?.getTracks().forEach(t => t.stop())
    if (videoRef.current) videoRef.current.srcObject = null
    setStatus('idle')
    setResult(null)
    streakSec.current = 0
  }, [])

  // ── Calibrate ─────────────────────────────────────────────────────────────
  const calibrate = useCallback(async () => {
    const video  = videoRef.current
    const canvas = canvasRef.current
    if (!video || !canvas || status !== 'connected') return
    const ctx = canvas.getContext('2d')!
    canvas.width  = video.videoWidth  || 640
    canvas.height = video.videoHeight || 480
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
    const blob: Blob = await new Promise(r => canvas.toBlob(b => r(b!), 'image/jpeg', 0.85))
    const fd = new FormData()
    fd.append('frame', blob, 'calibrate.jpg')
    try {
      await fetch(`${BACKEND_URL}/api/calibrate/${sessionId.current}`, { method: 'POST', body: fd })
    } catch (e) { console.warn('Calibration failed:', e) }
  }, [status])

  useEffect(() => () => stop(), [stop])

  return {
    videoRef, canvasRef, result, status, error, stats,
    audioEnabled, audioLoaded, notificationsEnabled,
    start, stop, calibrate, requestNotifications,
    toggleAudio: () => setAudioEnabled(v => !v),
  }
}
