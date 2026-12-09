from scripts.diagnose_evidence_citations import ident_status, line_status, row


def test_citation_syntax_and_availability_are_distinct():
    assert ident_status("fact", {"fact"}) == "present"
    assert ident_status("fact:123", {"fact"}) == "decorated_id"
    assert ident_status("other", {"fact"}) == "absent_id"
    visible = {"prim_arbiter_ppc.sv": [74]}
    assert line_status("prim_arbiter_ppc.sv:74", visible) == "present"
    assert line_status("prim_arbiter_ppc.sv:75", visible) == "absent_line"
    assert line_status("File prim_arbiter_ppc.sv:74", visible) == "malformed_locator"


def test_present_reference_can_lack_support():
    partial = row("probe", "evidence", 2, ["fact"], 2, ["present"], False)
    assert partial["exact"] and not partial["exact_and_supported"]
    refused = row("probe", "evidence", 2, [], None, [], True)
    assert refused["affirmed_without_information"] and not refused["exact_and_supported"]
