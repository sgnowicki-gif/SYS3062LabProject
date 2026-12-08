"""Per-day performance measures (Docs/Assumptions.txt, "Measures").

Waits and times are reported in MINUTES.
Percentiles (p90) are computed within each day, then averaged over replications.
Utilization and fraction-open use the day length = 4:00 am until the last
passenger leaves (always >= 8:30 pm).
"""
from statistics import fmean, quantiles

MEASURES = [
    "arrivals", "completed", "turned_away",
    "mean_wait_bag_check", "p90_wait_bag_check",
    "mean_wait_security", "p90_wait_security",
    "mean_time_in_system", "p90_time_in_system",
    "util_bag_check", "util_lane1", "util_lane2",
    "max_queue_bag_check", "max_queue_security", "frac_day_lane2_open",
    "frac_day_bag3_open",
]


def summarize_day(sim):
    """Turn one finished DaySimulation into a dict keyed by MEASURES."""
    pax, bag, sec = sim.passengers, sim.stations["bag_check"], sim.stations["security"]
    day = sim.now
    bag_waits, sec_waits = _waits(pax, "bag_check"), _waits(pax, "security")
    in_system = [p.security_end - p.arrival for p in pax if p.security_end is not None]
    return {
        "arrivals": len(pax),
        "completed": len(in_system),
        "turned_away": sum(p.turned_away for p in pax),
        "mean_wait_bag_check": _safe_mean(bag_waits),
        "p90_wait_bag_check": percentile(bag_waits, 90),
        "mean_wait_security": _safe_mean(sec_waits),
        "p90_wait_security": percentile(sec_waits, 90),
        "mean_time_in_system": _safe_mean(in_system),
        "p90_time_in_system": percentile(in_system, 90),
        "util_bag_check": sum(bag.busy_time) / (bag.n_servers * day),
        "util_lane1": sec.busy_time[0] / day,
        "util_lane2": sec.busy_time[1] / day,
        "max_queue_bag_check": bag.max_queue,
        "max_queue_security": sec.max_queue,
        "frac_day_lane2_open": sec.open_time[1] / day,
        "frac_day_bag3_open": bag.open_time[2] / day if bag.n_servers >= 3 else 0.0,
    }


def _waits(passengers, station_name):
    """Queue waits of passengers who STARTED service at the station."""
    start, queue_in = f"{station_name}_start", f"{station_name}_queue_in"
    return [getattr(p, start) - getattr(p, queue_in)
            for p in passengers if getattr(p, start) is not None]


def percentile(values, q):
    """q-th percentile (linear interpolation); 0.0 for an empty list."""
    if len(values) < 2:
        return values[0] if values else 0.0
    return quantiles(values, n=100, method="inclusive")[q - 1]


def _safe_mean(values):
    return fmean(values) if values else 0.0
