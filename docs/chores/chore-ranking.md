# House bot: chores ranked by build difficulty and cost

> Exported from the [Claude Doc](https://claude.ai/artifact/QQoaF8GJEzvhmLxPhN6p3g) on 2026-12-07. The doc is the editable original; re-export here when it changes.

Nov 25, 2026 · Sumanth

Build a mobile base that cleans floors and patrols the house first, then add an arm for toys, and sell those three chores together as the first product. Leave folding and dishes for later: they are hard even for funded companies, which still rely on remote human operators.

| Order | Chore | Difficulty (1–5) | Added hardware | Added cost (USD) | Status in 2026 |
| --- | --- | --- | --- | --- | --- |
| 1 | Floor cleaning | 1–2 | Mobile base, lidar, vacuum module | $200–800 (guess) | Solved; buy or integrate |
| 2 | House monitoring | 2 | Cameras, onboard computer | $100–400 (guess) | Mostly software |
| 3 | Picking up toys | 3 | 1–2 small arms, gripper, wrist camera | \~$660 full DIY build | Works in demos; fragile in new rooms |
| 4 | Folding clothes | 4 | Two arms, table station | $500–1,500 hobby (guess) | Towels feasible; shirts hard |
| 5 | Washing dishes | 5 | Strong sealed arm, waterproof gripper | $3,000–10,000 (guess) | Unsolved at home; load dishwasher instead |

## How to read this

Difficulty is scored 1 to 5 for a hobbyist or small team building their own robot in 2026, not for a funded lab.

- **1** = buy a part or kit, mostly integration work.
- **3** = open-source recipes exist, but expect months of tuning and a learned policy that fails sometimes.
- **5** = unsolved in real homes; even well-funded companies only demo it.

Costs are parts-only, in US dollars, for a single prototype; volume costs are under Selling it as a product. They exclude your time, tools, and compute for training. Figures marked **(guess)** are my estimate without a source; the rest come from vendor pages or launch coverage listed under Sources.

## Chore by chore

Listed easiest first, which is also the suggested build order.

### 1. Floor cleaning — difficulty 1 to 2

This is the only chore that is solved and cheap. Consumer robot vacuums already map rooms, avoid obstacles and dock themselves.

- **Hardware:** wheeled base, lidar or camera for mapping, suction and brush unit, dock.
- **Cost:** $200 to $600 to buy a good vacuum **(guess, from typical 2026 retail)**. Building your own base with lidar is roughly $300 to $800 **(guess)** and still worse than a bought one.
- **Existing approaches:** buy a vacuum and control it from your bot over its app or Home Assistant. Or treat cleaning as a module that clips under your own mobile base.
- **Hard part:** not the cleaning. The real work is the shared base, mapping and docking, which every later chore reuses.

### 2. House monitoring — difficulty 2

Mostly software on top of the mobile base: drive a patrol route, stream video, flag events.

- **Hardware:** the same mobile base, a head camera (RGB, or depth for better navigation), microphone, onboard computer such as a Raspberry Pi or Jetson.
- **Cost:** $100 to $400 on top of the base for cameras and compute **(guess)**. [XLeRobot](https://github.com/Vector-Wangel/XLeRobot) lists a stereo head cam at +$30, a Raspberry Pi at +$79 and a RealSense depth cam at +$220.
- **Existing approaches:** patrol robots and pet cams; open-source stacks like ROS 2 Nav2 for navigation and off-the-shelf object or person detection models for alerts.
- **Hard part:** privacy and reliability. Video of your home must stay local or be encrypted, and false alerts get ignored fast.

### 3. Picking up toys — difficulty 3

This is the first chore that needs an arm, and the best entry into manipulation. Toys are light and forgiving, and dropping one costs nothing.

- **Hardware:** mobile base plus one or two small arms with a gripper, a wrist camera, a bin.
- **Cost:** about $660 for a full open-source dual-arm mobile build ([XLeRobot](https://github.com/Vector-Wangel/XLeRobot) Basic, excluding 3D printing and shipping). The arms alone are $220 to $240 for an [SO-ARM101](https://www.cnx-software.com/2025/05/02/so-arm101-open-source-dual-robotic-arm-kit-works-with-hugging-faces-lerobot/) leader and follower kit, plus about $35 for printed parts.
- **Existing approaches:** the [Roborock Saros Z70](https://the-gadgeteer.com/2026/02/23/robot-vacuum-picks-up-your-socks-with-a-mechanical-arm/) vacuum has an arm that picks up socks, sandals and tissues for about $1,300. It only lifts items under 10.58 oz, on hard floors, away from furniture. DIY builds use Hugging Face LeRobot to record demos and train a policy.
- **Hard part:** clutter. Toys come in every shape, end up under furniture and on rugs, and a policy trained in one room often fails in the next.

### 4. Folding clothes — difficulty 4

Cloth is floppy and has no fixed shape, so this needs two arms working together and a lot of training data.

- **Hardware:** two arms (bimanual), a flat table surface, overhead plus wrist cameras. Wheels are optional if the bot folds at a fixed station.
- **Cost:** $500 to $1,500 for a hobby bimanual setup with SO-101 class arms **(guess)**. These arms can likely fold towels and napkins; shirts and pants will be slow and unreliable **(guess)**. Research-grade bimanual rigs cost tens of thousands.
- **Existing approaches:** Weave sells a folding robot for about $8,000 that still needs human help **(approximate, from a headline; page could not be opened)**. 1X sells the [NEO](https://www.therobotreport.com/1x-announces-pre-order-launch-neo-humanoid-robot/) humanoid for $20,000 or $499 a month, and uses remote human operators for tasks it does not know yet.
- **Hard part:** even companies with funding lean on teleoperation. Expect towels first, then simple shirts.

### 5. Washing dishes — difficulty 5

This is the hardest on the list: wet, slippery, breakable objects in a cramped sink, plus water near electronics.

- **Hardware:** a stronger arm with longer reach than hobby arms, a waterproof gripper, sealed wrist, camera that copes with steam and glare.
- **Cost:** $3,000 to $10,000 for a single arm strong and sealed enough **(guess)**.
- **Existing approaches:** commercial dish robots exist for restaurant kitchens with custom racks, not home sinks. Home demos mostly **load a dishwasher** rather than scrub by hand.
- **Hard part:** a dropped plate breaks, a wet glass slips, and each home kitchen is laid out differently. Target dishwasher loading first.

## Making it modular

Modularity works if every chore shares one base and one software platform, and each chore adds only a module plus a downloadable skill.

- **Core (buy once):** mobile base, battery and dock, lidar, head camera, onboard computer. Everything above depends on it.
- **Hardware modules (swap or add):** vacuum unit, one arm, a second arm, grippers (soft, parallel, waterproof). Use one standard mounting plate and one connector for power and data, so modules snap on.
- **Downloadable skills:** each chore is a trained policy plus a small config, installed like an app. LeRobot already shares trained policies on the Hugging Face Hub, which is a working model for this.
- **Upgrade path:** start with hobby SO-101 class arms, then swap in stronger arms later on the same mount. Keep the compute slot replaceable so a faster board can drop in.

The [XLeRobot](https://github.com/Vector-Wangel/XLeRobot) project is close to this idea: a cheap wheeled base with two arms and swappable camera and compute options.

## Selling it as a product

Because this is a product to sell, the first version should bundle phases 1 to 3: a base that cleans, patrols and picks up clutter. A cleaning-only robot competes with commodity vacuums; the arm is what sets it apart. The closest rival is the [Roborock Saros Z70](https://the-gadgeteer.com/2026/02/23/robot-vacuum-picks-up-your-socks-with-a-mechanical-arm/), listed at $2,599 and selling for $1,300.

### Unit cost at volume

All figures below are **guesses**. Volume assumes about 10,000 units a year with custom parts. Retail assumes 2.5 to 4 times parts cost, which covers margin, retail cut, support and returns.

| Configuration | Parts, one prototype | Parts per unit at volume | Possible retail price |
| --- | --- | --- | --- |
| Base + cleaning + monitoring | $500–1,200 | $150–300 | $500–900 |
| + one arm for toys (first product) | $1,000–2,000 | $400–800 | $1,200–2,500 |
| + second arm for folding | $1,500–3,500 | $700–1,500 | $2,500–5,000 |
| + strong sealed arm for dishes | $5,000–12,000 | $2,000–5,000 | $8,000 and up |

What changes from the hobby prototype:

- **Arms:** hobby servos like the SO-101's are fine for prototyping. A sold product needs custom actuators that sense force and stop on contact, so it can't pinch a child or pet.
- **Body:** 3D-printed parts become injection-molded. Mold tooling is roughly $50,000 to $250,000 up front **(guess)**.
- **Software fallback:** 1X backs its NEO with remote human operators for unfamiliar tasks. Plan for this or for a narrower promise, because a learned policy will fail in some homes.
- **Business model:** the downloadable chores fit a skill store or subscription, the way NEO offers $499 a month.

### Certification

These are the likely standards, **from memory, not checked**. Confirm with a test lab before budgeting. Which ones apply depends on where you sell.

| Area | US | EU |
| --- | --- | --- |
| Radio (Wi-Fi, Bluetooth) | FCC Part 15 | Radio Equipment Directive (CE) |
| Electrical safety, vacuum function | UL 60335-1 and 60335-2-2 | IEC/EN 60335-1 and 60335-2-2 |
| Battery | UL 2271 or IEC 62133, plus UN 38.3 for shipping | IEC 62133, plus UN 38.3 |
| Robot and arm safety | UL 3300 for consumer service robots; ISO 13482 as the reference | ISO 13482; Machinery Regulation 2023/1230, applies from January 2027 |
| Cameras, cloud, privacy | FCC Cyber Trust Mark (voluntary); state privacy laws | Cyber Resilience Act; ETSI EN 303 645; GDPR |

Budget roughly $50,000 to $200,000 and 6 to 12 months to certify the first model **(guess)**. The arm is the costly part: a robot that only cleans and patrols certifies like a vacuum, while one that grabs things near people needs a full safety assessment.

## Build order

Each phase reuses the hardware and software of the one before, so nothing is thrown away. A first useful robot (phases 1 to 3) lands around $1,000 to $2,000 in parts **(guess)**.

> **Diagram:** suggested build order · 5 phases, 4 gates. Not exported to Markdown; see the [source doc](https://claude.ai/artifact/QQoaF8GJEzvhmLxPhN6p3g).

Move to the next phase only when the gate is met; the gates are my suggestions.

## Questions for you

Your answers change the order and the budget, so I'd like these before going deeper.

- [ ] Which country do you want to sell in first? It decides the certifications and the launch cost.
- [ ] What retail price do you have in mind, and what budget for the first working prototype?
- [ ] What skills and tools do you have: 3D printer, soldering, Python, ROS, machine learning?
- [ ] Is your home mostly hard floors or carpet, and single floor or stairs? Stairs rule out a wheeled base reaching every room.
- [ ] Are there small children or pets around the robot? That raises the bar on arm strength limits and safety.
- [ ] For dishes, do you have a dishwasher? If so, I'd change the goal to loading it.
- [ ] Would you rather buy a robot vacuum and integrate it, or build cleaning into your own base?

## Sources

- [SO-ARM101 kit prices, CNX Software, May 2025](https://www.cnx-software.com/2025/05/02/so-arm101-open-source-dual-robotic-arm-kit-works-with-hugging-faces-lerobot/)
- [XLeRobot build cost and options, GitHub](https://github.com/Vector-Wangel/XLeRobot)
- [Roborock Saros Z70 price and limits, The Gadgeteer, Feb 2026](https://the-gadgeteer.com/2026/02/23/robot-vacuum-picks-up-your-socks-with-a-mechanical-arm/)
- [1X NEO price and teleoperation, The Robot Report, Oct 2025](https://www.therobotreport.com/1x-announces-pre-order-launch-neo-humanoid-robot/)
- [Hello Robot Stretch 4 at $29,950, research use only](https://www.hello-robot.com/purchase)
