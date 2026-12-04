#!/usr/bin/env python3
"""Pull single timestamped frames for adjudication tie-breakers.

Frames answer WHO spoke and WHAT was being done at an open adjudication
question's timestamp - never score content (see SKILL.md step 5 for the
evidence rule, and docs/playbooks/video-frame-spotchecks.md for the full
playbook). This script only extracts; interpretation is done by the
agent harness's own vision tool, serially, never from a script.

Usage:
    grab_frames.py SRC TIMESTAMP [TIMESTAMP ...] [--context N] [--width W]
                   [--outdir DIR]

Timestamps are accepted verbatim from transcripts - MM:SS or HH:MM:SS
(18:55) or plain seconds (1135) - and converted here, because raw
ffmpeg -ss accepts only numeric seconds and fails mid-run on MM:SS.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def parse_ts(token: str) -> int:
    """Seconds for a plain-integer or transcript-style MM:SS / HH:MM:SS token.

    Transcript timestamps are accepted verbatim so agents never do the
    conversion in their head; the colon form exists because raw
    `ffmpeg -ss MM:SS` fails mid-run, so the wrapper converts instead.
    """
    if ":" in token:
        parts = token.split(":")
        if len(parts) not in (2, 3) or not all(p.isdigit() for p in parts) \
                or any(int(p) > 59 for p in parts[1:]):
            raise ValueError(
                f"'{token}' is not a valid MM:SS / HH:MM:SS timestamp "
                f"(or give plain seconds)"
            )
        seconds = 0
        for part in parts:
            seconds = seconds * 60 + int(part)
        return seconds
    try:
        value = int(token)
    except ValueError as exc:
        raise ValueError(f"timestamp '{token}' is not seconds or MM:SS") from exc
    if value < 0:
        raise ValueError(f"timestamp {value} is negative")
    return value


def grab(src: Path, sec: int, out_dir: Path, width: int = 960) -> Path:
    """Extract one scaled JPEG frame at `sec`; return its path."""
    out = out_dir / f"f{sec}.jpg"
    subprocess.run(
        [
            "ffmpeg", "-v", "error",
            "-ss", str(sec), "-i", str(src),
            "-frames:v", "1",
            "-vf", f"scale={width}:-1",
            "-y", str(out),
        ],
        check=True,
    )
    return out


def plan_seconds(timestamps: list[str], context: int) -> list[int]:
    """Parse, dedupe, and expand with +/- context neighbours (never negative)."""
    secs = sorted({parse_ts(token) for token in timestamps})
    if context <= 0:
        return secs
    return sorted({s + d for s in secs for d in (-context, 0, context) if s + d >= 0})


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Extract timestamped frames for frame tie-breaker checks "
                    "(observable-only; never score content).",
    )
    ap.add_argument("src", help="source video (keep it through the whole run)")
    ap.add_argument("timestamps", nargs="+",
                    help="transcript timestamps (18:55) or plain seconds (1135)")
    ap.add_argument("--context", type=int, default=0,
                    help="also grab N s before/after each timestamp (speaking "
                         "drifts from transcript timestamps)")
    ap.add_argument("--width", type=int, default=960,
                    help="frame width px (default 960: enough for pose/mouth "
                         "reading, small enough for fast vision calls)")
    ap.add_argument("--outdir", default=None,
                    help="output dir (default: SRC's folder / 'frames')")
    args = ap.parse_args(argv)

    try:
        wanted = plan_seconds(args.timestamps, args.context)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    src = Path(args.src)
    out_dir = Path(args.outdir) if args.outdir else src.parent / "frames"
    out_dir.mkdir(parents=True, exist_ok=True)

    rows: list[str] = []
    for sec in wanted:
        frame = grab(src, sec, out_dir, args.width)
        rows.append(f"{frame.name}\t{sec}\t{sec // 60:02d}:{sec % 60:02d}")

    manifest = out_dir / "frames.tsv"
    manifest.write_text("frame\tseconds\tmmss\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print(f"{len(rows)} frame(s) -> {out_dir} (manifest: {manifest.name})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
