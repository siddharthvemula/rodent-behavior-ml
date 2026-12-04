"""/api/video-to-keypoints, with a stand-in for the tool (CI has no torch and no weights)."""
import asyncio
import json
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import video_keypoints  # noqa: E402
from main import app  # noqa: E402

sys.path.append(str(Path(__file__).resolve().parents[2] / "tools" / "video_to_keypoints"))
import limits  # noqa: E402

CODE = "test-code-not-secret"
client = TestClient(app, headers={"X-Access-Code": CODE})
URL = "/api/video-to-keypoints"
PARTS = ["nose", "ear_left", "ear_right", "neck", "hip_left", "hip_right", "tail_base"]


@pytest.fixture(autouse=True)
def access_code(monkeypatch):
    monkeypatch.setenv("VIDEO_ACCESS_CODE", CODE)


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


def test_no_code_configured_refuses_everything(monkeypatch, tmp_path):
    use_tool(monkeypatch, tmp_path, writes(keypoints()))
    monkeypatch.delenv("VIDEO_ACCESS_CODE")
    assert client.get(f"{URL}/status").json() == {"available": False, "reason": "no access code is set"}
    assert post().status_code == 503
    monkeypatch.setenv("VIDEO_ACCESS_CODE", "   ")
    assert TestClient(app).post(URL, headers={"X-Access-Code": ""}).status_code == 503


@pytest.mark.parametrize("headers", [{}, {"X-Access-Code": "wrong"}, {"X-Access-Code": CODE + "x"}])
def test_missing_or_wrong_code(monkeypatch, tmp_path, headers):
    use_tool(monkeypatch, tmp_path, "raise RuntimeError('the tool must not run')\n")
    response = TestClient(app).post(URL, headers=headers, files={"file": ("c.mp4", b"x", "video/mp4")})
    assert response.status_code == 401
    assert response.json() == {"detail": "Wrong or missing access code."}
    assert CODE not in response.text


def test_right_code(monkeypatch, tmp_path):
    use_tool(monkeypatch, tmp_path, writes(keypoints()))
    assert post().status_code == 200


@pytest.mark.parametrize("code, length, expected", [(b"wrong", b"10", 401), (CODE.encode(), b"999999999", 413)])
def test_refused_before_the_upload_is_read(code, length, expected):
    sent = []

    async def receive():
        raise AssertionError("the body was read")

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": "POST", "path": URL,
             "headers": [(b"x-access-code", code), (b"content-length", length)]}
    asyncio.run(video_keypoints.UploadGuard(None)(scope, receive, send))
    assert sent[0]["status"] == expected


def test_size_cap(monkeypatch, tmp_path):
    assert video_keypoints.MAX_VIDEO_BYTES == 25 * 1024 * 1024
    use_tool(monkeypatch, tmp_path, "raise RuntimeError('the tool must not run')\n")
    monkeypatch.setattr(video_keypoints, "MAX_VIDEO_BYTES", 1000)
    # Small enough to pass the header check (it allows for form headers), too big once the file is counted.
    response = client.post(URL, files={"file": ("c.mp4", b"x" * 1001, "video/mp4")})
    assert response.status_code == 413
    assert "limit" in response.json()["detail"]


def test_server_passes_the_length_cap_to_the_tool(monkeypatch, tmp_path):
    use_tool(monkeypatch, tmp_path, "import sys\n"
             "raise SystemExit('REJECTED: cap ' + sys.argv[sys.argv.index('--max-seconds') + 1])\n")
    assert post().json() == {"detail": "cap 30"}


def test_length_cap_rules():
    assert limits.max_frames_allowed(30, 30) == 901  # 30 s plus one frame
    assert limits.max_frames_allowed(1000, 30) == 1801
    assert limits.duration_seconds("  Duration: 00:00:31.50, start: 0") == 31.5
    assert limits.duration_seconds("Duration: N/A") is None
    assert "not trimmed" in limits.too_long(30)


def test_cors_allows_only_the_live_site():
    live, other = "https://rodent-behavior-ml.vercel.app", "https://example.com"
    ask = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "x-access-code"}
    allowed = TestClient(app).options(URL, headers={"Origin": live, **ask})
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == live
    denied = TestClient(app).options(URL, headers={"Origin": other, **ask})
    assert "access-control-allow-origin" not in denied.headers
    refused = TestClient(app).post(URL, headers={"Origin": live})
    assert refused.status_code == 401 and refused.headers["access-control-allow-origin"] == live


@pytest.mark.parametrize("stored, submitted", [(CODE + "\n", CODE), ("  " + CODE, CODE), (CODE, " " + CODE + "\r\n")])
def test_surrounding_whitespace_cannot_break_the_code(monkeypatch, stored, submitted):
    monkeypatch.setenv("VIDEO_ACCESS_CODE", stored)
    # Called directly: an HTTP client would not send these characters.
    assert video_keypoints.UploadGuard._refusal({b"x-access-code": submitted.encode()}) is None


@pytest.mark.parametrize(
    "ending, status",
    [("ok", 200), ("raise SystemExit('REJECTED: no')\n", 422), ("raise RuntimeError('crash')\n", 500)],
)
def test_no_copy_of_the_video_is_left(monkeypatch, tmp_path, ending, status):
    """The page tells users the video is deleted after processing, whatever the outcome."""
    seen, scratch = tmp_path / "seen.txt", tmp_path / "scratch"
    scratch.mkdir()
    record = f"import sys\nopen({str(seen)!r}, 'w').write(sys.argv[1])\n"
    use_tool(monkeypatch, tmp_path, record + (writes(keypoints()) if ending == "ok" else ending))
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    big = b"x" * (2 * 1024 * 1024)  # over 1 MB, so the upload is also spooled to a temporary file
    response = client.post(URL, files={"file": ("c.mp4", big, "video/mp4")})
    assert response.status_code == status, response.text
    assert str(scratch) in seen.read_text()
    assert not Path(seen.read_text()).exists()
    assert list(scratch.iterdir()) == []
