# GRU exploration (sandbox, not production)

Question: does a recurrent neural net beat the scikit-learn `HistGradientBoostingClassifier` baseline on CalMS21 Task 1 (attack / investigation / mount / other)?

**Answer: no. The baseline stays.** Nothing here touches `ml/`, `backend/ml_model/` or anything deployed.

## What we tried
- `gru_exp.py`: 2-layer bidirectional GRU (hidden 96, dropout 0.3) over the 30 per-frame *base* geometric features from `ml/features.py` (no rolling windows; the net learns temporal context itself), z-scored with train statistics.
- Training: random 256-frame crops, class-weighted cross-entropy ("balanced", as in the baseline), AdamW + OneCycle, 12 epochs, light input noise. Inference runs whole recordings in overlapping chunks.
- Protocol mirrors `ml/train.py`: grouped 5-fold CV over train recordings, fit on all train with 3 seeds, official test split evaluated once per seed, no model selection on test.
- Controls: frame-permuted labels (same as the baseline's) and labels swapped between recordings.

Run: `python -I ml_exploration/gru/gru_exp.py --epochs 12 --tag base` (add `--full` for the 210-feature variant) (needs PyTorch; used a separate venv so `ml/requirements.txt` is unchanged). Raw output: `results_base.json`, `run_base.log`.

## Results

| | Baseline (HGB) | BiGRU (30 base features) | BiGRU (all 210 features) |
|---|---|---|---|
| Test macro-F1 (3 seeds) | **0.886** ± 0.0004 | 0.871 ± 0.002 | 0.873 ± 0.003 |
| Test attack / investigation / mount / other F1 | **0.819** / **0.850** / **0.922** / **0.952** | 0.783 / 0.840 / 0.912 / 0.950 | 0.791 / 0.841 / 0.910 / 0.951 |
| CV macro-F1 (5-fold mean) | 0.846 ± 0.014 | 0.852 ± 0.015 | 0.852 ± 0.015 |
| Shuffled-label control (test) | 0.238 | 0.106 (frame-permuted), 0.204 (recording-swapped) | 0.112 (frame-permuted), 0.243 (recording-swapped) |

The GRU learns real signal (controls collapse) but loses on test by ~0.015 macro-F1, mostly on `attack`. On CV the 0.006 difference is well inside fold noise, so the two are effectively tied.

## Follow-up: GRU on all 210 features
We also fed the GRU all 210 baseline features (including the engineered rolling-window ones, `--full`, results in `results_full.json` / `run_full.log`) to see if it would close the gap. It didn't: test macro-F1 landed at 0.873, within noise of the 30-feature GRU's 0.871 and still ~0.013 below the baseline's 0.886. Both shuffled-label controls stay near chance, confirming the model is learning real signal, just not enough to beat the baseline.

## Final recommendation
Use HistGradientBoosting as the production model. The GRU experiments are documented here as rejected alternatives, not something we pursued further.

## Why we kept the baseline
- No accuracy gain: worse on test, tied on CV.
- The baseline's rolling mean/std features (5/15/45 frames) and 31-frame probability smoothing already capture most of the temporal context a GRU would learn. With only 70 training recordings, there is little extra for a neural net to exploit. (Interpretation; not ablated.)
- Cost: ~32 min per full run vs. minutes, plus a PyTorch dependency in the deployed stack.

## Caveats
- One configuration, no hyperparameter search.
- Single official train/test split.
