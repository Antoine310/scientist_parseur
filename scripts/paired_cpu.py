"""Generate offline receipts, or emit one isolated message without its oracle."""
import argparse
import json
from pathlib import Path
import re
import sys

from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from scripts.paired_ports import GUIDES, prepare, receipt, request
from scripts.price_cpu_ports import build

CASES = {
    "cv32e40p": {
        "single": [["cv32e40p_core.load_store_unit_i", "data_req_o"]],
        "siblings": [["cv32e40p_core.id_stage_i", "alu_operator_ex_o"],
                     ["cv32e40p_core.ex_stage_i", "alu_operator_i"]],
        "mixed": [["cv32e40p_core.sleep_unit_i", "clk_ungated_i"],
                  ["cv32e40p_core.load_store_unit_i", "data_req_o"],
                  ["cv32e40p_core.if_stage_i", "m_trap_base_addr_i"]],
    },
    "cva6-rv64": {
        "single": [["cva6.commit_stage_i", "halt_i"]],
        "siblings": [["cva6.controller_i", "halt_o"], ["cva6.commit_stage_i", "halt_i"]],
        "mixed": [["cva6.controller_i", "flush_if_o"], ["cva6.i_frontend", "flush_i"],
                  ["cva6.id_stage_i", "flush_i"], ["cva6.ex_stage_i", "flush_i"]],
    },
}


def anchors(files, targets, answers):
    for (_, port), (signal, file, line) in zip(targets, answers, strict=True):
        raw = files[file].splitlines()[line-1].split("//")[0]
        pattern = r"\."+re.escape(port)+r"\s*\(\s*"+re.escape(signal)+r"\s*\)"
        require(line > 0 and re.search(pattern, raw), "manual source anchor")


def load(stem, reports, root):
    def read(directory):
        return json.loads((reports/directory/(stem+".json")).read_bytes())

    return build(stem, read("rq-nba-decisions"), read("rq-native-ports"), root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path)
    parser.add_argument("cv32", type=Path)
    parser.add_argument("rv64", type=Path)
    op = parser.add_mutually_exclusive_group(required=True)
    op.add_argument("--emit", nargs=3, metavar=("DESIGN", "QUESTION", "MODE"))
    op.add_argument("--audit", type=Path)
    args = parser.parse_args()
    roots = {"cv32e40p": args.cv32, "cva6-rv64": args.rv64}
    if args.emit:
        stem, key, mode = args.emit
        require(stem in CASES and key in CASES[stem] and mode in GUIDES, "unknown request")
        doc, files = load(stem, args.reports, roots[stem])
        targets = CASES[stem][key]
        contexts, _, _ = prepare(files, doc, targets)
        sys.stdout.buffer.write(request(targets, mode, contexts[mode]))
        return

    from scripts.port_answers import CPU

    enc = tokenizer(args.audit)
    result = {}
    for stem, root in roots.items():
        doc, files = load(stem, args.reports, root)
        for key, targets in CASES[stem].items():
            answers = CPU[stem][key]
            anchors(files, targets, answers)
            result[f"{stem}/{key}"] = receipt(enc, files, doc, targets, answers)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
