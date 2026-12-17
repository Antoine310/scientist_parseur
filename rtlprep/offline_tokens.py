"""Pinned offline cl100k_base loader shared by cost audits and consultation."""
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import tarfile

RANK_SHA = "223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7"
PACKAGE_SHA = "6e23a3ffa339a9d831e532a30e7153d72992a4ce6d6dddf29700edad0bc5412bb467b6c1624a36745f96fda5245d43ee93a215a51c64ff7436b073b31a54b7ea"


def tokenizer(archive):
    from hashlib import sha512
    if sha512(archive.read_bytes()).hexdigest() != PACKAGE_SHA:
        raise ValueError("unexpected rank archive")
    import tiktoken
    from tiktoken_ext import openai_public
    assert version("tiktoken") == "0.12.0"
    with tarfile.open(archive, "r:gz") as source:
        text = source.extractfile("package/dist/ranks/cl100k_base.js").read().decode()
    data, _ = json.JSONDecoder().raw_decode(text.removeprefix("export default "))
    entries = data["bpe_ranks"].split()[2:]
    raw = "".join(f"{word} {i}\n" for i, word in enumerate(entries)).encode()
    if sha256(raw).hexdigest() != RANK_SHA:
        raise ValueError("unexpected cl100k ranks")
    # Use the pinned Python implementation's exact pattern and special tokens, offline.
    from tempfile import TemporaryDirectory
    import os
    from hashlib import sha1
    url = "https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken"
    old = os.environ.get("TIKTOKEN_CACHE_DIR")
    with TemporaryDirectory() as folder:
        try:
            os.environ["TIKTOKEN_CACHE_DIR"] = folder
            (Path(folder) / sha1(url.encode()).hexdigest()).write_bytes(raw)
            enc = tiktoken.Encoding(**openai_public.cl100k_base())
        finally:
            if old is None:
                os.environ.pop("TIKTOKEN_CACHE_DIR", None)
            else:
                os.environ["TIKTOKEN_CACHE_DIR"] = old
    assert enc.n_vocab == 100277 and enc.encode_ordinary("hello world") == [15339, 1917]
    return enc
