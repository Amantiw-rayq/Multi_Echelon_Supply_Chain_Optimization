"""Run Task 9 (rolling horizon, one-shot plan, siloed rules, 5 experiments, scalability sweep). Windows and Linux.

    Set N_JOBS below, then run:
        .venv\\Scripts\\python.exe run_task9.py      (Windows)
        .venv/bin/python run_task9.py              (Linux)

Steps: a quick check (no CPLEX needed), then the full run. Output is shown live and saved to results/run_task9.log.
"""
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# ------------------------------------------------------------------------------------------------
N_JOBS = 3  # how many experiments run at the same time; each solve gets cores / N_JOBS threads
# ------------------------------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent


def step(title, args):
    (ROOT / "results").mkdir(exist_ok=True)
    head = f"=== {title}: started {datetime.now():%Y-%m-%d %H:%M} ==="
    print("\n" + head, flush=True)
    start = time.time()
    with open(ROOT / "results" / "run_task9.log", "a", encoding="utf-8") as fh:
        fh.write("\n" + head + "\n")
        proc = subprocess.Popen([sys.executable, "-u", *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        for line in proc.stdout:
            print(line, end="", flush=True)
            fh.write(line)
            fh.flush()
        code = proc.wait()
        tail = f"=== {title}: finished {datetime.now():%Y-%m-%d %H:%M} after {(time.time() - start) / 3600:.2f} h, exit code {code} ==="
        fh.write(tail + "\n")
    print(tail, flush=True)
    return code


def main():
    print(f"Running {N_JOBS} experiments at a time, each solve with about {max(1, (os.cpu_count() or 1) // N_JOBS)} of {os.cpu_count()} logical cores", flush=True)
    if step("Quick check", ["run_rolling.py"]) != 0:
        sys.exit("The quick check failed, so nothing was solved. Send back results/run_task9.log.")
    code = step("Task 9 run", ["run_rolling.py", "--solve", "--workers", str(int(N_JOBS))])
    print("\nAll done. Zip the results/rolling folder (and results/run_task9.log, results/solver_logs) and send it back." if code == 0
          else "\nTask 9 ended with an error. Send back results/run_task9.log.")


if __name__ == "__main__":
    main()
