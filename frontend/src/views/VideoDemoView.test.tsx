import { afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { frameAt, parsePredictions, VIDEO_RECORDINGS } from '../lib/videoDemo'
import { VideoDemoView } from './VideoDemoView'

const predictions = (id: string, condition: string, label: number) => ({
  video_id: id,
  condition,
  fps: 30,
  width: 1024,
  height: 768,
  n_frames: 1,
  mice: ['resident', 'intruder'],
  body_parts: ['nose'],
  behaviors: ['attack', 'investigation', 'mount', 'other'],
  labels: [label],
  confidence: [0.9],
  keypoints: [[[[1, 2]], [[3, 4]]]],
})

afterEach(() => vi.unstubAllGlobals())

describe('video demo data', () => {
  it('maps playback time to a frame and clamps both ends', () => {
    expect(frameAt(0, 30, 100)).toBe(0)
    expect(frameAt(0.1, 30, 100)).toBe(3)
    expect(frameAt(-1, 30, 100)).toBe(0)
    expect(frameAt(99, 30, 100)).toBe(99)
  })

  it('rejects a file for another recording or with arrays of the wrong length', () => {
    const [naive] = VIDEO_RECORDINGS
    const good = predictions(naive.id, naive.condition, 0)
    expect(parsePredictions(good, naive)).toBe(good)
    expect(() => parsePredictions({ ...good, video_id: 'x' }, naive)).toThrow(/expected form/)
    expect(() => parsePredictions({ ...good, labels: [] }, naive)).toThrow(/expected form/)
    expect(() => parsePredictions({ ...good, labels: [9] }, naive)).toThrow(/expected form/)
  })
})

describe('VideoDemoView', () => {
  it('shows the stored label, the not-live caption and the credit, and switches recordings', async () => {
    vi.stubGlobal('fetch', (url: string) => {
      const r = VIDEO_RECORDINGS.find((x) => url.endsWith(`${x.id}.json`))!
      return Promise.resolve(new Response(JSON.stringify(predictions(r.id, r.condition, r.condition === 'naive' ? 1 : 0))))
    })
    render(<VideoDemoView />)
    expect(await screen.findByText('investigation')).toBeVisible()
    expect(screen.getByRole('note')).toHaveTextContent(/not live inference.*pre-extracted pose data/i)
    expect(screen.getByText(/Zelikowsky, Michael Conoscenti/)).toBeVisible()

    await userEvent.selectOptions(screen.getByLabelText(/recording/i, { selector: 'select' }), 'stress')
    expect(await screen.findByText('attack')).toBeVisible()
    expect(screen.getByText('Condition: stress')).toBeVisible()
  })

  it('shows two different recordings side by side, each with its own video and label', async () => {
    vi.stubGlobal('fetch', (url: string) => {
      const r = VIDEO_RECORDINGS.find((x) => url.endsWith(`${x.id}.json`))!
      return Promise.resolve(new Response(JSON.stringify(predictions(r.id, r.condition, 0))))
    })
    render(<VideoDemoView />)
    const select = (name: RegExp) => screen.getByLabelText<HTMLSelectElement>(name, { selector: 'select' })
    // Pick, in single mode, the recording the right side starts with: the two sides must still differ.
    await userEvent.selectOptions(select(/^recording/i), 'stress')
    await userEvent.click(screen.getByRole('button', { name: 'Side by side' }))

    expect(screen.getByText('Condition: stress')).toBeVisible()
    expect(screen.getByText('Condition: naive')).toBeVisible()
    expect(screen.getByLabelText('stress recording')).not.toBe(screen.getByLabelText('naive recording'))
    expect(within(select(/right recording/i)).getByRole('option', { name: 'stress' })).toBeDisabled()

    const untouched = screen.getByLabelText('stress recording')
    await userEvent.selectOptions(select(/right recording/i), 'mated')
    expect(screen.getByText('Condition: mated')).toBeVisible()
    expect(screen.getByLabelText('stress recording')).toBe(untouched) // changing one side leaves the other playing
  })

  it('shows no probability bars, even for data that has probabilities', async () => {
    vi.stubGlobal('fetch', (url: string) => {
      const r = VIDEO_RECORDINGS.find((x) => url.endsWith(`${x.id}.json`))!
      const data = { ...predictions(r.id, r.condition, 0), probabilities: [[0.9, 0.05, 0.03, 0.02]] }
      return Promise.resolve(new Response(JSON.stringify(data)))
    })
    render(<VideoDemoView />)
    expect(await screen.findByText('attack')).toBeVisible()
    expect(screen.queryByRole('meter')).not.toBeInTheDocument()
    expect(screen.queryByText(/classifier confidence per behavior/i)).not.toBeInTheDocument()
  })

  it('says so when the files are missing', async () => {
    vi.stubGlobal('fetch', () => Promise.resolve(new Response('', { status: 404 })))
    render(<VideoDemoView />)
    expect(await screen.findByRole('alert')).toHaveTextContent(/HTTP 404/)
  })
})
