from hashlib import sha256
import json

from scripts.prepare_citation_abstention_pilot import GUIDANCE, MODES, SYSTEM, prepare, questions


def test_packet_ablation_changes_only_the_declared_axes(tmp_path):
    out = tmp_path / "prepared"
    receipt = prepare(out)
    assert len(receipt["questions"]) == 8
    for task in questions():
        row = receipt["questions"][task["id"]]
        users = set()
        for mode, (constrained, guided) in MODES.items():
            raw = (out / task["id"] / f"{mode}.json").read_bytes()
            assert sha256(raw).hexdigest() == row["packets"][mode]
            packet = json.loads(raw)
            assert packet["messages"][0]["content"] == SYSTEM + (GUIDANCE if guided else "")
            users.add(packet["messages"][1]["content"])
            categories = packet["response_format"]["json_schema"]["schema"]["properties"]["citations"]
            assert "minItems" not in categories
            assert categories["items"] == ({"type":"string","enum":task["context"]} if constrained else {"type":"string"})
        assert len(users) == 1
        user, = users
        context = user.split("\n\nContext\n", 1)[1]
        assert sha256(context.encode()).hexdigest() == row["context_sha256"]
        assert [x["id"] for x in json.loads(context)["items"]] == task["context"]
        assert row["sources"].keys() == set(task["context"])
