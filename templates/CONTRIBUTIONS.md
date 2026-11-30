# Contributions — Team 9 · RV32I Track A

**Member:** Justin Gilmore (NID 5426785)

**Repository:** 1981gilmorejt/EEE-5703-FinalProject-RISCV

**Track:** RV32I core

**Last updated:** 2026-11-29 · **through milestone:** M4

Justin is the sole human team member reported. His contribution share is
therefore 100%. VS Code Copilot was used as an AI assistant; it is not listed
as a team member or assigned a human contribution percentage.

## M1 — Week 11: Bring-up

| Member | What they owned | Evidence | Approx. share |
|---|---|---|---:|
| Justin Gilmore | Smoke-test bring-up and review of the initial test flow | `capstone/riscv/test_smoke.py`; commit `72c8ee9` | 100% |

**Shared or paired work:** VS Code Copilot assisted with code and explanation;
Justin reviewed and ran the test flow.

**What slipped, and who picked it up:** No milestone-specific slip was reported.

## M2 — Week 12: Verification plan

| Member | What they owned | Evidence | Approx. share |
|---|---|---|---:|
| Justin Gilmore | Verification-plan revisions and the decisions about checking and observability | `templates/vplan.md`; commit `b8cab70` | 100% |

**Shared or paired work:** VS Code Copilot assisted with drafting and technical
discussion; Justin reviewed the plan.

**What slipped, and who picked it up:** No milestone-specific slip was reported.

**Changes to the division of labor since M1, and why:** No change; Justin was
the only human team member.

## M3 — Week 13: Verification environment

| Member | What they owned | Evidence | Approx. share |
|---|---|---|---:|
| Justin Gilmore | Driver/monitor/scoreboard environment, directed and seeded-random tests, coverage, assertions, and local validation | `capstone/riscv/env/core_env.py`, `capstone/riscv/env/coverage.py`, `capstone/riscv/test_final.py`, `capstone/riscv/rv32i_core.sv`; commit `994f859` | 100% |

**Shared or paired work:** VS Code Copilot assisted with implementation,
debugging, and documentation; Justin reviewed changes and ran the regressions.

**What slipped, and who picked it up:** The first test environment's Cocotb
timer keyword and course-model dependency caused Gradescope compatibility
failures; Justin corrected them in M4 with AI assistance.

**Changes to the division of labor since M2, and why:** No change; Justin was
the only human team member.

## M4 — Week 14: Mutation and sign-off evidence

| Member | What they owned | Evidence | Approx. share |
|---|---|---|---:|
| Justin Gilmore | Gradescope submission and iteration, clean-baseline repair, mutant-score review, and final evidence updates | `templates/vplan.md`, `templates/FINDINGS.md`, `templates/closure.md`; commits `acf505a`, `5bbeaef`; Gradescope submission `452110713` | 100% |

**Shared or paired work:** VS Code Copilot assisted with debugging and report
drafting; Justin verified the test changes with local runs and the Gradescope
result.

**What slipped, and who picked it up:** The hidden pool has six survivors. The
per-mutant rows were not yet published, so their individual reachability and
observability analysis remains pending.

No `m4` tag was present in the inspected local repository; the cited commits
and Gradescope submission are the available sign-off evidence.

## Whole-project summary

| Member | Principal contributions | Overall share |
|---|---|---:|
| Justin Gilmore | Owned the RV32I verification work, reviewed AI-assisted code and documents, ran local regressions, and managed the Gradescope submissions | 100% |

**Three things to defend in an interview:**

1. The ISS scoreboard checks architectural state after each executed
   instruction in the environment tests.
2. The seeded random test logs its seed and image, preflights control flow in
   the ISS, and reports executed functional coverage.
3. The final Gradescope submission passed the clean baseline and found 14/20
   hidden mutants; the six survivors are disclosed rather than overstated.

## Non-code contributions

| Member | Contribution | Evidence |
|---|---|---|
| Justin Gilmore | Reviewed project requirements, interpreted the Gradescope results, and evaluated verification-plan tradeoffs | `templates/vplan.md`, `templates/FINDINGS.md`, Gradescope submission `452110713` |

## AI assistance

| Where | Used for | Verified by | Verification evidence |
|---|---|---|---|
| Verification environment, testbench, RTL assertion work, and project documents | VS Code Copilot assisted with implementation, debugging, explanations, and drafting | Justin Gilmore | Local Icarus and Verilator runs; Gradescope clean-baseline result and hidden-pool result |

## Attestation

This contribution record was assembled retrospectively from the repository
history and the member-provided information on 2026-11-29; it was not updated
at each milestone.

- [X] Justin has checked every claim against the repository and Gradescope
  evidence.
- [ ] Updated at every milestone rather than reconstructed later.
- [X] Justin has reviewed and approved this final wording.
- [ ] The individual confidential peer evaluation has been submitted outside
  this repository, if required for a one-member team.
