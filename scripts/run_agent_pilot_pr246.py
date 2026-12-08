"""Prepare and score an offline paired agent pilot on a pinned held-out RTL block."""
import argparse
import asyncio
import json
from pathlib import Path
import random
import re
import sys

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import fields, require, text
from scripts.run_cva6_compressed_decoder import PINNED_SOURCES, UPSTREAM_COMMIT, run_probe

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "benchmarks/agent_pilot_pr246.json"
CATALOG = ROOT / "evidence/cva6-decoder-heldout.json"
RAW = "core/compressed_decoder.sv"
VARIANTS = ("raw", "indexed", "mcp")
CITATION_KINDS = {"raw": {"rtl"}, "indexed": {"rtl", "index"}, "mcp": {"rtl", "index", "mcp"}}
INSTRUCTIONS = (
    "Use the supplied sources only. Reply to each question with a JSON object with answer and citations. "
    "Answer with the requested scalar or null to abstain. Provide exact citation IDs from the evidence "
    "available to you, one or more for a sourced answer. For RTL use the supplied citation syntax "
    "and give a concise line range that supports the answer. Cite a source only if it supports the answer."
)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


async def mcp_packet():
    from mcp import Client, StdioServerParameters

    params = StdioServerParameters(command=sys.executable, args=[
        "-m", "rtlprep", "mcp", "--evidence-catalog", str(CATALOG),
    ])
    async with Client(params) as client:
        response = await client.call_tool(
            "rtl_evidence_catalog", {"design": "CVA6", "item_id": "cva6.decoder.compressed-oracle"},
        )
        require(not response.is_error, "MCP catalog query")
        row, = response.structured_content["items"]
        require(response.structured_content["catalog_sha256"] == file_sha(CATALOG)
                and row["subject"]["revision"] == UPSTREAM_COMMIT, "MCP snapshot identity")
        return {"citation_id": f"mcp:{row['id']}", "result": row}


def packets(spec, source, index, evidence, *, seed, input_tokens, output_tokens):
    questions = [{"id": q["id"], "question": q["question"]} for q in spec["questions"]]
    random.Random(seed).shuffle(questions)
    common = {
        "instructions": INSTRUCTIONS, "questions": questions, "corpus": spec["corpus"],
        "rtl_revision": UPSTREAM_COMMIT, "input_token_cap": input_tokens, "output_token_cap": output_tokens,
    }
    return {
        variant: dict(common, evidence=[source, *additions])
        for variant, additions in zip(VARIANTS, ([], [index], [index, evidence]), strict=True)
    }


def prepare(source_root, out, *, seed, input_tokens, output_tokens):
    require(input_tokens > 0 and output_tokens > 0, "positive token caps required")
    require(not out.exists(), "new output directory required")
    require(not out.resolve().is_relative_to(source_root.resolve()), "output must be outside pinned source root")
    out.mkdir(parents=True)
    report = run_probe(source_root, out / "eda")
    raw = (source_root / RAW).read_text(encoding="utf-8").splitlines()
    source = {
        "path": RAW, "git_blob_sha1": dict(PINNED_SOURCES)[RAW],
        "citation_syntax": f"rtl:{RAW}:<first-line>-<last-line>",
        "lines": [f"{number}: {line}" for number, line in enumerate(raw, 1)],
    }
    index = {
        "citation_id": "index:decoder-ports", "ports": report["ports"],
        "slang": report["slang"], "configuration": report["configuration"],
    }
    case = packets(load(PILOT), source, index, asyncio.run(mcp_packet()), seed=seed,
                   input_tokens=input_tokens, output_tokens=output_tokens)
    for variant, packet in case.items():
        dump(out / f"{variant}.json", packet)
    dump(out / "receipt.json", {
        "question_manifest_sha256": file_sha(PILOT), "seed": seed,
        "packets": {mode: file_sha(out / (mode + ".json")) for mode in VARIANTS},
        "input_token_cap": input_tokens, "output_token_cap": output_tokens,
    })


def supports_citation(citation, allowed):
    if citation in allowed:
        return True
    rtl_pattern = r"rtl:(.+):([1-9][0-9]{0,2})-([1-9][0-9]{0,2})"
    observed = re.fullmatch(rtl_pattern, citation)
    if observed is None:
        return False
    path, first, last = observed.group(1), int(observed.group(2)), int(observed.group(3))
    if not first <= last <= 948 or last - first >= 30:
        return False
    for target in allowed:
        wanted = re.fullmatch(rtl_pattern, target)
        if wanted is not None and wanted.group(1) == path:
            start, end = map(int, wanted.group(2, 3))
            if first <= start <= end <= last:
                return True
    return False


def score(questions, receipt, submissions):
    ids = {q["id"] for q in questions}
    require(submissions.keys() == set(VARIANTS), "all three variants required")
    scores = {}
    identities = set()
    for variant, run in submissions.items():
        require(fields(run, "model parameters_sha256 packet_sha256 input_tokens output_tokens answers"),
                "run metadata")
        require(text(run["model"], 256) and text(run["parameters_sha256"], 64)
                and len(run["parameters_sha256"]) == 64
                and all(c in "0123456789abcdef" for c in run["parameters_sha256"]), "model identity")
        identities.add((run["model"], run["parameters_sha256"]))
        require(run["packet_sha256"] == receipt["packets"][variant], "packet provenance")
        for token_field, cap_field in (("input_tokens", "input_token_cap"), ("output_tokens", "output_token_cap")):
            require(type(run[token_field]) is int and 0 < run[token_field] <= receipt[cap_field],
                    f"token budget violated in {variant}")
        answers = run["answers"]
        require(isinstance(answers, dict) and answers.keys() == ids, f"exact question IDs in {variant}")
        per_question = {}
        for question in questions:
            key = question["id"]
            answer = answers[key]
            require(fields(answer, "answer citations"), f"answer and citations required on {key}")
            value, citations = answer["answer"], answer["citations"]
            require(type(value) in {int, bool, type(None)} and isinstance(citations, list)
                    and all(text(c, 512) for c in citations), f"invalid answer on {key}")
            allowed = [
                code for code in question["citations"]
                if code.split(":", 1)[0] in CITATION_KINDS[variant]
            ]
            expected = question["expected"]
            exact = type(value) is type(expected) and value == expected
            per_question[key] = {
                "exact": exact,
                "abstained": value is None,
                "controlled_abstention": value is None and expected is None,
                "verifiably_cited": exact and value is not None and bool(citations)
                and all(supports_citation(citation, allowed) for citation in citations),
                "causal_overclaim": question["causal_overclaim"] and value is True,
            }
        scores[variant] = {
            "questions": per_question,
            "counts": {name: sum(row[name] for row in per_question.values())
                       for name in next(iter(per_question.values()))},
        }
    require(len(identities) == 1, "same model revision and parameters required across conditions")
    return scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--source-root", required=True, type=Path)
    prep.add_argument("--out", required=True, type=Path)
    prep.add_argument("--seed", type=int, default=246)
    prep.add_argument("--input-token-cap", type=int, default=32768)
    prep.add_argument("--output-token-cap", type=int, default=2048)
    evaluate = sub.add_parser("score")
    evaluate.add_argument("--packets", required=True, type=Path)
    evaluate.add_argument("--submissions", required=True, type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.source_root, args.out, seed=args.seed, input_tokens=args.input_token_cap,
                output_tokens=args.output_token_cap)
        return
    receipt = load(args.packets / "receipt.json")
    require(receipt["question_manifest_sha256"] == file_sha(PILOT), "question manifest changed")
    for mode in VARIANTS:
        require(receipt["packets"][mode] == file_sha(args.packets / (mode + ".json")), "packet changed")
    result = score(load(PILOT)["questions"], receipt,
                   {mode: load(args.submissions / (mode + ".json")) for mode in VARIANTS})
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
