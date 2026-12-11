"""Produce paired context and question packets without evaluator annotations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.run_evidence_representation_pilot import CASES, ROOT, pilot

QUESTIONS = ROOT / "benchmarks/evidence_representation_questions.json"
QUESTIONS_SHA = "c42f0b0dfca4f3bf2df8f88c6757d8c5b33538cd71a5b54bc646e21487ab2683"
FORMATS = {"flat": "flat.json", "grouped_json": "grouped.json", "grouped_text": "grouped.txt"}
SYSTEM = (
    "Use only the supplied context. Return a JSON object with answer and citations. "
    "Citations must be a list of supporting evidence item IDs. "
    "If the information is insufficient, use null and an empty citation list."
)


def questions():
    require(file_sha(QUESTIONS) == QUESTIONS_SHA, "paired question manifest SHA256")
    return json.loads(QUESTIONS.read_bytes())["questions"]


def user_message(question, context):
    expected = {"integer": "an integer", "boolean": "a boolean"}[question["kind"]]
    return f"{question['question']}\nReturn {expected} or null as the answer.\n\nContext\n{context}"


def prepare(context_root, out):
    cases = questions()
    expected_sources = json.loads((context_root / "comparison.json").read_bytes())["cases"]
    require(expected_sources.keys() == CASES.keys(), "paired context populations")
    payloads, bindings = {}, {}
    for question in cases:
        key, case = question["id"], question["case"]
        bindings[key] = {"case": case, "packets": {}}
        for mode, name in FORMATS.items():
            raw = (context_root / case / name).read_bytes()
            digest = sha256(raw).hexdigest()
            require(digest == expected_sources[case]["formats"][name]["sha256"], "paired context SHA256")
            packet = {"messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": user_message(question, raw.decode("utf-8"))},
            ]}
            data = (json.dumps(packet, ensure_ascii=False, indent=2) + "\n").encode()
            filename = f"{key}/{mode}.json"
            payloads[filename] = data
            bindings[key]["packets"][mode] = {
                "file": filename, "sha256": sha256(data).hexdigest(), "context_sha256": digest,
                "context_bytes": len(raw), "user_bytes": len(packet["messages"][1]["content"].encode()),
            }

    out.mkdir(parents=True)
    for filename, data in payloads.items():
        path = out / filename
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
    result = {"scope": "public_paired_development_tasks", "questions_sha256": QUESTIONS_SHA, "questions": bindings}
    (out / "receipt.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    require(not args.out.exists(), "use a new paired task output directory")
    pilot(args.out / "contexts")
    prepare(args.out / "contexts", args.out / "packets")


if __name__ == "__main__":
    main()
