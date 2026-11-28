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
      <div className="generalization__caveat" data-testid="generalization-caveat">
        <p>
          The score is how well its attack calls matched human scorers. An early sign, not proof it works anywhere: attack only, and
          just {main.n_recordings_with_human_attack} of {main.n_recordings} recordings have any attack marked. We tested on data from
          the Zelikowsky lab, and it isn’t fully independent: Zelikowsky trained as a postdoc in the lab behind CalMS21 (the data the
          model learned from), and both use the same tracking system and a similar test.
        </p>
        <p>
          We found no shared footage in the data that trained or tested our model, but can’t rule out shared animals. We fixed the
          headline analysis in code before scoring, but didn’t formally pre-register it. It scored {other} with the tracking resized
          to match the original camera’s scale and {score(check.variants.unscaled_all.scores.f1)} without. The two labs may also not
          define an attack the same way.
        </p>
      </div>
    </section>
  )
}
