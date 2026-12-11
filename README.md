# NorthStar: Multi-Echelon Supply Chain Optimization

Integrated production and distribution planning for a multi-echelon supply chain (the NorthStar case). The project builds and compares several optimization approaches on the same data, from classical LP/MILP formulations to stochastic, risk-averse (CVaR) and rolling-horizon planning.

## Methods covered

| Area | What it does |
|---|---|
| LP / Simplex | Linear programming formulation and a simplex implementation |
| MILP | Mixed-integer formulation of the planning problem |
| Duality | Dual values and sensitivity analysis |
| Dynamic programming | DP-based planning |
| Heuristic H14 | Heuristic solution, with a CPLEX-backed variant for comparison |
| Stochastic programming | Scenario-based model (EV, WS, EEV, SP, value of the stochastic solution) |
| CVaR | Risk-averse planning across a range of lambda values |
| Rolling horizon | Re-planning over a moving window |
| Integrated model | Combined production and distribution planning |
| Late delivery / scalability | Service-level analysis and solver scaling tests |

## Project structure

```
.
├── config/          # JSON configuration (data_config, assumption_register, test_catalog)
├── data/            # Input data and data-pipeline outputs
├── src/             # Core library: models, solvers, data handling
├── stochastic/      # Stochastic and scenario-based modelling code
├── scripts/         # Entry points (run_*.py), one per method or task
├── tests/           # Automated test suite
├── tools/           # Helper utilities (report and speaker-script builders, etc.)
├── excel/           # Excel inputs and outputs
├── matlab/          # MATLAB code
├── experiments/     # Experimental and exploratory runs
├── figures/         # Figures used in reports and slides
├── reports/         # Written reports
├── docs/            # Documentation, problem statement and slides
├── results/         # Generated outputs (not tracked by git)
├── archive/         # Old zips and raw run data (not tracked by git)
├── requirements.txt
├── .gitignore
└── .gitattributes
```

`results/`, `archive/`, `.venv/` and `__pycache__/` are generated or local-only and are excluded by `.gitignore`.

## Setup

1. Clone the repository:

   ```bash
   git clone https://github.com/Amantiw-rayq/Multi_Echelon_Supply_Chain_Optimization.git
   cd Multi_Echelon_Supply_Chain_Optimization
   ```

2. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   # source .venv/bin/activate   # macOS / Linux
   ```

3. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. **CPLEX (optional, needed for the CPLEX-based runs).** Install IBM CPLEX Optimization Studio separately and make sure its Python API (`cplex` / `docplex`) is available in the virtual environment. A license is required for models above the community-edition size limits.

## Running the project

Run all commands from the project root.

```bash
python -m scripts.run_data_pipeline   # build input data
python -m scripts.run_baseline        # baseline plan
python -m scripts.run_lp              # LP model
python -m scripts.run_simplex         # simplex implementation
python -m scripts.run_milp            # MILP model
python -m scripts.run_duality         # duality and sensitivity
python -m scripts.run_dp              # dynamic programming
python -m scripts.run_h14             # H14 heuristic
python -m scripts.run_h14_cplex       # H14 vs CPLEX
python -m scripts.run_stochastic      # stochastic programming
python -m scripts.run_cvar            # CVaR (risk-averse) planning
python -m scripts.run_rolling         # rolling horizon
python -m scripts.run_integrated      # integrated production-distribution model
python -m scripts.run_late_delivery   # late-delivery analysis
python -m scripts.run_scalability     # scalability tests
python -m scripts.run_excel           # Excel export
python -m scripts.run_task8           # Task 8 (CVaR)
python -m scripts.run_task9           # Task 9 (H14 and rolling horizon)
python -m scripts.run_all_solves      # run every solve
```

Outputs are written to `results/`.

## Testing

```bash
python -m scripts.run_all_tests
```

The test catalog is defined in `config/test_catalog.json`, and each run is logged. The latest run passed all 4,567 tests.

## Configuration

- `config/data_config.json`: data sources and model parameters
- `config/assumption_register.json`: documented modelling assumptions
- `config/test_catalog.json`: catalog of tests and checks

## Documentation

Problem statement, slides and reports are in `docs/` and `reports/`. Figures are in `figures/`.

## Authors

- Aman Tiwari
- Jayaram

Developed as part of a Semester 5 course project on multi-echelon supply chain optimization.