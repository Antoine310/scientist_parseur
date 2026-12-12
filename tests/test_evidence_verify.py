from copy import deepcopy
from hashlib import sha256
import json
from zipfile import ZipFile

import pytest

from rtlprep.evidence_verify import archive_args, verify_catalog

CATALOG = {
    "schema_version": 1,
    "items": [{
        "id": "test-item",
        "subject": {"design": "test", "component": "module", "repository": "example/design",
                    "revision": "b" * 40},
        "kind": "simulation_observation", "verdict": "observed", "claim": "Sample observed.",
        "scope": "A test fixture.", "assumptions": ["reset"], "limits": ["one trajectory"],
        "metrics": {},
        "provenance": {"repository": "example/reports", "revision": "a" * 40, "run_id": 25,
                       "artifact_id": 38, "report": "runs/report.json",
                       "pointer": "/obj~1a/rows/0/~0sample"},
    }],
}


def fixture(tmp_path, raw=b'{"obj/a":{"rows":[{"~sample":false}]}}', *, duplicate=False):
    archive = tmp_path / "input.zip"
    catalog = tmp_path / "catalog.json"
    data = deepcopy(CATALOG)
    source = data["items"][0]["provenance"]
    with ZipFile(archive, "w") as output:
        output.writestr(source["report"], raw)
        if duplicate:
            with pytest.warns(UserWarning, match="Duplicate name"):
                output.writestr(source["report"], raw)
    source["report_sha256"] = sha256(raw).hexdigest()
    source["archive_sha256"] = sha256(archive.read_bytes()).hexdigest()
    catalog.write_text(json.dumps(data))
    return catalog, data, archive


def test_pointer_uses_exact_escaped_member_and_array_index(tmp_path):
    catalog, _, archive = fixture(tmp_path)
    verified = verify_catalog(catalog, archive_args([f"38={archive}"]))
    assert verified["verified_items"] == 1
    assert verified["items"]["test-item"]["status"] == "locator_verified"
    assert verified["scope"] == "archive_report_and_pointer_integrity"


@pytest.mark.parametrize(("field", "value", "message"), [
    ("archive_sha256", "d" * 64, "archive SHA-256 mismatch"),
    ("report_sha256", "d" * 64, "report SHA-256 mismatch"),
    ("report", "runs/missing.json", "missing archive member"),
    ("pointer", "/obj~1a/rows/1", "unresolved pointer"),
    ("pointer", "/obj~1a/rows/00", "unresolved pointer"),
])
def test_mismatched_citations_are_rejected(tmp_path, field, value, message):
    catalog, data, archive = fixture(tmp_path)
    data["items"][0]["provenance"][field] = value
    catalog.write_text(json.dumps(data))
    with pytest.raises(ValueError, match=message):
        verify_catalog(catalog, {38: archive})


def test_reject_ambiguous_source_data(tmp_path):
    catalog, _, archive = fixture(tmp_path, duplicate=True)
    with pytest.raises(ValueError, match="ambiguous archive member"):
        verify_catalog(catalog, {38: archive})
    catalog, _, archive = fixture(tmp_path, b'{"a":1,"a":2}')
    with pytest.raises(ValueError, match="duplicate JSON member"):
        verify_catalog(catalog, {38: archive})
    with pytest.raises(ValueError, match="exactly the catalog artifact IDs"):
        verify_catalog(catalog, {39: archive})


@pytest.fixture
def metric_fixture(tmp_path):
    from rtlprep.evidence_catalog import load_catalog, read_metric

    catalog, data, archive = fixture(tmp_path)
    data["items"][0]["metrics"]["observations"] = 1
    catalog.write_text(json.dumps(data))
    query = {"item_id": "test-item", "metric": "observations", "kind": "simulation_observation",
             "revision": "b" * 40, "scope": "A test fixture."}
    return catalog, archive, query, read_metric(load_catalog(catalog), **query)


def test_metric_receipt_resolves_its_archived_locator(tmp_path, metric_fixture):
    from rtlprep.evidence_verify import verify_metric_receipt

    catalog, archive, _, response = metric_fixture
    receipt = tmp_path / "receipt.json"
    receipt.write_text(json.dumps(response, sort_keys=True))
    result = verify_metric_receipt(catalog, receipt, {38: archive})
    assert (result["state"], result["locator"]["pointer"]) == ("recorded", "/obj~1a/rows/0/~0sample")
    with pytest.raises(ValueError, match="exactly the catalog artifact IDs"):
        verify_metric_receipt(catalog, receipt, {})
    with pytest.raises(ValueError, match="archive SHA-256 mismatch"):
        verify_metric_receipt(catalog, receipt, {38: receipt})


@pytest.mark.parametrize("forgery", ["integer", "boolean", "pointer", "duplicate"])
def test_metric_receipt_refuses_typed_and_provenance_substitutions(tmp_path, metric_fixture, forgery):
    from rtlprep.evidence_verify import verify_metric_receipt

    catalog, archive, _, response = metric_fixture
    receipt = tmp_path / "receipt.json"
    if forgery == "pointer":
        response["evidence"]["provenance"]["pointer"] = "/wrong"
    elif forgery != "duplicate":
        response["value"] = 2 if forgery == "integer" else True
    payload = json.dumps(response)
    if forgery == "duplicate":
        payload = '{"value":1,' + payload[1:]
    receipt.write_text(payload)
    with pytest.raises(ValueError, match="duplicate JSON member|differs from the catalog response"):
        verify_metric_receipt(catalog, receipt, {38: archive})


def test_metric_guard_refusal_has_no_archive_claim(tmp_path, metric_fixture):
    from rtlprep.evidence_catalog import load_catalog, read_metric
    from rtlprep.evidence_verify import verify_metric_receipt

    catalog, archive, query, _ = metric_fixture
    receipt = tmp_path / "receipt.json"
    receipt.write_text(json.dumps(read_metric(load_catalog(catalog), **{**query, "revision": "a" * 40})))
    assert verify_metric_receipt(catalog, receipt, {})["locator"] is None
    with pytest.raises(ValueError, match="exactly the catalog artifact IDs"):
        verify_metric_receipt(catalog, receipt, {38: archive})
