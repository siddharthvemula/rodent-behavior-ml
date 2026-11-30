import checkRaw from '../data/classifier_check.json'

/** Shapes of frontend/src/data/classifier_check.json (behavior_groups/classifier_check.py). Only what the UI reads. */
export type VariantId = 'primary_scaled_all' | 'scaled_unshifted' | 'scaled_shifted' | 'unscaled_all'

/** Reading order. The first is the headline result, fixed in the analysis script. */
export const VARIANTS: readonly { readonly key: VariantId; readonly title: string; readonly note: string }[] = [
  { key: 'primary_scaled_all', title: 'All recordings', note: 'rescaled (headline)' },
  { key: 'scaled_unshifted', title: 'Unshifted only', note: 'rescaled' },
  { key: 'scaled_shifted', title: 'Time-shifted only', note: 'rescaled' },
  { key: 'unscaled_all', title: 'All recordings', note: 'unrescaled (raw pixels)' },
]

export interface Counts {
  readonly tp: number
  readonly fp: number
  readonly fn: number
  readonly tn: number
  readonly human_bouts: number
  readonly human_bouts_detected: number
  readonly pred_runs: number
  readonly pred_runs_correct: number
}

export interface Scores {
  readonly precision: number
  readonly recall: number
  readonly f1: number
  readonly bout_recall: number
  readonly bout_precision: number
}

export interface Variant {
  readonly n_recordings: number
  readonly n_recordings_with_human_attack: number
  readonly counts: Counts
  readonly scores: Scores
  readonly ci95: Readonly<Record<keyof Scores, readonly number[]>>
  readonly average_precision: number
  readonly average_precision_ci95: readonly number[]
  /** Share of frames the humans marked as attack. */
  readonly prevalence: number
}

export interface GroupSlice {
  readonly n_recordings: number
  readonly counts: Counts
  readonly scores: Scores
}

export interface ClassifierCheck {
  readonly protocol: {
    readonly scale_factor: number
    readonly reference_resident_body_length_px: number
    readonly jellyfish_resident_body_length_px: number
  }
  readonly calms21_reference: {
    /** Attack-class F1 (not macro-F1) of the deployed seed-0 model on CalMS21's held-out test set. */
    readonly attack_f1_seed0: number
    readonly seed: number
    readonly attack_precision_seed0: number
    readonly attack_recall_seed0: number
  }
  readonly variants: Readonly<Record<VariantId, Variant>>
  readonly by_group_scaled: Readonly<Record<'naive' | 'stress' | 'isolation' | 'mated', GroupSlice>>
  readonly recording_level: { readonly n: number; readonly spearman_human_vs_predicted_attack_fraction: number }
}

function bad(path: string, why: string): never {
  throw new Error(`classifier_check.json: ${path} ${why}`)
}

function share(v: unknown, path: string): number {
  if (typeof v !== 'number' || !Number.isFinite(v) || v < 0 || v > 1) bad(path, 'is not a number between 0 and 1')
  return v
}

function interval(v: unknown, estimate: number, path: string) {
  if (!Array.isArray(v) || v.length !== 2) bad(path, 'is not a [low, high] pair')
  if (share(v[0], `${path}[0]`) > estimate || share(v[1], `${path}[1]`) < estimate) bad(path, 'does not contain its estimate')
}

/** Validates the committed JSON so a bad regeneration fails loudly in tests, like parseGroupComparison. */
export function parseClassifierCheck(input: unknown): ClassifierCheck {
  const d = input as ClassifierCheck
  if (!d?.variants || !d.calms21_reference || !d.protocol || !d.by_group_scaled || !d.recording_level)
    bad('', 'is malformed (missing sections)')
  const ref = d.calms21_reference
  const f1 = share(ref.attack_f1_seed0, 'calms21_reference.attack_f1_seed0')
  const p = share(ref.attack_precision_seed0, 'calms21_reference.attack_precision_seed0')
  const r = share(ref.attack_recall_seed0, 'calms21_reference.attack_recall_seed0')
  // The three reference figures must come from one run.
  if (!(Math.abs((2 * p * r) / (p + r) - f1) <= 1e-9)) bad('calms21_reference', 'F1 does not match its precision and recall')
  for (const { key } of VARIANTS) {
    const v = d.variants[key]
    if (!v) bad(key, 'is missing')
    for (const name of ['precision', 'recall', 'f1', 'bout_recall', 'bout_precision'] as const)
      interval(v.ci95[name], share(v.scores[name], `${key}.scores.${name}`), `${key}.ci95.${name}`)
    interval(v.average_precision_ci95, share(v.average_precision, `${key}.average_precision`), `${key}.average_precision_ci95`)
    share(v.prevalence, `${key}.prevalence`)
    const c = v.counts
    if (Math.abs((2 * c.tp) / (2 * c.tp + c.fp + c.fn) - v.scores.f1) > 1e-9) bad(`${key}.scores.f1`, 'does not match its frame counts')
    if (c.human_bouts_detected > c.human_bouts || c.pred_runs_correct > c.pred_runs) bad(`${key}.counts`, 'has more hits than bouts')
    if (v.n_recordings_with_human_attack > v.n_recordings) bad(`${key}.n_recordings_with_human_attack`, 'exceeds the recordings')
  }
  return d
}

export const classifierCheck: ClassifierCheck = parseClassifierCheck(checkRaw)

export const score = (v: number) => v.toFixed(2)
