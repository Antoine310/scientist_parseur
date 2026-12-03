"""Independent corpus oracle frozen from the certified PR167 member archive."""

import hashlib
import json
from pathlib import Path


ALU = {
    ("cv32e40p_alu.sv", 891): ("div_shift_int", "ff_no_one", 31, "clb_result", 6),
    ("cv32e40p_alu_div.sv", 108): ("AddTmp_D", "LoadEn_S", 0, "AReg_DP", 32),
}
CORE = {
    **ALU,
    ("cv32e40p_sleep_unit.sv", 103): ("fetch_enable_d", "fetch_enable_i", 1, "fetch_enable_q", 1),
    ("cv32e40p_id_stage.sv", 642): ("imm_b", "is_compressed_i", 2, 4, 32),
    ("cv32e40p_decoder.sv", 2997): ("alu_en_o", "deassert_we_i", 0, "alu_en", 1),
    ("cv32e40p_decoder.sv", 2998): ("mult_int_en_o", "deassert_we_i", 0, "mult_int_en", 1),
    ("cv32e40p_decoder.sv", 2999): ("mult_dot_en_o", "deassert_we_i", 0, "mult_dot_en", 1),
    ("cv32e40p_decoder.sv", 3000): ("apu_en_o", "deassert_we_i", 0, "apu_en", 1),
    ("cv32e40p_decoder.sv", 3001): ("regfile_mem_we_o", "deassert_we_i", 0, "regfile_mem_we", 1),
    ("cv32e40p_decoder.sv", 3002): ("regfile_alu_we_o", "deassert_we_i", 0, "regfile_alu_we", 1),
    ("cv32e40p_decoder.sv", 3003): ("data_req_o", "deassert_we_i", 0, "data_req", 1),
    ("cv32e40p_decoder.sv", 3004): ("hwlp_we_o", "deassert_we_i", 0, "hwlp_we", 3),
}
REFUSED = {
    ("cv32e40p_decoder.sv", 2726): "literal_mux_type_disagreement",
    **{("cv32e40p_controller.sv", line): "literal_mux_type_disagreement" for line in (494, 503, 726, 735)},
}
# Exact sorted path/instance fingerprints before and after the new admissions.
RESIDUES = {
    "core": ((290, "9f0555b22c9b6972e1b2488ac298ba4848e19a4e43cc348a672f19fded1795bf"),
             (278, "4f1c7b2533233e048ac9120bb5f9d9c462c6273528d1b83cd98bd1b18ffa4915")),
    "alu": ((29, "12b4fcf687dc5f8c33686f4e971bcc4aef1bfc327e8d6de49cdb690d1cd3bc6c"),
            (27, "bc32537b1dc511ef3c66c6c98843993219233263de63e43b0796bb58b7df415b")),
}
ADMITTED = {
    "core": "631c863b0887da7789dd7b555951b63923ed540769d99a0c12f8c1f31d2b6ecf",
    "alu": "04e4f802b394f8fbe4528afbeb610931c0e7a0688cd70d9bb046b87f60b74ebd",
}


def fingerprint(rows):
    serialized = json.dumps(sorted(rows), ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode()).hexdigest()


def residual(rows):
    return {"sites": len(rows),
            "path_instance_sha256": fingerprint([[r["ast_path"], r["instance"]] for r in rows])}


def dereference(ast, path):
    for part in path.split("/")[1:]:
        key = part.replace("~1", "/").replace("~0", "~")
        ast = ast[int(key)] if isinstance(ast, list) else ast[key]
    return ast


def source_location(row):
    return Path(row["source"]["file"]).name, row["source"]["line"]
