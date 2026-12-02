"""Does our CalMS21 "attack" generalize to another lab's human "attack" labels? (InvincibleJellyfish)

    python behavior_groups/classifier_check.py [data_dir] [out.json]
    -> frontend/src/data/classifier_check.json   (needs the raw data, the CalMS21 cache and scikit-learn 1.7.1)

The classifier (ml/model.joblib) was trained on CalMS21 only and is run here AS IS: nothing is fitted,
tuned or thresholded on this lab's data, so there is no train/test split to protect; this is a single
evaluation on an unseen lab. Only "attack" is compared: it is the one behavior both label sets share.
The classifier's other classes (investigation, mount, other) have no counterpart in this lab's vocabulary
and are not evaluated.

Protocol, fixed BEFORE any agreement number was computed (only pose scale and annotation structure had
been inspected; no predictions had been made)
 * Prediction = ml.inference.predict_frames (30 Hz, 391 features, 31-frame smoothing), frame is "attack"
   if the argmax class is attack. Also reported threshold-free: average precision of P(attack).
 * Human label = this lab's `mouse1 -> mouse2 attack` bouts (the resident attacking), per frame of the
   observation window. Corrected bout times as shipped by the archive.
 * Scale. The model's length features are in raw pixels and CalMS21 is one camera. This lab's resident is
   ~1.3x longer in pixels. PRIMARY rescales all coordinates by ONE global factor =
   median CalMS21 resident nose-to-tail / median resident nose-to-tail over these 50 recordings. It uses
   pose only, no labels. (Every feature is a relative distance, speed or angle, so a uniform scale
   rescales the length features exactly.) UNSCALED (raw pixels, what a user would get today) is reported
   alongside as a sensitivity.
 * Headline numbers are pooled over all frames of all recordings, because most recordings have little or
   no attack. Uncertainty = percentile bootstrap over RECORDINGS (the unit that can differ), not frames.
 * Time-shifted recordings: the archive moved the bouts of 25 recordings earlier, with offsets fitted per
   video to where the subject's nose reaches the target. That fit uses the same pose signal the classifier
   reads, so agreement on those recordings may be flattered. Shifted and unshifted recordings are therefore
   reported SEPARATELY, with equal prominence; the unshifted ones are the cleaner estimate.
 * Bout level: a human bout is detected if >= 1 predicted-attack frame falls inside it; a predicted-attack
   run is correct if it overlaps >= 1 human attack frame.
 * Reference = the same model's attack F1 on the held-out CalMS21 test set (ml/metrics.json).
"""
import json
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "ml"))

from group_metrics import GROUP_ORDER, merged_intervals  # noqa: E402
from jellyfish_loader import Video, load_videos, read_keypoints  # noqa: E402

SEED = 20261201
N_BOOT = 10_000
N_BOOT_AP = 500
HUMAN = ("mouse1", "mouse2", "attack")
ATTACK_CLASS = 0  # preprocess.BEHAVIOR_LABELS.index("attack")
NOSE, TAIL = 0, 6
CALMS21_TRAIN = ROOT / "data" / "processed" / "calms21_task1_train.npz"
METRICS_JSON = ROOT / "ml" / "metrics.json"
DEST = ROOT / "frontend" / "src" / "data" / "classifier_check.json"
VARIANTS = ("primary_scaled_all", "scaled_unshifted", "scaled_shifted", "unscaled_all")


# --------------------------------------------------------------- labels -----
def human_attack_mask(video: Video) -> np.ndarray:
    """bool (n_frames,): frames covered by the resident's attack bouts, window frame 0 = first tracked frame."""
    mask = np.zeros(video.n_frames, dtype=bool)
    spans = merged_intervals([b for b in video.bouts if (b.agent, b.target, b.action) == HUMAN])
    for a, b in spans:
        mask[a - video.window[0]:b - video.window[0]] = True
    return mask


def runs(mask: np.ndarray) -> List[Tuple[int, int]]:
    """[start, stop) of consecutive True runs."""
    if not mask.any():
        return []
    edges = np.flatnonzero(np.diff(np.concatenate([[0], mask.astype(int), [0]])))
    return [(int(s), int(e)) for s, e in zip(edges[::2], edges[1::2])]


# -------------------------------------------------------------- scoring -----
def counts(pred: np.ndarray, human: np.ndarray) -> Dict[str, int]:
    """Frame confusion counts plus bout-level counts for one recording."""
    hb, pb = runs(human), runs(pred)
    return {
        "tp": int((pred & human).sum()), "fp": int((pred & ~human).sum()),
        "fn": int((~pred & human).sum()), "tn": int((~pred & ~human).sum()),
        "human_bouts": len(hb), "human_bouts_detected": sum(bool(pred[a:b].any()) for a, b in hb),
        "pred_runs": len(pb), "pred_runs_correct": sum(bool(human[a:b].any()) for a, b in pb),
    }


def _ratio(num: float, den: float) -> float:
    return float(num / den) if den else float("nan")


def scores(c: Dict[str, int]) -> Dict[str, float]:
    """Pooled scores from summed counts. NaN where undefined (e.g. no human attack at all)."""
    precision = _ratio(c["tp"], c["tp"] + c["fp"])
    recall = _ratio(c["tp"], c["tp"] + c["fn"])
    f1 = _ratio(2 * c["tp"], 2 * c["tp"] + c["fp"] + c["fn"])
    return {"precision": precision, "recall": recall, "f1": f1,
            "human_frac": _ratio(c["tp"] + c["fn"], c["tp"] + c["fp"] + c["fn"] + c["tn"]),
            "pred_frac": _ratio(c["tp"] + c["fp"], c["tp"] + c["fp"] + c["fn"] + c["tn"]),
            "bout_recall": _ratio(c["human_bouts_detected"], c["human_bouts"]),
            "bout_precision": _ratio(c["pred_runs_correct"], c["pred_runs"])}


def pool(per_rec: Sequence[Dict[str, int]]) -> Dict[str, int]:
    return {k: int(sum(c[k] for c in per_rec)) for k in per_rec[0]}


def bootstrap_scores(per_rec: Sequence[Dict[str, int]], rng: np.random.Generator, n_boot: int = N_BOOT) -> Dict[str, List[float]]:
    """Percentile 95% CIs, resampling recordings with replacement."""
    arr = np.array([[c[k] for k in per_rec[0]] for c in per_rec], dtype=float)
    keys = list(per_rec[0])
    idx = rng.integers(0, len(per_rec), (n_boot, len(per_rec)))
    sums = arr[idx].sum(axis=1)
    out: Dict[str, List[float]] = {}
    draws = {name: [] for name in ("precision", "recall", "f1", "bout_recall", "bout_precision")}
    for row in sums:
        s = scores(dict(zip(keys, row)))
        for name in draws:
            draws[name].append(s[name])
    for name, v in draws.items():
        v = np.array(v)
        v = v[~np.isnan(v)]
        out[name] = [float(x) for x in np.percentile(v, [2.5, 97.5])] if len(v) else [float("nan")] * 2
    return out


def average_precision(prob: np.ndarray, human: np.ndarray) -> float:
    from sklearn.metrics import average_precision_score

    return float(average_precision_score(human, prob)) if human.any() else float("nan")


def bootstrap_ap(probs: Sequence[np.ndarray], humans: Sequence[np.ndarray], rng: np.random.Generator, n_boot: int = N_BOOT_AP) -> List[float]:
    draws = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(probs), len(probs))
        h = np.concatenate([humans[i] for i in idx])
        if h.any():
            draws.append(average_precision(np.concatenate([probs[i] for i in idx]), h))
    return [float(x) for x in np.percentile(draws, [2.5, 97.5])]


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    from scipy.stats import spearmanr  # noqa: F401  (scipy ships with scikit-learn)

    return float(spearmanr(x, y).statistic)


# ------------------------------------------------------------- the model ----
def reference_body_length() -> float:
    """Median resident nose-to-tail length (px) in the CalMS21 training pose. No labels used."""
    kp = np.load(CALMS21_TRAIN, allow_pickle=True)["keypoints"]
    return float(np.nanmedian(np.linalg.norm(kp[:, 0, NOSE] - kp[:, 0, TAIL], axis=-1)))


def body_length(kp: np.ndarray) -> float:
    return float(np.nanmedian(np.linalg.norm(kp[:, 0, NOSE] - kp[:, 0, TAIL], axis=-1)))


def predict_attack(kp: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """(is_attack bool (T,), P(attack) (T,)) from the unmodified CalMS21 model."""
    from inference import predict_frames

    labels, probs = predict_frames(kp)
    if len(labels) != len(kp):
        raise ValueError(f"model returned {len(labels)} frames for {len(kp)}")
    return labels == ATTACK_CLASS, probs[:, ATTACK_CLASS]


def calms21_reference() -> Dict:
    m = json.loads(METRICS_JSON.read_text())
    # seed 0 is the saved model this check runs, so every reference figure comes from that one run
    run = next(r for r in m["test"]["runs"] if r["seed"] == 0)
    cm = np.array(m["test_confusion_matrix_seed0"]["rows_true_cols_pred"], dtype=float)
    return {"attack_f1_seed0": float(run["per_class_f1"]["attack"]), "seed": 0,
            "attack_precision_seed0": float(cm[0, 0] / cm[:, 0].sum()), "attack_recall_seed0": float(cm[0, 0] / cm[0].sum()),
            "source": "ml/metrics.json, held-out CalMS21 Task 1 test set"}


# ------------------------------------------------------------------ build ---
def json_safe(x):
    """NaN (an undefined score) -> None so the file is valid JSON."""
    if isinstance(x, float) and x != x:
        return None
    if isinstance(x, dict):
        return {k: json_safe(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [json_safe(v) for v in x]
    return x


def evaluate(per_rec: Sequence[Dict[str, int]], probs, humans, rng) -> Dict:
    c = pool(per_rec)
    out = {"n_recordings": len(per_rec), "n_recordings_with_human_attack": int(sum(r["human_bouts"] > 0 for r in per_rec)),
           "counts": c, "scores": scores(c), "ci95": bootstrap_scores(per_rec, rng)}
    out["average_precision"] = average_precision(np.concatenate(probs), np.concatenate(humans))
    out["average_precision_ci95"] = bootstrap_ap(probs, humans, rng)
    out["prevalence"] = out["scores"]["human_frac"]  # average precision of a no-skill ranking
    return out


def build(data_dir: Path) -> Dict:
    videos = load_videos(data_dir)
    kps = {v.video_id: read_keypoints(data_dir / f"{v.video_id}.tracking.pkt", v.window) for v in videos}
    ref_len = reference_body_length()
    own_len = float(np.median([body_length(kp) for kp in kps.values()]))
    scale = ref_len / own_len
    runs_out: Dict[str, Dict] = {}
    for name, factor in (("scaled", scale), ("unscaled", 1.0)):
        runs_out[name] = {}
        for v in videos:
            pred, prob = predict_attack(kps[v.video_id] * np.float32(factor))
            human = human_attack_mask(v)
            runs_out[name][v.video_id] = (pred, prob, human, counts(pred, human))

    def subset(kind: str, keep) -> Dict:
        rng = np.random.default_rng(SEED)
        sel = [v for v in videos if keep(v)]
        r = runs_out[kind]
        return evaluate([r[v.video_id][3] for v in sel], [r[v.video_id][1] for v in sel], [r[v.video_id][2] for v in sel], rng)

    variants = {
        "primary_scaled_all": subset("scaled", lambda v: True),
        "scaled_unshifted": subset("scaled", lambda v: v.time_shift_frames is None),
        "scaled_shifted": subset("scaled", lambda v: v.time_shift_frames is not None),
        "unscaled_all": subset("unscaled", lambda v: True),
    }
    by_group = {}
    for g in GROUP_ORDER:
        sel = [v for v in videos if v.group == g]
        r = runs_out["scaled"]
        c = pool([r[v.video_id][3] for v in sel])
        by_group[g] = {"n_recordings": len(sel), "counts": c, "scores": scores(c)}
    # Does the classifier reproduce between-recording differences in attack time?
    r = runs_out["scaled"]
    human_frac = np.array([r[v.video_id][2].mean() for v in videos])
    pred_frac = np.array([r[v.video_id][0].mean() for v in videos])
    return {
        "_source": "behavior_groups/classifier_check.py; do not edit by hand",
        "dataset": {"lab": "InvincibleJellyfish", "dandiset": "000564", "version": "0.261015.2324"},
        "protocol": {"human_label": "mouse1,mouse2,attack", "prediction": "argmax of the CalMS21 model's smoothed probabilities == attack",
                     "headline": "primary_scaled_all, pooled over frames, bootstrap over recordings",
                     "scale_factor": scale, "reference_resident_body_length_px": ref_len, "jellyfish_resident_body_length_px": own_len,
                     "scale_rule": "one global factor = CalMS21 median resident nose-tail / this lab's, from pose only"},
        "calms21_reference": calms21_reference(),
        "variants": variants,
        "by_group_scaled": by_group,
        "recording_level": {"n": len(videos), "spearman_human_vs_predicted_attack_fraction": spearman(human_frac, pred_frac),
                            "human_attack_fraction_mean": float(human_frac.mean()), "predicted_attack_fraction_mean": float(pred_frac.mean())},
        "per_recording": [{"video_id": v.video_id, "group": v.group, "time_shifted": v.time_shift_frames is not None,
                           **runs_out["scaled"][v.video_id][3]} for v in videos],
    }


if __name__ == "__main__":
    data_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "data"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else DEST
    result = build(data_dir)
    out.write_text(json.dumps(json_safe(result), indent=1, allow_nan=False) + "\n")
    print(f"wrote {out}")
