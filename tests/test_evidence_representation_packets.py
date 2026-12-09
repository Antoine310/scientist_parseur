from hashlib import sha256
import json

import pytest

from scripts.prepare_evidence_representation_tasks import FORMATS, SYSTEM, prepare, questions
from scripts.run_evidence_representation_pilot import pilot


def test_questions_are_paired_without_the_oracle(tmp_path):
    contexts, target = tmp_path / "contexts", tmp_path / "packets"
    pilot(contexts)
    receipt = prepare(contexts, target)
    assert len(receipt["questions"]) == 8
    for question in questions():
        prefix = set()
        for mode, name in FORMATS.items():
            row = receipt["questions"][question["id"]]["packets"][mode]
            packet = (target / row["file"]).read_bytes()
            assert sha256(packet).hexdigest() == row["sha256"]
            messages = json.loads(packet)["messages"]
            assert messages[0] == {"role": "system", "content": SYSTEM}
            assert messages[1]["role"] == "user"
            head, context = messages[1]["content"].split("\n\nContext\n", 1)
            assert head.startswith(question["question"] + "\n")
            assert context == (contexts / question["case"] / name).read_text()
            prefix.add(head)
        assert len(prefix) == 1


def test_changed_context_is_refused_before_packets_are_written(tmp_path):
    contexts, target = tmp_path / "contexts", tmp_path / "packets"
    pilot(contexts)
    (contexts / "shared_cpu_memory/flat.json").write_text("{}")
    with pytest.raises(ValueError, match="paired context SHA256"):
        prepare(contexts, target)
    assert not target.exists()
