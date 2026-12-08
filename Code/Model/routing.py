"""Routing rules and lane-2 policy.

Routing rules are pure functions with signature
    (customer, stations, params, rng) -> destination
They read state but never change it (Docs/Agent.txt rule 3).
Destinations: "bag_check", "security", "turned_away", or a server index.
"""


def route_arrival(customer, stations, params, rng):
    """A2, A3: passengers with a checked bag go to bag check first."""
    return "bag_check" if customer.has_bag else "security"


def route_after_bag_check(customer, stations, params, rng):
    """A1, A3: on to security, unless bag check finished after 8:30 pm."""
    if customer.bag_check_end > params.close_time:
        return "turned_away"
    return "security"


def pick_bag_server(customer, stations, params, rng):
    """A4, A14: lowest-numbered idle bag-check server; None if all busy."""
    return _first_open_idle(stations["bag_check"])


def pick_lane(customer, stations, params, rng):
    """A5, A6: idle lane that is open, lane 1 preferred; None if none."""
    return _first_open_idle(stations["security"])


def _first_open_idle(station):
    """Lowest-index server that is open and idle, else None."""
    for k in range(station.n_servers):
        if station.is_open[k] and station.busy[k] is None:
            return k
    return None


def lane2_should_open(stations, params):
    """A6: open lane 2 when more than 10 passengers are WAITING."""
    sec = stations["security"]
    return not sec.is_open[1] and len(sec.queue) > params.lane2_open_above


def lane2_should_close(stations, params):
    """A6: close lane 2 (checked as it finishes a service) when < 3 waiting."""
    return len(stations["security"].queue) < params.lane2_close_below


def bag3_should_open(stations, params):
    """A15: open on-demand bag server 3 when more than 3 passengers are WAITING."""
    bag = stations["bag_check"]
    return (params.bag3_on_demand and bag.n_servers >= 3 and not bag.is_open[2]
            and len(bag.queue) > params.bag3_open_above)


def bag3_should_close(stations, params):
    """A15: close on-demand server 3 (checked as it finishes a service) when < 1 waiting."""
    return params.bag3_on_demand and len(stations["bag_check"].queue) < params.bag3_close_below
