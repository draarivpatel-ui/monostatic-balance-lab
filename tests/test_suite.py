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


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ExactStabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.certificate = stability.stability_certificate()

    def test_positive_metacentric_height_and_exact_types(self):
        cert = self.certificate
        self.assertGreater(cert['metacentric_height_gm_mm'], 0.0)
        self.assertIsInstance(cert['z_cm_exact'], Fraction)
        self.assertIsInstance(cert['metacentric_height_gm_exact'], Fraction)
        self.assertAlmostEqual(cert['metacentric_height_gm_mm'], 14.970011864812635, places=12)
        self.assertAlmostEqual(cert['z_cm_mm'], 29.429988135187365, places=12)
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
        self.assertAlmostEqual(upright, cert['upright_potential_height_mm'], places=12)
        self.assertAlmostEqual(inverted, cert['inverted_potential_height_mm'], places=12)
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

    def test_cavity_cone_centroid_uses_three_quarters_from_apex(self):
        cavity = stability.cavity_volume_moment()
        apex = float(p.CAVITY_APEX_Z_MM)
        wall = float(p.CAVITY_WALL_BOTTOM_Z_MM)
        expected_cone_centroid = apex + 0.75 * (wall - apex)
        self.assertAlmostEqual(expected_cone_centroid, 15.5, places=12)
        # The complete cavity centroid is above the cone centroid because the
        # larger cylindrical upper cavity pulls it upward.
        self.assertGreater(cavity['centroid_z_mm'], expected_cone_centroid)
        self.assertLess(cavity['centroid_z_mm'], p.LOWER_HEIGHT_MM)

    def test_outer_volume_degenerates_to_exact_hemisphere(self):
        exact = stability.outer_half_oval_volume_moment(48.0, 0.0)
        self.assertEqual(exact['volume_coefficient'], Fraction(2 * 48 ** 3, 3))
        self.assertEqual(exact['centroid_z'], Fraction(5 * 48, 8))
        perturbed = stability.outer_half_oval_volume_moment()
        self.assertGreater(perturbed['volume_mm3'], 200000.0)
        self.assertLess(perturbed['centroid_z_mm'], p.LOWER_HEIGHT_MM)

    def test_mass_budget_is_lowballast_dominated_and_bounded(self):
        budget = self.certificate['mass_budget']
        by_name = {component['name']: component for component in budget['components']}
        ballast = by_name['settled ballast fill inside cavity']
        crown = by_name['hollow ribbed crown shell including rib mass margin']
        self.assertGreater(ballast['mass_g'], crown['mass_g'] * 3.0)
        self.assertLess(ballast['centroid_z_mm'], crown['centroid_z_mm'] * 0.5)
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
        self.assertEqual(set(self.meshes), {'lower_ballast_shell.stl', 'upper_ribbed_crown.stl', 'inspection_cradle.stl'})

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

    def test_positive_volumes_bounds_and_print_datums(self):
        for name, mesh in self.meshes.items():
            with self.subTest(name=name):
                self.assertGreater(stl_volume(mesh), 0.0)
                bounds = stl_bounds(mesh)
                sizes = [bounds[axis][1] - bounds[axis][0] for axis in range(3)]
                self.assertLessEqual(sizes[0], 180.0 + 1e-6)
                self.assertLessEqual(sizes[1], 180.0 + 1e-6)
                self.assertAlmostEqual(bounds[2][0], 0.0, places=5, msg=name + ' does not sit on z=0')
        crown_size = [stl_bounds(self.meshes['upper_ribbed_crown.stl'])[axis][1] - stl_bounds(self.meshes['upper_ribbed_crown.stl'])[axis][0] for axis in range(3)]
        self.assertAlmostEqual(crown_size[2], 44.2, delta=0.02)

    def test_metadata_hashes_counts_and_component_expectations(self):
        metadata_artifacts = {item['filename']: item for item in self.metadata['artifacts']}
        expected_components = {
            'lower_ballast_shell.stl': 1,
            'upper_ribbed_crown.stl': 4,
            'inspection_cradle.stl': 1,
        }
        for name, mesh in self.meshes.items():
            with self.subTest(name=name):
                item = metadata_artifacts[name]
                self.assertEqual(mesh['count'], item['triangles'])
                self.assertEqual(len(mesh['data']), item['bytes'])
                self.assertEqual(sha256(STL / name), item['sha256'])
                self.assertEqual(item['components'], expected_components[name])

    def test_lower_mesh_volume_matches_exact_envelope_closely(self):
        mesh_volume = stl_volume(self.meshes['lower_ballast_shell.stl'])
        analytic = stability.lower_structure_volume_moment()['volume_mm3']
        self.assertLess(abs(mesh_volume - analytic) / analytic, 0.006)
        crown_volume = stl_volume(self.meshes['upper_ribbed_crown.stl'])
        self.assertGreater(crown_volume, stability.crown_shell_volume_moment()['volume_mm3'])
        self.assertLess(crown_volume, 1.08 * stability.crown_shell_volume_moment()['volume_mm3'])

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
            self.assertAlmostEqual(certificate['metacentric_height_gm_mm'], 1.05 * 14.970011864812635, places=8)
            self.assertGreater(certificate['metacentric_height_gm_mm'], 0.0)
            default_metadata = json.loads((CAD / 'dimensions.json').read_text())
            self.assertEqual(default_metadata['parameters']['design_scale'], 1.0)


class FitAndDesignAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metadata = json.loads((CAD / 'dimensions.json').read_text())

    def test_snap_clearance_bounds(self):
        fit = self.metadata['snap_fit']
        clearances = fit['radial_clearances_mm']
        self.assertGreaterEqual(fit['minimum_radial_clearance_mm'], 0.35 - 1e-9)
        self.assertGreaterEqual(clearances['stem_entry'], 0.35 - 1e-9)
        self.assertGreaterEqual(clearances['barb_groove'], 0.35 - 1e-9)
        self.assertGreaterEqual(clearances['nose_bottom'], 0.40 - 1e-9)
        self.assertAlmostEqual(fit['bottom_travel_clearance_mm'], 0.60, places=9)
        self.assertGreater(fit['nominal_barb_deflection_mm'], 0.10)
        self.assertEqual(fit['pin_center_radius_mm'], fit['socket_center_radius_mm'])
        self.assertAlmostEqual(fit['pin_embed_mm'], 0.35, places=9)

    def test_wall_and_ligament_bounds(self):
        walls = self.metadata['wall_audit']
        self.assertGreaterEqual(walls['minimum_designed_wall_mm'], 2.4)
        self.assertGreaterEqual(walls['pin_minimum_annular_wall_mm'], 2.4)
        self.assertGreaterEqual(walls['crown_minimum_profile_radial_wall_mm'], 2.5 - 1e-9)
        self.assertGreaterEqual(walls['lower_bottom_plug_mm'], 8.0)
        self.assertGreater(walls['lower_socket_outer_ligament_mm'], 2.4)

    def test_socket_geometry_is_blind_and_cavity_is_open(self):
        self.assertLess(p.SOCKET_DEPTH_MM, p.LOWER_HEIGHT_MM - p.CAVITY_APEX_Z_MM)
        self.assertGreater(p.CAVITY_RADIUS_MM, p.SOCKET_GROOVE_RADIUS_MM * 4.0)
        centers = mp.socket_centers()
        self.assertEqual(len(centers), 3)
        for x, y in centers:
            self.assertAlmostEqual(math.hypot(x, y), p.PIN_CENTER_RADIUS_MM, places=12)

    def test_ballast_fill_and_cavity_are_in_lower_half(self):
        ballast = stability.ballast_fill_volume_moment()
        self.assertLess(ballast['centroid_z_mm'], 0.5 * p.LOWER_HEIGHT_MM)
        self.assertLess(ballast['fill_top_z_mm'], p.LOWER_HEIGHT_MM)
        cavity = stability.cavity_volume_moment()
        self.assertGreater(cavity['volume_mm3'], ballast['volume_mm3'])

    def test_no_false_homogeneous_geometry_claim_in_metadata(self):
        note = self.metadata['honesty_note'].lower()
        self.assertIn('requires low ballast', note)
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
        for marker in (
            'property="og:title"',
            'property="og:description"',
            'property="og:url" content="https://aariv.xyz/monostatic-balance-lab/"',
            'property="og:image" content="https://aariv.xyz/monostatic-balance-lab/docs/og-preview.png"',
            'name="twitter:card" content="summary_large_image"',
            'name="twitter:image" content="https://aariv.xyz/monostatic-balance-lab/docs/og-preview.png"',
        ):
            self.assertIn(marker, html)
        self.assertNotRegex(social_meta.sub('', html), r'https?://')
        for asset in ['styles.css', 'src/monostatic-math.js', 'src/app.js']:
            self.assertTrue((ROOT / asset).is_file(), asset)
        scripts = re.findall(r'<script[^>]+src="([^"]+)"', html)
        self.assertTrue(scripts)
        self.assertTrue(all(script.startswith('./') for script in scripts))
        self.assertNotIn('cdn', html.lower().replace('no cdn', ''))

    def test_browser_studio_boots_and_selftest_passes(self):
        chrome = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        if not chrome.is_file():
            self.skipTest('headless Chrome is not installed on this machine')
        with tempfile.TemporaryDirectory() as profile:
            result = subprocess.run(
                [str(chrome), '--headless', '--disable-gpu', '--no-first-run',
                 '--user-data-dir=' + profile, '--virtual-time-budget=1800',
                 '--dump-dom', 'file://' + str(ROOT / 'index.html')],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=25,
            )
        self.assertEqual(result.returncode, 0, result.stderr[-1000:])
        self.assertIn('PASS', result.stdout)
        self.assertIn('Start 30-second demo', result.stdout)
        self.assertIn('Export deterministic SVG studio', result.stdout)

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
        self.assertIn('zCm: %.15f' % cert['z_cm_mm'], mathjs)
        self.assertIn('gm: %.15f' % cert['metacentric_height_gm_mm'], mathjs)
        self.assertIn('massG: %.13f' % cert['mass_budget']['total_mass_g'], mathjs)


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
