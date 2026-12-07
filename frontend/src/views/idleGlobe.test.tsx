import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { PredictOutcome } from '../api/types'
import type { VideoKeypointsClient } from '../lib/videoKeypoints'
import { CompareView } from './CompareView'
import { TimelineView } from './TimelineView'
import { YourVideoView } from './YourVideoView'

vi.mock('../lib/useHeldLoading', async (importOriginal) => {
  const real = await importOriginal<typeof import('../lib/useHeldLoading')>()
  return { ...real, useHeldLoading: (active: boolean) => real.useHeldLoading(active, 0, 0) }
})

const never = () => new Promise<never>(() => {})
const keypoints = (name: string) =>
  new File([JSON.stringify({ frame_rate: 30, frames: [{ mice: [{ nose: [1, 1] }, { nose: [2, 2] }] }] })], name, {
    type: 'application/json',
  })
const video = new File(['v'], 'clip.mp4', { type: 'video/mp4' })
const outcome: PredictOutcome = {
  segments: [],
  warnings: [],
  frames: { frame_rate: 30, classes: ['attack', 'investigation', 'mount', 'other'], probabilities: [[0.1, 0.7, 0.1, 0.1]] },
}
const estimator: VideoKeypointsClient = { available: () => Promise.resolve(true), estimate: never }

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => 'blob:local')
  URL.revokeObjectURL = vi.fn()
})

/** The globe with this caption, checked for its full markup. */
function expectGlobe(label: string, className: string) {
  const globe = screen.getByText(label, { selector: '.net-loader__label' }).parentElement!
  expect(globe).toHaveAttribute('role', 'status')
  expect(globe.getAttribute('class')).toBe(className)
  expect(globe.querySelector('canvas')).toHaveAttribute('aria-hidden', 'true')
  return globe
}
const IDLE = 'net-loader net-loader--idle'

describe('idle globe on Timeline and Compare recordings', () => {
  it('is unchanged on Timeline: after the form card, idle then working', async () => {
    const { container } = render(<TimelineView api={{ predict: never }} />)
    const globe = expectGlobe('Ready when you are', IDLE)
    expect(container.querySelector('form')!.nextElementSibling).toBe(globe)
    await userEvent.upload(screen.getByLabelText(/keypoints file/i), keypoints('a.json'))
    await userEvent.click(screen.getByRole('button', { name: /predict behaviors/i }))
    expectGlobe('Running behavior classifier…', 'net-loader')
  })

  it('is unchanged on Compare recordings: after the form card, idle then working', async () => {
    const { container } = render(<CompareView api={{ compare: never }} />)
    const globe = expectGlobe('Ready when you are', IDLE)
    expect(container.querySelector('form')!.nextElementSibling).toBe(globe)
    await userEvent.upload(screen.getByLabelText(/recording a/i), keypoints('a.json'))
    await userEvent.upload(screen.getByLabelText(/recording b/i), keypoints('b.json'))
    await userEvent.click(screen.getByRole('button', { name: /compare behaviors/i }))
    expectGlobe('Classifying both recordings…', 'net-loader')
  })
})

describe('idle globe on Your video', () => {
  async function submitFile() {
    await userEvent.upload(screen.getByLabelText('Video (MP4)'), video)
    await userEvent.upload(screen.getByLabelText('Keypoints file (JSON)'), keypoints('k.json'))
    await userEvent.click(screen.getByRole('button', { name: 'Analyze keypoints' }))
  }

  it('sits below the form card, and works while predicting', async () => {
    const { container } = render(<YourVideoView api={{ predict: never }} mockMode={false} />)
    const globe = expectGlobe('Ready when you are', IDLE)
    expect(container.querySelector('.card.yvideo')!.nextElementSibling).toBe(globe.parentElement)
    await submitFile()
    expectGlobe('Running behavior classifier…', 'net-loader')
  })

  it('is replaced by the results', async () => {
    const predict = () => Promise.resolve(outcome)
    const { container } = render(<YourVideoView api={{ predict }} mockMode={false} />)
    await submitFile()
    expect(await screen.findByText('investigation')).toBeVisible()
    expect(container.querySelector('.net-loader')).toBeNull()
    expect(container.querySelector('.yvideo__status')).toBeNull()
  })

  it('shows in the estimate mode too, beside the progress text while running', async () => {
    render(<YourVideoView api={{ predict: never }} mockMode={false} estimator={estimator} />)
    await userEvent.click(await screen.findByRole('button', { name: /estimate keypoints from my video/i }))
    expectGlobe('Ready when you are', IDLE)
    await userEvent.upload(screen.getByLabelText('Video (MP4)'), video)
    await userEvent.type(screen.getByLabelText('Access code'), 'test-code')
    await userEvent.click(screen.getByRole('button', { name: 'Estimate keypoints and analyze' }))
    expectGlobe('Working…', 'net-loader')
    expect(screen.getByText(/Estimating keypoints, then analyzing/)).toBeVisible()
  })
})
