"""Passenger and Station records (plain data, no behaviour)."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Passenger:
    """One passenger and the time stamps (minutes) of each step they reach."""
    pid: int
    arrival: float
    has_bag: bool
    bag_check_queue_in: Optional[float] = None
    bag_check_start: Optional[float] = None
    bag_check_end: Optional[float] = None
    bag_check_server: Optional[int] = None
    security_queue_in: Optional[float] = None
    security_start: Optional[float] = None
    security_end: Optional[float] = None
    security_server: Optional[int] = None
    turned_away: bool = False
    turned_away_time: Optional[float] = None


@dataclass
class Station:
    """A shared FIFO queue feeding n parallel servers (A4, A5, A7).

    Server index 0 is "server 1" / "lane 1"; index 1 is "server 2" / "lane 2".
    """
    name: str
    n_servers: int
    initially_open: list
    queue: deque = field(default_factory=deque)
    busy: list = field(init=False)
    busy_since: list = field(init=False)
    busy_time: list = field(init=False)
    is_open: list = field(init=False)
    open_since: list = field(init=False)
    open_time: list = field(init=False)
    max_queue: int = 0

    def __post_init__(self):
        n = self.n_servers
        self.busy = [None] * n
        self.busy_since = [0.0] * n
        self.busy_time = [0.0] * n
        self.is_open = list(self.initially_open)
        self.open_since = [0.0] * n
        self.open_time = [0.0] * n
