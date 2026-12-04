import { useEffect, useRef, useState, type FormEvent } from 'react'
import { api as defaultApi, apiConfig, type ApiClient } from '../api/client'
import { FilePicker } from '../components/FilePicker'
import { Notices } from '../components/Notices'
import { VideoOverlayPlayer } from '../components/VideoOverlayPlayer'
import { useAsyncTask } from '../lib/useAsyncTask'
import type { VideoPredictions } from '../lib/videoDemo'
import { plainError, readKeypoints, scaledFile, toPlayerData, type KeypointsUpload } from '../lib/yourVideo'
import '../video.css'

interface Analysis {
  readonly upload: KeypointsUpload
  readonly data: VideoPredictions
  readonly warnings: readonly string[]
}

/** The two video sizes whose coordinate frame is known; `scale` is what the checkbox should be for each. */
const KNOWN_SIZES = [
  { width: 1024, height: 768, scale: true },
  { width: 1024, height: 570, scale: false },
]

interface YourVideoViewProps {
  readonly api?: Pick<ApiClient, 'predict'>
  /** With canned data there is nothing real to replay, so the tab refuses to run. */
  readonly mockMode?: boolean
  /** False while another tab is showing; the video is paused then. */
  readonly active?: boolean
}

export function YourVideoView({ api = defaultApi, mockMode = apiConfig.useMock, active = true }: YourVideoViewProps) {
  const [video, setVideo] = useState<File | null>(null)
  const [keypoints, setKeypoints] = useState<File | null>(null)
  const [from768, setFrom768] = useState(true)
  const [videoUrl, setVideoUrl] = useState<string>()
  const [videoSeconds, setVideoSeconds] = useState<number>()
  const [videoSize, setVideoSize] = useState<{ width: number; height: number }>()
  const { state, run, reset } = useAsyncTask<Analysis>()
  const root = useRef<HTMLDivElement>(null)

  // A local object URL: the video is never sent anywhere.
  useEffect(() => {
    setVideoSeconds(undefined)
    setVideoSize(undefined)
    if (!video) {
      setVideoUrl(undefined)
      return
    }
    const url = URL.createObjectURL(video)
    setVideoUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [video])

  useEffect(() => {
    if (!active) root.current?.querySelectorAll('video').forEach((v) => v.pause())
  }, [active])

  const known = KNOWN_SIZES.find((s) => s.width === videoSize?.width && s.height === videoSize.height)

  // A result computed with the other setting no longer applies, so it is dropped.
  function chooseScale(next: boolean) {
    if (next === from768) return
    setFrom768(next)
    reset()
  }

  /** Sets the checkbox from the picked video's real size; the user can still change it afterwards. */
  function handleMetadata(element: HTMLVideoElement) {
    setVideoSeconds(element.duration)
    const { videoWidth: width, videoHeight: height } = element
    if (!width || !height) return
    setVideoSize({ width, height })
    // An unrecognised size goes back to the default rather than keeping the last video's setting.
    chooseScale(KNOWN_SIZES.find((s) => s.width === width && s.height === height)?.scale ?? true)
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (!keypoints) return
    void run(async () => {
      const upload = await readKeypoints(keypoints)
      const send = from768 ? scaledFile(upload, keypoints.name) : keypoints
      const outcome = await api.predict(send).catch((error: Error) => {
        throw new Error(plainError(error.message))
      })
      if (!outcome.frames?.probabilities.length) throw new Error('The server did not return per-frame predictions.')
      const size = from768 ? { width: 1024, height: 768 } : { width: 1024, height: 570 }
      return { upload, data: toPlayerData(upload, outcome.frames, size), warnings: outcome.warnings }
    })
  }

  const analysis = state.status === 'success' ? state.data : null
  const keypointSeconds = analysis ? analysis.data.n_frames / analysis.data.fps : undefined
  const mismatch =
    keypointSeconds !== undefined && videoSeconds !== undefined && Math.abs(videoSeconds - keypointSeconds) > 1
      ? [
          `The video is ${videoSeconds.toFixed(1)} s long but the keypoints cover ${keypointSeconds.toFixed(1)} s. ` +
            'Check that they belong together; labels may be out of step.',
        ]
      : []
  const loading = state.status === 'loading'

  return (
    <div className="card vdemo yvideo" ref={root}>
      <h2>Your video</h2>
      <p className="vdemo__honesty" role="note">
        <strong>Not live inference.</strong> This replays analysis computed from the keypoints file you provided. Your
        video is not analyzed and stays in your browser.
      </p>
      {mockMode && (
        <p className="status status--error" role="alert">
          This tab needs the real backend. Demo mode only has canned sample results.
        </p>
      )}
      <form className="form" onSubmit={handleSubmit}>
        <label className="file-picker">
          <span className="file-picker__label">Video (MP4)</span>
          <input type="file" accept=".mp4,video/mp4" onChange={(e) => setVideo(e.target.files?.[0] ?? null)} />
        </label>
        <FilePicker
          label="Keypoints file (JSON)"
          hint="The same format as the Timeline tab: at least 3 s, at most 4 MB."
          onChange={(file) => {
            setKeypoints(file)
            reset()
          }}
          disabled={loading}
        />
        <label className="yvideo__check">
          <input
            type="checkbox"
            checked={from768}
            disabled={loading}
            onChange={(e) => chooseScale(e.target.checked)}
          />
          Coordinates are from a 1024x768 video
        </label>
        <p className="muted vdemo__note">
          Leave this off only if the coordinates are already in the model’s 1024x570 frame.
        </p>
        {videoSize && !known && (
          <p className="status status--error" role="alert">
            This video is {videoSize.width}x{videoSize.height}. This tool is built for the lab’s 1024x768 top-view setup,
            so results may be unreliable.
          </p>
        )}
        {videoSize && known && known.scale !== from768 && (
          <p className="status status--error" role="alert">
            This video is {videoSize.width}x{videoSize.height}, so the box should be {known.scale ? 'on' : 'off'}. With the
            current setting the dots may be misplaced.
          </p>
        )}
        <button type="submit" className="button" disabled={!video || !keypoints || loading || mockMode}>
          {loading ? 'Predicting…' : 'Analyze keypoints'}
        </button>
      </form>
      {state.status === 'error' && (
        <p className="status status--error" role="alert">
          {state.message}
        </p>
      )}
      {videoUrl && (
        <video
          key={videoUrl}
          hidden
          data-testid="video-probe"
          src={videoUrl}
          preload="metadata"
          onLoadedMetadata={(e) => handleMetadata(e.currentTarget)}
        />
      )}
      {analysis && videoUrl && (
        <>
          <Notices notes={[...analysis.warnings, ...mismatch]} />
          <VideoOverlayPlayer
            key={videoUrl}
            videoUrl={videoUrl}
            data={analysis.data}
            title={video?.name ?? 'Your video'}
            label="Your video"
            videoErrorMessage="This browser cannot play that video. Use an MP4 with H.264 encoding."
          />
        </>
      )}
    </div>
  )
}
