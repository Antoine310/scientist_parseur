"""Measure the whole-design refusal and the independent active process population."""
import argparse
from pathlib import Path

from rtlprep.array_dependencies import Unsupported
from rtlprep.completeness import run, write_json
from rtlprep.manifest import load_design
from rtlprep.process_census import clocked_sites
from rtlprep.scalar_cones import extract
from scripts.prepare_heldout_rtl_views import PRIM, REVISION, UNITS, check_sources, load

EXPECTED = {
    "prim_count": [(15, [17, 19]), (15, [17, 19]), (151, [153, 155])],
    "prim_packer": [(89, [91, 93, 95]), (213, [215, 216, 218, 219, 221, 222]), (234, [236, 238])],
}


def validate(top, sites):
    actual = []
    for process in sites:
        assert [x["edge"] for x in process["events"]] == ["PosEdge", "NegEdge"]
        assert all(w["nba"] is True and w["lhs"] == "NamedValue" for w in process["writes"])
        actual.append((process["source"]["line"], sorted(w["source"]["line"] for w in process["writes"])))
    assert sorted(actual) == EXPECTED[top]
    assert len({p["owner"] for p in sites}) == (3 if top == "prim_count" else 1)


def check(root, out):
    root, out = root.resolve(), out.resolve()
    if out.is_relative_to(root):
        raise ValueError("use a separate report directory")
    check_sources(root)
    summary = {}
    for top, (_, _, files) in UNITS.items():
        dest = out / top
        dest.mkdir(parents=True)
        manifest = dest / "design.json"
        write_json(manifest, {"top": top, "sources": [str(root / name) for name in files],
                              "include_dirs": [str(root / PRIM)], "defines": ["SYNTHESIS"]})
        assert run(load_design(manifest), root, dest / "slang", 90)[0] == "passed"
        report = load(dest / "slang/completeness.json")
        ast = load(dest / "slang/elaborated_ast.json")
        sites = clocked_sites(ast, report)
        validate(top, sites)
        try:
            extract(ast, top, report["configuration_id"], lambda s: Path(s).resolve().relative_to(root).as_posix())
        except Unsupported as exc:
            reason = str(exc)
        else:
            raise ValueError("unexpected whole-design admission")
        assert reason == "unsupported_scalar_member"
        summary[top] = {"first_global_refusal": reason, "processes": sites,
                        "configuration_id": report["configuration_id"], "revision": REVISION,
                        "reference_population_sha256": report["reference_population_sha256"]}
    check_sources(root)
    write_json(out / "sites.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    check(args.root, args.out)
