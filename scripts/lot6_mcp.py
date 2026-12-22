"""One experimental read-only stdio tool. Only the public snapshot is loaded."""
from pathlib import Path
import sys
from typing import Any

from rtlprep.ablation import Navigation


def serve(path: Path, digest: str):
    from mcp.server import MCPServer
    from mcp.server.mcpserver.exceptions import ToolError

    navigation = Navigation.load(path, digest)
    server = MCPServer("RTLPrep navigation control")

    @server.tool(structured_output=True)
    def rtl_lookup(owner: str, port: str, mode: str, ref: str | None = None) -> dict[str, Any]:
        """Find physical candidates, then repeat with ref to read their source."""
        try:
            return navigation.read(owner, port, mode, ref)
        except ValueError as exc:
            raise ToolError(str(exc)) from exc

    server.run(transport="stdio")


if __name__ == "__main__":
    serve(Path(sys.argv[1]), sys.argv[2])
