"""The cleanup run as a pure state machine.

    step(ctx, event) -> (new_ctx, actions)

``ctx`` is an immutable ``Ctx``; ``event`` is what the robot reported; the
returned ``actions`` are what the robot should do next. A thin imperative
runner (see ``sim.py`` or a real robot driver) executes actions and feeds
the resulting events back in. All decisions live here, so the whole run can
be tested without hardware.

States follow the 9-step pick cycle in the v1 design, plus PAUSED (person or
pet too close) and ABORTED (E-stop or fault).
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Optional, Tuple, Union

from . import mode_select, planner
from .models import GraspPlan, HeadCaps, Mode, Observation, SafetyLimits, SkipDecision


class S(str, Enum):
    IDLE = "IDLE"
    PRECHECK = "PRECHECK"
    SCAN = "SCAN"
    NEXT_TARGET = "NEXT_TARGET"
    DRIVE = "DRIVE"
    APPROACH = "APPROACH"
    ACQUIRE = "ACQUIRE"
    STOW = "STOW"
    EMPTY_BIN = "EMPTY_BIN"
    RETURN = "RETURN"
    DONE = "DONE"
    PAUSED = "PAUSED"
    ABORTED = "ABORTED"


# ------------------------------------------------------------------ events
@dataclass(frozen=True)
class Start: pass
@dataclass(frozen=True)
class PrecheckResult:
    battery_pct: float
    bin_empty: bool
@dataclass(frozen=True)
class ScanDone:
    observations: Tuple[Observation, ...]
@dataclass(frozen=True)
class Arrived:
    ok: bool
@dataclass(frozen=True)
class Hovering:
    """Head is at the pre-grasp pose. ``metal`` comes from a light touch probe with the
    magnet stem (the M8 inductive sensor only reaches 2 mm), or None if not probed."""
    ok: bool
    metal: Optional[bool] = None
@dataclass(frozen=True)
class HoldResult:
    held: bool
    duration_s: float = 0.0
@dataclass(frozen=True)
class Stowed: pass
@dataclass(frozen=True)
class BinEmptied: pass
@dataclass(frozen=True)
class Docked: pass
@dataclass(frozen=True)
class PersonNear: pass
@dataclass(frozen=True)
class PersonClear: pass
@dataclass(frozen=True)
class EStop:
    reason: str = "e-stop"

Event = Union[Start, PrecheckResult, ScanDone, Arrived, Hovering, HoldResult, Stowed, BinEmptied,
              Docked, PersonNear, PersonClear, EStop]


# ----------------------------------------------------------------- actions
@dataclass(frozen=True)
class CheckReady: pass
@dataclass(frozen=True)
class ScanRoom: pass
@dataclass(frozen=True)
class DriveTo:
    pose: Tuple[float, float, float]
    target_id: str
@dataclass(frozen=True)
class MoveToPreGrasp:
    plan: GraspPlan
@dataclass(frozen=True)
class Acquire:
    plan: GraspPlan
@dataclass(frozen=True)
class ReleaseAndRetreat:
    mode: Mode
@dataclass(frozen=True)
class StowInBin: pass
@dataclass(frozen=True)
class EmptyBinAtToyBox: pass
@dataclass(frozen=True)
class GoDock: pass
@dataclass(frozen=True)
class FreezeArm:
    reason: str
@dataclass(frozen=True)
class SafeStop:
    reason: str
@dataclass(frozen=True)
class Report:
    picked: Tuple[str, ...]
    skipped: Tuple[SkipDecision, ...]
    attempts: Tuple["Attempt", ...]

Action = Union[CheckReady, ScanRoom, DriveTo, MoveToPreGrasp, Acquire, ReleaseAndRetreat, StowInBin,
               EmptyBinAtToyBox, GoDock, FreezeArm, SafeStop, Report]


@dataclass(frozen=True)
class Attempt:
    object_id: str
    label: str
    mode: Mode
    held: bool
    try_no: int


@dataclass(frozen=True)
class Config:
    caps: HeadCaps = HeadCaps()
    limits: SafetyLimits = SafetyLimits()
    max_tries: int = 3
    min_battery_pct: float = 25.0
    bin_capacity: int = 8


@dataclass(frozen=True)
class Ctx:
    state: S = S.IDLE
    cfg: Config = Config()
    robot_xy: Tuple[float, float] = (0.0, 0.0)
    queue: Tuple[Observation, ...] = ()
    current: Optional[Observation] = None
    modes: Tuple[Mode, ...] = ()
    try_no: int = 0
    plan: Optional[GraspPlan] = None
    in_bin: int = 0
    picked: Tuple[str, ...] = ()
    skipped: Tuple[SkipDecision, ...] = ()
    attempts: Tuple[Attempt, ...] = ()
    resume: Optional[S] = None
    paused_from: Optional[S] = None
    fault: str = ""


NO_ACTIONS: Tuple[Action, ...] = ()


def _report(ctx: Ctx) -> Report:
    return Report(ctx.picked, ctx.skipped, ctx.attempts)


def _finish(ctx: Ctx) -> Tuple[Ctx, Tuple[Action, ...]]:
    if ctx.in_bin:
        return replace(ctx, state=S.EMPTY_BIN, resume=S.RETURN), (EmptyBinAtToyBox(),)
    return replace(ctx, state=S.RETURN), (GoDock(),)


def _next_target(ctx: Ctx) -> Tuple[Ctx, Tuple[Action, ...]]:
    """Take toys off the queue until one passes the safety gate and has a feasible mode."""
    queue = ctx.queue
    skipped = ctx.skipped
    while queue:
        toy, queue = queue[0], queue[1:]
        skip = mode_select.safety_gate(toy, ctx.cfg.limits)
        if skip:
            skipped += (skip,)
            continue
        modes = mode_select.plan_attempts(toy, ctx.cfg.caps, ctx.cfg.max_tries)
        if not modes:
            skipped += (SkipDecision(toy.id, "no feasible pick mode"),)
            continue
        pose = planner.park_pose(ctx.robot_xy, toy.position_m)
        new = replace(ctx, state=S.DRIVE, queue=queue, skipped=skipped, current=toy,
                      modes=modes, try_no=0, plan=None)
        return new, (DriveTo(pose, toy.id),)
    return _finish(replace(ctx, queue=(), skipped=skipped, current=None))


def _plan_current(ctx: Ctx) -> Tuple[Ctx, Tuple[Action, ...]]:
    """Plan the grasp for the current try, or give up on the toy."""
    while ctx.try_no < len(ctx.modes):
        mode = ctx.modes[ctx.try_no]
        plan = planner.grasp_plan(ctx.current, mode, ctx.cfg.caps)
        if plan is not None:
            return replace(ctx, state=S.APPROACH, plan=plan), (MoveToPreGrasp(plan),)
        ctx = replace(ctx, try_no=ctx.try_no + 1)
    made = sum(1 for a in ctx.attempts if a.object_id == ctx.current.id)
    reason = f"failed after {made} tries" if made else "no grasp plan fits"
    ctx = replace(ctx, skipped=ctx.skipped + (SkipDecision(ctx.current.id, reason),))
    return _next_target(ctx)


def step(ctx: Ctx, ev: Event) -> Tuple[Ctx, Tuple[Action, ...]]:
    # Global events first: safety always wins.
    if isinstance(ev, EStop):
        return replace(ctx, state=S.ABORTED, fault=ev.reason), (SafeStop(ev.reason), _report(ctx))
    if isinstance(ev, PersonNear):
        if ctx.state in (S.PAUSED, S.ABORTED, S.DONE, S.IDLE):
            return ctx, NO_ACTIONS
        return replace(ctx, state=S.PAUSED, paused_from=ctx.state), (FreezeArm("person or pet nearby"),)
    if isinstance(ev, PersonClear):
        if ctx.state != S.PAUSED:
            return ctx, NO_ACTIONS
        # Resume conservatively: redo the step that was interrupted.
        back = replace(ctx, state=ctx.paused_from, paused_from=None)
        return _redo(back)

    st = ctx.state
    if st == S.IDLE and isinstance(ev, Start):
        return replace(ctx, state=S.PRECHECK), (CheckReady(),)
    if st == S.PRECHECK and isinstance(ev, PrecheckResult):
        if ev.battery_pct < ctx.cfg.min_battery_pct:
            return replace(ctx, state=S.DONE, fault="battery low"), (Report((), (), ()),)
        if not ev.bin_empty:
            return replace(ctx, state=S.EMPTY_BIN, resume=S.SCAN), (EmptyBinAtToyBox(),)
        return replace(ctx, state=S.SCAN), (ScanRoom(),)
    if st == S.SCAN and isinstance(ev, ScanDone):
        order = planner.nearest_first(ctx.robot_xy, ev.observations)
        return _next_target(replace(ctx, queue=order))
    if st == S.DRIVE and isinstance(ev, Arrived):
        if not ev.ok:
            ctx = replace(ctx, skipped=ctx.skipped + (SkipDecision(ctx.current.id, "could not reach"),))
            return _next_target(ctx)
        ctx = replace(ctx, robot_xy=ctx.current.position_m[:2])
        return _plan_current(ctx)
    if st == S.APPROACH and isinstance(ev, Hovering):
        if not ev.ok:
            return _plan_current(replace(ctx, try_no=ctx.try_no + 1))
        if ev.metal is not None and ctx.current.metal_detected is None:
            # Palm sensor now knows about steel: re-rank remaining tries (rule 2).
            toy = replace(ctx.current, metal_detected=ev.metal)
            modes = mode_select.plan_attempts(toy, ctx.cfg.caps, ctx.cfg.max_tries)
            if modes and modes[0] != ctx.plan.mode:
                ctx = replace(ctx, current=toy, modes=modes, try_no=0)
                return _plan_current(ctx)
            ctx = replace(ctx, current=toy, modes=modes or ctx.modes)
        return replace(ctx, state=S.ACQUIRE), (Acquire(ctx.plan),)
    if st == S.ACQUIRE and isinstance(ev, HoldResult):
        att = Attempt(ctx.current.id, ctx.current.label.value, ctx.plan.mode, ev.held, ctx.try_no + 1)
        ctx = replace(ctx, attempts=ctx.attempts + (att,))
        if ev.held:
            return replace(ctx, state=S.STOW), (StowInBin(),)
        ctx = replace(ctx, try_no=ctx.try_no + 1)
        nctx, acts = _plan_current(ctx)
        return nctx, (ReleaseAndRetreat(att.mode),) + acts
    if st == S.STOW and isinstance(ev, Stowed):
        ctx = replace(ctx, in_bin=ctx.in_bin + 1, picked=ctx.picked + (ctx.current.id,), current=None)
        if ctx.in_bin >= ctx.cfg.bin_capacity:
            return replace(ctx, state=S.EMPTY_BIN, resume=S.NEXT_TARGET), (EmptyBinAtToyBox(),)
        return _next_target(ctx)
    if st == S.EMPTY_BIN and isinstance(ev, BinEmptied):
        ctx = replace(ctx, in_bin=0)
        nxt, ctx = ctx.resume, replace(ctx, resume=None)
        if nxt == S.SCAN:
            return replace(ctx, state=S.SCAN), (ScanRoom(),)
        if nxt == S.RETURN:
            return replace(ctx, state=S.RETURN), (GoDock(),)
        return _next_target(ctx)
    if st == S.RETURN and isinstance(ev, Docked):
        return replace(ctx, state=S.DONE), (_report(ctx),)
    # Unexpected event for this state: ignore (logged by the runner).
    return ctx, NO_ACTIONS


def _redo(ctx: Ctx) -> Tuple[Ctx, Tuple[Action, ...]]:
    st = ctx.state
    if st == S.PRECHECK:
        return ctx, (CheckReady(),)
    if st == S.SCAN:
        return ctx, (ScanRoom(),)
    if st == S.DRIVE:
        return ctx, (DriveTo(planner.park_pose(ctx.robot_xy, ctx.current.position_m), ctx.current.id),)
    if st in (S.APPROACH, S.ACQUIRE):
        # Back off and re-approach the same try; a person may have moved the toy.
        return replace(ctx, state=S.APPROACH), (MoveToPreGrasp(ctx.plan),)
    if st == S.STOW:
        return ctx, (StowInBin(),)
    if st == S.EMPTY_BIN:
        return ctx, (EmptyBinAtToyBox(),)
    if st == S.RETURN:
        return ctx, (GoDock(),)
    return ctx, NO_ACTIONS
