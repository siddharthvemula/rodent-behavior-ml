import { describe, expect, it } from 'vitest'
import raw from '../data/model_metrics.json'
import { loadModelMetrics, modelMetrics, rowNormalized, weakestBehavior } from './modelMetrics'

describe('modelMetrics', () => {
  it('loads the bundled held-out results', () => {
    expect(modelMetrics.labels).toEqual(['attack', 'investigation', 'mount', 'other'])
    expect(modelMetrics.nTest).toBe(19)
    expect(modelMetrics.macroF1.toFixed(3)).toBe('0.887')
    expect(modelMetrics.meanF1ExcludingOther.toFixed(3)).toBe('0.866')
    expect(modelMetrics.smoothingWindowFrames).toBe(31)
    expect(raw.seed).toBe(0)
    // Every score comes from the same run as the confusion matrix.
    const m = modelMetrics.confusion
    modelMetrics.labels.forEach((label, i) => {
      const total = m[i].reduce((a, b) => a + b, 0) + m.reduce((a, row) => a + row[i], 0)
      expect((2 * m[i][i]) / total).toBeCloseTo(modelMetrics.f1[label], 4)
    })
  })

  it('rejects a confusion matrix that does not match the labels', () => {
    expect(() => loadModelMetrics({ ...raw, confusion_rows_true_cols_pred: [[1, 2]] })).toThrow(/confusion matrix/)
  })

  it('normalizes each row to sum to 1 and survives an empty row', () => {
    const n = rowNormalized([[1, 3], [0, 0]])
    expect(n[0]).toEqual([0.25, 0.75])
    expect(n[1]).toEqual([0, 0])
    for (const row of rowNormalized(modelMetrics.confusion)) expect(row.reduce((a, b) => a + b, 0)).toBeCloseTo(1)
  })

  it('names the weakest named behavior, ignoring other', () => {
    expect(weakestBehavior(modelMetrics)).toBe('attack')
  })
})
