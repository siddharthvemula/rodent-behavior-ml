import { behaviorInfo } from './behaviorInfo'
import { score, type ClassifierCheck } from './classifierCheck'
import { clipById, demoCompareResult, disagreementSpans, type DemoClip, type DemoClips } from './demoClips'
import { PRIMARY_SPECS, primaryMetric, summarizeComparisons, type DoseResponse } from './doseResponse'
import { CONTRASTS, GROUPS, GROUP_LABEL, familyOutcome, type GroupComparison } from './groupComparison'
import { weakestBehavior, type ModelMetrics } from './modelMetrics'
import { summarizeComparison } from './summary'
import { DEMO_FLOW, type DemoFlowStep, type DemoTab } from './demoFlow'

/**
 * The guided demo, as data: nine steps, about five or six minutes. Every number the presenter says is built from the
 * committed data files (precomputed predictions and annotations, model metrics, dose-response and group statistics), so the
 * script cannot drift from what the screen shows. Every step carries a caveat: a step cannot be added without
 * saying what it does not show.
 *
 * Clips are only ever called "Clip A" and "Clip B", and the text never frames them as an experiment's groups.
 */
export type { DemoTab }

export interface DemoStep extends DemoFlowStep {
  readonly title: string
  readonly say: readonly string[]
  /** What this step does NOT show. Required. */
  readonly caveat: string
}

interface StepText {
  readonly title: string
  readonly say: readonly string[]
  readonly caveat: string
}

export interface DemoInputs {
  readonly clips: DemoClips
  readonly metrics: ModelMetrics
  readonly stats: DoseResponse
  readonly groups: GroupComparison
  readonly check: ClassifierCheck
}

const pct = (v: number) => `${Math.round(v * 100)}%`
const title = (label: string) => behaviorInfo(label).title.toLowerCase()

/** The behavior the model most often calls something else, for a true behavior: "mixes it up with X". */
export function mostConfusedWith(metrics: ModelMetrics, label: string): string | null {
  const i = metrics.labels.indexOf(label)
  if (i < 0) return null
  let best = -1
  metrics.confusion[i].forEach((v, j) => {
    if (j !== i && (best < 0 || v > metrics.confusion[i][best])) best = j
  })
  return best < 0 ? null : metrics.labels[best]
}

export function buildDemoScript({ clips, metrics, stats, groups, check }: DemoInputs): DemoStep[] {
  const outcome = familyOutcome(groups)
  const groupMice = GROUPS.reduce((sum, g) => sum + groups.design.groups[g], 0)
  const a = clipById(clips, 'clip_a')
  const b = clipById(clips, 'clip_b')
  const aSlot = (label: string) => a.agreement.time_share_predicted[label] ?? 0
  const aTrue = (label: string) => a.agreement.time_share_annotated[label] ?? 0
  const bDisagree = disagreementSpans(b).reduce((s, x) => s + (x.end - x.start), 0) / b.source.seconds
  const f1 = (c: DemoClip, label: string) => c.agreement.per_class_f1[label] ?? null
  const bInvF1 = f1(b, 'investigation')
  const bAtkF1 = f1(b, 'attack')
  // Said only if this clip's own scores support it; the numbers themselves are in the clip panel.
  const attackBetter = bAtkF1 !== null && bInvF1 !== null && bAtkF1 > bInvF1
  const weakest = weakestBehavior(metrics) ?? 'attack'
  const confused = mostConfusedWith(metrics, weakest)
  // The comparison step narrates the same "biggest change" the screen's headline shows (same function), not a
  // behavior of our own choosing, so the card and the hero number can never disagree.
  const compare = summarizeComparison(demoCompareResult(clips))
  const lead = compare.lead
  const signed = (v: number) => `${v < 0 ? '\u2212' : '+'}${Math.abs(Math.round(v * 100))}`
  const leadRange = lead ? clips.compare_intervals.difference[lead.label] : null
  const spec = (k: string) => PRIMARY_SPECS.find((s) => s.key === k)!
  const sentence = (k: 'distance_arena_widths' | 'immobility_pct') => `${spec(k).title}: ${summarizeComparisons(primaryMetric(stats, k), spec(k))}`

  const text: Record<string, StepText> = {
    intro: {
      title: 'Scoring behavior by hand does not scale',
      say: [
        'Researchers label social behavior in video by hand. It is slow, and different people draw the lines in different places.',
        'This tool reads the pose keypoints of two mice and labels each moment as attack, investigation, mount or other.',
      ],
      caveat: 'A research demo of automated scoring. It does not diagnose anything, and it is not evidence that any intervention works.',
    },
    timeline: {
      title: 'A behavior timeline from pose data',
      say: [
        `Clip A is ${Math.round(a.source.seconds)} seconds of a recording the model never trained on.`,
        `The model spends ${pct(aSlot('investigation'))} of it on investigation and ${pct(aSlot('mount'))} on mount. The human annotators had ${pct(aTrue('investigation'))} and ${pct(aTrue('mount'))}.`,
        'Hover the strip to see each bout and how confident the model was.',
      ],
      caveat: 'One short clip, shown as an example. The overall test score is on the “How much to trust it” step.',
    },
    confidence: {
      title: 'It shows where it is unsure',
      say: [
        'The Detail view adds a confidence lane under the timeline.',
        'Low-confidence stretches are hatched on the strip: those are the ones worth a human look.',
      ],
      caveat: 'Confidence is the model’s own estimate. It is not a measured error rate.',
    },
    agreement: {
      title: 'Checked against human annotators',
      say: [
        `Clip B is the attack-heavy clip: ${pct(b.agreement.time_share_annotated.attack ?? 0)} of it is annotated as attack.`,
        `On this clip alone, the model agrees with the human annotator on ${pct(b.agreement.accuracy)} of video frames.${attackBetter ? ' It does better on attack than on investigation.' : ''} The panel shows a score for each behavior.`,
        `The striped lane marks the ${pct(bDisagree)} of the clip where the model and the annotators disagree.`,
      ],
      caveat: 'Mount never occurs in this clip, so it has no score. One 100 second clip says little about performance on the full test set.',
    },
    compare: {
      title: 'Comparing two recordings',
      say: [
        lead && leadRange
          ? `The same classifier runs on both clips. The biggest change is ${title(lead.label)}: ${pct(lead.control)} of Clip A, ${pct(lead.treated)} of Clip B (${signed(lead.difference)} points; 95% interval ${signed(leadRange[0])} to ${signed(leadRange[1])}).`
          : 'The same classifier runs on both clips.',
        ...(compare.alsoNoted ? [compare.alsoNoted] : []),
        'The whiskers show how stable each clip’s own estimate is, not whether two animals differ.',
      ],
      caveat: 'Clip A and Clip B are two arbitrary recordings, not groups from an experiment. This view does not measure the effect of anything.',
    },
    trust: {
      title: 'How much to trust it',
      say: [
        `On ${metrics.nTest} recordings never used for training, the deployed model’s macro-F1 over all four labels, including “other”, is ${metrics.macroF1.toFixed(3)}. Leaving out “other”, as CalMS21 does, it is ${metrics.meanF1ExcludingOther.toFixed(3)}.`,
        `The weakest behavior is ${title(weakest)} (${title(weakest)} F1 ${metrics.f1[weakest].toFixed(2)}, not the overall score)${confused ? `, which the model mixes up mostly with ${title(confused)}` : ''}.`,
      ],
      caveat: `These scores come from ${metrics.nTest} test recordings from one lab’s setup. They don’t show how the model would do on other cameras or arenas.`,
    },
    pharmacology: {
      title: 'A separate dataset: dose and movement',
      say: [
        'Different data, and no classifier here: real yohimbine dose groups, 32 mice, measured from tracked body position.',
        sentence('distance_arena_widths'),
        sentence('immobility_pct'),
      ],
      caveat: 'These statistics describe these 32 mice only. With 8 per group only large effects can be detected, so “not significant” does not mean “no effect”.',
    },
    groups: {
      title: 'A third dataset: groups of mice',
      say: [
        `Another lab’s recordings of ${groupMice} mice in four groups: ${GROUPS.map((g) => GROUP_LABEL[g].toLowerCase()).join(', ')}. Its own scorers marked the behaviors, and our classifier is not used in this comparison.`,
        `The analysis code lists ${outcome.total} comparisons of the other ${CONTRASTS.length} groups with naive mice. After correcting for that many tests, ${outcome.significant === 0 ? 'none' : outcome.significant} held up.`,
        `Before correction, ${outcome.rawBelowAlpha} had a p-value below ${groups.design.alpha}. About ${outcome.expectedByChance.toFixed(1)} would be expected by chance alone.`,
        'Separately, we compared our classifier’s attack calls on these recordings with this lab’s human scoring. The lab is connected to CalMS21’s, so this isn’t a fully independent test.',
      ],
      caveat: `Observed group differences, not proof of what stress, isolation or mating cause. With only ${groups.design.groups.naive} naive mice, finding nothing does not show the groups are the same.`,
    },
    close: {
      title: 'What to take away',
      say: [
        'Automated behavior scoring that shows its confidence and its mistakes.',
        'In repeated checks on the training data, richer movement measurements helped a little. The other model settings, attack weightings and smoothing methods we compared showed no clear gain.',
        `${title(weakest)[0].toUpperCase()}${title(weakest).slice(1)} is the weakest behavior and the place to improve first.`,
        `Attack spotting only, not the overall score: against human scoring from a connected lab, the model scored ${score(check.variants.primary_scaled_all.scores.f1)} with rescaling (positions resized so mouse size matches the training videos) and ${score(check.variants.unscaled_all.scores.f1)} without. Both are frame-level scores pooled over ${check.variants.primary_scaled_all.n_recordings} recordings (${check.variants.primary_scaled_all.n_recordings_with_human_attack} with attacks), from archive keypoints, not our video model. The 95% interval for ${score(check.variants.primary_scaled_all.scores.f1)} is ${check.variants.primary_scaled_all.ci95.f1.map(score).join(' to ')}. It isn’t a fully independent test.`,
      ],
      caveat: `Research output on public data: CalMS21 for the classifier and the yohimbine open-field set for the dose groups (both CC BY 4.0), and DANDI 000564 for the mouse groups (${groups.dataset.license}).`,
    },
  }
  return DEMO_FLOW.map((flow) => ({ ...flow, ...text[flow.id] }))
}
