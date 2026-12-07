import { useEffect, useRef, useState, type ReactNode } from 'react'

interface RevealProps {
  readonly children: ReactNode
  readonly className?: string
  readonly id?: string
  readonly labelledBy?: string
}

/** A section that eases in as it scrolls into view. Without IntersectionObserver, or with reduced motion, it is just there. */
export function Reveal({ children, className = '', id, labelledBy }: RevealProps) {
  const ref = useRef<HTMLElement>(null)
  const [pending, setPending] = useState(
    () => typeof IntersectionObserver === 'function' && !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches,
  )

  useEffect(() => {
    if (!pending || !ref.current) return
    const observer = new IntersectionObserver(
      ([entry]) => {
        // Also shown once scrolled past, e.g. after jumping to a later section.
        if (entry.isIntersecting || entry.boundingClientRect.top < 0) setPending(false)
      },
      { rootMargin: '0px 0px -8% 0px' },
    )
    observer.observe(ref.current)
    return () => observer.disconnect()
  }, [pending])

  return (
    <section ref={ref} id={id} aria-labelledby={labelledBy} className={`reveal${pending ? ' reveal--pending' : ''} ${className}`.trim()}>
      {children}
    </section>
  )
}
