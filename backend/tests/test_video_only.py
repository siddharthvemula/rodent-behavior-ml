"""VIDEO_SERVER_ONLY: which routes exist with it set, and that nothing changes without it."""
import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

VIDEO_ROUTES = {("GET", "/api/video-to-keypoints/status"), ("POST", "/api/video-to-keypoints")}
FULL_ROUTES = VIDEO_ROUTES | {
    ("POST", "/api/predict"), ("POST", "/api/compare"), ("GET", "/api/jobs/{job_id}"), ("GET", "/api/health"),
    ("GET", "/docs"), ("GET", "/docs/oauth2-redirect"), ("GET", "/redoc"), ("GET", "/openapi.json"),
}


def load_app(monkeypatch, value):
    """A fresh copy of main.py, imported with VIDEO_SERVER_ONLY set to `value` (None: unset)."""
    if value is None:
        monkeypatch.delenv("VIDEO_SERVER_ONLY", raising=False)
    else:
        monkeypatch.setenv("VIDEO_SERVER_ONLY", value)
    spec = importlib.util.spec_from_file_location("main_under_test", BACKEND / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


def routes(app):
    return {(method, route.path) for route in app.routes for method in route.methods - {"HEAD"}}


@pytest.mark.parametrize("value", [None, "", "0"])
def test_default_mode_is_unchanged(monkeypatch, value):
    app = load_app(monkeypatch, value)
    assert routes(app) == FULL_ROUTES
    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    assert client.get("/docs").status_code == 200
    assert client.post("/api/predict").status_code == 422


@pytest.mark.parametrize("value", ["1", "true"])
def test_video_only_serves_the_video_routes_and_nothing_else(monkeypatch, tmp_path, value):
    monkeypatch.setenv("VIDEO_ACCESS_CODE", "test-code-not-secret")
    monkeypatch.setenv("VIDEO_TO_KEYPOINTS_MODEL", str(tmp_path / "absent.pt"))
    app = load_app(monkeypatch, value)
    assert routes(app) == VIDEO_ROUTES
    client = TestClient(app)
    for method, path in sorted(FULL_ROUTES - VIDEO_ROUTES):
        assert client.request(method, path.replace("{job_id}", "x")).status_code == 404, path
    for path in ("/", "/api", "/api/predict/", "/docs/"):
        assert client.get(path).status_code == 404, path
    assert client.get("/api/video-to-keypoints/status").status_code == 200
    assert client.post("/api/video-to-keypoints").status_code == 401
    assert client.post("/api/video-to-keypoints/").status_code == 401
