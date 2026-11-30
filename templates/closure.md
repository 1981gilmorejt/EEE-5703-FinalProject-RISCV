# Coverage closure — RV32I Track A · Justin Gilmore

> Coverage records what was exercised and checked; it does not prove that the
> model, checker, or DUT is correct.

## 1. The number

`RV32ICoverage` reports coverage for the seeded random test only. It samples
after each instruction checkpoint has passed the ISS scoreboard.

| Reported point or cross | Hit / total |
|---|---:|
| Supported opcodes | 12 / 12 |
| Destination class | 2 / 2 |
| Writeback instruction × destination | 20 / 20 |
| Result class | 3 / 3 |
| Immediate class | 5 / 5 |
| BEQ outcome | 2 / 2 |
| BEQ displacement direction | 3 / 3 |
| BEQ outcome × displacement | 6 / 6 |
| BEQ target address bit 1 | 2 / 2 |
| Memory index class | 3 / 3 |
| Load/store × memory index | 6 / 6 |
| Distinct-address alias | observed |

This is 8/8 reported single coverpoints and 3/3 crosses closed (64 listed
bins hit, plus the alias condition). The random program used seed `5703`; its
ISS preflight and DUT run both reached the terminal halt after 54 instructions.
All 54 executed checkpoints matched.

The plan's reset event (C7) is exercised by `test_reset_restart`, but reset
coverage is not included in the random collector. Directed-test coverage is
also not aggregated into this report. Therefore this is closure of the
collector's configured random bins, not closure of every plan item.

**How to reproduce:**

```bash
RV32I_SEED=5703 make -B -C capstone/riscv SIM=icarus
```

## 2. Convergence argument

Only the default seeded run's final report was captured; no coverage-versus-
vectors curve or separate soak-after-closure count was recorded. The 54-step
program deliberately includes each supported operation and the targeted
crosses, then shuffles instruction chunks for varied state interactions. It is
not evidence that an unconstrained random process would converge at the same
rate.

| Late/targeted bin | Why it can be missed | How the generator reaches it |
|---|---|---|
| BEQ outcome × direction | Branch direction and equality must coincide | Controlled equal/unequal source values with forward, backward, and zero offsets |
| Target bit 1 set | Normal instruction alignment can hide this harness behavior | A branch target with bit 1 set is directed into the loaded image |
| Load/store × final memory index | Address wrap and index selection interact | Reserved bases and signed offsets target indices 0, interior, and 63 |
| Distinct-address alias | Different byte addresses must map to one word slot | Generator uses selected bases/offsets that collide under `(addr >> 2) mod 64` |
| Writeback × `x0` | Each writeback operation needs both destination classes | Generator explicitly emits destinations `x0` and nonzero registers |

The run ended at the terminal halt after all 54 checked steps. It did not
continue for a separate soak period after coverage closure, so late corruption
outside those executed steps remains possible.

## 3. Bin justification

No coverage bins are marked `illegal` or `ignore`. Unsupported major opcodes
are tested separately as NOPs. Invalid function-field combinations are not
pass/fail tested: the Gradescope trusted clean core failed the earlier test
that required invalid R-type fields to be NOPs. The original core decode
enables R-type writeback by major opcode without rejecting every invalid
`funct3`/`funct7`; this is recorded as a specification-versus-baseline risk in
`vplan.md`, not treated as evidence that those encodings are legal.

## 4. What the crosses target

- **Writeback instruction × destination class:** catches operation-specific
  write suppression or unintended writes to `x0`. It would not by itself
  catch a wrong ALU result that is consistently accepted by the ISS model.
- **BEQ outcome × displacement direction:** distinguishes branch condition
  selection from target/fall-through calculation. It does not directly sample
  the internal PC; marker effects and ISS order provide indirect observation.
- **Load/store × memory index:** exercises operation-specific address and
  memory-index behavior. It does not establish physical memory timing or
  behavior outside the 64-word harness map.

## 5. Coverage versus correctness: blind spots

1. The collector reports only the random test; directed coverage is not
   aggregated, and reset coverage is a separate directed check.
2. The monitor samples architectural state after each active edge. A transient
   glitch that settles before the checkpoint may not be observed.
3. There is no public PC read port, so the scoreboard checks control flow by
   markers and instruction effects rather than a direct per-cycle PC compare.
4. The ISS and encoders are testbench code, not an independently verified
   formal model. A shared misunderstanding of the contract remains possible.
5. Invalid R-type function-field encodings are not checked against the
   required-NOP interpretation because that conflicts with the trusted clean
   baseline behavior observed by Gradescope.

## 6. Correlation with mutation

| Pool | Found / total | Result |
|---|---:|---|
| Released practice pool | 8 / 8 | All detected |
| Hidden standard | 8 / 8 | All detected |
| Hidden hard | 6 / 8 | Two survived |
| Hidden very hard | 0 / 4 | Four survived |
| Hidden total | 14 / 20 | 70%; above the 5% full-credit threshold |

The hidden result is from Gradescope submission 452110713, which also passed
all 10 tests on the trusted clean core. Individual survivor rows were not yet
published. Until they are available, it is not possible to determine whether
each survivor is a reachability, observability, or checking gap. Coverage
closure alone does not explain the six survivors.

**Efficiency (reported, not graded):** detection speed 57.2/100; median first
failure 343 ns; clean run 13.2 us simulated and 5.9 s wall time.
