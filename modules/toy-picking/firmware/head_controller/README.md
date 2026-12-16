# Head controller firmware (MicroPython, Raspberry Pi Pico)

Drives the three-mode head: gripper servo (Feetech STS3215 on a half-duplex bus), vacuum pump and valve, holding magnet, and reads the vacuum sensor, palm ToF and metal sensor. Talks to the main computer over USB serial with the HB head protocol (`hbproto.py`).

| File | What it is |
| --- | --- |
| `main.py` | Boot entry: 200 Hz loop, USB serial in, replies out |
| `head_logic.py` | All behaviour and safety rules; no hardware imports, so it is tested on a PC (`software/tests/test_firmware.py`) |
| `board.py` | Pico pin bindings (`machine` module) |
| `sts.py` | Minimal Feetech STS servo driver |
| `config.py` | Pin map and calibration constants |
| `hbproto.py` | Protocol framing; byte-identical copy of `software/toypick/hbproto.py` (a test enforces this) |

## Flashing

1. Install MicroPython on the Pico (hold BOOTSEL, plug in, copy the RP2040 `.uf2` from micropython.org).
2. Copy the files: `mpremote cp config.py hbproto.py sts.py head_logic.py board.py main.py :`
3. Optional palm ToF: copy a MicroPython `vl53l0x.py` driver onto the board too. Without it the head reports 65535 mm.
4. Calibrate: close the fingers by hand until they touch, read the servo position, and put it in `POS_CLOSED` in `config.py`.

## Safety behaviour

| Situation | What the head does |
| --- | --- |
| Safety loop opens (E-stop) | The relay on the board cuts 12 V to every actuator in hardware. Firmware also turns the servo torque off (fingers go limp, so a trapped finger can be pulled out), stops the pump, vents the cup and drops the magnet. Grip, suction and magnet commands are refused with `E_ESTOP`. Release is always allowed. |
| No message from the host for 500 ms | Freeze: keep holding, accept no new motion until the host speaks again. Reported with the `HEARTBEAT_LOST` flag. |
| Grip force above 20 N asked | Refused with `E_LIMIT`. 20 N is the feature manifest cap. |
| Pump or magnet on for 2 minutes | Turned off (coil and pump duty limit). |
