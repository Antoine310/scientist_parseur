"""Compare context sizes for three lossless evidence representations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.evidence_catalog import load_catalog, require
from scripts.oracle_evidence_representation import compare

ROOT = Path(__file__).resolve().parents[1]
TABLES = ("subject", "archive", "assumptions", "limits")
CASES = {
    "shared_cpu_memory": (
        "shared-cpu-memory-pr268.json",
        "80c7d70f2465e4a22d5c1b19956e2be41bc4c9ae0205970f90c01766007f9df9",
        None, 10,
    ),
    "priority_encoder_single": (
        "external-rtl-pr253.json",
        "5d260d83c682a9412a34a1c708c495532404c4a25a3a9c96af73db8787a25875",
        "priority-encoder.extremal-selection", 1,
    ),
}


def compact(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def factor(catalog):
    indexes = {name: {} for name in TABLES}
    tables = {name: [] for name in TABLES}

    def reference(name, value):
        key = compact(value)
        if key not in indexes[name]:
            tables[name].append(value)
            indexes[name][key] = len(tables[name])
        return indexes[name][key]

    items = []
    for source in catalog["items"]:
        row = dict(source)
        provenance = dict(row.pop("provenance"))
        row["pointer"] = provenance.pop("pointer")
        row["archive"] = reference("archive", provenance)
        for name in ("subject", "assumptions", "limits"):
            row[name] = reference(name, row[name])
        items.append(row)
    return {"schema_version": catalog["schema_version"], "tables": tables, "items": items}


def render_text(view):
    sections = [f"# Evidence catalog\nschema_version = {view['schema_version']}"]
    for field in TABLES:
        rows = [f"- {i} = {compact(value)}" for i, value in enumerate(view["tables"][field], start=1)]
        sections.append("\n".join([f"## Shared {field}", *rows]))
    sections.append("## Evidence items")
    for item in view["items"]:
        lines = [f"### {compact(item['id'])}"]
        lines.extend(f"- {name} = {compact(value)}" for name, value in item.items() if name != "id")
        sections.append("\n".join(lines))
    return "\n\n".join(sections) + "\n"


def pilot(out):
    require(not out.exists(), "use a new pilot output directory")
    files = {}
    cases = {}
    for name, (filename, pin, selected, count) in CASES.items():
        catalog, digest = load_catalog(ROOT / "evidence" / filename)
        require(digest == pin, "pilot source catalog SHA256")
        items = [row for row in catalog["items"] if selected is None or row["id"] == selected]
        require(len(items) == count, "pilot item population")
        original = {**catalog, "items": items}
        view = factor(original)
        contexts = {
            "flat.json": compact(original).encode(),
            "grouped.json": compact(view).encode(),
            "grouped.txt": render_text(view).encode(),
        }
        reconstructed = compare(original, *contexts.values())
        cases[name] = {
            "catalog": filename, "catalog_sha256": digest, "item_ids": [row["id"] for row in items],
            "reconstructed_sha256": reconstructed,
            "shared_table_entries": {key: len(rows) for key, rows in view["tables"].items()},
            "formats": {key: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                        for key, raw in contexts.items()},
        }
        files.update({out / name / key: raw for key, raw in contexts.items()})
    report = {"scope": "same_evidence_context_serialization", "model_execution": "not_run", "cases": cases}
    out.mkdir(parents=True)
    for path, data in files.items():
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
    (out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(pilot(args.out), indent=2))


if __name__ == "__main__":
    main()
