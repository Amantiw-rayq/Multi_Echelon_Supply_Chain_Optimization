# NorthStar: answers to the six research questions

Each answer comes from logged, independently checked results. Numbers are in synthetic cost units (CU). Where a result has a proven range or gap, it's given. `run_research.py` collects the numbers into `results/research/`.

**Status:** Q2, Q3, Q5 and Q6 are answered from Tasks 3–8. Q4, and the simulation part of Q1, need Task 9's run on the CPLEX machine; they're marked *pending*.

## Q1. How much does integrated planning save compared with siloed rules?

**From the deterministic plans (Week 5 baseline, Task 6):**
- **Siloed rules cost far more,** mainly by holding stock. On the realistic-cost preset, the siloed baseline costs 621,766 CU against 4b's plan, about **26% more**. On the published base costs the gap is much larger, because those holding costs are high (R2).
- **Integrating workforce and trucks into the plan saves money:**
  - The integrated Layer 5 plan costs 774,047.62 CU.
  - That's **24,557 (3.1%) cheaper** than planning production first and arranging trucks afterwards (798,605).
  - It's **11,151 (1.4%) cheaper** than fitting workers and trucks around the lot-sizing plan (785,198).
  - The fleet of 18 trucks is the binding resource. The integrated plan fills trucks by batching.

**From the simulation on realized demand (Task 9):** *pending*. Each of the 5 experiments will report the siloed rules' realized cost against the rolling and one-shot integrated plans.

## Q2. What is the value of stochastic planning?

From Task 7 (CPLEX, 30 scenarios):
- **VSS is small: between 0 and 16,508 CU, at most 2.3% of the average-month plan's cost.** The best stochastic plan found (722,962.78, via Task 8's group method) is 573 cheaper than the EV plan's EEV (723,536.20).
- **EVPI is about 9,100–9,700 CU (1.3%), and at most 16,508.** That's the most a perfect forecast could be worth.
- **Why so small:** recourse is cheap and flexible. Late delivery absorbs demand peaks; premium trucks and overtime absorb outages. So the average-month plan already holds up well.
- **Caveats:**
  - **Whole trucks:** re-solved with whole short-notice trucks, the plan costs 7.2% more, so continuous recourse trucks understate cost. On whole trucks, VSS is still about 0.
  - **Two-stage model:** the recourse sees all 21 days at once, so these values are optimistic (A12).

## Q3. What does the cost-versus-CVaR frontier show?

From Task 8 (λ = 0 … 2, CVaR at 95%):
- **Risk is moderate:** bad months (the worst 5%) cost about 10% more than average: 792,707 against 722,963.
- **Outages cause the tail, not demand.** Every tail month is an outage month. Without outages, CVaR would be only 2.6% above average.
- **Protection costs about 2%:**
  - λ = 2 raises average cost by 2.2% (to 739,086);
  - it cuts CVaR by 1.7%, and the worst month by 2.4%;
  - it removes lost sales entirely.
  
  It does this by hedging: more shifts, more booked trucks, and production moved from P2 to P1.
- **No cheap middle ground:** λ = 1 is nearly free but barely protects.
- **Dominated plans:** 10 of 14 candidates are dominated, including the original EEV/SP plan. Gaps are 2.2%–5.0%, mostly from a deliberately conservative bound.

## Q4. Does rolling-horizon replanning improve cost and fill rate?

*Pending Task 9's run.* For each experiment (normal, high, low, outage, combined), the rolling horizon is compared with the one-shot plan and the siloed rules on the same realized demand and outages. The comparison covers realized cost, fill rate and lost sales, along with how much the plans changed day to day.

**The brief's rule:** rolling won't be called better unless these simulations show it.

## Q5. What do shadow prices reveal about resource bottlenecks?

**LP (Task 3):**
- **Plant capacity is rarely the bottleneck:** line hours carry a price on only 3 of 42 plant-days (days 18–19), and only because of the ending-stock rule.
- **The 95% target never binds** in the deterministic models (fill-rate diagnostic).
- **Dock limits carry small prices** during early stock moves and the build-up for ending stock.
- **Day-1 market prices are genuine kinks** (one-sided slopes), so no single number should be quoted for them.

**Integrated model (computed in `run_research.py`):** Task 6's plan has its whole-number decisions fixed, and Layer 5 is re-solved as an LP. That's the deck's method for truck and labor prices. Binding resources:

| Resource | Binding rows | Largest price | Average price |
|---|---:|---:|---:|
| Open-shift hours | 45 | 1,429.42 CU per hour | 508.09 |
| Crew hours (labor-hours rule) | 33 | 119.12 CU per line hour | 43.47 |
| Truck space | 181 lane-days | 40.41 CU per case | 5.67 |
| Ending stock | 14 | 22.78 CU per case | 14.18 |
| Storage | 2 | 18.93 CU per case | 17.78 |
| Dock | 1 | 9.64 CU per case | 9.64 |
| Line hours (machine) | 1 | 450.00 CU per hour | 450.00 |

**Reading:**
- **The bottleneck is staffed time and truck space, not machine hours.** With the plan's shifts, workers and trucks fixed, an extra hour of open-shift time or crew time is worth a lot, and truck space binds on 181 lane-days. Machine hours bind once.
- **Caution:** these prices hold *given* the fixed plan. They value small changes around it, not adding a whole shift or truck. That's the standard limitation of fixing integers before reading prices. The fleet itself shows no price, because with trips fixed its row has no free variables.

## Q6. How do solve time and optimality gap grow with instance size?

| Model | Size | Solver | Time | Gap |
|---|---|---|---|---|
| Layer 1 LP | 1,260 variables | HiGHS | 0.1 s | optimal |
| Layer 4b (changeovers) | adds about 170 binaries | HiGHS | 1.8 s | optimal |
| Layer 4a (setups) | | HiGHS | 36 s | optimal |
| Layer 5 (workforce + whole trucks), 21 days | about 3,600 variables, several hundred of them whole numbers | HiGHS | about 1 h | 5.6–7.2% |
| Stochastic EV problem (1 scenario's worth) | 3,570 variables | CPLEX | 30 min | 0.9% |
| Stochastic, 5 scenarios | 18,390 variables | CPLEX | 30 min | 3.0% |
| Stochastic, 30 scenarios | 107,640 variables | CPLEX | 30 min | 35%, never left the root |
| Layer 5 on 7 / 14 / 21 days | | CPLEX | *pending (Task 9 sweep)* | |

**Reading:**
- **Continuous models are trivial.** Adding yes/no decisions raises difficulty sharply.
- **Whole trucks and workforce are what make Layer 5 hard.** Relaxing booked trucks cut the EV gap from 8% to 0.8% with HiGHS.
- **Scenarios multiply size linearly but difficulty much faster:** 1 → 5 → 30 scenarios took the gap from 0.9% to 3% to 35%. That's why the stochastic and CVaR layers needed the group (sample-average) method and proven bounds instead of direct solves.
- **A stronger solver helps a lot** on single-scenario problems (CPLEX reached 0.9% where HiGHS reached 8%), but not enough for the full 30-scenario model.
