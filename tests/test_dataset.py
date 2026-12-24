"""Dataset integrity: schema, label hygiene, split and the frozen test pack."""

import csv
import hashlib
from collections import Counter
from pathlib import Path

import yaml

from oppcheck.schema import LABELS, load_all_cases

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def labels():
    return list(csv.DictReader(open(DATA / "labels.csv", encoding="utf-8")))


def test_all_cases_load_and_have_labels():
    cases = load_all_cases()
    rows = labels()
    assert len(cases) == 60
    assert {c.id for c in cases} == {r["case_id"] for r in rows}
    assert all(r["label"] in LABELS for r in rows)


def test_case_files_carry_no_labels_or_hints():
    for path in (DATA / "cases").glob("C*.yaml"):
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert not {"label", "rationale", "tags", "key"} & set(raw), path.name


def test_split_sizes():
    c = Counter((r["split"], r["label"]) for r in labels())
    assert sum(v for (s, _), v in c.items() if s == "test") == 40
    assert sum(v for (s, _), v in c.items() if s == "dev") == 20


def test_brief_challenges_are_covered():
    tags = Counter(t for r in labels() for t in r["tags"].split(";"))
    for needed in ["small_fee_genuine", "copied_logo", "lookalike_domain", "deadline_conflict"]:
        assert tags[needed] >= 1, needed


def test_test_pack_is_frozen():
    """Fails if any test case or test label changes after Gate 1."""
    manifest = (DATA / "test_manifest.sha256").read_text(encoding="utf-8").splitlines()
    rows = [r for r in labels() if r["split"] == "test"]
    for line in manifest[:-1]:
        digest, rel = line.split("  ")
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == digest, f"{rel} changed"
    blob = "\n".join(f"{r['case_id']},{r['label']}" for r in rows).encode()
    assert hashlib.sha256(blob).hexdigest() == manifest[-1].split("  ")[0], "test labels changed"
