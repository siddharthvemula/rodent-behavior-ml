import { describe, expect, it } from 'vitest'
import checkRaw from '../data/classifier_check.json'
import { VARIANTS, classifierCheck, parseClassifierCheck, score } from './classifierCheck'
import { modelMetrics } from './modelMetrics'

const clone = () => JSON.parse(JSON.stringify(checkRaw))

describe('committed classifier_check.json', () => {
  it('compares against attack-class F1 on CalMS21, the same number the trust panel shows, not macro-F1', () => {
    const reference = classifierCheck.calms21_reference.attack_f1_seed0
    expect(classifierCheck.calms21_reference.seed).toBe(0)
    expect(reference).toBeCloseTo(modelMetrics.f1.attack, 4)
    expect(score(reference)).toBe('0.82')
    expect(score(reference)).not.toBe(score(modelMetrics.macroF1))
    // A reference whose F1 comes from a different run than its precision and recall is rejected.
    const mixed = clone()
    mixed.calms21_reference.attack_f1_seed0 = 0.8251592687684606
    expect(() => parseClassifierCheck(mixed)).toThrow(/does not match its precision and recall/)
  })

  it('keeps the headline numbers the page quotes', () => {
    const main = classifierCheck.variants.primary_scaled_all
    expect([score(main.scores.f1), ...main.ci95.f1.map(score)]).toEqual(['0.78', '0.74', '0.82'])
    expect(score(classifierCheck.variants.unscaled_all.scores.f1)).toBe('0.75')
    expect([main.n_recordings_with_human_attack, main.n_recordings]).toEqual([25, 50])
    expect(VARIANTS).toHaveLength(4)
  })
})

describe('parseClassifierCheck', () => {
  it('rejects a score that does not match its frame counts', () => {
    const d = clone()
    d.variants.primary_scaled_all.scores.f1 = 0.8
    expect(() => parseClassifierCheck(d)).toThrow(/does not match its frame counts|does not contain/)
  })

  it('rejects an interval that misses its estimate, a missing slice and a missing section', () => {
    const a = clone()
    a.variants.unscaled_all.ci95.f1 = [0.9, 0.95]
    expect(() => parseClassifierCheck(a)).toThrow(/does not contain its estimate/)
    const b = clone()
    delete b.variants.scaled_shifted
    expect(() => parseClassifierCheck(b)).toThrow(/scaled_shifted is missing/)
    expect(() => parseClassifierCheck({})).toThrow(/malformed/)
  })
})
