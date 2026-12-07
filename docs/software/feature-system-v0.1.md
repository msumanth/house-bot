# House bot: downloadable chore feature system (v0.1 design)

> Exported from the [Claude Doc](https://claude.ai/artifact/5Sx3H4x7f6xNHshe6NFLMM) on 2026-12-07. The doc is the editable original; re-export here when it changes.

Nov 25, 2026 · Sumanth

## Summary and goals

Every chore ships as a signed **feature package** that declares the hardware capabilities it needs, runs in a sandbox on the robot, and can only move the robot through a safety layer it cannot bypass. The robot buys or downloads a package, checks it fits the installed modules, installs it beside the old version, and rolls back automatically if it fails.

Design goals:

- **Modular hardware, portable features.** A feature asks for capabilities ("a gripper that can lift 500 g"), never for a specific part, so a gripper upgrade does not break toy pickup.
- **Safe by construction.** No feature can exceed speed, force or zone limits, whoever wrote it.
- **Never brick the robot.** Updates are atomic with automatic rollback; the base robot works with zero features installed.
- **Works offline.** Once installed, a chore runs with no internet. Cloud is for downloads, updates and optional remote monitoring.
- **Open to third parties later.** v1 assumes only first-party features, but the format and permissions are built so outside developers can be added without a redesign.

Guesses in this doc are marked **(guess)**. Questions for you are collected in Open questions near the end.

## Assumptions

No hardware or code exists yet, so this design rests on these assumptions. Each one is a guess until you confirm it.

| Area | Assumption | Why it matters |
| --- | --- | --- |
| Compute | One main computer (Linux, ARM or x86 with a GPU or NPU) plus small microcontrollers per module **(guess)** | Decides package format and sandbox tech |
| Safety controller | A separate safety microcontroller with its own e-stop, bumpers and motor power cutoff **(guess)** | The safety story depends on a layer features cannot touch |
| Modules | Hot-swappable or tool-swappable modules that identify themselves over a shared bus (CAN or USB) **(guess)** | Lets the robot know what is installed without you typing it |
| Base | Wheeled mobile base, one floor at a time **(guess)** | Stairs would change navigation and safety a lot |
| Distribution | You run a feature store (cloud server) that the robot talks to over Wi-Fi **(guess)** | Install and update flow |
| Users | A household with a phone app; may include kids and pets **(guess)** | Drives safety limits and permission prompts |
| Middleware | ROS 2 or a similar message bus on the main computer **(guess)** | Features talk to hardware through it |

## Architecture

Features sit at the top of a layered stack and never touch motors directly: every motion request passes through a motion guard, and a separate safety chip can cut power no matter what the software does.

> **Diagram:** robot software layers · features to hardware. Not exported to Markdown; see the [source doc](https://claude.ai/artifact/5Sx3H4x7f6xNHshe6NFLMM).

The package manager is the only path for code onto the robot, and the module manager is the only source of truth for what hardware is installed.

## Package format

A feature is a single signed archive (`.hbf`, "house bot feature") containing a manifest, code, models and a safety profile. The robot refuses any archive whose signature or hashes do not check out.

Contents of `toy-pickup-1.2.0.hbf`:

```
manifest.yaml        identity, version, capabilities, permissions, safety profile
bin/                 feature code, run as a container image or WebAssembly module (guess)
models/              ML models, e.g. toy detector (ONNX)
skills/              behaviour trees / task graphs for the chore
assets/              icons, voice prompts, app UI cards
tests/               self-test the robot runs after install
SIGNATURE            publisher signature over the hash list
HASHES               SHA-256 of every file
```

Example manifest:

```yaml
id: com.housebot.toy-pickup
name: Toy pickup
version: 1.2.0              # semantic versioning
publisher: housebot-official
platform: ">=1.0 <2.0"       # robot OS versions it runs on

requires:                     # hardware capabilities, see next section
  - capability: mobility.base
  - capability: perception.rgbd
    min: { range_m: 2.0 }
  - capability: manipulation.arm
    min: { reach_m: 0.6, payload_kg: 0.5 }
  - capability: manipulation.gripper
    min: { opening_mm: 80 }
optional:
  - capability: storage.bin    # drops toys into an onboard bin if present

permissions:
  - camera.process_locally     # video never leaves the robot
  - map.read
  - motion.manipulate

safety:
  max_speed_mps: 0.4
  max_grip_force_n: 20
  allowed_zones: [floor]       # no countertops, stairs
  needs_supervision: false
  stop_on_person_within_m: 0.5

schedule: { interruptible: true, typical_minutes: 20 }
```

Design notes:

- Code format: I lean toward **containers** for v1 (easy for ML code and GPU access) and keep WebAssembly as an option for small third-party features later **(guess)**.
- Big models can be shared between features as separate "model packs" so two features do not each download the same 1 GB vision model **(guess)**.
- Version numbers follow semantic versioning: a major bump means settings or maps may need migrating.

## Hardware capability declaration

Features ask for **capabilities with minimum specs**, and modules advertise the capabilities they provide; the robot matches the two before install and again at every boot. This is what lets you swap a gripper or add an arm without rewriting features.

**How a module describes itself.** Each module carries a small descriptor in its firmware, read over the bus when it is plugged in **(guess)**:

```yaml
module: housebot.gripper.soft-v2
firmware: 2.3.1
provides:
  - capability: manipulation.gripper
    specs: { opening_mm: 110, max_force_n: 35, sensing: [force, contact] }
safety_rated: true            # passed your module certification
```

**Starter capability list (v1):**

| Capability | Example specs | Used by |
| --- | --- | --- |
| `mobility.base` | max speed, footprint, step height | all chores |
| `perception.rgbd` | range, field of view, resolution | toys, dishes, laundry, monitoring |
| `perception.lidar` | range, 2D or 3D | floor cleaning, navigation |
| `manipulation.arm` | reach, payload, degrees of freedom | toys, dishes, laundry |
| `manipulation.gripper` | opening, force, force sensing | toys, dishes, laundry |
| `manipulation.dual_arm` | both arms, coordinated | laundry folding |
| `cleaning.vacuum` | suction, bin size | floor cleaning |
| `cleaning.mop` | water tank, pad type | floor cleaning |
| `water.resistant` | IP rating of arm and gripper | dishwashing |
| `audio.mic`, `audio.speaker` | channels | monitoring, voice prompts |
| `storage.bin` | volume | toys, laundry |

**Matching rules:**

1. Every `requires` entry must be met by an installed, healthy module whose specs meet or beat the minimums. Otherwise install is blocked and the app shows what to buy ("needs a gripper with 80 mm opening").
2. `optional` entries turn on extra behaviour when present and are silently skipped when not.
3. If a module is removed or fails later, features that need it are **disabled, not deleted**, and come back when the module returns.
4. Two features can share a module but only one **controls** a moving module at a time; a scheduler grants exclusive leases (see Safety).

The capability names and spec fields would live in a versioned public registry you maintain, so third-party modules and features agree on meaning **(guess)**.

## Install and update flow

Installs and updates use the same path: download, verify, check fit, install beside the current version, self-test, then switch. Any failure leaves the old version running.

**Install (from the phone app):**

1. **Browse.** The app shows features from the store, greyed out with a "needs" label if this robot lacks a required capability.
2. **Consent.** You see the permissions ("uses camera, processed on the robot") and safety profile in plain words, and approve.
3. **Download.** The robot fetches the archive over HTTPS, resumable, only while docked and charging **(guess)**.
4. **Verify.** Check publisher signature, file hashes, platform version range, and that the publisher is allowed (first-party only in v1).
5. **Fit check.** Match `requires` against live modules. Check the safety profile against the household's limits (a feature asking for 0.8 m/s is refused if the house limit is 0.5).
6. **Stage.** Unpack to a new versioned folder; nothing that is running changes.
7. **Self-test.** Run the package's `tests/` in a dry-run mode: models load, motions are simulated or done at minimum speed with the arm in a safe pose.
8. **Activate.** Point the feature to the new version. Show it in the app as ready.

**Update:**

- The robot checks for updates daily and downloads in the background. By default it **installs only while idle and docked**, never mid-chore.
- Steps 4 to 8 run the same way; the previous version stays on disk.
- **Automatic rollback** if the new version fails self-test, crashes repeatedly in its first runs, or triggers safety stops more often than the old one **(guess at thresholds: 3 crashes or 2 safety stops in the first 5 runs)**.
- You can choose per feature: auto-update, notify me, or pin a version.
- Security fixes can be marked mandatory by you as publisher.

**Robot OS and safety firmware** update through a separate A/B partition scheme, not the feature store, because they sit below the sandbox. Safety firmware updates should be rare, signed with a separate key, and require you to confirm in the app.

**Uninstall** removes code and models but keeps the feature's saved data (maps of where toys go, folding preferences) for 30 days unless you choose to wipe it **(guess)**.

## Safety checks

Safety is enforced in three layers, and only the outer one depends on the feature behaving well. A buggy or malicious feature can at worst fail its chore; it cannot make the robot move faster, push harder or go somewhere it is not allowed.

**Layer 1: install-time checks (in software, before anything runs)**

- Signature and publisher allow-list; hash of every file.
- Safety profile within household limits and within the limits each module is rated for.
- Permissions shown to and approved by you; risky ones (camera upload, unsupervised use of hot water, operating near stairs) need an extra confirmation.
- Self-test passes in dry-run mode.

**Layer 2: run-time guard (on the main computer, outside the feature sandbox)**

- Features never talk to motors directly. They send goals ("pick up object at x,y,z") to a **motion guard** service, which clamps speed, force, workspace and zones to the manifest and household limits, whichever is lower.
- **Resource leases:** one feature controls the arm or base at a time; leases expire if the feature stops responding.
- **Watchdog:** a feature that hangs or crashes is stopped, its lease revoked, and the arm moved to a safe pose.
- **Person and pet awareness:** a shared perception service flags people and animals; the guard slows or stops motion within the manifest's distance, regardless of what the feature asks.
- **Sandbox:** no network by default, no access to other features' data, camera frames only if the permission was granted, CPU and memory caps.
- **Audit log:** every safety intervention is logged and visible in the app.

**Layer 3: safety controller (separate microcontroller, no feature code at all) (guess)**

- Physical e-stop button on the robot and in the app.
- Bumpers, cliff sensors and motor current limits that cut power independent of the main computer.
- Heartbeat from the main computer; if it stops, motors stop.
- Hard limits that no update to the feature store can change.

**Chore-specific hazards to design for:**

| Chore | Main hazards | Extra rule **(guess)** |
| --- | --- | --- |
| Toy pickup | Small children nearby, grabbing a pet or a hand | Stop arm within 0.5 m of a person; never lift objects that are warm or moving |
| Dishwashing | Knives, broken glass, water near electronics, hot water | Knife handling only with a rated gripper; IP-rated arm required; water temp cap |
| Clothes folding | Low risk; pulling on items still worn or caught | Low force cap; only work in a declared folding area |
| Floor cleaning | Cords, pet waste, stairs, wet floors | Cliff sensors mandatory; avoid-list for detected cords and mess |
| House monitoring | Privacy, not physical harm | Local processing by default; recording and remote viewing off until you turn them on; visible indicator when the camera is streaming |

## Selling it as a product

You confirmed House bot is a product to sell, so the feature system must also work as a store, a licence system and a fleet update service for thousands of homes, not one robot.

**Store and licensing**

- Each robot gets a unique device identity (a key in a secure chip, burned in at the factory) and is linked to an owner account during setup.
- Buying a feature issues a signed **licence** tied to the account and robot, stored on the robot so the feature runs offline. The robot re-checks licences when online, with a grace period (e.g. 30 days) so a server outage never stops chores **(guess)**.
- Business model is open: per-feature purchase, a subscription bundle, or a base set included with the robot plus paid extras. The design supports all three because licences carry an expiry field.
- Module purchases can unlock features: the app says "add the arm module to unlock toy pickup", which is also your main upsell path.

**Security at scale**

- Separate signing keys for features, robot OS and safety firmware, kept in a hardware security module, with a revocation list the robot checks so a leaked key or bad release can be pulled.
- Secure boot from the safety controller up, so a stolen or modified robot cannot run unsigned code.
- Camera and microphone data stay on the robot by default; remote viewing is end-to-end encrypted. Privacy is likely your biggest trust and legal issue (GDPR in the EU, children's privacy laws) **(guess)**.
- A bug-bounty and responsible-disclosure page before launch.

**Updates at scale**

- **Staged rollouts:** each release goes to 1%, then 10%, then everyone, and pauses automatically if crash, rollback or safety-stop rates rise.
- Anonymous health telemetry (opt-in) per feature version: crashes, safety interventions, chore success rate. This feeds the rollout gates.
- A remote kill switch to disable one feature version across the fleet if a safety problem is found.

**Certification and liability**

- A household robot with arms needs electrical and radio certification in each market (e.g. CE/UKCA, FCC, UL) and should follow home-robot safety standards such as ISO 13482 **(guess, needs a compliance expert)**.
- Because features change robot behaviour after sale, keep a record of which feature versions passed which safety tests. Third-party features, if allowed later, should pass your certification before entering the store.

## The five chore packages

Floor cleaning and house monitoring need only the base, sensors and a cleaning head, so they are the natural first features; dishwashing and folding need arms and are much harder.

| Feature | Required capabilities | Optional | Difficulty **(guess)** | Suggested order |
| --- | --- | --- | --- | --- |
| House monitoring | `mobility.base`, `perception.rgbd`, `audio.mic` | `audio.speaker` | Low | 1 |
| Floor cleaning | `mobility.base`, `perception.lidar`, `cleaning.vacuum` | `cleaning.mop` | Low (well understood) | 1 |
| Toy pickup | `mobility.base`, `perception.rgbd`, `manipulation.arm`, `manipulation.gripper` | `storage.bin` | Medium | 2 |
| Clothes folding | `perception.rgbd`, `manipulation.dual_arm`, gripper with force sensing | `storage.bin` | High (cloth is hard to model) | 3 |
| Dishwashing | `perception.rgbd`, `manipulation.arm`, `manipulation.gripper`, `water.resistant` | second arm | High (wet, fragile, sharp) | 3 |

A "General cleaning" feature (wiping surfaces, tidying) could later be built on the same modules as toy pickup plus a wiping tool **(guess)**.

**Shared platform services** every feature can use, so each chore does not reinvent them: house map and rooms, object recognition, grasp planning, navigation, scheduling, notifications to the app.

## Open questions for Sumanth

The first four change the design the most. Answer in a comment on each, or in the thread.

- [ ] **Who writes features?** Only you (first-party), or outside developers too? This decides how strict review, sandboxing and signing need to be.
- [ ] **Paid or free?** Are features bought individually, a subscription, or all included? Affects the store and licence checks on the robot.
- [ ] **What computer and robot software stack are you planning?** (Raspberry Pi, Jetson, x86 mini PC; ROS 2 or something else.) Decides container vs WebAssembly.
- [ ] **Is there a separate safety microcontroller?** The safety design assumes one; without it, more must live in software.
- [ ] **How do modules attach?** Hot-swap by the owner, tool-swap, or factory-fitted? And do they identify themselves electronically?
- [ ] **One robot body or several?** E.g. a floor robot and a separate counter robot, or one body with swappable heads.
- [ ] **Cloud or local-only?** Should monitoring video ever leave the house? Should the robot work fully if your servers go down?
- [ ] **Who is in the home?** Kids and pets push the safety limits lower; is unsupervised operation a v1 goal?
- [ ] **Target price and timeline?** Helps decide which chores are realistic for a first release.
- [ ] **A**nswered: a product to sell. See Selling it as a product.

## Next steps

Once the open questions are answered, the smallest useful proof is floor cleaning as the first real package on a simulated robot.

1. Fix the v1 capability registry (names and spec fields) from the table above.
2. Write the manifest schema and a validator script.
3. Build the motion guard and lease scheduler in simulation (e.g. Gazebo or Isaac Sim) **(guess)**.
4. Package floor cleaning and house monitoring as the first two features and run install, update and rollback end to end.
5. Revisit this doc with real hardware choices, then design the store and phone app.
