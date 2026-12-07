/** The site's map: pages, their groups and the datasets credited in the footer and on the home page. */
import { videoDemoAvailable } from './videoDemo'
import { yourVideoEnabled } from './yourVideo'

export type PageId = 'timeline' | 'compare' | 'yourvideo' | 'pharmacology' | 'groups' | 'video'
export type GroupId = 'tools' | 'studies'

export interface Page {
  readonly id: PageId
  readonly group: GroupId
  readonly slug: string
  /** Short name for menus, pills and cards. */
  readonly name: string
  /** The page heading. */
  readonly title: string
  /** One line for menus and cards. */
  readonly blurb: string
  /** Under the heading, when it says more than the blurb. */
  readonly lede?: string
}

const ALL_PAGES: readonly Page[] = [
  {
    id: 'timeline',
    group: 'tools',
    slug: 'timeline',
    name: 'Behavior timeline',
    title: 'Per-video behavior timeline',
    blurb: 'Classify behaviors over time for a single recording.',
  },
  {
    id: 'compare',
    group: 'tools',
    slug: 'compare',
    name: 'Compare recordings',
    title: 'Compare two recordings',
    blurb: 'Compares per-behavior frequencies between two recordings.',
    lede: 'Runs the classifier on each recording separately and compares per-behavior frequencies between the two. It describes these recordings; it does not diagnose or measure a treatment effect.',
  },
  {
    id: 'yourvideo',
    group: 'tools',
    slug: 'your-video',
    name: 'Your video',
    title: 'Your video',
    blurb: 'Replay behavior labels over your own video.',
  },
  {
    id: 'pharmacology',
    group: 'studies',
    slug: 'pharmacology',
    name: 'Pharmacology demo',
    title: 'Pharmacology demo',
    blurb: 'Yohimbine open-field pose tracking, by dose.',
  },
  {
    id: 'groups',
    group: 'studies',
    slug: 'groups',
    name: 'Behavior groups',
    title: 'Behavior groups',
    blurb: 'Groups of resident mice, scored by hand by one lab.',
  },
  {
    id: 'video',
    group: 'studies',
    slug: 'video-demo',
    name: 'Video demo',
    title: 'Video demo',
    blurb: 'Model predictions on pre-extracted pose data, computed ahead of time.',
  },
]

/** Pages this build offers: the two video pages depend on configuration. */
export const PAGES = ALL_PAGES.filter(
  (p) => (p.id !== 'video' || videoDemoAvailable) && (p.id !== 'yourvideo' || yourVideoEnabled),
)

export const GROUPS: Readonly<Record<GroupId, { readonly name: string; readonly kind: string }>> = {
  tools: { name: 'Tools', kind: 'Interactive tool' },
  studies: { name: 'Studies', kind: 'Study' },
}

export const pagesIn = (group: GroupId) => PAGES.filter((p) => p.group === group)
export const pageHref = (id: PageId) => `#/${ALL_PAGES.find((p) => p.id === id)!.slug}`

export const DATASETS = [
  {
    name: 'CalMS21',
    detail: 'Sun et al. (2021), “The Multi-Agent Behavior Dataset: Mouse Dyadic Social Interactions”',
    url: 'https://data.caltech.edu/records/s0vdx-0k302',
    license: 'CC BY 4.0',
    licenseUrl: 'https://creativecommons.org/licenses/by/4.0/',
  },
  {
    name: 'Yohimbine open-field pose tracking',
    detail: 'von Ziegler et al. (2023), Zenodo 8188683',
    url: 'https://zenodo.org/records/8188683',
    license: 'CC BY 4.0',
    licenseUrl: 'https://creativecommons.org/licenses/by/4.0/',
  },
  {
    name: 'Days of our Mice (DooM), DANDI 000564',
    detail: 'Marks et al. (2026). InvincibleJellyfish lab (Moriel Zelikowsky, Michael Conoscenti), EMBER-DANDI archive',
    url: 'https://dandi.emberarchive.org/dandiset/000564/0.261015.2324',
    license: 'CC BY-NC-SA 4.0',
    licenseUrl: 'https://creativecommons.org/licenses/by-nc-sa/4.0/',
  },
] as const
