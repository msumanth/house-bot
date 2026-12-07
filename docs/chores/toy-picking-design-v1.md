# Toy-picking robot: functional design v1

> Exported from the [Claude Doc](https://claude.ai/artifact/DARs1F1DMGbRqgHRTK5X5j) on 2026-12-07. The doc is the editable original; re-export here when it changes.

Nov 26, 2026 · Sumanth

## Summary and scope

V1 is a wheeled robot with one 6-joint arm on a short lift, ending in a single combined head that can grip, suck or magnetically hold. It finds toys on the floor and low furniture, picks the best mode per toy, and drops each one in a known toy bin. It ships as the first downloadable chore on the modular platform in the [hardware architecture](../hardware/architecture-v0.1.md).

Numbers marked *(guess)* are engineering estimates from memory, not measured or sourced. Prices are rough and from memory too.

**What it must pick (v1 target set):**

| Toy type | Typical size | Typical weight | Best mode |
| --- | --- | --- | --- |
| Plush toys | 10 to 35 cm | 50 to 400 g | Gripper, wide and deep |
| Building blocks (Duplo, wooden blocks) | 3 to 10 cm | 10 to 150 g | Gripper |
| Small bricks (Lego 2x4 and up) | 1.5 to 6 cm | 2 to 30 g | Gripper fingertips |
| Balls (smooth) | 5 to 20 cm | 20 to 400 g | Suction, or gripper if under 10 cm |
| Books, puzzle boards, flat tiles | flat, 15 to 30 cm | 100 to 600 g | Suction |
| Die-cast cars, metal toys | 5 to 12 cm | 30 to 200 g | Magnet |
| Magnetic building tiles | 7 to 15 cm | 20 to 60 g | Magnet (they stick to a steel or magnetic pad) |
| Plastic cars, figures, odd shapes | 5 to 20 cm | 20 to 500 g | Gripper |

**Out of scope for v1:** items smaller than about 1.5 cm (beads, coins), anything over 1 kg or wider than 35 cm, liquids, cables, pets, and anything a person is holding.

**Success targets *(guess, to agree)*:** 90% of target toys picked on the first or second try; about 20 to 30 seconds per toy including driving; a 30-toy room cleared in under 15 minutes; zero contacts with people or pets above the force limit.

## System at a glance

> **Diagram:** system overview · base, mast, lift, arm, head. Not exported to Markdown; see the [source doc](https://claude.ai/artifact/DARs1F1DMGbRqgHRTK5X5j).

The pump, computer and battery stay low in the base for stability and a light arm. Only power, a CAN-FD data bus and one air line run up to the head.

## Arm

The arm is a 6-joint, 650 mm reach, 1 kg payload arm on a 0 to 50 cm lift, built from back-drivable motor modules so it gives way when it touches someone. Six joints let the head approach a toy from straight above (best for suction and magnet) or from the side (best for gripping a plush toy against a wall).

| Spec | V1 target | Why |
| --- | --- | --- |
| Joints | 6: shoulder yaw, shoulder pitch, elbow, wrist pitch, wrist yaw, wrist roll | Any approach angle; top-down picks need full wrist |
| Reach | 650 mm from shoulder *(guess)* | Floor in front of base, under a sofa edge, and a bin on the robot's back |
| Lift | 0 to 50 cm vertical travel *(guess)* | Floor pickup at the bottom, table or low shelf (up to about 1.1 m) at the top |
| Payload | 1.0 kg at full reach, plus 0.6 kg head | Covers the heaviest v1 toy with margin |
| Arm mass | about 4 kg without head *(guess)* | Light enough for a small base to stay stable |
| Tool speed | 1.0 m/s max, 0.25 m/s when a person or pet is within 1.5 m | Speed cap is the main collaborative-safety lever |
| Repeatability | about ±1 mm | Wrist camera corrects the last few mm, so cheap gearing is fine |
| Joint torque, peak | shoulder 30 Nm, elbow 15 Nm, wrist 3 to 5 Nm *(guess)* | Static load times 2 for acceleration (see below) |
| Actuators | brushless motor + low-ratio planetary or cycloidal gear, encoder, current sensing, driver on board | Back-drivable, measures contact force from current |
| Bus | CAN-FD to each joint, 48 V, through the HB-Link port | Matches the platform spec |

**Where the torque numbers come from.** Shoulder static load is (0.6 kg head + 1.0 kg toy) × 0.65 m × 9.81 ≈ 10 Nm, plus about 4 Nm for the arm's own links, so about 15 Nm. Doubling for acceleration gives 30 Nm peak. The elbow sees about half the lever, so 15 Nm.

**Mounting.** The arm sits on a lift carriage at the front of the base. A toy bin rides on the back of the base, so the robot can collect several toys per trip and empty the bin into the room's toy box at the end.

**Prototype path.** For early software work, a cheap hobby arm such as the SO-101 is fine for grip-only tests, but its servos carry only about 0.3 kg, too little for the full head. The first real prototype needs off-the-shelf brushless joint modules (several vendors sell 10 to 40 Nm units); custom actuators come at production.

## Three-mode head

I recommend one combined head that carries all three modes at once, rather than three separate tools swapped on a tool changer. Toys are mixed, so a tool changer would swap tools every few picks and add about 5 to 10 seconds each time *(guess)*. A combined head switches mode in under half a second and can also use two modes together.

> **Diagram:** tri-mode head · side view, 6 parts. Not exported to Markdown; see the [source doc](https://claude.ai/artifact/DARs1F1DMGbRqgHRTK5X5j).

The fingers sit at the sides, the magnet forms the palm face, and the suction cup pops out through the middle of the palm. Each mode stays out of the way of the others.

| Mode | How it works | Strength *(guess)* | Picks |
| --- | --- | --- | --- |
| **Gripper** | Two soft fin-ray fingers driven by one motor and lead screw. Fingers wrap around shapes. Thin rigid nail on each tip to slide under flat things. Grip force from motor current. | 0 to 110 mm opening, up to 30 N squeeze | Plush, blocks, bricks, figures, cars, small balls |
| **Suction** | 30 mm soft bellows cup on a spring plunger. Small diaphragm pump in the base, hose through the arm, valve in the head. Pressure sensor says if it sealed. | About 1 kg on a smooth flat surface at -60 kPa | Books, puzzle boards, flat tiles, large smooth balls, toys lying flat |
| **Magnet** | Electro-permanent magnet pad: a short electric pulse turns it on or off, and it holds with no power. Inductive sensor in the pad senses steel before touching. | About 0.5 kg on thin toy steel, much more on thick steel | Die-cast cars, metal toys, magnetic tiles |
| **Combined** | Magnet or suction holds the toy, then fingers close lightly to stop it swinging while driving. | Highest | Heavy flat items, anything that slips |

**Why an electro-permanent magnet.** A plain electromagnet drops the toy if power cuts and needs power to hold. A permanent magnet cannot let go. The electro-permanent kind holds safely with no power and releases on command. It is fully sealed inside the palm, so no loose strong magnet can come out, which matters around small children.

**Upgrade path.** The head attaches through the HB-Wrist port, so a later head (for example a three-finger hand for folding clothes) swaps in the same place. The design keeps the option of a tool changer for v2 chores.

## How it chooses the mode

The robot scores all three modes for each toy, tries the best one, checks with sensors that the toy is really held, and falls back to the next-best mode if not. Rules give a safe starting point on day one; a learned model trained on real pick attempts replaces the rule scores over time.

> **Diagram:** mode choice and fallback · per toy. Not exported to Markdown; see the [source doc](https://claude.ai/artifact/DARs1F1DMGbRqgHRTK5X5j).

**Starting rules (v1, before learning):**

1. **Skip** if the object is not a toy or is unsafe: a person, pet, hand, cable, food, liquid, phone, over 1 kg, over 35 cm, or under 1.5 cm.
2. **Magnet first** if the inductive sensor in the palm senses steel at hover height, or the camera labels it a die-cast car or magnetic tile, and it has a face the palm can touch.
3. **Suction first** if the top surface has a smooth, flat or gently curved patch at least 4 cm across, and the toy is under about 600 g. Fabric, fur, Lego studs and holes rule suction out.
4. **Gripper** for everything else that is 1.5 to 11 cm wide at some angle. Plush toys are gripped deep and wide.
5. **Combined** (magnet or suction plus a light finger hold) for anything heavy or slippery once lifted.

**What feeds the score.** The head camera gives toy type (from an object detector that can name everyday items), size, shape and surface texture. The depth image gives flat patches and the best approach angle. The palm's metal sensor gives a yes or no for steel just before contact.

**How it knows the toy is held.** Each mode has its own check, and the palm camera confirms all of them:

| Mode | Held when |
| --- | --- |
| Gripper | Fingers stop before fully closing and motor current rises to the set force |
| Suction | Vacuum reaches the target pressure and holds for half a second |
| Magnet | Distance sensor reads zero gap and the toy's weight shows in the wrist joint |

**Getting better over time.** Every attempt is logged with the image, chosen mode and result. With the owner's consent, these logs train better scoring models, which ship back as updates to the toy-pickup feature.

## Sensors and compute

Two cameras do most of the work: a depth camera on the head finds and sizes toys across the room, and a small camera in the palm guides the final approach. All perception runs on board, so the robot works without the internet and no camera video has to leave the home.

| Sensor | Where | What it does |
| --- | --- | --- |
| RGB-D depth camera on pan-tilt | Head, about 1.1 m up | Finds toys, people and pets; measures size, shape and flat patches |
| Palm camera + time-of-flight distance sensor | Head (end effector) | Last 10 cm alignment; confirms the toy is held |
| Inductive metal sensor | Magnet palm | Says yes or no for steel before contact |
| Vacuum pressure sensor | Suction line | Confirms the cup sealed; detects a drop |
| Joint encoders + motor current | Every arm joint and the gripper | Position, grip force, and contact detection on the whole arm |
| 2D lidar | Base | Room map and navigation |
| Bumper, cliff sensors, IMU | Base | Stops at stairs and on collision |

**Main computer.** One NVIDIA Jetson Orin class module *(guess: Orin NX 16 GB for the prototype)*. It runs the toy detector, grasp scoring, arm motion planning and navigation. A cheaper Orin Nano may be enough once the models are tuned.

**Safety controller.** A separate small microcontroller watches the E-stop loop, joint speeds and contact forces, and cuts motor power on its own if limits are broken. It does not trust the main computer, so a software crash cannot cause unsafe motion. This matches the safety controller in the platform architecture.

**Head controller.** A small board in the palm drives the gripper motor, valve and magnet pulse, and reads the head sensors. It talks to the arm over CAN-FD through the HB-Wrist port and reports which modes the head supports, so features can check the hardware before running.

## Pick cycle

One cleanup run follows nine steps, with steps 3 to 8 repeating per toy until the room is clear.

1. **Start.** The owner taps "Tidy toys" in the app, by voice, or on a schedule. The robot checks battery and that its toy bin is empty.
2. **Scan the room.** It drives a short loop and builds a list of toys with positions, skipping anything out of scope.
3. **Pick the next toy.** Nearest reachable toy first, so driving stays short.
4. **Drive and park.** It parks so the toy sits about 30 to 45 cm in front of the shoulder, then lowers the lift.
5. **Choose the mode.** It scores the three modes and picks the best (previous section).
6. **Approach.** The arm moves above or beside the toy; the palm camera corrects the final 10 cm at slow speed.
7. **Pick and confirm.** It grips, sucks or magnetizes, lifts 5 cm, and checks the sensors. On a failed hold it tries the next mode, up to 3 tries.
8. **Stow.** It drops the toy in its onboard bin. When the bin is full, it drives to the room's toy box and tips the bin in.
9. **Finish.** It empties the bin, returns to the dock, and sends a summary with photos of anything it skipped.

**Where toys go (guess).** V1 assumes one toy box with a printed marker so the robot can find it. Sorting into several bins by type is a later feature update.

## Parts list with rough costs

A first working prototype costs about $4,800 in parts; at 10,000 units the same robot is about $1,500 in parts *(all prices are guesses from memory, not quotes)*. The three-mode head is cheap, about $110 at volume. The compute module and the arm motors are where the money goes.

| # | Part | Prototype, 1 unit (USD) | Volume, 10k units (USD each) |
| --- | --- | --- | --- |
| 1 | Large joint modules ×3 (shoulder yaw, shoulder pitch, elbow), 15 to 30 Nm | 1,050 | 270 |
| 2 | Small joint modules ×3 (wrist), 3 to 5 Nm | 600 | 150 |
| 3 | Arm links, covers, cable chain | 300 | 60 |
| 4 | Lift, 0 to 50 cm linear axis | 250 | 60 |
|  | **Arm subtotal** | **2,200** | **540** |
| 5 | Gripper motor, lead screw, driver | 80 | 20 |
| 6 | Fin-ray fingers and grip pads | 30 | 5 |
| 7 | Suction: pump, valve, pressure sensor, cup, hose | 90 | 23 |
| 8 | Electro-permanent magnet pad and driver | 60 | 15 |
| 9 | Palm camera, distance sensor, metal sensor | 85 | 22 |
| 10 | Head controller board and housing | 80 | 24 |
|  | **Head subtotal** | **425** | **109** |
| 11 | Head RGB-D camera and pan-tilt | 380 | 80 |
| 12 | 2D lidar | 100 | 30 |
| 13 | Main computer (Jetson Orin NX 16 GB class) | 700 | 400 |
| 14 | Safety controller board | 40 | 10 |
| 15 | Wiring and connectors | 100 | 30 |
|  | **Sensing and compute subtotal** | **1,320** | **550** |
| 16 | Base: drive, chassis, battery, bumpers, onboard toy bin | 900 | 300 |
|  | **Total parts** | **about 4,845** | **about 1,500** |

Excluded: assembly, tooling, certification, packaging and software. A common rule of thumb puts retail at 2.5 to 3 times parts cost, which would mean roughly $3,800 to $4,500 for this robot. The biggest savings levers are a cheaper compute module and in-house joint actuators.

## Safety, risks and open questions

This robot works around small children, so safety limits are set in hardware first, software second.

- **Force and speed limits.** Back-drivable joints, a 0.25 m/s speed cap near people, and contact detection on every joint. The safety controller cuts power if limits are broken.
- **No grabbing living things.** The camera blocks any pick where a hand, person or pet is in the target area. Grip force is capped at 30 N, and fingers have no pinch gap when closed.
- **Sealed magnet.** The magnet is inside the palm, so no small strong magnet can come loose and be swallowed.
- **Small parts.** V1 skips items under 1.5 cm rather than risk pushing them around or losing them.

| Risk | Why it matters | Mitigation |
| --- | --- | --- |
| Toy detector misses or mislabels odd toys | Low pick rate in real homes | Gripper as default fallback; learn from logged failures |
| Suction fails on textured plastic | Wasted attempts | Vacuum sensor fails fast (under 1 s), then switch mode |
| Toys under sofas and beds | Unreachable with a 50 cm tall base | V2 low-profile reach tool, or log for owner |
| Arm actuator cost | Biggest hardware cost after compute | Prototype on bought modules, design own at volume |

**Questions for Sumanth:**

- [ ] Which toys are most common in your home or target homes: Lego, plush, cars, magnetic tiles, balls? And what ages are the kids?
- [ ] Where should toys end up: one toy box, or sorted into several bins or shelves?
- [ ] How high must it reach: floor and a low box only, or shelves up to about 1.2 m? This decides whether the lift stays.
- [ ] Are you happy with one combined head, or do you prefer swappable tools on a tool changer?
- [ ] What is your budget for the first prototype, and roughly what retail price are you aiming for?
