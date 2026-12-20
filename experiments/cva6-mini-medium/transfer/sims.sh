set -eu
python simulate.py
timeout 150 verilator --binary -CFLAGS -std=c++20 --timing -Wno-fatal --top-module full -j 3 -Wno-TIMESCALEMOD config_pkg.sv cv64a6_imafdc_sv39_config_pkg.sv build_config_pkg.sv riscv_pkg.sv ariane_pkg.sv branch_unit.sv controller.sv raw_checker.sv lsu_bypass.sv multiplier.sv ibex_counter.sv full.sv >build.log 2>&1 || { grep -A2 '^%Error' build.log | head -50; exit 1; }
timeout 10 obj_dir/Vfull >sim.out
python simulate.py sim.out
