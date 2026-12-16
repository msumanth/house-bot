# Head controller pin map (Raspberry Pi Pico)

Matches `firmware/head_controller/config.py` and `netlist.csv`.

| Pico pin | GPIO | Net | Direction | Connected to | Notes |
| --- | --- | --- | --- | --- | --- |
| 1 | GP0 | SERVO_TX | out | U3 74HCT126 gate A input | UART0 TX, 1 Mbps |
| 2 | GP1 | SERVO_RX | in | servo DATA via R6/R7 divider | Hears its own echo; firmware drops it |
| 4 | GP2 | SERVO_DIR | out | U3 gate A OE | 1 = drive bus |
| 6 | GP4 | I2C_SDA | i/o | U5 VL53L0X | I2C0 400 kHz |
| 7 | GP5 | I2C_SCL | out | U5 VL53L0X | |
| 20 | GP15 | METAL | in | MS1 via R10, clamp D4, pull-up R11 | LOW = steel within 2 mm |
| 21 | GP16 | PUMP_G | out | Q1 gate via R14 | HIGH = pump on |
| 22 | GP17 | VALVE_G | out | Q2 gate via R16 | HIGH = cup to pump, LOW = vented |
| 24 | GP18 | MAGNET_G | out | Q3 gate via R18 | HIGH = magnet on |
| 25 | GP19 | ESTOP_OK | in | U6 PC817 collector, pull-up R13 | LOW = safety loop closed |
| 31 | GP26 | VACUUM | analog | U4 via R8/R9 (×2/3), C3 | 0.33 V (vacuum) to 3.0 V (0 kPa) |
| — | GP25 | LED | out | on-board LED | On = OK and host talking |
| 36 | 3V3_OUT | 3V3 | power | U5, R11, R13 | |
| 39 | VSYS | VSYS | power | U1 5 V via D2 | USB can also power the logic for bench work |

## Power budget *(guess, check with the parts you buy)*

| Load | Rail | Typical | Peak |
| --- | --- | --- | --- |
| STS3215 servo (12 V) | V_ACT | 0.2 A | 2.7 A stall |
| Vacuum pump | V_ACT | 0.4 A | 0.6 A start |
| 3-way valve | V_ACT | 0.2 A | 0.2 A |
| Electromagnet | V_ACT | 0.25 A | 0.25 A |
| Pico, sensors, buffer | V5 via buck | 0.15 A | 0.2 A |
| **Total** | 12 V in | about 1.2 A | about 4 A, so F1 = 5 A and a 12 V 5 A supply |
