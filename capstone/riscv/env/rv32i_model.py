"""Self-contained RV32I subset model for the Track A testbench."""

IMEM_WORDS = 64
DMEM_WORDS = 64
XMASK = (1 << 32) - 1

OP_RTYPE = 0b0110011
OP_ITYPE = 0b0010011
OP_LOAD = 0b0000011
OP_STORE = 0b0100011
OP_BRANCH = 0b1100011
OP_JAL = 0b1101111


def _u(value, bits):
    return value & ((1 << bits) - 1)


def _sext(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def enc_r(funct7, rs2, rs1, funct3, rd, opcode):
    return (
        (_u(funct7, 7) << 25)
        | (_u(rs2, 5) << 20)
        | (_u(rs1, 5) << 15)
        | (_u(funct3, 3) << 12)
        | (_u(rd, 5) << 7)
        | _u(opcode, 7)
    )


def enc_i(imm, rs1, funct3, rd, opcode):
    return (
        (_u(imm, 12) << 20)
        | (_u(rs1, 5) << 15)
        | (_u(funct3, 3) << 12)
        | (_u(rd, 5) << 7)
        | _u(opcode, 7)
    )


def enc_s(imm, rs2, rs1, funct3, opcode):
    imm = _u(imm, 12)
    return (
        ((imm >> 5) << 25)
        | (_u(rs2, 5) << 20)
        | (_u(rs1, 5) << 15)
        | (_u(funct3, 3) << 12)
        | ((imm & 0x1F) << 7)
        | _u(opcode, 7)
    )


def enc_b(imm, rs2, rs1, funct3, opcode):
    imm = _u(imm, 13)
    return (
        (((imm >> 12) & 1) << 31)
        | (((imm >> 5) & 0x3F) << 25)
        | (_u(rs2, 5) << 20)
        | (_u(rs1, 5) << 15)
        | (_u(funct3, 3) << 12)
        | (((imm >> 1) & 0xF) << 8)
        | (((imm >> 11) & 1) << 7)
        | _u(opcode, 7)
    )


def enc_j(imm, rd, opcode):
    imm = _u(imm, 21)
    return (
        (((imm >> 20) & 1) << 31)
        | (((imm >> 1) & 0x3FF) << 21)
        | (((imm >> 11) & 1) << 20)
        | (((imm >> 12) & 0xFF) << 12)
        | (_u(rd, 5) << 7)
        | _u(opcode, 7)
    )


def ADD(rd, rs1, rs2):
    return enc_r(0, rs2, rs1, 0, rd, OP_RTYPE)


def SUB(rd, rs1, rs2):
    return enc_r(0b0100000, rs2, rs1, 0, rd, OP_RTYPE)


def AND(rd, rs1, rs2):
    return enc_r(0, rs2, rs1, 0b111, rd, OP_RTYPE)


def OR(rd, rs1, rs2):
    return enc_r(0, rs2, rs1, 0b110, rd, OP_RTYPE)


def XOR(rd, rs1, rs2):
    return enc_r(0, rs2, rs1, 0b100, rd, OP_RTYPE)


def ADDI(rd, rs1, imm):
    return enc_i(imm, rs1, 0, rd, OP_ITYPE)


def ANDI(rd, rs1, imm):
    return enc_i(imm, rs1, 0b111, rd, OP_ITYPE)


def ORI(rd, rs1, imm):
    return enc_i(imm, rs1, 0b110, rd, OP_ITYPE)


def LW(rd, rs1, imm):
    return enc_i(imm, rs1, 0b010, rd, OP_LOAD)


def SW(rs2, rs1, imm):
    return enc_s(imm, rs2, rs1, 0b010, OP_STORE)


def BEQ(rs1, rs2, imm):
    return enc_b(imm, rs2, rs1, 0, OP_BRANCH)


def JAL(rd, imm):
    return enc_j(imm, rd, OP_JAL)


class RV32I:
    """Single-cycle model of the supported instruction subset."""

    def __init__(self, imem_words=None, imem_size=IMEM_WORDS, dmem_size=DMEM_WORDS):
        self.regs = [0] * 32
        self.pc = 0
        self.imem_size = imem_size
        self.dmem_size = dmem_size
        self.imem = [0] * imem_size
        if imem_words:
            for index, word in enumerate(imem_words):
                self.imem[index] = word & XMASK
        self.dmem = [0] * dmem_size

    def reg(self, index):
        return 0 if index == 0 else self.regs[index] & XMASK

    def _write_reg(self, index, value):
        if index != 0:
            self.regs[index] = value & XMASK

    def load_word(self, address):
        return self.dmem[(address >> 2) % self.dmem_size]

    def step(self):
        instr = self.imem[(self.pc >> 2) % self.imem_size]
        opcode = instr & 0x7F
        rd = (instr >> 7) & 0x1F
        funct3 = (instr >> 12) & 0x7
        rs1 = (instr >> 15) & 0x1F
        rs2 = (instr >> 20) & 0x1F
        funct7 = (instr >> 25) & 0x7F

        imm_i = _sext((instr >> 20) & 0xFFF, 12)
        imm_s = _sext((((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F), 12)
        imm_b = _sext(
            (((instr >> 31) & 1) << 12)
            | (((instr >> 7) & 1) << 11)
            | (((instr >> 25) & 0x3F) << 5)
            | (((instr >> 8) & 0xF) << 1),
            13,
        )
        imm_j = _sext(
            (((instr >> 31) & 1) << 20)
            | (((instr >> 12) & 0xFF) << 12)
            | (((instr >> 20) & 1) << 11)
            | (((instr >> 21) & 0x3FF) << 1),
            21,
        )

        a = self.reg(rs1)
        b = self.reg(rs2)
        next_pc = (self.pc + 4) & XMASK

        if opcode == OP_RTYPE:
            if funct3 == 0 and funct7 == 0:
                self._write_reg(rd, a + b)
            elif funct3 == 0 and funct7 == 0b0100000:
                self._write_reg(rd, a - b)
            elif funct7 == 0 and funct3 == 0b111:
                self._write_reg(rd, a & b)
            elif funct7 == 0 and funct3 == 0b110:
                self._write_reg(rd, a | b)
            elif funct7 == 0 and funct3 == 0b100:
                self._write_reg(rd, a ^ b)
        elif opcode == OP_ITYPE:
            imm = imm_i & XMASK
            if funct3 == 0:
                self._write_reg(rd, a + imm_i)
            elif funct3 == 0b111:
                self._write_reg(rd, a & imm)
            elif funct3 == 0b110:
                self._write_reg(rd, a | imm)
        elif opcode == OP_LOAD and funct3 == 0b010:
            address = (a + imm_i) & XMASK
            self._write_reg(rd, self.load_word(address))
        elif opcode == OP_STORE and funct3 == 0b010:
            address = (a + imm_s) & XMASK
            self.dmem[(address >> 2) % self.dmem_size] = b & XMASK
        elif opcode == OP_BRANCH and funct3 == 0:
            if a == b:
                next_pc = (self.pc + imm_b) & XMASK
        elif opcode == OP_JAL:
            self._write_reg(rd, self.pc + 4)
            next_pc = (self.pc + imm_j) & XMASK

        self.pc = next_pc
