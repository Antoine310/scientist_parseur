from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

from .manifest import load_design
from .runner import analyze, doctor, fingerprint, lint, synth, index_design, dependency_design, run_command
from .dependencies import trace_dependencies
from .simulation import simulate
from .formal import formal_verify
from .equivalence import equivalence_check
from .index import (get_instance, get_instance_tree, get_module_summary,
                    get_signal_info, get_source_context, list_modules)


def main() -> int:
    p = argparse.ArgumentParser(prog="rtlprep", description="Outils RTL locaux, sans cle API")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="afficher les outils et paquets disponibles")
    imp = sub.add_parser(
        "import-filelist",
        help="importer une filelist .f en manifeste RTLPrep, sans executer d'outil EDA",
    )
    imp.add_argument("filelist", type=Path, help="filelist .f initiale")
    imp.add_argument("--root", type=Path, required=True,
                     help="racine de confiance limitant toutes les sources et includes")
    imp.add_argument("--top", required=True, help="module top explicite")
    imp.add_argument("--path-var", action="append", default=[], metavar="NAME=VALUE",
                     help="lie explicitement un marqueur de chemin ${NAME} (répétable)")
    imp.add_argument("--out", type=Path, required=True,
                     help="chemin de sortie du manifeste JSON")
    imp.add_argument("--force", action="store_true",
                     help="autoriser le remplacement du manifeste de sortie")

    for name in ("analyze", "lint", "synth", "all", "index", "deps", "simulate", "formal", "hierarchy"):
        s = sub.add_parser(name)
        s.add_argument("manifest", help="chemin vers design.json")
        s.add_argument("--out", default="reports", help="dossier de sortie")
        s.add_argument("--timeout", type=int, default=120, help="timeout par outil en secondes")
        if name == "deps":
            s.add_argument("--member-positions", action="store_true", help="positions typées candidates")
            s.add_argument("--member-combinational", action="store_true", help="constantes et références logiques candidates")
            s.add_argument("--member-sequential", action="store_true", help="relations NBA locales candidates")
            s.add_argument("--member-all", action="store_true", help="activer les trois canaux membres")
    cm = sub.add_parser("completeness", help="mesurer la représentation contre l'inventaire élaboré")
    cm.add_argument("manifest", type=Path)
    cm.add_argument("--root", type=Path, required=True, help="racine des fichiers RTL de cette configuration")
    cm.add_argument("--out", type=Path, required=True, help="nouveau dossier de résultat")
    cm.add_argument("--timeout", type=int, default=120)
    cm.add_argument("--structural-details", action="store_true", help="ajouter les faits de structure élaborée")
    matrix = sub.add_parser("completeness-matrix", help="croiser présence et fidélité par configuration")
    matrix.add_argument("reports", nargs="+", type=Path)
    matrix.add_argument("--out", type=Path, required=True)
    diff = sub.add_parser("completeness-diff", help="comparer deux mesures de la même population exacte")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    diff.add_argument("--out", type=Path, required=True, help="fichier de résultat à créer")
    cb = sub.add_parser("selection-census-build", help="publier un census V1/V2 séparé depuis les artefacts deps existants")
    cb.add_argument("artifact_dir", type=Path)
    cb.add_argument("--out", type=Path, required=True)
    cq = sub.add_parser("selection-census", help="interroger un census stocké, sans EDA")
    cq.add_argument("report", type=Path)
    cq.add_argument("--version", type=int, choices=(1,2), required=True)
    cq.add_argument("--classification", choices=("captured","no_selection_syntax_in_operands","selection_gate_missed_syntax","unsupported_target","not_visited_by_historical_walker"))
    cq.add_argument("--instance")
    cq.add_argument("--limit", type=int, default=20)
    cq.add_argument("--offset", type=int, default=0)
    kb = sub.add_parser("knowledge-build", help="publier les candidats PR129/130 depuis des artefacts existants")
    kb.add_argument("artifact_dir", type=Path)
    kb.add_argument("--out", type=Path, required=True)
    kb.add_argument("--no-selection", action="store_true")
    kb.add_argument("--packed-owner")
    kb.add_argument("--packed-target")
    kq = sub.add_parser("knowledge", help="consulter un snapshot de connaissances sans EDA")
    kq.add_argument("snapshot", type=Path)
    kq.add_argument("--category", required=True, choices=("selection_composition","packed_nba"))
    kq.add_argument("--target")
    kq.add_argument("--status", choices=("candidate","refused"))
    kq.add_argument("--assignment-id", type=int)
    kq.add_argument("--outer-index", type=int)
    kq.add_argument("--limit", type=int, default=20)
    kq.add_argument("--offset", type=int, default=0)
    oq = sub.add_parser("omission-knowledge", help="consulter un catalogue d'occurrences hors capture")
    oq.add_argument("catalog", type=Path)
    oq.add_argument("--ast-path")
    oq.add_argument("--instance")
    oq.add_argument("--status", choices=("binary_local_candidate", "prior_positional_evidence"))
    oq.add_argument("--include-native", action="store_true")
    oq.add_argument("--limit", type=int, default=20)
    oq.add_argument("--offset", type=int, default=0)
    nq = sub.add_parser("non-selection-catalog", help="consulter le catalogue des contrats locaux hors sélection")
    nq.add_argument("catalog", type=Path)
    nq.add_argument("--ast-path")
    nq.add_argument("--instance")
    nq.add_argument("--status", choices=("admitted", "open"))
    nq.add_argument("--admitted-by")
    nq.add_argument("--refused-by")
    nq.add_argument("--limit", type=int, default=20)
    nq.add_argument("--offset", type=int, default=0)
    wq = sub.add_parser("writer-pair-catalog", help="consulter les preuves locales de paires d'écritures")
    wq.add_argument("catalog", type=Path)
    wq.add_argument("--target")
    wq.add_argument("--ast-path")
    wq.add_argument("--status")
    wq.add_argument("--guard-status")
    wq.add_argument("--limit", type=int, default=20)
    wq.add_argument("--offset", type=int, default=0)
    ev = sub.add_parser("evidence-catalog", help="consulter des résultats RTL sourcés")
    ev.add_argument("catalog", type=Path)
    ev.add_argument("--design")
    ev.add_argument("--kind")
    ev.add_argument("--item-id")
    ev.add_argument("--limit", type=int, default=20)
    ev.add_argument("--offset", type=int, default=0)
    ev_metric = sub.add_parser("evidence-metric", help="lire une métrique sous gardes exactes")
    ev_metric.add_argument("catalog", type=Path)
    for field in ("item-id", "metric", "kind", "revision", "scope"):
        ev_metric.add_argument("--" + field, required=True)
    verify_ev = sub.add_parser("verify-evidence", help="contrôler les références d'un catalogue hors ligne")
    verify_ev.add_argument("catalog", type=Path)
    verify_ev.add_argument("--metric-receipt", type=Path)
    verify_ev.add_argument("--archive", metavar="ARTIFACT_ID=PATH", action="append", default=[])
    kf = sub.add_parser("knowledge-frontier", help="frontières locales et pistes structurelles séparées")
    kf.add_argument("snapshot", type=Path)
    kf.add_argument("--mode", required=True, choices=("strict","exploratory"))
    kf.add_argument("--category", required=True, choices=("selection_composition","packed_nba"))
    kf.add_argument("--assignment-id", type=int)
    kf.add_argument("--target")
    kf.add_argument("--outer-index", type=int)
    kf.add_argument("--graph", type=Path)
    kf.add_argument("--limit", type=int, default=20)
    kf.add_argument("--offset", type=int, default=0)
    members = sub.add_parser("member-evidence", help="consulter les candidats membres d'un graphe existant")
    members.add_argument("graph_file", type=Path)
    members.add_argument("--category", choices=("position","local_constant","configuration_constant",
                         "logical_reference","nba_sampled","nba_constant"))
    members.add_argument("--signal", help="signal exact (source ou destination)")
    members.add_argument("--limit", type=int, default=50)
    members.add_argument("--offset", type=int, default=0)
    eq = sub.add_parser("eqy", help="comparer deux RTL approuvés avec Yosys EQY")
    eq.add_argument("manifest", help="design.json de référence (gold)")
    eq.add_argument("--gate", required=True, help="design.json du candidat (gate)")
    eq.add_argument("--out", default="reports/eqy", help="répertoire des résultats")
    eq.add_argument("--timeout", type=int, default=180, help="timeout EQY en secondes")
    mcp_cmd = sub.add_parser("mcp", help="serveur MCP local en lecture seule (stdio)")
    mcp_cmd.add_argument("--index", type=Path, default=None, help="rtl_index.json déjà calculé")
    mcp_cmd.add_argument("--graph", type=Path, default=None, help="rtl_dependencies.json déjà calculé")
    mcp_cmd.add_argument("--manifest", type=Path, default=None, help="design.json autorisant les extraits RTL")
    mcp_cmd.add_argument("--reports-dir", type=Path, default=None, help="dossier des rapports JSON existants")
    mcp_cmd.add_argument("--selection-census", type=Path, default=None, help="census V1/V2 explicitement autorisé")
    mcp_cmd.add_argument("--knowledge", type=Path, default=None, help="snapshot de connaissances explicitement autorisé")
    mcp_cmd.add_argument("--omission-knowledge", type=Path, help="catalogue hors capture explicitement autorisé")
    mcp_cmd.add_argument("--non-selection-catalog", type=Path, help="catalogue local hors sélection explicitement autorisé")
    mcp_cmd.add_argument("--writer-pair-catalog", type=Path, help="catalogue de paires explicitement autorisé")
    mcp_cmd.add_argument("--coordinate-snapshot", nargs=2, metavar=("FILE", "SHA256"),
                         help="coordonnées NBA et empreinte de confiance")
    mcp_cmd.add_argument("--native-snapshot", nargs=2, metavar=("FILE", "SHA256"),
                         help="instantané natif autonome et empreinte de confiance")
    mcp_cmd.add_argument("--rq-snapshot", nargs=2, metavar=("FILE", "SHA256"),
                         help="instantané RQ1 autonome et empreinte de confiance")
    mcp_cmd.add_argument("--process-snapshot", nargs=2, metavar=("FILE", "SHA256"),
                         help="reçus de processus et empreinte de confiance")
    mcp_cmd.add_argument("--evidence-catalog", type=Path, help="catalogue de résultats RTL explicitement autorisé")
    q = sub.add_parser("query", help="interroger un rtl_index.json déjà généré")
    q.add_argument("index_file")
    qsub = q.add_subparsers(dest="query_type", required=True)
    qsub.add_parser("modules")
    qsub.add_parser("tree")
    qm = qsub.add_parser("module")
    qm.add_argument("name")
    for view in ("instances-of", "impact"):
        inverse = qsub.add_parser(view, help="hiérarchie active par nom de module")
        inverse.add_argument("name")
        inverse.add_argument("--limit", type=int, default=50)
        inverse.add_argument("--offset", type=int, default=0)
        inverse.add_argument("--snapshot", help="SHA-256 de la première page, requis pour continuer")
        if view == "impact":
            inverse.add_argument("--depth", type=int, default=8)
    qi = qsub.add_parser("instance")
    qi.add_argument("path")
    qs = qsub.add_parser("signal")
    qs.add_argument("path")
    qs.add_argument("name")
    source = sub.add_parser("source", help="extrait de code d'un fichier du manifeste")
    source.add_argument("manifest")
    source.add_argument("filename")
    source.add_argument("--line", type=int, required=True)
    source.add_argument("--radius", type=int, default=3)
    trace = sub.add_parser("trace", help="fan-in / fan-out à partir du graphe")
    trace.add_argument("graph_file", help="rtl_dependencies.json")
    trace.add_argument("direction", choices=("fanin", "fanout"))
    trace.add_argument("node", help="signal au format chemin_instance.signal")
    trace.add_argument("--depth", type=int, default=3)
    trace.add_argument("--max-edges", type=int, default=200)
    args = p.parse_args()
    if args.cmd == "mcp":
        try:
            # Import local : les autres commandes n'exigent pas le SDK MCP.
            if args.native_snapshot:
                if any(v is not None for k, v in vars(args).items() if k not in ("cmd", "native_snapshot")):
                    raise ValueError("native snapshot requires a separate server")
                from .mcp_server import serve_native
                serve_native(*args.native_snapshot)
                return 0
            from .mcp_server import serve
            serve(index_file=args.index, graph_file=args.graph,
                  manifest_file=args.manifest, reports_dir=args.reports_dir,
                  **({"census_file":args.selection_census} if args.selection_census is not None else {}),
                  **({"knowledge_file":args.knowledge} if args.knowledge is not None else {}),
                  **({"omission_knowledge_file":args.omission_knowledge} if args.omission_knowledge is not None else {}),
                  **({"non_selection_catalog_file":args.non_selection_catalog} if args.non_selection_catalog is not None else {}),
                  **({"writer_pair_catalog_file":args.writer_pair_catalog} if args.writer_pair_catalog is not None else {}),
                  **({"coordinate_snapshot": args.coordinate_snapshot} if args.coordinate_snapshot else {}),
                  **({"rq_snapshot": args.rq_snapshot} if args.rq_snapshot else {}),
                  **({"process_snapshot": args.process_snapshot} if args.process_snapshot else {}),
                  **({"evidence_catalog_file":args.evidence_catalog} if args.evidence_catalog is not None else {}))
            return 0
        except (OSError, ValueError, RuntimeError) as exc:
            p.exit(2, f"Erreur MCP : {exc}\\n")
    if args.cmd == "import-filelist":
        try:
            from .filelist import path_variable_bindings, write_manifest
            result = write_manifest(
                args.filelist, root=args.root, top=args.top,
                output=args.out, overwrite=args.force, path_vars=path_variable_bindings(args.path_var),
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        except (OSError, ValueError, TypeError) as exc:
            p.exit(2, f"Import filelist impossible : {exc}\n")
    if args.cmd == "doctor":
        print(json.dumps(doctor(), ensure_ascii=False, indent=2))
        return 0
    try:
        if args.cmd == "selection-census-build":
            from .census_query import export_report
            print(json.dumps(export_report(args.artifact_dir,args.out),ensure_ascii=False,indent=2))
            return 0
        if args.cmd == "selection-census":
            from .census_query import load_report, query_census
            result=query_census(load_report(args.report),version=args.version,classification=args.classification,
                                instance=args.instance,limit=args.limit,offset=args.offset)
            print(json.dumps(result,ensure_ascii=False,indent=2))
            return 0
        if args.cmd == "knowledge-build":
            from .knowledge_query import export_snapshot
            result=export_snapshot(args.artifact_dir,args.out,selection=not args.no_selection,
                                   packed_owner=args.packed_owner,packed_target=args.packed_target)
            print(json.dumps(result,ensure_ascii=False,indent=2))
            return 0
        if args.cmd == "knowledge":
            from .knowledge_query import load_snapshot, query_knowledge
            result=query_knowledge(load_snapshot(args.snapshot),category=args.category,target=args.target,
                                   status=args.status,assignment_id=args.assignment_id,outer_index=args.outer_index,
                                   limit=args.limit,offset=args.offset)
            print(json.dumps(result,ensure_ascii=False,indent=2))
            return 0
        if args.cmd == "knowledge-frontier":
            from .knowledge_query import load_snapshot
            from .knowledge_frontier import load_bound_graph, query_frontier
            snapshot=load_snapshot(args.snapshot)
            graph,sha=load_bound_graph(args.graph,snapshot) if args.graph is not None else (None,None)
            result=query_frontier(snapshot,mode=args.mode,category=args.category,
                                  assignment_id=args.assignment_id,target=args.target,outer_index=args.outer_index,
                                  graph=graph,graph_sha256=sha,limit=args.limit,offset=args.offset)
            print(json.dumps(result,ensure_ascii=False,indent=2))
            return 0
        if args.cmd == "omission-knowledge":
            from .omission_knowledge import load_catalog, query_catalog
            result = query_catalog(load_catalog(args.catalog), ast_path=args.ast_path,
                                   instance=args.instance, status=args.status, include_native=args.include_native,
                                   limit=args.limit, offset=args.offset)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "non-selection-catalog":
            from .non_selection_query import load_catalog, query_catalog
            result = query_catalog(load_catalog(args.catalog), ast_path=args.ast_path,
                                   instance=args.instance, status=args.status, admitted_by=args.admitted_by,
                                   refused_by=args.refused_by, limit=args.limit, offset=args.offset)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "evidence-catalog":
            from .evidence_catalog import load_catalog, query_catalog
            result = query_catalog(load_catalog(args.catalog), design=args.design, kind=args.kind,
                                   item_id=args.item_id, limit=args.limit, offset=args.offset)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "evidence-metric":
            from .evidence_catalog import load_catalog, read_metric
            result = read_metric(load_catalog(args.catalog), item_id=args.item_id, metric=args.metric,
                                 kind=args.kind, revision=args.revision, scope=args.scope)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "verify-evidence":
            from zipfile import BadZipFile
            from .evidence_verify import archive_args, verify_catalog, verify_metric_receipt
            try:
                archives = archive_args(args.archive)
                result = (verify_metric_receipt(args.catalog, args.metric_receipt, archives)
                          if args.metric_receipt else verify_catalog(args.catalog, archives))
            except BadZipFile as exc:
                raise ValueError("Archive ZIP invalide") from exc
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "writer-pair-catalog":
            from .writer_pair_query import load_pair_catalog, query_pair_catalog
            result = query_pair_catalog(load_pair_catalog(args.catalog), target=args.target, ast_path=args.ast_path,
                                        status=args.status, limit=args.limit, offset=args.offset, guard_status=args.guard_status)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "member-evidence":
            from .member_query import load_member_graph, query_members
            graph = load_member_graph(args.graph_file)
            result = query_members(graph, category=args.category, signal=args.signal,
                                   limit=args.limit, offset=args.offset)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "trace":
            graph = json.loads(Path(args.graph_file).read_text(encoding="utf-8"))
            result = trace_dependencies(graph, args.node, args.direction,
                                        max_depth=args.depth, max_edges=args.max_edges)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "query":
            data = json.loads(Path(args.index_file).read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data.get("schema_version") != 1:
                raise ValueError("Version d'index non prise en charge (attendue : 1)")
            from .inverse_hierarchy import inverse_query

            def inverse():
                view = "instances" if args.query_type == "instances-of" else "impact"
                return inverse_query(data, args.name, view, depth=getattr(args, "depth", None),
                                     limit=args.limit, offset=args.offset, snapshot=args.snapshot)

            operations = {
                "instances-of": inverse,
                "impact": inverse,
                "modules": lambda: list_modules(data),
                "tree": lambda: get_instance_tree(data),
                "module": lambda: get_module_summary(data, args.name),
                "instance": lambda: get_instance(data, args.path),
                "signal": lambda: get_signal_info(data, args.path, args.name),
            }
            print(json.dumps(operations[args.query_type](), ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "source":
            design = load_design(args.manifest)
            info = get_source_context(design.sources, args.filename, args.line, args.radius)
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 0
        if args.cmd == "eqy":
            gold = load_design(args.manifest)
            gate = load_design(args.gate)
            out = Path(args.out).resolve()
            result = equivalence_check(gold, gate, out, args.timeout)
            print(f"[eqy] {result['status']}")
            print(f"  équivalent : {result['equivalent']}")
            print(f"  partitions : {result['partition_count']}")
            print(f"  rapport : {out / 'equivalence.result.json'}")
            if result.get("error"):
                print(f"  {result['error']}")
            for trace in result.get("trace_files", []):
                print(f"  contre-exemple : {trace}")
            return 0 if result["status"] == "passed" else 2
        if args.cmd == "hierarchy":
            from .native_hierarchy import ARTIFACT
            if args.timeout < 1:
                raise ValueError("Le timeout doit être positif")
            out = Path(args.out).resolve()
            target = out / ARTIFACT
            if target.exists():
                raise ValueError("Utiliser un dossier sans projection hiérarchique existante")
            if importlib.util.find_spec("pyslang") is None:
                out.mkdir(parents=True, exist_ok=True)
                error = "Installer l'extra Python hierarchy (pyslang requis)"
                result = {"task": "hierarchy", "status": "missing_tool", "returncode": None, "error": error}
                (out / "hierarchy.result.json").write_text(json.dumps(result, indent=2) + "\n")
                print(error, file=sys.stderr)
                return 2
            manifest = Path(args.manifest).resolve()
            result = run_command(
                [sys.executable, "-m", "rtlprep.native_hierarchy", str(manifest), str(target)],
                "hierarchy", out, args.timeout,
            )
            print(f"[hierarchy] {result['status']}")
            print(f"Rapports : {out}")
            return 0 if result["status"] == "passed" else 2
        if args.cmd == "completeness-matrix":
            from .family_matrix import matrix
            from .completeness import write_json
            if args.out.exists():
                raise ValueError("matrix output must be new")
            write_json(args.out, matrix(args.reports))
            return 0
        if args.cmd == "completeness-diff":
            from .completeness_delta import compare_files
            result = compare_files(args.before, args.after)
            with args.out.open("x", encoding="utf-8") as stream:
                json.dump(result, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
            return 0
        if args.cmd == "completeness":
            from .completeness import run
            status, totals = run(load_design(args.manifest), args.root, args.out, args.timeout,
                                 structural_details=args.structural_details)
            print(json.dumps({"status": status, "families": totals}, ensure_ascii=False))
            return 0 if status == "passed" else 2
        d = load_design(args.manifest)
        out = Path(args.out).resolve()
        out.mkdir(parents=True, exist_ok=True)
        (out / "manifest_snapshot.json").write_text(json.dumps({
            "top": d.top, "sources": [str(x) for x in d.sources],
            "include_dirs": [str(x) for x in d.includes],
            "defines": d.defines, "fingerprint": fingerprint(d),
        }, indent=2), encoding="utf-8")
        tasks = {"analyze": analyze, "lint": lint, "synth": synth, "index": index_design, "deps": dependency_design, "simulate": simulate, "formal": formal_verify}
        keys = ["analyze", "lint", "synth"] if args.cmd == "all" else [args.cmd]
        statuses = []
        for key in keys:
            if key == "deps":
                result = tasks[key](d, out, args.timeout,
                    enable_member_positions=args.member_all or args.member_positions,
                    enable_member_combinational=args.member_all or args.member_combinational,
                    enable_member_sequential=args.member_all or args.member_sequential)
            else:
                result = tasks[key](d, out, args.timeout)
            statuses.append(result["status"])
            print(f"[{key}] {result['status']}")
            if result.get("error"):
                print(f"  {result['error']}")
            if key == "formal":
                proof = result.get("proof") or {}
                cover = result.get("cover") or {}
                print(f"  preuve : {proof.get('status', 'non exécutée')}")
                print(f"  témoin : {cover.get('status', 'non exécuté')}")
                for filename in proof.get("trace_files", []):
                    print(f"  contre-exemple : {filename}")
            if key == "simulate":
                print(f"  tests : {result.get('tests', 0)} ; réussis : {result.get('passed', 0)} ; échecs : {result.get('failed', 0)}")
                print(f"  xUnit : {result.get('results_xml')}")
            if result.get("dependencies"):
                print(f"  graphe : {result['dependencies']}")
                print(f"  arêtes : {result['edges']} ; avertissements : {result['graph_warnings']}")
            if result.get("index"):
                print(f"  index : {result['index']}")
            if result.get("summary"):
                print(f"  resume : {result['summary']}")
            if result.get("cell_count") is not None:
                print(f"  cellules : {result['cell_count']}")
        print(f"Rapports : {out}")
        return 0 if all(x == "passed" for x in statuses) else 2
    except (OSError, ValueError, KeyError, TypeError) as exc:
        p.exit(2, f"Erreur : {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
