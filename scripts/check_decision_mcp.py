"""Compare the real stdio client and Python responses byte for byte."""
import asyncio
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from rtlprep.decision_view import read
from rtlprep.operator_lookup import encode
from scripts.audit_o8_summaries import source
from scripts.check_decision_pages import check
from scripts.check_decision_sources import views


async def run(folder, root):
    from mcp import Client, StdioServerParameters

    history = check(folder)
    report = folder/"decisions.json"
    digest = sha256(report.read_bytes()).hexdigest()
    result = {}
    panel = list(views(folder))
    for key, cases in history.items():
        name = "lanes.sv" if key == "lanes" else "design.sv"
        path = root/name
        path.write_bytes(source(key))
        args = ["-m", "rtlprep.decision_mcp", str(report), digest, key, name, str(path)]
        target = next(iter(cases))
        view = next(v for k, v, t, _ in panel if k == key and t == target)
        foreign = next(ref for k, _, _, ref in panel if k != key)
        turns = [pair for steps in cases.values() for pair in steps]
        for q in [dict(target="ghost"), dict(target=target, max_bytes=320)]:
            turns.append((q, read(view, **q)))
        assert turns[-1][1]["stop"] == "budget"
        invalid = [dict(target=target, stage="detail", ref=foreign),
                   dict(target=target, cursor="invalid"),
                   dict(target=target, max_bytes=1), dict(target=target, max_bytes=True),
                   dict(target=target, stage="../source"), dict(target=target, stage="rtl")]
        async with Client(StdioServerParameters(command=sys.executable, args=args)) as client:
            for query, expected in turns:
                reply = await client.call_tool("rtl_decision", query)
                assert not reply.is_error and encode(reply.structured_content) == encode(expected)
            for query in invalid:
                failure = await client.call_tool("rtl_decision", query)
                assert failure.is_error, query
                if "ref" in query:
                    assert "foreign reference" in failure.content[0].text
        result[key] = dict(matched=len(turns), refused=len(invalid),
                           transcript_sha256=sha256(encode(turns)).hexdigest())
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    with TemporaryDirectory() as temp:
        print(json.dumps(asyncio.run(run(Path(sys.argv[1]), Path(temp))), sort_keys=True))
