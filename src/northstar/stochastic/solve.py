"""Solve module: the four problems behind VSS and EVPI.

EV    one model with mean demand and expected plant hours. Its stage-1 plan is the "deterministic" plan.
EEV   the EV plan's stage 1 fixed, each scenario's stage 2 solved on its own, then weighted by probability.
WS    each scenario solved on its own with its own stage 1 (perfect information), then weighted.
SP    the stochastic program: one stage 1 for all scenarios, each with its own stage 2.

    VSS  = EEV - SP     what planning for uncertainty is worth, compared with planning for the average
    EVPI = SP - WS      what knowing the future in advance would be worth

Every solve stops at a gap or time limit, so each value has a proven range [lower bound, plan cost].
The ranges of VSS and EVPI follow from those, and are reported with the point values.

SP is started from the EV plan and its EEV recourse, which is a feasible SP plan costing exactly EEV.
If the search ends no better, that plan is kept, so SP <= EEV always holds for the reported plans.
"""
from dataclasses import dataclass, field, replace

import pyomo.environ as pyo

from northstar.integrated import solve as staged
from northstar.milp import solver

from . import model as sm
from . import scenarios as sc


@dataclass
class Run:
    """One solved model with its report."""

    model: object
    report: object


@dataclass
class Problem:
    """A problem's result over all scenarios: per-scenario runs, plus the expected cost and its proven range."""

    name: str
    runs: dict  # scenario id -> Run (for SP, the scenario's block inside the stochastic program)
    expected: float  # probability-weighted plan cost
    lower: float  # proven lower bound on the true value
    stage1: dict = None  # the shared stage-1 plan (EEV, SP); None for WS
    report: object = None  # SP and EV: the single solve's report
    note: str = ""
    extra: dict = field(default_factory=dict)


def _solve(m, s, kind, warm=False):
    threads = s.get("threads") or None
    return solver.solve(m, s[f"{kind}_seconds"], s["mip_gap"], threads=threads, max_nodes=s.get(f"{kind}_nodes"), engine=s["engine"], warmstart=warm)


def _block(inst, setup, res, scenario, s, integer=True):
    return sm.build_scenario(sc.scenario_instance(inst, scenario), setup, res, scenario.capacity_fraction(inst.plants, inst.periods), s, stage1_integer=integer)


def solve_ev(inst, setup, res, scenarios, s):
    demand, frac = sc.mean_scenario(scenarios, inst.plants, inst.periods)
    m = sm.build_scenario(replace(inst, demand=demand), setup, res, frac, s)
    r = _solve(m, s, "ev")
    if not r.has_solution:
        raise RuntimeError(f"The EV problem found no plan: {r.status}")
    return Problem("EV", {0: Run(m, r)}, r.objective, r.bound if r.bound is not None else float("-inf"), sm.stage1_values(m), r)


def whole_trucks(m):
    """Make a scenario's stage-2 truck decisions whole numbers: extra trips, premium trucks and trips sent."""
    for name in ("extra_trips", "extra_trucks", "trips"):
        for v in getattr(m, name).values():
            v.domain = pyo.NonNegativeIntegers


def evaluate(inst, setup, res, scenarios, stage1, s, name="EEV", whole=False):
    """Fix a stage-1 plan and solve every scenario's recourse. Infeasible scenarios make the plan's cost infinite.

    whole: re-solve the recourse with whole extra trips and premium trucks, to measure what the continuous
    truck recourse (S1) leaves out. Used on the final SP and EEV plans.
    """
    runs, expected, lower, infeasible = {}, 0.0, 0.0, []
    for scen in scenarios:
        m = _block(inst, setup, res, scen, s)
        if whole:
            whole_trucks(m)
        sm.fix_stage1(m, stage1)
        r = _solve(m, s, "recourse")
        runs[scen.id] = Run(m, r)
        if not r.has_solution:
            infeasible.append(scen.id)
            continue
        expected += scen.probability * r.objective
        lower += scen.probability * (r.bound if r.bound is not None else r.objective)
    if infeasible:
        return Problem(name, runs, float("inf"), float("inf"), stage1, note=f"no feasible recourse in scenarios {infeasible}")
    return Problem(name, runs, expected, lower, stage1)


def wait_and_see(inst, setup, res, scenarios, s):
    runs, expected, lower = {}, 0.0, 0.0
    for scen in scenarios:
        m = _block(inst, setup, res, scen, s)
        r = _solve(m, s, "ws")
        if not r.has_solution:
            raise RuntimeError(f"Scenario {scen.id} has no plan even with perfect information: {r.status}")
        runs[scen.id] = Run(m, r)
        expected += scen.probability * r.objective
        lower += scen.probability * (r.bound if r.bound is not None else r.objective)
    return Problem("WS", runs, expected, lower)


def solve_sp(inst, setup, res, scenarios, s, start=None):
    """start: a Problem (normally EEV) whose stage 1 and per-scenario recourse form a feasible SP plan."""
    blocks = {scen.id: _block(inst, setup, res, scen, s, integer=False) for scen in scenarios}
    sp = sm.build_sp(blocks, {scen.id: scen.probability for scen in scenarios})
    if start is not None and start.expected < float("inf"):
        for sid, run in start.runs.items():
            staged.restore(blocks[sid], staged.snapshot(run.model))
        for name in sm.STAGE1:
            for i, v in start.stage1[name].items():
                getattr(sp, name)[i].set_value(v)
    r = _solve(sp, s, "sp", warm=start is not None)
    kept_start = start is not None and (not r.has_solution or r.objective > start.expected + 1e-6)
    if kept_start:
        # Keep the starting plan: re-evaluate it inside the stochastic program with everything fixed.
        for sid, run in start.runs.items():
            staged.restore(blocks[sid], staged.snapshot(run.model))
        for name in sm.STAGE1:
            for i, v in start.stage1[name].items():
                getattr(sp, name)[i].fix(v)
        for b in blocks.values():
            for v in b.component_data_objects(pyo.Var):
                if v.value is not None:
                    v.fix()
        bound = r.bound
        r = solver.solve(sp, s["recourse_seconds"], s["mip_gap"], engine=s["engine"])
        r.bound = bound
        r.gap = (r.objective - bound) / r.objective if bound is not None else None
        r.status = "start plan kept"
    if not r.has_solution:
        raise RuntimeError(f"The stochastic program found no plan: {r.status}")
    runs = {sid: Run(b, r) for sid, b in blocks.items()}
    return Problem("SP", runs, r.objective, r.bound if r.bound is not None else float("-inf"), sm.stage1_values(sp), r,
                   note=f"{start.name} kept: the search found nothing cheaper" if kept_start else "", extra={"model": sp})


def group_candidates(inst, setup, res, scenarios, s, groups, eev):
    """Candidate stage-1 plans from small groups of scenarios (sample-average approximation).

    Each group is solved as its own small stochastic program (equal weights within the group, started from
    the EV plan), and the commitments it picks are then scored exactly on ALL scenarios with evaluate().
    A candidate's score is the true expected cost of a plan anyone could follow, so the best score is a
    valid SP plan, and EEV minus it is a proven minimum VSS. Groups are fixed in the config before any run.
    Returns [(group number, group ids, small-SP Problem, scored Problem)].
    """
    by_id = {x.id: x for x in scenarios}
    out = []
    for g, ids in enumerate(groups, start=1):
        members = [by_id[i] for i in ids if i in by_id]
        if not members:
            continue
        sub = [replace(m, probability=1.0 / len(members)) for m in members]
        start = Problem("EEV on group", {m.id: eev.runs[m.id] for m in members}, sum(x.probability * scenario_cost(eev.runs[x.id]) for x in sub), 0.0, eev.stage1)
        small = solve_sp(inst, setup, res, sub, {**s, "sp_seconds": s["group_seconds"]}, start=start)
        scored = evaluate(inst, setup, res, scenarios, small.stage1, s, name=f"Group {g} plan")
        out.append((g, [m.id for m in members], small, scored))
    return out


def scenario_cost(run):
    """A scenario's own plan cost, read from its block (inside SP the report's objective is the expectation)."""
    return float(pyo.value(run.model.cost_total))


def values(ev, eev, ws, sp):
    """VSS and EVPI with their proven ranges."""
    return {
        "EV": ev.expected, "EV lower bound": ev.lower,
        "EEV": eev.expected, "EEV lower bound": eev.lower,
        "WS": ws.expected, "WS lower bound": ws.lower,
        "SP": sp.expected, "SP lower bound": sp.lower,
        "VSS": eev.expected - sp.expected, "VSS low": eev.lower - sp.expected, "VSS high": eev.expected - sp.lower,
        "EVPI": sp.expected - ws.expected, "EVPI low": sp.lower - ws.expected, "EVPI high": sp.expected - ws.lower,
        "VSS % of EEV": (eev.expected - sp.expected) / eev.expected, "EVPI % of SP": (sp.expected - ws.expected) / sp.expected,
    }
