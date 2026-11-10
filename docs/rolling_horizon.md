# Task 9 (Layer 8): rolling-horizon control and operational simulation

**In plain words:** the earlier plans were made once, in advance. Here NorthStar plans the way a real planner would. **Every morning** it looks at what has actually happened (stock, trucks on the road, customers still waiting, any breakdown), updates its forecast, plans the next 7 days, **carries out only today's part**, and repeats tomorrow. The simulation runs this for 21 days against a "real" month, and compares it with two alternatives: following one plan made on day 0, and the siloed rules of separate teams.

- **Code:** `src/northstar/rolling/` (`window.py` the planning model from the current state, `simulator.py` carrying out a day and keeping the accounts, `policies.py` the three policies, `experiments.py`, `reporting.py`), `run_rolling.py`, `run_task9.py` (`N_JOBS`), `run_research.py`
- **Results:** `results/rolling/`, `results/research/`
- **Decisions:** `decisions.md`, "Task 9" (R1–R4)
- **Research answers:** `research_conclusions.md`

<!-- RESULTS -->

## 1. The simulation, day by day

For each day τ = 1 … 21 (rolling policy):

| Step | What happens | Information used |
|---|---|---|
| 1. State | Stock at every plant, DC and market; shipments on the road; the setup of each line; trucks still out; customers still waiting | Exact, from yesterday |
| 2. Forecast | Original forecast × a smoothed ratio of actual to forecast for each market and family: r ← 0.7 r + 0.3 × actual/forecast (R3) | Demand up to yesterday only |
| 3. Outages | Outages that have started, with their length (R3) | Never future outages |
| 4. Plan | Layer 5 with late delivery over days τ … τ+6, cut at day 21 (R1): `window.build_window_model` | The forecast, never realized demand |
| 5. Do today | Today's production, shipments, shifts and trucks are carried out; today's real demand is served | Realized demand, revealed during the day |
| 6. Update | Stock, pipeline, line setup, backlog, trucks; then the forecast learns from today | |

**The planning window (`window.py`)** is Layer 5 for the next 7 days, starting from the real state:
- opening stock and shipments already on the road, arriving on their real days;
- the line's current setup;
- trucks sent earlier that are still out, which reduce fleet availability;
- known outages, which scale hours and overtime to 0;
- **customers still waiting.** They can be served within what's left of their 3-day grace period, at the penalty and churn of their total delay, or lost.

It uses the soft 95% target (A1, S3) and late delivery (Additional Task 1).

**Terminal conditions.** Each window must end with the approved ending-stock targets: safety stock at DCs and about a day of demand at markets. So a plan can't make itself cheap by emptying stock at the end of its window. Shipments may still arrive up to 3 days after the window to serve waiting customers (the backlog-only rule).

**No look-ahead.** The planner sees only the forecast, demand up to yesterday, and outages that have started. A unit test confirms the window's demand is exactly the forecast passed in.

## 2. Carrying out a day (`simulator.py`), the same for every policy

1. Shipments due today arrive.
2. Plants produce the plan's quantities, scaled down if an outage removes hours (R4). A line whose real setup differs from the plan's pays a changeover to align; that only happens to the one-shot plan, after a missed changeover.
3. Plants, then DCs, ship the plan's quantities, limited to stock on hand and shared in proportion (R4). Trucks: whole trucks for what's actually sent. Trucks still out count against the fleet of 18; any beyond are premium trucks.
4. Markets serve customers **oldest order first**: waiting customers within their grace period, then today's demand. What can't be served waits, and is lost once 3 days late.
5. End-of-day stock is held. After day 21, shipments still on the road serve waiting customers for up to 3 more days; the rest is lost.

**One accounting for all three policies:** production, changeovers, labor (workers paid as rostered), overtime, handling, truck trips, premium trucks, holding, late delivery, churn and lost sales, all at the prices every model uses.

## 3. The three policies

| Policy | How it plans | Solves |
|---|---|---|
| **Rolling horizon** | Re-plans every morning over 7 days from the real state and the updated forecast; carries out day 1 | 21 per experiment, 5 min each |
| **One-shot** | Plans all 21 days once, on day 0, from the original forecast with no outages known; then follows the plan as far as physically possible (R4) | 1 in total (the same plan for every experiment), 30 min |
| **Siloed rules** | The approved Week 5 rules: reorder points from the original forecast, fixed daily trucks, make-to-order, unmet demand lost at once. Labor = a full crew for each shift needed | None |

## 4. Experiments (R2)

All five start from **scenario 2**, the lower median of the 24 no-outage scenarios by total demand (67,710 cases). Each policy faces exactly the same realized demand and outages.

| Experiment | Demand | Outage |
|---|---|---|
| Normal | scenario 2 | none |
| High | × 1.15 | none |
| Low | × 0.85 | none |
| Outage | scenario 2 | P1 down on days 8–11 |
| Combined | × 1.15 | P1 down on days 8–11 |

## 5. Measures recorded (`results/rolling/summary.csv`)

- **Costs:** total realized cost (operating + service), production, labor (regular + overtime), transportation (handling + trips + premium), holding, and shortage (late + churn + lost sales).
- **Service:** eventual and on-time fill rates, lost sales.
- **Operations:** average inventory, setups (changeovers), overtime hours, truck utilization (cases ÷ truck capacity sent).
- **Plan changes:** cases of today's production that differ from what yesterday's plan said for today, plus changeovers added or removed.
- **Solver:** solves, time and largest gap.

Also: `daily.csv` (every policy, every day), `rolling_solves.csv`, `plan_changes.csv`, `scalability.csv`, and figures (`total_cost.png`, `fill_rate.png`, `lost_sales.png`, `cumulative_cost.png`).

## 6. Checks

- **Experiments:** the base scenario is the lower median by rule; each experiment's demand is exactly scenario 2 × its multiplier; outages last 2–4 days inside the horizon.
- **Baseline regression:** on the forecast with no outage, the extended siloed baseline reproduces Week 5's lost sales exactly. Week 5's own results are unchanged.
- **Accounts, for every experiment and policy:**
  - cases in = cases out (opening stock + pipeline + production = delivered + closing stock);
  - every case of demand is served on time, late, or lost exactly once;
  - the demand faced equals the experiment's realized demand;
  - the rolling plan solved on all 21 days.
- **Unit tests** (`tests/test_rolling.py`, worked by hand): oldest-first serving; loss after 3 days; an outage stopping a plan's production; shipments limited to stock; premium trucks; the window starting from the real state; no look-ahead; the forecast update; and a tiny end-to-end rolling run that balances exactly.

## 7. Limitations

1. **One realization per experiment.** Differences between policies are for these months only, with no replications or confidence intervals.
2. **Execution rules are simple and policy-neutral:** oldest-first serving, proportional sharing, a full crew per shift for the baseline. They affect all policies alike, but other rules would give somewhat different numbers.
3. **Window solves stop at 5 minutes,** so each daily plan carries a gap (reported). A better solver or longer limits could change the rolling policy's results.
4. **Same-day decisions:** each morning's plan decides that day's shifts. Real rosters are usually set further ahead.
