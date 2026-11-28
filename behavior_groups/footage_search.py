"""Is any CalMS21 Task 1 footage also in InvincibleJellyfish? (a check on the classifier_check.py result)

    python behavior_groups/footage_search.py [data_dir]
    prints the result; writes nothing. Takes a few minutes.

Inputs (neither is committed), from the repo root:
    python ml/download_data.py && python ml/preprocess.py     -> data/processed/calms21_task1_{train,test}.npz
    python behavior_groups/download_data.py                   -> behavior_groups/data/

CalMS21 Task 1 is what the shipped model was trained (train) and tested (test) on. The two datasets share no recording
or animal IDs that could be matched, so this compares the tracked poses. For each 30 s CalMS21 window (half
overlapping):
 1. Candidate: the InvincibleJellyfish window whose distance between the two mice, in body lengths, correlates best.
    That signal does not change under a crop (shift), rotation or uniform rescaling.
 2. Check: overlay every keypoint of both mice with ONE shift, scale and rotation for the whole window, and report the
    RMS mismatch in resident body lengths. Correlation alone is high by chance for some unrelated windows; this is not.
Positive controls plant real InvincibleJellyfish clips (rescaled, shifted, with added noise) and search for them.

What a "nothing found" result does NOT rule out:
 * overlaps shorter than about 30 s (CalMS21 sequences shorter than one window are skipped);
 * mirrored or re-timed (resampled) video, or a tracker run differing far more than the added noise;
 * a true match that was not the best correlation candidate: only that candidate is overlaid;
 * footage in other parts of CalMS21 (Tasks 2 and 3, unlabeled), which did not train this model;
 * shared ANIMALS. This looks for shared footage only.
"""
import sys
from pathlib import Path
from typing import Dict, Iterator, Optional, Sequence, Tuple

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from jellyfish_loader import load_videos, read_keypoints  # noqa: E402

PROCESSED = ROOT / "data" / "processed"
SEED = 0
WIN, STEP, SMOOTH = 900, 450, 5   # frames at 30 Hz: 30 s windows, half overlapping
NOSE, TAIL = 0, 6
CONTROL_EVERY = 5                 # plant a clip from every 5th recording
CONTROL_SCALE = 0.774
CONTROL_SHIFT = (37.0, -91.0)
NOISE_PX, HEAVY_NOISE_PX = 3, 10  # the heavy one stands in for a different tracker run
MATCH_BELOW = 0.25                # mismatch (body lengths) under which a window is reported as a possible match


def signal(kp: np.ndarray) -> np.ndarray:
    """(T,) distance between the two mice's centers / the resident's median nose-to-tail length, lightly smoothed."""
    d = np.linalg.norm(kp[:, 0].mean(1) - kp[:, 1].mean(1), axis=-1)
    d = d / np.median(np.linalg.norm(kp[:, 0, NOSE] - kp[:, 0, TAIL], axis=-1))
    return np.convolve(d, np.ones(SMOOTH) / SMOOTH, "same")


class Index:
    """Stage 1: normalized sliding correlation of a window against every recording's signal."""

    def __init__(self, signals: Dict[str, np.ndarray]):
        self.n_fft = 1 << int(np.ceil(np.log2(max(map(len, signals.values())) + WIN)))
        self.prep = {}
        for key, s in signals.items():
            c = np.concatenate([[0], np.cumsum(s)])
            c2 = np.concatenate([[0], np.cumsum(s * s)])
            mean = (c[WIN:] - c[:-WIN]) / WIN
            sd = np.sqrt(np.maximum((c2[WIN:] - c2[:-WIN]) / WIN - mean * mean, 1e-12))
            self.prep[key] = (np.fft.rfft(s, self.n_fft), sd, len(s))

    def best(self, window: np.ndarray) -> Tuple[float, Optional[str], Optional[int]]:
        """(r, recording id, start frame) of the best-correlated stretch anywhere."""
        z = (window - window.mean()) / window.std()
        conj = np.conj(np.fft.rfft(z, self.n_fft))
        out: Tuple[float, Optional[str], Optional[int]] = (-1.0, None, None)
        for key, (spectrum, sd, n) in self.prep.items():
            r = np.fft.irfft(spectrum * conj, self.n_fft)[:n - WIN + 1] / (WIN * sd)
            i = int(r.argmax())
            if r[i] > out[0]:
                out = (float(r[i]), key, i)
        return out


def mismatch(a: np.ndarray, b: np.ndarray) -> float:
    """Stage 2: RMS keypoint distance after the best single similarity transform of a onto b, in b's body lengths."""
    z = (a[..., 0] + 1j * a[..., 1]).ravel()
    w = (b[..., 0] + 1j * b[..., 1]).ravel()
    zc, wc = z - z.mean(), w - w.mean()
    transform = np.vdot(zc, wc) / np.vdot(zc, zc)
    body = np.median(np.linalg.norm(b[:, 0, NOSE] - b[:, 0, TAIL], axis=-1))
    return float(np.sqrt(np.mean(np.abs(wc - transform * zc) ** 2)) / body)


def best_mismatch(query: np.ndarray, recording: np.ndarray, start: int) -> float:
    """The smallest mismatch within 3 frames of the candidate start."""
    return min(mismatch(query, recording[j:j + WIN])
               for j in range(max(0, start - 3), min(len(recording) - WIN, start + 3) + 1))


def window_starts(n: int) -> Sequence[int]:
    """Half-overlapping window starts covering a sequence to its last frame; none if it is shorter than a window."""
    return sorted(set(range(0, n - WIN + 1, STEP)) | {n - WIN}) if n >= WIN else []


def planted_clips(raw: Dict[str, np.ndarray], noise_px: float, rng: np.random.Generator) -> Iterator[Tuple[str, int, np.ndarray]]:
    for key in list(raw)[::CONTROL_EVERY]:
        kp = raw[key]
        a = int(rng.integers(0, len(kp) - WIN))
        clip = (kp[a:a + WIN] * CONTROL_SCALE + np.array(CONTROL_SHIFT, np.float32)
                + rng.normal(0, noise_px, kp[a:a + WIN].shape))
        yield key, a, clip


def calms21_sequences(split: str) -> Tuple[Sequence[str], list]:
    path = PROCESSED / f"calms21_task1_{split}.npz"
    if not path.exists():
        raise SystemExit(f"{path} not found; run: python ml/download_data.py && python ml/preprocess.py")
    z = np.load(path, allow_pickle=True)
    kp, off, ids = z["keypoints"], z["offsets"], z["ids"]
    bounds = list(off) + ([len(kp)] if off[-1] != len(kp) else [])
    return [str(i) for i in ids], [kp[bounds[q]:bounds[q + 1]] for q in range(len(ids))]


def main(data_dir: Path) -> None:
    videos = load_videos(data_dir)
    raw = {v.video_id: read_keypoints(data_dir / f"{v.video_id}.tracking.pkt", v.window) for v in videos}
    index = Index({key: signal(kp) for key, kp in raw.items()})
    rng = np.random.default_rng(SEED)

    hits, scores = 0, []
    for key, a, clip in planted_clips(raw, NOISE_PX, rng):
        r, found, i = index.best(signal(clip))
        scores.append(r)
        hits += (found == key and abs(i - a) <= 2)
    print(f"positive control: {hits}/{len(scores)} planted clips found at the right recording and frame; "
          f"lowest r = {min(scores):.4f}")

    candidates = {}
    for split in ("train", "test"):
        ids, sequences = calms21_sequences(split)
        res, skipped = [], 0
        for name, seq in zip(ids, sequences):
            starts = window_starts(len(seq))
            skipped += not starts
            s = signal(seq) if starts else None
            for a in starts:
                r, found, i = index.best(s[a:a + WIN])
                res.append((r, found, i, name, a, seq[a:a + WIN]))
        candidates[split] = res
        r = np.array([x[0] for x in res])
        print(f"CalMS21 {split}: {len(ids)} sequences ({skipped} shorter than 30 s), {len(r)} windows. best-match r: "
              f"median {np.median(r):.3f}, 99th pct {np.percentile(r, 99):.3f}, max {r.max():.4f}; "
              f"windows above 0.95: {(r > .95).sum()}")
        for x in sorted(res, key=lambda row: row[:5], reverse=True)[:3]:
            print("    r=%.4f jellyfish %s @%d  <- %s @%d" % x[:5])

    print("\nSTAGE 2: RMS keypoint mismatch after best alignment, in resident body lengths")
    control = []
    for _, _, clip in planted_clips(raw, HEAVY_NOISE_PX, rng):
        _, found, i = index.best(signal(clip))
        control.append(best_mismatch(clip, raw[found], i))
    print(f"positive control ({HEAVY_NOISE_PX} px noise, like a different tracker run): "
          f"mismatch {min(control):.3f} to {max(control):.3f}")
    for split, res in candidates.items():
        out = np.array([best_mismatch(window, raw[found], i) for _, found, i, _, _, window in res])
        print(f"CalMS21 {split}: smallest mismatch over {len(out)} windows = {out.min():.3f} "
              f"(median {np.median(out):.3f}); windows below {MATCH_BELOW}: {(out < MATCH_BELOW).sum()}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "data")
