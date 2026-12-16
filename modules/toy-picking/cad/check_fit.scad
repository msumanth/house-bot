// Interference check: renders the intersection of two parts in their assembled
// pose. An empty result means no collision. Run by check_fit.sh.
include <params.scad>
use <parts.scad>

pair = "rackA_palm";
opening = 0;
stem_lift = 0;
s = opening / 2;

module A() {
    if (pair == "rackA_palm" || pair == "rackA_rackB" || pair == "rackA_pinion") rack_carriage(s);
    if (pair == "fingerA_fingerB" || pair == "fingerA_stems" || pair == "fingerA_palm") finger(s);
    if (pair == "cradle_palm" || pair == "cradle_pinion" || pair == "cradle_racks") servo_cradle();
    if (pair == "stems_palm") for (g = [-1, 1]) translate([0, g * stem_y, 0]) stem_rod(stem_lift);
}
module B() {
    if (pair == "rackA_palm" || pair == "fingerA_palm" || pair == "cradle_palm" || pair == "stems_palm") palm_body();
    if (pair == "rackA_rackB") rotate(180) rack_carriage(s);
    if (pair == "rackA_pinion" || pair == "cradle_pinion") pinion();
    if (pair == "fingerA_fingerB") rotate(180) finger(s);
    if (pair == "cradle_racks") { rack_carriage(s); rotate(180) rack_carriage(s); }
    if (pair == "fingerA_stems") {
        translate([0, stem_y, stem_rest_tip_z + stem_lift]) magnet_tip();
        translate([0, -stem_y, stem_rest_tip_z + stem_lift]) suction_tip();
        for (g = [-1, 1]) translate([0, g * stem_y, 0]) stem_rod(stem_lift);
    }
}
intersection() { A(); B(); }
