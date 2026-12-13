import pytest

from rtlprep.rq_links import Unsupported, addresses, package_link


def test_package_link_rejects_collision_and_contradiction():
    decl = dict(kind="Parameter", addr=1, name="K", type="logic[1:0]", isLocal=True,
                isPort=False, isBody=True, value="2'b11", initializer=dict(
                    kind="Conversion", type="logic[1:0]", operand=dict(
                        kind="IntegerLiteral", type="bit[1:0]", value="2'b11")))
    node = dict(kind="NamedValue", symbol="1 K", type="logic[1:0]")
    ast = [decl]
    packages = {"1": ("p", decl)}
    assert package_link(ast, node, addresses(ast), packages)["declaration"] == "/0"
    for mutation in [dict(symbol="1 Y"), dict(constant="2'b01"), dict(type="logic")]:
        with pytest.raises(Unsupported):
            package_link(ast, dict(node, **mutation), addresses(ast), packages)
    ast.append(dict(decl))
    with pytest.raises(Unsupported):
        package_link(ast, node, addresses(ast), packages)
