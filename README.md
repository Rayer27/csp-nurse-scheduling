# CSP Nurse Scheduling

A **constraint-satisfaction** solver for nurse rostering, then an **optimization** layer
on top of it. Built for an AI course by **Vraj Nasit** and **Pushkar Vikrant Deshmukh**.

The problem: assign each nurse a shift per day — Morning, Afternoon, Evening, Rest, or
suB (surgical) — so that every day meets its coverage (at least `m`/`a`/`e` nurses per
shift), surgical days have a surgical nurse on a surgical shift, nobody exceeds the
maximum consecutive-shift limit, and pre-booked leave is respected.

## Part A — Backtracking CSP solver (`part_a.py`)

A textbook CSP solver, built from the standard components:

- **Backtracking search** (DFS) assigning one nurse per day at a time, abandoning any
  partial roster that violates a constraint.
- **MRV** (minimum-remaining-values) to pick which nurse to assign next — the one with the
  fewest legal shifts left.
- **Forward checking** — after each assignment, look ahead and prune branches that can no
  longer meet coverage or the surgical-day requirement.
- **LCV-style value ordering** (`order_values`) — try shifts that fill still-missing
  coverage first, and push Rest later.
- **Progressive domains** — instead of giving every nurse the full `{M,A,E,R,B}`, build the
  domain from the situation (just `R` on a leave day; `B` only for a surgical nurse on a
  surgical day), which shrinks the search space.
- **Consistency checking** — hard constraints on neighbours and per-nurse workload
  (max consecutive shifts), with state restored on backtrack.

## Part B — CSP + local search (`part_b.py`)

Part B keeps the hard constraints but also **improves** the roster:

- It first runs the Part A backtracking search to get a **feasible** roster, so local
  search starts from a valid schedule rather than a random one.
- **Stochastic hill-climbing local search:** each iteration picks a random day and two
  nurses, swaps their shifts, and keeps the swap only if the roster stays valid and the
  cost (how evenly shifts are spread) improves.
- A **2% chance of accepting a worse valid swap** lets it escape local optima.
- The iteration budget scales with the input parameter `T` (`max(20000, T·5000)`).

See [`report.txt`](report.txt) for the full reasoning.

## Files

| File | What it is |
|---|---|
| `part_a.py` | Backtracking CSP solver (MRV, forward checking, LCV, consistency) |
| `part_b.py` | Feasible CSP solution + stochastic hill-climbing local search |
| `report.txt` | Design write-up for both parts |

## Running it

Both read the problem instance as CSV (see `parse_input`) and print a roster. Run with:

```bash
python3 part_a.py < instance.csv
python3 part_b.py < instance.csv
```

(Exact input format and invocation follow the assignment handout.)

## License

MIT, see [`LICENSE`](LICENSE).
