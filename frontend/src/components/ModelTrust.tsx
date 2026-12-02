import type { CSSProperties } from 'react'
import { buildColorMap } from '../lib/behaviors'
import { behaviorInfo } from '../lib/behaviorInfo'
import { modelMetrics, pairConfusion, rowNormalized, type ModelMetrics } from '../lib/modelMetrics'
import { orderLabels } from '../lib/summary'

interface ModelTrustProps {
  /** A behavior to call out (e.g. the one the Compare headline is about). */
  readonly highlight?: string | null
  readonly metrics?: ModelMetrics
}

const f1 = (v: number) => v.toFixed(2)
/** The two overall scores are shown to three decimals. */
const overall = (v: number) => v.toFixed(3)
const FRAME_RATE = 30
const pct = (v: number) => `${Math.round(v * 100)}%`
const count = (n: number) => n.toLocaleString('en-US')
const share = (part: number, whole: number) => pct(whole > 0 ? part / whole : 0)
const name = (label: string) => behaviorInfo(label).title.toLowerCase()

/** The model's known weak spot, called out in the matrix and in words. */
const PAIR = ['attack', 'investigation'] as const
const isPair = (truth: string, pred: string) => truth !== pred && PAIR.some((p) => p === truth) && PAIR.some((p) => p === pred)

/** Collapsible card: how well the classifier did on recordings it never saw during training. */
export function ModelTrust({ highlight = null, metrics = modelMetrics }: ModelTrustProps) {
  const labels = orderLabels([...metrics.labels])
  const colors = buildColorMap(labels)
  const index = new Map(metrics.labels.map((l, i) => [l, i]))
  const normalized = rowNormalized(metrics.confusion)
  const highlighted = highlight && metrics.f1[highlight] !== undefined ? highlight : null
  const info = highlighted ? behaviorInfo(highlighted) : null
  const weak = pairConfusion(metrics, ...PAIR)

  return (
    <details className="trust" data-demo="model-trust">
      <summary>
        <span className="trust__title">How much to trust this</span>
        <span className="muted small">
          Tested on {metrics.nTest} recordings the model never saw · macro-F1 over all four labels, including “other”:{' '}
          {overall(metrics.macroF1)}
          {weak && ' · can confuse attack with investigation'}
        </span>
      </summary>

      <div className="trust__body">
        {info && highlighted && (
          <p className="trust__callout">
            This result is about <strong>{info.title.toLowerCase()}</strong>. On the test set, the deployed model’s F1 for it was {f1(metrics.f1[highlighted])} (1.00 is perfect). Its
            “percent of recording” was off by about ±{Math.max(1, Math.round(metrics.timeShareError[highlighted] * 100))} {Math.round(metrics.timeShareError[highlighted] * 100) <= 1 ? 'point' : 'points'} on average.
          </p>
        )}

        <section aria-label="Score and time-share error by behavior">
          <h4 className="viz-heading">By behavior</h4>
          <p className="muted small viz-sub">
            Score = F1 for that behavior alone, not the overall macro-F1 (1.00 is perfect). Time-share error = mean absolute error of the “percent of
            recording” per test recording. Scores, errors and counts on this card are from the deployed model, except the two reference baselines at the bottom.
          </p>
          <table className="data-table trust__table">
            <thead>
              <tr>
                <th scope="col">Behavior</th>
                <th scope="col" className="trust__bar-col">Score (F1)</th>
                <th scope="col" className="num">Time-share error</th>
              </tr>
            </thead>
            <tbody>
              {labels.map((l) => (
                <tr key={l} className={l === highlighted ? 'is-highlight' : ''}>
                  <th scope="row">
                    <span className="swatch" style={{ background: colors[l] }} aria-hidden="true" />
                    {behaviorInfo(l).title}
                  </th>
                  <td className="trust__bar-col" aria-label={`F1 ${f1(metrics.f1[l])}`}>
                    <div className="meter" aria-hidden="true" style={{ ['--beh' as string]: colors[l] } as CSSProperties}>
                      <span className="meter__track">
                        <span className="meter__fill" style={{ width: `${metrics.f1[l] * 100}%` }} />
                      </span>
                      <span className="meter__value">{f1(metrics.f1[l])}</span>
                    </div>
                  </td>
                  <td className="num">±{(metrics.timeShareError[l] * 100).toFixed(1)} pts</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section aria-label="What the model mixes up">
          <h4 className="viz-heading">What it mixes up</h4>
          <p className="muted small viz-sub">
            Each row: of the frames that truly were that behavior, the share the model labeled as each column. The diagonal is correct. Counts are from
            the deployed model on all {metrics.nTest} test recordings.
          </p>
          {weak && (
            <div className="weak-spot" data-testid="weak-spot">
              <h5 className="weak-spot__title">Weak spot: telling attack from investigation</h5>
              <ul>
                <li>
                  <strong>Missed attacks.</strong> Of the {count(weak.aMissed)} attack frames it got wrong, {count(weak.aCalledB)} (
                  {share(weak.aCalledB, weak.aMissed)}) were called investigation.
                </li>
                <li>
                  <strong>False attacks.</strong> Of the {count(weak.wronglyCalledA)} frames it wrongly called attack,{' '}
                  {count(weak.bCalledA)} ({share(weak.bCalledA, weak.wronglyCalledA)}) were really investigation.
                </li>
                {weak.bTopMistake.label !== PAIR[0] && (
                  <li>
                    <strong>The other direction is different.</strong> Real investigation is mistaken for {name(weak.bTopMistake.label)}{' '}
                    ({share(weak.bTopMistake.frames, weak.bFrames)}) more often than for attack ({share(weak.bCalledA, weak.bFrames)}).
                  </li>
                )}
              </ul>
              <p className="muted small">
                <span className="weak-spot__key" aria-hidden="true" /> Outlined squares in the table: attack and investigation mistaken
                for each other, with the number of frames.
              </p>
            </div>
          )}
          <div className="matrix-wrap">
            <table className="matrix" aria-label="Confusion matrix for the deployed model, percent of true frames">
              <thead>
                <tr>
                  <td />
                  <th scope="col" colSpan={labels.length} className="matrix__axis">Model said…</th>
                </tr>
                <tr>
                  <td />
                  {labels.map((l) => (
                    <th key={l} scope="col">{behaviorInfo(l).title}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {labels.map((truth) => (
                  <tr key={truth}>
                    <th scope="row">{behaviorInfo(truth).title}</th>
                    {labels.map((pred) => {
                      const v = normalized[index.get(truth)!][index.get(pred)!]
                      return (
                        <td
                          key={pred}
                          className={truth === pred ? 'is-diag' : weak && isPair(truth, pred) ? 'is-weak' : ''}
                          style={{ ['--v' as string]: v } as CSSProperties}
                          title={`${pct(v)} of true ${truth} frames were labeled ${pred}`}
                        >
                          {pct(v)}
                          {weak && isPair(truth, pred) && (
                            <span className="matrix__count">
                              {count(metrics.confusion[index.get(truth)!][index.get(pred)!])} frames
                            </span>
                          )}
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="matrix__side muted small" aria-hidden="true">Truth ↓</p>
          </div>
        </section>

        <p className="muted small trust__foot" data-testid="overall-definition">
          {overall(metrics.macroF1)} is the deployed model (one training run), with all test frames pooled and about{' '}
          {Math.round(metrics.smoothingWindowFrames / FRAME_RATE)}-second smoothing ({metrics.smoothingWindowFrames} frames at {FRAME_RATE} fps). It
          averages F1 over attack, investigation, mount and “other”. CalMS21’s own Task 1 score leaves out “other”:{' '}
          {overall(metrics.meanF1ExcludingOther)}. Use {overall(metrics.meanF1ExcludingOther)} to compare with CalMS21’s published scores.
        </p>

        <p className="muted small trust__foot">
          For reference, on the same four-label macro-F1, always guessing “other” scores {f1(metrics.baselines.alwaysOther)} and one model trained on
          shuffled labels scores {f1(metrics.baselines.shuffled)}.
          These results come from {metrics.dataset} (trained on {metrics.nTrain} recordings, tested on {metrics.nTest}) in one lab's setup, so
          accuracy on other cameras or arenas may be lower.
        </p>
      </div>
    </details>
  )
}
