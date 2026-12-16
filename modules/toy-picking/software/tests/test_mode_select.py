import pytest

from toypick import mode_select as M
from toypick.models import HeadCaps, Label, Mode, Texture
from helpers import toy


@pytest.mark.parametrize("label", [Label.PERSON, Label.HAND, Label.PET, Label.CABLE, Label.FOOD,
                                   Label.LIQUID, Label.PHONE])
def test_never_pick_living_or_unsafe(label):
    assert M.safety_gate(toy(label=label)) is not None


@pytest.mark.parametrize("kw,why", [
    (dict(mass=1200), "heavy"), (dict(size=(400, 100, 50)), "big"), (dict(size=(10, 8, 5)), "small"),
    (dict(moving=True), "moving"), (dict(warm=True), "warm"), (dict(confidence=0.3), "confidence"),
    (dict(nearest_person_m=0.3), "person"),
])
def test_safety_gate_reasons(kw, why):
    d = M.safety_gate(toy(**kw))
    assert d is not None and why in d.reason


def test_ok_toy_passes_gate():
    assert M.safety_gate(toy()) is None


def test_magnet_first_when_steel_sensed():
    t = toy(label=Label.FIGURE, metal=True, patch=30)
    assert M.score_modes(t)[0].mode == Mode.MAGNET


def test_magnet_first_for_diecast_label():
    t = toy(label=Label.DIECAST, size=(80, 35, 30), patch=25)
    assert M.score_modes(t)[0].mode == Mode.MAGNET


def test_no_magnet_when_sensor_says_no_steel():
    t = toy(label=Label.DIECAST, size=(80, 35, 30), patch=25, metal=False)
    assert M.score_magnet(t, HeadCaps()).score == 0
    assert M.score_modes(t)[0].mode == Mode.GRIP


def test_suction_first_for_flat_book():
    t = toy(label=Label.FLAT, size=(250, 200, 10), mass=300, patch=150)
    assert M.score_modes(t)[0].mode == Mode.SUCTION


@pytest.mark.parametrize("tex", [Texture.FABRIC, Texture.STUDDED, Texture.HOLED])
def test_suction_ruled_out_by_texture(tex):
    assert M.score_suction(toy(texture=tex, patch=60), HeadCaps()).score == 0


def test_grip_for_plush_and_bricks():
    assert M.score_modes(toy(label=Label.PLUSH, size=(200, 120, 100), texture=Texture.FABRIC, patch=0))[0].mode == Mode.GRIP
    assert M.score_modes(toy(label=Label.BRICK, size=(32, 16, 11), mass=3, texture=Texture.STUDDED, patch=0))[0].mode == Mode.GRIP


def test_big_ball_prefers_suction_small_ball_can_grip():
    big = toy(label=Label.BALL, size=(150, 150, 150), patch=60, mass=200)
    assert M.score_modes(big)[0].mode == Mode.SUCTION
    small = toy(label=Label.BALL, size=(60, 60, 60), patch=0, mass=50)
    assert M.score_modes(small)[0].mode == Mode.GRIP


def test_combined_for_heavy_metal_item():
    t = toy(label=Label.DIECAST, size=(100, 45, 40), mass=450, patch=40, metal=True)
    modes = [m.mode for m in M.score_modes(t)]
    assert modes[0] == Mode.COMBINED


def test_head_without_magnet_never_picks_magnet():
    caps = HeadCaps(modes=frozenset({Mode.GRIP, Mode.SUCTION, Mode.COMBINED}))
    t = toy(label=Label.DIECAST, metal=True, patch=30)
    assert Mode.MAGNET not in M.plan_attempts(t, caps)


def test_plan_attempts_pads_to_three_tries():
    brick = toy(label=Label.BRICK, size=(32, 16, 11), mass=3, texture=Texture.STUDDED, patch=0)
    assert M.plan_attempts(brick) == (Mode.GRIP, Mode.GRIP, Mode.GRIP)


def test_plan_attempts_falls_back_across_modes():
    flat = toy(label=Label.FLAT, size=(180, 90, 12), mass=200, patch=80)
    modes = M.plan_attempts(flat)
    assert modes[0] == Mode.SUCTION and Mode.GRIP in modes


def test_too_wide_plush_has_no_mode():
    assert M.plan_attempts(toy(label=Label.PLUSH, size=(300, 250, 150), texture=Texture.FABRIC, patch=0)) == ()


def test_scores_are_deterministic_and_bounded():
    t = toy(label=Label.BALL, size=(90, 90, 90), patch=50)
    a, b = M.score_modes(t), M.score_modes(t)
    assert a == b
    assert all(0.0 <= s.score <= 1.0 for s in a)


def test_experience_overrides_rules_over_time():
    t = toy(label=Label.FLAT, size=(250, 200, 10), mass=300, patch=150)
    rules = M.score_modes(t)
    assert rules[0].mode == Mode.SUCTION
    history = {(Label.FLAT, Mode.SUCTION): (5, 100), (Label.FLAT, Mode.GRIP): (95, 100)}
    learned = M.blend_with_experience(rules, Label.FLAT, history)
    assert learned[0].mode == Mode.GRIP


def test_experience_noop_without_history():
    t = toy()
    rules = M.score_modes(t)
    assert [m.score for m in M.blend_with_experience(rules, t.label, {})] == [m.score for m in rules]
