"""Portable receipts for common parent retrieval."""
import json
from pathlib import Path
import sys

from rtlprep.offline_tokens import tokenizer
from scripts.parent_engines import measure
from scripts.parent_panel import manifest, sources
from scripts.parent_context import witnesses
from scripts.parent_oracles import oracle


def run(ranks, upstream, lib):
    enc = tokenizer(ranks)
    return {str(tag): dict(files=manifest(tag), oracle=oracle(tag),
                           trials=measure(tag, upstream, lib),
                           witnesses=witnesses(enc, sources(tag))) for tag in (0, 1)}


if __name__ == "__main__":
    print(json.dumps(run(*map(Path, sys.argv[1:])), sort_keys=True))
