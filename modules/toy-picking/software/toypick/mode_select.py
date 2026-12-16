"""Choose how to pick each toy: gripper, suction, magnet or combined.

Implements the v1 starting rules from docs/chores/toy-picking-design-v1.md
("How it chooses the mode"), as pure functions:

    safety_gate(obs)            -> SkipDecision | None
    score_modes(obs, caps)      -> ModeScores, best first
    plan_attempts(obs, caps)    -> up to 3 modes to try, in order
    blend_with_experience(...)  -> rule scores pulled toward logged success rates

Scores are rough "chance of a good hold" numbers (guesses) used only to rank
modes. The learned model that replaces them later plugs in through
``blend_with_experience``.
"""
from __future__ import annotations

from typing import Mapping, Optional, Tuple

from .models import (
    NEVER_PICK,
    HeadCaps,
    Label,
    Mode,
    ModeScore,
    Observation,
    SafetyLimits,
    SkipDecision,
    Texture,
)

GRIP_LABELS = frozenset({Label.BLOCK, Label.BRICK, Label.FIGURE})
SUCTION_BLOCKING_TEXTURES = frozenset({Texture.FABRIC, Texture.STUDDED, Texture.HOLED})
PLUSH_SQUASH = 0.6  # plush compresses to about 60% of its width when squeezed
MAGNET_LABELS = frozenset({Label.DIECAST, Label.MAGNETIC_TILE})


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


# ---------------------------------------------------------------- rule 1: skip

def safety_gate(obs: Observation, limits: SafetyLimits = SafetyLimits()) -> Optional[SkipDecision]:
    """Return why the object must be skipped, or None if it may be picked."""
    if obs.label in NEVER_PICK:
        return SkipDecision(obs.id, f"never pick: {obs.label.value}")
    if obs.nearest_person_m < limits.stop_on_person_within_m:
        return SkipDecision(obs.id, f"person within {limits.stop_on_person_within_m} m")
    if obs.moving:
        return SkipDecision(obs.id, "object is moving")
    if obs.warm:
        return SkipDecision(obs.id, "object is warm")
    if obs.confidence < limits.min_confidence:
        return SkipDecision(obs.id, f"low detector confidence {obs.confidence:.2f}")
    if obs.mass_g_est > limits.max_mass_g:
        return SkipDecision(obs.id, f"too heavy ({obs.mass_g_est:.0f} g)")
    if obs.max_dim_mm > limits.max_dim_mm:
        return SkipDecision(obs.id, f"too big ({obs.max_dim_mm:.0f} mm)")
    if obs.max_dim_mm < limits.min_dim_mm:
        return SkipDecision(obs.id, f"too small ({obs.max_dim_mm:.0f} mm)")
    return None


# ------------------------------------------------------- rules 2 to 5: scoring

def score_magnet(obs: Observation, caps: HeadCaps) -> ModeScore:
    if Mode.MAGNET not in caps.modes:
        return ModeScore(Mode.MAGNET, 0.0, ("head has no magnet",))
    if obs.metal_detected is False:
        return ModeScore(Mode.MAGNET, 0.0, ("no steel sensed at hover",))
    if obs.mass_g_est > caps.magnet_max_g:
        return ModeScore(Mode.MAGNET, 0.05, ("too heavy for magnet alone",))
    reasons = []
    s = 0.0
    if obs.metal_detected:
        s += 0.9
        reasons.append("steel sensed at hover")
    elif obs.label in MAGNET_LABELS:
        s += 0.75
        reasons.append(f"label {obs.label.value} usually magnetic")
    else:
        return ModeScore(Mode.MAGNET, 0.0, ("no sign of steel",))
    if obs.flat_patch_mm < 15:
        s -= 0.3
        reasons.append("no flat face for the palm")
    return ModeScore(Mode.MAGNET, _clamp(s), tuple(reasons))


def score_suction(obs: Observation, caps: HeadCaps) -> ModeScore:
    if Mode.SUCTION not in caps.modes:
        return ModeScore(Mode.SUCTION, 0.0, ("head has no suction",))
    if obs.texture in SUCTION_BLOCKING_TEXTURES:
        return ModeScore(Mode.SUCTION, 0.0, (f"{obs.texture.value} surface will not seal",))
    if obs.flat_patch_mm < 40:
        return ModeScore(Mode.SUCTION, 0.05, ("no smooth patch >= 40 mm",))
    if obs.mass_g_est > caps.suction_max_g:
        return ModeScore(Mode.SUCTION, 0.1, ("too heavy for suction alone",))
    s = 0.7
    reasons = ["smooth patch >= 40 mm"]
    if obs.label == Label.FLAT:
        s += 0.2
        reasons.append("flat item: top-down suction is ideal")
    if obs.label == Label.BALL and obs.min_width_mm >= 100:
        s += 0.15
        reasons.append("large ball: too wide to grip well")
    if obs.texture == Texture.ROUGH:
        s -= 0.25
        reasons.append("rough surface may leak")
    return ModeScore(Mode.SUCTION, _clamp(s), tuple(reasons))


def score_grip(obs: Observation, caps: HeadCaps) -> ModeScore:
    if Mode.GRIP not in caps.modes:
        return ModeScore(Mode.GRIP, 0.0, ("head has no fingers",))
    w = obs.min_width_mm * (PLUSH_SQUASH if obs.label == Label.PLUSH else 1.0)
    if w > caps.max_opening_mm - 10:
        return ModeScore(Mode.GRIP, 0.05, (f"{w:.0f} mm too wide for {caps.max_opening_mm:.0f} mm opening",))
    s = 0.6
    reasons = ["default mode"]
    if obs.label == Label.PLUSH:
        s += 0.3
        reasons.append("plush: grip deep and wide (squashes to fit)")
    elif obs.label in GRIP_LABELS:
        s += 0.2
        reasons.append(f"{obs.label.value}: good finger shape")
    elif obs.label == Label.BALL:
        s += 0.1 if w < 100 else -0.25
        reasons.append("ball" + (" under 10 cm" if w < 100 else " over 10 cm"))
    if obs.size_mm[2] < 15:
        s -= 0.3
        reasons.append("very thin: nails must slide under")
    if obs.mass_g_est > 600:
        s -= 0.15
        reasons.append("heavy for 20 N squeeze")
    return ModeScore(Mode.GRIP, _clamp(s), tuple(reasons))


def score_combined(obs: Observation, caps: HeadCaps, magnet: ModeScore, suction: ModeScore,
                   grip: ModeScore) -> ModeScore:
    if Mode.COMBINED not in caps.modes or grip.score < 0.2:
        return ModeScore(Mode.COMBINED, 0.0, ("needs fingers plus suction or magnet",))
    holder = max(magnet, suction, key=lambda m: m.score)
    if holder.score < 0.3:
        return ModeScore(Mode.COMBINED, 0.0, ("no suction or magnet hold available",))
    heavy = obs.mass_g_est > 400
    bonus = 0.12 if heavy else -0.1  # costs time, only worth it for heavy or slippery items
    return ModeScore(
        Mode.COMBINED,
        _clamp(holder.score + bonus),
        (f"{holder.mode.value} holds, fingers steady it",) + (("heavy item",) if heavy else ()),
    )


def score_modes(obs: Observation, caps: HeadCaps = HeadCaps()) -> Tuple[ModeScore, ...]:
    """All four modes, best first. Ties break in the order magnet, suction, grip, combined."""
    m = score_magnet(obs, caps)
    s = score_suction(obs, caps)
    g = score_grip(obs, caps)
    c = score_combined(obs, caps, m, s, g)
    order = {Mode.MAGNET: 0, Mode.SUCTION: 1, Mode.GRIP: 2, Mode.COMBINED: 3}
    return tuple(sorted((m, s, g, c), key=lambda x: (-x.score, order[x.mode])))


def plan_attempts(obs: Observation, caps: HeadCaps = HeadCaps(), max_tries: int = 3,
                  min_score: float = 0.2) -> Tuple[Mode, ...]:
    """Modes to try in order, up to ``max_tries``.

    Feasible modes go best first. If fewer than ``max_tries`` are feasible the
    list is padded by cycling through them again, so a brick (grip only) still
    gets a second and third re-aimed grip before it is skipped.
    """
    feasible = tuple(ms.mode for ms in score_modes(obs, caps) if ms.score >= min_score)
    if not feasible:
        return ()
    return tuple(feasible[i % len(feasible)] for i in range(max_tries))


# ------------------------------------------------------------- learning hook

def blend_with_experience(scores: Tuple[ModeScore, ...], label: Label,
                          history: Mapping[Tuple[Label, Mode], Tuple[int, int]],
                          prior_weight: float = 10.0) -> Tuple[ModeScore, ...]:
    """Pull each rule score toward the logged success rate for (label, mode).

    ``history[(label, mode)] = (successes, attempts)``. With no history the rule
    score is returned unchanged; with many attempts the logged rate dominates.
    This is a Beta-prior update with the rule score as the prior mean.
    """
    out = []
    for ms in scores:
        succ, n = history.get((label, ms.mode), (0, 0))
        if n == 0 or ms.score == 0.0:
            out.append(ms)
            continue
        post = (ms.score * prior_weight + succ) / (prior_weight + n)
        out.append(ModeScore(ms.mode, post, ms.reasons + (f"history {succ}/{n}",)))
    return tuple(sorted(out, key=lambda x: -x.score))
