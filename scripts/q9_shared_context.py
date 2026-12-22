"""Generate a fifth presentation from audited Q8 C messages only."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns

from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.shared_context import compact, expand


def run(base, out, ranks):
    enc = tokenizer(ranks)
    raw = (base/"manifest.json").read_bytes()
    source = sha256(raw).hexdigest()
    assert source == "553ed17ef3dbee148bf367e203abbd9e06169b2f4ad6d4590d3b5e7921b4bf0d"
    (out/"messages").mkdir(parents=True)
    records, timing = {}, {}
    for family in json.loads(raw)["families"].values():
        for row in family["records"]:
            if row["arm"] != "C":
                continue
            key, code = row["case"], row["message_sha256"]
            message = (base/"messages"/(code+".txt")).read_bytes()
            assert sha256(message).hexdigest() == code and key not in records
            prompt, body = message.split(b"\n\n", 1)
            start = perf_counter_ns()
            packed = encode(compact(json.loads(body)))
            middle = perf_counter_ns()
            restored = encode(expand(json.loads(packed)))
            stop = perf_counter_ns()
            timing[key] = dict(pack_ns=middle-start, restore_ns=stop-middle)
            assert restored == body
            new = prompt+b"\n\n"+packed
            digest = sha256(new).hexdigest()
            (out/"messages"/(digest+".txt")).write_bytes(new)
            records[key] = dict(original=code, message_sha256=digest, arm="D", bytes=len(new),
                                input_tokens=len(enc.encode_ordinary(new.decode())))
    (out/"manifest.json").write_bytes(encode(dict(source=source, records=records)))
    (out/"timing.json").write_bytes(encode(timing))


if __name__ == "__main__":
    run(*(Path(x) for x in sys.argv[1:]))
