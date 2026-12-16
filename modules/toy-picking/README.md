# Toy-picking module (TPH-0)

The first buildable module of House bot: a three-mode head (grip, suction, magnet) with its circuit, printable parts, firmware and the software that decides how to pick each toy. It is a bench prototype that mounts on any arm through a 50 mm flange. It implements the [toy-picking design v1](../../docs/chores/toy-picking-design-v1.md) and records where it differs.

![Assembly](cad/renders/assembly.png)

**Status (Dec 2026):** designed and verified in software only. 80 tests pass, all printed parts clear each other at every opening, and a 200-run simulation meets the design targets under guessed pick rates. Nothing has been printed or built yet; the [bench test plan](docs/bring-up.md) is next. Parts cost about $72 *(guess prices)*.

## What's here

| Folder | Contents | Start with |
| --- | --- | --- |
| [docs/](docs/) | Design, circuit, CAD, software, workflows, bench test plan | [design.md](docs/design.md) |
| [cad/](cad/) | Parametric OpenSCAD, 10 STLs, renders, collision check | [docs/cad.md](docs/cad.md) |
| [hardware/](hardware/) | 5 schematic sheets, netlist, BOM, pin map | [docs/circuit.md](docs/circuit.md) |
| [firmware/head_controller/](firmware/head_controller/) | MicroPython for the Raspberry Pi Pico | [README](firmware/head_controller/README.md) |
| [software/](software/) | `toypick` Python package, simulator, tests | [docs/software.md](docs/software.md) |
| [diagrams/](diagrams/) | Workflow, mode selection, state machine, electrical, safety | [docs/workflows.md](docs/workflows.md) |
| [evidence/](evidence/) | Test report, fit check, simulation results, bugs found | [evidence/README.md](evidence/README.md) |
| [feature/](feature/) | `.hbf` manifest for the toy-pickup chore | [manifest.yaml](feature/manifest.yaml) |

## Quick start

```bash
cd software && pip install pytest matplotlib && python -m pytest -q
python -m toypick.sim --runs 200 --out ../evidence
cd ../cad && ./export.sh && ./check_fit.sh        # needs OpenSCAD
cd ../hardware/schematics && python make_schematics.py   # needs schemdraw
cd ../../diagrams && ./build.sh                    # needs Graphviz
```

## Changes from the v1 design

| v1 design | TPH-0 | Why |
| --- | --- | --- |
| Magnet palm with suction cup popping out of it | Suction and magnet on two compliant stems beside the fingers | A palm can't reach a flat toy past 66 mm fingers |
| Electro-permanent magnet | 12 V holding electromagnet | Easy to buy; electro-permanent magnet stays the production plan |
| Metal sensed at hover | Light touch probe with the magnet stem | Cheap inductive sensors only reach about 2 mm |
| Lead-screw gripper | Rack and pinion on a serial-bus servo | Off-the-shelf position and load feedback |
| Head controller in the palm, CAN-FD | Pico off-head, USB serial, same message format | Faster bring-up; the protocol fits CAN-FD later |

## Decisions for you

- Big plush (wider than about 167 mm) doesn't fit. Widen the gripper to 150 mm, or grab limbs later?
- Which arm should the head go on for bench tests: a hobby arm, or the brushless joint modules from the v1 parts list?
