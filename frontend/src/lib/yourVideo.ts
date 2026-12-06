/** The "Your video" tab: turns the user's keypoints file and /api/predict's answer into what the player draws. */
import classifierCheck from '../data/classifier_check.json'
import type { FramePredictions } from '../api/types'
import { MAX_FILE_BYTES } from './fileChecks'
import { frameAt, type Point, type VideoPredictions } from './videoDemo'

export const yourVideoEnabled =
  import.meta.env.VITE_YOUR_VIDEO_ENABLED === 'true' ||
  (import.meta.env.DEV && import.meta.env.VITE_YOUR_VIDEO_ENABLED !== 'false')

/** The pose-derived factor the video demo and the other-lab check use (behavior_groups/classifier_check.py). */
export const SCALE_1024X768 = classifierCheck.protocol.scale_factor

const PARTS = ['nose', 'ear_left', 'ear_right', 'neck', 'hip_left', 'hip_right', 'tail_base']

type Json = Record<string, unknown>
const isObject = (value: unknown): value is Json => typeof value === 'object' && value !== null && !Array.isArray(value)

export interface KeypointsUpload {
  readonly frameRate: number
  readonly frames: readonly unknown[]
  readonly raw: Json
}

export const readText = (file: Blob) =>
  new Promise<string>((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result))
    reader.onerror = () => reject(new Error('Could not read the file.'))
    reader.readAsText(file)
  })

export async function readKeypoints(file: File): Promise<KeypointsUpload> {
  let raw: unknown
  try {
    raw = JSON.parse(await readText(file))
  } catch {
    throw new Error('Wrong format: this file is not valid JSON. Choose a keypoints JSON file (write missing points as null).')
  }
  if (!isObject(raw) || !Array.isArray(raw.frames)) {
    throw new Error('Wrong format: this JSON has no "frames" list, so it is not a keypoints file.')
  }
  return { raw, frames: raw.frames, frameRate: typeof raw.frame_rate === 'number' ? raw.frame_rate : 30 }
}

/**
 * The file to send to /api/predict with every coordinate multiplied by the scale factor. Anything that is not a
 * number (a null point, a malformed entry) is passed through so the backend still reports it.
 */
export function scaledFile(upload: KeypointsUpload, name: string): File {
  const scale = (v: unknown) => (typeof v === 'number' ? Math.round(v * SCALE_1024X768 * 100) / 100 : v)
  const frames = upload.frames.map((frame) => {
    if (!isObject(frame) || !Array.isArray(frame.mice)) return frame
    const mice = frame.mice.map((mouse: unknown) => {
      if (!isObject(mouse)) return mouse
      return Object.fromEntries(Object.entries(mouse).map(([key, pt]) => [key, Array.isArray(pt) ? pt.map(scale) : pt]))
    })
    return { ...frame, mice }
  })
  const file = new File([JSON.stringify({ ...upload.raw, frames })], name, { type: 'application/json' })
  if (file.size > MAX_FILE_BYTES) {
    throw new Error('File too large: after rescaling it is over the 4 MB limit. Trim the clip.')
  }
  return file
}

/**
 * Player data on the keypoints file's own clock. Predictions are on the 30 Hz clock, so each input frame takes
 * the prediction at its own time. Keypoints are the unscaled ones, to line up with the video.
 */
export function toPlayerData(
  upload: KeypointsUpload,
  predictions: FramePredictions,
  size: { readonly width: number; readonly height: number },
): VideoPredictions {
  const { frameRate } = upload
  const rows = upload.frames.map((_, i) => {
    // The backend does not resample rates within 1% of 30, so rows then match input frames one to one.
    const time = Math.abs(frameRate - 30) <= 0.3 ? i / 30 : i / frameRate
    return predictions.probabilities[frameAt(time, predictions.frame_rate, predictions.probabilities.length)]
  })
  const labels = rows.map((row) => row.indexOf(Math.max(...row)))
  const keypoints = upload.frames.map((frame) => {
    const mice = isObject(frame) && Array.isArray(frame.mice) ? (frame.mice as unknown[]) : []
    return mice.map((mouse) =>
      PARTS.map((part) => (isObject(mouse) ? mouse[part] : null)).filter(
        (pt): pt is Point => Array.isArray(pt) && typeof pt[0] === 'number' && typeof pt[1] === 'number',
      ),
    )
  })
  return {
    video_id: 'your-video',
    condition: '',
    fps: frameRate,
    ...size,
    n_frames: upload.frames.length,
    mice: ['resident', 'intruder'],
    body_parts: PARTS,
    behaviors: predictions.classes,
    labels,
    confidence: rows.map((row, i) => row[labels[i]]),
    probabilities: rows,
    keypoints,
  }
}

/** A plain-language lead for the API's errors; the server's own detail is kept because it names the place. */
export function plainError(message: string): string {
  const detail = message.replace(/^Backend returned \d+: /, '')
  const lead = /only [\d.]+ s/.test(detail)
    ? 'The recording is too short.'
    : /frames in a row|missing in every frame/.test(detail)
      ? 'The tracking has a gap that is too long (at most 5 frames in a row can be filled in).'
      : /Backend returned 413|over the .*limit|too large/.test(message)
        ? 'The file is too large.'
        : /Backend returned (415|422)/.test(message)
          ? 'The file is not in the expected keypoints format.'
          : ''
  return lead ? `${lead} Details: ${detail}` : message
}
