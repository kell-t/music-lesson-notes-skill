"""spec:transcription — transcribe.py contract."""
import re
import subprocess
import sys

import pytest

from conftest import SCRIPTS, run_script, script
from specmap import spec_case

SPEC = "spec:transcription"


@spec_case(SPEC, "Instrument-neutral defaults with per-lesson tailoring",
           "Default domain prompt is instrument-neutral")
def test_default_prompt_is_generic():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import transcribe
    finally:
        sys.path.pop(0)
    p = transcribe.DEFAULT_PROMPT.lower()
    assert "music lesson" in p
    # the default vocabulary must not bake in one instrument's lexicon
    for instrument_word in ("violin bow grip", "violin lesson between"):
        assert instrument_word not in p


@spec_case(SPEC, "Engine knobs exposed on the CLI",
           "Engine knobs are exposed")
def test_engine_knobs_exposed():
    r = run_script("transcribe.py", "--help")
    assert r.returncode == 0, r.stderr
    for flag in ("--model", "--lang", "--threads", "--prompt"):
        assert flag in r.stdout


@pytest.mark.network
@spec_case(SPEC, "Incremental timestamped transcript",
           "A real decode produces timestamped lines")
def test_real_decode_timestamped_lines(sine_wav, tmp_path):
    out = tmp_path / "t.txt"
    r = run_script("transcribe.py", sine_wav, out, "--threads", "4")
    assert r.returncode == 0, r.stderr[-800:]
    assert out.exists()
    for line in out.read_text().splitlines():
        if line.strip():
            assert re.match(r"^\[\d{2,3}:\d{2}\] ", line), line


@pytest.mark.network
@spec_case(SPEC, "Audio decoded via ffmpeg to raw PCM",
           "Video container accepted")
def test_video_container_accepted(small_video, tmp_path):
    out = tmp_path / "t.txt"
    r = run_script("transcribe.py", small_video, out, "--threads", "4")
    assert r.returncode == 0, r.stderr[-800:]
    assert out.exists()
