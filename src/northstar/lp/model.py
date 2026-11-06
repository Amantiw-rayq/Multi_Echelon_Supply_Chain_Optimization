"""Formulation module: the LP as a Pyomo model. See docs/lp_formulation.md.

Every quantity is in cases. Every balance reads:
    stock today = stock yesterday + cases coming in today - cases going out today
"""
import pyomo.environ as pyo


def arrivals(model, inst, node, family, day):
    """Cases reaching a node on a day: shipments sent L days earlier, plus opening pipeline.

    This one function is what enforces lead times. A shipment sent on day s can
    only appear here on day s + L, because no other term refers to it.
    """
    total = 0.0
    for lane_id in inst.inbound(node):
        sent_on = day - inst.lanes[lane_id].lead_time
        if sent_on >= 1:
            total += model.ship[lane_id, family, sent_on]
        total += inst.initial_pipeline.get((lane_id, family, day), 0.0)
    return total


def departures(model, inst, node, family, day):
    """Cases leaving a node on a day. Shipments too late to arrive don't exist."""
    return sum(model.ship[a, family, day] for a in inst.outbound(node) if inst.can_ship(a, day))


def build_model(inst):
    m = pyo.ConcreteModel(name="NorthStar_Layer1_LP")
    T, F = inst.periods, inst.families
    opts = inst.options

    # Decision variables, all continuous and non-negative.
    m.make = pyo.Var(inst.plants, F, T, domain=pyo.NonNegativeReals)  # x: cases produced
    ship_index = [(a, f, t) for a in inst.lanes for f in F for t in T if inst.can_ship(a, t)]
    m.ship = pyo.Var(ship_index, domain=pyo.NonNegativeReals)  # y: cases dispatched
    m.stock = pyo.Var(inst.stock_nodes, F, T, domain=pyo.NonNegativeReals)  # I: end-of-day cases
    m.short = pyo.Var(inst.markets, F, T, domain=pyo.NonNegativeReals)  # u: lost sales
    if opts.overtime:
        m.overtime = pyo.Var(inst.plants, T, domain=pyo.NonNegativeReals)  # o: line hours

    def previous_stock(n, f, t):
        return inst.initial_inventory[n, f] if t == 1 else m.stock[n, f, t - 1]

    # (1) Plant inventory balance.
    def plant_balance(m, p, f, t):
        return m.stock[p, f, t] == previous_stock(p, f, t) + m.make[p, f, t] - departures(m, inst, p, f, t)

    m.plant_balance = pyo.Constraint(inst.plants, F, T, rule=plant_balance)

    # (2) DC inventory balance.
    def dc_balance(m, d, f, t):
        return m.stock[d, f, t] == previous_stock(d, f, t) + arrivals(m, inst, d, f, t) - departures(m, inst, d, f, t)

    m.dc_balance = pyo.Constraint(inst.dcs, F, T, rule=dc_balance)

    # (3) Market demand balance.
    def market_balance(m, k, f, t):
        served_or_lost = arrivals(m, inst, k, f, t) + m.short[k, f, t]
        if not opts.market_stock:
            return served_or_lost == inst.demand[k, f, t]
        return m.stock[k, f, t] == previous_stock(k, f, t) + served_or_lost - inst.demand[k, f, t]

    m.market_balance = pyo.Constraint(inst.markets, F, T, rule=market_balance)

    # Lost sales can't exceed demand. Implied without market stock; ruling A6 requires it with.
    def short_limit(m, k, f, t):
        return m.short[k, f, t] <= inst.demand[k, f, t]

    m.short_limit = pyo.Constraint(inst.markets, F, T, rule=short_limit)

    # (6) Plant production capacity, in line hours per day.
    def capacity(m, p, t):
        hours = sum(inst.hours_per_case[p, f] * m.make[p, f, t] for f in F)
        extra = m.overtime[p, t] if opts.overtime else 0.0
        return hours <= inst.line_hours[p] + extra

    m.capacity = pyo.Constraint(inst.plants, T, rule=capacity)

    if opts.overtime:
        m.overtime_cap = pyo.Constraint(inst.plants, T, rule=lambda m, p, t: m.overtime[p, t] <= inst.overtime_cap[p])

    # (7, 8) Plant and DC storage capacity (and markets, if they can hold stock).
    m.storage_limit = pyo.Constraint(inst.stock_nodes, T, rule=lambda m, n, t: sum(m.stock[n, f, t] for f in F) <= inst.storage[n])

    if opts.dock:
        receiving = [n for n in [*inst.dcs, *inst.markets] if inst.inbound(n)]

        def dock_limit(m, n, t):
            received = sum(arrivals(m, inst, n, f, t) for f in F)
            if isinstance(received, (int, float)):  # day 1 can hold pipeline only, with no variables
                return pyo.Constraint.Feasible if received <= inst.dock[n] else pyo.Constraint.Infeasible
            return received <= inst.dock[n]

        m.dock_limit = pyo.Constraint(receiving, T, rule=dock_limit)

    # Stock left at the end of the horizon, to prepare for day 22.
    if opts.ending_stock:
        targets = [(n, f) for n in inst.stock_nodes for f in F if inst.ending_stock.get((n, f), 0.0) > 0]
        m.ending_stock = pyo.Constraint(targets, rule=lambda m, n, f: m.stock[n, f, inst.horizon] >= inst.ending_stock[n, f])

    # (9) Market fill rate over the whole horizon, per market.
    def fill_rate(m, k):
        lost = sum(m.short[k, f, t] for f in F for t in T)
        total = sum(inst.demand[k, f, t] for f in F for t in T)
        return lost <= (1 - inst.fill_rate[k]) * total

    m.fill_rate = pyo.Constraint(inst.markets, rule=fill_rate)

    # Cost parts are kept separate so results can report each one.
    m.cost_production = pyo.Expression(expr=sum(inst.unit_cost[p, f] * m.make[p, f, t] for p in inst.plants for f in F for t in T))
    m.cost_holding = pyo.Expression(expr=sum(inst.holding_cost[n, f] * m.stock[n, f, t] for n in inst.stock_nodes for f in F for t in T))
    m.cost_transport = pyo.Expression(expr=sum(inst.lanes[a].unit_cost * m.ship[a, f, t] for a, f, t in ship_index))
    m.cost_shortage = pyo.Expression(expr=sum(inst.shortage_penalty[k, f] * m.short[k, f, t] for k in inst.markets for f in F for t in T))
    m.cost_overtime = pyo.Expression(expr=sum(inst.overtime_cost[p] * m.overtime[p, t] for p in inst.plants for t in T) if opts.overtime else 0.0)
    m.total_cost = pyo.Objective(
        expr=m.cost_production + m.cost_holding + m.cost_transport + m.cost_shortage + m.cost_overtime,
        sense=pyo.minimize,
    )
    return m
