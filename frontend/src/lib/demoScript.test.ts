import { describe, expect, it } from 'vitest'
import { demoCompareResult, clipById } from './demoClips'
import { demoClips } from './demoData'
import { classifierCheck } from './classifierCheck'
import { buildDemoScript, mostConfusedWith } from './demoScript'
import { doseResponse } from './doseResponse'
import { familyOutcome, groupComparison } from './groupComparison'
import { modelMetrics } from './modelMetrics'
import { summarizeComparison } from './summary'

const script = buildDemoScript({ clips: demoClips, metrics: modelMetrics, stats: doseResponse, groups: groupComparison, check: classifierCheck })
const byId = (id: string) => script.find((s) => s.id === id)!
const text = (id: string) => [byId(id).title, ...byId(id).say, byId(id).caveat].join(' ')

describe('demo script structure', () => {
  it('is the nine planned steps, in order, with unique ids', () => {
    expect(script.map((s) => s.id)).toEqual(['intro', 'timeline', 'confidence', 'agreement', 'compare', 'trust', 'pharmacology', 'groups', 'close'])
    expect(new Set(script.map((s) => s.id)).size).toBe(script.length)
  })

  it('opens and closes on interludes; every other step highlights something on the page', () => {
    expect(script[0].kind).toBe('interlude')
    expect(script[script.length - 1].kind).toBe('interlude')
    for (const s of script) {
      if (s.kind === 'screen') expect(s.target, s.id).toMatch(/^[a-z-]+$/)
      else expect(s.target, s.id).toBeNull()
    }
  })

  it('gives every step something to say AND something it does not show (a caveat is mandatory)', () => {
    for (const s of script) {
      expect(s.title.length, s.id).toBeGreaterThan(5)
      expect(s.say.length, s.id).toBeGreaterThanOrEqual(1)
      expect(s.caveat.length, `${s.id} caveat`).toBeGreaterThan(30)
    }
  })

  it('shows the human annotations only on the agreement step, on Clip B, where the attribution lives', () => {
    expect(script.filter((s) => s.showAgreement).map((s) => [s.id, s.clip])).toEqual([['agreement', 'clip_b']])
  })

  it('never uses wording that frames the clips as an experiment', () => {
    for (const s of script) expect(text(s.id), s.id).not.toMatch(/control|treat/i)
  })
})

describe('numbers come from the data, not from the script', () => {
  it('the timeline step quotes Clip A’s predicted and annotated shares', () => {
    const a = clipById(demoClips, 'clip_a').agreement
    const t = text('timeline')
    expect(t).toContain(`${Math.round(a.time_share_predicted.investigation * 100)}% of it on investigation`)
    expect(t).toContain(`The human annotators had ${Math.round(a.time_share_annotated.investigation * 100)}%`)
  })

  it('the agreement step quotes Clip B’s frame agreement and names the weaker behavior without per-class scores', () => {
    const b = clipById(demoClips, 'clip_b').agreement
    const t = text('agreement')
    expect(t).toContain(`On this clip alone, the model agrees with the human annotator on ${Math.round(b.accuracy * 100)}% of video frames`)
    // The weak behavior is still said, in words, and only because the clip's own scores support it.
    expect(b.per_class_f1.attack!).toBeGreaterThan(b.per_class_f1.investigation!)
    expect(t).toContain('It does better on attack than on investigation. The panel shows a score for each behavior.')
    // The card is in the Summary view: no jargon, and the two per-behavior scores stay in the clip panel.
    expect(t).not.toMatch(/F1/)
    expect(t).not.toContain(b.per_class_f1.attack!.toFixed(2))
    expect(t).not.toContain(b.per_class_f1.investigation!.toFixed(2))
    expect(byId('agreement').caveat).toMatch(/Mount never occurs/)
  })

  it('the comparison step narrates the same biggest change as the on-screen headline', () => {
    const lead = summarizeComparison(demoCompareResult(demoClips)).lead!
    const t = text('compare')
    expect(t).toContain(`${Math.round(lead.control * 100)}% of Clip A`)
    expect(t).toContain(`${Math.round(lead.treated * 100)}% of Clip B`)
    expect(byId('compare').caveat).toMatch(/not groups from an experiment/)
  })

  it('the trust step quotes the shipped model’s test score and number of test recordings', () => {
    const t = text('trust')
    expect(t).toContain('the deployed model’s macro-F1 over all four labels, including “other”, is 0.887.')
    expect(t).toContain('Leaving out “other”, as CalMS21 does, it is 0.866.')
    expect(t).toContain('The weakest behavior is attack (attack F1 0.82, not the overall score), which the model mixes up mostly with investigation.')
    expect(t).toContain(`${modelMetrics.nTest} recordings`)
    // No interval claim: committed code computes no test interval. The caveat states the scope instead.
    expect(byId('trust').caveat).toBe(
      'These scores come from 19 test recordings from one lab’s setup. They don’t show how the model would do on other cameras or arenas.',
    )
    expect(t).not.toMatch(/plausibly|points higher or lower|confidence interval|95%/i)
  })

  it('the pharmacology step repeats the page’s own sentences, with their Holm p-values', () => {
    const t = text('pharmacology')
    expect(t).toMatch(/Distance traveled: .*Holm p/)
    expect(t).toMatch(/Time immobile: .*Holm p/)
    expect(byId('pharmacology').caveat).toMatch(/32 mice only/)
  })

  it('the groups step quotes the page’s own family outcome, and does not read a null as “no difference”', () => {
    const out = familyOutcome(groupComparison)
    const t = text('groups')
    expect(t).toContain('50 mice')
    expect(t).toContain(`The analysis code lists ${out.total} comparisons`)
    expect(t).not.toMatch(/we planned|before the groups were compared/i)
    expect(t).toContain('none held up')
    expect(t).toContain(`${out.rawBelowAlpha} had a p-value below 0.05. About ${out.expectedByChance.toFixed(1)}`)
    expect(t).toMatch(/our classifier is not used in this comparison/)
    expect(byId('groups').caveat).toMatch(/does not show the groups are the same/)
  })

  it('the groups step introduces the other-lab check before the close step quotes its scores', () => {
    const say = byId('groups').say
    expect(say[say.length - 1]).toMatch(/our classifier’s attack calls on these recordings with this lab’s human scoring.*connected to CalMS21’s/)
    // "independent" may appear only in the approved denial.
    expect(say[say.length - 1]).toContain('this isn’t a fully independent test')
    expect(text('groups').replace('isn’t a fully independent test', '')).not.toMatch(/independent/i)
    // "these recordings" has to be true: the check runs on every mouse the step counts.
    const mice = Object.values(groupComparison.design.groups).reduce((a, b) => a + b, 0)
    expect(classifierCheck.variants.primary_scaled_all.n_recordings).toBe(mice)
  })

  it('the close step reports both other-lab attack scores and never calls that lab independent', () => {
    const say = byId('close').say
    expect(say).toHaveLength(4)
    expect(say[3]).toMatch(/^Attack spotting only, not the overall score:/)
    expect(say[3]).toContain('a connected lab, the model scored 0.78 with rescaling (positions resized so mouse size matches the training videos) and 0.75 without.')
    expect(say[3]).toContain('Both are frame-level scores pooled over 50 recordings (25 with attacks), from archive keypoints, not our video model.')
    expect(say[3]).toContain('The 95% interval for 0.78 is 0.74 to 0.82.')
    expect(say[3]).toContain('It isn’t a fully independent test.')
    expect(text('close').replace('isn’t a fully independent test', '')).not.toMatch(/independent/i)
    // Summary view: plain words, and no pointer to details this view does not show.
    expect(text('close')).not.toMatch(/F1|cross-validation|Detail view|about 0\.01|sequence model/i)
  })

  it('the close step attributes all three datasets with their licenses', () => {
    expect(byId('close').caveat).toMatch(/CalMS21.*yohimbine.*CC BY 4\.0.*DANDI 000564.*CC-BY-NC-SA-4\.0/)
  })
})

describe('mostConfusedWith', () => {
  it('names the behavior a true behavior is most often mistaken for', () => {
    expect(mostConfusedWith(modelMetrics, 'attack')).toBe('investigation')
    const m = { ...modelMetrics, labels: ['a', 'b', 'c'], confusion: [[5, 1, 9], [0, 4, 0], [0, 0, 3]] }
    expect(mostConfusedWith(m, 'a')).toBe('c')
    expect(mostConfusedWith(m, 'nope')).toBeNull()
  })
})
