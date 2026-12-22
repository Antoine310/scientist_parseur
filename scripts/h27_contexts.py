"""Offline context experiment on two frozen configurations. Timings are never part of a pin."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter_ns

from rtlprep.control_sharing import ProcessContext
from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from scripts.h27_reader import canonical, restore
from scripts.h27_reference import reference


PINS = {"cv32e40p": "b16cd6587d8241ba0c6de22b8b17bf9fea4717de8c5a08da5ce0db8abc88044a",
        "cva6-rv64": "c5f211e0655291ac3f412cc618c7afd902789a0173b5682e2cd73ccc80c9e188"}


def direct(record, rows, requested):
    return canonical(dict(meta=dict(record["meta"], selected=requested, total_writes=len(record["writes"])),
                          columns="slot op_at lhs op rhs path actions", path="at role header labels",
                          action="kind at words path", writes=rows))


def count(enc, data: bytes):
    return [len(enc.encode_ordinary(data.decode())), len(data)]


def query(enc, context, record, row, times):
    slot = None if row is None else row[0]
    group = "blocks" if row is None else "slots"
    raw = direct(record, record["writes"] if row is None else [row], "all" if row is None else slot)
    pin = sha256(raw).hexdigest()
    result = {"D": count(enc, raw)}
    for arm in "GP":
        start = perf_counter_ns()
        payload = context.read(slot, share=arm == "P")
        mid = perf_counter_ns()
        restored = restore(payload, pin)
        times[group+"_"+arm+"_restore_ns"] += perf_counter_ns()-mid
        times[group+"_"+arm+"_read_ns"] += mid-start
        require(restored == raw, "different control payload")
        result[arm] = count(enc, payload)
    return dict(slot=slot, costs=result, direct_sha256=pin, shared_sha256=sha256(payload).hexdigest())


def summarize(samples):
    arms = list(samples[0]["costs"])
    require(all(set(s["costs"]) == set(arms) for s in samples), "unbalanced costs")
    totals, contrasts = {}, {}
    for a in arms:
        costs = [r["costs"][a] for r in samples]
        totals[a] = dict(tokens=sum(c[0] for c in costs), octets=sum(c[1] for c in costs),
                         over4096=sum(c[0] > 4096 for c in costs), largest=max(c[0] for c in costs))
        if a != "P":
            delta = [s["costs"]["P"][0]-s["costs"][a][0] for s in samples]
            contrasts[a] = dict(cheaper=sum(v < 0 for v in delta), tie=delta.count(0),
                                dearer=sum(v > 0 for v in delta), difference=sum(delta))
    return dict(n=len(samples), totals=totals, paired=contrasts)


def measure(enc, blocks, root, checks, times):
    sources, panel, samples = {}, [], []
    for key, block in sorted(blocks.items()):
        meta = block["meta"]
        name = meta["file"]
        if name not in sources:
            raw = source_bytes(root, name, checks[name]).decode().splitlines()
            numbered = [f"L{i} {line}" for i, line in enumerate(raw, 1)]
            sources[name] = numbered
        lines = sources[name]
        lo, hi = [p[1] for p in meta["span"]]
        require(1 <= lo <= hi <= len(lines) and "always_comb" in lines[lo-1], "invalid physical block")
        start = perf_counter_ns()
        context = ProcessContext(block)
        times["index_ns"] += perf_counter_ns()-start
        full = query(enc, context, block, None, times)
        header = canonical(dict(meta=dict(meta, selected="all", total_writes=len(block["writes"]))))+b"\n"
        for arm, text in (("A", lines), ("B", lines[lo-1:hi])):
            full["costs"][arm] = count(enc, header+("\n".join(text)+"\n").encode())
        slots = [query(enc, context, block, row, times) for row in block["writes"]]
        panel.append(dict(meta=meta, full=full, slots=slots))
        samples.extend(slots)
    return dict(blocks=summarize([r["full"] for r in panel]), slots=summarize(samples), panel=panel)


def run(reports, root, stem, folder, ranks, target):
    start = perf_counter_ns()
    blocks, pin, score, files = reference(reports, root, stem, folder)
    catalogue = encode([blocks[k] for k in sorted(blocks)])
    require(pin == PINS[stem] == sha256(catalogue).hexdigest(), "changed reference")
    times = Counter(reference_and_validation_ns=perf_counter_ns()-start)
    enc = tokenizer(ranks)
    result = measure(enc, blocks, root, files, times)
    result.update(schema="h27_contexts_v1", stem=stem, catalogue_sha256=pin, verification=score)
    for path, data in ((target.with_suffix(".catalogue"), catalogue),
                       (target.with_suffix(".times"), encode(times)), (target, encode(result))):
        with path.open("xb") as f:
            f.write(data)
    print(stem, sha256(encode(result)).hexdigest(), result["blocks"]["n"], result["slots"]["n"])


if __name__ == "__main__":
    reports, root, stem, folder, ranks, target = sys.argv[1:]
    run(Path(reports), Path(root).resolve(), stem, Path(folder), Path(ranks), Path(target))
