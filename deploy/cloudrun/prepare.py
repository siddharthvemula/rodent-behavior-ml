"""Copy exactly the files the video server needs into a new folder: python deploy/cloudrun/prepare.py OUTDIR

Only the files listed here are copied, so data, videos, weights and local settings cannot be uploaded by accident.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = {
    "Dockerfile": "deploy/cloudrun/Dockerfile",
    "start.py": "deploy/cloudrun/start.py",
    "requirements-video.txt": "deploy/cloudrun/requirements-video.txt",
    "requirements.txt": "backend/requirements.txt",
    **{f"backend/{n}": f"backend/{n}" for n in ("main.py", "validation.py", "video_keypoints.py")},
    **{f"backend/ml_model/{n}": f"backend/ml_model/{n}"
       for n in ("__init__.py", "features.py", "inference.py", "model.py", "preprocess.py", "model.joblib")},
    **{f"tools/video_to_keypoints/{n}": f"tools/video_to_keypoints/{n}"
       for n in ("video_to_keypoints.py", "limits.py", "method_b.py", "crops.py", "model.py", "mapping.py",
                 "params.json")},
}


def prepare(out):
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} is not empty; give a new folder.")
    for target, source in FILES.items():
        (out / target).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / source, out / target)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    prepare(sys.argv[1])
