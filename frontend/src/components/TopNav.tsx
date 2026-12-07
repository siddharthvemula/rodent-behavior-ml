import { useEffect, useRef, useState, type PointerEvent, type MouseEvent } from 'react'
import logo from '../assets/logo-mouse.svg'
import { GROUPS, pageHref, pagesIn, type GroupId, type PageId } from '../lib/site'

interface DropdownProps {
  readonly group: GroupId
  readonly current: PageId | 'home'
  readonly open: boolean
  readonly setOpen: (open: boolean) => void
}

/** A disclosure menu: opens on hover and keyboard focus, closes on Escape, on leaving and on an outside click. */
function Dropdown({ group, current, open, setOpen }: DropdownProps) {
  const button = useRef<HTMLButtonElement>(null)
  const pointer = useRef<{ type: string; wasOpen: boolean } | null>(null)
  const returning = useRef(false) // focus coming back after Escape must not reopen the menu
  const items = pagesIn(group)
  const id = `menu-${group}`

  const hover = (event: PointerEvent, next: boolean) => {
    if (event.pointerType === 'mouse') setOpen(next)
  }
  const click = (event: MouseEvent) => {
    const last = pointer.current
    pointer.current = null
    // A mouse is already hovering, so a click keeps the menu; touch and keyboard toggle it.
    if (last?.type === 'mouse' && event.detail > 0) setOpen(true)
    else setOpen(!(last ? last.wasOpen : open))
  }

  return (
    <div
      className={`topnav__group${items.some((p) => p.id === current) ? ' is-current' : ''}`}
      onPointerEnter={(e) => hover(e, true)}
      onPointerLeave={(e) => hover(e, false)}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false)
      }}
      onKeyDown={(e) => {
        if (e.key !== 'Escape' || !open) return
        e.stopPropagation()
        setOpen(false)
        returning.current = document.activeElement !== button.current
        button.current?.focus()
      }}
    >
      <button
        ref={button}
        type="button"
        className="topnav__item"
        aria-expanded={open}
        aria-controls={id}
        onPointerDown={(e) => (pointer.current = { type: e.pointerType, wasOpen: open })}
        onFocus={() => {
          if (returning.current) returning.current = false
          else if (!pointer.current) setOpen(true)
        }}
        onClick={click}
      >
        {GROUPS[group].name}
        <span className="topnav__caret" aria-hidden="true" />
      </button>
      <ul className="topnav__panel" id={id} hidden={!open}>
        {items.map((page) => (
          <li key={page.id}>
            <a href={pageHref(page.id)} aria-current={current === page.id ? 'page' : undefined} onClick={() => setOpen(false)}>
              <strong>{page.name}</strong>
              <span>{page.blurb}</span>
            </a>
          </li>
        ))}
      </ul>
    </div>
  )
}

interface TopNavProps {
  readonly current: PageId | 'home'
  /** Absent while the guided demo is running. */
  readonly onGuidedDemo?: () => void
}

export function TopNav({ current, onGuidedDemo }: TopNavProps) {
  const [menu, setMenu] = useState(false) // the narrow-screen menu
  const [dropdown, setDropdown] = useState<GroupId | null>(null)
  const root = useRef<HTMLElement>(null)

  useEffect(() => {
    if (!menu && !dropdown) return
    const close = () => {
      setMenu(false)
      setDropdown(null)
    }
    const outside = (event: Event) => {
      if (!root.current?.contains(event.target as Node)) close()
    }
    const escape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') close()
    }
    document.addEventListener('pointerdown', outside)
    document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('pointerdown', outside)
      document.removeEventListener('keydown', escape)
    }
  }, [menu, dropdown])

  useEffect(() => setMenu(false), [current])

  const setOpen = (group: GroupId) => (open: boolean) =>
    setDropdown((prev) => (open ? group : prev === group ? null : prev))

  return (
    <header className="topnav" ref={root}>
      <div className="topnav__bar">
        <a className="topnav__brand" href="#/">
          <img src={logo} alt="" width="38" height="38" />
          <span>
            <strong>Rodent Behavior Analysis</strong>
            <small>Automatic behavior analysis from pose tracking</small>
          </span>
        </a>
        <button type="button" className="topnav__burger" aria-expanded={menu} aria-controls="site-menu" onClick={() => setMenu(!menu)}>
          <span className="topnav__burger-icon" aria-hidden="true" />
          Menu
        </button>
        <nav id="site-menu" className="topnav__menu" aria-label="Main" data-open={menu}>
          {(['tools', 'studies'] as const).map((group) => (
            <Dropdown key={group} group={group} current={current} open={dropdown === group} setOpen={setOpen(group)} />
          ))}
          <a className="topnav__item" href="#/how-it-works" onClick={() => setMenu(false)}>
            How it works
          </a>
          <a className="topnav__item" href="#/data" onClick={() => setMenu(false)}>
            Data
          </a>
          {onGuidedDemo && (
            <button
              type="button"
              className="topnav__demo"
              onClick={() => {
                setMenu(false)
                onGuidedDemo()
              }}
            >
              Guided demo
            </button>
          )}
        </nav>
      </div>
    </header>
  )
}
