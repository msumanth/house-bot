"""Consistency checks between the netlist, BOM and firmware pin map."""
import csv
import re
import sys
from pathlib import Path

HW = Path(__file__).resolve().parents[2] / "hardware"
FW = Path(__file__).resolve().parents[2] / "firmware" / "head_controller"


def bom_refs():
    refs = set()
    for row in csv.DictReader(open(HW / "bom.csv", encoding="utf-8")):
        for part in re.split(r"[ ,]+", row["ref"]):
            m = re.fullmatch(r"([A-Z]+)(\d+)-[A-Z]*(\d+)", part)
            if m:
                refs |= {f"{m[1]}{i}" for i in range(int(m[2]), int(m[3]) + 1)}
            elif part:
                refs.add(part)
    return refs


def test_every_netlist_ref_is_in_bom():
    refs = {row["ref"] for row in csv.DictReader(open(HW / "netlist.csv", encoding="utf-8"))}
    missing = refs - bom_refs()
    assert not missing, f"in netlist but not BOM: {sorted(missing)}"


def test_no_single_pin_nets():
    nets = {}
    for row in csv.DictReader(open(HW / "netlist.csv", encoding="utf-8")):
        nets.setdefault(row["net"], []).append(row["ref"])
    lonely = {n: r for n, r in nets.items() if len(r) < 2}
    assert not lonely, lonely


def test_firmware_pins_match_netlist():
    sys.path.insert(0, str(FW))
    import config as K
    gp = {}
    for row in csv.DictReader(open(HW / "netlist.csv", encoding="utf-8")):
        m = re.search(r"GP(\d+)", row["pin"]) if row["ref"] == "A1" else None
        if m:
            gp[row["net"]] = int(m[1])
    assert gp["SERVO_TX"] == K.PIN_SERVO_TX
    assert gp["SERVO_RX"] == K.PIN_SERVO_RX
    assert gp["SERVO_DIR"] == K.PIN_SERVO_DIR
    assert gp["I2C_SDA"] == K.PIN_I2C_SDA and gp["I2C_SCL"] == K.PIN_I2C_SCL
    assert gp["METAL"] == K.PIN_METAL
    assert gp["PUMP_G"] == K.PIN_PUMP and gp["VALVE_G"] == K.PIN_VALVE and gp["MAGNET_G"] == K.PIN_MAGNET
    assert gp["ESTOP_OK"] == K.PIN_ESTOP_OK
    assert gp["VACUUM"] == 26 + K.ADC_VACUUM
