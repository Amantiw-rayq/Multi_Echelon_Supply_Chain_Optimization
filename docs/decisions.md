# Decision log

Decisions made by the project owner. Parameter values and data assumptions are in `assumptions.md`. The deck's original equations are in `deck_formulation.md`.

**Status:** the rulings below are accepted in principle. Their exact equations will be written in the frozen specification (`specification.md`, not yet written), which the owner reviews before any model is built.

## Formulation rulings

| ID | Problem in the deck | Ruling | Changes the deck's model? |
|---|---|---|---|
| A1 | A hard fill-rate limit can make a scenario infeasible, despite the notes saying lost sales keep every scenario feasible | Keep the target, but make it a soft penalty in the stochastic layers | **Yes** |
| A2 | With q fixed in stage 1, a scheduled changeover needs hours that don't exist during an outage | Changeovers adjust within each scenario instead of being fixed in stage 1 | **Yes** |
| A3 | Capacity is `GΣσ + o` and never uses ω, so ω = ρσ at any optimum | Tie capacity to workers, since the plan treats workers per shift as a real decision | **Yes** |
| A4 | `o ≤ Ō` allows overtime with no shift open | Allow overtime only on open shifts | Yes |
| A5 | Changeover cycles can satisfy the flow constraints without leaving the carried-over family | No action: this can't happen with 2 families. It would need revisiting with 3 or more | No |
| A6 | No `u ≤ D`, so unmet demand can create free stock | Add `u ≤ D` | Yes |
| A7 | Slide 3 and the plan have stock at plants and DCs only; slide 4 has stock at every node | Allow market stock, because arrivals can exceed realized demand and a rolling plan would otherwise be infeasible. **Goes against slide 3 and the plan, so it's logged as a deviation** | Yes |
| A8 | "Backlog or lost sales" | Lost sales, matching slide 4 | No |
| A9, A10 | `H_pt`, `GΣσ` and C × demand define capacity in competing ways | Apply both limits: C sets line availability through `H`, and shifts staff it | Yes |
| A11 | Layer 1 isn't written out | Capacity from `H` plus capped overtime, with per-unit transport only | Defines it |
| A12 | Recourse sees later demand in the same scenario | Keep two-stage, report its cost as optimistic, and test plans out of sample | No |

A1, A2 and A3 change the deck's model the most. The instructor may need to be told about them; the owner has not yet confirmed this.

## Method rulings

| Topic | Ruling |
|---|---|
| Fleet sensitivity | Use LP re-solves where they apply, and MILP re-solves with a changed `N̄` for fleet size, because with trips fixed the fleet limit gives no useful dual |
| Stochastic fallback step 2 | "Simplify the scenario tree" means merging similar scenarios. The model stays two-stage, where nonanticipativity means one stage 1 plan shared across scenarios |
| Citations | Gruson et al. (2018) is primary, credited with Eq. (35) and the C values. Trigeiro et al. (1989) is cited for the concept only. See `references.md` |
| Forecast trend | No trend term: it failed a pass rule fixed in advance on training data. See `assumptions.md`, finding 3 |
| Layer 4 changeovers | If few appear at C = 1.75, report that as a finding and add C = 1.5 as the comparison |
| Workload and roles | 10–15 hours a week is total project effort. The owner decides modelling, mathematical review and interpretation. Claude assists with implementation, data, code, testing and documentation, and makes no independent modelling decisions |
| Demand source | M5 history, with documented forecast-error scenarios. Other operational parameters are synthetic and documented |

## Layer 1 decisions needed

See `lp_formulation.md`. These decisions are applied in the current LP.

**Decided by the owner:**

| Topic | Decision |
|---|---|
| Transport cost | Add truck cost per case (trip cost ÷ truck capacity). Revises ruling A11's per-unit-only transport |
| Market stock | Markets may hold stock, with `u ≤ D` |
| Overtime | Paid overtime is allowed, up to the cap |
| Dock limits | Included. The limits are a project assumption (2 × mean daily flow) |
| Day 1 supply | Option B: opening market stock, replacing the provisional opening pipeline |
| Ending stock | Required at DCs and markets on day 21, to prepare for day 22. DC stock alone can't reach a market by day 22 |
| Daily market stock | No daily requirement. Markets may hold stock when it's worthwhile |
| Defaults Q7–Q13 | Kept: point forecast, C = 1.75, published costs with the realistic preset as a comparison, free in-transit holding, no shipments arriving after day 21, same-day use of goods, and fill rate per market over 21 days |
| Documents | Assumption register with a validation reason for every assumption, and a separate Excel model |

## Layer 2

Task 3 said to use the validated LP, which was taken as sign-off on the Layer 1 base case. Results are in `duality.md`.

## Layer 3

| Topic | Decision |
|---|---|
| TORA or MATLAB | The owner says the course requires neither, and suggested MATLAB. So this check is optional, not a course requirement |
| MATLAB method | The Optimization Toolbox isn't installed, so `linprog` isn't available. The benchmark uses a separate revised simplex written in MATLAB, and uses `linprog` automatically if the toolbox is installed later |
| Instance size | Left to Claude: 1 plant, 1 DC, 2 markets, 1 family, 6 days |

## Still open

- Start and submission dates: TBD.
- Course requirements to confirm against actual course documents: revised simplex, HiGHS benchmark and interior-point library benchmark. TORA and MATLAB are settled: not required.
- Whether the instructor needs to be told about A1, A2 and A3.
- Whether slide 6's "Trigeiro-style" and the slide numbering should be corrected in the deck.
- New parameters the rulings will need, to be defined in the specification: how workers convert to capacity (A3) and the fill-rate penalty (A1).
