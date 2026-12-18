"""Conservative physical begin/end receipts, without preprocessor evaluation."""
from .raw_anchors import lex


def named_blocks(text):
    tokens, diagnostics = lex(text.encode())
    if diagnostics:
        return dict(status="lexical_diagnostics", blocks=[])
    locations = list(tokens)
    words = [t[2] for t in tokens.values()]
    kinds = [t[1] for t in tokens.values()]
    stack, blocks = [], []
    for i, word in enumerate(words):
        if word == "begin":
            stack.append(i)
        elif word == "end":
            if not stack:
                return dict(status="unbalanced", blocks=[])
            start = stack.pop()
            if words[start+1:start+2] != [":"] or kinds[start+2:start+3] != ["Identifier"]:
                continue
            line, col = locations[start]
            blocks.append(dict(name=words[start+2], first=line, column=col,
                               last=locations[i][0], header=text.splitlines()[line-1]))
    if stack:
        return dict(status="unbalanced", blocks=[])
    return dict(status="physical_only", blocks=sorted(blocks, key=lambda b: (b["first"], b["column"])))


def enclosing(receipt, first, last):
    if receipt["status"] != "physical_only" or first < 1 or first > last:
        return None
    if any(first <= b[k] <= last for b in receipt["blocks"] for k in ("first", "last")):
        return None
    return [b for b in receipt["blocks"] if b["first"] < first and last < b["last"]]
