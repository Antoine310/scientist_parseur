"""Build G from pinned reports and RTL. No question, rubric or answer input."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from rtlprep.hybrid_source import render_patch, supplement
from rtlprep.native_ledger import keyed, require
from rtlprep.operator_lookup import encode
from rtlprep.raw_anchors import source_bytes
from scripts.h14_unfiltered import KEY, SCOPE, project
from scripts.h15_compare import GUIDE
from scripts.h15_tables import render
from scripts.lot1_overlap import read_pinned
from scripts.lot2_trace import PINS

CV32 = {
    "native-census": "e170de16b19964b03516c9d76411b55d2c681a1440c60b8f846fb1f287e1de24",
    "native-delivery": "8a328d1b87ae28d7ffa45d5002b7a50fbb3176b97b82a1fc41b23cc86d4ccc3d",
    "nba-decisions": "cbd82a8fb1547132930002209a2b7cf8fb4094a85552a1d86bde3de97bc54fb6",
    "native-adapters": "f973833581cea3ee6f37b566e36e48a8124165fe102e2342da6591c7caa6dab9",
    "native-written": "f85d56f7fc2e8847e415dfd87799ddce577310eff89afdc09cb50d36a57a2113",
}
WHOLE = "Coordonnées [fichier,ligne,colonne]. META.files associe les numéros aux chemins."


def inputs(reports: Path, stem: str) -> dict:
    pins = {"cva6-rv64": PINS, "cv32e40p": CV32}[stem]
    data = {}
    for kind in CV32:
        path = reports / ("rq-" + kind) / (stem + ".json")
        if kind == "native-census":
            # The absolute checkout path is not a portable identifier.
            doc = json.loads(path.read_bytes())
            del doc["source_fingerprint"]
            require(sha256(encode(doc)).hexdigest() == pins[kind], "census drift")
            data[kind] = doc
        else:
            data[kind] = read_pinned(path, pins[kind])
    c = data["native-census"]
    require(all(v[k] == c[k] for k in ("configuration_id", "population_sha256")
                for v in data.values()), "foreign population")
    for kind in ("native-delivery", "nba-decisions"):
        require(data[kind]["files"] == c["files"] and data[kind]["checksums"] == c["configuration"]["files"],
                "foreign sources")
    return data


def build(reports: Path, root: Path, stem: str) -> str:
    data = inputs(reports, stem)
    census, context = data["native-census"], data["nba-decisions"]
    if stem == "cva6-rv64":
        intro, owners, doc = KEY, set(SCOPE), project(context)
    else:
        intro, owners = WHOLE, set(census["instances"])
        doc = {k: context[k] for k in ("configuration_id", "schema", "items", "facts", "decisions")}
        doc["files"] = {str(i): f for i, f in enumerate(context["files"])}
    require(doc["facts"].keys() == owners, "owner scope")
    sites = {(o, s) for o in owners for s, site in enumerate(census["instances"][o]["sites"])
             if site[0] == "assignment"}
    native = keyed(r for r in data["native-delivery"]["items"]
                   if r["instance"] in owners and r["family"] == "assignment")
    require(native.keys() == sites, "incomplete delivery")
    sources = {}
    for i in map(int, doc["files"]):
        name = census["files"][i]
        sources[i] = source_bytes(root, name, context["checksums"][name]).decode().splitlines()
    patch = supplement(doc, data["native-delivery"], data["native-adapters"], data["native-written"], sources)
    return "\n".join((intro, GUIDE, render(doc), render_patch(patch)))


if __name__ == "__main__":
    reports, root, stem, output = sys.argv[1:]
    text = build(Path(reports), Path(root), stem)
    with Path(output).open("xb") as target:
        target.write(text.encode())
