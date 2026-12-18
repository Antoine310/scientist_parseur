"""CI sees a toy example only."""
import json

from rtlprep.native_ledger import require
from scripts.h_isolation import render


def check():
    task = dict(id="PRIVATE_ID", initial=None, oracle="KEY",
                steps=[dict(a=0, b=1, d=3, answer="LEAK")])
    message = render(b"test", b"// first\n\n// third\n", task)
    require(not any(x in message for x in (b"PRIVATE_ID", b"KEY", b"LEAK")), "leak")
    obj = json.loads(message)
    require(obj["source"] == ["1 // first", "2 ", "3 // third"], "line count")
    return dict(control="synthetic", fields=sorted(obj), lines=len(obj["source"]))


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True))
