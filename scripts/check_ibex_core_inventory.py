"""Check the directly declared Ibex core RTL scope against its pinned Git tree."""
import argparse
import json
from pathlib import Path
import re

from scripts.oracle_ibex_core_inventory import CAPI_ONLY, EXPECTED, FILELIST_ONLY, REVISION
from scripts.rtl_fixtures import blob_sha, git

LEGACY = "rtl/ibex_core.f"
TOP = "ibex_core"
REPOSITORY = "https://github.com/lowRISC/ibex"


def pinned_blob(root, relative):
    file = root / relative
    if not file.is_file() or file.resolve() != file:
        raise ValueError(f"Ibex source missing or indirect: {relative}")
    entry = git(root, "ls-tree", REVISION, "--", relative)
    if not entry:
        raise ValueError(f"Ibex path outside the pinned tree: {relative}")
    fields, name = entry.split("\t", 1)
    mode, kind, expected = fields.split()
    if name != relative or kind != "blob" or mode not in ("100644", "100755") or blob_sha(file) != expected:
        raise ValueError(f"Ibex git blob mismatch: {relative}")
    return expected


def direct_rtl(text):
    """Read the plain files_rtl lists in these pinned declarations."""
    lines = text.splitlines()
    if lines[0:1] != ["CAPI=2:"] or lines.count("  files_rtl:") != 1:
        raise ValueError("Expected one direct Ibex CAPI files_rtl section")
    sources, dependencies = [], []
    section = None
    finished = False
    for line in lines[lines.index("  files_rtl:") + 1:]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line == "    file_type: systemVerilogSource":
            finished = True
            break
        if line == "    depend:":
            section = dependencies
        elif line == "    files:":
            section = sources
        elif section is not None and re.fullmatch(r"      - [a-zA-Z0-9_/:.]+", line):
            section.append(line.removeprefix("      - "))
        else:
            raise ValueError(f"Unknown direct Ibex files_rtl entry: {line!r}")
    if not finished or not sources or len(set(sources)) != len(sources) or len(set(dependencies)) != len(dependencies):
        raise ValueError("Incomplete or repeated Ibex files_rtl entries")
    if any(not re.fullmatch(r"rtl/[a-zA-Z0-9_]+\.sv", name) for name in sources):
        raise ValueError("Ibex direct source must be a plain local RTL path")
    return dependencies, sources


def inventory(root):
    root = root.resolve()
    if (git(root, "rev-parse", "--show-toplevel") != str(root)
            or git(root, "rev-parse", "HEAD") != REVISION):
        raise ValueError("Wrong pinned Ibex checkout")
    declarations, ordered = {}, []
    for core, (depend, names) in EXPECTED.items():
        relative = f"{core}.core"
        pin = pinned_blob(root, relative)
        text = (root / relative).read_text()
        dependencies, sources = direct_rtl(text)
        if dependencies != depend.split() or sources != [f"rtl/{stem}.sv" for stem in names.split()]:
            raise ValueError(f"Direct Ibex files or scope changed: {relative}")
        if core == TOP:
            default = re.search(r"(?m)^  default: &default_target\n((?:^    .*\n)+)", text)
            if default is None or default[1].splitlines().count(f"    toplevel: {TOP}") != 1:
                raise ValueError("Ibex default core top declaration changed")
        declarations[core] = {"path": relative, "blob": pin, "dependencies": dependencies, "sources": sources}
        ordered += sources
    pin = pinned_blob(root, LEGACY)
    legacy = [
        f"rtl/{line.strip()}" for line in (root / LEGACY).read_text().splitlines()
        if line.strip() and not line.startswith("//")
    ]
    only_capi = [source for source in ordered if source not in legacy]
    only_legacy = [source for source in legacy if source not in ordered]
    if only_capi != list(CAPI_ONLY) or only_legacy != list(FILELIST_ONLY):
        raise ValueError("Ibex legacy filelist contrast changed")
    return {
        "scope": "direct_capi_rtl_inventory", "repository": REPOSITORY, "revision": REVISION, "top": TOP,
        "declarations": declarations,
        "ordered_sources": [{"path": name, "blob": pinned_blob(root, name)} for name in ordered],
        "legacy": {"path": LEGACY, "blob": pin, "sources": legacy, "only_legacy": only_legacy,
                   "only_capi": only_capi},
        "unresolved": ["primitive_dependency_closure", "transitive_includes", "elaboration"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(args.source_root.resolve()):
        raise ValueError("Keep the inventory outside the official Ibex checkout")
    report = inventory(args.source_root)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
