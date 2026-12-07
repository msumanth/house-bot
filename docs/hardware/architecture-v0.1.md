# House Bot: Modular Hardware Architecture v0.1

> Exported from the [Claude Doc](https://claude.ai/artifact/VPdnVEYV2Jo2uhRX5mFz62) on 2026-12-07. The doc is the editable original; re-export here when it changes.

Nov 25, 2026 · Sumanth

## Summary

The house bot is a wheeled mobile manipulator built from eight swappable module types that all plug into one standard port, **HB-Link**: power, safety, data and identity on a single connector. A smaller **HB-Wrist** port at the end of each arm lets the robot change tools on its own. Version 1 ships with one arm and does toy pickup, tidying and house monitoring; a second arm, a floor cassette and better compute unlock dishes, folding and floor cleaning later, without replacing the base.

Anything marked **(guess)** is my assumption, not something you told me. Questions for you are collected in the last section.

**Design principles**

1. **One port, many modules.** Every module (arm, sensor head, floor cassette) uses the same HB-Link connector, so a new module never needs a new chassis.
2. **Modules describe themselves.** Each module carries a signed descriptor (what it is, its geometry, its capabilities). The robot reads it on plug-in, and downloadable features check it before they install.
3. **Safety lives in the base, not in the add-ons.** The emergency-stop loop, power cut-off and speed limits are owned by a fixed safety controller, so a buggy or third-party module cannot bypass them.
4. **Upgrade by adding, not replacing.** Compute, batteries and hands are the parts that age fastest, so they get the easiest swap paths.
5. **Abilities are software.** A chore is a downloadable feature that declares which modules it needs; the hardware is the platform.

## System overview

The base is the only fixed part; the lift, head and arms each attach through an HB-Link port, and tools attach to an arm through HB-Wrist.

> **Diagram:** module map · base, lift, head, arms, tools. Not exported to Markdown; see the [source doc](https://claude.ai/artifact/VPdnVEYV2Jo2uhRX5mFz62).

Blue lines are HB-Link ports; the dashed second arm arrives in v3. Everything inside the shaded base is swapped through its own bay or drawer, not through HB-Link.

## Module catalog

The robot has one fixed part, the **base**, and seven module types that plug into it. Sizes and specs below are starting points for discussion; all of them are **(guess)** unless noted.

| Module | What it does | v1 starting spec (guess) | How it swaps | Upgrade later |
| --- | --- | --- | --- | --- |
| **Base** (fixed) | Drives, docks to charge, holds the safety controller, battery bay, compute bay and HB-Link ports | 2-wheel differential drive + casters, max 50 cm wide to clear 75 cm doorways, 0.8 m/s top speed, carries 25 kg payload | Not swapped; it is the platform | Wheel/drive pods are bolt-on, so an omni or swerve drive pod can replace them |
| **Lift (torso)** | Raises the arm mount from floor to above countertop | Vertical linear axis, arm shoulder from \~10 cm to \~120 cm | 4 bolts + HB-Link on the base top plate | Taller or faster lift; second arm saddle |
| **Arm** | Reaches and manipulates | 6–7 joints, \~70 cm reach, 2–3 kg payload, joint torque sensing for safe contact | HB-Link on the lift saddle (quick-release clamp) | Second arm (dual-arm saddle), stronger arm |
| **End effectors** | The hand or tool on the arm | Parallel gripper with soft pads (general), suction cup (plates, flat items), pinch gripper (cloth), scrub brush | Automatic via HB-Wrist tool changer; tools sit in a rack on the base | Dexterous hand, tactile fingertips, new tools as downloadable feature + hardware add-on |
| **Sensors** | Sees, hears and feels | Head: RGB-D camera pair + wide camera + mic array on a pan/tilt mast. Base: 2D lidar, bumpers, cliff sensors. Wrist: camera + force/torque sensor | Head on HB-Link at top of lift; wrist sensors part of HB-Wrist | 3D lidar, thermal/smoke/water-leak pod for monitoring |
| **Compute** | Perception, planning, AI models | Swappable compute module (Jetson-class or similar) on a standard carrier in the base, separate from the safety controller | Slide-in bay, 1 connector, no tools | Next-gen module drops into the same bay; optional home-server or cloud offload |
| **Power** | Energy | 48 V Li-ion pack, \~0.8 kWh, 3–4 h of active work; charging contacts on the base | Hot-swap battery drawer (robot keeps running on a small buffer during swap) | Bigger or newer cell chemistry in the same drawer |
| **Chore cassettes** | Task-specific hardware in the base | Floor cassette: vacuum + mop pad that drops below the base | Slides into a bay under the base, HB-Link inside the bay | Wet-mop cassette, window or stair kit |

The split between the **safety controller** (fixed, in the base) and the **compute module** (swappable) is deliberate: swapping the AI computer should never change how the robot stops.

## Standard interfaces

Two connectors carry everything: **HB-Link** between the base and any module, and **HB-Wrist** between an arm and its tool. Both are defined on four layers so a third party could build a compatible module from the spec alone.

| Layer | HB-Link (module port) | HB-Wrist (tool port) |
| --- | --- | --- |
| **Mechanical** | Kinematic plate (3 balls in 3 V-grooves) for repeatable alignment, twist-lock or lever clamp, rated for arm loads. Same bolt pattern on every port (guess: 120 mm square) | Tool changer plate the arm can lock and release by itself; tools hang in a rack on the base |
| **Power** | 48 V DC main rail, up to \~600 W per port (guess); each port has its own fuse and switch on the base so a faulty module is cut off alone | 24 V, up to \~100 W (guess), switched by the arm |
| **Safety** | Hard-wired emergency-stop loop through every module; pulling a module opens the loop and stops motion | Inherits the arm's loop; tool reports "locked" before the arm may move |
| **Real-time data** | Single-pair Ethernet carrying EtherCAT for motors (1 kHz control) + CAN-FD for simple, low-cost modules | CAN-FD for gripper and force sensor |
| **High-bandwidth data** | Gigabit single-pair Ethernet for cameras and lidar (same pair or a second pair, to be decided) | Optional coax or USB lane for a wrist camera (guess) |
| **Identity** | Secure chip with a signed descriptor: module type, version, geometry (URDF fragment), capabilities, safety limits, firmware hash | Same descriptor format, smaller chip |
| **Extras** | — | Optional vacuum line for suction cups (guess: pump in the base, hose through the arm) |

**Plug-in sequence.** When a module is attached: the safety loop closes, the base powers only the identity chip, reads and verifies the descriptor, checks it against its safety limits, then enables full power and data. An unsigned or unknown module stays powered off and the app tells the owner why.

**Software contract.** Each module type exposes a standard driver interface (for example, every arm accepts joint and Cartesian goals; every gripper accepts open, close and force). Downloadable features only talk to these interfaces, never to a specific vendor's hardware, which is what makes modules interchangeable. A ROS 2–style message layer is a reasonable default here (guess).

## How each chore maps to modules

Toy pickup, general tidying and monitoring work with the v1 hardware; folding clothes is the hardest chore and is the main reason to plan for a second arm.

| Chore | Modules needed | End effectors | Difficulty | Available from |
| --- | --- | --- | --- | --- |
| House monitoring | Base, head sensors, compute | None | Low | v1 |
| Picking up toys | Base, lift, 1 arm, head + wrist sensors | Soft parallel gripper, suction for flat items | Medium | v1 |
| General cleaning (tidy surfaces, wipe counters) | Base, lift, 1 arm, sensors | Parallel gripper, scrub brush / sponge tool | Medium | v1 (tidy), v2 (wiping) |
| Floor cleaning | Base, floor cassette | None (cassette under the base) | Low | v2 |
| Washing dishes | Base, lift, 1 arm (2 better), wrist force sensor | Suction cup, parallel gripper | High | v2: load and unload a dishwasher (guess) |
| Folding clothes | Base, lift, **2 arms**, head + wrist sensors, upgraded compute | Pinch grippers for cloth | Very high | v3 |

Two guesses shape this table. First, "washing dishes" means **loading and unloading a dishwasher** and rinsing, not hand-scrubbing at the sink, which is much harder and wetter. Second, floor cleaning is done by a **cassette under the base**, so the arm is free; the alternative is to let the robot coordinate with a separate robot vacuum you already own.

## Upgrade path

Each generation adds modules to the same base, so an owner who buys v1 reaches v3 by plugging things in, not by buying a new robot. Generation contents are **(guess)** and should follow whichever chore you want to ship first.

| Generation | Hardware added | Chores unlocked | Why this order |
| --- | --- | --- | --- |
| **v1: Helper** | Base, lift, 1 arm, head sensors, 2 tools (soft gripper, suction), compute module, battery | Monitoring, toy pickup, tidying surfaces | Proves the platform with chores that forgive mistakes (a dropped toy is harmless) |
| **v2: Cleaner** | Tool changer rack + scrub tool, floor cassette, wrist force sensor | Floor cleaning, wiping, dishwasher loading | Adds wet and contact-heavy work once the arm is trusted around the home |
| **v3: Two hands** | Second arm (dual-arm saddle), cloth pinch grippers, next compute module | Folding clothes, two-handed dish handling | Folding needs two arms and the most AI; compute will be cheaper by then |
| **Ongoing** | New tools, sensor pods (smoke, leak, thermal), bigger battery, faster drive pods | New features from the store | Third-party modules, using the published HB-Link spec |

**Downloadable features.** A feature (for example "Fold laundry" or "Night patrol") is a signed package with a manifest that lists the module capabilities it needs, such as `arm.count >= 2`, `gripper.cloth`, `compute.tops >= 200`. The store compares the manifest with the robot's live module list and shows one of three states: **ready**, **needs hardware** (with the exact module to buy), or **not supported**. This turns every hardware upgrade into a set of newly unlocked features the owner can see.

## Designing it as a product to sell

You confirmed the house bot is a consumer product, so the architecture is now held to five extra constraints: certification, cost, manufacturing, reliability and service. Standards named below are from memory and need checking with a test lab (approximate).

| Area | What it means for the design | Changes to the plan above |
| --- | --- | --- |
| **Certification** | Likely standards: UL 3300 (consumer service robots, US), ISO 13482 (personal care robots), IEC 60335 household appliance safety (floor cassette), IEC 62133 / UL 2271 for the battery, UN 38.3 for shipping it, plus FCC / CE radio and EMC | Every module must be certified **in combination** with the base, so HB-Link modules ship only after testing; third-party modules go through a certification program, not an open developer mode |
| **Cost** | Retail price is usually 3–4× the bill of materials (guess). Arms and actuators are the biggest cost | Use **one actuator family in 2–3 sizes** for the lift, arm joints and head, so volume is shared and cost drops |
| **Manufacturing** | Injection-molded shells, off-the-shelf compute module, as few cables as possible | Each module is tested at the factory through its own HB-Link port, the same port the robot uses, so one test rig covers every module |
| **Reliability** | Consumers expect years of use without repairs (guess: 5,000+ operating hours) | Sealed joints, no exposed wiring at the lift and wrist, over-the-air firmware updates, health telemetry from every module |
| **Service** | Shipping a whole robot back for repair is expensive | Modularity becomes the repair plan: the app spots a failing module and the company **mails a replacement the owner swaps in minutes** |
| **Battery** | A 0.8 kWh pack is heavy and ships as dangerous goods | Drop hot-swap from v1: a **user-replaceable but not hot-swap** pack, robot charges on its dock between chores. Revisit size once the first chore is chosen |

The module list, ports and upgrade path stay the same. What changes is that v1 should be as small as it can be while still being useful, because every module in the box raises the price and the certification work.

## Safety and privacy

- **Stopping:** a physical stop button on the base and in the app; the hard-wired loop through every module cuts motor power within milliseconds.
- **Around people and pets:** joint torque sensing and soft gripper pads limit contact force; the base slows down when the head cameras see a person or pet nearby (guess: under 0.3 m/s within 1 m).
- **Children:** no exposed pinch points at the lift and wrist; tools in the rack lock until the arm takes them.
- **Privacy:** camera shutter on the head that the owner can see is closed; video processed on the robot by default, with cloud upload off unless the owner turns it on.
- **Module trust:** only signed modules and features get power; the owner can allow unsigned ones in a developer mode.

## Open questions for Sumanth

Your answers to these will change the design most, roughly in this order.

- [ ] **Who is it for? Answered: a product to sell.** A product to sell to families, a maker/open-source kit, or a robot for your own home? This sets budget, safety certification and how polished the modules must be.
- [ ] **Target retail price?** One arm with good sensors already lands in the low thousands of dollars in parts (guess), so this decides whether v1 can have one arm or must start with none.
- [ ] **Which chore first?** I assumed toy pickup and monitoring. If dishes or laundry matter most, the v1 module list changes.
- [ ] **Dishes: dishwasher or sink?** I assumed loading a dishwasher. Hand-washing at the sink needs waterproof arms and tools.
- [ ] **Floor cleaning: built in or partner?** A floor cassette in the base, or have the robot work with a robot vacuum you already have?
- [ ] **Your home:** stairs, doorway widths, counter height, rugs? I assumed one floor, 75 cm doors and 90 cm counters.
- [ ] **Open spec?** Should HB-Link be published so others can build modules, or kept closed?
- [ ] **Compute on the robot or off it?** Everything on board (more private, pricier) or a home server / cloud for the heavy AI?

* [ ] **Which markets first?** US, EU, India or elsewhere? This picks the certifications and the power and radio variants.
* [ ] **Build or buy the arm?** Design our own actuators (cheaper at volume, slower) or buy an arm from a supplier for v1?
