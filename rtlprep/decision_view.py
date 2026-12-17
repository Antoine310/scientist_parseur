"""Read-only links from a local summary to its exact parameter_flow evidence."""
from copy import deepcopy
from hashlib import sha256
import re

from .behavior_summary import summarize
from .native_ledger import require
from .operator_lookup import encode


def digest(value):
    return sha256(encode(value)).hexdigest()


class DecisionView:
    """One trusted elaboration. References detect drift, not authorization."""

    def __init__(self, flow: dict, profile: str, checksums: dict[str, str]):
        require(isinstance(profile, str) and profile.strip() and len(profile) <= 256, "profile")
        require(isinstance(checksums, dict) and checksums and all(
            isinstance(k, str) and k and isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v)
            for k, v in checksums.items()), "source manifest")
        require(flow.get("schema") == "parameter_flow_v1", "flow schema")
        self._flow = deepcopy(flow)
        self._checksums = dict(checksums)
        self._profile = profile
        self._snapshot = digest(["decision_view_v1", profile, checksums, digest(self._flow)])

    def _ref(self, target):
        require(isinstance(target, str) and target.strip() and len(target) <= 1024, "target")
        return digest([self._snapshot, target])

    def overview(self, target: str) -> dict:
        ref = self._ref(target)
        summary = summarize(self._flow, target)
        return dict(profile=self._profile, snapshot=self._snapshot, summary=summary,
                    detail_ref=ref if summary["matching_items"] else None)

    def detail(self, target: str, ref: str) -> dict:
        require(self._ref(target) == ref, "foreign reference")
        items = [i for i in self._flow["items"] if i["target"] == target]
        require(items, "target not in view")
        return dict(snapshot=self._snapshot, profile=self._profile, target=target,
                    qualification=self._flow["qualification"], counts=deepcopy(self._flow["counts"]),
                    caveat=self._flow["caveat"], items=deepcopy(items))
