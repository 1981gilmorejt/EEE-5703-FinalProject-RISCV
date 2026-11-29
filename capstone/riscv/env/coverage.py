"""Lightweight functional coverage for executed RV32I instructions."""

from models.rv32i_model import (
    OP_BRANCH,
    OP_ITYPE,
    OP_JAL,
    OP_LOAD,
    OP_RTYPE,
    OP_STORE,
)


WRITEBACK_OPS = {
    "add", "sub", "and", "or", "xor",
    "addi", "andi", "ori", "lw", "jal",
}


def _sext(value, bits):
    sign = 1 << (bits - 1)
    return (value ^ sign) - sign


def _immediate_class(value, bits=12):
    if value == -(1 << (bits - 1)):
        return "min"
    if value == (1 << (bits - 1)) - 1:
        return "max"
    if value == 0:
        return "zero"
    return "negative" if value < 0 else "positive"


def _decode(word):
    opcode = word & 0x7F
    rd = (word >> 7) & 0x1F
    funct3 = (word >> 12) & 0x7
    rs1 = (word >> 15) & 0x1F
    rs2 = (word >> 20) & 0x1F
    funct7 = (word >> 25) & 0x7F

    if opcode == OP_RTYPE:
        if funct3 == 0 and funct7 == 0:
            return "add", rd, rs1, rs2, None
        if funct3 == 0 and funct7 == 0b0100000:
            return "sub", rd, rs1, rs2, None
        if funct7 == 0:
            names = {0b111: "and", 0b110: "or", 0b100: "xor"}
            if funct3 in names:
                return names[funct3], rd, rs1, rs2, None
    elif opcode == OP_ITYPE:
        names = {0b000: "addi", 0b111: "andi", 0b110: "ori"}
        if funct3 in names:
            imm = _sext((word >> 20) & 0xFFF, 12)
            return names[funct3], rd, rs1, None, imm
    elif opcode == OP_LOAD and funct3 == 0b010:
        imm = _sext((word >> 20) & 0xFFF, 12)
        return "lw", rd, rs1, None, imm
    elif opcode == OP_STORE and funct3 == 0b010:
        raw = (((word >> 25) & 0x7F) << 5) | ((word >> 7) & 0x1F)
        return "sw", None, rs1, rs2, _sext(raw, 12)
    elif opcode == OP_BRANCH and funct3 == 0:
        raw = (
            (((word >> 31) & 1) << 12)
            | (((word >> 7) & 1) << 11)
            | (((word >> 25) & 0x3F) << 5)
            | (((word >> 8) & 0xF) << 1)
        )
        return "beq", None, rs1, rs2, _sext(raw, 13)
    elif opcode == OP_JAL:
        raw = (
            (((word >> 31) & 1) << 20)
            | (((word >> 12) & 0xFF) << 12)
            | (((word >> 20) & 1) << 11)
            | (((word >> 21) & 0x3FF) << 1)
        )
        return "jal", rd, None, None, _sext(raw, 21)

    return None, rd, rs1, rs2, None


class RV32ICoverage:
    """Collect bins from successfully checked, executed instructions."""

    def __init__(self):
        self.executed = 0
        self.unsupported = 0
        self.opcodes = set()
        self.destinations = set()
        self.writeback_destinations = set()
        self.results = set()
        self.immediates = set()
        self.branch_outcomes = set()
        self.branch_offsets = set()
        self.branch_cross = set()
        self.branch_target_bit1 = set()
        self.memory_indices = set()
        self.memory_cross = set()
        self.addresses_by_index = {}
        self.alias_observed = False

    def sample(self, word, pc, before_regs, iss):
        name, rd, rs1, rs2, imm = _decode(word)
        if name is None:
            self.unsupported += 1
            return

        self.executed += 1
        self.opcodes.add(name)
        if name in WRITEBACK_OPS:
            destination = "x0" if rd == 0 else "nonzero"
            self.destinations.add(destination)
            self.writeback_destinations.add((name, destination))
            result = iss.reg(rd)
            if result == 0:
                self.results.add("zero")
            elif result & 0x80000000:
                self.results.add("negative")
            else:
                self.results.add("positive")

        if imm is not None:
            bits = 13 if name == "beq" else 21 if name == "jal" else 12
            self.immediates.add(_immediate_class(imm, bits))

        if name == "beq":
            outcome = (
                "taken" if before_regs[rs1] == before_regs[rs2]
                else "not-taken"
            )
            direction = (
                "zero" if imm == 0
                else "forward" if imm > 0
                else "backward"
            )
            target = (pc + imm) & 0xFFFFFFFF
            self.branch_outcomes.add(outcome)
            self.branch_offsets.add(direction)
            self.branch_cross.add((outcome, direction))
            self.branch_target_bit1.add("set" if target & 0x2 else "clear")

        if name in {"lw", "sw"}:
            address = (before_regs[rs1] + imm) & 0xFFFFFFFF
            index = (address >> 2) % 64
            index_class = (
                "zero" if index == 0
                else "last" if index == 63
                else "interior"
            )
            self.memory_indices.add(index_class)
            self.memory_cross.add((name, index_class))
            previous = self.addresses_by_index.setdefault(index, set())
            if previous and address not in previous:
                self.alias_observed = True
            previous.add(address)

    def report(self):
        expected_ops = {
            "add", "sub", "and", "or", "xor",
            "addi", "andi", "ori", "lw", "sw", "beq", "jal",
        }
        expected_cross = {
            (op, destination)
            for op in WRITEBACK_OPS
            for destination in ("x0", "nonzero")
        }
        expected_memory_cross = {
            (op, index_class)
            for op in ("lw", "sw")
            for index_class in ("zero", "interior", "last")
        }
        expected_branch_cross = {
            (outcome, direction)
            for outcome in ("taken", "not-taken")
            for direction in ("zero", "forward", "backward")
        }

        def bins(hits, expected=None):
            names = ", ".join(sorted(hits)) or "none"
            if expected is None:
                return names
            missing = expected - hits
            return (
                f"{len(hits & expected)}/{len(expected)} [{names}]"
                + (f"; missing: {', '.join(sorted(missing))}" if missing else "")
            )

        def cross_bins(hits, expected):
            names = lambda pairs: ", ".join(
                f"{left}/{right}" for left, right in sorted(pairs)
            ) or "none"
            missing = expected - hits
            return (
                f"{len(hits & expected)}/{len(expected)} "
                f"[{names(hits & expected)}]"
                + (f"; missing: {names(missing)}" if missing else "")
            )

        return "\n".join([
            "Executed functional coverage:",
            f"  checked instructions sampled: {self.executed}",
            f"  unsupported encodings observed: {self.unsupported}",
            f"  opcodes: {bins(self.opcodes, expected_ops)}",
            f"  destination class: {bins(self.destinations, {'x0', 'nonzero'})}",
            f"  writeback x destination: "
            f"{cross_bins(self.writeback_destinations, expected_cross)}",
            f"  result class: {bins(self.results, {'zero', 'positive', 'negative'})}",
            f"  immediate class: "
            f"{bins(self.immediates, {'zero', 'positive', 'negative', 'min', 'max'})}",
            f"  BEQ outcome: {bins(self.branch_outcomes, {'taken', 'not-taken'})}",
            f"  BEQ offset: {bins(self.branch_offsets, {'zero', 'forward', 'backward'})}",
            f"  BEQ outcome x offset: "
            f"{cross_bins(self.branch_cross, expected_branch_cross)}",
            f"  BEQ target bit 1: "
            f"{bins(self.branch_target_bit1, {'set', 'clear'})}",
            f"  memory index class: "
            f"{bins(self.memory_indices, {'zero', 'interior', 'last'})}",
            f"  load/store x index: "
            f"{cross_bins(self.memory_cross, expected_memory_cross)}",
            f"  distinct-address alias observed: "
            f"{'yes' if self.alias_observed else 'no'}",
        ])
