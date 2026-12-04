"""Clip length limit (--max-seconds). Kept free of torch so it can be tested anywhere.

An over-long clip is rejected, never trimmed. One frame of slack covers a "30 s" clip with one extra frame.
"""
import re

MAX_FPS_UNDER_LIMIT = 60  # bounds the frame count when a file claims a very high frame rate


def duration_seconds(ffmpeg_text):
    """The duration ffmpeg reports for a file, or None if it reports none."""
    match = re.search(r"Duration: (\d+):(\d{2}):(\d{2}(?:\.\d+)?)", ffmpeg_text)
    return None if not match else int(match[1]) * 3600 + int(match[2]) * 60 + float(match[3])


def max_frames_allowed(fps, max_seconds):
    return int(max_seconds * min(fps, MAX_FPS_UNDER_LIMIT) + 1e-6) + 1


def too_long(max_seconds):
    return f"The video is longer than {max_seconds:g} s. Use a clip of at most {max_seconds:g} s; it is not trimmed."
