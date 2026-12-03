"""Trim and re-encode the video demo's four MP4s for the browser.

    python behavior_groups/prepare_video_demo.py
    behavior_groups/data/videos/<id>.mp4 -> frontend/public/video-demo/<id>.mp4   (git-ignored)

Everything before the first frame with pose is cut, so frame i of the output is entry i of
export_video_demo.py's per-frame arrays. Output frame counts are checked against the pose.
The archive's originals are not modified. Source videos: DANDI 000564, CC-BY-NC-SA-4.0;
these trimmed, re-encoded copies are adaptations under the same license.
"""
import subprocess
from pathlib import Path

import imageio_ffmpeg

from export_video_demo import OUT, VIDEO_IDS
from jellyfish_loader import FPS, read_frame_range

DATA = Path(__file__).resolve().parent / "data"


def encode(video_id: str) -> None:
    first, stop = read_frame_range(DATA / f"{video_id}.tracking.pkt")
    dest = OUT / f"{video_id}.mp4"
    tmp = OUT / f"{video_id}.part.mp4"
    subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
         "-ss", f"{first / FPS:.6f}", "-i", str(DATA / "videos" / f"{video_id}.mp4"),
         "-frames:v", str(stop - first), "-an",
         "-c:v", "libx264", "-preset", "medium", "-crf", "26", "-pix_fmt", "yuv420p",
         "-g", "30",  # a keyframe every second, so scrubbing is responsive
         "-movflags", "+faststart", str(tmp)],
        check=True,
    )
    frames, _ = imageio_ffmpeg.count_frames_and_secs(str(tmp))
    if frames != stop - first:
        raise ValueError(f"{video_id}: encoded {frames} frames, pose has {stop - first}")
    tmp.replace(dest)
    print(f"{video_id}: {frames} frames, {dest.stat().st_size / 1e6:.0f} MB", flush=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for video_id in VIDEO_IDS:
        encode(video_id)


if __name__ == "__main__":
    main()
