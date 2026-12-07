import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { FilePicker } from '../components/FilePicker'
import type { VideoKeypointsClient } from '../lib/videoKeypoints'
import { YourVideoView } from './YourVideoView'

const never = () => new Promise<never>(() => {})
const estimator: VideoKeypointsClient = { available: () => Promise.resolve(true), estimate: never }
const steps = () =>
  within(screen.getByRole('list', { name: 'Progress' }))
    .getAllByRole('listitem')
    .map((li) => li.dataset.state)

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => 'blob:local')
  URL.revokeObjectURL = vi.fn()
})

describe('drop area', () => {
  it('shows the chosen file, and marks a refused one with its message', async () => {
    const onChange = vi.fn()
    const { container } = render(<FilePicker label="Keypoints file (JSON)" onChange={onChange} />)
    const zone = container.querySelector('.dropzone')!
    expect(zone).toHaveAttribute('data-state', 'empty')
    await userEvent.upload(screen.getByLabelText('Keypoints file (JSON)'), new File(['{}'], 'a.json'))
    expect(zone).toHaveAttribute('data-state', 'chosen')
    expect(zone).toHaveTextContent('a.json')
    fireEvent.change(screen.getByLabelText('Keypoints file (JSON)'), { target: { files: [new File(['x'], 'a.csv')] } })
    expect(zone).toHaveAttribute('data-state', 'invalid')
    expect(screen.getByRole('alert')).toHaveTextContent('a.csv is a CSV')
    expect(onChange).toHaveBeenLastCalledWith(null)
  })

  it('refuses a dropped file that is not a video', () => {
    render(<YourVideoView api={{ predict: never }} mockMode={false} />)
    const file = new File(['{}'], 'k.json', { type: 'application/json' })
    fireEvent.change(screen.getByLabelText('Video (MP4)'), { target: { files: [file] } })
    expect(screen.getByRole('alert')).toHaveTextContent('k.json is not a video. Choose an MP4.')
    expect(screen.queryByTestId('video-probe')).toBeNull()
  })
})

describe('Your video step indicator', () => {
  it('skips Estimate with a keypoints file', async () => {
    render(<YourVideoView api={{ predict: never }} mockMode={false} />)
    expect(steps()).toEqual(['current', 'skipped', 'todo'])
    await userEvent.upload(screen.getByLabelText('Video (MP4)'), new File(['v'], 'c.mp4', { type: 'video/mp4' }))
    await userEvent.upload(screen.getByLabelText('Keypoints file (JSON)'), new File(['{"frames":[]}'], 'k.json'))
    await userEvent.click(screen.getByRole('button', { name: 'Analyze keypoints' }))
    expect(steps()).toEqual(['done', 'skipped', 'current'])
  })

  it('moves to Estimate while estimating, with the access code still hidden', async () => {
    render(<YourVideoView api={{ predict: never }} mockMode={false} estimator={estimator} />)
    await userEvent.click(await screen.findByRole('button', { name: /estimate keypoints from my video/i }))
    expect(steps()).toEqual(['current', 'todo', 'todo'])
    await userEvent.upload(screen.getByLabelText('Video (MP4)'), new File(['v'], 'c.mp4', { type: 'video/mp4' }))
    expect(screen.getByLabelText('Access code')).toHaveAttribute('type', 'password')
    await userEvent.type(screen.getByLabelText('Access code'), 'test-code')
    await userEvent.click(screen.getByRole('button', { name: 'Estimate keypoints and analyze' }))
    expect(steps()).toEqual(['done', 'current', 'todo'])
  })
})
