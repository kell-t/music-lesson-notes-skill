"""frame-analysis — targeted frame tie-breaker tests.

Executable cases drive scripts/grab_frames.py against the synthetic clip;
doc-contract cases pin SKILL.md's step 5 wording to the spec scenarios.
Keys target the living spec (rekeyed at archive of change
screen-aware-frames, 2026-12-07).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from specmap import spec_case

SPEC_FRAMES = "spec:frame-analysis"
ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "grab_frames.py"
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")


def _skill_step5() -> str:
    start = SKILL.index("5. **Targeted frame tie-breakers")
    end = SKILL.index("6. **Write notes**")
    return SKILL[start:end]


# ---- executable: extraction script ----------------------------------------

@spec_case(SPEC_FRAMES, "Frames are pulled for open adjudication questions, not swept",
           "Targeted pull on a video source")
def test_targeted_pull_writes_named_frames_and_manifest(small_video, tmp_path):
    out = tmp_path / "frames"
    r = subprocess.run(
        [sys.executable, str(SCRIPT), str(small_video), "0.4", "0:01", "--outdir", str(out)],
        capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (out / "f0.jpg").exists() and (out / "f1.jpg").exists()
    lines = (out / "frames.tsv").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "frame\tseconds\tmmss"
    assert len(lines) == 3  # header + 2 frames


@spec_case(SPEC_FRAMES, "Frames are pulled for open adjudication questions, not swept",
           "Transcript timestamps accepted verbatim")
def test_transcript_form_converted_internally():
    sys.path.insert(0, str(SCRIPT.parent))
    from grab_frames import parse_ts, plan_seconds
    assert parse_ts("18:55") == 1135
    assert parse_ts("1:02:03") == 3723
    assert parse_ts("1135.3") == 1135          # engine B decimal seconds
    # dedupe across forms: 1135.3 and 18:55 are one frame
    assert plan_seconds(["1135.3", "18:55"], 0) == [1135]
    for bad in ("1135", "1e3", "0", "1:75", "abc", "-5.2"):
        try:
            parse_ts(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad!r} must be rejected")


@spec_case(SPEC_FRAMES, "Frames are pulled for open adjudication questions, not swept",
           "Malformed timestamps rejected")
def test_malformed_timestamp_fails_before_ffmpeg(tmp_path):
    # rc 2 + clear message even though the source does not exist:
    # parsing fails before any ffmpeg invocation
    for bad in ("1:75", "1135"):
        r = subprocess.run(
            [sys.executable, str(SCRIPT), str(tmp_path / "ignored.mp4"), bad],
            capture_output=True, text=True)
        assert r.returncode == 2, bad
        assert bad in r.stderr and "18:55" in r.stderr  # names accepted forms


# ---- doc-contract: SKILL.md step 5 -----------------------------------------

@spec_case(SPEC_FRAMES, "Frames are pulled for open adjudication questions, not swept",
           "Audio-only source skips the step")
def test_audio_only_mode_documented():
    s5 = _skill_step5()
    assert "no video track" in s5
    assert "audio-only analysis" in s5


@spec_case(SPEC_FRAMES, "Frames are analysed by the agent's vision tool, serially, with observable-only prompts",
           "Harness inspection")
def test_harness_tool_and_serial_rules_documented():
    s5 = _skill_step5()
    assert "vision tool" in s5 and "serially" in s5
    assert "scripts must never call vision models" in s5


@spec_case(SPEC_FRAMES, "Frames are analysed by the agent's vision tool, serially, with observable-only prompts",
           "Layout derived, not assumed")
def test_layout_derived_not_assumed():
    s5 = _skill_step5()
    assert "from what the frame shows" in s5
    assert "never assume one" in s5


@spec_case(SPEC_FRAMES, "Frame evidence modulates confidence and never creates content",
           "Attribution corroborated")
def test_observable_attribution_questions_documented():
    s5 = _skill_step5()
    assert "open mouth" in s5 and "bow on the string" in s5
    assert "corroborates" in s5


@spec_case(SPEC_FRAMES, "Frame evidence modulates confidence and never creates content",
           "Score reading refused")
def test_score_reading_prohibition():
    s5 = _skill_step5()
    assert "never read score content, piece names, note names, measure numbers or fingerings" in s5
    assert "never create content" in s5


@spec_case(SPEC_FRAMES, "Frame evidence modulates confidence and never creates content",
           "Inconclusive keeps the flag")
def test_inconclusive_outcome_keeps_flag():
    s5 = _skill_step5()
    assert "inconclusive" in s5
    assert "keeps the item flagged" in s5


@spec_case(SPEC_FRAMES, "Legible lesson-software UI state is admissible as quoted observation",
           "UI state quoted")
def test_ui_state_carve_out_wording():
    s5 = _skill_step5()
    assert "metronome tempo" in s5
    assert "quoted verbatim" in s5 and "reduced confidence" in s5


@spec_case(SPEC_FRAMES, "Every frame consulted is logged in the adjudication trail",
           "Trail completeness")
def test_adjudication_trail_requirements_documented():
    s5 = _skill_step5()
    assert "adjudication file" in s5
    assert "video-corroborated" in s5
    assert "cannot be recovered from frames" in s5


@spec_case(SPEC_FRAMES, "Every frame consulted is logged in the adjudication trail",
           "Trail completeness")
def test_manifest_accumulates_across_invocations(small_video, tmp_path):
    # Re-picks and multi-batch audits reuse a frames dir; a later call
    # must never clobber the rows an earlier call left behind (production
    # audit found 8 frames / 2-row manifests from write-once behavior).
    out = tmp_path / "frames"
    for stamps in (["0.4"], ["0:01"]):
        r = subprocess.run(
            [sys.executable, str(SCRIPT), str(small_video), *stamps,
             "--outdir", str(out)],
            capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
    secs = [int(l.split("\t")[1]) for l in
            (out / "frames.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    assert secs == [0, 1]
    # re-extracting a timestamp replaces its row, never duplicates it
    r = subprocess.run(
        [sys.executable, str(SCRIPT), str(small_video), "0.4",
         "--outdir", str(out)],
        capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    secs = [int(l.split("\t")[1]) for l in
            (out / "frames.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    assert secs == [0, 1]
