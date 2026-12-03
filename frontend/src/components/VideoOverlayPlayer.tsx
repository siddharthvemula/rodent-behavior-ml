import { useCallback, useEffect, useRef, useState } from 'react'
import { buildColorMap } from '../lib/behaviors'
import { frameAt, parsePredictions, VIDEO_DEMO_BASE, type VideoPredictions, type VideoRecording } from '../lib/videoDemo'

/** Resident, intruder. Chosen to stand out on grayscale footage and to differ from the behavior colors. */
const MOUSE_COLORS = ['#22d3ee', '#e879f9'] as const

type Load =
  | { readonly status: 'loading' }
  | { readonly status: 'error'; readonly message: string }
  | { readonly status: 'ready'; readonly data: VideoPredictions }

export interface SeekRequest {
  /** Seconds into the video. */
  readonly time: number
}

function drawKeypoints(canvas: HTMLCanvasElement, data: VideoPredictions, frame: number) {
  const context = canvas.getContext('2d')
  if (!context) return
  context.clearRect(0, 0, canvas.width, canvas.height)
  context.lineWidth = 2
  context.strokeStyle = '#000'
  data.keypoints[frame].forEach((mouse, m) => {
    context.fillStyle = MOUSE_COLORS[m % MOUSE_COLORS.length]
    for (const [x, y] of mouse) {
      context.beginPath()
      context.arc(x, y, 7, 0, 2 * Math.PI)
      context.fill()
      context.stroke()
    }
  })
}

/**
 * One recording: native video controls, with the stored keypoints drawn over it and the stored label above it.
 * Self-contained (own data, own clock), so several can sit side by side. Give it `key={recording.id}`.
 */
export function VideoOverlayPlayer({
  recording,
  seek,
}: {
  readonly recording: VideoRecording
  readonly seek?: SeekRequest
}) {
  const [load, setLoad] = useState<Load>({ status: 'loading' })
  const [videoFailed, setVideoFailed] = useState(false)
  const [frame, setFrame] = useState(0)
  const videoRef = useRef<HTMLVideoElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const data = load.status === 'ready' ? load.data : null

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

  const show = useCallback(
    (time: number) => {
      if (!data || !canvasRef.current) return
      const next = frameAt(time, data.fps, data.n_frames)
      drawKeypoints(canvasRef.current, data, next)
      setFrame(next)
    },
    [data],
  )

  // Pause at the requested time. Before the metadata arrives the video cannot seek, so wait for it.
  useEffect(() => {
    const video = videoRef.current
    if (!video || !seek) return
    const apply = () => {
      video.pause()
      video.currentTime = seek.time
    }
    if (video.readyState >= HTMLMediaElement.HAVE_METADATA) {
      apply()
      return
    }
    video.addEventListener('loadedmetadata', apply, { once: true })
    return () => video.removeEventListener('loadedmetadata', apply)
  }, [seek])

  // Follow the video. requestVideoFrameCallback reports the timestamp of the frame actually on screen (also
  // after a seek while paused); where it is missing, poll currentTime on every animation frame.
  useEffect(() => {
    const video = videoRef.current
    if (!video || !data) return
    show(video.currentTime)
    let handle = 0
    if ('requestVideoFrameCallback' in video) {
      const onFrame: VideoFrameRequestCallback = (_now, metadata) => {
        show(metadata.mediaTime)
        handle = video.requestVideoFrameCallback(onFrame)
      }
      handle = video.requestVideoFrameCallback(onFrame)
      return () => video.cancelVideoFrameCallback(handle)
    }
    const element: HTMLVideoElement = video
    const tick = () => {
      show(element.currentTime)
      handle = requestAnimationFrame(tick)
    }
    handle = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(handle)
  }, [data, show])

  if (load.status === 'error' || videoFailed) {
    return (
      <p className="status status--error" role="alert">
        Could not load the {recording.condition} recording{load.status === 'error' ? ` (${load.message})` : ''}. The
        video demo files may not have been generated or uploaded.
      </p>
    )
  }

  const label = data ? data.behaviors[data.labels[frame]] : null
  const color = label ? buildColorMap(data!.behaviors)[label] : undefined

  return (
    <figure className="vplayer">
      <figcaption className="vplayer__title">Condition: {recording.condition}</figcaption>
      <div className="vplayer__banner" style={{ borderColor: color }}>
        {data && label ? (
          <>
            <span className="vplayer__swatch" style={{ background: color }} aria-hidden="true" />
            <span>
              Model predicts: <strong>{label}</strong>
            </span>
            <span className="muted">model score {Math.round(data.confidence[frame] * 100)}%</span>
          </>
        ) : (
          <span className="muted">Loading predictions…</span>
        )}
      </div>
      <div className="vplayer__stage">
        {/* Fullscreen and picture-in-picture would show the video without its overlay, so both are turned off. */}
        <video
          ref={videoRef}
          src={`${VIDEO_DEMO_BASE}/${recording.id}.mp4`}
          aria-label={`${recording.condition} recording`}
          controls
          controlsList="nofullscreen nodownload noremoteplayback"
          disablePictureInPicture
          muted
          playsInline
          preload="metadata"
          onError={() => setVideoFailed(true)}
        />
        <canvas ref={canvasRef} width={data?.width} height={data?.height} aria-hidden="true" />
      </div>
      {data && (
        <ul className="vplayer__legend">
          {data.mice.map((mouse, m) => (
            <li key={mouse}>
              <span className="vplayer__swatch" style={{ background: MOUSE_COLORS[m % MOUSE_COLORS.length] }} aria-hidden="true" />
              {mouse} keypoints
            </li>
          ))}
          <li className="muted">
            frame {frame + 1} of {data.n_frames}
          </li>
        </ul>
      )}
    </figure>
  )
}
