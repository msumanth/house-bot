import math

from toypick import planner as P
from toypick.models import Label, Mode, Texture
from helpers import toy


def test_park_pose_puts_toy_in_reach():
    for target in [(1.0, 0.0, 0.02), (-0.5, 2.0, 0.02), (3.0, -1.0, 0.02)]:
        pose = P.park_pose((0.0, 0.0), target)
        assert P.in_reach(pose, target)


def test_nearest_first_order():
    a, b, c = toy(id="a", pos=(3, 0, 0)), toy(id="b", pos=(1, 0, 0)), toy(id="c", pos=(2, 0, 0))
    assert [t.id for t in P.nearest_first((0, 0), [a, b, c])] == ["b", "c", "a"]


def test_top_approach_for_suction_side_for_tall_plush():
    flat = toy(label=Label.FLAT, size=(250, 200, 10))
    assert P.choose_approach(flat, Mode.SUCTION) == "top"
    tall = toy(label=Label.PLUSH, size=(150, 100, 250), texture=Texture.FABRIC)
    assert P.choose_approach(tall, Mode.GRIP) == "side"


def test_grip_opening_has_margin_and_cap():
    plan = P.grasp_plan(toy(size=(60, 50, 50)), Mode.GRIP)
    assert plan.opening_mm == 70
    plan = P.grasp_plan(toy(size=(100, 100, 50)), Mode.GRIP)
    assert plan.opening_mm == 110


def test_grip_force_scales_with_weight_and_is_capped():
    light = P.grip_force_n(toy(mass=10), Mode.GRIP)
    heavy = P.grip_force_n(toy(mass=900), Mode.GRIP)
    assert light == 3.0 and heavy == 17.7
    assert P.grip_force_n(toy(mass=5000), Mode.GRIP) == 20.0
    assert P.grip_force_n(toy(), Mode.SUCTION) == 0.0


def test_pre_grasp_is_10cm_above_for_top():
    plan = P.grasp_plan(toy(label=Label.FLAT, size=(250, 200, 10), pos=(1, 0, 0.005)), Mode.SUCTION)
    assert math.isclose(plan.pre_grasp_m[2] - plan.grasp_m[2], 0.10)


def test_tcp_offsets_match_cad_params():
    import re
    from pathlib import Path
    text = (Path(__file__).resolve().parents[2] / "cad" / "params.scad").read_text()
    val = lambda name: float(re.search(rf"^{name}\s*=\s*(-?[\d.]+)", text, re.M).group(1))
    assert P.TCP_MM[Mode.SUCTION][1] == -val("stem_y")
    assert P.TCP_MM[Mode.MAGNET][1] == val("stem_y") + 17          # magnet offset in magnet_tip()
    assert P.TCP_MM[Mode.MAGNET][2] == val("stem_rest_tip_z")
    assert P.TCP_MM[Mode.GRIP][2] == -(val("finger_tab") + val("finger_len")) + 10
