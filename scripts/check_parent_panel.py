"""Portable receipts for common parent retrieval."""
import json

from scripts.parent_panel import manifest
from scripts.parent_oracles import oracle


def run():
    return {str(tag): dict(files=manifest(tag), oracle=oracle(tag)) for tag in (0, 1)}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
