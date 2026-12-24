from __future__ import annotations

import argparse
import heapq
import math
import multiprocessing
import random
import statistics
from dataclasses import dataclass, field, replace
from pathlib import Path

SIZES = 3
CREATE, DISPATCH, WAVE, PICKUP, EXPIRE, HOLD_TIMEOUT, OUTAGE = range(7)


@dataclass(frozen=True)
class Config:
    lockers: int = 40
    compartments: tuple[int, int, int] = (20, 14, 6)
    parcel_mix: tuple[float, float, float] = (0.50, 0.35, 0.15)
    load: float = 0.6
    policy: str = "dispatch"
    hold_timeout_h: float = 48.0
    pickup_window_h: float = 48.0
    upsize: bool = True
    dwell: str = "public"
    weekend_factor: float = 0.6
    no_show: float = 0.025
    transit_h: tuple[float, float] = (12.0, 30.0)
    waves: tuple[float, ...] = (9.0, 15.0)
    dispatch_lead_h: float = 3.0
    max_attempts: int = 3
    outage_per_day: float = 1 / 30
    outage_mean_h: float = 6.0
    out_of_service: float = 0.02
    peak_days: tuple[int, int] = (0, 0)
    peak_factor: float = 1.0
    popularity_skew: float = 0.6
    days: int = 40
    warmup_days: int = 10
    tail_days: int = 5


def _lognormal(mu: float, sigma: float):
    return lambda rng: rng.lognormvariate(mu, sigma)


def _public(rng: random.Random) -> float:
    return rng.lognormvariate(1.157, 0.904) if rng.random() < 0.528 else rng.lognormvariate(3.853, 0.809)


DWELL = {
    "placeholder": _lognormal(math.log(10.0), 1.0),
    "residential": _lognormal(1.438, 1.732),
    "fast": _lognormal(1.901, 1.451),
    "public": _public,
    "slow": lambda rng: rng.weibullvariate(37.72, 0.570),
}
DWELL_LABELS = {
    "placeholder": "first-draft guess (median 10 h)",
    "residential": "residential building, Seattle",
    "fast": "public, Eastern Europe",
    "public": "public, PostNord Norway",
    "slow": "public, Nordics",
}


@dataclass
class Locker:
    free: list[int]
    held: list[int] = field(default_factory=lambda: [0] * SIZES)
    occupied: list[int] = field(default_factory=lambda: [0] * SIZES)
    offline_until: float = 0.0
    pending: list["Parcel"] = field(default_factory=list)
    expired: list["Parcel"] = field(default_factory=list)


@dataclass
class Parcel:
    size: int
    preferred: int
    locker: int
    created: float
    ready: float
    measured: bool
    hold: int | None = None
    compartment: int | None = None
    attempts: int = 0
    outcome: str = "pending"
    planned_redirect: bool = False
    field_redirect: bool = False
    placed_at: float = 0.0
    expired: bool = False


class Simulation:
    def __init__(self, cfg: Config, seed: int):
        self.cfg = cfg
        self.rng = random.Random(seed)
        self.now = 0.0
        self.events: list[tuple] = []
        self.seq = 0
        self.lockers = [self._build_locker() for _ in range(cfg.lockers)]
        self.capacity = sum(sum(l.free) for l in self.lockers)
        self.parcels: list[Parcel] = []
        self.occupied_total = 0
        self.held_total = 0
        self.steps = 0
        self.occupied_area = 0.0
        self.held_area = 0.0
        self.measured_hours = 0.0
        self.door_attempts = 0
        self.door_failures = 0
        self.skipped_waves = 0
        self.waves_run = 0
        weights = [1 / (rank + 1) ** cfg.popularity_skew for rank in range(cfg.lockers)]
        self.rng.shuffle(weights)
        self.popularity = weights

    def _build_locker(self) -> Locker:
        free = [
            sum(1 for _ in range(n) if self.rng.random() >= self.cfg.out_of_service)
            for n in self.cfg.compartments
        ]
        return Locker(free=free)

    def schedule(self, at: float, kind: int, a=None, b=None) -> None:
        self.seq += 1
        heapq.heappush(self.events, (at, self.seq, kind, a, b))

    def neighbours(self, index: int) -> list[int]:
        n = self.cfg.lockers
        return [(index + 1) % n, (index - 1) % n, (index + 2) % n, (index - 2) % n]

    def online(self, index: int) -> bool:
        return self.now >= self.lockers[index].offline_until

    def allocate(self, index: int, size: int) -> int | None:
        locker = self.lockers[index]
        top = SIZES if self.cfg.upsize else size + 1
        for compartment in range(size, top):
            if locker.free[compartment] > 0:
                locker.free[compartment] -= 1
                return compartment
        return None

    def reserve(self, parcel: Parcel) -> bool:
        for candidate in [parcel.locker, *self.neighbours(parcel.preferred)]:
            compartment = self.allocate(candidate, parcel.size)
            if compartment is None:
                continue
            self.lockers[candidate].held[compartment] += 1
            self.held_total += 1
            parcel.hold = compartment
            if candidate != parcel.locker:
                if parcel in self.lockers[parcel.locker].pending:
                    self.lockers[parcel.locker].pending.remove(parcel)
                    self.lockers[candidate].pending.append(parcel)
                parcel.locker = candidate
                parcel.planned_redirect = True
            return True
        return False

    def release_hold(self, parcel: Parcel) -> None:
        locker = self.lockers[parcel.locker]
        locker.held[parcel.hold] -= 1
        self.held_total -= 1
        locker.free[parcel.hold] += 1
        parcel.hold = None

    def seed_events(self) -> None:
        cfg = self.cfg
        nominal = cfg.lockers * sum(cfg.compartments)
        for day in range(cfg.days):
            factor = cfg.peak_factor if cfg.peak_days[0] <= day < cfg.peak_days[1] else 1.0
            weekend = cfg.weekend_factor if day % 7 >= 5 else 1.0
            mean = cfg.load * nominal * factor * weekend * 7 / (5 + 2 * cfg.weekend_factor)
            count = max(0, round(self.rng.gauss(mean, math.sqrt(mean))))
            for _ in range(count):
                self.schedule(day * 24 + self.rng.uniform(7, 23), CREATE)
            for index in range(cfg.lockers):
                offset = (index % 8) * 0.25
                for hour in cfg.waves:
                    at = day * 24 + hour + offset
                    self.schedule(at - cfg.dispatch_lead_h, DISPATCH, index, at)
                    self.schedule(at, WAVE, index)
        if cfg.outage_per_day > 0:
            for index in range(cfg.lockers):
                at = self.rng.expovariate(cfg.outage_per_day) * 24
                while at < cfg.days * 24:
                    self.schedule(at, OUTAGE, index, self.rng.expovariate(1 / cfg.outage_mean_h))
                    at += self.rng.expovariate(cfg.outage_per_day) * 24

    def run(self) -> dict[str, float]:
        self.seed_events()
        cfg = self.cfg
        start, end = cfg.warmup_days * 24, cfg.days * 24
        handlers = {
            CREATE: self.on_create,
            DISPATCH: self.on_dispatch,
            WAVE: self.on_wave,
            PICKUP: self.on_pickup,
            EXPIRE: self.on_expire,
            HOLD_TIMEOUT: self.on_hold_timeout,
            OUTAGE: self.on_outage,
        }
        while self.events:
            at, _, kind, a, b = heapq.heappop(self.events)
            if at > end:
                break
            if at > start:
                span = at - max(self.now, start)
                self.occupied_area += span * self.occupied_total
                self.held_area += span * self.held_total
                self.measured_hours += span
            self.now = at
            handlers[kind](a, b)
            self.steps += 1
            if self.steps % 5000 == 0:
                self.check_invariants()
        self.check_invariants()
        return self.summary()

    def check_invariants(self) -> None:
        total = sum(sum(l.free) + sum(l.held) + sum(l.occupied) for l in self.lockers)
        assert total == self.capacity, "compartments were created or destroyed"
        assert self.occupied_total == sum(sum(l.occupied) for l in self.lockers), "occupied drift"
        assert self.held_total == sum(sum(l.held) for l in self.lockers), "held drift"
        assert all(min(l.free + l.held + l.occupied) >= 0 for l in self.lockers), "negative count"

    def on_create(self, _a, _b) -> None:
        cfg = self.cfg
        size = self.rng.choices(range(SIZES), cfg.parcel_mix)[0]
        preferred = self.rng.choices(range(cfg.lockers), self.popularity)[0]
        measured = cfg.warmup_days * 24 <= self.now < (cfg.days - cfg.tail_days) * 24
        parcel = Parcel(size, preferred, preferred, self.now, self.now + self.rng.uniform(*cfg.transit_h), measured)
        self.parcels.append(parcel)
        if cfg.policy == "creation" and self.reserve(parcel):
            self.schedule(self.now + cfg.hold_timeout_h, HOLD_TIMEOUT, parcel)
        self.lockers[parcel.locker].pending.append(parcel)

    def on_hold_timeout(self, parcel: Parcel, _b) -> None:
        if parcel.hold is not None and parcel.outcome == "pending":
            self.release_hold(parcel)

    def on_dispatch(self, index: int, wave_at: float) -> None:
        if self.cfg.policy != "dispatch":
            return
        for parcel in list(self.lockers[index].pending):
            if parcel.ready > wave_at or parcel.hold is not None:
                continue
            if not self.reserve(parcel):
                self.fail_attempt(parcel)

    def fail_attempt(self, parcel: Parcel) -> None:
        parcel.attempts += 1
        if parcel.attempts >= self.cfg.max_attempts:
            parcel.outcome = "home"
            self.lockers[parcel.locker].pending.remove(parcel)

    def on_wave(self, index: int, _b) -> None:
        locker = self.lockers[index]
        self.waves_run += 1
        if not self.online(index):
            self.skipped_waves += 1
            return
        for parcel in locker.expired:
            locker.occupied[parcel.compartment] -= 1
            self.occupied_total -= 1
            locker.free[parcel.compartment] += 1
        locker.expired.clear()
        for parcel in list(locker.pending):
            if parcel.ready > self.now:
                continue
            if parcel.hold is None and self.cfg.policy == "dispatch":
                continue
            self.place_at_door(parcel, index)

    def place_at_door(self, parcel: Parcel, index: int) -> None:
        locker = self.lockers[index]
        self.door_attempts += 1
        if parcel.hold is not None:
            locker.held[parcel.hold] -= 1
            self.held_total -= 1
            self.finish_placement(parcel, index, parcel.hold)
            return
        compartment = self.allocate(index, parcel.size)
        if compartment is not None:
            self.finish_placement(parcel, index, compartment)
            return
        self.door_failures += 1
        for other in self.neighbours(index):
            if not self.online(other):
                continue
            compartment = self.allocate(other, parcel.size)
            if compartment is not None:
                parcel.field_redirect = True
                self.finish_placement(parcel, other, compartment)
                return
        self.fail_attempt(parcel)

    def finish_placement(self, parcel: Parcel, index: int, compartment: int) -> None:
        cfg = self.cfg
        self.lockers[parcel.locker].pending.remove(parcel)
        self.lockers[index].occupied[compartment] += 1
        self.occupied_total += 1
        parcel.hold = None
        parcel.locker = index
        parcel.compartment = compartment
        parcel.outcome = "placed"
        parcel.placed_at = self.now
        dwell = DWELL[cfg.dwell](self.rng)
        if self.rng.random() < cfg.no_show or dwell > cfg.pickup_window_h:
            self.schedule(self.now + cfg.pickup_window_h, EXPIRE, parcel)
        else:
            self.schedule(self.now + dwell, PICKUP, parcel)

    def on_pickup(self, parcel: Parcel, _b) -> None:
        locker = self.lockers[parcel.locker]
        if not self.online(parcel.locker):
            self.schedule(locker.offline_until + self.rng.uniform(0.5, 6), PICKUP, parcel)
            return
        locker.occupied[parcel.compartment] -= 1
        self.occupied_total -= 1
        locker.free[parcel.compartment] += 1

    def on_expire(self, parcel: Parcel, _b) -> None:
        parcel.expired = True
        self.lockers[parcel.locker].expired.append(parcel)

    def on_outage(self, index: int, duration: float) -> None:
        locker = self.lockers[index]
        locker.offline_until = max(locker.offline_until, self.now + duration)

    def summary(self) -> dict[str, float]:
        measured = [p for p in self.parcels if p.measured]
        placed = [p for p in measured if p.outcome == "placed"]
        total = len(measured) or 1
        days = self.measured_hours / 24 or 1
        return {
            "first_choice_pct": 100 * sum(1 for p in placed if p.locker == p.preferred) / total,
            "planned_redirect_pct": 100 * sum(1 for p in placed if p.planned_redirect) / total,
            "field_redirect_pct": 100 * sum(1 for p in placed if p.field_redirect) / total,
            "home_fallback_pct": 100 * sum(1 for p in measured if p.outcome == "home") / total,
            "door_failure_pct": 100 * self.door_failures / (self.door_attempts or 1),
            "expired_pct": 100 * sum(1 for p in placed if p.expired) / (len(placed) or 1),
            "hours_to_placed": statistics.fmean(p.placed_at - p.created for p in placed) if placed else float("nan"),
            "occupied_util_pct": 100 * self.occupied_area / (self.capacity * self.measured_hours or 1),
            "held_util_pct": 100 * self.held_area / (self.capacity * self.measured_hours or 1),
            "placed_per_compartment_day": len(placed) / self.capacity / ((self.cfg.days - self.cfg.tail_days - self.cfg.warmup_days) or 1),
            "skipped_wave_pct": 100 * self.skipped_waves / (self.waves_run or 1),
        }


COLUMNS = [
    ("first_choice_pct", "First choice %"),
    ("planned_redirect_pct", "Planned redirect %"),
    ("field_redirect_pct", "Redirect at door %"),
    ("home_fallback_pct", "No locker found %"),
    ("door_failure_pct", "Door failures %"),
    ("expired_pct", "Expired %"),
    ("hours_to_placed", "Hours to placed"),
    ("occupied_util_pct", "Occupied %"),
    ("held_util_pct", "Held empty %"),
    ("placed_per_compartment_day", "Placed / compartment / day"),
]


def experiments(base: Config) -> list[tuple[str, list[tuple[str, Config]]]]:
    loads = (0.15, 0.3, 0.45, 0.6, 0.75)
    policies = (("creation", "reserve at creation"), ("dispatch", "reserve at dispatch"), ("arrival", "no reservation"))
    return [
        (
            "Reservation policy against load (parcels per compartment per day)",
            [(f"{label}, load {load}", replace(base, policy=policy, load=load)) for load in loads for policy, label in policies],
        ),
        (
            "How long parcels stay, reserve at dispatch, 48 h window",
            [(f"{DWELL_LABELS[name]}, load {load}", replace(base, dwell=name, load=load)) for load in (0.3, 0.45, 0.6) for name in DWELL],
        ),
        (
            "Pickup window, reserve at dispatch, load 0.45",
            [(f"{hours} h window", replace(base, load=0.45, pickup_window_h=hours)) for hours in (24, 48, 72, 120, 168)],
        ),
        (
            "Compartment mix, load 0.45",
            [("S/M/L 20/14/6", replace(base, load=0.45)), ("S/M/L 14/20/6", replace(base, load=0.45, compartments=(14, 20, 6)))],
        ),
        (
            "Hold timeout, reserve at creation, load 0.6",
            [(f"{hours} h timeout", replace(base, policy="creation", hold_timeout_h=hours)) for hours in (12, 24, 48, 96)],
        ),
        (
            "Upsizing a small parcel into a larger compartment, load 0.6",
            [("upsize allowed", base), ("exact size only", replace(base, upsize=False))],
        ),
        (
            "Parcel mix heavier than compartment mix, load 0.6",
            [
                ("mix 50/35/15 (matches)", base),
                ("mix 35/40/25", replace(base, parcel_mix=(0.35, 0.40, 0.25))),
                ("mix 35/40/25, exact size only", replace(base, parcel_mix=(0.35, 0.40, 0.25), upsize=False)),
            ],
        ),
        (
            "Seasonal peak for 14 days, base load 0.35, reserve at dispatch",
            [(f"peak x{factor}", replace(base, load=0.35, peak_days=(14, 28), peak_factor=factor)) for factor in (1.0, 1.5, 2.0, 3.0)],
        ),
        (
            "Locker outages, load 0.6, reserve at dispatch",
            [
                ("none", replace(base, outage_per_day=0)),
                ("1 per 30 days, 6 h", base),
                ("1 per 7 days, 12 h", replace(base, outage_per_day=1 / 7, outage_mean_h=12)),
                ("1 per 2 days, 24 h", replace(base, outage_per_day=1 / 2, outage_mean_h=24)),
            ],
        ),
        (
            "No-show rate, load 0.6, reserve at dispatch",
            [(f"{int(rate * 1000) / 10}% never collect", replace(base, no_show=rate)) for rate in (0.0, 0.025, 0.05, 0.10)],
        ),
        (
            "One delivery wave a day against two, load 0.6",
            [("two waves", base), ("one wave", replace(base, waves=(9.0,)))],
        ),
    ]


def run_once(job: tuple[Config, int]) -> dict[str, float]:
    cfg, seed = job
    return Simulation(cfg, seed).run()


def run_scenario(cfg: Config, seeds: int, pool) -> dict[str, tuple[float, float]]:
    runs = pool.map(run_once, [(cfg, seed) for seed in range(seeds)])
    return {
        key: (statistics.fmean(r[key] for r in runs), statistics.pstdev(r[key] for r in runs))
        for key in runs[0]
    }


def render(base: Config, seeds: int, pool) -> str:
    lines = ["# Simulation results", ""]
    lines.append(
        f"Generated by `sim/locker_sim.py`. {base.lockers} lockers, {sum(base.compartments)} compartments each "
        f"(S/M/L {'/'.join(map(str, base.compartments))}), {base.days} simulated days, first {base.warmup_days} discarded, "
        f"{seeds} seeds per row. Cells are mean ± standard deviation across seeds. "
        f"Unless a row says otherwise: dwell is '{DWELL_LABELS[base.dwell]}', a weekend day carries {base.weekend_factor} of a weekday's parcels, "
        f"and {base.no_show * 100:.1f}% of parcels are never collected (no source supports that last figure)."
    )
    lines.append("")
    for title, rows in experiments(base):
        lines += [f"## {title}", "", "| Scenario | " + " | ".join(label for _, label in COLUMNS) + " |", "|---|" + "---:|" * len(COLUMNS)]
        for name, cfg in rows:
            result = run_scenario(cfg, seeds, pool)
            cells = " | ".join(f"{result[key][0]:.2f} ± {result[key][1]:.2f}" if key in ("hours_to_placed", "placed_per_compartment_day") else f"{result[key][0]:.1f} ± {result[key][1]:.1f}" for key, _ in COLUMNS)
            lines.append(f"| {name} | {cells} |")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Discrete-event simulation of a parcel-locker network")
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("RESULTS.md"))
    args = parser.parse_args()
    with multiprocessing.Pool() as pool:
        report = render(Config(), args.seeds, pool)
    args.out.write_text(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
