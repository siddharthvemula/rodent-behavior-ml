/** EXPERIMENTAL: asks the backend to estimate keypoints from a video (/api/video-to-keypoints). */
import { apiConfig } from '../api/client'

export const ESTIMATE_LABEL =
  'EXPERIMENTAL: keypoints estimated from video by our own model. Tested on 10 recordings that contain attacks: attack F1 is 0.50 with keypoints from video and 0.82 with MARS keypoints. It loses a mouse in about a third of attack frames. It did not meet our pre-registered bar for finding both mice during attacks.'

/** Shown beside the estimate mode. Measured by running the same two test clips in the cloud and on a Mac. */
export const CLOUD_DIFFERENCE_NOTE =
  'Cloud results can differ slightly from local ones: on two test clips (30 s and 20 s) the typical point moved 0.23 and 0.36 px (90 percent within 0.88 and 2.29 px, largest 11 and 70 px), and 4 of 900 and 1 of 600 frames changed label.'

export const MAX_VIDEO_BYTES = 25 * 1024 * 1024

export interface Presence {
  readonly frames: number
  readonly both_found: number
  readonly resident_found: number
  readonly intruder_found: number
}

export interface Estimate {
  readonly keypoints: unknown
  readonly presence: Presence
}

/** Where the video goes, for the banner. Both must stay true to backend/video_keypoints.py. */
export const SAME_SERVER_UPLOAD_NOTE = 'Your video is sent to the server running this app and deleted there after processing.'
export const CLOUD_UPLOAD_NOTE =
  'Your video is sent to our server on Google Cloud for processing. That server deletes its copy when processing ends and does not save the video. Google Cloud keeps ordinary request logs, such as time, size and internet address.'

export interface VideoKeypointsClient {
  /** True when videos go to the separate video server (VITE_VIDEO_KEYPOINTS_BASE_URL). */
  readonly separateServer?: boolean
  /** False on any failure, so a server without the feature looks exactly like one that lacks the endpoint. */
  available(): Promise<boolean>
  estimate(video: File, accessCode: string): Promise<Estimate>
}

export function createVideoKeypointsClient(
  baseUrl: string,
  fetchImpl?: typeof fetch,
  separateServer = false,
): VideoKeypointsClient {
  const call: typeof fetch = fetchImpl ?? ((input, init) => fetch(input, init))
  const url = `${baseUrl}/video-to-keypoints`
  return {
    separateServer,
    async available() {
      try {
        const response = await call(`${url}/status`)
        const body = (await response.json()) as { available?: unknown }
        return response.ok && body.available === true
      } catch {
        return false
      }
    },
    async estimate(video, accessCode) {
      if (video.size > MAX_VIDEO_BYTES) throw new Error('The video is over the 25 MB limit.')
      // Checked here because a browser's own error for an unsendable header could repeat the code on screen.
      if (!/^[\x20-\x7e]+$/.test(accessCode)) throw new Error('The access code has characters that cannot be sent.')
      const form = new FormData()
      form.append('file', video)
      let response: Response
      try {
        response = await call(url, { method: 'POST', body: form, headers: { 'X-Access-Code': accessCode } })
      } catch (cause) {
        throw new Error(`Could not reach the backend: ${String(cause)}`)
      }
      const body = (await response.json().catch(() => null)) as (Partial<Estimate> & { detail?: unknown }) | null
      if (!response.ok) {
        throw new Error(typeof body?.detail === 'string' ? body.detail : `The server returned ${response.status}.`)
      }
      if (!body?.keypoints || !body.presence) throw new Error('The server did not return keypoints.')
      return { keypoints: body.keypoints, presence: body.presence }
    },
  }
}

/** A separate video server (ending in /api), where there is one; otherwise the same backend as everything else. */
const videoBaseUrl = (import.meta.env.VITE_VIDEO_KEYPOINTS_BASE_URL ?? '').trim().replace(/\/+$/, '')

export const videoKeypointsApi = createVideoKeypointsClient(
  videoBaseUrl || apiConfig.baseUrl,
  undefined,
  videoBaseUrl !== '',
)
