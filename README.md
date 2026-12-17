# futoshiki-blitz

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/canvascn00-crypto/futoshiki-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/canvascn00-crypto/futoshiki-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Fastest Futoshiki solver: fills each N×N grid (4 ≤ N ≤ 8) with 1..N once
per row and column, honouring the givens and every inequality clue, in
the least total CPU time. Deterministic, standard library only.

## Run it

```sh
python3 main.py
```

Reads the batch from the single file in `/input/<id>.in` and writes the
solved grids to `/output/<id>.out` (Python 3.13). For local checks,
`python3 main.py in.txt out.txt` uses those paths instead, and with no
`/input` directory it reads stdin and writes stdout.

## How it is fast

- Candidate sets are bitmasks; propagation is queue-driven. A singleton
  leaves its row and column, and each inequality trims the other cell's
  bound (the smaller cell below the larger cell's maximum, and vice
  versa). A shrunk cell is only re-queued when it became a singleton or
  its min/max changed — the only ways it can force anything else.
- Hidden singles: a value that fits in only one cell of a row/column is
  placed there. Only units dirtied by a shrink are rescanned, and the
  scan itself is two bitmask ORs per unit. This cuts the search tree by
  roughly an order of magnitude on minimal-clue puzzles.
- Branching picks the cell minimizing domain size over learned weighted
  degree (dom/wdeg): cells involved in contradictions gain weight, so
  search focuses where the puzzle is actually hard. Values are tried in
  the direction of the cell's inequalities (large first for a cell that
  must exceed its neighbours).
- Restarts at a doubling node budget (weights persist) keep one bad
  early guess from dominating a file's CPU time.
- Fast paths throughout: one `map(int, data.split())` parse, per-size
  cached peer/unit structures, table lookups for popcount/min/max, and
  single-join output.
