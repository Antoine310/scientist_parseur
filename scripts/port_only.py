"""Charge only requested occurrences, with unchanged questions and guides."""
import json
from pathlib import Path
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.port_query import restrict
from rtlprep.port_reader import verify
from rtlprep.representation import digest, render
from scripts.paired_cpu import CASES, load
from scripts.paired_ports import QUESTIONS, request
from scripts.port_answers import CPU, PANEL
from scripts.port_views import panel
from scripts.price_port_views import price

VIEWS = ("R2", "R3", "R4")


def designs(reports, core, rv):
    graphs = json.loads((reports/"rq-o8-graphs/graphs.json").read_bytes())
    for tag in ("0", "1"):
        yield tag, panel(graphs[tag], int(tag)), QUESTIONS, PANEL
    for stem, root in (("cv32e40p", core), ("cva6-rv64", rv)):
        yield stem, load(stem, reports, root)[0], CASES[stem], CPU[stem]


def check(doc, targets, expected, enc):
    subset = restrict(doc, targets)
    costs = {}
    for mode in VIEWS:
        buf = render(subset, mode)
        decoded = verify(mode, buf, digest(subset))
        index = {(r["instance"], r["port"]): r for r in decoded["records"]}
        for t, answer in zip(targets, expected, strict=True):
            r = index[tuple(t)]
            require(not r["refusal"] and [r["signal"].split(".")[-1]+(r["selection"] or ""),
                                          *r["source"][:2]] == answer, "manual answer")
        costs[mode] = price(enc, request(targets, mode, buf))
    return dict(targets=targets, projection=digest(subset), prices=costs)


if __name__ == "__main__":
    reports, core, rv, ranks = map(Path, sys.argv[1:])
    enc = tokenizer(ranks)
    rows = {stem+"/"+k: check(doc, ts, answers[k], enc)
            for stem, doc, cases, answers in designs(reports, core, rv) for k, ts in cases.items()}
    require(len(rows) == 14, "direct population")
    print(json.dumps(rows, sort_keys=True))
