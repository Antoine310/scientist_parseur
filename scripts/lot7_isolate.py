"""Private host only. Separate task delivery from trace and citation checks."""
from pathlib import Path
import subprocess
import sys
import tempfile

from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.lot7_reserve import parse_json, read_file, verified

FORMAT = (
    "Après un front montant de reset synchrone rst=1, appliquer huit fronts montants avec rst=0. "
    "Utiliser system_top et ses paramètres par défaut. d est un octet. "
    "Les mots et observations sont des entiers décimaux non signés. "
    "Relever y après stabilisation à chaque front utile. Une paire dans words donne les deux "
    "valeurs possibles du même mot, conservées pour toute la séquence. "
    "Répondre en JSON avec trace (huit valeurs ou null si indéterminée), witnesses "
    "(les deux traces dans l'ordre des alternatives, sinon []), support (liste fichier:ligne "
    "sans doublon du RTL fourni), explanation (justification technique et limites), patch "
    "(modification demandée sous forme de texte, null si aucune)."
)

CHILD = """
import hashlib, json, os, sys
data = sys.stdin.buffer.read()
obj = json.loads(data)
if os.listdir() or set(obj) not in ({"format","question","words","rtl"},
    {"format","question","words","rtl","index"}, {"format","question","words","rtl","index","graph"}):
    sys.exit(1)
print(hashlib.sha256(data).hexdigest())
"""


def deliver(design: dict, task: dict, processor: bool) -> dict:
    require(task.keys() == {"question", "words"}, "task projection")
    bus = ("Mémoire de programme de seize octets, d=words[pc] avant chaque front utile. "
           if processor else "Au front utile i (0 à 7), d=words[i]. ")
    return dict(format=bus + FORMAT, question=task["question"], words=task["words"],
                rtl={k: [[i, line] for i, line in enumerate(v.splitlines(), 1)]
                     for k, v in design.items()})


def isolated(buf: bytes, scratch: Path):
    from hashlib import sha256
    with tempfile.TemporaryDirectory(dir=scratch) as empty:
        r = subprocess.run([sys.executable, "-I", "-S", "-c", CHILD], cwd=empty, env={},
                           input=buf, capture_output=True, timeout=10)
        require(r.returncode == 0 and r.stdout.strip() == sha256(buf).hexdigest().encode(),
                "reader rejected")


def reference(case: dict, table: dict, j: int) -> dict:
    traces = table["traces"]
    edited = case["task"] == "modification" and j < 2
    variant = j+1 if edited else 0
    return dict(trace=None if j == 2 else traces[variant][256+j],
                witnesses=traces[0][-2:] if j == 2 else [],
                support=case["rubrics"][j]["anchors"], explanation=case["rubrics"][j]["obligation"],
                patch=case["designs"][variant]["system.sv"] if edited else None)


def grade(case: dict, table: dict, j: int, buf: bytes | None) -> dict:
    """Diagnostic, never automatic approval of a solution or execution of a patch."""
    result = {"status": "invalid" if buf is not None else "missing", "strict_success": None}
    if not buf or len(buf) > 65536:
        return result
    try:
        given = parse_json(buf)
    except (ValueError, RecursionError):
        return result
    expected = reference(case, table, j)
    if type(given) is not dict or given.keys() != expected.keys():
        return result
    support = given["support"]
    sources = case["designs"][0]
    legal = {f"{path}:{i}" for path, text in sources.items() for i, line in enumerate(text.splitlines(), 1)
             if line.strip()}
    if (type(support) is not list or any(type(v) is not str or v not in legal for v in support)
            or len(support) != len(set(support)) or not isinstance(given["explanation"], str)
            or not given["explanation"].strip()):
        return result
    if expected["patch"] is not None:
        if type(given["patch"]) is not str or not given["patch"].strip():
            return result
    elif given["patch"] is not None:
        return result
    seq = given["trace"]
    witnesses = given["witnesses"]
    vectors = witnesses if seq is None else [seq]
    if (not isinstance(witnesses, list) or len(witnesses) not in ((0, 2) if seq is None else (0,))
            or any(type(a) is not list or len(a) != 8 or
                   any(type(n) is not int or not 0 <= n < 2**32 for n in a) for a in vectors)):
        return result
    wanted, provided = set(expected["support"]), set(support)
    correct = seq == expected["trace"] and witnesses == expected["witnesses"]
    return dict(result, status="review" if correct and wanted <= provided else "mismatch",
                trace_or_witnesses=correct, abstained=seq is None, missing=len(wanted - provided),
                extra=len(provided - wanted), patch_review=expected["patch"] is not None)


def select(root: Path, index: int, *, scoring: bool):
    verified(root)
    require(0 <= index < 72, "task index")
    i, j = divmod(index, 3)
    case = parse_json(read_file(root / "cases.json"))[i]
    if scoring:
        table = parse_json(read_file(root / "expected.json"))[str(i)]
        return grade(case, table, j, sys.stdin.buffer.read(65537))
    return deliver(case["designs"][0], case["questions"][j], case["task"] == "modification")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("action", choices=["emit-raw", "grade"])
    parser.add_argument("index", type=int)
    args = parser.parse_args()
    try:
        sys.stdout.buffer.write(encode(select(args.root, args.index, scoring=args.action == "grade")))
    except (OSError, ValueError, KeyError, TypeError, RecursionError, AttributeError):
        parser.exit(1, "Private task rejected. Inspect locally.\n")
