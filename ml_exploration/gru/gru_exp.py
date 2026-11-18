"""
SANDBOX: BiGRU vs the HistGradientBoosting baseline on CalMS21 Task 1.
Reads ml/features.py and ml/preprocess.py (read-only imports); writes only
under ml_exploration/gru/. Nothing here is wired into ml/ or backend/.

Protocol mirrors ml/train.py: grouped 5-fold CV over TRAIN recordings (same
GroupKFold on recording index) -> fixed epoch count chosen from CV only ->
fit on all train with 3 seeds -> official TEST once per seed -> controls.
No early stopping / model selection on test.

Input features: the 30 per-frame BASE geometric features (no rolling windows;
the recurrent net is supposed to learn temporal context itself), z-scored with
train statistics. --full uses all 210 baseline features instead.
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np, torch, torch.nn as nn
from sklearn.metrics import f1_score
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ml"))
import features as F, preprocess as P  # noqa: E402

LABELS = P.BEHAVIOR_LABELS
DEV = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
OUT = Path(__file__).resolve().parent


def feats(recs, full):
    if full:
        return [F.compute_features(r.keypoints) for r in recs]
    return [F.base_features(r.keypoints)[0].astype(np.float32) for r in recs]


class Net(nn.Module):
    def __init__(self, d_in, hidden=96, layers=2, dropout=0.3):
        super().__init__()
        self.proj = nn.Sequential(nn.Linear(d_in, hidden), nn.ReLU(), nn.Dropout(dropout))
        self.gru = nn.GRU(hidden, hidden, layers, batch_first=True, bidirectional=True, dropout=dropout)
        self.head = nn.Sequential(nn.Dropout(dropout), nn.Linear(2 * hidden, len(LABELS)))

    def forward(self, x):
        return self.head(self.gru(self.proj(x))[0])


def class_weights(ys):
    c = np.bincount(np.concatenate(ys), minlength=4).astype(float)
    w = c.sum() / (4 * c)  # "balanced", as in the baseline
    return torch.tensor(w, dtype=torch.float32, device=DEV)


def train(X, Y, epochs, seed, crop=256, batch=64, steps=60, lr=2e-3, noise=0.05):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    net = Net(X[0].shape[1]).to(DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-2)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=epochs * steps)
    lossf = nn.CrossEntropyLoss(weight=class_weights(Y))
    lens = np.array([len(x) for x in X]); p = lens / lens.sum()  # sample recordings ~ length
    for ep in range(epochs):
        net.train()
        for _ in range(steps):
            idx = rng.choice(len(X), batch, p=p)
            xb, yb = [], []
            for i in idx:
                s = rng.integers(0, max(1, len(X[i]) - crop + 1))
                xs, ys = X[i][s:s + crop], Y[i][s:s + crop]
                if len(xs) < crop:  # pad short recording (96 frames min) by edge repeat
                    k = crop - len(xs)
                    xs = np.pad(xs, ((0, k), (0, 0)), mode="edge"); ys = np.pad(ys, (0, k), mode="edge")
                xb.append(xs); yb.append(ys)
            xb = torch.tensor(np.stack(xb), device=DEV); yb = torch.tensor(np.stack(yb), device=DEV)
            xb = xb + noise * torch.randn_like(xb)
            loss = lossf(net(xb).reshape(-1, 4), yb.reshape(-1))
            opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sched.step()
    return net


@torch.no_grad()
def predict(net, X, chunk=2048, ctx=128):
    """Per-recording class predictions; long recordings are run in overlapping chunks."""
    net.eval(); out = []
    for x in X:
        probs = np.zeros((len(x), 4), np.float32)
        for s in range(0, len(x), chunk):
            a, b = max(0, s - ctx), min(len(x), s + chunk + ctx)
            p = torch.softmax(net(torch.tensor(x[a:b][None], device=DEV))[0], -1).cpu().numpy()
            probs[s:s + chunk] = p[s - a:s - a + min(chunk, len(x) - s)]
        out.append(probs)
    return out


def score(yt, yp):
    per = f1_score(yt, yp, labels=range(4), average=None, zero_division=0)
    return {"macro_f1": float(per.mean()), "per_class_f1": dict(zip(LABELS, map(float, per)))}


def zfit(X):
    c = np.concatenate(X); return c.mean(0), c.std(0) + 1e-6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--skip-cv", action="store_true")
    ap.add_argument("--tag", default="base")
    a = ap.parse_args(); t0 = time.time()
    train_r = P.load_recordings(ROOT / "data/processed/calms21_task1_train.npz")
    test_r = P.load_recordings(ROOT / "data/processed/calms21_task1_test.npz")
    Xtr, Xte = feats(train_r, a.full), feats(test_r, a.full)
    Ytr, Yte = [r.labels.astype(np.int64) for r in train_r], [r.labels.astype(np.int64) for r in test_r]
    res = {"model": "BiGRU", "epochs": a.epochs, "full_features": a.full, "device": str(DEV), "n_inputs": Xtr[0].shape[1]}

    if not a.skip_cv:
        g = np.arange(len(Xtr)); folds, pt, pp = [], [], []
        for k, (tr, va) in enumerate(GroupKFold(a.folds).split(g, groups=g)):
            mu, sd = zfit([Xtr[i] for i in tr])
            n = lambda L: [((x - mu) / sd).astype(np.float32) for x in L]
            net = train(n([Xtr[i] for i in tr]), [Ytr[i] for i in tr], a.epochs, 0)
            yp = np.concatenate([p.argmax(1) for p in predict(net, n([Xtr[i] for i in va]))])
            yt = np.concatenate([Ytr[i] for i in va]); folds.append(score(yt, yp)["macro_f1"]); pt.append(yt); pp.append(yp)
            print(f"  cv fold {k+1}: {folds[-1]:.3f}  ({time.time()-t0:.0f}s)", flush=True)
        res["cv_train"] = {**score(np.concatenate(pt), np.concatenate(pp)), "fold_macro_f1": folds,
                           "fold_mean": float(np.mean(folds)), "fold_std": float(np.std(folds))}
        print("CV fold mean", res["cv_train"]["fold_mean"], "+-", res["cv_train"]["fold_std"])

    mu, sd = zfit(Xtr); n = lambda L: [((x - mu) / sd).astype(np.float32) for x in L]
    Xtr_n, Xte_n = n(Xtr), n(Xte); yte = np.concatenate(Yte); runs = []
    for seed in range(a.seeds):
        net = train(Xtr_n, Ytr, a.epochs, seed)
        r = score(yte, np.concatenate([p.argmax(1) for p in predict(net, Xte_n)])); r["seed"] = seed; runs.append(r)
        print(f"  test seed {seed}: {r['macro_f1']:.3f} ", {k: round(v, 3) for k, v in r["per_class_f1"].items()}, flush=True)
    m = np.array([r["macro_f1"] for r in runs])
    res["test"] = {"runs": runs, "macro_f1_mean": float(m.mean()), "macro_f1_std": float(m.std()),
                   "per_class_f1_mean": {k: float(np.mean([r["per_class_f1"][k] for r in runs])) for k in LABELS}}

    # controls: (1) frame-permuted labels (same as baseline control); (2) labels swapped between recordings
    rng = np.random.default_rng(0)
    perm = np.concatenate(Ytr); rng.shuffle(perm); cuts = np.cumsum([len(y) for y in Ytr])[:-1]
    ctrl = {}
    for name, Ys in {"frame_permuted": np.split(perm, cuts),
                     "recording_swapped": [np.resize(Ytr[j], len(Ytr[i])) for i, j in enumerate(rng.permutation(len(Ytr)))]}.items():
        net = train(Xtr_n, [y.astype(np.int64) for y in Ys], a.epochs, 0)
        ctrl[name] = score(yte, np.concatenate([p.argmax(1) for p in predict(net, Xte_n)]))
        print(f"  control {name}: macro-F1 {ctrl[name]['macro_f1']:.3f}", flush=True)
    res["controls_shuffled_labels"] = ctrl
    res["seconds"] = round(time.time() - t0)
    (OUT / f"results_{a.tag}.json").write_text(json.dumps(res, indent=2))
    print("TEST macro-F1", round(res["test"]["macro_f1_mean"], 3), "+-", round(res["test"]["macro_f1_std"], 3))


if __name__ == "__main__":
    main()
