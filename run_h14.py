"""The 14-day case: the project rerun with a 14-day planning horizon, compared with the 21-day baseline.

    python run_h14.py --tasks 1,2

Owner's plan (2026-11-09): once the whole model is built, every layer is rerun on 14 and 21 days. Defaults
H1-H4 (decisions.md, provisional): the first 14 days of the same data and scenarios; the same physical
network (line hours, docks, storage, opening stock, ending-stock targets); ending stock at day 14; results in
results/h14/. Task 1 = the data and scenarios on 14 days; Task 2 = the Layer 1 LP. Exits 1 if any check fails.
"""
import argparse
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from northstar.data import generate, validate  # noqa: E402
from northstar.lp import data as lp_data, model, results, solver, validation  # noqa: E402
from northstar.lp.validation import Check  # noqa: E402
from northstar.stochastic import scenarios as sc  # noqa: E402

H14 = 14
OUT = ROOT / "results" / "h14"


def csv(frame, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, lineterminator="\n")


def task1(config, checks):
    """The data and scenarios cut to 14 days: what changes, and checks that nothing else does."""
    add = lambda name, passed, detail="": checks.append(Check("Task 1 (14-day data)", name, bool(passed), str(detail)))
    t = validate.load_tables(ROOT / config["paths"]["final_dir"])
    inst21 = lp_data.load_instance(ROOT, config)
    inst14 = lp_data.truncate(inst21, H14)
    ds = t["demand_scenarios"]
    scen = sc.load_scenarios(ROOT, config)
    rows = []
    for k in inst21.markets:
        for f in inst21.families:
            d21 = sum(inst21.demand[k, f, d] for d in inst21.periods)
            d14 = sum(inst14.demand[k, f, d] for d in inst14.periods)
            rows.append({"Market": k, "Family": f, "Demand 21 days": d21, "Demand 14 days": d14, "Daily mean 21": d21 / 21, "Daily mean 14": d14 / 14, "Daily mean change": (d14 / 14) / (d21 / 21) - 1})
    by = pd.DataFrame(rows)
    csv(by, OUT / "data" / "demand_by_market_family.csv")
    tot21, tot14 = by["Demand 21 days"].sum(), by["Demand 14 days"].sum()
    sigma = ds.groupby("day")["error_sigma_log"].mean()
    opening = sum(inst21.initial_inventory.values()) + sum(inst21.initial_pipeline.values())
    hours_need = lambda inst: sum(min(inst.hours_per_case[p, f] for p in inst.plants) * inst.demand[k, f, d] for (k, f, d) in inst.demand)
    cap = lambda inst: sum(inst.line_hours[p] for p in inst.plants) * inst.horizon
    outs = [s.outage for s in scen if s.outage]
    scen_tot = [sum(v for (k, f, d), v in s.demand.items() if d <= H14) for s in scen]
    summary = pd.DataFrame([
        {"Measure": "Planning days", "21-day case": 21, "14-day case": H14},
        {"Measure": "Total forecast demand (cases)", "21-day case": tot21, "14-day case": tot14},
        {"Measure": "Mean daily demand (cases)", "21-day case": tot21 / 21, "14-day case": tot14 / H14},
        {"Measure": "Forecast error spread at the last day / day 1", "21-day case": sigma.loc[21] / sigma.loc[1], "14-day case": sigma.loc[H14] / sigma.loc[1]},
        {"Measure": "Opening stock and pipeline, days of mean demand", "21-day case": opening / (tot21 / 21), "14-day case": opening / (tot14 / H14)},
        {"Measure": "Opening stock and pipeline, share of horizon demand", "21-day case": opening / tot21, "14-day case": opening / tot14},
        {"Measure": "Line hours available / hours needed (capacity cover)", "21-day case": cap(inst21) / hours_need(inst21), "14-day case": cap(inst14) / hours_need(inst14)},
        {"Measure": "Ending-stock targets (cases)", "21-day case": sum(inst21.ending_stock.values()), "14-day case": sum(inst14.ending_stock.values())},
        {"Measure": "Ending-stock targets, share of horizon demand", "21-day case": sum(inst21.ending_stock.values()) / tot21, "14-day case": sum(inst14.ending_stock.values()) / tot14},
        {"Measure": "Scenarios with an outage inside the horizon", "21-day case": len(outs), "14-day case": sum(1 for o in outs if o.end <= H14)},
        {"Measure": "Scenario total demand: lowest / forecast", "21-day case": min(sum(s.demand.values()) for s in scen) / tot21, "14-day case": min(scen_tot) / tot14},
        {"Measure": "Scenario total demand: highest / forecast", "21-day case": max(sum(s.demand.values()) for s in scen) / tot21, "14-day case": max(scen_tot) / tot14},
    ])
    csv(summary, OUT / "data" / "summary_14_vs_21.csv")
    add("the 14-day demand is exactly the first 14 days of the 21-day demand", all(abs(inst14.demand[k] - inst21.demand[k]) < 1e-12 for k in inst14.demand) and len(inst14.demand) == len(inst21.markets) * len(inst21.families) * H14)
    add("physical network unchanged (line hours, docks, storage, opening stock, ending-stock targets) (H2)",
        inst14.line_hours == inst21.line_hours and inst14.dock == inst21.dock and inst14.storage == inst21.storage and inst14.initial_inventory == inst21.initial_inventory and inst14.ending_stock == inst21.ending_stock)
    add("opening pipeline keeps only arrivals within 14 days", all(k[2] <= H14 for k in inst14.initial_pipeline))
    add("all 6 outages lie inside the first 14 days, so every outage scenario is kept", len(outs) == 6 and all(o.end <= H14 for o in outs), str([(o.plant, o.start, o.end) for o in outs]))
    add("scenario probabilities still sum to 1", abs(sum(s.probability for s in scen) - 1) < 1e-12)
    add("forecast error spread still grows every day over the 14 days", all(sigma.loc[1:H14].diff().dropna() > 0), f"{sigma.loc[H14] / sigma.loc[1]:.4f}")
    print(summary.to_string(index=False), flush=True)
    return inst21, inst14


def solve_case(inst, label, checks, group, folder):
    m = model.build_model(inst)
    r = solver.solve(m)
    if not r.is_optimal:
        checks.append(Check(group, f"{label}: solved to optimality", False, r.status))
        return None, r
    ipm = solver.solve(model.build_model(inst), method="ipm")
    sol = results.extract(m, inst, r)
    cs = validation.validate_solution(inst, sol, cross_check_objective=ipm.objective)
    bad = [c for c in cs if not c.passed]
    checks.append(Check(group, f"{label}: every independent LP check passes ({len(cs)} checks)", not bad, f"{len(bad)} failed" + (f", first: {bad[0].name}" if bad else "")))
    results.write_tables(sol, folder)
    return sol, r


def metrics(inst, sol, r):
    T, P = inst.periods, inst.plants
    prod = sol.production
    hours = prod.groupby(["node_id", "day"])["line_hours"].sum()
    util = {p: float(sum(hours.get((p, t), 0.0) for t in T) / (inst.line_hours[p] * len(T))) for p in P}
    full = sum(1 for p in P for t in T if hours.get((p, t), 0.0) >= inst.line_hours[p] - 1e-6)
    demand = sum(inst.demand.values())
    lost = float(sol.shortages["shortage"].sum())
    c = sol.costs
    return {"Objective": r.objective, "Production": c["production"], "Holding": c["holding"], "Transport": c["transport"], "Shortage": c["shortage"], "Overtime": c["overtime"],
            "Demand (cases)": demand, "Cost per case of demand": r.objective / demand, "Cost per day": r.objective / len(T),
            "Cases produced": float(prod["cases"].sum()), "Produced / demand": float(prod["cases"].sum()) / demand,
            "Fill rate": 1 - lost / demand, "P1 utilization": util.get("P1"), "P2 utilization": util.get("P2"), "Plant-days at full line hours": full,
            "Average stock (cases)": float(sol.inventory.groupby("day")["cases"].sum().mean()), "Seconds": r.seconds}


def task2(config, checks):
    """The Layer 1 LP and its main variants on 14 and 21 days, with the same code and validation."""
    base = lp_data.base_options(config)
    variants = {"base": {}, "no_ending_stock": {"options": replace(base, ending_stock=False)}, "no_truck_cost": {"options": replace(base, trip_cost_share=False)},
                "tight_c150": {"tightness": 1.5}, "loose_c200": {"tightness": 2.0}, "realistic_costs": {"preset": "realistic_costs"}}
    rows = []
    for name, spec in variants.items():
        inst21 = lp_data.load_instance(ROOT, config, spec.get("options"), spec.get("tightness"), None, spec.get("preset"))
        for days in (21, H14):
            inst = lp_data.truncate(inst21, days)
            sol, r = solve_case(inst, f"{name}, {days} days", checks, f"Task 2 (LP, {days} days)", OUT / "lp" / f"{name}_{days}d")
            if sol is not None:
                rows.append({"Case": name, "Days": days, **metrics(inst, sol, r)})
                print(f"  {name:16s} {days} days: {r.objective:14,.2f}", flush=True)
    table = pd.DataFrame(rows)
    csv(table, OUT / "lp" / "comparison_14_vs_21.csv")
    b21 = table[(table["Case"] == "base") & (table["Days"] == 21)].iloc[0]
    checks.append(Check("Task 2 (LP, 21 days)", "the 21-day base reproduces the logged baseline 534,614.33", abs(b21["Objective"] - 534614.3314) < 1e-3, f"{b21['Objective']:,.4f}"))
    return table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default="1,2")
    args = ap.parse_args()
    tasks = {int(x) for x in args.tasks.split(",")}
    config = generate.load_config(ROOT)
    checks = []
    if 1 in tasks:
        print("Task 1: data and scenarios on 14 days", flush=True)
        task1(config, checks)
    if 2 in tasks:
        print("Task 2: Layer 1 LP on 14 and 21 days", flush=True)
        t = task2(config, checks)
        cols = ["Case", "Days", "Objective", "Cost per case of demand", "Cost per day", "Production", "Holding", "Transport", "Produced / demand", "Fill rate", "P1 utilization", "P2 utilization", "Plant-days at full line hours"]
        print(t[cols].to_string(index=False), flush=True)
    frame = pd.DataFrame([{"group": c.group, "check": c.name, "passed": c.passed, "detail": c.detail} for c in checks])
    csv(frame, OUT / "checks_all.csv")
    failed = frame[~frame["passed"]]
    print(f"Checks: {len(frame) - len(failed)} of {len(frame)} passed", flush=True)
    for r in failed.itertuples():
        print(f"  FAIL {r.group}: {r.check} ({r.detail})")
    sys.exit(1 if len(failed) else 0)


if __name__ == "__main__":
    main()
