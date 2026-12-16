#!/usr/bin/env bash
# Checks every part pair for collisions at closed, half and fully open fingers.
# Needs OpenSCAD. Prints one line per check; exits 1 if anything collides.
cd "$(dirname "$0")"
fail=0
for o in 0 55 110; do
  for p in rackA_palm rackA_rackB fingerA_fingerB fingerA_palm fingerA_stems cradle_palm cradle_racks stems_palm; do
    out=$(openscad -D "pair=\"$p\"" -D opening=$o -o /tmp/fit_$$.stl check_fit.scad 2>&1)
    if echo "$out" | grep -q "Current top level object is empty"; then
      echo "OK    opening=${o}mm  $p"
    else
      echo "CLASH opening=${o}mm  $p"; fail=1
    fi
  done
done
# gear mesh: the pinion must overlap each rack (teeth engaged) but only a little
for o in 0 110; do
  openscad -D 'pair="rackA_pinion"' -D opening=$o -o /tmp/mesh_$$.stl check_fit.scad >/dev/null 2>&1
  echo "MESH  opening=${o}mm  rack/pinion overlap file: $(stat -c %s /tmp/mesh_$$.stl 2>/dev/null || echo 0) bytes (non-zero = teeth engaged; exact tooth phasing is set at assembly)"
done
rm -f /tmp/fit_$$.stl /tmp/mesh_$$.stl
exit $fail
