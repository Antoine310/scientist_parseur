"""Re-elaborate the three public O8-C profiles from isolated, named source files."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile

from rtlprep.instance_parameters import InstanceParameters
from scripts.audit_o8_access import call, FIXTURE, PIN


def sources():
    base = (FIXTURE/"design.sv").read_bytes()
    assert sha256(base).hexdigest() == PIN
    yield "off", "audit_top", "design.sv", base
    yield "on", "audit_top", "design.sv", base.replace(b"EXTRA = 0", b"EXTRA = 1")
    yield "lanes", "lanes", "lanes.sv", (FIXTURE.parent/"o8c/lanes.sv").read_bytes()


def profiles():
    for key, top, filename, raw in sources():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/filename).write_bytes(raw)
            call("slang", "--disable-instance-caching", "--ast-json", "ast.json",
                 "--ast-json-source-info", "--top", top, filename, cwd=root)
            yield key, top, sha256(raw).hexdigest(), json.loads((root/"ast.json").read_bytes())


def check(key, ast):
    records = InstanceParameters(ast).report()
    if key == "lanes":
        expected = {"lanes.a": ("MASK", "1110", 1), "lanes.b": ("MASK", "0011", 12)}
    else:
        expected = {"audit_top": ("EXTRA", str(int(key == "on")), 11),
                    "audit_top.a.cell_i": ("INV", "1", 8), "audit_top.b.cell_i": ("INV", "1", 8)}
        if key == "on":
            expected["audit_top.optional_lane.spare"] = ("INV", "0", 1)
    assert len(records["items"]) == len(expected)
    for row in records["items"]:
        name, value, line = expected.pop(row["instance"])
        assert (row["name"], row["bits"], row["initializer"]["line"]) == (name, value, line)
        assert row["declaration"]["line"] == (11 if name == "EXTRA" else 1)
        assert row["shape"] == dict(width=len(value), signed=name == "MASK", four_state=name == "MASK")
    assert not expected
    return records


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps({key: dict(rtl_sha256=digest, parameters=check(key, ast))
                      for key, _, digest, ast in profiles()}, sort_keys=True))
