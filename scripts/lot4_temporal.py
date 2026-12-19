"""Reconcile native widths and processes, derive local contracts and price H over G."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_ledger import keyed, require
from rtlprep.native_spans import bounds
from rtlprep.nba_decisions import parse, project
from rtlprep.offline_tokens import tokenizer
from rtlprep.raw_anchors import lex, source_bytes
from rtlprep.runner import fingerprint
from rtlprep.temporal_contracts import event_rule, overlay, sampled_guards
from scripts.h13_messages import BASE, INTRO
from scripts.lot3_hybrid import build, inputs
from scripts.lot4_oracles import INPUTS, PROCESSES, REFERENCE

PARENT = "cva6.issue_stage_i.i_issue_read_operands"
G = {"cv32e40p": "204d1e9338205c20206482c70bf86791f53d3cacf461abc3641241434d147f2d",
     "cva6-rv64": "4b1834f9c4a6336ccaa58bc17cd28307ac40d5aa87c261d6f506a92e74d3a1cf"}


def select(view: dict) -> list:
    chosen = []
    for owner, group in sorted(view["decisions"].items()):
        for slot, rule in sorted(group.items()):
            missing = rule.get("writes", {}).keys() - view["facts"][owner].keys()
            if missing:
                fact = view["facts"][owner][slot]
                require(fact["lhs"] == [rule["target"]] and slot in rule["writes"], "decision anchor")
                chosen.append((owner, fact["timing"], rule, sorted(map(int, missing))))
    return chosen


def native(root: Path, c: dict, processes: dict, selected: set, cva: bool) -> dict:
    from pyslang import ast
    cfg = c["configuration"]
    design = Design(root / "design.json", cfg["top"], tuple(root / p for p in cfg["sources"]),
                    tuple(root / p for p in cfg["includes"]), tuple(cfg["defines"]))
    observations, limits, visited, signals = {}, [], set(), {}
    names = INPUTS.keys() | REFERENCE.keys()
    symbols = {}
    owners = {o for o, _ in processes}
    ctx = None

    def observe(o, s, family, node, locate):
        nonlocal ctx
        if o not in owners:
            return
        if family == "instance":
            ctx = ast.EvalContext(node)
            symbols.clear()
        key = o, s
        if key in processes:
            expected = "AlwaysComb" if cva else "AlwaysFF"
            require(family == "process" and node.procedureKind.name == expected
                    and bounds(node.syntax, locate) == processes[key], "process mismatch")
            visited.add(key)
            if cva:
                def field(child):
                    if child.kind.name == "MemberAccess":
                        name = child.member.name
                        if name in {"valid", "ex_valid", "data", "trans_id", "result"}:
                            size = {"data": 64, "result": 64, "trans_id": 3}.get(name, 1)
                            require(child.type.bitWidth == size and not child.type.isSigned,
                                    "projected field")
                node.body.visit(field)
            else:
                def check(child):
                    if child.kind.name != "NamedValue":
                        return
                    name = child.symbol.name
                    if name == "IRQ_MASK":
                        require(int(child.eval(ctx).value) == 0xffff0888, "IRQ mask")
                    if name in names or name in {"IRQ_MASK", "clk", "rst_n"}:
                        require(symbols.setdefault(name, child.symbol) == child.symbol
                                and not child.hasHierarchicalReference, "ambiguous symbol")
                        width = child.type.bitWidth
                        require(signals.setdefault(name, width) == width, "width disagreement")
                node.body.visit(check)
        if cva and family == "procedural_loop" and s in (793, 813):
            limit = node.stopExpr.right
            limits.append((str(limit.syntax).strip(), int(limit.eval(ctx).value)))
        if family != "assignment":
            return
        lhs = node.left
        if not cva and lhs.kind.name == "NamedValue" and lhs.symbol.name in REFERENCE:
            require(key in selected, "unaccounted target writer")
        if key not in selected:
            return
        require(not node.isCompound and node.timingControl is None and node.isNonBlocking != cva
                and lhs.type.isIntegral and not lhs.type.isSigned and lhs.type.isFourState
                and lhs.type.bitWidth == node.right.type.bitWidth, "assignment type")
        if cva:
            require(lhs.kind.name == "ElementSelect" and lhs.value.type.fixedRange.lower == 0
                    and lhs.value.type.fixedRange.right == 0, "selection")
            observations[key] = (lhs.value.type.bitWidth, lhs.type.bitWidth, lhs.selector.type.bitWidth)
            def fields(child):
                if child.kind.name == "ElementSelect":
                    require(child.value.type.fixedRange.right == 0, "input direction")
                    signals[child.value.member.name] = child.value.type.bitWidth // child.type.bitWidth
            node.right.visit(fields)
        else:
            require(lhs.kind.name == "NamedValue" and not lhs.hasHierarchicalReference, "whole target")
            observations[key] = lhs.type.bitWidth

    fresh = census(design, root, observe_location=observe)
    require(fresh == dict(c, source_fingerprint=fingerprint(design)), "census drift")
    require(visited == processes.keys() and observations.keys() == selected, "native sites")
    if cva:
        require(signals.get("sbe") == 8 and signals.get("wb") == 5, "record counts")
    else:
        expected = dict(INPUTS, **{k: v[0] for k, v in REFERENCE.items()}, IRQ_MASK=32, clk=1, rst_n=1)
        require(signals == expected, "sampled widths")
    return dict(widths=observations, limits=limits)


def extract(root: Path, data: dict, stem: str) -> dict:
    c, view = data["native-census"], data["nba-decisions"]
    rows = keyed(r for r in data["native-delivery"]["items"] if r["family"] == "assignment")
    streams = {}

    def tokens(span):
        a, b = span
        i = a[0]
        if i not in streams:
            file = c["files"][i]
            stream, errors = lex(source_bytes(root, file, view["checksums"][file]))
            require(not errors, "lexical diagnostics")
            streams[i] = [([i, *loc], text, kind) for loc, (_, kind, text) in stream.items()]
        return [v for v in streams[i] if a <= v[0] <= b]

    result = dict(schema="local_temporal_v1", configuration_id=c["configuration_id"],
                  population_sha256=c["population_sha256"])
    if stem == "cva6-rv64":
        timing = view["facts"][PARENT]["826"]["timing"]
        span = timing["span"]
        selected = [(PARENT, s) for s in (797, 802, 826, 834)]
        info = native(root, c, {(PARENT, 792): span}, set(selected), True)
        rule = overlay([v[1] for v in tokens(span)], [rows[k] for k in selected],
                       info["limits"], [info["widths"][k] for k in selected])
        require((rule["entries"], rule["ports"], rule["width"], rule["targets"]) ==
                (8, 5, 64, ["fwd_res", "fwd_res_valid"]), "witness configuration")
        return dict(result, overlay=dict(rule, instance=PARENT, process=792, span=span,
                                         file=c["files"][span[0][0]]))

    chosen = select(view)
    processes = {(o, t["owner"]): t["span"] for o, t, _, _ in chosen}
    selected = {(o, int(s)) for o, _, d, _ in chosen for s in d["writes"]}
    info = native(root, c, processes, selected, False)
    parsed = {}
    locations = set()
    for (o, process), span in processes.items():
        a, b = span
        locations.add((c["files"][a[0]], a[1], b[1]))
        inside = [r for (path, _), r in rows.items() if path == o and r["status"] == "physical"
                  and a <= r["span"][0] <= r["span"][1] <= b]
        parsed[o, process] = parse(tokens(span), {tuple(w["span"][0]): w for w in inside})
    require(locations == {(f"rtl/cv32e40p_{name}.sv", a, b)
                          for name, intervals in PROCESSES.items() for a, b in intervals}, "source scope")
    rules = []
    for o, timing, decision, missing in chosen:
        require(project(parsed[o, timing["owner"]], decision["target"]) == decision, "changed paths")
        widths = {int(s): info["widths"][o, int(s)] for s in decision["writes"]}
        rule = event_rule(decision, timing, widths)
        require((rule["clock"], rule["reset"]) == ("clk", "rst_n"), "unexpected clock domain")
        rules.append(dict(rule, instance=o, additional=missing, file=c["files"][rule["span"][0][0]]))
    links = sampled_guards(rules)
    require(len(rules) == 13 and sum(len(r["additional"]) for r in rules) == 15
            and {r["target"]: r["width"] for r in rules} == {k: v[0] for k, v in REFERENCE.items()},
            "transfer population")
    require([(r["before"], r["target"]) for r in links] == [("data_we_q", "rdata_q")], "LSU edge")
    return dict(result, registers=rules, sampled_guards=links)


def render(contract: dict) -> str:
    """Short human layer. Retain the slot links and measured scope explicitly."""
    lines = ["H · Contrat local binaire sur processus isolés. X/Z, collisions entre processus, "
             "atteignabilité et comportement CPU global non qualifiés."]
    if "overlay" in contract:
        r = contract["overlay"]
        a, b, x, y = r["slots"]
        data, valid = r["targets"]
        first, last = r["span"]
        lines += [
            f"{r['instance']} {r['file']} L{first[1]}–{last[1]} always_comb, écritures bloquantes, sans front.",
            f"Pour k de 0 à {r['entries']-1}, {data}[k] ({r['width']} bits) et {valid}[k] (1 bit). "
            f"Défaut #{a}/#{b} = {r['base']}[k].result et "
            f"({r['base']}[k].valid & ~{r['base']}[k].ex.valid).",
            f"Puis #{x}/#{y} pour i croissant de 0 à {r['ports']-1} si {r['guard']} "
            f"et {r['index']}==k (indice {r['index_bits']} bits). "
            f"Le plus grand i admissible impose {r['port']}[i].data et 1 ensemble. "
            "Un port en exception ne les efface pas. Sans gagnant, le défaut reste applicable.",
        ]
    else:
        rules = contract["registers"]
        require(all((r["clock"], r["reset"]) == ("clk", "rst_n") for r in rules), "mixed events")
        lines += [
            "Par instance, clk↑ ou rst_n↓. Reset asynchrone prioritaire à zéro si rst_n=0. "
            "Sinon lire les valeurs avant le front et appliquer les NBA ensuite. IRQ_MASK=0xffff0888.",
            "Cible[largeur], chemins hors reset. Chaque sortie #slot renvoie à DECISION. "
            "Ø signifie aucune écriture de ce processus, sans conclure sur d'autres pilotes.",
        ]
        previous = None
        for r in rules:
            if previous != (r["instance"], r["process"]):
                a, b = r["span"]
                lines.append(f"{r['instance']} {r['file']} L{a[1]}–{b[1]}")
                previous = r["instance"], r["process"]
            clauses = []
            for path in r["routes"]:
                terms = []
                for key, side in path["when"].items():
                    if str(key) != "0":
                        pred = "".join(r["tests"][str(key)]["predicate"])
                        terms.append(("!" if side == "no" else "") + f"({pred})")
                test = "reset" if path["when"][0] == "yes" else "&&".join(terms) or "normal"
                slot = path["last"]
                rhs = "Ø" if slot is None else f"#{slot} " + "".join(r["writes"][str(slot)]["rhs"])
                clauses.append(f"{test} → {rhs}")
            lines.append(f"{r['target']}[{r['width']}] " + " | ".join(clauses))
        link, = contract["sampled_guards"]
        lines.append(f"Dans le LSU, {link['target']} teste l'ancien {link['before']} même si ctrl_update programme "
                     "son remplacement sur ce front. Horloges locales, sans synchronisme intermodule supposé.")
    return "\n".join(lines)


def contract_bytes(contract: dict) -> bytes:
    return (json.dumps(contract, sort_keys=True, indent=2) + "\n").encode()


def deliver(reports: Path, root: Path, ranks: Path, stem: str, folder: Path) -> dict:
    folder.mkdir()
    contract = extract(root, inputs(reports, stem), stem)
    before = build(reports, root, stem)
    require(sha256(before.encode()).hexdigest() == G[stem], "changed G")
    after = before + "\n" + render(contract)
    enc = tokenizer(ranks)
    costs = {}
    for key, body in (("G", before), ("H", after)):
        costs[key] = dict(sha256=sha256(body.encode()).hexdigest(), body=len(enc.encode_ordinary(body)))
        if stem == "cva6-rv64":
            prompts = [f"{INTRO}\n{question}\n{body}" for _, question in json.loads(
                (BASE / "questions.json").read_bytes())]
            require(len(prompts) == 12, "population")
            costs[key]["inputs"] = sum(len(enc.encode_ordinary(p)) for p in prompts)
    require(costs["G"].get("inputs", costs["G"]["body"]) ==
            (267720 if stem == "cva6-rv64" else 231828), "reference cost")
    (folder / "H.txt").write_bytes(after.encode())
    (folder / "contract.json").write_bytes(contract_bytes(contract))
    return costs


if __name__ == "__main__":
    reports, root, ranks, stem, output = sys.argv[1:]
    print(json.dumps(deliver(Path(reports), Path(root).resolve(), Path(ranks), stem, Path(output)),
                     indent=2, sort_keys=True))
