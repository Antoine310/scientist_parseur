"""Reproduce the independent #190 archive audit with published GitHub digests."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from rtlprep.census_query import file_sha
from scripts.oracle_writer_pair_refresh_pr190 import verify

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "writer_nested_case_formal_pr189.sv"


def named(archive, prefix, suffix, contains=""):
    path, = [name for name in archive.namelist()
             if name.startswith(prefix) and name.endswith(suffix) and contains in name]
    return path


def read_case(archive, pr, design):
    summary = named(archive, f"pr{pr}/", "/summary.json")
    metadata = json.loads(archive.read(summary))
    assert metadata["status"] == "passed"
    case = metadata["cases"][design]
    raw = archive.read(summary.rsplit("/", 1)[0] + "/" + case["detail_file"])
    assert digest(raw) == case["detail_sha256"]
    return case, json.loads(raw)


def digest(value):
    return sha256(value).hexdigest()


def validate_zip(archive):
    assert len(archive.namelist()) == len(set(archive.namelist()))
    assert archive.testzip() is None


def audit_member(archive):
    validate_zip(archive)
    queries = json.loads(archive.read(named(archive, "pr190/", "/query-results.json")))
    assert queries["status"] == "passed" and queries["queries"] == 8
    results = {}
    for design in ("core", "alu"):
        current, current_report = read_case(archive, 190, design)
        w, writers = read_case(archive, 178, design)
        old, previous = read_case(archive, 187, design)
        local, nested = read_case(archive, 189, design)
        assert current["input_sha256"] == w["input_sha256"] == old["input_sha256"] == local["input_sha256"]
        assert current["pr178_detail_sha256"] == w["detail_sha256"] == local["pr178_detail_sha256"]
        assert current["pr181_detail_sha256"] == old["pr181_detail_sha256"]
        assert current["pr187_detail_sha256"] == old["detail_sha256"] == local["pr187_detail_sha256"]
        assert current["semantic_detail_sha256"] == {**old["semantic_detail_sha256"], "189": local["detail_sha256"]}
        for key, sha in current["input_sha256"].items():
            entry = named(archive, "pr80/", "/" + key, "/" + design + "/")
            assert digest(archive.read(entry)) == sha
        facts = verify(design, writers, previous, nested, current_report)
        assert all(facts[k] == current[k] for k in facts)
        summary = queries["cases"][design]
        assert summary["catalog_sha256"] == current["detail_sha256"]
        totals = (78, 78, 38, 86, 2213, 0) if design == "core" else (0, 0)
        for (request, response), count in zip(summary["responses"], totals, strict=True):
            matches = []
            for row in current_report["items"]:
                if request.get("target", row["target"]) != row["target"]:
                    continue
                if request.get("status", row["semantic_status"]) != row["semantic_status"]:
                    continue
                if "ast_path" in request and request["ast_path"] not in (row["first_ast_path"], row["second_ast_path"]):
                    continue
                matches.append(row)
            start, end = request.get("offset", 0), request.get("offset", 0) + request.get("limit", 20)
            assert len(matches) == response["total"] == count and matches[start:end] == response["items"]
            assert response["next_offset"] == (end if end < count else None)
            assert response["catalog_sha256"] == current["detail_sha256"]
            assert response["input_sha256"] == current["input_sha256"]
            assert response["referenced_detail_sha256"] == {
                "178": w["detail_sha256"], "181": old["pr181_detail_sha256"], "187": old["detail_sha256"],
                **current["semantic_detail_sha256"],
            }
            assert all(response[k] == "not_proven" for k in ("cpu_reachability", "priority", "timing"))
            assert response["historical_graph_promoted"] is False
        results[design] = {**facts, "query_totals": list(totals)}
    return results


def audit_formal(archive):
    validate_zip(archive)
    summary = named(archive, "pr189-formal/", "/summary.json")
    data = json.loads(archive.read(summary))
    log = archive.read(summary.rsplit("/", 1)[0] + "/yosys.log")
    assert data["status"] == "passed" and (data["good"], data["mutant"], data["select_i"]) == ("unsat", "sat", 1)
    assert data["rtl_sha256"] == file_sha(FIXTURE) and data["log_sha256"] == digest(log)
    assert re.findall(rb"SAT proof finished - ([^\n]+)", log) == [b"no model found: SUCCESS!", b"model found: FAIL!"]
    assert re.search(rb"(?m)^\s*\\select_i\s+1\s+1\s+1\s*$", log)
    return {"scope": data["scope"], "good": data["good"], "mutant": data["mutant"], "select_i": data["select_i"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--member", type=Path, required=True)
    parser.add_argument("--member-sha256", required=True)
    parser.add_argument("--formal", type=Path, required=True)
    parser.add_argument("--formal-sha256", required=True)
    args = parser.parse_args()
    for path, expected in ((args.member, args.member_sha256), (args.formal, args.formal_sha256)):
        if file_sha(path) != expected.removeprefix("sha256:"):
            raise ValueError(f"archive SHA-256 disagreement for {path.name}")
    with ZipFile(args.member) as member, ZipFile(args.formal) as formal:
        print(json.dumps({"member": audit_member(member), "formal": audit_formal(formal)}, indent=2))


if __name__ == "__main__":
    main()
