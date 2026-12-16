# 3D-printable parts

All parts are parametric OpenSCAD in [cad/](../cad/). [params.scad](../cad/params.scad) holds every dimension; change it and run `./export.sh` to regenerate the STLs and renders. Values marked VERIFY there depend on parts you buy (servo, horn, magnet, ToF board). Measure yours first.

![Exploded](../cad/renders/assembly_exploded.png)

| Closed (tips touching) | Open (110 mm) | Stems pushed up 45 mm |
| --- | --- | --- |
| ![](../cad/renders/front_open_0.png) | ![](../cad/renders/front_open_110.png) | ![](../cad/renders/side_stems_lifted.png) |

## Parts to print

| STL | Qty | Material | Orientation (as exported) | Notes |
| --- | --- | --- | --- | --- |
| [palm_body](../cad/stl/palm_body.stl) | 1 | PETG | Palm face down | Rack channels bridge 8.9 mm; no supports |
| [rack_carriage](../cad/stl/rack_carriage.stl) | 2 | PETG | Rack back on the bed, teeth up | Same part both sides; the second is turned 180° |
| [pinion](../cad/stl/pinion.stl) | 1 | PETG | Teeth down | Module 1, 24 teeth; 100% infill |
| [finger](../cad/stl/finger.stl) | 2 | **TPU 95A** | Side on the bed | 2 walls, 0% infill so the ribs flex |
| [servo_cradle](../cad/stl/servo_cradle.stl) | 1 | PETG | Base down | Servo drops in from the top |
| [wrist_flange](../cad/stl/wrist_flange.stl) | 1 | PETG | Small plate down | 45° transition, no supports |
| [stem_rod](../cad/stl/stem_rod.stl) | 2 | PETG | Upright, with a brim | Or use 10 mm OD tube |
| [stem_collar](../cad/stl/stem_collar.stl) | 2 | PETG | Flat | M3 set screw |
| [suction_tip](../cad/stl/suction_tip.stl) | 1 | PETG | Flat | Tap the 4.2 mm hole M5 for the cup |
| [magnet_tip](../cad/stl/magnet_tip.stl) | 1 | PETG | Flat | Hex pocket takes the M8 sensor nut |

About 136 g of filament in total ([report](../evidence/cad_stl_report.md)). Print settings: 0.2 mm layers, 4 walls, 30% gyroid for PETG.

## Hardware

- M3 heat-set inserts × 8 (palm body 4, cradle posts 4) and the arm's 4 on the flange
- M3 × 10 × 8, M3 × 30 + nut × 2 (finger cross-pins), M3 set screws × 2
- M2 × 6 × 4 (servo to cradle) and M2 × 6 × 4 (horn to pinion)
- 3 mm dowel pin × 1 (flange keying)
- PTFE dry lube or grease for the rack channels

## Assembly

1. Press heat-set inserts into the palm body top and the cradle posts.
2. Fit the VL53L0X board in the palm pocket, cable along the groove.
3. Screw the stock disc horn to the pinion (4 × M2).
4. Centre the servo (position 2048), drop it into the cradle and screw it from below (4 × M2).
5. Slide both rack carriages into the channels from opposite ends. Push them together until the fingers would touch, then lower the cradle so the pinion meshes, and screw the cradle down (4 × M3). Read the servo position: that is `POS_CLOSED` in `firmware/head_controller/config.py`.
6. Push each finger tongue into its carriage slot and fit the M3 × 30 cross-pin.
7. Slide the stems up through the palm and towers, fit collars on top, and glue on the tips. The suction stem gets the bellows cup and hose; the magnet stem gets the magnet (M3 from the top) and the M8 sensor with its nut. Zip-tie the magnet and sensor wires along the stem with a slack loop for the 65 mm stroke.
8. Bolt the wrist flange onto the posts (4 × M3).

## Checks

- [check_fit.sh](../cad/check_fit.sh) intersects every pair of moving parts at 0, 55 and 110 mm opening. All 24 checks pass: [result](../evidence/cad_fit_check.txt). The check does catch real clashes; at −10 mm opening it reports the fingers colliding.
- Gear tooth phasing between the racks and the pinion is set at assembly (step 5), not in the model.
