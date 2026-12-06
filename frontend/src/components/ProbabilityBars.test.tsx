import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ProbabilityBars } from './ProbabilityBars'

const classes = ['attack', 'investigation', 'mount', 'other']
const fills = (container: HTMLElement) => [...container.querySelectorAll<HTMLElement>('.vbars__fill')]

describe('ProbabilityBars', () => {
  it('shows a titled, labelled percentage per class that adds to about 100', () => {
    const { container } = render(<ProbabilityBars classes={classes} row={[0.1234, 0.6021, 0.0512, 0.2233]} winner={1} />)
    const meters = screen.getAllByRole('meter')
    expect(meters.map((m) => m.getAttribute('aria-label'))).toEqual([
      'Attack 12%',
      'Investigation 60%',
      'Mounting 5%',
      'Other 22%',
    ])
    for (const text of ['Attack', 'Investigation', 'Mounting', 'Other', '12%', '60%', '5%', '22%']) {
      expect(screen.getByText(text)).toBeVisible()
    }
    const total = fills(container).reduce((sum, el) => sum + parseFloat(el.style.width), 0)
    expect(total).toBeCloseTo(100, 1)
    expect(screen.getByText('Classifier confidence per behavior (not accuracy)')).toBeVisible()
  })

  it('fills only the winner in the full behavior color and mutes the rest', () => {
    const { container } = render(<ProbabilityBars classes={classes} row={[0.1, 0.1, 0.7, 0.1]} winner={2} />)
    const colors = fills(container).map((el) => el.style.background)
    expect(colors[2]).toBe('var(--beh-mount)')
    for (const i of [0, 1, 3]) expect(colors[i]).toContain('color-mix')
    expect(container.querySelector('li.is-winner')).toHaveTextContent('Mounting')
  })

  it.each([
    ['missing', undefined],
    ['empty', []],
    ['too short', [0.5, 0.5]],
    ['not a number', [0.5, NaN, 0.2, 0.3]],
    ['null entry', [0.5, null, 0.2, 0.3]],
    ['out of range', [1.5, 0, 0, 0]],
    ['not a list', 0.5],
  ])('renders nothing when the row is %s', (_, row) => {
    const { container } = render(<ProbabilityBars classes={classes} row={row as number[] | undefined} winner={0} />)
    expect(container).toBeEmptyDOMElement()
  })
})
