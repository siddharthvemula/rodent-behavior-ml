// Held-out test results of the bundled classifier (the deployed seed-0 model),
// for the "How much to trust this" panel. The JSON is a trimmed copy of
// ml/metrics.json written by ml/export_frontend_metrics.py (a test keeps it
// current).
import raw from '../data/model_metrics.json'

export interface ModelMetrics {
  readonly dataset: string
  readonly nTrain: number
  readonly nTest: number
  readonly labels: readonly string[]
  readonly f1: Readonly<Record<string, number>>
  /** Mean F1 over all four labels, including `other`. */
  readonly macroF1: number
  /** CalMS21's Task 1 definition: mean F1 without `other`. */
  readonly meanF1ExcludingOther: number
  /** Probability smoothing, in frames at 30 fps. */
  readonly smoothingWindowFrames: number
  /** Mean absolute error of each behavior's fraction of recording time (0-1). */
  readonly timeShareError: Readonly<Record<string, number>>
  /** Rows = true label, columns = predicted label, as frame counts. */
  readonly confusion: readonly (readonly number[])[]
  readonly baselines: { readonly alwaysOther: number; readonly shuffled: number }
}

export function loadModelMetrics(data: typeof raw = raw): ModelMetrics {
  const labels = data.labels
  const n = labels.length
  if (data.confusion_rows_true_cols_pred.length !== n || data.confusion_rows_true_cols_pred.some((r) => r.length !== n)) {
    throw new Error('model_metrics.json: confusion matrix does not match labels')
  }
  return {
    dataset: data.dataset,
    nTrain: data.n_train_recordings,
    nTest: data.n_test_recordings,
    labels,
    f1: data.test_f1,
    macroF1: data.test_macro_f1,
    meanF1ExcludingOther: data.test_mean_f1_excluding_other,
    smoothingWindowFrames: data.smoothing_window_frames,
    timeShareError: data.test_time_share_mae,
    confusion: data.confusion_rows_true_cols_pred,
    baselines: { alwaysOther: data.baseline_macro_f1.always_other, shuffled: data.baseline_macro_f1.shuffled_labels },
  }
}

export const modelMetrics = loadModelMetrics()

/** Each row divided by its total: "of frames that truly were X, what share did the model call each label". */
export function rowNormalized(matrix: readonly (readonly number[])[]): readonly (readonly number[])[] {
  return matrix.map((row) => {
    const total = row.reduce((a, b) => a + b, 0)
    return row.map((v) => (total > 0 ? v / total : 0))
  })
}

/** The behavior the model is least reliable on (lowest F1), ignoring the catch-all `other`. */
export function weakestBehavior(m: ModelMetrics): string | null {
  const named = m.labels.filter((l) => l !== 'other')
  if (named.length === 0) return null
  return named.reduce((worst, l) => (m.f1[l] < m.f1[worst] ? l : worst))
}

export interface PairConfusion {
  /** Frames of `a` that the model called `b`, out of all the frames of `a` it got wrong. */
  readonly aCalledB: number
  readonly aMissed: number
  readonly aFrames: number
  /** Frames that were truly `b` among all the frames wrongly called `a`. */
  readonly bCalledA: number
  readonly wronglyCalledA: number
  readonly bFrames: number
  /** The label that true `b` frames are most often mistaken for (not necessarily `a`). */
  readonly bTopMistake: { readonly label: string; readonly frames: number }
}

/** How two behaviors are mistaken for each other, in both directions, from the confusion counts. Null if either is absent. */
export function pairConfusion(m: ModelMetrics, a: string, b: string): PairConfusion | null {
  const i = m.labels.indexOf(a)
  const j = m.labels.indexOf(b)
  if (i < 0 || j < 0 || i === j) return null
  const sum = (values: readonly number[]) => values.reduce((x, y) => x + y, 0)
  const column = (k: number) => m.confusion.map((row) => row[k])
  const top = m.confusion[j].reduce((best, v, k) => (k !== j && (best < 0 || v > m.confusion[j][best]) ? k : best), -1)
  return {
    aCalledB: m.confusion[i][j],
    aMissed: sum(m.confusion[i]) - m.confusion[i][i],
    aFrames: sum(m.confusion[i]),
    bCalledA: m.confusion[j][i],
    wronglyCalledA: sum(column(i)) - m.confusion[i][i],
    bFrames: sum(m.confusion[j]),
    bTopMistake: { label: m.labels[top], frames: m.confusion[j][top] },
  }
}
