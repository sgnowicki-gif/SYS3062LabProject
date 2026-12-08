"""Verification tests for the CHO check-in / TSA model.

Run from the repo root:  python -m unittest discover -s Tests -v
Each test names the assumption ID(s) it verifies. See Docs/Tests.txt.
"""
import math
import random
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Code"))

from Model import Params, simulate_day, summarize_day  # noqa: E402
from Model import distributions as dist  # noqa: E402
from Model import routing  # noqa: E402
from Model.entities import Passenger, Station  # noqa: E402

N_SAMPLES = 100_000
P = Params()


def sample_mean(sampler, params=P, n=N_SAMPLES, seed=1):
    rng = random.Random(seed)
    return sum(sampler(params, rng) for _ in range(n)) / n


def make_stations(bag_busy=(None, None), lane_busy=(None, None), lane2_open=False, queue_len=0):
    bag = Station("bag_check", 2, [True, True])
    sec = Station("security", 2, [True, lane2_open])
    bag.busy, sec.busy = list(bag_busy), list(lane_busy)
    sec.queue.extend(range(queue_len))
    return {"bag_check": bag, "security": sec}


class TestDistributions(unittest.TestCase):
    def test_interarrival_never_negative(self):  # A9
        rng = random.Random(2)
        self.assertTrue(all(dist.interarrival(P, rng) >= 0 for _ in range(N_SAMPLES)))

    def test_interarrival_mean(self):  # A9: Burr XII mean = loc + s*d*B(d-1/c, 1+1/c)
        a, b = P.burr_d - 1 / P.burr_c, 1 + 1 / P.burr_c
        beta = math.gamma(a) * math.gamma(b) / math.gamma(a + b)
        expected = P.burr_loc + P.burr_scale * P.burr_d * beta
        self.assertAlmostEqual(sample_mean(dist.interarrival), expected, delta=0.01)

    def test_bag_service_mean(self):  # A10: lognormal mean = exp(mu + sigma^2/2)
        expected = math.exp(P.bag_mu + P.bag_sigma ** 2 / 2) / 60
        self.assertAlmostEqual(sample_mean(dist.bag_service), expected, delta=0.01)

    def test_security_service_mean(self):  # A11: a * G((d+1)/p) / G(d/p)
        g = math.gamma
        expected = P.sec_scale * g((P.sec_d + 1) / P.sec_p) / g(P.sec_d / P.sec_p) / 60
        self.assertAlmostEqual(sample_mean(dist.security_service), expected, delta=0.005)

    def test_bag_probability(self):  # A2
        self.assertAlmostEqual(sample_mean(dist.has_checked_bag), P.p_bag, delta=0.01)


class TestRouting(unittest.TestCase):
    def test_bag_goes_to_bag_check(self):  # A2, A3
        pax = Passenger(0, 0.0, has_bag=True)
        self.assertEqual(routing.route_arrival(pax, None, P, None), "bag_check")

    def test_no_bag_goes_to_security(self):  # A3
        pax = Passenger(0, 0.0, has_bag=False)
        self.assertEqual(routing.route_arrival(pax, None, P, None), "security")

    def test_after_bag_check_before_and_after_close(self):  # A1, A3
        pax = SimpleNamespace(bag_check_end=P.close_time - 1)
        self.assertEqual(routing.route_after_bag_check(pax, None, P, None), "security")
        pax.bag_check_end = P.close_time + 1
        self.assertEqual(routing.route_after_bag_check(pax, None, P, None), "turned_away")

    def test_bag_server_1_preferred(self):  # A4
        self.assertEqual(routing.pick_bag_server(None, make_stations(), P, None), 0)
        busy1 = make_stations(bag_busy=("x", None))
        self.assertEqual(routing.pick_bag_server(None, busy1, P, None), 1)
        both = make_stations(bag_busy=("x", "y"))
        self.assertIsNone(routing.pick_bag_server(None, both, P, None))

    def test_closed_lane2_never_picked(self):  # A5, A6
        st = make_stations(lane_busy=("x", None), lane2_open=False)
        self.assertIsNone(routing.pick_lane(None, st, P, None))
        st = make_stations(lane_busy=("x", None), lane2_open=True)
        self.assertEqual(routing.pick_lane(None, st, P, None), 1)

    def test_lane2_open_threshold(self):  # A6: opens when waiting > 10
        self.assertFalse(routing.lane2_should_open(make_stations(queue_len=10), P))
        self.assertTrue(routing.lane2_should_open(make_stations(queue_len=11), P))

    def test_lane2_close_threshold(self):  # A6: closes when waiting < 3
        self.assertFalse(routing.lane2_should_close(make_stations(queue_len=3), P))
        self.assertTrue(routing.lane2_should_close(make_stations(queue_len=2), P))


class TestWholeDay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sim = simulate_day(P, seed=11)
        cls.pax = cls.sim.passengers

    def test_every_passenger_exits_or_is_turned_away(self):  # A7, A8
        for p in self.pax:
            self.assertNotEqual(p.security_end is not None, p.turned_away, p)

    def test_no_arrivals_after_8pm(self):  # A1
        self.assertTrue(all(p.arrival < P.arrival_end for p in self.pax))

    def test_no_service_starts_after_830pm(self):  # A1
        starts = [t for p in self.pax for t in (p.bag_check_start, p.security_start)
                  if t is not None]
        self.assertTrue(all(t <= P.close_time for t in starts))

    def test_bag_passengers_clear_bag_check_first(self):  # A3
        for p in self.pax:
            if p.security_queue_in is not None and p.has_bag:
                self.assertGreaterEqual(p.security_queue_in, p.bag_check_end)
            if not p.has_bag:
                self.assertIsNone(p.bag_check_queue_in)

    def test_security_is_fifo(self):  # A5, A7: shared FIFO queue
        served = sorted((p for p in self.pax if p.security_start is not None),
                        key=lambda p: (p.security_queue_in, p.pid))
        starts = [p.security_start for p in served]
        self.assertEqual(starts, sorted(starts))

    def test_same_seed_same_result(self):  # reproducibility
        self.assertEqual(summarize_day(simulate_day(P, seed=11)), summarize_day(self.sim))


class TestScenarios(unittest.TestCase):
    def test_lane2_never_opens_when_security_is_fast(self):  # A6
        fast = replace(P, sec_scale=1.0)
        self.assertEqual(summarize_day(simulate_day(fast, seed=5))["frac_day_lane2_open"], 0.0)

    def test_lane2_opens_when_security_is_slow(self):  # A6
        slow = replace(P, sec_scale=60.0)
        result = summarize_day(simulate_day(slow, seed=5))
        self.assertGreater(result["frac_day_lane2_open"], 0.0)
        self.assertGreater(result["util_lane2"], 0.0)

    def test_overload_turns_passengers_away(self):  # A1
        slow = replace(P, bag_mu=P.bag_mu + 1.5)
        sim = simulate_day(slow, seed=5)
        away = [p for p in sim.passengers if p.turned_away]
        self.assertGreater(len(away), 0)
        self.assertTrue(all(p.turned_away_time >= P.close_time for p in away))


class TestArrivalMultiplier(unittest.TestCase):
    def test_gaps_divided_by_k(self):  # A13: same draws, every gap divided by k
        busy = replace(P, arrival_multiplier=1.5)
        base_rng, busy_rng = random.Random(4), random.Random(4)
        for _ in range(1000):
            self.assertAlmostEqual(dist.interarrival(busy, busy_rng),
                                   dist.interarrival(P, base_rng) / 1.5, places=12)

    def test_busy_day_has_k_times_arrivals(self):  # A13
        busy = replace(P, arrival_multiplier=1.5)
        base_n = sum(len(simulate_day(P, s).passengers) for s in range(5))
        busy_n = sum(len(simulate_day(busy, s).passengers) for s in range(5))
        self.assertAlmostEqual(busy_n / base_n, 1.5, delta=0.05)


class TestThirdBagServer(unittest.TestCase):
    def test_server_3_used_only_when_1_and_2_busy(self):  # A14
        three = replace(P, n_bag_servers=3)
        bag = Station("bag_check", 3, [True, True, True])
        stations = {"bag_check": bag}
        bag.busy = ["x", None, None]
        self.assertEqual(routing.pick_bag_server(None, stations, three, None), 1)
        bag.busy = ["x", "y", None]
        self.assertEqual(routing.pick_bag_server(None, stations, three, None), 2)
        bag.busy = ["x", "y", "z"]
        self.assertIsNone(routing.pick_bag_server(None, stations, three, None))

    def test_third_server_serves_passengers_in_a_day(self):  # A14
        three = replace(P, n_bag_servers=3, arrival_multiplier=1.5)
        sim = simulate_day(three, seed=5)
        servers = {p.bag_check_server for p in sim.passengers if p.has_bag}
        self.assertEqual(servers, {0, 1, 2})


ON_DEMAND = replace(P, n_bag_servers=3, bag3_on_demand=True)


def make_bag3(queue_len, server3_open):
    bag = Station("bag_check", 3, [True, True, server3_open])
    bag.queue.extend(range(queue_len))
    return {"bag_check": bag}


class TestOnDemandThirdServer(unittest.TestCase):
    def test_open_threshold(self):  # A15: opens when waiting > 3
        self.assertFalse(routing.bag3_should_open(make_bag3(3, False), ON_DEMAND))
        self.assertTrue(routing.bag3_should_open(make_bag3(4, False), ON_DEMAND))

    def test_close_threshold(self):  # A15: closes when waiting < 1
        self.assertFalse(routing.bag3_should_close(make_bag3(1, True), ON_DEMAND))
        self.assertTrue(routing.bag3_should_close(make_bag3(0, True), ON_DEMAND))

    def test_always_open_server_never_toggles(self):  # A14 is unchanged by A15
        three = replace(P, n_bag_servers=3)
        self.assertFalse(routing.bag3_should_open(make_bag3(50, False), three))
        self.assertFalse(routing.bag3_should_close(make_bag3(0, True), three))

    def test_closed_server_3_never_picked(self):  # A15
        st = make_bag3(0, False)
        st["bag_check"].busy = ["x", "y", None]
        self.assertIsNone(routing.pick_bag_server(None, st, ON_DEMAND, None))

    def test_never_opens_when_bag_check_is_fast(self):  # A15
        fast = replace(ON_DEMAND, bag_mu=1.0)
        sim = simulate_day(fast, seed=5)
        self.assertEqual(summarize_day(sim)["frac_day_bag3_open"], 0.0)
        self.assertTrue(all(p.bag_check_server != 2 for p in sim.passengers))

    def test_opens_part_of_a_busy_day(self):  # A15
        busy = replace(ON_DEMAND, arrival_multiplier=1.5)
        sim = simulate_day(busy, seed=5)
        frac = summarize_day(sim)["frac_day_bag3_open"]
        self.assertTrue(0.0 < frac < 1.0)
        self.assertTrue(any(p.bag_check_server == 2 for p in sim.passengers))


def erlang_c_wait(lam, mu, c):
    """Textbook M/M/c mean wait in queue, Wq (Erlang C)."""
    a, rho = lam / mu, lam / (c * mu)
    below = sum(a ** k / math.factorial(k) for k in range(c))
    top = a ** c / (math.factorial(c) * (1 - rho))
    return top / (below + top) / (c * mu - lam)


def mmc_bag_wait(lam, mu, c, seed):
    """Run bag check as a pure M/M/c queue: everyone has a bag, exponential
    arrivals and services, security takes no time, and a very long day."""
    params = replace(P, n_bag_servers=c, arrival_end=100_000.0, close_time=1e12)
    with patch("Model.simulation.has_checked_bag", lambda p, r: True), \
         patch("Model.simulation.interarrival", lambda p, r: r.expovariate(lam)), \
         patch("Model.simulation.bag_service", lambda p, r: r.expovariate(mu)), \
         patch("Model.simulation.security_service", lambda p, r: 0.0):
        return summarize_day(simulate_day(params, seed))["mean_wait_bag_check"]


class TestQueueingBenchmark(unittest.TestCase):
    """Step 4 verification: the event engine reproduces M/M/1 and M/M/2 theory.
    Each check averages 5 long runs (~100,000 arrivals each); a single run
    varies by up to ~6%, the 5-run average by about 1%."""

    def check_against_theory(self, lam, mu, c):
        expected = erlang_c_wait(lam, mu, c)
        simulated = sum(mmc_bag_wait(lam, mu, c, seed) for seed in range(5)) / 5
        self.assertAlmostEqual(simulated, expected, delta=0.05 * expected)

    def test_mm1_matches_theory(self):  # A4, A7 (queue + server mechanics)
        self.check_against_theory(0.5, 1.0, 1)  # Wq = 1.000 min

    def test_mm2_matches_theory(self):  # A4, A7 (shared queue, 2 servers)
        self.check_against_theory(1.0, 0.75, 2)  # Wq = 1.067 min


if __name__ == "__main__":
    unittest.main()
