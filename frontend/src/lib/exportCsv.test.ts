import { describe, expect, it } from 'vitest'
import { parseJobStatus } from '../api/validate'
import { csvName, framesToCsv } from './exportCsv'

const frames = {
  frame_rate: 30,
  classes: ['attack', 'investigation', 'mount', 'other'],
  probabilities: [
    [0.1, 0.2, 0, 0.7],
    [0.9, 0.05, 0, 0.05],
  ],
}

describe('framesToCsv', () => {
  it('writes one row per frame with time, prediction and every class score', () => {
    expect(framesToCsv(frames).split('\r\n')).toEqual([
      'frame,time_seconds,predicted_behavior,confidence,prob_attack,prob_investigation,prob_mount,prob_other',
      '0,0.000,other,0.7000,0.1000,0.2000,0.0000,0.7000',
      '1,0.033,attack,0.9000,0.9000,0.0500,0.0000,0.0500',
      '',
    ])
  })

  it('names the file after the upload', () => {
    expect(csvName('mouse-01.json')).toBe('mouse-01-behaviors.csv')
    expect(csvName(undefined)).toBe('recording-behaviors.csv')
  })

  it('drops malformed frame data without failing the job', () => {
    const job = { job_id: 'j', status: 'done', result: [] }
    expect(parseJobStatus({ ...job, frames }).frames).toEqual(frames)
    expect(parseJobStatus({ ...job, frames: { ...frames, probabilities: [[1]] } }).frames).toBeUndefined()
    expect(parseJobStatus(job).frames).toBeUndefined()
  })
})
