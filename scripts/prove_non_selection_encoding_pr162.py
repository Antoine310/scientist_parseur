"""Check the real enum encoding fixture through Yosys SAT with a mutant."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from rtlprep.census_query import file_sha
from scripts.rtl_fixtures import load_lock
from scripts.run_non_selection_encoding_pr162 import FIXTURE, ROOT, TOP


def execute(out, *, fixture=FIXTURE, top=TOP):
    out = out.resolve()
    if "official_sources" in out.parts or any(
        out.is_relative_to((ROOT / entry["destination"]).resolve()) for entry in load_lock()
    ):
        raise ValueError("output cannot be inside official RTL")
    out.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="run-", dir=out))
    summary = {"status": "failed", "scope": "binary_combinational_fixture",
               "rtl_sha256": file_sha(fixture), "model": top + "_proof"}
    try:
        yosys = shutil.which("yosys")
        if yosys is None:
            summary["status"] = "missing_tool"
            raise FileNotFoundError("yosys")
        model = summary["model"]
        source = fixture.relative_to(ROOT).as_posix()
        command = f"read_slang --top {model} {source}; prep -top {model} -flatten; "
        command += "sat -verify -prove good 1 -show select_i; sat -falsify -prove mutant 1 -show select_i"
        completed = subprocess.run([yosys, "-Q", "-T", "-m", "slang", "-p", command], cwd=ROOT,
                                   capture_output=True, text=True, timeout=120, check=False)
        log = run / "yosys.log"
        log.write_text(completed.stdout + completed.stderr, encoding="utf-8")
        summary["log_sha256"] = file_sha(log)
        completed.check_returncode()
        assert re.findall(r"SAT proof finished - ([^\n]+)", completed.stdout) == [
            "no model found: SUCCESS!", "model found: FAIL!"]
        witness = re.search(r"(?m)^\s*\\select_i\s+1\s+1\s+1\s*$", completed.stdout)
        assert witness is not None
        summary.update(status="passed", good="unsat", mutant="sat", select_i=1)
    except subprocess.TimeoutExpired:
        summary["status"] = "timeout"
        raise
    finally:
        (run / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(top, "formal", summary["status"], run)
    return run


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    execute(parser.parse_args().out)
