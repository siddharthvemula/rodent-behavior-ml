import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { PredictOutcome } from '../api/types'
import { plainError, readText, SCALE_1024X768 } from '../lib/yourVideo'
import { YourVideoView } from './YourVideoView'

// These tests are about what the view renders, not how long the loader is held; the hold has its own tests.
vi.mock('../lib/useHeldLoading', async (importOriginal) => {
  const real = await importOriginal<typeof import('../lib/useHeldLoading')>()
  return { ...real, useHeldLoading: (active: boolean) => real.useHeldLoading(active, 0, 0) }
})

const mouse = { nose: [1000, 500], ear_left: [null, null] }
const json = JSON.stringify({ frame_rate: 30, frames: [{ mice: [mouse, mouse] }] })
const outcome: PredictOutcome = {
  segments: [],
  warnings: ['Short recording (4.0 s)'],
  frames: { frame_rate: 30, classes: ['attack', 'investigation', 'mount', 'other'], probabilities: [[0.1, 0.7, 0.1, 0.1]] },
}

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => 'blob:local')
  URL.revokeObjectURL = vi.fn()
})
afterEach(() => vi.restoreAllMocks())

async function analyze(predict: (file: File) => Promise<PredictOutcome>, { scale = true, text = json } = {}) {
  render(<YourVideoView api={{ predict }} mockMode={false} />)
  await userEvent.upload(screen.getByLabelText('Video (MP4)'), new File(['v'], 'clip.mp4', { type: 'video/mp4' }))
  const file = new File([text], 'k.json', { type: 'application/json' })
  await userEvent.upload(screen.getByLabelText('Keypoints file (JSON)'), file)
  if (!scale) await userEvent.click(screen.getByRole('checkbox'))
  await userEvent.click(screen.getByRole('button', { name: 'Analyze keypoints' }))
  return file
}

const sentNose = async (file: File) => JSON.parse(await readText(file)).frames[0].mice[0]

describe('YourVideoView', () => {
  it('scales the request by default, then plays the local video with label, score and warnings', async () => {
    const predict = vi.fn<(file: File) => Promise<PredictOutcome>>(() => Promise.resolve(outcome))
    expect(SCALE_1024X768).toBeCloseTo(0.7738, 4)
    await analyze(predict)
    expect(await screen.findByText('investigation')).toBeVisible()
    expect(screen.getByText('model score 70%')).toBeVisible()
    expect(screen.getByRole('meter', { name: 'Investigation 70%' })).toBeVisible()
    expect(screen.getAllByRole('meter')).toHaveLength(4)
    expect(screen.getByText('Short recording (4.0 s)')).toBeVisible()
    expect(screen.getByLabelText('Your video')).toHaveAttribute('src', 'blob:local')
    expect(screen.getByRole('note')).toHaveTextContent(/your video is not analyzed and stays in your browser/i)
    const sent = await sentNose(predict.mock.calls[0][0])
    expect(sent.nose).toEqual([773.77, 386.88])
    expect(sent.ear_left).toEqual([null, null])

    const probe = screen.getByTestId('video-probe')
    Object.defineProperty(probe, 'duration', { value: 60 })
    fireEvent.loadedMetadata(probe)
    expect(screen.getByText(/keypoints cover/)).toBeVisible()
  })

  it('shows the results section below the replay, without the experimental line', async () => {
    const segments = [{ start_time: 0, end_time: 4, behavior_label: 'investigation', confidence: 0.7 }]
    await analyze(() => Promise.resolve({ ...outcome, segments }))
    const results = await screen.findByRole('region', { name: 'Results for your video' })
    expect(screen.getByLabelText('Your video').compareDocumentPosition(results)).toBe(Node.DOCUMENT_POSITION_FOLLOWING)
    expect(results).toHaveTextContent('not accuracy')
    expect(results).not.toHaveTextContent('experimental video model')
  })

  it('sends the file untouched when the box is unchecked', async () => {
    const predict = vi.fn<(file: File) => Promise<PredictOutcome>>(() => Promise.resolve(outcome))
    const file = await analyze(predict, { scale: false })
    await screen.findByText('investigation')
    expect(predict.mock.calls[0][0]).toBe(file)
  })

  it('explains a rejected file in plain language', async () => {
    const predict = vi.fn(() => Promise.reject(new Error("Backend returned 422: recording is only 1.0 s")))
    await analyze(predict)
    expect(await screen.findByRole('alert')).toHaveTextContent('The recording is too short.')
  })

  it('does not call the API for a file that is not JSON', async () => {
    const predict = vi.fn(() => Promise.resolve(outcome))
    await analyze(predict, { text: 'x,y' })
    expect(await screen.findByRole('alert')).toHaveTextContent(/wrong format/i)
    expect(predict).not.toHaveBeenCalled()
  })

  it('words the other API errors plainly', () => {
    expect(plainError("Backend returned 422: mouse 0 'nose' is missing for 9 frames in a row")).toMatch(/^The tracking has a gap/)
    expect(plainError("Backend returned 413: 'file' is over the 4 MiB limit")).toMatch(/^The file is too large/)
    expect(plainError("Backend returned 415: 'file' is not a keypoints JSON file")).toMatch(/expected keypoints format/)
  })
})

describe('YourVideoView video size', () => {
  async function pick(width: number, height: number) {
    render(<YourVideoView api={{ predict: () => Promise.resolve(outcome) }} mockMode={false} />)
    await userEvent.upload(screen.getByLabelText('Video (MP4)'), new File(['v'], 'clip.mp4', { type: 'video/mp4' }))
    const probe = screen.getByTestId('video-probe')
    Object.defineProperties(probe, { videoWidth: { value: width }, videoHeight: { value: height } })
    fireEvent.loadedMetadata(probe)
    return screen.getByRole('checkbox')
  }

  it.each([
    [1024, 768, true],
    [1024, 570, false],
  ])('sets the box from a %ix%i video and warns only if overridden', async (width, height, checked) => {
    const box = await pick(width, height)
    expect(box).toHaveProperty('checked', checked)
    expect(screen.queryByRole('alert')).toBeNull()
    await userEvent.click(box)
    expect(box).toHaveProperty('checked', !checked) // the manual choice sticks
    expect(screen.getByRole('alert')).toHaveTextContent(/dots may be misplaced/)
    await userEvent.click(box)
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('warns about any other size', async () => {
    const box = await pick(640, 480)
    expect(box).toBeChecked()
    expect(screen.getByRole('alert')).toHaveTextContent(/640x480.*1024x768 top-view setup.*unreliable/)
    await userEvent.click(box)
    expect(box).not.toBeChecked()
  })
})
