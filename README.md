# NorthStar: integrated production-distribution planning under uncertainty

HS3102 project, Team 15. **Current stage: data layer, Layer 1 LP, Layer 2 duality analysis, Layer 3 revised simplex, Layer 4 lot-sizing MILP, the Week 5 siloed baseline (provisional) and the Layer 5 integrated workforce and transport MILP. No stochastic models exist yet.**

NorthStar Consumer Goods is fictional. Demand history comes from real M5 Walmart data; all operational parameters are synthetic or drawn from published ranges and are documented.

## Run it

Use the project environment in `.venv`, which has every package, including Pyomo and HiGHS. The `python` found first on this machine's PATH (MSYS2) doesn't have them. To recreate it, run `python -m venv .venv` with the Windows Python install, then `.venv\Scripts\python.exe -m pip install -r requirements.txt`.

```powershell
.venv\Scripts\python.exe run_data_pipeline.py all         # generate, validate, report
.venv\Scripts\python.exe run_lp.py                        # hand examples, then the LP
.venv\Scripts\python.exe run_duality.py                   # duals, shadow prices, sensitivity
.venv\Scripts\python.exe run_simplex.py                   # revised simplex benchmark, uses MATLAB if found
.venv\Scripts\python.exe run_milp.py                      # lot-sizing MILP, about 25 minutes; results in results/milp
.venv\Scripts\python.exe run_baseline.py                  # siloed baseline, after run_milp.py; results in results/baseline
.venv\Scripts\python.exe run_integrated.py --solve         # Layer 5, about an hour; without --solve it re-checks saved plans
.venv\Scripts\python.exe run_late_delivery.py --solve       # Additional Task 1; without --solve it re-runs LP, 4b, sensitivity and re-checks Layer 5
.venv\Scripts\python.exe run_stochastic.py --solve          # Task 7 (needs CPLEX: see docs/stochastic_formulation.md); without --solve: scenarios, hand examples, feasibility, re-check saved plans
.venv\Scripts\python.exe tools\probe_stochastic.py --engine cplex   # Task 7 timing probe for a solver
.venv\Scripts\python.exe run_cvar.py --solve                # Task 8 CVaR (after Task 7's run); without --solve: CVaR checks, re-check saved plans
.venv\Scripts\python.exe run_all_solves.py                  # Tasks 7 then 8 in one go (server); set N_JOBS (cores) at the top of the file
.venv\Scripts\python.exe run_rolling.py --solve            # Task 9 rolling horizon (CPLEX); without --solve: checks, re-check saved results
.venv\Scripts\python.exe run_task9.py                       # Task 9 in one go; set N_JOBS at the top of the file
.venv\Scripts\python.exe run_research.py                    # the six research questions, from every task's results
.venv\Scripts\python.exe run_dp.py                          # Task 10A dynamic program (single DC), DP vs MILP, (s, S) check
.venv\Scripts\python.exe run_scalability.py                 # Task 10B scalability (about 40 min, HiGHS)
.venv\Scripts\python.exe tools\build_final_report.py        # Task 10C final report (reports/NorthStar_final_report.pdf)
.venv\Scripts\python.exe run_excel.py                     # assumptions document and Excel model
powershell -ExecutionPolicy Bypass -File tools\verify_excel.ps1   # tests the workbook in Excel
.venv\Scripts\python.exe -m unittest discover -s tests    # run after the above
```

`run_data_pipeline.py` and `run_lp.py` exit with status 1 if any validation check fails. The M5 archive must be at `data/raw/m5/m5-forecasting-accuracy.zip`; see `docs/references.md` for its source and checksum.

## Test logs

To run every test in the project and log it, with conditions, expected and obtained values, results and interpretations:

```powershell
.venv\Scripts\python.exe run_all_tests.py --commit
```

- `results/test_logs/latest/test_log.md`: the newest run, in readable form
- `results/test_logs/latest/test_log.csv`: the same, for filtering
- `results/test_logs/history.md`: one row per run
- `docs/project_history.md`: what happened before logging began

## Folder structure

```
matheconproject/
├── README.md
├── requirements.txt              pinned package versions
├── run_data_pipeline.py          command-line entry point
├── config/data_config.json       every parameter and seed
├── config/assumption_register.json  source for the assumptions document and Excel sheet
├── excel/NorthStar_LP_Model.xlsx    live Excel version of the LP
├── run_excel.py                  builds the assumptions document and workbook
├── tools/verify_excel.ps1        tests the workbook in real Excel
├── data/
│   ├── raw/m5/                   M5 archive, unchanged
│   ├── final/                    the 13 CSV files (base case)
│   ├── sensitivity/              presets that replace some base files
│   └── metadata/                 calibration, checksums, day-of-week and SNAP terms
├── docs/
│   ├── data_dictionary.md        generated: columns, types, units, keys, examples
│   ├── assumptions.md            generated: every assumption and how it was validated
│   ├── decisions.md              formulation and method rulings
│   ├── lp_formulation.md         Layer 1 equations, examples and findings
│   ├── duality.md                Layer 2 dual derivation, shadow prices, sensitivity
│   ├── revised_simplex.md        Layer 3 theory, worked example and benchmark
│   ├── fill_rate_diagnostic.md   why the fill-rate constraint doesn't bind
│   ├── project_history.md        chronology, including before logging began
│   ├── deck_formulation.md       the deck's equations, uncorrected
│   ├── schedule.md               revised 15-week schedule
│   └── references.md             sources and what was verified
├── experiments/                  one-off tests, such as the forecast trend test
├── results/lp/                   LP summary, validation report, schedules per case, charts
├── results/duality/              Layer 2 tables and charts
├── results/simplex/              Layer 3 benchmark, iteration logs, verification report
├── results/fill_rate_diagnostic/ fill-rate diagnostic tables and charts
├── results/test_logs/            every test, run by run
├── matlab/                       MATLAB simplex and benchmark script
├── src/northstar/simplex/        standard form, revised simplex, instances
├── results/data_summary/
│   ├── validation_report*.md     generated, one per case
│   ├── summary_statistics.md     generated
│   ├── demand_statistics.csv     generated
│   └── figures/                  six generated charts
├── src/northstar/data/
│   ├── schema.py                 definition of the 13 tables
│   ├── m5.py                     real data extraction
│   ├── demand.py                 forecasts, error model, scenarios, outages
│   ├── parameters.py             network, production, labor, fleet, inventory
│   ├── generate.py               builds and writes all tables
│   ├── validate.py               automated checks
│   └── report.py                 statistics, figures, dictionary
├── src/northstar/lp/             data, model, solver, results, validation, examples, reporting
├── run_lp.py                     Layer 1 entry point
└── tests/                        fault injection, hand examples, leakage, reproducibility
```

## Key rule for later stages

Only `demand_history` rows with `split = train` may be used for fitting. Rows with `split = holdout` are the real demand for days 1–21, kept for out-of-sample testing.
