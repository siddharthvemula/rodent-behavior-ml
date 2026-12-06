import { behaviorInfo } from '../lib/behaviorInfo'
import { buildColorMap } from '../lib/behaviors'

/**
 * One bar per behavior for the frame on screen, drawn from the classifier's own probabilities. Renders
 * nothing unless the row has exactly one number from 0 to 1 for every class.
 */
export function ProbabilityBars({
  classes,
  row,
  winner,
}: {
  readonly classes: readonly string[]
  readonly row: readonly number[] | undefined
  /** Index into `classes` of the predicted behavior. */
  readonly winner: number
}) {
  const valid =
    Array.isArray(row) && row.length === classes.length && row.every((p) => Number.isFinite(p) && p >= 0 && p <= 1)
  if (!valid) return null
  const colors = buildColorMap(classes)

  return (
    <div className="vbars">
      <ul>
        {classes.map((name, i) => {
          const { title } = behaviorInfo(name)
          const value = Math.round(row[i] * 100)
          const color = i === winner ? colors[name] : `color-mix(in srgb, ${colors[name]} 35%, transparent)`
          return (
            <li key={name} className={i === winner ? 'is-winner' : undefined}>
              <span aria-hidden="true">{title}</span>
              <span
                className="vbars__track"
                role="meter"
                aria-label={`${title} ${value}%`}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={value}
              >
                <span className="vbars__fill" style={{ width: `${row[i] * 100}%`, background: color }} />
              </span>
              <span className="vbars__value" aria-hidden="true">
                {value}%
              </span>
            </li>
          )
        })}
      </ul>
      <p className="vbars__caption">Classifier confidence per behavior (not accuracy)</p>
    </div>
  )
}
