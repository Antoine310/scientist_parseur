"""Independent local interfaces, values and last-write lines for the conditional cohort."""
from collections import Counter
from pathlib import Path
import sys

from rtlprep.completeness_reference import digest
from rtlprep.native_census import census
from rtlprep.native_ledger import require
from rtlprep.raw_anchors import source_bytes
from scripts.h19_oracle import panel
from scripts.h26_reference import TERNARY, history


FLIPS = {(56, 0): 24, (8, 0): 10, (4, 0): 9, (5, 0): 8, (2, 0): 5,
         (64, 1): 4, (32, 1): 1, (51, 1): 1, (109, 1): 1}
# Input enable, destination, source write line and end of block (inclusive).
EX = {313: ("one_cycle_select", "one_cycle_data", 315, 326),
      426: ("mult_valid_i", "mult_data", 427, 433),
      460: ("fpu_valid_i", "fpu_data", 461, 467),
      530: ("lsu_valid_i", "lsu_data", 531, 544),
      652: ("x_valid_i", "cvxif_data", 653, 659)}
CLASSES = ("NEGINF NEGNORM NEGSUBNORM NEGZERO POSZERO POSSUBNORM POSNORM POSINF SNAN QNAN").split()
CFG = ("typedef struct packed {logic SuperscalarEn; logic SpeculativeSb;} cfg_t;"
       "wire cfg_t CVA6Cfg; assign CVA6Cfg='0;")


def interface(name, start, width=0, mode=0):
    """Return original block extent and an oracle independent of generated equations."""
    if name == "lzc.sv" and start == 65:
        require((width, mode) in FLIPS, "unlisted reversal")
        defs = (f"localparam integer WIDTH={width}; localparam bit MODE={mode};"
                f"wire [{width-1}:0] in_i=bits; logic [{width-1}:0] in_tmp;")
        # Leftmost concatenand drives the high output bit.
        reverse = "{"+",".join(f"bits[{j}]" for j in range(width))+"}"
        good, bad = (reverse, "bits") if mode else ("bits", reverse)
        return 69, width, defs, {"in_tmp": [width, good, 67, bad]}, []
    if name == "ex_stage.sv" and start in EX:
        valid, out, line, end = EX[start]
        defs = (CFG + f"wire [0:0] {valid}=bits[0]; wire [0:0][206:0] fu_data_i=bits[207:1];"
                f"logic [206:0] {out};")
        results = {out: [207, "({207{bits[0]}} & bits[207:1])", line, "bits[207:1]"]}
        size, skipped = 208, [line+3]
        if start == 313:
            size, skipped = 336, [321, 322, 323]
            for i, index in enumerate((208, 272), 1):
                bus = f"bits[{index+63}:{index}]"
                defs += f"wire [0:0][63:0] rs{i}_forwarding_i={bus}; logic [63:0] rs{i}_forwarding;"
                results[f"rs{i}_forwarding"] = [64, bus, 315+i, None]
        if start == 530:
            size, skipped = 241, [537, 538, 540]
            defs += ("wire [0:0][31:0] tinst_i=bits[239:208]; logic [31:0] lsu_tinst;"
                     "wire [0:0] branch_valid_i=bits[240]; logic speculative_load;")
            results.update(lsu_tinst=[32, "bits[239:208]", 532, None], speculative_load=[1, "1'b0", 533, None])
        return end, size, defs, results, skipped
    if name == "instr_queue.sv" and start == 450:
        defs = (CFG + "localparam integer NID=0; wire [63:0] pc_q=bits[63:0];"
                "wire [1:0][63:0] pc_j=bits[191:64],addr_i=bits[319:192];"
                "wire [1:0] valid_i=bits[321:320]; wire [0:0] fetch_entry_fire=bits[322];"
                "wire reset_address_q=bits[323],flush_i=bits[324];"
                "logic [63:0] pc_d; logic reset_address_d;")
        accepted = "(bits[320] && bits[323])"
        return 469, 325, defs, {
            "pc_d": [64, f"{accepted} ? bits[255:192] : bits[322] ? bits[191:128] : bits[63:0]",
                     f"{accepted} ? 466 : bits[322] ? 455 : 451",
                     f"bits[322] ? bits[191:128] : {accepted} ? bits[255:192] : bits[63:0]"],
            "reset_address_d": [1, f"(!{accepted} && (bits[324] || bits[323]))",
                                f"{accepted} ? 467 : 452", None]}, [458]
    require(name == "fpnew_noncomp.sv" and start == 299, "unknown source projection")
    defs = ("typedef struct packed {logic is_normal,is_subnormal,is_zero,is_inf,is_nan,"
            "is_signalling;} flags_t; wire flags_t info_a; assign info_a=bits[6:1];"
            "typedef struct packed {logic sign;} sign_t; wire sign_t operand_a;"
            "assign operand_a=bits[0]; logic [9:0] class_mask_d;")
    # Independent one-hot ranks from fpnew_pkg.sv L173-182, including the final fallback.
    value = ("bits[6] ? (bits[0] ? 2 : 64) : bits[5] ? (bits[0] ? 4 : 32) : "
             "bits[4] ? (bits[0] ? 8 : 16) : bits[3] ? (bits[0] ? 1 : 128) : "
             "(bits[2] && bits[1]) ? 256 : 512")
    line = "bits[6] ? 301 : bits[5] ? 303 : bits[4] ? 305 : bits[3] ? 307 : bits[2] ? 309 : 311"
    mutant = "bits[5] ? (bits[0] ? 4 : 32) : (" + value + ")"
    return 313, 7, defs, {"class_mask_d": [10, value, line, mutant]}, []


def cohort(reports, root, folder):
    design, ref, _, dev = panel(reports, root, "cva6-rv64")
    old = history(folder, "cva6-rv64")
    keys = {(p["instance"], p["slot"]): p["at"] for p in old["processes"]
            if p["scope"] == "transfer" and p["first_refusal"] == TERNARY}
    result, shapes = {}, Counter()

    def inspect(o, s, family, node, locate):
        if family != "process" or (o, s) not in keys:
            return
        at = locate(node.location)
        require(at == keys[o, s] and o not in dev, "foreign occurrence")
        file, line, _ = at
        path = ref["files"][file]
        name = Path(path).name
        widths, parameters, fields = {}, {}, {}

        def read(expr):
            if expr.kind.name == "NamedValue":
                sym = expr.symbol
                widths[sym.name] = expr.type.bitWidth
                if sym.kind.name in ("Parameter", "EnumValue") and expr.type.bitWidth <= 64:
                    parameters[sym.name] = int(sym.value.value)
            if expr.kind.name == "MemberAccess" and expr.member.name == "SuperscalarEn":
                fields["dual"] = int(expr.constant.value)

        node.body.visit(read)
        width, mode = 0, 0
        if name == "lzc.sv":
            width, mode = parameters["WIDTH"], parameters["MODE"]
            require(widths["in_i"] == widths["in_tmp"] == width, "different vector shapes")
            shapes[width, mode] += 1
        elif name == "ex_stage.sv":
            require(fields["dual"] == 0 and widths[EX[line][0]] == 1 and widths["fu_data_i"] == 207,
                    "different issue shape")
        elif name == "instr_queue.sv":
            require(fields["dual"] == 0 and widths["pc_j"] == widths["addr_i"] == 128
                    and widths["valid_i"] == 2 and widths["fetch_entry_fire"] == 1, "fetch shape")
        else:
            require(all(parameters[k] == 1 << j for j, k in enumerate(CLASSES)), "enum drift")
        end, size, definitions, outputs, inactive = interface(name, line, width, mode)
        require(all(widths[k] == item[0] for k, item in outputs.items()), "output widths")
        raw = source_bytes(root, path, ref["configuration"]["files"][path])
        source = b"\n".join(raw.splitlines()[line-1:end]).decode()
        result[o, s] = dict(file=path, first=line, last=end, inputs=size, declarations=definitions,
                            expected=outputs, inactive=inactive, source=source, mode=mode, width=width)

    require(census(design, root, observe_location=inspect) == ref, "census drift")
    require(result.keys() == keys.keys() and len(keys) == 71 and shapes == FLIPS, "conditional cohort")
    return result


def seal(rows):
    return digest([[*key, r] for key, r in sorted(rows.items())])


if __name__ == "__main__":
    reports, root, folder = sys.argv[1:]
    result = cohort(Path(reports), Path(root).resolve(), Path(folder))
    print(len(result), len({digest(v) for v in result.values()}), seal(result))
