"""Binary local comparisons of original processes, independent oracles and compiled rules."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from rtlprep.local_priority import equation, lane
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.h19_oracle import panel
from scripts.h19_check import counterexample
from scripts.h20_extended import compare, Extended
from scripts.h20_oracles import GRID, GRID_EXPECTED, TABLES, ID
from scripts.lot4_check import execute
from scripts.lot4_oracles import excerpt

# Found on the first extended inventory. This table is retrospective.
EXTRA = {(ID, 524): (531, "regc_mux", "regfile_addr_rc_id", 6, "instr regfile_fp_c",
                     ["{b,a[31:27]}", "{b,a[11:7]}", "{b,a[19:15]}", "0"])}


def isolated(folder, source, top, filename, *, compiler=Extended):
    from rtlprep.native_census import census
    from rtlprep.native_spans import bounds
    from rtlprep.process_coverage import measure
    from rtlprep.manifest import Design
    from scripts.h20_reference import reference

    path = folder/filename
    path.write_text(source)
    design = Design(folder/"design.json", top, (path,), (), ())
    rows = []

    def observe(o, s, family, node, locate):
        if family == "assignment":
            rows.append(dict(instance=o, slot=s, family=family, status="physical",
                             operator=node.syntax.operatorToken.rawText, span=bounds(node.syntax, locate)))

    ref = census(design, folder, observe_location=observe)
    delivery = dict(items=rows, checksums=ref["configuration"]["files"],
                    **{k: ref[k] for k in ("files", "configuration_id", "population_sha256")})
    owners = set(ref["instances"])
    expected = reference(design, folder, ref, owners)
    return measure(design, folder, ref, delivery, owners, expected, compiler=compiler)


def formula(rule, name):
    return equation(lane(rule["targets"][name]["events"], 0))


def miter(rule, original, definitions, spec, negative):
    _, sel, target, width, inputs, table = spec
    sw = (len(table)-1).bit_length()
    require(len(table) == 1 << sw and rule["partition"]["selector"] == sel
            and rule["partition"]["width"] == sw and list(rule["targets"]) == [target]
            and rule["targets"][target]["width"] == width, "oracle interface")
    wires, offset = [], sw
    for j, name in enumerate(inputs.split()):
        n = {"bmask_a_id_imm": 5, "bmask_b_id_imm": 5, "regfile_fp_c": 1}.get(name, 32)
        wires += [f"wire [{n-1}:0] {name}=bits[{offset+n-1}:{offset}];",
                  f"wire [{n-1}:0] {chr(97+j)}={name};"]
        offset += n
    code = [f"module check(input wire [{offset-1}:0] bits, output wire ok);",
            f"wire [{sw-1}:0] {sel}=bits[{sw-1}:0];", *wires, f"logic [{width-1}:0] {target};"]
    code.extend(d for name, d in definitions.items() if re.search(rf"\b{name}\b", original))
    code += [original, f"logic [{width-1}:0] manual;", f"always_comb case ({sel})"]
    code += [f"{sw}'d{i}: manual={value};" for i, value in enumerate(table)]
    expr = formula(rule, target)
    if negative:
        expr = re.sub(rf"\b{sel}\b", f"({sel} ^ {sw}'d1)", expr)
    code += ["endcase", f"wire [{width-1}:0] predicted={expr};",
             f"assign ok=({target}==manual) && (predicted=={target});", "endmodule"]
    return "\n".join(code)+"\n", offset, sw


def grid(rule, negative):
    tmp = formula(rule, "tmp")
    y = "~idle" if negative else formula(rule, "y")
    return GRID+f"""
module check(input wire [12:0] bits, output wire ok);
 wire [1:0][2:0] enable=bits[5:0], payload=bits[11:6];
 wire idle=bits[12];
 wire tmp,y;
 grid dut(.*);
 wire manual={GRID_EXPECTED};
 assign ok=(manual==tmp) && (y==~manual) && (tmp==({tmp})) && (y==({y}));
endmodule
"""


def bench(width, sw):
    count = (2 << sw) if sw else (1 << width)
    init = "bits=i[12:0];"
    if sw:
        init = f"bits={{ {width}{{i[{sw}]}} }}; bits[{sw-1}:0]=i[{sw-1}:0];"
    return f"""module tb;
 logic [{width-1}:0] bits;
 wire ok;
 check dut(.*);
 initial begin
   for (int i=0;i<{count};i++) begin
     {init}
     #1;
     if(ok!==1) $fatal(1,"input %d",i);
   end
   $display("PASS {count}");
   $finish;
 end
endmodule
""", count


def generate(reports, root, folder):
    folder.mkdir()
    doc = compare(reports, root, "cv32e40p")
    _, ref, _, _ = panel(reports, root, "cv32e40p")
    hashes = ref["configuration"]["files"]
    pkg = excerpt(root, hashes, "rtl/include/cv32e40p_pkg.sv", 63, 662)
    decl = pkg+"\n"+excerpt(root, hashes, ID, 258, 268)
    defs = {n: d for d, n in re.findall(r"^\s*((?:localparam|parameter)\s+(\w+)\s*=[^;]+;)", decl, re.M)}
    tables = TABLES | EXTRA
    seen, counts = set(), {}
    for row in doc["items"]:
        if [row["instance"], row["slot"]] not in doc["added"]:
            continue
        r = row["rule"]
        file, origin = r["file"], r["span"][0][1]
        key = file, origin
        require(key in tables and key not in seen, "unqualified admission")
        seen.add(key)
        spec = tables[key]
        require(r["span"][1][1] == spec[0], "process boundary")
        original = excerpt(root, hashes, file, origin, spec[0])
        label = "case"+str(origin)
        for negative in (False, True):
            code, width, sw = miter(r, original, defs, spec, negative)
            (folder/(label+("_bad" if negative else "")+".sv")).write_text(code)
        tb, counts[label] = bench(width, sw)
        (folder/f"tb_{label}.sv").write_text(tb)
    require(seen == tables.keys(), "admission set")
    g, = isolated(folder, GRID, "grid", "input.sv")["items"]
    require(g["status"] == "compiled", "grid refusal")
    for negative in (False, True):
        (folder/("grid_bad.sv" if negative else "grid.sv")).write_text(grid(g["rule"], negative))
    tb, counts["grid"] = bench(13, 0)
    (folder/"tb_grid.sv").write_text(tb)
    (folder/"grid.json").write_bytes(encode(g))
    return dict(counts=counts, pins={p.name: sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()})


def replay(folder, label):
    good = (folder/f"{label}.sv").read_text()
    bad = (folder/f"{label}_bad.sv").read_text()
    if label == "grid":
        require(bad.startswith(GRID), "fixture drift")
        bad = bad[len(GRID):]
    width = int(re.search(r"module check[(]input wire \[(\d+):0\]", good)[1])+1
    sample = counterexample(folder/f"{label}_bad.vcd", width)
    witness = good + bad.replace("module check(", "module wrong(") + f"""
module witness;
 wire [{width-1}:0] bits={width}'b{sample};
 wire ok,changed;
 check original(bits,ok);
 wrong mutant(bits,changed);
 initial begin
   #1;
   if (ok!==1 || changed!==0) $fatal(1,"failed to discriminate");
   $display("PASS witness");
   $finish;
 end
endmodule
"""
    src = label+"_replay.sv"
    (folder/src).write_text(witness)
    if label == "grid":
        execute(folder, "build_replay_grid", ["verilator", "--binary", "--timing", "-j", "4",
                "--top-module", "witness", "--Mdir", "wobj", src], "")
        run = ["./wobj/Vwitness"]
    else:
        execute(folder, "build_replay_"+label,
                ["iverilog", "-g2012", "-s", "witness", "-o", "witness", src], "")
        run = ["vvp", "witness"]
    execute(folder, "replay_"+label, run, "PASS witness")
    return sha256(sample.encode()).hexdigest()


def check(reports, root, folder):
    evidence = generate(reports, root, folder)
    for label, count in evidence["counts"].items():
        for negative in (False, True):
            tag = label+("_bad" if negative else "")
            mode = "-falsify" if negative else "-verify"
            command = (f"read_slang --top check {tag}.sv; prep -top check -flatten; "
                       f"sat {mode} -prove ok 1 -show-inputs -dump_vcd {tag}.vcd")
            execute(folder, tag, ["yosys", "-m", "slang", "-p", command],
                    "model found: FAIL!" if negative else "no model found: SUCCESS!")
            if negative:
                require((folder/f"{tag}.vcd").stat().st_size > 0, "missing VCD")
        if label == "grid":
            execute(folder, "build_grid", ["verilator", "--binary", "--timing", "-j", "4",
                                          "--top-module", "tb", "grid.sv", "tb_grid.sv"], "")
            run = ["./obj_dir/Vtb"]
        else:
            execute(folder, "build_"+label, ["iverilog", "-g2012", "-s", "tb", "-o", label,
                                            label+".sv", "tb_"+label+".sv"], "")
            run = ["vvp", label]
        execute(folder, "sim_"+label, run, f"PASS {count}")
    evidence["replayed"] = {key: replay(folder, key) for key in evidence["counts"]}
    (folder/"evidence.json").write_bytes(encode(evidence))


if __name__ == "__main__":
    check(*(Path(arg).resolve() for arg in sys.argv[1:]))
