# Software

Two programs:

- **`software/toypick`** is a Python 3.10+ package that runs on the main computer. It decides what to pick and how, runs the cleanup state machine, and drives the head.
- **`firmware/head_controller`** is MicroPython on the Pico in the head (see its [README](../firmware/head_controller/README.md)).

![Architecture](../diagrams/software_architecture.png)

## Functional core

Everything that makes a decision is a pure function over frozen dataclasses. There is no hidden state, so the same input always gives the same output, and every rule is unit tested without hardware.

| Module | Main functions | What it decides |
| --- | --- | --- |
| [models.py](../software/toypick/models.py) | `Observation`, `HeadCaps`, `GraspPlan`, `HeadSensors` | Data only |
| [mode_select.py](../software/toypick/mode_select.py) | `safety_gate`, `score_modes`, `plan_attempts`, `blend_with_experience` | Skip or pick; which modes to try, in what order |
| [planner.py](../software/toypick/planner.py) | `nearest_first`, `park_pose`, `grasp_plan`, `grip_force_n`, `TCP_MM` | Visit order, where to park, approach (top or side), finger opening and force, tool point |
| [hold_check.py](../software/toypick/hold_check.py) | `grip_held`, `suction_held`, `suction_failed_fast`, `magnet_held`, `is_held` | Whether the toy is really held |
| [cycle.py](../software/toypick/cycle.py) | `step(ctx, event) -> (ctx, actions)` | The whole cleanup run |
| [hbproto.py](../software/toypick/hbproto.py) | `encode`, `Decoder`, `pack_*` | Wire format, shared byte-for-byte with the firmware |

The shell is thin: [head.py](../software/toypick/head.py) talks USB serial to the head, and [sim.py](../software/toypick/sim.py) is a simulated robot. A real robot driver plugs in the same way: execute each action, feed back the resulting event.

```python
from toypick import cycle as C
ctx, actions = C.step(C.Ctx(), C.Start())          # -> PRECHECK, (CheckReady(),)
ctx, actions = C.step(ctx, C.PrecheckResult(90, True))  # -> SCAN, (ScanRoom(),)
```

## Learning hook

`blend_with_experience` pulls each rule score toward the logged success rate for that toy type and mode, treating the rule score as a prior worth 10 attempts. With no history nothing changes. With 100 logged attempts the data dominates. A test shows logged history flipping a flat toy from suction to grip. This is the bridge from day-one rules to the learned model in the v1 design.

## Head protocol (HB head protocol v0)

Frame: `0xA5 | LEN | SEQ | CMD | PAYLOAD | CRC8`. CRC-8 (poly 0x07) over LEN to the end of the payload; at most 32 payload bytes. Every request gets one reply with the same SEQ. The same CMD and payload fit one CAN-FD frame for the production HB-Wrist link.

| CMD | Name | Payload → reply |
| --- | --- | --- |
| 0x01 | PING | none → PONG (fw major, minor) |
| 0x02 | GET_CAPS | none → CAPS: mode bits, max opening mm, max force N, suction max g, magnet max g |
| 0x10 | GRIP | gap mm (u8), force N (u8) → ACK, or NACK E_LIMIT if force > 20 N |
| 0x11 | SUCTION | on (u8) → ACK |
| 0x12 | MAGNET | on (u8) → ACK |
| 0x13 | RELEASE_ALL | none → ACK (allowed even during E-stop) |
| 0x20 | READ_SENSORS | none → SENSORS: gap ×10, load % ×10, vacuum kPa ×10, ToF mm, metal, flags |
| 0xFF | NACK | code: 1 CRC, 2 unknown command, 3 bad argument, 4 E-stop, 5 limit |

One pick, end to end:

```mermaid
sequenceDiagram
    participant C as cycle.step
    participant R as Robot runner
    participant A as Arm
    participant H as Head (Pico)
    C->>R: DriveTo(park pose)
    R-->>C: Arrived(ok)
    C->>R: MoveToPreGrasp(plan: GRIP, top, 70 mm, 8 N)
    R->>H: GRIP(70 mm, 0 N) open
    R->>A: move TCP to pre-grasp
    R->>A: touch probe with magnet stem
    R->>H: READ_SENSORS
    H-->>R: metal = false
    R-->>C: Hovering(ok, metal = false)
    C->>R: Acquire(plan)
    R->>A: descend to grasp
    R->>H: GRIP(0 mm, 8 N)
    R->>A: lift 5 cm
    R->>H: READ_SENSORS
    H-->>R: gap 48 mm, load 41 %
    Note over R: hold_check.is_held(GRIP) = true
    R-->>C: HoldResult(held)
    C->>R: StowInBin
```

## Running it

```bash
cd modules/toy-picking/software
pip install pytest matplotlib pyserial      # pyserial only for real hardware
python -m pytest -q                         # 80 tests, about 0.3 s
python -m toypick.sim --runs 200 --out ../evidence   # simulation report and plots
python tools/state_graph.py > ../diagrams/state_machine_observed.dot
```

Driving a real head:

```python
from toypick.head import SerialHead
head = SerialHead("/dev/ttyACM0")
print(head.ping(), head.caps())
head.grip(gap_mm=40, force_n=8)
print(head.sensors())
```

## Feature package

[feature/manifest.yaml](../feature/manifest.yaml) is the `.hbf` manifest for this chore, in the format from the [feature system design](../../../docs/software/feature-system-v0.1.md). It asks for the `manipulation.gripper`, `manipulation.suction` and `manipulation.magnet` capabilities and drops modes the head doesn't report.
