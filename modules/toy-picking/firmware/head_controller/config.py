# Head controller pin map and calibration. Pin numbers are RP2040 GPIO (GPn),
# matching hardware/pinmap.md and the netlist.

FW_VERSION = (0, 1)

# --- pins
PIN_SERVO_TX = 0        # UART0 TX -> 74HCT126 gate A -> servo DATA
PIN_SERVO_RX = 1        # UART0 RX <- divider <- servo DATA (hears its own echo)
PIN_SERVO_DIR = 2       # 74HCT126 gate A OE: 1 = we drive the bus
PIN_I2C_SDA = 4         # VL53L0X palm ToF
PIN_I2C_SCL = 5
PIN_METAL = 15          # LJ8A3-2-Z/BX via clamp, active LOW = steel near
PIN_PUMP = 16           # Q1 gate, vacuum pump
PIN_VALVE = 17          # Q2 gate, 3-way valve: 1 = cup to pump, 0 = cup vented
PIN_MAGNET = 18         # Q3 gate, holding electromagnet (prototype; EPM in production)
PIN_ESTOP_OK = 19       # PC817 output, LOW = safety loop closed (OK)
PIN_LED = 25            # Pico on-board LED
ADC_VACUUM = 0          # GP26 / ADC0, XGZP6847A via 10k/20k divider

# --- servo bus (Feetech STS3215, 12 V version)
SERVO_BAUD = 1000000
SERVO_ID = 1
COUNTS_PER_REV = 4096
STALL_TORQUE_NM = 2.9    # 12 V STS3215 datasheet value ~30 kg.cm (verify on your unit)

# --- gripper geometry (cad/params.scad must agree)
PINION_PITCH_RADIUS_MM = 12.0   # module 1, 24 teeth
GAP_CLOSED_MM = 0.0
GAP_MAX_MM = 110.0
POS_CLOSED = 600         # servo counts with fingers touching; set by calibration
HW_MAX_FORCE_N = 30.0    # design cap
FW_FORCE_LIMIT_N = 20.0  # matches feature manifest max_grip_force_n
TORQUE_LIMIT_MIN = 50    # 0..1000 register units; below this the servo may not move at all

# --- vacuum sensor: XGZP6847A -100..0 kPa, 0.5..4.5 V at 5 V supply, divider gain 2/3
VAC_DIVIDER_GAIN = 2.0 / 3.0
VAC_V_AT_0KPA = 4.5      # check orientation of the part you buy (some are 0.5 V at 0 kPa)
VAC_V_AT_MIN = 0.5
VAC_MIN_KPA = -100.0

# --- safety timing
HEARTBEAT_TIMEOUT_MS = 500
MAGNET_MAX_ON_MS = 120000   # electromagnet coil duty limit; EPM needs no limit
PUMP_MAX_ON_MS = 120000
