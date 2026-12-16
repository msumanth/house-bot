from dataclasses import replace

from toypick import cycle as C
from toypick.models import Label, Mode, Texture
from helpers import toy

BLOCK = toy(id="b1", pos=(1.0, 0.0, 0.025))
FLAT = toy(id="f1", label=Label.FLAT, size=(180, 90, 12), mass=200, patch=80, pos=(2.0, 0.5, 0.005))
CABLE = toy(id="c1", label=Label.CABLE, pos=(0.5, 0.0, 0.0))


def drive(ctx, *events):
    acts = ()
    for e in events:
        ctx, acts = C.step(ctx, e)
    return ctx, acts


def start(observations):
    ctx = C.Ctx()
    return drive(ctx, C.Start(), C.PrecheckResult(90, True), C.ScanDone(tuple(observations)))


def test_happy_path_one_toy():
    ctx, acts = start([BLOCK])
    assert ctx.state == C.S.DRIVE and isinstance(acts[0], C.DriveTo)
    ctx, acts = drive(ctx, C.Arrived(True))
    assert ctx.state == C.S.APPROACH and acts[0].plan.mode == Mode.GRIP
    ctx, acts = drive(ctx, C.Hovering(True, metal=False))
    assert ctx.state == C.S.ACQUIRE and isinstance(acts[0], C.Acquire)
    ctx, acts = drive(ctx, C.HoldResult(True), C.Stowed())
    assert ctx.state == C.S.EMPTY_BIN  # queue empty, bin has a toy
    ctx, acts = drive(ctx, C.BinEmptied(), C.Docked())
    assert ctx.state == C.S.DONE and ctx.picked == ("b1",)
    assert isinstance(acts[0], C.Report)


def test_unsafe_objects_are_skipped_not_driven_to():
    ctx, acts = start([CABLE, BLOCK])
    assert ctx.current.id == "b1"
    assert ctx.skipped[0].object_id == "c1"


def test_failed_hold_falls_back_to_next_mode():
    ctx, _ = start([FLAT])
    ctx, acts = drive(ctx, C.Arrived(True), C.Hovering(True, metal=False))
    assert ctx.plan.mode == Mode.SUCTION
    ctx, acts = drive(ctx, C.HoldResult(False))
    assert isinstance(acts[0], C.ReleaseAndRetreat)
    assert isinstance(acts[1], C.MoveToPreGrasp) and acts[1].plan.mode != Mode.SUCTION


def test_gives_up_after_three_tries():
    ctx, _ = start([BLOCK])
    ctx, _ = drive(ctx, C.Arrived(True))
    for _ in range(3):
        ctx, _ = drive(ctx, C.Hovering(True, metal=False), C.HoldResult(False))
    assert ctx.skipped[-1].reason == "failed after 3 tries"
    assert len(ctx.attempts) == 3
    assert ctx.state == C.S.RETURN


def test_palm_metal_sensor_switches_to_magnet():
    fig = toy(id="m1", label=Label.FIGURE, size=(80, 40, 30), patch=30, texture=Texture.ROUGH)
    ctx, _ = start([fig])
    ctx, acts = drive(ctx, C.Arrived(True))
    assert acts[0].plan.mode == Mode.GRIP
    ctx, acts = drive(ctx, C.Hovering(True, metal=True))
    assert ctx.state == C.S.APPROACH and acts[0].plan.mode == Mode.MAGNET


def test_person_near_freezes_and_resumes_same_step():
    ctx, _ = start([BLOCK])
    ctx, _ = drive(ctx, C.Arrived(True))
    ctx, acts = drive(ctx, C.PersonNear())
    assert ctx.state == C.S.PAUSED and isinstance(acts[0], C.FreezeArm)
    # events for the old state are ignored while paused
    ctx2, acts2 = drive(ctx, C.Hovering(True))
    assert ctx2.state == C.S.PAUSED and acts2 == ()
    ctx, acts = drive(ctx, C.PersonClear())
    assert ctx.state == C.S.APPROACH and isinstance(acts[0], C.MoveToPreGrasp)


def test_pause_during_empty_bin_keeps_its_resume_target():
    ctx = C.Ctx()
    ctx, _ = drive(ctx, C.Start(), C.PrecheckResult(90, bin_empty=False))
    assert ctx.state == C.S.EMPTY_BIN
    ctx, _ = drive(ctx, C.PersonNear(), C.PersonClear(), C.BinEmptied())
    assert ctx.state == C.S.SCAN


def test_estop_from_any_state():
    ctx, _ = start([BLOCK])
    ctx, acts = drive(ctx, C.EStop("button"))
    assert ctx.state == C.S.ABORTED and isinstance(acts[0], C.SafeStop)


def test_low_battery_does_not_start():
    ctx, _ = drive(C.Ctx(), C.Start(), C.PrecheckResult(10, True))
    assert ctx.state == C.S.DONE and ctx.fault == "battery low"


def test_bin_full_triggers_empty_then_continues():
    toys = [replace(BLOCK, id=f"b{i}", position_m=(1.0 + i * 0.1, 0, 0.025)) for i in range(3)]
    ctx = C.Ctx(cfg=C.Config(bin_capacity=2))
    ctx, _ = drive(ctx, C.Start(), C.PrecheckResult(90, True), C.ScanDone(tuple(toys)))
    for _ in range(2):
        ctx, acts = drive(ctx, C.Arrived(True), C.Hovering(True, False), C.HoldResult(True), C.Stowed())
    assert ctx.state == C.S.EMPTY_BIN
    ctx, acts = drive(ctx, C.BinEmptied())
    assert ctx.state == C.S.DRIVE and ctx.current.id == "b2"


def test_step_is_pure():
    ctx, _ = start([BLOCK])
    a = C.step(ctx, C.Arrived(True))
    b = C.step(ctx, C.Arrived(True))
    assert a == b
