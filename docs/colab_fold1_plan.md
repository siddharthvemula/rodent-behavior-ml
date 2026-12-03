# Colab plan: fold 1 of the tracker spike

Fold 1 holds out video **1575593225** (stress) and trains on 1624285452, 663682885 and 1622370886.
The rules are in `docs/tracking_spike_gates.md`; where this plan and that file differ, that file wins.

> **The training labels are MARS tracker output, not human ground truth.** "Keypoint error" below
> means disagreement with MARS, not error against the true body positions.

Status: the export script has been run. **None of the Colab code below has been run.** It follows
the SLEAP documentation listed at the end; points that the documentation did not settle are marked
**check**. Run those checks before training.

The runnable version of these steps is `notebooks/fold1_colab.ipynb`.

## Drive space

The four trimmed videos from `frontend/public/video-demo/`:

| File | Bytes |
|---|---|
| 1575593225.mp4 | 134,676,212 |
| 1622370886.mp4 | 123,431,547 |
| 1624285452.mp4 | 141,796,774 |
| 663682885.mp4 | 128,617,397 |
| **Total** | **528,521,930** (528.5 MB, 504.0 MiB) |

Upload these trimmed copies, not the originals: `frame_idx` matches them. The training package with
embedded frames and the model need more space. Its size has not been measured; keep about 2 GB free.

## Steps

### 1. Export labels (on the Mac, in the spike worktree)

    python scripts/export_fold1_labels.py <path to>/behavior_groups/data/version_b_test/mars.npz

### 2. Upload to Drive

Keep the folder private (the data is CC BY-NC-SA 4.0). Nothing here goes into the repository.

    MyDrive/rodent_spike/videos/   the four mp4 files above
    MyDrive/rodent_spike/labels/   everything named *.csv in spike_export/, and mars.npz

`mars.npz` also holds the human attack labels. No step in this plan reads them.

### 3. Start Colab, mount Drive, install

Runtime type: T4 GPU.

```python
from google.colab import drive
drive.mount('/content/drive')
!nvidia-smi
!pip install -qqq "sleap-nn[torch-cuda128]==0.3.5"
!sleap-nn --version
!mkdir -p /content/videos && cp /content/drive/MyDrive/rodent_spike/videos/*.mp4 /content/videos/
```

```python
import numpy as np, pandas as pd, sleap_io as sio
ROOT = '/content/drive/MyDrive/rodent_spike'
HELD_OUT = '1575593225'
TRAIN = ['1624285452', '663682885', '1622370886']
NODES = ['nose', 'ear_left', 'ear_right', 'neck', 'hip_left', 'hip_right', 'tail_base']
```

### 4. Extract only the sampled frames and convert the labels

The labels are built with `sio.Instance.from_numpy` rather than `sio.load_csv`: the CSV reader
orders nodes alphabetically when it infers them, and the documentation did not say whether it
creates user instances, which are the only ones training uses. Saving with `embed="user"` stores
only the labelled frames.

This bug was found and fixed on 2026-12-03 during the first run, before any training: `sio.Skeleton`
changed the `NODES` list in place. It is a code bug, not a model setting.

```python
NODES = ['nose', 'ear_left', 'ear_right', 'neck', 'hip_left', 'hip_right', 'tail_base']
skeleton = sio.Skeleton(nodes=list(NODES), edges=[('nose', 'neck'), ('ear_left', 'neck'),
    ('ear_right', 'neck'), ('neck', 'hip_left'), ('neck', 'hip_right'),
    ('hip_left', 'tail_base'), ('hip_right', 'tail_base')])
tracks = {n: sio.Track(name=n) for n in ['resident', 'intruder']}
picks = pd.read_csv(f'{ROOT}/labels/frames_to_label.csv', dtype={'video_id': str})
assert len(picks) == 1500 and set(picks.video_id) == set(TRAIN)

videos, frames = [], []
for vid in TRAIN:  # the held-out video is never opened here
    video = sio.load_video(f'/content/videos/{vid}.mp4')
    videos.append(video)
    table = pd.read_csv(f'{ROOT}/labels/labels_{vid}.csv').set_index(['frame_idx', 'track'])
    for i in picks.loc[picks.video_id == vid, 'frame_idx']:
        instances = []
        for name, track in tracks.items():
            row = table.loc[(i, name)]
            pts = np.array([[row[f'{n}.x'], row[f'{n}.y']] for n in NODES], dtype=float)
            instances.append(sio.Instance.from_numpy(pts, skeleton=skeleton, track=track))
        frames.append(sio.LabeledFrame(video=video, frame_idx=int(i), instances=instances))

labels = sio.Labels(videos=videos, skeletons=[skeleton], tracks=list(tracks.values()),
                    labeled_frames=frames)
print(len(labels), labels.n_user_instances)  # expect 1500 and 3000
assert labels.n_user_instances == 3000
labels.save(f'{ROOT}/fold1_train.pkg.slp', embed='user')
```

**Check before training:**

- Frame seeking is exact. For a few sampled indices, compare `video[i]` with the same frame decoded
  in order: `!ffmpeg -i VIDEO -vf "select=eq(n\,INDEX)" -frames:v 1 /content/check.png`.
- Plot points over 10 frames from each training video. The points must sit on the mice, and
  `resident` must be the black mouse.
- Reload the package and confirm it still has 1500 frames, 3000 user instances and opens its images
  without the mp4 files.

### 5. Train on the three training videos

One bottom-up model that predicts pose and identity together, from scratch (no pretrained weights).
Validation is a 10% split of the 1500 training frames. **check:** the split behavior with an empty
validation path was not documented; confirm in the training log that it made one.

```python
import yaml, urllib.request
url = ('https://raw.githubusercontent.com/talmolab/sleap-nn/v0.3.5/docs/sample_configs/'
       'config_multi_class_bottomup_unet.yaml')
cfg = yaml.safe_load(urllib.request.urlopen(url))
d, m, t = cfg['data_config'], cfg['model_config'], cfg['trainer_config']
d['train_labels_path'] = [f'{ROOT}/fold1_train.pkg.slp']
d['val_labels_path'] = None
d['preprocessing']['ensure_grayscale'] = True
d['preprocessing']['scale'] = 1.0   # see "Input scale" below
d['augmentation_config']['geometric']['rotation_min'] = -180.0
d['augmentation_config']['geometric']['rotation_max'] = 180.0
m['backbone_config']['unet']['max_stride'] = 32   # 16 only with the 0.5 fallback
m['head_configs']['multi_class_bottomup']['class_maps']['loss_weight'] = 0.001
t['ckpt_dir'] = f'{ROOT}/runs'
t['run_name'] = 'fold1'
assert m['pretrained_backbone_weights'] is None and m['pretrained_head_weights'] is None
yaml.safe_dump(cfg, open(f'{ROOT}/fold1_config.yaml', 'w'))
```

    !sleap-nn train --config /content/drive/MyDrive/rodent_spike/fold1_config.yaml

**Input scale and max stride (this pairing was fixed on 2026-12-03, before any run):** train at scale
1.0 (full resolution) with max stride 32, so the network sees the same part of the mouse as scale 0.5
with max stride 16. Use the fallback pair (scale 0.5, max stride 16) only if the T4 runs out of memory
at 1.0, and record that in the notebook before re-running. If fold 1 uses the fallback, folds 2 to 4
must use it too, because the gates require the same settings in all folds.

The changes to the sample config (grayscale, full rotation, identity loss
weight 0.001) are untested starting choices. The gates require the same settings in all four folds
and no changes after a held-out result. Debug using training and validation output only. Save the
config file with the results.

### 6. Run inference on ALL frames of 1575593225

    !sleap-nn predict -i /content/videos/1575593225.mp4 -m /content/drive/MyDrive/rodent_spike/runs/fold1 \
        -o /content/drive/MyDrive/rodent_spike/fold1_pred.slp --device cuda --batch_size 4

`--max_instances` is not passed: the CLI help at v0.3.5 says it is not available for identity models.
Peak threshold stays at the default. Do not add a separate tracking step: identity comes from the
model.

### 7. Compute the measures against mars.npz

**check:** `instance.numpy()`, `instance.track.name` and `skeleton.node_names` were not quoted in the
pages read. Inspect one predicted frame first.

```python
mars = np.load(f'{ROOT}/labels/mars.npz')[f'kp_{HELD_OUT}']   # (17127, 2, 7, 2), video px
pred = np.full_like(mars, np.nan)                              # [frame, resident/intruder, node, xy]
p = sio.load_slp(f'{ROOT}/fold1_pred.slp')
for lf in p:
    for inst in lf.instances:
        if inst.track is None:
            continue
        m_i = ['resident', 'intruder'].index(inst.track.name)
        assert np.isnan(pred[lf.frame_idx, m_i]).all(), 'two instances with one identity'
        order = [inst.skeleton.node_names.index(n) for n in NODES]
        pred[lf.frame_idx, m_i] = inst.numpy()[order]

def close(a, b):  # at least 5 of 7 predicted points within 21.8 px of the same-named point
    return (np.linalg.norm(a - b, axis=-1) <= 21.8).sum(-1) >= 5   # NaN compares False

found = ((close(pred[:, 0], mars[:, 0]) & close(pred[:, 1], mars[:, 1])) |
         (close(pred[:, 0], mars[:, 1]) & close(pred[:, 1], mars[:, 0])))
both = np.isfinite(pred).all(-1).any(-1).all(-1)               # both animals predicted
dist = np.linalg.norm(pred[both] - mars[both], axis=-1)        # identity is the model's own
errors = dist[np.isfinite(dist)]
print('frames', len(mars), 'both predicted', both.sum())
print('both found %.2f%%' % (100 * found.mean()))
print('median %.2f px, p90 %.2f px' % (np.median(errors), np.percentile(errors, 90)))
print('points not predicted %.2f%%' % (100 * (1 - np.isfinite(dist).mean())))
```

If the assertion fires, stop and decide how to handle duplicate identities before looking at any
number. If `errors` is empty, the fold fails.

### 8. Apply the early-stop rule

| Result on 1575593225 | Action |
|---|---|
| Both found under 80%, **or** median error above 10.9 px | **No-go now.** Do not run folds 2 to 4. |
| Otherwise | Continue to folds 2 to 4. |

Continuing is not passing. Each fold still needs both found at least 90%, median at most 5.4 px and
90th percentile at most 10.9 px. Record the numbers, the config and the package versions.

## Not covered here

Folds 2 to 4, attack F1 and the T4 speed measurement need their own steps before the go or no-go on
the evening of December 5.

## Sources (read 2026-12-03)

- https://io.sleap.ai/latest/formats/csv/
- https://io.sleap.ai/latest/examples/
- https://io.sleap.ai/latest/model/labels/
- https://nn.sleap.ai/latest/guides/supervised-id/
- https://nn.sleap.ai/latest/reference/cli/
- https://nn.sleap.ai/latest/changelog/
- https://docs.sleap.ai/latest/notebooks/Training_and_inference_on_an_example_dataset/
- https://github.com/talmolab/sleap-io/blob/main/sleap_io/io/csv.py
- https://github.com/talmolab/sleap-nn/blob/main/docs/sample_configs/config_multi_class_bottomup_unet.yaml
