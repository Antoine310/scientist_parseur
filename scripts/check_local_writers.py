"""Check the two-IP target partition and competing writer controls."""
import argparse
from copy import deepcopy
from pathlib import Path

from rtlprep.array_dependencies import Unsupported
from rtlprep.capture_omissions import at
from rtlprep.census_query import file_sha
from rtlprep.completeness import write_json
from rtlprep.local_writers import isolate
from scripts.prepare_heldout_rtl_views import load

EXPECTED = {"prim_count": {"err_q": 2, "gen_cnts[0].u_cnt_flop.q_o": 2, "gen_cnts[1].u_cnt_flop.q_o": 2},
            "prim_packer": {"pos_q": 3, "flush_st": 2, "stored_mask": 3, "stored_data": 3}}


def inputs(folder):
    report = load(folder / "completeness.json")
    assert report["ast_sha256"] == file_sha(folder / "elaborated_ast.json")
    for entry in report["views"].values():
        assert file_sha(folder / entry["file"]) == entry["sha256"]
    return (load(folder / "elaborated_ast.json"), report, load(folder / "rtl_index.json"),
            load(folder / "rtl_dependencies.json")["register_flow"])


def check(census, out):
    out.mkdir(parents=True)
    for top, expected in EXPECTED.items():
        ast, report, index, flow = inputs(census / top / "slang")
        result = isolate(ast, report, index, flow)
        assert {r["target"]: len(r["writes"]) for r in result["items"]} == {
            top + "." + k: v for k, v in expected.items()}
        for row in result["items"]:
            if row["target"] == "prim_count.err_q":
                assert row["status"] == "isolated_assignment_population", row
            else:
                assert row["reason"] == "non_scalar_logic"
        if top == "prim_count":
            def lhs(line):
                r, = [r for r in report["items"] if r["family"] == "assignment" and r["source"]["line"] == line]
                return at(ast, r["ast_path"])["left"]

            rival = lhs(158)
            rival.update(deepcopy(lhs(153)))
            conflict = isolate(ast, report, index, flow)
            assert any(r.get("reason") == "competing_writer" for r in conflict["items"])
            rival["symbol"] = "0 missing"
            try:
                isolate(ast, report, index, flow)
            except Unsupported as exc:
                assert str(exc) == "unresolved_assignment_target"
            else:
                raise ValueError("unresolved driver accepted")
        write_json(out / (top + ".json"), result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("census", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    check(args.census, args.out)
