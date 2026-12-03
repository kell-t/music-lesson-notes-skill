#!/usr/bin/env python3
"""Targeted clip re-transcription: settle a specific doubtful passage.

Usage:
    python clip_retranscribe.py SRC OFFSET_SECONDS DURATION_SECONDS PROMPT [--model small] [--threads 8]

Decodes only the clip (ffmpeg), transcribes it with a hand-written domain
prompt that states the expected reading context, and prints segments with
timestamps converted back to the SOURCE file's clock. Use when the full-file
transcript garbles a negation, a comparison, a number, or a proper noun that
context cannot settle: a fresh 30-60 s decode with a targeted prompt resolves
most of these. Never treat the output as verbatim; it is one more reading.

Requirements: faster_whisper + numpy, ffmpeg on PATH.
"""
import argparse
import subprocess

import numpy as np
from faster_whisper import WhisperModel


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="recording (audio or video)")
    ap.add_argument("offset", type=float, help="clip start in seconds (recording clock)")
    ap.add_argument("duration", type=float, help="clip length in seconds")
    ap.add_argument("prompt", help="context hint, e.g. 'She says her bow broke, "
                                   "not her boat.'")
    ap.add_argument("--model", default="small")
    ap.add_argument("--threads", type=int, default=8)
    args = ap.parse_args()

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(args.offset), "-t", str(args.duration),
         "-i", args.src, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
        capture_output=True, check=True).stdout
    audio = np.frombuffer(raw[: len(raw) // 4 * 4], dtype=np.float32)

    model = WhisperModel(args.model, device="cpu",
                         compute_type="int8", cpu_threads=args.threads)
    segments, info = model.transcribe(
        audio, beam_size=5, vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=300),
        initial_prompt=args.prompt)
    for s in segments:
        t = args.offset + s.start
        print("[%02d:%02d] %s" % (int(t) // 60, int(t) % 60, s.text.strip()))


if __name__ == "__main__":
    main()
