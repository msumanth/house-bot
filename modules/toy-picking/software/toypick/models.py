"""Immutable data types for the toy-picking module.

Everything here is a frozen dataclass or an Enum, so the decision logic in
``mode_select``, ``hold_check``, ``planner`` and ``cycle`` can be written as
pure functions: same input, same output, no hidden state.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Tuple


class Mode(str, Enum):
    GRIP = "grip"
    SUCTION = "suction"
    MAGNET = "magnet"
    COMBINED = "combined"  # suction or magnet holds, fingers close lightly to stop swing


class Texture(str, Enum):
    SMOOTH = "smooth"
    FABRIC = "fabric"
    STUDDED = "studded"  # e.g. brick studs
    HOLED = "holed"
    ROUGH = "rough"


class Label(str, Enum):
    # toys (v1 target set)
    PLUSH = "plush"
    BLOCK = "block"
    BRICK = "brick"
    BALL = "ball"
    FLAT = "flat"  # books, puzzle boards, tiles
    DIECAST = "diecast"
    MAGNETIC_TILE = "magnetic_tile"
    FIGURE = "figure"  # plastic cars, figures, odd shapes
    UNKNOWN = "unknown"
    # never pick
    PERSON = "person"
    HAND = "hand"
    PET = "pet"
    CABLE = "cable"
    FOOD = "food"
    LIQUID = "liquid"
    PHONE = "phone"


NEVER_PICK = frozenset(
    {Label.PERSON, Label.HAND, Label.PET, Label.CABLE, Label.FOOD, Label.LIQUID, Label.PHONE}
)


Vec3 = Tuple[float, float, float]


@dataclass(frozen=True)
class Observation:
    """One detected object, fused from the head RGB-D camera and the palm sensors."""

    id: str
    label: Label
    confidence: float  # detector confidence 0..1
    position_m: Vec3  # centre, in the map frame
    size_mm: Vec3  # length, width, height (length >= width)
    mass_g_est: float
    flat_patch_mm: float = 0.0  # diameter of largest smooth flat/gently curved patch on top
    texture: Texture = Texture.SMOOTH
    metal_detected: Optional[bool] = None  # palm inductive sensor at hover; None = not yet measured
    moving: bool = False
    warm: bool = False
    nearest_person_m: float = float("inf")

    @property
    def min_width_mm(self) -> float:
        return min(self.size_mm[0], self.size_mm[1])

    @property
    def max_dim_mm(self) -> float:
        return max(self.size_mm)


@dataclass(frozen=True)
class HeadCaps:
    """What the attached head can do. Read from the head controller (GET_CAPS)."""

    modes: frozenset = frozenset({Mode.GRIP, Mode.SUCTION, Mode.MAGNET, Mode.COMBINED})
    max_opening_mm: float = 110.0
    min_object_mm: float = 15.0
    max_grip_force_n: float = 20.0  # feature manifest cap (hardware cap is 30 N)
    suction_max_g: float = 600.0
    magnet_max_g: float = 500.0


@dataclass(frozen=True)
class SafetyLimits:
    max_mass_g: float = 1000.0
    max_dim_mm: float = 350.0
    min_dim_mm: float = 15.0
    min_confidence: float = 0.5
    stop_on_person_within_m: float = 0.5


@dataclass(frozen=True)
class ModeScore:
    mode: Mode
    score: float  # 0..1, estimated chance of a good hold
    reasons: Tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class SkipDecision:
    object_id: str
    reason: str


@dataclass(frozen=True)
class GraspPlan:
    mode: Mode
    approach: str  # "top" or "side"
    pre_grasp_m: Vec3
    grasp_m: Vec3
    opening_mm: float
    force_n: float
    yaw_rad: float
    tcp_mm: Vec3 = (0.0, 0.0, 0.0)  # tool point for this mode, in the head frame (see planner.TCP_MM)


@dataclass(frozen=True)
class HeadSensors:
    """Snapshot from the head controller (READ_SENSORS)."""

    finger_gap_mm: float
    finger_load_pct: float  # servo present load, % of max
    vacuum_kpa: float  # gauge, negative = vacuum
    tof_mm: float  # palm time-of-flight distance
    metal: bool
    t_s: float = 0.0
