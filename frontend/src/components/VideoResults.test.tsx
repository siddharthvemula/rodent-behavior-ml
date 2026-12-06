import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import type { BehaviorSegment } from '../api/types'
import { VideoResults } from './VideoResults'

const segments: BehaviorSegment[] = [
  { start_time: 0, end_time: 3, behavior_label: 'investigation', confidence: 0.8 },
  { start_time: 3, end_time: 4, behavior_label: 'mount', confidence: 0.55 },
]
const CAPTION =
  'Model predictions for your video. There are no human labels for an uploaded video, so these show what the classifier predicted, not accuracy.'
const EXPERIMENTAL =
  'Keypoints come from our experimental video model, which did not pass our tracking bar, so these results may be wrong.'

describe('VideoResults', () => {
  it('draws the timeline, donut and bout table with the caption, and no model accuracy card', () => {
    render(<VideoResults segments={segments} estimated={false} />)
    expect(screen.getByRole('img', { name: /^Behavior timeline/ })).toBeInTheDocument()
    expect(screen.getByRole('img', { name: 'Your video: Investigation 75%, Mounting 25%' })).toBeInTheDocument()
    expect(screen.getByRole('table', { name: 'Bouts and confidence by behavior' })).toBeInTheDocument()
    expect(screen.getByText(CAPTION)).toBeVisible()
    expect(screen.queryByText(EXPERIMENTAL)).not.toBeInTheDocument()
    expect(screen.queryByText(/test recording|F1/i)).not.toBeInTheDocument()
  })

  it('adds the experimental line for estimated keypoints', () => {
    render(<VideoResults segments={segments} estimated />)
    expect(screen.getByText(CAPTION)).toBeVisible()
    expect(screen.getByText(EXPERIMENTAL)).toBeVisible()
  })

  it.each([
    ['missing', undefined],
    ['empty', []],
    ['not a list', {}],
    ['a null entry', [null]],
    ['a non-numeric time', [{ ...segments[0], end_time: NaN }]],
    ['no length', [{ ...segments[0], end_time: 0 }]],
    ['no label', [{ ...segments[0], behavior_label: undefined }]],
    ['no confidence', [{ ...segments[0], confidence: undefined }]],
  ])('renders nothing when the segments are %s', (_, value) => {
    const { container } = render(<VideoResults segments={value as BehaviorSegment[] | undefined} estimated />)
    expect(container).toBeEmptyDOMElement()
  })
})
