import { useState, type FormEvent } from 'react'
import { api as defaultApi, type ApiClient } from '../api/client'
import type { CompareOutcome } from '../api/types'
import { CompareDonuts } from '../components/CompareDonuts'
import { CompareSummary } from '../components/CompareSummary'
import { ComparisonChart } from '../components/ComparisonChart'
import { FilePicker } from '../components/FilePicker'
import { Notices } from '../components/Notices'
import { SampleHint } from '../components/SampleHint'
import { StatusMessage } from '../components/StatusMessage'
import { describeDurations } from '../lib/compareNotes'
import { checkFilePair, isSameFile } from '../lib/fileChecks'
import { DEFAULT_NAMES, RecordingNamesContext, type RecordingNames } from '../lib/recordingNames'
import { useAsyncTask, type TaskState } from '../lib/useAsyncTask'
import { useHeldLoading } from '../lib/useHeldLoading'
import type { ViewMode } from '../lib/useViewMode'

interface CompareViewProps {
  readonly api?: Pick<ApiClient, 'compare'>
  /** Which presentation to show for the result; the data is the same either way. */
  readonly mode?: ViewMode
  readonly onShowDetail?: () => void
  /** A result to show as if it had just been computed (the guided demo); hides the upload form. */
  readonly preloaded?: CompareOutcome | null
  /** What to call the two recordings on screen (default "Recording A" / "Recording B"). */
  readonly names?: RecordingNames
}

/** Recording lengths, a length caution when they differ a lot, and the backend's warnings. */
function CompareNotes({ outcome, names }: { readonly outcome: CompareOutcome; readonly names: RecordingNames }) {
  const note = describeDurations(outcome.durations, names)
  return (
    <>
      {note && <p className="muted small">{note.line}</p>}
      <Notices notes={note?.caution ? [note.caution, ...outcome.warnings] : outcome.warnings} />
    </>
  )
}

/** Two classifications plus intervals take ~0.3 s for real; hold the globe long enough to read as "working". */
const COMPARE_MIN_VISIBLE_MS = 1200

export function CompareView({ api = defaultApi, mode = 'detail', onShowDetail, preloaded = null, names = DEFAULT_NAMES }: CompareViewProps) {
  const [control, setControl] = useState<File | null>(null)
  const [treated, setTreated] = useState<File | null>(null)
  const { state: ownState, run, reset } = useAsyncTask<CompareOutcome>()
  const state: TaskState<CompareOutcome> = preloaded ? { status: 'success', data: preloaded } : ownState
  const isLoading = state.status === 'loading'
  const loader = useHeldLoading(isLoading, COMPARE_MIN_VISIBLE_MS)
  const pairProblem = control && treated ? checkFilePair(control, treated) : null
  const sameFile = control && treated ? isSameFile(control, treated) : false

  function selectFile(setter: (file: File | null) => void) {
    return (file: File | null) => {
      setter(file)
      reset()
    }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (control && treated && !pairProblem) void run(() => api.compare(control, treated))
  }

  return (
    <div className="view">
      <header className="view__header">
        <h2>Compare two recordings</h2>
        <p className="muted">
          Runs the classifier on each recording separately and compares per-behavior frequencies between the two. It describes these recordings; it does not diagnose or measure a treatment effect.
        </p>
      </header>

      {!preloaded && (
      <form className="card form" onSubmit={handleSubmit}>
        <SampleHint comparing />
        <div className="form__pair">
          <FilePicker label="Recording A keypoints (JSON)" onChange={selectFile(setControl)} disabled={isLoading} />
          <FilePicker label="Recording B keypoints (JSON)" onChange={selectFile(setTreated)} disabled={isLoading} />
        </div>
        {pairProblem && (
          <p className="file-picker__error" role="alert">
            {pairProblem}
          </p>
        )}
        {sameFile && (
          <p className="muted small" role="note">
            Both pickers have the same file, so the two recordings will look identical.
          </p>
        )}
        <p className="muted small">
          Demo data note: the demo compares two arbitrary real CalMS21 recordings. They are not groups from an
          experiment, and this project has no real drug-trial data.
        </p>
        <button type="submit" className="button" disabled={!control || !treated || isLoading || pairProblem !== null}>
          {isLoading ? 'Comparing…' : 'Compare behaviors'}
        </button>
      </form>
      )}

      <StatusMessage state={state} loader={loader} loadingText="Classifying both recordings…" />
      {state.status === 'success' && !loader.mounted && (
        <RecordingNamesContext.Provider value={names}>
        <div key={mode} className="mode-enter">
          <CompareNotes outcome={state.data} names={names} />
          {mode === 'summary' ? (
            <CompareSummary result={state.data.result} intervals={state.data.intervals} onShowDetail={onShowDetail} />
          ) : (
            <>
              <div className="card">
                <ComparisonChart result={state.data.result} intervals={state.data.intervals} />
              </div>
              <CompareDonuts result={state.data.result} />
            </>
          )}
        </div>
        </RecordingNamesContext.Provider>
      )}
    </div>
  )
}
