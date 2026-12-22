"""Strict single-response scoring. Never include a key or expected value in output."""
import json

from scripts.verify_rq3_reserve import parse_json, vector


def terminal(task, table, state):
    for step in task["steps"]:
        state = table[64*state + 32*step["a"] + 16*step["b"] + step["d"]]
    return state


def grade(task, oracle, raw, line_count):
    result = dict(status="invalid", terminal=False, trace=False, justified=False,
                  complete_support=False, extra=None, missing=None, exact=False)
    if raw is None:
        return dict(result, status="missing")
    if type(raw) is not bytes or len(raw) > 16384:
        return result
    try:
        response = parse_json(raw)
    except (ValueError, RecursionError):
        return result
    if type(response) is not dict or set(response) != {"trace", "witnesses", "support"}:
        return result
    values, states, lines = (response[k] for k in ("trace", "witnesses", "support"))
    if (type(lines) is not list or any(type(n) is not int or not 1 <= n <= line_count for n in lines)
            or len(set(lines)) != len(lines)):
        return result
    answer = oracle["answers"][task["id"]]
    if values is None:
        if states != [] and not vector(states, 2):
            return result
        result["status"] = "abstained"
        if task["initial"] is None and states:
            finals = {terminal(task, oracle["table"], s) for s in states}
            result["justified"] = len(finals) == 2
    else:
        if not vector(values, len(task["steps"])) or states != []:
            return result
        result["status"] = "answered"
        if task["initial"] is not None:
            result["terminal"] = values[-1] == answer["trace"][-1]
            result["trace"] = values == answer["trace"]
    required = set(answer["support"])
    result["missing"] = len(required - set(lines))
    result["extra"] = len(set(lines) - required)
    result["complete_support"] = result["missing"] == 0
    result["exact"] = ((result["trace"] or result["justified"])
                       and result["complete_support"] and result["extra"] == 0)
    return result


def controls():
    task = dict(id="toy", initial=None, steps=[dict(a=0, b=0, d=0)])
    oracle = dict(table=[i//64 for i in range(1024)],
                  answers={"toy": dict(trace=None, witnesses=[0, 1], support=[1])})
    def test(w, lines):
        return grade(task, oracle, json.dumps(dict(trace=None, witnesses=w,
                                                   support=lines)).encode(), 2)
    return dict(alternative=test([7, 9], [1]), same=test([2, 2], [1]),
                extra=test([7, 9], [1, 2]), omitted=test([], []),
                malformed=grade(task, oracle, b"{}", 2), absent=grade(task, oracle, None, 2))


if __name__ == "__main__":
    print(json.dumps(controls(), sort_keys=True))
