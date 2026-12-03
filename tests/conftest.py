"""pytest fixtures for the music-lesson-notes-skill contract suite."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
KIT = TESTS.parent
SCRIPTS = KIT / "scripts"
EXAMPLE_MD = KIT / "examples" / "example-lesson-notes.md"


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "network: runs a real ASR model pass (download/CPU; "
                   "deselect with -m 'not network')")


def need(tool):
    if shutil.which(tool) is None:
        pytest.skip(f"{tool} not on PATH")


def script(name):
    return str(SCRIPTS / name)


def run_script(name, *args, cwd=None, env=None):
    """Run a pack script with the test interpreter, exactly as documented."""
    return subprocess.run(
        [sys.executable, script(name), *[str(a) for a in args]],
        cwd=str(cwd) if cwd else None, capture_output=True, text=True,
        env=env)


@pytest.fixture(scope="session")
def sine_wav(tmp_path_factory):
    """2 s sine wav (16k mono) — deterministic audio, no speech."""
    need("ffmpeg")
    out = tmp_path_factory.mktemp("media") / "sine.wav"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi",
         "-i", "sine=frequency=300:duration=2", "-ac", "1", "-ar", "16000",
         "-y", str(out)], check=True)
    return out


@pytest.fixture(scope="session")
def small_video(tmp_path_factory):
    """2 s mp4 (color bars + sine audio) — container-acceptance fixture."""
    need("ffmpeg")
    out = tmp_path_factory.mktemp("media") / "clip.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
         "testsrc=duration=2:size=128x72:rate=10",
         "-f", "lavfi", "-i", "sine=frequency=300:duration=2",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-shortest", "-y", str(out)], check=True)
    return out


@pytest.fixture()
def example_pdf(tmp_path):
    """Built example PDF via the documented two-step chain."""
    spec = tmp_path / "spec.json"
    pdf = tmp_path / "example.pdf"
    r = run_script("make_spec.py", EXAMPLE_MD, spec)
    assert r.returncode == 0, r.stderr
    r = run_script("build_pdf_local.py", spec, pdf)
    assert r.returncode == 0, r.stderr
    assert pdf.exists() and pdf.stat().st_size > 1000
    return pdf
