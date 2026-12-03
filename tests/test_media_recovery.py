"""spec:media-recovery — split-archive verification (SKILL.md step 1).

The verification algorithm is procedure (agent-run), so these tests pin the
procedure's determinism against real Info-ZIP spanned archives produced by
`zip -s`: EOCD volume count -> documented rejoin (`zip -s 0` against the
volume set, NOT a hand-concatenated blob - feeding the blob makes zip's
volume lookup run away and exhaust memory) -> CRC + byte-size check, and
prove corruption is caught before extraction.
"""
import os
import struct
import subprocess
import zipfile
import zlib
from pathlib import Path

import pytest

from conftest import need
from specmap import spec_case

SPEC = "spec:media-recovery"


def make_spanned(tmp_path, corrupt=None):
    """Real multi-volume zip via `zip -s`; returns
    (spanned_dir, parts_sorted, entry_name, crc, size)."""
    need("zip")
    src = tmp_path / "recording.bin"
    # Incompressible payload. Traps already hit here: structured data and
    # even repeated hash digests deflate under the split size, silently
    # producing ONE volume. Random bytes only (like a real recording).
    src.write_bytes(os.urandom(1_200_000))
    single = tmp_path / "single.zip"
    subprocess.run(["zip", "-q", str(single), src.name],
                   cwd=str(tmp_path), check=True)
    with zipfile.ZipFile(single) as z:
        info = z.infolist()[0]
        entry, crc, size = info.filename, info.CRC, info.file_size
    spanned = tmp_path / "spanned"
    spanned.mkdir()
    # NB: no -o here (zip's -o means 'move files into existing archive');
    # with -s, zip writes <name>.z01..zNN + <name>.zip tail
    subprocess.run(["zip", "-q", "-s", "300k", str(spanned / "parts.zip"),
                    src.name],
                   cwd=str(tmp_path), check=True)
    # Lexical order works for Info-ZIP volume names ('z01' < 'zip')
    parts = sorted(spanned.glob("parts.*"))
    assert len(parts) >= 2, (
        f"fixture did not span ({len(parts)} part); payload must be "
        f"incompressible and larger than the split size")
    if corrupt is not None:
        p = parts[corrupt]
        b = bytearray(p.read_bytes())
        b[len(b) // 2] ^= 0xFF
        p.write_bytes(bytes(b))
    return spanned, parts, entry, crc, size


def verify(spanned: Path, parts, entry, crc, size):
    """The SKILL step-1 procedure: EOCD record + rejoin + central directory
    facts. Raises AssertionError if the set is not verifiably whole."""
    # EOCD of the LAST volume declares the volume count (this-disk is
    # 0-based). PK\x05\x06 near the tail.
    raw = parts[-1].read_bytes()
    idx = raw.rfind(b"PK\x05\x06")
    assert idx != -1, "no EOCD found in last volume"
    (_, dsk, cd_dsk, n_ent, total_ent, cd_size, cd_off,
     _cl) = struct.unpack("<IHHHHIIH", raw[idx:idx + 22])
    assert dsk + 1 == len(parts), (
        f"EOCD declares {dsk + 1} volumes, got {len(parts)} parts")
    # Documented rejoin: `zip -s 0` against the volume set by its original
    # names in place (never a hand-joined blob).
    fixed = spanned.parent / "fixed.zip"
    r = subprocess.run(["zip", "-s", "0", parts[-1].name,
                        "--out", str(fixed)],
                       cwd=str(spanned), capture_output=True, text=True,
                       timeout=120)
    assert r.returncode == 0, f"zip -s 0 rejoin failed: {r.stdout} {r.stderr}"
    # Integrity: unzip -t + CRC recomputed from the reassembled stream
    r = subprocess.run(["unzip", "-t", "-qq", str(fixed)],
                       capture_output=True, text=True, timeout=120)
    stream_ok = r.returncode == 0
    try:
        with zipfile.ZipFile(fixed) as z:
            info = next(i for i in z.infolist() if i.filename == entry)
            recomputed = zlib.crc32(z.read(info)) & 0xFFFFFFFF
    except (zipfile.BadZipFile, StopIteration):
        stream_ok = False
        recomputed, info = -1, None
    size_ok = info is not None and info.file_size == size
    crc_ok = recomputed == crc
    assert stream_ok and crc_ok and size_ok, (
        f"stream_ok={stream_ok} crc_ok={crc_ok} size_ok={size_ok}")
    return True


@spec_case(SPEC, "Split archive verified before extraction",
           "Well-formed split archive passes")
def test_wellformed_split_passes(tmp_path):
    spanned, parts, entry, crc, size = make_spanned(tmp_path)
    assert verify(spanned, parts, entry, crc, size)


@spec_case(SPEC, "Split archive verified before extraction",
           "Corrupted part detected")
def test_corrupted_part_detected(tmp_path):
    need("unzip")
    spanned, parts, entry, crc, size = make_spanned(tmp_path, corrupt=1)
    with pytest.raises(AssertionError):
        verify(spanned, parts, entry, crc, size)
