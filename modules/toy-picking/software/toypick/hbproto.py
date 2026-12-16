# HB head protocol v0: host (main computer) <-> head controller (RP2040).
#
# This one file runs on both CPython and MicroPython, so the host and the
# firmware share exactly the same framing code. Keep it free of typing,
# dataclasses and other CPython-only modules. The firmware copy lives at
# firmware/head_controller/hbproto.py and a test checks the two are identical.
#
# Frame:  0xA5 | LEN | SEQ | CMD | PAYLOAD (LEN-2 bytes) | CRC8
#         LEN counts SEQ + CMD + PAYLOAD. CRC-8/ATM (poly 0x07, init 0)
#         over LEN..PAYLOAD. Max payload 32 bytes.
#
# Prototype link is USB CDC serial. The production head uses CAN-FD through
# HB-Wrist, where the same CMD + PAYLOAD fit in one CAN-FD frame.
import struct

SYNC = 0xA5
MAX_PAYLOAD = 32
VERSION = (0, 1)

# host -> head
PING = 0x01
GET_CAPS = 0x02
GRIP = 0x10        # payload: gap_mm u8, force_n u8
SUCTION = 0x11     # payload: on u8
MAGNET = 0x12      # payload: on u8
RELEASE_ALL = 0x13
READ_SENSORS = 0x20
# head -> host
PONG = 0x81
CAPS = 0x82
ACK = 0x90
SENSORS = 0xA0
NACK = 0xFF

# NACK codes
E_CRC = 1
E_UNKNOWN_CMD = 2
E_BAD_ARG = 3
E_ESTOP = 4
E_LIMIT = 5

# mode bits in CAPS
M_GRIP = 1
M_SUCTION = 2
M_MAGNET = 4

# status flags in SENSORS
F_ESTOP = 1
F_HEARTBEAT_LOST = 2
F_PUMP_ON = 4
F_MAGNET_ON = 8
F_SERVO_FAULT = 16

CAPS_FMT = "<BBBHH"          # modes, max_opening_mm, max_force_n, suction_max_g, magnet_max_g
SENSORS_FMT = "<HhhHBB"      # gap_mm*10, load_pct*10, vacuum_kpa*10, tof_mm, metal, flags


def crc8(data):
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def encode(seq, cmd, payload=b""):
    if len(payload) > MAX_PAYLOAD:
        raise ValueError("payload too long")
    body = bytes([len(payload) + 2, seq & 0xFF, cmd]) + bytes(payload)
    return bytes([SYNC]) + body + bytes([crc8(body)])


class Decoder:
    """Byte-at-a-time frame decoder. feed() returns a list of (seq, cmd, payload)
    and counts frames with bad CRC in .errors. Resyncs on the next 0xA5."""

    def __init__(self):
        self.buf = bytearray()
        self.errors = 0

    def feed(self, data):
        out = []
        for b in data:
            if not self.buf:
                if b == SYNC:
                    self.buf.append(b)
                continue
            self.buf.append(b)
            if len(self.buf) == 2 and (self.buf[1] < 2 or self.buf[1] > MAX_PAYLOAD + 2):
                self.errors += 1
                self.buf = bytearray()
                continue
            if len(self.buf) >= 2 and len(self.buf) == self.buf[1] + 3:
                body = bytes(self.buf[1:-1])
                if crc8(body) == self.buf[-1]:
                    out.append((body[1], body[2], body[3:]))
                else:
                    self.errors += 1
                self.buf = bytearray()
        return out


def pack_caps(modes, max_opening_mm, max_force_n, suction_max_g, magnet_max_g):
    return struct.pack(CAPS_FMT, modes, max_opening_mm, max_force_n, suction_max_g, magnet_max_g)


def unpack_caps(p):
    return struct.unpack(CAPS_FMT, p)


def pack_sensors(gap_mm, load_pct, vacuum_kpa, tof_mm, metal, flags):
    return struct.pack(SENSORS_FMT, int(round(gap_mm * 10)), int(round(load_pct * 10)),
                       int(round(vacuum_kpa * 10)), int(tof_mm), 1 if metal else 0, flags)


def unpack_sensors(p):
    g, l, v, t, m, f = struct.unpack(SENSORS_FMT, p)
    return (g / 10.0, l / 10.0, v / 10.0, t, bool(m), f)
