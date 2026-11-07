# Layer 4: lot-sizing MILP with setups and sequence-dependent changeovers

**In plain words:** the LP lets a line switch families for free, any number of times a day. This layer takes that away. Layer 4a charges a fee each day a family is made. Layer 4b tracks what each line is set up for, and charges cost and line hours to switch, with different amounts in each direction.

**Everything in the LP stays.** The code builds the validated LP first and adds to it, and tests confirm every LP row is still there, unchanged except for the line-hours row, which gains the lost hours.

- **Results:** `results/milp/` (start with `summary.md`)
- **Code:** `src/northstar/milp/`, run with `run_milp.py`
- **Tests:** `tests/test_milp.py`
- **Deck source:** slide 4 in `deck_formulation.md`

**Main result:** under the published costs, the optimal plan has **no changeovers at all**, yet it costs **10.0% more** than the LP. Each plant stays on one family all horizon, and the network pays for that in transport. Changeovers appear only when they're much cheaper. This depends on assumptions R8–R10, which have no outside evidence (section 12).

| Base case, C = 1.75 | Total cost (CU) | Above LP | Setups or changeovers |
|---|---:|---:|---:|
| Continuous LP | 534,722 | | None charged |
| 4a: setup indicators | 707,380 | +32.3% | 27 setups |
| 4b: sequence-dependent changeovers | 588,336 | +10.0% | 0 changeovers |

## 1. Decisions for you to review

The task and deck settle most of this model. These are the points they leave open. Each is a default I chose so the work could run; **all are yours to overrule**, and each is a one-line change.

| # | Question | Default used | Why | Alternative |
|---|---|---|---|---|
| D1 | Does a 4a setup take line hours? | No, cost only | `data_dictionary.md` gives `setup_cost` "for Layer 4a" and no setup time. This is also the clean contrast with 4b | Charge the mean changeover time. Run as a sensitivity (section 11) |
| D2 | Does 4a have carry-over? | No: every production day pays again | The deck's 4a is "one setup indicator z", and the task asks for a contrast with the full model | A carry-over variable, which is close to 4b |
| D3 | Does 4b also pay `setup_cost`? | No, only changeover cost | Slide 4's objective has only `c^chg q` | Add a setup charge when a family runs |
| D4 | Must the line end in a given state on day 21? | No, it's free | The deck doesn't set one | Require return to the initial state. Free favours the plan slightly |
| D5 | Can a line switch and switch back in one day? | Yes, paying both ways | Slide 4's equations allow it, and it's physically possible | Forbid it with `q_fg + q_gf ≤ 1` |
| D6 | Can overtime cover changeover time? | Yes | Slide 4's line-hours row allows it | Limit changeovers to regular hours |
| D7 | Is there one line per plant? | Yes | `production_params` has one line-hours figure per plant, and slide 4 has no line index | Would need new data |

R8, R9 and R10 (changeover times, costs and starting setups) are **Provisional** assumptions with no outside evidence, rated level E or D in `assumptions.md`. The results below depend on them.

## 2. Two formulations, side by side

| | **4a: simple setup indicator** | **4b: sequence-dependent changeovers** |
|---|---|---|
| Question it answers | "Is this family made today?" | "What is the line on, and did it switch?" |
| Binary variables | `z_pft` | `w_pft`, `q_pfgt` |
| Memory of yesterday | None | Yes: the state carries over |
| Making the same family again tomorrow | Pays again | Free |
| Cost depends on | Family only | Direction of the switch |
| Initial setup | Has no effect | Fixes day 1's state, and can cost a changeover |
| Line hours lost | None (D1) | Direction-dependent |
| Both families on one day | Two separate setups, no order | Needs a changeover, in a definite order |
| Data used | `setup_cost` | `changeover_hours`, `changeover_cost`, `initial_setup` |

**The two aren't nested,** so neither is a relaxation of the other. 4a charges every production day, so it can cost more than 4b. Only `LP ≤ 4a` and `LP ≤ 4b` must hold. **So the gap between 4a and 4b isn't "the cost of sequence dependence".** It reflects two different charging rules.

## 3. Sets, parameters and variables

Everything from the LP (`lp_formulation.md`, sections 1–3) still applies. New items:

**Sets.** `f, g ∈ F` families, with exactly 2 (ruling A5). `t ∈ T = {1, …, 21}`. `T⁺ = {1, …, 22}`, where day 22 is the state left after the horizon.

**Parameters**

| Symbol | Meaning | Unit | Source |
|---|---|---|---|
| `S_pf` | Setup cost (4a) | CU per setup | `production_params.setup_cost` (R3) |
| `Δ_pfg` | Changeover time, `f` to `g` | line hours | `changeover.changeover_hours` (R8) |
| `c^chg_pfg` | Changeover cost, `f` to `g` | CU per changeover | `changeover.changeover_cost` (R9) |
| `w⁰_pf` | 1 if the line starts day 1 on `f` | 0/1 | `production_params.initial_setup` (R10) |
| `M_pft`, `M'_pgft` | Production upper bounds | cases | Computed: section 6 |

**Values, base data**

| Plant | `S` F1 | `S` F2 | F1 → F2 hours | F1 → F2 cost | F2 → F1 hours | F2 → F1 cost | Starts on |
|---|---:|---:|---:|---:|---:|---:|---|
| P1 | 5,629.90 | 1,629.70 | 1.50 | 1,086.47 | 3.00 | 7,506.53 | F1 |
| P2 | 6,133.80 | 1,728.80 | 1.65 | 1,152.53 | 3.30 | 8,178.40 | F2 |

**Variables added.** All binary.

| Symbol | Python | Meaning | Exists for | Count |
|---|---|---|---|---:|
| `z_pft` | `setup` | 4a: family `f` may run at plant `p` on day `t` | `p, f, t` | 84 |
| `w_pft` | `line_state` | 4b: line is set up for `f` at the start of day `t` | `p, f, t ∈ T⁺` | 88 |
| `q_pfgt` | `changeover` | 4b: line switches from `f` to `g` during day `t` | `p, f ≠ g, t` | 84 |

## 4. Layer 4a: simple setup indicator

```
min   [LP cost] + Σ_p,f,t S_pf z_pft                          (4a.0)

s.t.  every LP constraint                                     (4a.1)
      x_pft ≤ M_pft z_pft            ∀ p, f, t                (4a.2)
      z_pft ∈ {0, 1}
```

**(4a.2) Link production to the setup.** No setup today means no production today. With a setup, the batch is limited only by `M`. Units: cases ≤ cases × 0/1.

**What 4a doesn't model:** whether a line is configured, the order within a day, or changing between families. It's the usual cost-only lot-sizing indicator. The initial setup has no effect (tested in `test_4a_ignores_the_initial_setup_and_4b_does_not`).

## 5. Layer 4b: sequence-dependent changeovers

```
min   [LP cost] + Σ_p,f≠g,t c^chg_pfg q_pfgt                                     (4b.0)

s.t.  every LP constraint, with (4b.5) in place of the line-hours row            (4b.1)
      w_pf1 = w⁰_pf                                       ∀ p, f                 (4b.2)
      Σ_f w_pft = 1                                       ∀ p, t ∈ T⁺            (4b.3)
      w_pft + Σ_g≠f q_pgft = w_pf,t+1 + Σ_g≠f q_pfgt      ∀ p, f, t              (4b.4)
      Σ_f a_pf x_pft + Σ_f≠g Δ_pfg q_pfgt ≤ H_p + o_pt    ∀ p, t                 (4b.5)
      x_pft ≤ M_pft w_pft + Σ_g≠f M'_pgft q_pgft          ∀ p, f, t              (4b.6)
      w_pft, q_pfgt ∈ {0, 1}
```

| Row | Task item | Meaning | Units |
|---|---|---|---|
| (4b.2) | Initial setup conditions | Day 1's state is given, not chosen | 0/1 |
| (4b.3) | Conflicting setups | Each line is set up for exactly one family at the start of each day: never both, never neither | 0/1 |
| (4b.4) | Transitions | Being on `f` or switching into `f` must equal ending on `f` or switching out of `f` | 0/1 |
| (4b.5) | Changeover time in hours | Goods and changeovers share the line hours, and paid overtime may extend them | line hours |
| (4b.6) | Link production to setup | A family runs only if the line starts on it or switches into it | cases |

**Difference from slide 4:** (4b.6) uses a smaller coefficient on `q`, because a line that switched into `f` has already lost `Δ` hours. Slide 4 has one `M` for both. This changes no feasible plan.

### What the state rows allow

With two families, a line starting on `s`, with `o` the other family, has exactly three legal days. The rows (4b.3) and (4b.4) reject everything else:

| Switches today | Ends on | May make | Why |
|---|---|---|---|
| None | `s` | `s` | Staying is free |
| `s → o` | `o` | `s` then `o` | One changeover |
| `s → o` and `o → s` | `s` | `s`, `o`, then `s` again | Round trip, paying both (D5) |
| `o → s` alone | Impossible | | (4b.4) for `s` gives `1 + 1 = w_next + 0`, so `w_next = 2`, which isn't binary. The line can't enter the family it's already on |

**Tested:** `logic_table.csv` fixes all 32 combinations of start, switches and end state in the real model. The model allows exactly these 6 legal days (3 per starting state), and allows making exactly the listed families.

**Why two families are safe (ruling A5):** with 3 or more, these rows could allow a cycle of changeovers among families the line isn't on. With 2, every switch involves the family the line is on. The code refuses 3 or more families rather than give wrong answers.

### Consequence of day-long periods

A day holds a sequence, but the model doesn't time-stamp it. It knows a line made `s` and then `o`, and not when within the day. A changeover must also finish on the day it starts. At 1.5–3.3 hours against 13–19 available, that's a small simplification.

## 6. Tight production bounds instead of an arbitrary big-M

`M` is the smaller of two limits, computed for each plant, family and day.

**Capacity limit:** the most the line can make in a day, with all overtime, after any changeover into the family.
```
(H_p + Ō_p − Δ_pgf) / a_pf        (with Δ = 0 for M, and Δ_pgf for M')
```

**Need limit:** the most that can still serve a purpose. `ℓ_pn` is the shortest travel time from plant `p` to node `n`.
```
R_pft = Σ_m Σ_τ ≥ t+ℓ_pm  D_mfτ  +  Σ_n: t+ℓ_pn ≤ 21  E_nf
```
```
M_pft = min{ (H_p + Ō_p)/a_pf , R_pft }        M'_pgft = min{ (H_p + Ō_p − Δ_pgf)/a_pf , R_pft }
```

**Why the need limit removes no optimal plan.** Cases made on day `t` can only leave the network by serving demand they can reach, which is at most the first term, or by sitting in stock on day 21. Stock up to target is at most the second term. Any further case ends as stock above target. Deleting it, with its transport and holding, keeps every constraint satisfied, because it only reduces production hours, stock and receipts, and it never raises cost. So at least one optimal plan respects `R`, and this is an optimality argument, not a feasibility one. **It relies on non-negative costs**, and would need rechecking if a later layer added a credit for ending stock.

**Example, last day:** nothing ships on day 21, and plants have no ending-stock target, so `R = 0` and `M = 0`. The model doesn't need a setup variable to rule out useless day 21 production.

All values are in `results/milp/tight_bounds.csv`. The comparison with an arbitrary constant is in section 10.

## 7. Dimensional check

| Equation | Left side | Right side |
|---|---|---|
| (4a.0), (4b.0) added terms | (CU/setup)(0/1) = CU | Added to CU |
| (4a.2), (4b.6) | cases | (cases)(0/1) |
| (4b.3), (4b.4), (4b.2) | 0/1 counts | 0/1 counts |
| (4b.5) | (hours/case)(cases) + (hours)(0/1) = hours | hours |

## 8. How each task requirement is met

| Requirement | Where |
|---|---|
| Binary setup variables | `z` in 4a, `w` in 4b |
| Binary changeover variables | `q` |
| Production linked to active setups | (4a.2), (4b.6) |
| Line configured per family and day | `w`, (4b.3) |
| Transitions between families | (4b.4) |
| Sequence-dependent time and cost | `Δ_pfg`, `c^chg_pfg`, each direction separate |
| Changeover time in production hours | (4b.5) |
| Initial setup | (4b.2) |
| No impossible or conflicting setups | (4b.3), (4b.4), and the logic table |
| Inventory balance and all LP constraints | (4a.1), (4b.1), reused and tested |
| Tight bounds, not arbitrary big-M | Section 6 |
| Setup indicator vs. full formulation | Section 2 |

## 9. Validation

Every test below is in `results/test_logs/`, with its conditions, expected and obtained values.

| Test | What it establishes | Result |
|---|---|---|
| 10 hand examples | The model gets known answers right | 10 of 10 |
| One-day logic table | The state rows allow what a real line can do, and nothing else | 32 of 32 |
| Enumeration on small instances: one LP per possible schedule, with no binaries | HiGHS finds the true best schedule | 13 of 13 instances, up to 1,024 schedules each |
| Separate plan checker: walks each line from its initial setup, and recalculates hours and cost | Plans are physically possible and correctly costed | All checks pass on every plan, 1,269 in all |
| Block switched off: zero setup cost, or zero changeover cost and time | The MILP gives back the validated LP | Both give 534,722.17 exactly |
| Decisions fixed, then re-solved | The continuous part of each plan is optimal | Same objective |
| Three kinds of M | Tightening removes no optimal plan | Same objective for all |
| Three repeats | Results don't depend on solver timing | Same objective each time |
| 45 unit tests, including fault injection | Each check can catch the fault it exists for | All pass |

**The hand examples are in `results/milp/hand_examples.csv`, with their workings.**

**A hand answer I got wrong.** H10 was first written as 204, and the solver gave 194. Checking by hand showed the solver was right: I'd missed making A on days 1 and 2, then switching to B late on day 2, which leaves only 10 cases waiting one day. The working was corrected to 180 + 4 + 10 = 194. Enumeration uses no formulation rows, and it also supports the model on instances like this.

**Solver settings.** HiGHS 1.15.1 through Pyomo, relative gap 0.001% (about 6 CU here), 6 threads, 60,000-node limit. Every case in this document proved optimality within that gap, so no reported plan is a stopped one. The gap means a reported cost can sit up to about 6 CU above the true optimum, and two plans a few CU apart aren't meaningfully different.

## 10. Tight bounds against an arbitrary big-M

Base case, same solver settings. Root gap is the distance from the relaxation with binaries relaxed to the optimum.

| Model | M | Root relaxation | Root gap | Nodes | Seconds |
|---|---|---:|---:|---:|---:|
| 4a | Tight: capacity and need | 621,095 | 12.2% | 1,389 | 37.6 |
| 4a | Capacity only | 615,815 | 12.9% | 3,199 | 49.9 |
| 4a | Arbitrary constant 100,000 | 537,475 | 24.0% | 1,923 | 45.8 |
| 4b | Tight: capacity and need | 541,838 | 7.9% | 618 | 9.3 |
| 4b | Capacity only | 539,565 | 8.3% | 762 | 11.2 |
| 4b | Arbitrary constant 100,000 | 534,907 | 9.1% | 596 | 9.0 |

**Reading:**
- All six reach the same optimum, so tightening removes no optimal plan.
- Tight M halves 4a's root gap against the arbitrary constant. Before branching it proves 621,095, where the arbitrary constant proves barely more than the LP's 534,722.
- **Solve time barely changes, and I wouldn't claim a speed gain.** HiGHS's presolve tightens big-M coefficients by itself, so it recovers most of the difference. On these runs 4a takes 18–25% less time, and 4b shows no clear change.
- The need limit binds on 13 of the 84 values of `M`, late in the horizon. Capacity binds on the other 71.

Tight M is still the right choice. It costs nothing, doesn't rely on a particular solver's presolve, and gives a stronger starting bound.

**An early run misled me.** One timing probe, sharing the machine with other work, showed capacity-only M stalling on 4a at a 0.88% gap. It didn't reproduce on a clean run with fixed threads, so it isn't reported as a result.

## 11. Results

**Tables:** all of these, and more, are in `results/milp/summary.md`. **Schedules:** each case has its own folder, with `line_schedule.csv`, `production_schedule.csv`, `shipment_schedule.csv` and `inventory_trajectories.csv`.

### Total cost, base case

| Cost (CU) | LP | 4a | 4b |
|---|---:|---:|---:|
| Production | 275,236 | 265,636 | 263,331 |
| Transport | 226,045 | 282,746 | 289,291 |
| Holding | 33,442 | 44,923 | 33,645 |
| Setups or changeovers | 0 | 113,806 | 0 |
| Overtime | 0 | 269 | 2,069 |
| Shortage | 0 | 0 | 0 |
| **Total** | **534,722** | **707,380** | **588,336** |

Every market reaches a 100% fill rate in all three.

![Cost by part](../results/milp/figures/cost_by_part.png)

### Production, setups, capacity and inventory, base case

| Measure | LP | 4a | 4b |
|---|---:|---:|---:|
| P1 makes F1 (cases) | 17,459 | 37,452 | 42,351 |
| P1 makes F2 | 6,440 | 1,656 | 0 |
| P2 makes F1 | 24,891 | 4,899 | 0 |
| P2 makes F2 | 7,963 | 12,747 | 14,403 |
| Paid setups | | 27 | |
| Changeovers | | | 0 |
| Plant-family-days with production | 69 | 27 | 37 |
| Plant-days making both families | 34 | 1 | 0 |
| Line use, both plants | 52.1% | 50.9% | 50.7% |
| Line use, P1 | 43.7% | 67.7% | 72.6% |
| Line use, P2 | 59.7% | 35.7% | 30.8% |
| Plant-days at or above regular hours | 3 | 7 | 6 |
| Overtime hours | 0 | 0.60 | 4.60 |
| Average network stock (cases) | 671 | 1,011 | 671 |

**Total production is the same in all three,** 42,351 F1 and 14,403 F2. With no lost sales and the same ending targets, the models change where and when goods are made, not how many.

![Production schedule, base](../results/milp/figures/schedule_base.png)

![Production by plant and family](../results/milp/figures/production_by_plant_family.png)

![Inventory by tier](../results/milp/figures/inventory_by_tier.png)

### Solver effort, base case

| Model | Binaries | Continuous | Constraints | Median seconds (3 repeats) | Gap at finish | Nodes |
|---|---:|---:|---:|---:|---:|---:|
| LP | 0 | 1,260 | 1,027 | 0.12 | | |
| 4a | 84 | 1,260 | 1,111 | 37.1 | 0.0010% | 1,389 |
| 4b | 172 | 1,260 | 1,243 | 9.2 | 0.0008% | 618 |

Times are for this machine, and vary between runs. **4a is harder than 4b despite having half the binaries.** Hardest of all were the mixed cases: 4a on the realistic preset (321 s) and 4b at half the changeover cost (330 s). The proved-optimal runs in this section are repeatable, but the run time isn't a promise for later layers.

### Other capacity levels and the realistic-cost preset

| Case | Model | Total cost | Above LP | Setups | Changeovers | Overtime hours | Average stock | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| C = 1.5 | LP | 537,737 | | | | 0.13 | 745 | 0.11 |
| | 4a | 714,496 | +32.9% | 27 | | 14.38 | 973 | 43.7 |
| | 4b | 594,825 | +10.6% | | **0** | 14.44 | 693 | 15.2 |
| C = 2.0 | LP | 534,089 | | | | 0 | 680 | 0.13 |
| | 4a | 705,737 | +32.1% | 27 | | 0 | 1,089 | 117.3 |
| | 4b | 586,300 | +9.8% | | **0** | 0.09 | 673 | 7.1 |
| Realistic costs | LP | 488,711 | | | | 0 | 1,030 | 0.12 |
| | 4a | 498,796 | +2.1% | 24 | | 0 | 3,626 | 321.3 |
| | 4b | 492,773 | +0.8% | | **6** | 0 | 4,249 | 29.4 |

**Changeovers in the realistic-preset plan**

| Plant | Day | Direction | Cost (CU) | F1 made that day | F2 made that day |
|---|---:|---|---:|---:|---:|
| P2 | 3 | F2 → F1 | 418.16 | 765 | 1,174 |
| P1 | 4 | F1 → F2 | 312.51 | 2,122 | 307 |
| P1 | 9 | F2 → F1 | 418.16 | 822 | 1,128 |
| P2 | 11 | F1 → F2 | 312.51 | 1,799 | 565 |
| P2 | 14 | F2 → F1 | 418.16 | 1,175 | 846 |
| P1 | 17 | F1 → F2 | 312.51 | 2,078 | 342 |

These use 14.25 line hours in all. Line use rises from 52.1% to 54.3%, and no round trips occur in any plan in this table.

![Line state](../results/milp/figures/line_state.png)

![Production schedule, realistic costs](../results/milp/figures/schedule_realistic.png)

### How cheap must a changeover be?

4b, base data. Changeover cost is scaled, and changeover time stays as published.

| Multiple of published cost | P1 F1→F2 / F2→F1 (CU) | Changeovers | Total cost |
|---:|---:|---:|---:|
| 0 | 0 / 0 | 43 | 536,928 |
| 0.05 | 54 / 375 | 35 | 545,028 |
| 0.1 | 109 / 751 | 33 | 552,337 |
| 0.2 | 217 / 1,501 | 21 | 564,030 |
| 0.3 | 326 / 2,252 | 19 | 572,864 |
| 0.5 | 543 / 3,753 | 10 | 585,482 |
| 0.75 | 815 / 5,630 | 0 | 588,336 |
| 1 (published) | 1,086 / 7,507 | 0 | 588,336 |
| 1.5 | 1,630 / 11,260 | 0 | 588,336 |

![Changeover cost sweep](../results/milp/figures/changeover_cost_sweep.png)

### Starting setups, final state and setup time

| Data | Case | Changeovers | Total cost | P1 makes F1 / F2 | P2 makes F1 / F2 |
|---|---|---:|---:|---:|---:|
| Base | As assumed: P1 on F1, P2 on F2 | 0 | 588,336 | 42,351 / 0 | 0 / 14,403 |
| Base | Swapped: P1 on F2, P2 on F1 | 2 | 590,461 | 35,679 / 2,202 | 6,672 / 12,201 |
| Base | Both on F1 | 1 | 588,299 | 41,582 / 0 | 769 / 14,403 |
| Base | Both on F2 | 1 | 595,843 | 42,351 / 0 | 0 / 14,403 |
| Base | As assumed, must end where it started | 0 | 588,336 | 42,351 / 0 | 0 / 14,403 |
| Realistic | As assumed | 6 | 492,773 | 16,904 / 6,367 | 25,447 / 8,037 |
| Realistic | Swapped | 7 | 492,800 | Same | Same |
| Realistic | Both on F1 | 7 | 492,827 | Same | Same |
| Realistic | Both on F2 | 6 | 492,746 | Same | Same |
| Realistic | As assumed, must end where it started | 6 | 492,980 | Same | Same |

**Setup time in 4a (D1).** Charging each setup the mean changeover time into that family raises 4a from 707,380 to 718,496 CU (+1.6%), with 28 setups rather than 27, and 19.4 overtime hours rather than 0.6.

## 12. What the results show

These are my reading of the numbers, for you to judge.

**1. With published costs, the best plan never switches.** At every C tested, P1 makes only F1 and P2 only F2. This triggers your ruling on few changeovers: C = 1.75 shows none, so C = 1.5 was added. **It shows none as well.** Capacity doesn't drive changeovers here. Tightening C only adds overtime, because even at C = 1.5 a dedicated plant fits, with P1 at 84.7% of regular hours.

**2. No changeovers doesn't mean no cost.** 4b costs 53,614 CU more than the LP without paying for a single changeover:

| Change from LP to 4b | CU |
|---|---:|
| Transport | +63,246 |
| Overtime | +2,069 |
| Holding | +203 |
| Production | −11,905 |
| Changeovers paid | 0 |
| **Total** | **+53,614** |

Dedicated plants must ship farther. P1 to Kansas City rises from 1,147 to 22,933 cases, and P2 to Kansas City falls from 33,910 to 15,334. So the changeover cost shows up as a transport bill. Reporting only the changeover line would suggest they don't matter.

**3. Why P1 gets F1.** P1 is cheaper for both families, but much more so for F1 (5.63 against 6.13 CU a case) than F2 (1.63 against 1.73). This is why production cost falls: the allocation follows comparative advantage. The starting setups point the same way, but they don't decide it: when they're swapped, the lines still pay 8,659 CU to move most of the way back to this pattern.

**4. The starting state changes cost by about 1%,** with a range of 588,299–595,843 CU in the base data. Requiring each line to end where it started changes nothing in the base data. On the realistic preset it adds 207 CU, all of it holding, with the same 6 changeovers at different times. So R10 and D4 barely move the plant pattern, though R10 can move cost by several thousand CU.

**5. The changeover cost scale decides everything.** The switch to dedication happens somewhere between 0.5 and 0.75 times the published cost (the sweep doesn't find the exact point). By then, one round trip at P1 costs 4,296–6,445 CU. R9 makes these costs lopsided, and it has no outside evidence. On the realistic preset, a round trip costs about 730 CU and the plan uses 6 changeovers. **The honest finding is that the plant pattern depends on an assumed cost scale**, not that NorthStar should dedicate its plants.

**6. Changeover time alone hardly matters.** With zero changeover cost but full time, the plan makes 43 changeovers and costs only 2,206 CU above the LP. There's enough spare capacity to absorb them. This could change once outages remove capacity in Layer 6.

**7. 4a and 4b tell different stories, because they charge differently.** 4a pays again every production day, so it costs 113,806 CU in setups, and batches production into 27 family-days, with stock up 51% on the LP. 4b pays nothing to keep running, so it runs daily and holds no more stock than the LP. **4a's +32.3% is mostly a result of having no carry-over, not of real setups being that dear.** Use 4b as the production model, and 4a as the simple contrast the task asked for.

**8. On the realistic preset, 4b behaves like a campaign plan.** Plants make the same totals as the LP, and transport is the same, but average stock rises fourfold, from 1,030 to 4,249 cases, to save on changeovers. Holding is so cheap there (526 CU in the LP) that this costs little. Total cost rises only 0.8%.

**9. Planning without the block is expensive.** If the LP's production plan is kept and the true setup rules are then applied:

| | LP plan when charged | Setups or changeovers | This model's own plan | Saving |
|---|---:|---:|---:|---:|
| 4a | 797,933 | 69 setups | 707,380 | 90,553 (11.3%) |
| 4b | 693,815 | 35 changeovers, 11.74 overtime hours | 588,336 | 105,479 (15.2%) |

In this comparison, shipments may still re-optimize, so the saving is if anything understated. It compares plans within the model, under its assumed costs, and isn't a prediction of real savings.

## 13. Limits of this model

- **Provisional data decides the main result.** R8, R9 and R10 have no outside evidence. Section 12 shows how much they matter.
- **Transport is still cost per case, assuming full trucks.** The base result works by moving goods to longer lanes, so it's sensitive to this. Layer 5's whole truck trips could change it.
- **No workers yet.** Regular labor cost and shifts arrive in Layer 5, so idle line hours are free here.
- **Demand is known.** Dedication may look worse once outages and scenarios arrive: a dedicated plant can't simply cover the other family without a changeover. That's a question for Layer 6, not something shown here.
- **Horizon effects.** Stock runs down at the start and rebuilds at the end, as in the LP. Nothing made on day 21 is useful, and a free final state slightly favours the plan (D4).
- **Within-day timing isn't modelled** (section 5).
- **Two families only** (ruling A5).

## 14. How the code works

| File | Job, in plain words |
|---|---|
| `src/northstar/milp/data.py` | Reads setup and changeover numbers, using the same tables and preset as the LP |
| `src/northstar/milp/bounds.py` | Works out the tight production limits |
| `src/northstar/milp/model.py` | Builds the LP, then adds the setup block in Pyomo |
| `src/northstar/milp/solver.py` | Runs HiGHS and reports status, bound, gap, nodes and time |
| `src/northstar/milp/results.py` | Copies the answer into tables, and measures them |
| `src/northstar/milp/validation.py` | Re-checks a plan by walking each line through the days, without using the model's equations |
| `src/northstar/milp/examples.py` | Hand examples, the logic table and enumeration |
| `src/northstar/milp/reporting.py` | Draws the charts |
| `run_milp.py` | Runs everything in order, and stops if a validation test fails |
| `tests/test_milp.py` | Confirms the model's logic, and that each check can catch a fault |
