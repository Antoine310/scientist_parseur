from collections import Counter
from pathlib import Path
import subprocess
import sys

import pytest

from rtlprep.ablation import LIMITS, Navigation, bodies, sha
from rtlprep.operator_lookup import encode
from scripts.lot6_audit import count, exchanges
from scripts.lot6_build import PLAN, SEAL, protocol
from scripts.lot6_pairs import paired, slots
from scripts.lot6_replay import measure

OWNER = "top.first"
RAW = "module m(input wire a);\n  assign b = a;\n  assign c = a;\nendmodule\n"


def example():
    return dict(scope={"files": {"m.sv": sha(RAW.encode())}}, sources={"m.sv": RAW},
                index={"instances": {OWNER: dict(file="m.sv", sites={"7": {"at": [2, 10]}},
                       ports={"a": dict(symbol=OWNER+".a", direction="In"),
                              "b": dict(symbol=OWNER+".b", direction="Out")})}},
                syntax={"m.sv": dict(words={"a": [2, 3], "b": [2]},
                                      statements=[[2, 10, "b", ["a"]], [3, 10, "c", ["a"]]])},
                relations=dict(schema="structural_relations/1", scope="test",
                               records=[dict(slot=7, instance=OWNER, kind="blocking",
                                             target=OWNER+".b", reads=[OWNER+".a"])]))


def nav(data):
    return Navigation(data, sha(encode(data)))


def test_seal_and_offline_only(tmp_path):
    plan = protocol()
    assert (plan["mode"], plan["api_calls"], plan["spend_nusd"]) == ("offline_development", 0, 0)
    assert sha(PLAN.read_bytes()) == SEAL
    assert sha(Path("scripts/lot5_oracles.py").read_bytes()) == plan["oracle_sha256"]
    assert sum(p["ports"] for p in plan["profiles"].values()) == 108
    for field in ("api_calls", "search", "static_inputs", "limits", "claims", "future"):
        path = tmp_path / "edited"
        path.write_bytes(encode({**plan, field: None}))
        with pytest.raises(ValueError, match="protocol"):
            protocol(path)


def test_future_slots_are_paired_without_model_or_family_names():
    plan = protocol()["future"]
    order = slots(plan)
    assert len(order) == 144 and len({r["cell"][:3] for r in order}) == 12
    assert Counter(r["cell"][:2] for r in order).most_common()[-1][1] == 24
    for first, last in zip(order[::2], order[1::2]):
        assert first["cell"] == last["cell"] and first["first"] + last["first"] == 1
        assert first["repetition"] == 0 and last["repetition"] == 1
    with pytest.raises(ValueError):
        slots(dict(plan, status="allowed"))


def test_one_factor_and_independent_decoding():
    data = example()
    claim = {"file": "m.sv", "property": "b == a"}
    proof = dict(claim_sha256=sha(encode(claim)), source_sha256=sha(RAW.encode()),
                 verdict="proved locally", negative_control="refuted")
    texts = bodies(data, claim, proof)
    assert list(texts) == protocol()["static"]
    assert texts["index"].startswith(texts["raw"])
    assert "2   assign b = a;" in texts["raw"]
    assert all(texts[k].startswith(texts["index"]) for k in ("links", "columns", "table"))
    assert texts["claim"].startswith(texts["links"]) and texts["proof"].startswith(texts["claim"])
    assert all("proved locally" not in v for k, v in texts.items() if k != "proof")
    for field in proof:
        with pytest.raises(ValueError, match="certificate"):
            bodies(data, claim, dict(proof, **{field: "different"}))


@pytest.mark.parametrize("method,lines", [("lexical", [2, 3]), ("syntax", [2, 3]),
                                          ("active_syntax", [2]), ("relations", [2])])
def test_query_and_exact_return_to_source(method, lines):
    service = nav(example())
    first = service.read(OWNER, "a", method)
    assert first["lines"] == lines and first["known"] == len(lines)
    second = service.read(OWNER, "a", method, first["ref"])
    assert second["rtl"] == [[i, RAW.splitlines()[i-1]] for i in lines]
    assert service.read(OWNER, "b", method)["lines"] == [2]
    with pytest.raises(ValueError, match="foreign"):
        service.read(OWNER, "b", method, first["ref"])


def test_empty_is_not_absence_and_ref_is_bound_to_snapshot():
    data = example()
    view = nav(data)
    ref = view.read(OWNER, "a", "relations")["ref"]
    data["relations"]["records"][0]["reads"] = []
    updated = nav(data)
    result = updated.read(OWNER, "a", "relations")
    assert result["lines"] == [] and result["status"] == "no_direct_hit" and result["ref"] is None
    with pytest.raises(ValueError, match="foreign"):
        updated.read(OWNER, "a", "relations", ref)
    with pytest.raises(ValueError, match="foreign"):
        view.read(OWNER, "a", "active_syntax", ref)
    with pytest.raises(ValueError, match="unknown"):
        view.read(OWNER, "missing", "relations")


@pytest.mark.parametrize("error", ["foreign", "changed", "duplicate", "omission", "line"])
def test_no_stale_or_partial_read(error):
    data = example()
    if error == "changed":
        data["sources"]["m.sv"] += "\n"
    if error == "duplicate":
        data["relations"]["records"] *= 2
    if error == "omission":
        data["relations"]["records"].clear()
    if error == "line":
        data["index"]["instances"][OWNER]["sites"]["7"]["at"][0] = 100
    with pytest.raises(ValueError):
        if error == "foreign":
            Navigation(data, "0"*64)
        else:
            nav(data).read(OWNER, "a", "relations")


def test_budget_does_not_return_a_prefix():
    data = example()
    text = "a\n" * 65
    data["sources"]["m.sv"] = text
    data["scope"]["files"]["m.sv"] = sha(text.encode())
    data["syntax"]["m.sv"]["words"]["a"] = list(range(1, 66))
    row = nav(data).read(OWNER, "a", "lexical")
    assert row["known"] == 65 and row["status"] == "budget" and "lines" not in row
    text = "a" * LIMITS["reply_bytes"]
    data["scope"]["files"]["m.sv"] = sha(text.encode())
    data["sources"]["m.sv"] = text
    data["syntax"]["m.sv"]["words"]["a"] = [1]
    service = nav(data)
    ref = service.read(OWNER, "a", "lexical")["ref"]
    row = service.read(OWNER, "a", "lexical", ref)
    assert row["status"] == "budget" and "rtl" not in row


def test_complete_message_budget_and_no_optimistic_rounding():
    class Characters:
        encode_ordinary = staticmethod(list)

    raw = "école"
    result = measure(raw, Characters, [4, 5])
    assert result["fits"] == [5] and result["size"] == 6 and result["tokens"] == 5
    assert count(raw.encode(), Characters, [4, 5], result) == 5
    with pytest.raises(ValueError):
        count(raw.encode(), Characters, [4, 5], dict(result, fits=[4, 5]))


def test_rejected_empty_query_kept_in_denominator():
    gold = {(OWNER, "a"): dict(expected=[], lines={"syntax": [], "relations": []})}
    row = dict(query=dict(owner=OWNER, port="a"),
               search=dict(syntax=dict(fits=[2], tokens=2), relations=dict(fits=[2, 1], tokens=1)))
    args = (["syntax", "relations"], "search", [1, 2], gold)
    result = paired([row], *args)
    assert result["1"]["retrieval"] == {"right_only": 1}
    assert result["1"]["common_delta"] is None
    assert result["2"]["common_delta"] == -1 and result["2"]["retrieval"] == {"both": 1}
    for bad in ([], [row, row]):
        with pytest.raises(ValueError):
            paired(bad, *args)


@pytest.mark.parametrize("bad", ["args", "rtl", "omitted", "extra", "reference"])
def test_exchange_auditor_rejects_drift(bad):
    service = nav(example())
    q = dict(owner=OWNER, port="a", file="m.sv")
    args = dict(owner=OWNER, port="a", mode="relations")
    turns = []
    for _ in range(2):
        reply = service.read(**args)
        turns.append(dict(arguments=args.copy(), reply=reply, sdk_bytes=900))
        args["ref"] = reply.get("ref")
    params = (q, "relations", {"lines": {"relations": [2]}}, RAW.splitlines(), turns, service.identity)
    assert len(exchanges(*params)) == 2
    if bad == "args":
        turns[0]["arguments"]["port"] = "b"
    if bad == "rtl":
        turns[1]["reply"]["rtl"][0][1] += "!"
    if bad == "omitted":
        turns.pop()
    if bad == "extra":
        turns.append(turns[0])
    if bad == "reference":
        turns[0]["reply"]["ref"] = "wrong"
    with pytest.raises(ValueError):
        exchanges(*params)


def test_generation_path_does_not_load_reference_answers():
    code = ("import sys, scripts.lot6_replay, scripts.lot6_mcp; "
            "assert not {'scripts.lot5_oracles', 'scripts.lot6_audit'} & sys.modules.keys()")
    subprocess.run([sys.executable, "-c", code], check=True, timeout=15)
