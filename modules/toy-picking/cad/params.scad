// Toy-picking head TPH-0: shared parameters (all mm).
// World frame: palm bottom face at z = 0, +z up toward the arm, fingers and
// stems hang below. Finger travel is along X; the two stems sit at y = +/-stem_y.
//
// Values marked VERIFY depend on bought parts; measure yours before printing.

$fn = 64;
clr = 0.3;                // sliding / fit clearance for PETG

// ---- gear train (rack and pinion, firmware config.py must agree)
gear_m = 1;               // module
pinion_z = 24;            // teeth -> pitch radius 12
pinion_r = gear_m * pinion_z / 2;
pressure_angle = 20;
face_w = 8;               // gear face width (z)
rack_body = 6;            // rack material behind the tooth roots
travel = 55;              // per finger, tips 0..110 mm apart

// ---- layers
palm_h = 22;              // palm block z 0..22
gear_z0 = 24;             // racks / pinion z 24..32
housing_top = 38;         // top of palm body
servo_face_z = 41;        // servo output face rests here (shim if spline is short) VERIFY

// ---- palm body footprint
body_x = 15;              // half width in X (fingers close outside this)
body_y = 26;              // half length in Y of the gear housing part
palm_y = 45;              // half length of the palm (holds stems)

// ---- servo: Feetech STS3215, shaft pointing down, body along X  VERIFY
servo_l = 45.2; servo_w = 24.7; servo_h = 35;
servo_shaft_from_end = 11.3;           // shaft axis to the near end of the body
servo_screws = [[-4, 9.5], [-4, -9.5], [-30, 9.5], [-30, -9.5]];  // M2 into servo face, VERIFY
horn_d = 21; horn_h = 3.2; horn_pcd = 14; horn_screw_d = 2.2;      // stock disc horn VERIFY

// ---- fingers (fin-ray, TPU 95A)
finger_w = 20;            // along Y
finger_root = 22;         // along X at the root
finger_len = 60;          // below the mounting tab
finger_tab = 6;           // mounting tab thickness (z)
finger_tip_in = 16;       // tip leans inward by this much, so tips meet when roots are 34 apart
finger_root_x = 17;       // inner root face at x = 17 when tips touch

// ---- carriages (end of each rack, hold the fingers)
carriage_len = finger_root;            // along X
carriage_y_lo = -9.5;                  // keeps clear of the other rack

// ---- compliant stems (gravity return), suction at -y, magnet at +y
stem_y = 34;
stem_d = 10; stem_bore = 5;
stem_len = 120;
stem_rest_tip_z = -80;    // stem tip below finger tips (-66) at rest
tip_h = 17;               // magnet pocket is 15.5 deep
cup_thread_d = 4.2;       // tap M5
magnet_d = 20.3; magnet_h = 15.5;      // P20/15 holding magnet VERIFY
metal_sensor_d = 8.3;     // LJ8A3-2 M8 barrel

// ---- wrist flange (HB-Wrist-lite, prototype)
flange_d = 50; flange_h = 5; flange_pcd = 40; flange_bolt_d = 4.0;  // M3 heat-set insert holes
flange_center_hole = 12;

// ---- palm sensors
tof_board = [13.5, 18.5, 3.5];         // VL53L0X breakout pocket (x, y, depth) VERIFY
