// Involute spur gear and matching rack (2D profiles), no external libraries.
include <params.scad>

function inv_pt(rb, t) = rb * [cos(t * 180 / PI) + t * sin(t * 180 / PI),
                                sin(t * 180 / PI) - t * cos(t * 180 / PI)];
function rot2(p, a) = [p[0] * cos(a) - p[1] * sin(a), p[0] * sin(a) + p[1] * cos(a)];

// One tooth as a polygon around +x, for a gear of z teeth, module m.
module gear_tooth_2d(m, z, pa) {
    rp = m * z / 2;
    rb = rp * cos(pa);
    ra = rp + m;
    rf = rp - 1.25 * m;
    tmax = sqrt(ra * ra / (rb * rb) - 1);
    // angle of involute at pitch circle
    tp = sqrt(rp * rp / (rb * rb) - 1);
    ap = atan2(inv_pt(rb, tp)[1], inv_pt(rb, tp)[0]);
    half = 90 / z + ap;           // half tooth angle at the base so tooth is 180/z wide at pitch
    n = 10;
    flank = [for (i = [0:n]) rot2(inv_pt(rb, tmax * i / n), -half)];
    mirror_flank = [for (i = [n:-1:0]) let(p = rot2(inv_pt(rb, tmax * i / n), -half)) [p[0], -p[1]]];
    polygon(concat([[0, 0], [rf * cos(-half - 5), rf * sin(-half - 5)]], flank, mirror_flank,
                   [[rf * cos(half + 5), rf * sin(half + 5)]]));
}

module spur_gear_2d(m, z, pa) {
    rf = m * z / 2 - 1.25 * m;
    union() {
        circle(r = rf);
        for (i = [0:z - 1]) rotate(i * 360 / z) gear_tooth_2d(m, z, pa);
    }
}

// Rack along +x starting at x = 0, pitch line at y = 0, teeth pointing -y.
module rack_2d(m, n_teeth, pa, body) {
    p = PI * m;
    a = m; d = 1.25 * m;
    t = tan(pa);
    union() {
        translate([0, d - 0.01]) square([n_teeth * p, body]);
        for (i = [0:n_teeth - 1]) let(c = i * p + p / 2)
            polygon([[c - (p / 4 + d * t), d], [c - (p / 4 - a * t), -a],
                     [c + (p / 4 - a * t), -a], [c + (p / 4 + d * t), d]]);
    }
}
