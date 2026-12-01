"""GOV-02 / HYG-06: every SHA-256 registered in the pre-registration matches its file.

A registered file that changes without its row being updated is exactly what a
pre-registration exists to catch, so this runs with the normal test suite.
Files that are kept off git on purpose (NHANES records, the CAL1 answer key) are
skipped where they are absent and checked wherever they exist.
"""
import hashlib
import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLES = ["docs/protocol/PREREGISTRATION.md", "docs/protocol/09_amendment_A2_final_scope.md"]
ROW = re.compile(r"^\| `([^`]+)`([^|]*)\| `?([0-9a-f]{64})")
OFF_GIT = {"data/records/nhanes/applicants.jsonl"}


def _sha(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _rows():
    out = []
    for table in TABLES:
        with open(os.path.join(ROOT, table), encoding="utf-8") as fh:
            for line in fh:
                m = ROW.match(line)
                if m and "superseded" not in m.group(2).lower():
                    out.append((table, m.group(1), m.group(3)))
    return out


def test_the_hash_tables_are_found():
    assert len(_rows()) >= 30


@pytest.mark.parametrize("table,path,ref", _rows(), ids=lambda v: str(v)[:60])
def test_registered_hash_matches_its_file(table, path, ref):
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        if path in OFF_GIT:
            pytest.skip(f"{path} is kept off git; checked where it is rebuilt")
        pytest.fail(f"{path} is registered in {table} but missing")
    assert _sha(full) == ref, (
        f"{path} changed since it was registered in {table}. Update the row with a "
        "dated note, or file an amendment if the change touches a registered item.")


def test_cal1_answer_key_matches_its_recorded_hash():
    d = os.path.join(ROOT, "data", "processed", "annotation", "insurance")
    key = os.path.join(d, "KEY_do_not_open_until_scored.json")
    if not os.path.exists(key):
        pytest.skip("CAL1 answer key not on this machine (kept off git)")
    with open(os.path.join(d, "KEY.sha256"), encoding="utf-8") as fh:
        ref = fh.read().split()[0]
    assert _sha(key) == ref
