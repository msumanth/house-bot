"""Where to park and how to approach a toy (pure geometry).

Frames: map frame is x forward / y left / z up, metres. The arm shoulder is
``SHOULDER_OFFSET_M`` in front of the base centre.
"""
from __future__ import annotations

import math
from typing import Iterable, Optional, Tuple

from .models import GraspPlan, HeadCaps, Mode, Observation, Texture

PARK_DISTANCE_M = 0.375  # toy sits 30-45 cm in front of shoulder (design: pick cycle step 4)
PARK_TOLERANCE_M = 0.075
SHOULDER_OFFSET_M = 0.12
PRE_GRASP_CLEARANCE_M = 0.10  # palm camera corrects the last 10 cm
OPENING_MARGIN_MM = 20.0
LIFT_CHECK_M = 0.05  # lift 5 cm then check the hold

# Tool centre point of each mode in the head frame (mm): palm bottom face at z = 0,
# fingers along x, suction stem at y = -34, magnet stem at y = +34 with the magnet
# 17 mm further out. Must match cad/params.scad. The arm moves the TCP, not the flange.
TCP_MM = {
    Mode.GRIP: (0.0, 0.0, -56.0),        # 10 mm above the finger tips (tips at z = -66)
    Mode.SUCTION: (0.0, -34.0, -92.0),   # bellows cup lip, stem fully extended
    Mode.MAGNET: (0.0, 51.0, -80.0),     # magnet face
    Mode.COMBINED: (0.0, -34.0, -92.0),  # suction holds, fingers steady
}


def distance_xy(a: Tuple[float, ...], b: Tuple[float, ...]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def nearest_first(robot_xy: Tuple[float, float], toys: Iterable[Observation]) -> Tuple[Observation, ...]:
    """Greedy nearest-neighbour visiting order (design: pick the nearest reachable toy first)."""
    remaining = list(toys)
    order = []
    here = robot_xy
    while remaining:
        nxt = min(remaining, key=lambda t: (distance_xy(here, t.position_m), t.id))
        order.append(nxt)
        remaining.remove(nxt)
        here = nxt.position_m[:2]
    return tuple(order)


def park_pose(robot_xy: Tuple[float, float], toy_xyz: Tuple[float, float, float]) -> Tuple[float, float, float]:
    """Base pose (x, y, heading) that faces the toy with it PARK_DISTANCE_M in front of the shoulder."""
    dx, dy = toy_xyz[0] - robot_xy[0], toy_xyz[1] - robot_xy[1]
    heading = math.atan2(dy, dx) if (dx or dy) else 0.0
    back = PARK_DISTANCE_M + SHOULDER_OFFSET_M
    return (toy_xyz[0] - back * math.cos(heading), toy_xyz[1] - back * math.sin(heading), heading)


def in_reach(base_pose: Tuple[float, float, float], toy_xyz: Tuple[float, float, float]) -> bool:
    x, y, h = base_pose
    sx, sy = x + SHOULDER_OFFSET_M * math.cos(h), y + SHOULDER_OFFSET_M * math.sin(h)
    return abs(distance_xy((sx, sy), toy_xyz) - PARK_DISTANCE_M) <= PARK_TOLERANCE_M


def choose_approach(obs: Observation, mode: Mode) -> str:
    """Top-down for suction and magnet and flat things; side for tall or soft toys."""
    if mode in (Mode.SUCTION, Mode.MAGNET, Mode.COMBINED):
        return "top"
    l, w, h = obs.size_mm
    if obs.texture == Texture.FABRIC and h > w:
        return "side"
    if h > 1.5 * w:
        return "side"
    return "top"


def grasp_plan(obs: Observation, mode: Mode, caps: HeadCaps = HeadCaps(),
               base_heading: float = 0.0) -> Optional[GraspPlan]:
    approach = choose_approach(obs, mode)
    x, y, z = obs.position_m
    top_z = z + obs.size_mm[2] / 2000.0
    if approach == "top":
        grasp = (x, y, top_z if mode != Mode.GRIP else z)
        pre = (x, y, top_z + PRE_GRASP_CLEARANCE_M)
        # close across the narrow side: yaw the wrist so fingers straddle the width
        yaw = base_heading + math.pi / 2
    else:
        grasp = (x, y, z)
        pre = (x - PRE_GRASP_CLEARANCE_M * math.cos(base_heading),
               y - PRE_GRASP_CLEARANCE_M * math.sin(base_heading), z)
        yaw = base_heading
    if mode in (Mode.GRIP, Mode.COMBINED):
        squash = 0.6 if obs.texture == Texture.FABRIC else 1.0
        opening = min(caps.max_opening_mm, obs.min_width_mm * squash + OPENING_MARGIN_MM)
        if obs.min_width_mm * squash > caps.max_opening_mm:
            return None
    else:
        opening = caps.max_opening_mm  # keep fingers out of the way
    force = grip_force_n(obs, mode, caps)
    return GraspPlan(mode, approach, pre, grasp, opening, force, yaw, TCP_MM[mode])


def grip_force_n(obs: Observation, mode: Mode, caps: HeadCaps = HeadCaps()) -> float:
    """Squeeze just enough: weight x safety factor / friction (mu ~0.5, 2 fingers)."""
    if mode == Mode.COMBINED:
        return min(5.0, caps.max_grip_force_n)  # light steadying touch only
    if mode != Mode.GRIP:
        return 0.0
    weight_n = obs.mass_g_est / 1000.0 * 9.81
    needed = weight_n * 2.0 / (2 * 0.5)  # safety factor 2, two contacts, mu 0.5
    return round(min(caps.max_grip_force_n, max(3.0, needed)), 1)
