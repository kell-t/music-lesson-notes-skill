"""Meta tests: bidirectional traceability between specs and test suite.

Direction 1: every scenario in the LIVING specs must be claimed by at least
one @spec_case test. Open change deltas (openspec/changes/<id>/specs/) are
NOT yet contracts — their scenarios' tests land with the apply step, and
archiving moves them into the living specs where this gate catches any
missing test. (Structure checks still apply to deltas below.)
Direction 2: every @spec_case must point at an existing scenario (living or
open-change). Run the whole suite; a lone meta run sees an empty registry.
"""
from pathlib import Path

from conftest import KIT
from specmap import SPEC_CASES

CHANGES = KIT / "openspec" / "changes"
LIVING = KIT / "openspec" / "specs"
LIVING_PREFIX = "spec:"

REQ_MARK = "### Requirement: "
SCN_MARK = "#### Scenario: "


def parsed_scenarios():
    roots = [(p, p.relative_to(CHANGES).parts[0])
             for p in sorted(CHANGES.glob("*/specs/*/spec.md"))]
    roots += [(p, LIVING_PREFIX + p.parent.name)
              for p in sorted(LIVING.glob("*/spec.md"))]
    out = {}
    for md, source in roots:
        req = None
        for line in md.read_text().splitlines():
            if line.startswith(REQ_MARK):
                req = line[len(REQ_MARK):].strip()
            elif line.startswith(SCN_MARK):
                assert req, f"{md}: scenario before any requirement"
                out.setdefault((source, req), []).append(
                    line[len(SCN_MARK):].strip())
    return out


def test_every_scenario_has_at_least_one_test():
    claimed = {(c, r, s) for c, r, s, _ in SPEC_CASES}
    missing = [f"{c} :: {r} :: {s}"
               for (c, r), scns in parsed_scenarios().items()
               if c.startswith(LIVING_PREFIX) for s in scns
               if (c, r, s) not in claimed]
    assert not missing, ("living-spec scenarios without tests — add:\\n  "
                         + "\n  ".join(missing))


def test_no_test_points_at_a_vanished_scenario():
    existing = {(c, r, s)
                for (c, r), scns in parsed_scenarios().items() for s in scns}
    stale = [f"{t} -> {c} :: {r} :: {s}"
             for c, r, s, t in SPEC_CASES if (c, r, s) not in existing]
    assert not stale, ("tests claiming scenarios that no longer exist:\n  "
                       + "\n  ".join(stale))


def test_requirements_all_have_scenarios():
    empty = [f"{c} :: {r}" for (c, r), scns in parsed_scenarios().items()
             if not scns]
    assert not empty, "requirements with zero scenarios: " + "; ".join(empty)
