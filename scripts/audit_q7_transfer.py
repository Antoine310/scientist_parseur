"""Read back the exported pilot without invoking its message producer."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.compact_paths import expand
from rtlprep.offline_tokens import tokenizer, RANK_SHA
from scripts.q7_cases import CASES, PINS


def audit(folder, enc, *, single_edge=False):
    def load(name):
        return json.loads((folder/name).read_bytes())

    report, keys = load("manifest.json"), load("evaluation.json")
    assert report["ranks_sha256"] == RANK_SHA and set(report["families"]) == set(CASES)
    costs, seen = {}, set()
    for top, cases in CASES.items():
        family = report["families"][top]
        source = (Path(__file__).resolve().parents[1]/"benchmarks"/"q7"/(top+".sv")).read_bytes()
        assert sha256(source).hexdigest() == PINS[top] == family["rtl_sha256"]
        assert sha256((folder/(top+".json")).read_bytes()).hexdigest() == family["snapshot_sha256"]
        lines = source.decode().splitlines()
        assert len(family["records"]) == 4*len(cases)
        for i, (level, inputs, answer) in enumerate(cases):
            key = top+str(i)
            seen.add(key)
            assert keys["answers"][key]["expected"] == answer
            traces = keys["traces"][key]
            assert len(traces) == (2 if level == 4 else 1)
            assert [v[0] if min(v) == max(v) else None for v in zip(*traces, strict=True)] == answer
            current = [r for r in family["records"] if r["case"] == key]
            assert sorted(r["arm"] for r in current) == sorted("FTRC")
            assert len({r["prompt_sha256"] for r in current}) == 1
            views = {}
            for r in current:
                arm, code = r["arm"], r["message_sha256"]
                raw = (folder/"messages"/(code+".txt")).read_bytes()
                assert sha256(raw).hexdigest() == code and len(raw) == r["bytes"]
                count = len(enc.encode(raw.decode(), disallowed_special=()))
                assert count == r["input_tokens"]
                costs[code] = count
                prompt, body = raw.decode().split("\n\n", 1)
                assert sha256(prompt.encode()).hexdigest() == r["prompt_sha256"]
                assert json.dumps(inputs, separators=(",", ":")) in prompt
                if arm in "FT":
                    numbered = {int(s.split(" ", 1)[0]): s.split(" ", 1)[1] for s in body.splitlines()}
                    assert all(lines[n-1] == text for n, text in numbered.items())
                    assert (len(numbered) == len(lines)) == (arm == "F" or level >= 3)
                    assert all(n in numbered for group in keys["answers"][key]["witnesses"] for n in group)
                else:
                    bundle = json.loads(body)
                    assert set(bundle) == {"paths", "controls", "outputs", "decisions"}
                    assert all(p["snapshot_sha256"] == family["snapshot_sha256"]
                               for group in bundle.values() for p in group)
                    assert len(bundle["outputs"]) == min(level, 3)
                    assert bool(r["event_gaps"]) == (top == "relay" and not single_edge)
                    status = "local_paths" if single_edge else "not_in_view"
                    assert all(p["status"] == status for p in bundle["decisions"])
                    views[arm] = bundle
            views["C"]["paths"] = [expand(p) if "format" in p else p for p in views["C"]["paths"]]
            assert views["R"] == views["C"]
    assert seen == set(keys["answers"]) == set(keys["traces"])
    assert {p.stem for p in (folder/"messages").iterdir()} == set(costs)
    print("Distinct messages and their combined input tokens", len(costs), sum(costs.values()))


if __name__ == "__main__":
    audit(Path(sys.argv[1]), tokenizer(Path(sys.argv[2])))
