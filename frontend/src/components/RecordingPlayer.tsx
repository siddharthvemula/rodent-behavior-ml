import { useEffect, useState } from 'react'
import { parsePredictions, VIDEO_DEMO_BASE, type VideoPredictions, type VideoRecording } from '../lib/videoDemo'
import { VideoOverlayPlayer, type SeekRequest } from './VideoOverlayPlayer'

type Load =
  | { readonly status: 'loading' }
  | { readonly status: 'error'; readonly message: string }
  | { readonly status: 'ready'; readonly data: VideoPredictions }

/** One video demo recording: fetches its stored predictions and plays them. Give it `key={recording.id}`. */
export function RecordingPlayer({ recording, seek }: { readonly recording: VideoRecording; readonly seek?: SeekRequest }) {
  const [load, setLoad] = useState<Load>({ status: 'loading' })

  useEffect(() => {
    const controller = new AbortController()
    fetch(`${VIDEO_DEMO_BASE}/${recording.id}.json`, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`)
        return response.json()
      })
      .then((raw) => setLoad({ status: 'ready', data: parsePredictions(raw, recording) }))
      .catch((error: Error) => {
        if (!controller.signal.aborted) setLoad({ status: 'error', message: error.message })
      })
    return () => controller.abort()
  }, [recording])

  const failure = (detail: string) =>
    `Could not load the ${recording.condition} recording${detail}. The video demo files may not have been generated or uploaded.`

  if (load.status === 'error') {
    return (
      <p className="status status--error" role="alert">
        {failure(` (${load.message})`)}
      </p>
    )
  }

  return (
    <VideoOverlayPlayer
      videoUrl={`${VIDEO_DEMO_BASE}/${recording.id}.mp4`}
      data={load.status === 'ready' ? load.data : null}
      title={`Condition: ${recording.condition}`}
      label={`${recording.condition} recording`}
      videoErrorMessage={failure('')}
      seek={seek}
      showProbabilities
    />
  )
}
