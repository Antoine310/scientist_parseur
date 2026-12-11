"""Reconcile the official CVA6 core filelist against pinned Git trees."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import resource
from string import Template
from time import perf_counter

from rtlprep.filelist import FilelistError, write_manifest
from rtlprep.manifest import load_design
from scripts.rtl_fixtures import blob_sha, git

CONFIG = "cv32a6_imac_sv32"
ENTRY = "core/Flist.cva6"
HPD = "core/cache_subsystem/hpdcache"
FPU = "core/cvfpu"
SQRT = "src/fpu_div_sqrt_mvp"
NESTED = f"{HPD}/rtl/hpdcache.Flist"
PINS = {
    ".": "742dc82a0c706e0a3bfb98b709fd3ee06d50d12a",
    FPU: "3eb6afeab2cb33f7d8689222955d0171aeb3a801",
    HPD: "e8f072e117ed3282950d4d1e975f462b173f0de0",
    f"{FPU}/{SQRT}": "86e1f558b3c95e91577c41b2fc452c86b04e85ac",
}
LINKS = ((FPU, ".", FPU), (HPD, ".", HPD), (f"{FPU}/{SQRT}", FPU, SQRT))


def trees(root: Path) -> dict[str, tuple[str, str]]:
    """Construct a project-relative inventory from commits, independent of the import."""
    inventory = {}
    for folder, revision in PINS.items():
        checkout = root / folder
        if Path(git(checkout, "rev-parse", "--show-toplevel")).resolve() != checkout.resolve():
            raise ValueError(f"Git checkout absent at {folder}")
        if git(checkout, "rev-parse", "HEAD") != revision:
            raise ValueError(f"Wrong Git revision at {folder}")
        for row in git(checkout, "ls-tree", "-r", "-z", revision).split("\0"):
            if not row:
                continue
            fields, name = row.split("\t", 1)
            _, kind, sha = fields.split()
            inventory[(Path(folder) / name).as_posix()] = (kind, sha)
    for child, parent, name in LINKS:
        if git(root / parent, "rev-parse", f"{PINS[parent]}:{name}") != PINS[child]:
            raise ValueError(f"Wrong gitlink for {child}")
    return inventory


def expected_inventory(root: Path, configuration: str = CONFIG) -> dict:
    """Independent, line-oriented oracle for these two official filelists."""
    native = trees(root)
    sources, includes, filelists = {}, {}, []
    occurrences = 0
    values = {"CVA6_REPO_DIR": ".", "HPDCACHE_DIR": HPD, "TARGET_CFG": configuration}

    def verified(relative: str) -> str:
        record = native.get(relative)
        source = root / relative
        if (record is None or record[0] != "blob" or not source.is_file()
                or source.resolve() != source or blob_sha(source) != record[1]):
            raise ValueError(f"Pinned git blob mismatch: {relative}")
        return record[1]

    def read_list(relative: str) -> None:
        nonlocal occurrences
        if relative not in (ENTRY, NESTED) or any(row["path"] == relative for row in filelists):
            raise ValueError(f"Unexpected list in CVA6 oracle: {relative}")
        pin = verified(relative)
        raw = (root / relative).read_bytes()
        filelists.append({"path": relative, "sha256": sha256(raw).hexdigest(), "git_blob": pin})
        for n, line in enumerate(raw.decode().splitlines(), 1):
            line = line.partition("//")[0].strip()
            if not line:
                continue
            if line.startswith("-F "):
                read_list(Path(Template(line[3:].strip()).substitute(values)).as_posix())
            elif line.startswith("+incdir+"):
                path = Path(Template(line.removeprefix("+incdir+")).substitute(values)).as_posix()
                if not (root / path).is_dir() or not any(name.startswith(path + "/") for name in native):
                    raise ValueError(f"Unverified include directory {path}")
                includes[path] = None
            elif line.endswith((".sv", ".v")) and not any(char.isspace() for char in line):
                path = Path(Template(line).substitute(values)).as_posix()
                sources[path] = verified(path)
                occurrences += 1
            else:
                raise ValueError(f"{relative}:{n}: expression outside the CVA6 oracle")
    read_list(ENTRY)
    config_package = f"core/include/{configuration}_config_pkg.sv"
    if config_package not in sources or "core/cva6.sv" not in sources or len(filelists) != 2:
        raise ValueError("Either the official configuration, core, or nested list is missing")

    return {
        "configuration": configuration, "checkout_commits": PINS,
        "sources": [{"path": name, "git_blob": pin} for name, pin in sources.items()],
        "source_occurrences": occurrences, "include_dirs": list(includes),
        "filelists": filelists, "defines": [],
        "scope": "explicit_filelist_inputs_only",
        "transitive_includes": "not_audited", "elaboration": "not_run",
    }


def compare(manifest: Path, root: Path, expected: dict) -> None:
    design = load_design(manifest)
    import_data = json.loads(manifest.read_text())["filelist_import"]
    want_files = [{k: row[k] for k in ("path", "sha256")} for row in expected["filelists"]]
    if (design.top != "cva6" or list(design.defines) != expected["defines"]
            or [p.relative_to(root).as_posix() for p in design.sources] != [p["path"] for p in expected["sources"]]
            or [p.relative_to(root).as_posix() for p in design.includes] != expected["include_dirs"]
            or import_data["filelists"] != want_files):
        raise ValueError("CVA6 manifest disagrees with the Git tree oracle")
    bindings = {
        "CVA6_REPO_DIR": {"value": ".", "base": "source_root"},
        "HPDCACHE_DIR": {"value": HPD, "base": "source_root"},
        "TARGET_CFG": {"value": expected["configuration"], "base": "literal"},
    }
    if import_data["path_variables"] != bindings:
        raise ValueError("CVA6 receipt has different path bindings")


def run(root: Path, out: Path) -> dict:
    root, out = root.resolve(), out.resolve()
    if out.exists() or out.is_relative_to(root):
        raise ValueError("Use a new output directory outside the official RTL checkout")
    expected = expected_inventory(root)
    bindings = {"CVA6_REPO_DIR": str(root), "HPDCACHE_DIR": str(root / HPD), "TARGET_CFG": CONFIG}
    negative = out / "refused.json"
    try:
        write_manifest(root / ENTRY, root=root, top="cva6", output=negative,
                       path_vars={key: value for key, value in bindings.items() if key != "TARGET_CFG"})
    except FilelistError as exc:
        if "liaison de chemin absente : TARGET_CFG" not in str(exc) or negative.exists():
            raise ValueError("The negative control did not refuse the missing binding") from exc
    else:
        raise ValueError("The import accepted a missing configuration binding")

    begin = perf_counter()
    manifest = out / "design.json"
    write_manifest(root / ENTRY, root=root, top="cva6", output=manifest, path_vars=bindings)
    elapsed = perf_counter() - begin
    compare(manifest, root, expected)
    if expected_inventory(root) != expected:
        raise ValueError("CVA6 inputs changed during import")
    report = {
        "inventory": expected, "missing_binding_control": "refused_without_manifest",
        "import_wall_seconds": round(elapsed, 6), "process_peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    (out / "core-filelist.result.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    facts = run(args.source_root, args.out)
    print(json.dumps({key: value for key, value in facts.items() if key != "inventory"}))


if __name__ == "__main__":
    main()
