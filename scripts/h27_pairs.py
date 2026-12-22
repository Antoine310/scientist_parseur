"""Offline comparison on the frozen H20 panels. No network, model calls or private fixtures."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.priority_pairs import factor
from scripts.h20_comparison import prepare as pilot
from scripts.h20_real import prepare as cpu
from scripts.h20_transfer import audit
from scripts.h27_expand import expand


PINS = {"pilot": "547244f29a72d50622739ac79d6e04c548e443a426b5b362c86477e20ef0082f",
        "cpu": "bd089298cabd30293ab9eeea5cced3123f94baa3831a967f8f4bf579dedcc7cd"}


def timed(fn, *args):
    times = []
    for _ in range(31):
        start = perf_counter_ns()
        value = fn(*args)
        times.append(perf_counter_ns()-start)
    return value, median(times)


def compare(panel, folder, enc, out):
    raw = (folder/"receipt.json").read_bytes()
    require(sha256(raw).hexdigest() == PINS[panel], "unknown H20 receipt")
    records = json.loads(raw)
    trials = records["trials"] if panel == "pilot" else records
    results, times = {}, {}
    for key, trial in sorted(trials.items()):
        costs, texts = {}, {}
        for arm in "ABR":
            pin = trial["prompts"][arm]
            data = (folder/"messages"/(pin["sha256"]+".txt")).read_bytes()
            require(sha256(data).hexdigest() == pin["sha256"] and
                    len(enc.encode_ordinary(data.decode())) == pin["tokens"], "changed prompt or tokenizer")
            texts[arm] = data.decode()
            costs[arm] = dict(pin, size=len(data))
        text, build = timed(factor, texts["R"])
        recovered, access = timed(expand, text, costs["R"]["sha256"])
        require(recovered == texts["R"], "round trip")
        fallback = trial.get("outcome") == "refused"
        require((text == recovered) == fallback and (not fallback or trial["reason"] is not None),
                "silent fallback")
        require(len({t.split("\n\n", 1)[0] for t in [*texts.values(), text]}) == 1, "question drift")
        payload = text.encode()
        pin = sha256(payload).hexdigest()
        costs["F"] = dict(sha256=pin, tokens=len(enc.encode_ordinary(text)), size=len(payload))
        with (out/(pin+".txt")).open("xb") as f:
            f.write(payload)
        results[key] = dict(arms=costs, fallback=fallback)
        times[key] = dict(pack_ns=build, unpack_with_pin_ns=access)
    totals = {a: sum(r["arms"][a]["tokens"] for r in results.values()) for a in "ABRF"}
    return dict(reference=PINS[panel], cases=results, totals=totals), times


def run(reports: Path, root: Path, ranks: Path, folder: Path):
    folder.mkdir()
    t = perf_counter_ns()
    pilot(folder/"pilot", ranks)
    mid = perf_counter_ns()
    cpu(reports, root, ranks, folder/"cpu", audit(reports, root))
    times = dict(pilot_reference_ns=mid-t, cpu_reference_ns=perf_counter_ns()-mid, repeats=31)
    enc = tokenizer(ranks)
    results = {}
    out = folder/"paired"
    out.mkdir()
    for name in PINS:
        results[name], times[name] = compare(name, folder/name, enc, out)
        print(name, results[name]["totals"])
    (folder/"times.json").write_bytes(encode(times))
    (folder/"pairs.json").write_bytes(encode(results))
    return results


if __name__ == "__main__":
    run(*(Path(s).resolve() for s in sys.argv[1:5]))
