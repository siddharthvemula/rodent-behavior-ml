import { describe, expect, it } from 'vitest'
import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import statsRaw from '../data/group_comparison.json'
import multiSeed from '../data/multi_seed.json'
import { GroupComparisonView } from './GroupComparisonView'
import { groupComparison, parseGroupComparison } from '../lib/groupComparison'
import App from '../App'
import { goTo } from '../test/nav'

describe('GroupComparisonView caveats (must ship in the UI)', () => {
  it('says the stress group is foot-shock stress per a dataset contributor, not inferred from session naming', () => {
    const { container } = render(<GroupComparisonView />)
    const caveats = within(screen.getByTestId('caveats'))
      .getByText(/what “stress” means/i)
      .closest('li')!
    expect(caveats.textContent).toMatch(/foot-shock stress, per a dataset contributor/i)
    expect(container.textContent).not.toMatch(/session nam/i)
  })

  it('states that the naive group is small and limits power, with n and the minimum detectable effect from the data', () => {
    render(<GroupComparisonView />)
    const li = within(screen.getByTestId('caveats'))
      .getByText(/the naive group is small/i)
      .closest('li')!
    expect(li.textContent).toContain(`Naive n = ${groupComparison.design.groups.naive}`)
    expect(li.textContent).toMatch(/limits\s+power/)
    expect(li.textContent).toContain(`d ≈ ${groupComparison.power.single_test.mde_d!.toFixed(1)}`)
    expect(li.textContent).toMatch(/does not show there is no difference/)
  })

  it('states this is an observed group difference, not a validated causal treatment effect', () => {
    render(<GroupComparisonView />)
    const li = within(screen.getByTestId('caveats'))
      .getByText(/observed group difference, not a treatment effect/i)
      .closest('li')!
    expect(li.textContent).toMatch(/documents no randomization/)
    expect(li.textContent).toMatch(/not a validated causal effect/)
  })

  it('states that recordings may not be independent', () => {
    render(<GroupComparisonView />)
    const li = within(screen.getByTestId('caveats'))
      .getByText(/recordings may not be fully independent/i)
      .closest('li')!
    expect(li.textContent).toMatch(/p-values here are too\s+optimistic/)
  })

  it('keeps the caveats collapsed by default, one click away, right under the headline result', async () => {
    render(<GroupComparisonView />)
    const method = screen.getAllByTestId('methodology')[0] as HTMLDetailsElement // the group comparison's own
    expect(method).toContainElement(screen.getByTestId('caveats'))
    expect(method.open).toBe(false)
    expect(screen.getByTestId('caveats')).not.toBeVisible()
    const charts = screen.getByRole('heading', { name: /how each group compares with naive/i })
    expect(screen.getByTestId('family-outcome').compareDocumentPosition(method) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(method.compareDocumentPosition(charts) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    await userEvent.click(within(method).getByText('Methodology and caveats'))
    expect(screen.getByTestId('caveats')).toBeVisible()
  })

  it('says next to the headline that a null result does not show the groups are the same', () => {
    render(<GroupComparisonView />)
    expect(screen.getByTestId('family-outcome').textContent).toMatch(/does not show the groups are the same/)
  })
})

describe('GroupComparisonView', () => {
  it('shows every recording as a dot: 12 metrics x 50 recordings', () => {
    render(<GroupComparisonView />)
    expect(screen.getAllByTestId('recording-dot')).toHaveLength(12 * 50)
    expect(screen.getAllByText('n = 8')).toHaveLength(12)
  })

  it('lays out the 36 planned comparisons as labelled rows, with a marker that matches significance', () => {
    render(<GroupComparisonView />)
    const rows = screen.getAllByTestId('group-forest-row')
    expect(rows).toHaveLength(36)
    for (const r of rows) {
      expect(r.querySelector('[data-marker]')?.getAttribute('data-marker')).toBe(
        r.getAttribute('data-significant') === 'true' ? 'filled' : 'hollow',
      )
    }
  })

  it('reports the family outcome from the statistics, and warns that raw-p hits are chance-level', () => {
    render(<GroupComparisonView />)
    const text = screen.getByTestId('family-outcome').textContent ?? ''
    expect(text).toMatch(/None of the 36 planned comparisons with naive held up after correction/)
    expect(screen.getByTestId('raw-p-note').textContent).toMatch(/about 1\.8 would be expected by chance alone, so those are not findings/)
  })

  it('switches its headline when the data does show significant comparisons', () => {
    const d = JSON.parse(JSON.stringify(statsRaw))
    d.metrics.attack_time_pct.comparisons[0].p_holm = 0.01
    d.metrics.attack_time_pct.comparisons[0].p_perm = 0.0003
    render(<GroupComparisonView stats={parseGroupComparison(d)} />)
    expect(screen.getByTestId('family-outcome').textContent).toMatch(/1 of 36 planned comparisons remain significant/)
  })

  it('does not claim any behavior difference in prose that the table does not carry', () => {
    const { container } = render(<GroupComparisonView />)
    const text = container.textContent ?? ''
    expect(text).toMatch(/not a validated causal effect/)
    expect(text).not.toMatch(/\b(causes?|caused|induces?|increases?) (attack|aggression)/i)
    expect(text).toMatch(/The behavior classifier is not used in the group comparison/)
  })

  it('discloses the time-shift issue and why the sensitivity analysis is not shown', () => {
    const { container } = render(<GroupComparisonView />)
    const ts = groupComparison.time_shift
    expect(container.textContent).toContain(`${ts.videos_shifted_by_group.naive} of ${ts.videos_by_group.naive} naive`)
    expect(container.textContent).toMatch(/re-running without shifted recordings is not possible/)
  })

  it('shows the effect-size interval on focus, as on hover', async () => {
    render(<GroupComparisonView />)
    const row = screen.getAllByTestId('group-forest-row')[1].querySelector('rect') as SVGRectElement
    act(() => row.focus())
    expect(await screen.findByRole('status')).toHaveTextContent(/vs naive.*95% CI.*Holm p/)
    act(() => row.blur())
    await waitFor(() => expect(screen.queryByRole('status')).not.toBeInTheDocument())
  })

  it('has table twins of the charts', async () => {
    render(<GroupComparisonView />)
    await userEvent.click(screen.getByText(/table of every comparison/i))
    expect(within(screen.getByRole('table', { name: /effect size, interval and p-values/i })).getAllByRole('row')).toHaveLength(37)
    await userEvent.click(screen.getByText(/^group summary table$/i))
    expect(within(screen.getByRole('table', { name: /per-group mean, median/i })).getAllByRole('row')).toHaveLength(49)
    await userEvent.click(screen.getByText(/exploratory: non-naive groups/i))
    expect(within(screen.getByRole('table', { name: /exploratory effect sizes/i })).getAllByRole('row')).toHaveLength(37)
  })

  it('attributes the dataset with its license and DOI', () => {
    render(<GroupComparisonView />)
    expect(screen.getAllByText(/CC-BY-NC-SA-4\.0/).length).toBeGreaterThan(0)
    expect(screen.getByRole('link', { name: /doi\.org\/10\.60533/ })).toBeInTheDocument()
  })
})

describe('classifier check at another lab', () => {
  it('Summary: leaves the check to Detail', () => {
    render(<GroupComparisonView mode="summary" />)
    expect(screen.queryByTestId('generalization')).not.toBeInTheDocument()
    expect(screen.queryByTestId('generalization-caveat')).not.toBeInTheDocument()
    expect(screen.getAllByRole('heading', { level: 2 })).toHaveLength(1)
  })

  it('Detail: headline, collapsed caveats, the chart and every slice', async () => {
    render(<GroupComparisonView />)
    const section = within(screen.getByTestId('generalization'))
    // Visible without opening anything.
    expect(section.getByRole('heading', { level: 2 }).textContent).toMatch(
      /attack F1 \(not macro-F1\) was 0\.78 with rescaling and 0\.75 without, against 0\.82 for the same model on CalMS21’s test set/,
    )
    expect(section.getByText(/0\.78 is with rescaling and 0\.75 is without it\. Both were scored offline from the archive’s MARS keypoints, not our video model\. Your video’s Estimate mode uses keypoints from our own experimental video model, which did not pass our tracking bar, so results there may be wrong\./)).toBeVisible()
    // The large figure gives both scores, in the same element and so at the same size.
    expect(screen.getByTestId('generalization').querySelector('.hero-stat__value')?.textContent).toMatch(/^0\.\d\d \/ 0\.\d\d$/)
    expect(section.getByText('Attack F1 at the other lab: 0.78 rescaled, 0.75 not rescaled')).toBeInTheDocument()
    const detailText = screen.getByTestId('generalization').textContent ?? ''
    expect(detailText).toMatch(/no model is fitted to this lab’s labels.*sets no cutoff, and it searches over no\s+settings.*derived from this lab’s pose data, without its labels/)
    expect(detailText).not.toMatch(/fitted, tuned or thresholded/)
    expect(detailText).toMatch(/attack F1 is 0\.75 \(95% interval 0\.68–0\.80\)\. Both results used the archive’s MARS keypoints\s+and were scored offline on whole recordings/)
    expect(detailText).not.toMatch(/upload path|does\s+not do this to uploaded files/)
    // The reference row is one model: its F1, precision and recall together.
    const reference = section.getByRole('row', { name: /same model, for reference/ })
    expect(within(reference).getAllByRole('cell').slice(1, 4).map((c) => c.textContent)).toEqual(['0.82', '0.78', '0.88'])
    for (const name of ['Attack F1 (95% CI)', 'Attack precision', 'Attack recall', 'Human attack bouts found', 'Predicted attack runs correct', 'Attack average precision (95% CI)'])
      expect(section.getAllByRole('columnheader', { name }).length).toBeGreaterThan(0)
    // The unverified recording dates and what depended on them are gone.
    expect(screen.getByTestId('generalization').textContent).not.toMatch(/August|2021, after|were not in it|which mice they show/)
    const caveat = section.getByTestId('generalization-caveat')
    expect(caveat).toBeVisible()
    expect(caveat).toHaveTextContent(
      'This isn’t fully independent, since the two labs are connected. We can’t rule out shared animals, and we didn’t formally pre-register the analysis. See Methodology and caveats below for the other limits.',
    )
    // The lab connection is said once outside the collapsed block, in the caveat.
    const hero = screen.getByTestId('generalization').querySelector('.hero') as HTMLElement
    expect(hero.textContent).not.toMatch(/independent|connected/i)
    const method = section.getByTestId('methodology') as HTMLDetailsElement
    expect(method.open).toBe(false)
    const caveats = section.getByTestId('generalization-caveats').textContent ?? ''
    for (const needed of [/Attack only/, /Small sample/, /camera scale differs/, /applies the same factor, but to keypoints from our\s+own experimental video model/,
      /not its 0\.887 macro-F1 over all four labels, or\s+0\.866 without “other”/, /not like for like/,
      /0\.78 \(rescaled\) and 0\.75 \(unrescaled\)\s+use that same model and smoothing/,
      /We therefore treat the\s+25 unshifted recordings as the cleaner estimate \(rescaled attack F1\s+0\.79\)/, /The\s+25 time-shifted ones together have a rescaled attack F1 of\s+0\.78/,
      /overlays\s+only that one candidate for each window/, /tracker run that differs much\s+more than the added noise/,
      /labs are connected/, /trained as a postdoc with David Anderson/, /MARS tracking/, /nothing showing that Zelikowsky recorded or scored/,
      /none found, within the limits of the search/, /does not rule out overlaps shorter than about 30 seconds/, /mirrored or re-timed/, /behavior_groups\/footage_search\.py/, /attack only|Attack only/,
      /other parts of CalMS21/, /Shared animals are not ruled out/, /not formally pre-registered/, /rescaling\s+could be expected to help/,
      /can’t show that it was written before the model was scored/, /first appear in the same commit/, /By our own account/,
      /can’t verify how the offsets were chosen/])
      expect(caveats).toMatch(needed)
    expect(caveats).not.toMatch(/session logs|Fixed before scoring/i)
    // The same rule for the group comparison's own "planned" list: no claim about order.
    const groupText = screen.getByTestId('caveats').parentElement?.textContent ?? ''
    expect(groupText).toMatch(/can’t show that it was set before the groups were compared/)
    expect(groupText).not.toMatch(/were fixed before/)
    expect(section.getAllByTestId('generalization-row')).toHaveLength(4)
    expect(within(section.getByRole('table', { name: /for each slice/i })).getAllByRole('row')).toHaveLength(6)
    await userEvent.click(section.getByText(/frame counts and attack results by group \(rescaled\)/i))
    expect(within(section.getByRole('table', { name: /by group/i })).getAllByRole('row')).toHaveLength(5)
  })

  it('Methodology: names the deployed seed and the five-seed spread, each metric labelled', () => {
    render(<GroupComparisonView />)
    const note = screen.getByTestId('seed-spread')
    expect(note.closest('[data-testid="methodology"]')).not.toBeNull()
    expect(note.textContent).toMatch(/deployed model is the seed 0 fit\. Across\s+5 training seeds, mean ± sample standard deviation/)
    const spread = (s: { mean: number; sd: number }) => `${s.mean.toFixed(4)} ± ${s.sd.toFixed(4)}`
    const { macro_f1_4class: four, macro_f1_calms21_3class: three, attack_f1: attack } = multiSeed.summary
    expect(note.textContent).toContain(`including “other”, ${spread(four)}`)
    expect(note.textContent).toContain(`without “other”, ${spread(three)}`)
    expect(note.textContent).toContain(`attack-class F1 (not macro-F1) ${spread(attack)}`)
  })

  it('shows a slice’s interval on focus', async () => {
    render(<GroupComparisonView />)
    const row = screen.getAllByTestId('generalization-row')[0].querySelector('rect') as SVGRectElement
    act(() => row.focus())
    expect(await screen.findByRole('status')).toHaveTextContent('attack F1 0.78, 95% CI 0.74 to 0.82')
    act(() => row.blur())
  })
})

describe('Behavior groups tab', () => {
  it('is a separate page that does not disturb the existing ones', async () => {
    render(<App mockMode />)
    const listed = within(screen.getByRole('navigation', { name: 'Main' }))
      .getAllByRole('link', { hidden: true })
      .flatMap((a) => a.querySelector('strong')?.textContent ?? [])
    expect(listed).toEqual(['Behavior timeline', 'Compare recordings', 'Your video', 'Pharmacology demo', 'Behavior groups', 'Video demo'])
    expect(screen.queryByTestId('recording-dot')).not.toBeInTheDocument() // not mounted until first opened
    await goTo('Behavior groups')
    expect(await screen.findByRole('heading', { name: /attacking, the main behavior/i })).toBeVisible() // Summary is the default
    await userEvent.click(screen.getByRole('button', { name: 'Detail' }))
    expect(await screen.findByRole('heading', { name: /how each group compares with naive/i })).toBeVisible()
    expect(screen.queryByText(/canned sample data/i)).not.toBeInTheDocument()
    await goTo('Behavior timeline')
    expect(screen.getByTestId('caveats')).toBeInTheDocument() // stays mounted after the first visit
  })
})
