set -eu
timeout 120 verilator --binary -CFLAGS -std=c++20 --timing -Wno-fatal --top-module tb -j 3 -Wno-TIMESCALEMOD config_pkg.sv cv64a6_imafdc_sv39_config_pkg.sv build_config_pkg.sv riscv_pkg.sv ariane_pkg.sv decoder.sv commit_stage.sv tb.sv >build.log 2>&1 || { tail -32 build.log; exit 1; }
timeout 10 obj_dir/Vtb
