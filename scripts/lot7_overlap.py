"""Private host corpus screen. Writes counts only. No shell, compiler or bundled program."""
import argparse
from itertools import combinations
from pathlib import Path
import re
import subprocess

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from scripts.h_receipt import audit
from scripts.h_verify import records
from scripts.lot3_hybrid import inputs
from scripts.lot7_reserve import digest, files, parse_json, plan, validate_grid

# Textual screen only. Include comments in the exact-byte check. For the second
# check drop comments and replace user names by their order of appearance.
TOKENS = re.compile(rb"//[^\n]*|/\*[\s\S]*?\*/|[A-Za-z_$][\w$]*|[0-9]+(?:'[bhdBHD][\w]+)?|\S")
KEYWORDS = set(b"module endmodule input output inout wire logic reg parameter localparam always "
               b"posedge negedge if else begin end case endcase assign default bit".split())


def normalized(buf: bytes) -> tuple:
    ids, result = {}, []
    for tok in TOKENS.findall(buf):
        if tok.startswith((b"//", b"/*")):
            continue
        if tok in KEYWORDS:
            result.append(tok)
        elif re.fullmatch(rb"[A-Za-z_$][\w$]*", tok):
            result.append(ids.setdefault(tok, len(ids)))
        elif tok[:1].isdigit():
            result.append(b"#")
        else:
            result.append(tok)
    return tuple(result)


def historical():
    lines = subprocess.check_output(["git", "rev-list", "--objects", "--all"], timeout=45).splitlines()
    rtl = set()
    for line in lines:
        oid, _, path = line.partition(b" ")
        if path.lower().endswith((b".v", b".vh", b".sv", b".svh")):
            require(re.fullmatch(b"[a-f0-9]{40,64}", oid), "object id")
            rtl.add(oid)
    for oid in sorted(rtl):
        yield subprocess.check_output(["git", "cat-file", "blob", oid], timeout=10)


def screen(root, old, extension, reports, cva, cv32):
    data = files(root, complete=(root/"screen.json").exists())
    cases = parse_json(data["cases.json"])
    validate_grid(cases, parse_json(data["expected.json"]), plan())
    audit(old, extension)
    prior = [blob for folder in (old, extension) for blob, _, _ in records(folder)]
    git_sources = list(historical())
    cpu = []
    for stem, directory in (("cva6-rv64", cva), ("cv32e40p", cv32)):
        c = inputs(reports, stem)["native-census"]
        for file, sha in c["configuration"]["files"].items():
            cpu.append(source_bytes(directory, file, sha))
    fresh = {src.encode() for case in cases for design in case["designs"] for src in design.values()}
    old_digests = set()
    shapes = {normalized(b) for b in fresh}
    equal = 0
    lengths = {len(x) for x in shapes}
    for buf in prior + git_sources + cpu:
        old_digests.add(digest(buf))
        # Never skip a source just because it has a large comment block.
        if len(TOKENS.findall(buf)) >= min(lengths):
            equal += normalized(buf) in shapes
    unique = {normalized("\n".join(c["designs"][0].values()).encode()) for c in cases}
    grams = [{row[i:i+9] for i in range(len(row)-8)} for row in unique]
    maximum = max(len(a & b)/len(a | b) for a, b in combinations(grams, 2))
    public = [f.read_bytes() for f in Path("benchmarks").rglob("*") if f.is_file()]
    prompts = {q["question"] for c in cases for q in c["questions"]}
    prior_questions = [encode(tasks) for folder in (old, extension) for _, tasks, _ in records(folder)]
    require(not any(q.encode() in p or encode(q)[1:-1] in p for q in prompts
                    for p in public + prior_questions), "reused question text")
    return dict(previous=len(prior), git_rtl=len(git_sources), cpu_files=len(cpu),
                normalized_matches=equal, old_exact=len({digest(b) for b in fresh} & old_digests),
                distinct_sources=len(fresh), normalized_families=len(unique),
                max_pair_jaccard_ppm=round(maximum * 1_000_000))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs=6)
    args = parser.parse_args()
    print(encode(screen(*args.paths)).decode())
