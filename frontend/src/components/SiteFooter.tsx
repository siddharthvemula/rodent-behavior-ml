import { DATASETS, GROUPS, pageHref, pagesIn } from '../lib/site'

export function SiteFooter() {
  return (
    <footer className="footer">
      <div className="footer__columns">
        {(['tools', 'studies'] as const).map((group) => (
          <nav key={group} aria-label={`Footer: ${GROUPS[group].name}`}>
            <h2>{GROUPS[group].name}</h2>
            <ul>
              {pagesIn(group).map((p) => (
                <li key={p.id}>
                  <a href={pageHref(p.id)}>{p.name}</a>
                </li>
              ))}
            </ul>
          </nav>
        ))}
        <div>
          <h2>Data</h2>
          <ul>
            {DATASETS.map((d) => (
              <li key={d.url}>
                <a href={d.url} target="_blank" rel="noreferrer">
                  {d.name}
                </a>{' '}
                <a className="footer__license" href={d.licenseUrl} target="_blank" rel="noreferrer">
                  ({d.license})
                </a>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <p className="footer__line">Research demo. Not a diagnostic tool.</p>
    </footer>
  )
}
