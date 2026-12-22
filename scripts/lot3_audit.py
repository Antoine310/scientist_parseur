"""Read the emitted G text independently, reconcile with the census, then price."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.hybrid_source import NOTICE
from rtlprep.native_ledger import keyed, require
from rtlprep.offline_tokens import tokenizer
from rtlprep.raw_anchors import lex, source_bytes
from scripts.h11_search import numbered
from scripts.h13_messages import BASE, FILES, INTRO
from scripts.h14_unfiltered import KEY, SCOPE
from scripts.h15_compare import GUIDE
from scripts.h15_tables import restore
from scripts.lot3_hybrid import WHOLE, inputs


def decode(text: str, sources: dict) -> tuple[dict, dict, set, int]:
    """Recover (owner, slot) to source ranges from the visible text alone."""
    header, *rows = text.split("\n")
    prefix = "Références FACT externes sans définition locale = "
    require(header.startswith(prefix) and header.endswith("."), "external notice")
    external = int(header[len(prefix):-1])
    links, spans, used = {}, {}, set()
    owner = name = current = None
    for row in rows:
        first, second, rest = row.split(" ", 2)
        if first == "ADAPT":
            for pair in rest.split():
                label, link = pair.split(":")
                key = second, int(label)
                require(key not in links, "duplicate adapter")
                links[key] = None if link == "-" else int(link)
            current = None
        elif first == "SOURCE":
            owner, name = second, rest
            require(name in sources, "foreign file")
            current = None
        else:
            line = int(first)
            require(owner and 1 <= line <= len(sources[name]) and sources[name][line-1] == rest,
                    "changed source line")
            require((name, line) not in used, "duplicate source line")
            used.add((name, line))
            if second == "+":
                require(current and current[2] + 1 == line, "broken continuation")
                current[2] = line
            else:
                current = [name, line, line]
                for tag in second.split(","):
                    slot, mark, reason = tag.partition("!")
                    key = owner, int(slot)
                    require(key not in spans and (not mark or reason.isidentifier()), "duplicate or invalid site")
                    spans[key] = (current, reason or None)
    return links, spans, used, external


def source_tokens(raw: bytes) -> tuple[dict, list]:
    stream, errors = lex(raw)
    require(not errors, "lexical diagnostics")
    return {pos: i for i, pos in enumerate(stream)}, [v[2] for v in stream.values()]


def check_sites(data: dict, doc: dict, patch: str, raw: dict, labels: dict, owners: set, h16: bool) -> dict:
    c, context = data["native-census"], data["nba-decisions"]
    require(doc["files"] == labels and doc["configuration_id"] == c["configuration_id"]
            and doc["schema"] == context["schema"], "wrong metadata")
    require(doc["facts"] == {o: context["facts"][o] for o in owners}
            and doc["decisions"] == {o: context["decisions"].get(o, {}) for o in owners if h16 or o in context["decisions"]}
            and doc["items"] == [p for p in context["items"] if p["parent"] in owners], "changed tables")
    lines = {k: v.decode().splitlines() for k, v in raw.items()}
    links, spans, used, external = decode(patch, lines)
    refs = {(o, s) for p in doc["items"] for o, s in p.get("readers", []) + p.get("writers", [])
            if o not in owners}
    require(external == len(refs) and all(str(s) in context["facts"][o] for o, s in refs),
            "external references")
    facts = {(o, int(s)) for o, g in doc["facts"].items() for s in g}
    decisions = {(o, int(s)) for o, g in doc["decisions"].items() for d in g.values()
                 for s in d.get("writes", {})} - facts
    expected = {(o, s): (role, at) for o in owners
                for s, (kind, role, at) in enumerate(c["instances"][o]["sites"]) if kind == "assignment"}
    carriers = Counter(k for group in (facts, decisions, spans, links) for k in group)
    require(carriers == Counter(expected.keys()), "site omission or duplicate")
    writes = keyed(r for r in data["native-delivery"]["items"] if r["family"] == "assignment")
    adapters = keyed(data["native-adapters"]["items"])
    written = keyed(data["native-written"]["items"])
    ports = keyed(context["items"])
    receipts = {}
    counts = Counter(fact=len(facts), decision_only=len(decisions), external=external, lines=len(used))
    for k, (role, anchor) in expected.items():
        w = writes[k]
        if k in links:
            a = adapters[k]
            p = ports[k[0], a["connection"]]
            require(role == "actual" and w["status"] == "refused" and w["reason"] == "no_syntax"
                    and a["status"] == "output_adapter" and p["direction"] == "Out"
                    and p["port"] == a["port"] and p["source"] == anchor, "wrong adapter")
            visible = p["parent"] in owners
            require(links[k] == (a["connection"] if visible else None), "adapter visibility")
            counts["port" if visible else "external_port"] += 1
            continue
        require(role == "body", "unexpected site")
        if w["status"] == "refused":
            rec = written[k]
            require(k in spans and rec["status"] == "exact" and rec["previous"] == w["reason"],
                    "refusal promotion")
            words = [word for _, word in rec["words"]]
            start, end = rec["words"][0][0], rec["words"][-1][0]
            counts["lexical_only"] += 1
        else:
            require(w["status"] == "physical", "unknown coverage")
            words = w["lhs"] + [w["operator"]] + w["rhs"]
            start, end = w["span"]
            if k in spans:
                counts["added"] += 1
        require(start == anchor and end[0] == start[0], "wrong anchor")
        label = labels[str(start[0])]
        if label not in receipts:
            receipts[label] = source_tokens(raw[label])
        by_pos, tokens = receipts[label]
        a, b = by_pos[tuple(start[1:])], by_pos[tuple(end[1:])]
        require(tokens[a:b+1] == words, "raw token mismatch")
        if k in spans:
            require(spans[k] == ([label, start[1], end[1]], w.get("reason")), "wrong supplement")
        else:
            require(all((label, line) not in used for line in range(start[1], end[1]+1)), "duplicated text")
    return dict(counts)


def price(files: dict, base: str, hybrid: str, enc, h16: bool) -> dict:
    variants = dict(A=numbered(files, files, None),
                    plain="\n".join("\n".join([f, *files[f]]) for f in sorted(files)),
                    F=base, G=hybrid)
    costs = {k: len(enc.encode_ordinary(text)) for k, text in variants.items()}
    result = dict(encoder="cl100k_base", bodies=costs, sha256=sha256(hybrid.encode()).hexdigest())
    if h16:
        plan = json.loads((BASE.parent / "h15/plan.json").read_bytes())
        questions = json.loads((BASE / "questions.json").read_bytes())
        require(len(questions) == 12 and costs["plain"] == plan["unnumbered_body_tokens"], "baseline")
        result["prompts"] = []
        for i, (_, question) in enumerate(questions):
            for arm, body in variants.items():
                text = f"{INTRO}\n{question}\n{body}"
                row = dict(i=i, a=arm, n=len(enc.encode_ordinary(text)), sha=sha256(text.encode()).hexdigest())
                if arm in ("A", "F"):
                    require(row in plan["prompts"], "changed control")
                result["prompts"].append(row)
        result["totals"] = {k: sum(r["n"] for r in result["prompts"] if r["a"] == k) for k in variants}
    return result


def audit(reports: Path, root: Path, stem: str, path: Path, ranks: Path) -> dict:
    data = inputs(reports, stem)
    c = data["native-census"]
    h16 = stem == "cva6-rv64"
    owners = set(SCOPE) if h16 else set(c["instances"])
    names = FILES if h16 else {f: f for f in c["files"]}
    labels = {str(c["files"].index(f)): code for code, f in names.items()}
    raw = {code: source_bytes(root, f, c["configuration"]["files"][f]) for code, f in names.items()}
    text = path.read_bytes().decode()
    base, patch = text.split("\n" + NOTICE + "\n")
    prefix = (KEY if h16 else WHOLE) + "\n" + GUIDE + "\n"
    require(base.startswith(prefix), "legend")
    doc = restore(base[len(prefix):])
    counts = check_sites(data, doc, patch, raw, labels, owners, h16)
    files = {f: raw[code].decode().splitlines() for code, f in names.items()}
    result = price(files, base, text, tokenizer(ranks), h16)
    if h16:
        from scripts.h13_score import rubric
        from scripts.h16_audit import anchors
        targets = [group for row in rubric() for group in row]
        before = anchors(doc)
        _, _, added, _ = decode(patch, {k: v.decode().splitlines() for k, v in raw.items()})
        after = before | {f"{code}:{n}" for code, n in added}
        result["line_hits"] = [sum(bool(t & lines) for t in targets) for lines in (before, after)]
    return dict(result, counts=counts, configuration_id=c["configuration_id"],
                population_sha256=c["population_sha256"])


if __name__ == "__main__":
    reports, root, stem, path, ranks = sys.argv[1:]
    print(json.dumps(audit(Path(reports), Path(root), stem, Path(path), Path(ranks)), sort_keys=True, indent=2))
