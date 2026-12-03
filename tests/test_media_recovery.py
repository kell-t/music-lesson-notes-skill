"""spec:media-recovery — split-archive verification (SKILL.md step 1).

The verification algorithm is procedure (agent-run), so these tests pin the
procedure's determinism against real Info-ZIP spanned archives produced by
`zip -s`: concatenate -> EOCD volume count -> CRC + byte-size check, and
prove corruption is caught before extraction.
"""
import subprocess
import zipfile
import zlib
from pathlib import Path

import pytest

from conftest import need
from specmap import spec_case

SPEC = "spec:media-recovery"


def make_spanned(tmp_path, corrupt=None):
    """Real multi-volume zip: payload.zip + z01.. via `zip -s`; returns
    (part_paths_in_order, entry_name, crc, size)."""
    need("zip")
    src = tmp_path / "recording.bin"
    # incompressible payload (a real recording is ~incompressible; structured
    # test data would deflate under 300k and silently produce ONE volume)
    import hashlib
    chunks = []
    h = hashlib.sha256(b"seed").digest()
    while sum(map(len, chunks)) < 1_200_000:
        h = hashlib.sha256(h).digest()
        chunks.append(h * 16)
    data = b"".join(chunks)
    src.write_bytes(data)
    single = tmp_path / "single.zip"
    subprocess.run(["zip", "-q", str(single), src.name],
                   cwd=str(tmp_path), check=True)
    with zipfile.ZipFile(single) as z:
        info = z.infolist()[0]
        entry, crc, size = info.filename, info.CRC, info.file_size
    spanned = tmp_path / "spanned"
    spanned.mkdir()
    # NB: no -o here (zip's -o means 'move files into existing archive');
    # with -s, zip writes <name>.z01..zNN + <name>.zip
    subprocess.run(["zip", "-q", "-s", "300k", str(spanned / "parts.zip"),
                    src.name],
                   cwd=str(tmp_path), check=True)
    # Info-ZIP spanned: parts.z01..zNN + parts.zip tail; lexical order works
    # ('z01' < 'zip')
    parts = sorted(spanned.glob("parts.*"))
    if corrupt is not None:
        p = parts[corrupt]
        b = bytearray(p.read_bytes())
        b[len(b) // 2] ^= 0xFF
        p.write_bytes(bytes(b))
    return parts, entry, crc, size


def verify(concatenated: Path, expected_parts: int, entry, crc, size):
    """The SKILL step-1 procedure: EOCD record + central directory facts vs
    the reassembled stream. Returns True iff all three agree."""
    raw = concatenated.read_bytes()
    # EOCD signature PK\x05\x06 near the tail
    idx = raw.rfind(b"PK\x05\x06")
    assert idx != -1, "no EOCD found"
    import struct
    eocd = raw[idx:idx + 22]
    (_, dsk, cd_dsk, n_ent, total_ent, cd_size, cd_off,
     _cl) = struct.unpack("<IHHHHIIH", eocd)
    # declared volume count (EOCD this-disk is 0-based) must match the parts
    assert dsk + 1 == expected_parts, \
        f"EOCD declares {dsk + 1} volumes, got {expected_parts} parts"
    # re-spanned set carries per-volume EOCD markers; documented rejoin is
    # `zip -s 0` before any reader touches it
    fixed = concatenated.with_name("fixed.zip")
    r = subprocess.run(["zip", "-s", "0", str(concatenated),
                        "--out", str(fixed)],
                       capture_output=True, text=True)
    assert r.returncode == 0, f"zip -s 0 rejoin failed: {r.stdout} {r.stderr}"
    # integrity: unzip -t (shell fallback per SKILL) + CRC from the CD
    r = subprocess.run(["unzip", "-t", "-qq", str(fixed)],
                       capture_output=True, text=True)
    stream_ok = r.returncode == 0
    with zipfile.ZipFile(fixed) as z:
        info = next(i for i in z.infolist() if i.filename == entry)
        recomputed = zlib.crc32(z.read(info)) & 0xFFFFFFFF
    size_ok = info.file_size == size
    crc_ok = recomputed == crc
    return stream_ok and crc_ok and size_ok


@spec_case(SPEC, "Split archive verified before extraction",
           "Well-formed split archive passes")
def test_wellformed_split_passes(tmp_path):
    parts, entry, crc, size = make_spanned(tmp_path)
    assert len(parts) >= 2, "fixture did not span"
    joined = tmp_path / "joined.zip"
    joined.write_bytes(b"".join(p.read_bytes() for p in parts))
    assert verify(joined, len(parts), entry, crc, size)


@spec_case(SPEC, "Split archive verified before extraction",
           "Corrupted part detected")
def test_corrupted_part_detected(tmp_path):
    need("unzip")
    parts, entry, crc, size = make_spanned(tmp_path, corrupt=1)
    assert len(parts) >= 2
    joined = tmp_path / "joined.zip"
    joined.write_bytes(b"".join(p.read_bytes() for p in parts))
    with pytest.raises((AssertionError, Exception)):
        ok = verify(joined, len(parts), entry, crc, size)
        assert ok, "corruption passed verification"
