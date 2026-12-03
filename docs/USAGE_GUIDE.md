# Usage guide for researchers

This guide explains what the tool does, how to use it, and how far to trust it. The site is at https://rodent-behavior-ml.vercel.app.

## 1. What it is

The tool labels the social behavior of two interacting mice, frame by frame, as **attack**, **investigation**, **mount** (shown as "Mounting" in places) or **other**. It does not read raw video. It reads pose keypoints (the tracked positions of body parts) that you have already extracted. The classifier is a gradient boosting model that works on 391 measurements engineered from those keypoints, such as speed, body shape, and the distance and facing direction between the mice. It was trained on the CalMS21 dataset and compared with a simpler logistic regression baseline on CalMS21's test recordings.

It does not diagnose anything, and it cannot show that a drug or treatment worked.

### Accuracy on CalMS21 test recordings

F1 is a score from 0 to 1 that combines how many true frames the model found with how many of its calls were right. These are frame-level scores on 19 recordings that were not used to fit the model. The logistic regression's chosen settings sit at the edge of the range searched, so a wider search could narrow the gap.

| Score | This model | Logistic regression baseline |
| --- | --- | --- |
| Average F1 over all four labels | 0.887 | 0.853 |
| Average F1 over attack, investigation and mount | 0.866 | 0.826 |
| Attack | 0.82 | 0.78 |
| Investigation | 0.85 | 0.81 |
| Mount | 0.92 | 0.89 |
| Other | 0.95 | 0.93 |

Use the second row if you compare with CalMS21's published scores. This project has not run a head-to-head benchmark against other published tools, including MARS. MARS appears here as the tracking system that produced keypoints.

## 2. Using the site

The tabs are **Timeline**, **Compare recordings**, **Pharmacology demo**, **Behavior groups** and **Video demo**. Only Timeline and Compare recordings accept your files.

Above the results there is a **Summary / Detail** switch (not on the Video demo). Summary gives the main finding in plain words. Detail gives the full numbers and caveats.

If a banner says **Demo mode**, the results are canned sample data and your files are ignored.

### Timeline: label one recording

1. Open the **Timeline** tab.
2. Under **Keypoints file (JSON)**, choose your file (see section 3).
3. Press **Predict behaviors**.
4. Read any **Heads up** notes. They report repairs or suspicious values in your file.
5. In **Summary**, see the most common behavior, recording length, number of segments, average confidence, longest stretch, and behavior over time.
6. In **Detail**, see the share of time per behavior, a timeline with confidence underneath, bout counts and lengths, a table of every segment, and a **How much to trust this** panel. Segments below 60% confidence are hatched. The 60% line is a display aid, not a validated cutoff.
7. To save the results, press **Export CSV**. You get one row per frame at 30 frames per second with these columns: `frame`, `time_seconds`, `predicted_behavior`, `confidence`, and one `prob_` column per behavior.

### Compare recordings: two recordings side by side

1. Open the **Compare recordings** tab.
2. Choose a file for **Recording A** and one for **Recording B**.
3. Press **Compare behaviors**.
4. Read the share of time spent on each behavior in A and B. The difference is B minus A, in **Detail** shown on a 0 to 1 scale and in **Summary** as percentage points.
5. In **Detail**, check the **95% range of difference**. It describes how stable the numbers are across stretches of these two recordings. It is **not** a statistical test of whether two animals or groups differ.

A comparison of two recordings says nothing about a treatment effect. There is no way to compare groups of your own recordings in the site.

### Pharmacology demo: a fixed example, no classifier

This tab shows open-field measurements (such as distance traveled, time in center and immobility) for 32 mice given saline or 1, 3 or 6 mg/kg yohimbine, 8 per group. The data is from von Ziegler and colleagues (Zenodo, https://doi.org/10.5281/zenodo.8188683, CC BY 4.0). The behavior classifier is not used.

1. Read the key finding.
2. Switch to **Detail** for all charts and tables, and open **Methodology and caveats**.

Results apply to these 32 mice only. You cannot upload data here.

### Behavior groups: a fixed example, mostly human scoring

This tab compares naive, stress (foot shock), social isolation and mated resident mice from one lab (DANDI 000564), using that lab's **human** annotations. None of the 36 planned comparisons with naive mice was significant after correction. That does not show the groups are the same; the groups are small.

At the end of the **Detail** view, a separate section checks this project's classifier against that lab's human **attack** labels. You cannot upload data here.

### Video demo: predictions drawn over video

This shows four recordings from the same lab, one each of naive, stress, social isolation and mated. The predictions were computed in advance. Nothing is analyzed while the video plays.

1. Open the **Video demo** tab.
2. Choose **Single** or **Side by side**.
3. Pick a recording from the drop-down list, then use the video controls.
4. Above the video, read **Model predicts** and **model score**, shown as a percentage, for the current frame.
5. Dots on the video are tracked keypoints, with one color for the **resident** and one for the **intruder** (see the legend under the video). They are shown as the tracker produced them, including mistakes.
6. In **Single** layout, two jump buttons switch to the stress recording and pause at a chosen moment:
   - **Correct attack (Stress 7:57)**
   - **Model mistake (Stress 8:26)**: the human label here is sniffing. At 8:26.0 the model agrees, saying investigation. About 0.9 seconds later it flips to attack and stays there for about 3.4 seconds. Its model score starts near 50%, peaks at 99% and averages about 85%.

These two moments were hand-picked as examples and do not show how often the model is right.

The 8:26 mistake is one example of a disagreement. Only attack labels have been compared at this lab, so we cannot say how the model does on the other behaviors. In a feature-replacement check on this window, run during development, replacing three movement measurements with values typical of sniffing dropped the attack score from about 85% to about 25%, and to about 9% when a distance measurement was also replaced. This is strong evidence that motion measurements drive the call, but not proof. The script for this check is not included in this repository, so the 25% and 9% figures cannot be reproduced from the repository yet.

In **Side by side**, the two videos are not synchronized. One recording per condition cannot show a difference between conditions.

The tab appears only where the video files have been set up. It may be missing in a local copy or another deployment.

### Guided demo

The **Guided demo** button at the top walks through nine steps using stored model output on two CalMS21 test clips and the example datasets. It needs no upload. Use the **Next** and **Back** buttons or the arrow keys, and press **Esc** to leave.

## 3. Your own data

You can run your own recordings if you already have pose tracking for two mice with the seven body points below. The site cannot track mice from video, and it does not accept video or CSV files.

### What the file must contain

| Item | Requirement |
| --- | --- |
| Format | JSON (a structured text file) |
| Animals | Exactly two, **resident first, intruder second** |
| Keypoints per mouse | 7: `nose`, `ear_left`, `ear_right`, `neck`, `hip_left`, `hip_right`, `tail_base` |
| Coordinates | x, y in pixels. The model expects CalMS21's top view, 1024 x 570 pixels |
| Frame rate | 10 to 500 frames per second. Other than 30, it is converted to 30. If missing, 30 is assumed |
| Length | At least 3 seconds, at most 20,000 frames. A warning appears under 10 seconds |
| File size | 4 MB per file, roughly 3.5 minutes at 30 frames per second. In Compare, both files together must be about 4.3 MB or less |
| Missing points | Write as `null`. Gaps of up to 5 frames are filled in. Longer gaps cause rejection |

The training mice were about 180 pixels from nose to tail base. **The site does not rescale your coordinates.** It warns if the median length is outside 90 to 300 pixels and rejects it outside 20 to 800. A smaller mismatch may produce no warning and still affect results.

The site cannot tell if resident and intruder are swapped. Check this yourself.

The file looks like this (one frame shown):

```json
{
  "frame_rate": 30,
  "frames": [
    {"mice": [
      {"nose": [412, 300], "ear_left": [400, 290], "ear_right": [401, 312], "neck": [390, 301],
       "hip_left": [340, 285], "hip_right": [341, 318], "tail_base": [235, 302]},
      {"nose": [600, 250], "ear_left": [612, 242], "ear_right": [611, 262], "neck": [622, 252],
       "hip_left": [668, 240], "hip_right": [667, 270], "tail_base": [775, 255]}
    ]}
  ]
}
```

### Converting DeepLabCut output

The project includes a converter for **multi-animal DeepLabCut CSV** files. It is run by typing commands, so you may want help from someone who uses Python. No converter is included for other trackers.

1. Get a copy of the project and a Python setup with its requirements installed (`ml/requirements.txt`).
2. List the animals and body part names in your file: `python tools/dlc_to_keypoints.py tracking.csv --list`
3. Convert, giving your video's frame rate: `python tools/dlc_to_keypoints.py tracking.csv --fps 30 -o clip.json`
4. If your body part names differ, add for example `--map nose=snout,tail_base=tailbase`
5. If the first animal in the file is not the resident, add `--resident NAME --intruder NAME`
6. For long recordings, keep a section with `--start` and `--seconds`
7. Read the warnings it prints, then upload the JSON file on the site.

By default, points with a DeepLabCut likelihood below 0.6 are treated as missing.

Your file is sent to the project's hosted server to be analyzed. Check that your data sharing rules allow this.

## 4. Reading the output

Each frame gets the label with the highest score, after scores are smoothed over about one second.

The **model score** (called **confidence** on the Timeline tab and in the CSV, with per-behavior `prob_` columns) is the model's internal score. It is **not a calibrated probability** and **not a guarantee of accuracy**. A score of 90% does not mean the label is right 90% of the time. A segment's confidence is the average score of its label across that segment.

Before relying on results from your lab, score a sample of your own recordings by hand and compare.

## 5. Known limitations

**Different labs.** The model was trained on CalMS21, recorded in one lab's setup. Performance with other cameras, arenas, strains or trackers may be worse.

**Only attack has been checked at another lab.** On this other lab's recordings, including the stress, naive, social isolation and mated demo recordings, only "attack" has been compared with human labels. Investigation, mount and other are unchecked there.

**How attack did at that lab.** Across 50 recordings, with coordinates rescaled to match CalMS21's mouse size, attack F1 was 0.78. Without rescaling, which is how your uploads are treated, it was 0.75 (scored offline, not through the site). The two labs are connected, so this is not a fully independent test.

**Attack can be heavily over-called on some recordings.** On the stress demo recording, about 15% of the frames that the human did not label as attack were called attack by the model, with no added noise. Fewer than half of its attack frames on that recording (1,944 of 4,229) matched the human label. This is one recording. Over all 50 recordings the same false attack rate was about 1%. A low overall rate does not protect any single recording.

**Attack and investigation get confused** on CalMS21 too.

**Feature ablation.** The model was retrained without each of the 10 most important individual features, and without each of the 5 most important measurements. Removing one feature or measurement at a time changed scores little (attack F1 fell by less than 0.005). Overlapping information is a likely explanation, not a proven one. It does not mean that groups of them could be removed safely.

**Noise tests are narrow.** They added simulated random jitter to every keypoint. On CalMS21's test set, scores changed little up to jitter the size of the typical frame-to-frame movement, and fell at larger sizes (attack F1 0.72 at twice that size, 0.24 at five times). They did **not** test tracking drift, identity swaps or lost points, which are common real tracking errors.

**Only four labels.** Behaviors such as grooming or digging are not separate labels. The model has to choose one of its four.

## 6. Data licenses

The demo video footage and its pose data come from the InvincibleJellyfish lab (Moriel Zelikowsky, Michael Conoscenti), in **DANDI 000564** on the EMBER-DANDI archive, licensed **[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)**.

If you reuse the footage, pose data or clips made from them:

- **Attribute** the source and say what you changed (here, videos were trimmed and re-encoded, and predictions added).
- Use them for **non-commercial** purposes only.
- **Share adaptations under the same license.**

Citation: Marks, M., Yang, R., Liu, Z., et al. (2026). Days of our Mice (DooM): a cross-laboratory dataset of mouse social behavior (Version 0.261015.2324) [Data set]. DANDI Archive (EMBER). https://doi.org/10.60533/ember-dandi.000564/0.261015.2324

Other sources: CalMS21 (Sun et al., 2021) is listed as CC BY 4.0, and the pharmacology data is CC BY 4.0. Both require attribution. The MIT license on this project's code does not cover any of the datasets.

## Citing and credit

- **This tool:** cite the project repository, siddharthvemula/rodent-behavior-ml (https://github.com/siddharthvemula/rodent-behavior-ml). The repository has no citation file. Its `LICENSE` file (MIT) covers the code.
- **Demo footage:** credit DANDI 000564 (CC-BY-NC-SA-4.0), as described in section 6.

## 7. FAQ

**Can I upload a video?**
No. Run pose tracking first, then upload keypoints as JSON.

**Can I use it with one mouse, or more than two?**
No. It needs exactly two.

**My recording is longer than 3.5 minutes. What do I do?**
Split it into shorter files and analyze each. The site does not join the results. Behavior near the cut points has less surrounding context.

**Can I use these labels instead of hand scoring in a paper?**
Not without validating on your own recordings. Compare with human scoring for each behavior you plan to report.

**Can I compare treatment and control groups?**
Not in the site. It compares two single recordings. Group statistics need your own analysis across animals, after validating the labels. Check that errors do not differ between your groups.

**Why was my file rejected?**
The error message gives the reason. Common ones are a long gap in tracking, a file that is too large or too short, missing body points, or coordinates far from the expected pixel scale.

**Does a high score mean the label is correct?**
No. See section 4.
