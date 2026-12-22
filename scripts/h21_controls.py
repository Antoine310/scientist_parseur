"""Audit the recoverability of syntactic control paths, not their execution."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.control_text import headers, view
from rtlprep.native_ledger import keyed, require
from rtlprep.native_processes import KEYWORDS
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from scripts.h19_headers import controls
from scripts.h19_oracle import panel
from scripts.h21_ancestry import all_paths

DETAIL = {
    "cv32e40p": "193de27bdc683cbc7347f7612f4d87450eedd88b4f1f1c715d7ce666292b31c9",
    "cva6-rv64": "a93b8540b578e41054944adfd1d49502f05ffc60cac179728ba1bb201ce02aff",
}


def classify(assignment: dict, parent: dict | None, expected: list | None,
             reply: list, frames: dict) -> tuple[str, str | None]:
    slot, state, links = reply
    require(slot == assignment["slot"], "wrong slot")
    if assignment["status"] != "physical":
        require(expected is None and state == assignment["status"] and links == assignment.get("reason"),
                "nonphysical promotion")
        return state, links
    require(expected is not None, "missing lexical oracle")
    if state == "continuous":
        require(parent is None and expected == ["continuous", None, []], "continuous mismatch")
        return "continuous", None
    if state != "path":
        require(state in ("partial", "unresolved"), "unknown outcome")
        if isinstance(links, list):
            missing = [frames[i]["reason"] for i, _ in links if frames[i]["status"] != "verified"]
            require(missing, "unjustified partial header")
            return "partial", missing[0]
        return state, links
    require(parent is not None and links and links[0] == [parent["slot"], "process"], "wrong process")
    if expected[0] == "unresolved":
        return "unconfirmed", "lexical_parent"
    steps = []
    for i, (ordinal, arm) in enumerate(links):
        frame = frames[ordinal]
        require(frame["status"] == "verified", "unverified frame")
        at = frame["header"]["span"][0]
        family = frame["family"]
        if i == 0:
            require(family == "process" and parent["at"] == at, "wrong origin")
        else:
            require((family == "case" and arm in frame["labels"]) or
                    (family == "conditional" and arm in ("then", "else")) or
                    (family == "procedural_loop" and arm == "for"), "wrong arm")
            steps.append([at, arm])
    require([KEYWORDS[parent["kind"]], parent["at"], steps] == expected, "ancestry mismatch")
    return ("guarded" if steps else "process_only"), None


def block_status(outcomes: list) -> str:
    if not outcomes:
        return "empty"
    if all(state in ("guarded", "process_only") for state in outcomes):
        return "all_paths"
    return "incomplete"


def audit(reports: Path, root: Path, stem: str, snapshot: Path) -> dict:
    buf = snapshot.read_bytes()
    require(sha256(buf).hexdigest() == DETAIL[stem], "changed H21 detail")
    detail = json.loads(buf)
    design, ref, delivery, _ = panel(reports, root, stem)
    expected = all_paths(reports, root, stem)
    report = headers(design, root, ref, delivery, set(ref["instances"]))
    ids = {k: ref[k] for k in ("configuration_id", "population_sha256")}
    require(all(v[k] == val for v in (detail, report) for k, val in ids.items()), "foreign context")
    procs = keyed(detail["processes"])
    parents = {}
    for (owner, process), entry in procs.items():
        for slot in entry["writes"]:
            require((owner, slot) not in parents, "two processes")
            parents[owner, slot] = entry
    rows = keyed(r for r in delivery["items"] if r["family"] == "assignment")
    actual = keyed(report["items"])
    require(rows.keys() == actual.keys() and parents.keys() <= rows.keys()
            and expected.keys() == {k for k, w in rows.items() if w["status"] == "physical"},
            "assignment partition")

    requests, raw = defaultdict(list), {}
    for key in sorted(rows):
        owner, slot = key
        parent = parents.get(key)
        require(actual[key]["process"] == (parent["slot"] if parent else None), "parent mismatch")
        requests[owner].append(slot)
    results, seals = {}, {}
    for owner, slots in requests.items():
        reply = view(report, owner, slots)
        require(reply["instance"] == owner and [r[0] for r in reply["paths"]] == slots
                and all(reply[k] == v for k, v in ids.items()), "query mismatch")
        seals[owner] = digest(reply)
        frames = {r["slot"]: r for r in reply["frames"]}
        require(len(frames) == len(reply["frames"]), "duplicate frame")
        for frame in frames.values():
            require(frame["instance"] == owner, "foreign frame")
            if frame["status"] == "verified":
                for piece in [frame["header"], *frame["labels"].values()]:
                    idx = piece["span"][0][0]
                    file = ref["files"][idx]
                    require(reply["files"][str(idx)] == file, "source identity")
                    if idx not in raw:
                        raw[idx] = source_bytes(root, file, ref["configuration"]["files"][file]).splitlines(True)
                controls(frame, raw)
        for response in reply["paths"]:
            key = owner, response[0]
            status, reason = classify(rows[key], parents.get(key), expected.get(key), response, frames)
            results[key] = [status, reason]
    require(results.keys() == rows.keys(), "missing reply")
    blocks = []
    for (owner, process), entry in sorted(procs.items()):
        status = block_status([results[owner, slot][0] for slot in entry["writes"]])
        blocks.append([owner, process, entry["kind"], status])
    return dict(schema="control_retrieval_audit_v1", **ids, snapshot_sha256=DETAIL[stem], queries=seals,
                blocks=blocks, rows=[[*key, *results[key]] for key in sorted(results)],
                outcomes=dict(Counter(status for status, _ in results.values())))


if __name__ == "__main__":
    reports, root, stem, snapshot, target = sys.argv[1:]
    result = audit(Path(reports), Path(root).resolve(), stem, Path(snapshot))
    with Path(target).open("xb") as f:
        f.write(encode(result))
    print(stem, digest(result), result["outcomes"])
