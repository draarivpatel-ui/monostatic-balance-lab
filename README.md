# MonostaticBalanceLab

**MonostaticBalanceLab — Self-Righting Curvature & Potential-Energy Sculpture CAD Kit** is a zero-dependency, local-only mathematics studio and printable CAD kit. It combines:

- a ballast-cavity lower shell with a near-hemispherical rolling profile,
- a hollow ribbed crown shell with three integral annular snap-alignment pins,
- a flat-base inspection cradle,
- an exact planar support-function stability certificate,
- deterministic binary STL generation in pure Python, and
- an offline HTML5/Canvas studio with a 30-second judge demo and SVG export.

The project is intentionally self-contained: plain HTML/CSS/JavaScript for the studio, and only the Python standard library for CAD generation and verification. It has no CDN, package install, analytics, network service, cloud account, registration step, deployment step, or submission automation.

> **CAD-render-only honesty boundary:** every printed-part description in this repository is a design specification or CAD/mesh audit. No physical printing, measuring, photographing, operational testing, contest registration, or contest submission is claimed here.
>
> **Equilibrium honesty boundary:** this is a **ballasted self-righting design**. It is not a homogeneous mono-monostatic Gömböc, and the mathematics does not claim that a homogeneous plastic print would self-right without low ballast or sufficiently dense bottom material.
>
> **Self-righting requires low ballast or sufficiently dense bottom material.** The committed STL geometry alone does not create that mass distribution; the builder must supply it honestly and safely.

## Exact reduced rolling model

The upright supporting plane is `z=0`. The effective convex rolling envelope is defined in a vertical planar cross-section by the support function

```text
h(θ) = R + ε cos(2θ),       R = 48 mm, ε = 1.2 mm
```

The meridian boundary is recovered exactly from the support-function relation

```text
x(θ) = h(θ) sinθ + h′(θ) cosθ
z(θ) = -h(θ) cosθ + h′(θ) sinθ + h(0)
```

The radius of curvature and evolute are exact:

```text
h′(θ)  = -2ε sin(2θ)
h″(θ)  = -4ε cos(2θ)
ρ(θ)   = h(θ)+h″(θ) = R - 3ε cos(2θ)
44.4 mm <= ρ(θ) <= 51.6 mm
```

Let `H0=h(0)=49.2 mm`, let `z_CM` be the upright centre-of-mass height, and define

```text
a = H0 - z_CM
```

For the declared exact mass budget,

```text
z_CM = 29.429988135187365 mm
a    = 19.770011864812634 mm
```

The reduced gravitational potential height is

```text
Y(θ) = U(θ)/(mg) = h(θ) - a cosθ
```

and its exact derivative factorization is

```text
Y′(θ) = sinθ (a - 4ε cosθ)
```

Because `a/(4ε) ≈ 4.119 > 1`, the second factor never vanishes. Modulo `2π`, the only equilibria are:

```text
θ = 0    strict stable minimum,   Y″(0)  = a - 4ε = GM > 0
θ = π    strict unstable maximum, Y″(π)  = -a - 4ε < 0
```

The metacentric-style stability margin is

```text
GM = ρ(0) - z_CM = a - 4ε = 14.970011864812635 mm > 0
```

The exact inversion energy barrier per unit weight is `2a = 39.540023729625268 mm` of centre-of-mass height. A compact exact excess-energy factorization is

```text
Y(θ)-Y(0) = 2 sin²(θ/2) (a - 4ε cos²(θ/2)) > 0   for θ not 0 mod 2π
```

This is an exact planar convex-support reduction of the ballasted effective envelope. It is not a full three-dimensional impact proof: crown ribs, snap features, friction, plastic compliance, and non-planar contact can matter in a real object.

## Exact declared mass budget

The mass model uses exact volumes of revolution, rational terminating-decimal dimensions, exact centroids, and declared density/infill ratios. It is exact **for that declared idealized budget**, not a measurement of plastic. The common factor of π cancels in the centre-of-mass ratio.

| component | ideal volume | mass budget | z centroid |
|---|---:|---:|---:|
| lower high-infill shell minus cavity/sockets | 139,863.464 mm³ | 95.387 g | 30.014 mm |
| settled steel-shot ballast fill | 29,244.123 mm³ | 140.372 g | 20.369 mm |
| hollow ribbed crown incl. 12% rib mass margin | 26,835.631 mm³ | 37.269 g | 61.793 mm |
| three hollow annular crown snap pins | 453.648 mm³ | 0.563 g | 47.211 mm |
| **total** | — | **273.591 g** | **z_CM 29.430 mm** |

Default assumptions include PLA-like solid density `1.24 g/cm³`, lower effective infill fraction `0.55`, and settled steel-shot bulk density `4.80 g/cm³` filling the bottom 45% of cavity height. These are explicit design inputs. Builders must measure and document any real material they choose. Do not use toxic or hazardous ballast.

The rigid-body proof also assumes the ballast cannot move relative to the shell. Loose shot or liquid ballast shifts the centre of mass during motion and invalidates the exact fixed-mass model; any real build must immobilize and document its ballast safely.

## Included STL artifacts

| file | purpose | triangles | bytes | signed mesh volume | bounding box |
|---|---|---:|---:|---:|---:|
| `stl/lower_ballast_shell.stl` | lower high-fill shell, ballast cavity, three blind snap sockets | 29,094 | 1,454,784 | 139,790.518319 mm³ | 93.6 × 93.6 × 49.2 mm |
| `stl/upper_ribbed_crown.stl` | hollow ribbed crown in inverted print orientation, integral annular pins | 43,776 | 2,188,884 | 27,521.707295 mm³ | 96.4 × 96.4 × 44.2 mm |
| `stl/inspection_cradle.stl` | flat-base concave inspection/display cradle | 14,688 | 734,484 | 81,333.407446 mm³ | 110.0 × 110.0 × 12.0 mm |

Current deterministic SHA-256 digests:

```text
lower_ballast_shell.stl  116c5f8b730447836a8a4874603404bcffa3a79af0bb324110e90a8bf137df9c
upper_ribbed_crown.stl   87355a0d9a3a1fbb6db6193a7c5086d3859608aae11b87c34a129fde50276adf
inspection_cradle.stl    930a4cd1c4844549cba0be1575e2e9d0a2b026fc00126093d456c705c98437e2
```

All artifacts fit within a `180 × 180 mm` bed footprint. Mesh volume for the crown is the signed sum of its closed shell and pin components; the pins include a deliberate `0.35 mm` embedded root overlap for slicer union and bonding. The signed sum therefore includes that small overlap twice, as documented in `cad/dimensions.json`.

## Print-orientation and assembly design intent

- The lower shell has its curved bottom at `z=0`. It is not expected to balance on a print bed in that orientation without a sacrificial support strategy or a slicer-selected orientation chosen by the builder. This repository does not prescribe a tested print procedure.
- The ballast cavity is open at the top. The crown flange encloses its perimeter in the CAD assembly, but this snap interface is **not** a rated seal; a safe non-toxic ballast must be immobilized in or bonded to the cavity, with the method documented by the builder.
- The crown STL is in an **inverted print orientation**: a small flat apex pad at `z=0`, seating rim high, pins extending upward as the bowl-like shell prints. Flip it over for assembly.
- The three pins and sockets share the same radius and 120° angular layout.
- The pins are hollow annular snap features. Pin roots extend `0.35 mm` into the crown flange so the mesh volumes intersect rather than merely touching.

Designed radial snap clearances:

```text
stem entry   3.55 - 3.20 = 0.35 mm
barb groove  4.10 - 3.75 = 0.35 mm
nose bottom  3.40 - 3.00 = 0.40 mm
minimum      0.35 mm >= 0.30 mm FDM design floor
bottom axial travel clearance: 4.80 - 4.20 = 0.60 mm
```

Designed shell/wall checks:

```text
crown minimum nominal radial shell wall: 2.5 mm >= 2.4 mm
lower central bottom plug:               8.0 mm
smallest socket outer ligament:          about 2.9 mm
pin minimum annular wall:                2.4 mm
```

These are CAD clearance intentions, not measured fits. Real FDM results depend on printer calibration, material, shrinkage, orientation, cooling, and post-processing.

## Offline interactive studio

Open `index.html` directly in a browser. No server is required in normal browsers.

The studio includes:

- damped self-righting roll animation from any release angle between ±180°,
- exact `U(θ)` plotting with stable/unstable equilibrium markers,
- exact curvature radius/evolute-caustic plotting,
- startup and on-demand mathematical self-test,
- deterministic local SVG export,
- a deterministic 30-second judge demo with cancel and replay controls,
- zero CDN, font service, analytics, network call, or external asset.

The animation uses the exact potential derivative factorization but adds visual inertia and damping. It is a mathematical visualization, not a physical dynamics measurement.

## Regenerate CAD

```bash
python3 cad/generate_monostatic.py
```

Useful deterministic-resolution and parametric options:

```bash
python3 cad/generate_monostatic.py --lower-segments 144 --crown-segments 144 --cradle-segments 144
python3 cad/generate_monostatic.py --scale 1.05 --ballast-fill-fraction 0.45 --output-dir stl-scale-105
```

`--scale` uniformly scales the design geometry before meshing; densities, angular layout, tessellation counts, the fixed 180 mm bed limit, and the fixed FDM clearance/wall minima are not scaled. The generator rejects combinations that violate those minima. Custom output directories receive their own local `dimensions.json`; the authoritative default metadata is `cad/dimensions.json`. Additional design dimensions are centralized in `cad/monostatic_params.py`.

`cad/monostatic_reference.scad` is a parametric OpenSCAD inspection reference. The authoritative validated STL writer is `cad/generate_monostatic.py`; the OpenSCAD file is not used to generate the committed STLs.

## Run verification

```bash
python3 -m unittest
```

The suite verifies:

- positive exact `GM`,
- exact derivative and energy factorizations,
- unique stable equilibrium at `θ=0` and unstable maximum at `θ=π` in the declared reduced model,
- positive support curvature and exact evolute consistency,
- exact volume/centroid behaviour of the mass-model primitives,
- binary STL byte structure, normal alignment, positive volume, watertight edge pairing, bed bounds, and print datums,
- deterministic byte-identical regeneration,
- snap clearances of at least `0.30 mm` radially and walls of at least `2.4 mm`,
- offline CSP/dependency hygiene and headless-browser startup when Chrome is available,
- documentation honesty, absence of fabricated physical-build claims, PII, and hardcoded local paths.

## Contest and scope boundary

This repository is a local artifact kit and worksheet scaffold only. It does not submit, register, upload, deploy, or transmit contest materials. Any Instructables entry must be written and submitted by the eligible author, with all required consent, rule checks, real build evidence, and disclosure handled outside this repository.
