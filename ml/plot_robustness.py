"""Draw ml/robustness_noise.json as an SVG line chart.

    python ml/plot_robustness.py      # -> ml/figures/robustness_noise.svg
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLORS = {"attack": "#257de0", "investigation": "#f47230", "mount": "#00b894", "other": "#f2a600"}


def main():
    res = json.loads((HERE / "robustness_noise.json").read_text())
    levels = res["levels"]
    W, H, x0, x1, y0, y1 = 900, 600, 80, 730, 120, 470
    xs = [x0 + 20 + i * (x1 - x0 - 40) / (len(levels) - 1) for i in range(len(levels))]

    def ypos(v):
        return y1 - v * (y1 - y0)

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="#fcfcfb"/>']

    def text(x, y, t, size=15, fill="#0b0b0b", anchor="middle", weight="normal"):
        s.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{t}</text>')

    def line(a, b, c, d, stroke="#e4e3df"):
        s.append(f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{d:.1f}" stroke="{stroke}"/>')

    text(30, 42, "F1 by behavior as keypoint noise increases", 24, anchor="start", weight="bold")
    text(30, 68, f"Deployed model, CalMS21 Task 1 test set ({res['n_test_recordings']} recordings). "
                 f"Synthetic Gaussian noise, mean of {len(res['seeds'])} draws.", 14, "#52514e", "start")
    text(30, 100, "F1", 14, "#52514e", "start")
    requested = [i for i, v in enumerate(levels) if v["requested"]]
    a, b = xs[requested[0]] - 25, xs[requested[-1]] + 25
    s.append(f'<rect x="{a:.1f}" y="{y0}" width="{b - a:.1f}" height="{y1 - y0}" fill="#f0efeb"/>')
    text((a + b) / 2, y0 - 8, "requested levels", 12, "#52514e")
    for k in range(6):
        v = k / 5
        line(x0, ypos(v), x1, ypos(v))
        text(x0 - 10, ypos(v) + 5, f"{v:.1f}", 13, "#52514e", "end")
    for x, v in zip(xs, levels):
        text(x, y1 + 22, f"{v['level']:.0%}", 13)
        text(x, y1 + 40, f"{v['sigma_px']:.2g} px", 12, "#52514e")
    text((x0 + x1) / 2, y1 + 66, f"Noise SD, as % of median per-frame keypoint movement "
                                 f"({res['typical_movement_px']['median']:.1f} px). Steps are not to scale.", 13, "#52514e")

    ends = []
    for name, color in COLORS.items():
        vals = [v["mean"]["per_class_f1"][name] for v in levels]
        pts = " ".join(f"{x:.1f},{ypos(v):.1f}" for x, v in zip(xs, vals))
        s.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/>')
        for x, v in zip(xs, vals):
            s.append(f'<circle cx="{x:.1f}" cy="{ypos(v):.1f}" r="4" fill="{color}" stroke="#fcfcfb" stroke-width="2">'
                     f'<title>{name}: {v:.3f}</title></circle>')
        ends.append((ypos(vals[-1]), name, color, vals[-1]))
    # direct labels at the right edge, pushed apart so they never overlap
    last = y0 - 20
    for y, name, color, v in sorted(ends):
        ly = max(y, last + 20)
        last = ly
        line(xs[-1] + 6, y, x1 + 14, ly, color)
        s.append(f'<circle cx="{x1 + 20}" cy="{ly:.1f}" r="5" fill="{color}"/>')
        text(x1 + 30, ly + 5, f"{name} {v:.2f}", 13, anchor="start")
    text(30, H - 20, "Noise is independent per frame and point. Real pose errors (drift, identity swaps, "
                     "lost points) are not simulated.", 13, "#52514e", "start")
    s.append("</svg>")
    out = HERE / "figures" / "robustness_noise.svg"
    out.write_text("\n".join(s) + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
