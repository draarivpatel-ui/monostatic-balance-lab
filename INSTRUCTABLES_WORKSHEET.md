# MonostaticBalanceLab Instructables planning worksheet

This is a student-authored planning worksheet, not a finished essay. It is a scaffold for a possible Instructables **"Made with Math"** or **"Art and Sculpture"** entry. The project brief referenced January 25 and December 21 deadline labels; the author must verify the current official contest rules, deadlines, age requirements, and consent requirements directly before relying on them.

> **CAD-render-only honesty boundary:** this repository contains CAD, mathematics, and browser renders only. It does not contain evidence of a physical print and does not claim that a physical print exists.
>
> **Equilibrium honesty boundary:** the sculpture is a ballasted self-righting design. Do not describe it as a homogeneous Gömböc, and do not claim that an unballasted homogeneous print will self-right.

## Eligibility and consent checklist

- [ ] Current official contest rules and deadlines checked by the author: ______
- [ ] Age and parent/guardian consent requirements checked, if applicable: ______
- [ ] Author understands that this repository does not register or submit anything: ______
- [ ] Final article uses the author's own words and real build evidence: ______
- [ ] Ballast material is non-toxic, age-appropriate, contained, and documented: ______
- [ ] Ballast cannot shift or slosh inside the cavity during rolling: ______
- [ ] No full names of minors, school names, addresses, email addresses, or other personal information are included: ______

## Student prompt bullets

- Why did you choose a self-righting equilibrium sculpture instead of an ordinary round-bottom toy?
  - Student answer: ______
- What is a support function in your own words?
  - Student answer: ______
- Why does curvature radius matter for rolling stability?
  - Student answer: ______
- What does positive metacentric height `GM` mean here?
  - Student answer: ______
- Why does lowering the centre of mass make uprighting easier?
  - Student answer: ______
- Why is this project honest when it says it is not a homogeneous Gömböc?
  - Student answer: ______
- What is the difference between a mathematical proof and evidence from a physical print?
  - Student answer: ______
- What would you redesign in version 2?
  - Student answer: ______

## Build log prompts

### 1. Mathematics and CAD generation

- Command run: `python3 cad/generate_monostatic.py`
- Date and author initials only, not a full name: ______
- Exact support function used: ______
- Exact radius-of-curvature function used: ______
- Computed `z_CM`: ______ mm
- Computed `GM`: ______ mm
- Why must `a/(4ε)` be greater than 1 for only two equilibria? ______
- Why is the exact planar model not a complete physical impact proof? ______

### 2. Browser studio observations

- Did the startup self-test pass? ______
- Which release angle did you try first? ______
- What happened as damping increased? ______
- Where is the stable minimum on the `U(θ)` plot? ______
- Where is the unstable maximum on the `U(θ)` plot? ______
- What does the magenta evolute caustic represent? ______
- Did you export the deterministic SVG? What did it show? ______
- Did the 30-second demo complete, and did cancel/replay behave as expected? ______

### 3. Real printing record

Complete this section only with real measurements after printing. Do not invent values.

- Printer model or general description: ______
- Material and color for lower shell: ______
- Material and color for crown: ______
- Layer height: ______ mm
- Perimeters and infill for the lower shell: ______
- Perimeters and infill for the crown: ______
- Whether a brim, raft, or support setting was used: ______
- Lower rolling-base and equator-shell orientations and print times: ______
- Crown skirt and cap orientations and print times: ______
- Cradle orientation and print time: ______
- Any warping, stringing, elephant foot, bridging sag, layer separation, or support-scar problems: ______

### 4. Real ballast and assembly record

Complete this section only after real assembly. Do not invent values.

- Ballast material used, with safety reasoning: ______
- Measured ballast mass before insertion: ______ g
- How ballast was contained so it cannot spill, shift, or slosh: ______
- Measured total assembled mass: ______ g
- Measured alignment-ring inner and outer diameters after printing: ______ mm
- Measured stepped recess inner and outer diameters after printing: ______ mm
- Did the separate alignment ring seat in both stepped recesses without force or interference? ______
- Did the crown remain aligned under gravity and the documented assembly method? Describe without exaggeration: ______
- Did you sand, ream, scale, or reprint any part? Explain exactly: ______
- Did the crown align without rotation ambiguity? ______

### 5. Real rolling and inspection record

- Surface used for the test: ______
- Release angle tried: ______
- Number of safe trials performed: ______
- Did the object return upright? Describe the observed motion honestly: ______
- How did motion change when ballast mass changed? ______
- Did crown ribs or the alignment joint ever strike the surface? ______
- One measurement proving the printed object matches or differs from CAD: ______
- One limitation discovered only through physical assembly or rolling: ______

### 6. Verification record

- Command run: `python3 -m unittest`
- Number of tests run: ______
- Number of failures or errors: ______
- One exact mathematical fact the tests verified: ______
- One STL fact the tests verified: ______
- One thing the software tests cannot prove about physical plastic: ______
- One thing the software tests cannot prove about ballast installation: ______

## Real photo placeholders

Use only real photographs taken of the actual printed object. Generated renders may be shown separately as CAD diagrams, but they must not be represented as physical-build evidence.

[INSERT REAL PHOTO 1 — LOWER SHELL BEFORE BALLAST]

Caption prompt: Which cavity, seam, plug, or print-orientation detail is visible? ______

[INSERT REAL PHOTO 2 — BALLAST AND SCALE MEASUREMENT]

Caption prompt: What evidence documents the real ballast mass and containment? ______

[INSERT REAL PHOTO 3 — ALIGNMENT RING AND STEPPED RECESSES]

Caption prompt: Which ring, recess clearance, or surface defect is visible? ______

[INSERT REAL PHOTO 4 — ROLLING OR SELF-RIGHTING TEST]

Caption prompt: What evidence of the real motion does this photo provide? ______

[INSERT REAL PHOTO 5 — SCULPTURE IN INSPECTION CRADLE]

Caption prompt: What does the cradle reveal about the curved bottom profile? ______

## Student draft outline

Complete every blank in the student author's own words:

- Introduction: what I designed and why: ______
- Mathematical construction: support function explained simply: ______
- Curvature: why `ρ=h+h″` matters: ______
- Potential energy: how `U(θ)` shows stable and unstable equilibria: ______
- Honest ballast boundary: why this is not a homogeneous Gömböc: ______
- CAD design: split ballast cavity, ribbed crown, alignment ring, plug, and cradle: ______
- Printing: real settings, problems, and measurements: ______
- Assembly: real ballast containment, plug, adhesive, and alignment evidence: ______
- Rolling test: comparison between physical motion and the mathematical animation: ______
- Limitations: what the planar model and CAD did not predict: ______
- Conclusion: what I learned and what I would redesign: ______

## Academic honesty notes

- Do not claim placeholder images are real photos.
- Do not use stock photos as build evidence.
- Do not use generated renders as physical-build evidence.
- Do not copy this worksheet verbatim as the final article narrative.
- Credit help from a parent, teacher, librarian, or maker mentor in the author's own words.
- Do not publish addresses, school names, full names of minors, email addresses, or other personal information.
- Do not use lead or other hazardous ballast. Keep small ballast away from young children and pets.
