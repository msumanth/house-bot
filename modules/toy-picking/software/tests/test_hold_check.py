from toypick import hold_check as H
from toypick.models import HeadSensors, Mode


def s(gap=30, load=40, vac=0.0, tof=30, metal=False, t=0.0):
    return HeadSensors(gap, load, vac, tof, metal, t)


def test_grip_held_needs_gap_and_load():
    assert H.grip_held(s(gap=30, load=40))
    assert not H.grip_held(s(gap=1, load=60))   # closed on nothing
    assert not H.grip_held(s(gap=30, load=5))   # touching but not squeezing


def test_grip_snag_detected():
    assert not H.grip_held(s(gap=80, load=40), expected_width_mm=40)


def test_suction_needs_half_second_below_target():
    ramp = [s(vac=-60, t=0.1 * k) for k in range(4)]
    assert not H.suction_held(ramp)  # only 0.3 s
    ok = [s(vac=-60, t=0.1 * k) for k in range(7)]
    assert H.suction_held(ok)
    leak = ok[:-1] + [s(vac=-20, t=0.6)]
    assert not H.suction_held(leak)


def test_suction_fails_fast_within_one_second():
    weak = [s(vac=-15, t=0.1 * k) for k in range(11)]
    assert H.suction_failed_fast(weak)
    assert not H.suction_failed_fast(weak[:5])


def test_magnet_held_when_steel_still_sensed_after_lift():
    assert H.magnet_held(s(metal=True), s(metal=True))
    assert not H.magnet_held(s(metal=True), s(metal=False))  # dropped during lift
    assert not H.magnet_held(s(metal=False), s(metal=False))


def test_combined_needs_holder_and_finger_contact():
    samples = [s(vac=-60, load=10, t=0.1 * k) for k in range(7)]
    assert H.is_held(Mode.COMBINED, samples)
    no_fingers = [s(vac=-60, load=0, t=0.1 * k) for k in range(7)]
    assert not H.is_held(Mode.COMBINED, no_fingers)
