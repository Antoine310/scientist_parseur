"""Retrospective matched diagnostic on every compiled transfer occurrence, without inference."""
from hashlib import sha256
from pathlib import Path
import sys

from rtlprep.local_priority import lane, equation
from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from scripts.h19_check import counterexample
from scripts.h20_transfer import audit
from scripts.lot3_hybrid import inputs
from scripts.lot4_check import execute

CASES = {
    "core/cva6.sv": (832, 840,
        "Dans gen_cvxif_input_assignment supposé élaboré, quels champs alimentent les sept x_* ?"),
    "core/ex_stage.sv": (419, 421,
        "Dans quel cas flu_ready_o vaut-il un ? Donne les quatre combinaisons de ses deux entrées."),
    "core/multiplier.sv": (95, 111,
        "Quels sont sign_a et sign_b pour MULH, MULHSU et les autres opérations ? Explique le repli."),
}
FIELDS = {"compressed_ready": 1, "compressed_resp": 33, "issue_ready": 1, "issue_resp": 4,
          "register_ready": 1, "result_valid": 1, "result": 137}


def reference(file):
    """Manual values, widths and last source writes from the three local blocks."""
    if file == "core/cva6.sv":
        fields, expected = [], {}
        for n, (key, width) in enumerate(FIELDS.items(), 833):
            fields.append(f"logic [{width-1}:0] {key};")
            expected["x_"+key] = width, "cvxif_resp_i."+key, str(n)
        declarations = "typedef struct packed {"+" ".join(fields)+"} resp_t; resp_t cvxif_resp_i; assign cvxif_resp_i=bits;"
        return sum(FIELDS.values()), declarations, expected
    if file == "core/ex_stage.sv":
        return 2, "wire csr_ready=bits[0],mult_ready=bits[1];", {"flu_ready_o": (1, "&bits", "420")}
    require(file == "core/multiplier.sv", "unknown case")
    return (2, "localparam logic [1:0] MULH=1,MULHSU=2; wire [1:0] operation_i=bits;",
            {"sign_a": (1, "^bits", "bits==1 ? 101 : bits==2 ? 105 : 108"),
             "sign_b": (1, "bits==1", "bits==1 ? 102 : bits==2 ? 97 : 109")})


def render(rule, lines):
    rows = []
    for name, item in sorted(rule["targets"].items()):
        terms = lane(item["events"], 0)
        anchors = []
        for term in terms:
            pos = rule["writes"][str(term["slot"])]["span"][0]
            require(lines[pos[1]-1][pos[2]-1:].split("=")[0].strip() == name, "wrong target")
            anchors.append(dict(term, value=str(pos[1])))
        rows.extend([f"{name} = {equation(terms)};", f"ligne_{name} = {equation(anchors)};"])
    return "\n".join(rows)


def miter(file, block, rendered, negative):
    width, defs, manual = reference(file)
    declarations, comparisons = [], []
    rows = rendered.splitlines()
    require(len(rows) == 2*len(manual), "projection size")
    for j, (name, (n, expected, last)) in enumerate(sorted(manual.items())):
        declarations.append(f"logic [{n-1}:0] {name};")
        value, anchor = rows[2*j:2*j+2]
        require(value.startswith(name+" = ") and anchor.startswith("ligne_"+name+" = ")
                and value.endswith(";") and anchor.endswith(";"), "projection order")
        value, anchor = (row.split(" = ", 1)[1][:-1] for row in (value, anchor))
        if negative and name in ("sign_b", "flu_ready_o", "x_result"):
            if file == "core/multiplier.sv":
                anchor = f"(bits==2 ? 105 : ({anchor}))"
            elif file == "core/ex_stage.sv":
                value = "csr_ready | mult_ready"
            else:
                value = "'0"
        comparisons.extend([f"({name} == ({expected}))", f"({name} == ({value}))",
                            f"(({anchor}) == ({last}))"])
    return "\n".join([f"module check(input wire [{width-1}:0] bits, output wire ok);", defs,
                      *declarations, block, "assign ok="+" && ".join(comparisons)+";", "endmodule", ""])


def prove(folder, file, block, rendered):
    hashes = {}
    for negative in (False, True):
        tag = "mutant" if negative else "positive"
        code = miter(file, block, rendered, negative)
        (folder/f"{tag}.sv").write_text(code)
        hashes[tag] = sha256(code.encode()).hexdigest()
        mode = "-falsify" if negative else "-verify"
        command = (f"read_slang --top check {tag}.sv; prep -top check -flatten; "
                   f"sat {mode} -prove ok 1 -show-inputs -dump_vcd {tag}.vcd")
        execute(folder, tag, ["yosys", "-m", "slang", "-p", command],
                "model found: FAIL!" if negative else "no model found: SUCCESS!")
    width = reference(file)[0]
    sample = counterexample(folder/"mutant.vcd", width)
    witness = (folder/"positive.sv").read_text() + (folder/"mutant.sv").read_text().replace(
        "module check(", "module mutant(") + f"""
module witness;
 wire [{width-1}:0] bits={width}'b{sample};
 wire a,b;
 check good(bits,a);
 mutant bad(bits,b);
 initial begin
  #1;
  if (a!==1 || b!==0) $fatal(1);
  $display("PASS witness");
  $finish;
 end
endmodule
"""
    (folder/"witness.sv").write_text(witness)
    execute(folder, "build", ["iverilog", "-g2012", "-s", "witness", "-o", "sim", "witness.sv"], "")
    execute(folder, "replay", ["vvp", "sim"], "PASS witness")
    return hashes


def prepare(reports, root, ranks, folder, report):
    require(report["summary"]["results_sha256"] ==
            "047c1a7debb91e4eeffd0675fa520c93a8d83214d7c7b2c1562347dc5b828282", "transfer changed")
    from rtlprep.completeness_reference import digest
    require(digest(report["items"]) == report["summary"]["results_sha256"], "trial drift")
    checks = inputs(reports, "cva6-rv64")["native-census"]["configuration"]["files"]
    enc = tokenizer(ranks)
    folder.mkdir()
    messages = folder/"messages"
    messages.mkdir()
    trials = {}
    for row in report["items"]:
        if row["status"] != "compiled":
            continue
        r = row["rule"]
        file = r["file"]
        lo, hi, query = CASES[file]
        require(file not in trials and [p[1] for p in r["span"]] == [lo, hi], "scope changed")
        lines = source_bytes(root, file, checks[file]).decode().splitlines()
        numbered = [f"L{i} {line}" for i, line in enumerate(lines, 1)]
        block = "\n".join(lines[lo-1:hi])
        structured = render(r, lines)
        work = folder/Path(file).stem
        work.mkdir()
        record = dict(proofs=prove(work, file, block, structured), prompts={})
        for arm, view in dict(A="\n".join(numbered), B="\n".join(numbered[lo-1:hi]), R=structured).items():
            text = (f"{file} · {query} Raisonne en binaire sur le processus combinatoire isolé. "
                    "Cite pour chaque sortie la ligne de la dernière écriture applicable.\n\n"+view+"\n")
            pin = sha256(text.encode()).hexdigest()
            with (messages/(pin+".txt")).open("xb") as f:
                f.write(text.encode())
            record["prompts"][arm] = dict(sha256=pin, tokens=len(enc.encode_ordinary(text)))
        trials[file] = record
    require(trials.keys() == CASES.keys(), "missing candidate")
    (folder/"receipt.json").write_bytes(encode(trials))
    return trials


if __name__ == "__main__":
    reports, root, ranks, folder = (Path(arg).resolve() for arg in sys.argv[1:])
    result = prepare(reports, root, ranks, folder, audit(reports, root))
    for file, data in result.items():
        print(file, [data["prompts"][arm]["tokens"] for arm in "ABR"])
