import { CountUpOnView } from '../components/CountUpOnView'
import { Hero, HeroStat } from '../components/Hero'
import { score, type ClassifierCheck } from '../lib/classifierCheck'

/** The Summary's second section: one number and one sentence on the classifier at another lab, in everyday words. */
export function GeneralizationSummary({ check }: { readonly check: ClassifierCheck }) {
  const main = check.variants.primary_scaled_all
  const other = score(main.scores.f1)
  const home = score(check.calms21_reference.attack_f1_mean_over_seeds)
  const sentence = `At another lab, the model’s attack score was ${other} out of 1.00, against ${home} on test data from its home dataset`

  return (
    <section className="generalization" data-testid="generalization" aria-label="The behavior classifier at another lab">
      <Hero
        label="finding"
        color="var(--accent)"
        eyebrow="A separate check · does our classifier work at another lab?"
        headline={sentence}
        stat={
          <HeroStat
            label="Attack score, other lab"
            unit="of 1.00"
            caption={`${home} on its home dataset`}
            spoken={`${other} out of 1.00 at the other lab`}
          >
            <CountUpOnView value={main.scores.f1} format={(x) => x.toFixed(2)} />
          </HeroStat>
        }
      >
        {sentence}
      </Hero>
      <p className="generalization__caveat" data-testid="generalization-caveat">
        This isn’t fully independent, since the two labs are connected. We can’t rule out shared animals, and we didn’t formally
        pre-register the analysis. See Detail for the other limits.
      </p>
    </section>
  )
}
