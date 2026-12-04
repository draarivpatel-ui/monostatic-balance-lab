// MonostaticBalanceLab parametric inspection reference.
// Authoritative watertight STL generation and validation: generate_monostatic.py.
// This OpenSCAD file is an inspection reference only, not the validated mesh writer.

R = 48.0;
EPS = 1.2;
H = R + EPS;
REQ = R - EPS;
LOWER_SPLIT = 20.0;
CROWN_SPLIT = 24.0;
RING_IN = 40.0;
RING_OUT = 43.0;
RING_T = 3.0;
RECESS_IN = 39.65;
RECESS_OUT = 43.35;
RECESS_D = 1.65;
PLUG_R = 21.65;
PLUG_T = 4.0;

function oval_x(alpha) = (R + EPS*cos(2*alpha))*sin(alpha) + (-2*EPS*sin(2*alpha))*cos(alpha);
function oval_z(alpha) = -(R + EPS*cos(2*alpha))*cos(alpha) + (-2*EPS*sin(2*alpha))*sin(alpha) + H;

module lower_outer_reference() {
  pts = [for (i = [0:48]) let(a=90*i/48) [oval_x(a), oval_z(a)]];
  color([0.15,0.55,0.82]) rotate_extrude($fn=96) polygon(points=concat([[0,0]], pts, [[0,H]]));
}

module cavity_reference() {
  color([0.95,0.85,0.25]) rotate_extrude($fn=96)
    polygon(points=[[0,2.4],[14,20],[22,28],[22,H],[0,H]]);
}


module lower_alignment_recess_reference() {
  rotate_extrude($fn=96)
    polygon(points=[[RECESS_IN,H-RECESS_D],[RECESS_OUT,H-RECESS_D],[RECESS_OUT,H],[RECESS_IN,H]]);
}

module lower_reference() {
  difference() {
    lower_outer_reference();
    cavity_reference();
    lower_alignment_recess_reference();
  }
}

module crown_skirt_reference() {
  color([0.88,0.42,0.18]) rotate_extrude($fn=96)
    polygon(points=[
      [48,0],[46.8,5],[43.5,12],[37.5,20],[34.5,24],
      [31,24],[34.2,20],[40.2,12],[40.8,6],[36,0]
    ]);
}

module crown_cap_reference() {
  color([0.95,0.52,0.20]) rotate_extrude($fn=96)
    polygon(points=[[0,CROWN_SPLIT],[34.5,CROWN_SPLIT],[28,28],[16,34],[6,38],[4,40],[0,40]]);
}

module alignment_ring_reference() {
  color([0.35,0.95,0.45]) translate([0,0,H-RING_T/2])
    difference() {
      cylinder(h=RING_T, r=RING_OUT, center=true, $fn=96);
      cylinder(h=RING_T+0.02, r=RING_IN, center=true, $fn=96);
    }
}

module plug_reference() {
  color([0.5,0.35,0.95]) translate([0,0,H-PLUG_T]) cylinder(h=PLUG_T, r=PLUG_R, $fn=96);
}

module cradle_reference() {
  color([0.45,0.45,0.50]) difference() {
    cylinder(h=12, r=55, $fn=128);
    translate([0,0,4]) scale([1,1,8/51/51]) sphere(r=51, $fn=128);
  }
}

// Assembly-orientation inspection layout.  The printable STLs are split and
// oriented separately by the Python writer.
lower_reference();
translate([0,0,H]) crown_skirt_reference();
translate([0,0,H]) crown_cap_reference();
alignment_ring_reference();
plug_reference();
// translate([130,0,0]) cradle_reference();

// Honesty note: this is a ballasted self-righting CAD design inspection, not
// a homogeneous Gömböc proof and not evidence of a physical print.  The exact
// planar support-function model also does not model impact with crown ribs,
// friction, plastic tolerances, adhesive, potting, or non-planar contact.
