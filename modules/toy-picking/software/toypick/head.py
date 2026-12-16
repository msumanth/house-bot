"""Host-side driver for the head controller, over USB serial (pyserial).

    head = SerialHead("/dev/ttyACM0")
    caps = head.caps()                 # -> HeadCaps
    head.grip(gap_mm=40, force_n=8)
    s = head.sensors()                 # -> HeadSensors

Any object with the same methods works in the runner, e.g. ``sim.SimHead``.
"""
from __future__ import annotations

import time
from typing import Optional

from . import hbproto as P
from .models import HeadCaps, HeadSensors, Mode


class HeadError(RuntimeError):
    pass


def caps_from_payload(payload: bytes) -> HeadCaps:
    bits, opening, force, suction_g, magnet_g = P.unpack_caps(payload)
    modes = set()
    if bits & P.M_GRIP:
        modes.add(Mode.GRIP)
    if bits & P.M_SUCTION:
        modes.add(Mode.SUCTION)
    if bits & P.M_MAGNET:
        modes.add(Mode.MAGNET)
    if Mode.GRIP in modes and (Mode.SUCTION in modes or Mode.MAGNET in modes):
        modes.add(Mode.COMBINED)
    return HeadCaps(modes=frozenset(modes), max_opening_mm=float(opening), max_grip_force_n=float(force),
                    suction_max_g=float(suction_g), magnet_max_g=float(magnet_g))


def sensors_from_payload(payload: bytes, t_s: float) -> HeadSensors:
    gap, load, vac, tof, metal, _flags = P.unpack_sensors(payload)
    return HeadSensors(gap, load, vac, float(tof), metal, t_s)


class SerialHead:
    def __init__(self, port: str, baud: int = 115200, timeout_s: float = 0.1, retries: int = 3):
        import serial  # pyserial; imported here so the rest of the package needs no hardware deps

        self.ser = serial.Serial(port, baud, timeout=timeout_s)
        self.dec = P.Decoder()
        self.seq = 0
        self.retries = retries
        self.last_flags = 0

    def _call(self, cmd: int, payload: bytes = b"", expect: int = P.ACK) -> bytes:
        for _ in range(self.retries):
            self.seq = (self.seq + 1) & 0xFF
            self.ser.write(P.encode(self.seq, cmd, payload))
            deadline = time.monotonic() + 0.2
            while time.monotonic() < deadline:
                for seq, rcmd, rpay in self.dec.feed(self.ser.read(64)):
                    if seq != self.seq:
                        continue
                    if rcmd == P.NACK:
                        raise HeadError(f"head NACK code {rpay[0] if rpay else '?'} for cmd 0x{cmd:02x}")
                    if rcmd == expect:
                        return rpay
        raise HeadError(f"no reply to cmd 0x{cmd:02x}")

    def ping(self) -> tuple:
        return tuple(self._call(P.PING, expect=P.PONG))

    def caps(self) -> HeadCaps:
        return caps_from_payload(self._call(P.GET_CAPS, expect=P.CAPS))

    def grip(self, gap_mm: float, force_n: float) -> None:
        self._call(P.GRIP, bytes([max(0, min(255, int(gap_mm))), max(0, min(255, int(force_n)))]))

    def suction(self, on: bool) -> None:
        self._call(P.SUCTION, bytes([1 if on else 0]))

    def magnet(self, on: bool) -> None:
        self._call(P.MAGNET, bytes([1 if on else 0]))

    def release_all(self) -> None:
        self._call(P.RELEASE_ALL)

    def sensors(self) -> HeadSensors:
        return sensors_from_payload(self._call(P.READ_SENSORS, expect=P.SENSORS), time.monotonic())

    def close(self) -> None:
        self.ser.close()
