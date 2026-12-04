"""/api/video-to-keypoints, with a stand-in for the tool (CI has no torch and no weights)."""
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import video_keypoints  # noqa: E402
from main import app  # noqa: E402

client = TestClient(app)
URL = "/api/video-to-keypoints"
PARTS = ["nose", "ear_left", "ear_right", "neck", "hip_left", "hip_right", "tail_base"]


def post():
    return client.post(URL, files={"file": ("clip.mp4", b"not really a video", "video/mp4")})


def use_tool(monkeypatch, tmp_path, source):
    tool, weights = tmp_path / "tool.py", tmp_path / "model.pt"
    tool.write_text(source)
    weights.write_bytes(b"x")
    monkeypatch.setattr(video_keypoints, "TOOL", tool)
    monkeypatch.setattr(video_keypoints, "_has_packages", lambda _python: True)
    monkeypatch.setenv("VIDEO_TO_KEYPOINTS_MODEL", str(weights))
    monkeypatch.delenv("VIDEO_TO_KEYPOINTS_PYTHON", raising=False)


def writes(output):
    stats = {"frames": 120, "fps": 30, "both_found": 0.95, "resident_found": 0.97, "intruder_found": 0.98}
    return (
        "import sys\n"
        f"open(sys.argv[2], 'w').write({json.dumps(output)!r})\n"
        f"open(sys.argv[sys.argv.index('--stats') + 1], 'w').write({json.dumps(stats)!r})\n"
    )


def keypoints():
    def mouse(t, x):
        return {p: [x + t + 10 * k, 300 + 20 * k] for k, p in enumerate(PARTS)}

    return {"frame_rate": 30, "frames": [{"mice": [mouse(t, 100), mouse(t, 500)]} for t in range(120)]}


def test_status_and_post_without_weights(monkeypatch, tmp_path):
    monkeypatch.setenv("VIDEO_TO_KEYPOINTS_MODEL", str(tmp_path / "absent.pt"))
    status = client.get(f"{URL}/status").json()
    assert status == {"available": False, "reason": "the model weights are missing"}
    response = post()
    assert response.status_code == 503
    assert "not available on this server" in response.json()["detail"]


def test_missing_packages(monkeypatch, tmp_path):
    use_tool(monkeypatch, tmp_path, "")
    monkeypatch.setattr(video_keypoints, "_has_packages", lambda _python: False)
    assert client.get(f"{URL}/status").json()["available"] is False
    assert post().status_code == 503


def test_status_available_and_success(monkeypatch, tmp_path):
    use_tool(monkeypatch, tmp_path, writes(keypoints()))
    assert client.get(f"{URL}/status").json() == {"available": True, "reason": None}
    response = post()
    assert response.status_code == 200, response.text
    assert response.json()["keypoints"] == keypoints()
    assert response.json()["presence"]["both_found"] == 0.95


@pytest.mark.parametrize(
    "message",
    [
        "This video is 640x480. Only the lab's top-view 1024x768 setup is supported.",
        "Both mice (one dark, one bright) were found in only 84.2% of frames; at least 90% is needed.",
    ],
)
def test_refusal_is_passed_on_word_for_word(monkeypatch, tmp_path, message):
    use_tool(monkeypatch, tmp_path, f"raise SystemExit({'REJECTED: ' + message!r})\n")
    response = post()
    assert response.status_code == 422
    assert response.json() == {"detail": message}


def test_wrong_shape_output_is_not_returned(monkeypatch, tmp_path):
    one_mouse = {"frame_rate": 30, "frames": [{"mice": [{}]}] * 120}
    use_tool(monkeypatch, tmp_path, writes(one_mouse))
    response = post()
    assert response.status_code == 500
    assert "keypoints" not in response.json()


def test_tool_crash_hides_details(monkeypatch, tmp_path):
    use_tool(monkeypatch, tmp_path, "raise RuntimeError('/secret/path')\n")
    response = post()
    assert response.status_code == 500
    assert "secret" not in response.text


def test_request_of_the_wrong_shape():
    assert client.post(URL).status_code == 422
