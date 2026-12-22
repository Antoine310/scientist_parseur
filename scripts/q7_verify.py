"""Simulate the frozen binary stimuli, without embedding any expected outputs in the bench."""
from pathlib import Path
import subprocess
import tempfile

from scripts.q7_cases import CASES, PINS
from rtlprep.census_query import file_sha


def vectors(case):
    _, rows, _ = case
    count = sum(x is None for row in rows for x in row)
    assert count <= 1
    return [[[bit if x is None else x for x in row] for row in rows] for bit in range(1+count)]


def bench():
    text = ["""module probe;
 logic [3:0] data;
 logic sub, flip, clip, clk, wipe, load, neg, fire;
 wire [3:0] dr, rr;
 delta d(data,sub,flip,clip,dr);
 relay r(clk,wipe,load,neg,fire,data,rr);
 task automatic tick;
    #1; clk=1; #1; clk=0; #1;
 endtask
 initial begin
    clk=0; sub=0; flip=0; clip=0;
    wipe=0; load=0; neg=0; fire=0; data=0; #1;"""]
    for top, cases in CASES.items():
        for case in cases:
            for rows in vectors(case):
                if top == "relay":
                    text.append("wipe=1; load=0; fire=0; tick; wipe=0; fire=1; neg=1; tick;")
                    text.append('if (r.u !== 0 || rr !== 15) $fatal(1,"initial state");')
                for row in rows:
                    if top == "delta":
                        text.append("data=%d; sub=%d; flip=%d; clip=%d; #1;" % tuple(row))
                        text.append('$display("OBS %0d %0d %0d",d.u,d.v,dr);')
                    else:
                        text.append("data=%d; wipe=%d; load=%d; neg=%d; fire=%d; tick;" % tuple(row))
                        text.append('$display("OBS %0d %0d %0d",r.u,r.v,rr);')
    return "\n".join(text+["$finish; end endmodule", ""])


def verify(lines):
    stream = iter(lines)
    results = {}
    for top, cases in CASES.items():
        for i, case in enumerate(cases):
            level, _, expected = case
            traces = []
            for rows in vectors(case):
                trace = []
                for _ in rows:
                    values = list(map(int, next(stream).split()[1:]))
                    assert len(values) == 3 and all(0 <= v < 16 for v in values)
                    trace.extend(values[:min(3, level)])
                traces.append(trace)
            merged = [xs[0] if len(set(xs)) == 1 else None for xs in zip(*traces, strict=True)]
            key = top+str(i)
            assert merged == expected, (key, merged, expected)
            results[key] = traces
    assert next(stream, None) is None
    return results


def simulate(root):
    assert subprocess.check_output(["verilator", "--version"], text=True).startswith("Verilator 5.040 ")
    sources = [root/(top+".sv") for top in CASES]
    assert [file_sha(p) for p in sources] == list(PINS.values())
    with tempfile.TemporaryDirectory() as work:
        Path(work, "probe.sv").write_text(bench())
        subprocess.run(["verilator", "--binary", "--timing", "--top-module", "probe",
                        *sources, "probe.sv"], cwd=work, check=True, stdout=subprocess.DEVNULL, timeout=100)
        raw = subprocess.check_output(["obj_dir/Vprobe"], cwd=work, text=True, timeout=20)
        return verify([line for line in raw.splitlines() if line.startswith("OBS ")])
