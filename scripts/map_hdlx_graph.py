"""Static source map for HDLxGraph. Never evaluate external Python, Scala or Cypher."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from scripts.audit_hdlx_inputs import pinned

REVISION = "f32c6ae1ec3edddb539caa16cd48e4bd085f4d69"
BASE = "graph_storage/netlist2neo4j/"
FILES = ["rag/neo4j_rag.py", "hdlsearch/run_benchmark.py", BASE+"scripts/extract_dfg.py",
         *[BASE+"src/"+k+".scala" for k in ("ASTModels", "DFGModels", "Main", "Alignment",
                                            "Neo4jImporter", "DFGExtractor")]]
PIN = "dbe0724c4a25150fdd0154957c8dba36c858eb307d481bc376e4e6b039d4cdd7"


def functions(raw, names):
    found = {}
    for fn in ast.walk(ast.parse(raw)):
        if not isinstance(fn, ast.FunctionDef) or fn.name not in names:
            continue
        require(fn.name not in found, "ambiguous method")
        args = fn.args.args
        defaults = {k.arg: ast.literal_eval(v) for k, v in
                    zip(args[len(args)-len(fn.args.defaults):], fn.args.defaults, strict=True)}
        found[fn.name] = dict(lines=[fn.lineno, fn.end_lineno], defaults=defaults)
    require(set(found) == set(names), "missing method")
    return found


def inspect(root):
    data = {k: (root/k).read_bytes() for k in FILES}
    hashes = {k: sha256(v).hexdigest() for k, v in data.items()}
    require(sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest() == PIN, "source drift")
    inputs = pinned(root)
    rag = functions(data[FILES[0]], {"search_ast", "search_dfg", "_parse_ast_query",
                                     "_get_upstream_nodes", "_build_upstream_tree", "_get_anchor"})
    extract = functions(data[FILES[2]], {"build_dfg", "collect_identifiers", "normalize_name"})
    anchors = {}
    for key, raw in data.items():
        anchors[key] = {token: [i for i, line in enumerate(raw.decode().splitlines(), 1)
                                if token in line] for token in (
            "DFG_FLOW", "ANCHOR_BLOCK", "REFERS_AST_SIGNAL", "has_block", "uses_signal",
            "DFGExtractor.extractFromVerilog", "ASSIGN_RE.match", "tok != lhs",
            "pair_score", "gds.similarity.cosine") if token in raw.decode()}
    return dict(revision=REVISION, files=hashes, rag=rag, extraction=extract, anchors=anchors,
                inputs=inputs["levels"], mode="static_source_only")


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1])), sort_keys=True))
