# Head controller circuit

A Raspberry Pi Pico drives one serial-bus servo and three 12 V loads, and reads four sensors. It is designed to be built on perfboard first; every part is through-hole or an easy SMD size. Files:

| File | What it is |
| --- | --- |
| [schematics/](../hardware/schematics/) | Five sheets, SVG and PNG, drawn by `make_schematics.py` (schemdraw) |
| [netlist.csv](../hardware/netlist.csv) | Every connection, by net. A test checks it against the BOM and the firmware pin map |
| [bom.csv](../hardware/bom.csv) | Parts with example part numbers and guessed prices |
| [pinmap.md](../hardware/pinmap.md) | Pico pins and power budget |

![Block diagram](../diagrams/head_electrical.png)

## Sheet 1: power

![Sheet 1](../hardware/schematics/sheet-1-power.png)

12 V comes in through a 5 A fuse and a Schottky diode against reverse polarity. **V12** feeds the 5 V buck (logic) and the K1 relay contact. **V_ACT**, the actuator rail, only exists while the safety loop holds K1 closed. D2 lets you plug in USB for firmware work without back-feeding the buck.

## Sheet 2: load drivers

![Sheet 2](../hardware/schematics/sheet-2-drivers.png)

Three identical low-side switches. The AO3400A turns fully on from 3.3 V. The 100 kΩ pull-downs keep every load off while the Pico boots. SS34 diodes catch the inductive kick from the pump motor, the valve coil and the magnet coil.

## Sheet 3: servo bus

![Sheet 3](../hardware/schematics/sheet-3-servo-bus.png)

Feetech servos use one data wire for both directions. The 74HCT126 drives the wire only while `SERVO_DIR` is high. Its HCT inputs accept the Pico's 3.3 V as a valid high while running at 5 V. RX always listens through a 2.2 k / 3.3 k divider (5 V to 3.0 V), so the Pico hears its own bytes; the driver in [sts.py](../firmware/head_controller/sts.py) discards that echo.

## Sheet 4: sensors

![Sheet 4](../hardware/schematics/sheet-4-sensors.png)

- **Vacuum:** XGZP6847A gives 0.5 to 4.5 V for −100 to 0 kPa. A ×2/3 divider brings it under 3.3 V for ADC0. Some versions of the part run the other way round (0.5 V at 0 kPa); set `VAC_V_AT_0KPA` in `config.py` to match yours.
- **Metal:** the LJ8A3-2-Z/BX is an NPN sensor powered from 12 V. Its output goes through 10 kΩ into a 3.3 V zener clamp, with a 10 kΩ pull-up to 3.3 V, so the Pico never sees 12 V. Low means steel.
- **Palm ToF:** VL53L0X breakout on I2C0. The breakout has its own pull-ups.

## Sheet 5: safety loop

![Sheet 5](../hardware/schematics/sheet-5-safety.png)

The E-stop loop from HB-Wrist powers the K1 coil directly. Opening the loop anywhere (button, unplugged head, base safety controller) drops K1 and cuts V_ACT. The PC817 sees the same loop and pulls GP19 low while it is closed, so the firmware knows too.

## Notes and checks before building

- Production should use a rated safety relay or a monitored high-side switch for K1. The SRD-12VDC relay is fine for the bench.
- STS3215 stall current at 12 V is about 2.7 A *(guess, check the datasheet)*. Keep the servo lead short and thick (20 AWG).
- The firmware never energises the pump and the valve separately: suction on means both on, and off means both off (cup vented).
