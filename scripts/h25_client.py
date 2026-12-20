"""A reference agent adapter and a fail-closed receiver of actual SDK text blocks."""
from collections import Counter, defaultdict
from contextlib import asynccontextmanager
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode


def unpack(message: bytes, query: dict, columns: list, scope: str, start: int, total: int | None):
    require(len(message) <= query["max_bytes"], "oversize message")
    wrapper = json.loads(message)
    page = json.loads(wrapper["content"])
    require(message == encode(dict(role="tool", tool_call_id="h25", content=encode(page).decode())),
            "noncanonical message")
    count, rows = page["total"], page["rows"]
    require(type(count) is int and (total is None or count == total) and type(rows) is list
            and all(type(r) is list and len(r) == len(columns) for r in rows), "page shape")
    end = start + len(rows)
    require(end <= count and (rows or count == start == 0), "page made no progress")
    token = None if end == count else f"{end}.{digest([query, end])}"
    expected = dict(query, columns=columns, scope=scope, start=start, total=count,
                    rows=rows, cursor=token, stop="end" if token is None else "more")
    require(encode(page) == encode(expected), "query, extent or continuation changed")
    return rows, token, count


class Receiver:
    def __init__(self, client, identity: dict, scope: str, columns: list):
        self.client, self.identity = client, identity
        self.scope, self.columns = scope, columns
        self.stats = defaultdict(Counter)
        self.transcript = sha256()

    async def get(self, label: str, group=None, key=None, negatives=False, max_bytes=4096, *, anchor=None):
        args = dict(group=group, key=key, negatives=negatives, max_bytes=max_bytes)
        query = dict(self.identity, **args)
        columns = ["group", "rows"] if group is None else self.columns
        scope = self.scope
        if query["view"] == "writes" and key is not None:
            query["anchor"] = anchor
            columns, scope = ["section", "content"], "syntax_only_requires_all_pages"
        counts = self.stats[label]
        counts["requests"] += 1
        collected = []
        total, cursor = None, None
        while True:
            result = await self.client.call_tool("rtl_context", dict(args, cursor=cursor))
            require(not result.is_error and len(result.content) == 1
                    and result.content[0].type == "text" and result.structured_content is None,
                    "SDK result shape")
            message = encode(dict(role="tool", tool_call_id="h25", content=result.content[0].text))
            rows, cursor, total = unpack(message, query, columns, scope, len(collected), total)
            self.transcript.update(message + b"\n")
            counts["messages"] += 1
            counts["mcp_result_bytes"] += len(encode(result.model_dump(
                mode="json", by_alias=True, exclude_none=True)))
            counts["tool_bytes"] += len(message)
            counts["largest_message"] = max(counts["largest_message"], len(message))
            if not collected:
                counts["first_rows"] += len(rows)
                counts["first_complete"] += cursor is None
            collected.extend(rows)
            if cursor is None:
                require(len(collected) == total, "truncated selection")
                counts["delivered"] += total
                return collected

    def summary(self):
        return dict(self.identity, sdk="mcp==2.3.0", messages=dict(self.stats),
                    transcript_sha256=self.transcript.hexdigest())


@asynccontextmanager
async def connect(snapshot: dict, identity: dict, scope: str, columns: list):
    from importlib.metadata import version
    from mcp import Client, StdioServerParameters

    require(version("mcp") == "2.3.0", "SDK drift")
    with TemporaryDirectory() as work:
        path = Path(work) / "snapshot.json"
        raw = encode(snapshot)
        path.write_bytes(raw)
        fingerprint = sha256(raw).hexdigest()
        args = ["-m", "rtlprep.context_mcp", str(path), fingerprint]
        params = StdioServerParameters(command=sys.executable, args=args, cwd=work,
                                       env={"PYTHONPATH": str(Path(__file__).resolve().parents[1])})
        async with Client(params) as client:
            yield Receiver(client, dict(identity, snapshot=fingerprint), scope, columns)
