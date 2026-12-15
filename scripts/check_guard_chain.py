"""Extract and check the cross-instance cone against the source-level contract."""
import argparse
import json
from pathlib import Path

from rtlprep.completeness import run, write_json
from rtlprep.scalar_cones import extract, evaluate

from rtlprep.manifest import load_design

ROOT = Path(__file__).resolve().parents[1]
TOP = "guard_chain"
SOURCE = ROOT / "tests/fixtures/guard_chain.sv"


def check(out):
    out.mkdir(parents=True)
    manifest = out / "design.json"
    write_json(manifest, {"top": TOP, "sources": [str(SOURCE)]})
    static = out / "slang"
    assert run(load_design(manifest), ROOT, static, 60, structural_details=True)[0] == "passed"
    ast = json.loads((static / "elaborated_ast.json").read_bytes())
    report = json.loads((static / "completeness.json").read_bytes())
    result, views = extract(ast, TOP, report["configuration_id"],
                            lambda name: Path(name).resolve().relative_to(ROOT).as_posix())
    assert result["reference_population_sha256"] == report["reference_population_sha256"]
    cone = result["cones"]["guard_chain.post.d"]
    assert [s["target"] for s in cone["steps_from_target"]] == [
        TOP + "." + name for name in ("post.d", "link", "pre.y", "pre.mid", "pre.x")]
    assert [evaluate(cone, {TOP + ".source": x}) for x in (0, 1)] == [1, 0]
    assert result["cones"][TOP + ".result"]["source"] == TOP + ".post.q"
    write_json(out / "cones.json", result)
    return result, views


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    check(parser.parse_args().out)
