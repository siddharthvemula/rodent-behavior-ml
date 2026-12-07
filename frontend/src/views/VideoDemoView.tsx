import { useState } from 'react'
import { RecordingPlayer } from '../components/RecordingPlayer'
import type { SeekRequest } from '../components/VideoOverlayPlayer'
import { VIDEO_RECORDINGS, type VideoRecording } from '../lib/videoDemo'
import '../video.css'

/** Times are seconds into the stress recording. */
const MOMENTS = [
  { label: 'Correct attack (Stress 7:57)', time: 7 * 60 + 57.33 },
  { label: 'Model mistake (Stress 8:26)', time: 8 * 60 + 26 },
] as const

const STRESS = VIDEO_RECORDINGS.find((r) => r.condition === 'stress')!

interface PickerProps {
  readonly label: string
  readonly value: VideoRecording
  readonly onChange: (recording: VideoRecording) => void
  /** The recording on the other side, which cannot be picked twice. */
  readonly taken?: VideoRecording
}

function RecordingPicker({ label, value, onChange, taken }: PickerProps) {
  return (
    <label className="vdemo__picker">
      {label}{' '}
      <select value={value.id} onChange={(e) => onChange(VIDEO_RECORDINGS.find((r) => r.id === e.target.value) ?? value)}>
        {VIDEO_RECORDINGS.map((r) => (
          <option key={r.id} value={r.id} disabled={r.id === taken?.id}>
            {r.condition}
          </option>
        ))}
      </select>
    </label>
  )
}

export function VideoDemoView() {
  const [compare, setCompare] = useState(false)
  const [left, setLeft] = useState<VideoRecording>(VIDEO_RECORDINGS[0])
  const [right, setRight] = useState<VideoRecording>(VIDEO_RECORDINGS[1])
  const [seek, setSeek] = useState<SeekRequest>()
  // Any other change of player drops the last jump, so it is not replayed on a newly mounted video.
  const pickLeft = (recording: VideoRecording) => {
    setSeek(undefined)
    setLeft(recording)
  }

  return (
    <div className="card vdemo">
      <h2>Video demo</h2>
      <p className="vdemo__honesty" role="note">
        <strong>Not live inference.</strong> These are model predictions on pre-extracted pose data, computed ahead of
        time. No pose estimation or classification runs while the video plays.
      </p>
      <div className="vdemo__modes" role="group" aria-label="Video layout">
        {[false, true].map((mode) => (
          <button
            key={String(mode)}
            type="button"
            className={`button${compare === mode ? '' : ' button--ghost'}`}
            aria-pressed={compare === mode}
            onClick={() => {
              if (mode && left.id === right.id) setRight(VIDEO_RECORDINGS.find((r) => r.id !== left.id)!)
              setSeek(undefined)
              setCompare(mode)
            }}
          >
            {mode ? 'Side by side' : 'Single'}
          </button>
        ))}
      </div>
      {compare ? (
        <>
          <p className="muted vdemo__note">
            Each video has its own controls and clock; they are not synchronized. These are two individual recordings,
            so differences between them are not evidence of an effect of the condition.
          </p>
          <div className="vdemo__pair">
            <div className="vdemo__side">
              <RecordingPicker label="Left recording" value={left} onChange={pickLeft} taken={right} />
              <RecordingPlayer key={left.id} recording={left} />
            </div>
            <div className="vdemo__side">
              <RecordingPicker label="Right recording" value={right} onChange={setRight} taken={left} />
              <RecordingPlayer key={right.id} recording={right} />
            </div>
          </div>
        </>
      ) : (
        <>
          <RecordingPicker label="Recording" value={left} onChange={pickLeft} />
          <div className="vdemo__moments" role="group" aria-label="Jump to moment">
            {MOMENTS.map((moment) => (
              <button
                key={moment.label}
                type="button"
                className="vdemo__moment"
                onClick={() => {
                  setLeft(STRESS)
                  setSeek({ time: moment.time }) // a new object each click, so a repeat click seeks again
                }}
              >
                {moment.label}
              </button>
            ))}
          </div>
          <RecordingPlayer key={left.id} recording={left} seek={seek} />
        </>
      )}
      <p className="muted vdemo__note">
        The classifier was trained on another dataset (CalMS21). On this lab’s data only “attack” has been compared with
        human labels; the other labels are unchecked here. Dots show the tracker’s output as it is, including its
        mistakes. One recording per condition cannot show a difference between conditions.
      </p>
      <p className="muted vdemo__credit">
        Video and pose data: InvincibleJellyfish lab (Moriel Zelikowsky, Michael Conoscenti), Days of our Mice (DooM), DANDI 000564,
        EMBER-DANDI archive, licensed{' '}
        <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/" target="_blank" rel="noreferrer">
          CC BY-NC-SA 4.0
        </a>
        . Videos trimmed and re-encoded; predictions added by this project.
      </p>
    </div>
  )
}
