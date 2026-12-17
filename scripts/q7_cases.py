"""Frozen manual oracles for the public Q7 pilot. Never include these keys in model input."""
PINS = {
    "delta": "60dabe1e14ea25c176d7927c7f2c5b84053a6f2ade256a0e4c166262ff0cecb0",
    "relay": "f4523434e3d685eec91cf922487d335e3b302d3b8859b2842048a3050686682f",
}
# Level, stimuli, expected (u[,v[,result]]) after each vector. None denotes non-uniqueness.
# Delta uses data, sub, flip, clip. Relay uses data, wipe, load, neg, fire.
CASES = {
    "delta": [
        (1, [(14, 0, 0, 0)], [3]),
        (1, [(1, 1, 0, 1)], [14]),
        (2, [(2, 0, 1, 0)], [7, 14]),
        (2, [(13, 1, 0, 1)], [10, 5]),
        (3, [(9, 0, 1, 1)], [14, 7, 6]),
        (3, [(0, 1, 0, 0)], [13, 11, 2]),
        (4, [(14, 0, None, 1)], [3, None, None]),
        (4, [(0, 0, None, 0)], [5, 10, 3]),
    ],
    "relay": [
        (1, [(13, 1, 1, 0, 0)], [0]),
        (1, [(7, 0, 1, 0, 1)], [7]),
        (2, [(15, 0, 1, 0, 0)], [15, 0]),
        (2, [(6, 0, 1, 1, 0)], [6, 9]),
        (3, [(5, 0, 1, 0, 1), (12, 1, 1, 1, 1)], [5, 6, 1, 0, 15, 10]),
        (3, [(9, 0, 1, 1, 0), (1, 0, 0, 0, 1)], [9, 6, 15, 9, 10, 10]),
        (4, [(7, 0, None, 0, 0), (0, 1, 0, 1, 1)], [None, None, 15, 0, 15, None]),
        (4, [(7, 1, None, 0, 0), (0, 0, 0, 0, 1)], [0, 1, 15, 0, 1, 1]),
    ],
}
