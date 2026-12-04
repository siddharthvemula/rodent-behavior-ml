"""
EXPERIMENTAL: run tools/video_to_keypoints on an uploaded video.

The tool runs as a subprocess, so the API itself needs no torch. It is available only where the tool's source, the
model weights and the tool's Python packages are all present; the Vercel deployment has none of the three, so there
it always reports "not available".

  VIDEO_TO_KEYPOINTS_MODEL   weights file (default ~/rodent_c_data/model_c.pt)
  VIDEO_TO_KEYPOINTS_PYTHON  interpreter with torch, torchvision, numpy, scipy, Pillow, imageio-ffmpeg
                             (default: the one running the API)
"""
import json
import logging
import os
import subprocess
import sys
import tempfile
import threading
from functools import lru_cache
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, HTTPException, UploadFile

from validation import UploadRejected, validate_recording

logger = logging.getLogger("rodent-api")
router = APIRouter()

TOOL = Path(__file__).resolve().parents[1] / "tools" / "video_to_keypoints" / "video_to_keypoints.py"
DEFAULT_WEIGHTS = "~/rodent_c_data/model_c.pt"
MAX_VIDEO_BYTES = 500 * 1024 * 1024
MAX_KEYPOINTS_BYTES = 4 * 1024 * 1024  # what /api/predict accepts
TIMEOUT_SECONDS = 30 * 60
_busy = threading.Lock()  # one conversion at a time


def _weights() -> Path:
    return Path(os.environ.get("VIDEO_TO_KEYPOINTS_MODEL") or DEFAULT_WEIGHTS).expanduser()


def _python() -> str:
    return os.path.expanduser(os.environ.get("VIDEO_TO_KEYPOINTS_PYTHON") or sys.executable)


@lru_cache(maxsize=4)
def _has_packages(python: str) -> bool:
    try:
        check = "import torch, torchvision, numpy, scipy, PIL, imageio_ffmpeg"
        return subprocess.run([python, "-c", check], capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def unavailable_reason() -> Optional[str]:
    """None when a conversion can run. Reasons deliberately contain no server paths."""
    if not TOOL.is_file():
        return "the video tool is not installed"
    if not _weights().is_file():
        return "the model weights are missing"
    if not _has_packages(_python()):
        return "torch or another required package is missing"
    return None


@router.get("/video-to-keypoints/status")
def status():
    reason = unavailable_reason()
    return {"available": reason is None, "reason": reason}


def _save(upload: UploadFile, path: Path) -> None:
    size = 0
    with path.open("wb") as out:
        while chunk := upload.file.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_VIDEO_BYTES:
                raise HTTPException(413, f"The video is over the {MAX_VIDEO_BYTES // (1024 * 1024)} MiB limit.")
            out.write(chunk)
    if size == 0:
        raise HTTPException(400, "The video file is empty.")


def _convert(video: Path, folder: Path) -> dict:
    out, stats = folder / "keypoints.json", folder / "stats.json"
    command = [_python(), "-B", str(TOOL), str(video), str(out), "--weights", str(_weights()), "--stats", str(stats)]
    try:
        run = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "Estimating keypoints took too long; use a shorter clip.") from None
    if run.returncode != 0:
        # The tool's own refusals (wrong size, too short, mice not found, ...) are passed on word for word.
        refusal = next((line for line in run.stderr.splitlines() if line.startswith("REJECTED: ")), None)
        if refusal:
            raise HTTPException(422, refusal.removeprefix("REJECTED: ").replace(str(video), "the uploaded file"))
        logger.error("video tool failed (%s): %s", run.returncode, run.stderr[-4000:])
        raise HTTPException(500, "Could not estimate keypoints from this video.")
    try:
        body = out.read_bytes()
        validate_recording(body, "estimated keypoints")
        presence = json.loads(stats.read_text())
    except (OSError, ValueError, UploadRejected):
        logger.exception("video tool wrote unusable output")
        raise HTTPException(500, "Could not estimate keypoints from this video.") from None
    if len(body) > MAX_KEYPOINTS_BYTES:
        raise HTTPException(422, "The estimated keypoints are over the 4 MB analysis limit. Use a clip under 3 minutes.")
    return {"keypoints": json.loads(body), "presence": presence}


@router.post("/video-to-keypoints")
def video_to_keypoints(file: UploadFile = File(...)):
    reason = unavailable_reason()
    if reason:
        raise HTTPException(503, f"Video keypoint estimation is not available on this server: {reason}.")
    if not _busy.acquire(blocking=False):
        raise HTTPException(429, "Another video is being processed. Try again when it has finished.")
    try:
        with tempfile.TemporaryDirectory() as folder:  # the video is deleted with it
            video = Path(folder) / "upload.mp4"
            _save(file, video)
            return _convert(video, Path(folder))
    finally:
        _busy.release()
