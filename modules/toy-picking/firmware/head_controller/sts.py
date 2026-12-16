# Minimal Feetech STS/SMS serial-bus servo driver (half-duplex, 1 Mbps).
# Register addresses from the STS3215 memory table; verify against the
# datasheet revision of your servos before trusting them.
#
# Packet: FF FF ID LEN INSTR PARAMS... CHECKSUM, checksum = ~(ID+LEN+INSTR+PARAMS) & 0xFF

INST_PING = 0x01
INST_READ = 0x02
INST_WRITE = 0x03

REG_TORQUE_ENABLE = 40
REG_ACC = 41
REG_GOAL_POSITION = 42
REG_GOAL_SPEED = 46
REG_TORQUE_LIMIT = 48
REG_PRESENT_POSITION = 56
REG_PRESENT_LOAD = 60
REG_PRESENT_TEMP = 63


def checksum(body):
    return (~sum(body)) & 0xFF


def packet(servo_id, instr, params=b""):
    body = bytes([servo_id, len(params) + 2, instr]) + bytes(params)
    return b"\xff\xff" + body + bytes([checksum(body)])


def le16(v):
    v = int(v) & 0xFFFF
    return bytes([v & 0xFF, v >> 8])


def sign_mag(raw, bit):
    """Feetech stores signed values as sign-magnitude with the sign in ``bit``."""
    mag = raw & ((1 << bit) - 1)
    return -mag if raw & (1 << bit) else mag


def parse_status(data, servo_id):
    """Return params of the first valid status packet from ``servo_id`` in data, or None."""
    i = 0
    while i + 5 < len(data) + 1:
        if data[i] == 0xFF and i + 1 < len(data) and data[i + 1] == 0xFF:
            if i + 4 >= len(data):
                return None
            sid, ln = data[i + 2], data[i + 3]
            end = i + 4 + ln
            if end > len(data):
                return None
            body = bytes(data[i + 2:end - 1])
            if sid == servo_id and checksum(body) == data[end - 1]:
                return bytes(body[3:])  # skip id, len, error byte
            i = end
        else:
            i += 1
    return None


class STSBus:
    """``uart`` needs write(), read(); ``dir_pin`` needs value(). Echo bytes are skipped."""

    def __init__(self, uart, dir_pin, sleep_us=None):
        self.uart = uart
        self.dir = dir_pin
        self.sleep_us = sleep_us or (lambda us: None)

    def _xfer(self, pkt, servo_id, reply_len):
        while self.uart.read():  # flush stale bytes
            pass
        self.dir.value(1)
        self.uart.write(pkt)
        self.sleep_us(len(pkt) * 10 + 20)  # 10 us per byte at 1 Mbps, then release bus
        self.dir.value(0)
        if reply_len is None:
            return None
        self.sleep_us(600)
        raw = self.uart.read() or b""
        raw = raw[len(pkt):] if raw[:len(pkt)] == pkt else raw  # drop our own echo
        return parse_status(raw, servo_id)

    def write(self, servo_id, reg, data):
        return self._xfer(packet(servo_id, INST_WRITE, bytes([reg]) + bytes(data)), servo_id, 0)

    def read(self, servo_id, reg, n):
        return self._xfer(packet(servo_id, INST_READ, bytes([reg, n])), servo_id, n)

    def set_torque(self, servo_id, on):
        self.write(servo_id, REG_TORQUE_ENABLE, bytes([1 if on else 0]))

    def set_torque_limit(self, servo_id, limit_0_1000):
        self.write(servo_id, REG_TORQUE_LIMIT, le16(max(0, min(1000, limit_0_1000))))

    def goto(self, servo_id, pos, speed=1500):
        self.write(servo_id, REG_GOAL_POSITION, le16(pos) + b"\x00\x00" + le16(speed))

    def position(self, servo_id):
        p = self.read(servo_id, REG_PRESENT_POSITION, 2)
        return None if p is None or len(p) < 2 else sign_mag(p[0] | (p[1] << 8), 15)

    def load_pct(self, servo_id):
        p = self.read(servo_id, REG_PRESENT_LOAD, 2)
        return None if p is None or len(p) < 2 else sign_mag(p[0] | (p[1] << 8), 10) / 10.0
