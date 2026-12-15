"""Offline RQ3 preflight. Never start a server or infer model availability."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import stat


@dataclass(frozen=True)
class Artifact:
    revision: str
    size: int
    digest: str


RUNTIME = Artifact("llama.cpp-b13072-linux-x64", 23831320,
                   "0480ff05e12f124999d0a00b2786026910b559f30973178c88272030afac5d38")
MODELS = {
    "Qwen2.5-Coder-0.5B-Instruct-Q4_K_M": Artifact(
        "ebb2015119c907b064c512bf053e945850b5875f", 491400064,
        "1d9614638d18024d0fbb36575a15f1302a3adf044df10345688ec4f6e1c4ff32"),
    "Qwen2.5-Coder-3B-Instruct-Q4_K_M": Artifact(
        "f74adce6aa16316c625447af059dbebe4983757c", 2104932800,
        "724fb256bec1ff062b2f65e4569e871ad2e95ab2a3989723d1769c54294730b7"),
}


def inspect(path: Path | None, expected: Artifact) -> dict:
    result = dict(revision=expected.revision, expected_sha256=expected.digest,
                  expected_bytes=expected.size)
    if path is None:
        return dict(result, status="not_supplied")
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            return dict(result, status="not_regular")
        if info.st_size != expected.size:
            return dict(result, status="size_mismatch", observed_bytes=info.st_size)
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except FileNotFoundError:
        return dict(result, status="missing")
    except OSError:
        return dict(result, status="read_error")
    actual = digest.hexdigest()
    return dict(result, observed_sha256=actual,
                status="verified" if actual == expected.digest else "digest_mismatch")


def inventory(runtime: Path | None, weights: dict[str, Path | None]) -> dict:
    if weights.keys() - MODELS.keys():
        raise ValueError("unregistered model")
    engine = inspect(runtime, RUNTIME)
    models = {}
    for name, spec in MODELS.items():
        check = inspect(weights.get(name), spec)
        models[name] = dict(weights=check, inference="not_run", eligibility="not_assessed",
                            artifacts_verified=engine["status"] == check["status"] == "verified")
    return dict(schema="rq3_local_artifacts_v1", runtime=engine, models=models)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, help="Pinned llama.cpp tar.gz")
    for model in MODELS:
        parser.add_argument("--" + model, dest=model, type=Path)
    args = vars(parser.parse_args())
    runtime = args.pop("runtime")
    print(json.dumps(inventory(runtime, args), sort_keys=True, indent=2))
