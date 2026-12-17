"""Reconcile per-origin ancestor links against an independent table of source sites."""
import json

from rtlprep.inverse_hierarchy import structural_impact
from scripts.check_inverse_hierarchy import profiles


def verify(extra, path):
    index = json.loads(path.read_bytes())
    expected = [
        ("audit_top.a.cell_i", "audit_top.a.cell_i", "audit_top.a", 1, 8),
        ("audit_top.a.cell_i", "audit_top.a", "audit_top", 2, 14),
        ("audit_top.b.cell_i", "audit_top.b.cell_i", "audit_top.b", 1, 8),
        ("audit_top.b.cell_i", "audit_top.b", "audit_top", 2, 15),
    ]
    if extra:
        expected.append(("audit_top.optional_lane.spare", "audit_top.optional_lane.spare",
                         "audit_top", 1, 18))
    result = {}
    for depth in (1, 2):
        subset = [e for e in expected if e[3] <= depth]
        report = structural_impact(index, "store_bit", depth=depth)
        assert report["known"] == len(subset)
        assert report["summary"]["distinct_ancestors"] == len({e[2] for e in subset})
        assert report["summary"]["depth_frontiers"] == (2 if depth == 1 else 0)
        observed = []
        for row in report["items"]:
            edge = row["origin"], row["child"], row["ancestor"], row["depth"], row["via"]["line"]
            assert row["ancestor_module"] == ("audit_top" if edge[2] == "audit_top" else "channel")
            assert row["boundary"] == ("root" if edge[2] == "audit_top" else
                                       "depth_limit" if depth == 1 else "continues")
            observed.append(edge)
        assert observed == subset
        result[depth] = dict(summary=report["summary"], links=observed)
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps({extra: dict(rtl_sha256=digest, depths=verify(extra, path))
                      for extra, path, digest in profiles()}, sort_keys=True))
