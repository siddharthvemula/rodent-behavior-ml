# /ml

Owner: krishtotala105

Dataset loading, preprocessing, training, and the trained model. This is where the actual behavior classifier gets built.

## Status (Nov 18)
Real-data work is underway (issue #1): **CalMS21 Task 1 only**, four labels (`attack`, `investigation`, `mount`, `other`), dyadic two-mouse schema (see `../ARCHITECTURE.md` "Data schema"). Plan: scikit-learn baseline on engineered dyad features first, a GRU/1D-CNN only if its macro-F1 is poor. Training runs on Colab/Kaggle (no torch/GPU locally).

Done (baseline, `ml/baseline-model` PR):
- `download_data.py`, `preprocess.py`: see below. 
- `features.py`: 391 per-frame features (feature set `v2`, the default) from keypoints only (no tracker scores, since uploads don't have them): per-mouse body shape/speed/acceleration/turning/bend, dyad distances/facing/approach, where each mouse is in the other's body frame (forward/lateral), each with rolling mean/std at 0.17 s, 0.5 s and 1.5 s, plus 1 s past/future/trend and 3 s context for the key distance/speed/facing features. The original 210 are still available as `feature_set="v1"`. Rotation- and translation-invariant (tested); no absolute arena position.
- `model.py`: `HistGradientBoostingClassifier` (class-balanced) + probability smoothing (31 frames ~1 s). The artifact (`model.joblib`, 1.8 MB) is loaded only by the exact scikit-learn version that trained it (1.7.1, pinned in `requirements.txt`; `load_model` refuses a mismatch).
- `train.py`: grouped CV on train and a 3-seed fit; each run scores the official test split for all 3 seeds, smoothed and unsmoothed, plus controls, and writes `model.joblib` (the seed-0 fit) and `metrics.json`. Retrain with a Python 3.10+ venv matching `requirements.txt`.
- `inference.py`: `predict_behaviors(keypoints, frame_rate)` and `compare_behaviors(control, treated, ...)`, same output shapes the backend already expects. Resamples any frame rate to 30 Hz.
- `cv_eval.py`: the development loop, repeated recording-level CV on train only with bootstrap CIs and paired comparisons (see "Improving the model" below). Never reads the test split.
- `tests/` (run in CI).

## Current model results (v2; `metrics.json`, CalMS21 Task 1)
`macro-F1` is the unweighted mean of F1 over all four classes, including `other`. The other columns are each class's own F1.

| | macro-F1 | attack | investigation | mount | other |
| --- | --- | --- | --- | --- | --- |
| 5-fold grouped CV on train (pooled) | 0.858 (per fold 0.854 +- 0.011) | 0.752 | 0.862 | 0.873 | 0.942 |
| **Test, deployed model (seed 0)** | **0.887** | 0.824 | 0.849 | 0.924 | 0.952 |
| Test, average of 3 seeds | 0.887 | 0.825 | 0.849 | 0.924 | 0.952 |
| control: always predict `other` (no model) | 0.187 | | | | |
| control: model trained on shuffled labels (one separate fit) | 0.238 | | | | |

**CalMS21's Task 1 definition** (mean F1 of attack, investigation and mount; `other` left out; all test frames pooled): **0.866** for the deployed model (3-seed average: also 0.866). Use this, not 0.887, to compare with CalMS21's published scores. The paper's Task 1 results are averages over 5 runs; the deployed figure is one run. Frame-level F1, not segment-level.

Caveats, read these before quoting a number:
- Test (0.887, deployed model) is higher than CV (0.858, pooled), possibly because test has a different class mix (mount is 12% of test vs 5.6% of train, and it scores highest of the three behaviors). This explanation was not tested. Don't assume test is "better"; quote both.
- The 3 test seeds change only the random seed (which random half of the frames is used for training, and scikit-learn's `random_state`), so their spread (about 0.0003) understates real variance. For comparison, the CV fold-to-fold spread is 0.011. 19 test recordings is a small sample, and only 5 of them contain any `attack`.
- This repo can't show that test results played no part in choosing the feature set, the 31-frame smoothing window or the first hyperparameters. The later setting changes were compared with train-only CV (below; those outputs are not committed). Smoothing helps in that CV (+0.003 for the current features, paired CI excludes 0). On test the deployed model scores lower with it (0.887 smoothed vs 0.894 unsmoothed; that difference was not tested). We kept it. The test split has been scored for both the earlier 210-feature model and the current one.
- `attack` is the weakest class (attack-class F1: 0.75 in pooled CV, 0.82 on test for the deployed model), confused mostly with `investigation` (deployed model on test: attack precision 0.77 vs recall 0.88, so it over-calls attack).
- Per-recording behavior frequencies (what the compare view diffs) track ground truth closely on test for the deployed model: Pearson r 0.98-0.99, mean abs error 0.7-2.9 points of time fraction.
- CalMS21 has no real treatment labels; the compare view diffs two arbitrary recordings.

Per the plan, a GRU/1D-CNN is only warranted if this macro-F1 were bad. It is not, so this model ships.

**GRU comparison (historical, not rerun).** These results are recorded on the unmerged `gru-exploration` branch (`ml_exploration/gru/`). The GRU was compared with the **earlier 210-feature model**, not the current one, and its output was **not smoothed**. Four-class macro-F1 on test, all averages of 3 seeds: GRU on 30 per-frame features 0.871 unsmoothed (0.873 on all 210 features); the 210-feature model 0.886 smoothed and 0.889 unsmoothed (the unsmoothed average comes from the per-seed values in `ml/metrics.json` at commit `93aef11`). In 5-fold CV on train, the four-class macro-F1 fold means (one run each, not 3-seed averages) were higher for the GRU: 0.852 (30 features, unsmoothed) vs 0.846 (210-feature model, smoothed). No smoothed GRU score is recorded.

Backend and frontend are migrated to this model (`backend/ml_model/` is a copy, enforced by `backend/tests/test_ml_sync.py`).

### Improving the model (Nov 20): what was tried
Goal was test macro-F1 above 0.90. **Not reached.** As 3-seed test averages (four-class macro-F1), this round's 391-feature model scored **0.887**; the earlier 210-feature model's historical score was 0.886. That earlier result was already known when this round started. Repeated CV on train (3 repeats x 5 recording-level folds) went from 0.850 to 0.858; this is a different protocol from the single 5-fold CV in the table above. The changes below were compared with `cv_eval.py` on train only (same folds for both sides of each comparison, paired bootstrap over recordings; outputs not committed).

| Change | CV macro-F1 vs previous | Kept? |
| --- | --- | --- |
| v2 features (391, was 210) | 0.8503 -> 0.8578, **+0.0076**, paired 95% CI [+0.0018, +0.0140] | yes |
| Viterbi, min-bout filter, per-class windows, other window sizes | best +0.0006, CI includes 0 | no |
| attack class weight x0.5 / x0.75 / x1.5 | -0.0013 / -0.0003 / +0.0003, all within noise | no |
| 4 hyperparameter configs (leaves, regularization, learning rate) | -0.0018 to +0.0008, all within noise | no |
| LightGBM / XGBoost | not tried (expected gain small, adds a backend dependency) | n/a |

The v2 gain is mostly `attack` (repeated-CV attack-class F1 0.734 -> 0.756). Investigation<->other confusion barely moved (investigation called other: about 12.8k -> 13.0k CV frames; other called investigation: about 20.5k -> 19.8k). On test, the 3-seed average of four-class macro-F1 moved +0.002 (seed 0: +0.001); a paired test-set comparison was not computed, so the CV result is the evidence for v2.

Reproduce: `python ml/cv_eval.py run --name v2` (then `report`, `compare --a baseline --b v2`, `postproc --name v2`); `--feature-set v1` gives the baseline. Out-of-fold probabilities are cached in the gitignored `data/processed/cv/`.

### Quick start
```
python ml/download_data.py          # ~457 MB download, needs ~6 GB free while extracting
python ml/preprocess.py             # JSON (1.7 GB) -> data/processed/*.npz
pytest ml/tests
```

### What the data looks like (verified on the real files)
| | recordings | frames | attack | investigation | mount | other |
| --- | --- | --- | --- | --- | --- | --- |
| train | 70 | 507,738 | 2.8% | 28.9% | 5.6% | 62.7% |
| test | 19 | 262,107 | 4.8% | 23.4% | 12.2% | 59.7% |

30 Hz, 1024x570 px, 7 keypoints per mouse, mouse 0 = resident, mouse 1 = intruder. Report **macro-F1 and per-class F1**, never plain accuracy (`other` is ~60%). Note the train/test class balance differs (mount 5.6% -> 12.2%, attack 2.8% -> 4.8%), so validation scores from a split of train will not exactly predict test. The dataset readme says train and test are split by animal identity. The paper says animal identities are unique to a sequence "in almost all cases" and are not tracked in the dataset, so we could not check that claim from the released files. What we verified is that the split keeps whole sequences, with no exact matches between train and test under the checks run (sequence IDs, whole sequences, single frames, and windows of 2, 30 and 150 frames; one-off checks, not committed code). Always split by recording, never by frame.

### Updating the backend after retraining
1. Keep `predict_behaviors` / `compare_behaviors` signatures in `inference.py` (the backend calls them).
2. `cp ml/{features,model,preprocess,inference}.py ml/model.joblib backend/ml_model/` (CI fails if you forget). See `backend/ml_model/inference.py`'s docstring for why that duplication exists (Vercel Services builds `backend/` independently from `ml/`).

## Dataset
[CalMS21](https://data.caltech.edu/records/s0vdx-0k302) Task 1 (classic classification). Cite the CalMS21 paper (Sun et al., 2021, "The Multi-Agent Behavior Dataset: Mouse Dyadic Social Interactions"). The Caltech record lists it as CC BY 4.0; we stay non-commercial regardless. Never commit the raw data (`/data/raw/` and `/data/processed/` are gitignored). MABe22 was dropped, see `../ARCHITECTURE.md`.

## Layout
```
/ml
  download_data.py   # fetches CalMS21 Task 1 into gitignored data/raw/calms21/
  preprocess.py      # schema, upload parser, CalMS21 loader, splits, .npz cache
  features.py        # per-frame features from keypoints
  model.py           # classifier, smoothing, (de)serialization
  train.py           # CV + fit + test evaluation, writes model.joblib/metrics.json
  inference.py       # predict_behaviors / compare_behaviors (what the backend calls)
  model.joblib, metrics.json
  export_clip.py     # slice a CalMS21 recording into an upload-ready JSON for demos
  export_demo_clips.py  # precompute predictions + annotations for two test-split clips (guided demo data)
  tests/             # pytest, run in CI
```

## Output contract
`inference.py` must return results in the shape `/backend/main.py`'s response models expect an ordered list of `{start_time, end_time, behavior_label, confidence}` for predict, and `{control, treated, difference}` frequency dicts for compare. Check `../ARCHITECTURE.md` and `../backend/main.py` before changing that shape, the backend and frontend are already built against it.
