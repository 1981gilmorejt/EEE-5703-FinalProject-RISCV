# FINDINGS — RV32I Track A · Justin Gilmore

The mutation score measures whether this suite detects the sampled faults. It
does not establish that the core is correct or that all fault classes are
covered.

## Score

| Pool | Found | Total | Result |
|---|---:|---:|---:|
| Released practice pool | 8 | 8 | 100% |
| Gradescope hidden pool | 14 | 20 | 70% |
| Hidden pool: standard | 8 | 8 | 100% |
| Hidden pool: hard | 6 | 8 | 75% |
| Hidden pool: very hard | 0 | 4 | 0% |

The hidden score meets Gradescope's stated full-credit threshold of 5%.
Submission 452110713 passed all 10 tests on the trusted clean core before
mutation scoring.

**Validation command (clean local regression):**

```bash
make -B -C capstone/riscv SIM=icarus
```

The released-pool run used isolated temporary copies produced from
`capstone/riscv/mutants_released.yaml`; that temporary runner was removed after
the run. The hidden-pool result and efficiency figures are from Gradescope
submission 452110713, not a local reproduction.

## Survivors

Gradescope reported six survivors but had not published their individual rows
when this file was written. Their IDs, code changes, and per-test failures are
therefore not available for a sound reachability-versus-observability
classification.

| Difficulty | Survivors | Reachability / observability analysis |
|---|---:|---|
| Standard | 0 of 8 | None reported |
| Hard | 2 of 8 | Pending per-mutant rows |
| Very hard | 4 of 4 | Pending per-mutant rows |

Update this section when Gradescope publishes the mutant-level results. Do not
infer fault type from difficulty alone.

## What changed, and what it bought

| Change | Baseline result | Mutation evidence |
|---|---|---|
| Use Cocotb-compatible `units=` timers and a testbench-owned reference model | Improved from 1/10 to 9/10 tests across the first two submissions | Enabled the expanded suite to run on the grader |
| Restrict the unsupported-encoding pass/fail test to unsupported major opcodes | Clean baseline improved from 9/10 to 10/10 | Final hidden score: 14/20; mutant-level attribution is pending |
| Add directed and seeded constrained-random checks with ISS comparisons | Final clean baseline remains 10/10 | Released pool: 8/8; hidden pool: 14/20 |

The unsupported-field test was narrowed because the trusted baseline enables
R-type writeback by major opcode even for invalid function fields. That
specification-versus-baseline gap remains a finding, not a claim that those
encodings are legal.

## Residual risk

1. Six hidden mutants survived: two hard and four very hard. Without their
   individual rows, it is not yet possible to say whether each needs more
   stimulus, better observability, or a stronger checker.
2. Invalid R-type function-field encodings are not required pass/fail cases in
   the suite because the trusted clean baseline does not decode them as NOPs.
   The course specification and trusted implementation need clarification.
3. Coverage is collected for the constrained-random run; directed-test coverage
   is not aggregated, and the monitor does not directly observe PC every
   cycle.

**Efficiency (reported, not graded):** detection speed 57.2/100; median time to
first failure 343 ns; clean run 13.2 us simulated and 5.9 s wall time.

**Next:** review the six mutant-level rows when published and add narrowly
targeted checks only if they can pass the trusted clean baseline.
