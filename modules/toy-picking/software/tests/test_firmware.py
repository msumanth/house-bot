"""Runs the head-controller firmware logic on a PC against a fake board."""
import sys
from pathlib import Path

import pytest

FW = Path(__file__).resolve().parents[2] / "firmware" / "head_controller"
sys.path.insert(0, str(FW))

import config as K  # noqa: E402
import head_logic as HL  # noqa: E402
import sts  # noqa: E402
from toypick import hbproto as P  # noqa: E402


class FakeServo:
    def __init__(self):
        self.torque = False
        self.limit = None
        self.goal = None
        self.pos = K.POS_CLOSED
        self.load = 0.0

    def set_torque(self, on): self.torque = on
    def set_torque_limit(self, v): self.limit = v
    def goto(self, pos): self.goal = pos; self.pos = pos
    def position(self): return self.pos
    def load_pct(self): return self.load


class FakeHW:
    def __init__(self):
        self.servo = FakeServo()
        self.p = self.v = self.m = False
        self.loop_ok = True
        self.volts = 3.0  # 4.5 V sensor * 2/3 = 0 kPa
        self.led_on = None

    def pump(self, on): self.p = on
    def valve(self, on): self.v = on
    def magnet(self, on): self.m = on
    def metal(self): return False
    def estop_ok(self): return self.loop_ok
    def led(self, on): self.led_on = on
    def vacuum_volts(self): return self.volts
    def tof_mm(self): return 42


def call(ctl, cmd, payload=b"", now=0, seq=1):
    frames = P.Decoder().feed(ctl.handle(seq, cmd, payload, now))
    assert len(frames) == 1
    return frames[0]


@pytest.fixture
def rig():
    hw = FakeHW()
    return hw, HL.HeadController(hw, 0)


def test_boots_safe(rig):
    hw, _ = rig
    assert not (hw.p or hw.v or hw.m or hw.servo.torque)


def test_ping_and_caps(rig):
    _, ctl = rig
    assert call(ctl, P.PING)[1:] == (P.PONG, bytes(K.FW_VERSION))
    seq, cmd, pay = call(ctl, P.GET_CAPS)
    assert cmd == P.CAPS and P.unpack_caps(pay)[0] == 7


def test_grip_sets_position_and_torque(rig):
    hw, ctl = rig
    assert call(ctl, P.GRIP, bytes([50, 10]))[1] == P.ACK
    assert hw.servo.torque and hw.servo.limit == HL.force_to_torque_limit(10)
    assert abs(HL.pos_to_gap(hw.servo.goal) - 50) < 0.1


def test_grip_force_over_cap_refused(rig):
    hw, ctl = rig
    seq, cmd, pay = call(ctl, P.GRIP, bytes([50, 25]))
    assert cmd == P.NACK and pay[0] == P.E_LIMIT and not hw.servo.torque


def test_gap_and_args_validated(rig):
    _, ctl = rig
    assert call(ctl, P.GRIP, bytes([200, 5]))[2][0] == P.E_BAD_ARG
    assert call(ctl, P.SUCTION, bytes([2]))[2][0] == P.E_BAD_ARG
    assert call(ctl, 0x55)[2][0] == P.E_UNKNOWN_CMD


def test_estop_makes_everything_safe_and_refuses_actuation(rig):
    hw, ctl = rig
    call(ctl, P.GRIP, bytes([40, 10]))
    call(ctl, P.SUCTION, bytes([1]))
    call(ctl, P.MAGNET, bytes([1]))
    assert hw.p and hw.v and hw.m and hw.servo.torque
    hw.loop_ok = False
    ctl.tick(10)
    assert not (hw.p or hw.v or hw.m or hw.servo.torque)
    assert call(ctl, P.SUCTION, bytes([1]), now=20)[2][0] == P.E_ESTOP
    assert call(ctl, P.RELEASE_ALL, now=30)[1] == P.ACK  # release always allowed
    flags = P.unpack_sensors(call(ctl, P.READ_SENSORS, now=40)[2])[5]
    assert flags & P.F_ESTOP


def test_heartbeat_loss_freezes_but_keeps_holding(rig):
    hw, ctl = rig
    call(ctl, P.SUCTION, bytes([1]), now=0)
    ctl.tick(K.HEARTBEAT_TIMEOUT_MS + 1)
    assert hw.p and ctl.hb_lost and hw.led_on is False
    call(ctl, P.PING, now=K.HEARTBEAT_TIMEOUT_MS + 2)
    assert not ctl.hb_lost


def test_pump_duty_limit(rig):
    hw, ctl = rig
    call(ctl, P.SUCTION, bytes([1]), now=0)
    for t in range(0, K.PUMP_MAX_ON_MS + 200, 100):
        call(ctl, P.PING, now=t)  # host keeps talking
        ctl.tick(t)
    assert not hw.p


def test_sensor_conversion(rig):
    hw, ctl = rig
    hw.volts = (0.5 + 4.0 * 0.45) * 2 / 3  # 45% of span above min -> -55 kPa
    hw.servo.pos = HL.gap_to_pos(30)
    hw.servo.load = -37.5
    gap, load, vac, tof, metal, _ = P.unpack_sensors(call(ctl, P.READ_SENSORS)[2])
    assert abs(gap - 30) < 0.2 and load == 37.5 and abs(vac + 55) < 0.2 and tof == 42


def test_force_to_torque_mapping():
    assert HL.force_to_torque_limit(20) == int(1000 * 2 * 20 * 0.012 / K.STALL_TORQUE_NM)
    assert HL.force_to_torque_limit(0) == K.TORQUE_LIMIT_MIN


def test_sts_packet_and_status_parse():
    pkt = sts.packet(1, sts.INST_READ, bytes([sts.REG_PRESENT_POSITION, 2]))
    assert pkt == bytes([0xFF, 0xFF, 1, 4, 2, 56, 2, (~(1 + 4 + 2 + 56 + 2)) & 0xFF])
    body = bytes([1, 4, 0, 0x10, 0x08])
    status = b"\xff\xff" + body + bytes([sts.checksum(body)])
    assert sts.parse_status(status, 1) == bytes([0x10, 0x08])
    assert sts.sign_mag(0x0400 | 25, 10) == -25


def test_sts_bus_drops_own_echo_and_toggles_direction():
    body = bytes([1, 4, 0, 0x10, 0x08])
    status = b"\xff\xff" + body + bytes([sts.checksum(body)])

    class Uart:
        def __init__(self): self.rx = []
        def write(self, b): self.rx.append(bytes(b) + status)  # bus echoes our bytes, then servo replies
        def read(self): return self.rx.pop(0) if self.rx else None

    class Dir:
        def __init__(self): self.log = []
        def value(self, v): self.log.append(v)

    d = Dir()
    bus = sts.STSBus(Uart(), d)
    assert bus.position(1) == 0x0810
    assert d.log == [1, 0]
