"""Reconcile explicit NBA destinations against the independent v1 population."""
import argparse
import subprocess
from collections import Counter
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from rtlprep.capture_omissions import at
from rtlprep.census_query import file_sha
from scripts.check_apu_transfer import REV
from scripts.check_slice_writers import FIX, inputs, inventory, load_design, run, write_json

RF = "cv32e40p_register_file_ff.sv"


def reconcile(folder, expected):
    ast, report, index, _ = inputs(folder)
    sites = {r["id"]: r["source"]["line"] for r in report["items"]
             if r["family"] == "assignment" and not r["outside_reason"]
             and at(ast, r["ast_path"]).get("isNonBlocking") is True}
    assert Counter(sites.values()) == Counter(expected)
    result = inventory(ast, report, index)
    assert len(result["items"]) == len(sites) and {r["id"] for r in result["items"]} == sites.keys()
    return dict(result, configuration_id=report["configuration_id"])


def check(root, census, out):
    root, out = root.resolve(), out.resolve()
    assert not out.is_relative_to(root)
    out.mkdir(parents=True)
    source = root / "rtl" / RF
    assert subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() == REV
    assert subprocess.check_output(["git", "hash-object", source], text=True).strip() == (
        "4d31c1277552ade8ec162869975645925d5ddb12")
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        design = folder / "design.json"
        files = [str(copyfile(source, folder / RF))]
        write_json(design, {"top": "cv32e40p_register_file", "sources": files})
        assert run(load_design(design), folder, out / "default", 60)[0] == "failed"
        log = (out / "default/completeness-frontend.stderr.log").read_text()
        assert "cannot refer to element 5" in log and "Windex-oob" in log
        wrapper = FIX / "rf_coordinates.sv"
        files.append(str(copyfile(wrapper, folder / wrapper.name)))
        write_json(design, {"top": wrapper.stem, "sources": files})
        run(load_design(design), folder, out / "slang", 60)
        cfg = inputs(out / "slang")[1]["configuration"]
        assert cfg["opened_files_sha256"] == {RF: file_sha(source), wrapper.name: file_sha(wrapper)}
    bank = reconcile(out / "slang", [119, 122] + 31*[131, 133, 134])
    count = reconcile(census / "prim_count/slang", [17, 19]*2 + [153, 155])
    packer = reconcile(census / "prim_packer/slang", [91, 93, 95, 215, 216, 218, 219, 221, 222, 236, 238])
    assert Counter(r.get("reason") for r in bank["items"]) == {"nested_coordinates": 2, "nonliteral_selection": 93}
    assert all(r["status"] == "located" for r in count["items"])
    assert [r["source"]["line"] for r in sorted(packer["items"], key=lambda x: x["source"]["line"])
            if r["status"] != "located"] == [236, 238]
    write_json(out / "baseline.json", dict(bank=bank, prim_count=count, prim_packer=packer))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "census", "out"):
        parser.add_argument(name, type=Path)
    check(**vars(parser.parse_args()))
