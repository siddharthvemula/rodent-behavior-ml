import type { FramePredictions } from '../api/types'

const quote = (text: string) => (/[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text)

/** One row per frame: time, predicted behavior, its score, then every class's score. */
export function framesToCsv({ frame_rate, classes, probabilities }: FramePredictions): string {
  const header = ['frame', 'time_seconds', 'predicted_behavior', 'confidence', ...classes.map((c) => `prob_${c}`)]
  const rows = probabilities.map((row, i) => {
    const best = row.indexOf(Math.max(...row))
    return [i, (i / frame_rate).toFixed(3), quote(classes[best]), row[best].toFixed(4), ...row.map((p) => p.toFixed(4))].join(',')
  })
  return [header.map(quote).join(','), ...rows].join('\r\n') + '\r\n'
}

export function csvName(sourceName: string | undefined): string {
  const stem = sourceName?.replace(/\.[^.]*$/, '')
  return `${stem || 'recording'}-behaviors.csv`
}

export function downloadCsv(name: string, csv: string): void {
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = name
  document.body.append(link)
  link.click()
  link.remove()
  // Revoking in the same task can cancel the download in some browsers.
  setTimeout(() => URL.revokeObjectURL(url), 0)
}
