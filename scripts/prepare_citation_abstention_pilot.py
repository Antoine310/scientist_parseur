"""Prepare the four orthogonal citation and abstention conditions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import load_catalog, require
from scripts.run_evidence_representation_pilot import ROOT, compact

SPEC = ROOT / "benchmarks/citation_abstention_questions.json"
SPEC_SHA = "18752fd2c1af317f8ed82e4a8bbe5fa9172e7eca798d3a990d596f4672e45425"
CATALOGS = {
    "opentitan-arbiters-pr280.json": "a582276879e2937e626001f1d6fb43b6cc7a139d4c2ceb6697b9b3c0a46a6451",
    "shared-cpu-memory-pr268.json": "80c7d70f2465e4a22d5c1b19956e2be41bc4c9ae0205970f90c01766007f9df9",
    "external-rtl-pr253.json": "5d260d83c682a9412a34a1c708c495532404c4a25a3a9c96af73db8787a25875",
}
MODES = {"free": (False, False), "constrained": (True, False),
         "guided": (False, True), "constrained_guided": (True, True)}
SYSTEM = (
    "Use only facts in the context. Give an integer answer and cite the exact supporting evidence IDs. "
    "When the information is insufficient, return null with an empty citation list."
)
GUIDANCE = (
    " Before giving an answer, check that the cited facts cover the requested design, configuration, "
    "and quantity or event. A simulation, proof, and witness each support only what their scope states. "
    "If the necessary quantity or event is outside that scope or absent, return null."
)


def questions():
    require(file_sha(SPEC) == SPEC_SHA, "factorial question SHA256")
    return json.loads(SPEC.read_bytes())["questions"]


def schema(ids, constrained):
    citation = {"type": "string"}
    if constrained:
        citation["enum"] = ids
    return {"type": "json_schema", "json_schema": {
        "name": "answer", "strict": True,
        "schema": {"type": "object", "properties": {
            "answer": {"type": ["integer", "null"]},
            "citations": {"type": "array", "items": citation, "maxItems": 3},
        }, "required": ["answer", "citations"], "additionalProperties": False},
    }}


def prepare(out):
    index = {}
    for name, pin in CATALOGS.items():
        catalog, digest = load_catalog(ROOT / "evidence" / name)
        require(digest == pin, "factorial catalog SHA256")
        for item in catalog["items"]:
            require(item["id"] not in index, "repeated catalog item")
            index[item["id"]] = (name, item)
    files, bindings = {}, {}
    for task in questions():
        key, ids = task["id"], task["context"]
        require(2 <= len(ids) <= 3 and len(set(ids)) == len(ids), "factorial context population")
        evidence = [{k: v for k, v in index[ident][1].items() if k != "provenance"} for ident in ids]
        context = compact({"items": evidence})
        user = task["question"] + "\n\nContext\n" + context
        links = {ident: {"catalog": index[ident][0], **index[ident][1]["provenance"]} for ident in ids}
        row = {"context_sha256": sha256(context.encode()).hexdigest(), "ids": ids, "sources": links, "packets": {}}
        bindings[key] = row
        for mode, (bounded, guided) in MODES.items():
            body = {"messages": [
                {"role": "system", "content": SYSTEM + (GUIDANCE if guided else "")},
                {"role": "user", "content": user},
            ], "response_format": schema(ids, bounded)}
            raw = (json.dumps(body, ensure_ascii=False, indent=2) + "\n").encode()
            files[(key, mode)] = raw
            row["packets"][mode] = sha256(raw).hexdigest()
    out.mkdir(parents=True)
    for (key, mode), raw in files.items():
        (out / key).mkdir(exist_ok=True)
        (out / key / f"{mode}.json").write_bytes(raw)
    result = {"scope": "public_citation_abstention_factorial", "questions_sha256": SPEC_SHA,
              "catalogs": CATALOGS, "design": {mode: {"constrained": a, "guided": b} for mode, (a, b) in MODES.items()},
              "questions": bindings}
    (out / "receipt.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.out)


if __name__ == "__main__":
    main()
