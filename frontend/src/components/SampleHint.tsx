interface SampleHintProps {
  /** Compare takes two files, so also say that the samples are not experimental groups. */
  readonly comparing?: boolean
}

/** Download links for the two sample clips, with the attribution CC BY 4.0 requires. */
export function SampleHint({ comparing = false }: SampleHintProps) {
  return (
    <div className="muted small">
      <p>
        No file handy? Download{' '}
        <a href="/samples/clip_a.json" download>
          sample A
        </a>{' '}
        or{' '}
        <a href="/samples/clip_b.json" download>
          sample B
        </a>{' '}
        (100 s each), then choose it below. Sample A has no human-labeled attack; sample B has many.
        {comparing && ' They are two clips from different animals, not groups from an experiment.'}
      </p>
      <p>
        Samples from CalMS21 (first 100 s, coordinates rounded to 0.1 px),{' '}
        <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">
          CC BY 4.0
        </a>
        .{' '}
        <a href="https://data.caltech.edu/records/s0vdx-0k302" target="_blank" rel="noreferrer">
          Source
        </a>
        . Sun et al., “The Multi-Agent Behavior Dataset: Mouse Dyadic Social Interactions”, arXiv:2104.02710.
      </p>
    </div>
  )
}
