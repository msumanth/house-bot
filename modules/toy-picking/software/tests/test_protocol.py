from pathlib import Path

import pytest

from toypick import hbproto as P
from toypick.head import caps_from_payload, sensors_from_payload
from toypick.models import Mode

FIRMWARE_COPY = Path(__file__).resolve().parents[2] / "firmware" / "head_controller" / "hbproto.py"


def test_crc8_known_vector():
    assert P.crc8(b"123456789") == 0xF4  # CRC-8/SMBUS check value


def test_roundtrip_and_resync_after_noise():
    d = P.Decoder()
    frame = P.encode(7, P.GRIP, bytes([40, 8]))
    out = d.feed(b"\x00\x13garbage" + frame + frame)
    assert out == [(7, P.GRIP, bytes([40, 8]))] * 2


def test_bad_crc_is_dropped():
    d = P.Decoder()
    bad = bytearray(P.encode(1, P.PING))
    bad[-1] ^= 0xFF
    assert d.feed(bytes(bad)) == [] and d.errors == 1
    assert d.feed(P.encode(2, P.PING)) == [(2, P.PING, b"")]


def test_split_delivery():
    d = P.Decoder()
    f = P.encode(3, P.READ_SENSORS)
    assert d.feed(f[:2]) == [] and d.feed(f[2:]) == [(3, P.READ_SENSORS, b"")]


def test_payload_limit():
    with pytest.raises(ValueError):
        P.encode(1, P.GRIP, bytes(33))


def test_caps_and_sensors_payloads():
    caps = caps_from_payload(P.pack_caps(P.M_GRIP | P.M_SUCTION, 110, 20, 600, 0))
    assert caps.modes == {Mode.GRIP, Mode.SUCTION, Mode.COMBINED}
    s = sensors_from_payload(P.pack_sensors(42.5, 37.1, -55.3, 12, True, P.F_PUMP_ON), 1.0)
    assert (s.finger_gap_mm, s.finger_load_pct, s.vacuum_kpa, s.tof_mm, s.metal) == (42.5, 37.1, -55.3, 12.0, True)


def test_firmware_uses_identical_protocol_file():
    assert FIRMWARE_COPY.read_bytes() == (Path(P.__file__)).read_bytes()
