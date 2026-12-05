"""Comprehensive deterministic verification suite for MonostaticBalanceLab.

Uses only the Python standard library.  Run from the project root with:
    python3 -m unittest
"""

import hashlib
import json
import math
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / 'cad'
STL = ROOT / 'stl'
sys.path.insert(0, str(CAD))

import monostatic_params as p
import monostatic_parts as mp
import stability

EXPECTED_STL_FILES = {
    'lower_rolling_base.stl',
    'lower_equator_shell.stl',
    'crown_lower_skirt.stl',
    'crown_upper_cap.stl',
    'alignment_ring.stl',
    'ballast_containment_plug.stl',
    'inspection_cradle.stl',
}


def read_binary_stl(path):
    data = path.read_bytes()
    if len(data) < 84 or (len(data) - 84) % 50:
        raise AssertionError(path.name + ': invalid binary STL byte length')
    declared = struct.unpack('<I', data[80:84])[0]
    if declared != (len(data) - 84) // 50:
        raise AssertionError(path.name + ': triangle count does not match byte length')
    triangles = []
    offset = 84
    for _ in range(declared):
        normal = struct.unpack_from('<3f', data, offset)
        offset += 12
        vertices = []
        for _ in range(3):
            vertices.append(struct.unpack_from('<3f', data, offset))
            offset += 12
        attribute = struct.unpack_from('<H', data, offset)[0]
        offset += 2
        triangles.append({'normal': normal, 'vertices': vertices, 'attribute': attribute})
    return {'data': data, 'count': declared, 'triangles': triangles, 'header': data[:80]}


def sub3(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross3(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def norm3(a):
    return math.sqrt(sum(x * x for x in a))


def geometric_normal_area(vertices):
    a, b, c = vertices
    vector = cross3(sub3(b, a), sub3(c, a))
    twice_area = norm3(vector)
    if twice_area == 0.0:
        raise AssertionError('degenerate triangle')
    return tuple(component / twice_area for component in vector), twice_area / 2.0


def signed_volume(vertices):
    a, b, c = vertices
    return (
        a[0] * (b[1] * c[2] - b[2] * c[1])
        - a[1] * (b[0] * c[2] - b[2] * c[0])
        + a[2] * (b[0] * c[1] - b[1] * c[0])
    ) / 6.0


def stl_volume(mesh):
    return sum(signed_volume(triangle['vertices']) for triangle in mesh['triangles'])


def stl_bounds(mesh):
    points = [vertex for triangle in mesh['triangles'] for vertex in triangle['vertices']]
    return tuple((min(point[i] for point in points), max(point[i] for point in points)) for i in range(3))


def edge_incidence(mesh):
    edges = {}
    for triangle in mesh['triangles']:
        vertices = triangle['vertices']
        for index in range(3):
            edge = tuple(sorted((vertices[index], vertices[(index + 1) % 3])))
            edges[edge] = edges.get(edge, 0) + 1
    return edges


def connected_shell_count(mesh):
    parent = list(range(len(mesh['triangles'])))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(a, b):
        ra = find(a)
        rb = find(b)
        if ra != rb:
            parent[rb] = ra

    owners = {}
    for face_index, triangle in enumerate(mesh['triangles']):
        for vertex in triangle['vertices']:
            owners.setdefault(vertex, []).append(face_index)
    for face_indices in owners.values():
        for other in face_indices[1:]:
            union(face_indices[0], other)
    return len({find(index) for index in range(len(mesh['triangles']))})


def bed_overhang_metrics(mesh):
    zmin = min(vertex[2] for triangle in mesh['triangles'] for vertex in triangle['vertices'])
    bed_area = 0.0
    over45_area = 0.0
    maximum_angle = 0.0
    for triangle in mesh['triangles']:
        normal, area = geometric_normal_area(triangle['vertices'])
        nx, ny, nz = normal
        z_centroid = sum(vertex[2] for vertex in triangle['vertices']) / 3.0
        if all(abs(vertex[2] - zmin) < 1e-5 for vertex in triangle['vertices']) and nz < -0.5:
            bed_area += area
        if nz < -1e-10:
            angle = math.degrees(math.atan2(-nz, math.hypot(nx, ny)))
            maximum_angle = max(maximum_angle, angle)
            if z_centroid > zmin + 1e-6 and angle > 45.0 + 1e-9:
                over45_area += area
    return {
        'zmin': zmin,
        'bed_area_mm2': bed_area,
        'over45_area_mm2': over45_area,
        'maximum_downward_angle_deg': maximum_angle,
    }


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def point_segment_distance_2d(point, a, b):
    px, py = point
    ax, ay = a
    bx, by = b
    dx = bx - ax
    dy = by - ay
    denominator = dx * dx + dy * dy
    if denominator == 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / denominator))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def polyline_minimum_distance(profile_a, profile_b):
    best = float('inf')
    for a0, a1 in zip(profile_a, profile_a[1:]):
        for b0, b1 in zip(profile_b, profile_b[1:]):
            for point, seg0, seg1 in (
                (a0, b0, b1), (a1, b0, b1),
                (b0, a0, a1), (b1, a0, a1),
            ):
                best = min(best, point_segment_distance_2d(point, seg0, seg1))
    return best


def crown_wall_from_binary_stl(mesh):
    """Reconstruct the rib-valley meridian wall directly from binary STL vertices.

    Rib valleys occur exactly at theta=pi/8 in the deterministic tessellation.
    The inner wall is unribbed, so those vertices expose the minimum outer
    meridian and the opposing smooth inner meridian in one planar stencil.
    """
    target = math.pi / 8.0
    rows = {}
    for triangle in mesh['triangles']:
        for x, y, z_print in triangle['vertices']:
            angle = math.atan2(y, x)
            if angle < 0.0:
                angle += math.tau
            difference = abs(((angle - target + math.pi) % math.tau) - math.pi)
            if difference < math.radians(0.3):
                z_assembly = p.CROWN_SPLIT_Z_MM - z_print
                key = round(z_assembly, 4)
                rows.setdefault(key, set()).add(round(math.hypot(x, y), 4))

    inner = []
    outer = []

    def predict(series, z):
        if len(series) < 2:
            return series[-1][1]
        (z0, r0), (z1, r1) = series[-2:]
        return r1 + (r1 - r0) * (z - z1) / (z1 - z0)

    for z in sorted(rows, reverse=True):
        if z <= p.ALIGNMENT_RECESS_DEPTH_MM:
            continue
        radii = sorted(rows[z])
        if len(radii) >= 2:
            inner.append((z, radii[0]))
            outer.append((z, radii[-1]))
            continue
        if not inner or not outer:
            continue
        radius = radii[0]
        inner_distance = abs(radius - predict(inner, z))
        outer_distance = abs(radius - predict(outer, z))
        (inner if inner_distance < outer_distance else outer).append((z, radius))

    inner = list(reversed(inner))
    outer = list(reversed(outer))
    return {
        'inner': inner,
        'outer': outer,
        'minimum_distance_mm': polyline_minimum_distance(inner, outer),
    }


class ExactStabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.certificate = stability.stability_certificate()

    def test_positive_metacentric_height_and_exact_types(self):
        cert = self.certificate
        self.assertGreater(cert['metacentric_height_gm_mm'], 0.0)
        self.assertIsInstance(cert['z_cm_exact'], Fraction)
        self.assertIsInstance(cert['metacentric_height_gm_exact'], Fraction)
        self.assertAlmostEqual(cert['metacentric_height_gm_mm'], 9.664862388965837, places=12)
        self.assertAlmostEqual(cert['z_cm_mm'], 34.73513761103416, places=12)
        self.assertAlmostEqual(stability.R_theta(0.0) - cert['z_cm_mm'], cert['metacentric_height_gm_mm'], places=12)

    def test_curvature_is_exact_positive_and_bounded(self):
        for index in range(721):
            theta = -math.pi + math.tau * index / 720
            expected = p.SUPPORT_RADIUS_MM - 3.0 * p.SUPPORT_EPSILON_MM * math.cos(2.0 * theta)
            self.assertAlmostEqual(stability.curvature_radius(theta), expected, places=13)
            self.assertGreater(stability.curvature_radius(theta), 44.0)
        self.assertAlmostEqual(stability.curvature_radius(0.0), 44.4, places=12)
        self.assertAlmostEqual(stability.curvature_radius(math.pi / 2), 51.6, places=12)

    def test_support_boundary_and_evolute_reference_points(self):
        bottom = stability.upright_boundary_point(0.0)
        self.assertAlmostEqual(bottom[0], 0.0, places=13)
        self.assertAlmostEqual(bottom[1], 0.0, places=13)
        equator = stability.upright_boundary_point(math.pi / 2)
        self.assertAlmostEqual(equator[0], p.LOWER_EQUATOR_RADIUS_MM, places=12)
        self.assertAlmostEqual(equator[1], p.LOWER_HEIGHT_MM, places=12)
        evolute = stability.evolute_point(0.0)
        self.assertAlmostEqual(evolute[0], 0.0, places=12)
        self.assertAlmostEqual(evolute[1], stability.curvature_radius(0.0), places=12)

    def test_exact_derivative_factorization(self):
        zcm = self.certificate['z_cm_mm']
        a = p.LOWER_HEIGHT_MM - zcm
        worst = 0.0
        for index in range(1441):
            theta = -math.pi + math.tau * index / 1440
            direct = -2.0 * p.SUPPORT_EPSILON_MM * math.sin(2.0 * theta) + a * math.sin(theta)
            factored = math.sin(theta) * (a - 4.0 * p.SUPPORT_EPSILON_MM * math.cos(theta))
            worst = max(worst, abs(direct - factored))
        self.assertLess(worst, 2e-11)

    def test_exact_energy_excess_factorization(self):
        zcm = self.certificate['z_cm_mm']
        a = p.LOWER_HEIGHT_MM - zcm
        upright = stability.potential_height(0.0, zcm)
        worst = 0.0
        for index in range(1441):
            theta = -math.pi + math.tau * index / 1440
            half = theta * 0.5
            exact_excess = 2.0 * math.sin(half) ** 2 * (a - 4.0 * p.SUPPORT_EPSILON_MM * math.cos(half) ** 2)
            observed = stability.potential_height(theta, zcm) - upright
            worst = max(worst, abs(observed - exact_excess))
            if abs(math.sin(half)) > 1e-8:
                self.assertGreater(observed, 0.0)
        self.assertLess(worst, 2e-10)

    def test_exact_extrema_values_and_second_derivatives(self):
        cert = self.certificate
        zcm = cert['z_cm_mm']
        a = cert['cm_below_support_origin_a_mm']
        upright = stability.potential_height(0.0, zcm)
        inverted = stability.potential_height(math.pi, zcm)
        self.assertAlmostEqual(upright, zcm, places=13)
        self.assertAlmostEqual(inverted, p.LOWER_HEIGHT_MM + a, places=13)
        self.assertAlmostEqual(inverted - upright, 2.0 * a, places=12)
        self.assertGreater(cert['stable_second_derivative_mm'], 0.0)
        self.assertLess(cert['unstable_second_derivative_mm'], 0.0)
        self.assertAlmostEqual(cert['stable_second_derivative_mm'], cert['metacentric_height_gm_mm'], places=12)

    def test_unique_equilibrium_certificate_and_sample_audit(self):
        cert = self.certificate
        self.assertGreater(cert['unique_equilibrium_ratio'], 1.0)
        self.assertEqual(cert['stable_equilibrium_theta'], 0.0)
        self.assertAlmostEqual(cert['unstable_equilibrium_theta'], math.pi)
        audit = stability.sample_energy_audit(1441)
        self.assertAlmostEqual(audit['minimum_sample'][1], 0.0, delta=0.005)
        self.assertAlmostEqual(abs(audit['maximum_sample'][1]), math.pi, delta=0.005)
        self.assertAlmostEqual(audit['energy_barrier_height_mm'], 2.0 * cert['cm_below_support_origin_a_mm'], places=10)

    def test_piecewise_cavity_fill_and_plug_zone_are_exact(self):
        cavity = stability.cavity_volume_moment()
        ballast = stability.ballast_fill_volume_moment()
        self.assertGreater(cavity['volume_mm3'], ballast['volume_mm3'])
        self.assertLess(ballast['fill_top_z_mm'], p.LOWER_HEIGHT_MM - p.BALLAST_PLUG_THICKNESS_MM)
        self.assertAlmostEqual(ballast['fill_fraction'], p.BALLAST_VERTICAL_FILL_FRACTION, places=12)
        reference = stability.frustum_profile_volume_moment([(0.0, 0.0), (6.0, 3.0)])
        self.assertEqual(reference['volume_coefficient'], Fraction(18))
        self.assertEqual(reference['moment_coefficient'] / reference['volume_coefficient'], Fraction(9, 2))

    def test_mass_budget_is_lowballast_dominated_and_bounded(self):
        budget = self.certificate['mass_budget']
        by_name = {component['name']: component for component in budget['components']}
        ballast = by_name['settled immobilized ballast fill inside cavity']
        skirt = by_name['hollow ribbed crown skirt including rib mass margin']
        cap = by_name['solid-envelope crown cap at declared effective infill']
        crown_mass = skirt['mass_g'] + cap['mass_g']
        self.assertGreater(ballast['mass_g'], crown_mass * 1.5)
        self.assertLess(ballast['centroid_z_mm'], skirt['centroid_z_mm'] * 0.5)
        self.assertGreater(budget['total_mass_g'], 200.0)
        self.assertLess(budget['total_mass_g'], 400.0)
        self.assertIn('not a measurement', budget['mass_model_note'])

    def test_frustum_volume_matches_cone_and_cylinder_formulas(self):
        cylinder = stability.frustum_profile_volume_moment([(0.0, 2.0), (5.0, 2.0)])
        self.assertEqual(cylinder['volume_coefficient'], Fraction(20))
        self.assertEqual(cylinder['moment_coefficient'], Fraction(50))
        cone = stability.frustum_profile_volume_moment([(0.0, 0.0), (6.0, 3.0)])
        self.assertEqual(cone['volume_coefficient'], Fraction(18))
        self.assertEqual(cone['moment_coefficient'] / cone['volume_coefficient'], Fraction(9, 2))


class BinaryStlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meshes = {path.name: read_binary_stl(path) for path in sorted(STL.glob('*.stl'))}
        cls.metadata = json.loads((CAD / 'dimensions.json').read_text())

    def test_required_files_exist(self):
        self.assertEqual(set(self.meshes), EXPECTED_STL_FILES)

    def test_binary_stl_structure_normals_and_watertightness(self):
        for name, mesh in self.meshes.items():
            with self.subTest(name=name):
                self.assertEqual(len(mesh['data']), 84 + mesh['count'] * 50)
                self.assertTrue(all(triangle['attribute'] == 0 for triangle in mesh['triangles']))
                edges = edge_incidence(mesh)
                self.assertTrue(edges, name)
                self.assertTrue(all(count == 2 for count in edges.values()), name + ' has non-manifold edges')
                minimum_area = float('inf')
                for triangle in mesh['triangles']:
                    a, b, c = triangle['vertices']
                    geometric = cross3(sub3(b, a), sub3(c, a))
                    twice_area = norm3(geometric)
                    self.assertGreater(twice_area, 2e-8, name + ' has a degenerate triangle')
                    minimum_area = min(minimum_area, twice_area / 2.0)
                    alignment = sum(triangle['normal'][axis] * geometric[axis] / twice_area for axis in range(3))
                    self.assertGreater(alignment, 0.99, name + ' has an inverted STL normal')
                self.assertGreater(minimum_area, 1e-6)

    def test_direct_binary_bed_contact_overhangs_and_single_shells(self):
        for name, mesh in self.meshes.items():
            with self.subTest(name=name):
                metrics = bed_overhang_metrics(mesh)
                self.assertAlmostEqual(metrics['zmin'], 0.0, places=5, msg=name + ' does not sit on z=0')
                self.assertGreater(metrics['bed_area_mm2'], 200.0, name + ' lacks substantial planar bed contact')
                self.assertEqual(metrics['over45_area_mm2'], 0.0, name + ' has unsupported overhang over 45 degrees')
                self.assertEqual(connected_shell_count(mesh), 1, name + ' is not one connected shell')

    def test_positive_volumes_bounds_and_print_datums(self):
        for name, mesh in self.meshes.items():
            with self.subTest(name=name):
                self.assertGreater(stl_volume(mesh), 0.0)
                bounds = stl_bounds(mesh)
                sizes = [bounds[axis][1] - bounds[axis][0] for axis in range(3)]
                self.assertLessEqual(sizes[0], 180.0 + 1e-6)
                self.assertLessEqual(sizes[1], 180.0 + 1e-6)
                self.assertAlmostEqual(bounds[2][0], 0.0, places=5, msg=name + ' does not sit on z=0')

    def test_metadata_hashes_counts_and_single_component_expectations(self):
        metadata_artifacts = {item['filename']: item for item in self.metadata['artifacts']}
        for name, mesh in self.meshes.items():
            with self.subTest(name=name):
                item = metadata_artifacts[name]
                self.assertEqual(mesh['count'], item['triangles'])
                self.assertEqual(len(mesh['data']), item['bytes'])
                self.assertEqual(sha256(STL / name), item['sha256'])
                self.assertEqual(item['components'], 1)
                self.assertIn('print_orientation', item)

    def test_mesh_volumes_match_exact_envelopes_closely(self):
        lower_mesh_volume = stl_volume(self.meshes['lower_rolling_base.stl']) + stl_volume(self.meshes['lower_equator_shell.stl'])
        lower_analytic = stability.lower_structure_volume_moment()['volume_mm3']
        self.assertLess(abs(lower_mesh_volume - lower_analytic) / lower_analytic, 0.006)
        skirt_mesh_volume = stl_volume(self.meshes['crown_lower_skirt.stl'])
        skirt_analytic = stability.crown_skirt_volume_moment()['volume_mm3']
        self.assertGreater(skirt_mesh_volume, skirt_analytic)
        self.assertLess(skirt_mesh_volume, 1.12 * skirt_analytic)
        cap_mesh_volume = stl_volume(self.meshes['crown_upper_cap.stl'])
        cap_analytic = stability.crown_cap_volume_moment()['volume_mm3']
        self.assertGreater(cap_mesh_volume, cap_analytic)
        self.assertLess(cap_mesh_volume, 1.12 * cap_analytic)

    def test_direct_binary_crown_minimum_wall_regression(self):
        wall = crown_wall_from_binary_stl(self.meshes['crown_lower_skirt.stl'])
        self.assertGreaterEqual(len(wall['inner']), 25)
        self.assertGreaterEqual(len(wall['outer']), 25)
        self.assertGreaterEqual(wall['minimum_distance_mm'], 1.8)
        self.assertAlmostEqual(wall['minimum_distance_mm'], 2.64, delta=0.04)

    def test_generator_is_byte_deterministic(self):
        before = {path.name: sha256(path) for path in STL.glob('*.stl')}
        with tempfile.TemporaryDirectory() as temporary:
            subprocess.run(
                [sys.executable, str(CAD / 'generate_monostatic.py'), '--output-dir', temporary],
                cwd=str(ROOT), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120,
            )
            for name, original_hash in before.items():
                self.assertEqual(sha256(Path(temporary) / name), original_hash, name + ' is not byte deterministic')

    def test_uniform_scale_cli_writes_scaled_parametric_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            subprocess.run(
                [sys.executable, str(CAD / 'generate_monostatic.py'), '--scale', '1.05',
                 '--lower-segments', '72', '--crown-segments', '72', '--cradle-segments', '72',
                 '--output-dir', temporary],
                cwd=str(ROOT), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120,
            )
            metadata = json.loads((Path(temporary) / 'dimensions.json').read_text())
            self.assertAlmostEqual(metadata['parameters']['design_scale'], 1.05, places=12)
            self.assertAlmostEqual(metadata['parameters']['support_radius_mm'], 1.05 * 48.0, places=9)
            certificate = metadata['stability_certificate']
            default = stability.stability_certificate()
            self.assertGreater(certificate['metacentric_height_gm_mm'], 0.85 * default['metacentric_height_gm_mm'])
            self.assertLess(certificate['metacentric_height_gm_mm'], 1.20 * default['metacentric_height_gm_mm'])
            default_metadata = json.loads((CAD / 'dimensions.json').read_text())
            self.assertEqual(default_metadata['parameters']['design_scale'], 1.0)


class FitAndDesignAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metadata = json.loads((CAD / 'dimensions.json').read_text())

    def test_alignment_joint_clearance_and_zero_interference(self):
        fit = self.metadata['alignment_fit']
        clearances = fit['radial_clearances_mm']
        self.assertGreaterEqual(fit['minimum_radial_clearance_mm'], 0.35 - 1e-9)
        self.assertAlmostEqual(clearances['inner_cylindrical'], 0.35, places=9)
        self.assertAlmostEqual(clearances['outer_cylindrical'], 0.35, places=9)
        self.assertEqual(fit['nominal_snap_interference_mm'], 0.0)
        self.assertEqual(fit['maximum_rigid_insertion_interference_mm'], 0.0)
        self.assertEqual(fit['collision_volume_mm3'], 0.0)
        self.assertGreaterEqual(fit['alignment_axial_clearance_mm'], 0.25)

    def test_alignment_ring_sits_inside_recess_envelope_without_collision(self):
        radial_inner_clearance = p.ALIGNMENT_RING_INNER_RADIUS_MM - p.ALIGNMENT_RECESS_INNER_RADIUS_MM
        radial_outer_clearance = p.ALIGNMENT_RECESS_OUTER_RADIUS_MM - p.ALIGNMENT_RING_OUTER_RADIUS_MM
        self.assertAlmostEqual(radial_inner_clearance, 0.35, places=12)
        self.assertAlmostEqual(radial_outer_clearance, 0.35, places=12)
        ring_half = 0.5 * p.ALIGNMENT_RING_THICKNESS_MM
        self.assertLessEqual(ring_half, p.ALIGNMENT_RECESS_DEPTH_MM)
        self.assertGreater(2.0 * p.ALIGNMENT_RECESS_DEPTH_MM - p.ALIGNMENT_RING_THICKNESS_MM, 0.0)

    def test_wall_and_ligament_bounds(self):
        walls = self.metadata['wall_audit']
        self.assertGreaterEqual(walls['minimum_designed_wall_mm'], 1.8)
        self.assertGreaterEqual(walls['crown_minimum_true_meridian_wall_mm'], 1.8)
        self.assertGreaterEqual(walls['crown_minimum_true_meridian_wall_mm'], 2.6 - 1e-9)
        self.assertGreaterEqual(walls['crown_recess_inner_ligament_mm'], 1.8)
        self.assertGreaterEqual(walls['lower_bottom_plug_mm'], 1.8)
        self.assertGreater(walls['lower_alignment_outer_ligament_mm'], 1.8)
        self.assertGreaterEqual(walls['alignment_ring_radial_width_mm'], 1.8)

    def test_print_split_datums_are_designated(self):
        orientations = self.metadata['assembly']['print_orientation_by_file']
        self.assertIn('inverted', orientations['lower_rolling_base.stl'])
        self.assertIn('upright', orientations['lower_equator_shell.stl'])
        self.assertIn('inverted', orientations['crown_lower_skirt.stl'])
        self.assertIn('upright', orientations['crown_upper_cap.stl'])
        self.assertEqual(self.metadata['assembly']['lower_split_z_mm'], p.LOWER_SPLIT_Z_MM)
        self.assertEqual(self.metadata['assembly']['crown_split_z_mm'], p.CROWN_SPLIT_Z_MM)

    def test_no_false_homogeneous_geometry_claim_in_metadata(self):
        note = self.metadata['honesty_note'].lower()
        self.assertIn('requires low immobilized ballast', note)
        self.assertIn('not a homogeneous', note)
        self.assertIn('no physical print is claimed', note)


class OfflineStudioTests(unittest.TestCase):
    def test_offline_html_assets_and_csp(self):
        html = (ROOT / 'index.html').read_text()
        self.assertIn("connect-src 'none'", html)
        self.assertIn('src/monostatic-math.js', html)
        self.assertIn('src/app.js', html)
        social_meta = re.compile(
            r'<meta (?:property|name)="(?:og|twitter):[^"]+" content="'
            + re.escape('https://aariv.xyz/monostatic-balance-lab/')
            + r'[^"]*">'
        )
        self.assertEqual(3, len(social_meta.findall(html)))
        canonical_link = re.compile(
            r'<link rel="canonical" href="'
            + re.escape('https://aariv.xyz/monostatic-balance-lab/')
            + r'" />'
        )
        self.assertEqual(1, len(canonical_link.findall(html)))
        for marker in (
            'property="og:title"',
            'property="og:description"',
            'property="og:url" content="https://aariv.xyz/monostatic-balance-lab/"',
            'property="og:image" content="https://aariv.xyz/monostatic-balance-lab/docs/og-preview.png"',
            'name="twitter:card" content="summary_large_image"',
            'name="twitter:image" content="https://aariv.xyz/monostatic-balance-lab/docs/og-preview.png"',
        ):
            self.assertIn(marker, html)
        self.assertNotRegex(canonical_link.sub('', social_meta.sub('', html)), r'https?://')
        for asset in ['styles.css', 'src/monostatic-math.js', 'src/app.js']:
            self.assertTrue((ROOT / asset).is_file(), asset)
        scripts = re.findall(r'<script[^>]+src="([^"]+)"', html)
        self.assertTrue(scripts)
        self.assertTrue(all(script.startswith('./') for script in scripts))
        self.assertNotIn('cdn', html.lower().replace('no cdn', ''))

    def test_no_browser_automation_is_part_of_suite(self):
        source = (ROOT / 'tests/test_suite.py').read_text().lower()
        self.assertNotIn('play' + 'wright', source)
        self.assertNotIn('google chrome' + '.app', source)
        self.assertNotIn('--head' + 'less', source)

    def test_svg_export_and_demo_are_deterministic_in_source(self):
        app = (ROOT / 'src/app.js').read_text()
        mathjs = (ROOT / 'src/monostatic-math.js').read_text()
        self.assertIn('exportSvg', app)
        self.assertIn('toFixed(4)', app)
        self.assertIn('monostatic_support_audit.svg', app)
        self.assertIn('startDemo', app)
        self.assertIn('cancelDemo', app)
        self.assertIn('selfTest', mathjs)
        self.assertNotIn('Math.random', app + mathjs)
        self.assertNotIn('Date.now', app + mathjs)
        self.assertNotIn('fetch(', app + mathjs)
        self.assertNotIn('XMLHttpRequest', app + mathjs)

    def test_javascript_constants_match_python_certificate(self):
        mathjs = (ROOT / 'src/monostatic-math.js').read_text()
        cert = stability.stability_certificate()

        def javascript_constant(name):
            match = re.search(
                r'(?<![A-Za-z0-9_$])' + re.escape(name) + r'\s*:\s*(-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)',
                mathjs,
            )
            self.assertIsNotNone(match, name + ' missing from src/monostatic-math.js')
            return float(match.group(1))

        self.assertAlmostEqual(javascript_constant('zCm'), cert['z_cm_mm'], delta=1e-9)
        self.assertAlmostEqual(javascript_constant('gm'), cert['metacentric_height_gm_mm'], delta=1e-9)
        self.assertAlmostEqual(javascript_constant('massG'), cert['mass_budget']['total_mass_g'], delta=1e-9)


class DocumentationHonestyTests(unittest.TestCase):
    def test_required_honesty_boundaries_are_present(self):
        readme = (ROOT / 'README.md').read_text()
        worksheet = (ROOT / 'INSTRUCTABLES_WORKSHEET.md').read_text()
        for text in (readme, worksheet):
            self.assertIn('CAD-render-only honesty boundary', text)
            self.assertIn('not a homogeneous', text.lower())
            self.assertIn('ballast', text.lower())
        self.assertIn('not a homogeneous mono-monostatic Gömböc', readme)
        self.assertIn('Self-righting requires low ballast', readme)
        self.assertIn('Do not describe it as a homogeneous Gömböc', worksheet)

    def test_no_hardcoded_local_paths_or_pii_patterns(self):
        filenames = ['README.md', 'INSTRUCTABLES_WORKSHEET.md', 'index.html', 'cad/monostatic_reference.scad']
        combined = '\n'.join((ROOT / name).read_text() for name in filenames)
        self.assertNotIn('/Users/', combined)
        self.assertNotIn('/home/', combined)
        self.assertNotRegex(combined, r'[A-Za-z]:\\\\Users')
        self.assertNotRegex(combined, r'\b[\w.+-]+@[\w-]+\.[\w.]+\b')
        self.assertNotIn('Manish', combined)
        self.assertNotIn('Patel', combined)

    def test_no_fabricated_physical_print_claims(self):
        readme = (ROOT / 'README.md').read_text().lower()
        worksheet = (ROOT / 'INSTRUCTABLES_WORKSHEET.md').read_text().lower()
        forbidden = [
            'i printed the', 'we printed the', 'i measured the printed',
            'photograph of the actual print shows', 'physical print succeeded',
            'contest has been submitted', 'entry was submitted', 'registered for the contest',
        ]
        for phrase in forbidden:
            self.assertNotIn(phrase, readme)
            self.assertNotIn(phrase, worksheet)
        self.assertIn('no physical printing', readme)
        self.assertIn('do not invent values', worksheet)

    def test_local_only_and_no_submission_language(self):
        readme = (ROOT / 'README.md').read_text().lower()
        html = (ROOT / 'index.html').read_text().lower()
        self.assertIn('local-only', readme)
        self.assertIn('does not submit, register, upload, deploy, or transmit', readme)
        self.assertIn('no cdn', html)
        self.assertIn('submission', html)
        self.assertIn('registration', html)

    def test_openscad_reference_is_marked_nonauthoritative(self):
        scad = (CAD / 'monostatic_reference.scad').read_text()
        self.assertIn('inspection reference', scad)
        self.assertIn('generate_monostatic.py', scad)
        self.assertIn('not the validated mesh writer', scad)
        self.assertIn('Honesty note', scad)


if __name__ == '__main__':
    unittest.main()
