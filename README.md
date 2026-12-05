# Rodent Behavior Analysis

A classifier that labels mouse social behavior (attack, investigation, mount, other) from pose keypoints of two interacting mice, and compares behavior frequencies between two recordings. Automated behavior scoring like this replaces a task that is currently done by hand in studies of rodent behavior.

**Researchers:** see the [usage guide](./docs/USAGE_GUIDE.md) for how to use the tool and how far to trust it.

> **Scope note:** this project demonstrates automated behavior classification and comparison. It does not diagnose anything or show that a drug or treatment worked. The compare demo uses two real CalMS21 recordings as a stand-in for control and treatment groups, because we have no real drug-trial data. Differences it reports are between those two clips only and are not a statistical test or evidence of a treatment effect. The separate Pharmacology demo tab uses real dose-group data (see below) and reports effect sizes and corrected p-values for those 32 mice only; that is not evidence about drugs in general or that any treatment worked.

Built by a 4-person team, due Dec 9, 2026.

## Read first
- [`PROJECT_PLAN.md`](./PROJECT_PLAN.md) — locked scope, roles, timeline. Read before writing any code.
- [`ARCHITECTURE.md`](./ARCHITECTURE.md) — stack, folder layout, API contract. The contract is binding, propose changes instead of silently deviating.

## Layout
- [`/ml`](./ml) — dataset pipeline and model (pose-keypoint classifier, scikit-learn; the deployed model on the CalMS21 Task 1 test split: 0.887 four-class macro-F1, including `other`, and 0.866 by CalMS21's definition, which leaves `other` out; see `ml/README.md`)
- [`/backend`](./backend) — FastAPI service serving predictions and comparisons
- [`/frontend`](./frontend) — React (Vite) app
- Deployed on Vercel, auto-deploys from `main`

## Classifier results across training seeds (CalMS21 Task 1)
The deployed model is the **seed 0** fit. To show how much the training seed matters, [`ml/multi_seed_eval.py`](ml/multi_seed_eval.py) refits the current model with seeds 0-4 (same features, settings, smoothing and official train/test split; the seed picks the random half of training frames and sets scikit-learn's `random_state`). All values are frame-level, on all 19 test recordings pooled.

| Test score | Deployed (seed 0) | Mean ± sd, seeds 0-4 |
| --- | --- | --- |
| Four-class macro-F1, including `other` | 0.8873 | 0.8876 ± 0.0002 |
| CalMS21 three-class macro-F1, without `other` | 0.8657 | 0.8661 ± 0.0004 |
| Attack-class F1 (not macro-F1) | 0.8242 | 0.8257 ± 0.0020 |

sd is the sample standard deviation (n - 1). It covers only the training seed, not how scores would change with other recordings or labs. No model was chosen from these results. Per-seed values, versions and input hashes are in [`ml/multi_seed_results.json`](ml/multi_seed_results.json). To reproduce: `pip install -r ml/requirements.txt`, then `python ml/download_data.py && python ml/preprocess.py && python ml/multi_seed_eval.py`. The last script does not overwrite the model or `ml/metrics.json`, and stops without writing results if it can't reproduce the committed seeds 0-2 and the deployed model.

## Baseline comparison
A logistic regression baseline ([`ml/baseline_logreg.py`](ml/baseline_logreg.py)) uses the same features, train/test split and metrics as the deployed model. Scores are on CalMS21 Task 1, 19 test recordings, one training seed.

| Model | Four-class macro-F1, including `other` |
| --- | --- |
| Gradient boosting (deployed) | 0.887 |
| Logistic regression (baseline) | 0.853 |

The 95% interval of the gap (deployed minus baseline, bootstrap over test recordings) is 0.020 to 0.049. The baseline may be under-tuned, because C=0.1 and smoothing window 61 were the largest values searched. Without smoothing, the logistic regression baseline scores 0.861 on the test set, which would make the gap about 0.026; the smoothing window of 61 was chosen by training cross-validation, so 0.853 is the reported number. The 0.020 to 0.049 interval is for the gap against the 0.853 baseline; no interval was computed for the unsmoothed comparison. Values are from [`ml/metrics.json`](ml/metrics.json) and [`ml/baseline_logreg.json`](ml/baseline_logreg.json).

## Data
Built on [CalMS21](https://data.caltech.edu/records/s0vdx-0k302) Task 1 (Sun et al., 2021, "The Multi-Agent Behavior Dataset: Mouse Dyadic Social Interactions"), listed as CC BY 4.0 on CaltechDATA; we stay non-commercial and cite it regardless. The raw data is not committed to this repo, `python ml/download_data.py` fetches it. There are two exceptions. First, [`frontend/public/samples/`](frontend/public/samples/) holds the keypoints for the first 100 s of two test-split recordings (mouse071 and mouse076, rounded to 0.1 px), published so visitors have a file to try the upload tabs with; CC BY 4.0 allows this with attribution, which is included in [its README](frontend/public/samples/README.txt) and next to the download links. Second, [`frontend/src/data/demo_clips.json`](frontend/src/data/demo_clips.json): CalMS21's own annotations for the first 100 s of two **test-split** recordings (shown in the guided demo as Clip A and Clip B), stored next to this project's model predictions for the same frames. The annotations are CalMS21's, used under CC BY 4.0 (Sun et al., 2021) and only changed by being run-length encoded; the file records the license, the source and what was changed, and anything that displays them must show that attribution. The predictions and agreement numbers are ours. `python ml/export_demo_clips.py <clip A> <clip B>` regenerates the file and refuses any clip that is not a verbatim slice of a test-split recording, so the demo can never show predictions on training data. A test fails if the model is retrained without regenerating it.

### Pharmacology demo dataset (separate from CalMS21)
The "Pharmacology demo" tab uses real yohimbine dose groups (saline, 1, 3 and 6 mg/kg; 8 mice each) from:

> von Ziegler, L. M., Roessler, F. K., Sturman, O., O'Connor, E. C., & Bohacek, J. (2023). *Raw video and pose estimation data of top view open field mouse behavior recordings after yohimbine injections* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.8188683

Licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We use only the DeepLabCut pose CSVs and `METADATA_ROCHE.csv`, not the videos, and not the data's authors' analysis: the three open-field metrics (distance traveled, time in center, average speed) are our own computation in `pharmacology/open_field.py`. This dataset has no behavior labels, so the CalMS21 classifier is not run on it. Distances are in image pixels, since the data has no physical scale. Raw data is not committed; `python pharmacology/download_data.py` fetches it, and `python pharmacology/open_field.py` regenerates `frontend/src/data/open_field.json`. The Pharmacology page shows these statistics (effect-size charts with intervals, an exploratory time course and a "How much to trust this" section) above the raw per-mouse dots. `python pharmacology/dose_response.py` writes `frontend/src/data/dose_response.json`: per-dose effect sizes vs saline (Hedges' g and raw difference, bootstrap 95% CIs), exact two-sided permutation p-values with Holm correction across a fixed family of 6 primary comparisons (distance and center time, 3 doses each), a dose-trend test, and a simulated power note (with 8 vs 8 mice only effects of about d = 1.6 are detectable at 80% power, about d = 2.2 after correcting for the family). These statistics describe these 32 mice only; they are not evidence about yohimbine in general. In this data distance falls steeply with dose (3 and 6 mg/kg clearly different from saline), while time in center is a non-monotonic bump (1 mg/kg differs from saline, 6 mg/kg does not).

**Richer metrics (phase B).** `python pharmacology/richer_metrics.py` (needs the raw pose files) writes `frontend/src/data/open_field_rich.json`, and `dose_response.py` then analyzes it from that committed JSON. It adds time immobile, center time counted over *moving* frames only, and per-bin distance time courses, with the immobility threshold (1 px/frame, smoothed over 15 frames; the pooled speed distribution has no clean valley) and the two primary metrics fixed in code (this repo's history can't show they were set before any group comparison was looked at: the code and its results first appear in the same commit). A second family of 6 primary comparisons uses Holm within the family and, more conservatively, across all 12 primary comparisons of both phases. What it shows, for these 32 mice:
- **6 mg/kg increases immobility** (about +17 points, Holm p 0.004, across-all p 0.007); 1 and 3 mg/kg do not reach significance. The same conclusion holds at thresholds 0.5 and 2 px/frame.
- **The center-time increase at 1 and 3 mg/kg is not just a movement artifact:** counting only moving frames it persists (g about +2, Holm p 0.006 and 0.004; across-all 0.012 and 0.007) at every threshold tried, and 1 mg/kg barely changes distance. Restricting to moving frames is a partial adjustment, not a causal one. At 6 mg/kg the effect is not significant.
- **The distance effect has a time course** (exploratory, effect sizes only): saline mice habituate over the session; 1 mg/kg shows an early suppression that fades after roughly 15 min, whereas 3 and 6 mg/kg stay suppressed throughout, most strongly early. Minutes assume the inferred 30 fps below; the bins are equal lengths of frames.
- Corner time while moving (lower at all doses), immobile-bout counts and nose-to-tailbase length are **exploratory** (no multiplicity adjustment, raw p-values only); body length is a weak proxy from a top-down view and shows nothing.

**Frame rate is not stated in the dataset** (the Zenodo record and metadata give none, and the videos are not included here). The authors' own analysis code for these 32 files uses 30 fps (`KmeansClustering_YohimbineRoche_25Clusters.Rmd`, which also trims frames 300 to 36000, i.e. 10 s to 20 min at 30 fps), and the recordings are about 53.9k frames, i.e. 29.97 min at 30 fps. One of their supplementary-figure scripts divides frames by 25, so this is inferred, not verified. Anything shown in minutes must say so; distance and center-time results here do not depend on it.


### Behavior-groups comparison (separate from CalMS21 and from the classifier)
The "Behavior groups" tab compares four groups of resident mice (naive n=8, stress n=14, social isolation n=14, mated n=14) in the **InvincibleJellyfish** lab's recordings from EMBER-DANDI 000564 (Days of our Mice, DooM, version 0.261015.2324, CC BY-NC-SA 4.0, non-commercial). The group comparison uses that lab's own human-scored bouts directly; the CalMS21 classifier is not used in it, because its classes do not match this lab's vocabulary (it is tested separately on the one shared behavior, see the generalization check below). Only the six behaviors scored in every recording of every group are used (attack, dominancegroom, sniff, sniffgenital, dig, selfgroom); allogroom and escape are excluded because coverage is uneven. Citation: Marks, M., Yang, R., Liu, Z., et al. (2026). Days of our Mice (DooM): a cross-laboratory dataset of mouse social behavior (Version 0.261015.2324) [Data set]. EMBER-DANDI Archive, dandiset 000564. https://doi.org/10.60533/ember-dandi.000564/0.261015.2324
`python behavior_groups/download_data.py` fetches the files (annotations, pose for the frame range, and `.slp` for the provenance of bout-time corrections, never the videos), `python behavior_groups/group_metrics.py` writes `frontend/src/data/jellyfish_videos.json`, and `python behavior_groups/group_comparison.py` writes `frontend/src/data/group_comparison.json`. The design (12 metrics: time in behavior and bouts per minute for six behaviors; 3 groups vs naive; 36 planned comparisons; exact permutation tests; Holm across all 36) is fixed in code (this repo's history can't show it was set before any group comparison was run: the code and its results first appear in the same commit). Findings in the data that shape the page: frame numbers start near 4950 rather than 0, so the observation window is the tracked frame range; the archive time-shifted the bouts of 25 of 50 recordings (6 of 8 naive), so a re-run without them is not possible; most of these behaviors are rare. With these groups none of the 36 comparisons is significant after correction. Tests: `pytest behavior_groups/tests`. These are observed group differences, not validated causal effects, and "stress" is foot-shock stress per a dataset contributor.

## Video demo
Four InvincibleJellyfish test-split recordings (naive, stress, social isolation, mated) with the CalMS21-trained model's per-frame predictions and that lab's MARS keypoints, as shipped in the archive, drawn over the video. Predictions are computed offline; nothing is inferred during playback. Inputs are rescaled by the same factor as the headline generalization check. Only "attack" has been compared with this lab's labels. MARS is the Mouse Action Recognition System (MARS), Segalin et al., eLife 2021;10:e63720, doi 10.7554/eLife.63720; we use its keypoints as the reference, not as a benchmarked system. For the recordings we use (one lab, 50 videos), `videos.csv` lists `tracking_method` MARS with the same seven body points; the dataset as a whole mixes DeepLabCut (342), SLEAP (195) and MARS (50).

```bash
pip install -r ml/requirements.txt -r behavior_groups/requirements.txt
python behavior_groups/download_data.py      # pose and metadata
# download InvincibleJellyfish/<id>.mp4 for the four IDs in export_video_demo.py into behavior_groups/data/videos/
python behavior_groups/export_video_demo.py  # predictions -> frontend/public/video-demo/
python behavior_groups/prepare_video_demo.py # trimmed, re-encoded videos -> the same folder
```

The media and JSON are git-ignored. The "Video demo" tab appears under `npm run dev`, or in a build with `VITE_VIDEO_DEMO_BASE_URL` set (see `behavior_groups/upload_video_demo.py`). Data: Zelikowsky/Conoscenti, EMBER-DANDI 000564, CC BY-NC-SA 4.0. Citation: Marks, M., Yang, R., Liu, Z., et al. (2026). Days of our Mice (DooM): a cross-laboratory dataset of mouse social behavior (Version 0.261015.2324) [Data set]. EMBER-DANDI Archive, dandiset 000564. https://doi.org/10.60533/ember-dandi.000564/0.261015.2324

## Your video

Pick a local MP4 and its keypoints JSON; the keypoints go to `/api/predict` and the labels are replayed over the video, which never leaves the browser. Coordinates from a 1024x768 video are rescaled in the browser first (checkbox, on by default). The tab appears under `npm run dev` (set `VITE_YOUR_VIDEO_ENABLED=false` to hide it) and in a build only with `VITE_YOUR_VIDEO_ENABLED=true`.

## Video to keypoints (experimental)

**EXPERIMENTAL, not in the live app (it can be run locally, below): keypoints estimated from video by our own model.**

Results of a broader test on 15 recordings (spike 6):

Overall result against the pre-registered bars: FAIL (presence in attack frames).

- Keypoint error, pooled: median 8.0 px, p90 20.6 px; all 15 recordings within the bar (median at most 15 px, p90 at most 40 px).
- Attack F1: 0.500, versus 0.817 with MARS keypoints.
- Both mice present: 94.7 percent of all frames, but only 67.2 percent of attack frames, with 0 of 10 attack recordings reaching 90 percent. The cause has not been determined.
- False-attack rate: 0 per hour, because the model (Method C) predicted no attack on the five recordings without attack. It tends to stay quiet; this is not a precision result.

Limits:

- These recordings were used in earlier classifier checks and in the scale-factor calculation.
- The reference is MARS output, not human-marked points.
- Same camera setup only: 1024x768, one dark and one white mouse.
- The tool refuses clips where both mice are present in under 90 percent of frames.

`tools/video_to_keypoints/` turns a raw top-view video into the keypoints JSON that the Your video tab accepts. It runs offline: brightness tracking finds the dark (resident) and bright (intruder) mouse, then a small network places the seven points on each. It needs torch, torchvision, numpy, scipy, Pillow and imageio-ffmpeg, plus the model weights, which are not in the repository.

```
python tools/video_to_keypoints/video_to_keypoints.py VIDEO.mp4 OUT.json --weights ~/rodent_c_data/model_c.pt
```

Coordinates are written in 1024x768 video pixels, so leave the tab's "Coordinates are from a 1024x768 video" box on. With `--scaled` they are written multiplied by 0.773765446567018 (the classifier's 1024x570 frame) for sending straight to `/api/predict`.

It refuses videos that are not about 1024x768 (within 2 percent), are shorter than 3 s, or where both mice are found in under 90 percent of frames. Frames where a mouse is lost are filled by interpolation. `parity.py` checks an output against the training run's own predictions.

### Estimating keypoints inside the app (local only)

Where the weights and packages are present, the Your video tab shows a second mode, "Estimate keypoints from my video (experimental)". The video is uploaded to your own backend, processed in a temporary folder and deleted. Elsewhere, including the live site, the mode is hidden.

```bash
# terminal 1
cd backend
pip install -r requirements.txt
read -rs VIDEO_ACCESS_CODE && export VIDEO_ACCESS_CODE   # type a code of your choice; it is not shown or saved
VIDEO_TO_KEYPOINTS_PYTHON=/path/to/python-with-torch uvicorn main:app --port 8000
# terminal 2
cd frontend
VITE_API_BASE_URL=/api npm run dev
```

- `VIDEO_TO_KEYPOINTS_MODEL`: weights file, default `~/rodent_c_data/model_c.pt`.
- `VIDEO_TO_KEYPOINTS_PYTHON`: interpreter with torch, torchvision, numpy, scipy, Pillow and imageio-ffmpeg; default is the one running the backend.
- `GET /api/video-to-keypoints/status` says whether it is available. `POST /api/video-to-keypoints` (field `file`) returns `keypoints` and `presence`.
- `VIDEO_ACCESS_CODE`: required, also locally. Uploads must send it as the `X-Access-Code` header (the page has a box for it). With no code set, every upload is refused and the mode is hidden.
- Limits: 30 s (longer clips are rejected, not trimmed) and 25 MB.
- `VITE_VIDEO_KEYPOINTS_BASE_URL` (frontend, optional): address of a separate video server, ending in `/api`. That server accepts browser calls only from `https://rodent-behavior-ml.vercel.app`. Never put the access code in a `VITE_` variable.
- The access code is the only protection and there is no limit on wrong guesses, so use a long random one on any server others can reach.

The container files for a separate video server are in [`deploy/cloudrun/`](deploy/cloudrun/).

#### Cloud and local results

Cloud results can differ slightly from local ones. Measured with the same clips on a private Cloud Run test (Linux, CPU) and on a Mac:

| Clip | Point difference: median / p90 / p99 / largest | Frames that changed label |
|---|---|---|
| 30 s, no predicted attack | 0.23 / 0.88 / 3.25 / 11.3 px | 4 of 900 |
| 20 s with attacks | 0.36 / 2.29 / 18.4 / 70.0 px | 1 of 600 (attack frames 141 local, 140 cloud) |

The cause has not been determined. These are two clips from one recording, and the second was chosen because the tracker finds both mice well enough there.

## License
Code in this repo is MIT licensed (see `LICENSE`). This does not apply to the third-party data, which keeps its own licenses: CalMS21 and the pharmacology data are CC BY 4.0; EMBER-DANDI 000564 is CC BY-NC-SA 4.0 (non-commercial, share-alike).

### Classifier generalization check (InvincibleJellyfish "attack")
`python behavior_groups/classifier_check.py` runs the unmodified CalMS21 model on the 50 InvincibleJellyfish recordings and compares its attack frames with that lab's human `mouse1 -> mouse2 attack` bouts (the only overlapping behavior), writing `frontend/src/data/classifier_check.json` (shown in its own section of the Behavior groups tab). No model is fitted to this lab's labels. A frame counts as a predicted attack when attack is the model's most likely class, so the code sets no cutoff, and it searches over no settings. The only setting derived from this lab's data is the scale factor below, computed from its pose data without its labels. The module names which result is the headline. This repo can't show that it was written before the model was scored on this data (the script and its results first appear in the same commit), and the analysis was **not formally pre-registered**: there is no independent time-stamped record. By our own account, the pose scale, the CalMS21 score and this lab's attack labels had already been looked at. All F1 values here are **attack-class F1, not macro-F1**, from the deployed model (seed 0). Primary, **rescaled** (all coordinates multiplied by one pose-derived factor, since the model works in raw pixels and this lab's resident is ~1.3x longer in pixels): attack-class F1 (not macro-F1) 0.78 (95% CI 0.74-0.82, bootstrap over recordings), vs attack-class F1 0.82 for the same model on the held-out CalMS21 test set (not rescaled). Also rescaled: average precision 0.84 against a 0.037 base rate; 94% of human bouts detected and 83% of predicted runs correct. **Unrescaled** (raw pixels): attack-class F1 (not macro-F1) 0.75. Uploads are processed unrescaled, but this 0.75 was scored offline on whole recordings, not through the upload path. Shifted and unshifted recordings are reported separately. The archive records that it shifted bouts earlier because they were late relative to the video and pose. The script's notes say the offsets were fitted on pose proximity, which would favor agreement; this repo can't verify how they were chosen. Caveats: one lab, 25 of 50 recordings contain human attack (417 bouts), labeling conventions may differ between labs, and this is **not a fully independent test**.

**Connection to CalMS21.** Moriel Zelikowsky, credited with Michael Conoscenti for the InvincibleJellyfish recordings (`labs.csv` in the DANDI archive), [trained as a postdoc with David Anderson at Caltech](https://psych.utah.edu/people/adjunct-faculty/moriel-zelikowsky.php), whose lab recorded CalMS21, and co-authored the [MARS paper](https://europepmc.org/article/PMC/PMC8631946), most of whose behavior-classifier videos come from CalMS21 Task 1. CalMS21 and the 50 recordings we use from this archive (one lab) both use MARS tracking with the same seven keypoints and a resident-intruder test with C57Bl/6J-background residents and BALB/c intruders. The archive as a whole mixes DeepLabCut (342 videos), SLEAP (195) and MARS (50), per its `videos.csv`. We found nothing showing that Zelikowsky recorded or scored any CalMS21 video. (The DANDI dataset's single author list, covering all 15 labs, also includes CalMS21 creators David Anderson, Ann Kennedy and Jennifer Sun; Anderson's own lab folder there, JovialSwallow, is not used here.)

**Shared footage and animals.** A pose search, [`behavior_groups/footage_search.py`](behavior_groups/footage_search.py), compared CalMS21 Task 1 train and test with all 50 recordings in 30 s windows: best match by inter-mouse distance per window, then an overlay of all keypoints. The nearest was off by 0.35 body lengths, against 0.07-0.08 for planted copies with added noise, so no shared footage was found. It does not rule out overlaps shorter than about 30 s (one shorter training sequence was skipped), mirrored or re-timed video, or other CalMS21 subsets. It overlays only the one best-correlated candidate for each window, so another true match could be missed, as could a tracker run that differs much more than the added noise. **Shared animals are not ruled out**: we found no way to match mice across the datasets.

To reproduce the search (it prints its result and writes nothing; the CalMS21 download is about 457 MB and needs about 6 GB free while extracting):

```bash
pip install -r ml/requirements.txt -r behavior_groups/requirements.txt
python ml/download_data.py && python ml/preprocess.py   # CalMS21 Task 1 -> data/processed/*.npz
python behavior_groups/download_data.py                 # InvincibleJellyfish -> behavior_groups/data/
python behavior_groups/footage_search.py
```

Expected: 10/10 planted clips found; smallest all-keypoint mismatch 0.350 body lengths (train) and 0.506 (test), no window below 0.25; planted copies with 10 px noise 0.066-0.078.
