// Toy-picking head TPH-0: every printed part.
//
//   openscad -D 'part="palm_body"' -o stl/palm_body.stl parts.scad
//
// part = "assembly" shows everything in place (opening = finger tip gap, stem_lift
// = how far the stems are pushed up). Any other value exports that one part in
// its print orientation. See export.sh for the full list.
include <params.scad>
use <gears.scad>

part = "assembly";
opening = 60;
stem_lift = 0;
explode = 0;

// ---------------------------------------------------------------- derived
rack_n = 33;                                   // teeth -> 103.7 mm of rack
rack_len = rack_n * PI * gear_m;
rack_y0 = pinion_r;                            // pitch line of rack A at y = +12
rack_y1 = pinion_r + 1.25 * gear_m + rack_body;
carriage_x0 = finger_root_x;                   // inner face when tips touch
carriage_x1 = finger_root_x + carriage_len;
ch_y0 = rack_y0 - gear_m - clr; ch_y1 = rack_y1 + clr;
ch_z0 = gear_z0 - clr; ch_z1 = gear_z0 + face_w + clr;
hub_d = 25; hub_top = servo_face_z - 1;
pocket_r = pinion_r + gear_m + 0.8;
cradle_x0 = servo_shaft_from_end - servo_l - clr - 3;   // -37.2
cradle_x1 = servo_shaft_from_end + clr + 3;
cradle_y = servo_w / 2 + clr + 3;
cradle_top = servo_face_z + servo_h;
post_xy = [[cradle_x0 - 3, cradle_y + 3], [cradle_x0 - 3, -cradle_y - 3],
           [cradle_x1 + 3, cradle_y + 3], [cradle_x1 + 3, -cradle_y - 3]];
mount_xy = [[10, 22.5], [10, -22.5], [-10, 22.5], [-10, -22.5]];
rod_bottom = stem_rest_tip_z + tip_h - 8;

// ================================================================= palm body
module palm_body() {
    difference() {
        union() {
            translate([-body_x, -palm_y, 0]) cube([2 * body_x, 2 * palm_y, palm_h]);
            translate([-body_x, -body_y, palm_h - 0.01]) cube([2 * body_x, 2 * body_y, housing_top - palm_h]);
            for (s = [-1, 1]) translate([-10, s > 0 ? body_y - 0.01 : -stem_y - 7, palm_h - 0.01])
                cube([20, stem_y + 7 - body_y + 0.01, housing_top - palm_h]);
        }
        // rack channels (A at +y, B at -y)
        for (s = [-1, 1]) translate([-50, s > 0 ? ch_y0 : -ch_y1, ch_z0]) cube([100, ch_y1 - ch_y0, ch_z1 - ch_z0]);
        // pinion pocket, open to the servo above
        translate([0, 0, ch_z0]) cylinder(r = pocket_r, h = 50);
        // stem guides, full height
        for (s = [-1, 1]) translate([0, s * stem_y, -1]) cylinder(d = stem_d + 2 * clr + 0.3, h = 60);
        // palm ToF pocket and wire groove
        translate([-tof_board[0] / 2, -tof_board[1] / 2, -0.01]) cube(tof_board + [0, 0, 0.01]);
        translate([7, -palm_y - 1, -0.01]) cube([5, palm_y + 1, 3]);
        // M3 heat-set inserts for the servo cradle
        for (p = mount_xy) translate([p[0], p[1], housing_top - 5]) cylinder(d = 4.0, h = 6);
    }
}

// ================================================================= pinion
module pinion() {
    difference() {
        union() {
            translate([0, 0, gear_z0]) linear_extrude(face_w) spur_gear_2d(gear_m, pinion_z, pressure_angle);
            translate([0, 0, gear_z0 + face_w - 0.01]) cylinder(d = hub_d, h = hub_top - gear_z0 - face_w);
        }
        translate([0, 0, hub_top - horn_h]) cylinder(d = horn_d + 0.4, h = 10);
        translate([0, 0, 0]) cylinder(d = 6, h = 60);
        for (a = [45:90:315]) rotate(a) translate([horn_pcd / 2, 0, 0]) cylinder(d = horn_screw_d, h = 60);
    }
}

// ================================================================= rack + carriage (A side; B is this rotated 180 deg)
module rack_carriage(shift = 0) {
    translate([shift, 0, 0]) difference() {
        union() {
            // rack: teeth face -y toward the pinion, pitch line at y = pinion_r
            translate([carriage_x1 - rack_len, rack_y0, gear_z0])
                linear_extrude(face_w) rack_2d(gear_m, rack_n, pressure_angle, rack_body);
            // carriage block hanging down beside the palm
            translate([carriage_x0, carriage_y_lo, 0]) cube([carriage_len, rack_y1 - carriage_y_lo, gear_z0 + face_w]);
        }
        // finger tongue slot and cross pin
        translate([carriage_x0 + 5 - clr, -3 - clr, -0.01]) cube([12 + 2 * clr, 6 + 2 * clr, 10.3]);
        translate([carriage_x0 + 11, -20, 5]) rotate([-90, 0, 0]) cylinder(d = 3.4, h = 50);
        // lighten
        translate([carriage_x0 + 4, 8, 12]) cube([carriage_len - 8, 8, 10]);
    }
}

// ================================================================= fin-ray finger (A side), TPU
module finger_2d() {
    wall = 1.6;
    P = [[carriage_x0, -finger_tab], [carriage_x1, -finger_tab],
         [carriage_x0 - finger_tip_in + 1, -finger_tab - finger_len]];
    difference() {
        polygon(P);
        offset(delta = -wall) polygon(P);
    }
    intersection() {
        polygon(P);
        for (z = [-14, -24, -34, -44, -53]) translate([0, z]) rotate(-8) translate([-10, 0]) square([60, 1.2]);
    }
    translate([carriage_x0, -finger_tab]) square([finger_root, finger_tab]);
}

module finger(shift = 0) {
    translate([shift, 0, 0]) {
        rotate([90, 0, 0]) translate([0, 0, -finger_w / 2]) linear_extrude(finger_w) finger_2d();
        // tongue into the carriage slot
        difference() {
            translate([carriage_x0 + 5, -3, -0.01]) cube([12, 6, 10]);
            translate([carriage_x0 + 11, -5, 5]) rotate([-90, 0, 0]) cylinder(d = 3.4, h = 10);
        }
    }
}

// ================================================================= servo cradle
module servo_cradle() {
    difference() {
        union() {
            translate([-20, -body_y, housing_top]) cube([40, 2 * body_y, servo_face_z - housing_top]);
            translate([cradle_x0, -cradle_y, housing_top]) cube([cradle_x1 - cradle_x0, 2 * cradle_y, cradle_top - housing_top]);
            for (p = post_xy) translate([p[0], p[1], housing_top]) cylinder(d = 8, h = cradle_top - housing_top);
            hull() for (p = post_xy) translate([p[0], p[1], housing_top]) cylinder(d = 8, h = 3);
        }
        // servo pocket
        translate([servo_shaft_from_end - servo_l - clr, -servo_w / 2 - clr, servo_face_z])
            cube([servo_l + 2 * clr, servo_w + 2 * clr, servo_h + 1]);
        // pinion hub clearance
        translate([0, 0, housing_top - 1]) cylinder(r = pocket_r, h = servo_face_z - housing_top + 1.01);
        // servo screws (M2) from below, with head counterbore
        for (p = servo_screws) translate([p[0], p[1], housing_top - 1]) {
            cylinder(d = 2.4, h = 10);
            cylinder(d = 4.2, h = 1 + 1.6);
        }
        // M3 screws down into the palm body inserts
        for (p = mount_xy) translate([p[0], p[1], housing_top - 1]) {
            cylinder(d = 3.4, h = 10);
            translate([0, 0, 4]) cylinder(d = 6.2, h = 10);
        }
        // inserts on the posts for the wrist flange
        for (p = post_xy) translate([p[0], p[1], cradle_top - 6]) cylinder(d = 4.0, h = 7);
        // cable exit
        translate([cradle_x0 - 1, -6, servo_face_z + 2]) cube([5, 12, 12]);
    }
}

// ================================================================= wrist flange (HB-Wrist-lite)
module wrist_flange() {
    rise = 12;
    difference() {
        hull() {
            for (p = post_xy) translate([p[0], p[1], cradle_top]) cylinder(d = 8, h = 3);
            translate([0, 0, cradle_top + rise]) cylinder(d = flange_d, h = flange_h);
        }
        for (p = post_xy) translate([p[0], p[1], cradle_top - 1]) {
            cylinder(d = 3.4, h = 50);
            translate([0, 0, 4]) cylinder(d = 6.4, h = 50);
        }
        for (a = [45:90:315]) rotate(a) translate([flange_pcd / 2, 0, cradle_top + rise + flange_h - 8])
            cylinder(d = flange_bolt_d, h = 9);
        translate([0, 0, cradle_top - 1]) cylinder(d = flange_center_hole, h = 50);
        // locating dowel hole so the head only mounts one way
        translate([0, flange_pcd / 2 - 6, cradle_top + rise + flange_h - 6]) cylinder(d = 3.1, h = 7);
        // hollow to save plastic, keeps 3 mm walls
        translate([cradle_x0 + 4, -cradle_y + 1, cradle_top - 0.01]) cube([cradle_x1 - cradle_x0 - 8, 2 * cradle_y - 2, 6]);
    }
}

// ================================================================= stems
module stem_rod(lift = 0) {
    translate([0, 0, rod_bottom + lift]) difference() {
        union() {
            cylinder(d = stem_d, h = stem_len);
            translate([0, 0, stem_len - 0.01]) cylinder(d = 6.5, h = 10);   // hose nipple (5 mm ID tube)
        }
        translate([0, 0, -1]) cylinder(d = stem_bore, h = stem_len + 2);
        translate([0, 0, stem_len - 1]) cylinder(d = 3, h = 20);
    }
}

module stem_collar() {
    difference() {
        cylinder(d = 18, h = 6);
        translate([0, 0, -1]) cylinder(d = stem_d + 0.4, h = 8);
        translate([0, 0, 3]) rotate([0, 90, 0]) cylinder(d = 2.5, h = 10);   // M3 set screw, tap or thread-form
    }
}

module suction_tip() {
    difference() {
        cylinder(d = 18, h = tip_h);
        translate([0, 0, tip_h - 8]) cylinder(d = stem_d + 0.2, h = 9);
        translate([0, 0, -1]) cylinder(d = 3.5, h = tip_h);
        translate([0, 0, -0.01]) cylinder(d = cup_thread_d, h = 7);
    }
}

module magnet_tip() {
    // magnet outboard (+17), metal sensor inboard (-12), stem socket at 0
    difference() {
        translate([-13, -21, 0]) cube([26, 51, tip_h]);
        translate([0, 0, tip_h - 8]) cylinder(d = stem_d + 0.2, h = 9);
        translate([0, 17, -0.01]) cylinder(d = magnet_d, h = magnet_h);
        translate([0, 17, 0]) cylinder(d = 3.4, h = 30);
        translate([0, -12, -1]) cylinder(d = metal_sensor_d, h = 30);
        translate([0, -12, tip_h - 4]) cylinder(d = 15.5, h = 10, $fn = 6);  // M8 nut
    }
}

// ================================================================= assembly
module assembly() {
    s = opening / 2;
    color("#d9dee5") palm_body();
    color("#7b8794") pinion();
    color("#2f6fbd") { rack_carriage(s); rotate(180) rack_carriage(s); }
    color("#2a9d8f") { finger(s); rotate(180) finger(s); }
    color("#c9ced6") translate([0, 0, explode]) servo_cradle();
    color("#3e4c59") translate([0, 0, 2 * explode]) wrist_flange();
    // servo (bought part, shown as a block)
    color("#1f2933", 0.8) translate([servo_shaft_from_end - servo_l, -servo_w / 2, servo_face_z + explode])
        cube([servo_l, servo_w, servo_h]);
    for (sgn = [-1, 1]) translate([0, sgn * stem_y, 0]) {
        color("#e4e7eb") stem_rod(stem_lift);
        color("#9aa5b1") translate([0, 0, housing_top + stem_lift]) stem_collar();
    }
    color("#c2410c") translate([0, stem_y, stem_rest_tip_z + stem_lift]) magnet_tip();
    color("#7c3aed") translate([0, -stem_y, stem_rest_tip_z + stem_lift]) suction_tip();
    // bought: bellows cup, magnet, sensor shown simply
    color("#1f2933") translate([0, -stem_y, stem_rest_tip_z + stem_lift - 12]) cylinder(d1 = 30, d2 = 14, h = 12);
}

// ================================================================= print layouts
module print_part(p) {
    if (p == "palm_body") palm_body();
    else if (p == "pinion") translate([0, 0, -gear_z0]) pinion();
    else if (p == "rack_carriage") rotate([-90, 0, 0]) translate([0, -rack_y1, 0]) rack_carriage();
    else if (p == "finger") rotate([90, 0, 0]) translate([0, finger_w / 2, 0]) finger();
    else if (p == "servo_cradle") translate([0, 0, -housing_top]) servo_cradle();
    else if (p == "wrist_flange") translate([0, 0, -cradle_top]) wrist_flange();
    else if (p == "stem_rod") translate([0, 0, -rod_bottom]) stem_rod();
    else if (p == "stem_collar") stem_collar();
    else if (p == "suction_tip") suction_tip();
    else if (p == "magnet_tip") magnet_tip();
}

if (part == "assembly") assembly();
else print_part(part);
