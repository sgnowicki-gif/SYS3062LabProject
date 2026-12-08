"""main.py - run ONE parameter/system configuration (A12, "Runs").

Runs 20 one-day replications of a single configuration and prints each
measure as mean +/- 95% confidence interval. To run every configuration
side by side, use scenario.py, which calls the functions in this file.

Usage (from the repo root):
    python Code/Experiment/main.py                                  # baseline
    python Code/Experiment/main.py --arrival-multiplier 1.5         # busy day (A13)
    python Code/Experiment/main.py --arrival-multiplier 1.5 --bag-servers 3   # A13 + A14
    python Code/Experiment/main.py --arrival-multiplier 1.5 --bag-servers 3 --on-demand  # A15
    python Code/Experiment/main.py --reps 20 --seed 3062 --csv results.csv

All other parameters come from the configuration file Code/Model/params.py.
Replication i uses seed (seed + i).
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

COL_WIDTH = 23


def run_configuration(params):
    """Run params.n_reps days of one configuration; one summary dict per day."""
    return [summarize_day(simulate_day(params, params.base_seed + i))
            for i in range(params.n_reps)]


def confidence_interval(values):
    """(mean, 95% CI half-width) across replications."""
    if len(values) < 2:
        return fmean(values), float("nan")
    t = T95[max(df for df in T95 if df <= len(values) - 1)]
    return fmean(values), t * stdev(values) / len(values) ** 0.5


def format_cell(rows, name):
    """'mean +/- half-width' for one measure in one configuration."""
    mean, half = confidence_interval([r[name] for r in rows])
    return f"{mean:.3f} +/- {half:.3f}"


def print_table(results, per_block=4):
    """One row per measure, one column per configuration (mean +/- 95% CI).
    Printed in blocks of `per_block` columns so it fits a terminal."""
    names = list(results)
    for i in range(0, len(names), per_block):
        block = names[i:i + per_block]
        print(f"{'measure':<24}" + "".join(f"{s:>{COL_WIDTH}}" for s in block))
        for name in MEASURES:
            cells = [format_cell(results[s], name) for s in block]
            print(f"{name:<24}" + "".join(f"{c:>{COL_WIDTH}}" for c in cells))
        print()


def write_csv(results, path):
    """Per-replication results, one row per (configuration, day)."""
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["scenario", "rep"] + MEASURES)
        writer.writeheader()
        for scenario, rows in results.items():
            for i, row in enumerate(rows):
                writer.writerow({"scenario": scenario, "rep": i, **row})


def print_header(reps, seed):
    print(f"{reps} replications per configuration, seeds {seed}-{seed + reps - 1} "
          f"(waits/times in minutes)\n")


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--arrival-multiplier", type=float,
                    default=Params.arrival_multiplier, help="A13 arrival-rate multiplier k")
    ap.add_argument("--bag-servers", type=int, default=Params.n_bag_servers,
                    help="number of bag check servers (A4; A14 experiment = 3)")
    ap.add_argument("--on-demand", action="store_true",
                    help="A15: server 3 opens/closes with the line (needs --bag-servers 3)")
    ap.add_argument("--reps", type=int, default=Params.n_reps)
    ap.add_argument("--seed", type=int, default=Params.base_seed)
    ap.add_argument("--csv", help="optional path for per-replication results")
    return ap.parse_args()


def main():
    args = parse_args()
    params = replace(Params(), arrival_multiplier=args.arrival_multiplier,
                     n_bag_servers=args.bag_servers, bag3_on_demand=args.on_demand,
                     n_reps=args.reps, base_seed=args.seed)
    label = f"k={params.arrival_multiplier}, {params.n_bag_servers} bag"
    label += " (on demand)" if params.bag3_on_demand else ""
    results = {label: run_configuration(params)}
    print_header(params.n_reps, params.base_seed)
    print_table(results)
    if args.csv:
        write_csv(results, args.csv)
        print(f"Per-replication results written to {args.csv}")


if __name__ == "__main__":
    main()
