"""Read-only, paired controls for single-port navigation. No scoring data."""
from hashlib import sha256
from pathlib import Path

from .hierarchy_search import MODES
from .native_ledger import require
from .operator_lookup import encode
from .port_reader import parse, unpack
from .representation import render

FORMATS = {"links": "R2", "columns": "R3", "table": "R4"}
GUIDES = {
    "R2": "JSON, un objet par relation.",
    "R3": "JSON [schéma,portée,colonnes]. Chaque colonne donne [valeurs,indices depuis 0].",
    "R4": "En-tête JSON, noms des colonnes puis cellules JSON séparées par tabulation.",
}
BOUNDARY = "Structure locale, champs et indices agrégés. Aucun effet fonctionnel ou temporel déduit."
LIMITS = dict(source_lines=64, reply_bytes=16384, visits=10000, depth=1,
              tool_calls=2, tool_seconds=10, output_tokens=2048, attempts=1, truncate=False)


def sha(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def numbered(sources: dict[str, str]) -> str:
    chunks = []
    for path, text in sorted(sources.items()):
        chunks.append(f"\nFICHIER {path}\n")
        chunks.extend(f"{i} {line}" for i, line in enumerate(text.splitlines(True), 1))
    return "".join(chunks)


def bodies(snapshot: dict, claim: dict, proof: dict) -> dict[str, str]:
    """Build every static context before accepting a question."""
    scope = snapshot["scope"]
    require(proof["claim_sha256"] == sha(encode(claim)) and proof["verdict"] == "proved locally"
            and proof["source_sha256"] == scope["files"][claim["file"]]
            and proof["negative_control"] == "refuted", "unqualified certificate")
    raw = encode(scope).decode() + numbered(snapshot["sources"])
    index = raw + "\nINDEX\n" + encode(snapshot["index"]).decode()
    variants = {"raw": raw, "index": index}
    facts = snapshot["relations"]
    for arm, codec in FORMATS.items():
        bundle = render(facts, codec)
        require(encode(unpack(codec, bundle)) == encode(facts), "lossy encoding")
        variants[arm] = index + "\n" + GUIDES[codec] + "\n" + bundle.decode()
    variants["claim"] = variants["links"] + "\nPROPOSITION À ÉVALUER\n" + encode(claim).decode()
    variants["proof"] = variants["claim"] + "\nCERTIFICAT LOCAL\n" + encode(proof).decode()
    return variants


class Navigation:
    """One bounded lookup followed by an optional, snapshot-bound RTL read."""

    def __init__(self, snapshot: dict, identity: str):
        require(sha(encode(snapshot)) == identity, "snapshot drift")
        self.identity = identity
        self.index = snapshot["index"]["instances"]
        self.lines, self.syntax = {}, snapshot["syntax"]
        files = snapshot["scope"]["files"]
        require(files.keys() == snapshot["sources"].keys(), "source population")
        for path, value in snapshot["sources"].items():
            require(sha(value.encode()) == files[path], "source drift")
            self.lines[path] = value.splitlines()
        require(self.syntax.keys() == {b["file"] for b in self.index.values()}, "syntax scope")
        self.writes = {owner: {} for owner in self.index}
        for row in snapshot["relations"]["records"]:
            if row["kind"] in ("blocking", "nba"):
                key = str(row["slot"])
                group = self.writes[row["instance"]]
                require(key not in group, "duplicate assignment")
                group[key] = row
        for owner, block in self.index.items():
            require(self.writes[owner].keys() == block["sites"].keys(), "missing assignment")

    @classmethod
    def load(cls, path: Path, identity: str):
        require(path.stat().st_size <= 16*1024*1024, "snapshot budget")
        return cls(parse(path.read_bytes()), identity)

    def candidates(self, owner: str, port: str, mode: str) -> list[int]:
        require(mode in MODES and owner in self.index, "unknown method or instance")
        block = self.index[owner]
        require(port in block["ports"], "unknown port")
        source = self.syntax[block["file"]]
        pin = block["ports"][port]
        forward = pin["direction"] == "In"
        sites = block["sites"]
        require(max(len(source["statements"]), len(sites)) <= LIMITS["visits"], "visit budget")
        if mode == "lexical":
            return sorted(source["words"].get(port, ()))
        if mode == "relations":
            return sorted({sites[s]["at"][0] for s, e in self.writes[owner].items()
                           if (pin["symbol"] in e["reads"] if forward else pin["symbol"] == e["target"])})
        active = {tuple(s["at"]) for s in sites.values()} if mode == "active_syntax" else None
        return sorted({line for line, col, target, reads in source["statements"]
                       if (active is None or (line, col) in active)
                       and (port in reads if forward else port == target)})

    def read(self, owner: str, port: str, mode: str, ref: str | None = None) -> dict:
        hits = self.candidates(owner, port, mode)
        file = self.index[owner]["file"]
        require(all(0 < i <= len(self.lines[file]) for i in hits), "foreign line")
        token = sha(encode([self.identity, owner, port, mode, hits]))
        if ref is not None:
            require(ref == token and hits, "foreign reference")
        header = dict(file=file, known=len(hits), scope=BOUNDARY)
        if ref is None:
            result = dict(header, status="candidates" if hits else "no_direct_hit",
                          lines=hits, ref=token if hits else None)
        else:
            result = dict(header, status="source", rtl=[[i, self.lines[file][i-1]] for i in hits])
        if len(hits) > LIMITS["source_lines"] or len(encode(result)) > LIMITS["reply_bytes"]:
            return dict(header, status="budget")
        return result
