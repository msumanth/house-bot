"""Draw the head-controller schematic sheets (SVG + PNG) with schemdraw.

    pip install schemdraw matplotlib
    python make_schematics.py            # writes sheet-*.svg/png next to this file

Nets are joined by name (net labels), like a normal multi-sheet schematic.
Reference designators and nets match ../netlist.csv and ../bom.csv.
"""
from pathlib import Path

import schemdraw
import schemdraw.elements as elm
from schemdraw.util import Point

OUT = Path(__file__).resolve().parent
schemdraw.config(fontsize=11, lw=1.3)


def net(d, name, loc="right"):
    return d.add(elm.Label().label(name, loc=loc, color="#2f6fbd"))


def save(d, name, title):
    bb = d.get_bbox()
    d.add(elm.Label().at((bb.xmin, bb.ymax + 1.0)).label(title, loc="right", fontsize=13))
    d.save(str(OUT / f"{name}.svg"))
    d.save(str(OUT / f"{name}.png"), dpi=130)


def sheet_power():
    with schemdraw.Drawing(show=False) as d:
        d.add(elm.Header(rows=2, pinsright=["+12V", "GND"]).label("J1\n12 V in\n(XT30)", loc="left").anchor("pin1"))
        d.add(elm.Line().right(1))
        d.add(elm.Fuse().right().label("F1\n5 A"))
        d.add(elm.Schottky().right().label("D1 SS54\nreverse\nprotection"))
        d.add(elm.Line().right(1))
        d.add(elm.Dot())
        d.push()
        d.add(elm.Capacitor(polar=True).down().label("C1\n470 µF\n25 V", loc="bottom"))
        d.add(elm.Ground())
        d.pop()
        d.add(elm.Line().right(2))
        n12 = d.add(elm.Dot().label("V12", loc="top", color="#2f6fbd"))
        d.add(elm.Line().right(1))
        d.add(elm.Switch().right().label("K1 contact (NO)\nclosed only while the\nsafety loop is closed"))
        d.add(elm.Dot().label("V_ACT  (12 V to servo, pump,\nvalve, magnet)", loc="right", color="#2f6fbd"))
        d.add(elm.Line().at(n12.center).down(4.5))
        d.add(elm.Line().right(1.5))
        buck = d.add(elm.Ic(pins=[elm.IcPin(name="IN", side="left"), elm.IcPin(name="GND", side="bottom"),
                                  elm.IcPin(name="OUT", side="right")], size=(2.5, 1.5)).anchor("IN")
                     .label("U1 buck\nMP1584 module\n12 V → 5 V, 3 A", "top"))
        d.add(elm.Ground().at(buck.GND))
        d.add(elm.Line().at(buck.OUT).right(1))
        d.add(elm.Dot().label("V5", loc="top", color="#2f6fbd"))
        d.push()
        d.add(elm.Capacitor().down().label("C2 22 µF", loc="bottom"))
        d.add(elm.Ground())
        d.pop()
        d.add(elm.Schottky().right().label("D2 BAT54\n(so USB and\n5 V can coexist)"))
        d.add(elm.Line().right(0.5))
        net(d, "Pico VSYS (pin 39)")
        save(d, "sheet-1-power", "Sheet 1: power input, actuator rail and 5 V buck")


def driver_channel(d, gpio, rg, rp, dref, qref, load, x, flyback="SS34"):
    top = d.add(elm.Dot().at((x + 3, 4)).label("V_ACT", loc="top", color="#2f6fbd"))
    d.add(elm.Line().down(0.5))
    d.add(elm.Inductor2(loops=2).down().label(load, loc="top", ofst=0.2))
    d.add(elm.Line().down(0.5))
    drain = d.add(elm.Dot())
    d.add(elm.Line().at(drain.center).right(1.6))
    d.add(elm.Schottky().up().toy(top.center).label(f"{dref}\n{flyback}", loc="bottom"))
    d.add(elm.Line().left(1.6))
    q = d.add(elm.NFet(bulk=False).anchor("drain").at(drain.center).theta(0).reverse()
              .label(f"{qref}\nAO3400A", loc="left", ofst=(-0.2, 0.6)))
    d.add(elm.Ground().at(q.source))
    d.add(elm.Line().at(q.gate).left(0.6))
    g = d.add(elm.Dot())
    d.add(elm.Resistor().left().label(f"{rg}\n100 Ω"))
    d.add(elm.Label().label(gpio, loc="left", color="#2f6fbd"))
    d.add(elm.Resistor().at(g.center).down().label(f"{rp}\n100 kΩ", loc="bottom"))
    d.add(elm.Ground())


def sheet_drivers():
    with schemdraw.Drawing(show=False) as d:
        driver_channel(d, "GP16 PUMP", "R14", "R15", "D6", "Q1", "M1 pump\n12 V 0.5 A", 0)
        driver_channel(d, "GP17 VALVE", "R16", "R17", "D7", "Q2", "SV1 3-way\nvalve 12 V", 9)
        driver_channel(d, "GP18 MAGNET", "R18", "R19", "D8", "Q3", "EM1 magnet\n12 V 0.25 A", 18)
        save(d, "sheet-2-drivers", "Sheet 2: low-side MOSFET drivers (pump, valve, magnet), identical channels")


def sheet_servo():
    with schemdraw.Drawing(show=False) as d:
        buf = d.add(elm.Ic(pins=[elm.IcPin(name="A", side="left", slot="2/2"),
                                 elm.IcPin(name="OE", side="left", slot="1/2"),
                                 elm.IcPin(name="Y", side="right"),
                                 elm.IcPin(name="VCC", side="top"),
                                 elm.IcPin(name="GND", side="bottom")], size=(3, 2.4))
                    .label("U3 74HCT126 (1 of 4 gates)", "top", ofst=0.9))
        d.add(elm.Line().at(buf.A).left(1))
        net(d, "GP0 SERVO_TX", "left")
        d.add(elm.Line().at(buf.OE).left(1))
        net(d, "GP2 SERVO_DIR", "left")
        d.add(elm.Ground().at(buf.GND))
        d.add(elm.Line().at(buf.VCC).up(0.4))
        net(d, "V5", "top")
        d.add(elm.Resistor().at(buf.Y).right().label("R4 100 Ω"))
        data = d.add(elm.Dot().label("SERVO_DATA", loc="top", color="#2f6fbd"))
        d.push()
        d.add(elm.Resistor().up().label("R5 10 kΩ\npull-up"))
        net(d, "V5", "top")
        d.pop()
        d.push()
        d.add(elm.Resistor().down().label("R6 2.2 kΩ", loc="bottom"))
        rx = d.add(elm.Dot())
        d.add(elm.Resistor().down().label("R7 3.3 kΩ", loc="bottom"))
        d.add(elm.Ground())
        d.add(elm.Line().at(rx.center).left(1.5))
        net(d, "GP1 SERVO_RX (5 V → 3.0 V)", "left")
        d.pop()
        d.add(elm.Line().right(2))
        d.add(elm.Header(rows=3, pinsleft=["DATA", "V_ACT", "GND"]).anchor("pin1")
              .label("J3 servo\nFeetech STS3215\n12 V, ID 1", loc="right"))
        save(d, "sheet-3-servo-bus", "Sheet 3: half-duplex servo bus (RX always listens, firmware drops its own echo)")


def sheet_sensors():
    with schemdraw.Drawing(show=False) as d:
        # vacuum sensor divider
        u4 = d.add(elm.Ic(pins=[elm.IcPin(name="OUT", side="right"), elm.IcPin(name="VCC", side="top"),
                                elm.IcPin(name="GND", side="bottom")], size=(2.4, 1.8))
                   .label("U4 XGZP6847A\n-100..0 kPa\n0.5-4.5 V", "left").anchor("OUT"))
        d.add(elm.Line().at(u4.VCC).up(0.3))
        net(d, "V5", "top")
        d.add(elm.Ground().at(u4.GND))
        d.add(elm.Line().at(u4.OUT).right(0.01))
        d.add(elm.Resistor().right().label("R8 10 kΩ"))
        a = d.add(elm.Dot())
        d.push()
        d.add(elm.Resistor().down().label("R9 20 kΩ", loc="bottom"))
        d.add(elm.Ground())
        d.pop()
        d.add(elm.Line().right(3))
        d.push()
        d.add(elm.Capacitor().down().label("C3 100 nF", loc="bottom"))
        d.add(elm.Ground())
        d.pop()
        d.add(elm.Line().right(0.5))
        net(d, "GP26 ADC0 VACUUM (×2/3)")
        # metal sensor
        d.move_from(Point(a.center), dx=-4.5, dy=-4.5)
        d.add(elm.Header(rows=3, pinsright=["BRN +12", "BLK OUT", "BLU GND"]).label("J4 metal sensor\nLJ8A3-2-Z/BX\nNPN NO, 2 mm", loc="left").anchor("pin2"))
        d.add(elm.Resistor().right().label("R10 10 kΩ"))
        m = d.add(elm.Dot())
        d.push()
        d.add(elm.Zener().down().reverse().label("D4\nBZX84C3V3\nclamp", loc="bottom"))
        d.add(elm.Ground())
        d.pop()
        d.push()
        d.add(elm.Resistor().up().label("R11 10 kΩ"))
        net(d, "3V3", "top")
        d.pop()
        d.add(elm.Line().right(2))
        net(d, "GP15 METAL (LOW = steel)")
        # ToF
        d.move_from(Point(m.center), dx=-4.5, dy=-4.0)
        u5 = d.add(elm.Ic(pins=[elm.IcPin(name="SDA", side="right", slot="2/2"), elm.IcPin(name="SCL", side="right", slot="1/2"),
                                elm.IcPin(name="VIN", side="top"), elm.IcPin(name="GND", side="bottom")], size=(2.4, 2))
                   .label("U5 VL53L0X\nToF breakout\n(has pull-ups)", "left").anchor("SDA"))
        d.add(elm.Line().at(u5.SDA).right(2.5))
        net(d, "GP4 I2C0 SDA")
        d.add(elm.Line().at(u5.SCL).right(2.5))
        net(d, "GP5 I2C0 SCL")
        d.add(elm.Line().at(u5.VIN).up(0.3))
        net(d, "3V3", "top")
        d.add(elm.Ground().at(u5.GND))
        save(d, "sheet-4-sensors", "Sheet 4: vacuum sensor, palm metal sensor, palm time-of-flight")


def sheet_safety():
    with schemdraw.Drawing(show=False) as d:
        d.add(elm.Label().label("ESTOP_LOOP+ (12 V from\nHB-Wrist safety loop)", loc="left", color="#2f6fbd"))
        p = d.add(elm.Dot())
        d.push()
        d.add(elm.Inductor2(loops=2).right().label("K1 coil\n12 V relay\n(SRD-12VDC)", loc="bottom"))
        c = d.add(elm.Dot())
        d.add(elm.Line().right(1))
        d.add(elm.Label().label("ESTOP_LOOP−", loc="right", color="#2f6fbd"))
        d.pop()
        d.add(elm.Line().up(1.5))
        d.add(elm.Diode().right().reverse().tox(c.center).label("D5 1N4148 flyback"))
        d.add(elm.Line().down(1.5))
        # opto in parallel
        d.add(elm.Line().at(p.center).down(2.6))
        d.add(elm.Resistor().right().label("R12 2.2 kΩ"))
        opto = d.add(elm.Optocoupler().anchor("anode").label("U6 PC817", "top"))
        d.add(elm.Line().at(opto.cathode).down(0.8))
        d.add(elm.Line().left(1.2))
        net(d, "ESTOP_LOOP−", "left")
        d.add(elm.Line().at(opto.collector).right(1.5))
        col = d.add(elm.Dot())
        d.push()
        d.add(elm.Resistor().up().label("R13 10 kΩ"))
        net(d, "3V3", "top")
        d.pop()
        d.add(elm.Line().right(1))
        net(d, "GP19 ESTOP_OK (LOW = loop closed)")
        d.add(elm.Line().at(opto.emitter).down(0.5))
        d.add(elm.Ground())
        save(d, "sheet-5-safety", "Sheet 5: safety loop. Relay K1 cuts V_ACT in hardware; opto tells firmware")


if __name__ == "__main__":
    for f in (sheet_power, sheet_drivers, sheet_servo, sheet_sensors, sheet_safety):
        f()
        print("wrote", f.__name__)
