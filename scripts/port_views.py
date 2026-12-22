"""Generate experimental port views from the frozen F9 panel."""
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.representation import digest, project, render
from scripts.export_graph_panel import validate
from scripts.graph_bindings import internal
from scripts.parent_panel import sources


def panel(row, tag, precise=True):
    validate(row, tag)
    files = sources(tag)
    design = row["rtlprep"]
    index = {x["path"]: x for x in design["index"]["instances"]}
    records = []
    for path, _, _, module, port, signal, actual in internal(design, tag):
        loc = index[path]["source"]
        file, line = loc["file"], loc["line"]
        records.append(dict(instance=path, parent=index[path]["parent"], module=module,
                            port=port, direction="Out" if port == "q" else "In",
                            signal=signal, selection=(actual[len(signal):] or None) if precise else None, refusal=None,
                            source=[file, line, loc["column"]],
                            excerpt=files[file].decode().splitlines()[line-1]))
    scope = dict(profile=tag, top="fabric", manifest=digest(row["files"]), level="selected" if precise else "base")
    return project(scope, records)


def export(doc, modes):
    return dict(sha256=digest(doc), count=len(doc["records"]),
                views={mode: render(doc, mode).decode() for mode in modes})


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_bytes())
    require(set(data) == {"0", "1"}, "panel population")
    print(json.dumps({k: export(panel(v, int(k), sys.argv[2:] != ["R2"]), sys.argv[2:]) for k, v in data.items()},
                     sort_keys=True))
