"""Discrete-event simulation of one operating day (A12) at CHO.

Flow (Docs/SYS3062_Project.pdf diagram):
    arrival -> [bag check, if bag] -> security (lane 1 / lane 2) -> exit
    anyone still WAITING at 8:30 pm -> turned away
Events live in a heap ordered by (time, sequence number).
"""
import heapq
import itertools
import random

from .distributions import bag_service, has_checked_bag, interarrival, security_service
from .entities import Passenger, Station
from .params import Params
from .routing import (bag3_should_close, bag3_should_open, lane2_should_close,
                      lane2_should_open, pick_bag_server, pick_lane,
                      route_after_bag_check, route_arrival)


class DaySimulation:
    """Runs one day. Use DaySimulation(params, seed).run()."""

    def __init__(self, params=None, seed=None):
        self.p = params or Params()
        self.rng = random.Random(seed)
        self.now = 0.0
        self.closed = False
        self.passengers = []
        self._events = []
        self._seq = itertools.count()
        self.stations = {
            "bag_check": Station("bag_check", self.p.n_bag_servers,
                                 self._bag_servers_open_at_start()),
            "security": Station("security", self.p.n_lanes,
                                [True] + [False] * (self.p.n_lanes - 1)),
        }

    def _bag_servers_open_at_start(self):
        """A4, A14: all bag servers open; A15: an on-demand server 3 starts closed."""
        is_open = [True] * self.p.n_bag_servers
        if self.p.bag3_on_demand and self.p.n_bag_servers >= 3:
            is_open[2] = False
        return is_open

    # ---------------------------------------------------------------- loop
    def run(self):
        """A1, A12: simulate from 4:00 am until the last passenger leaves."""
        first = interarrival(self.p, self.rng)
        if first < self.p.arrival_end:
            self._schedule(first, self._on_arrival)
        self._schedule(self.p.close_time, self._on_close)
        while self._events:
            t, _, handler, data = heapq.heappop(self._events)
            self.now = t
            handler(data)
        self._finish_open_time()
        return self

    def _schedule(self, t, handler, data=None):
        heapq.heappush(self._events, (t, next(self._seq), handler, data))

    # -------------------------------------------------------------- events
    def _on_arrival(self, _):
        """A1, A2, A9: create a passenger, schedule the next, route them."""
        pax = Passenger(len(self.passengers), self.now,
                        has_checked_bag(self.p, self.rng))
        self.passengers.append(pax)
        nxt = self.now + interarrival(self.p, self.rng)
        if nxt < self.p.arrival_end:
            self._schedule(nxt, self._on_arrival)
        self._send(pax, route_arrival(pax, self.stations, self.p, self.rng))

    def _on_bag_done(self, k):
        """A3, A4: free the server, pull the next passenger, route onward.
        A15: an on-demand server 3 may close after this service."""
        bag = self.stations["bag_check"]
        pax = self._end_service(bag, k)
        if k == 2 and bag3_should_close(self.stations, self.p):
            self._set_open(bag, 2, False)
        self._fill_bag_check()
        self._send(pax, route_after_bag_check(pax, self.stations, self.p, self.rng))

    def _on_security_done(self, k):
        """A5, A6: passenger exits; lane 2 may close after this service."""
        sec = self.stations["security"]
        self._end_service(sec, k)
        if k == 1 and lane2_should_close(self.stations, self.p):
            self._set_open(sec, 1, False)
        self._fill_security()

    def _on_close(self, _):
        """A1: at 8:30 pm everyone still waiting is turned away."""
        self.closed = True
        for station in self.stations.values():
            while station.queue:
                self._turn_away(station.queue.popleft())

    # ------------------------------------------------------------- helpers
    def _send(self, pax, destination):
        if destination == "bag_check":
            self._join_queue(self.stations["bag_check"], pax)
            if bag3_should_open(self.stations, self.p):
                self._set_open(self.stations["bag_check"], 2, True)
            self._fill_bag_check()
        elif destination == "security":
            self._join_queue(self.stations["security"], pax)
            if lane2_should_open(self.stations, self.p):
                self._set_open(self.stations["security"], 1, True)
            self._fill_security()
        else:
            self._turn_away(pax)

    def _join_queue(self, station, pax):
        """A7, A8: unlimited FIFO queue, nobody balks."""
        if self.closed:
            self._turn_away(pax)
            return
        setattr(pax, f"{station.name}_queue_in", self.now)
        station.queue.append(pax)
        station.max_queue = max(station.max_queue, len(station.queue))

    def _fill_bag_check(self):
        self._fill(self.stations["bag_check"], pick_bag_server,
                   bag_service, self._on_bag_done)

    def _fill_security(self):
        self._fill(self.stations["security"], pick_lane,
                   security_service, self._on_security_done)

    def _fill(self, station, picker, sampler, on_done):
        """Start service for queue heads while a server is free (FIFO)."""
        while station.queue and not self.closed:
            k = picker(station.queue[0], self.stations, self.p, self.rng)
            if k is None:
                return
            pax = station.queue.popleft()
            station.busy[k] = pax
            station.busy_since[k] = self.now
            setattr(pax, f"{station.name}_start", self.now)
            setattr(pax, f"{station.name}_server", k)
            self._schedule(self.now + sampler(self.p, self.rng), on_done, k)

    def _end_service(self, station, k):
        pax = station.busy[k]
        station.busy[k] = None
        station.busy_time[k] += self.now - station.busy_since[k]
        setattr(pax, f"{station.name}_end", self.now)
        return pax

    def _turn_away(self, pax):
        pax.turned_away = True
        pax.turned_away_time = self.now

    def _set_open(self, station, k, is_open):
        """Track how long each server is open (for fraction-of-day lane 2 open)."""
        if is_open and not station.is_open[k]:
            station.open_since[k] = self.now
        elif not is_open and station.is_open[k]:
            station.open_time[k] += self.now - station.open_since[k]
        station.is_open[k] = is_open

    def _finish_open_time(self):
        for station in self.stations.values():
            for k in range(station.n_servers):
                self._set_open(station, k, False)


def simulate_day(params=None, seed=None):
    """Convenience wrapper: run one day and return the finished simulation."""
    return DaySimulation(params, seed).run()
