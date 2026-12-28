#!/usr/bin/env python3
"""Run records: valid fixtures pass, each invalid fixture fails for its named reason."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from aodl_contract import validate, validate_run_record  # noqa: E402
from validate import load_json  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "run_record"
INVALID_EXPECT = {
    "missing-direction": "a score needs a direction",
    "missing-verifier": "must name what judged",
    "zero-tokens": "null when nobody counted",
    "cost-omitted": "write null",
    "team-of-one": "at least 2 agents",
    "hidden-fleet": "separate teams",
    "transcript-field": "unknown fields",
    "local-path": "local path",
    "invalid-but-passed": "cannot pass",
}


def main() -> int:
    bad = 0
    valid = sorted((FIXTURES / "valid").glob("*.json"))
    invalid = sorted((FIXTURES / "invalid").glob("*.json"))
    for path in valid:
        doc = load_json(path)
        issues = validate_run_record(doc)
        if issues:
            bad += 1
            print(f"FAIL valid {path.name}: {issues}")
        if not validate(doc):
            bad += 1
            print(f"FAIL {path.name}: a run record must not pass as a HOTL document")
    if {p.stem for p in invalid} != set(INVALID_EXPECT):
        bad += 1
        print("FAIL invalid fixtures and INVALID_EXPECT differ")
    for path in invalid:
        issues = validate_run_record(load_json(path))
        want = INVALID_EXPECT.get(path.stem, "")
        if len(issues) != 1 or want not in str(issues[0]):
            bad += 1
            print(f"FAIL invalid {path.name}: want only {want!r}, got {issues}")
    for junk in (None, [], "x", 3, {}, {"schema": []}):
        if not validate_run_record(junk):
            bad += 1
            print(f"FAIL accepted {junk!r}")
    print(f"run records: {len(valid)} valid, {len(invalid)} invalid, {bad} problems")
    return 1 if bad or not valid else 0


if __name__ == "__main__":
    sys.exit(main())
