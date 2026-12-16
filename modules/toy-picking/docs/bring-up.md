# Bench test plan

The simulation uses guessed success rates. These bench tests replace the guesses with measured numbers, in this order. Record results in `evidence/bench/` as CSV (one row per attempt: toy, mode, held, notes), and paste the per-mode rates into `PICK_PROB` in `sim.py`.

| # | Test | Pass when | Replaces |
| --- | --- | --- | --- |
| B1 | Power and safety loop: 12 V in, open the loop | V_ACT drops to 0 V within 20 ms; GP19 goes high; head reports `ESTOP` | Schematic assumption |
| B2 | Servo bus: PING, then GRIP 0 → 110 → 0 mm | Gap reading within ±2 mm of the command | `POS_CLOSED`, pinion radius |
| B3 | Grip force: squeeze a luggage scale at 5, 10, 20 N commands | Measured force within ±25% | `STALL_TORQUE_NM`, `force_to_torque_limit` |
| B4 | Suction: 10 attempts each on a book, a puzzle board, a 15 cm ball, a Duplo brick | Vacuum ≤ −40 kPa within 1 s on smooth items; fails fast on studs | `suction_held` thresholds, `PICK_PROB` suction rows |
| B5 | Magnet: die-cast car, magnetic tile, painted tin toy; touch-probe then lift | Metal sensor true before and after lift | `magnet_held`, `PICK_PROB` magnet rows |
| B6 | Grip set: 10 attempts each on the v1 toy table (plush, blocks, bricks, balls, figures) | ≥ 85% first-try hold *(target guess)* | `PICK_PROB` grip rows |
| B7 | Heartbeat loss: unplug USB while holding | Head keeps holding, LED goes off, `HEARTBEAT_LOST` flag set on reconnect | Firmware rule |
| B8 | Pinch check: close on a finger-sized foam rod at 20 N | No marks after 10 s; fingers open by hand with power off | Safety claim |
| B9 | Endurance: 1,000 open-close cycles | No rack wear or skipped teeth | Print settings |

When B4 to B6 are done, rerun `python -m toypick.sim --runs 200 --out ../evidence` and compare against the design targets: 90% of toys in two tries, a 30-toy room in under 15 minutes.
