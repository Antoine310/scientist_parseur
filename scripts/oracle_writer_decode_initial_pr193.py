"""Independent prefix oracle for the 18 pairs beginning at line 285."""
from collections import Counter
from itertools import product

from scripts.oracle_non_selection_literal_mux_pr168 import fingerprint
from scripts.oracle_writer_decode_guards_pr192 import FREE, FIXED
from scripts.oracle_writer_decode_pairs_pr191 import EARLY_CASE, LATE_CASE


def labels(bits):
    (jump, ebreak, wfi, ecall, fence, mret, uret, dret, csr, load,
     illegal, force_debug, branch, in_loop) = bits
    return ([jump, ebreak, wfi, ecall, fence, mret or uret or dret, csr, load],
            [illegal or ecall, not force_debug and ebreak, mret or uret, branch])


def first_line(bits, mode, ready):
    values = dict(zip(FREE, bits))
    if values["illegal_insn_i"]:
        return 535
    first, _ = labels(bits)
    if sum(first) > 1:
        return None
    if not any(first):
        return 627 if values["is_hwlp_body"] else None
    i = first.index(True)
    if i == 0:
        return None
    if i == 1:
        return 562 if mode else (566 if values["ebrk_force_debug_mode"] else 569)
    if i == 6:
        return 603 if ready else 601
    line, = [line for line, ordinal in EARLY_CASE.items() if ordinal == i]
    return line


def second_line(bits):
    first, second = labels(bits)
    if sum(second) > 1 or (not bits[FREE.index("illegal_insn_i")] and sum(first) > 1):
        return None
    i = second.index(True) if any(second) else -1
    line, = [line for line, ordinal in LATE_CASE.items() if ordinal == i]
    return line


def weights():
    counts = Counter({497: 24 * (1 << len(FREE))})
    for bits in product((0, 1), repeat=len(FREE)):
        for mode, ready in product((0, 1), repeat=2):
            line = first_line(bits, mode, ready)
            if line is not None:
                # The interrupt/debug prefix fixes req, trigger and IRQ to
                # zero outside debug mode. Step is free before the first case.
                counts[line] += 16 if mode else 2
        line = second_line(bits)
        if line is not None:
            counts[line] += 1
    return counts


def witness_takes(line, witness):
    if any(witness[k] != FIXED[k] for k in ("branch_taken_ex_i", "data_err_i", "is_fetch_failed_i", "instr_valid_i")):
        return False
    mode, ready = witness["debug_mode_q"], witness["id_ready_i"]
    takes_debug = not mode and (witness["debug_req_pending"] or witness["trigger_match_i"])
    if line == 497:
        return takes_debug
    if takes_debug or (not mode and witness["irq_req_ctrl_i"]):
        return False
    bits = tuple(witness[n] for n in FREE)
    if line in LATE_CASE:
        return not mode and ready and witness["debug_single_step_i"] and second_line(bits) == line
    return first_line(bits, mode, ready) == line


def verify(design, ast, contexts, guards, report):
    from scripts.oracle_non_selection_literal_mux_pr168 import dereference

    paths = {r["ast_path"]: r for g in contexts["targets"] for r in g["observed_direct_sites"]}
    outstanding = {(r["target"], r["early_ast_path"], r["later_ast_path"])
                   for r in guards["items"] if r["status"] == "outside_contract"}
    counts = weights()
    facts = []
    for row in report["items"]:
        target, early, later = [row[k] for k in ("target", "early_ast_path", "later_ast_path")]
        outstanding.remove((target, early, later))
        a, b = [paths[p]["source"]["line"] for p in (early, later)]
        assert a == 285 and row["status"] == "model_witness"
        assert row["guard_valuations"] == counts[b]
        assert row["outer_label"]["value"] == 5
        assert dereference(ast, row["outer_label"]["ast_path"])["symbol"].endswith(" DECODE")
        assert dereference(ast, row["early_statement_ast_path"])["expr"] is dereference(ast, early)
        assert row["preceding_dispatch_alternatives"] == (10 if b in LATE_CASE else 1)
        want = {(c["condition_ast_path"], int(c["branch"] == "ifTrue"))
                for c in paths[later]["ancestry"]["controls"] if c["kind"] == "Conditional"}
        have = {(c["ast_path"], c["value"]) for c in row["required_guards"]}
        assert {k for k in have if "/conditions/" in k[0]} == want
        values = {n.rsplit(".", 1)[-1]: v for n, v in row["witness"].items()}
        assert set(values) == {*FIXED, *FREE} and set(values.values()) <= {0, 1}
        assert witness_takes(b, values)
        facts.append([target, early, later, row["guard_valuations"]])
    assert not outstanding
    if design == "core":
        assert report["counts"] == {"model_witness": 18} and len(facts) == 18
        assert sum(r[3] for r in facts) == 692874
    else:
        assert design == "alu" and not report["counts"] and not facts
    assert report["new_historical_edges"] == 0 and not report["historical_graph_promoted"]
    assert all(report[k] == "not_proven" for k in ("priority", "cpu_reachability", "timing"))
    return {"counts": report["counts"], "model_witness_valuations": sum(r[3] for r in facts),
            "examined_sha256": fingerprint(facts)}


# (illegal, data load event, scalar decode choice, mode, ready, step,
#  next_state, illegal_insn_n). Choices 0/1/2/3 are none, ecall, ebreak, CSR.
PROBES = (
    (1, 0, 0, 0, 0, 1, 5, 1),
    (1, 0, 1, 0, 1, 0, 8, 1),
    (1, 0, 1, 0, 1, 1, 8, 1),
    (0, 0, 2, 0, 1, 0, 8, 0),
    (0, 0, 2, 0, 1, 1, 8, 0),
    (0, 0, 2, 1, 1, 1, 13, 0),
    (0, 0, 3, 0, 0, 1, 5, 0),
    (0, 0, 3, 0, 1, 0, 8, 0),
    (0, 0, 3, 0, 1, 1, 13, 0),
    (0, 1, 0, 0, 0, 1, 5, 0),
    (0, 1, 0, 0, 1, 0, 7, 0),
    (0, 1, 0, 0, 1, 1, 13, 0),
)
