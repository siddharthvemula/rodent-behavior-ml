/** EXPERIMENTAL: asks the backend to estimate keypoints from a video (/api/video-to-keypoints). */
import { apiConfig } from '../api/client'

export const ESTIMATE_LABEL =
  'EXPERIMENTAL: keypoints estimated from video by our own model. Tested on 15 recordings: attack F1 0.50 vs 0.82 with MARS keypoints, and it loses a mouse in about a third of attack frames. It did not meet our pre-registered bar for finding both mice during attacks.'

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

export interface VideoKeypointsClient {
  /** False on any failure, so a server without the feature looks exactly like one that lacks the endpoint. */
  available(): Promise<boolean>
  estimate(video: File): Promise<Estimate>
}

export function createVideoKeypointsClient(baseUrl: string, fetchImpl?: typeof fetch): VideoKeypointsClient {
  const call: typeof fetch = fetchImpl ?? ((input, init) => fetch(input, init))
  const url = `${baseUrl}/video-to-keypoints`
  return {
    async available() {
      try {
        const response = await call(`${url}/status`)
        const body = (await response.json()) as { available?: unknown }
        return response.ok && body.available === true
      } catch {
        return false
      }
    },
    async estimate(video) {
      const form = new FormData()
      form.append('file', video)
      let response: Response
      try {
        response = await call(url, { method: 'POST', body: form })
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

export const videoKeypointsApi = createVideoKeypointsClient(apiConfig.baseUrl)
