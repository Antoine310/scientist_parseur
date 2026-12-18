"""Restrict a ports/1 projection by exact occurrence, without dropping refusals."""
from rtlprep.native_ledger import require
from rtlprep.representation import project


def restrict(doc, targets):
    require(doc["schema"] == "ports/1" and targets and
            all(isinstance(t, (list, tuple)) and len(t) == 2 and
                all(isinstance(s, str) and s for s in t) for t in targets), "port query")
    wanted = set(map(tuple, targets))
    require(len(wanted) == len(targets), "duplicate target")
    rows = [r for r in doc["records"] if (r["instance"], r["port"]) in wanted]
    require(len(rows) == len(wanted), "unresolved port population")
    return project(doc["scope"], rows)
