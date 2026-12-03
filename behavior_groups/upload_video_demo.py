"""Upload the video demo's MP4s and prediction JSON to S3. Run prepare_video_demo.py and
export_video_demo.py first.

    VIDEO_DEMO_S3_BUCKET=... AWS_REGION=... python behavior_groups/upload_video_demo.py

Credentials come from boto3's standard chain (AWS_PROFILE, or AWS_ACCESS_KEY_ID and
AWS_SECRET_ACCESS_KEY); none are stored in this repo. Needs `pip install boto3`.
Objects go under video-demo/. Public read and CORS are set on the bucket, not here.
The data is CC-BY-NC-SA-4.0 (DANDI 000564): anything published must be credited and stay non-commercial.
"""
import os

from export_video_demo import OUT, VIDEO_IDS

PREFIX = "video-demo"


def main() -> None:
    missing = [name for name in ("VIDEO_DEMO_S3_BUCKET", "AWS_REGION") if not os.environ.get(name)]
    if missing:
        raise SystemExit(f"set {', '.join(missing)}")
    files = [(OUT / f"{v}.mp4", "video/mp4") for v in VIDEO_IDS]
    files += [(OUT / f"{v}.json", "application/json") for v in VIDEO_IDS]
    absent = [str(p) for p, _ in files if not p.is_file()]
    if absent:
        raise SystemExit(f"missing files: {', '.join(absent)}")

    import boto3

    s3 = boto3.client("s3", region_name=os.environ["AWS_REGION"])
    bucket = os.environ["VIDEO_DEMO_S3_BUCKET"]
    for path, content_type in files:
        key = f"{PREFIX}/{path.name}"
        s3.upload_file(str(path), bucket, key, ExtraArgs={"ContentType": content_type})
        print(f"uploaded s3://{bucket}/{key}")
    print(f"VITE_VIDEO_DEMO_BASE_URL=https://{bucket}.s3.{os.environ['AWS_REGION']}.amazonaws.com/{PREFIX}")


if __name__ == "__main__":
    main()
