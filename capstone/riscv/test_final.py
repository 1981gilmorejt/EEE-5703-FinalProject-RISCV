"""Directed tests using the reusable Track A verification environment."""

import os
import random

import cocotb

from env.coverage import RV32ICoverage
from env.core_env import CoreEnv
from models.rv32i_model import (
    ADD, ADDI, AND, ANDI, BEQ, JAL, LW, OR, ORI, RV32I, SUB, SW, XOR,
    OP_BRANCH, OP_ITYPE, OP_LOAD, OP_RTYPE, OP_STORE,
    enc_b, enc_i, enc_r, enc_s,
)


HALT = BEQ(0, 0, 0)
RANDOM_WORDS = 64


def _random_program(rng):
    """Build a bounded program with legal operands and controlled flow."""
    regs = [0] * 32
    for index in range(1, 23):
        regs[index] = rng.getrandbits(32)
    regs[22] = 0
    regs[23] = 0x12345678
    regs[24] = 0x100
    regs[25] = 0x200
    regs[26] = 0x40
    regs[27] = 0x1000
    data = [rng.getrandbits(32) for _ in range(RANDOM_WORDS)]

    def destination():
        return rng.randrange(22)

    def source():
        return rng.randrange(22)

    def filler():
        return ADDI(rng.randint(1, 21), 0, rng.choice((-17, -1, 1, 29)))

    def single(kind, rd=None):
        rd = destination() if rd is None else rd
        if kind == "add":
            return [ADD(rd, source(), source())]
        if kind == "sub":
            return [SUB(rd, source(), source())]
        if kind == "and":
            return [AND(rd, source(), source())]
        if kind == "or":
            return [OR(rd, source(), source())]
        if kind == "xor":
            return [XOR(rd, source(), source())]
        if kind == "addi":
            return [ADDI(rd, source(), rng.choice((-2048, -1, 0, 1, 2047)))]
        if kind == "andi":
            return [ANDI(rd, source(), rng.choice((-2048, -1, 0, 1, 2047)))]
        if kind == "ori":
            return [ORI(rd, source(), rng.choice((-2048, -1, 0, 1, 2047)))]
        if kind == "lw":
            base = rng.choice((24, 25, 26, 27))
            offset = rng.choice((-2048, -4, 0, 4, 2044))
            return [LW(rd, base, offset)]
        if kind == "sw":
            base = rng.choice((24, 25, 26, 27))
            offset = rng.choice((-2048, -4, 0, 4, 2044))
            return [SW(source(), base, offset)]
        raise ValueError(f"Unknown random instruction kind: {kind}")

    def branch(offset, taken):
        rs2 = 0 if taken else 23
        return [BEQ(0, rs2, offset), filler()]

    chunks = []
    for kind in ("add", "sub", "and", "or", "xor", "addi", "andi", "ori"):
        chunks.extend((single(kind, 0), single(kind, rng.randint(1, 21))))
    chunks.extend([
        [SW(source(), 24, 0)],
        [LW(destination(), 25, 0)],
        [LW(0, 25, 0)],
        [SW(source(), 26, 0)],
        [LW(destination(), 26, 0)],
        [SW(source(), 27, 2044)],
        [LW(destination(), 27, 2044)],
        [SW(source(), 27, -2048)],
        [LW(destination(), 27, -2048)],
        branch(8, True),
        branch(8, False),
        branch(6, True),
        branch(0, False),
        branch(-8, False),
        [JAL(0, 8), filler()],
        [JAL(rng.randint(1, 21), 8), filler()],
        [JAL(0, 8), ADDI(22, 0, 1), BEQ(22, 0, -4)],
    ])

    for _ in range(8):
        kind = rng.choice((
            "add", "sub", "and", "or", "xor", "addi", "andi", "ori",
            "lw", "sw", "branch", "jal",
        ))
        if kind == "branch":
            offset = rng.choice((-8, 0, 8))
            taken = offset > 0 and bool(rng.getrandbits(1))
            chunks.append(branch(offset, taken))
        elif kind == "jal":
            chunks.append([JAL(destination(), 8), filler()])
        else:
            chunks.append(single(kind))

    rng.shuffle(chunks)
    program = [
        ADDI(0, 0, rng.choice((-1, 1))),
        ADDI(1, 0, 0),
        ADDI(2, 0, 2047),
        ADDI(3, 0, -2048),
    ]
    for chunk in chunks:
        program.extend(chunk)
    program.append(HALT)
    if len(program) > RANDOM_WORDS:
        raise AssertionError(f"Generated program exceeds {RANDOM_WORDS} words")
    return program, regs, data


def _probe_program(program, regs, data):
    """Use a separate ISS run to prove the generated image reaches its halt."""
    iss = RV32I(program)
    iss.regs = list(regs)
    iss.dmem = list(data)
    halt_index = len(program) - 1

    for steps in range(len(program) + 1):
        pc = iss.pc
        if pc < 0 or (pc >> 2) >= len(program):
            raise AssertionError(f"ISS preflight left program image at pc {pc:#x}")
        if (pc >> 2) == halt_index:
            if iss.imem[halt_index] != HALT:
                raise AssertionError("Terminal program word is not the halt")
            iss.step()
            return steps + 1
        iss.step()

    raise AssertionError("ISS preflight did not reach the terminal halt")


@cocotb.test()
async def test_first_program(dut):
    """Verify ADD, ADDI, SW, LW, and halt control through CoreEnv."""
    env = CoreEnv(dut)
    await env.load([
        ADDI(1, 0, 7),
        ADD(2, 1, 1),
        SW(2, 0, 16),
        LW(3, 0, 16),
        HALT,
    ])

    await env.run(5, "first")
    assert env.checked == 5

    assert await env.read_register(2) == 14
    assert await env.read_register(3) == 14
    assert await env.read_memory(4) == 14
    dut._log.info(
        f"checked {env.checked} instructions against the ISS"
    )


@cocotb.test()
async def test_control_flow_markers(dut):
    """Verify taken/not-taken branches and JAL through visible side effects."""
    env = CoreEnv(dut)
    await env.load([
        ADDI(1, 0, 1),
        BEQ(1, 1, 8),
        ADDI(2, 0, 99),
        ADDI(3, 0, 7),
        BEQ(1, 0, 8),
        ADDI(4, 0, 11),
        JAL(5, 8),
        ADDI(6, 0, 99),
        ADDI(7, 0, 13),
        HALT,
    ])

    await env.run(8, "control flow")
    assert env.checked == 8

    assert await env.read_register(2) == 0
    assert await env.read_register(3) == 7
    assert await env.read_register(4) == 11
    assert await env.read_register(5) == 28
    assert await env.read_register(6) == 0
    assert await env.read_register(7) == 13


@cocotb.test()
async def test_arithmetic_edges(dut):
    """Cover arithmetic boundaries, signed immediates, and writes to x0."""
    env = CoreEnv(dut)
    initial_regs = [0] * 32
    initial_regs[1] = 0x7FFFFFFF
    initial_regs[2] = 1
    initial_regs[3] = 0x80000000
    initial_regs[4] = 0x55555555
    initial_regs[5] = 0xAAAAAAAA
    program = [
        ADD(6, 1, 2),
        SUB(7, 3, 2),
        AND(8, 4, 5),
        OR(9, 4, 5),
        XOR(10, 4, 5),
        ADDI(11, 1, 1),
        ADDI(12, 2, -1),
        ADDI(13, 0, -2048),
        ADDI(14, 0, 2047),
        ADDI(15, 2, 2047),
        ANDI(16, 1, -1),
        ANDI(17, 3, 2047),
        ORI(18, 0, -2048),
        ADDI(0, 1, 1),
        ADDI(19, 0, 1),
    ]

    await env.load(program, regs=initial_regs)
    await env.run(len(program), "arithmetic edges")
    assert env.checked == len(program)

    assert await env.read_register(0) == 0
    assert await env.read_register(6) == 0x80000000
    assert await env.read_register(7) == 0x7FFFFFFF
    assert await env.read_register(8) == 0
    assert await env.read_register(9) == 0xFFFFFFFF
    assert await env.read_register(10) == 0xFFFFFFFF
    assert await env.read_register(12) == 0
    assert await env.read_register(13) == 0xFFFFF800
    assert await env.read_register(14) == 2047
    assert await env.read_register(15) == 2048
    assert await env.read_register(16) == 0x7FFFFFFF
    assert await env.read_register(17) == 0
    assert await env.read_register(18) == 0xFFFFF800
    assert await env.read_register(19) == 1


@cocotb.test()
async def test_memory_address_boundaries(dut):
    """Check address calculation at index boundaries, aliases, and wrap."""
    env = CoreEnv(dut)
    initial_regs = [0] * 32
    initial_regs[1] = 0x100
    initial_regs[2] = 0x200
    initial_regs[3] = 0x40
    initial_regs[5] = 0xFFFFFFFC
    initial_regs[6] = 0x1000
    initial_regs[7] = 0x1000
    initial_regs[8] = 0x89ABCDEF
    initial_regs[9] = 0x0F1E2D3C
    initial_regs[10] = 0xDEADBEEF
    initial_regs[11] = 0x01234567
    program = [
        SW(10, 1, 0),
        LW(12, 2, 0),
        SW(11, 3, 0),
        LW(13, 3, 0),
        SW(10, 1, -4),
        LW(14, 2, -4),
        SW(8, 6, 2044),
        LW(16, 6, 2044),
        SW(9, 7, -2048),
        LW(17, 7, -2048),
        SW(11, 5, 4),
        LW(15, 1, 0),
    ]

    await env.load(program, regs=initial_regs)
    await env.run(len(program), "memory addresses")
    assert env.checked == len(program)

    assert await env.read_register(12) == 0xDEADBEEF
    assert await env.read_register(13) == 0x01234567
    assert await env.read_register(14) == 0xDEADBEEF
    assert await env.read_register(16) == 0x89ABCDEF
    assert await env.read_register(17) == 0x0F1E2D3C
    assert await env.read_register(15) == 0x01234567
    assert await env.read_memory(0) == 0x01234567
    assert await env.read_memory(16) == 0x01234567
    assert await env.read_memory(63) == 0x89ABCDEF


@cocotb.test()
async def test_branch_signed_and_zero_offsets(dut):
    """Exercise forward, backward, and zero-displacement BEQ behavior."""
    env = CoreEnv(dut)
    initial_regs = [0] * 32
    initial_regs[3] = 0x55
    program = [
        ADDI(1, 0, 2),
        ADDI(1, 1, -1),
        BEQ(1, 0, 8),
        BEQ(1, 1, -8),
        ADDI(2, 0, 41),
        HALT,
    ]
    await env.load(program, regs=initial_regs)
    await env.run(7, "branch signed offsets")
    assert env.checked == 7
    assert await env.read_register(2) == 41

    await env.load([
        ADDI(1, 0, 1),
        BEQ(1, 1, 0),
        ADDI(3, 0, 77),
    ], regs=initial_regs)
    await env.run(3, "branch zero offset")
    assert env.checked == 3
    assert await env.read_register(3) == 0x55

    await env.load([
        ADDI(1, 0, 1),
        BEQ(1, 1, 6),
        JAL(2, 8),
        ADDI(3, 0, 99),
        ADDI(4, 0, 9),
    ], regs=initial_regs)
    await env.run(4, "branch target with bit 1 set")
    assert env.checked == 4
    assert await env.read_register(2) == 14
    assert await env.read_register(3) == 0x55
    assert await env.read_register(4) == 9


@cocotb.test()
async def test_jal_to_x0(dut):
    """A JAL to x0 still jumps but discards the link value."""
    env = CoreEnv(dut)
    await env.load([
        JAL(0, 8),
        ADDI(1, 0, 99),
        ADDI(2, 0, 9),
        HALT,
    ])
    await env.run(2, "jal x0")
    assert env.checked == 2

    assert await env.read_register(0) == 0
    assert await env.read_register(1) == 0
    assert await env.read_register(2) == 9


@cocotb.test()
async def test_unsupported_encodings_are_nops(dut):
    """Unsupported opcodes and function fields must have no architectural effect."""
    env = CoreEnv(dut)
    initial_regs = [0] * 32
    initial_regs[1] = 0x10
    initial_regs[2] = 0x20
    initial_regs[3] = 0x33
    initial_regs[4] = 0x44
    initial_regs[5] = 0x55
    initial_regs[6] = 0x66
    program = [
        0x0000007F,
        enc_r(0, 2, 1, 0b001, 3, OP_RTYPE),
        enc_r(0b0000001, 2, 1, 0b000, 3, OP_RTYPE),
        enc_i(7, 1, 0b001, 4, OP_ITYPE),
        enc_i(0, 1, 0b000, 5, OP_LOAD),
        enc_s(0, 2, 1, 0b000, OP_STORE),
        enc_b(8, 1, 1, 0b001, OP_BRANCH),
        ADDI(6, 0, 77),
        HALT,
    ]

    await env.load(program, regs=initial_regs)
    await env.run(len(program), "unsupported encodings")
    assert env.checked == len(program)

    assert await env.read_register(3) == 0x33
    assert await env.read_register(4) == 0x44
    assert await env.read_register(5) == 0x55
    assert await env.read_register(6) == 77
    assert await env.read_memory(4) == 0


@cocotb.test()
async def test_reset_restart(dut):
    """Reset restarts fetch at PC zero while preserving non-reset state."""
    env = CoreEnv(dut)
    initial_regs = [0] * 32
    initial_regs[1] = 10
    await env.load([ADDI(1, 1, 1), HALT], regs=initial_regs)
    await env.run(2, "before reset")

    await env.reset_pc()
    await env.run(1, "after reset")
    assert env.checked == 3

    assert await env.read_register(1) == 12


@cocotb.test()
async def test_random_programs(dut):
    """Run reproducible constrained-random programs against the ISS."""
    seed = int(os.environ.get("RV32I_SEED", "5703"), 0)
    rng = random.Random(seed)
    program, initial_regs, initial_data = _random_program(rng)
    expected_steps = _probe_program(program, initial_regs, initial_data)

    dut._log.info(f"Random test seed: {seed}")
    dut._log.info(
        "Random instruction image: "
        + " ".join(f"{word:08x}" for word in program)
    )
    dut._log.info(f"ISS preflight reached halt in {expected_steps} instructions")

    env = CoreEnv(dut)
    await env.load(program, data=initial_data, regs=initial_regs)
    coverage = RV32ICoverage()
    env.coverage = coverage
    await env.run(expected_steps, f"random seed {seed}")
    assert env.checked == expected_steps
    dut._log.info(coverage.report())
