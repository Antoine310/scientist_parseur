"""Optional per-file physical line widths. No lexer, source text or token labels."""
from pathlib import Path
import re

from .completeness_reference import digest
from .native_ledger import require
from .raw_anchors import source_bytes


def widths(raw: bytes) -> list[int]:
    """Lengths include the terminator. Keep the final, possibly empty, line."""
    result = []
    start = 0
    for match in re.finditer(rb"\r\n|\n|\r", raw):
        require(len(result) < 2_000_000, "line limit")
        result.append(match.end() - start)
        start = match.end()
    result.append(len(raw) - start)
    return result


def line_index(root: Path, configuration: dict) -> dict:
    files = configuration["files"]
    result, count = [], 0
    for name in sorted(files):
        sizes = widths(source_bytes(root, name, files[name]))
        count += len(sizes)
        require(count <= 4_000_000, "line index budget")
        result.append(sizes)
    return dict(schema="line_widths_v1", configuration_id=digest(configuration), widths=result)
