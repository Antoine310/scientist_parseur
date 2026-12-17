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


def anchors(item):
    yield "process", item.get("source")
    for path in item.get("paths", []):
        for write in path["writes_in_execution_order"]:
            yield "write", write.get("source")
            for arg in write["rhs"].get("operands", []):
                if arg["kind"] == "parameter":
                    yield "reference", arg.get("reference")
                    for role in ("declaration", "initializer"):
                        yield role, arg["parameter"].get(role)


class SourceView(DecisionView):
    """Only operator-supplied bytes. Source labels are never filesystem paths."""

    def __init__(self, flow, profile, checksums, sources):
        super().__init__(flow, profile, checksums)
        require(sources.keys() == checksums.keys(), "source set")
        self._lines = {}
        for label, raw in sources.items():
            require(sha256(raw).hexdigest() == checksums[label], "source digest")
            lines = raw.decode("utf-8").split("\n")
            if lines[-1] == "":
                lines.pop()
            self._lines[label] = lines

    def sources(self, target: str, ref: str) -> dict:
        detail = self.detail(target, ref)
        roles = {}
        refused = []
        for item in detail["items"]:
            for role, location in anchors(item):
                pos = location or {}
                label, line = pos.get("file"), pos.get("line")
                if label not in self._lines or type(line) is not int or not (
                        1 <= line <= len(self._lines[label])):
                    refused.append(dict(role=role, location=location, reason="unavailable_anchor"))
                    continue
                roles.setdefault((label, line), set()).add(role)
        rows = [dict(file=f, line=n, text=self._lines[f][n-1].removesuffix("\r"),
                     roles=sorted(roles[f, n])) for f, n in sorted(roles)]
        return dict(snapshot=self._snapshot, profile=self._profile, target=target,
                    qualification="local_line_excerpts", lines=rows, refused=refused)
