"""Backend MCP lecture seule : interrogation de rapports RTLPrep préexistants.

Aucun outil EDA ni sous-processus n'est lancé. Les chemins sont *fixés au
démarrage par l'opérateur*, pas fournis par les appels MCP. La session
contient un snapshot et ne recalcule aucune preuve.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .dependencies import GRAPH_SCHEMA_VERSION, trace_dependencies
from .index import (
    SCHEMA_VERSION, get_instance, get_instance_tree, get_module_summary,
    get_signal_info, get_source_context, list_modules,
)
from .manifest import load_design
from .runner import fingerprint
from .evidence import build_evidence_view
from .analysis_budgets import DEFAULT_BUDGET, measure_tree
from .census_query import load_report as load_census, query_census, file_sha
from .knowledge_query import load_snapshot as load_knowledge, query_knowledge, CHANNELS as KNOWLEDGE_CHANNELS, MAX_RESPONSE_BYTES as KNOWLEDGE_RESPONSE_BYTES
from .knowledge_frontier import query_frontier, check_binding
from .omission_knowledge import load_catalog, query_catalog
from .non_selection_query import load_catalog as load_non_selection_catalog
from .non_selection_query import query_catalog as query_non_selection_catalog
from .writer_pair_query import load_pair_catalog, query_pair_catalog
from .evidence_catalog import load_catalog as load_evidence_catalog, query_catalog as query_evidence_catalog
from .evidence_catalog import read_metric as read_evidence_metric
from .census_query import _load as _load_with_digest
from .member_query import (MAX_GRAPH_BYTES as MEMBER_GRAPH_BYTES, member_summary,
                           query_members)

MAX_INDEX_BYTES = 12 * 1024 * 1024
MAX_GRAPH_BYTES = MEMBER_GRAPH_BYTES
MAX_MEMBER_RESPONSE_BYTES = 256 * 1024
MAX_REPORT_BYTES = 1024 * 1024
MAX_ITEMS = 100
REPORT_NAMES = (
    "analyze.result.json", "index.result.json", "deps.result.json",
    "simulation.result.json", "formal.result.json",
    "equivalence.result.json", "lint.result.json", "synth.result.json",
)
REPORT_FIELDS = frozenset({
    "task", "status", "error", "top", "tests", "passed", "failed",
    "skipped", "returncode", "elapsed_seconds", "proof", "cover",
    "equivalent", "eqy_verdict", "partition_count", "graph_warnings",
    "edges", "index", "dependencies", "cell_count", "source_fingerprint",
    "assumptions", "gold_fingerprint", "gate_fingerprint",
    "top_gold", "top_gate",
})


def _load_json(path: Path, *, max_bytes: int) -> dict[str, Any]:
    if not path.is_file() or path.stat().st_size > max_bytes:
        raise ValueError(f"Rapport absent ou trop volumineux : {path.name}")
    with path.open("rb") as stream:
        raw = stream.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(f"Rapport trop volumineux : {path.name}")
    try:
        value = json.loads(raw.decode("utf-8"))
    except RecursionError as exc:
        raise ValueError(f"Profondeur JSON excessive : {path.name}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Rapport JSON invalide (objet attendu) : {path.name}")
    return value


def _page(items: list[Any], limit: int, offset: int) -> dict[str, Any]:
    if (type(limit) is not int or type(offset) is not int
            or not 1 <= limit <= MAX_ITEMS or offset < 0):
        raise ValueError(f"Pagination : 1 <= limit <= {MAX_ITEMS} et offset >= 0")
    selected = items[offset: offset + limit]
    return {
        "total": len(items), "offset": offset, "items": selected,
        "next_offset": offset + limit if offset + limit < len(items) else None,
    }


class ReadOnlyRtl:
    """Vue d'un ensemble *explicitement fourni* d'artefacts et du manifeste.

    Sans argument fichier dans les méthodes exposées, un agent ne peut pas
    explorer librement le disque. Les fichiers lus sont des données non fiables.
    """

    def __init__(self, *, index_file: Path | None = None,
                 graph_file: Path | None = None,
                 manifest_file: Path | None = None,
                 reports_dir: Path | None = None,
                 census_file: Path | None = None, knowledge_file: Path | None = None,
                 omission_knowledge_file: Path | None = None,
                 non_selection_catalog_file: Path | None = None,
                 writer_pair_catalog_file: Path | None = None,
                 coordinate_snapshot: list[str] | None = None,
                 rq_snapshot: list[str] | None = None,
                 process_snapshot: list[str] | None = None,
                 evidence_catalog_file: Path | None = None) -> None:
        self.rq_snapshot = None
        if rq_snapshot is not None:
            if any((index_file, graph_file, manifest_file, reports_dir, census_file, knowledge_file,
                    omission_knowledge_file, non_selection_catalog_file, writer_pair_catalog_file,
                    evidence_catalog_file, coordinate_snapshot, process_snapshot)):
                raise ValueError("RQ snapshot requires a separate server")
            from .rq_delivery import load_delivery
            self.rq_snapshot = load_delivery(*rq_snapshot)
        self.coordinate_snapshot = None
        if coordinate_snapshot is not None:
            from .coordinate_snapshot import load_coordinates
            self.coordinate_snapshot = load_coordinates(*coordinate_snapshot)
        self.process_snapshot = None
        if process_snapshot is not None:
            from .process_snapshot import load_process_snapshot
            self.process_snapshot = load_process_snapshot(*process_snapshot)
        if not any((index_file, graph_file, reports_dir, census_file, knowledge_file, omission_knowledge_file,
                    non_selection_catalog_file, writer_pair_catalog_file, evidence_catalog_file, coordinate_snapshot, process_snapshot, rq_snapshot)):
            raise ValueError("Fournir --index, --graph, --reports-dir, --selection-census, --knowledge --omission-knowledge --non-selection-catalog ou --writer-pair-catalog ou --evidence-catalog")
        artifact_hashes = {}
        if index_file is not None and any(x is not None for x in
                                          (omission_knowledge_file, non_selection_catalog_file, writer_pair_catalog_file)):
            self.index, artifact_hashes["rtl_index.json"] = _load_with_digest(Path(index_file), MAX_INDEX_BYTES)
        else:
            self.index = (_load_json(Path(index_file), max_bytes=MAX_INDEX_BYTES)
                          if index_file is not None else None)
        self._knowledge_graph_sha256 = None
        if graph_file is not None and any(x is not None for x in
                                          (knowledge_file, omission_knowledge_file, non_selection_catalog_file, writer_pair_catalog_file)):
            self.graph, graph_hash = _load_with_digest(Path(graph_file), MAX_GRAPH_BYTES)
            artifact_hashes["rtl_dependencies.json"] = graph_hash
            if knowledge_file is not None:
                self._knowledge_graph_sha256 = graph_hash
        else:
            self.graph = (_load_json(Path(graph_file), max_bytes=MAX_GRAPH_BYTES)
                          if graph_file is not None else None)
        if self.index is not None and self.index.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("Index RTL non compatible (attendu : v1)")
        if self.graph is not None and self.graph.get("schema_version") != GRAPH_SCHEMA_VERSION:
            raise ValueError("Graphe RTL non compatible (attendu : v1)")
        if self.graph is not None:
            measure_tree(self.graph, stage="mcp_graph_read",
                         max_values=DEFAULT_BUDGET.max_graph_values,
                         max_depth=DEFAULT_BUDGET.max_graph_depth)
            # Validate member structure once at snapshot admission; no EDA.
            self._member_channels = member_summary(self.graph)
        else:
            self._member_channels = {}
        if self.index is not None and self.graph is not None:
            if self.index.get("top") != self.graph.get("top"):
                raise ValueError("Index et graphe : modules top différents")
        self.selection_census_report=load_census(census_file) if census_file is not None else None
        if self.selection_census_report is not None:
            census=self.selection_census_report
            for data,path,name in ((self.index,index_file,"rtl_index.json"),(self.graph,graph_file,"rtl_dependencies.json")):
                if data is not None and (data.get("top")!=census["top"] or data.get("source_fingerprint")!=census["source_fingerprint"]
                        or file_sha(path)!=census["input_sha256"][name]):
                    raise ValueError("Selection census : artefacts incompatibles")
        self.knowledge_report=load_knowledge(knowledge_file) if knowledge_file is not None else None
        if self.knowledge_report is not None:
            knowledge=self.knowledge_report
            for data,path,name in ((self.index,index_file,"rtl_index.json"),(self.graph,graph_file,"rtl_dependencies.json")):
                if data is not None and (data.get("top")!=knowledge["top"] or data.get("source_fingerprint")!=knowledge["source_fingerprint"]
                        or file_sha(path)!=knowledge["input_sha256"][name]):
                    raise ValueError("Knowledge : artefacts incompatibles")
            if self.graph is not None:
                check_binding(knowledge,self.graph,self._knowledge_graph_sha256)
            if self.selection_census_report is not None:
                if any(self.selection_census_report[k]!=knowledge[k] for k in ("top","source_fingerprint","input_sha256")):
                    raise ValueError("Knowledge et census : artefacts incompatibles")
        self.omission_catalog = load_catalog(omission_knowledge_file) if omission_knowledge_file is not None else None
        if self.omission_catalog is not None:
            expected = self.omission_catalog["input_sha256"]
            if any(expected[k] != digest for k, digest in artifact_hashes.items()):
                raise ValueError("Catalogue hors capture : artefacts incompatibles")
            for other in (self.selection_census_report, self.knowledge_report):
                if other is not None and other["input_sha256"] != expected:
                    raise ValueError("Catalogue hors capture : rapport d'une autre élaboration")
        self.non_selection_catalog = (load_non_selection_catalog(non_selection_catalog_file)
                                      if non_selection_catalog_file is not None else None)
        if self.non_selection_catalog is not None:
            expected = self.non_selection_catalog["input_sha256"]
            if any(expected[k] != digest for k, digest in artifact_hashes.items()):
                raise ValueError("Catalogue hors sélection : artefacts incompatibles")
            for other in (self.selection_census_report, self.knowledge_report, self.omission_catalog):
                if other is not None and other["input_sha256"] != expected:
                    raise ValueError("Catalogue hors sélection : rapport d'une autre élaboration")
        self.writer_pair_catalog = (load_pair_catalog(writer_pair_catalog_file)
                                    if writer_pair_catalog_file is not None else None)
        if self.writer_pair_catalog is not None:
            expected = self.writer_pair_catalog["input_sha256"]
            if any(expected[k] != digest for k, digest in artifact_hashes.items()):
                raise ValueError("Catalogue des paires : artefacts incompatibles")
            for other in (self.selection_census_report, self.knowledge_report, self.omission_catalog,
                          self.non_selection_catalog):
                if other is not None and other["input_sha256"] != expected:
                    raise ValueError("Catalogue des paires : rapport d'une autre élaboration")
        self.evidence_catalog = (load_evidence_catalog(evidence_catalog_file)
                                 if evidence_catalog_file is not None else None)
        self.design = load_design(manifest_file) if manifest_file is not None else None
        # The same top is not sufficient to establish the same RTL revision.
        # Missing fingerprints remain explicitly unverifiable (older fixtures).
        fingerprints = {
            item["source_fingerprint"]
            for item in (self.index, self.graph, self.selection_census_report, self.knowledge_report)
            if item is not None and isinstance(item.get("source_fingerprint"), str)
            and item["source_fingerprint"]
        }
        if len(fingerprints) > 1:
            raise ValueError("Index et graphe : empreintes RTL incompatibles")
        self.artifact_fingerprint = next(iter(fingerprints), None)
        tops = [item["top"] for item in (self.index, self.graph, self.selection_census_report, self.knowledge_report) if item is not None]
        if self.design is not None and tops and any(top != self.design.top for top in tops):
            raise ValueError("Le top du manifeste diffère des rapports")
        self.reports: dict[str, dict[str, Any]] = {}
        if reports_dir is not None:
            folder = Path(reports_dir).expanduser().resolve()
            if not folder.is_dir():
                raise ValueError("Dossier des rapports absent")
            for basename in REPORT_NAMES:
                report = folder / basename
                if not report.is_file():
                    continue
                if not report.resolve().is_relative_to(folder):
                    raise ValueError("Lien symbolique de rapport hors du dossier autorisé")
                stored = _load_json(report, max_bytes=MAX_REPORT_BYTES)
                self.reports[basename] = {
                    k: v for k, v in stored.items() if k in REPORT_FIELDS
                }

    def capabilities(self) -> dict[str, Any]:
        """Portée exacte du snapshot ; **aucun** outil de compilation exposé."""
        return {
            "mode": "read_only_snapshot",
            "runs_eda": False, "edits_files": False, "uses_paid_llm_api": False,
            "index_available": self.index is not None,
            "graph_available": self.graph is not None,
            "selection_census_available": self.selection_census_report is not None,
            "selection_census_versions": [1,2] if self.selection_census_report is not None else [],
            "non_selection_catalog_available": self.non_selection_catalog is not None,
            "coordinate_snapshot_available": self.coordinate_snapshot is not None,
            **({"rq_snapshot_available": True, "rq_configuration": self.rq_snapshot[1]["configuration"]}
               if self.rq_snapshot is not None else {}),
            "process_snapshot_available": self.process_snapshot is not None,
            "evidence_catalog_available": self.evidence_catalog is not None,
            "writer_pair_catalog_available": self.writer_pair_catalog is not None,
            "knowledge_available": self.knowledge_report is not None,
            "knowledge_frontier_modes": ["strict","exploratory"] if self.knowledge_report is not None else [],
            "knowledge_frontier_bound_graph": self.knowledge_report is not None and self._knowledge_graph_sha256 is not None,
            "knowledge_channel_status": {k:("published" if self.knowledge_report is not None and k in self.knowledge_report["channels"] else "not_published") for k in KNOWLEDGE_CHANNELS},
            "knowledge_query_limits": {"page_items":MAX_ITEMS,"response_compact_json_bytes":KNOWLEDGE_RESPONSE_BYTES},
            "knowledge_bound_artifacts": [name for name,present in (("rtl_index.json",self.index is not None),("rtl_dependencies.json",self.graph is not None)) if present and self.knowledge_report is not None],
            "evidence_available": self.graph is not None,
            "member_evidence_available": any(c["status"] == "published"
                                             for c in self._member_channels.values()),
            "member_channel_status": {k: c["status"] for k,c in self._member_channels.items()},
            "member_query_limits": {"graph_bytes": MAX_GRAPH_BYTES,
                                    "page_items": MAX_ITEMS,
                                    "response_compact_json_bytes": MAX_MEMBER_RESPONSE_BYTES},
            "expressions_available": isinstance(
                self.graph.get("expressions"), dict) if self.graph else False,
            "sequential_candidates_available": (
                isinstance(self.graph.get("sequential_candidates"), dict)
                and self.graph["sequential_candidates"].get("schema_version") == 1
            ) if self.graph else False,
            "register_flow_available": (
                isinstance(self.graph.get("register_flow"), dict)
                and self.graph["register_flow"].get("schema_version") == 1
            ) if self.graph else False,
            "coverage_available": (
                isinstance(self.graph.get("coverage"), dict)
                and self.graph["coverage"].get("schema_version") == 1
            ) if self.graph else False,
            "bit_accesses_available": (
                isinstance(self.graph.get("bit_accesses"), dict)
                and self.graph["bit_accesses"].get("schema_version") == 1
            ) if self.graph else False,
            "source_available": self.design is not None,
            "report_names": sorted(self.reports),
            "artifact_fingerprint_present": self.artifact_fingerprint is not None,
            "source_snapshot_status": self._source_snapshot_status(),
            "top": self.index.get("top") if self.index else (
                self.graph.get("top") if self.graph else (
                    self.design.top if self.design else (self.selection_census_report["top"] if self.selection_census_report is not None else (self.knowledge_report["top"] if self.knowledge_report is not None else None)))),
            "graph_warnings_count": len(self.graph.get("warnings", []))
            if self.graph else None,
            "caveat": "Rapports existants, non recalculés ; graphe partiel et non preuve formelle.",
        }

    def _source_snapshot_status(self) -> str:
        """Compare the recorded RTL with current declared sources when possible.

        This is not cryptographic authentication of CI or transitive include files.
        The check is repeated on use: sources can change after MCP startup.
        """
        if self.artifact_fingerprint is None or self.design is None:
            return "unverifiable"
        try:
            return ("matching" if fingerprint(self.design) == self.artifact_fingerprint
                    else "stale")
        except OSError:
            return "unavailable"

    def _report_source_status(self, report: dict[str, Any]) -> str:
        recorded = report.get("source_fingerprint")
        if not isinstance(recorded, str) or not recorded:
            return "unverifiable"
        if self.artifact_fingerprint is not None and recorded != self.artifact_fingerprint:
            return "different_artifact"
        source_status = self._source_snapshot_status()
        if source_status == "stale":
            return "stale_current_sources"
        if source_status == "matching":
            return "matches_current_sources"
        return "matches_artifacts_only" if self.artifact_fingerprint else "unverifiable"

    def modules(self, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        return _page(list_modules(self._index()), limit, offset)

    def instances(self, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        return _page(get_instance_tree(self._index()), limit, offset)

    def module(self, name: str, limit: int = 50, offset: int = 0, *, view: str = "summary",
               depth: int | None = None, snapshot_sha256: str | None = None) -> dict[str, Any]:
        if view != "summary":
            from .inverse_hierarchy import inverse_query
            return inverse_query(self._index(), name, view, depth=depth, limit=limit,
                                 offset=offset, snapshot=snapshot_sha256)
        if depth is not None or snapshot_sha256 is not None:
            raise ValueError("depth and snapshot_sha256 require an inverse view")
        value = get_module_summary(self._index(), name)
        page = _page(value["instances"], limit, offset)
        return {"name": value["name"], "instance_paths": _page(
            value["instance_paths"], limit, offset), "instances": page}

    def instance(self, path: str) -> dict[str, Any]:
        return get_instance(self._index(), path)

    def signal(self, instance_path: str, name: str) -> dict[str, Any]:
        return get_signal_info(self._index(), instance_path, name)

    def find_signals(self, query: str, limit: int = 20,
                     offset: int = 0) -> dict[str, Any]:
        """Case-insensitive substring lookup in declared signals and ports.

        A match is a name lookup, not evidence of behavioral relevance.
        No source paths are accepted from the caller.
        """
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 80:
            raise ValueError("Recherche : query doit contenir 1..80 caractères")
        needle = query.strip().casefold()
        idx = self._index()
        found: dict[tuple[str, str], dict[str, Any]] = {}
        for signal in idx["signals"]:
            path, name = signal["instance_path"], signal["name"]
            qualified = signal.get("path") or f"{path}.{name}"
            if needle in qualified.casefold():
                found[(path, qualified)] = {
                    "instance_path": path, "name": name,
                    "path": qualified, "kind": signal.get("kind"),
                    "source": signal.get("source"),
                }
        for inst in idx["instances"]:
            for port in inst["ports"]:
                path, name = inst["path"], port["name"]
                if needle in f"{path}.{name}".casefold():
                    found.setdefault((path, f"{path}.{name}"), {
                        "instance_path": path, "name": name,
                        "path": f"{path}.{name}",
                        "kind": "Port", "source": port.get("source"),
                    })
        items = [found[key] for key in sorted(found)]
        return _page(items, limit, offset)

    def trace(self, signal: str, direction: str = "fanin", depth: int = 3,
              max_edges: int = 50) -> dict[str, Any]:
        if not 0 <= depth <= 6 or not 1 <= max_edges <= MAX_ITEMS:
            raise ValueError("Trace MCP : profondeur 0..6 et max_edges 1..100")
        result = trace_dependencies(self._graph(), signal, direction,
                                    max_depth=depth, max_edges=max_edges)
        # Le moteur original renvoie TOUS les warnings. Ne jamais les
        # transmettre en bloc (limites de contexte, sortie non bornée).
        warnings = result.pop("graph_warnings", [])
        result["graph_warnings_count"] = len(warnings)
        result["coverage"] = "partial" if warnings else "within_supported_scope"
        result["source_snapshot_status"] = self._source_snapshot_status()
        result["caveat"] = "Influence possible au niveau signal, pas preuve causale."
        return result

    def expressions(self, signal: str, limit: int = 20,
                    offset: int = 0) -> dict[str, Any]:
        """Read bounded, precomputed RHS AST trees for one exact signal.

        No compiler or RTL text parser is invoked. Old graphs require a new
        `rtlprep deps` run; missing expression data is not a negative result.
        """
        if not isinstance(signal, str) or not 1 <= len(signal) <= 256:
            raise ValueError("Expression : signal complet requis (1..256 caractères)")
        graph = self._graph()
        if signal not in graph.get("nodes", []):
            raise KeyError(f"Signal introuvable : {signal}")
        data = graph.get("expressions")
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("Expressions absentes : régénérer le graphe avec rtlprep deps")
        records = data.get("items")
        if not isinstance(records, list):
            raise ValueError("Index d'expressions invalide")
        matches = [entry for entry in records if entry.get("target") == signal]
        return {
            **_page(matches, limit, offset),
            "scope": data.get("scope"),
            "counts": data.get("counts"),
            "source_snapshot_status": self._source_snapshot_status(),
            "caveat": data.get("caveat"),
        }

    def register_flow(self, signal: str, limit: int = 20,
                      offset: int = 0) -> dict[str, Any]:
        """Lecture paginée de chemins always_ff pré-calculés et partiels."""
        if not isinstance(signal, str) or not 1 <= len(signal) <= 256:
            raise ValueError("Register flow : signal complet requis")
        graph = self._graph()
        if signal not in graph.get("nodes", []):
            raise KeyError(f"Signal introuvable : {signal}")
        data = graph.get("register_flow")
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("Register flow absent : régénérer avec rtlprep deps")
        records = data.get("items")
        if not isinstance(records, list):
            raise ValueError("Register flow invalide")
        matches = [item for item in records if item.get("target") == signal]
        return {
            **_page(matches, limit, offset),
            "scope": data.get("scope"),
            "counts": data.get("counts"),
            "identity_policy": data.get("identity_policy", "legacy_unverified"),
            "source_snapshot_status": self._source_snapshot_status(),
            "caveat": data.get("caveat"),
        }

    def sequential_candidates(self, signal: str, limit: int = 20,
                              offset: int = 0) -> dict[str, Any]:
        """Lire les transitions candidates always_ff stockées, sans exécuter EDA."""
        if not isinstance(signal, str) or not 1 <= len(signal) <= 256:
            raise ValueError("Sequential candidates : signal complet requis")
        graph = self._graph()
        if signal not in graph.get("nodes", []):
            raise KeyError(f"Signal introuvable : {signal}")
        data = graph.get("sequential_candidates")
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError(
                "Sequential candidates absents : régénérer avec rtlprep deps"
            )
        records = data.get("items")
        if not isinstance(records, list):
            raise ValueError("Sequential candidates invalides")
        matches = [item for item in records if item.get("target") == signal]
        return {
            **_page(matches, limit, offset),
            "scope": data.get("scope"),
            "counts": data.get("counts"),
            "identity_policy": data.get("identity_policy", "legacy_unverified"),
            "source_snapshot_status": self._source_snapshot_status(),
            "caveat": data.get("caveat"),
        }

    def bit_accesses(self, signal: str, limit: int = 20,
                     offset: int = 0) -> dict[str, Any]:
        """Lire les sélections et segments RHS pré-calculés, sans EDA."""
        if not isinstance(signal, str) or not 1 <= len(signal) <= 256:
            raise ValueError("Bit accesses : signal complet requis")
        graph = self._graph()
        if signal not in graph.get("nodes", []):
            raise KeyError(f"Signal introuvable : {signal}")
        data = graph.get("bit_accesses")
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("Bit accesses absents : régénérer avec rtlprep deps")
        records = data.get("items")
        if not isinstance(records, list):
            raise ValueError("Bit accesses invalides")
        matches = [item for item in records if item.get("target") == signal]
        return {
            **_page(matches, limit, offset),
            "scope": data.get("scope"),
            "counts": data.get("counts"),
            "source_snapshot_status": self._source_snapshot_status(),
            "caveat": data.get("caveat"),
        }

    def coverage(self, signal: str | None = None, limit: int = 20,
                 offset: int = 0) -> dict[str, Any]:
        """Bilan conservateur, pré-calculé, avec pagination des limites.

        Le bilan des analyseurs est toujours global ; signal ne filtre que les
        constatations liées à cette cible exacte. Zéro constatation ne vaut
        jamais une preuve de couverture exhaustive.
        """
        graph = self._graph()
        if signal is not None:
            if not isinstance(signal, str) or not 1 <= len(signal) <= 256:
                raise ValueError("Couverture : nom de signal complet requis")
            if signal not in graph.get("nodes", []):
                raise KeyError(f"Signal inconnu dans le graphe : {signal}")
        report = graph.get("coverage")
        if not isinstance(report, dict) or report.get("schema_version") != 1:
            raise ValueError("Couverture absente : régénérer avec rtlprep deps")
        findings = report.get("findings")
        if not isinstance(findings, list):
            raise ValueError("Constatations de couverture invalides")
        selected = (findings if signal is None
                    else [item for item in findings
                          if isinstance(item, dict) and item.get("target") == signal])
        return {
            **_page(selected, limit, offset),
            "query": signal,
            "finding_filter": "global" if signal is None else "exact_target_only",
            "global_findings_total": report.get("findings_total"),
            "global_findings_truncated": report.get("findings_truncated"),
            "scope": report.get("scope"),
            "assessment": report.get("assessment"),
            "design_coverage": report.get("design_coverage"),
            "analyzers": report.get("analyzers"),
            "source_snapshot_status": self._source_snapshot_status(),
            "caveat": report.get("caveat"),
        }

    def warnings(self, limit: int = 20, offset: int = 0) -> dict[str, Any]:
        return _page(self._graph().get("warnings", []), limit, offset)

    def source(self, filename: str, line: int, radius: int = 3) -> dict[str, Any]:
        if self.design is None:
            raise ValueError("Aucun manifeste autorisé fourni au serveur")
        status = self._source_snapshot_status()
        if status in ("stale", "unavailable"):
            raise ValueError("Sources RTL modifiées ou indisponibles : régénérer les rapports")
        # Un nom de base uniquement, jamais ../secret ou un chemin absolu.
        if filename != Path(filename).name or filename in (".", "..") or "\\" in filename:
            raise ValueError("Utiliser uniquement le nom d'un fichier du manifeste")
        if type(line) is not int or type(radius) is not int or not 1 <= line or not 0 <= radius <= 10:
            raise ValueError("Ligne >= 1 ; rayon limité à 0..10")
        excerpt = get_source_context(self.design.sources, filename, line, radius)
        excerpt["source_snapshot_status"] = status
        return excerpt

    def evidence(self, signal: str | None = None, limit: int = 20,
                 offset: int = 0) -> dict[str, Any]:
        """Relier cible RTL, hypotheses et rapports stockes par empreintes.

        Le champ signal ancre seulement des observations AST ; il ne
        transforme jamais une validation globale en preuve par signal.
        """
        if signal is not None and (
            not isinstance(signal, str) or not 1 <= len(signal) <= 256
        ):
            raise ValueError("Evidence : nom de signal complet requis")
        approved = ({p.name for p in self.design.sources}
                    if self.design is not None else None)
        view = build_evidence_view(
            self._graph(), self.reports, signal=signal,
            artifact_fingerprint=self.artifact_fingerprint,
            source_snapshot_status=self._source_snapshot_status(),
            approved_sources=approved,
        )
        records = view.pop("records")
        return {
            **_page(records, limit, offset),
            **view,
            "origin": "stored_reports_not_reexecuted",
        }

    def member_evidence(self, category: str | None = None, signal: str | None = None,
                        limit: int = 20, offset: int = 0) -> dict[str, Any]:
        """Stored candidates only, with an explicit result byte gate."""
        graph = self._graph()
        if signal is not None and (not isinstance(signal, str) or
                not 1 <= len(signal) <= 1024 or signal not in graph.get("nodes", [])):
            raise ValueError("Member evidence : signal exact du graphe requis")
        result = query_members(graph, category=category, signal=signal,
                               limit=limit, offset=offset)
        result.update(origin="stored_member_candidates_not_reexecuted",
                      source_snapshot_status=self._source_snapshot_status(),
                      artifact_fingerprint=self.artifact_fingerprint)
        # Bound the structured data, not the SDK's transport framing.
        size = len(json.dumps(result, ensure_ascii=True, separators=(",", ":"),
                              allow_nan=False).encode("utf-8"))
        if size > MAX_MEMBER_RESPONSE_BYTES:
            raise ValueError("Member evidence : réponse trop volumineuse, réduire limit")
        return result

    def selection_census(self, version: int, classification: str | None = None,
                         instance: str | None = None, limit: int = 20, offset: int = 0):
        if self.selection_census_report is None:
            raise ValueError("Selection census non configuré")
        return query_census(self.selection_census_report,version=version,classification=classification,
                            instance=instance,limit=limit,offset=offset)

    def knowledge(self, category: str, target: str | None = None, status: str | None = None,
                  assignment_id: int | None = None, outer_index: int | None = None,
                  limit: int = 20, offset: int = 0):
        if self.knowledge_report is None:
            raise ValueError("Knowledge non configuré")
        return query_knowledge(self.knowledge_report,category=category,target=target,status=status,
                               assignment_id=assignment_id,outer_index=outer_index,limit=limit,offset=offset)

    def omission_knowledge(self, ast_path: str | None = None, instance: str | None = None,
                           status: str | None = None, include_native: bool = False,
                           limit: int = 20, offset: int = 0):
        if self.omission_catalog is None:
            raise ValueError("Catalogue hors capture non configuré")
        return query_catalog(self.omission_catalog, ast_path=ast_path, instance=instance, status=status,
                             include_native=include_native, limit=limit, offset=offset)

    def non_selection(self, ast_path: str | None = None, instance: str | None = None,
                      status: str | None = None, admitted_by: str | None = None,
                      refused_by: str | None = None, limit: int = 20, offset: int = 0):
        if self.non_selection_catalog is None:
            raise ValueError("Catalogue hors sélection non configuré")
        return query_non_selection_catalog(self.non_selection_catalog, ast_path=ast_path, instance=instance,
                                           status=status, admitted_by=admitted_by, refused_by=refused_by,
                                           limit=limit, offset=offset)

    def evidence_items(self, *, design: str | None = None, kind: str | None = None,
                       item_id: str | None = None, limit: int = 20, offset: int = 0):
        if self.evidence_catalog is None:
            raise ValueError("Catalogue de résultats non configuré")
        return query_evidence_catalog(self.evidence_catalog, design=design, kind=kind,
                                      item_id=item_id, limit=limit, offset=offset)

    def evidence_metric(self, *, item_id: str, metric: str, kind: str, revision: str, scope: str):
        if self.evidence_catalog is None:
            raise ValueError("Catalogue de résultats non configuré")
        return read_evidence_metric(self.evidence_catalog, item_id=item_id, metric=metric,
                                    kind=kind, revision=revision, scope=scope)

    def writer_pairs(self, target: str | None = None, ast_path: str | None = None,
                     status: str | None = None, limit: int = 20, offset: int = 0,
                     guard_status: str | None = None):
        if self.writer_pair_catalog is None:
            raise ValueError("Catalogue des paires non configuré")
        return query_pair_catalog(self.writer_pair_catalog, target=target, ast_path=ast_path,
                                  status=status, limit=limit, offset=offset, guard_status=guard_status)

    def knowledge_frontier(self, mode: str, category: str, assignment_id: int | None = None,
                           target: str | None = None, outer_index: int | None = None,
                           limit: int = 20, offset: int = 0):
        if self.knowledge_report is None:
            raise ValueError("Knowledge non configuré")
        return query_frontier(self.knowledge_report,mode=mode,category=category,
                              assignment_id=assignment_id,target=target,outer_index=outer_index,
                              graph=self.graph,graph_sha256=self._knowledge_graph_sha256,
                              limit=limit,offset=offset)

    def validations(self, limit: int = 20, offset: int = 0) -> dict[str, Any]:
        items = [{
            "file": name, "data": report, "origin": "stored_report_not_reexecuted",
            "source_relation": self._report_source_status(report),
        } for name, report in sorted(self.reports.items())]
        return _page(items, limit, offset)

    def _index(self) -> dict[str, Any]:
        if self.index is None:
            raise ValueError("Index non configuré : lancer RTLPrep index au préalable")
        return self.index

    def _graph(self) -> dict[str, Any]:
        if self.graph is None:
            raise ValueError("Graphe non configuré : lancer RTLPrep deps au préalable")
        return self.graph
