import { CountUpOnView } from '../components/CountUpOnView'
import { GeneralizationChart } from '../components/GeneralizationChart'
import { Hero, HeroStat } from '../components/Hero'
import { Methodology } from '../components/Methodology'
import { VARIANTS, score, type ClassifierCheck } from '../lib/classifierCheck'
import { GROUPS, GROUP_LABEL } from '../lib/groupComparison'

const count = (n: number) => n.toLocaleString('en-US')
const pct = (x: number, digits = 0) => `${(x * 100).toFixed(digits)}%`
const range = (ci: readonly number[]) => `${score(ci[0])}–${score(ci[1])}`
const of = (hit: number, total: number) => `${count(hit)} of ${count(total)}`

/** The classifier-generalization section of the Detail view: full numbers, one chart, collapsed method and caveats. */
export function GeneralizationDetail({ check }: { readonly check: ClassifierCheck }) {
  const main = check.variants.primary_scaled_all
  const raw = check.variants.unscaled_all
  const reference = check.calms21_reference
  const other = score(main.scores.f1)
  const home = score(reference.attack_f1_mean_over_seeds)
  const headline = `At another lab, the classifier’s attack F1 was ${other}, against ${home} on CalMS21’s own held-out test set`
  const bodyRatio = check.protocol.jellyfish_resident_body_length_px / check.protocol.reference_resident_body_length_px

  return (
    <div className="finding generalization" data-testid="generalization" data-demo="grp-generalization">
      <Hero
        label="finding"
        color="var(--accent)"
        eyebrow="A separate check · does our classifier work at another lab?"
        headline={headline}
        context={`Attack only, one other lab, with the pose coordinates rescaled first. On raw pixels, which is what the app’s upload path uses, the score is ${score(raw.scores.f1)}.`}
        stat={
          <HeroStat
            label="Attack F1, other lab"
            caption={`95% interval ${range(main.ci95.f1)}`}
            spoken={`Attack F1 ${other} at the other lab`}
          >
            <CountUpOnView value={main.scores.f1} format={(x) => x.toFixed(2)} />
          </HeroStat>
        }
      >
        {headline}
      </Hero>
      <p className="generalization__caveat" data-testid="generalization-caveat">
        This isn’t fully independent, since the two labs are connected. We can’t rule out shared animals, and we didn’t formally
        pre-register the analysis. See Methodology and caveats below for the other limits.
      </p>

      <Methodology>
        <div data-testid="generalization-caveats">
          <h3>What this check can and cannot show</h3>
          <ul className="pharm-trust">
            <li>
              <strong>Attack only.</strong> It is the one behavior both labs score. Investigation, mounting and “other” have no
              counterpart in this lab’s vocabulary and are not tested, so this says nothing about them.
            </li>
            <li>
              <strong>Small sample.</strong> One other lab, {main.n_recordings} recordings, and only{' '}
              {main.n_recordings_with_human_attack} of them contain any human-scored attack ({main.counts.human_bouts} bouts). Attack is{' '}
              {pct(main.prevalence, 1)} of all frames.
            </li>
            <li>
              <strong>The camera scale differs.</strong> The model’s distance and speed features are in raw pixels, and the resident
              mouse is about {bodyRatio.toFixed(1)}&times; longer in pixels here ({Math.round(check.protocol.jellyfish_resident_body_length_px)}{' '}
              px against {Math.round(check.protocol.reference_resident_body_length_px)} px, nose to tail base). The headline multiplies
              every coordinate by one factor, {check.protocol.scale_factor.toFixed(3)}, computed from pose only with no labels. The app
              does not do this to uploaded files. Without it the F1 is {score(raw.scores.f1)} (95% interval {range(raw.ci95.f1)}).
            </li>
            <li>
              <strong>Not a fully independent test: the labs are connected.</strong> These recordings are from the Zelikowsky lab.
              Moriel Zelikowsky, one of the two people credited for them, trained as a postdoc with David Anderson at Caltech, whose
              lab recorded CalMS21, and co-authored the paper on the MARS tracking system, most of whose behavior-classifier videos
              come from CalMS21 Task 1. Both datasets use MARS tracking with the same seven body points and a resident&ndash;intruder
              test with C57Bl/6J-background residents and BALB/c intruders. We found nothing showing that Zelikowsky recorded or scored
              any CalMS21 video. This does not show how the model would do at an unconnected lab or with a different tracker.
            </li>
            <li>
              <strong>Shared footage: none found, within the limits of the search.</strong> We compared the tracked poses of CalMS21
              Task 1 training and test recordings (the data that trained and tested the model) with all {main.n_recordings}{' '}
              recordings here, in 30-second windows. For each window, we took the closest match in the distance between the two mice
              and then overlaid every body point. The nearest was still off by 0.35 body lengths, against 0.07&ndash;0.08 for planted
              copies with added noise. This does not rule out overlaps shorter than about 30 seconds (one shorter training recording
              was skipped), mirrored or re-timed video, or footage in other parts of CalMS21, which did not train this model. The search is{' '}
              <code>behavior_groups/footage_search.py</code>.
            </li>
            <li>
              <strong>Shared animals are not ruled out.</strong> We found no way to match individual mice across the two datasets. The
              archive dates 24 of these recordings to August 9&ndash;10, 2021, after CalMS21&rsquo;s June 2021 release, so those
              recordings were not in it. That does not settle which mice they show. They also score{' '}
              {score(check.variants.scaled_shifted.scores.f1)}, but they are among the time-shifted recordings described below. We
              found no date for the rest.
            </li>
            <li>
              <strong>&ldquo;Attack&rdquo; may not mean the same thing.</strong> Each lab’s scorers decide where a bout starts and ends,
              and their conventions may differ. Some disagreement here could be between the two labeling schemes rather than model error.
            </li>
            <li>
              <strong>The two scores are not like for like.</strong> {home} is attack-class F1 (not the 0.89 macro-F1 over all four
              behaviors) on CalMS21’s held-out test set, averaged over {reference.n_seeds} training seeds. The test sets differ in
              recordings, scorers and how common attack is, and the gap between them was not tested, so do not read it as an exact
              measure of what is lost at a new lab.
            </li>
            <li>
              <strong>Time-shifted recordings may flatter the result.</strong> The archive moved the scored bouts of{' '}
              {check.variants.scaled_shifted.n_recordings} recordings, with offsets fitted to when the resident’s nose reaches the other
              mouse. That uses the same pose signal the classifier reads, so the {check.variants.scaled_unshifted.n_recordings} unshifted
              recordings are the cleaner estimate ({score(check.variants.scaled_unshifted.scores.f1)}).
            </li>
            <li>
              <strong>Fixed before scoring, not formally pre-registered.</strong> The analysis script,{' '}
              <code>behavior_groups/classifier_check.py</code>, named the headline result in code before the model was scored on this
              lab&rsquo;s data. Local session logs support that order, but there is no independent, time-stamped registration. The
              difference in camera scale, the CalMS21 score and this lab&rsquo;s attack labels had already been looked at, and rescaling
              could be expected to help.
            </li>
          </ul>
        </div>

        <h3>How these were computed</h3>
        <ul>
          <li>
            The shipped classifier is run unchanged. Nothing is fitted, tuned or thresholded on this lab’s data. A frame counts as a
            predicted attack when attack is the model’s most likely class after its usual smoothing.
          </li>
          <li>
            The human label is this lab’s scored attack by the resident on the intruder. Frame counts are pooled over all recordings,
            because many have no attack at all.
          </li>
          <li>
            Intervals resample whole recordings, not frames, and are likely to be a little narrow with this few recordings containing
            attack.
          </li>
          <li>A human bout is found if any predicted-attack frame falls inside it. A predicted run is correct if it overlaps any human attack.</li>
        </ul>
      </Methodology>

      <section className="card support" aria-labelledby="gen-heading">
        <h3 id="gen-heading">Agreement with the other lab’s human scoring</h3>
        <p className="muted small">
          F1 combines how many human-scored attack frames the model found with how many of its attack calls were right (1.00 is perfect).
          Each line is a 95% interval; the dashed line is the score on CalMS21.
        </p>
        <GeneralizationChart check={check} />

        <div className="grp-table-scroll">
          <table className="pharm-table">
            <caption className="visually-hidden">Attack agreement with the other lab, for each slice of the recordings</caption>
            <thead>
              <tr>
                <th scope="col">Slice</th>
                <th scope="col">Recordings (with attack)</th>
                <th scope="col">F1 (95% CI)</th>
                <th scope="col">Precision</th>
                <th scope="col">Recall</th>
                <th scope="col">Human bouts found</th>
                <th scope="col">Predicted runs correct</th>
                <th scope="col">Average precision (95% CI)</th>
              </tr>
            </thead>
            <tbody>
              {VARIANTS.map(({ key, title, note }) => {
                const v = check.variants[key]
                return (
                  <tr key={key}>
                    <th scope="row">
                      {title}, {note}
                    </th>
                    <td>
                      {v.n_recordings} ({v.n_recordings_with_human_attack})
                    </td>
                    <td>
                      {score(v.scores.f1)} ({range(v.ci95.f1)})
                    </td>
                    <td>{score(v.scores.precision)}</td>
                    <td>{score(v.scores.recall)}</td>
                    <td>
                      {of(v.counts.human_bouts_detected, v.counts.human_bouts)} ({pct(v.scores.bout_recall)})
                    </td>
                    <td>
                      {of(v.counts.pred_runs_correct, v.counts.pred_runs)} ({pct(v.scores.bout_precision)})
                    </td>
                    <td>
                      {score(v.average_precision)} ({range(v.average_precision_ci95)})
                    </td>
                  </tr>
                )
              })}
              <tr>
                <th scope="row">CalMS21 held-out test, for reference</th>
                <td>&ndash;</td>
                <td>{home}</td>
                <td>{score(reference.attack_precision_seed0)} (one seed)</td>
                <td>{score(reference.attack_recall_seed0)} (one seed)</td>
                <td>&ndash;</td>
                <td>&ndash;</td>
                <td>&ndash;</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p className="small muted">
          Average precision does not depend on the attack/not-attack cutoff. A ranking with no skill would score about the share of
          frames that are attack, {score(main.prevalence)}. Across the {check.recording_level.n} recordings, the rank correlation between
          human and predicted time attacking is {score(check.recording_level.spearman_human_vs_predicted_attack_fraction)}; telling
          recordings with no attack from those with some accounts for part of that.
        </p>

        <details>
          <summary>Frame counts and results by group</summary>
          <p className="small">
            All recordings, rescaled: {count(main.counts.tp)} frames both called attack, {count(main.counts.fp)} only the model did,{' '}
            {count(main.counts.fn)} only the human did, and {count(main.counts.tn)} neither did.
          </p>
          <div className="grp-table-scroll">
            <table className="pharm-table">
              <caption className="visually-hidden">Attack agreement by group, rescaled recordings, descriptive only</caption>
              <thead>
                <tr>
                  <th scope="col">Group</th>
                  <th scope="col">Recordings</th>
                  <th scope="col">F1</th>
                  <th scope="col">Human bouts found</th>
                  <th scope="col">Predicted runs correct</th>
                </tr>
              </thead>
              <tbody>
                {GROUPS.map((g) => {
                  const s = check.by_group_scaled[g]
                  return (
                    <tr key={g}>
                      <th scope="row">{GROUP_LABEL[g]}</th>
                      <td>{s.n_recordings}</td>
                      <td>{score(s.scores.f1)}</td>
                      <td>{of(s.counts.human_bouts_detected, s.counts.human_bouts)}</td>
                      <td>{of(s.counts.pred_runs_correct, s.counts.pred_runs)}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <p className="small muted">
            Descriptive only: no intervals, and some groups have very few human bouts. These rows do not show that the model works
            better for one group than another.
          </p>
        </details>
      </section>
    </div>
  )
}
