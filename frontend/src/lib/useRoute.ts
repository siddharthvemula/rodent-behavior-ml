import { useEffect, useState } from 'react'
import { PAGES, type PageId } from './site'

export type HomeSection = 'how-it-works' | 'data'

export interface Route {
  readonly page: PageId | 'home'
  /** A part of the home page to scroll to. */
  readonly section?: HomeSection
}

const HOME: Route = { page: 'home' }

/** `null` means "not a page address" (the guided demo's #demo=N), so the current page stays. */
export function parseRoute(hash: string): Route | null {
  if (hash === '' || hash === '#') return HOME
  if (!hash.startsWith('#/')) return null
  const slug = hash.slice(2)
  if (slug === 'how-it-works' || slug === 'data') return { page: 'home', section: slug }
  const page = PAGES.find((p) => p.slug === slug)
  return page ? { page: page.id } : HOME
}

/** The page in the URL hash. Ordinary links change it, so back, forward and new tabs work as usual. */
export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parseRoute(window.location.hash) ?? HOME)

  useEffect(() => {
    const read = () => {
      const next = parseRoute(window.location.hash)
      // The same address twice keeps the same object, so popstate + hashchange count once.
      if (next) setRoute((prev) => (prev.page === next.page && prev.section === next.section ? prev : next))
    }
    // A link to the address already shown changes nothing, so scroll to its section again.
    const again = (event: MouseEvent) => {
      const link = (event.target as Element).closest?.('a[href^="#/"]')
      if (link && link.getAttribute('href') === window.location.hash) {
        const next = parseRoute(window.location.hash)
        if (next) setRoute({ ...next })
      }
    }
    window.addEventListener('hashchange', read)
    window.addEventListener('popstate', read)
    document.addEventListener('click', again)
    return () => {
      window.removeEventListener('hashchange', read)
      window.removeEventListener('popstate', read)
      document.removeEventListener('click', again)
    }
  }, [])

  return route
}
