import pytest

from scripts.oracle_lsu_error_boundary_pr239 import core_boundary, expected


def test_error_labels_require_their_own_protocol_indicators():
    assert expected(0b01000) == 0b1000
    assert expected(0b01000, mutant=True) == 0
    assert expected(0b10000) == 0
    assert expected(0b10001) == 1
    assert expected(0b10101) == 2


def test_core_boundary_refuses_changed_wiring():
    text = """
      localparam PULP_SECURE = 0;
      localparam USE_PMP = 0;
      cv32e40p_load_store_unit #(.PULP_OBI(0)) load_store_unit_i (
        .data_err_i(1'b0), .data_err_pmp_i(data_err_pmp)
      );
      if (PULP_SECURE && USE_PMP) begin : gen_pmp
      end else begin : gen_no_pmp
        assign data_err_pmp = 1'b0;
      end
    """
    assert core_boundary(text)["lsu_external_error"] == 0
    with pytest.raises(AssertionError):
        core_boundary(text.replace(".data_err_i(1'b0)", ".data_err_i(ext_err)"))
