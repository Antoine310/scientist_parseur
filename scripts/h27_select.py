"""Read one known process or one selected write from a pinned, offline H27 catalogue."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from rtlprep.control_sharing import open_process
from rtlprep.lexical_context import compact, pages
from rtlprep.native_ledger import require
from rtlprep.offline_tokens import tokenizer
from rtlprep.operator_lookup import encode
from scripts.h27_contexts import PINS
from scripts.h27_lexical_reader import assemble, recover


def select(catalogue, stem, owner, process, slot, count, limit):
    ctx = open_process(catalogue, PINS[stem], owner, process)
    original = ctx.read(slot)
    payload = compact(original)
    pin = sha256(payload).hexdigest()
    split = count(payload) > limit
    if split:
        frames = list(pages(payload, count, limit))
        require(assemble(frames, pin) == payload, "failed reassembly")
    else:
        frames = [payload]
    require(recover(payload, sha256(original).hexdigest()) == original, "invalid expansion")
    return frames, dict(sha256=pin, mode="assemble_first" if split else "complete",
                        tokens=[count(f) for f in frames], payload_tokens=count(payload))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stem", choices=sorted(PINS))
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("ranks", type=Path)
    parser.add_argument("instance")
    parser.add_argument("process", type=int)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--slot", type=int)
    parser.add_argument("--limit", type=int, default=4096)
    a = parser.parse_args()
    require(1 <= a.limit <= 2**20 and a.catalogue.stat().st_size <= 64*1024**2, "input limit")
    enc = tokenizer(a.ranks)
    frames, receipt = select(a.catalogue.read_bytes(), a.stem, a.instance, a.process, a.slot,
                             lambda data: len(enc.encode_ordinary(data.decode())), a.limit)
    a.folder.mkdir()
    for i, frame in enumerate(frames):
        (a.folder/f"{i:04d}.json").write_bytes(frame)
    (a.folder/"receipt.json").write_bytes(encode(receipt))
    print(encode(receipt).decode())


if __name__ == "__main__":
    main()
