import pytest

from rtlprep.indexed_priority import Indexed
from rtlprep.local_priority import lane, equation
from rtlprep.manifest import Design
from rtlprep.native_census import census
from rtlprep.register_links import register_links
from scripts.h20_check import isolated
from scripts.h26_pipeline import reconcile, INDEX, TERNARY


def compile_one(folder, body, ports, decl=""):
    pytest.importorskip("pyslang")
    code = f"module top({ports});\n{decl}\nalways_comb begin\n{body}\nend\nendmodule\n"
    report = isolated(folder, code, "top", "top.sv", compiler=Indexed)
    item, = report["items"]
    return item


@pytest.mark.parametrize("stages", [1, 2, 4])
def test_shift_matrix_and_lexical_site(tmp_path, stages):
    r = compile_one(tmp_path, """
      for (int unsigned row=0; row<2; row++) begin
        for (int unsigned col=0; col<N-1; col++)
          d[row][col] = q[row][col+1];
        d[row][N-1] = a[row];
      end""", f"input logic [1:0][{stages-1}:0][3:0] q, input logic [1:0][3:0] a,"
               f"output logic [1:0][{stages-1}:0][3:0] d",
               f"localparam int unsigned N={stages};")
    rule = r["rule"]
    target = rule["targets"]["d"]
    assert target["dimensions"] == [2, stages]
    assert len(rule["writes"]) == 2 and len(target["events"]) == stages*2
    assert sum("inactive" in w for w in rule["writes"].values()) == int(stages == 1)
    for i in range(2):
        for j in range(stages):
            terms = lane(target["events"], i*stages+j)
            assert equation(terms) == (f"q[{i}][{j+1}]" if j+1 < stages else f"a[{i}]")


@pytest.mark.parametrize("domain,index,expected", [("7:0", "[2:0]", True), ("6:0", "[2:0]", False),
                                                    ("7:0", "[1:0]", False), ("0:7", "[2:0]", False),
                                                    ("7:0", "signed [2:0]", False)])
def test_binary_memory_domain(tmp_path, domain, index, expected):
    item = compile_one(tmp_path, "y=store[idx];",
                       f"input logic [15:0] store[{domain}], input logic {index} idx, output logic [15:0] y")
    assert item["status"] == ("compiled" if expected else "refused")
    if expected:
        access, = item["rule"]["memory_reads"]
        assert (access["name"], access["index"], access["words"], access["width"]) == ("store", "idx", 8, 16)


@pytest.mark.parametrize("body", [
    "d[0][i]=b;",
    "d[0][0]=b;",
    "for(int unsigned j=0; j<N-3; j++) d[0][j]=b; d[0][0]=b; d[0][1]=b;",
    "for(int unsigned j=0; j<N+1; j++) d[0][j]=b;",
    "for(int unsigned j=0; j<N; j++) d[0][j]=b; d[0][0]=d[0][1];",
    "for(int unsigned j=0; j<N; j++) d[0][j]=b; d[0][0]<=b;",
])
def test_partial_runtime_wrapped_outside_feedback_or_delayed(tmp_path, body):
    item = compile_one(tmp_path, body, "input logic i,b, output logic [0:0][1:0] d",
                       "localparam int unsigned N=2;")
    assert item["status"] == "refused" and "rule" not in item


def test_literal_oob_is_already_rejected_by_the_frontend(tmp_path):
    with pytest.raises(ValueError, match="Slang refused strict elaboration"):
        compile_one(tmp_path, "for(int unsigned j=0; j<N; j++) d[0][j]=b; d[0][N]=b;",
                    "input logic i,b, output logic [0:0][1:0] d", "localparam int unsigned N=2;")


def links(folder, assignment, reverse=False):
    pytest.importorskip("pyslang")
    path = folder/"link.sv"
    comb = "always_comb begin outp=stage; next_d=a; end"
    ff = f"always_ff @(posedge clock or negedge rst_n) begin if(rst_n) begin {assignment} end end"
    path.write_text("module link(input logic clock, rst_n, a, output logic outp);\n"
                    "logic stage,next_d;\n" + "\n".join([ff, comb] if reverse else [comb, ff]) + "\nendmodule\n")
    design = Design(folder/"design.json", "link", (path,), (), ())
    ref = census(design, folder)
    slots = [j for j, site in enumerate(ref["instances"]["link"]["sites"]) if site[0] == "process"]
    c, e = reversed(slots) if reverse else slots
    return register_links(design, folder, ref, {("link", c): e})["link", c]


@pytest.mark.parametrize("reverse", [True, False])
def test_bound_pair_in_either_order(tmp_path, reverse):
    result = links(tmp_path, "stage <= next_d;", reverse)
    edge, = result["links"]
    assert (edge["d"], edge["q"], edge["width"]) == ("next_d", "stage", 1)
    assert result["edges"] == [["PosEdge", "clock"], ["NegEdge", "rst_n"]]
    assert result["updates"][0]["path"] == [["rst_n", True]]


@pytest.mark.parametrize("assignment", ["stage <= a;", "stage = next_d;", "stage <= next_d; stage <= a;",
                                        "stage <= !next_d;"])
def test_unbound_or_ambiguous_pair(tmp_path, assignment):
    with pytest.raises(ValueError, match="unbound feedback pair|edge write|multiple register sites"):
        links(tmp_path, assignment)


@pytest.mark.parametrize("key", ["configuration_id", "population_sha256", "prior", "choices", "indices"])
def test_h26b_cannot_drift(key):
    choice = dict(instance="a", slot=0, initial_reason=TERNARY)
    index = dict(instance="b", slot=1, initial_reason=INDEX)
    prior = dict(configuration_id="c", population_sha256="p", prior=["x"], changes=[choice])
    result = dict(prior, changes=[dict(choice), index])
    assert reconcile(result, prior, {("b", 1)}) == {("b", 1): index}
    if key == "choices":
        result["changes"][0]["slot"] = 1
    elif key == "indices":
        result["changes"].pop()
    else:
        result[key] = "changed"
    with pytest.raises(ValueError):
        reconcile(result, prior, {("b", 1)})


def test_shadowing_does_not_match_register(tmp_path):
    with pytest.raises(ValueError, match="local state"):
        links(tmp_path, "logic next_d; stage <= next_d;")
