# PR128 — Bounded scalar control composition (P0)

## Reproducible baseline

Main 53ae0a65bab820a33d2a168a3664c9240056327d, PR127 merged, post-merge CI 46288020555 completed success, all 50 jobs checked on exact SHA, closure comment 7260059280. Post-merge artifact 15320687454 downloaded and inspected: PR95 residual IDs intersected with non-partial reports PR96–101 and PR111–125 gives 87/98 ALU and 340/384 core. Actual assignments recovered by PR102 JSON pointers into PR80 reference ASTs. This is an ID union, not a consolidated inter-version semantic audit.

Remaining ALU IDs: 25,28,29,30,32,33,66,75,76,77,401.
Remaining core IDs: 3,8,16,32,33,34,35,36,103,104,105,184,313,318,319,320,321,347,350,351,352,354,355,388,397,398,399,723,804,843,846,860,862,866,869,887,902,903,913,914,1041,1042,1043,1159.

## Families and oracle

- Core IDs32–36: CSR hpm_events[11:15]. Direct COREV_CLUSTER and !APU, typed signed32 parameters in exact instance inventory. APU forwarded to a direct parent localparam of form (FPU==1)?1:0. Config proof must corroborate declarations, references, literal initializers, tags, exact owner, names and lexical forwarding. No tag-only folding.
- Core ID846: fregs_we, condition (FPU==1)&(ZFINX==0), runtime branch read-once OR of ANDs, two fixed bit selectors.
- Core ID320: trigger_match_o = tmatch_control_exec_q & (pc_id_i[31:0] == tmatch_value_q[31:0]); 65 distinct input coordinates.
- Core ID887: csr_apu_stall = csr_access & ((apu_en_ex_o & (apu_lat_ex_o[1]==1'b1)) | apu_busy_i); 4 distinct input coordinates.

Six zeros local to the selected statements in the official configuration, 11 inactive alternative coordinates, 69 active candidate pairs for the two comparison compositions. No permanent constant, global influence, reachability, priority, timing, X/Z or RTL equivalence claim. Read-once scalar AND/OR/NOT and bounded unsigned logic equality (1–32 bits); runtime direct or literal fixed selects, no packed outer coordinates, unsupported conversions, alias coordinates, dynamic indexing or unproved declarations. Context plain blocking continuous/AlwaysComb, exact capture and historical target selection, no historical edges/constants admitted in supported rows. Shape-matched missing captures and unsupported cases retain explicit refusal; budget/truncation or replay mismatch must not silently become a supported row. Separate report, no promotion into historical graph. Expected increment +8 core (348/384) and +0 ALU only after validation.

## Shared preparation and independent validation

New private short-lived preparation for the PR123, PR125 and PR128 reports; no persistent cache or serialized identity, exact same input objects during a single call. Old independent PR123/125 entry paths kept. PR102 independently reconciles replay and flat graph; an extra replay retains the exact captured nodes. Combined call shares those two replays, residual set, resolver/layouts, instance parameters and historical-edge inventory. Three standalone calls expected to build bit access six times; combined call twice. Runner checks counts with instrumentation and complete dictionary equality across all three reports on fixture, ALU and core. Paired single observations of elapsed time are recorded, no general CPU/memory gain claimed. Inputs SHA256 checked unchanged.

Fixture two parameter configurations, 14 expected semantic rows (12 mux and 2 comparisons). Independent exact target/source coordinate sets, forbidden pairs by exact set equality, tree and selection model checks. 64 scalar inputs x four word patterns x equality plus 32 single-bit mismatches = 8448 RTL vectors and 50688 output checks, not exhaustive 64-bit word inputs. Z3 local models: 113 expected queries (25 UNSAT, 88 SAT), including inactive-zero and active local sensitivity, comparison composition, equivalence to alternative local formulas, and SAT negative mutants with witnesses. These are binary model proofs, not proof of RTL; real fixture simulations and independently specified extraction oracles complement them. 37 targeted pytest cases / 2590 full local tests expected, all pending. Existing 50 CI jobs and prior checks retained, new steps in member-writes-pr80 and sby-formal. No tests claimed executed at preparation.

Remaining: dynamic select+AND (ALU76/core398), enum bit select (ALU75/core397/318), packed word (ALU77/core399), remaining conditionals/concats and logical trees, exact audit across all historical versions, four-state semantics, selected target and noncaptured occurrence extensions, multi-config real CPU, exposure via CLI/MCP. PR111-LOGICAL-COMPOSE-01, PR115-CONVERSION-GENERAL-01, PR126-AUDIT-SHARE-01 and PR123-PERF-OBS-01 stay open for their remaining scopes. All older roadmaps and debts retained.
