#!/usr/bin/env python3
"""Optional dual-engine helper: compare two ASR transcripts of the same audio
at content-token level, to find where two engines disagree before writing notes.

Usage: python transcript_diff.py A.txt B.json
  A = whisper-style lines "[MM:SS] text"
  B = JSON with segments:[{start,text}] (or plain [MM:SS] text lines)
Prints token counts, agreement %, disagreement block counts (raw/filtered)
and writes fusion_blocks.json ({"L": [{t,w,p}...]}) for adjudication.

Why global token alignment: timestamp-bucket comparison shifts wherever the
engines' segment granularities differ and badly deflates similarity.
Filler/stutter normalization keeps disfluency-policy noise out of the diff.
"""
import json, os, re, sys, difflib

FILL = set("um uh oh ok okay mm hmm".split())
PHATIC = set("yeah yes okay oh right good great so like just but and the a to "
             "it thats that you i can do ok nice".split())

def toks(s):
    s = s.lower().replace("'", "")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    out = []
    for w in (x for x in s.split() if x not in FILL):
        if not out or out[-1] != w:
            out.append(w)
    return out

def parse_a(path):
    segs = []
    for ln in open(path):
        m = re.match(r"\[(\d+):(\d+)\]\s*(.+)", ln.strip())
        if m:
            segs.append((int(m[1]) * 60 + int(m[2]), m[3]))
    return segs

def parse_b(path):
    try:
        data = json.load(open(path))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return parse_a(path)          # plain "[MM:SS] text" transcript
    segs = data["segments"] if isinstance(data, dict) else data
    return [(float(s["start"]), s["text"]) for s in segs]

def phatic_only(s):
    w = toks(s)
    return bool(w) and all(x in PHATIC for x in w)

def morph(a, b):
    ta, tb = toks(a), toks(b)
    if len(ta) != 1 or len(tb) != 1:
        return False
    return ta[0] == tb[0] or (len(ta[0]) > 4 and tb[0].startswith(ta[0][:-3]))

def main():
    if len(sys.argv) < 3:
        sys.exit("usage: transcript_diff.py A B [OUT.json]  "
                 "(default OUT: fusion_blocks.json next to A, never next to CWD)")
    A, B = parse_a(sys.argv[1]), parse_b(sys.argv[2])
    ta, idxa = [], []
    for i, (_, x) in enumerate(A):
        for w in toks(x):
            ta.append(w); idxa.append(i)
    tb, idxb = [], []
    for j, (_, x) in enumerate(B):
        for w in toks(x):
            tb.append(w); idxb.append(j)
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    blocks, eq = [], 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            eq += i2 - i1
            continue
        t = A[idxa[i1]][0] if i1 < len(idxa) else (B[idxb[j1]][0] if j1 < len(idxb) else 0)
        blocks.append({"t": t, "w": " ".join(ta[i1:i2]), "p": " ".join(tb[j1:j2])})
    real = [b for b in blocks
            if not (phatic_only(b["w"]) or phatic_only(b["p"]) or morph(b["w"], b["p"]))
            and ((b["w"] and b["p"]) or len(toks(b["w"] or b["p"])) >= 3)]
    dur = max([t for t, _ in A] + [t for t, _ in B] + [1])
    print(f"tokens A {len(ta)} B {len(tb)} | agreement {eq / max(len(ta), len(tb)):.1%} "
          f"| raw blocks {len(blocks)} | filtered {len(real)} "
          f"= {len(real) / (dur / 60):.1f}/min")
    # Write next to input A (not CWD) so results always land with the lesson's gen files.
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(
        os.path.dirname(os.path.abspath(sys.argv[1])), "fusion_blocks.json")
    json.dump(real, open(out, "w"), indent=1)
    print(f"wrote {out} (adjudicate these; exact-string match, not time windows)")

if __name__ == "__main__":
    main()
