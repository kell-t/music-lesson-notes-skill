"""spec:dual-engine-fusion — transcript_diff.py contract."""
import json
import re

from conftest import run_script
from specmap import spec_case

SPEC = "spec:dual-engine-fusion"


def write_pairs(tmp_path, a_lines, b_lines):
    a = tmp_path / "transcript-a.txt"
    b = tmp_path / "engine-b.json"
    a.write_text("".join(f"[{t:02d}:{s:02d}] {x}\n" for t, s, x in a_lines))
    b.write_text(json.dumps(
        {"segments": [{"start": float(t * 60 + s), "text": x}
                      for t, s, x in b_lines]}))
    return a, b


@spec_case(SPEC, "Global content-token alignment",
           "Same words, different segmentation")
def test_same_words_different_segmentation(tmp_path):
    a, b = write_pairs(
        tmp_path,
        [(0, 0, "Good morning today we work on scales"),
         (0, 5, "keep the bow straight")],
        [(0, 0, "Good morning today"),
         (0, 2, "we work on scales keep"),
         (0, 5, "the bow straight")])
    r = run_script("transcript_diff.py", a, b)
    assert r.returncode == 0, r.stderr
    assert "agreement 100.0%" in r.stdout
    blocks = json.loads((tmp_path / "fusion_blocks.json").read_text())
    assert blocks == []


@spec_case(SPEC, "Single-engine dropout kept at reduced confidence",
           "Phrase only in engine A")
def test_dropout_kept_with_empty_counterpart(tmp_path):
    a, b = write_pairs(
        tmp_path,
        [(0, 0, "Now play three octave scales smoothly")],
        [(0, 0, "Now play smoothly")])
    r = run_script("transcript_diff.py", a, b)
    assert r.returncode == 0, r.stderr
    blocks = json.loads((tmp_path / "fusion_blocks.json").read_text())
    drop = [bl for bl in blocks if "octave" in bl["w"] and bl["p"] == ""]
    assert drop, f"dropout block missing: {blocks}"


@spec_case(SPEC, "Benign noise filtered", "Disfluency-only difference")
def test_disfluency_only_difference(tmp_path):
    a, b = write_pairs(
        tmp_path,
        [(0, 0, "Um I can do that yeah")],
        [(0, 0, "I can do that")])
    r = run_script("transcript_diff.py", a, b)
    assert r.returncode == 0, r.stderr
    m = re.search(r"raw blocks (\d+) \| filtered (\d+)", r.stdout)
    assert m and int(m.group(1)) > 0 and int(m.group(2)) == 0, r.stdout


@spec_case(SPEC, "Fusion output placed next to input A",
           "Default placement ignores CWD")
def test_default_placement_ignores_cwd(tmp_path):
    lesson = tmp_path / "lesson"
    lesson.mkdir()
    a, b = write_pairs(
        lesson, [(0, 0, "Alpha beta gamma delta")],
        [(0, 0, "Alpha zeta eta theta")])
    work = tmp_path / "elsewhere"
    work.mkdir()
    r = run_script("transcript_diff.py", a, b, cwd=work)
    assert r.returncode == 0, r.stderr
    assert (lesson / "fusion_blocks.json").exists()
    assert not (work / "fusion_blocks.json").exists()
    assert str(lesson / "fusion_blocks.json") in r.stdout


@spec_case(SPEC, "Fusion output placed next to input A",
           "Explicit output path honored")
def test_explicit_output_path(tmp_path):
    a, b = write_pairs(
        tmp_path, [(0, 0, "Alpha beta gamma delta")],
        [(0, 0, "Alpha zeta eta theta")])
    out = tmp_path / "sub"
    out.mkdir()
    target = out / "blocks.json"
    r = run_script("transcript_diff.py", a, b, target)
    assert r.returncode == 0, r.stderr
    assert target.exists()
    json.loads(target.read_text())
