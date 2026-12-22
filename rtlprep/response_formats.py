"""Offline context formats. Every variant carries the entire pool and legend."""
from .native_ledger import require
from .operator_lookup import encode


def render(packet: dict, mode: str) -> bytes:
    if mode == "json":
        return encode(packet)
    header = {k: v for k, v in packet.items() if k not in ("pool", "answers")}
    if mode == "table":
        columns = sorted({tuple(sorted(a)) for a in packet["answers"]})
        rows = [[columns.index(tuple(sorted(a))), *[a[k] for k in sorted(a)]]
                for a in packet["answers"]]
        return encode(dict(header, pool=packet["pool"], columns=columns, rows=rows,
                           rule="Row starts with zero-based columns index followed by values."))
    require(mode in ("text", "hybrid"), "format")
    lines = [mode.encode()+b" "+encode(header)]
    for key in ("pool", "answers"):
        for i, row in enumerate(packet[key]):
            label = f"{key} {i}".encode()
            if key == "pool" or mode == "hybrid":
                lines.append(label+b" "+encode(row))
            else:
                lines.append(label)
                for k, v in sorted(row.items()):
                    lines.append(encode(k)+b"\t"+encode(v))
    return b"\n".join(lines)
