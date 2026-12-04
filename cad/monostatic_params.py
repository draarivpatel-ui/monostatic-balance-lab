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

# Ballast cavity.  The cavity is open at the top of the lower shell and is
# covered by the crown after the user adds ballast.
CAVITY_RADIUS_MM = 28.0
CAVITY_WALL_BOTTOM_Z_MM = 18.0
CAVITY_APEX_Z_MM = 8.0

# Three-fold vertical snap-alignment system.
PIN_CENTER_RADIUS_MM = 39.8
PIN_COUNT = 3
PIN_ANGLES_RAD = tuple(math.tau * index / PIN_COUNT for index in range(PIN_COUNT))
PIN_STEM_RADIUS_MM = 3.20
PIN_BARB_RADIUS_MM = 3.75
PIN_NOSE_RADIUS_MM = 3.00
PIN_INNER_RADIUS_MM = 0.60
PIN_LENGTH_MM = 4.20
PIN_EMBED_MM = 0.35
PIN_TOTAL_LENGTH_MM = PIN_LENGTH_MM + PIN_EMBED_MM
SOCKET_ENTRY_RADIUS_MM = 3.55
SOCKET_GROOVE_RADIUS_MM = 4.10
SOCKET_BOTTOM_RADIUS_MM = 3.40
SOCKET_RIM_DEPTH_MM = 1.50
SOCKET_GROOVE_START_MM = 1.90
SOCKET_TAPER_START_MM = 3.80
SOCKET_TAPER_END_MM = 4.50
SOCKET_DEPTH_MM = 4.80
SNAP_RADIAL_CLEARANCES_MM = {
    'stem_entry': SOCKET_ENTRY_RADIUS_MM - PIN_STEM_RADIUS_MM,
    'barb_groove': SOCKET_GROOVE_RADIUS_MM - PIN_BARB_RADIUS_MM,
    'nose_bottom': SOCKET_BOTTOM_RADIUS_MM - PIN_NOSE_RADIUS_MM,
}
SNAP_DEFLECTION_MM = PIN_BARB_RADIUS_MM - SOCKET_ENTRY_RADIUS_MM

# Hollow ribbed crown profiles in crown assembly coordinates: z=0 is the
# plane that seats on the lower shell, and positive z points toward the apex.
# Adjacent straight segments are conical frusta in the exact mass model.
CROWN_HEIGHT_MM = 40.0
CROWN_OUTER_PROFILE = (
    (0.0, 47.4),
    (2.5, 48.2),
    (5.0, 47.4),
    (12.0, 43.5),
    (20.0, 37.5),
    (28.0, 28.0),
    (34.0, 16.0),
    (38.0, 6.0),
    (40.0, 4.0),
)
CROWN_INNER_PROFILE = (
    (0.0, 35.8),
    (3.5, 42.8),
    (5.0, 44.8),
    (12.0, 41.0),
    (20.0, 35.0),
    (28.0, 25.5),
    (34.0, 13.5),
    (37.0, 0.0),
)
CROWN_RIB_COUNT = 8
CROWN_RIB_AMPLITUDE_MM = 1.35
CROWN_SHELL_MIN_RADIAL_WALL_MM = 2.5
FDM_MIN_WALL_MM = 2.4
FDM_MIN_CLEARANCE_MM = 0.30

# Pin outer radius as a piecewise-linear profile in pin-local coordinates.
# z=0 is the exposed nose/tip and z=PIN_LENGTH_MM is the crown root.
PIN_OUTER_PROFILE = (
    (0.0, PIN_NOSE_RADIUS_MM),
    (0.30, 3.15),
    (1.20, PIN_BARB_RADIUS_MM),
    (1.50, PIN_BARB_RADIUS_MM),
    (1.90, PIN_STEM_RADIUS_MM),
    (PIN_TOTAL_LENGTH_MM, PIN_STEM_RADIUS_MM),
)

# Cradle dimensions.
CRADLE_RADIUS_MM = 55.0
CRADLE_HEIGHT_MM = 12.0
CRADLE_CENTER_HEIGHT_MM = 4.0

# Tessellation defaults.  They are deterministic and bed-size safe.
LOWER_ALPHA_SAMPLES = 73
LOWER_RING_SEGMENTS = 144
CROWN_PROFILE_SAMPLES_PER_SEGMENT = 9
CROWN_RING_SEGMENTS = 144
PIN_SEGMENTS = 64
CRADLE_RADIAL_SAMPLES = 49
CRADLE_RING_SEGMENTS = 144

# Mass budget assumptions.  These are exact decimal design inputs, not measured
# material properties.  Densities are g/mm^3 (0.001 g/mm^3 = 1 g/cm^3).
POLYMER_DENSITY_G_MM3 = 0.00124       # nominal PLA-like solid polymer
LOWER_EFFECTIVE_INFILL_FRACTION = 0.55
BALLAST_BULK_DENSITY_G_MM3 = 0.00480  # settled steel-shot bulk density assumption
BALLAST_VERTICAL_FILL_FRACTION = 0.45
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
        'CAVITY_RADIUS_MM', 'CAVITY_WALL_BOTTOM_Z_MM', 'CAVITY_APEX_Z_MM',
        'PIN_CENTER_RADIUS_MM', 'PIN_STEM_RADIUS_MM', 'PIN_BARB_RADIUS_MM', 'PIN_NOSE_RADIUS_MM',
        'PIN_INNER_RADIUS_MM', 'PIN_LENGTH_MM', 'PIN_EMBED_MM', 'PIN_TOTAL_LENGTH_MM',
        'SOCKET_ENTRY_RADIUS_MM', 'SOCKET_GROOVE_RADIUS_MM', 'SOCKET_BOTTOM_RADIUS_MM',
        'SOCKET_RIM_DEPTH_MM', 'SOCKET_GROOVE_START_MM', 'SOCKET_TAPER_START_MM',
        'SOCKET_TAPER_END_MM', 'SOCKET_DEPTH_MM',
        'CROWN_HEIGHT_MM', 'CROWN_RIB_AMPLITUDE_MM', 'CROWN_SHELL_MIN_RADIAL_WALL_MM',
        'CRADLE_RADIUS_MM', 'CRADLE_HEIGHT_MM', 'CRADLE_CENTER_HEIGHT_MM',
    )
    for _name in _SCALAR_LENGTH_NAMES:
        globals()[_name] = globals()[_name] * DESIGN_SCALE
    CROWN_OUTER_PROFILE = tuple((z * DESIGN_SCALE, r * DESIGN_SCALE) for z, r in CROWN_OUTER_PROFILE)
    CROWN_INNER_PROFILE = tuple((z * DESIGN_SCALE, r * DESIGN_SCALE) for z, r in CROWN_INNER_PROFILE)
    PIN_OUTER_PROFILE = tuple((z * DESIGN_SCALE, r * DESIGN_SCALE) for z, r in PIN_OUTER_PROFILE)
    SNAP_RADIAL_CLEARANCES_MM = {
        'stem_entry': SOCKET_ENTRY_RADIUS_MM - PIN_STEM_RADIUS_MM,
        'barb_groove': SOCKET_GROOVE_RADIUS_MM - PIN_BARB_RADIUS_MM,
        'nose_bottom': SOCKET_BOTTOM_RADIUS_MM - PIN_NOSE_RADIUS_MM,
    }
    SNAP_DEFLECTION_MM = PIN_BARB_RADIUS_MM - SOCKET_ENTRY_RADIUS_MM

if 'MBL_BALLAST_FILL_FRACTION' in os.environ:
    BALLAST_VERTICAL_FILL_FRACTION = float(os.environ['MBL_BALLAST_FILL_FRACTION'])

MAX_BED_DIMENSION_MM = 180.0
GRAVITY_M_S2 = 9.80665
