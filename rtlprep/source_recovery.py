"""Measure access to a line, separately from availability of all premises."""
from hashlib import sha256
from pathlib import Path

from .index import get_source_context


def recover(result, design, root):
    files = {path.relative_to(root).as_posix(): path for path in design.sources}
    texts = {}
    for name, path in files.items():
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != result["opened"].get(name):
            raise ValueError("unbound source bytes")
        texts[name] = raw.decode("utf-8").splitlines()
    cache = {}
    for item in result["items"]:
        if item["outside_reason"]:
            continue
        item["source_line"] = "unavailable"
        anchor = item["source"]
        if not anchor or anchor["file"] not in files:
            item["source_refusal"] = "no_declared_anchor"
            continue
        name, line = anchor["file"], anchor["line"]
        key = name, line
        if key not in cache:
            try:
                excerpt = get_source_context(design.sources, Path(name).name, line, 0)
            except ValueError:
                cache[key] = None
            else:
                text = texts[name][line-1]
                if (Path(excerpt["file"]) != files[name] or excerpt["selected_line"] != line
                        or excerpt["lines"] != [{"line": line, "text": text}]):
                    raise ValueError("incorrect source return")
                cache[key] = sha256(text.encode()).hexdigest()
        if cache[key] is None:
            item["source_refusal"] = "ambiguous_or_invalid_line"
        else:
            item.update(source_line="verified", line_sha256=cache[key])
    return len(cache)
