"""Named scenarios for the experiment (Docs/Scenarios.txt).

Each scenario is a Params object. Add new scenarios here so every setting
that differs from the baseline lives in one place.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # .../Code

from Model import Params  # noqa: E402

SCENARIOS = {
    # Baseline: all assumptions A1-A12 as written, k = 1.
    "baseline": Params(),
    # A14: experiment - third bag check server, normal day.
    "baseline_3bag": Params(n_bag_servers=3),
    # A13: busy day, 1.5x as many arrivals spread evenly over the day.
    "busy": Params(arrival_multiplier=1.5),
    # A13 + A14: experiment on a busy day.
    "busy_3bag": Params(arrival_multiplier=1.5, n_bag_servers=3),
    # A13 stress tests, current (2 servers) and experiment (A14, 3 servers).
    "stress_1.75": Params(arrival_multiplier=1.75),
    "stress_1.75_3bag": Params(arrival_multiplier=1.75, n_bag_servers=3),
    "stress_2.0": Params(arrival_multiplier=2.0),
    "stress_2.0_3bag": Params(arrival_multiplier=2.0, n_bag_servers=3),
}
