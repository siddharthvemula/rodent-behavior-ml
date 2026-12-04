"""Score spike 6 once, exactly as docs/tracking_spike6_gates.md says, and write the results document.

    ~/rodent_c_venv/bin/python tools/spike6/score6.py
"""
import json
import sys
from pathlib import Path

import numpy as np

from common import ATTACK_IDS, TEST_IDS, WORK

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "method_c"))
import score  # noqa: E402  (Method C scoring: attack with the scale factor, f1, errors)

PER_HOUR = 108_000  # frames in an hour at 30 fps


def measure(ref, saved):
    """Everything one recording contributes: counts, so pooling is a sum."""
    kp, found = saved["kp"], saved["found"]
    both, human = found.all(1), ref["human"].astype(bool)
    pred, mars = score.attack(kp) & both, score.attack(ref["kp"])
    return {"error": score.md.errors(kp, ref["kp"], found).ravel(), "frames": len(both), "both": int(both.sum()),
            "attack_frames": int(human.sum()), "attack_both": int((both & human).sum()),
            "tp": int((pred & human).sum()), "pred": int(pred.sum()),
            "mars_tp": int((mars & human).sum()), "mars": int(mars.sum())}


def bars(m, has_attack):
    """{bar: (text, passed)} for one recording or a pooled set."""
    out = {}
    median, p90 = float(np.median(m["error"])), float(np.percentile(m["error"], 90))
    out[1] = (f"{median:.1f} / {p90:.1f} px", median <= 15 and p90 <= 40)
    if has_attack:
        f1 = 2 * m["tp"] / max(m["pred"] + m["attack_frames"], 1)
        mars = 2 * m["mars_tp"] / max(m["mars"] + m["attack_frames"], 1)
        out[2] = (f"{f1:.3f} (MARS {mars:.3f})", f1 >= 0.40)
        share = m["attack_both"] / m["attack_frames"]
        out[5] = (f"{share:.1%}", share >= 0.90)
    else:
        rate, mars = m["pred"] / m["frames"], m["mars"] / m["frames"]
        out[3] = (f"{rate * PER_HOUR:.0f}/h (MARS {mars * PER_HOUR:.0f}/h)", rate - mars <= 0.10)
    share = m["both"] / m["frames"]
    out[4] = (f"{share:.1%}", share >= 0.90)
    return out


def pool(items):
    return {k: (np.concatenate([m[k] for m in items]) if k == "error" else sum(m[k] for m in items))
            for k in items[0]}


def cell(result, n):
    return "n/a" if n not in result else f"{result[n][0]} {'pass' if result[n][1] else 'FAIL'}"


def report(measures, excluded, alignment):
    per = {v: bars(m, v in ATTACK_IDS) for v, m in measures.items()}
    groups = {1: list(measures), 2: [v for v in measures if v in ATTACK_IDS],
              3: [v for v in measures if v not in ATTACK_IDS], 4: list(measures),
              5: [v for v in measures if v in ATTACK_IDS]}
    names = {1: ("Keypoint error, median / p90", "<= 15 / <= 40 px"), 2: ("Attack F1", ">= 0.40"),
             3: ("False attack rate", "<= MARS + 10 points"), 4: ("Both mice present", ">= 90%"),
             5: ("Both present in attack frames", ">= 90%")}
    pooled, lines = {}, ["| bar | need | pooled result | pooled verdict | recordings passing |", "|---|---|---|---|---|"]
    for n, ids in groups.items():
        result = bars(pool([measures[v] for v in ids]), n in (2, 5))[n]
        pooled[n] = result
        lines.append(f"| {n} {names[n][0]} | {names[n][1]} | {result[0]} | {'PASS' if result[1] else 'FAIL'} | "
                     f"{sum(per[v][n][1] for v in ids)} of {len(ids)} |")
    overall = "PASS" if all(r[1] for r in pooled.values()) else "FAIL"
    table = ["| recording | attack frames | 1 error | 2 F1 | 3 false attack | 4 present | 5 attack present | tool would reject |",
             "|---|---|---|---|---|---|---|---|"]
    for v, m in measures.items():
        table.append(f"| {v} | {m['attack_frames']} | " + " | ".join(cell(per[v], n) for n in range(1, 6))
                     + f" | {'yes' if m['both'] / m['frames'] < 0.90 else 'no'} |")
    return "\n".join([
        "# Spike 6 results: broader test of Method C", "",
        "Rules: `docs/tracking_spike6_gates.md`. Scored once, after keypoints for every recording were saved.", "",
        f"## Overall: {overall}", "", "## Pooled", "", *lines, "", "## Per recording", "", *table, "",
        "In column 3, `/h` is false-attack frames per hour (recordings without human attack).", "",
        f"Excluded (could not be decoded): {', '.join(excluded) or 'none'}.", "",
        "## Alignment check (agreement by frame offset)", "", "```", alignment.rstrip(), "```", ""]), pooled


def main():
    result_file = WORK / "score_result.json"
    if result_file.exists():
        raise SystemExit("already scored")
    excluded = [v for v in TEST_IDS if (WORK / "kp" / f"{v}.excluded").exists()]
    ids = [v for v in TEST_IDS if v not in excluded]
    missing = [v for v in ids if not (WORK / "kp" / f"{v}.npz").exists()]
    if missing:
        raise SystemExit(f"keypoints not saved yet for {missing}: nothing is scored")
    measures = {v: measure(np.load(WORK / "ref" / f"{v}.npz"), np.load(WORK / "kp" / f"{v}.npz")) for v in ids}
    alignment = (WORK / "align" / "agreement.txt").read_text()
    text, pooled = report(measures, excluded, "\n".join(l for l in alignment.splitlines() if l.split()[0] in ids))
    result_file.write_text(json.dumps({"pooled": pooled, "per": {v: {k: x for k, x in m.items() if k != "error"}
                                                                 for v, m in measures.items()}}, default=bool))
    (HERE.parents[1] / "docs/tracking_spike6_results.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
