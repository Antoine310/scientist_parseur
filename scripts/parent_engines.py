"""Build both systems from clean materializations. Separate query and build time."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from rtlprep.inverse_hierarchy import instances_of
from rtlprep.native_ledger import require
from scripts.parent_panel import manifest, sources
from scripts.parent_context import targets


def project(engine, response):
    if engine == "rtlprep":
        require(response["next_offset"] is None and response["offset"] == 0
                and response["known"] == response["returned"] == len(response["items"]), "page")
        return sorted({row["parent_module"] for row in response["items"] if row["parent"] is not None})
    require(engine == "kgraph" and response["truncated"] is False and response["offset"] == 0
            and response["count"] == response["total"] == len(response["items"]), "page")
    owners = set()
    for row in response["items"]:
        name, sep, label = row["qualified_name"].rpartition(".")
        require(name and sep and label, "owner")
        owners.add(name)
    return sorted(owners)


def execute(engine, tag, upstream, lib, *, graph=False):
    files = sources(tag)
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        root = base/"rtl"
        root.mkdir()
        for name, buf in files.items():
            (root/name).write_bytes(buf)
        if engine == "rtlprep":
            design = dict(top="fabric", sources=list(files), include_dirs=[], defines=[])
            (root/"design.json").write_text(json.dumps(design))
            command = [sys.executable, "-m", "rtlprep", "deps" if graph else "index", "design.json", "--out", "../out"]
            options = dict(cwd=root, env=dict(os.environ, PYTHONPATH=str(Path.cwd())))
        else:
            require(engine == "kgraph", "engine")
            worker = Path(__file__).with_name("parent_kgraph.py").resolve()
            command = [sys.executable, "-B", "-S", worker, "build", root]
            path = os.pathsep.join(map(str, (lib.resolve(), upstream.resolve()/"src")))
            options = dict(cwd=tmp, env=dict(PATH="/usr/bin:/bin", HOME=tmp,
                                            PYTHONPATH=path, PYTHONHASHSEED="0"))
        start = perf_counter_ns()
        subprocess.run(command, timeout=30, check=True, stdout=subprocess.PIPE, **options)
        elapsed = perf_counter_ns()-start
        if engine == "rtlprep":
            index = json.loads((base/"out/rtl_index.json").read_bytes())
            rows = {name: instances_of(index, name) for name in targets(files)}
            fingerprint = sha256(b"fabric")
            for name, buf in files.items():
                fingerprint.update(str(root/name).encode())
                fingerprint.update(buf)
            require({r["source_fingerprint"] for r in rows.values()} == {fingerprint.hexdigest()}
                    and len({r["snapshot_sha256"] for r in rows.values()}) == 1, "snapshot drift")
        else:
            command[-2] = "graph" if graph else "read"
            doc = json.loads(subprocess.check_output(command, timeout=30, **options))
            require(doc["files"] == manifest(tag), "graph inputs")
            rows = doc["rows"]
        require({p.name: sha256(p.read_bytes()).hexdigest() for p in root.glob("*.sv")}
                == manifest(tag) and sorted(rows) == targets(files), "input drift")
        if graph:
            if engine == "kgraph":
                return doc["graph"]
            deps = json.loads((base/"out/rtl_dependencies.json").read_bytes())
            require(deps["source_fingerprint"] == fingerprint.hexdigest(), "dependency drift")
            return dict(index=index, graph=deps)
        return rows, elapsed


def stable(rows):
    """Compare runs without assuming identical absolute working directories."""
    return {k: {f: v for f, v in r.items() if f not in ("snapshot_sha256", "source_fingerprint")}
            for k, r in rows.items()}


def measure(tag, upstream, lib, repeats=1):
    trials = {"rtlprep": [], "kgraph": []}
    for attempt in range(repeats):
        order = list(trials)
        if (tag+attempt) % 2:
            order.reverse()
        for engine in order:
            rows, elapsed = execute(engine, tag, upstream, lib)
            if trials[engine]:
                require(stable(rows) == stable(trials[engine][0]["rows"]), "answer drift")
            predictions = {k: project(engine, r) for k, r in rows.items()}
            trials[engine].append(dict(build_ns=elapsed, rows=rows, parents=predictions))
    return trials
