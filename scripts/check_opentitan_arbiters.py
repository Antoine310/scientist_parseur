"""Strictly project two default-parameter arbiters from a pinned OpenTitan tree."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from rtlprep.manifest import load_design
from rtlprep.native_hierarchy import project
from scripts.check_cpu_include_provenance import standalone_tree, verify
from scripts.oracle_opentitan_arbiters import FIXED, PORTS, PPC, PRIM, REVISION, RTL
from scripts.rtl_fixtures import blob_sha

CORE = f"{PRIM}/prim_arbiter.core"
PROFILES = {FIXED: (FIXED,), PPC: ("prim_util_pkg", "prim_leading_one_ppc", PPC)}


def checked_inputs(root):
    tree = standalone_tree(root, REVISION)
    names = {f"{RTL}/{name}" for name in (
        "prim_assert.sv", "prim_assert_dummy_macros.svh", "prim_assert_sec_cm.svh",
        "prim_assert_standard_macros.svh", "prim_assert_yosys_macros.svh", "prim_flop_macros.sv",
    )}
    names.update(("LICENSE", CORE, *(f"{RTL}/{stem}.sv" for sources in PROFILES.values() for stem in sources)))
    pins = {}
    for name in sorted(names):
        source = root / name
        row = tree[name]
        if source.resolve() != source or row != ("blob", blob_sha(source)):
            raise ValueError(f"OpenTitan pinned input mismatch: {name}")
        pins[name] = row[1]
    core = (root / CORE).read_text().splitlines()
    for name in PROFILES:
        if f"      - rtl/{name}.sv" not in core:
            raise ValueError(f"Arbiter not present in the official CAPI scope: {name}")
    return tree, pins


def write_manifest(root, out, top, modules):
    manifest = {"top": top, "sources": [str(root / RTL / f"{stem}.sv") for stem in modules],
                "include_dirs": [str(root / RTL)], "defines": []}
    out.write_text(json.dumps(manifest, indent=2) + "\n")
    return out


def check_ports(snapshot, root, name):
    roles = {row["name"]: row for row in snapshot["instances"][0]["ports"]}
    expected = {key: (direction, width, fixed if name == FIXED else ppc) for key, direction, width, fixed, ppc in PORTS}
    if name == PPC:
        expected["req_chk_i"] = ("In", 1, 41)
    actual = {key: (row["direction"], row["packed_width"], row["source"]["line"]) for key, row in roles.items()}
    if actual != expected or any(Path(row["source"]["file"]) != root / RTL / f"{name}.sv" for row in roles.values()):
        raise ValueError(f"OpenTitan source port anchors differ: {name}")
    expected_modules = [name] if name == FIXED else [name, "prim_leading_one_ppc"]
    if [row["module"] for row in snapshot["instances"]] != expected_modules:
        raise ValueError(f"OpenTitan active hierarchy differs: {name}")
    return len(actual)


def run(root, out):
    if out.exists() or out.is_relative_to(root):
        raise ValueError("Use a new report directory outside the official checkout")
    inventory, pins = checked_inputs(root)
    out.mkdir(parents=True)
    profiles = {}
    for name, modules in PROFILES.items():
        manifest = write_manifest(root, out / f"{name}.design.json", name, modules)
        snapshot = project(load_design(manifest), include_buffers=True)
        headers = snapshot.pop("include_buffers")
        anchors = ((f"{RTL}/{name}.sv", 14 if name == FIXED else 25, f"{RTL}/prim_assert.sv"),)
        includes = verify(headers, root, inventory, anchors)
        if any(row["path"] not in pins for row in includes["rows"]):
            raise ValueError("Unpinned parser header")
        profiles[name] = {"counts": snapshot["counts"], "source_port_anchors": check_ports(snapshot, root, name),
                          "opened_headers": includes}
        (out / f"{name}.hierarchy.json").write_text(json.dumps(snapshot, indent=2) + "\n")

    bad = write_manifest(root, out / "without-leading-one.design.json", PPC, ("prim_util_pkg", PPC))
    target = out / "refused.hierarchy.json"
    proc = subprocess.run([sys.executable, "-m", "rtlprep.native_hierarchy", str(bad), str(target)],
                          capture_output=True, timeout=30)
    log = proc.stdout + proc.stderr
    (out / "refusal.log").write_bytes(log)
    if proc.returncode != 2 or target.exists() or b"unknown module 'prim_leading_one_ppc'" not in log:
        raise ValueError(f"Missing dependency did not fail strict elaboration: {log[:800]}")
    if checked_inputs(root)[1] != pins:
        raise ValueError("OpenTitan inputs changed during projection")
    report = {"scope": "default_opentitan_arbiter_active_interfaces", "revision": REVISION,
              "pins": pins, "profiles": profiles, "negative_control": "missing_leading_one_refused"}
    (out / "opentitan-arbiters.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    run(args.source_root.resolve(), args.out.resolve())


if __name__ == "__main__":
    main()
