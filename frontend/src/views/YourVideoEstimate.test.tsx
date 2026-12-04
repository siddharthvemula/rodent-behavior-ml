import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { PredictOutcome } from '../api/types'
import { createVideoKeypointsClient, ESTIMATE_LABEL, type VideoKeypointsClient } from '../lib/videoKeypoints'
import { readText } from '../lib/yourVideo'
import { YourVideoView } from './YourVideoView'

const TOGGLE = 'Estimate keypoints from my video (experimental)'
const mouse = { nose: [1000, 500] }
const estimate = {
  keypoints: { frame_rate: 30, frames: [{ mice: [mouse, mouse] }] },
  presence: { frames: 1, both_found: 0.95, resident_found: 0.97, intruder_found: 0.98 },
}
const outcome: PredictOutcome = {
  segments: [],
  warnings: [],
  frames: { frame_rate: 30, classes: ['attack', 'investigation', 'mount', 'other'], probabilities: [[0.1, 0.7, 0.1, 0.1]] },
}

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => 'blob:local')
  URL.revokeObjectURL = vi.fn()
})

async function start(estimator: VideoKeypointsClient, predict: (file: File) => Promise<PredictOutcome>) {
  render(<YourVideoView api={{ predict }} mockMode={false} estimator={estimator} />)
  await userEvent.click(await screen.findByRole('button', { name: TOGGLE }))
  await userEvent.upload(screen.getByLabelText('Video (MP4)'), new File(['v'], 'clip.mp4', { type: 'video/mp4' }))
  await userEvent.click(screen.getByRole('button', { name: 'Estimate keypoints and analyze' }))
}

describe('YourVideoView, estimating keypoints', () => {
  it('shows no toggle when the server cannot estimate', async () => {
    const available = vi.fn(() => Promise.resolve(false))
    render(<YourVideoView api={{ predict: vi.fn() }} mockMode={false} estimator={{ available, estimate: vi.fn() }} />)
    await vi.waitFor(() => expect(available).toHaveBeenCalled())
    expect(screen.queryByRole('button', { name: TOGGLE })).toBeNull()
    expect(screen.queryByText(ESTIMATE_LABEL)).toBeNull()
    expect(screen.getByLabelText('Keypoints file (JSON)')).toBeInTheDocument()
  })

  it('estimates, scales, predicts and replays under the experimental label', async () => {
    const predict = vi.fn<(file: File) => Promise<PredictOutcome>>(() => Promise.resolve(outcome))
    await start({ available: () => Promise.resolve(true), estimate: () => Promise.resolve(estimate) }, predict)
    expect(await screen.findByText('investigation')).toBeVisible()
    expect(screen.getByText(ESTIMATE_LABEL)).toBeVisible()
    expect(screen.getByText(/both mice found in 95\.0%/)).toBeVisible()
    expect(JSON.parse(await readText(predict.mock.calls[0][0])).frames[0].mice[0].nose).toEqual([773.77, 386.88])
  })

  it('shows the refusal and does not predict', async () => {
    const predict = vi.fn(() => Promise.resolve(outcome))
    const refusal = 'Both mice were found in only 84.2% of frames; at least 90% is needed.'
    await start({ available: () => Promise.resolve(true), estimate: () => Promise.reject(new Error(refusal)) }, predict)
    expect(await screen.findByRole('alert')).toHaveTextContent(refusal)
    expect(predict).not.toHaveBeenCalled()
  })

  it('treats a missing endpoint as unavailable and passes the server detail on', async () => {
    const reply = (status: number, body: string) => () => Promise.resolve(new Response(body, { status }))
    expect(await createVideoKeypointsClient('/api', reply(404, '<html>')).available()).toBe(false)
    expect(await createVideoKeypointsClient('/api', reply(200, '{"available":true}')).available()).toBe(true)
    const refused = createVideoKeypointsClient('/api', reply(422, '{"detail":"too dark"}'))
    await expect(refused.estimate(new File(['v'], 'v.mp4'))).rejects.toThrow('too dark')
  })
})
