from toypick import sim


def test_sim_run_finishes_and_never_picks_unsafe():
    r = sim.run_once(seed=3)
    assert r.final_state == "DONE"
    picked_unsafe = [a for a in r.attempts if a.label in ("cable", "phone", "food")]
    assert not picked_unsafe


def test_sim_meets_design_targets_with_guessed_rates():
    s = sim.summarise([sim.run_once(seed=i) for i in range(30)])
    assert s["within_2_tries_rate"] >= 0.90   # design target: 90% in 1-2 tries
    assert s["max_run_minutes"] < 15          # design target: 30-toy room under 15 min
    assert s["mean_seconds_per_picked_toy"] <= 30
