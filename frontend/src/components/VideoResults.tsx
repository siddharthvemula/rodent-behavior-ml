import { useState } from 'react'
import type { BehaviorSegment } from '../api/types'
import { buildColorMap, summarizeTimeline } from '../lib/behaviors'
import { orderLabels } from '../lib/summary'
import { BehaviorKey } from './BehaviorKey'
import { BoutStats } from './BoutStats'
import { Donut } from './Donut'
import { TimelineRibbon } from './TimelineRibbon'

const isUsable = (s: BehaviorSegment) =>
  typeof s?.behavior_label === 'string' &&
  Number.isFinite(s.start_time) &&
  Number.isFinite(s.end_time) &&
  s.end_time > s.start_time &&
  s.confidence >= 0 &&
  s.confidence <= 1

/**
 * The Your video tab's charts, drawn with the Timeline tab's components from the server's segments. All of
 * them need the same list, so a missing or malformed one renders nothing at all.
 */
export function VideoResults({
  segments,
  estimated,
}: {
  readonly segments: readonly BehaviorSegment[] | undefined
  /** The keypoints were estimated from the video by the experimental model. */
  readonly estimated: boolean
}) {
  const [active, setActive] = useState<string | null>(null)
  if (!Array.isArray(segments) || segments.length === 0 || !segments.every(isUsable)) return null

  const { totals } = summarizeTimeline(segments)
  const labels = orderLabels(totals.map((t) => t.label))
  const colors = buildColorMap(labels)

  return (
    <section className="summary" aria-label="Results for your video">
      <h3>Results for your video</h3>
      <div className="chart-card">
        <header className="chart-card__header">
          <h3>Behavior over time</h3>
        </header>
        <TimelineRibbon segments={segments} interactive={{ active, onActiveChange: setActive }} />
        <BehaviorKey labels={labels} colors={colors} active={active} onActiveChange={setActive} />
      </div>
      <div className="chart-card">
        <header className="chart-card__header">
          <h3>Time per behavior</h3>
        </header>
        <Donut
          name="Your video"
          slices={totals.map((t) => ({ label: t.label, value: t.share, color: colors[t.label] }))}
          defaultLabel={totals[0].label}
          active={active}
          onActiveChange={setActive}
        />
      </div>
      <div className="chart-card">
        <BoutStats segments={segments} />
      </div>
      <p className="muted">
        Model predictions for your video. There are no human labels for an uploaded video, so these show what the
        classifier predicted, not accuracy.
      </p>
      {estimated && (
        <p className="muted">
          Keypoints come from our experimental video model, which did not pass our tracking bar, so these results may be
          wrong.
        </p>
      )}
    </section>
  )
}
