# Evidence

What has been checked so far, how, and what it does **not** show. Everything here is reproducible from the repository.

| Claim | Evidence | How to reproduce |
| --- | --- | --- |
| Decision logic, state machine, protocol and firmware logic behave as designed | [test_report.txt](test_report.txt): 80 tests pass | `cd software && python -m pytest -v` |
| Netlist, BOM and firmware pin map agree | `test_hardware_files.py` (in the 80) | same |
| Firmware and host use identical protocol code | `test_firmware_uses_identical_protocol_file` | same |
| CAD TCP offsets match the planner | `test_tcp_offsets_match_cad_params` | same |
| Printed parts don't collide at closed, half and full opening | [cad_fit_check.txt](cad_fit_check.txt): 24 of 24 pairs clear | `cad/check_fit.sh` |
| Parts are printable size and mass | [cad_stl_report.md](cad_stl_report.md): all parts sit on z = 0, about 136 g in total | `python cad/stl_report.py cad/stl` |
| The full cleanup loop runs end to end and meets the design targets *if* the guessed pick rates hold | [sim_summary.json](sim_summary.json), plots below | `python -m toypick.sim --runs 200 --out ../evidence` |
| Which state-machine paths are exercised | [state graph](../diagrams/state_machine_observed.png) | `diagrams/build.sh` |

## Simulation results (200 runs × 30 toys + 2 distractors)

| Metric | Result | Design target |
| --- | --- | --- |
| Held on first try | 88.2% | — |
| Held within 2 tries | 98.2% | 90% |
| Held within 3 tries | 99.7% | — |
| Toys picked, of all toys in the room | 93.9% (the rest are big plush or unreachable) | — |
| Time per room | 9.1 min average, 11.4 min worst | under 15 min |
| Time per picked toy | 19.4 s | 20 to 30 s |
| Unsafe objects picked | 0 (cables, phones, food all skipped) | 0 |

![Tries](sim_tries.png)
![First mode](sim_first_mode.png)
![Timeline](sim_timeline_run1.png)

## Bugs these checks caught during development

- **Suction never confirmed a hold.** The first simulation showed 0% suction success. The hold check needed 0.5 s of samples below target, but the sim's vacuum ramp and a floating-point edge (0.6 − 0.1 > 0.5) left the window short. The check now measures the unbroken time below target, with a tolerance.
- **Toys with only one feasible mode got one try.** A Lego brick can only be gripped, so a single failed grip skipped it. `plan_attempts` now repeats feasible modes up to 3 tries. Within-3-tries success went from 91% to 99.7% in simulation.
- **Big plush was counted as a 3-try failure.** It was really "no grasp fits". It is now rejected at scoring time with an honest reason, which exposed the 110 mm opening gap described in [design.md](../docs/design.md#known-gaps).
- **Pause overwrote the bin-emptying resume target.** Found in code review; `test_pause_during_empty_bin_keeps_its_resume_target` now guards it.

## What this does not show

- No part has been printed and no circuit has been built yet. Real pick rates, grip force, vacuum levels, magnet hold and timing are all guesses until the [bench tests](../docs/bring-up.md) run.
- The simulator's independent retries are optimistic: in reality a toy that fails once is more likely to fail again.
- The arm, base navigation and toy detector are not part of this module; the simulator stands in for them.
