"""Check all H29 candidate messages against frozen full files and upward witnesses."""
from collections import Counter
from hashlib import sha256
from pathlib import Path

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require
from scripts.h27_reader import canonical
from scripts.h28_oracle import answers
from scripts.h28a_ledger import MANIFEST
from scripts.h29_reader import recover
from scripts.h29_reference import group
from scripts.oracle_evidence_representation import parse_json


def targets(blocks: dict) -> dict:
    by_target = {}
    for block, rows in blocks.items():
        for at, left, op, _, frames in rows:
            path = tuple((tuple(point), branch) for point, branch, _ in frames)
            by_target.setdefault((block, " ".join(left)), []).append((tuple(at), op, path))
    return by_target


def compare(body: bytes, indexed: bool, files: dict, reference: dict) -> None:
    decoded = recover(body, indexed=indexed)
    require(len(decoded) == len(files), "missing file")
    for result, (tag, (name, raw)) in zip(decoded, files.items(), strict=True):
        label, path, restored, entries = result
        require(tag == label and path == (name if tag else "") and restored == raw, "source changed")
        expected = targets(reference[name]) if indexed else {}
        require(list(entries.items()) == list(expected.items()), "lost or altered write or guard")


def check_schedule(cases: dict, plan: list) -> None:
    keys = sorted(answers())
    require(sorted(cases) == keys and len(plan) == 68, "unbalanced trial count")
    for offset, row in enumerate(plan):
        passage, j = divmod(offset, 34)
        i, pos = divmod(j, 2)
        key = keys[i]
        arm = "AI"[(i+pos+passage) % 2]
        require(canonical(row) == canonical(dict(case=key, arm=arm, passage=passage+1,
                                               sha256=cases[key]["arms"][arm]["sha256"])),
                "crossed assignment")


def audit(root: Path, pin: str, original: dict, packages: dict, witness: dict, enc) -> dict:
    blob = (root/"manifest.json").read_bytes()
    m = parse_json(blob)
    require(sha256(blob).hexdigest() == pin and blob == canonical(m)
            and m["schema"] == "h29_whole_files_v1" and m["h28"] == MANIFEST
            and m["execution"] == dict(authorized=False, generations=0, spend_nusd=0),
            "plan identity or authorization")
    check_schedule(m["cases"], m["schedule"])
    expected = {}
    for key, sources in packages.items():
        expected[key] = []
        for tag, (name, data) in sources.items():
            blocks = witness[name]
            expected[key].append(dict(file=name, tag=tag, sha256=sha256(data).hexdigest(),
                                      lines=len(data.splitlines()), octets=len(data), blocks=len(blocks),
                                      writes=sum(len(row) for row in blocks.values())))
    require(m["encoding"] == "cl100k_base" and canonical(m["files"]) == canonical(expected)
            and digest(m["boundaries"]) == "99f2910788cb8881e41ee2adac3b31fdd3c4fd47ddb29d5221ecdc071295d2e4",
            "source manifest or tokenizer drift")
    files, shared, counts = set(), {}, {}
    for case, (panel, prefix, a) in original.items():
        row = m["cases"][case]
        g = group(case)
        require(row["panel"] == panel and row["order"] == "AI" and set(row["arms"]) == set("ANI")
                and row["package"] == g and row["instruction"] == sha256(prefix).hexdigest(), "trial")
        for arm, rec in row["arms"].items():
            stem = rec["sha256"]
            require(len(stem) == 64 and all(c in "0123456789abcdef" for c in stem), "invalid pin")
            path = root/"messages"/(stem+".txt")
            require(not path.is_symlink() and path.is_file() and path.name not in files, "message identity")
            files.add(path.name)
            msg = path.read_bytes()
            n = len(enc.encode_ordinary(msg.decode()))
            require(rec == dict(sha256=sha256(msg).hexdigest(), input_tokens=n, bytes=len(msg))
                    and msg.startswith(prefix), "wrong input")
            body = msg[len(prefix):]
            require(shared.setdefault((g, arm), body) == body, "question-specific file context")
            if arm == "A":
                require(msg == a, "changed A")
            else:
                compare(body, arm == "I", packages[g], witness)
            counts.setdefault(panel, Counter())[arm] += n
    require(len(shared) == 39 and len(files) == 51 and not (root/"messages").is_symlink()
            and files == {p.name for p in (root/"messages").iterdir()}, "message population")
    require(m["per_pass"] == counts and m["scheduled_input_tokens"] ==
            2*sum(c["A"]+c["I"] for c in counts.values()), "trial cost drift")
    return m
