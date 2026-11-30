# Verification plan — Final Project Team 9 — RV32I Track A

**Author:** Justin Gilmore

**Specification:** `capstone/riscv/SPEC.md` (no version identifier is stated)

**Date:** November 23, 2026

> This plan defines what evidence would support sign-off, how that evidence
> will be collected, and which gaps remain. Passing tests or a coverage
> percentage alone do not establish correctness.

## 1. Scope and verification approach

**DUT:** `capstone/riscv/rv32i_core.sv`, a single-cycle core implementing the
12-instruction subset listed in the specification. The instruction/data
memories and top-level wrapper are the fixed simulation harness.

**In scope**

- Correct architectural behavior for `add`, `sub`, `and`, `or`, `xor`, `addi`,
  `andi`, `ori`, `lw`, `sw`, `beq`, and `jal`.
- Register writeback, the `x0` invariant, PC/control-flow behavior, synchronous
  active-low reset of the PC, and data-memory addressing.
- Unsupported encodings acting as NOPs: PC advances by four and architectural
  registers and data memory are unchanged.
- Track A correctness/security experiment: test representative unsupported
  opcodes and unsupported field combinations for unintended architectural
  changes.

**Out of scope**

- Byte/halfword operations and other RV32I instructions as functional
  instructions.
- Unaligned word accesses; the specification limits the contract to aligned
  word accesses.
- Exhaustive testing of all 2^32 instruction words, physical timing, synthesis,
  and behavior outside the stated single-cycle simulation contract.

**Environment and assumptions**

- Use the supplied cocotb testbench and Icarus for local simulation.
  `test_smoke.py` uses the course ISS; the extended tests use the self-contained
  `capstone/riscv/env/rv32i_model.py` so their expected behavior does not
  depend on a course file that Gradescope replaces.
- `program.hex` is loaded into instruction memory at simulation startup. The
  top-level harness has no public run-time load interface. `CoreEnv.load()`
  currently replaces the instruction image and initializes data memory and
  registers through simulator hierarchy handles. This back-door loader is
  convenient for running multiple programs in one simulation, but depends on
  the harness's internal instance and array names; it is setup, not evidence
  that reset initializes those memories or registers.
- The instruction image is limited to the harness's 64 words. Data-memory
  indices follow `(effective_address >> 2) mod 64`.
- The register file is not reset. The smoke test initializes the registers it
  uses through instructions. `CoreEnv.load()` instead back-door initializes
  all registers and data-memory words, and forces `x0` to zero in its reference
  state. Tests using that environment must not treat this setup as reset
  verification.
- Expected state is advanced using the ISS once per executed instruction.
  Comparisons are made after the active clock edge has settled, using the
  top-level register and data-memory debug read ports. The environment holds
  the clock low while it scans these multiplexed ports. PC behavior is checked
  through subsequent instruction effects and control-flow markers; the
  harness does not expose a dedicated architectural PC debug port.

**Testbench architecture**

- **Stimulus/program generation:** directed programs first; then seeded,
  constrained-random programs over legal instruction forms and bounded
  execution.
- **Driver:** steps the clock, controls reset, and uses the documented
  back-door loader to install program and initial state.
- **Monitor:** samples registers and data memory through the top-level debug
  ports at the defined post-edge checkpoint.
- **Scoreboard:** compares the DUT state with the independently expressed ISS
  model and counts comparisons and mismatches. PC progression is checked
  indirectly with control-flow markers because no public PC read port exists.
- **Coverage collector:** `RV32ICoverage` samples successfully checked
  executed behavior in `test_random_programs`, not merely requested generator
  values. Coverage and scoreboard checking are separate responsibilities.

## 2. Feature list

Each feature maps to the Track A contract in `SPEC.md`. Instruction names use
the standard RV32I encodings implemented by the supplied assembler. Any
encoding that is not one of the specified operations is treated as unsupported.

| ID | Required feature | Specification reference | Priority | Verification |
|----|------------------|-------------------------|----------|--------------|
| F1 | `add`: write `rs1 + rs2` to `rd` | Supported instruction subset | H | ISS scoreboard; directed operand cases |
| F2 | `sub`: write `rs1 - rs2` to `rd` | Supported instruction subset | H | ISS scoreboard; directed operand cases |
| F3 | `and`: write `rs1 & rs2` to `rd` | Supported instruction subset | H | ISS scoreboard; directed operand cases |
| F4 | `or`: write `rs1 \| rs2` to `rd` | Supported instruction subset | H | ISS scoreboard; directed operand cases |
| F5 | `xor`: write `rs1 ^ rs2` to `rd` | Supported instruction subset | H | ISS scoreboard; directed operand cases |
| F6 | `addi`: add sign-extended immediate to `rs1` | Supported instruction subset; immediates | H | ISS scoreboard; positive/negative and boundary immediates |
| F7 | `andi`: AND `rs1` with sign-extended immediate | Supported instruction subset; immediates | H | ISS scoreboard; directed bit-pattern cases |
| F8 | `ori`: OR `rs1` with sign-extended immediate | Supported instruction subset; immediates | H | ISS scoreboard; directed bit-pattern cases |
| F9 | `lw`: load a word from the effective address | Supported instruction subset; memory map | H | ISS scoreboard; address and data checks |
| F10 | `sw`: store a word at the effective address | Supported instruction subset; memory map | H | ISS scoreboard; memory checks |
| F11 | `beq`: branch on equality; otherwise advance by four | Supported instruction subset | H | ISS scoreboard; taken/not-taken and target cases |
| F12 | `jal`: jump and write `pc + 4` to `rd` | Supported instruction subset | H | ISS scoreboard; link and target checks |
| F13 | Any unsupported instruction encoding is a NOP | Supported instruction subset | H | Representative encoding classes; state-preservation checks |
| F14 | `x0` reads as zero and ignores writes | Register model | H | Directed writes to `x0`; readback checks |
| F15 | Register writes and non-writeback behavior occur at the specified edge | Register model | H | Edge-aware ISS comparison; sentinel-register checks |
| F16 | Effective addresses and memory indexing follow the stated mapping | Memory map; `lw`/`sw` semantics | H | Directed offsets, indices, and alias cases |
| F17 | While reset is asserted, the next active edge sets PC to zero | Reset | H | Directed reset/restart program |

## 3. Coverage model

Coverage is derived from the contract and sampled from executed behavior. A bin
is included only when it represents a meaningful verification question.
Coverage does not replace ISS comparisons. The directed tests now exercise
several scenarios associated with these bins, but an automated coverage
collector is enabled for the constrained-random test. Directed-test coverage
is not yet aggregated into that report.

| ID | Coverpoint | Planned bins | Why these bins matter |
|----|------------|---------------|-----------------------|
| C1 | Executed instruction | All 12 supported instructions; unsupported major-opcode classes tracked separately | Shows which contract operations and default-NOP cases actually executed |
| C2 | Destination class | `x0`, nonzero register, for instructions that write a destination | Finds write suppression and destination decode errors |
| C3 | Arithmetic/logical result class | Zero, nonzero, and selected sign/bit-boundary results | Exercises result selection and boundary-sensitive behavior without treating every data value as a distinct scenario |
| C4 | Immediate class by format | Zero, positive, negative, and selected representable boundary values | Targets sign extension and immediate reconstruction |
| C5 | BEQ condition and displacement | Equal/not-equal operands; zero/forward/backward displacement and target address bit 1 set/clear, with targets mapping into the loaded image | Distinguishes branch decision from target direction, fall-through, and instruction-memory word indexing |
| C6 | Load/store address class | Word indices 0, interior, and 63; a different full address mapping to an already-used index | Exercises address calculation and modulo aliasing |
| C7 | Reset event | Asserted at start; asserted after execution has begun | Covers reset/restart timing that the smoke test does not stress |

**Required crosses**

| ID | Cross | Targeted failure interaction |
|----|-------|-----------------------------|
| X1 | Writeback instruction × destination class | Incorrect write suppression or unintended write to `x0` |
| X2 | BEQ outcome × displacement direction | Incorrect taken/not-taken selection or target/fall-through calculation |
| X3 | Load/store operation × address class | Different address-generation or memory-indexing defects in loads and stores |

**Applicability and exclusions**

- Destination-class coverage applies only to instructions that write `rd`;
  `sw` and `beq` are not counted as destination writes.
- Immediate bins are sampled only for instruction formats that contain an
  immediate. Min/max values must be representable by that format and satisfy
  the word-alignment contract where applicable.
- Unsupported major opcodes are tested as NOPs. Invalid function-field
  combinations are not currently pass/fail cases: the Gradescope clean-core
  run failed on this test, and the original core decode enables R-type
  writeback based on opcode without rejecting every invalid `funct3`/`funct7`.
  This is a specification-versus-baseline gap, not evidence that those
  encodings are legal.
- No cross is removed from the denominator merely because it is difficult to
  reach. Any structurally inapplicable category is excluded by defining the
  coverpoint's applicable population, with that decision documented here.

## 4. Test matrix

All tests use the ISS for expected architectural state. The environment tests
assert the expected number of per-instruction comparisons; the smoke test uses
its own final-state checks. The current tests are listed separately from
planned coverage expansion below.

| Test | Features / coverage | Kind | Pass criterion |
|------|---------------------|------|----------------|
| `test_smoke` (existing) | F1–F12; intended C1 contribution (not yet instrumented) | Directed bring-up | All expected register and data-memory checks match the ISS; program image matches the test program |
| `test_first_program` (existing) | `add`, `addi`, `sw`, `lw`; per-instruction register/data-memory checks | Directed environment test | Every checkpoint matches the ISS; final stored and loaded values are correct |
| `test_control_flow_markers` (existing) | F11–F12; taken/not-taken branch and JAL visible effects | Directed environment test | Target/fall-through markers, skipped writes, and JAL link value match expectations |
| `test_arithmetic_edges` (existing) | F1–F8, F14–F15; scenarios for C1–C4 and X1 (not yet collected) | Directed | Arithmetic/logical outputs match the ISS for zero, bit-boundary, signed-immediate, and `rd=x0` cases |
| `test_memory_address_boundaries` (existing) | F9–F10, F14–F16; scenarios for C1, C2, C4, C6 and X1/X3 (not yet collected) | Directed | Loads/stores check indices 0, interior, and 63; aliases; aligned immediate boundaries; and 32-bit address wrap |
| `test_branch_signed_and_zero_offsets` (existing) | F11, F15; scenarios for C1/C5 and X2 (not yet collected) | Directed | Taken/not-taken branches with zero, forward, and backward displacements produce expected marker effects, including a target with bit 1 set |
| `test_jal_to_x0` (existing) | F12, F14–F15; destination `x0` case | Directed | JAL reaches its target while discarding its link write to `x0` |
| `test_unsupported_encodings_are_nops` (existing) | F13, F15; unsupported major opcodes | Directed encoding classes | Default-decoded unsupported opcodes advance without register or memory side effects |
| `test_reset_restart` (existing) | F17; reset/restart case | Directed | Assert reset for one active edge while a side-effect-free instruction is current; verify fetch restarts from address zero through program effects |
| `test_random_programs` (existing) | F1–F12, F14–F16; sampled legal-opcode C1, C2–C6, and X1–X3 bins | Seeded constrained-random | A bounded legal program is preflighted with a separate ISS run; every executed checkpoint matches; seed, instruction image, coverage bins, and comparison count are reported |
| SystemVerilog property assertions (implemented; enable with `RV32I_ASSERTIONS`) | F12, F14–F16 | x0 read/storage, JAL link, both BEQ outcomes, LW effective address, and SW address/data | Assertions enabled under Verilator; all 10 Cocotb tests passed with assertions active |

Random stimulus is constrained to supported encodings, initialized registers
and data memory, the 64-word program limit, aligned word accesses, and bounded
control flow ending in a halt. Most generated control transfers are forward;
one controlled backward branch changes a reserved register before falling
through. A separate ISS preflight proves that each generated program reaches
the halt within a bounded number of instructions before the DUT is run.
`RV32I_SEED` selects the seed (default 5703); both the seed and exact
instruction image are logged for reproduction. Directed tests remain
responsible for required corners that random sampling may miss. Reset injection
is covered separately and updates the ISS PC.

## 5. Ambiguities, risks, and decisions

| ID | Ambiguity or risk | Source / evidence | Decision for this plan | Residual risk / status |
|----|-------------------|------------------|------------------------|------------------------|
| R1 | “Everything else” is a broad description of unsupported encodings; the spec does not list every invalid opcode/funct-field combination. | Supported instruction subset; Gradescope clean baseline; original core decode | Treat only canonical encodings of the 12 listed instructions as supported. Test NOP behavior for unsupported major opcodes that reach the default decode. | Invalid function-field combinations are not pass/fail tested because the clean core enables R-type writeback by major opcode; this possible spec violation needs course clarification. The 2^32 encoding space is not exhaustively tested. |
| R2 | Side effects while reset is asserted are not specified beyond the PC reset behavior. | Reset section; RTL has separate register/memory write logic not gated by `rst_n` | Require PC to reset on the active edge. Assert reset for one edge while a side-effect-free instruction is at the current PC, then deassert before the next edge. | Behavior of instruction side effects while reset is low remains unspecified and unverified. |
| R3 | Register-file initial values are undefined by reset; data-memory initial state is not part of the core reset contract. | Reset section; fixed harness implementation | The smoke test initializes values through executed instructions. `CoreEnv.load()` back-door initializes registers and data memory for directed tests. Neither setup is counted as reset verification. | Unwritten registers and memory locations have no functional initial-state guarantee from reset. |
| R4 | Instruction memory is loaded from `program.hex` at time zero; no public run-time load interface is exposed. | `rv32i_imem.sv`, `rv32i_top.sv` | Directed and random environment tests use the documented simulator-hierarchy loader. The random test logs its seed and exact generated image and preflights control flow in the ISS. | The environment depends on internal hierarchy names; a public load port or simulator-independent image-generation flow is not implemented. |
| R5 | The harness has architectural register and data-memory read ports, but no dedicated PC debug port. | `rv32i_top.sv`, observability hooks | Verify PC/control flow with marker instructions, links, skipped side effects, and ISS execution order rather than adding hierarchical peeks. | Direct per-cycle PC comparison is not part of this plan. |
| R6 | The provided assembler and ISS reside in the same Python model package. A shared encoding/modeling error could make generated programs and expected values agree incorrectly. | `lib/models/rv32i_model.py` | Probe programs in the ISS before simulation and retain directed known-answer cases, including hand-reviewed instruction words and architectural outcomes. | Common-mode errors in the supplied model/assembler cannot be ruled out completely. |
| R7 | BEQ/JAL can produce a PC with bit 1 set, while instruction memory indexes by `address >> 2`, discarding that bit. | Memory map; `rv32i_imem.sv` | Follow the specified word-index mapping and include a branch/JAL target with bit 1 set that maps into the loaded image. | This verifies the stated simulator contract, not behavior of a full RV32I implementation with compressed instructions. |

The phrase “and the rest of RV32I” is interpreted together with the explicit
12-instruction table and the statement that everything else is a NOP. The
remaining gap is not which behavior is intended, but the impracticality of
testing every unsupported 32-bit encoding.

## 6. Closure criteria and sign-off evidence

Sign-off is a documented engineering judgment, not a claim that the core is
bug-free.

- **Clean baseline:** submission 452110713 passed all 10 tests on Gradescope's
  trusted clean `rv32i_core.sv`. The full suite also passed locally with
  Icarus on the current RTL and the repository's original clean-core proxy.
- **Gradescope baseline status:** submission 452102666 passed `test_smoke`, but
  its nine `test_final` cases failed at 0.00 ns. The environment used Cocotb's
  newer `unit=` timer keyword; it now uses the older-compatible `units=`
  spelling. The extended tests also use a testbench-owned ISS because
  Gradescope replaces the course model. Submission 452106061 then passed 9/10;
  its remaining failure was the unsupported-encoding test at 141 ns. That test
  included invalid R-type function fields, but the original clean core enables
  R-type writeback by major opcode without rejecting every invalid
  `funct3`/`funct7`. The test now checks unsupported major opcodes that take the
  default NOP decode. Submission 452110713 passed 10/10 on the trusted design.
- **Checking evidence:** zero mismatches; report the number of ISS comparisons
  and assert that it is nonzero and equal to the expected checkpoint count.
- **Functional coverage:** hit every required bin and cross, or classify each
  uncovered item as inapplicable with justification, unreachable with evidence,
  or accepted residual risk. Report numerator, denominator, and any model
  changes; do not use a percentage alone.
- **Mutation:** the released eight-mutant pool was evaluated against isolated
  temporary RTL copies. All 8/8 were found by Cocotb assertion failures:
  `add_becomes_sub`, `and_becomes_or`, `or_becomes_and`, `xor_becomes_and`,
  `beq_polarity`, `jal_link_wrong`, `pc_increment_2`, and
  `load_writeback_addr`. The Gradescope hidden pool found 14/20 mutants (70%),
  meeting its 5% full-credit threshold: standard 8/8, hard 6/8, very hard
  0/4. Six mutants survived (two hard, four very hard); mutant-level rows were
  not yet published, so reachability/observability classification remains
  pending those details. Reported detection speed was 57.2/100, with median
  first failure at 343 ns; the clean run was 13.2 us simulated and 5.9 s wall
  time. Do not equate the threshold pass with exhaustive sign-off.
- **Assertions:** the Cocotb tests use Python `assert` checks for scoreboard
  comparisons and directed outcomes. Separately, `rv32i_core.sv` now has
  SystemVerilog assertions for x0 reads and storage stability, JAL's `pc + 4`
  link, taken and not-taken BEQ PC selection, and LW/SW effective addresses
  (plus SW source data). They are guarded by `RV32I_ASSERTIONS` and were run
  with Verilator using
  `make -B -C capstone/riscv SIM=verilator EXTRA_ARGS="--assert -DRV32I_ASSERTIONS"`.
  The full suite passed 10/10. The directed and random tests exercise the
  asserted JAL, branch, load/store, and x0 cases; Cocotb checks remain separate
  from SVA evidence.
- **Lint:** Verilator 5.051 completed
  `verilator --lint-only -Wall -Wno-fatal --assert -DRV32I_ASSERTIONS --top-module rv32i_top capstone/riscv/rv32i_core.sv capstone/riscv/rv32i_top.sv capstone/riscv/rv32i_imem.sv capstone/riscv/rv32i_dmem.sv`
  with two `UNUSEDSIGNAL` warnings: `addr[31:8,1:0]` in the instruction and
  data memory modules. These bits are intentionally excluded by the
  `addr[7:2]` word-index mapping; low bits are byte offsets under the
  word-aligned contract, and high bits are ignored by the harness. `-Wno-fatal`
  allows lint to complete without hiding the warnings. The unused `mem_read`
  control signal in the core was removed. The standard Icarus regression and
  the assertion-enabled Verilator regression each passed 10/10 tests.
- **Reproducibility:** record simulator, command, random seed(s), test results,
  comparison count, coverage report, and mutation results.
- **Risk closure:** every row in Section 5 has a disposition and residual-risk
  statement in the final report.

**Not verified by this plan:** every possible unsupported instruction word;
byte/halfword and unaligned accesses; undefined initial contents; behavior of
register or memory side effects while reset is asserted; physical timing,
metastability, and synthesis behavior; and any assertion/formal property not
actually run and reported.

**Disclosure:** GitHub Copilot assisted in drafting this verification plan. Reviewed by Justin Gilmore.