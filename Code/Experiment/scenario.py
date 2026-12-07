"""scenario.py - run main.py across every configuration we examine.

The configurations (scenarios) are listed below; Docs/Scenarios.txt describes
them. Each one is the configuration file's defaults (Code/Model/params.py)
with only the listed settings changed.

Usage (from the repo root):
    python Code/Experiment/scenario.py                        # all, side by side
    python Code/Experiment/scenario.py --only busy busy_3bag  # a subset
    python Code/Experiment/scenario.py --csv all_results.csv
"""
import argparse
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # .../Code

from Model import Params  # noqa: E402
from main import print_header, print_table, run_configuration, write_csv  # noqa: E402

# name -> settings that differ from params.py.
#   arrival_multiplier = k (A13); n_bag_servers = bag check servers (A4, A14).
SCENARIOS = {
    "baseline":         {},                                                # A1-A12
    "baseline_3bag":    {"n_bag_servers": 3},                              # A14
    "busy":             {"arrival_multiplier": 1.5},                       # A13
    "busy_3bag":        {"arrival_multiplier": 1.5, "n_bag_servers": 3},   # A13+A14
    "stress_1.75":      {"arrival_multiplier": 1.75},                      # A13
    "stress_1.75_3bag": {"arrival_multiplier": 1.75, "n_bag_servers": 3},  # A13+A14
    "stress_2.0":       {"arrival_multiplier": 2.0},                       # A13
    "stress_2.0_3bag":  {"arrival_multiplier": 2.0, "n_bag_servers": 3},   # A13+A14
}


def scenario_params(name, reps, seed):
    """Params for one named scenario."""
    return replace(Params(), n_reps=reps, base_seed=seed, **SCENARIOS[name])


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", nargs="+", choices=SCENARIOS,
                    help="run only these scenarios (default: all)")
    ap.add_argument("--reps", type=int, default=Params.n_reps)
    ap.add_argument("--seed", type=int, default=Params.base_seed)
    ap.add_argument("--csv", help="optional path for per-replication results")
    return ap.parse_args()


def main():
    args = parse_args()
    names = args.only or list(SCENARIOS)
    results = {n: run_configuration(scenario_params(n, args.reps, args.seed))
               for n in names}
    print_header(args.reps, args.seed)
    print_table(results)
    if args.csv:
        write_csv(results, args.csv)
        print(f"Per-replication results written to {args.csv}")


if __name__ == "__main__":
    main()
