"""Read the experiment contexts and compare their exact information."""
from hashlib import sha256
import json

from rtlprep.evidence_catalog import fields, require, validate
from rtlprep.evidence_verify import invalid_constant, strict_object


def parse_json(raw):
    return json.loads(raw, object_pairs_hook=strict_object, parse_constant=invalid_constant)


def decode_text(raw):
    blocks = raw.decode("utf-8").removesuffix("\n").split("\n\n")
    require(len(blocks) >= 6 and blocks[0].startswith("# Evidence catalog\nschema_version = ")
            and blocks[5] == "## Evidence items", "text view section order")
    version = parse_json(blocks[0].removeprefix("# Evidence catalog\nschema_version = "))
    tables = {}
    for block in blocks[1:5]:
        title, *rows = block.split("\n")
        require(title.startswith("## Shared "), "text view table heading")
        name = title.removeprefix("## Shared ")
        require(name not in tables, "duplicate shared text table")
        tables[name] = []
        for number, line in enumerate(rows, start=1):
            prefix = f"- {number} = "
            require(line.startswith(prefix), "text table reference sequence")
            tables[name].append(parse_json(line.removeprefix(prefix)))
    items = []
    for block in blocks[6:]:
        title, *rows = block.split("\n")
        require(title.startswith("### "), "text view item heading")
        entry = {"id": parse_json(title.removeprefix("### "))}
        for line in rows:
            key, separator, value = line.removeprefix("- ").partition(" = ")
            require(line.startswith("- ") and separator and key not in entry, "invalid or repeated text field")
            entry[key] = parse_json(value)
        items.append(entry)
    return {"schema_version": version, "tables": tables, "items": items}


def expand(view):
    require(fields(view, "schema_version tables items") and isinstance(view["items"], list),
            "invalid factored view fields")
    tables = view["tables"]
    require(fields(tables, "subject archive assumptions limits") and
            all(isinstance(table, list) for table in tables.values()), "invalid shared tables")
    used = {name: set() for name in tables}

    def resolve(name, number):
        require(type(number) is int and 1 <= number <= len(tables[name]), f"unresolved {name} reference")
        used[name].add(number)
        return tables[name][number - 1]

    expanded = []
    for row in view["items"]:
        require(fields(row, "id subject kind verdict claim scope assumptions limits metrics archive pointer"),
                "invalid factored item fields")
        archive = resolve("archive", row["archive"])
        require(fields(archive, "repository revision run_id artifact_id archive_sha256 report report_sha256"),
                "invalid factored archive fields")
        entry = {key: row[key] for key in ("id", "kind", "verdict", "claim", "scope", "metrics")}
        for name in ("subject", "assumptions", "limits"):
            entry[name] = resolve(name, row[name])
        entry["provenance"] = {**archive, "pointer": row["pointer"]}
        expanded.append(entry)
    for name, references in used.items():
        require(len(references) == len(tables[name]), f"unreferenced data in {name}")
    catalog = {"schema_version": view["schema_version"], "items": expanded}
    validate(catalog)
    return catalog


def compare(original, flat, grouped_json, grouped_text):
    expected = json.dumps(original, sort_keys=True, ensure_ascii=False).encode()
    json_view, text_view = parse_json(grouped_json), decode_text(grouped_text)
    require(json.dumps(json_view, sort_keys=True) == json.dumps(text_view, sort_keys=True),
            "factored serializations disagree")
    for parsed in (parse_json(flat), expand(json_view), expand(text_view)):
        validate(parsed)
        require(json.dumps(parsed, sort_keys=True, ensure_ascii=False).encode() == expected,
                "catalog information differs from the original")
    return sha256(expected).hexdigest()
