"""One 7J public block. Never resend a previously reserved generation."""
import argparse
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from rtlprep.census_query import file_sha
from rtlprep.native_ledger import require
from rtlprep.operator_lookup import encode
from scripts.audit_rq3_local import check_record, collect, read
from scripts.rq3_compact import build, compact
from scripts.run_rq3_dry import digest
from scripts.run_rq3_local import ARCHIVE, CAP, WEIGHTS, metadata, pilot_body, receipt, submit

PACKETS = "40ed4e7e0e64370dcd9173d59f2e279b5e87e624c4164ecf7f28df48367248a0"
CONTROL = "ce4c54a0597bf05c4c18ae268c1a64c13d4f1244f3019090f9f7e365a04fd514"


def order() -> list[str]:
    return [f"{v}-{q}-{arm}" for i, v in enumerate(("w4-0", "w4-1", "w8-0", "w8-1"))
            for j, q in enumerate("ABCD") for arm in ("PN" if (i+j) % 2 else "NP")]


def prepare(previous: Path, conditions: Path) -> tuple[dict, dict]:
    projection = build(conditions)
    require(digest(compact(projection) + b"\n") == PACKETS, "7I packet drift")
    records = collect(previous, conditions)
    controls = {r["key"]: r["measurement"] for r in records["pilot"] if r["key"].endswith("-A")}
    require(len(controls) == 16 and digest(b"".join(
        (previous/"pilot"/key/"response.json").read_bytes() for key in sorted(controls)
    )) == CONTROL, "7G control drift")
    bodies = {}
    for key in order():
        pair, arm = key.rsplit("-", 1)
        bodies[key] = pilot_body(compact(projection["packets"][pair]["arms"][arm]))
    return controls, bodies


def profile(bodies: dict) -> dict:
    runtime = metadata()
    del runtime["block"]
    return dict(schema="rq3_numbered_v1", runtime=runtime, packets=PACKETS, control=CONTROL,
                plan=digest(encode(list(bodies.items()))), script=file_sha(Path(__file__)))


def completed(folder: Path, bodies: dict) -> dict:
    require((folder/"profile.json").read_bytes() == encode(profile(bodies)), "profile drift")
    names = {p.name for p in folder.iterdir()} - {"profile.json"}
    require(names == set(list(bodies)[:len(names)]), "non-prefix run")
    records = {}
    for key in list(bodies)[:len(names)]:
        path = folder/key
        require((path/"request.json").read_bytes() == encode(bodies[key]), "request drift")
        require((path/"response.json").is_file(), "uncertain generation, do not retry")
        record = read(path/"response.json")
        check_record(record, bodies[key], CAP)
        records[key] = record
    return records


def run(weights: Path, archive: Path, previous: Path, conditions: Path, output: Path) -> None:
    require(__debug__ and sys.platform == "linux", "checked Linux execution required")
    _, bodies = prepare(previous, conditions)
    require(file_sha(weights) == WEIGHTS, "weight digest")
    with TemporaryDirectory() as tmp, archive.open("rb") as stream:
        require(digest(stream.read()) == ARCHIVE.digest, "runtime archive")
        stream.seek(0)
        with tarfile.open(fileobj=stream) as tar:
            tar.extractall(tmp, filter="data")
        if not output.exists():
            output.mkdir(mode=0o700)
            receipt(output/"profile.json", profile(bodies))
        done = completed(output, bodies)
        server = Path(tmp)/"llama-b13072/llama-server"
        for key, body in bodies.items():
            if key not in done:
                record = submit(server, weights.resolve(), output, key, body, CAP)
                choice = check_record(record, body, CAP)
                print(key, choice["finish_reason"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("weights", "archive", "previous", "conditions", "output"):
        parser.add_argument(name, type=Path)
    run(**vars(parser.parse_args()))
