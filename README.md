# EEE 4701 / EEE 5703 Final Project -- RV32I Core Track

Cocotb verification environment for the Track A RV32I core, with the
sign-off documents for the final project. Author: Justin Gilmore.

## Status

| Item | Result |
|---|---|
| Clean-core baseline (Gradescope, trusted RTL) | 10/10 tests pass |
| Released mutant pool (local) | 8/8 found |
| Hidden mutant pool (Gradescope) | 14/20 found (70%): standard 8/8, hard 6/8, very hard 0/4 |
| Random-test functional coverage | 8/8 coverpoints, 3/3 crosses (seed 5703) |

Six hidden mutants survived. Their individual rows were not yet published, so
the survivor analysis in `templates/FINDINGS.md` is pending.

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cd capstone/riscv
export PYTHONPATH="../../lib"
make -s SIM=icarus
```

From the repository root, the same smoke test can run with:

```bash
export PYTHONPATH="$PWD/lib"
make -s -C capstone/riscv SIM=icarus
```

## Contents

- `capstone/riscv/`: Track A DUT, specification, released mutant pool, and
  cocotb Makefile.
  - `test_smoke.py`: course-provided smoke test.
  - `test_final.py`: directed tests and the seeded constrained-random test.
  - `env/core_env.py`: driver, monitor, and scoreboard.
  - `env/coverage.py`: functional coverage collector.
  - `env/rv32i_model.py`: testbench-owned instruction-set model. Gradescope
    replaces `lib/models/rv32i_model.py`, so the extended tests do not use it.
  - `rv32i_core.sv`: DUT, with optional SystemVerilog assertions under
    `RV32I_ASSERTIONS`.
- `lib/models/rv32i_model.py`: course RV32I instruction-set simulator.
- `templates/`: completed deliverables.
  - `vplan.md`: verification plan.
  - `closure.md`: coverage closure.
  - `FINDINGS.md`: mutation results and survivors.
  - `CONTRIBUTIONS.md`: team contributions and AI-assistance disclosure.
- `REPORT.pdf`: sign-off report.
- `docs/REFERENCE_NOTES.md`: Track A and verification-strategy reference.

## Reproducing results

```bash
# Full regression (directed + random, default seed 5703)
make -B -C capstone/riscv SIM=icarus

# A different random seed
RV32I_SEED=8675309 make -B -C capstone/riscv SIM=icarus

# Verilator with SystemVerilog assertions enabled
make -B -C capstone/riscv SIM=verilator EXTRA_ARGS="--assert -DRV32I_ASSERTIONS"
```

The random test logs its seed and exact instruction image so a failure can be
replayed.

## Known limitations

- The six surviving hidden mutants have not been analyzed individually.
- Invalid R-type `funct3`/`funct7` encodings are not tested as NOPs: the trusted
  clean core enables R-type writeback by major opcode. This is an unresolved
  spec-versus-baseline question.
- The harness has no public PC port, so control flow is checked indirectly.
- Coverage is collected for the random test only; directed tests are not
  aggregated.
- Program and state loading use simulator hierarchy handles.

## AI assistance

VS Code Copilot assisted with implementation, debugging, and documentation.
Justin Gilmore reviewed and verified the work; see `templates/CONTRIBUTIONS.md`.
