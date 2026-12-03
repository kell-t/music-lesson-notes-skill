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


# Delta scenarios from openspec/changes/cache-pin-scoping/ — source key is the
# change id; rekey to SPEC_INSTALL when the change is archived into the
# living spec (archive flips these keys, per the traceability lifecycle).
CHANGE = "cache-pin-scoping"


@spec_case(CHANGE, "Model caches pinned in-folder before first use",
           "Pinning never leaks into the user's global environment")
def test_pinning_is_prefix_only():
    install = (KIT / "INSTALL.md").read_text()
    flat = " ".join(install.split())
    assert "prefix form, on every command" in flat
    assert "Never `export`" in flat
    assert "shell profile" in flat and "desktop environment" in flat
    # the doc itself must not model the leak it forbids
    for leak in ("export HF_HOME", "export FERMION_CACHE_DIR"):
        assert leak not in install, f"{leak!r} reappeared in INSTALL.md"


@spec_case(CHANGE, "Model caches pinned in-folder before first use",
           "Host cache configuration has no effect on the skill")
def test_skill_idempotent_from_host_env():
    flat = " ".join((KIT / "INSTALL.md").read_text().split())
    assert "overrides any value the host environment already carries" in flat
    assert "idempotent from the host's environment" in flat
    assert "700 MB" in flat                       # separation cost, stated
