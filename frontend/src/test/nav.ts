import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect } from 'vitest'

/** Follows a page link in the top bar's menus and waits until that page is showing. */
export async function goTo(name: string) {
  const menu = screen.getByRole('navigation', { name: 'Main' })
  const link = within(menu)
    .getAllByRole('link', { hidden: true })
    .find((a) => a.querySelector('strong')?.textContent === name)!
  await userEvent.click(within(menu).getByRole('button', { name: link.closest('ul')!.id.includes('tools') ? 'Tools' : 'Studies' }))
  await userEvent.click(link)
  await waitFor(() => expect(window.location.hash).toBe(link.getAttribute('href')))
  await waitFor(() => expect(screen.getByRole('navigation', { name: 'Breadcrumb' })).toBeInTheDocument())
}

export const currentPage = () =>
  screen.getByRole('navigation', { name: /(Tools|Studies) pages/ }).querySelector('[aria-current="page"]')?.textContent
