"""Build the fixed local summary panel without consulting evaluation keys."""
import json

from rtlprep.behavior_summary import summarize
from rtlprep.parameter_flow import parameter_flow
from scripts.check_o8_parameters import profiles


def panel():
    result = {}
    for key, top, digest, ast in profiles():
        view = parameter_flow(ast, expected_top=top)
        targets = {item["target"] for item in view["items"]}
        responses = [summarize(view, name) for name in sorted(targets | {top+".ghost"})]
        result[key] = dict(rtl_sha256=digest, summaries=responses)
    return result


if __name__ == "__main__":
    print(json.dumps(panel(), sort_keys=True))
