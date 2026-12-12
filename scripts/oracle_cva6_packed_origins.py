"""Read the pinned SV source and independently reconstruct packed RHS bits."""
import re

LITERAL = re.compile(r"(\d+)'([bBdDhHoO])([0-9a-fA-F_]+)")
PORT = re.compile(r"instr_i\[(\d+)(?::(\d+))?\]")
PARAMETER = re.compile(r"riscv::(Opcode\w+)")


def literal(token):
    size, base, digits = LITERAL.fullmatch(token).groups()
    number = int(digits, {"b": 2, "d": 10, "h": 16, "o": 8}[base.lower()])
    assert 0 <= number < 1 << int(size)
    return [(number >> i) & 1 for i in range(int(size))]


def children(group):
    start = depth = 0
    for i, char in enumerate(group):
        if char == "," and depth == 0:
            yield group[start:i]
            start = i + 1
        depth += int(char == "{") - int(char == "}")
        assert depth >= 0
    assert depth == 0
    yield group[start:]


def positional(expr, opcodes):
    if expr.startswith("{") and expr.endswith("}"):
        arms = list(children(expr[1:-1]))
        return [atom for arm in reversed(arms) for atom in positional(arm, opcodes)]
    repeat = re.fullmatch(r"(\d+)(\{.*\})", expr)
    if repeat:
        return positional(repeat[2], opcodes) * int(repeat[1])
    match = PORT.fullmatch(expr)
    if match:
        hi, lo = int(match[1]), int(match[2] or match[1])
        return [("port", index) for index in range(lo, hi + 1)]
    named = PARAMETER.fullmatch(expr)
    if named:
        return [("riscv", named[1], bit) for bit in opcodes[named[1]]]
    assert LITERAL.fullmatch(expr), expr
    return [("literal", bit) for bit in literal(expr)]


def source_oracle(text, package):
    opcodes = {symbol: literal(value) for symbol, value in re.findall(
        r"\blocalparam\s+(Opcode\w+)\s*=\s*([^;]+);", package)}
    cleaned = re.sub(r"//[^\n]*", "", text)
    found = {}
    for match in re.finditer(r"\binstr_o\s*=\s*(\{[^;]+);", cleaned):
        line = cleaned.count("\n", 0, match.start()) + 1
        expr = re.sub(r"\s+", "", match[1])
        assert line not in found
        found[line] = expr
    assert len(found) == 52 and found.pop(851) == "{32'h00_10_00_73}"
    unsupported = found.pop(708)
    assert unsupported.count("~instr_i[15]") == 1
    assert len(positional(unsupported.replace("~instr_i[15]", "instr_i[15]"), opcodes)) == 32
    return {line: positional(expr, opcodes) for line, expr in found.items()}


def model_atom(origin):
    if origin["kind"] == "bit":
        assert origin["signal"].rsplit(".", 1)[-1] == "instr_i" and not origin["outer_packed_indices"]
        return "port", origin["bit"]
    assert origin["kind"] == "constant_bit"
    if "package" in origin:
        assert len(origin["declaration_sha256"]) == 64
        return origin["package"], origin["parameter"], origin["value"]
    return "literal", origin["value"]


def check_ports(log, positions):
    rows = [line.split()[1:] for line in log.splitlines() if line.startswith(b"ADDI4SPN ")]
    assert len(rows) == 2048
    for i, (word, expanded, compressed, illegal) in enumerate(rows):
        value = int(word, 16)
        payload, reg = divmod(i, 8)
        assert value == (payload << 5) | (reg << 2) and compressed == b"1"
        assert int(illegal) == (payload == 0)
        if payload == 0:
            continue
        immediate = ((value >> 7 & 15) << 6) | ((value >> 11 & 3) << 4) | ((value >> 5 & 1) << 3) | ((value >> 6 & 1) << 2)
        reference = (immediate << 20) | (2 << 15) | ((reg + 8) << 7) | 0x13
        rebuilt = sum(((value >> origin[1]) & 1 if origin[0] == "port" else origin[-1]) << i
                      for i, origin in enumerate(positions))
        assert int(expanded, 16) == reference == rebuilt
    return {"stimuli": 2048, "expanded_words": 2040, "illegal_zero_immediate": 8}
