export interface Keypoint {
  x: number
  y: number
  visibility: number
}

export interface PostureResult {
  keypoints: Record<string, Keypoint>
  ear_shoulder_hip_angle: number | null
  shoulder_tilt_deg: number | null
  head_forward_ratio: number | null
  neck_inclination: number | null
  shoulder_elevation: number | null
  is_slouching: boolean
  slouch_confidence: number
  alert: boolean
  calibrated: boolean
  annotated_frame_b64: string
}

export type SessionStatus = 'idle' | 'connecting' | 'connected' | 'error' | 'disconnected'

export interface PostureStats {
  totalFrames: number
  slouchFrames: number
  alertsFired: number
  sessionStartTime: number | null
  currentStreak: number
}
