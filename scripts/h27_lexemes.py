"""Recount all frozen process and singleton selections in the new reversible notation."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter_ns

from rtlprep.control_sharing import ProcessContext
from rtlprep.lexical_context import compact, pages
from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.h25_site_reference import frozen
from scripts.h27_contexts import PINS as CATALOGUES
from scripts.h27_lexical_reader import assemble, recover
from scripts.h27_reader import restore
from scripts.h27_reference import reference


PINS = {"cv32e40p": "10e554b63ae1ce98dcafbf5c5dc67835fdca4fb9cfad29270ddff6cdfee5357c",
        "cva6-rv64": "d021787c93d27a0ad79b41a0199724afffad6248943c14baca30e8514b44f011"}


def sample(ctx, old, count, times):
    slot = old["slot"]
    scope = "block" if slot is None else "slot"
    start = perf_counter_ns()
    full = ctx.read(slot)
    mid = perf_counter_ns()
    packed = compact(full)
    ready = perf_counter_ns()
    times[scope+"_read_ns"] += mid-start
    times[scope+"_pack_ns"] += ready-mid
    pin = sha256(packed).hexdigest()
    size = count(packed)
    transport = [size]
    if size > 4096:
        frames = list(pages(packed, count))
        transport = list(map(count, frames))
        require(max(transport) <= 4096 and assemble(frames, pin) == packed, "partial pages")
    start = perf_counter_ns()
    checked = recover(packed, old["shared_sha256"])
    require(checked == full, "lost control or lexical boundary")
    restore(checked, old["direct_sha256"])
    times[scope+"_both_checks_ns"] += perf_counter_ns()-start
    return dict(slot=slot, sha256=pin, tokens=size, octets=len(packed), transport=transport,
                delta={a: size-cost[0] for a, cost in old["costs"].items()},
                over_before=old["costs"]["P"][0] > 4096)


def summarize(rows):
    costs = [r["tokens"] for r in rows]
    return dict(n=len(rows), tokens=sum(costs), largest=max(costs), octets=sum(r["octets"] for r in rows),
                over=sum(c > 4096 for c in costs),
                recovered=sum(r["over_before"] and r["tokens"] <= 4096 for r in rows),
                new_over=sum(not r["over_before"] and r["tokens"] > 4096 for r in rows),
                pages=sum(len(r["transport"]) for r in rows), sent=sum(sum(r["transport"]) for r in rows),
                cheaper={a: sum(r["delta"][a] < 0 for r in rows) for a in rows[0]["delta"]},
                equal={a: sum(r["delta"][a] == 0 for r in rows) for a in rows[0]["delta"]})


def run(reports, root, stem, folder, ranks, previous, target):
    data = frozen(previous, PINS[stem])
    blocks, pin, _, _ = reference(reports, root, stem, folder)
    require(pin == data["catalogue_sha256"] == CATALOGUES[stem], "changed catalogue")
    enc = tokenizer(ranks)
    times, results, slots = Counter(), [], []

    def count(raw):
        return len(enc.encode_ordinary(raw.decode()))

    for key, old in zip(sorted(blocks), data["panel"], strict=True):
        ctx = ProcessContext(blocks[key])
        require(encode(ctx.meta) == encode(old["meta"]) and list(ctx.rows) == [r["slot"] for r in old["slots"]],
                "selection drift")
        full = sample(ctx, old["full"], count, times)
        single = [sample(ctx, row, count, times) for row in old["slots"]]
        slots.extend(single)
        results.append(dict(key=key, full=full, slots=single))
    record = dict(schema="h27_lexemes_v1", stem=stem, prior=PINS[stem], panel=results,
                  blocks=summarize([r["full"] for r in results]), slots=summarize(slots))
    for name in ("blocks", "slots"):
        summary, before = record[name], data[name]
        require(summary["n"] == before["n"] and summary["over"]-summary["new_over"]
                + summary["recovered"] == before["totals"]["P"]["over4096"], "budget reconciliation")
    with target.open("xb") as f:
        f.write(encode(record))
    with target.with_suffix(".times").open("xb") as f:
        f.write(encode(times))
    print(stem, sha256(encode(record)).hexdigest(), record["blocks"], record["slots"])


if __name__ == "__main__":
    reports, root, stem, folder, ranks, previous, target = sys.argv[1:]
    run(Path(reports), Path(root).resolve(), stem, Path(folder), Path(ranks), Path(previous), Path(target))
