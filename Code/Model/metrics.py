"""Per-day performance measures (Docs/Assumptions.txt, "Measures").

Waits and times are reported in MINUTES.
Utilization and fraction-open use the day length = 4:00 am until the last
passenger leaves (always >= 8:30 pm).
"""
from statistics import fmean

MEASURES = [
    "arrivals", "completed", "turned_away",
    "mean_wait_bag_check", "mean_wait_security", "mean_time_in_system",
    "util_bag_check", "util_lane1", "util_lane2",
    "max_queue_bag_check", "max_queue_security", "frac_day_lane2_open",
]


def summarize_day(sim):
    """Turn one finished DaySimulation into a dict keyed by MEASURES."""
    pax, bag, sec = sim.passengers, sim.stations["bag_check"], sim.stations["security"]
    day = sim.now
    done = [p for p in pax if p.security_end is not None]
    return {
        "arrivals": len(pax),
        "completed": len(done),
        "turned_away": sum(p.turned_away for p in pax),
        "mean_wait_bag_check": _mean_wait(pax, "bag_check"),
        "mean_wait_security": _mean_wait(pax, "security"),
        "mean_time_in_system": _safe_mean([p.security_end - p.arrival for p in done]),
        "util_bag_check": sum(bag.busy_time) / (bag.n_servers * day),
        "util_lane1": sec.busy_time[0] / day,
        "util_lane2": sec.busy_time[1] / day,
        "max_queue_bag_check": bag.max_queue,
        "max_queue_security": sec.max_queue,
        "frac_day_lane2_open": sec.open_time[1] / day,
    }


def _mean_wait(passengers, station_name):
    """Mean queue wait for passengers who STARTED service at the station."""
    waits = [getattr(p, f"{station_name}_start") - getattr(p, f"{station_name}_queue_in")
             for p in passengers if getattr(p, f"{station_name}_start") is not None]
    return _safe_mean(waits)


def _safe_mean(values):
    return fmean(values) if values else 0.0
