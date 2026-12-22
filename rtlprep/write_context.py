"""Optional expansion by write slot, keeping historical process limits on every page."""
from rtlprep.comb_snapshot import lookup
from rtlprep.context_delivery import SCHEMA
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode


def sections(write: dict, file: int) -> list:
    """Never split a token sequence inside a case item, a guard or a side action."""
    parts = [["assignment", dict(lhs=write["lhs"], rhs=write["rhs"])]]

    def coordinate(point):
        require(point[0] == file and len(point) == 3, "cross-file control")
        return point[1:]

    def controls(path):
        for step in path:
            labels = step["labels"]
            parts.append(["guard", dict(at=coordinate(step["at"]), role=step["role"],
                                        header=step["header"], alternatives=len(labels))])
            start, size = 0, 0
            for index, arm in enumerate(labels):
                cost = len(encode(encode(arm).decode()))
                if size and size + cost > 1536:
                    parts.append(["alternatives", dict(first=start, arms=labels[start:index])])
                    start, size = index, 0
                size += cost
            if labels:
                parts.append(["alternatives", dict(first=start, arms=labels[start:])])

    controls(write["path"])
    for action in write["actions"]:
        parts.append(["process_action", dict(kind=action["kind"], at=coordinate(action["at"]),
                                             words=action["words"], controls=len(action["path"]))])
        controls(action["path"])
    return parts


def write_view(blocks: dict, catalogue: dict) -> dict:
    require(all(blocks[k] == catalogue[k] for k in ("configuration_id", "population_sha256"))
            and blocks["files"] == [entry["name"] for entry in catalogue["files"]], "foreign history")
    groups, details, processes = {}, {}, set()
    for block in blocks["blocks"]:
        owner, proc, origin = block["instance"], block["slot"], block["at"]
        file = origin[0]
        require(type(file) is int and 0 <= file < len(blocks["files"]) and file == block["file"]
                and block["status"] == "indexed" and (owner, proc) not in processes, "unknown process")
        processes.add((owner, proc))
        sites = catalogue["rows"][owner]
        require(type(proc) is int and 0 <= proc < len(sites) and sites[proc][0] == "process"
                and sites[proc][2] == origin, "process anchor")
        status, reason = sites[proc][11:13]
        require((status == "compiled" and reason is None) or
                (status == "refused" and isinstance(reason, str) and reason), "compiler status")
        require(block["slots"] and {str(s) for s in block["slots"]} == block["writes"].keys(),
                "write partition")
        group, expanded = groups.setdefault(owner, []), details.setdefault(owner, {})
        for slot in block["slots"]:
            require(type(slot) is int and 0 <= slot < len(sites) and str(slot) not in expanded
                    and sites[slot][0] == "assignment" and sites[slot][8] == proc, "write parent")
            write = lookup(block, slot)
            require(write["operator_at"][0] == file, "cross-file assignment")
            group.append([slot, proc, blocks["files"][file], origin[1:], write["operator_at"][1:],
                          write["operator"], status, reason, len(write["path"]), len(write["actions"])])
            expanded[str(slot)] = sections(write, file)
    for group in groups.values():
        group.sort(key=lambda r: r[0])
    return dict(schema=SCHEMA, view="writes", configuration_id=blocks["configuration_id"],
                population_sha256=blocks["population_sha256"], groups=groups, details=details)
