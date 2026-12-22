"""Audit controls at fixed G scope, or print an on-demand supplement without an answer key."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

from rtlprep.control_text import headers, render, view
from rtlprep.hybrid_source import NOTICE
from rtlprep.native_ledger import keyed, require
from rtlprep.offline_tokens import tokenizer
from rtlprep.raw_anchors import source_bytes
from scripts.h14_unfiltered import KEY
from scripts.h15_compare import GUIDE
from scripts.h15_tables import restore
from scripts.h16_audit import anchors
from scripts.h19_oracle import panel, oracle, PINS, seal
from scripts.h19_paths import compare
from scripts.lot3_audit import decode
from scripts.lot3_hybrid import build, WHOLE
from scripts.lot4_temporal import G

LIMITS = {"core/scoreboard.sv": {137: 2, 153: 1, 170: 1, 187: 8, 195: 5, 242: 2, 255: 8},
          "core/issue_read_operands.sv": {537: 8, 541: 5, 585: 1, 748: 1, 832: 1, 863: 1}}


def direct(body: str, root: Path, ref: dict, stem: str) -> set:
    require(sha256(body.encode()).hexdigest() == G[stem], "changed G")
    table, patch = body.split("\n"+NOTICE+"\n")
    prefix = (KEY if stem == "cva6-rv64" else WHOLE)+"\n"+GUIDE+"\n"
    require(table.startswith(prefix), "legend")
    doc = restore(table[len(prefix):])
    labels = doc["files"]
    lines = {}
    for i, label in labels.items():
        name = ref["files"][int(i)]
        lines[label] = source_bytes(root, name, ref["configuration"]["files"][name]).decode().splitlines()
    _, _, used, _ = decode(patch, lines)
    sites = anchors(doc) | {f"{code}:{n}" for code, n in used}
    return {(int(i), n) for i, code in labels.items() for n in range(1, len(lines[code])+1)
            if f"{code}:{n}" in sites}


def controls(frame: dict, raw: dict) -> set:
    """Check returned bytes independently of syntax and text formatting."""
    found = set()
    for piece in [frame["header"], *frame["labels"].values()]:
        (f, start, col), (g, end, stop) = piece["span"]
        require(f == g and 1 <= start <= end <= len(raw[f]) and min(col, stop) >= 1, "bounds")
        # Slang columns are one-based byte offsets of the first and last tokens.
        tail = piece["last"].encode()
        final = raw[f][end-1]
        require(tail and final[stop-1:].startswith(tail), "terminal token")
        chunk = (b"".join(raw[f][start-1:end-1])+final[:stop-1+len(tail)])[col-1:]
        text = piece["text"].encode()
        require(text and chunk == text and text.count(b"\n") == end-start,
                "changed RTL header")
        found.update((f, n) for n in range(start, end+1))
    return found


def audit(reports, root, stem, ranks):
    design, ref, delivery, owners = panel(reports, root, stem)
    expected = oracle(design, root, ref, delivery, owners)
    require(seal(expected) == PINS[stem], "frozen ancestry")
    data = headers(design, root, ref, delivery, owners)
    compare(data, expected)
    body = build(reports, root, stem)
    before = direct(body, root, ref, stem)
    frames, writes = keyed(data["frames"]), keyed(data["items"])
    raw = {}
    expected_domains = {(name, line): n for name, group in LIMITS.items() for line, n in group.items()}
    observed, loops = {}, set()
    for key, frame in frames.items():
        if frame["status"] != "verified":
            continue
        i, line, _ = frame["header"]["span"][0]
        name = ref["files"][i]
        if i not in raw:
            raw[i] = source_bytes(root, name, ref["configuration"]["files"][name]).splitlines(True)
        if frame["family"] == "procedural_loop":
            d = frame["domain"]
            require((name, line) not in loops and d == dict(variable="i", start=0, step=1,
                    stop_exclusive=expected_domains[name, line]), "loop bound, stride or identity")
            loops.add((name, line))
        observed[key] = controls(frame, raw)
    require(loops == (expected_domains.keys() if stem == "cva6-rv64" else set()), "loop population")
    totals, missing, grouped = Counter(), Counter(), defaultdict(list)
    for (o, s), row in writes.items():
        if row["status"] != "path":
            continue
        grouped[o].append(s)
        absent = False
        for step in row["path"]:
            k = o, step["slot"]
            family = frames[k]["family"]
            totals[family] += 1
            require(k in observed, "missing header")
            if not observed[k] <= before:
                missing[family] += 1
                absent = True
        missing["writes"] += int(absent)
    enc = tokenizer(ranks)
    blocks, views = [], {}
    for o, slots in sorted(grouped.items()):
        batch = view(data, o, slots)
        require(all(p[1] == "path" for p in batch["paths"]), "incomplete consultation")
        rendered = render(batch)
        blocks.append(rendered)
        for f in batch["frames"]:
            require(f["status"] == "verified", "unresolved path")
            views[o, f["slot"]] = f["family"]
    def cost(text):
        return len(enc.encode_ordinary(text))
    result = dict(links=dict(totals), missing_in_G=dict(missing), headers=dict(Counter(views.values())),
                  instances_with_paths=len(grouped), procedural=sum(map(len, grouped.values())),
                  outside_unresolved=len(frames)-len(observed),
                  G=cost(body), all=cost("\n".join([body, *blocks])))
    if stem == "cva6-rv64":
        request = view(data, "cva6.issue_stage_i.i_scoreboard", [550])
        require([f["header"]["text"] for f in request["frames"]] == [
            "always_comb", "if (flush_i)", "for (int unsigned i = 0; i < CVA6Cfg.NR_SB_ENTRIES; i++)"],
            "flush header")
        result["flush"] = cost(body+"\n"+render(request))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("stem", choices=sorted(PINS))
    parser.add_argument("--ranks", type=Path)
    parser.add_argument("--instance")
    parser.add_argument("--slots", nargs="+", type=int)
    args = parser.parse_args()
    root = args.root.resolve()
    if args.instance and args.slots and not args.ranks:
        design, ref, delivery, owners = panel(args.reports, root, args.stem)
        print(render(view(headers(design, root, ref, delivery, owners), args.instance, args.slots)))
    elif args.ranks and not args.instance and not args.slots:
        print(json.dumps(audit(args.reports, root, args.stem, args.ranks), sort_keys=True))
    else:
        parser.error("choose --ranks or --instance with --slots")
