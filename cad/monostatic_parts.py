"""Parametric printable solids for MonostaticBalanceLab."""

import math

import monostatic_params as p
import stability
from meshlib import (
    IndexedMesh,
    circular_loop,
    mesh_metrics,
    orient_closed_mesh,
    polygon_radius_for_clearance,
)
from planar_triangulate import signed_area, triangulate_face_with_holes


def smoothstep(edge0, edge1, value):
    if value <= edge0:
        return 0.0
    if value >= edge1:
        return 1.0
    t = (value - edge0) / (edge1 - edge0)
    return t * t * (3.0 - 2.0 * t)


def regular_loop(center, radius, segments, clockwise=False, compensate_polygon=False):
    direction = -1.0 if clockwise else 1.0
    use_radius = polygon_radius_for_clearance(radius, segments) if compensate_polygon else radius
    points = []
    angles = []
    for index in range(segments):
        angle = direction * math.tau * index / segments
        angles.append(angle)
        points.append((center[0] + use_radius * math.cos(angle), center[1] + use_radius * math.sin(angle)))
    return {'points': points, 'angles': angles, 'center': center, 'radius': use_radius, 'ideal_radius': radius}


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


def add_revolved_open_profile(mesh, rows, segments, radius_func=None):
    """Add an open meridian strip; boundary closure is caller-controlled."""
    rings = [_row_vertex(mesh, row, segments, radius_func) for row in rows]
    for index in range(len(rings) - 1):
        _stitch_rows(mesh, rings[index], rings[index + 1])
    return rings


def add_revolved_closed_profile(mesh, rows, segments, radius_func=None):
    """Revolve a closed simple meridian profile, with axis degeneracies handled."""
    if len(rows) < 3:
        raise ValueError('closed revolved profile needs at least three rows')
    rings = [_row_vertex(mesh, row, segments, radius_func) for row in rows]
    for index in range(len(rings)):
        _stitch_rows(mesh, rings[index], rings[(index + 1) % len(rings)])
    return rings


def lower_outer_rows(alpha_samples=p.LOWER_ALPHA_SAMPLES):
    if alpha_samples < 9:
        raise ValueError('alpha sample count is too low')
    rows = []
    for index in range(alpha_samples):
        alpha = 0.5 * math.pi * index / (alpha_samples - 1)
        x, z = stability.upright_boundary_point(alpha)
        rows.append({'r': x, 'z': z, 'kind': 'outer'})
    if abs(rows[-1]['z'] - p.LOWER_HEIGHT_MM) > 1.0e-9:
        raise AssertionError('support-oval equator height mismatch')
    return rows


def lower_cavity_rows(cone_samples=17):
    rows = [{'r': p.CAVITY_RADIUS_MM, 'z': p.LOWER_HEIGHT_MM, 'kind': 'cavity'}]
    # A few vertical rows preserve a clean cylindrical wall even at coarse output.
    for step in range(1, 5):
        z = p.LOWER_HEIGHT_MM + (p.CAVITY_WALL_BOTTOM_Z_MM - p.LOWER_HEIGHT_MM) * step / 4
        rows.append({'r': p.CAVITY_RADIUS_MM, 'z': z, 'kind': 'cavity'})
    for step in range(1, cone_samples + 1):
        t = step / cone_samples
        rows.append({
            'r': p.CAVITY_RADIUS_MM * (1.0 - t),
            'z': p.CAVITY_WALL_BOTTOM_Z_MM + (p.CAVITY_APEX_Z_MM - p.CAVITY_WALL_BOTTOM_Z_MM) * t,
            'kind': 'cavity-floor',
        })
    return rows


def socket_centers():
    return [
        (p.PIN_CENTER_RADIUS_MM * math.cos(angle), p.PIN_CENTER_RADIUS_MM * math.sin(angle))
        for angle in p.PIN_ANGLES_RAD
    ]


def socket_profile_depth_radius():
    return (
        (0.0, p.SOCKET_ENTRY_RADIUS_MM),
        (p.SOCKET_RIM_DEPTH_MM, p.SOCKET_ENTRY_RADIUS_MM),
        (p.SOCKET_GROOVE_START_MM, p.SOCKET_GROOVE_RADIUS_MM),
        (p.SOCKET_TAPER_START_MM, p.SOCKET_GROOVE_RADIUS_MM),
        (p.SOCKET_TAPER_END_MM, p.SOCKET_BOTTOM_RADIUS_MM),
        (p.SOCKET_DEPTH_MM, p.SOCKET_BOTTOM_RADIUS_MM),
    )


def _add_socket_cavity(mesh, hole, opening_indices, segments):
    profile = socket_profile_depth_radius()
    angles = hole['angles']
    center = hole['center']
    rings = [list(opening_indices)]
    for depth, ideal_radius in profile[1:]:
        polygon_radius = polygon_radius_for_clearance(ideal_radius, segments)
        z = p.LOWER_HEIGHT_MM - depth
        ring = []
        for angle in angles:
            ring.append(mesh.add_vertex((
                center[0] + polygon_radius * math.cos(angle),
                center[1] + polygon_radius * math.sin(angle),
                z,
            )))
        rings.append(ring)

    for ring_index in range(len(rings) - 1):
        upper = rings[ring_index]
        lower = rings[ring_index + 1]
        for index in range(segments):
            following = (index + 1) % segments
            mesh.add_quad(upper[index], upper[following], lower[following], lower[index])

    bottom = rings[-1]
    bottom_z = p.LOWER_HEIGHT_MM - p.SOCKET_DEPTH_MM
    center_index = mesh.add_vertex((center[0], center[1], bottom_z))
    for index in range(segments):
        following = (index + 1) % segments
        mesh.add_face(bottom[index], bottom[following], center_index)


def build_lower_shell(segments=p.LOWER_RING_SEGMENTS, alpha_samples=p.LOWER_ALPHA_SAMPLES):
    """Watertight lower high-fill shell with ballast cavity and three sockets."""
    if segments < 48 or segments % p.PIN_COUNT != 0:
        raise ValueError('lower ring segments must be at least 48 and divisible by three')
    mesh = IndexedMesh(weld_digits=9)
    outer_rings = add_revolved_open_profile(mesh, lower_outer_rows(alpha_samples), segments)
    cavity_rings = add_revolved_open_profile(mesh, lower_cavity_rows(), segments)

    # Triangulate the flat top annulus while leaving the central ballast cavity
    # and three precision snap-socket openings truly open.
    outer_loop = regular_loop((0.0, 0.0), p.LOWER_EQUATOR_RADIUS_MM, segments, clockwise=False)
    cavity_loop = regular_loop((0.0, 0.0), p.CAVITY_RADIUS_MM, segments, clockwise=True)
    centers = socket_centers()
    socket_loops = [
        regular_loop(center, p.SOCKET_ENTRY_RADIUS_MM, p.PIN_SEGMENTS, clockwise=True, compensate_polygon=True)
        for center in centers
    ]
    planar_points, planar_faces, planar_area = triangulate_face_with_holes(
        outer_loop['points'], [cavity_loop] + socket_loops
    )
    planar_indices = [mesh.add_vertex((x, y, p.LOWER_HEIGHT_MM)) for x, y in planar_points]
    for face in planar_faces:
        mesh.add_face(planar_indices[face[0]], planar_indices[face[1]], planar_indices[face[2]])

    hole_start = len(outer_loop['points']) + len(cavity_loop['points'])
    for hole_number, hole in enumerate(socket_loops):
        opening = [planar_indices[hole_start + offset] for offset in range(p.PIN_SEGMENTS)]
        _add_socket_cavity(mesh, hole, opening, p.PIN_SEGMENTS)
        hole_start += p.PIN_SEGMENTS

    oriented, volumes, components = orient_closed_mesh(mesh.vertices, mesh.faces, 'lower ballast shell')
    mesh.faces = oriented
    return {
        'mesh': mesh,
        'metrics': mesh_metrics(mesh.vertices, mesh.faces),
        'component_volumes': volumes,
        'top_annulus_area_mm2': planar_area,
        'socket_centers_mm': centers,
    }


def _subdivide_profile(profile, samples_per_segment, kind):
    rows = []
    for segment, ((z0, r0), (z1, r1)) in enumerate(zip(profile, profile[1:])):
        start = 0 if segment == 0 else 1
        for step in range(start, samples_per_segment + 1):
            t = step / samples_per_segment
            rows.append({'z': z0 + (z1 - z0) * t, 'r': r0 + (r1 - r0) * t, 'kind': kind})
    return rows


def crown_profile_rows(samples_per_segment=p.CROWN_PROFILE_SAMPLES_PER_SEGMENT):
    outer = _subdivide_profile(p.CROWN_OUTER_PROFILE, samples_per_segment, 'outer')
    inner_forward = _subdivide_profile(p.CROWN_INNER_PROFILE, samples_per_segment, 'inner')
    inner_reverse = list(reversed(inner_forward))
    rows = list(outer)
    # Close the small flat apex pad.  Keeping the pad radius nonzero gives the
    # inverted print a finite first-layer disk instead of a mathematical point.
    rows.append({'z': p.CROWN_HEIGHT_MM, 'r': 0.0, 'kind': 'outer-cap'})
    # The axis-to-axis jump is a zero-area meridian segment.  The two poles are
    # distinct material points separated by crown top thickness.
    rows.extend(inner_reverse)
    # Remove exact consecutive duplicates, while preserving the bottom annulus
    # closing segment from inner radius to outer radius.
    cleaned = []
    for row in rows:
        if cleaned and abs(cleaned[-1]['z'] - row['z']) < 1e-12 and abs(cleaned[-1]['r'] - row['r']) < 1e-12:
            continue
        cleaned.append(dict(row))
    return cleaned


def ribbed_radius(row, theta):
    radius = row['r']
    if radius == 0.0:
        return 0.0
    z = row['z']
    envelope = smoothstep(4.0, 9.0, z) * (1.0 - smoothstep(31.0, 37.0, z))
    lobe = (0.5 + 0.5 * math.cos(p.CROWN_RIB_COUNT * theta)) ** 1.65
    return radius + p.CROWN_RIB_AMPLITUDE_MM * envelope * lobe


def _pin_profile_rows():
    rows = [{'z': z, 'r': radius, 'kind': 'pin-outer'} for z, radius in p.PIN_OUTER_PROFILE]
    for z, _radius in reversed(p.PIN_OUTER_PROFILE):
        rows.append({'z': z, 'r': p.PIN_INNER_RADIUS_MM, 'kind': 'pin-inner'})
    cleaned = []
    for row in rows:
        if cleaned and abs(cleaned[-1]['z'] - row['z']) < 1e-12 and abs(cleaned[-1]['r'] - row['r']) < 1e-12:
            continue
        cleaned.append(row)
    return cleaned


def build_one_pin_assembly(center, segments=p.PIN_SEGMENTS):
    """Build one pin in sculpture assembly coordinates (nose below crown)."""
    mesh = IndexedMesh(weld_digits=9)
    rows = []
    for row in _pin_profile_rows():
        rows.append({'z': row['z'] - p.PIN_LENGTH_MM, 'r': row['r'], 'kind': row['kind']})
    add_revolved_closed_profile(mesh, rows, segments)
    # Move the axisymmetric pin from the z axis to its threefold layout center.
    for index, vertex in enumerate(mesh.vertices):
        mesh.vertices[index] = (vertex[0] + center[0], vertex[1] + center[1], vertex[2])
    return mesh


def build_crown(segments=p.CROWN_RING_SEGMENTS, samples_per_segment=p.CROWN_PROFILE_SAMPLES_PER_SEGMENT):
    """Hollow ribbed crown in inverted print orientation with integral pins.

    In the STL z=0 is the crown apex support plane.  The seating rim lies at
    z=CROWN_HEIGHT and the pins extend upward; after printing, the crown is
    flipped over for assembly.  This orientation makes the hollow shell printable
    as an open bowl and avoids unsupported downward pins.
    """
    if segments < 72 or segments % p.CROWN_RIB_COUNT != 0:
        raise ValueError('crown segments must be at least 72 and divisible by the rib count')
    shell_assembly = IndexedMesh(weld_digits=9)
    rows = crown_profile_rows(samples_per_segment)
    add_revolved_closed_profile(shell_assembly, rows, segments, ribbed_radius)

    combined = IndexedMesh(weld_digits=9)
    # Invert the shell into print orientation: z_print = H - z_assembly.
    for vertex in shell_assembly.vertices:
        combined.add_vertex((vertex[0], vertex[1], p.CROWN_HEIGHT_MM - vertex[2]))
    index_map = list(range(len(shell_assembly.vertices)))
    for a, b, c in shell_assembly.faces:
        combined.add_face(index_map[a], index_map[b], index_map[c])

    for center in socket_centers():
        pin = build_one_pin_assembly(center, p.PIN_SEGMENTS)
        # Invert pin coordinates into print orientation while copying.
        mapping = {}
        for index, vertex in enumerate(pin.vertices):
            mapping[index] = combined.add_vertex((vertex[0], vertex[1], p.CROWN_HEIGHT_MM - vertex[2]))
        for a, b, c in pin.faces:
            combined.add_face(mapping[a], mapping[b], mapping[c])

    oriented, volumes, components = orient_closed_mesh(combined.vertices, combined.faces, 'ribbed crown with pins')
    combined.faces = oriented
    return {
        'mesh': combined,
        'metrics': mesh_metrics(combined.vertices, combined.faces),
        'component_volumes': volumes,
        'pin_centers_mm': socket_centers(),
        'print_orientation': 'inverted bowl; flip before assembly',
    }


def cradle_rows(radial_samples=p.CRADLE_RADIAL_SAMPLES):
    rows = [
        {'r': 0.0, 'z': 0.0, 'kind': 'bottom-axis'},
        {'r': p.CRADLE_RADIUS_MM, 'z': 0.0, 'kind': 'bottom'},
        {'r': p.CRADLE_RADIUS_MM, 'z': p.CRADLE_HEIGHT_MM, 'kind': 'outer-rim'},
        {'r': p.CRADLE_RADIUS_MM - 4.0, 'z': p.CRADLE_HEIGHT_MM, 'kind': 'rim-shoulder'},
    ]
    # Concave inspection cup z=center+(rim-center)*(r/rim)^2, sampled inward.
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
    oriented, volumes, components = orient_closed_mesh(mesh.vertices, mesh.faces, 'flat-base inspection cradle')
    mesh.faces = oriented
    return {
        'mesh': mesh,
        'metrics': mesh_metrics(mesh.vertices, mesh.faces),
        'component_volumes': volumes,
    }


def socket_fit_audit():
    clearances = dict(p.SNAP_RADIAL_CLEARANCES_MM)
    return {
        'radial_clearances_mm': clearances,
        'minimum_radial_clearance_mm': min(clearances.values()),
        'nominal_barb_deflection_mm': p.SNAP_DEFLECTION_MM,
        'socket_depth_mm': p.SOCKET_DEPTH_MM,
        'pin_length_mm': p.PIN_LENGTH_MM,
        'pin_embed_mm': p.PIN_EMBED_MM,
        'pin_total_length_mm': p.PIN_TOTAL_LENGTH_MM,
        'bottom_travel_clearance_mm': p.SOCKET_DEPTH_MM - p.PIN_LENGTH_MM,
        'pin_center_radius_mm': p.PIN_CENTER_RADIUS_MM,
        'socket_center_radius_mm': p.PIN_CENTER_RADIUS_MM,
    }


def wall_audit():
    crown_wall = min(
        outer_r - inner_r
        for (outer_z, outer_r), (inner_z, inner_r) in zip(p.CROWN_OUTER_PROFILE, p.CROWN_INNER_PROFILE)
        if outer_z == inner_z
    )
    return {
        'crown_minimum_profile_radial_wall_mm': crown_wall,
        'crown_nominal_wall_requirement_mm': p.FDM_MIN_WALL_MM,
        'lower_bottom_plug_mm': p.CAVITY_APEX_Z_MM,
        'lower_socket_outer_ligament_mm': p.LOWER_EQUATOR_RADIUS_MM - (p.PIN_CENTER_RADIUS_MM + p.SOCKET_GROOVE_RADIUS_MM),
        'pin_minimum_annular_wall_mm': min(p.PIN_STEM_RADIUS_MM, p.PIN_NOSE_RADIUS_MM) - p.PIN_INNER_RADIUS_MM,
        'minimum_designed_wall_mm': min(crown_wall, p.CAVITY_APEX_Z_MM, min(p.PIN_STEM_RADIUS_MM, p.PIN_NOSE_RADIUS_MM) - p.PIN_INNER_RADIUS_MM),
    }
