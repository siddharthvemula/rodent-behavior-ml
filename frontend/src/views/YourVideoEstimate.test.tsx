import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { PredictOutcome } from '../api/types'
import {
  CLOUD_DIFFERENCE_NOTE,
  CLOUD_UPLOAD_NOTE,
  createVideoKeypointsClient,
  ESTIMATE_LABEL,
  MAX_VIDEO_BYTES,
  type VideoKeypointsClient,
} from '../lib/videoKeypoints'
import { readText } from '../lib/yourVideo'
import { YourVideoView } from './YourVideoView'

// These tests are about what the view renders, not how long the loader is held; the hold has its own tests.
vi.mock('../lib/useHeldLoading', async (importOriginal) => {
  const real = await importOriginal<typeof import('../lib/useHeldLoading')>()
  return { ...real, useHeldLoading: (active: boolean) => real.useHeldLoading(active, 0, 0) }
})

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
  await userEvent.type(screen.getByLabelText('Access code'), 'test-code')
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

  it('adds the experimental line to the results in this mode', async () => {
    const segments = [{ start_time: 0, end_time: 4, behavior_label: 'investigation', confidence: 0.7 }]
    await start({ available: () => Promise.resolve(true), estimate: () => Promise.resolve(estimate) }, () =>
      Promise.resolve({ ...outcome, segments }),
    )
    const results = await screen.findByRole('region', { name: 'Results for your video' })
    expect(results).toHaveTextContent('Keypoints come from our experimental video model, which did not pass our tracking bar')
  })

  it('shows the refusal and does not predict', async () => {
    const predict = vi.fn(() => Promise.resolve(outcome))
    const refusal = 'Both mice were found in only 84.2% of frames; at least 90% is needed.'
    await start({ available: () => Promise.resolve(true), estimate: () => Promise.reject(new Error(refusal)) }, predict)
    expect(await screen.findByRole('alert')).toHaveTextContent(refusal)
    expect(predict).not.toHaveBeenCalled()
  })

  it('needs a code, in a password box, and sends it only as a header', async () => {
    const estimate_ = vi.fn(() => Promise.reject(new Error('Wrong or missing access code.')))
    render(
      <YourVideoView api={{ predict: vi.fn() }} mockMode={false} estimator={{ available: () => Promise.resolve(true), estimate: estimate_ }} />,
    )
    await userEvent.click(await screen.findByRole('button', { name: TOGGLE }))
    await userEvent.upload(screen.getByLabelText('Video (MP4)'), new File(['v'], 'clip.mp4', { type: 'video/mp4' }))
    const submit = screen.getByRole('button', { name: 'Estimate keypoints and analyze' })
    expect(submit).toBeDisabled()
    expect(screen.getByLabelText('Access code')).toHaveAttribute('type', 'password')
    expect(screen.getByText(CLOUD_DIFFERENCE_NOTE)).toBeVisible()
    await userEvent.type(screen.getByLabelText('Access code'), 'test-code')
    await userEvent.click(submit)
    expect(await screen.findByRole('alert')).toHaveTextContent('Wrong or missing access code.')
    expect(estimate_).toHaveBeenCalledWith(expect.any(File), 'test-code')
    expect(JSON.stringify([{ ...localStorage }, { ...sessionStorage }])).not.toContain('test-code')
  })

  it('puts the code in a header and refuses oversize files and unsendable codes without calling', async () => {
    const fetchImpl = vi.fn<typeof fetch>(() => Promise.resolve(new Response('{"detail":"no"}', { status: 401 })))
    const client = createVideoKeypointsClient('https://video.example/api', fetchImpl)
    await expect(client.estimate(new File(['v'], 'v.mp4'), 'test-code')).rejects.toThrow('no')
    expect(fetchImpl.mock.calls[0][0]).toBe('https://video.example/api/video-to-keypoints')
    expect(fetchImpl.mock.calls[0][1]?.headers).toEqual({ 'X-Access-Code': 'test-code' })
    await expect(client.estimate(new File(['v'], 'v.mp4'), 'café')).rejects.toThrow(/cannot be sent/)
    const big = new File(['v'], 'big.mp4')
    Object.defineProperty(big, 'size', { value: MAX_VIDEO_BYTES + 1 })
    await expect(client.estimate(big, 'test-code')).rejects.toThrow(/25 MB/)
    expect(fetchImpl).toHaveBeenCalledTimes(1)
  })

  it.each([
    [false, 'Your video is sent to the server running this app and deleted there after processing.'],
    [true, CLOUD_UPLOAD_NOTE],
  ])('says where the video goes (separate server: %s)', async (separateServer, sentence) => {
    const estimator = { separateServer, available: () => Promise.resolve(true), estimate: vi.fn() }
    render(<YourVideoView api={{ predict: vi.fn() }} mockMode={false} estimator={estimator} />)
    await userEvent.click(await screen.findByRole('button', { name: TOGGLE }))
    const banner = screen.getAllByRole('note')[0]
    expect(banner.textContent).toBe(
      `Not live inference. This replays analysis computed from keypoints estimated from your video. ${sentence}`,
    )
  })

  it.each([
    ['', false],
    ['https://video.example/api', true],
  ])('uses the separate server only when its address is set (%j)', async (address, expected) => {
    vi.stubEnv('VITE_VIDEO_KEYPOINTS_BASE_URL', address)
    vi.resetModules()
    const { videoKeypointsApi } = await import('../lib/videoKeypoints')
    expect(videoKeypointsApi.separateServer).toBe(expected)
    vi.unstubAllEnvs()
  })

  it('treats a missing endpoint as unavailable and passes the server detail on', async () => {
    const reply = (status: number, body: string) => () => Promise.resolve(new Response(body, { status }))
    expect(await createVideoKeypointsClient('/api', reply(404, '<html>')).available()).toBe(false)
    expect(await createVideoKeypointsClient('/api', reply(200, '{"available":true}')).available()).toBe(true)
    const refused = createVideoKeypointsClient('/api', reply(422, '{"detail":"too dark"}'))
    await expect(refused.estimate(new File(['v'], 'v.mp4'), 'test-code')).rejects.toThrow('too dark')
  })
})
