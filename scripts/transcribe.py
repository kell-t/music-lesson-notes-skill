#!/usr/bin/env python3
"""Transcribe a lesson recording to an incremental [MM:SS] transcript.

Usage:
    python transcribe.py SRC OUT [--model small] [--lang en] [--threads 8]

Requirements: faster_whisper + numpy in the running interpreter, ffmpeg on PATH.
Long recordings: run this as a background job; OUT grows line by line.
"""
import argparse
import subprocess
import time

import numpy as np
from faster_whisper import WhisperModel

DEFAULT_PROMPT = (
    "A private music lesson between a teacher and a student. Terms: intonation, "
    "vibrato, scales, arpeggios, etudes, metronome, tempo, dynamics, practice. "
    "For a specific instrument, pass a tailored --prompt (e.g. bowing, shifts "
    "and string names for violin)."
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--model", default="small")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--prompt", default=DEFAULT_PROMPT,
                    help="domain hint given to Whisper (improves terminology)")
    args = ap.parse_args()

    t0 = time.time()
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", args.src, "-f", "f32le",
         "-ac", "1", "-ar", "16000", "-"],
        capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, dtype=np.float32)
    print(f"decoded {len(audio)/16000:.1f}s in {time.time()-t0:.0f}s", flush=True)

    model = WhisperModel(args.model, device="cpu",
                         compute_type="int8", cpu_threads=args.threads)
    segments, info = model.transcribe(
        audio, language=args.lang, beam_size=5, vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
        initial_prompt=args.prompt)
    print(f"lang={info.language} p={info.language_probability:.2f}", flush=True)

    with open(args.out, "w") as f:
        n = 0
        for s in segments:
            mm, ss = int(s.start // 60), int(s.start % 60)
            f.write(f"[{mm:02d}:{ss:02d}] {s.text.strip()}\n")
            n += 1
            if n % 60 == 0:
                f.flush()
                print(f"{n} segs, at {mm:02d}:{ss:02d}, "
                      f"{time.time()-t0:.0f}s elapsed", flush=True)
    print(f"DONE {n} segments in {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
