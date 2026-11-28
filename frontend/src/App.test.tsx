import { describe, expect, it } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App from './App'

describe('App', () => {
  it('opens on the per-video timeline view', () => {
    render(<App />)
    expect(screen.getByRole('tab', { name: /timeline/i })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('heading', { name: /per-video behavior timeline/i })).toBeVisible()
  })

  it('shows a demo-mode banner only when serving canned data', () => {
    const { unmount } = render(<App mockMode />)
    expect(screen.getByRole('note')).toHaveTextContent(/demo mode.*canned sample data/i)
    unmount()

    render(<App mockMode={false} />)
    expect(screen.queryByRole('note')).not.toBeInTheDocument()
  })

  it('switches to the comparison view and keeps the timeline view state', async () => {
    render(<App />)
    const file = new File(['{}'], 'kept.json', { type: 'application/json' })
    const input = screen.getByLabelText<HTMLInputElement>(/keypoints file/i)
    await userEvent.upload(input, file)

    await userEvent.click(screen.getByRole('tab', { name: /compare recordings/i }))
    expect(screen.getByRole('heading', { name: /compare two recordings/i })).toBeVisible()
    expect(screen.queryByRole('heading', { name: /per-video behavior timeline/i })).not.toBeInTheDocument()

    await userEvent.click(screen.getByRole('tab', { name: /timeline/i }))
    expect(input.files?.[0]?.name).toBe('kept.json')
    expect(screen.getByRole('button', { name: /predict behaviors/i })).toBeEnabled()
  })

  it('puts the Summary/Detail toggle between the tab bar and the content, not in the header', () => {
    const { container } = render(<App />)
    const toggle = screen.getByRole('group', { name: /results view/i })
    const follows = (a: Element, b: Element) => Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)
    expect(container.querySelector('.app__header')).not.toContainElement(toggle)
    expect(follows(screen.getByRole('tablist'), toggle)).toBe(true)
    expect(follows(toggle, screen.getByRole('main'))).toBe(true)
  })

  it('has a Summary/Detail toggle that starts on Summary and switches', async () => {
    render(<App />)
    const group = screen.getByRole('group', { name: /results view/i })
    const summary = within(group).getByRole('button', { name: 'Summary' })
    const detail = within(group).getByRole('button', { name: 'Detail' })
    expect(summary).toHaveAttribute('aria-pressed', 'true')

    await userEvent.click(detail)
    expect(detail).toHaveAttribute('aria-pressed', 'true')
    expect(summary).toHaveAttribute('aria-pressed', 'false')
  })
})
