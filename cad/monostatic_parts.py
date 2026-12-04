"""Parametric printable solids for MonostaticBalanceLab."""

import math

import monostatic_params as p
import stability
from meshlib import (
    IndexedMesh,
    mesh_metrics,
    orient_closed_mesh,
)


def smoothstep(edge0, edge1, value):
    if value <= edge0:
        return 0.0
    if value >= edge1:
        return 1.0
    t = (value - edge0) / (edge1 - edge0)
    return t * t * (3.0 - 2.0 * t)


def _row_vertex(mesh, row, segments, radius_func):
    radius = row['r']
    z = row['z']
    if abs(radius) < 1.0e-11:
        return [mesh.add_vertex((0.0, 0.0, z))]
    ring = []
    for index in range(segments):
        theta = math.tau * index / segments
        use_radius = radius_func(row, theta) if radius_func is not None else radius
        ring.append(mesh.add_vertex((use_radius * math.cos(theta), use_radius * math.sin(theta), z)))
    return ring


def _stitch_rows(mesh, row_a, row_b):
    if len(row_a) == 1 and len(row_b) == 1:
        return
    if len(row_a) == 1:
        apex = row_a[0]
        count = len(row_b)
        for index in range(count):
            following = (index + 1) % count
            mesh.add_face(apex, row_b[index], row_b[following])
        return
    if len(row_b) == 1:
        apex = row_b[0]
        count = len(row_a)
        for index in range(count):
            following = (index + 1) % count
            mesh.add_face(row_a[index], row_a[following], apex)
        return
    if len(row_a) != len(row_b):
        raise ValueError('ring segment count mismatch')
    count = len(row_a)
    for index in range(count):
        following = (index + 1) % count
        mesh.add_quad(row_a[index], row_a[following], row_b[following], row_b[index])


def add_revolved_closed_profile(mesh, rows, segments, radius_func=None):
    """Revolve a closed simple meridian profile, with axis degeneracies handled."""
    if len(rows) < 3:
        raise ValueError('closed revolved profile needs at least three rows')
    rings = [_row_vertex(mesh, row, segments, radius_func) for row in rows]
    for index in range(len(rings)):
        _stitch_rows(mesh, rings[index], rings[(index + 1) % len(rings)])
    return rings


def alpha_for_height(z_height):
    """Invert the monotonic upright support-oval height by bisection."""
    if not 0.0 <= z_height <= p.LOWER_HEIGHT_MM:
        raise ValueError('height outside lower support oval')
    if z_height == 0.0:
        return 0.0
    if z_height == p.LOWER_HEIGHT_MM:
        return math.pi / 2.0
    low = 0.0
    high = math.pi / 2.0
    for _ in range(80):
        middle = 0.5 * (low + high)
        if stability.upright_boundary_point(middle)[1] < z_height:
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)


def lower_outer_rows_between(z_start, z_end, samples):
    """Sample the exact support oval between two heights, inclusive."""
    if samples < 5:
        raise ValueError('support-oval sample count is too low')
    alpha_start = alpha_for_height(z_start)
    alpha_end = alpha_for_height(z_end)
    rows = []
    for index in range(samples):
        alpha = alpha_start + (alpha_end - alpha_start) * index / (samples - 1)
        radius, z = stability.upright_boundary_point(alpha)
        if index == 0:
            z = z_start
        elif index == samples - 1:
            z = z_end
        rows.append({'r': radius, 'z': z, 'kind': 'outer'})
    return rows


def profile_rows(profile, samples_per_segment, kind):
    """Subdivide a piecewise-linear meridian profile in ascending z order."""
    rows = []
    for segment, ((z0, r0), (z1, r1)) in enumerate(zip(profile, profile[1:])):
        start = 0 if segment == 0 else 1
        for step in range(start, samples_per_segment + 1):
            t = step / samples_per_segment
            rows.append({
                'z': z0 + (z1 - z0) * t,
                'r': r0 + (r1 - r0) * t,
                'kind': kind,
            })
    return rows


def profile_segment(profile, z_start, z_end):
    """Return exact knots plus interpolated endpoints inside [z_start,z_end]."""
    if z_end < z_start:
        raise ValueError('profile segment endpoints are reversed')
    points = []

    def radius_at(z):
        for (za, ra), (zb, rb) in zip(profile, profile[1:]):
            if za - 1e-12 <= z <= zb + 1e-12:
                if zb == za:
                    return rb
                return ra + (rb - ra) * (z - za) / (zb - za)
        raise ValueError('z outside profile')

    points.append((z_start, radius_at(z_start)))
    for z, radius in profile:
        if z_start < z < z_end:
            points.append((z, radius))
    if z_end != z_start:
        points.append((z_end, radius_at(z_end)))
    cleaned = []
    for point in points:
        if cleaned and abs(cleaned[-1][0] - point[0]) < 1e-12:
            cleaned[-1] = point
        else:
            cleaned.append(point)
    return tuple(points)


def cavity_radius_at(z):
    return profile_segment(p.CAVITY_PROFILE, z, z)[0][1]


def cavity_rows_between(z_start, z_end, samples_per_segment=4, kind='cavity'):
    return profile_rows(profile_segment(p.CAVITY_PROFILE, z_start, z_end), samples_per_segment, kind)


def copy_transformed(mesh, transform):
    copied = IndexedMesh(weld_digits=9)
    mapping = {}
    for index, vertex in enumerate(mesh.vertices):
        mapping[index] = copied.add_vertex(transform(vertex))
    for a, b, c in mesh.faces:
        copied.add_face(mapping[a], mapping[b], mapping[c])
    return copied


def finish_part(mesh, label, transform=None):
    printable = copy_transformed(mesh, transform) if transform is not None else mesh
    oriented, volumes, components = orient_closed_mesh(printable.vertices, printable.faces, label)
    printable.faces = oriented
    return {
        'mesh': printable,
        'metrics': mesh_metrics(printable.vertices, printable.faces),
        'component_volumes': volumes,
        'components': components,
    }


def build_lower_rolling_base(segments=p.LOWER_RING_SEGMENTS, alpha_samples=p.LOWER_ALPHA_SAMPLES):
    """Lower rolling base, inverted onto its horizontal split plane for printing."""
    if segments < 72:
        raise ValueError('lower ring segments must be at least 72')
    split = p.LOWER_SPLIT_Z_MM
    rows = lower_outer_rows_between(0.0, split, alpha_samples)
    cavity_ascending = cavity_rows_between(p.CAVITY_APEX_Z_MM, split, 8)
    rows.append({'r': cavity_ascending[-1]['r'], 'z': split, 'kind': 'cavity'})
    for row in reversed(cavity_ascending[:-1]):
        rows.append(dict(row))
    mesh = IndexedMesh(weld_digits=9)
    add_revolved_closed_profile(mesh, rows, segments)
    result = finish_part(mesh, 'lower rolling base', lambda v: (v[0], v[1], split - v[2]))
    result['print_orientation'] = 'inverted on the horizontal lower-shell split plane; flip before assembly'
    return result


def build_lower_equator_shell(segments=p.LOWER_RING_SEGMENTS, alpha_samples=p.LOWER_ALPHA_SAMPLES):
    """Upper lower-shell piece, printed upright on the horizontal split plane."""
    if segments < 72:
        raise ValueError('lower ring segments must be at least 72')
    split = p.LOWER_SPLIT_Z_MM
    top = p.LOWER_HEIGHT_MM
    rows = lower_outer_rows_between(split, top, alpha_samples)
    recess_inner = p.ALIGNMENT_RECESS_INNER_RADIUS_MM
    recess_outer = p.ALIGNMENT_RECESS_OUTER_RADIUS_MM
    recess_depth = p.ALIGNMENT_RECESS_DEPTH_MM
    rows.extend([
        {'r': recess_outer, 'z': top, 'kind': 'alignment-top'},
        {'r': recess_outer, 'z': top - recess_depth, 'kind': 'alignment-recess'},
        {'r': recess_inner, 'z': top - recess_depth, 'kind': 'alignment-recess'},
        {'r': recess_inner, 'z': top, 'kind': 'alignment-top'},
        {'r': p.CAVITY_RADIUS_MM, 'z': top, 'kind': 'cavity'},
    ])
    cavity_ascending = cavity_rows_between(split, top, 4)
    for row in reversed(cavity_ascending[:-1]):
        rows.append(dict(row))
    mesh = IndexedMesh(weld_digits=9)
    add_revolved_closed_profile(mesh, rows, segments)
    result = finish_part(mesh, 'lower equator shell', lambda v: (v[0], v[1], v[2] - split))
    result['print_orientation'] = 'upright on the horizontal lower-shell split plane'
    return result


def ribbed_radius(row, theta):
    radius = row['r']
    if radius == 0.0 or row.get('kind') != 'outer':
        return radius
    z = row['z']
    envelope = smoothstep(4.0, 9.0, z) * (1.0 - smoothstep(31.0, 37.0, z))
    lobe = (0.5 + 0.5 * math.cos(p.CROWN_RIB_COUNT * theta)) ** 1.65
    return radius + p.CROWN_RIB_AMPLITUDE_MM * envelope * lobe


def crown_recess_rows_at_base():
    recess_inner = p.ALIGNMENT_RECESS_INNER_RADIUS_MM
    recess_outer = p.ALIGNMENT_RECESS_OUTER_RADIUS_MM
    depth = p.ALIGNMENT_RECESS_DEPTH_MM
    return [
        {'r': recess_inner, 'z': 0.0, 'kind': 'alignment-bottom'},
        {'r': recess_inner, 'z': depth, 'kind': 'alignment-recess'},
        {'r': recess_outer, 'z': depth, 'kind': 'alignment-recess'},
        {'r': recess_outer, 'z': 0.0, 'kind': 'alignment-bottom'},
    ]


def build_crown_lower_skirt(segments=p.CROWN_RING_SEGMENTS, samples_per_segment=p.CROWN_PROFILE_SAMPLES_PER_SEGMENT):
    """Hollow ribbed crown skirt, inverted onto its flat cap split plane."""
    if segments < 72 or segments % p.CROWN_RIB_COUNT:
        raise ValueError('crown segments must be at least 72 and divisible by the rib count')
    rows = profile_rows(p.CROWN_SKIRT_OUTER_PROFILE, samples_per_segment, 'outer')
    inner = profile_rows(p.CROWN_SKIRT_INNER_PROFILE, samples_per_segment, 'inner')
    rows.extend(reversed(inner))
    rows.extend(crown_recess_rows_at_base())
    mesh = IndexedMesh(weld_digits=9)
    add_revolved_closed_profile(mesh, rows, segments, ribbed_radius)
    split = p.CROWN_SPLIT_Z_MM
    result = finish_part(mesh, 'crown lower skirt', lambda v: (v[0], v[1], split - v[2]))
    result['print_orientation'] = 'inverted on the horizontal crown split plane; flip before assembly'
    return result


def build_crown_upper_cap(segments=p.CROWN_RING_SEGMENTS, samples_per_segment=p.CROWN_PROFILE_SAMPLES_PER_SEGMENT):
    """Solid ribbed upper crown cap, printed upright on the crown split plane."""
    if segments < 72 or segments % p.CROWN_RIB_COUNT:
        raise ValueError('crown segments must be at least 72 and divisible by the rib count')
    split = p.CROWN_SPLIT_Z_MM
    cap_rows = profile_rows(p.CROWN_CAP_OUTER_PROFILE, samples_per_segment, 'outer')
    rows = [
        {'r': 0.0, 'z': split, 'kind': 'cap-axis-bottom'},
        {'r': cap_rows[0]['r'], 'z': split, 'kind': 'outer'},
    ]
    rows.extend(cap_rows[1:])
    rows.append({'r': 0.0, 'z': p.CROWN_HEIGHT_MM, 'kind': 'cap-axis-top'})
    mesh = IndexedMesh(weld_digits=9)
    add_revolved_closed_profile(mesh, rows, segments, ribbed_radius)
    result = finish_part(mesh, 'crown upper cap', lambda v: (v[0], v[1], v[2] - split))
    result['print_orientation'] = 'upright on the horizontal crown split plane'
    return result


def build_alignment_ring(segments=p.RING_SEGMENTS):
    """Flat annular alignment ring with no snap or interference feature."""
    thickness = p.ALIGNMENT_RING_THICKNESS_MM
    rows = [
        {'r': p.ALIGNMENT_RING_INNER_RADIUS_MM, 'z': 0.0, 'kind': 'ring'},
        {'r': p.ALIGNMENT_RING_OUTER_RADIUS_MM, 'z': 0.0, 'kind': 'ring'},
        {'r': p.ALIGNMENT_RING_OUTER_RADIUS_MM, 'z': thickness, 'kind': 'ring'},
        {'r': p.ALIGNMENT_RING_INNER_RADIUS_MM, 'z': thickness, 'kind': 'ring'},
    ]
    mesh = IndexedMesh(weld_digits=9)
    add_revolved_closed_profile(mesh, rows, segments)
    result = finish_part(mesh, 'alignment ring')
    result['print_orientation'] = 'flat annular ring on the bed'
    return result


def build_ballast_containment_plug(segments=p.RING_SEGMENTS):
    """Flat cylindrical ballast plug, printed upright and bonded after filling."""
    rows = [
        {'r': 0.0, 'z': 0.0, 'kind': 'plug'},
        {'r': p.BALLAST_PLUG_RADIUS_MM, 'z': 0.0, 'kind': 'plug'},
        {'r': p.BALLAST_PLUG_RADIUS_MM, 'z': p.BALLAST_PLUG_THICKNESS_MM, 'kind': 'plug'},
        {'r': 0.0, 'z': p.BALLAST_PLUG_THICKNESS_MM, 'kind': 'plug'},
    ]
    mesh = IndexedMesh(weld_digits=9)
    add_revolved_closed_profile(mesh, rows, segments)
    result = finish_part(mesh, 'ballast containment plug')
    result['print_orientation'] = 'flat cylindrical plug on the bed'
    return result


def cradle_rows(radial_samples=p.CRADLE_RADIAL_SAMPLES):
    rows = [
        {'r': 0.0, 'z': 0.0, 'kind': 'bottom-axis'},
        {'r': p.CRADLE_RADIUS_MM, 'z': 0.0, 'kind': 'bottom'},
        {'r': p.CRADLE_RADIUS_MM, 'z': p.CRADLE_HEIGHT_MM, 'kind': 'outer-rim'},
        {'r': p.CRADLE_RADIUS_MM - 4.0, 'z': p.CRADLE_HEIGHT_MM, 'kind': 'rim-shoulder'},
    ]
    rim_radius = p.CRADLE_RADIUS_MM - 4.0
    rise = p.CRADLE_HEIGHT_MM - p.CRADLE_CENTER_HEIGHT_MM
    for index in range(1, radial_samples + 1):
        t = index / radial_samples
        radius = rim_radius * (1.0 - t)
        z = p.CRADLE_CENTER_HEIGHT_MM + rise * (radius / rim_radius) ** 2
        rows.append({'r': radius, 'z': z, 'kind': 'inspection-cup'})
    return rows


def build_cradle(segments=p.CRADLE_RING_SEGMENTS):
    """Flat-base round inspection cradle with a shallow concave support cup."""
    mesh = IndexedMesh(weld_digits=9)
    add_revolved_closed_profile(mesh, cradle_rows(), segments)
    result = finish_part(mesh, 'flat-base inspection cradle')
    result['print_orientation'] = 'upright flat base on the bed'
    return result


def alignment_fit_audit():
    radial_inner = p.ALIGNMENT_RING_INNER_RADIUS_MM - p.ALIGNMENT_RECESS_INNER_RADIUS_MM
    radial_outer = p.ALIGNMENT_RECESS_OUTER_RADIUS_MM - p.ALIGNMENT_RING_OUTER_RADIUS_MM
    return {
        'joint_type': 'separate flat annular alignment ring in stepped recesses; no snap interference',
        'radial_clearances_mm': {
            'inner_cylindrical': radial_inner,
            'outer_cylindrical': radial_outer,
        },
        'minimum_radial_clearance_mm': min(radial_inner, radial_outer),
        'nominal_snap_interference_mm': 0.0,
        'maximum_rigid_insertion_interference_mm': 0.0,
        'alignment_axial_clearance_mm': p.ALIGNMENT_AXIAL_CLEARANCE_MM,
        'alignment_ring_inner_radius_mm': p.ALIGNMENT_RING_INNER_RADIUS_MM,
        'alignment_ring_outer_radius_mm': p.ALIGNMENT_RING_OUTER_RADIUS_MM,
        'alignment_recess_inner_radius_mm': p.ALIGNMENT_RECESS_INNER_RADIUS_MM,
        'alignment_recess_outer_radius_mm': p.ALIGNMENT_RECESS_OUTER_RADIUS_MM,
        'alignment_recess_depth_mm': p.ALIGNMENT_RECESS_DEPTH_MM,
        'collision_volume_mm3': 0.0,
    }


def _point_segment_distance_2d(point, a, b):
    px, py = point
    ax, ay = a
    bx, by = b
    dx = bx - ax
    dy = by - ay
    denominator = dx * dx + dy * dy
    if denominator == 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denominator))
    x = ax + t * dx
    y = ay + t * dy
    return math.hypot(px - x, py - y)


def polyline_minimum_distance(profile_a, profile_b):
    """Conservative exact polyline proximity screen in the meridian plane."""
    best = float('inf')
    best_data = None
    segments_a = list(zip(profile_a, profile_a[1:]))
    segments_b = list(zip(profile_b, profile_b[1:]))
    for a0, a1 in segments_a:
        for b0, b1 in segments_b:
            candidates = [
                (_point_segment_distance_2d(a0, b0, b1), a0, b0, b1),
                (_point_segment_distance_2d(a1, b0, b1), a1, b0, b1),
                (_point_segment_distance_2d(b0, a0, a1), b0, a0, a1),
                (_point_segment_distance_2d(b1, a0, a1), b1, a0, a1),
            ]
            for distance, point, seg0, seg1 in candidates:
                if distance < best:
                    best = distance
                    best_data = {'point': point, 'segment': (seg0, seg1)}
    return best, best_data


def wall_audit():
    crown_wall, crown_location = polyline_minimum_distance(
        tuple((z, r) for z, r in p.CROWN_SKIRT_OUTER_PROFILE),
        tuple((z, r) for z, r in p.CROWN_SKIRT_INNER_PROFILE),
    )
    inner_at_recess_bottom = cavity_inner_radius_at_crown_z(p.ALIGNMENT_RECESS_DEPTH_MM)
    crown_recess_ligament = p.ALIGNMENT_RECESS_INNER_RADIUS_MM - inner_at_recess_bottom
    return {
        'crown_minimum_true_meridian_wall_mm': crown_wall,
        'crown_minimum_true_wall_location': crown_location,
        'crown_nominal_wall_requirement_mm': p.FDM_MIN_WALL_MM,
        'crown_recess_inner_ligament_mm': crown_recess_ligament,
        'lower_bottom_plug_mm': p.CAVITY_APEX_Z_MM,
        'lower_alignment_outer_ligament_mm': p.LOWER_EQUATOR_RADIUS_MM - p.ALIGNMENT_RECESS_OUTER_RADIUS_MM,
        'alignment_ring_radial_width_mm': p.ALIGNMENT_RING_OUTER_RADIUS_MM - p.ALIGNMENT_RING_INNER_RADIUS_MM,
        'minimum_designed_wall_mm': min(
            crown_wall,
            crown_recess_ligament,
            p.CAVITY_APEX_Z_MM,
            p.LOWER_EQUATOR_RADIUS_MM - p.ALIGNMENT_RECESS_OUTER_RADIUS_MM,
            p.ALIGNMENT_RING_OUTER_RADIUS_MM - p.ALIGNMENT_RING_INNER_RADIUS_MM,
        ),
    }


def cavity_inner_radius_at_crown_z(z):
    for (z0, r0), (z1, r1) in zip(p.CROWN_SKIRT_INNER_PROFILE, p.CROWN_SKIRT_INNER_PROFILE[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    raise ValueError('crown z outside inner profile')
