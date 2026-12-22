"""Offline-only H29. Bind full-file messages before the two-arm generation grid."""
from collections import Counter
from pathlib import Path
import sys
from time import perf_counter_ns

from rtlprep.file_context import contexts
from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.h28_accounting import slots
from scripts.h28_audit import verify
from scripts.h28_prepare import schedule
from scripts.h28a_ledger import MANIFEST, RATE, protocol, sha
from scripts.h28a_results import read
from scripts.h29_audit import audit
from scripts.h29_reference import group, inputs, original, reference


def forecast(m: dict) -> dict:
    """A scenario, never an authorization. Count reasoning inside output only."""
    a = {x["slot"]: x for x in protocol()["items"] if x["arm"] == "A"}
    costs = [r for r in read("usage") if r["slot"] in a]
    require(len(costs) == len(a) == 34 and all(
        a[row["slot"]]["sha256"] == m["cases"][a[row["slot"]]["case"]]["arms"]["A"]["sha256"]
        for row in costs), "unmatched projection baseline")
    output = sum(r["output_tokens"] for r in costs)*2
    count = len(m["schedule"])
    base = m["scheduled_input_tokens"]*RATE.input_rate
    return dict(authorized=False, calls=count, scenario_output=output,
                scenario_nusd=base+output*RATE.output_rate, output_cap=RATE.output_cap,
                full_outputs_nusd=base+count*RATE.output_rate*RATE.output_cap,
                input_ceiling=RATE.input_cap, exact_provider_counts=False)


def unnumbered(enc, packages: dict, cases: dict) -> dict:
    """Post hoc volume diagnostic only. This changes access to source line citations."""
    totals = Counter()
    for name, (panel, prefix, _) in cases.items():
        parts = [prefix]
        for tag, (file, raw) in packages[group(name)].items():
            if tag:
                parts.append(f"\n{tag} {file}\n".encode())
            parts.append(raw)
        totals[panel] += 2*len(enc.encode_ordinary(b"".join(parts).decode()))
    return dict(two_passes=totals, scheduled=False, tokens=sum(totals.values()))


def build(enc, packages: dict, cases: dict, witness: dict, dest: Path) -> tuple[dict, dict]:
    dest.mkdir()
    views, changes, times, files = {}, {}, {}, {}
    for key, sources in packages.items():
        start = perf_counter_ns()
        views[key], actual, diff = contexts(sources)
        times[key] = perf_counter_ns()-start
        require(actual == {name: witness[name] for name, _ in sources.values()}, "physical witness")
        changes.update(diff)
        files[key] = [dict(tag=tag, file=name, sha256=sha(data), octets=len(data), lines=data.count(b"\n"),
                           blocks=len(actual[name]), writes=sum(map(len, actual[name].values())))
                      for tag, (name, data) in sources.items()]
    require(set(changes) == {"wild0.sv", "wild1.sv"} and all(
        len(rows) == 1 and rows[0]["physical_only_starts"] == [165] and not rows[0]["syntax_only_starts"]
        for rows in changes.values()), "new token boundary difference")
    summary, result = {}, {}
    for key, (panel, prefix, raw) in sorted(cases.items()):
        g = group(key)
        cells = {}
        for arm in "ANI":
            msg = raw if arm == "A" else prefix+views[g][arm]
            size = len(enc.encode_ordinary(msg.decode()))
            require(0 < size <= RATE.input_cap, "unpriced input size")
            pin = sha(msg)
            with (dest/(pin+".txt")).open("xb") as target:
                target.write(msg)
            cells[arm] = dict(sha256=pin, bytes=len(msg), input_tokens=size)
            summary.setdefault(panel, Counter())[arm] += size
        result[key] = dict(panel=panel, order="AI", package=g, instruction=sha(prefix), arms=cells)
    plan = schedule(result)
    total = sum(result[t["case"]]["arms"][t["arm"]]["input_tokens"] for t in plan)
    return dict(schema="h29_whole_files_v1", h28=MANIFEST, files=files, boundaries=changes,
                encoding="cl100k_base", cases=result, schedule=plan, per_pass=summary,
                scheduled_input_tokens=total, execution=dict(authorized=False, generations=0, spend_nusd=0)), times


def run(cv32: Path, cva6: Path, ranks: Path, h27: Path, h28: Path, out: Path) -> str:
    out.mkdir()
    enc = tokenizer(ranks)
    verify(h28, MANIFEST, enc)
    packages = inputs(cv32, cva6)
    cases = original(h28, packages)
    witness = reference(packages, h27)
    plan, times = build(enc, packages, cases, witness, out/"messages")
    raw = encode(plan)
    pin = sha(raw)
    (out/"manifest.json").write_bytes(raw)
    start = perf_counter_ns()
    checked = audit(out, pin, cases, packages, witness, enc)
    audit_ns = perf_counter_ns()-start
    require(len(slots(checked, pin)) == 68, "trial identity")
    quote = forecast(checked)
    (out/"estimate.json").write_bytes(encode(quote))
    (out/"unnumbered.json").write_bytes(encode(unnumbered(enc, packages, cases)))
    (out/"times.json").write_bytes(encode(dict(context_ns=times, audit_ns=audit_ns)))
    print(pin, checked["per_pass"], quote, flush=True)
    return pin


if __name__ == "__main__":
    run(*(Path(s).resolve() for s in sys.argv[1:]))
