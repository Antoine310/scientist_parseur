"""Public targets and text-only baselines, independent of the answer sheets."""
import re
from hashlib import sha256
from pathlib import Path

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode


def targets(files):
    return sorted(Path(k).stem for k in files)


def lexical(files, target):
    require(target in targets(files), "unknown target")
    pattern = re.compile(rb"(?<![A-Za-z0-9_$])"+re.escape(target.encode())+rb"(?![A-Za-z0-9_$])")
    return {k: v.decode() for k, v in files.items() if pattern.search(v)}


def charge(enc, target, reply, parents=None):
    question = {"task": "direct_parent_types", "target": target}
    price = lambda data: len(enc.encode(encode(data).decode(), disallowed_special=()))
    row = dict(query=price(question), native=price(reply), sha256=sha256(encode(reply)).hexdigest())
    if parents is not None:
        row.update(parents=parents, projected=price(parents))
    return row


def witnesses(enc, files):
    raw = {name: buf.decode() for name, buf in files.items()}
    result = {}
    for target in targets(files):
        hits = lexical(files, target)
        owners = [name for name in targets(hits) if name != target]
        result[target] = dict(raw=charge(enc, target, raw),
                              lexical=dict(charge(enc, target, hits, owners), files=sorted(hits)))
    return result
