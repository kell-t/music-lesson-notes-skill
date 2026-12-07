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

Timestamps are accepted verbatim from upstream formats - MM:SS /
HH:MM:SS (transcript trail) or decimal seconds (1135.3, engine B's
JSON) - and converted here, because raw ffmpeg -ss accepts only
numeric seconds and fails mid-run on MM:SS. Bare integers are
REJECTED: "1135" is indistinguishable from a colon-dropped "11:35",
and a silently wrong frame is worse than a loud error.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path


_DECIMAL_RE = re.compile(r"^(?:\d+\.\d*|\.\d+)$")


def parse_ts(token: str) -> int:
    """Seconds for a transcript-style timestamp or decimal-seconds token.

    Accepted: MM:SS, HH:MM:SS (transcript/adjudication forms, pasted
    verbatim) and decimal seconds as written digits (1135.3, as engine B's
    JSON reports them). Rejected: bare integers - "1135" is ambiguous with
    a colon-dropped "11:35", and a frame silently taken at the wrong time
    is worse than a loud error.
    """
    if ":" in token:
        parts = token.split(":")
        if len(parts) not in (2, 3) or not all(p.isdigit() for p in parts) \
                or any(int(p) > 59 for p in parts[1:]):
            raise ValueError(
                f"'{token}' is not a valid MM:SS / HH:MM:SS timestamp "
                f"(use e.g. 18:55, 1:02:03, or decimal 1135.3)"
            )
        seconds = 0
        for part in parts:
            seconds = seconds * 60 + int(part)
        return seconds
    if _DECIMAL_RE.match(token):
        return round(float(token))
    raise ValueError(
        f"'{token}' is bare seconds - ambiguous with a colon-dropped "
        f"MM:SS (1135 vs 11:35). Use 18:55 / 1:02:03 / 1135.3"
    )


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


def merge_manifest(manifest: Path, rows: list[str]) -> list[str]:
    """Merge new rows into an existing manifest, keyed by seconds.

    Re-picks are part of the procedure (a probe may be retried a few
    seconds later, and multi-batch audits reuse a frames dir), so the
    manifest MUST accumulate: clobbering it would erase the audit trail
    that the whole frame channel exists to leave behind. A re-extract at
    the same seconds replaces that row (it is the same frame), never the
    others.
    """
    by_sec: dict[int, str] = {}
    if manifest.exists():
        for line in manifest.read_text(encoding="utf-8").splitlines()[1:]:
            parts = line.split("\t")
            if len(parts) >= 2 and parts[1].isdigit():
                by_sec[int(parts[1])] = line
    for row in rows:
        by_sec[int(row.split("\t")[1])] = row
    return [by_sec[k] for k in sorted(by_sec)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Extract timestamped frames for frame tie-breaker checks "
                    "(observable-only; never score content).",
    )
    ap.add_argument("src", help="source video (keep it through the whole run)")
    ap.add_argument("timestamps", nargs="+",
                    help="transcript timestamps (18:55, 1:02:03) or "
                    "decimal seconds (1135.3); bare integers are rejected")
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
    merged = merge_manifest(manifest, rows)
    manifest.write_text("frame\tseconds\tmmss\n" + "\n".join(merged) + "\n", encoding="utf-8")
    print(f"{len(rows)} frame(s) -> {out_dir} "
          f"(manifest: {manifest.name}, {len(merged)} row(s) total)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
