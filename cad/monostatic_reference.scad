// MonostaticBalanceLab — parametric OpenSCAD inspection reference.
// Authoritative watertight STL generation and validation: generate_monostatic.py.
// This file is a readability/reference model, not the validated mesh writer.
// Units: millimetres.

R = 48.0;                 // nominal support radius
EPS = 1.2;                // support-function modulation; positive GM needs a>4*EPS
H = R + EPS;              // lower equator height
REQ = R - EPS;            // lower equator radius
CAV_R = 28.0;
CAV_WALL_Z = 18.0;
CAV_APEX_Z = 8.0;
PIN_R = 39.8;
PIN_COUNT = 3;
SOCKET_ENTRY_R = 3.55;
SOCKET_GROOVE_R = 4.10;
SOCKET_BOTTOM_R = 3.40;
SOCKET_DEPTH = 4.80;
CROWN_H = 40.0;
CRADLE_R = 55.0;
CRADLE_H = 12.0;
CRADLE_CENTER_H = 4.0;
FN = 128;

function h(a) = R + EPS*cos(2*a);
function hp(a) = -2*EPS*sin(2*a);  // derivative is with respect to the radian angle; sin() itself takes degrees here
function bx(a) = h(a)*sin(a) + hp(a)*cos(a);
function bz(a) = H - h(a)*cos(a) + hp(a)*sin(a);

module lower_reference_shell() {
  // Revolved half-cross-section: support oval, flat annulus, cylindrical
  // ballast cavity, conical cavity floor, then the central bottom plug.
  rotate_extrude($fn=FN)
    polygon(points=concat(
      [for (i=[0:72]) let(a=90*i/72) [bx(a), bz(a)]],
      [[CAV_R,H], [CAV_R,CAV_WALL_Z], [0,CAV_APEX_Z]]
    ));
}

module socket_void_reference() {
  // Stepped blind socket used by the annular snap pin.  This is a reference
  // subtraction; the Python STL writer triangulates the actual openings.
  translate([0,0,H-SOCKET_DEPTH]) {
    cylinder(r=SOCKET_BOTTOM_R,h=0.3,$fn=48);
    translate([0,0,0.3]) cylinder(r1=SOCKET_BOTTOM_R,r2=SOCKET_GROOVE_R,h=0.7,$fn=48);
    translate([0,0,1.0]) cylinder(r=SOCKET_GROOVE_R,h=1.9,$fn=48);
    translate([0,0,2.9]) cylinder(r1=SOCKET_GROOVE_R,r2=SOCKET_ENTRY_R,h=0.4,$fn=48);
    translate([0,0,3.3]) cylinder(r=SOCKET_ENTRY_R,h=1.5,$fn=48);
  }
}

module lower_reference() {
  difference() {
    color([0.15,0.55,0.82]) lower_reference_shell();
    for (i=[0:PIN_COUNT-1])
      rotate([0,0,i*360/PIN_COUNT])
        translate([PIN_R,0,0]) socket_void_reference();
  }
}

module crown_reference() {
  // Smooth reference approximation of the hollow ribbed crown.  The STL has
  // eight integral corrugation ribs; this visual shell keeps the same envelope.
  // Polygon coordinates are [radius,z] in the half-plane before revolution.
  rotate_extrude($fn=FN)
    polygon(points=[
      [47.4,0],[48.2,2.5],[47.4,5],[43.5,12],[37.5,20],[28,28],[16,34],[6,38],[4,40],[0,40],
      [0,37],[13.5,34],[25.5,28],[35,20],[41,12],[44.8,5],[42.8,3.5],[35.8,0]
    ]);
}

module pin_reference() {
  rotate_extrude($fn=64)
    polygon(points=[
      [3.00,0],[3.15,0.3],[3.75,1.2],[3.75,1.5],[3.2,1.9],[3.2,4.55],
      [0.60,4.55],[0.60,0]
    ]);
}

module crown_with_reference_pins() {
  color([0.88,0.42,0.18]) crown_reference();
  color([0.95,0.65,0.20])
    for (i=[0:PIN_COUNT-1])
      rotate([0,0,i*360/PIN_COUNT])
        translate([PIN_R,0,-4.2]) pin_reference();
}

module cradle_reference() {
  color([0.35,0.38,0.42])
    rotate_extrude($fn=FN)
      polygon(points=concat(
        [[0,0],[CRADLE_R,0],[CRADLE_R,CRADLE_H],[CRADLE_R-4,CRADLE_H]],
        [for (i=[1:40]) let(t=i/40, rr=(CRADLE_R-4)*(1-t))
          [rr, CRADLE_CENTER_H + (CRADLE_H-CRADLE_CENTER_H)*pow(rr/(CRADLE_R-4),2)]]
      ));
}

// Assembly orientation reference.  Crown pins point into the lower sockets.
// Uncomment the cradle translation for a separated display-layout inspection.
lower_reference();
translate([0,0,H]) crown_with_reference_pins();
// translate([130,0,0]) cradle_reference();

// Honesty note: self-righting is a ballasted equilibrium design.  This reference
// does not model impact with crown ribs, friction, plastic tolerances, or any
// homogeneous mono-monostatic Gömböc property.
