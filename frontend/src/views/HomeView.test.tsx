import { describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import groups from '../data/group_comparison.json'
import openField from '../data/open_field.json'
import clips from '../data/demo_clips.json'
import { classifierCheck } from '../lib/classifierCheck'
import { doseResponse } from '../lib/doseResponse'
import { buildDemoScript } from '../lib/demoScript'
import { demoClips } from '../lib/demoData'
import { groupComparison } from '../lib/groupComparison'
import { modelMetrics } from '../lib/modelMetrics'
import { DATASETS } from '../lib/site'
import { ESTIMATE_LABEL } from '../lib/videoKeypoints'
import { HomeView } from './HomeView'

describe('home page', () => {
  it('offers the timeline tool, the video demo and the guided demo', async () => {
    const start = vi.fn()
    render(<HomeView onGuidedDemo={start} />)
    expect(screen.getAllByRole('link', { name: 'Open the timeline tool' })[0]).toHaveAttribute('href', '#/timeline')
    expect(screen.getByRole('link', { name: 'See the video demo' })).toHaveAttribute('href', '#/video-demo')
    await userEvent.click(screen.getAllByRole('button', { name: 'Guided demo' })[0])
    expect(start).toHaveBeenCalled()
  })

  it('states the limits with the same figures as the experimental notice, and no other scores', () => {
    const { container } = render(<HomeView onGuidedDemo={vi.fn()} />)
    const limits = screen.getByRole('region', { name: 'What it can and cannot do' })
    expect(limits).toHaveTextContent('attack F1 is 0.50 with keypoints from video and 0.82 with MARS keypoints')
    expect(ESTIMATE_LABEL).toContain('attack F1 is 0.50 with keypoints from video and 0.82 with MARS keypoints')
    expect(container.textContent!.match(/\b0\.\d+/g)).toEqual(['0.50', '0.82'])
  })

  it('repeats the scope wording the app already uses', () => {
    render(<HomeView onGuidedDemo={vi.fn()} />)
    const script = buildDemoScript({ clips: demoClips, metrics: modelMetrics, stats: doseResponse, groups: groupComparison, check: classifierCheck })
    expect(screen.getByRole('region', { name: 'What it can and cannot do' })).toHaveTextContent(script[0].caveat)
  })

  it('credits each dataset with the address and license its data file records', () => {
    render(<HomeView onGuidedDemo={vi.fn()} />)
    const data = screen.getByRole('region', { name: 'Built on open data' })
    for (const d of DATASETS) {
      expect(within(data).getByRole('heading', { name: d.name })).toBeInTheDocument()
      expect(data.querySelector(`a[href="${d.url}"]`)).not.toBeNull()
      expect(data.querySelector(`a[href="${d.licenseUrl}"]`)).not.toBeNull()
    }
    expect(DATASETS.map((d) => d.url)).toEqual([clips.attribution.url, openField.dataset.url, groups.dataset.url])
  })
})
