/** The video demo's data: model predictions per frame, written by behavior_groups/export_video_demo.py. */

export const VIDEO_RECORDINGS = [
  { id: '1624285452', condition: 'naive' },
  { id: '1575593225', condition: 'stress' },
  { id: '663682885', condition: 'social isolation' },
  { id: '1622370886', condition: 'mated' },
] as const

export type VideoRecording = (typeof VIDEO_RECORDINGS)[number]

export type Point = readonly [number, number]

export interface VideoPredictions {
  readonly video_id: string
  readonly condition: string
  readonly fps: number
  readonly width: number
  readonly height: number
  readonly n_frames: number
  readonly mice: readonly string[]
  readonly body_parts: readonly string[]
  readonly behaviors: readonly string[]
  /** Per frame, an index into `behaviors`. */
  readonly labels: readonly number[]
  readonly confidence: readonly number[]
  /** Per frame, one probability per entry of `behaviors`. Absent in demo files written before the bars existed. */
  readonly probabilities?: readonly (readonly number[])[]
  /** [frame][mouse][body part] -> [x, y] in video pixels. */
  readonly keypoints: readonly (readonly (readonly Point[])[])[]
}

const configuredBase = import.meta.env.VITE_VIDEO_DEMO_BASE_URL?.replace(/\/+$/, '')

/** Where the MP4s and JSON live: a bucket URL, or the dev server's own public/video-demo/. */
export const VIDEO_DEMO_BASE = configuredBase || '/video-demo'

/** The media is not committed, so a production build only offers the demo once it has somewhere to load from. */
export const videoDemoAvailable = Boolean(configuredBase) || import.meta.env.DEV

export function parsePredictions(raw: unknown, recording: VideoRecording): VideoPredictions {
  const data = raw as VideoPredictions
  const perFrame = [data?.labels, data?.confidence, data?.keypoints]
  if (
    data?.video_id !== recording.id ||
    data.condition !== recording.condition ||
    !(data.fps > 0 && data.width > 0 && data.height > 0 && data.n_frames > 0) ||
    !Array.isArray(data.behaviors) ||
    !Array.isArray(data.mice) ||
    !Array.isArray(data.body_parts) ||
    perFrame.some((a) => !Array.isArray(a) || a.length !== data.n_frames) ||
    data.labels.some((l) => data.behaviors[l] === undefined)
  ) {
    throw new Error(`Prediction file for recording ${recording.id} is not in the expected form.`)
  }
  // Optional and never fatal: a file without a usable list simply has no bars.
  const rows = data.probabilities
  const usable =
    Array.isArray(rows) &&
    rows.length === data.n_frames &&
    rows.every((row) => Array.isArray(row) && row.length === data.behaviors.length && row.every(Number.isFinite))
  if (rows === undefined || usable) return data
  return { ...data, probabilities: undefined } // an absent key and an undefined one both mean "no bars"
}

/**
 * The frame on screen at `time` seconds. The 0.001 absorbs floating-point error at exact frame boundaries
 * (e.g. 0.1 * 30); the result is clamped because a video's last timestamp can pass the final frame.
 */
export function frameAt(time: number, fps: number, nFrames: number): number {
  return Math.min(nFrames - 1, Math.max(0, Math.floor(time * fps + 0.001)))
}
