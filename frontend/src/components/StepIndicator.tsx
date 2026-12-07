interface StepIndicatorProps {
  readonly steps: readonly string[]
  /** Index of the step in progress; `steps.length` when all are done. */
  readonly current: number
  /** A step this run does not need. */
  readonly skipped?: number
}

export function StepIndicator({ steps, current, skipped }: StepIndicatorProps) {
  return (
    <ol className="steps" aria-label="Progress">
      {steps.map((step, i) => {
        const state = i === skipped ? 'skipped' : i < current ? 'done' : i === current ? 'current' : 'todo'
        return (
          <li key={step} data-state={state} aria-current={state === 'current' ? 'step' : undefined}>
            <span className="steps__dot" aria-hidden="true">
              {state === 'done' ? '✓' : i + 1}
            </span>
            {step}
            {state === 'skipped' && <small>skipped</small>}
          </li>
        )
      })}
    </ol>
  )
}
