#!/usr/bin/env bash
# Exports every printable part to stl/ and a preview PNG to renders/.
# Needs OpenSCAD 2021+ (xvfb-run for PNGs on a headless machine).
cd "$(dirname "$0")"
mkdir -p stl renders
PARTS="palm_body pinion rack_carriage finger servo_cradle wrist_flange stem_rod stem_collar suction_tip magnet_tip"
for p in $PARTS; do
  openscad -D "part=\"$p\"" -o "stl/$p.stl" parts.scad 2>&1 | grep -iE "error|warning" || true
  echo "stl/$p.stl"
done
PNG="openscad"
command -v xvfb-run >/dev/null && PNG="xvfb-run -a openscad"
for p in $PARTS; do
  $PNG -D "part=\"$p\"" -o "renders/$p.png" --imgsize=800,600 --viewall --autocenter --colorscheme=Tomorrow parts.scad >/dev/null 2>&1
done
$PNG -o renders/assembly.png --imgsize=1400,1000 --viewall --autocenter --camera=0,0,0,60,0,35,0 --colorscheme=Tomorrow parts.scad >/dev/null 2>&1
$PNG -D explode=40 -o renders/assembly_exploded.png --imgsize=1400,1200 --viewall --autocenter --camera=0,0,0,60,0,35,0 --colorscheme=Tomorrow parts.scad >/dev/null 2>&1
for o in 0 110; do
  $PNG -D opening=$o -o renders/front_open_$o.png --imgsize=900,900 --projection=o --camera=0,-500,0,0,0,0 --viewall --colorscheme=Tomorrow parts.scad >/dev/null 2>&1
done
$PNG -D opening=110 -D stem_lift=45 -o renders/side_stems_lifted.png --imgsize=900,900 --projection=o --camera=500,0,0,0,0,0 --viewall --colorscheme=Tomorrow parts.scad >/dev/null 2>&1
echo done
