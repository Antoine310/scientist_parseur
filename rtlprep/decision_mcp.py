"""Optional stdio service. The operator pins the report and authorizes one source."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from typing import Any

from .decision_view import SourceView, read
from .native_ledger import require


def load(report, digest, profile, label, source):
    raw = report.read_bytes()
    require(sha256(raw).hexdigest() == digest, "report drift")
    packet = json.loads(raw)[profile]
    return SourceView(packet["flow"], profile, {label: packet["rtl_sha256"]},
                      {label: source.read_bytes()})


def main():
    from mcp.server import MCPServer
    from mcp.server.mcpserver.exceptions import ToolError
    from pydantic import StrictInt

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("digest")
    parser.add_argument("profile")
    parser.add_argument("label")
    parser.add_argument("source", type=Path)
    view = load(**vars(parser.parse_args()))
    server = MCPServer("RTLPrep local decisions")

    @server.tool(structured_output=True)
    def rtl_decision(target: str, stage: str = "summary", ref: str | None = None,
                     max_bytes: StrictInt = 4096, cursor: str | None = None) -> dict[str, Any]:
        """Local evidence only. Start with summary. For detail or rtl use its detail_ref
        as ref. Repeat with cursor on more, raise max_bytes on budget. Byte limit
        applies to canonical JSON only. No execution or global proof is implied.
        """
        try:
            return read(view, target, stage, ref, max_bytes, cursor)
        except ValueError as exc:
            raise ToolError(str(exc)) from exc

    server.run(transport="stdio")


if __name__ == "__main__":
    main()
