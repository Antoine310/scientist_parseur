set -eu
python bitbench.py
timeout 120 verilator --binary -CFLAGS -std=c++20 --timing -Wno-fatal --top-module tb -j 3 -Wno-TIMESCALEMOD --Mdir obj_bit config_pkg.sv cv64a6_imafdc_sv39_config_pkg.sv build_config_pkg.sv riscv_pkg.sv ariane_pkg.sv decoder.sv commit_stage.sv bit_tb.sv >build_bit.log 2>&1 || { tail -12 build_bit.log; exit 1; }
timeout 10 obj_bit/Vtb >bit.out
python bitbench.py bit.out
