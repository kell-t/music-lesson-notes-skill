"""spec:clip-retranscription + spec:self-contained-install."""
import pytest

from conftest import KIT, run_script
from specmap import spec_case

SPEC_CLIP = "spec:clip-retranscription"
SPEC_INSTALL = "spec:self-contained-install"


@spec_case(SPEC_CLIP, "Positional contract", "Missing arguments rejected with usage")
def test_missing_args_usage(sine_wav):
    r = run_script("clip_retranscribe.py")
    assert r.returncode != 0
    assert "usage" in (r.stdout + r.stderr).lower()


@pytest.mark.network
@spec_case(SPEC_CLIP, "Context-prompted decode settles a passage",
           "Clip decode end to end")
def test_clip_decode_end_to_end(sine_wav):
    r = run_script("clip_retranscribe.py", sine_wav, "0.5", "1.0",
                   "a violin scale exercise")
    assert r.returncode == 0, r.stderr[-800:]


@spec_case(SPEC_INSTALL, "Complete install is assumed",
           "Requirements file names both engines and rendering")
def test_requirements_complete():
    reqs = (KIT / "requirements.txt").read_text().lower()
    for pkg in ("faster-whisper", "fermion-research", "reportlab",
                "pypdfium2", "pillow"):
        assert pkg in reqs, f"{pkg} missing from requirements.txt"


@spec_case(SPEC_INSTALL, "Complete install is assumed",
           "Docs forbid component selection")
def test_install_docs_assume_full_install():
    install = (KIT / "INSTALL.md").read_text()
    assert "requirements.txt" in install
    assert "Install everything, ask nothing about components" in install


@spec_case(SPEC_INSTALL, "Runtime state never enters git",
           "Runtime paths ignored")
def test_gitignore_runtime_paths():
    gi = (KIT / ".gitignore").read_text()
    for path in (".venv/", ".cache/", "lesson-notes/", "gen/"):
        assert path in gi, f"{path} not gitignored"


@spec_case(SPEC_INSTALL, "Model caches pinned in-folder before first use",
           "Both cache vars and prefetch documented")
def test_cache_pinning_and_prefetch_documented():
    install = (KIT / "INSTALL.md").read_text()
    assert "HF_HOME" in install
    assert "FERMION_CACHE_DIR" in install
    assert "--download-only" in install          # engine B prefetch
    assert "WhisperModel(" in install            # engine A prefetch
