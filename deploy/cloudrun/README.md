# Video server container (Cloud Run)

The backend plus `tools/video_to_keypoints`, for running estimate mode on a separate server. Nothing here deploys by itself, and no weights, videos or data are included.

```bash
python deploy/cloudrun/prepare.py /path/to/new-folder   # copies only the files the server needs
```

Build or deploy from that folder.

- **Weights:** mount them read-only so that `/weights/model_c.pt` exists. At startup the container compares the file's sha256 with `WEIGHTS_SHA256` and does not start if it differs.
- **Access code:** set `VIDEO_ACCESS_CODE` from a secret store. Without it every upload is refused. Never write it into the Dockerfile or the repository.
- **Video only:** set `VIDEO_SERVER_ONLY=1` in the deploy command. The server then serves only `GET /api/video-to-keypoints/status` and `POST /api/video-to-keypoints`. Without it the whole backend, including prediction and the API docs, is served with no code. It is set at deploy time, not in the Dockerfile.
- **Workers:** `VIDEO_TO_KEYPOINTS_WORKERS=2` limits the tool to 2 worker processes and 2 torch threads, because a container can see more processors than it is given.
- **Planned settings:** 8 GiB memory, 2 vCPU, one request at a time, at most one instance, 600 s timeout.
