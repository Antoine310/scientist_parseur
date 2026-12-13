"""Find signal writes on stdio before consulting any line oracle."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from rtlprep.census_query import file_sha
from rtlprep.completeness_reference import digest
from scripts.check_conservation import authorize

QUESTIONS = {"prim_count": "err_q", "prim_packer": "pos_q", "cv32e40p_apu_disp": "apu_lat"}
EXPECTED = {"prim_count": [153, 155], "prim_packer": [91, 93, 95], "cv32e40p_apu_disp": [154, 157]}


async def discover(client, target):
    rows = []
    total = None
    for _ in range(32):
        reply = await client.call_tool("rtl_expressions", dict(signal=target, offset=len(rows), limit=2))
        if reply.is_error:
            raise ValueError("unavailable expressions")
        page = reply.structured_content
        if total is None:
            total = page["total"]
        if page["total"] != total or page["offset"] != len(rows) or not page["items"]:
            raise ValueError("incomplete page")
        rows.extend(page["items"])
        if any(row["target"] != target for row in rows):
            raise ValueError("wrong target")
        if page["next_offset"] is None:
            if len(rows) != total:
                raise ValueError("missing write")
            return [row["source"] for row in rows]
        if page["next_offset"] != len(rows):
            raise ValueError("page gap")
    raise ValueError("discovery budget")


async def window(client, source, radius, design, root, cfg, *, include_lines=False):
    name = Path(source["file"]).name
    line = source["line"]
    reply = await client.call_tool("rtl_source", dict(filename=name, line=line, radius=radius))
    if reply.is_error:
        raise ValueError("source unavailable")
    path, = [p for p in design.sources if p.name == name]
    relative = path.relative_to(root).as_posix()
    if Path(source["file"]).resolve() != path or file_sha(path) != cfg["opened_files_sha256"][relative]:
        raise ValueError("unbound source")
    text = path.read_text().splitlines()
    expected = [{"line": n, "text": text[n-1]} for n in range(max(1, line-radius), min(line+radius, len(text))+1)]
    data = reply.structured_content
    assert data["selected_line"] == line and Path(data["file"]) == path and data["lines"] == expected
    return dict(file=relative, line=line, radius=radius, first=expected[0]["line"], last=expected[-1]["line"],
                sha256=digest(expected), server_status=data["source_snapshot_status"],
                **({"lines": data["lines"]} if include_lines else {}))


def missing(windows, filename, begin, end):
    remaining = set(range(begin, end+1))
    for w in windows:
        if w["file"] == filename:
            remaining.difference_update(range(w["first"], w["last"]+1))
    return sorted(remaining)


async def context(client, target, design, root, cfg, sources, windows):
    top, name = target.rsplit(".", 1)
    reply = await client.call_tool("rtl_signal", dict(instance_path=top, name=name))
    assert not reply.is_error
    decl, = reply.structured_content["declarations"]
    assert decl["name"] == name and decl["instance_path"] == top
    origin = await window(client, decl["source"], 0, design, root, cfg)
    wide = [await window(client, s, 10, design, root, cfg) for s in sources]
    begin, end = {"err_q": (151, 157), "pos_q": (89, 97), "apu_lat": (152, 160),
                  "addr_inflight": (102, 114)}[name]
    short_gap = missing(windows, origin["file"], begin, end)
    wide_gap = missing(wide, origin["file"], begin, end)
    assert short_gap == ([102] if name == "addr_inflight" else []) and not wide_gap
    return dict(target=target, declaration=origin, narrow=windows, wide=wide, span=[begin, end],
                missing_narrow=short_gap, missing_wide=wide_gap)


async def probe(top, root, base, report, *, blocks=False):
    from mcp import Client, StdioServerParameters
    target = top + "." + QUESTIONS[top]
    cfg = report["configuration"]
    with TemporaryDirectory() as tmp:
        design = authorize(Path(tmp) / "design.json", top, root, cfg)
        params = StdioServerParameters(command=sys.executable, args=[
            "-m", "rtlprep", "mcp", "--index", str(base / "rtl_index.json"),
            "--graph", str(base / "rtl_dependencies.json"), "--manifest", str(design.manifest)])
        async with Client(params) as client:
            sources = await discover(client, target)
            windows = [await window(client, s, 3, design, root, cfg) for s in sources]
            assert sorted(x["line"] for x in windows) == EXPECTED[top]
            assert (await client.call_tool("rtl_expressions", dict(signal=target+"_absent"))).is_error
            result = dict(target=target, windows=windows)
            if blocks:
                result["contexts"] = [await context(client, target, design, root, cfg, sources, windows)]
                if top == "cv32e40p_apu_disp":
                    other = top + ".addr_inflight"
                    extra = await discover(client, other)
                    narrow = [await window(client, s, 3, design, root, cfg) for s in extra]
                    assert sorted(x["line"] for x in narrow) == [106, 111]
                    result["contexts"].append(await context(client, other, design, root, cfg, extra, narrow))
            return result
