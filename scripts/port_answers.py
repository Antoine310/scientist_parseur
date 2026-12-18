"""Manual source anchors. Never passed to the message renderer."""

PANEL = {
    "single": [["q[0]", "fabric.sv", 2]],
    "siblings": [["q[0]", "fabric.sv", 2], ["q[1]", "fabric.sv", 3]],
    "internal": [["mid", "pair_lane.sv", 3], ["mid", "pair_lane.sv", 4]],
    "nested": [["q", "pair_lane.sv", 4], ["q[1]", "fabric.sv", 3],
               ["d", "status_bank.sv", 3]],
}
