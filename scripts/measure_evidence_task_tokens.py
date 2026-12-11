"""Count context and message-content tokens with two pinned tokenizer files."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path

from rtlprep.census_query import file_sha
from rtlprep.evidence_catalog import require
from scripts.prepare_evidence_representation_tasks import FORMATS, QUESTIONS_SHA, questions, user_message

TOKENIZERS = {
    "qwen": (
        "Qwen/Qwen2.5-Coder-1.5B-Instruct", "2e1fd397ee46e1388853d2af2c993145b0f1098a",
        "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539",
    ),
    "tinyllama": (
        "TinyLlama/TinyLlama-1.1B-Chat-v1.0", "fe8a4ea1ffedaf415f4da2f062534de366a451e6",
        "bcd04f0eadf90287bd26e1a183ac487d8a141b09b06aecb7725bbdd343640f2e",
    ),
}
LIBRARY = "0.22.1"


def measure(task_root, sources):
    from tokenizers import Tokenizer

    require(version("tokenizers") == LIBRARY, "exact tokenizer library version")
    receipt = json.loads((task_root / "packets/receipt.json").read_bytes())
    require(receipt["questions_sha256"] == QUESTIONS_SHA, "token measurement task inventory")
    result = {}
    for key, (repo, revision, digest) in TOKENIZERS.items():
        path = sources / f"{key}.json"
        require(file_sha(path) == digest, f"{key} tokenizer SHA256")
        tokenizer = Tokenizer.from_file(str(path))

        require(not tokenizer.truncation and not tokenizer.padding, "tokenizer silently changed the budget")

        def count(s):
            return len(tokenizer.encode(s, add_special_tokens=False).ids)

        contexts = {}
        packets = {}
        for task in questions():
            question = task["id"]
            contexts.setdefault(task["case"], {})
            packets[question] = {}
            for mode, name in FORMATS.items():
                source = task_root / "contexts" / task["case"] / name
                packet = task_root / "packets" / question / f"{mode}.json"
                issued = receipt["questions"][question]["packets"][mode]
                require(file_sha(source) == issued["context_sha256"] and file_sha(packet) == issued["sha256"],
                        "token measurement packet SHA256")
                raw = source.read_text()
                system, user = json.loads(packet.read_bytes())["messages"]
                require(user["content"] == user_message(task, raw), "message and source context differ")
                contexts[task["case"]][mode] = count(raw)
                packets[question][mode] = count(system["content"]) + count(user["content"])
        result[key] = {"repository": repo, "revision": revision, "tokenizer_sha256": digest,
                       "contexts": contexts, "message_content": packets}
    return {"scope": "token_counts_without_chat_template_or_special_tokens",
            "library": f"tokenizers {LIBRARY}", "tokenizers": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("tasks", "tokenizers", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    result = measure(args.tasks, args.tokenizers)
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
