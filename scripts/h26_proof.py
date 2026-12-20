"""Binary local miters. Only generate HDL from pinned cohorts, never a caller's equation."""
from hashlib import sha256
from pathlib import Path
import re
import tempfile

from rtlprep.local_priority import equation, lane
from rtlprep.native_ledger import require
from scripts.h19_check import counterexample
from scripts.h26_choice_reference import CFG, CLASSES
from scripts.lot4_check import execute


def project(rule, reference):
    require(rule["file"] == reference["file"] and rule["span"][0][1] == reference["first"]
            and rule["span"][1][1] == reference["last"], "wrong projection")
    inactive = sorted(w["span"][0][1] for w in rule["writes"].values() if "inactive" in w)
    require(inactive == reference["inactive"], "inactive set")
    require(rule["targets"].keys() == reference["expected"].keys(), "target set")
    values = {}
    for name, (width, _, _, _) in reference["expected"].items():
        target = rule["targets"][name]
        n = target["cells"]
        require(n * target["width"] == width and (n == 1 or target["width"] == 1), "projection width")
        words, last = [], []
        for j in reversed(range(n)):
            terms = lane(target["events"], j)
            words.append(equation(terms))
            anchors = []
            for term in terms:
                site = rule["writes"][str(term["slot"])]
                require("inactive" not in site, "selected inactive assignment")
                pos = site["span"][0]
                line = reference["source"].splitlines()[pos[1]-reference["first"]]
                require(line[pos[2]-1:].split("=")[0].split("[")[0].strip() == name, "wrong target position")
                anchors.append(dict(term, value=str(pos[1])))
            last.append(equation(anchors))
        values[name] = [words[0] if n == 1 else "{"+",".join(words)+"}", sorted(set(last))]
    return values


# Use a static parameter in both tools. A tied wire does not remove out-of-range
# selections in the inactive lane at elaboration.
STATIC_CFG = CFG.split("wire cfg_t")[0] + "localparam cfg_t CVA6Cfg='0;"


def miter(spec, values):
    prefix = ""
    if "class_mask_d" in spec["expected"]:
        params = [f"localparam logic [9:0] {name}=10'd{1 << i};" for i, name in enumerate(CLASSES)]
        prefix = "package fpnew_pkg;\n"+"\n".join(params)+"\nendpackage\n"
    body = [f"module check(input wire [{spec['inputs']-1}:0] bits, output wire ok, mutant_ok);",
            spec["declarations"].replace(CFG, STATIC_CFG),
            spec["source"]]
    conditions, mutants = [], []
    for name, (_, expected, line, mutant) in spec["expected"].items():
        expr, last = values[name]
        conditions += [f"({name} == ({expected}))", f"({name} == ({expr}))"]
        conditions += [f"(({actual}) == ({line}))" for actual in last]
        if mutant is not None:
            mutants.append(f"({name} == ({mutant}))")
    require(len(mutants) == 1, "one negative control required")
    body.extend(["assign ok="+" && ".join(conditions)+";", f"assign mutant_ok={mutants[0]};", "endmodule"])
    return prefix+"\n".join(body)+"\n"


def check_warnings(log: str, source: str, allowed: list) -> list:
    """Only registered inactive EX indices may give a select warning. No blanket waiver."""
    observed = []
    for line in log.splitlines():
        if line.startswith("%Warning"):
            match = re.fullmatch(r"%Warning-SELRANGE: sim.sv:(\d+):\d+: Selection index out of range: "
                                 r"1:1 outside 0:0", line)
            require(match is not None, "unexpected Verilator warning")
            pos = int(match[1])
            require(pos >= 1 and "[1]" in source.splitlines()[pos-1], "wrong warning location")
            observed.append(pos)
    require(sorted(observed) == sorted(allowed), "changed inactive lane diagnostics")
    return observed


def verify(folder: Path, code: str, width: int, allowed: list) -> dict:
    folder.mkdir()
    (folder/"check.sv").write_text(code)
    execute(folder, "proof", ["yosys", "-m", "slang", "-p",
            "read_slang --top check check.sv; prep -top check -flatten; "
            "sat -verify -prove ok 1 -show-inputs; "
            "sat -falsify -prove mutant_ok 1 -show-inputs -dump_vcd mutant.vcd"], "model found: FAIL!")
    require("no model found: SUCCESS!" in (folder/"proof.log").read_text(), "no positive proof")
    sample = counterexample(folder/"mutant.vcd", width)
    exhaustive = width <= 8
    n = 2**width if exhaustive else width*2+2
    vectors = "bits=i;" if exhaustive else f"bits=({width}'d1 << (i/2)); if((i%2)!=0) bits=~bits;"
    testbench = code + f"""
module witness;
  logic [{width-1}:0] bits;
  wire good, bad;
  integer i;
  check dut(bits,good,bad);
  initial begin
    for(i=0; i<{n}; i=i+1) begin
      {vectors}
      #1; if(good!==1) $fatal(1);
    end
    bits={width}'b{sample};
    #1; if(good!==1 || bad!==0) $fatal(1);
    $display("PASS witness");
  end
endmodule
"""
    (folder/"sim.sv").write_text(testbench)
    warnings = []
    if STATIC_CFG in code:
        simulator = "verilator"
        flags = ["-Wno-fatal"] if allowed else []
        execute(folder, "build", ["verilator", "--binary", *flags, "-j", "2", "--timing", "-MAKEFLAGS",
                                 "OBJCACHE= CFG_LDFLAGS_VERILATED=", "--top-module", "witness", "sim.sv"], "")
        warnings = check_warnings((folder/"build.log").read_text(), testbench, allowed)
        execute(folder, "replay", ["obj_dir/Vwitness"], "PASS witness")
    else:
        simulator = "iverilog"
        execute(folder, "build", ["iverilog", "-g2012", "-s", "witness", "-o", "sim", "sim.sv"], "")
        execute(folder, "replay", ["vvp", "sim"], "PASS witness")
    return dict(simulator=simulator, inactive_lane_diagnostics=warnings, miter_sha256=sha256(code.encode()).hexdigest(), inputs=width, vectors=n,
                simulation_sha256=sha256(testbench.encode()).hexdigest(),
                exhaustive=exhaustive, proof="binary_sat", mutant=sample, replay="passed")


def prove_all(cases: dict, rules: dict, work=None):
    """Deduplicate only identical source, hypotheses, expectations and rendered equations."""
    from rtlprep.completeness_reference import digest

    groups, receipts = {}, {}
    require(rules.keys() == cases.keys(), "not the registered cohort")
    for key in sorted(cases):
        spec = cases[key]
        projection = project(rules[key], spec)
        pin = digest([spec, projection])
        groups.setdefault(pin, []).append(key)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        for i, (pin, keys) in enumerate(sorted(groups.items())):
            key = keys[0]
            spec = cases[key]
            code = miter(spec, project(rules[key], spec))
            allowed = []
            if spec["file"].endswith("/ex_stage.sv"):
                # The first disabled write and its enclosing test, mapped from
                # registered physical line numbers into the unchanged excerpt.
                first = spec["inactive"][0]
                origin = code[:code.index(spec["source"])].count("\n") + 1
                allowed = [origin + n - spec["first"] for n in (first-1, first)]
            receipts[pin] = dict(verify(Path(tmp)/str(i), code, spec["inputs"], allowed), keys=keys)
    return receipts
