"""Validation module: check a solution from first principles.

These checks use only the instance data and the solution tables. They never read
the Pyomo model or its constraints, so a mistake in the model can't hide itself:
the arithmetic here is written separately and has to agree with it.
"""
from dataclasses import dataclass

import numpy as np

TOL = 1e-5


@dataclass
class Check:
    group: str
    name: str
    passed: bool
    detail: str = ""


def _lookup(frame, keys, value):
    return {tuple(row[:-1]): row[-1] for row in frame[[*keys, value]].itertuples(index=False)}


def validate_solution(inst, sol, tolerance=TOL, cross_check_objective=None):
    checks = []

    def add(group, name, passed, detail=""):
        checks.append(Check(group, name, bool(passed), str(detail)))

    make = _lookup(sol.production, ["node_id", "product_id", "day"], "cases")
    stock = _lookup(sol.inventory, ["node_id", "product_id", "day"], "cases")
    short = _lookup(sol.shortages, ["node_id", "product_id", "day"], "shortage")
    F, T = inst.families, inst.periods

    # Rebuild flows from ship dates and lead times alone, not from the table's arrival_day.
    sent, received = {}, {}
    for row in sol.shipments.itertuples():
        lane = inst.lanes[row.lane_id]
        sent[(lane.origin, row.product_id, row.ship_day)] = sent.get((lane.origin, row.product_id, row.ship_day), 0.0) + row.cases
        arrive = row.ship_day + lane.lead_time
        received[(lane.dest, row.product_id, arrive)] = received.get((lane.dest, row.product_id, arrive), 0.0) + row.cases
    for (lane_id, f, day), cases in inst.initial_pipeline.items():
        key = (inst.lanes[lane_id].dest, f, day)
        received[key] = received.get(key, 0.0) + cases

    def stock_before(n, f, t):
        if t == 1:
            return inst.initial_inventory.get((n, f), 0.0) if n in inst.stock_nodes else 0.0
        return stock.get((n, f, t - 1), 0.0)

    # Solver status.
    add("Solver", "solver proved optimality", sol.status == "optimal", sol.status)

    # Non-negativity.
    for label, frame, column in (
        ("production", sol.production, "cases"), ("shipments", sol.shipments, "cases"),
        ("inventory", sol.inventory, "cases"), ("shortages", sol.shortages, "shortage"),
    ):
        low = frame[column].min()
        add("Non-negativity", f"{label} are not negative", low >= -tolerance, f"lowest {low:.2e}")
    if not sol.overtime.empty:
        add("Non-negativity", "overtime is not negative", sol.overtime["hours"].min() >= -tolerance)

    # Inventory conservation at each stock node and day.
    worst = 0.0
    for n in [*inst.plants, *inst.dcs]:
        for f in F:
            for t in T:
                flow_in = make.get((n, f, t), 0.0) + received.get((n, f, t), 0.0)
                # Checked for every plant and DC day.
                gap = stock[(n, f, t)] - (stock_before(n, f, t) + flow_in - sent.get((n, f, t), 0.0))
                worst = max(worst, abs(gap))
    add("Inventory conservation", "plant and DC stock balances hold every day", worst <= tolerance, f"largest gap {worst:.2e} cases")

    total_in = sum(inst.initial_inventory.get((n, f), 0.0) for n in inst.stock_nodes for f in F)
    total_in += sum(inst.initial_pipeline.values()) + sol.production["cases"].sum()
    delivered_out = sum(inst.demand[k, f, t] - short[k, f, t] for k in inst.markets for f in F for t in T)
    end_stock = sum(stock[n, f, T[-1]] for n in inst.stock_nodes for f in F)
    gap = total_in - delivered_out - end_stock
    add("Inventory conservation", "all cases are accounted for over the horizon", abs(gap) <= tolerance * 100, f"cases in {total_in:,.2f}, sold {delivered_out:,.2f}, ending stock {end_stock:,.2f}, gap {gap:.2e}")

    # Demand satisfaction at each market and day.
    worst, worst_cap = 0.0, 0.0
    for k in inst.markets:
        for f in F:
            for t in T:
                got = received.get((k, f, t), 0.0)
                change = stock.get((k, f, t), 0.0) - stock_before(k, f, t) if inst.options.market_stock else 0.0
                worst = max(worst, abs(got + short[k, f, t] - change - inst.demand[k, f, t]))
                worst_cap = max(worst_cap, short[k, f, t] - inst.demand[k, f, t])
    add("Demand satisfaction", "served + lost sales = demand, every market and day", worst <= tolerance, f"largest gap {worst:.2e} cases")
    add("Demand satisfaction", "lost sales never exceed demand", worst_cap <= tolerance, f"largest excess {worst_cap:.2e}")

    # Capacity.
    overtime = {(r.node_id, r.day): r.hours for r in sol.overtime.itertuples()}
    excess = max(
        sum(inst.hours_per_case[p, f] * make[p, f, t] for f in F) - inst.line_hours[p] - overtime.get((p, t), 0.0)
        for p in inst.plants for t in T
    )
    add("Capacity", "line hours are within capacity every day", excess <= tolerance, f"largest excess {excess:.2e} hours")
    if inst.options.overtime:
        over = max(overtime[p, t] - inst.overtime_cap[p] for p in inst.plants for t in T)
        add("Capacity", "overtime is within its cap", over <= tolerance, f"largest excess {over:.2e} hours")
    for label, nodes in (("plant", inst.plants), ("DC", inst.dcs), ("market", inst.markets if inst.options.market_stock else [])):
        if not nodes:
            continue
        excess = max(sum(stock[n, f, t] for f in F) - inst.storage[n] for n in nodes for t in T)
        add("Capacity", f"{label} storage is within capacity every day", excess <= tolerance, f"largest excess {excess:.2f} cases")
    if inst.options.dock:
        excess = max(sum(received.get((n, f, t), 0.0) for f in F) - inst.dock[n] for n in [*inst.dcs, *inst.markets] for t in T)
        add("Capacity", "dock receipts are within capacity every day", excess <= tolerance, f"largest excess {excess:.2f} cases")

    if inst.options.ending_stock:
        missing = max((inst.ending_stock.get((n, f), 0.0) - stock[(n, f, T[-1])] for n in inst.stock_nodes for f in F), default=0.0)
        add("Ending stock", "every node ends the horizon at or above its target", missing <= tolerance, f"largest shortfall {missing:.2e} cases")

    # Transportation timing.
    table_gap = (sol.shipments["arrival_day"] - sol.shipments["ship_day"] - sol.shipments["lane_id"].map(lambda a: inst.lanes[a].lead_time)).abs().max()
    add("Transportation timing", "every arrival is exactly L days after dispatch", table_gap == 0, f"largest gap {table_gap} days")
    late = sol.shipments[sol.shipments["arrival_day"] > inst.horizon]["cases"].sum()
    add("Transportation timing", "no cases are sent that would arrive after the horizon", late <= tolerance, f"{late:.4f} cases")
    add("Transportation timing", "no shipment is dated outside the horizon", sol.shipments["ship_day"].between(T[0], T[-1]).all())

    in_transit_low, end_in_transit = 0.0, 0.0
    for lane_id in inst.lanes:
        for f in F:
            part = sol.shipments[(sol.shipments["lane_id"] == lane_id) & (sol.shipments["product_id"] == f)]
            L = inst.lanes[lane_id].lead_time
            cumulative = {t: part[part["ship_day"] <= t]["cases"].sum() - part[part["ship_day"] <= t - L]["cases"].sum() for t in T}
            in_transit_low = min(in_transit_low, min(cumulative.values()))
            end_in_transit += cumulative[T[-1]]
    add("Transportation timing", "cases in transit are never negative", in_transit_low >= -tolerance, f"lowest {in_transit_low:.2e}")
    add("Transportation timing", "nothing is left in transit at the end of the horizon", end_in_transit <= tolerance, f"{end_in_transit:.4f} cases")

    # Earliest possible service, derived from stock and lead times without using the solver's numbers.
    reach = _earliest_supply_limit(inst)
    excess = 0.0
    for (k, f), limit in reach.items():
        served_early = sum(received.get((k, f, t), 0.0) for t in limit["days"])
        excess = max(excess, served_early - limit["cases"])
    add("Transportation timing", "markets never receive more than could physically reach them early on", excess <= tolerance, f"largest excess {excess:.2e} cases")

    # Fill rate.
    worst = np.inf
    for k in inst.markets:
        lost = sum(short[k, f, t] for f in F for t in T)
        total = sum(inst.demand[k, f, t] for f in F for t in T)
        rate = 1 - lost / total if total else 1.0
        worst = min(worst, rate - inst.fill_rate[k])
    add("Fill rate", "every market meets its fill-rate target", worst >= -tolerance, f"smallest margin {worst * 100:.4f} percentage points")

    # Objective recomputed from the tables.
    recomputed = (
        sum(inst.unit_cost[p, f] * make[p, f, t] for p in inst.plants for f in F for t in T)
        + sum(inst.holding_cost[n, f] * stock[n, f, t] for n in inst.stock_nodes for f in F for t in T)
        + sum(inst.lanes[r.lane_id].unit_cost * r.cases for r in sol.shipments.itertuples())
        + sum(inst.shortage_penalty[k, f] * short[k, f, t] for k in inst.markets for f in F for t in T)
        + sum(inst.overtime_cost[r.node_id] * r.hours for r in sol.overtime.itertuples())
    )
    gap = abs(recomputed - sol.objective)
    add("Objective", "objective matches a recalculation from the tables", gap <= max(1e-3, 1e-7 * abs(sol.objective)), f"solver {sol.objective:,.4f}, recalculated {recomputed:,.4f}")
    if cross_check_objective is not None:
        gap = abs(cross_check_objective - sol.objective)
        add("Objective", "interior-point solve gives the same objective", gap <= 1e-5 * max(1.0, abs(sol.objective)), f"simplex {sol.objective:,.4f}, interior point {cross_check_objective:,.4f}")
    return checks


def _earliest_supply_limit(inst):
    """Upper limit on what can reach each market within the shortest possible journey.

    Before day (shortest DC-market lead time + 1), only opening pipeline can arrive.
    From DC stock, a market can first be reached on day 1 + its shortest lead time.
    """
    limits = {}
    for k in inst.markets:
        shortest = min(inst.lanes[a].lead_time for a in inst.inbound(k))
        days = [t for t in inst.periods if t <= shortest]
        for f in inst.families:
            pipeline = sum(c for (a, g, d), c in inst.initial_pipeline.items() if g == f and inst.lanes[a].dest == k and d in days)
            limits[(k, f)] = {"days": days, "cases": pipeline}
    return limits


def summarize(checks):
    failed = [c for c in checks if not c.passed]
    return len(checks) - len(failed), len(checks), failed
