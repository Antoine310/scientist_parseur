"""Development-only pilot. No inference and no dependency on the RTL engine."""
from hashlib import sha256
import json
from pathlib import Path


def transition(width: int, clear_last: bool, old: int, value: int, controls: int) -> int:
    reset, load, clear, invert = (bool(controls & (1 << bit)) for bit in (3, 2, 1, 0))
    if reset or (clear and (not load or clear_last)):
        return 0
    if not load:
        return old
    mask = (1 << width)-1
    selected = mask-value if invert else value
    return (selected+1) % (1 << width)


def design(width: int, clear_last: bool) -> str:
    if width not in (4, 8) or type(clear_last) is not bool:
        raise ValueError("pilot variant")
    actions = ["    if (load) q <= result;", "    if (clear) q <= '0;"]
    if not clear_last:
        actions.reverse()
    return "\n".join([
        "module pilot(input logic clk, reset, load, clear, invert,",
        f"  input logic [{width-1}:0] d, output logic [{width-1}:0] q);",
        f"  logic [{width-1}:0] chosen, step, result;",
        "  assign chosen = invert ? ~d : d;",
        "  assign step = chosen + 1'b1;",
        "  assign result = step;",
        "  always_ff @(posedge clk) begin",
        "    if (reset) q <= '0;",
        "    else begin", *actions, "    end", "  end", "endmodule", ""])


def generate(root: Path, width: int, clear_last: bool):
    source = design(width, clear_last)
    root.mkdir(parents=True)
    (root/"pilot.sv").write_text(source)
    (root/"design.json").write_text(json.dumps(dict(top="pilot", sources=["pilot.sv"])))
    queries, answers = [], []
    for key, old, d, ctrl in [("A", 5, 0, 5), ("B", 5, 2, 6), ("C", 5, 2, 0), ("D", None, 2, 0)]:
        prior = "historique inconnu" if old is None else f"q avant le front vaut {old}"
        question = (f"Au front montant, {prior}. Entrées stables reset=0, load={ctrl >> 2}, "
                    f"clear={(ctrl >> 1) & 1}, invert={ctrl & 1}, d={d}. "
                    "Que vaut q après les mises à jour non bloquantes ? Répondre en décimal "
                    "ou indéterminé, justifier et citer les lignes utiles de pilot.sv.")
        queries.append(dict(id=key, question=question))
        answers.append(dict(id=key, value=None if old is None else transition(width, clear_last, old, d, ctrl),
                            evidence=[4, 5, 6, 7, 8, 10, 11] if ctrl else [7, 8, 10, 11]))
    return dict(source_sha256=sha256(source.encode()).hexdigest(), questions=queries), answers
