# House bot: patent landscape (v1)

> Exported from the [Claude Doc](https://claude.ai/artifact/DJutKP2Y52zK6s5kNTnr3h) on 2026-12-07. The doc is the editable original; re-export here when it changes.

Nov 25, 2026 · Sumanth

## Summary

The house bot enters a crowded patent space: floor cleaning and home navigation are heavily patented, while multi-chore manipulation, modular tool ports and a chore app store are less settled and are where your own patentable ideas most likely sit. The practical plan is to file one or more US provisional applications early (about $65 to $325 in USPTO fees if you file yourself), then pay a patent attorney for a freedom-to-operate search before you sell hardware.

**This is not legal advice.** It is a starting map built from public sources and general knowledge. Statements marked *(guess)* were not verified against a patent record. Only a registered patent attorney or agent can tell you whether you infringe or can patent something.

## Freedom-to-operate risks

The highest risks are floor-cleaning navigation and docking, and an existing US patent on a mobile robot with swappable task attachments. Patents only bite where you sell, so the risk depends on your launch countries.

| Area | Who holds patents | Risk to you | Notes |
| --- | --- | --- | --- |
| Floor cleaning, mapping, docking | iRobot, SharkNinja, Ecovacs, Roborock, Dreame, Samsung, LG | High | iRobot held [1,657 published patents worldwide as of 2024](https://www.wipo.int/en/web/ip-advantage/w/stories/irobot-the-future-of-home-robotics-powered-by-ip). An ITC judge found SharkNinja infringed US 9,884,423 (auto-docking and energy management) and US 10,813,517 (navigational control), per [The Robot Report](https://www.therobotreport.com/irobot-sharkninja-patent-dispute-receives-initial-determination/). The earliest Roomba patents (around 2002) have likely expired *(guess)*. |
| Modular base with swappable task attachments | [Viabot Inc, US 10,180,685](https://patents.google.com/patent/US10180685) (active to 2036); [Brain Corp, US 11,331,796](https://patents.google.com/patent/US11331796) (active to 2040) | High, check first | Viabot's claim 1 reads roughly on a robot body, drive, and a retention system for two or more interchangeable task attachments run autonomously. That is close to your design. Claim text was read from a summary, not verified. |
| Home manipulation (tidying, fetching objects) | Toyota ([Human Support Robot](https://mag.toyota.co.uk/toyota-human-support-robot/)), Samsung ([Bot Handy](https://research.samsung.com/news/-ces-2022-samsung-research-new-tech-trio-samsung-bot-handy-housework-robot)), Amazon, Google, Tesla, Figure, 1X *(holders are a guess from public products)* | Medium | Broad grasping methods are mostly academic prior art; risk sits in specific claims on object recognition plus sorting into bins. |
| Clothes folding | FoldiMate, Seven Dreamers ([Laundroid](https://en.wikipedia.org/wiki/Laundroid), now defunct), university labs | Low to medium | Both companies failed; their patents may be abandoned or for sale *(guess)*. |
| Dish handling | Dishcraft, Dexai, Samsung, kitchen-robot startups *(guess)* | Medium | Most claims target commercial kitchens, not a home dishwasher loader. |
| House monitoring (patrol, camera, alerts) | Amazon (Astro, Ring), Google/Nest, Samsung, ADT *(guess)* | Medium | Camera privacy features and patrol routes are crowded. |
| Downloadable robot skills store | [Brain Corp trainable modular robot patents](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9862092), SoftBank, Sony, Anki *(guess on the last three)* | Low to medium | App stores in general are old prior art; risk is in robot-specific claims such as skill licensing tied to hardware capability checks. |

iRobot's own lawsuit shows how patent fights go: most of its patents in the Massachusetts case were dropped after [the Patent Office invalidated claims in IPR proceedings](https://www.patsnap.com/resources/blog/litigation/irobot-vs-sharkninja-how-ipr-proceedings-dismantled-a-robot-vacuum-patent-suit-patsnap-eureka/). Broad patents are often weaker than they look, but defending one costs well over $1 million *(guess, typical US figure)*.

## What you might patent

The general idea of a modular chore robot is not patentable because it already exists (see Viabot above). What can be patented is a specific, non-obvious way you make it work. The candidates below are ranked by how likely they are to be new *(all guesses until a prior-art search is done)*.

| Idea | Why it might be new | Strength |
| --- | --- | --- |
| Capability-checked feature packages: a chore package declares the hardware it needs, and the robot verifies attached modules (by ID, firmware, calibration) before installing or running it | Ties a software store to physical module detection and licensing | Medium to strong |
| Safety controller that enforces per-package motion limits, independent of the downloaded code | Specific split between untrusted skill code and a separate safety microcontroller | Medium |
| The common module port: a single connector carrying power, data, ID and a mechanical latch, plus how the base auto-detects and re-balances when a module is attached | Mechanical and electrical details can be patented even where the concept is known | Medium (depends on your actual design) |
| Wrist tool changer with tool identification and automatic re-calibration for home tools (gripper, sponge, folding paddle) | Industrial tool changers exist; a low-cost home version with specific features may not | Low to medium |
| A chore-specific method you invent, such as a way to fold clothes with a single arm on a flat surface, or to load a home dishwasher by rack-slot mapping | Methods tied to concrete steps and sensors are the most defensible | Unknown until you build it |
| A design patent on the robot's look | Cheap, quick, protects appearance only | Easy to get, narrow |

Keep two rules from today. First, do not post or demo details publicly before filing: the US gives a one-year grace period after your own disclosure, but most other countries (Europe, China, and others) give none. Second, keep dated notes and drawings of each idea, because they help your attorney write the application.

## How to file and what it costs

The usual path for a startup is a provisional now, a full application within 12 months, and an international (PCT) application at the same time if you plan to sell abroad.

1. **Provisional application (US).** Holds your filing date for 12 months and lets you say "patent pending". It is never examined, so it only protects what it describes in detail; a vague provisional is nearly worthless.
2. **Non-provisional (utility) application.** Filed within 12 months of the provisional. Examination typically takes 2 to 3 years *(guess, typical)*.
3. **PCT international application.** Also within 12 months; buys up to 30 months from your first filing before you choose countries.
4. **National filings** in each country you pick (Europe, China, Japan, India, and so on), each with its own fees and translation costs.

USPTO government fees, effective January 19, 2025, per the [USPTO fee schedule](https://www.uspto.gov/learning-and-resources/fees-and-payment/uspto-fee-schedule) *(fees other than the basic filing fee were read from a summary, so verify them)*:

| Fee | Large entity | Small entity | Micro entity |
| --- | --- | --- | --- |
| Provisional filing | $325 | $130 | $65 |
| Non-provisional filing + search + exam | $2,000 | $800 | $400 |
| Issue fee | $1,290 | $516 | $258 |
| Maintenance at 3.5 / 7.5 / 11.5 years | $2,150 / $4,040 / $8,280 | $860 / $1,616 / $3,312 | $430 / $808 / $1,656 |
| PCT transmittal + USPTO search ([PCT fees](https://www.uspto.gov/patents/basics/international-protection/patent-cooperation-treaty/pct-fees-us-dollars)) | $2,685 | $1,074 | $537 |

The PCT also has an international filing fee of about $1,416 to $1,667 regardless of size. A solo inventor or company under 500 employees usually qualifies as small entity; micro entity also has income and prior-filing limits.

Attorney fees are the larger cost *(guesses, typical US ranges)*: about $2,000 to $5,000 for a solid provisional, $10,000 to $20,000 for a robotics non-provisional, $5,000 to $30,000 for a freedom-to-operate search and opinion, and $50,000 to $150,000+ to cover a few major countries over the patent's life.

If you live in India, Indian law (Patents Act, Section 39) requires you to file in India first or get a foreign filing permit before filing abroad. US residents get a similar license automatically when filing at the USPTO.

## Next steps

- [ ] Write a one-page description and sketch of each candidate idea, dated
- [ ] Pick launch countries (patents are country by country)
- [ ] Read the claims of [US 10,180,685](https://patents.google.com/patent/US10180685) and [US 11,331,796](https://patents.google.com/patent/US11331796) with an attorney
- [ ] Book a consult with a registered patent attorney or agent who does robotics
- [ ] File a provisional on the strongest idea before any public demo or crowdfunding

Questions to ask the attorney:

- Does the modular attachment design read on Viabot's or Brain Corp's claims, and how do we design around them?
- Which of the candidate ideas are worth a provisional now, and can several go in one filing?
- Should we file in the US, India, or both first?
- What freedom-to-operate search do we need before selling, and what does it cost?
- Do we qualify for small or micro entity fees?

## Sources

- [WIPO: iRobot, the future of home robotics powered by IP](https://www.wipo.int/en/web/ip-advantage/w/stories/irobot-the-future-of-home-robotics-powered-by-ip)
- [The Robot Report: iRobot v. SharkNinja initial determination](https://www.therobotreport.com/irobot-sharkninja-patent-dispute-receives-initial-determination/)
- [PatSnap: iRobot v. SharkNinja IPR outcomes](https://www.patsnap.com/resources/blog/litigation/irobot-vs-sharkninja-how-ipr-proceedings-dismantled-a-robot-vacuum-patent-suit-patsnap-eureka/)
- [Google Patents: US 10,180,685 (Viabot)](https://patents.google.com/patent/US10180685)
- [Google Patents: US 11,331,796 (Brain Corp)](https://patents.google.com/patent/US11331796)
- [USPTO fee schedule](https://www.uspto.gov/learning-and-resources/fees-and-payment/uspto-fee-schedule)
- [USPTO PCT fees](https://www.uspto.gov/patents/basics/international-protection/patent-cooperation-treaty/pct-fees-us-dollars)
