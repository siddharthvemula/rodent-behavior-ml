# The video server: the full backend plus tools/video_to_keypoints.
# Build from the folder that prepare.py writes, not from the repository root (see README.md here).
FROM python:3.12-slim
RUN useradd -m -u 1000 user
RUN pip install --no-cache-dir torch==2.15.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt /tmp/backend.txt
COPY requirements-video.txt /tmp/video.txt
RUN pip install --no-cache-dir -r /tmp/backend.txt -r /tmp/video.txt
COPY --chown=user . /app
USER user
WORKDIR /app/backend
# The fingerprint of model_c.pt. The weights are not in the image; they are mounted read-only at /weights.
ENV PYTHONDONTWRITEBYTECODE=1 \
    VIDEO_TO_KEYPOINTS_MODEL=/weights/model_c.pt \
    VIDEO_TO_KEYPOINTS_WORKERS=2 \
    WEIGHTS_SHA256=30cba53fc9c1b25ce25b190bf954125b5eebd65b2bd2b59cfad919e30e12070b
CMD ["python", "/app/start.py"]
