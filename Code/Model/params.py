"""Model parameters for the CHO check-in / TSA model.

Every value cites the assumption ID it implements (Docs/Assumptions.txt).
Time unit inside the model is MINUTES, with t = 0 meaning 4:00 am.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    # A1: open 4:00 am (t=0); arrivals stop 8:00 pm; queues cleared 8:30 pm.
    arrival_end: float = 960.0
    close_time: float = 990.0

    # A2: P(passenger has a checked bag), Bernoulli.
    p_bag: float = 0.45

    # A4: two bag-check servers (shared queue); A14 experiment uses three.
    # A5: two security lanes.
    n_bag_servers: int = 2
    n_lanes: int = 2

    # A6: lane 2 opens when waiting queue > 10, closes when waiting queue < 3.
    lane2_open_above: int = 10
    lane2_close_below: int = 3

    # A15: on-demand third bag server (only with n_bag_servers = 3). Starts
    # closed; opens when waiting queue > 3, closes when waiting queue < 1.
    bag3_on_demand: bool = False
    bag3_open_above: int = 3
    bag3_close_below: int = 1

    # A9: inter-arrival Burr 4p (scale, c, d, loc), minutes.
    burr_scale: float = 2.08
    burr_c: float = 1.76
    burr_d: float = 5.37
    burr_loc: float = -0.05

    # A13: arrival-rate multiplier k; inter-arrival times are divided by k.
    arrival_multiplier: float = 1.0

    # A10: bag-check service lognormal (log-mean, log-sd), seconds.
    bag_mu: float = 4.64
    bag_sigma: float = 0.29

    # A11: security service generalized gamma (scale, d, p), seconds.
    sec_scale: float = 24.72
    sec_d: float = 3.77
    sec_p: float = 3.02

    # A12 / Runs: one replication = one day; 20 replications.
    n_reps: int = 20
    base_seed: int = 3062
