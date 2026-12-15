"""Independent boundary oracle for the three OpenTitan packer words."""
import argparse
from itertools import product
from pathlib import Path

from rtlprep.completeness import write_json
from rtlprep.vector_transitions import compile_vectors, predict_word
from scripts.check_local_writers import inputs

WORDS = {"pos_q": ("g_pos_nodup.pos_d", 7), "stored_mask": ("stored_mask_next", 64),
         "stored_data": ("stored_data_next", 64)}


def check(census, out):
    out.mkdir(parents=True)
    for top in ("prim_count", "prim_packer"):
        models = compile_vectors(*inputs(census / top / "slang"))
        write_json(out / (top + ".json"), models)
        if top == "prim_count":
            assert [r["reason"] for r in models["items"]] == ["outside_vector_layout"] + ["unresolved_vector_source"]*2
            continue
        assert {r["target"] for r in models["items"] if r["status"] == "conditional_word_model"} == {
            top + "." + name for name in WORDS}
        trials = []
        for name, (source, size) in WORDS.items():
            mask = (1 << size) - 1
            target = top + "." + name
            for reset_n, flush, data in product((0, 1), (0, 1), [0, mask, *(1 << i for i in range(size))]):
                pins = {top + ".rst_ni": reset_n, top + ".flush_done": flush,
                        top + "." + source: data, target: mask ^ data}
                prediction = predict_word(models, target, pins)
                assert prediction["post"] == (data if reset_n and not flush else 0)
                trials.append({"target": target, "inputs": pins, **prediction})
        assert len(trials) == 564
        write_json(out / "cases.json", trials)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("census", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    check(args.census, args.out)
