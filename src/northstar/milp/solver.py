"""Solver module: run HiGHS directly on a MILP and report status, bound, gap, nodes and time.

HiGHS is called through Pyomo's LP-format-free direct interface, so the Pyomo model stays the
single source of truth. A solution is loaded whenever one exists, and is_optimal says whether
it was proved optimal, so a time-limited run can never be mistaken for an optimal one.
"""
import math
import time
from dataclasses import dataclass

import pyomo.environ as pyo
from pyomo.contrib.appsi.base import TerminationCondition
from pyomo.contrib.appsi.solvers.highs import Highs


@dataclass
class MILPReport:
    status: str  # optimal, maxTimeLimit, infeasible, ...
    is_optimal: bool  # proved optimal to the requested gap
    has_solution: bool
    objective: float | None
    bound: float | None  # best proven lower bound
    gap: float | None  # (objective - bound) / objective
    nodes: int | None
    seconds: float


def solve(model, time_limit=600.0, gap=1e-4, threads=None, max_nodes=None, options=None, warmstart=False):
    """time_limit is a safety net. max_nodes is the repeatable stop: with fixed threads, a run doesn't depend on speed."""
    solver = Highs()
    solver.config.load_solution = False
    solver.config.stream_solver = False
    solver.config.time_limit = float(time_limit)
    solver.config.mip_gap = gap
    solver.config.warmstart = warmstart  # start from the variables' current values, if they form a feasible plan
    solver.highs_options = {"output_flag": False, "random_seed": 1, "mip_abs_gap": 1e-6}
    if threads:
        solver.highs_options["threads"] = threads
    if max_nodes:
        solver.highs_options["mip_max_nodes"] = int(max_nodes)
    if options:
        solver.highs_options.update(options)  # extra HiGHS settings, such as mip_heuristic_effort
    start = time.perf_counter()
    result = solver.solve(model)
    seconds = time.perf_counter() - start

    optimal = result.termination_condition == TerminationCondition.optimal
    objective = bound = relative = nodes = None
    has_solution = result.best_feasible_objective is not None and math.isfinite(result.best_feasible_objective)
    if has_solution:
        result.solution_loader.load_vars()
        objective = float(pyo.value(model.total_cost))
    info = solver._solver_model.getInfo()
    if math.isfinite(info.mip_dual_bound):
        bound = float(info.mip_dual_bound)
    nodes = int(info.mip_node_count)
    if objective is not None and bound is not None:
        relative = abs(objective - bound) / max(abs(objective), 1e-9)
    return MILPReport(result.termination_condition.name, optimal, has_solution, objective, bound, relative, nodes, seconds)


def relaxation_bound(model):
    """Objective with binaries relaxed to [0, 1]: what the formulation proves on its own."""
    relaxed = pyo.TransformationFactory("core.relax_integer_vars").create_using(model)
    solver = Highs()
    solver.config.stream_solver = False
    solver.highs_options = {"output_flag": False}
    result = solver.solve(relaxed)
    return float(result.best_feasible_objective)
