"""Reusable driver, monitor, and scoreboard for the RV32I core."""

from cocotb.triggers import Timer

from .rv32i_model import RV32I


WORDS = 64


class CoreEnv:
    """Owns clock/reset setup, DUT loading, ISS execution, and checking."""

    def __init__(self, dut):
        self.dut = dut
        self.iss = None
        self.watch = None
        self.coverage = None
        self.clock_ready = False
        self.checked = 0

    async def load(self, program, data=None, regs=None):
        """Reset the core and back-door load a program and initial state."""
        dut = self.dut

        if not self.clock_ready:
            dut.clk.value = 0
            self.clock_ready = True

        dut.dbg_sel.value = 0
        dut.dbg_dmem_idx.value = 0
        dut.rst_n.value = 0

        for i in range(WORDS):
            dut.u_imem.mem[i].value = 0

        await self._clock_edge()
        await self._clock_edge()

        words = (list(program) + [0] * WORDS)[:WORDS]
        data_words = (list(data or []) + [0] * WORDS)[:WORDS]
        initial_regs = [0] + (list(regs or []) + [0] * 32)[1:32]

        for i in range(WORDS):
            dut.u_imem.mem[i].value = words[i]
            dut.u_dmem.mem[i].value = data_words[i]

        for i in range(32):
            dut.u_core.regs[i].value = initial_regs[i]

        dut.rst_n.value = 1
        await Timer(1, units="ns")

        self.iss = RV32I(words)
        self.iss.dmem = list(data_words)
        self.iss.regs = list(initial_regs)
        self.iss.pc = 0
        self.checked = 0

    async def run(self, n, name="run"):
        """Execute n instructions and compare settled architectural state."""
        if self.iss is None:
            raise RuntimeError("CoreEnv.load() must be called before run()")

        for k in range(n):
            pc = self.iss.pc
            word = self.iss.imem[(pc >> 2) % WORDS]
            before_regs = (
                list(self.iss.regs) if self.coverage is not None else None
            )

            if self.watch is not None:
                self.watch(word, self.iss)

            self.iss.step()
            await self._clock_edge()
            await self.check(f"{name}: instruction {k} at pc {pc:#010x}")
            if self.coverage is not None:
                self.coverage.sample(word, pc, before_regs, self.iss)
            self.checked += 1

    async def reset_pc(self):
        """Assert reset for one edge and restart the ISS program counter."""
        if self.iss is None:
            raise RuntimeError("CoreEnv.load() must be called before reset_pc()")

        self.dut.rst_n.value = 0
        await self._clock_edge()
        self.dut.rst_n.value = 1
        self.iss.pc = 0
        await Timer(1, units="ns")
        await self.check("reset: architectural state")

    async def _clock_edge(self):
        self.dut.clk.value = 1
        await Timer(5, units="ns")
        self.dut.clk.value = 0
        await Timer(5, units="ns")

    async def read_register(self, index):
        self.dut.dbg_sel.value = index
        await Timer(1, units="ns")
        return int(self.dut.dbg_reg.value)

    async def read_memory(self, index):
        self.dut.dbg_dmem_idx.value = index
        await Timer(1, units="ns")
        return int(self.dut.dbg_dmem_data.value)

    async def check(self, where):
        """Compare every register and data-memory word with the ISS."""
        for i in range(32):
            got = await self.read_register(i)
            want = self.iss.reg(i)
            assert got == want, (
                f"{where}: x{i} = {got:#010x}, ISS says {want:#010x}"
            )

        for i in range(WORDS):
            got = await self.read_memory(i)
            want = self.iss.dmem[i] & 0xFFFFFFFF
            assert got == want, (
                f"{where}: dmem[{i}] = {got:#010x}, ISS says {want:#010x}"
            )

    async def state(self):
        """Return a snapshot of registers and data memory through debug ports."""
        registers = [await self.read_register(i) for i in range(32)]
        memory = [await self.read_memory(i) for i in range(WORDS)]
        return registers, memory
