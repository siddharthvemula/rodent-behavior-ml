"""Method B: find each mouse by brightness and cut a square window around it.

Rules are pre-registered in docs/tracking_spike2_gates.md. Mouse 0 is the resident (dark mask),
mouse 1 the intruder (bright mask). Needs numpy, scipy and ffmpeg (via imageio_ffmpeg); no OpenCV.
"""
import subprocess

import imageio_ffmpeg
import numpy as np
from scipy import ndimage

WIDTH, HEIGHT = 1024, 768
BLUR = 5  # side of the box (mean) blur, px


def read_gray(path):
    """Yield (frame index, uint8 gray HxW) for every frame, decoded in order."""
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-i", str(path), "-map", "0:v:0",
           "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as process:
        i = 0
        while len(raw := process.stdout.read(WIDTH * HEIGHT)) == WIDTH * HEIGHT:
            yield i, np.frombuffer(raw, np.uint8).reshape(HEIGHT, WIDTH)
            i += 1
    if process.returncode != 0:
        raise RuntimeError(f"ffmpeg failed on {path}")


def blurred_arena(gray, arena):
    """Blur the frame and cut out the arena rectangle (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = arena
    return ndimage.uniform_filter(gray, BLUR)[y0:y1, x0:x1]


def largest_blob(image, mouse, threshold, kernel, arena):
    """(centroid xy in frame px, area px) of the largest component of the opened mask, or None."""
    mask = (image < threshold if mouse == 0 else image > threshold).view(np.uint8)
    # grayscale min then max on a 0/1 image is a binary opening with a square element
    mask = ndimage.maximum_filter(ndimage.minimum_filter(mask, kernel, mode="constant"), kernel, mode="constant")
    labels, n = ndimage.label(mask, structure=np.ones((3, 3)))
    if n == 0:
        return None
    areas = np.bincount(labels.ravel())
    areas[0] = 0
    best = int(areas.argmax())
    rows, cols = ndimage.find_objects((labels == best).astype(np.uint8))[0]
    y, x = np.nonzero(labels[rows, cols] == best)
    centroid = np.array([x.mean() + cols.start + arena[0], y.mean() + rows.start + arena[1]])
    return centroid, int(areas[best])


class Tracker:
    """Lost, blob-jump and recovery rules for one mouse (amendments 1 to 5)."""

    def __init__(self, area_range, max_jump, cap, smooth):
        self.area_range, self.max_jump, self.cap, self.smooth = area_range, max_jump, cap, smooth
        self.lost = True  # the first frame counts as lost
        self.history, self.carried = [], 0

    def update(self, blob):
        """Return (smoothed centroid or None if lost, True if this frame counts as present)."""
        area_ok = blob is not None and self.area_range[0] <= blob[1] <= self.area_range[1]
        if area_ok and (self.lost or np.linalg.norm(blob[0] - self.history[-1]) <= self.max_jump):
            if self.lost:  # no jump limit for the first valid blob after being lost
                self.history, self.lost = [], False
            self.history = (self.history + [blob[0]])[-self.smooth:]
            self.carried = 0
            return np.mean(self.history, axis=0), True
        if not self.lost:
            self.carried += 1
            if self.carried <= self.cap:
                return np.mean(self.history, axis=0), False
            self.lost = True
        return None, False


def crop_box(center, side):
    """Square window of `side` px centred on `center`, clipped to the frame: (x0, y0, x1, y1)."""
    x0, y0 = np.round(center - side / 2).astype(int)
    return np.array([max(x0, 0), max(y0, 0), min(x0 + side, WIDTH), min(y0 + side, HEIGHT)])


def track(path, params):
    """Yield (index, gray frame, [box or None, box or None], [present, present]) for every frame."""
    arena = params["arena"]
    trackers = [Tracker(params["area_range"], params["max_jump"], params["carry_cap"], params["smooth"])
                for _ in range(2)]
    thresholds = (params["dark_threshold"], params["bright_threshold"])
    for i, gray in read_gray(path):
        image = blurred_arena(gray, arena)
        boxes, present = [], []
        for mouse, tracker in enumerate(trackers):
            center, ok = tracker.update(largest_blob(image, mouse, thresholds[mouse], params["kernel"], arena))
            boxes.append(None if center is None else crop_box(center, params["crop_side"]))
            present.append(ok)
        yield i, gray, boxes, present
