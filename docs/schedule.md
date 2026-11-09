# Revised 15-week schedule

Weeks are relative because start and submission dates are TBD. Hours are planning estimates, not measurements, and exclude unattended solver run time. They should be revised after Weeks 2 and 4.

**Status:** the owner directed this revision, and its later rulings build on it, but hasn't explicitly signed off the final version. Each stage still needs approval before it starts.

**Progress:** the data work in Weeks 1–2 is done. The Layer 1 LP is built and validated with the owner's decisions (`lp_formulation.md`). Layer 2, Week 3's duality and sensitivity work, is done (`duality.md`). Layer 3, Week 4's revised simplex and benchmarks, is done (`revised_simplex.md`), with MATLAB running a separate simplex because `linprog` isn't installed. Layer 4, Week 6's lot-sizing MILP, is built and validated, with D1-D7 approved and R9 set by the owner (`milp_formulation.md`). Week 5's siloed baseline v1 is built and validated, with W1-W8 approved (`baseline.md`). It stays provisional until Week 9 re-costing. Task 6, the schedule's Weeks 7–8 (workforce block, truck block and integrated model), is built and validated, with a 7.2% optimality gap left for Week 9's tuning (`integrated_formulation.md`). Additional Task 1, late delivery up to 3 days with penalties and expected churn cost, is added to every optimization layer outside the week plan; it doesn't change the 21-day horizon or the 14-day rolling-horizon work still to come (`late_delivery.md`). The Excel workbook covers all of these (`excel/NorthStar_LP_Model.xlsx`). Task 7, Week 10's two-stage stochastic model, is solved with CPLEX (`stochastic_formulation.md`), and Task 8, Week 11's CVaR layer, is solved too (`cvar_formulation.md`). Every layer is to be rerun on 14-day and 21-day horizons once the whole model is built. The specification for Layers 1–6, as built, is written for the owner's review (`specification.md`).

**Capacity:** about 200 hours in total, or 13.3 a week, against 150–225 available. Weeks 8–13 sit at the 15-hour cap with no spare time, so at 10 hours a week the full scope doesn't fit without the fallbacks.

| Week | Hours | Depends on | Work and deliverables | Validation milestone | Main risk | Fallback |
|---|---:|---|---|---|---|---|
| 1 | 13 | None | Specification and rulings, setup, M5 profiling | Every equation traces to the deck or a logged ruling; every parameter has a source label | Late rulings delay everything | No coding until rulings are made |
| 2 | 15 | 1 | 11 of the 13 tables, toy instance, Layer 1 LP | Data tests; identical files from the same seed; toy LP checked by hand; zero balance residuals | Heaviest early week | Finish data first; use Week 3's spare time for the LP |
| 3 | 10 | 2 | Duals, shadow prices, sensitivity ranges, interpretation | Strong duality; complementary slackness; re-solves confirm shadow prices; degeneracy reported | Multiple valid duals; sign conventions | Report re-solve results where duals aren't unique |
| 4 | 15 | 2, 3 | Revised simplex, HiGHS benchmark, TORA or MATLAB check, interior-point benchmark | Objectives match; primal and dual feasibility; complementary slackness | Numerical issues; tool size limits unverified | Shrink the instance; these deliverables stay in |
| 5 | 10 | 2 | Siloed baseline v1 (reorder points, fixed trucks), provisional | Hand-checked trace; stock conservation; no negative inventory | Not comparable until Week 9 | No savings claims before re-costing |
| 6 | 12 | 2 | Lot-sizing MILP: simple setups (4a), changeovers (4b) | Enumeration on tiny instances; forced-case logic tests | Weak big-M relaxation | Tighter M from capacity and demand |
| 7 | 13 | 6 | Tuning part 1, workforce block | Tightening leaves the optimum unchanged; workforce unit tests | Tuning overruns | Cap at 5 hours; move the rest to Week 9 |
| 8 | 15 | 7 | Truck block, integrated MILP. **Layers 1–5 complete** | Switching off blocks reproduces earlier layers; independent solution checker; truck trips checked by hand | Highest integration and solve-time risk | Report best solution and gap; continue in Week 9 |
| 9 | 15 | 5, 8 | Tuning part 2, baseline re-costing, labor and truck sensitivity, scenario overlay checks | One cost function for baseline and MILP; probabilities sum to 1; holdout kept unused | Most crowded week | Finish tuning and re-costing first; limit sensitivity to key resources |
| 10 | 15 | 9 | Two-stage model, VSS, EVPI | `WS ≤ SP ≤ EEV` within reported gaps; one-scenario model reproduces the MILP; every scenario tested for feasibility | Model may not solve in time | Stochastic ladder below |
| 11 | 15 | 8, 10 | CVaR frontier, rolling-horizon simulator | λ = 0 reproduces SP; CVaR recomputed independently; zero-noise simulator run matches plan logic | Noisy tail; event-order mismatch | Ladder for CVaR; shorter window for the simulator |
| 12 | 15 | 2, 8, 11 | Closed-loop pilot, DP and comparison, **experiment freeze** | Same-seed replay; DP checked by hand over 2–3 periods; same single-node instance | Many solves; differing DP assumptions | Fewer replications; smaller DP |
| 13 | 15 | 2–12 | **Final experiments**, out-of-sample tests, cost sensitivity, scalability | Runs record configuration and seed; holdout testing; only logged bug fixes | Late bugs; run time unknown | Week 14 reruns; reduce scalability first |
| 14 | 12 | 13 | **Reruns**, report assembly and corrections | Every reported number traces to a result file; figures regenerate | No separate drafting week | Use Week 15's spare hours |
| 15 | 10 | 14 | Report polish, slides, rehearsal | Clean environment reproduces key results; slides match report | Last buffer | No new analysis |

Each week's hours include about 1 hour for its write-up, except Week 14, which assembles the report from those write-ups.

**Critical path:** Weeks 1 → 2 → 6 → 7 → 8 → 9 → 10 → 11 → 12 → 13 → 14 → 15.

## Changes from the original plan

The owner approved these changes:
- EVPI stays with VSS in Week 10.
- The siloed baseline is re-costed after integration.
- Sequential optimization is an optional baseline, with no reserved time.
- Part of MILP tuning moves after workforce and truck integration.
- Labor and truck sensitivity follows Week 8.
- Final experiments move to Week 13, leaving Week 14 for reruns and report corrections.
- Validation is required at every stage, with out-of-sample tests and cost sensitivity added.

To fit those into 15 weeks:
- The two-stage model moved from Week 9 to Week 10.
- CVaR moved from Week 10 to Week 11.
- DP moved from Week 13 to Week 12.
- Workforce work starts in Week 7.

## Fallbacks

**Stochastic ladder (owner's order).** Move down one step only if the model misses the solve limits set at Week 8, with approval at each step. VSS, EVPI and CVaR stay in at every step; removing one would require explaining why even a smaller demonstration isn't feasible.

1. Reduce scenarios from 30 to 20. The first 20 scenarios are stable, and 4 of them have outages, which keeps 20%.
2. Simplify the scenario tree by merging similar scenarios, keeping one shared stage 1 plan.
3. Reduce disruption-pattern complexity.
4. Validate on a smaller network, as a validation result only.
5. Preserve the main formulation on a smaller defensible instance, stating that values don't transfer to the full network.

**Schedule slips.** This order was proposed and hasn't been separately confirmed: skip the optional sequential baseline, reduce scalability runs, then shrink the DP to a single-node comparison. Revised simplex, HiGHS, the TORA or MATLAB check and the interior-point benchmark are not cut.
