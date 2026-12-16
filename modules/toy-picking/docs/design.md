# Toy-picking head TPH-0: design

This is the first buildable version of the three-mode head from the [toy-picking design v1](../../../docs/chores/toy-picking-design-v1.md). It is a bench prototype: one hobby servo, printed parts and off-the-shelf sensors, about **$72 in parts** *(guess prices)* (see [BOM](../hardware/bom.csv)). It mounts on any arm through a 50 mm flange and talks to the main computer over USB.

Numbers marked *(guess)* are estimates that the [bench test plan](bring-up.md) is meant to replace.

![Assembly](../cad/renders/assembly.png)

## What it does

| Mode | Hardware | Picks |
| --- | --- | --- |
| **Grip** | Two TPU fin-ray fingers on a rack and pinion, one Feetech STS3215 servo with position and load feedback. Tip gap 0 to 110 mm, force up to 20 N (firmware cap). | Plush, blocks, bricks, figures, small balls |
| **Suction** | 30 mm bellows cup on a compliant stem, 12 V diaphragm pump, 3-way valve, vacuum sensor | Books, puzzle boards, tiles, big smooth balls |
| **Magnet** | 12 V holding electromagnet on a second compliant stem, M8 inductive sensor beside it | Die-cast cars, metal toys, magnetic tiles |
| **Combined** | Suction or magnet holds, fingers close lightly (5 N) to stop swinging | Heavy or slippery items |

The palm also has a time-of-flight sensor looking down between the fingers.

## Key design decisions

**1. Rack and pinion with converging fin-ray fingers.** One servo drives two racks in opposite directions, so the fingers always stay centred. The fingers lean inward 16 mm over their 60 mm length, so the tips meet even though the finger roots stay outside the 30 mm wide palm. Fin-ray fingers wrap around odd shapes without any extra control. The servo's load reading gives grip force, and its torque limit caps it.

**2. Suction and magnet on compliant stems, not in the palm.** The v1 design put the magnet in the palm face and popped the cup out through it. With 66 mm fingers that doesn't work: when the fingers are open, the palm can't get closer than about 66 mm to a flat book, so a palm magnet or cup can never touch it. TPH-0 puts each one on its own stem that hangs 14 mm below the fingertips and slides up freely when it touches something. Gravity returns the stems, so no spring or actuator is needed, and the stem's own weight (about 40 g *(guess)*) gives the light press a bellows cup needs to seal. The stems sit at y = ±34 mm, outside the finger plane, so they ride up out of the way when the fingers grip.

Each mode therefore has its own tool point (TCP). The planner puts the right one over the toy: grip at (0, 0, −56), suction at (0, −34, −92), magnet at (0, +51, −80) mm from the palm face. A test keeps these in step with the CAD.

**3. Steel is found by touch, not at hover.** The v1 design said the palm metal sensor would see steel "at hover height". Affordable inductive sensors only reach about 2 mm, so TPH-0 lowers the magnet stem onto the toy for a light touch probe during the approach. If it finds steel and magnet wasn't the first choice, the software re-ranks the modes. This is in [cycle.py](../software/toypick/cycle.py).

**4. Holding electromagnet now, electro-permanent magnet later.** Hobby electro-permanent magnets are hard to buy, so the prototype uses a 12 V holding electromagnet (P20/15, about 2.5 kg on thick steel). Unlike the electro-permanent magnet in the v1 design, it drops the toy if power is cut. That is acceptable on the bench and keeps the E-stop simple (see [safety](#safety)). The pocket and driver channel suit an electro-permanent magnet later.

**5. Safety cut-off in hardware.** A relay powered by the E-stop loop feeds 12 V to every actuator. If the loop opens, the actuators lose power whatever the firmware does. An optocoupler also tells the firmware, which then makes the fingers go limp, vents the cup and turns the magnet off.

**6. Functional core, imperative shell.** All decisions (safety gate, mode scores, grasp plan, hold checks, the whole cleanup state machine) are pure functions on immutable data. Only the serial driver, the simulator and the firmware board file touch the outside world. That is why 80 tests run in a quarter of a second with no hardware. See [software](software.md).

## Specs

| Spec | TPH-0 value | Source |
| --- | --- | --- |
| Tip gap | 0 to 110 mm | CAD `travel = 55` per finger |
| Grip force | 3 to 20 N, set per toy from its weight | `planner.grip_force_n`, firmware cap 20 N |
| Finger length | 66 mm below the palm | CAD |
| Stem stroke | 65 mm (tip to palm); 45 mm if the arm sits close above | CAD |
| Suction hold | about 1 kg at −60 kPa on smooth flat surfaces *(guess, from the v1 design)* | Bench test B4 |
| Magnet hold | about 0.5 kg on thin toy steel *(guess)* | Bench test B5 |
| Head mass | about 136 g printed + about 160 g bought parts, so about 0.3 kg *(guess)* | [STL report](../evidence/cad_stl_report.md) |
| Size | 66 × 90 × 93 mm without fingers and stems | CAD |
| Power | 12 V, about 1.2 A typical, 4 A peak | [Pin map](../hardware/pinmap.md) |
| Interface | 50 mm flange, 4 × M3 on 40 mm PCD, 3 mm dowel; USB serial; E-stop loop pair | CAD, circuit |

## Known gaps

- **Big plush toys.** Plush wider than about 167 mm doesn't fit even when squashed to 60%. That was 5% of simulated toys. Two fixes to choose from: grab a limb (needs part detection) or widen travel to 75 mm per finger (longer racks, a 150 mm tip gap).
- **Arm not included.** TPH-0 is the head only. The planner outputs TCP goals; any arm that can carry about 0.5 kg with the head can run it.
- **Pump location.** On the bench the pump sits off the head on a 1.5 m hose. On the robot it lives in the base, as the v1 design says.
- **Head controller off-head.** The Pico board sits in the base or on the arm for now, with a 12-wire harness. A small board in the palm is a later step.

## Safety

See the [safety layers diagram](../diagrams/safety_layers.png). Summary:

| Layer | Behaviour |
| --- | --- |
| Hardware | E-stop opens the K1 relay, which cuts 12 V to every actuator. Fingers back-drive when unpowered. The valve fails vented. Closed fingers leave no pinch gap. |
| Firmware | On E-stop: fingers limp, cup vented, magnet off, actuation refused. If the host goes silent for 500 ms the head freezes and keeps holding. Grip force over 20 N is refused. Pump and magnet turn off after 2 minutes on. |
| Feature software | Skips people, pets, hands, cables, food, phones, moving or warm objects, items over 1 kg or 35 cm or under 1.5 cm, and low-confidence detections. Pauses when a person is within 0.5 m. Stops after 3 tries per toy. |
