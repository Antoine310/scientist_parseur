"""Serveur MCP local (stdio) basé sur le SDK *officiel* mcp 2.x.

Aucun des outils exposés n'exécute slang, Verilator, Yosys, SBY ou EQY.
L'opérateur sélectionne explicitement les artefacts au démarrage.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from .mcp_data import ReadOnlyRtl


def create_server(snapshot: ReadOnlyRtl):
    """Construire un MCPServer officiel sans rendre mcp obligatoire ailleurs."""
    try:
        from mcp.server import MCPServer
    except ImportError as exc:
        raise RuntimeError(
            "MCP absent : utiliser Python >=3.11 et pip install -e '.[mcp]'"
        ) from exc

    server = MCPServer("RTLPrep")

    @server.tool(structured_output=True)
    def rtl_capabilities() -> dict[str, Any]:
        """Décrire les sources disponibles, limites et absence d'exécution EDA."""
        return snapshot.capabilities()

    @server.tool(structured_output=True)
    def rtl_modules(limit: int = 50, offset: int = 0) -> dict[str, Any]:
        """Lister les modules depuis un index RTLPrep v1, avec pagination."""
        return snapshot.modules(limit, offset)

    @server.tool(structured_output=True)
    def rtl_instances(limit: int = 50, offset: int = 0) -> dict[str, Any]:
        """Lister les chemins d'instances élaborées, de façon paginée."""
        return snapshot.instances(limit, offset)

    @server.tool(structured_output=True)
    def rtl_module(name: str, limit: int = 50, offset: int = 0,
                   view: Literal["summary", "instances", "impact"] = "summary",
                   depth: int | None = None, snapshot_sha256: str | None = None) -> dict[str, Any]:
        """Module exact. instances montre les occurrences actives, impact leurs ancêtres
        (depth 1–128, défaut 8), sans effet fonctionnel déduit. Pour ces deux vues,
        reprendre avec next_offset comme offset et le même snapshot_sha256.
        """
        return snapshot.module(name, limit, offset, view=view, depth=depth,
                               snapshot_sha256=snapshot_sha256)

    @server.tool(structured_output=True)
    def rtl_instance(path: str) -> dict[str, Any]:
        """Afficher les ports et la provenance d'une instance exacte."""
        return snapshot.instance(path)

    @server.tool(structured_output=True)
    def rtl_signal(instance_path: str, name: str) -> dict[str, Any]:
        """Lire les déclarations et les ports d'un signal de l'index."""
        return snapshot.signal(instance_path, name)

    @server.tool(structured_output=True)
    def rtl_find_signals(query: str, limit: int = 20,
                         offset: int = 0) -> dict[str, Any]:
        """Rechercher par sous-chaîne dans les noms de signaux et ports."""
        return snapshot.find_signals(query, limit, offset)

    @server.tool(structured_output=True)
    def rtl_trace(signal: str, direction: str = "fanin", depth: int = 3,
                  max_edges: int = 50) -> dict[str, Any]:
        """Parcours borné des influences possibles, PAS preuve de causalité."""
        return snapshot.trace(signal, direction, depth, max_edges)

    @server.tool(structured_output=True)
    def rtl_expressions(signal: str, limit: int = 20,
                        offset: int = 0) -> dict[str, Any]:
        """Lire les expressions continues et procédurales d'un signal exact."""
        return snapshot.expressions(signal, limit, offset)

    @server.tool(structured_output=True)
    def rtl_register_flow(signal: str, limit: int = 20,
                          offset: int = 0) -> dict[str, Any]:
        """Lire les chemins syntaxiques always_ff et le dernier NBA par chemin.

        Ne prouve ni la faisabilité d'un chemin ni le maintien d'un registre.
        """
        return snapshot.register_flow(signal, limit, offset)

    @server.tool(structured_output=True)
    def rtl_sequential_candidates(signal: str, limit: int = 20,
                                  offset: int = 0) -> dict[str, Any]:
        """Candidats syntaxiques de transitions, resets et priorites NBA locales.

        Ne simule pas l'etat ni les resets, et ne prouve aucune transition.
        """
        return snapshot.sequential_candidates(signal, limit, offset)

    @server.tool(structured_output=True)
    def rtl_bit_accesses(signal: str, limit: int = 20,
                         offset: int = 0) -> dict[str, Any]:
        """Lire les sélections de bits et positions de concaténations connues.

        Ces correspondances syntaxiques ne prouvent pas une influence fonctionnelle.
        """
        return snapshot.bit_accesses(signal, limit, offset)

    @server.tool(structured_output=True)
    def rtl_coverage(signal: str | None = None, limit: int = 20,
                     offset: int = 0) -> dict[str, Any]:
        """Lire la couverture observée et les exclusions, PAS un taux de RTL compris."""
        return snapshot.coverage(signal, limit, offset)

    @server.tool(structured_output=True)
    def rtl_warnings(limit: int = 20, offset: int = 0) -> dict[str, Any]:
        """Lire les limitations explicites du graphe (pagination obligatoire)."""
        return snapshot.warnings(limit, offset)

    @server.tool(structured_output=True)
    def rtl_source(filename: str, line: int, radius: int = 3) -> dict[str, Any]:
        """Lire un extrait d'un fichier expressément autorisé par le manifeste."""
        return snapshot.source(filename, line, radius)

    @server.tool(structured_output=True)
    def rtl_evidence(signal: str | None = None, limit: int = 20,
                     offset: int = 0) -> dict[str, Any]:
        """Relier provenance RTL, hypotheses et rapports sim/formal/EQY.

        Aucune preuve par signal inferee d'un rapport au niveau design.
        """
        return snapshot.evidence(signal, limit, offset)

    @server.tool(structured_output=True)
    def rtl_member_evidence(category: str | None = None, signal: str | None = None,
                            limit: int = 20, offset: int = 0) -> dict[str, Any]:
        """Candidats membres stockés, filtrés et paginés, sans recalcul.

        Six catégories distinctes : position, local_constant,
        configuration_constant, logical_reference, nba_sampled, nba_constant.
        Signal exact source ou cible. Canal absent != zéro publié.
        Ni preuve fonctionnelle, ni transition globale, ni preuve formelle.
        """
        return snapshot.member_evidence(category, signal, limit, offset)

    @server.tool(structured_output=True)
    def rtl_validations(limit: int = 20, offset: int = 0) -> dict[str, Any]:
        """Lire les statuts de rapports existants, sans exécuter de validation."""
        return snapshot.validations(limit, offset)

    if snapshot.selection_census_report is not None:
        @server.tool(structured_output=True)
        def rtl_selection_census(version: int, classification: str | None = None,
                                 instance: str | None = None, limit: int = 20, offset: int = 0) -> dict[str, Any]:
            """Lire un census stocké, version 1 ou 2 explicite, sans EDA ni preuve fonctionnelle."""
            return snapshot.selection_census(version,classification,instance,limit,offset)

    if snapshot.knowledge_report is not None:
        @server.tool(structured_output=True)
        def rtl_knowledge(category: str, target: str | None = None, status: str | None = None,
                          assignment_id: int | None = None, outer_index: int | None = None,
                          limit: int = 20, offset: int = 0) -> dict[str, Any]:
            """Candidats PR129/130 stockés. Cible exacte, pas de parcours du disque.

            Canal absent != zéro résultat. Aucune preuve fonctionnelle, latence,
            causalité ou complétude des writers. Lire provenance et limites.
            """
            return snapshot.knowledge(category,target,status,assignment_id,outer_index,limit,offset)

        @server.tool(structured_output=True)
        def rtl_knowledge_frontier(mode: str, category: str, assignment_id: int | None = None,
                                   target: str | None = None, outer_index: int | None = None,
                                   limit: int = 20, offset: int = 0) -> dict[str, Any]:
            """Strict: candidats locaux et arrêts explicites. Exploratoire: pistes structurelles séparées.

            Pas de composition transitive, causalité ou latence prouvée.
            Un refus, un canal absent et un mot non observé restent distincts.
            """
            return snapshot.knowledge_frontier(mode,category,assignment_id,target,outer_index,limit,offset)

    if snapshot.omission_catalog is not None:
        @server.tool(structured_output=True)
        def rtl_omission_knowledge(ast_path: str | None = None, instance: str | None = None,
                                   status: str | None = None, include_native: bool = False,
                                   limit: int = 20, offset: int = 0) -> dict[str, Any]:
            """Lire les faits hors capture liés à une élaboration et leurs reçus.

            Les candidats binaires locaux et les positions historiques ont leurs contrats natifs.
            """
            return snapshot.omission_knowledge(ast_path, instance, status, include_native, limit, offset)

    if snapshot.non_selection_catalog is not None:
        @server.tool(structured_output=True)
        def rtl_non_selection_catalog(ast_path: str | None = None, instance: str | None = None,
                                      status: str | None = None, admitted_by: str | None = None,
                                      refused_by: str | None = None, limit: int = 20,
                                      offset: int = 0) -> dict[str, Any]:
            """Lire un catalogue autorisé de contrats locaux et leurs refus, par page."""
            return snapshot.non_selection(ast_path, instance, status, admitted_by, refused_by, limit, offset)

    if snapshot.writer_pair_catalog is not None:
        @server.tool(structured_output=True)
        def rtl_writer_pair_catalog(target: str | None = None, ast_path: str | None = None,
                                     status: str | None = None, limit: int = 20,
                                     offset: int = 0, guard_status: str | None = None) -> dict[str, Any]:
            """Lire les paires d'écritures et leurs reçus locaux avec une pagination bornée."""
            return snapshot.writer_pairs(target, ast_path, status, limit, offset, guard_status)

    if snapshot.coordinate_snapshot is not None:
        @server.tool(structured_output=True)
        def rtl_nba_coordinates(configuration_id: str | None = None, site_id: str | None = None,
                                offset: int = 0, limit: int = 8) -> dict[str, Any]:
            """Lister les coordonnées NBA, refus et gardes locales. Aucune exécution déduite."""
            from .coordinate_snapshot import query
            return query(snapshot.coordinate_snapshot, configuration_id, site_id, offset, limit)

    if snapshot.rq_snapshot is not None:
        @server.tool(structured_output=True)
        def rtl_rq_sites(family: str | None = None, file: str | None = None, line: int | None = None,
                         site_id: str | None = None, offset: int = 0, limit: int = 8) -> dict[str, Any]:
            """Lire les sites RQ1, extraits RTL non fiables, faits locaux et refus. Filtres exacts."""
            from .rq_delivery import sites
            return sites(snapshot.rq_snapshot, family, file, line, site_id, offset, limit)

        @server.tool(structured_output=True)
        def rtl_rq_case_labels(arm_id: str | None = None, guard: str | None = None,
                               offset: int = 0, limit: int = 16) -> dict[str, Any]:
            """Lire une liste case restaurée par identifiant de branche ou pointeur de garde."""
            from .rq_delivery import labels
            return labels(snapshot.rq_snapshot, arm_id, guard, offset, limit)

    if snapshot.process_snapshot is not None:
        @server.tool(structured_output=True)
        def rtl_process_receipt(configuration_id: str, target: str) -> dict[str, Any]:
            """Lire un résultat local ou un refus pour une configuration et une cible exactes."""
            from .process_snapshot import query
            return query(snapshot.process_snapshot, configuration_id, target)

    if snapshot.evidence_catalog is not None:
        @server.tool(structured_output=True)
        def rtl_evidence_catalog(design: str | None = None, kind: str | None = None,
                                 item_id: str | None = None, limit: int = 20,
                                 offset: int = 0) -> dict[str, Any]:
            """Lire des preuves locales, témoins, simulations et comparaisons de trace sourcés."""
            return snapshot.evidence_items(design=design, kind=kind, item_id=item_id,
                                           limit=limit, offset=offset)

        @server.tool(structured_output=True)
        def rtl_evidence_metric(item_id: str, metric: str, kind: str, revision: str, scope: str) -> dict[str, Any]:
            """Lire une métrique enregistrée sous les gardes exactes du catalogue."""
            return snapshot.evidence_metric(item_id=item_id, metric=metric, kind=kind, revision=revision, scope=scope)

    return server


def serve(*, index_file: Path | None = None, graph_file: Path | None = None,
          manifest_file: Path | None = None,
          reports_dir: Path | None = None, census_file: Path | None = None,
          knowledge_file: Path | None = None, omission_knowledge_file: Path | None = None,
          non_selection_catalog_file: Path | None = None,
          writer_pair_catalog_file: Path | None = None,
          coordinate_snapshot: list[str] | None = None,
          rq_snapshot: list[str] | None = None,
          process_snapshot: list[str] | None = None,
          evidence_catalog_file: Path | None = None) -> None:
    """Lancer un serveur stdio : aucune écoute HTTP, stdout réservé à MCP."""
    snapshot = ReadOnlyRtl(index_file=index_file, graph_file=graph_file,
                           manifest_file=manifest_file, reports_dir=reports_dir, census_file=census_file,
                           knowledge_file=knowledge_file, omission_knowledge_file=omission_knowledge_file,
                           non_selection_catalog_file=non_selection_catalog_file,
                           writer_pair_catalog_file=writer_pair_catalog_file,
                           coordinate_snapshot=coordinate_snapshot, rq_snapshot=rq_snapshot,
                           process_snapshot=process_snapshot, evidence_catalog_file=evidence_catalog_file)
    create_server(snapshot).run(transport="stdio")


def serve_native(path: str, checksum: str) -> None:
    """Expose just the explicitly selected native snapshot."""
    from .native_delivery import Delivery
    try:
        from mcp.server import MCPServer
    except ImportError as exc:
        raise RuntimeError("Install the optional mcp extra") from exc
    data = Delivery(path, checksum)
    server = MCPServer("RTLPrep native")

    @server.tool(structured_output=True)
    def rtl_native_sites(family: str, instance: str | None = None, slot: int | None = None,
                         offset: int = 0, limit: int = 32) -> dict[str, Any]:
        """Page assignment or member_access sites, or supply instance and slot. Syntax only.
        Source coordinates are file index, line and column. Empty results only mean no match in this view.
        """
        return data.query(family, instance, slot, offset, limit)

    from .native_compact import compact, LEGEND

    def rtl_native_compact(family: str, instance: str | None = None, slot: int | None = None,
                           offset: int = 0, limit: int = 32) -> dict[str, Any]:
        return compact(data.query(family, instance, slot, offset, limit))

    rtl_native_compact.__doc__ = (rtl_native_sites.__doc__ or "") + LEGEND
    server.tool(structured_output=True)(rtl_native_compact)

    server.run(transport="stdio")
