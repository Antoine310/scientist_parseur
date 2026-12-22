"""First barriers expected from the frozen H21 keys and a manual reading of raw source."""
from collections import Counter
import json
from pathlib import Path
import sys
from hashlib import sha256

from rtlprep.completeness_reference import digest
from rtlprep.native_ledger import require
from rtlprep.raw_anchors import source_bytes
from scripts.h21_audit import load
from scripts.h22_inputs import PINS as H21


TERNARY = "unsupported expression ConditionalOp"
INDEX = "dynamic index domain"
# Basename, process line -> expression line, unique fragment, token, binding, occurrences.
EXPECTED = {
    ("lzc.sv", 65): (67, "(MODE) ?", "?", "parameter", 63),
    ("ex_stage.sv", 313): (315, "one_cycle_select[0] ?", "?", "signal", 1),
    ("ex_stage.sv", 426): (427, "mult_valid_i[0] ?", "?", "signal", 1),
    ("ex_stage.sv", 460): (461, "fpu_valid_i[0] ?", "?", "signal", 1),
    ("ex_stage.sv", 530): (531, "lsu_valid_i[0] ?", "?", "signal", 1),
    ("ex_stage.sv", 652): (653, "x_valid_i[0] ?", "?", "signal", 1),
    ("fpnew_noncomp.sv", 299): (301, "operand_a.sign       ?", "?", "signal", 2),
    ("instr_queue.sv", 450): (452, "flush_i ?", "?", "signal", 1),
    ("commit_stage.sv", 145): (147, "commit_ack_o[0]", "0", "literal", 1),
    ("tc_sram.sv", 115): (117, "rdata_q[i][0]", "0", "literal", 36),
    ("fpnew_fma.sv", 185): (188, "inp_pipe_operands_q[NUM_INP_REGS][0]", "0", "literal", 2),
    ("fpnew_opgroup_multifmt_slice.sv", 156): (158, "is_boxed_i[fmt][0]", "0", "literal", 2),
    ("id_stage.sv", 442): (446, "decoded_instruction_valid[0]", "0", "literal", 1),
    ("fpnew_classifier.sv", 53): (54, "operands_i[op]", "op", "parameter", 12),
    ("fpnew_cast_multi.sv", 241): (243, "ifmt_input_val[ifmt]", "ifmt", "parameter", 2),
    ("fpnew_cast_multi.sv", 534): (535, "fmt_pre_round_abs[fmt]", "fmt", "parameter", 2),
    ("fpnew_cast_multi.sv", 548): (550, "ifmt_pre_round_abs[ifmt]", "ifmt", "parameter", 2),
    ("fpnew_cast_multi.sv", 584): (586, "fmt_uf_after_round[fmt]", "fmt", "parameter", 2),
    ("fpnew_cast_multi.sv", 613): (615, "ifmt_rounded_signed_res[ifmt]", "ifmt", "parameter", 2),
    ("fpnew_cast_multi.sv", 632): (633, "ifmt_of_after_round[ifmt]", "ifmt", "parameter", 2),
}


def history(folder: Path, stem: str) -> dict:
    raw = (folder/"562.json").read_bytes()
    require(sha256(raw).hexdigest() == H21[stem][1], "foreign process ledger")
    return json.loads(raw)


def expected(root: Path, stem: str, prior: dict, ref: dict) -> dict:
    require(all(prior[k] == ref[k] for k in ("configuration_id", "population_sha256", "files")),
            "foreign census")
    files, rows, counts = {}, {}, Counter()
    for process in prior["processes"]:
        reason = process["first_refusal"]
        if process["scope"] != "transfer" or reason not in (TERNARY, INDEX):
            continue
        file, line, _ = process["at"]
        name = ref["files"][file]
        site = Path(name).name, line
        loc, fragment, token, category, _ = EXPECTED[site]
        require((token == "?") == (reason == TERNARY), "wrong kind")
        if file not in files:
            files[file] = source_bytes(root, name, ref["configuration"]["files"][name]).splitlines()
        raw = files[file][loc-1]
        require(raw.count(fragment.encode()) == 1, "not unique")
        col = 1 + raw.index(fragment.encode()) + fragment.rindex(token)
        key = process["instance"], process["slot"]
        require(key not in rows, "duplicate key")
        rows[key] = [reason, [file, loc, col], token, category]
        counts[site] += 1
    needed = {k: v[-1] for k, v in EXPECTED.items()} if stem == "cva6-rv64" else {}
    require(counts == needed, "changed multiplicity")
    return rows


def seal(rows):
    return digest([[*key, *row] for key, row in sorted(rows.items())])


if __name__ == "__main__":
    reports, root, stem, folder = sys.argv[1:]
    rows = expected(Path(root).resolve(), stem, history(Path(folder), stem), load(Path(reports), stem)["census"])
    print(stem, seal(rows), Counter((r[0], r[3]) for r in rows.values()))
