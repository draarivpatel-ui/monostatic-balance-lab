# MonostaticBalanceLab

**MonostaticBalanceLab - Self-Righting Curvature & Potential-Energy Sculpture CAD Kit** is a zero-dependency, local-only mathematics studio and printable CAD kit. It combines:

- a horizontally split ballast-cavity lower shell with a near-hemispherical rolling profile,
- a horizontally split hollow ribbed crown with a verified thick lower skirt,
- a separate stepped-lip annular alignment ring with zero snap interference,
- a bonded ballast containment plug,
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

The radius of curvature is exact:

```text
ρ(θ) = h(θ)+h″(θ) = R - 3ε cos(2θ)
44.4 mm <= ρ(θ) <= 51.6 mm
```

For the declared exact mass budget,

```text
z_CM = 34.73513761103416 mm
a = H0 - z_CM = 14.46486238896584 mm
GM = ρ(0) - z_CM = a - 4ε = 9.664862388965842 mm > 0
```

The reduced potential height is `Y(θ)=h(θ)-a cosθ`, with exact derivative factorization

```text
Y′(θ) = sinθ (a - 4ε cosθ)
```

Because `a/(4ε) ≈ 3.014 > 1`, the only equilibria modulo `2π` are a strict stable minimum at `θ=0` and a strict unstable maximum at `θ=π`. This is an exact planar convex-support reduction of the ballasted effective envelope. It is not a full three-dimensional impact proof: crown ribs, seams, the alignment ring, friction, plastic compliance, and non-planar contact can matter in a real object.

## Exact declared mass budget

The mass model uses exact volumes of revolution, rational terminating-decimal dimensions, exact centroids, and declared density/infill ratios. It is exact **for that declared idealized budget**, not a measurement of plastic. The common factor of π cancels in the centre-of-mass ratio.

| component | ideal volume | mass budget | z centroid |
|---|---:|---:|---:|
| lower high-infill split shell minus cavity/recess | 179,862.917 mm³ | 122.667 g | 29.783 mm |
| settled immobilized ballast fill | 22,776.463 mm³ | 109.327 g | 26.503 mm |
| hollow ribbed crown skirt incl. rib margin | 29,175.851 mm³ | 40.519 g | 58.306 mm |
| crown cap at declared effective infill | 23,449.895 mm³ | 9.770 g | 77.650 mm |
| separate annular alignment ring | 2,346.770 mm³ | 2.910 g | 49.200 mm |
| bonded ballast containment plug | 5,890.141 mm³ | 7.304 g | 47.200 mm |
| **total** | — | **292.497 g** | **z_CM 34.735 mm** |

Default assumptions include PLA-like solid density `1.24 g/cm³`, lower effective infill fraction `0.55`, crown-cap effective infill fraction `0.30`, and settled steel-shot bulk density `4.80 g/cm³` filling the bottom 70% of cavity height. These are explicit design inputs. Builders must measure and document any real material they choose. Do not use toxic or hazardous ballast.

The rigid-body proof also assumes the ballast cannot move relative to the shell. Loose shot or liquid ballast shifts the centre of mass during motion and invalidates the exact fixed-mass model. The design therefore includes a flat containment plug, but the builder still must bond, pot, or otherwise immobilize and document the ballast safely.

## Printable split plan and included STL artifacts

Every printable artifact is a single connected watertight shell, starts at `zmin = 0`, has more than `200 mm²` of planar bed contact, and has zero measured downward-facing triangle area over `45°` above the bed in the committed orientation.

| file | print orientation and purpose | triangles | bytes | signed mesh volume | bounding box |
|---|---|---:|---:|---:|---:|
| `stl/lower_rolling_base.stl` | inverted on the lower horizontal split plane; curved rolling base and shallow cavity floor | 23,040 | 1,152,084 | 44,664.171074 mm³ | 75.3 × 75.3 × 20.0 mm |
| `stl/lower_equator_shell.stl` | upright on the lower split plane; outer equator, cavity funnel, and lower alignment recess | 24,768 | 1,238,484 | 135,135.108466 mm³ | 93.6 × 93.6 × 29.2 mm |
| `stl/crown_lower_skirt.stl` | inverted on the crown split plane; hollow ribbed skirt and upper alignment recess | 22,464 | 1,123,284 | 31,011.317403 mm³ | 96.0 × 96.0 × 24.0 mm |
| `stl/crown_upper_cap.stl` | upright on the crown split plane; solid-envelope ribbed top cap | 10,656 | 532,884 | 24,103.301407 mm³ | 71.0 × 71.0 × 16.0 mm |
| `stl/alignment_ring.stl` | flat annular ring; separate radial alignment element | 1,152 | 57,684 | 2,346.025130 mm³ | 86.0 × 86.0 × 3.0 mm |
| `stl/ballast_containment_plug.stl` | flat cylinder; bonded or potted after ballast filling | 576 | 28,884 | 5,888.271829 mm³ | 43.3 × 43.3 × 4.0 mm |
| `stl/inspection_cradle.stl` | upright flat-base concave inspection/display cradle | 14,688 | 734,484 | 81,333.407446 mm³ | 110.0 × 110.0 × 12.0 mm |

Current deterministic SHA-256 digests:

```text
lower_rolling_base.stl        2ecfe9a16ec189bfa3cecd5befab832e8b56198add574e8538155421bfbe0037
lower_equator_shell.stl       90922fc113c6885f7255f7cdc8397ff9e3436351194c0f644be02d86e5cf63e5
crown_lower_skirt.stl         b89b4a0eb1d64f3fb443d224dde65bcc8a1bd98e59c1969aa9ef6070397d7d79
crown_upper_cap.stl           32b4c61241b8b21fd282973e118048c41c9f221469f50057b4639d4176ab8a09
alignment_ring.stl            413c2f38ab2b212c391d6f3e9a33f1d1ce0fb8ed2e073f1bfa66ad208757cd9f
ballast_containment_plug.stl  952562bb35e352da131b6df5f371c01bcd805912932c472da92998aa60bd1772
inspection_cradle.stl         930a4cd1c4844549cba0be1575e2e9d0a2b026fc00126093d456c705c98437e2
```

All artifacts fit within a `180 × 180 mm` bed footprint. The lower shell is split at `z=20 mm` in lower assembly coordinates. The curved rolling base prints inverted on that substantial flat split plane, and the upper equator piece prints upright on the same plane. The crown is split at `z=24 mm` in crown-local coordinates. The hollow skirt prints inverted on that split plane, while the cap prints upright on it.

The horizontal seams are design assembly surfaces. They require builder-documented adhesive or another safe joining method; the CAD does not claim a validated bond. Because the profiles are rotationally symmetric, the horizontal seams have no clocking ambiguity.

## Alignment and ballast containment

The crown-to-lower joint is not a snap fit. It uses a separate flat annular alignment ring seated in stepped annular recesses in the lower equator shell and crown skirt:

- ring radial width: `3.0 mm` (`40.0` to `43.0 mm` radius)
- ring thickness: `3.0 mm`
- recess inner radial clearance: exactly `0.35 mm`
- recess outer radial clearance: exactly `0.35 mm`
- total axial clearance: `0.30 mm`
- nominal snap interference: `0.0 mm`
- rigid collision volume by construction: `0.0 mm³`

The ring aligns the crown radially but does not lock it against uplift. Gravity and the builder-documented assembly method provide any real retention. No elastic snap deflection or insertion force is claimed.

The ballast plug is a plain flat cylinder with `0.35 mm` radial clearance to the upper cavity. It is a containment and potting fixture, not a snap feature. The builder must document adhesive, potting, or another safe immobilization method before making any physical self-righting claim.

Designed wall and ligament checks include:

```text
crown minimum true meridian wall:   2.64 mm >= 1.8 mm
crown alignment-recess ligament:    2.33 mm
lower bottom plug at cavity apex:   2.40 mm
lower alignment outer ligament:     3.45 mm
alignment-ring radial width:        3.00 mm
minimum designed wall or ligament:  2.33 mm
```

## Offline studio

Open `index.html` directly in a browser. No server is required in normal browsers.

The offline studio includes:

- an interactive release-angle and damping canvas,
- the exact support contour, curvature-radius, and evolute plots,
- potential-energy landscape plotting,
- deterministic local SVG export,
- a deterministic 30-second judge demo with cancel and replay controls,
- explicit honesty notes separating the exact reduced model from physical dynamics.

The animation uses the exact potential derivative factorization but adds visual inertia and damping. It is a mathematical visualization, not a physical dynamics measurement.

## Regenerate STL artifacts

```bash
python3 cad/generate_monostatic.py
```

Useful deterministic-resolution and parametric options:

```bash
python3 cad/generate_monostatic.py --lower-segments 192 --crown-segments 192 --cradle-segments 192
python3 cad/generate_monostatic.py --scale 0.75 --output-dir /tmp/monostatic-small
python3 cad/generate_monostatic.py --ballast-fill-fraction 0.65 --output-dir /tmp/monostatic-fill
```

`--scale` uniformly scales the design geometry before meshing; densities, angular layout, tessellation counts, the fixed 180 mm bed limit, and the fixed FDM clearance/wall minima are not scaled. The generator rejects combinations that violate those minima or make the ballast fill overlap the plug zone. Custom output directories receive their own local `dimensions.json`; the authoritative default metadata is `cad/dimensions.json`. Additional design dimensions are centralized in `cad/monostatic_params.py`.

`cad/monostatic_reference.scad` is a parametric OpenSCAD inspection reference. The authoritative validated STL writer is `cad/generate_monostatic.py`; the OpenSCAD file is not used to generate the committed STLs.

## Run verification

```bash
python3 -m unittest
```

The suite is intentionally non-browser and uses no Chrome, Playwright, server, or network service. It verifies:

- positive exact `GM`,
- exact derivative and energy factorizations,
- unique stable equilibrium at `θ=0` and unstable maximum at `θ=π` in the declared reduced model,
- positive support curvature and exact evolute consistency,
- exact volume/centroid behaviour of the mass-model primitives,
- binary STL byte structure, normal alignment, positive volume, watertight edge pairing, and one connected shell per artifact,
- direct binary-STL `zmin = 0`, planar bed-contact area over `200 mm²`, and zero unsupported area over `45°`,
- direct binary-STL crown meridian wall reconstruction with minimum thickness at least `1.8 mm`,
- deterministic byte-identical regeneration,
- zero-interference `0.35 mm` radial alignment-ring clearances,
- offline CSP/dependency hygiene,
- documentation honesty, absence of fabricated physical-build claims, PII, and hardcoded local paths.

## Contest and scope boundary

This repository is a local artifact kit and worksheet scaffold only. It does not submit, register, upload, deploy, or transmit contest materials. Any Instructables entry must be written and submitted by the eligible author, with all required consent, rule checks, real build evidence, and disclosure handled outside this repository.
