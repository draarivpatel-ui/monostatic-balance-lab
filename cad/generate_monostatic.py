#!/usr/bin/env python3
"""Generate deterministic watertight binary STL files for MonostaticBalanceLab.

Pure Python standard library only.  Dimensions are millimetres.  The default
sculpture is approximately 98 mm in diameter and 89 mm tall in assembly, and
each print artifact fits inside a 180 x 180 mm bed footprint.
"""

import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parent
if str(CAD_DIR) not in sys.path:
    sys.path.insert(0, str(CAD_DIR))


def preparse_scaling_arguments():
    """Set parametric environment overrides before importing design modules."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--scale', type=float, default=None)
    parser.add_argument('--ballast-fill-fraction', type=float, default=None)
    args, _unknown = parser.parse_known_args()
    if args.scale is not None:
        if args.scale <= 0.0:
            raise ValueError('--scale must be positive')
        import os
        os.environ['MBL_SCALE'] = str(args.scale)
    if args.ballast_fill_fraction is not None:
        if not 0.0 < args.ballast_fill_fraction < 1.0:
            raise ValueError('--ballast-fill-fraction must lie in (0,1)')
        import os
        os.environ['MBL_BALLAST_FILL_FRACTION'] = str(args.ballast_fill_fraction)


preparse_scaling_arguments()

import monostatic_params as p
import monostatic_parts as mp
import stability
from meshlib import mesh_metrics, write_binary_stl

PROJECT_ROOT = CAD_DIR.parent
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / 'stl'


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def json_safe(value):
    if isinstance(value, Fraction):
        return {'fraction': str(value), 'decimal': float(value)}
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    return value


def validate_bed_fit(name, metrics):
    size = metrics['size_mm']
    if size[0] > p.MAX_BED_DIMENSION_MM + 1.0e-9 or size[1] > p.MAX_BED_DIMENSION_MM + 1.0e-9:
        raise ValueError('%s exceeds the 180 x 180 mm bed footprint: %r' % (name, size))


def write_part(output_dir, filename, header, built):
    path = output_dir / filename
    vertices = built['mesh'].vertices
    faces = built['mesh'].faces
    metrics = mesh_metrics(vertices, faces)
    if metrics['signed_volume_mm3'] <= 0.0:
        raise AssertionError(filename + ' has non-positive signed volume')
    if metrics['components'] != 1:
        raise AssertionError(filename + ' must contain exactly one connected shell')
    validate_bed_fit(filename, metrics)
    triangles = write_binary_stl(path, vertices, faces, header)
    if triangles != metrics['triangles']:
        raise AssertionError(filename + ' triangle count mismatch after write')
    metrics['sha256'] = sha256_file(path)
    metrics['bytes'] = path.stat().st_size
    metrics['filename'] = filename
    metrics['print_orientation'] = built['print_orientation']
    return metrics


def generate(output_dir=DEFAULT_OUTPUT_DIR,
             lower_segments=p.LOWER_RING_SEGMENTS,
             crown_segments=p.CROWN_RING_SEGMENTS,
             cradle_segments=p.CRADLE_RING_SEGMENTS):
    if lower_segments < 72:
        raise ValueError('lower_segments must be at least 72')
    if crown_segments < 72 or crown_segments % p.CROWN_RIB_COUNT:
        raise ValueError('crown_segments must be at least 72 and divisible by 8')
    if cradle_segments < 72:
        raise ValueError('cradle_segments must be at least 72')
    fit = mp.alignment_fit_audit()
    walls = mp.wall_audit()
    if fit['minimum_radial_clearance_mm'] < p.FDM_MIN_CLEARANCE_MM - 1.0e-12:
        raise AssertionError('alignment radial clearance fell below 0.35 mm')
    if fit['maximum_rigid_insertion_interference_mm'] != 0.0:
        raise AssertionError('alignment joint unexpectedly has snap interference')
    if walls['minimum_designed_wall_mm'] < p.FDM_MIN_WALL_MM:
        raise AssertionError('designed wall thickness fell below 1.8 mm')
    certificate = stability.stability_certificate()
    if certificate['metacentric_height_gm_mm'] <= 0.0:
        raise AssertionError('stability certificate does not have positive GM')

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    lower_base = mp.build_lower_rolling_base(segments=lower_segments)
    lower_equator = mp.build_lower_equator_shell(segments=lower_segments)
    crown_skirt = mp.build_crown_lower_skirt(segments=crown_segments)
    crown_cap = mp.build_crown_upper_cap(segments=crown_segments)
    alignment_ring = mp.build_alignment_ring()
    ballast_plug = mp.build_ballast_containment_plug()
    cradle = mp.build_cradle(segments=cradle_segments)

    artifacts = [
        write_part(output_dir, 'lower_rolling_base.stl', 'MonostaticBalanceLab inverted lower rolling base print piece', lower_base),
        write_part(output_dir, 'lower_equator_shell.stl', 'MonostaticBalanceLab upright lower equator print piece', lower_equator),
        write_part(output_dir, 'crown_lower_skirt.stl', 'MonostaticBalanceLab inverted hollow ribbed crown skirt', crown_skirt),
        write_part(output_dir, 'crown_upper_cap.stl', 'MonostaticBalanceLab upright ribbed crown upper cap', crown_cap),
        write_part(output_dir, 'alignment_ring.stl', 'MonostaticBalanceLab separate stepped-lip alignment ring', alignment_ring),
        write_part(output_dir, 'ballast_containment_plug.stl', 'MonostaticBalanceLab bonded ballast containment plug', ballast_plug),
        write_part(output_dir, 'inspection_cradle.stl', 'MonostaticBalanceLab flat-base inspection cradle', cradle),
    ]

    metadata = {
        'schema': 'MonostaticBalanceLab dimensions/v2',
        'deterministic': True,
        'units': 'mm',
        'parameters': {
            'support_radius_mm': p.SUPPORT_RADIUS_MM,
            'support_epsilon_mm': p.SUPPORT_EPSILON_MM,
            'design_scale': p.DESIGN_SCALE,
            'ballast_vertical_fill_fraction': p.BALLAST_VERTICAL_FILL_FRACTION,
            'lower_height_mm': p.LOWER_HEIGHT_MM,
            'lower_equator_radius_mm': p.LOWER_EQUATOR_RADIUS_MM,
            'lower_split_z_mm': p.LOWER_SPLIT_Z_MM,
            'cavity_profile': p.CAVITY_PROFILE,
            'crown_height_mm': p.CROWN_HEIGHT_MM,
            'crown_split_z_mm': p.CROWN_SPLIT_Z_MM,
            'lower_ring_segments': lower_segments,
            'crown_ring_segments': crown_segments,
            'cradle_ring_segments': cradle_segments,
            'alignment_ring_segments': p.RING_SEGMENTS,
        },
        'alignment_fit': fit,
        'wall_audit': walls,
        'stability_certificate': json_safe(certificate),
        'artifacts': artifacts,
        'assembly': {
            'nominal_total_height_mm': p.LOWER_HEIGHT_MM + p.CROWN_HEIGHT_MM,
            'nominal_max_diameter_mm': 2.0 * max(
                p.LOWER_EQUATOR_RADIUS_MM,
                max(radius for _z, radius in p.CROWN_OUTER_PROFILE) + p.CROWN_RIB_AMPLITUDE_MM,
            ),
            'lower_split_z_mm': p.LOWER_SPLIT_Z_MM,
            'crown_split_z_mm': p.CROWN_SPLIT_Z_MM,
            'alignment_ring_center_z_mm': p.LOWER_HEIGHT_MM,
            'print_orientation_by_file': {artifact['filename']: artifact['print_orientation'] for artifact in artifacts},
        },
        'honesty_note': 'CAD mesh and mass-model audit only. Self-righting requires low immobilized ballast or sufficiently high bottom density; this is not a homogeneous mono-monostatic Gömböc claim and no physical print is claimed.',
    }
    if output_dir.resolve() == DEFAULT_OUTPUT_DIR.resolve():
        metadata_path = CAD_DIR / 'dimensions.json'
    else:
        metadata_path = output_dir / 'dimensions.json'
    metadata_path.write_text(json.dumps(metadata, indent=2, sort_keys=True) + '\n')
    metadata['dimensions_json'] = str(metadata_path)
    return metadata


def main(argv=None):
    parser = argparse.ArgumentParser(description='Generate MonostaticBalanceLab binary STL files with the Python standard library only.')
    parser.add_argument('--scale', type=float, default=1.0, help='uniform design scale factor (default 1.0; process clearance/wall minima are not scaled)')
    parser.add_argument('--ballast-fill-fraction', type=float, default=p.BALLAST_VERTICAL_FILL_FRACTION, help='bottom-up cavity-height ballast fill fraction in (0,1), below the plug zone')
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_OUTPUT_DIR, help='STL output directory (default project stl/)')
    parser.add_argument('--lower-segments', type=int, default=p.LOWER_RING_SEGMENTS, help='lower shell angular segments (default 144)')
    parser.add_argument('--crown-segments', type=int, default=p.CROWN_RING_SEGMENTS, help='crown angular segments (default 144)')
    parser.add_argument('--cradle-segments', type=int, default=p.CRADLE_RING_SEGMENTS, help='cradle angular segments (default 144)')
    args = parser.parse_args(argv)
    metadata = generate(args.output_dir, args.lower_segments, args.crown_segments, args.cradle_segments)
    certificate = stability.stability_certificate()
    print('MonostaticBalanceLab STL generation complete')
    print('design_scale %.6f' % p.DESIGN_SCALE)
    print('z_CM_mm %.9f' % certificate['z_cm_mm'])
    print('GM_mm %.9f' % certificate['metacentric_height_gm_mm'])
    print('mass_budget_g %.6f' % certificate['mass_budget']['total_mass_g'])
    for artifact in metadata['artifacts']:
        print('%s triangles=%d bytes=%d volume_mm3=%.6f bbox_mm=%s sha256=%s' % (
            artifact['filename'],
            artifact['triangles'],
            artifact['bytes'],
            artifact['signed_volume_mm3'],
            'x'.join('%.3f' % value for value in artifact['size_mm']),
            artifact['sha256'],
        ))
    print('dimensions_json %s' % metadata['dimensions_json'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
