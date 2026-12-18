"""Small public mutation controls, never evaluation inputs."""
import json

from rtlprep.native_ledger import require
from scripts.h_verify import paired


def examples():
    for i in range(8):
        source = f"// dummy {i//2} parameter bit MODE = 1'b{i%2}".encode()
        tasks = [dict(initial=1, steps=[dict(a=1, b=j, d=0)]) for j in (0, 1)]
        yield source, tasks, dict(table=[i])


def run():
    paired(examples())
    refused = []
    for case in ("missing", "duplicate", "changed_data", "same_table", "no_overlap", "mode"):
        rows = list(examples())
        _, tasks, oracle = rows[-1]
        if case == "missing":
            rows.pop()
        elif case == "duplicate":
            rows[-1] = rows[0]
        elif case == "changed_data":
            for task in tasks:
                task["steps"][0]["d"] = 1
        elif case == "same_table":
            oracle["table"] = [0]
        elif case == "no_overlap":
            tasks[1]["steps"][0]["a"] = 0
        else:
            rows[-1] = b"unbound", tasks, oracle
        try:
            paired(rows)
        except ValueError:
            refused.append(case)
    require(len(refused) == 6, "unexpected acceptance")
    return dict(synthetic_rejections=refused)


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
