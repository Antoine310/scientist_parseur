"""Independent binary oracle on six outputs, using lists of declaration lanes."""
import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def selections(dut):
    for gate in range(2):
        for sel in range(32):
            for opcode in (0, 1, 64, 127):
                for priv in range(4):
                    for mode in range(4):
                        data = [int(i == sel) if mode == 0 else int(i != sel) if mode == 1
                                else mode-2 for i in range(32)]
                        words = [(lane*11+sel*3+opcode+priv+mode*7+gate) % 32 for lane in range(32)]
                        dut.gate_i.value = gate
                        dut.selector_i.value = sel
                        dut.opcode_i.value = opcode
                        dut.priv_i.value = priv
                        dut.data_i.value = sum(b << i for i,b in enumerate(data))
                        dut.words_i.value = sum(v << (i*5) for i,v in enumerate(words))
                        await Timer(1, unit="ns")
                        expected = int(bool(gate) and bool(data[sel]))
                        assert int(dut.gate_l_o.value) == expected
                        assert int(dut.gate_r_o.value) == expected
                        assert int(dut.opcode_o.value) == opcode % 2
                        assert int(dut.priv_o.value) == priv % 2
                        assert int(dut.word_low_o.value) == words[0]
                        assert int(dut.word_high_o.value) == words[-1]
