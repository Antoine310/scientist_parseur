"""Publish a catalog from producer reports on exactly the same core inputs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import tempfile

from rtlprep.census_query import INPUTS, MAX_REPORT_BYTES, _load, file_sha
from rtlprep.omission_knowledge import PRODUCERS, build_catalog
from scripts.rtl_fixtures import load_lock

ROOT = Path(__file__).resolve().parents[1]


def read_producer(root, pr, hashes):
    matches = []
    for path in (root / f"pr{pr}").glob("run-*/summary.json"):
        manifest, _ = _load(path, MAX_REPORT_BYTES)
        case = manifest if pr in (146, 153) else manifest.get("cases", {}).get("core", {})
        if manifest.get("status") == "passed" and case.get("input_sha256") == hashes:
            matches.append((path.parent, case))
    if len(matches) != 1:
        raise ValueError(f"PR{pr} expected one exact input reference, found {len(matches)}")
    parent, case = matches[0]
    name = case["detail_file"]
    if Path(name).name != name or not name.endswith(".json"):
        raise ValueError("invalid native detail filename")
    path = parent / name
    report, actual = _load(path, MAX_REPORT_BYTES)
    if actual != case["detail_sha256"]:
        raise ValueError("native detail digest mismatch")
    return report


def execute(out, reference, reports_root):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    manifest = {"status": "failed"}
    try:
        ref, _ = _load(Path(reference), MAX_REPORT_BYTES)
        assert ref["status"] == "passed"
        folder = Path(ref["core_reference_report"]).parent / "static"
        hashes = {k: file_sha(folder / k) for k in INPUTS}
        reports = {pr: read_producer(reports_root, pr, hashes) for pr in PRODUCERS}
        catalog = build_catalog(reports, hashes)
        counts = Counter(item["evidence"]["status"] for item in catalog["items"])
        assert counts == {"binary_local_candidate": 13, "prior_positional_evidence": 5}
        assert sum(len(row["producer_refusals"]) for row in catalog["items"]) == 6
        assert hashes == {k: file_sha(folder / k) for k in INPUTS}
        path = run / "core.omission-knowledge.json"
        content = json.dumps(catalog, indent=2, allow_nan=False)
        assert len(content.encode()) <= MAX_REPORT_BYTES
        path.write_text(content, encoding="utf-8")
        manifest.update(status="passed", input_sha256=hashes, counts=counts,
                        detail_file=path.name, detail_sha256=file_sha(path))
    except Exception as exc:
        manifest["error"] = f"{type(exc).__name__}: {exc}"[:3000]
        raise
    finally:
        summary = run / "summary.json"
        summary.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print("PR154", manifest["status"], "summary:", summary)
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--reports-root", type=Path, required=True)
    a = p.parse_args()
    execute(a.out, a.reference, a.reports_root)
