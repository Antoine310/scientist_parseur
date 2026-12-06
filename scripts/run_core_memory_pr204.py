"""Reuse the pinned whole-core simulator for a word-memory and BEQ experiment."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.oracle_core_boot_pr203 import NOP, verify_transcript
from scripts.oracle_core_memory_pr204 import PROGRAMS, interpret
from scripts.oracle_core_lanes_pr205 import PROGRAMS as LANE_PROGRAMS, interpret as lanes
from scripts.oracle_core_trap_pr207 import PROGRAMS as TRAP_PROGRAMS, ROM_WORDS, verify as trap_evidence
from scripts.oracle_core_irq_pr208 import PROGRAMS as IRQ_PROGRAMS, verify as irq_evidence
from scripts.oracle_core_wfi_pr210 import PROGRAMS as WFI_PROGRAMS, verify as wfi_evidence
from scripts.oracle_core_wfi_trap_pr211 import PROGRAMS as WFI_TRAP_PROGRAMS, verify as wfi_trap_evidence
from scripts.oracle_core_id_events_pr212 import PROGRAMS as ID_EVENT_PROGRAMS, verify as id_event_evidence
from scripts.oracle_core_minstret_pr213 import PROGRAMS as COUNTER_PROGRAMS, verify as counter_evidence
from scripts.oracle_core_division_pr215 import PROGRAMS as DIVISION_PROGRAMS, verify as division_evidence
from scripts.oracle_core_divider_backpressure_pr218 import (
    PROGRAMS as BACKPRESSURE_PROGRAMS, WAIT, verify as backpressure_evidence,
)
from scripts.oracle_core_divider_register_pr219 import SCOPE as REGISTER_SCOPE, verify as register_evidence
from scripts.oracle_core_divider_consumer_pr221 import (
    DELAYS as CONSUMER_DELAYS, PROGRAMS as CONSUMER_PROGRAMS, SCOPE as CONSUMER_SCOPE, verify as consumer_evidence,
)
from scripts.oracle_core_load_consumer_pr222 import (
    DELAYS as LOAD_DELAYS, PROGRAMS as LOAD_PROGRAMS, SCOPE as LOAD_SCOPE, verify as load_evidence,
)
from scripts.oracle_core_load_waw_pr224 import (
    DELAYS as WAW_DELAYS, PROGRAMS as WAW_PROGRAMS, SCOPE as WAW_SCOPE, verify as waw_evidence,
)
from scripts.oracle_core_load_register_pr225 import SCOPE as LOAD_REGISTER_SCOPE, verify as load_register_evidence
from scripts.oracle_core_branch_load_pr226 import (
    DELAYS as BRANCH_LOAD_DELAYS, PROGRAMS as BRANCH_LOAD_PROGRAMS, SCOPE as BRANCH_LOAD_SCOPE,
    verify as branch_load_evidence,
)
from scripts.oracle_core_branch_store_pr227 import (
    DELAYS as BRANCH_STORE_DELAYS, PROGRAMS as BRANCH_STORE_PROGRAMS, SCOPE as BRANCH_STORE_SCOPE,
    verify as branch_store_evidence,
)
from scripts.oracle_core_memory_provenance_pr229 import (
    DELAYS as PROVENANCE_DELAYS, PROGRAMS as PROVENANCE_PROGRAMS, SCOPE as PROVENANCE_SCOPE,
    verify as provenance_evidence,
)
from scripts.oracle_core_split_word_pr231 import PROGRAMS as SPLIT_PROGRAMS, SCOPE as SPLIT_SCOPE, verify as split_evidence
from scripts.oracle_core_split_half_pr232 import PROGRAMS as HALF_PROGRAMS, SCOPE as HALF_SCOPE, verify as half_evidence
from scripts.oracle_core_split_latency_pr234 import (
    LATENCY as SPLIT_LATENCY, PROGRAMS as DELAYED_SPLIT_PROGRAMS, SCOPE as DELAYED_SPLIT_SCOPE,
    verify as delayed_split_evidence,
)
from scripts.oracle_core_split_store_pr238 import (
    DELAY as SPLIT_STORE_DELAY, PROGRAMS as VISIBLE_STORE_PROGRAMS, SCOPE as VISIBLE_STORE_SCOPE,
    verify as visible_store_evidence,
)
from scripts.oracle_core_illegal_pr240 import PROGRAMS as ILLEGAL_PROGRAMS, SCOPE as ILLEGAL_SCOPE, verify as illegal_evidence
from scripts.oracle_core_counter_memory_pr242 import (
    PROGRAMS as COUNTER_MEMORY_PROGRAMS, SCOPE as COUNTER_MEMORY_SCOPE, verify as counter_memory_evidence,
)
from scripts.rtl_fixtures import load_lock
from scripts.run_core_boot_pr203 import FIXTURE, ROOT, TOP
from scripts.run_non_selection_literals_pr157 import load


def execute(out, reports_root, *, byte_lanes=False, trap=False, irq=False, wfi=False, wfi_trap=False,
            id_events=False, minstret=False, division=False, divider_backpressure=False, divider_register=False,
            divider_consumer=False, load_consumer=False, load_waw=False, load_register=False, branch_load=False, branch_store=False, memory_provenance=False, split_word=False, split_half=False, split_latency=False, split_store=False, illegal_load=False, counter_memory=False):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    scope = "bounded_whole_core_subword_memory_signatures" if byte_lanes else "bounded_whole_core_word_memory_and_branch_signatures"
    if trap:
        scope = "bounded_whole_core_m_mode_ecall_and_mret"
    if irq:
        scope = "bounded_whole_core_machine_external_irq"
    if wfi:
        scope = "bounded_whole_core_wfi_local_wake"
    if wfi_trap:
        scope = "bounded_whole_core_wfi_wake_trap_return"
    if id_events:
        scope = "bounded_whole_core_id_performance_event_sampling"
    if minstret:
        scope = "bounded_whole_core_minstret_count_and_inhibit"
    if division:
        scope = "bounded_whole_core_multicycle_div_rem"
    if divider_backpressure:
        scope = "bounded_whole_core_obi_divider_backpressure"
    if divider_register:
        scope = REGISTER_SCOPE
    if divider_consumer:
        scope = CONSUMER_SCOPE
    if load_consumer:
        scope = LOAD_SCOPE
    if load_waw:
        scope = WAW_SCOPE
    if load_register:
        scope = LOAD_REGISTER_SCOPE
    if branch_load:
        scope = BRANCH_LOAD_SCOPE
    if branch_store:
        scope = BRANCH_STORE_SCOPE
    if memory_provenance:
        scope = PROVENANCE_SCOPE
    if split_word:
        scope = SPLIT_SCOPE
    if split_half:
        scope = HALF_SCOPE
    if split_latency:
        scope = DELAYED_SPLIT_SCOPE
    if split_store:
        scope = VISIBLE_STORE_SCOPE
    if illegal_load:
        scope = ILLEGAL_SCOPE
    if counter_memory:
        scope = COUNTER_MEMORY_SCOPE
    summary = {"status": "failed", "scope": scope,
               "retirement_trace": "not_observed", "formal_proof": "not_performed", "cases": {}}
    try:
        parent, = (reports_root / "pr203").glob("run-*/summary.json")
        previous = load(parent)
        model = parent.parent / "model" / f"V{TOP}"
        assert previous["status"] == "passed" and previous["fixture_sha256"] == file_sha(FIXTURE)
        assert previous["model_sha256"] == file_sha(model)
        summary.update(pr203_summary_sha256=file_sha(parent), model_sha256=previous["model_sha256"])
        programs = PROGRAMS
        for selected, alternatives in ((byte_lanes, LANE_PROGRAMS), (trap, TRAP_PROGRAMS),
                                       (irq, IRQ_PROGRAMS), (wfi, WFI_PROGRAMS), (wfi_trap, WFI_TRAP_PROGRAMS),
                                       (id_events, ID_EVENT_PROGRAMS), (minstret, COUNTER_PROGRAMS),
                                       (division, DIVISION_PROGRAMS),
                                       (divider_backpressure or divider_register, BACKPRESSURE_PROGRAMS),
                                       (divider_consumer, CONSUMER_PROGRAMS), (load_consumer, LOAD_PROGRAMS),
                                       (load_waw or load_register, WAW_PROGRAMS), (branch_load, BRANCH_LOAD_PROGRAMS),
                                       (branch_store, BRANCH_STORE_PROGRAMS), (memory_provenance, PROVENANCE_PROGRAMS),
                                       (split_word, SPLIT_PROGRAMS), (split_half, HALF_PROGRAMS),
                                       (split_latency, DELAYED_SPLIT_PROGRAMS), (split_store, VISIBLE_STORE_PROGRAMS),
                                       (illegal_load, ILLEGAL_PROGRAMS), (counter_memory, COUNTER_MEMORY_PROGRAMS)):
            if selected:
                programs = alternatives
        for name, words in programs.items():
            extended_rom = trap or irq or wfi_trap or illegal_load or (id_events and name in TRAP_PROGRAMS)
            rom_words = ROM_WORDS if extended_rom else 64
            image = run / f"{name}.hex"
            image.write_text("".join(f"{word:08x}\n" for word in (*words, *([NOP] * (rom_words - len(words))))))
            for stalled in (False, True):
                mode = "stalled" if stalled else "direct"
                transcript = run / f"{name}-{mode}.log"
                command = [model, f"+image={image}", "+data_memory"] + (["+stall"] if stalled else [])
                if byte_lanes:
                    command.extend(("+byte_lanes", "+finish_addr=58"))
                if extended_rom:
                    command.append("+trap_image")
                if id_events:
                    command.append("+id_events")
                if minstret:
                    command.extend(("+minstret", "+finish_addr=40"))
                if division:
                    command.extend(("+division", "+finish_addr=50"))
                if divider_backpressure or divider_register:
                    command.extend(("+division", f"+divider_response_delay={WAIT[name]}"))
                if divider_register:
                    command.append("+divider_regfile")
                if divider_consumer:
                    command.extend(("+division", f"+divider_response_delay={CONSUMER_DELAYS[name]}", "+divider_operand"))
                if load_consumer:
                    command.extend((f"+divider_response_delay={LOAD_DELAYS[name]}", "+divider_operand"))
                if load_waw or load_register:
                    command.extend((f"+load_response_delay={WAW_DELAYS[name]}", "+trace_load_waw", "+divider_operand"))
                if load_register:
                    command.append("+divider_regfile")
                if branch_load or branch_store or memory_provenance:
                    delays = PROVENANCE_DELAYS if memory_provenance else (BRANCH_STORE_DELAYS if branch_store else BRANCH_LOAD_DELAYS)
                    latency = delays[name]
                    command.extend((f"+load_response_delay={latency}", "+id_events",
                                    "+divider_operand", "+divider_regfile"))
                if memory_provenance:
                    command.append("+trace_memory_ex")
                if split_word or split_half:
                    finish = "5c" if split_half else "58"
                    command.extend(("+byte_lanes", f"+finish_addr={finish}", "+trace_memory_ex", "+divider_operand"))
                if split_latency or counter_memory:
                    first, second = SPLIT_LATENCY[name.rsplit("_", 1)[-1]]
                    finish = "5c" if "_half_" in name else "58"
                    command.extend(("+byte_lanes", f"+finish_addr={finish}", "+trace_memory_ex", "+divider_operand",
                                    f"+split_first_load_delay={first}", f"+split_second_load_delay={second}"))
                if split_store:
                    finish = "5c" if "_half_" in name else "58"
                    command.extend(("+byte_lanes", f"+finish_addr={finish}", "+trace_memory_ex", "+divider_operand",
                                    f"+split_store_delay={SPLIT_STORE_DELAY}"))
                if illegal_load:
                    latency = int(name.rsplit("_", 1)[-1])
                    command.extend((f"+load_response_delay={latency}", "+id_events", "+trace_memory_ex", "+divider_operand"))
                if counter_memory:
                    command.extend(("+id_events", "+minstret"))
                masked = irq and name == "irq_globally_masked"
                if irq:
                    command.append("+irq")
                    if masked:
                        command.append("+irq_masked")
                if wfi:
                    command.append("+wfi")
                    masked = name == "wfi_local_masked"
                    if masked:
                        command.append("+wfi_masked")
                if wfi_trap:
                    command.append("+wfi")
                    masked = name == "wfi_trap_global_mask"
                with transcript.open("w") as stream:
                    subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=30)
                log = transcript.read_text()
                if counter_memory:
                    evidence = counter_memory_evidence(log, name, words, stalled)
                elif illegal_load:
                    evidence = illegal_evidence(log, name, words, stalled)
                elif split_store:
                    evidence = visible_store_evidence(log, name, words, stalled)
                elif split_latency:
                    evidence = delayed_split_evidence(log, name, words, stalled)
                elif split_half:
                    evidence = half_evidence(log, name, words, stalled)
                elif split_word:
                    evidence = split_evidence(log, name, words, stalled)
                elif memory_provenance:
                    evidence = provenance_evidence(log, name, words, stalled)
                elif branch_store:
                    evidence = branch_store_evidence(log, name, words, stalled)
                elif branch_load:
                    evidence = branch_load_evidence(log, name, words, stalled)
                elif load_register:
                    evidence = load_register_evidence(log, name, words, stalled)
                elif load_waw:
                    evidence = waw_evidence(log, name, words, stalled)
                elif load_consumer:
                    evidence = load_evidence(log, name, words, stalled)
                elif divider_consumer:
                    evidence = consumer_evidence(log, name, words, stalled)
                elif divider_register:
                    evidence = register_evidence(log, name, words, stalled)
                elif divider_backpressure:
                    evidence = backpressure_evidence(log, name, words, stalled)
                elif division:
                    evidence = division_evidence(log, name, words, stalled)
                elif minstret:
                    evidence = counter_evidence(log, name, words, stalled)
                elif id_events:
                    evidence = id_event_evidence(log, name, words, stalled)
                elif wfi_trap:
                    evidence = wfi_trap_evidence(log, words, stalled, masked)
                elif wfi:
                    evidence = wfi_evidence(log, words, stalled, masked)
                elif irq:
                    evidence = irq_evidence(log, words, stalled, masked)
                elif trap:
                    evidence = trap_evidence(log, words, stalled)
                else:
                    operations, branches = (lanes(words), []) if byte_lanes else interpret(words)
                    evidence = verify_transcript(log, words, stalled, data_transactions=operations)
                    if not byte_lanes:
                        evidence["reference_branches"] = branches
                summary["cases"][f"{name}-{mode}"] = {
                    "program": image.name, "program_sha256": file_sha(image),
                    "transcript": transcript.name, "transcript_sha256": file_sha(transcript),
                    **evidence,
                }
        summary["status"] = "passed"
    finally:
        path = run / "summary.json"
        path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("out", "reports-root"):
        parser.add_argument("--" + arg, required=True, type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--byte-lanes", action="store_true")
    group.add_argument("--trap", action="store_true")
    group.add_argument("--irq", action="store_true")
    group.add_argument("--wfi", action="store_true")
    group.add_argument("--wfi-trap", action="store_true")
    group.add_argument("--id-events", action="store_true")
    group.add_argument("--minstret", action="store_true")
    group.add_argument("--division", action="store_true")
    group.add_argument("--divider-backpressure", action="store_true")
    group.add_argument("--divider-register", action="store_true")
    group.add_argument("--divider-consumer", action="store_true")
    group.add_argument("--load-consumer", action="store_true")
    group.add_argument("--load-waw", action="store_true")
    group.add_argument("--load-register", action="store_true")
    group.add_argument("--branch-load", action="store_true")
    group.add_argument("--branch-store", action="store_true")
    group.add_argument("--memory-provenance", action="store_true")
    group.add_argument("--split-word", action="store_true")
    group.add_argument("--split-half", action="store_true")
    group.add_argument("--split-latency", action="store_true")
    group.add_argument("--split-store", action="store_true")
    group.add_argument("--illegal-load", action="store_true")
    group.add_argument("--counter-memory", action="store_true")
    args = parser.parse_args()
    execute(args.out, args.reports_root.resolve(), byte_lanes=args.byte_lanes, trap=args.trap, irq=args.irq,
            wfi=args.wfi, wfi_trap=args.wfi_trap, id_events=args.id_events, minstret=args.minstret,
            division=args.division, divider_backpressure=args.divider_backpressure, divider_register=args.divider_register,
            divider_consumer=args.divider_consumer, load_consumer=args.load_consumer, load_waw=args.load_waw,
            load_register=args.load_register, branch_load=args.branch_load, branch_store=args.branch_store,
            memory_provenance=args.memory_provenance, split_word=args.split_word, split_half=args.split_half,
            split_latency=args.split_latency, split_store=args.split_store,
            illegal_load=args.illegal_load, counter_memory=args.counter_memory)
