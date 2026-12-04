"""Container entry point: check the mounted weights' fingerprint, then start the backend.

Fails closed: with no WEIGHTS_SHA256, no file, or a different file, the server does not start.
"""
import hashlib
import os
import sys


def check_weights(path, expected):
    if not expected:
        raise SystemExit("WEIGHTS_SHA256 is not set; not starting.")
    digest = hashlib.sha256()
    try:
        with open(path, "rb") as handle:
            while chunk := handle.read(1024 * 1024):
                digest.update(chunk)
    except OSError:
        raise SystemExit("The weights file cannot be read; not starting.") from None
    if digest.hexdigest() != expected.strip().lower():
        raise SystemExit("The weights fingerprint does not match; not starting.")


def main():
    check_weights(os.environ.get("VIDEO_TO_KEYPOINTS_MODEL", ""), os.environ.get("WEIGHTS_SHA256", ""))
    port = os.environ.get("PORT", "8080")
    os.execv(sys.executable, [sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", port])


if __name__ == "__main__":
    main()
