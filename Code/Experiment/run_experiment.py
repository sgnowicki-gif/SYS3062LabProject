"""Run the scenarios: 20 one-day replications each (A12, "Runs").

Usage (from the repo root):
    python Code/Experiment/run_experiment.py                    # all scenarios, side by side
    python Code/Experiment/run_experiment.py --scenario busy    # one scenario only
    python Code/Experiment/run_experiment.py --reps 20 --seed 3062 --csv results.csv

Scenarios are defined in scenarios.py.
Replication i uses seed (seed + i), so scenarios run with the same seed
see the same random-number streams (common random numbers).
"""
import argparse
import csv
import sys
from dataclasses import replace
from pathlib import Path
from statistics import fmean, stdev

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # .../Code

from Model import MEASURES, Params, simulate_day, summarize_day  # noqa: E402
from scenarios import SCENARIOS  # noqa: E402

# Two-sided 95% t critical values; the largest df <= n-1 is used (conservative).
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
       8: 2.306, 9: 2.262, 10: 2.228, 14: 2.145, 19: 2.093, 24: 2.064,
       29: 2.045, 39: 2.023, 49: 2.010, 99: 1.984}

COL_WIDTH = 23


def run_replications(params):
    """Run params.n_reps days and return one summary dict per day."""
    return [summarize_day(simulate_day(params, params.base_seed + i))
            for i in range(params.n_reps)]


def confidence_interval(values):
    """(mean, 95% CI half-width) across replications."""
    if len(values) < 2:
        return fmean(values), float("nan")
    t = T95[max(df for df in T95 if df <= len(values) - 1)]
    return fmean(values), t * stdev(values) / len(values) ** 0.5


def format_cell(rows, name):
    """'mean +/- half-width' for one measure in one scenario."""
    mean, half = confidence_interval([r[name] for r in rows])
    return f"{mean:.3f} +/- {half:.3f}"


def print_table(results, per_block=4):
    """One row per measure, one column per scenario (mean +/- 95% CI).
    Printed in blocks of `per_block` scenarios so it fits a terminal."""
    names = list(results)
    for i in range(0, len(names), per_block):
        block = names[i:i + per_block]
        print(f"{'measure':<24}" + "".join(f"{s:>{COL_WIDTH}}" for s in block))
        for name in MEASURES:
            cells = [format_cell(results[s], name) for s in block]
            print(f"{name:<24}" + "".join(f"{c:>{COL_WIDTH}}" for c in cells))
        print()


def write_csv(results, path):
    """Per-replication results for every scenario run, one row per day."""
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["scenario", "rep"] + MEASURES)
        writer.writeheader()
        for scenario, rows in results.items():
            for i, row in enumerate(rows):
                writer.writerow({"scenario": scenario, "rep": i, **row})


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scenario", choices=SCENARIOS,
                    help="run only this scenario (default: all)")
    ap.add_argument("--reps", type=int, default=Params.n_reps)
    ap.add_argument("--seed", type=int, default=Params.base_seed)
    ap.add_argument("--csv", help="optional path for per-replication results")
    return ap.parse_args()


def main():
    args = parse_args()
    names = [args.scenario] if args.scenario else list(SCENARIOS)
    results = {}
    for name in names:
        params = replace(SCENARIOS[name], n_reps=args.reps, base_seed=args.seed)
        results[name] = run_replications(params)
    multipliers = ", ".join(f"{n}: k={SCENARIOS[n].arrival_multiplier}" for n in names)
    print(f"{args.reps} replications per scenario, seeds {args.seed}-"
          f"{args.seed + args.reps - 1} (waits/times in minutes)")
    print(f"Arrival multipliers (A13) -> {multipliers}\n")
    print_table(results)
    if args.csv:
        write_csv(results, args.csv)
        print(f"\nPer-replication results written to {args.csv}")


if __name__ == "__main__":
    main()
