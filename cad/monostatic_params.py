"""Shared millimetre-scale design parameters for MonostaticBalanceLab.

All dimensions are design intents, not measurements of physical plastic.
"""

import math
import os

# Effective convex support contour used by the exact planar rolling model.
SUPPORT_RADIUS_MM = 48.0
SUPPORT_EPSILON_MM = 1.2
LOWER_HEIGHT_MM = SUPPORT_RADIUS_MM + SUPPORT_EPSILON_MM
LOWER_EQUATOR_RADIUS_MM = SUPPORT_RADIUS_MM - SUPPORT_EPSILON_MM

# Horizontal print split in lower-shell assembly coordinates.  At 20 mm the
# outside slope of the support oval is shallow enough for the upper piece to
# print upright, while the lower piece prints inverted on the split plane.
LOWER_SPLIT_Z_MM = 20.0

# Piecewise-linear ballast cavity in lower-shell assembly coordinates.  The
# lowest cone is shallow enough to be self-supporting when the rolling base is
# printed inverted.  The wider upper funnel belongs only to the upright upper
# shell piece, where its surface normal points upward.
CAVITY_PROFILE = (
    (2.4, 0.0),
    (20.0, 14.0),
    (28.0, 22.0),
    (LOWER_HEIGHT_MM, 22.0),
)
CAVITY_RADIUS_MM = 22.0
CAVITY_APEX_Z_MM = CAVITY_PROFILE[0][0]

# Separate flat alignment ring and matching annular recesses.  The ring is a
# loose radial alignment feature, not a snap fit.  Each recess is larger by
# 0.35 mm in radius on both cylindrical sides.
ALIGNMENT_RING_INNER_RADIUS_MM = 40.0
ALIGNMENT_RING_OUTER_RADIUS_MM = 43.0
ALIGNMENT_RING_THICKNESS_MM = 3.0
ALIGNMENT_RADIAL_CLEARANCE_MM = 0.35
ALIGNMENT_RECESS_DEPTH_MM = 1.65
ALIGNMENT_RECESS_INNER_RADIUS_MM = ALIGNMENT_RING_INNER_RADIUS_MM - ALIGNMENT_RADIAL_CLEARANCE_MM
ALIGNMENT_RECESS_OUTER_RADIUS_MM = ALIGNMENT_RING_OUTER_RADIUS_MM + ALIGNMENT_RADIAL_CLEARANCE_MM
ALIGNMENT_AXIAL_CLEARANCE_MM = 2.0 * ALIGNMENT_RECESS_DEPTH_MM - ALIGNMENT_RING_THICKNESS_MM

# Removable ballast containment plug.  It is bonded or potted in place after
# the builder fills and documents the ballast; it is not a snap fit.
BALLAST_PLUG_RADIUS_MM = CAVITY_RADIUS_MM - 0.35
BALLAST_PLUG_THICKNESS_MM = 4.0

# Hollow lower crown skirt profiles in crown assembly coordinates.  z=0 is
# the plane that seats on the lower shell and positive z points toward the
# apex.  The skirt is split from the cap at 24 mm and prints inverted on that
# flat split plane.  Its widest inner slope is below 45 degrees in that print
# orientation, and the meridian wall is deliberately thicker than the process
# floor.
CROWN_HEIGHT_MM = 40.0
CROWN_SPLIT_Z_MM = 24.0
CROWN_OUTER_PROFILE = (
    (0.0, 48.0),
    (5.0, 46.8),
    (12.0, 43.5),
    (20.0, 37.5),
    (24.0, 34.5),
    (28.0, 28.0),
    (34.0, 16.0),
    (38.0, 6.0),
    (40.0, 4.0),
)
CROWN_SKIRT_OUTER_PROFILE = tuple(row for row in CROWN_OUTER_PROFILE if row[0] <= CROWN_SPLIT_Z_MM)
CROWN_CAP_OUTER_PROFILE = tuple(row for row in CROWN_OUTER_PROFILE if row[0] >= CROWN_SPLIT_Z_MM)
CROWN_SKIRT_INNER_PROFILE = (
    (0.0, 36.0),
    (6.0, 40.8),
    (12.0, 40.2),
    (20.0, 34.2),
    (24.0, 31.0),
)
CROWN_RIB_COUNT = 8
CROWN_RIB_AMPLITUDE_MM = 1.0
FDM_MIN_WALL_MM = 1.8
FDM_MIN_CLEARANCE_MM = 0.35

# Cradle dimensions.
CRADLE_RADIUS_MM = 55.0
CRADLE_HEIGHT_MM = 12.0
CRADLE_CENTER_HEIGHT_MM = 4.0

# Tessellation defaults.  They are deterministic and bed-size safe.
LOWER_ALPHA_SAMPLES = 73
LOWER_RING_SEGMENTS = 144
CROWN_PROFILE_SAMPLES_PER_SEGMENT = 9
CROWN_RING_SEGMENTS = 144
RING_SEGMENTS = 144
CRADLE_RADIAL_SAMPLES = 49
CRADLE_RING_SEGMENTS = 144

# Mass budget assumptions.  These are exact decimal design inputs, not measured
# material properties.  Densities are g/mm^3 (0.001 g/mm^3 = 1 g/cm^3).
POLYMER_DENSITY_G_MM3 = 0.00124       # nominal PLA-like solid polymer
LOWER_EFFECTIVE_INFILL_FRACTION = 0.55
CROWN_CAP_EFFECTIVE_INFILL_FRACTION = 0.30
BALLAST_BULK_DENSITY_G_MM3 = 0.00480  # settled steel-shot bulk density assumption
BALLAST_VERTICAL_FILL_FRACTION = 0.70
CROWN_RIB_MASS_MARGIN = 1.12

# Optional uniform design scaling for command-line parametric regeneration.  The
# environment variable is intentionally read once at import time so all derived
# constants and profiles remain mutually consistent.  Densities, bed limits,
# process minima, angles, and tessellation counts are not scaled.
DESIGN_SCALE = float(os.environ.get('MBL_SCALE', '1.0'))
if DESIGN_SCALE <= 0.0:
    raise ValueError('MBL_SCALE must be positive')
if DESIGN_SCALE != 1.0:
    _SCALAR_LENGTH_NAMES = (
        'SUPPORT_RADIUS_MM', 'SUPPORT_EPSILON_MM', 'LOWER_HEIGHT_MM', 'LOWER_EQUATOR_RADIUS_MM',
        'LOWER_SPLIT_Z_MM', 'CAVITY_RADIUS_MM', 'CAVITY_APEX_Z_MM',
        'ALIGNMENT_RING_INNER_RADIUS_MM', 'ALIGNMENT_RING_OUTER_RADIUS_MM',
        'ALIGNMENT_RING_THICKNESS_MM', 'ALIGNMENT_RECESS_DEPTH_MM',
        'BALLAST_PLUG_RADIUS_MM', 'BALLAST_PLUG_THICKNESS_MM',
        'CROWN_HEIGHT_MM', 'CROWN_SPLIT_Z_MM', 'CROWN_RIB_AMPLITUDE_MM',
        'CRADLE_RADIUS_MM', 'CRADLE_HEIGHT_MM', 'CRADLE_CENTER_HEIGHT_MM',
    )
    for _name in _SCALAR_LENGTH_NAMES:
        globals()[_name] = globals()[_name] * DESIGN_SCALE
    CAVITY_PROFILE = tuple((z * DESIGN_SCALE, r * DESIGN_SCALE) for z, r in CAVITY_PROFILE)
    CROWN_OUTER_PROFILE = tuple((z * DESIGN_SCALE, r * DESIGN_SCALE) for z, r in CROWN_OUTER_PROFILE)
    CROWN_SKIRT_OUTER_PROFILE = tuple((z * DESIGN_SCALE, r * DESIGN_SCALE) for z, r in CROWN_SKIRT_OUTER_PROFILE)
    CROWN_CAP_OUTER_PROFILE = tuple((z * DESIGN_SCALE, r * DESIGN_SCALE) for z, r in CROWN_CAP_OUTER_PROFILE)
    CROWN_SKIRT_INNER_PROFILE = tuple((z * DESIGN_SCALE, r * DESIGN_SCALE) for z, r in CROWN_SKIRT_INNER_PROFILE)
    ALIGNMENT_RECESS_INNER_RADIUS_MM = ALIGNMENT_RING_INNER_RADIUS_MM - ALIGNMENT_RADIAL_CLEARANCE_MM
    ALIGNMENT_RECESS_OUTER_RADIUS_MM = ALIGNMENT_RING_OUTER_RADIUS_MM + ALIGNMENT_RADIAL_CLEARANCE_MM
    ALIGNMENT_AXIAL_CLEARANCE_MM = 2.0 * ALIGNMENT_RECESS_DEPTH_MM - ALIGNMENT_RING_THICKNESS_MM

if 'MBL_BALLAST_FILL_FRACTION' in os.environ:
    BALLAST_VERTICAL_FILL_FRACTION = float(os.environ['MBL_BALLAST_FILL_FRACTION'])

MAX_BED_DIMENSION_MM = 180.0
GRAVITY_M_S2 = 9.80665
