# Futoshiki Blitz — candidate comparison and selection

Task: `u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989`,
$2 across top 3, 4 entrants at scan time (very high paid-place share,
objective metric: least net CPU after passing all hidden tests).

Past winners: none available — the final is a blind sealed pack, so no
prior winning entries could be inspected. Strategy was anchored on the
rules text instead: the reference (bitmask candidates, sweep
propagation, MRV branch) spent 1.62 s net CPU over the 10 hidden tests
on the graders, and a separately written queue-driven variant took
0.92 s total including ~0.25 s of null-entry startup (≈0.67 s net).
The goal was to beat the queue-driven variant, not just the reference.

## Stress-set generation

Mirroring the generator described in the rules: random Latin square
(MRV backtracking, shuffled values); inequalities read off between
neighbouring cells with probability p; givens added in random order
until the solution is unique; then clues (givens and inequalities)
removed one at a time in random order, each only if uniqueness is
preserved (minimal-clue puzzles). Uniqueness counted with an
independent counter capped at 2 solutions. Batches covered the hidden
composition: 8×8 many-inequality, 8×8 minimal, 7×7-heavy, mixed
5–8 with a third inequality-free, more-givens/few-inequalities,
extra-clue (not minimized), and a hardest-8 selection. One batch
(20× 8×8, p=0.75) turned out far harder than the hidden files imply
(queue-only solver: 1054 ms for that one file vs the rules' 0.22 s
slowest queue run), so totals are also reported excluding it, and a
second validation set was generated with a fresh seed after tuning.

All timings below: in-process solve only (parse/output excluded),
median of 7–15 repeats, local Python 3.12. Correctness: every variant
checked number-for-number against the 3 public examples and every
generated batch's known solution.

## Round 1 — propagation strength (practice + 5 stress files, 166 puzzles)

| candidate | total | practice | nodes (practice) |
|---|---|---|---|
| A queue-only bitmask + MRV (rules' queue variant) | 1381.5 ms | 18.9 ms | 1736 |
| B A + hidden singles, full unit rescan | 322.1 ms | 11.9 ms | 170 |
| C A + hidden singles, dirty-unit rescan | 239.5 ms | 10.2 ms | 170 |
| D C + naked pairs | 240.7 ms | 10.7 ms | 139 |
| E C + degree tie-break | 213.4 ms | 13.5 ms | 215 |
| F C + descending values | 544.6 ms | 11.3 ms | 215 |

Hidden singles are the big win (~10× fewer nodes); dirty-unit
rescanning keeps the same tree as full rescanning for less work.
Naked pairs cut nodes but not time. Hidden pairs (407 ms), root
probing / singleton consistency (513 ms, nodes collapse but probe cost
dominates) and 2-value-cell probing were all measured and rejected.

## Round 2 — branching and value order (13 files, 318 puzzles)

| candidate | total | excl. over-hard file |
|---|---|---|
| C2 dirty hidden singles, MRV-first, ascending | 304.4 ms | 147.7 ms |
| E2 degree tie-break | 272.2 ms | 133.5 ms |
| H dom/wdeg branching | 289.2 ms | 127.2 ms |
| P dom/wdeg + inequality-direction value order | 257.5 ms | 130.4 ms |
| P + naked pairs | 274.7 ms | 138.4 ms |
| P + binary branching | 240.5 ms | 134.1 ms |
| P + restarts (budget 80, doubling) | 195.7 ms | 126.0 ms |
| P + restarts (budget 35) | 174.3 ms | 133.6 ms |

## Round 3 — fresh-seed validation (6 files, 155 puzzles, untuned)

| candidate | total | nodes |
|---|---|---|
| C2 MRV-first | 91.0 ms | 1746 |
| E2 degree tie-break | 88.6 ms | 1536 |
| H dom/wdeg | 79.8 ms | 1186 |
| **P dom/wdeg + direction values** | **70.5 ms** | **984** |
| P + restarts budget 35 / 50 | 81.2 / 87.2 ms | 1188 / 1331 |
| P + restarts budget 80 / 120 | 70.7 / 70.7 ms | 978 / 984 |
| P + binary branching | 75.2 ms | 1084 |

## Selection

Final = P (queue-driven bitmask propagation + dirty-unit hidden
singles + dom/wdeg branching + inequality-direction value order) plus
restarts at node budget 100 doubling. On the validation set the
restart is neutral at that budget (80 and 120 both ≈70.7 ms vs
70.5 ms without), but on the over-hard batch it roughly halves the
file time (127.8 → ~65–70 ms at budgets 50–80), which is cheap
insurance against a heavy-tailed hidden file — the one failure mode
that could cost the 1.9 s per-file cap or dominate net CPU. Smaller
budgets (35/50) measurably hurt ordinary files and were rejected;
binary branching helped only the over-hard batch and hurt validation.

Micro-optimizations in the final code beyond the bench variants:
per-size cached peers/units/dirty masks, reciprocal weights
(multiplication instead of division in branch scoring), rev-flag
precomputation, single `map(int, data.split())` parse, table-driven
popcount/min/max, single-join output, explicit 0644 output mode.

## Verification of the final main.py

- Public examples ex1/ex2/practice: byte-identical to reference outputs.
- All 18 generated stress batches (442 puzzles): output byte-identical
  to the known solutions; worst single puzzle 130.6 ms (in the
  deliberately over-hard batch), mean 0.95 ms — large margin under the
  1.9 s per-file cap.
- Two consecutive runs byte-identical; output file mode 0644.
- End-to-end wall (subprocess, `python3 -P -s`, median): null program
  26.1 ms, ex1 30.7 ms, ex2 33.4 ms, practice 46.5 ms — i.e. ≈20 ms net
  on the practice file locally, against the reference's ≤0.24 s wall
  on public examples on the graders.

## Expected performance (discounted anchor)

Versus the rules' queue-driven variant, the final solver is ~1.3×
faster on validation batches (91.0 → 70.5 ms vs the MRV-first dirty
variant, which itself is already faster than plain queue-only:
practice 18.9 → 10.2 ms) and ~2× faster where search dominates.
Anchoring on the queue variant's ≈0.67 s net hidden CPU and
discounting for distribution mismatch, expected hidden net CPU is
roughly 0.3–0.45 s, vs the reference's 1.62 s. With 4 entrants at scan
time and 3 paid places, that should contend for a paid place; the main
risk is another entrant with an equally strong propagation/branching
combination, where the margin would come down to constant factors.
