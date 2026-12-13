"""Reconcile RQ1 dimensions on the pinned #318 and #327 measurements."""
import argparse
from tempfile import TemporaryDirectory
from pathlib import Path

from rtlprep.conservation import reference, compare_fields
from scripts.prepare_heldout_rtl_views import load, load_design, UNITS, PRIM
from scripts.check_slice_writers import inputs, write_json

CASES = {
    "prim_count": ("process-census/prim_count", "upstream_opentitan_arbiters", 293),
    "prim_packer": ("process-census/prim_packer", "upstream_opentitan_arbiters", 314),
    "cv32e40p_apu_disp": ("apu-transfer", "upstream_cv32e40p_hierarchy", 351),
}


def authorize(path, top, root, config):
    names = list(UNITS[top][2]) if top in UNITS else ["rtl/cv32e40p_apu_disp.sv"]
    includes = [PRIM.rstrip("/")] if top in UNITS else []
    defines = ["SYNTHESIS"] if top in UNITS else []
    if (config["declared_sources"], config["include_dirs"], config["defines"]) != (names, includes, defines):
        raise ValueError("manifest configuration mismatch")
    write_json(path, dict(top=top, sources=[str(root / s) for s in names],
                          include_dirs=[str(root / d) for d in includes], defines=defines))
    return load_design(path)


def check(reports, sources, out, stage):
    out.mkdir(parents=True, exist_ok=True)
    for top, (folder, checkout, expected) in CASES.items():
        base = reports / folder / "slang"
        root = (sources / checkout).resolve()
        ast, report, index, _ = inputs(base)
        assert report["configuration"]["top"] == top
        result = reference(ast, report, root)
        assert len(result["items"]) == expected
        if stage >= 335:
            compare_fields(ast, report, index, load(base / "rtl_dependencies.json"), result)
            checked = [x for x in result["items"] if "checks" in x]
            assert len(checked) == dict(prim_count=102, prim_packer=110, cv32e40p_apu_disp=149)[top]
            assert all(x["fields"] == "match" for x in checked if x["family"] != "assignment")
        if stage >= 336:
            from rtlprep.conservation import inverse
            assert all(x["fields"] == "match" for x in checked)
            audit = inverse(result["items"], index, load(base / "rtl_dependencies.json"))
            assert not (audit["unbound"] or audit["reused"] or audit["unexpected"])
            assert len(audit["partial"]) == (8 if top == "prim_count" else 0)
            assert sorted(x["source"]["line"] for x in result["items"] if x["id"] in audit["omissions"]) == (
                [66, 67, 158, 160] if top == "prim_packer" else [])
            result["inverse"] = audit
        if stage >= 337:
            from rtlprep.source_recovery import recover
            with TemporaryDirectory() as tmp:
                design = authorize(Path(tmp) / "design.json", top, root, report["configuration"])
                result["unique_lines"] = recover(result, design, root)
                assert all(x["source_line"] == "verified" for x in result["items"] if not x["outside_reason"])
                if stage >= 338:
                    import asyncio
                    from scripts.replay_source_lines import replay
                    task = replay(result, design, root, base / "rtl_index.json")
                    assert asyncio.run(asyncio.wait_for(task, timeout=90)) == result["unique_lines"]
                    assert all(x["mcp_line"] == "verified" for x in result["items"] if not x["outside_reason"])
        if stage >= 340:
            from rtlprep.loop_receipts import extract
            loops = result["loops"] = extract(ast, report, index)
            if top == "prim_packer":
                up, down = loops
                assert up["indices"] == list(range(32)) and down["indices"] == list(reversed(range(32)))
                assert up["target"]["signal"] == "prim_packer.inmask_ones" and up["guard"] is None
                assert up["rhs"]["operator"] == "Add" and up["rhs"]["left"] == up["target"]
                mask = up["rhs"]["right"]["operand"]
                assert mask["value"]["signal"] == "prim_packer.mask_i" and mask["selector"]["iterator"]
                assert down["guard"]["operator"] == "Equality" and down["guard"]["left"] == mask
                assert down["target"]["signal"] == "prim_packer.lod_idx"
                assert down["rhs"]["operand"]["operand"]["iterator"]
                assert {l[k] for l in loops for k in ("iterator_id", "assignment_id")} == set(audit["omissions"])
            else:
                assert not loops
        write_json(out / (top + ".json"), result)

    if stage >= 339:
        import csv
        from rtlprep.conservation import family_table
        table = family_table([load(out / (name + ".json")) for name in CASES])
        assert sum(r["in_scope"] for r in table) == 908
        for row in table:
            assert row["mcp_line_verified"] == row["source_line_verified"] == row["in_scope"]
            assert row["fields_match"] == row["represented"]
        with (out / "families.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=table[0].keys())
            writer.writeheader()
            writer.writerows(table)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reports", "sources", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--stage", type=int, required=True, choices=range(334, 341))
    check(**vars(parser.parse_args()))
