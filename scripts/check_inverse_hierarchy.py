"""Native probes for the frozen O8-B occurrence oracle."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from rtlprep.inverse_hierarchy import instances_of
from rtlprep.operator_lookup import encode
from scripts.audit_o8_access import call, FIXTURE, PIN


def profiles():
    raw = (FIXTURE/"design.sv").read_bytes()
    assert sha256(raw).hexdigest() == PIN
    for extra in (0, 1):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            source = raw.replace(b"EXTRA = 0", b"EXTRA = 1") if extra else raw
            (folder/"design.sv").write_bytes(source)
            (folder/"design.json").write_bytes((FIXTURE/"design.json").read_bytes())
            call(sys.executable, "-m", "rtlprep", "index", folder/"design.json", "--out", folder/"out")
            yield extra, folder/"out/rtl_index.json", sha256(source).hexdigest()


def verify(extra, path):
    raw = json.loads(path.read_bytes())
    result = instances_of(raw, "store_bit")
    expected = [("a.cell_i", "a", 8, 24), ("b.cell_i", "b", 8, 24)]
    if extra:
        expected.append(("optional_lane.spare", "", 18, 15))
    assert result["snapshot_sha256"] == sha256(encode(raw)).hexdigest()
    assert result["known"] == len(expected) and result["summary"]["anchored_locations"] == 1+extra
    for row, (leaf, owner, line, col) in zip(result["items"], expected, strict=True):
        assert row["path"] == "audit_top."+leaf
        assert row["parent"] == ("audit_top."+owner).rstrip(".")
        assert row["parent_module"] == ("channel" if owner else "audit_top")
        assert row["generate_scopes"] == ([] if owner else ["optional_lane"])
        assert row["definition_source"]["line"] == 1
        loc = row["source"]
        assert (loc["line"], loc["column"]) == (line, col)
        assert Path(loc["file"]).resolve() == (path.parents[1]/"design.sv").resolve()
    assert instances_of(raw, "ghost")["summary"]["status"] == "not_in_index"
    assert instances_of(raw, "audit_top")["summary"]["roots"] == 1
    # Export portable measurements without the temporary build directory.
    return dict(summary=result["summary"], paths=[r["path"] for r in result["items"]],
                anchors=[[r["source"][k] for k in ("line", "column")] for r in result["items"]])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps({extra: dict(rtl_sha256=digest, **verify(extra, path))
                      for extra, path, digest in profiles()}, sort_keys=True))
