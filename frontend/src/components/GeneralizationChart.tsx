import { useState } from 'react'
import { VARIANTS, score, type ClassifierCheck } from '../lib/classifierCheck'

const W = 460
const ROW_H = 40
const M = { top: 28, right: 46, bottom: 46, left: 164 }
const PLOT_W = W - M.left - M.right

/**
 * Attack F1 on the other lab, one row per slice, each with its 95% interval, against the CalMS21 test score. A dot
 * plot, so the axis may start above zero; it widens downward if an interval ever needs it.
 */
export function GeneralizationChart({ check }: { readonly check: ClassifierCheck }) {
  const [active, setActive] = useState<number | null>(null)
  const rows = VARIANTS.map((v) => ({ ...v, f1: check.variants[v.key].scores.f1, ci: check.variants[v.key].ci95.f1 }))
  const reference = check.calms21_reference.attack_f1_seed0
  const lo = Math.min(0.6, Math.floor(Math.min(reference, ...rows.map((r) => r.ci[0])) * 10) / 10)
  const ticks = Array.from({ length: Math.round((1 - lo) * 10) + 1 }, (_, i) => lo + i / 10)
  const x = (v: number) => M.left + ((v - lo) / (1 - lo)) * PLOT_W
  const y = (i: number) => M.top + ROW_H * (i + 0.5)
  const H = M.top + ROW_H * rows.length + M.bottom
  const describe = (i: number) =>
    `${rows[i].title}, ${rows[i].note}: attack F1 ${score(rows[i].f1)}, 95% CI ${score(rows[i].ci[0])} to ${score(rows[i].ci[1])}`

  return (
    <figure className="pharm-chart pharm-chart--wide gen-chart">
      <figcaption className="pharm-chart__title">Attack F1 at the other lab</figcaption>
      <div className="pharm-chart__plot">
        <svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label="Attack F1 at the other lab, with 95% intervals, against the same model’s attack F1 on the CalMS21 test set">
          {ticks.map((t) => (
            <g key={t}>
              <line className="pharm-grid" x1={x(t)} x2={x(t)} y1={M.top} y2={H - M.bottom} />
              <text className="pharm-axis" x={x(t)} y={H - M.bottom + 18} textAnchor="middle">
                {t.toFixed(1)}
              </text>
            </g>
          ))}
          <line className="gen-chart__reference" x1={x(reference)} x2={x(reference)} y1={M.top - 6} y2={H - M.bottom} />
          <text className="pharm-axis pharm-axis--ink" x={x(reference)} y={M.top - 12} textAnchor="middle">
            CalMS21 attack F1 {score(reference)}
          </text>
          <text className="pharm-axis pharm-axis--muted" x={M.left + PLOT_W / 2} y={H - 6} textAnchor="middle">
            Attack F1 (axis starts at {lo.toFixed(1)})
          </text>
          {rows.map((r, i) => (
            <g key={r.key} data-testid="generalization-row">
              <text className="pharm-axis pharm-axis--ink" x={M.left - 10} y={y(i) - 7} textAnchor="end" dominantBaseline="middle">
                {r.title}
              </text>
              <text className="pharm-axis" x={M.left - 10} y={y(i) + 10} textAnchor="end" dominantBaseline="middle">
                {r.note}
              </text>
              <line className="pharm-ci gen-chart__ci" x1={x(r.ci[0])} x2={x(r.ci[1])} y1={y(i)} y2={y(i)} />
              <circle className="pharm-ring" cx={x(r.f1)} cy={y(i)} r={6.5} />
              <circle className="gen-chart__dot" cx={x(r.f1)} cy={y(i)} r={4.5} />
              <text className="pharm-axis pharm-axis--ink" x={W - M.right + 10} y={y(i)} dominantBaseline="middle">
                {score(r.f1)}
              </text>
              <rect
                className="pharm-hit"
                x={0}
                y={y(i) - ROW_H / 2}
                width={W}
                height={ROW_H}
                fill="transparent"
                tabIndex={0}
                aria-label={describe(i)}
                onPointerEnter={() => setActive(i)}
                onPointerLeave={() => setActive(null)}
                onFocus={() => setActive(i)}
                onBlur={() => setActive(null)}
              />
            </g>
          ))}
        </svg>
        {active !== null && (
          <div className="pharm-tip pharm-tip--rich" role="status" style={{ left: '50%', top: `${(y(active) / H) * 100}%` }}>
            {describe(active)}
          </div>
        )}
      </div>
    </figure>
  )
}
