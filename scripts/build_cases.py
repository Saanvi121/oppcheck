"""Build the case pack from the authoring files.

- Validates every authoring entry against the Case schema.
- Shuffles with a fixed seed and assigns neutral ids (C001...), so an id says nothing about the label.
- Writes one label-free YAML per case to data/cases/.
- Writes reference labels and the dev/test split to data/labels.csv.
- Writes data/test_manifest.sha256, which freezes the test pack (Gate 1).

Run: python scripts/build_cases.py
"""

from __future__ import annotations

import csv
import hashlib
import random
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from oppcheck.schema import Case  # noqa: E402

SEED = 2027
AUTHORING = ROOT / "data" / "authoring"
CASES = ROOT / "data" / "cases"
LABELS_CSV = ROOT / "data" / "labels.csv"
MANIFEST = ROOT / "data" / "test_manifest.sha256"
DEV_PER_LABEL = {"Proceed": 7, "Avoid": 8, "Verify Further": 5}  # 20 dev, 40 test


def _str_presenter(dumper, data):
    # Multi-line text as literal blocks, so every line stays readable and citable.
    style = "|" if "\n" in data else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


yaml.SafeDumper.add_representer(str, _str_presenter)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    entries = []
    for f in sorted(AUTHORING.glob("*.yaml")):
        entries += yaml.safe_load(f.read_text(encoding="utf-8"))

    keys = [e["key"] for e in entries]
    assert len(keys) == len(set(keys)), "duplicate authoring keys"
    for e in entries:
        Case.model_validate(e["case"])  # fail loudly on schema errors

    rng = random.Random(SEED)
    rng.shuffle(entries)

    # stratified dev/test split
    split = {}
    for label, n_dev in DEV_PER_LABEL.items():
        group = [e["key"] for e in entries if e["label"] == label]
        dev = set(rng.sample(group, n_dev))
        for k in group:
            split[k] = "dev" if k in dev else "test"

    for old in CASES.glob("C*.yaml"):
        old.unlink()

    rows = []
    for i, e in enumerate(entries, start=1):
        cid = f"C{i:03d}"
        case = {"id": cid, **e["case"]}
        out = CASES / f"{cid}.yaml"
        out.write_text(yaml.safe_dump(case, allow_unicode=True, sort_keys=False, width=120),
                       encoding="utf-8")
        rows.append({
            "case_id": cid, "label": e["label"], "split": split[e["key"]],
            "authoring_key": e["key"], "tags": ";".join(e.get("tags", [])),
            "rationale": e["rationale"],
        })

    with open(LABELS_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    test_rows = [r for r in rows if r["split"] == "test"]
    lines = [f"{sha256(CASES / (r['case_id'] + '.yaml'))}  data/cases/{r['case_id']}.yaml"
             for r in test_rows]
    label_blob = "\n".join(f"{r['case_id']},{r['label']}" for r in test_rows).encode()
    lines.append(f"{hashlib.sha256(label_blob).hexdigest()}  test-labels")
    MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"{len(rows)} cases written")
    print("labels:", dict(Counter(r["label"] for r in rows)))
    print("split:", dict(Counter((r["split"], r["label"]) for r in rows)))


if __name__ == "__main__":
    main()
