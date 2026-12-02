"""Run the baseline experiment: 20 one-day replications (A12, "Runs").

Usage (from the repo root):
    python Code/Experiment/run_experiment.py
    python Code/Experiment/run_experiment.py --reps 20 --seed 3062 --csv results.csv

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

# Two-sided 95% t critical values; the largest df <= n-1 is used (conservative).
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
       8: 2.306, 9: 2.262, 10: 2.228, 14: 2.145, 19: 2.093, 24: 2.064,
       29: 2.045, 39: 2.023, 49: 2.010, 99: 1.984}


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


def print_table(rows):
    print(f"{'measure':<24}{'mean':>12}{'95% CI +/-':>14}")
    for name in MEASURES:
        mean, half = confidence_interval([r[name] for r in rows])
        print(f"{name:<24}{mean:>12.3f}{half:>14.3f}")


def write_csv(rows, path):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["rep"] + MEASURES)
        writer.writeheader()
        for i, row in enumerate(rows):
            writer.writerow({"rep": i, **row})


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reps", type=int, default=Params.n_reps)
    ap.add_argument("--seed", type=int, default=Params.base_seed)
    ap.add_argument("--csv", help="optional path for per-replication results")
    args = ap.parse_args()
    params = replace(Params(), n_reps=args.reps, base_seed=args.seed)
    rows = run_replications(params)
    print(f"Baseline, {params.n_reps} replications (waits/times in minutes)\n")
    print_table(rows)
    if args.csv:
        write_csv(rows, args.csv)
        print(f"\nPer-replication results written to {args.csv}")


if __name__ == "__main__":
    main()
