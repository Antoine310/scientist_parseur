"""One-bit changes over a complete, indexed finite binary transition table."""
from rtlprep.native_ledger import require


def paired_effects(observations, names):
    size = len(observations)
    require(size > 0 and not size & (size-1) and 1 <= len(names) < size.bit_length()
            and len(set(names)) == len(names), "binary domain")
    width = len(observations[0])
    require(width > 0 and all(len(row) == width for row in observations), "ragged observations")
    effects = {}
    for bit, name in enumerate(names):
        mask = 1 << bit
        changed = [0]*width
        witnesses = [None]*width
        for i, left in enumerate(observations):
            if i & mask:
                continue
            right = observations[i | mask]
            for j, (a, b) in enumerate(zip(left, right)):
                if a != b:
                    changed[j] += 1
                    if witnesses[j] is None:
                        witnesses[j] = [i, i | mask]
        effects[name] = dict(pairs=size//2, changed=changed, first=witnesses)
    return effects
