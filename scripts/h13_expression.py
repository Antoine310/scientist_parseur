"""Small binary-only SV grammar for Q9. Never execute candidate code."""
import re

from rtlprep.native_ledger import require


def truth(expression):
    require(type(expression) is str and 0 < len(expression) <= 120, "length")
    tokens = re.findall(r"&&|\|\||\S", expression)
    require(not re.search(r"~[&|^]|\^~", expression), "combined operator")
    require(all(t in ("v", "e", "!", "~", "(", ")", "&&", "||", "&", "|", "^")
                for t in tokens), "token")
    precedence = {"||": 1, "&&": 2, "|": 3, "^": 4, "&": 5}

    def parse(minimum):
        nonlocal pos
        require(pos < len(tokens), "operand expected")
        tok = tokens[pos]
        pos += 1
        if tok == "(":
            value = parse(1)
            require(pos < len(tokens) and tokens[pos] == ")", "parenthesis")
            pos += 1
        elif tok in ("!", "~"):
            value = parse(6) ^ 15
        else:
            require(tok in ("v", "e"), "unknown operand")
            value = 12 if tok == "v" else 10
        while pos < len(tokens) and precedence.get(tokens[pos], 0) >= minimum:
            op = tokens[pos]
            pos += 1
            right = parse(precedence[op]+1)
            value = {"&": value & right, "|": value | right, "^": value ^ right}[op[0]]
        return value

    pos = 0
    table = parse(1)
    require(pos == len(tokens), "unused token")
    return [table >> i & 1 for i in range(4)]
