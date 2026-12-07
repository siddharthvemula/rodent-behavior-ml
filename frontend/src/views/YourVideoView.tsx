import { useEffect, useRef, useState, type FormEvent } from 'react'
import { api as defaultApi, apiConfig, type ApiClient } from '../api/client'
import { DropZone } from '../components/DropZone'
import { FilePicker } from '../components/FilePicker'
import { Notices } from '../components/Notices'
import { StatusMessage } from '../components/StatusMessage'
import { StepIndicator } from '../components/StepIndicator'
import { VideoOverlayPlayer } from '../components/VideoOverlayPlayer'
import { VideoResults } from '../components/VideoResults'
import type { BehaviorSegment } from '../api/types'
import { useAsyncTask } from '../lib/useAsyncTask'
import { useHeldLoading } from '../lib/useHeldLoading'
import type { VideoPredictions } from '../lib/videoDemo'
import {
  CLOUD_DIFFERENCE_NOTE,
  CLOUD_UPLOAD_NOTE,
  ESTIMATE_LABEL,
  SAME_SERVER_UPLOAD_NOTE,
  videoKeypointsApi as defaultEstimator,
  type Presence,
  type VideoKeypointsClient,
} from '../lib/videoKeypoints'
import { plainError, readKeypoints, scaledFile, toPlayerData, type KeypointsUpload } from '../lib/yourVideo'
import '../video.css'

interface Analysis {
  readonly upload: KeypointsUpload
  readonly data: VideoPredictions
  readonly warnings: readonly string[]
  readonly segments: readonly BehaviorSegment[]
  /** Set only when the keypoints were estimated from the video. */
  readonly presence?: Presence
}

/** The two video sizes whose coordinate frame is known; `scale` is what the checkbox should be for each. */
const KNOWN_SIZES = [
  { width: 1024, height: 768, scale: true },
  { width: 1024, height: 570, scale: false },
]

const percent = (fraction: number) => `${(fraction * 100).toFixed(1)}%`

const presenceNote = (p: Presence) =>
  `Estimated keypoints: both mice found in ${percent(p.both_found)} of ${p.frames} frames ` +
  `(dark ${percent(p.resident_found)}, white ${percent(p.intruder_found)}). Positions in the other frames are filled in.`

interface YourVideoViewProps {
  readonly api?: Pick<ApiClient, 'predict'>
  /** With canned data there is nothing real to replay, so the tab refuses to run. */
  readonly mockMode?: boolean
  /** False while another tab is showing; the video is paused then. */
  readonly active?: boolean
  readonly estimator?: VideoKeypointsClient
}

export function YourVideoView({
  api = defaultApi,
  mockMode = apiConfig.useMock,
  active = true,
  estimator = defaultEstimator,
}: YourVideoViewProps) {
  const [video, setVideo] = useState<File | null>(null)
  const [videoProblem, setVideoProblem] = useState<string | null>(null)
  const [phase, setPhase] = useState<'estimate' | 'analyze'>('estimate')
  const [keypoints, setKeypoints] = useState<File | null>(null)
  const [from768, setFrom768] = useState(true)
  const [videoUrl, setVideoUrl] = useState<string>()
  const [videoSeconds, setVideoSeconds] = useState<number>()
  const [videoSize, setVideoSize] = useState<{ width: number; height: number }>()
  const { state, run, reset } = useAsyncTask<Analysis>()
  const root = useRef<HTMLDivElement>(null)
  const [canEstimate, setCanEstimate] = useState(false)
  const [mode, setMode] = useState<'file' | 'estimate'>('file')
  const estimating = mode === 'estimate'
  const [accessCode, setAccessCode] = useState('') // kept in memory only; gone on reload

  // Asked only once the tab is opened. Any failure leaves the toggle hidden.
  useEffect(() => {
    if (!active || mockMode) return
    let current = true
    void estimator.available().then((yes) => current && setCanEstimate(yes))
    return () => {
      current = false
    }
  }, [active, mockMode, estimator])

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

  const loading = state.status === 'loading'
  const loader = useHeldLoading(loading)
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

  /** Predicts on one keypoints file and pairs the answer with the points to draw. */
  async function analyze(file: File, scale: boolean): Promise<Analysis> {
    const upload = await readKeypoints(file)
    const send = scale ? scaledFile(upload, file.name) : file
    const outcome = await api.predict(send).catch((error: Error) => {
      throw new Error(plainError(error.message))
    })
    if (!outcome.frames?.probabilities.length) throw new Error('The server did not return per-frame predictions.')
    const size = scale ? { width: 1024, height: 768 } : { width: 1024, height: 570 }
    return { upload, data: toPlayerData(upload, outcome.frames, size), warnings: outcome.warnings, segments: outcome.segments }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (estimating) {
      if (!video || !accessCode.trim()) return
      setPhase('estimate')
      void run(async () => {
        const { keypoints: estimated, presence } = await estimator.estimate(video, accessCode.trim())
        const file = new File([JSON.stringify(estimated)], 'estimated.json', { type: 'application/json' })
        setPhase('analyze')
        // The tool always writes 1024x768 video pixels, whatever the checkbox was set to.
        return { ...(await analyze(file, true)), presence }
      })
    } else if (keypoints) {
      void run(() => analyze(keypoints, from768))
    }
  }

  function chooseMode(next: 'file' | 'estimate') {
    if (next === mode) return
    setMode(next)
    setKeypoints(null) // the file picker is remounted empty
    reset()
  }

  const analysis = state.status === 'success' ? state.data : null
  const running = loading || loader.mounted
  // Upload, Estimate, Analyze. A keypoints file goes straight to the last.
  const step = running ? (estimating && phase === 'estimate' ? 1 : 2) : analysis ? 3 : 0
  const keypointSeconds = analysis ? analysis.data.n_frames / analysis.data.fps : undefined
  const mismatch =
    keypointSeconds !== undefined && videoSeconds !== undefined && Math.abs(videoSeconds - keypointSeconds) > 1
      ? [
          `The video is ${videoSeconds.toFixed(1)} s long but the keypoints cover ${keypointSeconds.toFixed(1)} s. ` +
            'Check that they belong together; labels may be out of step.',
        ]
      : []

  return (
    <div className="view">
      <div className="card vdemo yvideo" ref={root}>
        <p className="vdemo__honesty" role="note">
          <strong>Not live inference.</strong>{' '}
          {estimating
            ? `This replays analysis computed from keypoints estimated from your video. ${estimator.separateServer ? CLOUD_UPLOAD_NOTE : SAME_SERVER_UPLOAD_NOTE}`
            : 'This replays analysis computed from the keypoints file you provided. Your video is not analyzed and stays in your browser.'}
        </p>
        {estimating && (
          <p className="status status--error" role="note">
            {ESTIMATE_LABEL}
          </p>
        )}
        {canEstimate && (
          <div className="vdemo__modes" role="group" aria-label="Where the keypoints come from">
            {(
              [
                ['file', 'I have a keypoints file'],
                ['estimate', 'Estimate keypoints from my video (experimental)'],
              ] as const
            ).map(([value, text]) => (
              <button
                key={value}
                type="button"
                className="button"
                aria-pressed={mode === value}
                disabled={loading}
                onClick={() => chooseMode(value)}
              >
                {text}
              </button>
            ))}
          </div>
        )}
        {mockMode && (
          <p className="status status--error" role="alert">
            This tab needs the real backend. Demo mode only has canned sample results.
          </p>
        )}
        <StepIndicator steps={['Upload', 'Estimate', 'Analyze']} current={step} skipped={estimating ? undefined : 1} />
        <form className="form" onSubmit={handleSubmit}>
          <div className="file-picker">
            <label htmlFor="your-video-file" className="file-picker__label">
              Video (MP4)
            </label>
            <DropZone
              id="your-video-file"
              accept=".mp4,video/mp4"
              disabled={estimating && loading}
              invalid={videoProblem !== null}
              describedBy={videoProblem ? 'your-video-problem' : undefined}
              onFile={(file) => {
                // Dropping skips the picker's type filter, so a non-video is refused here.
                const isVideo = !file || file.type.startsWith('video/') || /\.mp4$/i.test(file.name)
                setVideoProblem(isVideo ? null : `${file.name} is not a video. Choose an MP4.`)
                setVideo(isVideo ? file : null)
                if (estimating) reset() // estimated keypoints belong to the previous video
              }}
            />
            {videoProblem && (
              <span id="your-video-problem" className="file-picker__error" role="alert">
                {videoProblem}
              </span>
            )}
          </div>
          {estimating ? (
            <>
              <label className="file-picker">
                <span className="file-picker__label">Access code</span>
                <input
                  type="password"
                  autoComplete="off"
                  value={accessCode}
                  disabled={loading}
                  onChange={(e) => setAccessCode(e.target.value)}
                />
              </label>
              <p className="muted vdemo__note">
                For one dark and one white mouse filmed from above at 1024x768, 3 to 30 s long, at most 25 MB.
              </p>
              <p className="muted vdemo__note">{CLOUD_DIFFERENCE_NOTE}</p>
            </>
          ) : (
            <>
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
            </>
          )}
          <button
            type="submit"
            className="button"
            disabled={!video || (estimating ? !accessCode.trim() : !keypoints) || loading || mockMode}
          >
            {estimating
              ? loading
                ? 'Working…'
                : 'Estimate keypoints and analyze'
              : loading
                ? 'Predicting…'
                : 'Analyze keypoints'}
          </button>
        </form>
        {estimating && loading && (
          <p className="status" role="status">
            Estimating keypoints, then analyzing: a 30 second clip takes about 1.5 to 3 minutes, and the first request after idle is slower. Keep this page open.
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
        {analysis && videoUrl && !loader.mounted && (
          <>
            <Notices
              notes={[
                ...(analysis.presence ? [presenceNote(analysis.presence)] : []),
                ...analysis.warnings,
                ...mismatch,
              ]}
            />
            <VideoOverlayPlayer
              key={videoUrl}
              videoUrl={videoUrl}
              data={analysis.data}
              title={video?.name ?? 'Your video'}
              label="Your video"
              showProbabilities
              videoErrorMessage="This browser cannot play that video. Use an MP4 with H.264 encoding."
            />
            <VideoResults key={videoUrl} segments={analysis.segments} estimated={analysis.presence !== undefined} />
          </>
        )}
      </div>
      {/* Where Timeline has it: below the form card. The wrapper holds its height, so an error doesn't shrink the page. */}
      {(!analysis || loader.mounted) && (
        <div className="yvideo__status">
          <StatusMessage state={state} loader={loader} loadingText={estimating ? 'Working…' : 'Running behavior classifier…'} />
        </div>
      )}
    </div>
  )
}
