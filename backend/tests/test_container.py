"""deploy/cloudrun: the weights check and the list of files that go into the container."""
import hashlib
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(f"cloudrun_{name}", ROOT / "deploy" / "cloudrun" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


start, prepare = load("start"), load("prepare")


def test_matching_weights_pass(tmp_path):
    weights = tmp_path / "model.pt"
    weights.write_bytes(b"weights")
    start.check_weights(weights, hashlib.sha256(b"weights").hexdigest())


@pytest.mark.parametrize("content, expected", [(b"other", hashlib.sha256(b"weights").hexdigest()), (b"weights", ""),
                                               (None, "0" * 64)])
def test_wrong_missing_or_unchecked_weights_stop_the_start(tmp_path, content, expected):
    weights = tmp_path / "model.pt"
    if content is not None:
        weights.write_bytes(content)
    with pytest.raises(SystemExit, match="not starting"):
        start.check_weights(weights, expected)


def test_container_gets_only_the_listed_files(tmp_path):
    out = tmp_path / "context"
    prepare.prepare(out)
    copied = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    assert copied == set(prepare.FILES)
    assert not [n for n in copied if n.endswith((".pt", ".mp4", ".npz", ".env"))]
    # Every source file of the backend and the tool is listed, so a new module cannot be left behind.
    needed = [*ROOT.glob("backend/*.py"), *ROOT.glob("backend/ml_model/*.py"),
              *ROOT.glob("tools/video_to_keypoints/*.py")]
    missing = {p.relative_to(ROOT).as_posix() for p in needed} - copied - {"tools/video_to_keypoints/parity.py"}
    assert not missing
    with pytest.raises(SystemExit, match="not empty"):
        prepare.prepare(out)
