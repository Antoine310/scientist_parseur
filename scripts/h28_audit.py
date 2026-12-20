"""Read-only checks on candidate messages. No simulator, prompt generator or paid client."""
from collections import Counter
from hashlib import sha256
import re

from rtlprep.native_ledger import require
from scripts.h27_lexical_reader import recover
from scripts.h27_reader import canonical
from scripts.h28_oracle import answers, review
from scripts.oracle_evidence_representation import parse_json


def sha(data):
    return sha256(data).hexdigest()


def source_rows(text):
    rows = {}
    for line in text.splitlines():
        match = re.fullmatch(r"([LOSTM]:[1-9][0-9]*) (.*)", line)
        if match:
            name, code = match.groups()
            require(name not in rows, "repeated source line")
            rows[name] = code
    return rows


def compare(views, sources, blocks, required):
    """Check original lines, common wiring and exact source evidence after both rewrites."""
    raw, target, p, q = (views[a] for a in "ABPQ")
    full = {f"{tag}:{n}": line for tag, data in sources.items()
            for n, line in enumerate(data.decode().splitlines(), 1)}
    require(list(source_rows(raw).items()) == list(full.items()), "raw lines changed")
    short = source_rows(target)
    require(set(required) <= short.keys() and short.items() <= full.items(), "missing or changed evidence")
    covered, cited = set(), set()
    for b in blocks:
        tag = b["tag"]
        covered.update(f"{tag}:{n}" for n in range(b["first"], b["last"]+1))
        require(p.count(b["P"].decode()) == q.count(b["Q"].decode()) == 1
                and recover(b["Q"], sha(b["P"])) == b["P"], "crossed process")
        writes = parse_json(b["P"])["writes"]
        cited.update(f"{tag}:{w[1][1]}" for w in writes)
    wiring = [(k, v) for k, v in short.items() if k not in covered]
    require(covered <= short.keys() and set(required) <= cited | (short.keys()-covered)
            and list(source_rows(p).items()) == list(source_rows(q).items()) == wiring,
            "changed wiring or lost write citation")


def audit_order(cases, schedule):
    names = sorted(answers())
    require(sorted(cases) == names and len(schedule) == len(names)*8, "trial population")
    starts = Counter()
    for i, name in enumerate(names):
        arms = "ABPQ" if name.startswith(("lsu", "sram")) else "ABRF"
        cells = cases[name]["arms"]
        require(set(cells) == set(arms), "missing arm")
        orders = []
        for j in range(2):
            start = (j*len(names)+i)*4
            rows = schedule[start:start+4]
            order = "".join(r["arm"] for r in rows)
            require(sorted(order) == sorted(arms), "arm multiplicity")
            for row in rows:
                a = row["arm"]
                require(row == dict(case=name, arm=a, passage=j+1, sha256=cells[a]["sha256"]),
                        "assignment mismatch")
            orders.append(order)
        rotation = i % 4
        require(orders[0] == arms[rotation:]+arms[:rotation] and orders[0][::-1] == orders[1],
                "order bias")
        starts[orders[0][0]] += 1
    return dict(starts)


def check_messages(folder, cases, enc):
    require(folder.is_dir() and not folder.is_symlink(), "invalid candidate directory")
    files = set()
    for case, entry in cases.items():
        prefixes, identities = set(), set()
        for arm, cell in entry["arms"].items():
            pin = cell["sha256"]
            require(re.fullmatch("[a-f0-9]{64}", pin), "invalid message name")
            path = folder/(pin+".txt")
            require(path.is_file() and not path.is_symlink(), "missing message")
            data = path.read_bytes()
            require(sha(data) == pin and len(data) == cell["bytes"]
                    and len(enc.encode_ordinary(data.decode())) == cell["input_tokens"], "altered message")
            prefix, sep, body = data.partition(b"\n\n")
            require(bool(sep and body) and sha(prefix+sep) == entry["instruction"], "partial assignment")
            prefixes.add(prefix)
            identities.add(pin)
            files.add(path.name)
        fallback = case in ("wild0", "wild1")
        require(len(prefixes) == 1 and len(identities) == 4-int(fallback) and entry["fallback"] is fallback,
                "unexpected replication")
        if fallback:
            require(entry["arms"]["F"] == entry["arms"]["R"], "lost fallback")
    require(files == {p.name for p in folder.iterdir()} and len(files) == 66, "candidate directory drift")


def check_totals(manifest):
    cases = manifest["cases"]
    totals = Counter()
    populations = Counter()
    for entry in cases.values():
        populations[entry["panel"]] += 1
        for arm, cell in entry["arms"].items():
            totals[entry["panel"], arm] += cell["input_tokens"]
    require(dict(populations) == {"pilot": 8, "cpu": 3, "cv32e40p": 3, "cva6-rv64": 3}
            and manifest["scheduled_input_tokens"] == 2*sum(totals.values()), "panel counts or cost")
    observed = {}
    for panel, summary in manifest["per_pass"].items():
        require(populations[panel] == summary["questions"], "panel size")
        for arm, counts in summary["arms"].items():
            sizes = [c["arms"][arm]["input_tokens"] for c in cases.values() if c["panel"] == panel]
            require(counts["largest"] == max(sizes) and counts["over"] == {
                str(cap): len([n for n in sizes if n > cap]) for cap in (8192, 32768, 65536)},
                "window counts")
            observed[panel, arm] = counts["total"]
    require(observed == dict(totals), "input totals")


def verify(root, pin, enc):
    raw = (root/"manifest.json").read_bytes()
    require(sha(raw) == pin, "changed experiment")
    manifest = parse_json(raw)
    require(canonical(manifest) == raw and manifest["execution"] == dict(
        api_calls=0, spend_nusd=0, model=None, output_tokens=None, total_tokens=None, authorized=False),
        "unexpected execution")
    audit_order(manifest["cases"], manifest["schedule"])
    check_messages(root/"messages", manifest["cases"], enc)
    check_totals(manifest)
    expected = answers()
    require(sha(canonical(expected)) == manifest["keys_sha256"], "changed key")
    for case, row in expected.items():
        mock = dict(row, why="à relire")
        require(review(case, canonical(mock))["status"] == "review"
                and review(case, canonical(mock)[:-1])["status"] == "invalid", "review drift")
        for field in row:
            changed = dict(mock, **{field: [] if row[field] else ["?"]})
            require(review(case, canonical(changed))["status"] == "mismatch", "false acceptance")
    return manifest


if __name__ == "__main__":
    from pathlib import Path
    import sys

    from rtlprep.offline_tokens import tokenizer

    expected = "d6fb29962e62269a5424e82fa47a1886f470d0a06e648080d2c28fa31643e118"
    result = verify(Path(sys.argv[1]), expected, tokenizer(Path(sys.argv[2])))
    print(expected, len(result["cases"]), len(result["schedule"]), result["scheduled_input_tokens"])
