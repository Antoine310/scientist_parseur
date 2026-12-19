"""Read the emitted artifacts against the frozen lot 5 examples and physical files."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.ablation import BOUNDARY, GUIDES, sha
from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.port_reader import canonical, parse, unpack
from rtlprep.raw_anchors import source_bytes
from scripts.lot6_build import SEAL, protocol
from scripts.lot6_pairs import paired, slots


def reference_index(old: dict) -> tuple[dict, list]:
    """Recover the expected public fields from the independently pinned previous report."""
    symbols, instances, records = set(), {}, []
    refusals = {(r["instance"], r["slot"]): r["reason"] for r in old["delivery_refusals"]}
    for owner, edges in sorted(old["graph"].items()):
        ports, sites = {}, {}
        group = sorted((r for r in old["rows"] if r["owner"] == owner), key=lambda r: r["port"])
        for r in group:
            slot, formal, arg = r["connection"], r["symbol"], r["actual"]
            symbols.add(formal)
            i, line, col = r["pin"]
            ports[r["port"]] = dict(direction=r["direction"], slot=slot, symbol=formal,
                                    pin=[old["files"][i], line, col], refusal=r["refusal"])
            row = dict(instance=owner, slot=slot, reads=[], target=None, kind="excluded")
            if arg:
                symbols.add(arg)
                driver = arg if r["direction"] == "In" else formal
                row.update(kind="binding", reads=[driver], target=formal if driver == arg else arg)
            records.append(row)
        for e in edges:
            slot = e["slot"]
            sites[str(slot)] = dict(at=e["at"], refusal=refusals.get((owner, slot)))
            records.append(dict(kind="nba" if e["nba"] else "blocking", instance=owner, slot=slot,
                                target=e["target"], reads=e["reads"]))
            symbols.add(e["target"])
            symbols.update(e["reads"])
        instances[owner] = dict(file=group[0]["file"], ports=ports, sites=sites)
    return dict(instances=instances, symbols=sorted(symbols)), records


def verify_texts(out, root, profile, old, claim, texts):
    scope = dict(configuration=old["configuration"], population=old["population"],
                 files={p: old["checksums"][p] for p in profile["files"]})
    raw, physical = canonical(scope), {}
    for name, digest in scope["files"].items():
        content = source_bytes(root, name, digest)
        physical[name] = content.decode()
        raw += f"\nFICHIER {name}\n".encode() + b"".join(
            str(i).encode() + b" " + line for i, line in enumerate(content.splitlines(True), 1))
    require(texts["raw"] == raw, "different RTL")
    index, rows = reference_index(old)
    require(texts["index"] == raw + b"\nINDEX\n" + canonical(index), "different index")
    expected = dict(schema="structural_relations/1", scope=sha(canonical(scope)), records=rows)
    for arm, codec in (("links", "R2"), ("table", "R4"), ("columns", "R3")):
        prefix = texts["index"] + b"\n" + GUIDES[codec].encode() + b"\n"
        require(texts[arm].startswith(prefix) and
                canonical(unpack(codec, texts[arm][len(prefix):])) == canonical(expected), "relation drift")
    require(texts["claim"] == texts["links"] + "\nPROPOSITION À ÉVALUER\n".encode() + canonical(claim),
            "claim drift")
    cert = (out/"proof.json").read_bytes()
    expected_hashes = {}
    for name, verdict in (("positive", "no model found: SUCCESS!"), ("negative", "model found: FAIL!")):
        expected_hashes[name] = sha((out/"sat"/(name + ".sv")).read_bytes())
        log = (out/"sat"/(name + ".log")).read_text()
        require(log.count("SAT proof finished") == 1 and "SAT proof finished - " + verdict in log,
                "missing proof control")
    require(parse(cert) == dict(tool="Yosys 0.71+50", source_sha256=scope["files"][claim["file"]],
            harness_sha256=expected_hashes, claim_sha256=sha(canonical(claim)),
            method="binary combinational SAT", verdict="proved locally", negative_control="refuted",
            excludes=["X/Z", "CPU reachability"])
            and texts["proof"] == texts["claim"] + b"\nCERTIFICAT LOCAL\n" + cert, "proof drift")
    snapshot = parse((out/"snapshot.json").read_bytes())
    syntax = snapshot.pop("syntax")
    require(syntax.keys() == {r["file"] for r in old["rows"]}
            and canonical(snapshot) == canonical(dict(scope=scope, sources=physical, index=index,
                                                    relations=expected)), "public projection drift")
    return physical


def count(buf, enc, caps, receipt):
    n = len(enc.encode_ordinary(buf.decode()))
    require(canonical(receipt) == canonical(dict(sha256=sha(buf), tokens=n, size=len(buf),
            fits=[cap for cap in caps if n <= cap])), "token receipt")
    return n


def exchanges(query, mode, old, lines, turns, identity):
    hits = old["lines"][mode]
    args = dict(owner=query["owner"], port=query["port"], mode=mode)
    token = sha(canonical([identity, query["owner"], query["port"], mode, hits])) if hits else None
    base = dict(file=query["file"], scope=BOUNDARY, known=len(hits))
    answers = [[args, dict(base, status="candidates" if hits else "no_direct_hit", lines=hits, ref=token)]]
    if hits:
        answers.append([dict(args, ref=token), dict(base, status="source", rtl=[[i, lines[i-1]] for i in hits])])
    require(len(turns) == len(answers), "missing or extra call")
    for turn, pair in zip(turns, answers):
        require(turn.keys() == {"arguments", "reply", "sdk_bytes"}
                and canonical([turn["arguments"], turn["reply"]]) == canonical(pair)
                and turn["sdk_bytes"] >= len(canonical(pair[1])), "transport drift")
    return answers


def audit(out: Path, root: Path, ranks: Path, stem: str, reference: Path) -> dict:
    plan = protocol()
    profile = plan["profiles"][stem]
    require(sha(Path(__file__).with_name("lot5_oracles.py").read_bytes()) == plan["oracle_sha256"],
            "manual oracle drift")
    buf = reference.read_bytes()
    require(sha(buf) == profile["reference_sha256"], "development set drift")
    old = parse(buf)
    gold = {(r["owner"], r["port"]): r for r in old["rows"]}
    raw = (out/"replay.json").read_bytes()
    replay = parse(raw)
    identity = sha((out/"snapshot.json").read_bytes())
    texts = {m: (out/(m+".txt")).read_bytes() for m in plan["static"]}
    require(replay["snapshot"] == identity and replay["plan"] == SEAL and replay["refusals"] == 4
            and replay["texts"] == {m: sha(t) for m, t in texts.items()}
            and len(gold) == len(replay["rows"]) == profile["ports"], "replay identity")
    physical = verify_texts(out, root, profile, old, plan["claims"][stem], texts)
    enc = tokenizer(ranks)
    costs = {m: Counter() for m in plan["static"] + plan["search"]}
    pairs = {k: Counter() for k in plan["search"]}
    identical = 0
    for row in replay["rows"]:
        q = row["query"]
        r = gold.pop((q["owner"], q["port"]))
        require(q == {k: r[k] for k in ("owner", "port", "direction", "file")}
                and row["static"].keys() == texts.keys() and row["search"].keys() == pairs.keys(), "arm drift")
        prefix = plan["prompt"].encode() + b"\n" + canonical(q) + b"\n"
        for arm, body in texts.items():
            n = count(prefix + body, enc, plan["static_inputs"], row["static"][arm])
            costs[arm]["tokens"] += n
            costs[arm].update(map(str, row["static"][arm]["fits"]))
        payloads = {}
        for mode, trial in row["search"].items():
            turns = trial["turns"]
            answers = exchanges(q, mode, r, physical[q["file"]].splitlines(), turns, identity)
            payloads[mode] = [dict(reply, ref=None) for _, reply in answers]
            buf = prefix + b"\n".join(map(canonical, answers))
            n = count(buf, enc, plan["retrieval_inputs"], {k: v for k, v in trial.items() if k != "turns"})
            costs[mode].update(tokens=n, calls=len(turns), sdk_bytes=sum(t["sdk_bytes"] for t in turns),
                               reply_bytes=sum(len(canonical(v)) for _, v in answers))
            costs[mode].update(map(str, trial["fits"]))
            wanted, got = set(r["expected"]), set(answers[0][1]["lines"])
            pairs[mode].update(exact=int(got == wanted), extra=len(got - wanted), missed=len(wanted - got))
            for cap in trial["fits"]:
                pairs[mode][str(cap)] += got == wanted
        identical += payloads["active_syntax"] == payloads["relations"]
    require(not gold and all(pairs[m]["exact"] == old["stats"]["by_method"][m]["exact"]
                             for m in pairs), "oracle disagreement")
    contrasts = {}
    gold = {(r["owner"], r["port"]): r for r in old["rows"]}
    for name, arms in plan["contrasts"].items():
        if name == "interface":
            require(arms == plan["transports"], "transport pair")
            continue
        channel = "static" if arms[0] in texts else "search"
        caps = plan["static_inputs"] if channel == "static" else plan["retrieval_inputs"]
        contrasts[name] = paired(replay["rows"], arms, channel, caps, gold)
    order = slots(plan["future"])
    require(len(order) == 144 and len({r["cell"] for r in order}) == 72, "future cells")
    return dict(schema="lot6_audit_v1", plan=SEAL, profile=stem, replay=sha(raw), costs=costs,
                contrasts=contrasts, future_order_sha256=sha(canonical(order)),
                search=pairs, equal_active_relations=identical, api_calls=0, model_output_tokens=None)


if __name__ == "__main__":
    out, root, ranks, stem, reference = sys.argv[1:]
    print(canonical(audit(Path(out), Path(root), Path(ranks), stem, Path(reference))).decode())
