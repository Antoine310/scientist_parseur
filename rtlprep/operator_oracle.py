"""SystemVerilog spellings indexed by arity, independent of AST syntax kinds."""
BINARY = {
    "+": "Add", "-": "Subtract", "*": "Multiply", "/": "Divide", "%": "Mod", "**": "Power",
    "&": "BinaryAnd", "|": "BinaryOr", "^": "BinaryXor", "^~": "BinaryXnor", "~^": "BinaryXnor",
    "==": "Equality", "!=": "Inequality", "===": "CaseEquality", "!==": "CaseInequality",
    "==?": "WildcardEquality", "!=?": "WildcardInequality", ">=": "GreaterThanEqual",
    "<=": "LessThanEqual", ">": "GreaterThan", "<": "LessThan", "&&": "LogicalAnd",
    "||": "LogicalOr", "->": "LogicalImplication", "<->": "LogicalEquivalence",
    "<<": "LogicalShiftLeft", ">>": "LogicalShiftRight",
    "<<<": "ArithmeticShiftLeft", ">>>": "ArithmeticShiftRight",
}
UNARY = {
    "+": "Plus", "-": "Minus", "~": "BitwiseNot", "&": "BitwiseAnd", "|": "BitwiseOr",
    "^": "BitwiseXor", "~&": "BitwiseNand", "~|": "BitwiseNor", "~^": "BitwiseXnor",
    "^~": "BitwiseXnor", "!": "LogicalNot",
}


def expected(family, token, location, operand):
    if family == "binary_operator":
        return BINARY.get(token)
    if family != "unary_operator":
        raise ValueError("unexpected operator family")
    if token in ("++", "--"):
        if not operand or operand[0] != location[0] or operand == location:
            return None
        return ("Pre" if location < operand else "Post") + ("increment" if token == "++" else "decrement")
    return UNARY.get(token)
