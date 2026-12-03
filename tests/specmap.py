"""Spec-traceability registry shared by conftest and the meta tests.

Convention: every functional test is tagged with the EXACT requirement and
scenario titles from the openspec spec tree it validates:

    @spec_case("spec:dual-engine-fusion",
               "Fusion output placed next to input A",
               "Default placement ignores CWD")

Living specs under openspec/specs/<cap>/spec.md use source key
"spec:<cap>". While a change is open, its delta specs under
openspec/changes/<change>/specs/<cap>/spec.md use the change-dir name as
source key; after archive, flip tests to "spec:<cap>" (post-merge task).

Renamed/removed scenarios fail the stale-claim meta test, which names the
orphaned tests. Helper-only tests carry @aux("reason") and are exempt from
scenario-coverage (they must still pass).
"""

SPEC_CASES = []  # (source, requirement_title, scenario_title, test_name)


def spec_case(change, requirement, scenario):
    def deco(fn):
        SPEC_CASES.append((change, requirement, scenario, fn.__name__))
        fn.__spec_case__ = (change, requirement, scenario)
        return fn
    return deco


def aux(reason):
    def deco(fn):
        fn.__spec_aux__ = reason
        return fn
    return deco
