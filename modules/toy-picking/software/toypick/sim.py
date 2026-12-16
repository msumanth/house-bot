"""Simulated room, robot and head, plus the runner that drives ``cycle.step``.

This exercises the real decision code (mode selection, planner, hold checks,
state machine) against a toy world whose physics is a table of GUESSED
per-mode success rates. Its output is evidence that the logic works end to
end, not evidence of real pick rates: replace ``PICK_PROB`` with measured
numbers from bench tests.

    python -m toypick.sim --runs 200 --seed 1 --out ../evidence
"""
from __future__ import annotations

import argparse
import json
import math
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Dict, List, Tuple

from . import cycle as C
from . import hold_check
from .models import HeadSensors, Label, Mode, Observation, Texture

# Guessed chance a pick works for (label, mode). Bench data replaces these.
PICK_PROB: Dict[Tuple[Label, Mode], float] = {
    (Label.PLUSH, Mode.GRIP): 0.92, (Label.PLUSH, Mode.SUCTION): 0.02,
    (Label.BLOCK, Mode.GRIP): 0.93, (Label.BLOCK, Mode.SUCTION): 0.75,
    (Label.BRICK, Mode.GRIP): 0.85, (Label.BRICK, Mode.SUCTION): 0.10,
    (Label.BALL, Mode.GRIP): 0.80, (Label.BALL, Mode.SUCTION): 0.85,
    (Label.FLAT, Mode.GRIP): 0.45, (Label.FLAT, Mode.SUCTION): 0.92,
    (Label.DIECAST, Mode.GRIP): 0.85, (Label.DIECAST, Mode.MAGNET): 0.93,
    (Label.MAGNETIC_TILE, Mode.GRIP): 0.60, (Label.MAGNETIC_TILE, Mode.MAGNET): 0.90,
    (Label.MAGNETIC_TILE, Mode.SUCTION): 0.80,
    (Label.FIGURE, Mode.GRIP): 0.85, (Label.FIGURE, Mode.SUCTION): 0.40,
    (Label.UNKNOWN, Mode.GRIP): 0.65, (Label.UNKNOWN, Mode.SUCTION): 0.50,
}
COMBINED_BONUS = 0.04

# Time model in seconds (guesses, see docs/software.md).
DRIVE_SPEED_MPS = 0.4
T_PARK = 4.0
T_SCAN = 25.0
T_APPROACH = 3.0
T_ACQUIRE = {Mode.GRIP: 1.5, Mode.SUCTION: 1.2, Mode.MAGNET: 0.8, Mode.COMBINED: 2.0}
T_FAIL_DETECT = {Mode.GRIP: 0.5, Mode.SUCTION: 1.0, Mode.MAGNET: 0.3, Mode.COMBINED: 1.0}
T_RELEASE = 1.5
T_STOW = 3.0
T_EMPTY_BIN = 12.0
T_DOCK = 20.0

# Toy archetypes: label -> (size ranges mm (l, w, h), mass range g, texture, flat patch mm, metal)
ARCHETYPES = {
    Label.PLUSH: (((100, 350), (80, 250), (60, 200)), (50, 400), Texture.FABRIC, 0, False),
    Label.BLOCK: (((30, 100), (30, 100), (30, 100)), (10, 150), Texture.SMOOTH, 45, False),
    Label.BRICK: (((16, 64), (16, 32), (11, 20)), (2, 30), Texture.STUDDED, 0, False),
    Label.BALL: (((50, 200), None, None), (20, 400), Texture.SMOOTH, 50, False),
    Label.FLAT: (((150, 300), (150, 250), (5, 20)), (100, 600), Texture.SMOOTH, 120, False),
    Label.DIECAST: (((50, 120), (25, 50), (20, 40)), (30, 200), Texture.SMOOTH, 25, True),
    Label.MAGNETIC_TILE: (((70, 150), (70, 150), (5, 7)), (20, 60), Texture.SMOOTH, 70, True),
    Label.FIGURE: (((50, 200), (30, 80), (50, 200)), (20, 500), Texture.ROUGH, 20, False),
}
MIX = [Label.PLUSH] * 4 + [Label.BLOCK] * 5 + [Label.BRICK] * 4 + [Label.BALL] * 3 + [Label.FLAT] * 3 + \
      [Label.DIECAST] * 3 + [Label.MAGNETIC_TILE] * 3 + [Label.FIGURE] * 4
DISTRACTORS = [Label.CABLE, Label.PHONE, Label.FOOD]


def make_toy(rng: random.Random, i: int, room_m: float = 4.0) -> Observation:
    label = rng.choice(MIX)
    sizes, mass, texture, patch, metal = ARCHETYPES[label]
    if label == Label.BALL:
        d = rng.uniform(*sizes[0])
        size = (d, d, d)
    else:
        a, b, c = (rng.uniform(*r) for r in sizes)
        size = (max(a, b), min(a, b), c)
    pos = (rng.uniform(0.3, room_m), rng.uniform(-room_m / 2, room_m / 2), size[2] / 2000.0)
    return Observation(
        id=f"t{i:02d}", label=label, confidence=rng.uniform(0.6, 0.99), position_m=pos, size_mm=size,
        mass_g_est=rng.uniform(*mass), flat_patch_mm=patch * rng.uniform(0.8, 1.3) if patch else 0.0,
        texture=texture,
    )


def make_room(rng: random.Random, n_toys: int = 30, n_distractors: int = 2) -> Tuple[Tuple[Observation, ...], Dict[str, bool]]:
    toys = [make_toy(rng, i) for i in range(n_toys)]
    for j in range(n_distractors):
        lab = rng.choice(DISTRACTORS)
        toys.append(Observation(f"x{j}", lab, 0.9, (rng.uniform(0.3, 4), rng.uniform(-2, 2), 0.01),
                                (150, 70, 10), 150))
    truth_metal = {t.id: t.label in (Label.DIECAST, Label.MAGNETIC_TILE) for t in toys}
    return tuple(toys), truth_metal


@dataclass
class SimRobot:
    """Executes actions, advances the clock, returns events. Uses hold_check on synthetic sensor data."""

    rng: random.Random
    room: Tuple[Observation, ...]
    truth_metal: Dict[str, bool]
    person_rate: float = 0.03
    t: float = 0.0
    xy: Tuple[float, float] = (0.0, 0.0)
    current: Dict[str, Observation] = field(default_factory=dict)
    paused: bool = False

    def _person(self) -> List[C.Event]:
        if not self.paused and self.rng.random() < self.person_rate:
            self.paused = True
            return [C.PersonNear()]
        return []

    def _sensors_for(self, mode: Mode, toy: Observation, ok: bool) -> List[HeadSensors]:
        t0 = self.t
        if mode == Mode.GRIP:
            gap = toy.min_width_mm * (0.6 if toy.texture == Texture.FABRIC else 1.0)
            s = HeadSensors(gap if ok else 1.0, 45.0 if ok else 60.0, 0.0, 30.0, False, t0)
            return [s]
        if mode in (Mode.SUCTION, Mode.COMBINED) and not self.truth_metal.get(toy.id):
            vac = -55.0 if ok else -12.0
            return [HeadSensors(30.0, 10.0 if mode == Mode.COMBINED else 0.0, vac * min(1, k / 3), 0.0, False,
                                t0 + 0.1 * k) for k in range(13)]
        # magnet (or combined on a metal toy)
        tof = 1.0 if ok else 25.0
        return [HeadSensors(30.0, 10.0 if mode == Mode.COMBINED else 0.0, 0.0, tof, True, t0 + 0.1 * k)
                for k in range(3)]

    def execute(self, a: C.Action) -> List[C.Event]:
        if isinstance(a, C.CheckReady):
            return [C.PrecheckResult(battery_pct=90.0, bin_empty=True)]
        if isinstance(a, C.ScanRoom):
            self.t += T_SCAN
            return [C.ScanDone(self.room)]
        if isinstance(a, C.DriveTo):
            d = math.hypot(a.pose[0] - self.xy[0], a.pose[1] - self.xy[1])
            self.t += d / DRIVE_SPEED_MPS + T_PARK
            self.xy = a.pose[:2]
            self.current["id"] = next(t for t in self.room if t.id == a.target_id)
            return self._person() or [C.Arrived(ok=self.rng.random() > 0.01)]
        if isinstance(a, C.MoveToPreGrasp):
            self.t += T_APPROACH
            tid = self.current["id"].id
            return self._person() or [C.Hovering(ok=True, metal=self.truth_metal.get(tid, False))]
        if isinstance(a, C.Acquire):
            toy = self.current["id"]
            mode = a.plan.mode
            if mode == Mode.COMBINED:
                base = max(PICK_PROB.get((toy.label, Mode.MAGNET), 0), PICK_PROB.get((toy.label, Mode.SUCTION), 0))
                p = min(0.99, base + COMBINED_BONUS)
            else:
                p = PICK_PROB.get((toy.label, mode), 0.05)
            ok = self.rng.random() < p
            samples = self._sensors_for(mode, toy, ok)
            held = hold_check.is_held(mode, samples, expected_width_mm=toy.min_width_mm)
            self.t += T_ACQUIRE[mode] + (0 if held else T_FAIL_DETECT[mode])
            return [C.HoldResult(held=held)]
        if isinstance(a, C.ReleaseAndRetreat):
            self.t += T_RELEASE
            return []
        if isinstance(a, C.StowInBin):
            self.t += T_STOW
            return [C.Stowed()]
        if isinstance(a, C.EmptyBinAtToyBox):
            self.t += T_EMPTY_BIN + math.hypot(*self.xy) / DRIVE_SPEED_MPS
            self.xy = (0.0, 0.0)
            return [C.BinEmptied()]
        if isinstance(a, C.GoDock):
            self.t += T_DOCK
            return [C.Docked()]
        if isinstance(a, C.FreezeArm):
            self.t += self.rng.uniform(3, 15)
            self.paused = False
            return [C.PersonClear()]
        return []


@dataclass
class RunResult:
    seed: int
    duration_s: float
    toys: int
    picked: int
    skipped: List[Tuple[str, str]]
    attempts: List[C.Attempt]
    trace: List[Tuple[float, str, str, str]]
    final_state: str


def run_once(seed: int, n_toys: int = 30, cfg: C.Config = C.Config()) -> RunResult:
    rng = random.Random(seed)
    room, truth = make_room(rng, n_toys)
    robot = SimRobot(rng, room, truth)
    ctx = C.Ctx(cfg=cfg)
    queue: List[C.Event] = [C.Start()]
    trace = []
    steps = 0
    while queue and steps < 5000:
        ev = queue.pop(0)
        before = ctx.state
        ctx, actions = C.step(ctx, ev)
        trace.append((round(robot.t, 1), before.value, type(ev).__name__, ctx.state.value))
        for a in actions:
            queue.extend(robot.execute(a))
        steps += 1
    n_real = sum(1 for t in room if t.id.startswith("t"))
    return RunResult(seed, robot.t, n_real, len(ctx.picked), [(s.object_id, s.reason) for s in ctx.skipped],
                     list(ctx.attempts), trace, ctx.state.value)


def summarise(results: List[RunResult]) -> dict:
    per_toy = defaultdict(list)  # (run, id) -> attempts
    for r in results:
        for a in r.attempts:
            per_toy[(r.seed, a.object_id)].append(a)
    first_try = sum(1 for v in per_toy.values() if v[0].held)
    within_2 = sum(1 for v in per_toy.values() if any(a.held for a in v[:2]))
    within_3 = sum(1 for v in per_toy.values() if any(a.held for a in v[:3]))
    attempted = len(per_toy)
    toys = sum(r.toys for r in results)
    mode_use = Counter(a.mode.value for r in results for a in r.attempts)
    mode_ok = Counter(a.mode.value for r in results for a in r.attempts if a.held)
    by_label = defaultdict(lambda: [0, 0])
    for v in per_toy.values():
        by_label[v[0].label][0] += any(a.held for a in v)
        by_label[v[0].label][1] += 1
    first_mode_by_label = defaultdict(Counter)
    for v in per_toy.values():
        first_mode_by_label[v[0].label][v[0].mode.value] += 1
    skip_reasons = Counter(reason.split(" (")[0] for r in results for _, reason in r.skipped)
    durations = [r.duration_s for r in results]
    return {
        "runs": len(results),
        "toys_total": toys,
        "toys_attempted": attempted,
        "picked_total": sum(r.picked for r in results),
        "pick_rate_of_all_toys": round(sum(r.picked for r in results) / toys, 3),
        "first_try_rate": round(first_try / attempted, 3),
        "within_2_tries_rate": round(within_2 / attempted, 3),
        "within_3_tries_rate": round(within_3 / attempted, 3),
        "mean_run_minutes": round(sum(durations) / len(durations) / 60, 2),
        "max_run_minutes": round(max(durations) / 60, 2),
        "mean_seconds_per_picked_toy": round(sum(durations) / max(1, sum(r.picked for r in results)), 1),
        "mode_attempts": dict(mode_use),
        "mode_success_rate": {m: round(mode_ok[m] / n, 3) for m, n in mode_use.items()},
        "success_by_label": {k: round(a / b, 3) for k, (a, b) in sorted(by_label.items())},
        "first_mode_by_label": {k: dict(v) for k, v in sorted(first_mode_by_label.items())},
        "skip_reasons": dict(skip_reasons),
        "final_states": dict(Counter(r.final_state for r in results)),
    }


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=200)
    ap.add_argument("--toys", type=int, default=30)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path, default=None, help="folder for summary.json, trace and plots")
    args = ap.parse_args(argv)
    results = [run_once(args.seed + i, args.toys) for i in range(args.runs)]
    summary = summarise(results)
    print(json.dumps(summary, indent=2))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "sim_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        with open(args.out / "sim_trace_run1.csv", "w") as f:
            f.write("t_s,from_state,event,to_state\n")
            for row in results[0].trace:
                f.write(",".join(map(str, row)) + "\n")
        try:
            from . import plots
            plots.write_all(results, summary, args.out)
        except ImportError as e:  # matplotlib optional
            print(f"plots skipped: {e}")


if __name__ == "__main__":
    main()
