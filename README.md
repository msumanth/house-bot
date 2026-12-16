# House bot

House bot is a modular home robot that does chores, built to be sold as a consumer product. One wheeled base takes swappable hardware modules (arms, sensor head, floor cassette, tools), and each chore is a downloadable feature package that checks the robot has the hardware it needs before it installs.

Target chores: picking up toys, washing dishes, folding clothes, floor cleaning, general cleaning and house monitoring.

## Status

- **Toy-picking module (TPH-0), Dec 2026:** head design, circuit, printable parts, firmware and control software are in [modules/toy-picking](modules/toy-picking/). Verified in software (tests, collision check, simulation); not yet built.
- **Everything else:** v0.1 / v1 design work from November 2026. Most numbers are marked *(guess)* in the docs until they are checked.

## Key design choices (proposed, not yet confirmed)

- **Platform.** A wheeled mobile manipulator: a fixed base (safety controller, compute bay, 48 V user-replaceable battery, drive, floor cassette bay, tool rack) plus a lift, sensor head, one or two arms and end effectors.
- **One module port, HB-Link.** Kinematic plate, 48 V power, hard-wired E-stop loop, single-pair Ethernet/EtherCAT plus CAN-FD, and a signed identity descriptor on every module. A smaller **HB-Wrist** port at the end of each arm takes tools.
- **Safety lives in the base.** A separate safety microcontroller owns the E-stop, power cut-off and speed limits. Downloaded features can only move the robot through a motion guard they cannot bypass.
- **Chores as software.** Each chore ships as a signed `.hbf` package with a manifest listing required capabilities (for example `manipulation.arm` with minimum reach), permissions and a safety profile. Installs are atomic with automatic rollback.
- **Upgrade path.** v1 has one arm (monitoring, toy pickup, tidying); v2 adds a floor cassette, scrub tool and dishwasher loading; v3 adds a second arm for folding.
- **First chore in detail: toy pickup.** A 6-joint, 650 mm reach, 1 kg payload arm on a 0 to 50 cm lift, with one combined head that can grip (fin-ray fingers), suck (pop-out suction cup) or hold magnetically (electro-permanent magnet). Parts are roughly $4,800 for a prototype and $1,500 at 10k units *(guesses)*.

## Suggested build order

1. Mobile base and floor cleaning
2. House monitoring
3. One arm that picks up toys (first product bundles 1 to 3)
4. Second arm that folds towels and simple clothes
5. Dishwasher loading (not hand washing at the sink)

## Documents

| Document | What it covers |
| --- | --- |
| [Hardware architecture v0.1](docs/hardware/architecture-v0.1.md) | Module catalog, HB-Link and HB-Wrist interfaces, chore-to-module map, upgrade path, product constraints, safety and privacy |
| [Toy-picking robot design v1](docs/chores/toy-picking-design-v1.md) | Arm specs, three-mode head, mode-choice rules, sensors and compute, pick cycle, parts list with costs |
| [Chores ranked by difficulty and cost](docs/chores/chore-ranking.md) | Each chore's difficulty, hardware and cost, unit costs at volume, certification list, build order |
| [Downloadable feature system v0.1](docs/software/feature-system-v0.1.md) | `.hbf` package format, capability declarations, install and update flow, three safety layers, store and licensing |
| [Toy-picking module TPH-0](modules/toy-picking/README.md) | Buildable three-mode head: design, schematics, OpenSCAD/STL, Pico firmware, `toypick` software, diagrams, evidence |
| [Patent landscape v1](docs/ip/patent-landscape-v1.md) | Freedom-to-operate risks, patentable ideas, how to file and what it costs (not legal advice) |

Each document was exported from an editable Claude Doc, linked at the top of the file. Diagrams in those docs did not export to Markdown.

## Open questions

These are collected from the documents and were still unanswered when the repo was created.

- Target retail price and prototype budget
- Launch markets (US, EU, India or elsewhere), which pick certifications and the first patent filing country
- Build or buy the arm
- Dishwasher loading or sink washing; built-in floor cassette or partner with an existing robot vacuum
- Home layout assumptions: stairs, doorway width, counter height, floors
- Toy pickup: common toys and kids' ages, one toy box or sorting, reach height, combined head or tool changer
- Feature system: who writes features, pricing model, compute and software stack, cloud or local-only
- Whether to publish the HB-Link spec for third-party modules
