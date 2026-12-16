"""Bounding box, volume and rough print mass for every STL in stl/ (ASCII STL)."""
import sys
from pathlib import Path

DENSITY = {"finger": 1.21}  # TPU; everything else PETG
PETG = 1.27
INFILL_FACTOR = 0.45        # ~3 walls + 20% infill, rough
QTY = {"rack_carriage": 2, "finger": 2, "stem_rod": 2, "stem_collar": 2}


def read_tris(path):
    tris, cur = [], []
    for line in open(path):
        t = line.split()
        if t and t[0] == "vertex":
            cur.append(tuple(map(float, t[1:4])))
            if len(cur) == 3:
                tris.append(cur)
                cur = []
    return tris


def volume(tris):
    v = 0.0
    for a, b, c in tris:
        v += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
              + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
    return abs(v)


def main(folder):
    rows = []
    total = 0.0
    print("| Part | Qty | Size x × y × z (mm) | Min z | Solid volume (cm³) | Est. mass each (g) |")
    print("| --- | --- | --- | --- | --- | --- |")
    for f in sorted(Path(folder).glob("*.stl")):
        tris = read_tris(f)
        pts = [p for t in tris for p in t]
        lo = [min(p[i] for p in pts) for i in range(3)]
        hi = [max(p[i] for p in pts) for i in range(3)]
        vol = volume(tris) / 1000
        mass = vol * DENSITY.get(f.stem, PETG) * INFILL_FACTOR
        q = QTY.get(f.stem, 1)
        total += mass * q
        size = " × ".join(f"{hi[i] - lo[i]:.1f}" for i in range(3))
        print(f"| {f.stem} | {q} | {size} | {lo[2]:.2f} | {vol:.1f} | {mass:.0f} |")
    print(f"\nTotal printed mass, all copies: about {total:.0f} g")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stl")
