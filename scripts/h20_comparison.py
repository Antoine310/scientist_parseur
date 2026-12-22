"""Generate offline matched prompts and independently check binary values and source lines."""
from hashlib import sha256
from pathlib import Path
import re
import sys

from rtlprep.extended_priority import FixedRead
from rtlprep.local_priority import equation, lane
from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.h20_check import isolated
from scripts.h20_keys import VECTORS
from scripts.h20_trials import BODIES, source
from scripts.lot4_check import execute


def contexts(text, row):
    lines = text.splitlines()
    start, stop = [i for i, line in enumerate(lines) if line == "always_comb begin"]
    numbered = [f"L{i+1} {line}" for i, line in enumerate(lines)]
    raw = "\n".join(numbered)
    cropped = "\n".join(numbered[:stop])
    if row["status"] == "refused":
        return dict(A=raw, B=cropped, R="Repli RTL, règle indisponible.\n"+cropped)
    rule = row["rule"]
    require(rule["span"][0][1] == start+1 and rule["span"][1][1] == stop, "process bounds")
    terms = lane(rule["targets"]["y"]["events"], 0)
    anchors = []
    for term in terms:
        n = rule["writes"][str(term["slot"])]["span"][0][1]
        require(start+1 < n < stop and re.search(r"\by\s*=", lines[n-1]), "source anchor")
        anchors.append(dict(term, value=str(n)))
    rendered = "\n".join(numbered[:start]+[
        "Bloc combinatoire binaire isolé. Ligne de la dernière écriture dans le RTL.",
        f"y = {equation(terms)};", f"ligne = {equation(anchors)};"])
    return dict(A=raw, B=cropped, R=rendered)


def question():
    words = ", ".join(f"0x{v:02X}" for v in VECTORS)
    return (f"Pour {{sel,d,a,b}} valant successivement {words}, après stabilisation binaire, "
            "donne pour chaque entrée y et le numéro de sa dernière ligne d’écriture. "
            "Justifie brièvement la sélection ou la priorité.\n\n")


def bench(expressions):
    if expressions:
        expr, line = expressions
        extra = f"wire value={expr}; wire [31:0] location={line};"
        fields, args = " %b %0d", ",value,location"
    else:
        extra = fields = args = ""
    return f"""module tb;
logic [1:0] sel;
logic [3:0] d;
logic a,b;
wire y,monitor;
trial dut(.*);
{extra}
initial begin
 for (int i=0;i<256;i++) begin
  {{sel,d,a,b}}=i[7:0]; #1;
  $display("row %0d %b{fields}",i,y{args});
 end
 $finish;
end
endmodule
"""


def check_rows(log, family, flip, compiled):
    from scripts.h20_keys import key
    rows = [s.split() for s in log.splitlines() if s.startswith("row ")]
    require(len(rows) == 256, "incomplete simulation")
    for i, fields in enumerate(rows):
        value, line = key(family, flip, i)
        expected = ["row", str(i), str(value)]
        if compiled:
            expected.extend([str(value), str(line)])
        require(fields == expected, f"binary or provenance mismatch at {i}")
    return [key(family, flip, word) for word in VECTORS]


def simulate(folder, family, flip, rendered, compiled):
    # Only for the built-in fixtures. Re-read the exact two RHS delivered in R.
    expressions = re.findall(r"^(?:y|ligne) = (.+);$", rendered, re.M)
    require(len(expressions) == 2*compiled, "missing or spurious equation")
    (folder/"tb.sv").write_text(bench(expressions))
    execute(folder, "build", ["iverilog", "-g2012", "-s", "tb", "-o", "sim", "trial.sv", "tb.sv"], "")
    execute(folder, "run", ["vvp", "sim"], "row 255 ")
    return check_rows((folder/"run.log").read_text(), family, flip, compiled)


def prepare(folder, ranks):
    enc = tokenizer(ranks)
    folder.mkdir()
    messages = folder/"messages"
    messages.mkdir()
    totals = dict.fromkeys("ABR", 0)
    trials, keys = {}, {}
    for family in BODIES:
        for flip in (0, 1):
            name = family+str(flip)
            work = folder/name
            work.mkdir()
            text = source(family, flip)
            old, _ = isolated(work, text, "trial", "trial.sv")["items"]
            row, _ = isolated(work, text, "trial", "trial.sv", compiler=FixedRead)["items"]
            require(old["inventory"] == row["inventory"] and old["status"] == "refused", "baseline")
            views = contexts(text, row)
            record = dict(baseline=old["reason"], outcome=row["status"], reason=row.get("reason"),
                          source_sha256=sha256(text.encode()).hexdigest(), prompts={})
            for arm, view in views.items():
                prompt = question()+view+"\n"
                pin = sha256(prompt.encode()).hexdigest()
                count = len(enc.encode_ordinary(prompt))
                totals[arm] += count
                with (messages/(pin+".txt")).open("xb") as f:
                    f.write(prompt.encode())
                record["prompts"][arm] = dict(sha256=pin, tokens=count)
            trials[name] = record
            keys[name] = simulate(work, family, flip, views["R"], row["status"] == "compiled")
        require(any(a[0] != b[0] for a, b in zip(keys[family+"0"], keys[family+"1"])), "inert contrast")
    answers = encode(keys)
    (folder/"keys.json").write_bytes(answers)
    receipt = dict(totals=totals, trials=trials, keys_sha256=sha256(answers).hexdigest())
    (folder/"receipt.json").write_bytes(encode(receipt))
    return receipt


if __name__ == "__main__":
    ranks, out = sys.argv[1:]
    print(prepare(Path(out).resolve(), Path(ranks).resolve())["totals"])
