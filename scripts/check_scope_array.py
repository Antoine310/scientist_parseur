"""Public synthetic hierarchy with reused labels and generated indices."""
import json

from rtlprep.native_ledger import require
from rtlprep.scope_values import elaborate

TEMPLATE = """module lane #(parameter int ID=0)();
endmodule
module bank #(parameter bit SWAP=0)();
  for (genvar i=0; i<4; i++) begin : g
    if ((i % 2) == int'(SWAP)) begin : even_match
      lane #(.ID(i+10)) u();
    end else begin : other
      lane #(.ID(i+20)) u();
    end
  end
endmodule
module grid;
  bank #(.SWAP(CHOICE)) left_bank();
  bank #(.SWAP(!CHOICE)) right_bank();
endmodule
"""
IDS = ((10, 21, 12, 23), (20, 11, 22, 13))


def source(tag):
    require(type(tag) is int and tag in (0, 1), "grid profile")
    return TEMPLATE.replace("CHOICE", f"1'b{tag}").encode()


def check(doc, tag):
    rows = doc["instances"]
    expected = {"grid": "grid"}
    for bank, choice in (("left_bank", tag), ("right_bank", 1-tag)):
        parent = "grid."+bank
        expected[parent] = "bank"
        require(rows[parent]["parameters"]["SWAP"]["value"] == choice, "override")
        for i, value in enumerate(IDS[choice]):
            branch = "even_match" if value < 20 else "other"
            path = f"{parent}.g[{i}].{branch}.u"
            expected[path] = "lane"
            require(path in rows and rows[path]["parameters"]["ID"]["value"] == value
                    and rows[path]["site"][:2] == ["grid.sv", 6 if value < 20 else 8],
                    "iteration identity")
    require({k: r["module"] for k, r in rows.items()} == expected, "active set")
    return doc


if __name__ == "__main__":
    print(json.dumps({str(i): check(elaborate({"grid.sv": source(i)}, "grid"), i)
                      for i in (0, 1)}, sort_keys=True))
