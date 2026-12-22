"""Standalone worker for the pinned third-party package. No answer sheet."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def requirements(path):
    import tomllib
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != "a64906fd1ba0994c113ab49110565b556d6146bc0cee2793fda721aae21b8206":
        raise ValueError("foreign uv.lock")
    wanted = {"click", "networkx", "tree-sitter", "tree-sitter-c", "tree-sitter-cpp",
              "tree-sitter-vhdl", "tree-sitter-systemverilog", "tree-sitter-python"}
    for pkg in tomllib.loads(raw.decode())["package"]:
        if pkg["name"] in wanted:
            if pkg["name"] == "networkx" and pkg["version"] != "3.6.1":
                continue
            wanted.remove(pkg["name"])
            print(pkg["name"]+"=="+pkg["version"], *["--hash="+w["hash"] for w in pkg["wheels"]])
    if wanted:
        raise ValueError("incomplete dependencies")


def main(action, root):
    from hdl_kgraph.pipeline import default_db_path, run_build
    from hdl_kgraph.bench.corpus import load_corpus
    from hdl_kgraph.storage.query import GraphQuery

    if action == "build":
        run_build(root)
        return
    db = default_db_path(root)
    corpus = load_corpus(db)
    if action not in ("read", "graph") or corpus.missing:
        raise ValueError("incomplete corpus")
    query = GraphQuery(db)
    files = {f.relpath: sha256(f.path.read_bytes()).hexdigest() for f in corpus.files}
    rows = {Path(f).stem: query.who_instantiates(Path(f).stem, 500, 0) for f in files}
    result = dict(files=files, rows=rows)
    if action == "graph":
        from hdl_kgraph.storage.sqlite_store import SqliteStore
        from hdl_kgraph.graph.summary import jsonable

        store = SqliteStore(db)
        graph, _, _ = store.load()
        result["graph"] = jsonable(dict(
            nodes=list(graph.nodes(data=True)), edges=list(graph.edges(keys=True, data=True)),
            warnings=store.load_file_warnings(), errors=store.load_file_errors()))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    if sys.argv[1] == "requirements":
        requirements(Path(sys.argv[2]))
    else:
        main(sys.argv[1], Path(sys.argv[2]))
