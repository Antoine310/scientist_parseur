"""One direct sibling crossing in an authenticated signal_context_v3 snapshot."""
from collections import defaultdict

from rtlprep.native_ledger import require


def crossing(data, parent, net, consumer):
    matches = [r for r in data["items"] if r["parent"] == parent
               and r.get("signal") == parent+"."+net]
    drivers = [r for r in matches if r["direction"] == "Out"]
    sinks = [r for r in matches if r["direction"] == "In"
             and r["instance"] == parent+"."+consumer]
    require(len(drivers) == len(sinks) == 1, "unresolved or ambiguous crossing")
    driver, sink = drivers[0], sinks[0]
    require(driver.get("consumer_symbol") is not None
            and driver["consumer_symbol"] == sink.get("producer_symbol"), "symbol mismatch")
    require(driver["writers"], "no qualified writer")
    return driver, sink


def context(data, parent, net, consumer):
    driver, sink = crossing(data, parent, net, consumer)
    base, more = defaultdict(set), defaultdict(set)
    notes = []

    def mark(target, start, end):
        f, line, _ = start
        require(f == end[0] and 0 <= f < len(data["files"]) and 0 < line <= end[1], "span")
        target[data["files"][f]].update(range(line, end[1]+1))

    for row in (driver, sink):
        mark(base, row["source"], row["source"])
        notes.append(f"{row['instance']}.{row['port']} {row['direction']} {row['signal']}")
    for inst, slot in driver["writers"]:
        fact = data["facts"][inst][str(slot)]
        require(inst == driver["instance"] and fact["status"] == "physical"
                and fact["lhs"] == [driver["port"]], "unsupported write")
        mark(base, *fact["span"])
        timing = fact["timing"]
        if "span" in timing:
            mark(more, timing["span"][0], timing["span"][0])
        guards = []
        for g in fact["guards"]:
            mark(more, *g["span"])
            guards.append(f"{g['span'][0][1]}={g['arm']}")
        notes.append(f"write {fact['span'][0][1]} {timing['status']} if {' '.join(guards)}")
    for f, lines in base.items():
        more[f].update(lines)
    return base, more, "\n".join(notes)
