import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { apiConfig } from './api/client'
import { ClipAgreement } from './components/ClipAgreement'
import { DemoGuide } from './components/DemoGuide'
import { ErrorBoundary } from './components/ErrorBoundary'
import { NetworkLoader } from './components/NetworkLoader'
import { PageHeader } from './components/PageHeader'
import { SiteFooter } from './components/SiteFooter'
import { TopNav } from './components/TopNav'
import { ViewToggle } from './components/ViewToggle'
import { DEMO_FLOW } from './lib/demoFlow'
import { PAGES, pageHref, type PageId } from './lib/site'
import { useDemo } from './lib/useDemo'
import { useDemoBundle } from './lib/useDemoBundle'
import { useRoute } from './lib/useRoute'
import { videoDemoAvailable } from './lib/videoDemo'
import { yourVideoEnabled } from './lib/yourVideo'
import { useViewMode } from './lib/useViewMode'
import { CompareView } from './views/CompareView'
import { HomeView } from './views/HomeView'
import { TimelineView } from './views/TimelineView'
import './App.css'
import './summary.css'
import './pharmacology.css'
import './viz.css'
import './demo.css'
import './polish.css'
import './site.css'

// Loaded on demand so that, if its committed data file were ever malformed, only this tab fails
// (caught by its ErrorBoundary) instead of the import error taking down the whole app.
const PharmacologyView = lazy(() => import('./views/PharmacologyView').then((m) => ({ default: m.PharmacologyView })))

const GroupComparisonView = lazy(() => import('./views/GroupComparisonView').then((m) => ({ default: m.GroupComparisonView })))

const VideoDemoView = lazy(() => import('./views/VideoDemoView').then((m) => ({ default: m.VideoDemoView })))

const YourVideoView = lazy(() => import('./views/YourVideoView').then((m) => ({ default: m.YourVideoView })))

// While a lazy tab's code loads. It's near-instant, so the globe fades in after a short delay (CSS) and a quick
// load never flashes it; there's nothing to be "ready" for, so it has no resting state.
const tabLoader = (label: string) => <NetworkLoader className="net-loader--deferred" label={label} />

interface AppProps {
  /** Whether the API client is serving canned data; defaults to the real config. */
  readonly mockMode?: boolean
}

function App({ mockMode = apiConfig.useMock }: AppProps) {
  const route = useRoute()
  const [userViewMode, setViewMode] = useViewMode('summary')

  // Guided demo: while a step is showing, it drives the tab and view mode and the views show precomputed results.
  // Following any link or using the view toggle hands control back to the user. The demo's data and wording are
  // loaded only when the guide opens (useDemoBundle), so a bad data file can never stop the app from starting; only
  // the light DEMO_FLOW skeleton (tabs, views, targets) is imported here.
  const demo = useDemo(DEMO_FLOW.length)
  const flow = demo.index === null ? null : DEMO_FLOW[demo.index]
  const loaded = useDemoBundle(flow !== null)
  const bundle = loaded.status === 'ready' ? loaded.bundle : null
  const step = flow && bundle ? bundle.script[demo.index!] : null
  const activeTab: PageId | 'home' = flow ? flow.tab : route.page
  const page = PAGES.find((p) => p.id === activeTab)
  const viewMode = flow ? flow.view : userViewMode
  const leaveDemoToDetail = () => {
    demo.exit()
    setViewMode('detail')
  }
  const demoClip = step && bundle ? bundle.clips.clips.find((c) => c.id === step.clip) ?? null : null
  const demoPredict = step && bundle ? bundle.predictFor(step.clip) : null
  const demoCompare = step && bundle ? bundle.compare : null

  // The behavior-groups view is large (hundreds of chart dots) and Your video holds the chosen files, so both are
  // mounted on the first visit and then kept.
  const [opened, setOpened] = useState<ReadonlySet<PageId | 'home'>>(new Set())
  if (!opened.has(activeTab)) setOpened(new Set(opened).add(activeTab))

  // Leaving the demo puts back the address of the page it returns to.
  const inDemo = demo.index !== null
  useEffect(() => {
    if (!inDemo && route.page !== 'home' && window.location.hash === '') {
      window.history.replaceState(null, '', pageHref(route.page))
    }
  }, [inDemo, route.page])

  // A new page starts at its top (or the section asked for), with focus on its content.
  const main = useRef<HTMLElement>(null)
  const first = useRef(route)
  useEffect(() => {
    const section = route.section && document.getElementById(route.section)
    if (section) section.scrollIntoView?.({ block: 'start' })
    if (first.current === route) return // the page that was loaded keeps the browser's own scroll and focus
    if (!section) document.documentElement.scrollTop = 0
    main.current?.focus({ preventScroll: true })
  }, [route])

  return (
    <div className={`app${flow ? ' app--demo' : ''}`}>
      <TopNav current={activeTab} onGuidedDemo={flow ? undefined : demo.start} />
      {page && <PageHeader key={page.id} page={page} />}

      <div className={page ? 'page' : 'page page--home'}>
      {flow && loaded.status === 'error' && (
        <p className="status status--error" role="alert">
          The guided demo could not load its data. <button type="button" className="link-button" onClick={demo.exit}>Leave the demo</button>
        </p>
      )}
      {flow && loaded.status !== 'error' && (
        <p className="banner banner--demo" role="note">
          <strong>Guided demo.</strong> Precomputed real model output on two held-out CalMS21 test clips (Clip A and Clip B). The
          backend is not being called.
        </p>
      )}

      {!flow && mockMode && (activeTab === 'timeline' || activeTab === 'compare') && (
        <p className="banner banner--demo" role="note">
          <strong>Demo mode.</strong> Results are canned sample data: the backend is not being called and uploaded
          files are ignored.
        </p>
      )}

      {/* Under the page header: it changes how the analysis below is shown. One setting for every page. */}
      <div className="view-bar" hidden={!page || activeTab === 'video' || activeTab === 'yourvideo'}>
        <ViewToggle
          mode={viewMode}
          onChange={(m) => {
            demo.exit()
            setViewMode(m)
          }}
        />
      </div>

      {/* Views stay mounted so moving between pages keeps each one's files and results. */}
      <main ref={main} tabIndex={-1}>
        {!page && <HomeView onGuidedDemo={demo.start} />}
        <section id="panel-timeline" hidden={activeTab !== 'timeline'}>
          <ErrorBoundary area="the timeline">
            <TimelineView mode={viewMode} onShowDetail={leaveDemoToDetail} preloaded={demoPredict} />
            {step?.showAgreement && demoClip && bundle && <ClipAgreement clip={demoClip} attribution={bundle.clips.attribution} />}
          </ErrorBoundary>
        </section>
        <section id="panel-compare" hidden={activeTab !== 'compare'}>
          <ErrorBoundary area="the comparison">
            <CompareView mode={viewMode} onShowDetail={leaveDemoToDetail} preloaded={demoCompare} names={bundle && step ? bundle.names : undefined} />
          </ErrorBoundary>
        </section>
        <section
          id="panel-pharmacology"
          hidden={activeTab !== 'pharmacology'}
        >
          <ErrorBoundary area="the pharmacology demo">
            <Suspense fallback={tabLoader('Loading the pharmacology demo…')}>
              <PharmacologyView mode={viewMode} onShowDetail={leaveDemoToDetail} />
            </Suspense>
          </ErrorBoundary>
        </section>
        <section id="panel-groups" hidden={activeTab !== 'groups'}>
          {opened.has('groups') && (
            <ErrorBoundary area="the behavior-group comparison">
              <Suspense fallback={tabLoader('Loading the behavior-group comparison…')}>
                <GroupComparisonView mode={viewMode} onShowDetail={leaveDemoToDetail} />
              </Suspense>
            </ErrorBoundary>
          )}
        </section>
        {videoDemoAvailable && (
          <section id="panel-video" hidden={activeTab !== 'video'}>
            {/* Unmounted when hidden, so the video stops playing and nothing large loads until asked for. */}
            {activeTab === 'video' && (
              <ErrorBoundary area="the video demo">
                <Suspense fallback={tabLoader('Loading the video demo…')}>
                  <VideoDemoView />
                </Suspense>
              </ErrorBoundary>
            )}
          </section>
        )}
        {yourVideoEnabled && (
          <section id="panel-yourvideo" hidden={activeTab !== 'yourvideo'}>
            {opened.has('yourvideo') && (
              <ErrorBoundary area="your video">
                <Suspense fallback={tabLoader('Loading…')}>
                  <YourVideoView mockMode={mockMode} active={activeTab === 'yourvideo'} />
                </Suspense>
              </ErrorBoundary>
            )}
          </section>
        )}
      </main>
      </div>

      <SiteFooter />
      {step && bundle && <DemoGuide steps={bundle.script} demo={demo} />}
    </div>
  )
}

export default App
