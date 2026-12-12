"""Classify citation and support failures in the two published model pilots."""
import argparse
from collections import Counter
import json
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.prepare_evidence_representation_tasks import questions as memory_questions
from scripts.prepare_opentitan_arbiter_tasks import ROOT
from scripts.score_evidence_representation_tasks import ANSWERS as MEMORY_ANSWERS
from scripts.score_opentitan_arbiter_tasks import ANSWERS as OT_ANSWERS, CITATION, evaluate_citations
from scripts.select_evidence_task_context import load_case

RUN279 = ROOT / "benchmarks/runs/evidence-representation-pr279/paired-trials.json"
RUN282 = ROOT / "benchmarks/runs/opentitan-rtl-pr282/campaign.json"
PINS = {
    RUN279: "efc9a26ebd850786184f9c6bf391b6ab8d9775e8cd415458b7ae0214c0dc06cb",
    RUN282: "e89cad858813855fac94eaf3f8535c2ad27e4dbf1d315a0b6f984e53782bd6a2",
}


def ident_status(value, visible):
    if value in visible:
        return "present"
    if any(value.startswith(key + separator) for key in visible for separator in (":", "#")):
        return "decorated_id"
    return "absent_id"


def line_status(value, visible):
    found = CITATION.fullmatch(value)
    if found is None:
        return "malformed_locator"
    return "present" if int(found[2]) in visible.get(found[1], []) else "absent_line"


def row(task, mode, value, citations, wanted, statuses, support):
    exact = type(value) is type(wanted) and value == wanted
    return {
        "question": task, "mode": mode, "exact": exact, "answerable": wanted is not None,
        "affirmed_without_information": wanted is None and value is not None,
        "complete_support": support, "exact_and_supported": exact and support,
        "citations": [{"value": c, "status": s} for c, s in zip(citations, statuses, strict=True)],
    }


def diagnose(receipt):
    for path, digest in PINS.items():
        require(file_sha(path) == digest, "diagnostic source trial SHA256")
    trials = json.loads(RUN279.read_bytes())["submission"]["runs"]
    targets = json.loads(MEMORY_ANSWERS.read_bytes())["answers"]
    ids = {q["id"]: {r["id"] for r in load_case(q["case"])[3]["items"]} for q in memory_questions()}
    memory = []
    for trial in trials:
        task, mode = trial["question"], trial["format"]
        require(trial["status"] == "completed", "unexpected archived run status")
        citations = trial["citations"]
        want = targets[task]
        memory.append(row(task, mode, trial["answer"], citations, want["answer"],
                          [ident_status(c, ids[task]) for c in citations],
                          set(citations) == set(want["citations"])))

    targets = json.loads(OT_ANSWERS.read_bytes())["answers"]
    ot = []
    campaign = json.loads(RUN282.read_bytes())
    require(file_sha(receipt) == campaign["packet_receipt_sha256"], "OpenTitan diagnostic packet receipt")
    visible = json.loads(receipt.read_bytes())
    for trial in campaign["trials"]:
        task, mode = trial["question"], trial["mode"]
        response, = trial["response"]["choices"]
        require(response["finish_reason"] == "stop", "unexpected archived OpenTitan outcome")
        decoded = json.loads(response["message"]["content"])
        citations = decoded["citations"]
        if mode == "evidence":
            statuses = [ident_status(c, visible["evidence_ids"]) for c in citations]
            want = targets[task]["evidence"]
        else:
            statuses = [line_status(c, visible["visible_lines"][mode]) for c in citations]
            want = targets[task]["rtl"]
        _, full_support = evaluate_citations(citations, want, mode, visible)
        ot.append(row(task, mode, decoded["answer"], citations, want["answer"], statuses, full_support))

    require((len(memory), len(ot)) == (24, 21), "diagnostic trial populations")
    results = {}
    for key, rows in (("pr279", memory), ("pr282", ot)):
        results[key] = {"trials": len(rows),
                        "citation_statuses": dict(Counter(c["status"] for r in rows for c in r["citations"])),
                        "no_citations": sum(not r["citations"] for r in rows),
                        "answerable_exact_without_support": sum(r["answerable"] and r["exact"] and not r["complete_support"] for r in rows),
                        "affirmed_without_information": sum(r["affirmed_without_information"] for r in rows),
                        "exact_and_supported": sum(r["exact_and_supported"] for r in rows),
                        "rows": rows}
    return {"scope": "retrospective_diagnostics_frozen_scores", "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--opentitan-receipt", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = diagnose(args.opentitan_receipt)
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
