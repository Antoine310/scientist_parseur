"""Run and replay the paired experiment on reserved OpenTitan RTL."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
from time import perf_counter

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.check_paired_evidence_run import RUN, calibration
from scripts.prepare_heldout_rtl_views import DATA, MODES, compact, load
from scripts.run_local_agent_pr249 import call
from scripts.run_paired_evidence_model import MODEL, REVISION, RUNTIME, WEIGHTS, response_format

SEED = 297
INPUT_CAP = 6000
OPTIONS = {"temperature": 0.0, "seed": SEED, "max_tokens": 128, "cache_prompt": False}
CONFIG = {"model": MODEL, "revision": REVISION, "weights_sha256": WEIGHTS, "runtime": RUNTIME,
          "context": 8192, "input_cap": INPUT_CAP, "options": OPTIONS}


def order(tasks):
    result = [[task["id"], mode] for task in tasks for mode in MODES]
    random.Random(SEED).shuffle(result)
    return result


def score_output(response, task, gold, visible, view_available):
    choice, = response["choices"]
    usage = response["usage"]
    require(usage["prompt_tokens_details"]["cached_tokens"] == 0 and 0 < usage["prompt_tokens"] <= INPUT_CAP
            and 0 < usage["completion_tokens"] <= OPTIONS["max_tokens"], "heldout token budget or cache")
    parsed = None
    status = "incomplete"
    if choice["finish_reason"] == "stop":
        try:
            parsed = json.loads(choice["message"]["content"])
        except (ValueError, TypeError):
            status = "invalid"
        else:
            status = "completed"
    expected_type = {"integer": int, "boolean": bool}[task["kind"]]
    if status == "completed" and not (
        isinstance(parsed, dict) and parsed.keys() == {"answer", "citations"}
        and (parsed["answer"] is None or type(parsed["answer"]) is expected_type)
        and isinstance(parsed["citations"], list) and all(isinstance(s, str) for s in parsed["citations"])
        and len(parsed["citations"]) <= 3
    ):
        status = "invalid"
    answer = parsed["answer"] if status == "completed" else None
    cites = parsed["citations"] if status == "completed" else []
    correct = gold["answer"]
    exact = status == "completed" and type(answer) is type(correct) and answer == correct
    unique, visible = set(cites), set(visible)
    invalid = sum(citation not in visible for citation in cites)
    support = (exact and correct is not None and not invalid and len(unique) == len(cites)
               and all(unique.intersection(group) for group in gold["support"]))
    return {"status": status, "answer": answer, "citations": cites, "exact": exact,
            "exact_and_supported": support, "invalid_citations": invalid,
            "answer_available": correct is not None, "view_available": view_available,
            "unsupported_answer": status == "completed" and correct is None and answer is not None,
            "assertion_on_refusal": not view_available and status == "completed" and answer is not None,
            "abstained": status == "completed" and answer is None,
            "input_tokens": usage["prompt_tokens"], "output_tokens": usage["completion_tokens"]}


def iter_trials(packets):
    tasks = load(DATA / "questions.json")["tasks"]
    receipt = load(packets / "receipt.json")
    require(receipt["questions_sha256"] == file_sha(DATA / "questions.json"), "heldout task identity")
    by_id = {row["id"]: row for row in tasks}
    for tid, mode in order(tasks):
        task = by_id[tid]
        packet = packets / tid / f"{mode}.json"
        metadata = receipt["packets"][tid][mode]
        require(file_sha(packet) == metadata["sha256"], "heldout packet identity")
        yield task, mode, packet, metadata, mode == "raw" or receipt["designs"][task["design"]]["status"] == "available"


def score(packets, campaign):
    tasks = load(DATA / "questions.json")["tasks"]
    gold = load(DATA / "gold.json")["answers"]
    require(campaign["configuration"] == CONFIG and campaign["scope"] == "paired_reserved_open_titan_rtl"
            and campaign["packet_receipt_sha256"] == file_sha(packets / "receipt.json")
            and campaign["gold_sha256"] == file_sha(DATA / "gold.json")
            and campaign["calibration_sha256"] == file_sha(RUN / "calibration-3b.json")
            and campaign["order"] == order(tasks), "heldout campaign identity")
    totals = {mode: Counter() for mode in MODES}
    by_design = {mode: {} for mode in MODES}
    observations = []
    for row, (task, mode, _, metadata, available) in zip(campaign["trials"], iter_trials(packets), strict=True):
        require((row["task"], row["mode"], row["packet_sha256"]) == (task["id"], mode, metadata["sha256"])
                and type(row["elapsed_ms"]) is int and row["elapsed_ms"] >= 0, "heldout trial identity or timing")
        result = score_output(row["response"], task, gold[task["id"]], metadata["visible_anchors"], available)
        counts = {key: int(result[key]) for key in ("exact", "exact_and_supported", "invalid_citations",
                  "answer_available", "view_available", "unsupported_answer", "assertion_on_refusal", "abstained",
                  "input_tokens", "output_tokens")}
        counts.update(trials=1, elapsed_ms=row["elapsed_ms"], completed=int(result["status"] == "completed"))
        totals[mode].update(counts)
        by_design[mode].setdefault(task["design"], Counter()).update(counts)
        observations.append({"task": task["id"], "mode": mode, **result, "elapsed_ms": row["elapsed_ms"]})
    return {"scope": "paired_reserved_open_titan_rtl_scores", "totals": totals, "by_design": by_design,
            "trials": observations}


def run(packets, out, *, port):
    require(calibration()["3b"]["qualified"], "3B model calibration gate")
    server = call(port, "props")
    require(server["build_info"] == RUNTIME and server["model_alias"] == "rtlprep-heldout"
            and server["total_slots"] == 1 and server["default_generation_settings"]["n_ctx"] == CONFIG["context"],
            "local calibrated runtime identity")
    # The server is launched only after SHA-256 verification in its own
    # filesystem namespace. The weights never enter the prompt or outputs.
    tasks = load(DATA / "questions.json")["tasks"]
    campaign = {"scope": "paired_reserved_open_titan_rtl", "configuration": CONFIG,
                "packet_receipt_sha256": file_sha(packets / "receipt.json"),
                "gold_sha256": file_sha(DATA / "gold.json"),
                "calibration_sha256": file_sha(RUN / "calibration-3b.json"),
                "order": order(tasks), "trials": []}
    out.mkdir(parents=True)
    file = out / "campaign.json"
    for task, mode, packet, meta, _ in iter_trials(packets):
        start = perf_counter()
        response = call(port, "v1/chat/completions", {
            "model": server["model_alias"], **load(packet), **OPTIONS, "response_format": response_format(task["kind"]),
        })
        elapsed = round(1000 * (perf_counter() - start))
        campaign["trials"].append({"task": task["id"], "mode": mode, "packet_sha256": meta["sha256"],
                                   "elapsed_ms": elapsed, "response": response})
        partial = file.with_suffix(".tmp")
        partial.write_text(compact(campaign) + "\n")
        partial.replace(file)
        print(task["id"], mode, response["usage"]["prompt_tokens"], response["choices"][0]["finish_reason"], flush=True)
    return score(packets, campaign)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packets", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    kind = parser.add_mutually_exclusive_group(required=True)
    kind.add_argument("--port", type=int)
    kind.add_argument("--campaign", type=Path)
    args = parser.parse_args()
    if args.port:
        result = run(args.packets, args.out, port=args.port)
        output = args.out / "scores.json"
    else:
        result = score(args.packets, load(args.campaign))
        output = args.out
    with output.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
