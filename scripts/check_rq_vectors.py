"""Directed local input spaces for prim_packer. Independent formulas from pinned RTL."""
from rtlprep.capture_omissions import at
from rtlprep.completeness_reference import digest


def oracle(line, kind):
    for i in range(32):
        if line in (66, 158):
            if kind == "UnaryOp":
                yield dict(i=i), [i, i+1 if line == 66 else i-1]
            else:
                yield dict(i=i), (1 if kind == "BinaryOp" else i)
        elif line == 160:
            yield dict(i=i), i
        elif line in (67, 159):
            for bit in (0, 1):
                vector = dict(i=i, mask_i=bit << i)
                if line == 67 and kind == "BinaryOp":
                    for count in range(64):
                        yield dict(vector, inmask_ones=count), (count+bit) % 64
                else:
                    yield vector, bit
        else:
            raise ValueError("unexpected loop line")


def vectors(site, node):
    return [v for v, _ in oracle(site["source"]["line"], node["kind"])]


def validate(ast, result):
    total = 0
    for key, receipt in result["facts"].items():
        if receipt["evidence"] != "local_vectors":
            continue
        site = result["sites"][key]
        node = at(ast, site["ast_path"])
        inputs, expected = zip(*oracle(site["source"]["line"], node["kind"]))
        assert receipt["inputs_sha256"] == digest(inputs)
        assert receipt["outputs_sha256"] == digest(expected)
        assert receipt["count"] == len(inputs)
        total += len(inputs)
    assert total == 4448
