import { GROUPS, pageHref, pagesIn, type Page } from '../lib/site'

/** The gradient band at the top of a tool or study page. */
export function PageHeader({ page }: { readonly page: Page }) {
  const group = GROUPS[page.group]
  return (
    <div className="band">
      <div className="band__inner">
        <nav className="band__crumbs" aria-label="Breadcrumb">
          <a href="#/">Home</a> <span aria-hidden="true">/</span> <span>{group.name}</span>
        </nav>
        <p className="band__kind">{group.kind}</p>
        <h1>{page.title}</h1>
        <p className="band__lede">{page.lede ?? page.blurb}</p>
        <nav className="band__pills" aria-label={`${group.name} pages`}>
          {pagesIn(page.group).map((p) => (
            <a key={p.id} href={pageHref(p.id)} aria-current={p.id === page.id ? 'page' : undefined}>
              {p.name}
            </a>
          ))}
        </nav>
      </div>
    </div>
  )
}
