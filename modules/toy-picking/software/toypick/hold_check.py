"""Decide from head sensors whether a toy is really held (pure functions).

Per-mode rules from the v1 design ("How it knows the toy is held"):

    Gripper  fingers stop before fully closing AND servo load rises to the set force
    Suction  vacuum reaches the target and holds for 0.5 s
    Magnet   the metal sensor beside the magnet still sees steel after the 5 cm lift
             (prototype; production adds the wrist load check from the design)
"""
from __future__ import annotations

from typing import Sequence

from .models import HeadSensors, Mode

GRIP_EMPTY_GAP_MM = 3.0  # fingers closed on nothing
GRIP_MIN_LOAD_PCT = 25.0
SUCTION_TARGET_KPA = -40.0
SUCTION_HOLD_S = 0.5


def grip_held(s: HeadSensors, expected_width_mm: float | None = None) -> bool:
    if s.finger_gap_mm <= GRIP_EMPTY_GAP_MM or s.finger_load_pct < GRIP_MIN_LOAD_PCT:
        return False
    if expected_width_mm is not None and s.finger_gap_mm > expected_width_mm + 15:
        return False  # stopped on something wider than the toy: probably snagged
    return True


def suction_held(samples: Sequence[HeadSensors], target_kpa: float = SUCTION_TARGET_KPA,
                 hold_s: float = SUCTION_HOLD_S) -> bool:
    """True if vacuum has stayed at or below target, without a break, for ``hold_s``."""
    if not samples or samples[-1].vacuum_kpa > target_kpa:
        return False
    since = samples[-1].t_s
    for x in reversed(samples):
        if x.vacuum_kpa > target_kpa:
            break
        since = x.t_s
    return samples[-1].t_s - since >= hold_s - 1e-6


def suction_failed_fast(samples: Sequence[HeadSensors], timeout_s: float = 1.0,
                        target_kpa: float = SUCTION_TARGET_KPA) -> bool:
    """True once ``timeout_s`` has passed since the pump started without reaching target."""
    if not samples:
        return False
    elapsed = samples[-1].t_s - samples[0].t_s
    return elapsed >= timeout_s and min(x.vacuum_kpa for x in samples) > target_kpa


def magnet_held(before_lift: HeadSensors, after_lift: HeadSensors) -> bool:
    """Steel under the magnet stem before and after the lift: the toy came up with it."""
    return before_lift.metal and after_lift.metal


def is_held(mode: Mode, samples: Sequence[HeadSensors], expected_width_mm: float | None = None) -> bool:
    """Combined mode is held if either holder is held AND fingers have contact."""
    if not samples:
        return False
    last = samples[-1]
    if mode == Mode.GRIP:
        return grip_held(last, expected_width_mm)
    if mode == Mode.SUCTION:
        return suction_held(samples)
    if mode == Mode.MAGNET:
        return magnet_held(samples[0], last)
    if mode == Mode.COMBINED:
        holder = suction_held(samples) or magnet_held(samples[0], last)
        return holder and last.finger_load_pct > 5.0
    raise ValueError(mode)
