"""Generate local binary miters from pinned sources only. No external RTL text in the CLI."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.local_priority import compile_rules, equation, explain, lane
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.native_ledger import require
from rtlprep.native_spans import bounds
from rtlprep.operator_lookup import encode
from scripts.h19_miters import CASES, DOWN, harness, simulation
from scripts.h19_oracle import panel
from scripts.lot4_check import execute
from scripts.lot4_oracles import excerpt

SELECT = {
    "fwd": ("cva6.issue_stage_i.i_issue_read_operands", 792),
    "ptr": ("cva6.issue_stage_i.i_scoreboard", 595),
    "mux": ("cv32e40p_core.id_stage_i.controller_i", 1189),
}


def descending(folder: Path) -> tuple[dict, str]:
    source = folder/"down.sv"
    source.write_text(DOWN)
    design = Design(folder/"design.json", "down", (source,), (), ())
    rows, processes = [], []

    def record(o, s, family, node, locate):
        if family == "process":
            processes.append((o, s))
        if family == "assignment":
            rows.append(dict(instance=o, slot=s, family=family, status="physical",
                             operator=node.syntax.operatorToken.rawText,
                             span=bounds(node.syntax, locate)))

    ref = census(design, folder, observe_location=record)
    delivery = dict(items=rows, checksums=ref["configuration"]["files"],
                    **{k: ref[k] for k in ("files", "configuration_id", "population_sha256")})
    require(len(rows) == 2 and len(processes) == 1, "transfer fixture")
    rule, = compile_rules(design, folder, ref, delivery, {"down"}, set(processes))
    return rule, "\n".join(DOWN.splitlines()[1:6])


def expression(key: str, rule: dict, mutant: bool) -> str:
    """Emit a comparison of every target cell with the original RTL."""
    shapes = CASES[key][4]
    groups = rule["targets"]
    require({k: (v["cells"], v["width"]) for k, v in groups.items()} == shapes, "target inventory")
    tests = []
    for name, group in groups.items():
        for i in range(group["cells"]):
            terms = lane(group["events"], i)
            if mutant:
                if key == "ptr":
                    # Wrong flush polarity.
                    terms[0]["when"] = "!" + terms[0]["when"]
                elif key == "mux":
                    # Swap EX and WB while preserving the higher priority override.
                    terms[1], terms[2] = terms[2], terms[1]
                else:
                    # Reverse traversal without changing the fallback.
                    terms[:-1] = reversed(terms[:-1])
            target = name + (f"[{i}]" if group["indexed"] else "")
            tests.append(f"({target} == ({equation(terms)}))")
    return "wire generated_ok =\n  " + " &&\n  ".join(tests) + ";"


def generate(reports: Path, cv32: Path, cva6: Path, folder: Path) -> dict:
    folder.mkdir()
    (folder/"fixture").mkdir()
    models = {"down": descending(folder/"fixture")}
    for root, stem, keys in [(cva6, "cva6-rv64", ["fwd", "ptr"]), (cv32, "cv32e40p", ["mux"])]:
        design, ref, delivery, owners = panel(reports, root, stem)
        requested = {SELECT[k]: k for k in keys}
        for rule in compile_rules(design, root, ref, delivery, owners, set(requested)):
            key = requested[rule["instance"], rule["process"]]
            file, first, last = CASES[key][:3]
            require(file == rule["file"] and [p[1] for p in rule["span"]] == [first, last],
                    "unexpected process boundary")
            models[key] = rule, excerpt(root, delivery["checksums"], file, first, last)
    require(models.keys() == CASES.keys(), "missing case")
    for key, (rule, source) in models.items():
        (folder/f"{key}.json").write_bytes(encode(rule))
        text = [explain(rule, name, i) for name, group in rule["targets"].items()
                for i in range(group["cells"])]
        (folder/f"{key}.txt").write_text("\n\n".join(text))
        for negative in (False, True):
            label = key + ("_mutant" if negative else "")
            generated = expression(key, rule, negative)
            code = harness(key, source, generated)
            require(code.count(generated) == 1 and source in code, "disconnected harness")
            (folder/f"{label}.sv").write_text(code)
        (folder/f"tb_{key}.sv").write_text(simulation(key))
    return {f.name: sha256(f.read_bytes()).hexdigest() for f in folder.iterdir() if f.is_file()}


def counterexample(path: Path, width: int) -> str:
    """Accept just the single binary input dumped by the dedicated Yosys SAT command."""
    lines = path.read_text().splitlines()
    variables = [line.split() for line in lines if line.startswith("$var ")]
    require(len(variables) == 1 and len(variables[0]) == 6, "VCD variable inventory")
    key = variables[0][3]
    require(variables[0] == ["$var", "wire", str(width), key, r"\bits", "$end"], "VCD signal")
    samples = [line.split() for line in lines if line.startswith("b")]
    require(len(samples) == 1 and len(samples[0]) == 2 and samples[0][1] == key, "VCD samples")
    bits = samples[0][0][1:]
    require(len(bits) == width and not set(bits)-set("01"), "VCD binary width")
    return bits


def replay(folder: Path, key: str) -> str:
    """Simulate both original obligations and the altered equation on the SAT witness."""
    width = CASES[key][3]
    sample = counterexample(folder/f"{key}_mutant.vcd", width)
    original = (folder/f"{key}.sv").read_text()
    wrong = (folder/f"{key}_mutant.sv").read_text()
    require(original != wrong and wrong.count(f"module local_{key}(") == 1, "mutation")
    code = original + "\n" + wrong.replace(f"module local_{key}(", "module faulty(")
    code += f"""
module witness;
  logic [{width-1}:0] bits;
  wire expected, changed;
  local_{key} good(bits,expected);
  faulty bad(bits,changed);
  initial begin
    bits={width}'b{sample};
    #1;
    if (expected !== 1 || changed !== 0 || bad.generated_ok !== 0)
      $fatal(1,"counterexample mismatch");
    $display("PASS witness {key}");
    $finish;
  end
endmodule
"""
    name = f"witness_{key}"
    (folder/(name+".sv")).write_text(code)
    if key == "fwd":
        execute(folder, "build_"+name, ["verilator", "--binary", "--timing", "-j", "4",
                "--top-module", "witness", "--Mdir", "witness_obj", name+".sv"], "")
        command = ["./witness_obj/Vwitness"]
    else:
        execute(folder, "build_"+name, ["iverilog", "-g2012", "-s", "witness",
                "-o", name, name+".sv"], "")
        command = ["vvp", name]
    execute(folder, "run_"+name, command, "PASS witness "+key)
    return sha256(sample.encode()).hexdigest()


def check(reports: Path, cv32: Path, cva6: Path, folder: Path) -> None:
    pins = generate(reports, cv32, cva6, folder)
    vectors = {}
    for key, (_, _, _, width, _) in CASES.items():
        for negative in (False, True):
            label = key + ("_mutant" if negative else "")
            mode = "-falsify" if negative else "-verify"
            cmd = (f"read_slang --top local_{key} {label}.sv; prep -top local_{key}; "
                   f"sat {mode} -prove ok 1 -show-inputs -dump_vcd {label}.vcd")
            execute(folder, label, ["yosys", "-m", "slang", "-p", cmd],
                    "model found: FAIL!" if negative else "no model found: SUCCESS!")
            if negative:
                require((folder/f"{label}.vcd").stat().st_size > 0, "missing counterexample")
        if key == "fwd":
            execute(folder, "build_fwd", ["verilator", "--binary", "--timing", "-j", "4",
                                          "--top-module", "tb", "fwd.sv", "tb_fwd.sv"], "")
            execute(folder, "sim_fwd", ["./obj_dir/Vtb"], "PASS forward 8192")
            vectors[key] = 8192
        else:
            execute(folder, f"build_{key}", ["iverilog", "-g2012", "-s", "tb", "-o", key,
                                             f"{key}.sv", f"tb_{key}.sv"], "")
            execute(folder, f"sim_{key}", ["vvp", key], f"PASS {key} {1 << width}")
            vectors[key] = 1 << width
    witnesses = {k: replay(folder, k) for k in CASES}
    record = dict(inputs=pins, simulation=vectors, local_binary_sat=list(CASES),
                  replayed_input_sha256=witnesses,
                  counterexamples=[key+"_mutant" for key in CASES])
    (folder/"evidence.json").write_text(json.dumps(record, sort_keys=True, indent=2)+"\n")


if __name__ == "__main__":
    check(*(Path(arg).resolve() for arg in sys.argv[1:]))
