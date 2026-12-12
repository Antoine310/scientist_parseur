"""Inventory serialized clocked sites independently of graph dispositions."""
from .capture_omissions import at
from .completeness_delta import snapshot


def clocked_sites(ast, report):
    processes = {}
    for key, row in snapshot(report).items():
        if row["outside_reason"] is not None:
            continue
        path = row["ast_path"]
        if row["family"] == "process" and at(ast, path)["procedureKind"] == "AlwaysFF":
            processes[path] = {"id": key, "path": path, "owner": row["instance_ast_path"],
                               "source": row["source"], "writes": [], "events": []}
        elif row["family"] in ("assignment", "signal_event"):
            parent = path
            while parent and parent not in processes:
                parent = parent.rpartition("/")[0]
            if not parent:
                continue
            node = at(ast, path)
            fact = {"id": key, "path": path, "source": row["source"]}
            if row["family"] == "assignment":
                processes[parent]["writes"].append({**fact, "nba": node.get("isNonBlocking"),
                                                    "lhs": node["left"]["kind"], "scalar_logic": node["left"]["type"] == "logic"})
            else:
                processes[parent]["events"].append({**fact, "edge": node["edge"]})
    return list(processes.values())
