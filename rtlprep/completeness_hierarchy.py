"""Qualify elaborated instance identities against Verilator XML hierarchy."""
import re
from xml.etree import ElementTree as ET

from .capture_omissions import at


INDEX_ESCAPE = re.compile(r"__BRA__([0-9]+)__KET__")


def xml_instances(path):
    document = ET.parse(path).getroot()
    if document.tag != "verilator_xml":
        raise ValueError("not a Verilator hierarchy")
    names = {node.attrib["name"]: node.attrib["origName"] for node in document.findall("./netlist/module")}
    files = {node.attrib["id"]: node.attrib["filename"] for node in document.findall("./files/file")}
    cells = document.findall("./cells/cell")
    if len(cells) != 1:
        raise ValueError("Verilator hierarchy requires exactly one top instance")
    actual = {}
    todo = [(cells[0], None)]
    while todo:
        node, parent = todo.pop()
        path = INDEX_ESCAPE.sub(lambda match: f"[{match[1]}]", node.attrib["hier"])
        if path in actual or (parent and not path.startswith(parent + ".")):
            raise ValueError("ambiguous Verilator cell hierarchy")
        file, line, *_ = node.attrib["loc"].split(",")
        actual[path] = {"module": names[node.attrib["submodname"]], "parent": parent,
                        "file": files[file], "line": int(line)}
        todo.extend((child, path) for child in node.findall("cell"))
    return actual


def qualify(report, index, native, normalize):
    comparable = [row for row in report["items"] if row["family"] == "instance" and row["outside_reason"] is None]
    confirmed = {}
    if report["reference_status"] != "completed_for_serialized_ast":
        raise ValueError("partial reference cannot qualify the instance population")
    for row in comparable:
        if row["representation"] != "represented":
            raise ValueError("instance representation is unavailable for qualification")
        location, = row["locators"]
        if location["view"] != "index":
            raise ValueError("unexpected instance representation view")
        item = at(index, location["pointer"])
        path = item["path"]
        other = native.get(path)
        if path in confirmed or other is None or any(other[k] != item[k] for k in ("module", "parent")):
            raise ValueError(f"instance hierarchy mismatch: {path}")
        if item["parent"] is not None:
            source = row["source"]
            if source is None or (normalize(other["file"]), other["line"]) != (source["file"], source["line"]):
                raise ValueError(f"cross-frontend instance source mismatch: {path}")
        confirmed[path] = {"id": row["id"], "index_pointer": location["pointer"],
                           "module": item["module"], "parent": item["parent"],
                           "source": row["source"] if item["parent"] is not None else None}
    if set(confirmed) != set(native):
        raise ValueError("unmatched Verilator instance population")
    return {"scope": "cross_frontend_instance_identity", "dimension": "structural_fidelity",
            "matched": len(confirmed), "instances": confirmed}
