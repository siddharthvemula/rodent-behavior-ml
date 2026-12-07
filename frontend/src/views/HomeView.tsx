import type { CSSProperties } from 'react'
import { BehaviorIcon } from '../components/BehaviorIcon'
import { Reveal } from '../components/Reveal'
import { DATASETS, GROUPS, PAGES, pageHref, type PageId } from '../lib/site'
import { videoDemoAvailable } from '../lib/videoDemo'

const LABELS = [
  { key: 'attack', name: 'Attack', text: 'Aggressive contact with the other mouse.' },
  { key: 'investigation', name: 'Investigation', text: 'Sniffing and exploring the other mouse.' },
  { key: 'mount', name: 'Mounting', text: 'Climbing onto the other mouse.' },
  { key: 'other', name: 'Other', text: 'Any other behavior.' },
] as const

const STEPS = [
  { name: 'Video in', text: 'Overhead video of two mice, one dark and one white.' },
  { name: 'Find each mouse', text: 'A brightness cropper cuts out each mouse.', experimental: true },
  { name: 'Estimate keypoints', text: 'A small neural network places seven points on each mouse.', experimental: true },
  { name: 'Classify', text: 'A gradient-boosted classifier trained on the public CalMS21 dataset labels each frame.' },
  { name: 'Show', text: 'The app replays the labels with confidence bars.' },
]

/** Status chips: facts the pages themselves state. */
const CHIPS: Readonly<Record<PageId, string>> = {
  timeline: 'Keypoints file (JSON)',
  compare: 'Two recordings',
  yourvideo: 'Estimate mode: Experimental',
  pharmacology: 'Real data',
  groups: 'Real data, human annotations',
  video: 'Precomputed',
}

function Heading({ id, eyebrow, children }: { readonly id: string; readonly eyebrow?: string; readonly children: string }) {
  return (
    <div className="home__heading">
      {eyebrow && <p className="home__eyebrow">{eyebrow}</p>}
      <h2 id={id}>{children}</h2>
    </div>
  )
}

export function HomeView({ onGuidedDemo }: { readonly onGuidedDemo: () => void }) {
  return (
    <div className="home">
      <div className="hero-home">
        <div className="home__wrap">
          <h1>
            See what mice are doing. <span>No stopwatch needed.</span>
          </h1>
          <p className="hero-home__lede">A model reads how two mice move and labels their behavior over time.</p>
          <div className="hero-home__actions">
            <a className="cta cta--solid" href={pageHref('timeline')}>
              Open the timeline tool
            </a>
            {videoDemoAvailable && (
              <a className="cta" href={pageHref('video')}>
                See the video demo
              </a>
            )}
            <button type="button" className="cta" onClick={onGuidedDemo}>
              Guided demo
            </button>
          </div>
          <ul className="hero-home__labels" aria-label="Behaviors the model labels">
            {LABELS.map((l) => (
              <li key={l.key} style={{ '--dot': `var(--beh-${l.key})` } as CSSProperties}>
                {l.name}
              </li>
            ))}
          </ul>
          <a
            className="hero-home__limits"
            href="#limits"
            onClick={(e) => {
              e.preventDefault() // #limits is a place on this page, not a page address
              document.getElementById('limits')?.scrollIntoView?.({ block: 'start' })
            }}
          >
            What it can and cannot do ↓
          </a>
        </div>
      </div>

      <div className="home__wrap home__sections">
        <Reveal labelledBy="labels-title">
          <Heading id="labels-title">What it labels</Heading>
          <ul className="grid grid--four">
            {LABELS.map((l) => (
              <li key={l.key} className="glass label-card" style={{ '--beh': `var(--beh-${l.key})` } as CSSProperties}>
                <span className="label-card__icon">
                  <BehaviorIcon label={l.key} />
                </span>
                <h3>{l.name}</h3>
                <p>{l.text}</p>
              </li>
            ))}
          </ul>
        </Reveal>

        <Reveal id="how-it-works" labelledBy="how-title">
          <Heading id="how-title">How it works</Heading>
          <ol className="flow">
            {STEPS.map((s, i) => (
              <li key={s.name} className="glass">
                <span className="flow__number" aria-hidden="true">
                  {i + 1}
                </span>
                <h3>{s.name}</h3>
                <p>{s.text}</p>
                {s.experimental && <span className="chip-status chip-status--warn">Experimental</span>}
              </li>
            ))}
          </ol>
        </Reveal>

        <Reveal labelledBy="pages-title">
          <Heading id="pages-title">Tools and studies</Heading>
          <ul className="grid grid--three">
            {PAGES.map((p) => (
              <li key={p.id}>
                <a className="glass page-card" href={pageHref(p.id)}>
                  <span className="home__eyebrow">{GROUPS[p.group].kind}</span>
                  <h3>{p.name}</h3>
                  <p>{p.blurb}</p>
                  <span className={`chip-status${p.id === 'yourvideo' ? ' chip-status--warn' : ''}`}>{CHIPS[p.id]}</span>
                  <span className="page-card__open" aria-hidden="true">
                    →
                  </span>
                </a>
              </li>
            ))}
          </ul>
        </Reveal>

        <Reveal id="limits" labelledBy="limits-title">
          <div className="limits">
            <Heading id="limits-title">What it can and cannot do</Heading>
            <p className="limits__main">
              Keypoints estimated from video are experimental. On 10 recordings that contain attacks, attack F1 is 0.50
              with keypoints from video and 0.82 with MARS keypoints. The tracker loses a mouse in about a third of attack
              frames, and this did not meet our pre-registered bar. Results describe one lab's recordings.
            </p>
            <p>
              A research demo of automated scoring. It does not diagnose anything, and it is not evidence that any
              intervention works.
            </p>
          </div>
        </Reveal>

        <Reveal id="data" labelledBy="data-title">
          <Heading id="data-title">Built on open data</Heading>
          <ul className="grid grid--three">
            {DATASETS.map((d) => (
              <li key={d.url} className="glass data-card">
                <a className="chip-status" href={d.licenseUrl} target="_blank" rel="noreferrer">
                  {d.license}
                </a>
                <h3>{d.name}</h3>
                <p>{d.detail}</p>
                <a href={d.url} target="_blank" rel="noreferrer">
                  View dataset →
                </a>
              </li>
            ))}
          </ul>
        </Reveal>

        <Reveal className="closing">
          <p>Try it: open the timeline tool or take the guided demo.</p>
          <div className="hero-home__actions">
            <a className="cta cta--solid" href={pageHref('timeline')}>
              Open the timeline tool
            </a>
            <button type="button" className="cta" onClick={onGuidedDemo}>
              Guided demo
            </button>
          </div>
        </Reveal>
      </div>
    </div>
  )
}
