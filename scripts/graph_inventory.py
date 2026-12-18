"""Static schema inventory. No third-party module execution."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require

PINS = {
    "schema.py": "e77ab1b71465a3917302f908fa1f4619504acdfd742c36ff02089aa59f94c998",
    "storage/query.py": "445f660138e4cc0af203d9a92ce67801163c9150cc7f3b541d24207774f7bcec",
    "storage/sqlite_store.py": "a6eb06e499661a0cf47ece8a90518d27cd9b0e04de5aca38795c5096a1896613",
    "pipeline.py": "a35f2783397a87e95073f36d2574516d9a39206e05edaa58d5ead915aadacdc7",
}


def declarations(raw: bytes) -> dict:
    result = {}
    for cls in ast.parse(raw).body:
        if not isinstance(cls, ast.ClassDef):
            continue
        rows = {}
        for node in cls.body:
            if isinstance(node, ast.Assign) and cls.name in ("NodeKind", "EdgeKind", "Language"):
                value = ast.literal_eval(node.value)
                require(isinstance(value, str) and value not in rows, "enum drift")
                rows[value] = node.lineno
            if isinstance(node, ast.AnnAssign) and cls.name in ("Node", "Edge"):
                rows[node.target.id] = node.lineno
            if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
                rows[node.name] = node.lineno
        if rows:
            result[cls.name] = rows
    return result


def inventory(root: Path) -> dict:
    result = {}
    for name, pin in PINS.items():
        raw = (root/"src/hdl_kgraph"/name).read_bytes()
        require(sha256(raw).hexdigest() == pin, "upstream drift")
        result[name] = dict(sha256=pin, classes=declarations(raw))
    return result


if __name__ == "__main__":
    print(json.dumps(inventory(Path(sys.argv[1])), sort_keys=True))
