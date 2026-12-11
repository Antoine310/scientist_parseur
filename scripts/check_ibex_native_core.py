"""Elaborate one strict, default-parameter Ibex core from pinned RTL inputs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from scripts.check_ibex_core_inventory import inventory, pinned_blob
from scripts.oracle_ibex_native_core import verify

PRIM = "vendor/lowrisc_ip/ip/prim/rtl"
GENERIC = "vendor/lowrisc_ip/ip/prim_generic/rtl"
DV = "vendor/lowrisc_ip/dv/sv/dv_utils"
MUBI = f"{PRIM}/prim_mubi_pkg.sv"
PRIMITIVES = (
    f"{PRIM}/prim_cipher_pkg.sv", MUBI, f"{PRIM}/prim_secded_pkg.sv",
    f"{PRIM}/prim_lfsr.sv", f"{GENERIC}/prim_clock_gating.sv",
)


def design_inputs(root, direct):
    relative_paths = (*PRIMITIVES, *(row["path"] for row in direct["ordered_sources"]))
    sources = [{"path": p, "blob": pinned_blob(root, p)} for p in relative_paths]
    design = {"top": direct["top"], "sources": [str(root / row["path"]) for row in sources],
              "include_dirs": [str(root / PRIM), str(root / DV)], "defines": []}
    return design, sources


def run(root, out):
    if out.exists() or out.is_relative_to(root):
        raise ValueError("Use a new output directory outside the official Ibex checkout")
    direct = inventory(root)
    manifest, inputs = design_inputs(root, direct)
    out.mkdir(parents=True)
    (out / "design.json").write_text(json.dumps(manifest, indent=2) + "\n")

    def launch(label, design):
        path = out / f"{label}.json"
        path.write_text(json.dumps(design, indent=2) + "\n")
        target = out / f"{label}.hierarchy.json"
        result = subprocess.run([sys.executable, "-m", "rtlprep.native_hierarchy", str(path), str(target)],
                                capture_output=True, timeout=30)
        (out / f"{label}.log").write_bytes(result.stdout + result.stderr)
        return result, target

    normal, projected = launch("strict", manifest)
    if normal.returncode != 0:
        raise ValueError(f"Ibex strict elaboration failed: {normal.stderr.decode()[:1500]}")
    repeat, target = launch("repeat", manifest)
    if repeat.returncode != 0 or projected.read_bytes() != target.read_bytes():
        raise ValueError("Ibex strict hierarchy was not reproducible")
    required = str(root / "rtl/ibex_pkg.sv")
    reduced = {**manifest, "sources": [file for file in manifest["sources"] if file != required]}
    failure, target = launch("without-ibex-package", reduced)
    diagnostic = failure.stdout + failure.stderr
    if failure.returncode != 2 or target.exists() or b"unknown package 'ibex_pkg'" not in diagnostic:
        raise ValueError(f"Ibex removal control did not refuse the missing package: {diagnostic[:800]}")

    native = json.loads(projected.read_text())
    anchors = verify(native, root)
    if design_inputs(root, inventory(root)) != (manifest, inputs):
        raise ValueError("Pinned Ibex inputs changed during elaboration")
    result = {
        "scope": "strict_default_ibex_core_hierarchy", "revision": direct["revision"],
        "default_base_isa": "BaseIsaRV32I", "parameter_overrides": {}, "profile_sources": inputs,
        "backend": native["backend"], "slang_version": native["slang_version"],
        "counts": native["counts"], **anchors, "deterministic_same_checkout": True,
        "negative_control": "missing_ibex_pkg_refused_without_projection",
        "transitive_includes_verified": False,
    }
    (out / "native.result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.source_root.resolve(), args.out.resolve()), indent=2))


if __name__ == "__main__":
    main()
