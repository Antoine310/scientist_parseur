import shutil

import pytest

from rtlprep.rq_population import partition, reconcile
from scripts.check_slice_writers import FIX, measure

pytestmark = pytest.mark.skipif(not shutil.which("slang"), reason="slang unavailable")


def test_substitution_at_equal_count(tmp_path):
    _, report, _, _ = measure(FIX / "guard_pairs.sv", tmp_path / "run")
    result = partition(report)
    result["items"]["missing"] = result["items"].popitem()[1]
    with pytest.raises(ValueError, match="membership"):
        reconcile(report, result)


def test_operand_order_matters():
    from rtlprep.rq_expressions import compare_tree
    def lit(x):
        return dict(kind="IntegerLiteral", value=str(x))

    def projected(x):
        return dict(kind="literal", literal_kind="IntegerLiteral", value=str(x))

    src = dict(kind="BinaryOp", op="Subtract", left=lit(2), right=lit(1))
    dst = dict(kind="binary", operator="Subtract", left=projected(2), right=projected(1))
    assert compare_tree(src, dst, None, lambda *_: None) == "match"
    dst["left"], dst["right"] = dst["right"], dst["left"]
    assert compare_tree(src, dst, None, lambda *_: None) == "mismatch"


def test_changed_guard_branch_and_untyped_conversion(tmp_path):
    from rtlprep.rq_control import conditionals
    from rtlprep.rq_expressions import compare_tree
    from scripts.check_conservation import load
    ast, report, index, _ = measure(FIX / "guard_pairs.sv", tmp_path / "run")
    graph = load(tmp_path / "run/slang/rtl_dependencies.json")
    result = partition(report)
    conditionals(ast, report, index, graph, result)
    assert sum(r["status"] == "match" for r in result["items"].values()) == 4
    graph["expressions"]["items"][0]["guards"][0]["branch"] = "else"
    conditionals(ast, report, index, graph, result)
    assert sum(r["status"] == "mismatch" for r in result["items"].values()) == 1
    src = dict(kind="Conversion", operand=dict(kind="IntegerLiteral", value="1"))
    dst = dict(kind="conversion", ast_kind="Conversion",
               operand=dict(kind="literal", literal_kind="IntegerLiteral", value="1"))
    assert compare_tree(src, dst, None, lambda *_: None) == "partial"


def test_one_altered_event_among_replicas(tmp_path):
    from rtlprep.rq_control import processes
    from scripts.check_conservation import load
    ast, report, index, _ = measure(FIX / "guard_pairs.sv", tmp_path / "run")
    graph = load(tmp_path / "run/slang/rtl_dependencies.json")
    result = partition(report)
    processes(ast, report, index, graph, result)
    evt, = [r for r in result["items"].values() if r["family"] == "signal_event"]
    assert evt["status"] == "match" and evt["signal"] == "guard_pairs.clk"
    graph["expressions"]["items"][1]["events"][0]["edge"] = "NegEdge"
    processes(ast, report, index, graph, result)
    assert evt["status"] == "mismatch"


def test_discovery_rejects_missing_second_page():
    import asyncio
    from types import SimpleNamespace
    from scripts.discover_rq_source import discover

    class Broken:
        async def call_tool(self, name, args):
            return SimpleNamespace(is_error=False, structured_content=dict(
                offset=0, items=[dict(target="m.q", source={})], total=2, next_offset=None))

    with pytest.raises(ValueError, match="missing write"):
        asyncio.run(discover(Broken(), "m.q"))


def test_wrong_file_and_gap_do_not_complete_context():
    from scripts.discover_rq_source import missing
    windows = [dict(file=f, first=a, last=b) for f, a, b in [("a", 1, 3), ("b", 1, 9), ("a", 5, 9)]]
    assert missing(windows, "a", 1, 9) == [4]


def test_unmodeled_member_is_not_assumed_equal():
    from rtlprep.rq_expressions import compare_tree
    status = compare_tree(dict(kind="MemberAccess"), dict(kind="member"), None, lambda *_: None)
    assert status == "partial"


def test_delta_rejects_configuration_drift_and_keeps_regressions(tmp_path):
    from rtlprep.rq_population import delta
    _, report, _, _ = measure(FIX / "guard_pairs.sv", tmp_path / "run")
    before, after = partition(report), partition(report)
    key = next(iter(before["items"]))
    before["items"][key]["status"] = "match"
    after["items"][key]["status"] = "mismatch"
    assert delta(report, before, after)["changes"] == {key: ["match", "mismatch"]}
    after["configuration"] = "other"
    with pytest.raises(ValueError, match="changed reference"):
        delta(report, before, after)
