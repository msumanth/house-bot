# Raspberry Pi Pico (RP2040) hardware binding for HeadController. MicroPython only.
import time

from machine import ADC, I2C, Pin, UART

import config as K
import sts


class Servo:
    def __init__(self, bus, sid):
        self.bus, self.sid = bus, sid

    def set_torque(self, on):
        self.bus.set_torque(self.sid, on)

    def set_torque_limit(self, v):
        self.bus.set_torque_limit(self.sid, v)

    def goto(self, pos):
        self.bus.goto(self.sid, pos)

    def position(self):
        return self.bus.position(self.sid)

    def load_pct(self):
        return self.bus.load_pct(self.sid)


class PicoHW:
    def __init__(self):
        uart = UART(0, baudrate=K.SERVO_BAUD, tx=Pin(K.PIN_SERVO_TX), rx=Pin(K.PIN_SERVO_RX), timeout=2)
        self.dir = Pin(K.PIN_SERVO_DIR, Pin.OUT, value=0)
        self.servo = Servo(sts.STSBus(uart, self.dir, time.sleep_us), K.SERVO_ID)
        self._pump = Pin(K.PIN_PUMP, Pin.OUT, value=0)
        self._valve = Pin(K.PIN_VALVE, Pin.OUT, value=0)
        self._magnet = Pin(K.PIN_MAGNET, Pin.OUT, value=0)
        self._metal = Pin(K.PIN_METAL, Pin.IN, Pin.PULL_UP)
        self._estop = Pin(K.PIN_ESTOP_OK, Pin.IN, Pin.PULL_UP)
        self._led = Pin(K.PIN_LED, Pin.OUT)
        self._adc = ADC(K.ADC_VACUUM)
        self.tof = None
        try:
            import vl53l0x  # third-party MicroPython driver, copy onto the board
            self.tof = vl53l0x.VL53L0X(I2C(0, sda=Pin(K.PIN_I2C_SDA), scl=Pin(K.PIN_I2C_SCL), freq=400000))
            self.tof.start()
        except Exception as e:
            print("ToF not available:", e)

    def pump(self, on):
        self._pump.value(1 if on else 0)

    def valve(self, on):
        self._valve.value(1 if on else 0)

    def magnet(self, on):
        self._magnet.value(1 if on else 0)

    def metal(self):
        return self._metal.value() == 0

    def estop_ok(self):
        return self._estop.value() == 0

    def led(self, on):
        self._led.value(1 if on else 0)

    def vacuum_volts(self):
        return self._adc.read_u16() * 3.3 / 65535

    def tof_mm(self):
        if self.tof is None:
            return 65535
        try:
            return min(65535, self.tof.read())
        except Exception:
            return 65535
