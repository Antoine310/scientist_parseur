"""Assignment-only source supplement for a scoped, trusted signal snapshot."""
from collections import defaultdict

from .native_ledger import keyed, require
from .operator_lookup import encode


def represented(doc: dict, writes: dict) -> dict:
    """Check all carriers before inferring absence. A path can repeat a FACT."""
    seen = {}
    for owner, group in doc["facts"].items():
        for label, fact in group.items():
            key = owner, int(label)
            row = writes[key]
            require(key not in seen and label == str(key[1]) and row["status"] == "physical"
                    and encode({k: fact[k] for k in row}) == encode(row), "changed FACT")
            seen[key] = "fact"
    for owner, group in doc["decisions"].items():
        for decision in group.values():
            for label, write in decision.get("writes", {}).items():
                key = owner, int(label)
                row = writes[key]
                require(label == str(key[1]) and decision["status"] == "local_paths"
                        and row["status"] == "physical" and row["operator"] == "<="
                        and row["lhs"] == [decision["target"]] and row["rhs"] == write["rhs"]
                        and row["span"] == write["span"], "changed DECISION")
                seen.setdefault(key, "decision")
    return seen


def supplement(doc: dict, delivery: dict, adapters: dict, written: dict, sources: dict) -> dict:
    """Use only the declared owners and files. Inputs must be pinned by the caller.

    sources maps global file indices to verified lists of lines. The output
    retains every site key even where a generate loop shares one spelling.
    """
    for report, schema in ((delivery, "native_delivery_v1"), (adapters, "native_refused_assignments_v1"),
                           (written, "native_written_operands_v1")):
        require(report["schema"] == schema and report["configuration_id"] == doc["configuration_id"]
                and report["population_sha256"] == delivery["population_sha256"], "snapshot identity")
    owners = set(doc["facts"])
    require(all(o and not any(ch.isspace() for ch in o) for o in owners), "owner spelling")
    labels = doc["files"]
    require(doc["schema"] == "signal_context_v3" and set(doc["decisions"]) <= owners
            and set(labels) == set(map(str, sources)) and len(set(labels.values())) == len(labels)
            and all(name and "\n" not in name for name in labels.values()),
            "view scope")

    def index(data):
        return keyed(r for r in data["items"] if r["instance"] in owners
                     and r.get("family", "assignment") == "assignment")

    writes, refused, lexical = map(index, (delivery, adapters, written))
    require(refused.keys() == {k for k, v in writes.items() if v["status"] == "refused"}
            and lexical.keys() == {k for k, v in refused.items() if v["role"] == "body"},
            "refusal partition")
    ports = keyed(doc["items"])
    external = set()
    for port in ports.values():
        require(port["parent"] in owners, "foreign parent")
        for path, slot in port.get("readers", []) + port.get("writers", []):
            if path in owners:
                require(str(slot) in doc["facts"][path], "dangling internal reference")
            else:
                external.add((path, slot))

    seen = represented(doc, writes)
    groups, connections = defaultdict(list), defaultdict(list)
    occupied = set()
    for key, row in sorted(writes.items()):
        owner, slot = key
        reason = None
        if key in refused:
            receipt = refused[key]
            reason = row["reason"]
            require(receipt["reason"] == reason, "changed refusal")
            if key not in lexical:
                require(receipt["status"] == "output_adapter" and receipt["role"] == "actual"
                        and receipt["direction"] == "Out" and reason == "no_syntax", "adapter")
                connection = receipt["connection"]
                port = ports.get((owner, connection))
                if port is not None:
                    require(port["direction"] == "Out" and port["port"] == receipt["port"], "output port")
                connections[owner].append((slot, connection if port else None))
                continue
            text = lexical[key]
            require(receipt["status"] == "body_residual" and text["status"] == "exact"
                    and text["previous"] == reason and reason.isidentifier(), "unqualified text")
            words = text["words"]
            span = [words[0][0], words[-1][0]]
        else:
            require(row["status"] == "physical", "unsupported assignment")
            span = row["span"]
        (i, start, col), (j, end, stop) = span
        require(i == j and i in sources and 1 <= start <= end <= len(sources[i])
                and (start, col) <= (end, stop) and min(col, stop) > 0, "source range")
        if key in seen:
            occupied.update((i, line) for line in range(start, end + 1))
        else:
            groups[owner, i, start, col, end, stop].append((slot, reason))

    blocks = []
    for (owner, i, start, col, end, stop), sites in sorted(groups.items()):
        for line in range(start, end + 1):
            require((i, line) not in occupied, "ambiguous source overlap")
            occupied.add((i, line))
        blocks.append(dict(owner=owner, file=labels[str(i)], start=start, columns=[col, stop],
                           sites=sites, lines=sources[i][start-1:end]))
    return dict(schema="assignment_supplement_v1", configuration_id=delivery["configuration_id"],
                population_sha256=delivery["population_sha256"], files=labels.copy(),
                blocks=blocks, adapters=dict(connections), external=sorted(external))


NOTICE = """Complément RTL discontinu. Gardes, ordre et temps incomplets. Ne pas déduire une exécution.
ADAPT instance slot:port = adaptateur refusé et slot PORT, - si parent externe.
SOURCE instance fichier, puis ligne slots texte original. Virgule = occurrences distinctes.
+ continue le bloc précédent. !motif = refus maintenu, texte seul."""


def render_patch(patch: dict) -> str:
    lines = [NOTICE, f"Références FACT externes sans définition locale = {len(patch['external'])}."]
    for owner, pairs in sorted(patch["adapters"].items()):
        fields = [f"{s}:{p if p is not None else '-'}" for s, p in pairs]
        lines.append(" ".join(["ADAPT", owner, *fields]))
    last = None
    for block in patch["blocks"]:
        group = block["owner"], block["file"]
        if group != last:
            lines.append(" ".join(["SOURCE", *group]))
            last = group
        tags = ",".join(str(slot) + ("!" + reason if reason else "") for slot, reason in block["sites"])
        for offset, raw in enumerate(block["lines"]):
            lines.append(f"{block['start']+offset} {'+' if offset else tags} {raw}")
    return "\n".join(lines)
