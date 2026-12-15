import pytest

from rtlprep.conservation import summarize


def test_access_does_not_promote_omission():
    row = dict(id="one", family="assignment", representation="omitted", source_line="verified")
    result = summarize([row])["assignment"]
    assert result["fields"]["unassessed"] == result["mcp_line"]["unassessed"] == 1
    assert result["representation"]["omitted"] == result["source_line"]["verified"] == 1
    with pytest.raises(ValueError, match="duplicate"):
        summarize([row, row])
    with pytest.raises(ValueError, match="invalid"):
        summarize([dict(row, fields="proven")])


def test_reference_does_not_trust_changed_source(tmp_path):
    import shutil
    from rtlprep.conservation import reference
    from scripts.check_slice_writers import FIX, measure
    if not shutil.which("slang"):
        pytest.skip("slang unavailable")
    source = tmp_path / "slice_writers.sv"
    shutil.copyfile(FIX / source.name, source)
    ast, report, _, _ = measure(source, tmp_path / "run", root=tmp_path)
    assert reference(ast, report, tmp_path)["items"]
    source.write_text("// changed")
    with pytest.raises(ValueError, match="source mismatch"):
        reference(ast, report, tmp_path)


def test_wrong_type_at_valid_pointer(tmp_path):
    import shutil
    from rtlprep.conservation import compare_fields, reference
    from scripts.check_slice_writers import FIX, ROOT, measure
    from scripts.prepare_heldout_rtl_views import load
    if not shutil.which("slang"):
        pytest.skip("slang unavailable")
    ast, report, index, _ = measure(FIX / "slice_writers.sv", tmp_path / "run")
    result = reference(ast, report, ROOT)
    index["signals"][0]["type"] = "logic[999:0]"
    compare_fields(ast, report, index, load(tmp_path / "run/slang/rtl_dependencies.json"), result)
    bad, = [r for r in result["items"] if not r.get("checks", {}).get("type", True)]
    assert bad["fields"] == "mismatch" and bad["representation"] == "represented"


def test_pointer_survives_sort_and_equal_keys(tmp_path):
    import shutil
    from rtlprep.capture_omissions import at
    from scripts.check_slice_writers import measure
    from scripts.prepare_heldout_rtl_views import load
    if not shutil.which("slang"):
        pytest.skip("slang unavailable")
    source = tmp_path / "sort_test.sv"
    source.write_text("""module sort_test(input logic clk, x, y, output logic z, a);
  always_ff @(posedge clk) begin z <= x; z <= y; a <= x; end
endmodule
""")
    ast, report, _, _ = measure(source, tmp_path / "run", root=tmp_path)
    graph = load(tmp_path / "run/slang/rtl_dependencies.json")
    sites = [r for r in report["items"] if r["family"] == "assignment"]
    assert len(sites) == 3
    for site in sites:
        assignment = at(ast, site["ast_path"])
        projected = at(graph, site["locators"][0]["pointer"])
        assert projected["target"] == "sort_test." + assignment["left"]["symbol"].split()[-1]
        assert projected["expression"]["name"] == assignment["right"]["symbol"].split()[-1]


def test_inverse_distinguishes_unbound_and_duplicate():
    from rtlprep.conservation import inverse
    item = dict(family="net", locators=[dict(view="index", pointer="/signals/0")], representation="represented")
    missing = dict(family="net", locators=[], representation="omitted", id="missing")
    result = inverse([item, item, missing], dict(signals=[{}, {}], instances=[]), dict(expressions=dict(items=[])))
    assert result["unbound"] == [("index", "/signals/1")]
    assert result["reused"] == [("index", "/signals/0")]
    assert result["omissions"] == ["missing"]


def test_no_fallback_to_ambiguous_basename(tmp_path):
    from rtlprep.census_query import file_sha
    from rtlprep.manifest import load_design
    from rtlprep.source_recovery import recover
    from scripts.check_slice_writers import write_json
    paths = ["a/x.sv", "b/x.sv"]
    for name in paths:
        (tmp_path / name).parent.mkdir()
        (tmp_path / name).write_text(name)
    manifest = tmp_path / "design.json"
    write_json(manifest, {"top": "x", "sources": paths})
    row = dict(source=dict(file=paths[0], line=1), outside_reason=None)
    result = dict(opened={p: file_sha(tmp_path / p) for p in paths}, items=[row])
    recover(result, load_design(manifest), tmp_path)
    assert row["source_line"] == "unavailable" and "line_sha256" not in row


def test_mcp_text_must_match_even_at_correct_line(tmp_path):
    from hashlib import sha256
    from scripts.replay_source_lines import verify
    reply = dict(selected_line=1, file=str(tmp_path), lines=[dict(line=1, text="old")])
    with pytest.raises(ValueError, match="excerpt mismatch"):
        verify(reply, tmp_path, 1, sha256(b"new").hexdigest())


def test_table_excludes_inactive_access_and_duplicate_configurations():
    from rtlprep.conservation import family_table
    row = dict(id="x", family="port", representation="outside_scope", outside_reason="inactive")
    sample = dict(configuration_id="c", population="p", items=[row])
    entry, = family_table([sample])
    assert entry["observed"] == 1 and entry["fields_unassessed"] == entry["in_scope"] == 0
    with pytest.raises(ValueError, match="duplicate configuration"):
        family_table([sample, sample])
    row["source_line"] = "verified"
    with pytest.raises(ValueError, match="outside scope"):
        family_table([sample])


def test_local_loop_iterator_must_bind_to_its_own_scope(tmp_path):
    import shutil
    from rtlprep.capture_omissions import at
    from rtlprep.loop_receipts import extract
    from scripts.check_slice_writers import measure
    if not shutil.which("slang"):
        pytest.skip("slang unavailable")
    source = tmp_path / "loops.sv"
    source.write_text("""module loops(input logic [3:0] x, output logic y, z);
 always_comb begin
    for (int i=0; i<4; i++) begin y = x[i]; end
    for (int i=3; i>=0; i--) begin z = x[i]; end
 end
endmodule
""")
    ast, report, index, _ = measure(source, tmp_path / "run", root=tmp_path)
    first, second = extract(ast, report, index)
    assert first["indices"] == [0, 1, 2, 3] and second["indices"] == [3, 2, 1, 0]
    loops = [at(ast, r["ast_path"]) for r in report["items"] if r["family"] == "procedural_loop"]
    loops[0]["steps"][0]["operand"]["symbol"] = loops[1]["steps"][0]["operand"]["symbol"]
    bad, good = extract(ast, report, index)
    assert bad["refusal"] == "iterator_identity" and "indices" not in bad and good == second
