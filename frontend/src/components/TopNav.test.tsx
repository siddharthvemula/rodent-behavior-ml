import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { parseRoute } from '../lib/useRoute'
import { TopNav } from './TopNav'

const tools = () => screen.getByRole('button', { name: 'Tools' })
const studies = () => screen.getByRole('button', { name: 'Studies' })

describe('top bar', () => {
  it('reaches every item and every dropdown item by keyboard, in order', async () => {
    render(<TopNav current="home" onGuidedDemo={vi.fn()} />)
    const seen: string[] = []
    for (let i = 0; i < 20; i++) {
      await userEvent.tab()
      const el = document.activeElement as HTMLElement
      if (el === document.body) break
      seen.push(el.querySelector('strong')?.textContent ?? el.textContent!)
    }
    expect(seen).toEqual([
      'Rodent Behavior Analysis',
      'Menu',
      'Tools',
      'Behavior timeline',
      'Compare recordings',
      'Your video',
      'Studies',
      'Pharmacology demo',
      'Behavior groups',
      'Video demo',
      'How it works',
      'Data',
      'Guided demo',
    ])
  })

  it('opens on focus and closes on Escape, keeping focus on the button', async () => {
    render(<TopNav current="home" />)
    expect(tools()).toHaveAttribute('aria-expanded', 'false')
    tools().focus()
    await userEvent.tab()
    expect(tools()).toHaveAttribute('aria-expanded', 'true')
    await userEvent.keyboard('{Escape}')
    expect(tools()).toHaveAttribute('aria-expanded', 'false')
    expect(document.activeElement).toBe(tools())
    await userEvent.keyboard('{Enter}')
    expect(tools()).toHaveAttribute('aria-expanded', 'true')
  })

  it('opens on mouse hover, one menu at a time, and closes on an outside click', async () => {
    render(
      <>
        <TopNav current="home" />
        <p>outside</p>
      </>,
    )
    await userEvent.hover(tools())
    expect(tools()).toHaveAttribute('aria-expanded', 'true')
    await userEvent.click(tools()) // a click while hovering keeps it open
    expect(tools()).toHaveAttribute('aria-expanded', 'true')
    await userEvent.hover(studies())
    expect(studies()).toHaveAttribute('aria-expanded', 'true')
    expect(tools()).toHaveAttribute('aria-expanded', 'false')
    fireEvent.pointerDown(screen.getByText('outside'))
    expect(studies()).toHaveAttribute('aria-expanded', 'false')
  })

  it('marks the current page and opens the narrow-screen menu', async () => {
    render(<TopNav current="compare" />)
    const menu = screen.getByRole('navigation', { name: 'Main' })
    expect(menu.querySelector('[aria-current="page"] strong')).toHaveTextContent('Compare recordings')
    const burger = screen.getByRole('button', { name: 'Menu' })
    await userEvent.click(burger)
    expect(menu).toHaveAttribute('data-open', 'true')
    await userEvent.keyboard('{Escape}')
    expect(menu).toHaveAttribute('data-open', 'false')
    expect(within(menu).queryByRole('button', { name: 'Guided demo' })).toBeNull() // absent while the demo runs
  })
})

describe('hash routes', () => {
  it.each([
    ['', { page: 'home' }],
    ['#/', { page: 'home' }],
    ['#/timeline', { page: 'timeline' }],
    ['#/your-video', { page: 'yourvideo' }],
    ['#/video-demo', { page: 'video' }],
    ['#/data', { page: 'home', section: 'data' }],
    ['#/nothing', { page: 'home' }],
    ['#demo=3', null], // the guided demo's own address leaves the page alone
  ])('reads %j', (hash, route) => expect(parseRoute(hash)).toEqual(route))
})
