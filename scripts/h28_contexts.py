"""Authenticated local messages and matched cross-module contexts for the public pilot."""
from hashlib import sha256
import json

from rtlprep.control_sharing import open_process
from rtlprep.lexical_context import compact
from rtlprep.native_ledger import require
from scripts.h27_contexts import PINS as CATALOGUES
from scripts.h27_lexemes import PINS as SHARED
from scripts.h27_lexical_reader import recover
from scripts.h27_reader import restore
from scripts.h28_chains import CUTS, FILES, LSU, SRAM, TAGS


PAIRS = "25e3d92e28789c99d07baa562e4908c00c9e58de1f10ce854641c2533873be30"
LEXICAL = {"cv32e40p": "bc89857f57cf30e284e2e477df2a935f1d4a93320fc6da45e3e684bbba0fe6b3",
           "cva6-rv64": "ff783089d462ea2001047ad6b33088b2ea7d991e1ec8e92a9bd46d7750f4ad44"}
# Physical source lines, inclusive. Same selection before any of the three variants.
RANGES = {"L": [(26, 113), (119, 180), (318, 318), (346, 346), (361, 380),
                (415, 415), (455, 483)],
          "O": [(38, 110)], "S": [(21, 117)], "T": [(10, 60)], "M": [(56, 161)]}
REPLACE = {"L": [(119, 166, LSU, 96), (172, 180, LSU, 166)],
           "S": [(53, 63, SRAM, 53)],
           "M": [(115, 123, cut+".i_tc_sram", 85) for cut in CUTS]}
LEGEND = ("Blocs always_comb en JSON par instance. Coordonnées [fichier,ligne,colonne]. "
          "Gardes et labelN indexés à partir de zéro, path de l’extérieur vers l’intérieur. "
          "Les jetons entre espaces ou en tableau forment une expression SystemVerilog. "
          "Le statut du compilateur local ne décide pas de l’exécution.\n")


def digest(data):
    return sha256(data).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    require(digest(raw) == pin, "unverified input")
    return raw


def local(directory):
    data = json.loads(read(directory/"pairs.json", PAIRS))
    for panel in ("pilot", "cpu"):
        for name, row in data[panel]["cases"].items():
            contexts, common = {}, None
            for arm, seal in row["arms"].items():
                base = directory/"paired" if arm == "F" else directory/panel/"messages"
                message = read(base/(seal["sha256"]+".txt"), seal["sha256"])
                question, contexts[arm] = message.decode().split("\n\n", 1)
                require(len(message) == seal["size"] and (common is None or question == common),
                        "local question drift")
                common = question
            require((contexts["R"] == contexts["F"]) == row["fallback"], "local fallback")
            yield name, panel, common, contexts, row["fallback"]


def replacements(stem, cfg, shared, lexical):
    code = "C" if stem == "cv32e40p" else "R"
    catalogue = read(shared/(code+".catalogue"), CATALOGUES[stem])
    panel = json.loads(read(shared/(code+".json"), SHARED[stem]))["panel"]
    later = json.loads(read(lexical/(code+".json"), LEXICAL[stem]))["panel"]
    keys = [(r["meta"]["instance"], r["meta"]["process"]) for r in panel]
    require(keys == [tuple(r["key"]) for r in later] and len(keys) == len(set(keys)), "crossed blocks")
    result = []
    for tag in TAGS[stem]:
        for first, last, owner, slot in REPLACE.get(tag, ()):
            idx = keys.index((owner, slot))
            meta, full = panel[idx]["meta"], panel[idx]["full"]
            require(meta["configuration"] == cfg and meta["file"] == FILES[tag]
                    and meta["scope"] == "syntax_only_not_execution"
                    and [a[1] for a in meta["span"]] == [first, last], "wrong source for process")
            p = open_process(catalogue, CATALOGUES[stem], owner, slot).read()
            q = compact(p)
            require(digest(q) == later[idx]["full"]["sha256"]
                    and recover(q, full["shared_sha256"]) == p, "H27 view drift")
            restore(p, full["direct_sha256"])
            result.append(dict(tag=tag, first=first, last=last, owner=owner, slot=slot,
                               status=meta["H26"], P=p, Q=q))
    return result


def render(stem, sources, blocks, arm):
    """Emit the same wiring around each block. One physical block may have several instances."""
    require(arm in ("A", "B", "P", "Q"), "unknown arm")
    structured = arm in ("P", "Q")
    output = [LEGEND] if structured else []
    inserted = []
    for tag in TAGS[stem]:
        lines = sources[tag].decode().splitlines()
        output.append(f"\n{tag} {FILES[tag]}\n")
        spans = [(1, len(lines))] if arm == "A" else RANGES[tag]
        for lo, hi in spans:
            require(1 <= lo <= hi <= len(lines), "invalid excerpt")
            i = lo
            while i <= hi:
                matches = [b for b in blocks if b["tag"] == tag and b["first"] == i] if structured else []
                if not matches:
                    output.append(f"{tag}:{i} {lines[i-1]}\n")
                    i += 1
                    continue
                last = matches[0]["last"]
                require(i <= last <= hi and all(b["last"] == last for b in matches)
                        and "always_comb" in lines[i-1], "unaligned replacement")
                for b in matches:
                    output.append(f"{tag}:{i}-{last} always_comb\n"+b[arm].decode()+"\n")
                    inserted.append((b["owner"], b["slot"]))
                i = last+1
    if structured:
        require(inserted == [(o, p) for t in TAGS[stem] for _, _, o, p in REPLACE.get(t, ())],
                "missing or reordered substitution")
    return "".join(output)


def metadata(blocks):
    return [dict({k: v for k, v in b.items() if k not in ("P", "Q")},
                 P=digest(b["P"]), Q=digest(b["Q"])) for b in blocks]
