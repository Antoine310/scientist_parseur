"""Corpus and independent coordinate oracle for two-axis packed transfers."""
from collections import Counter
import re

from scripts.oracle_non_selection_equality import numeric
from scripts.oracle_non_selection_literal_mux_pr168 import dereference, fingerprint, residual, source_location
from scripts.oracle_non_selection_predicates import target_name


EXPECTED = {
    "core": (10, 3, 1248, 132, "6db7419ae93797139dbdf144e8eb9785a12457992b3b9ece52fef04f68365391",
             175, "5804ca45b399eb595878625f62be774e71aede152b8bfcb0fada54d0419bf2b8"),
    "alu": (1, 0, 0, 8, "29f1c31618c750043ef3f5325a05cc28b1851f5c4144b9702a3c0e4a11152405",
            15, "3bef3cf0220adefffb3e11bd2555775c5d698f87dae2232036e257750a391f74"),
}
PACKED = re.compile(r"logic\[(\d+):(\d+)\]\[(\d+):(\d+)\]")


def verify(design, report, rows, ast):
    eligible = {}
    for row in rows:
        node = dereference(ast, row["ast_path"])
        if (PACKED.fullmatch(node["left"]["type"])
                and node["right"]["kind"] in ("NamedValue", "UnbasedUnsizedIntegerLiteral")):
            eligible[row["ast_path"]] = row
    admitted, refused, paths = [], Counter(), set()
    fixture = {}
    pairs = values = checks = 0
    for row in report["items"]:
        path = row["ast_path"]
        original = eligible.pop(path)
        assert original == {k: v for k, v in row.items() if k not in ("reason", "candidate")}
        assert ("candidate" in row) != ("reason" in row)
        node = dereference(ast, path)
        lhs, rhs = node["left"], node["right"]
        if "reason" in row:
            assert lhs["kind"] == "MemberAccess"
            refused[row["reason"]] += 1
            continue
        model, owner = row["candidate"], row["instance"]
        dtype = lhs["type"]
        target = lhs["symbol"].split(" ", 1)[1]
        a, b, c, d = map(int, PACKED.fullmatch(dtype).groups())
        stride, width = abs(c - d) + 1, (abs(a - b) + 1) * (abs(c - d) + 1)
        coordinates = [[b + i // stride * (1 if a >= b else -1), d + i % stride * (1 if c >= d else -1)]
                       for i in range(width)]
        assert model["declared_axes"] == [[a, b], [c, d]]
        assert model["target"] == {"signal": target_name(ast, path, owner, lhs), "type": dtype}
        assert model["nonblocking"] is node["isNonBlocking"]
        assert model["guard_feasibility"] == model["functional_influence"] == "not_proven"
        assert model["coordinate_order"] == "least_significant_first_rightmost_axis_fastest"
        assert lhs["type"] == node["type"] == rhs["type"]
        if rhs["kind"] == "NamedValue":
            descriptor = rhs["symbol"].split(" ", 1)[1]
            assert model["source"] == {"signal": target_name(ast, path, owner, rhs), "type": dtype}
            expected = [{"target_indices": ij, "source_indices": ij} for ij in coordinates]
            pairs += width
            inverse = {tuple(ij): bit for bit, ij in enumerate(coordinates)}
            for row_mapping in model["coordinates"]:
                assert inverse[tuple(row_mapping["source_indices"])] == inverse[tuple(row_mapping["target_indices"])]
                checks += 1
        else:
            val = numeric(rhs["value"])
            assert val in (0, (1 << width) - 1)
            descriptor = bool(val)
            assert model["source"] == {"fill": int(descriptor)}
            expected = [{"target_indices": ij, "literal_bit": int(descriptor)} for ij in coordinates]
            values += width
            checks += width
        assert model["coordinates"] == expected
        admitted.append([path, owner, row["context"], target, descriptor, dtype, coordinates, node["isNonBlocking"]])
        paths.add(path)
        fixture[source_location(row)[1]] = (target, descriptor, width, node["isNonBlocking"])
    assert not eligible and not report["historical_graph_promoted"] and report["new_historical_edges"] == 0
    assert report["counts"] == {"sites": len(paths) + sum(refused.values()), "admitted": len(paths),
                               "refused": sum(refused.values()), "source_target_pairs": pairs,
                               "literal_coordinates": values, "refusals_by_reason": dict(refused)}
    remaining = residual([row for row in rows if row["ast_path"] not in paths])
    if design == "fixture":
        assert fixture == {
            13: ("copy_o", "word_i", 6, False), 14: ("filled_o", True, 6, False), 15: ("sampled_o", False, 6, True),
        }, (fixture, refused)
        assert refused == {"not_named_packed_transfer_target": 1}
    else:
        actual = (len(admitted), sum(refused.values()), pairs, values, fingerprint(admitted),
                  remaining["sites"], remaining["path_instance_sha256"])
        assert actual == EXPECTED[design], (actual, refused)
    return remaining, checks
