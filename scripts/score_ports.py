"""Strict offline scoring of one public pilot response, without network calls."""
import json
import sys

from scripts.port_answers import CPU, PANEL


def score(raw, expected):
    try:
        rows = json.loads(raw)
    except (ValueError, RecursionError):
        return ["invalid"] * len(expected)
    if not isinstance(rows, list) or len(rows) != len(expected):
        return ["invalid"] * len(expected)
    labels = []
    for row, answer in zip(rows, expected):
        if row is None:
            labels.append("abstained")
        elif not (isinstance(row, list) and len(row) == 3 and isinstance(row[0], str)
                  and isinstance(row[1], str) and type(row[2]) is int and row[2] > 0):
            labels.append("invalid")
        elif row[0] != answer[0]:
            labels.append("wrong_expression")
        elif row[1:] != answer[1:]:
            labels.append("wrong_citation")
        else:
            labels.append("correct")
    return labels


if __name__ == "__main__":
    design, question = sys.argv[1:]
    key = PANEL if design in ("0", "1") else CPU[design]
    print(json.dumps(score(sys.stdin.read(), key[question])))
