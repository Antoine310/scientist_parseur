"""Hand transcription for o8fg. No queries against either system under test."""
import re
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from rtlprep.native_ledger import require
from scripts.parent_panel import sources

# Parent type, child type, instance relative to the parent, source line, active TAG.
SITES = (
    ("fabric", "pair_lane", "a", 2, None),
    ("fabric", "pair_lane", "b", 3, None),
    ("fabric", "macro_lane", "c", 4, None),
    ("fabric", "selector", "s", 5, None),
    ("fabric", "status_bank", "bank", 6, None),
    ("fabric", "bypass", "fixed_path", 7, None),
    ("pair_lane", "bit_cell", "head", 3, None),
    ("pair_lane", "bit_cell", "tail", 4, None),
    ("macro_lane", "bit_cell", "hidden", 3, None),
    ("status_bank", "bit_cell", "status", 3, None),
    ("selector", "marker", "tagged_path.chosen", 3, 1),
    ("selector", "bypass", "direct_path.pass", 5, 0),
)


def oracle(tag):
    files = sources(tag)
    names = {Path(f).stem for f in files}
    parents = {mode: {name: set() for name in sorted(names)} for mode in ("syntax", "active")}
    for owner, target, label, line, enabled in SITES:
        text = files[owner+".sv"].decode().splitlines()[line-1]
        require(target in text and label.split(".")[-1] in text, "site drift")
        parents["syntax"][target].add(owner)
        if enabled in (None, tag):
            parents["active"][target].add(owner)
    paths = {"fabric": "fabric"}
    for owner, target, label, _, enabled in SITES:
        if enabled in (None, tag):
            for path, module in list(paths.items()):
                if module == owner:
                    paths[path+"."+label] = target
    require(len(paths) == 14, "hierarchy")
    return dict(paths=paths, sites=SITES, **{
        mode: {k: sorted(v) for k, v in rows.items()} for mode, rows in parents.items()})


def scopes(text):
    """Icarus VVP scope records, retaining generate labels but only counting modules."""
    names, modules = {}, {}
    for line in text.splitlines():
        match = re.match(r'^(S_\w+) \.scope (module|generate), "([^"]+)" "([^"]+)" (.*);$', line)
        if not match:
            continue
        key, kind, label, module, tail = match.groups()
        parent = re.search(r', (S_\w+)$', tail)
        path = names[parent[1]]+"."+label if parent else label
        require(key not in names and path not in names.values(), "duplicate scope")
        names[key] = path
        if kind == "module":
            modules[path] = module
    return modules


def verify_icarus(tag):
    with TemporaryDirectory() as tmp:
        files = sources(tag)
        for name, buf in files.items():
            (Path(tmp)/name).write_bytes(buf)
        subprocess.run(["iverilog", "-g2012", "-s", "fabric", "-o", "panel.vvp", *files],
                       cwd=tmp, timeout=30, check=True)
        actual = scopes((Path(tmp)/"panel.vvp").read_text())
        require(actual == oracle(tag)["paths"], "Icarus hierarchy drift")
        edges = set()
        for path, child in actual.items():
            owner = path.rpartition(".")[0]
            while owner and owner not in actual:
                owner = owner.rpartition(".")[0]
            if owner:
                edges.add((actual[owner], child))
        require(edges == {(p, t) for t, ps in oracle(tag)["active"].items() for p in ps},
                "Icarus edge drift")


if __name__ == "__main__":
    for tag in (0, 1):
        verify_icarus(tag)
