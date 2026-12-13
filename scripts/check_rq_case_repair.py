"""Cross-check complete ordered label lists against pinned raw RTL."""
from pathlib import Path
import re
import sys

from rtlprep.completeness import write_json
from scripts.check_local_writers import inputs, load
from scripts.check_rq_core import POPULATION


def oracle(root):
    pkg = (root / "rtl/include/cv32e40p_pkg.sv").read_text()
    constants = dict(re.findall(r"\b(CSR_\w+)\s*=\s*12'h([\da-fA-F]+)", pkg))
    expected = {}
    for module, start, end in [
        ("decoder", 1778, 1785), ("decoder", 2826, 2854), ("decoder", 2859, 2878),
        ("decoder", 2945, 2964), ("cs_registers", 529, 548), ("cs_registers", 551, 570),
        ("cs_registers", 575, 582),
    ]:
        name = f"rtl/cv32e40p_{module}.sv"
        lines = (root / name).read_text().splitlines()[start-1:end]
        text = " ".join(line.split("//")[0] for line in lines).split(":")[0]
        labels = [v.strip() for v in text.split(",")]
        expected[name, start] = [(v, 12, int(constants[v], 16)) if v.startswith("CSR_")
                                 else (None, 7, int(v.split("'b")[1], 2)) for v in labels]
    return expected


def check(folder, root, out):
    from rtlprep.rq_case_repair import repair, complete_labels
    ast, report, _, _ = inputs(folder)
    assert report["reference_population_sha256"] == POPULATION
    graph = load(folder / "rtl_dependencies.json")
    result = repair(ast, report, graph)
    arms, links = result["arms"], result["links"]
    assert len(arms) == 7 and len(links) == 58 and not result["refusals"]
    for pointer, link in links.items():
        assert complete_labels(graph, result, pointer) == arms[link["arm"]]["labels"]
    observed = {(arm["source"]["file"], arm["line"]):
                [(v.get("name"), v["width"], v["value"]) for v in arm["labels"]]
                for arm in arms.values()}
    assert observed == oracle(root)
    assert sum(len(arms[v["arm"]]["labels"])-v["prefix"] for v in links.values()) == 1093
    out.mkdir(parents=True)
    write_json(out / "cases.json", result)
    print(len(arms), len(links), sum(map(len, observed.values())))


if __name__ == "__main__":
    check(*(Path(arg) for arg in sys.argv[1:]))
