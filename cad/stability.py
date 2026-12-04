"""Exact support-function rolling stability model for MonostaticBalanceLab.

The mathematics here is a planar convex-support reduction of the ballasted
sculpture.  It is intentionally honest about scope: it is not a proof that the
decorative three-dimensional crown is a homogeneous mono-monostatic Gömböc.
The exactness claim applies to the declared support function and mass budget.

Conventions
-----------
* z=0 is the upright supporting plane/contact point.
* alpha measures the contact outward-normal direction from the body-down axis.
* The support function is h(alpha)=R+epsilon*cos(2 alpha).
* The upright support height is H0=h(0)=R+epsilon.
* The centre of mass is z_CM above the plane.  a=H0-z_CM is the positive
  distance by which the centre of mass lies below the support origin.
"""

import math
from fractions import Fraction

import monostatic_params as p


def frac(value):
    """Exact rational conversion for terminating decimal design values."""
    return Fraction(str(value))


def support_h(theta, radius=p.SUPPORT_RADIUS_MM, epsilon=p.SUPPORT_EPSILON_MM):
    return radius + epsilon * math.cos(2.0 * theta)


def support_hp(theta, radius=p.SUPPORT_RADIUS_MM, epsilon=p.SUPPORT_EPSILON_MM):
    return -2.0 * epsilon * math.sin(2.0 * theta)


def support_hpp(theta, radius=p.SUPPORT_RADIUS_MM, epsilon=p.SUPPORT_EPSILON_MM):
    return -4.0 * epsilon * math.cos(2.0 * theta)


def curvature_radius(theta, radius=p.SUPPORT_RADIUS_MM, epsilon=p.SUPPORT_EPSILON_MM):
    """Exact radius of curvature rho=h+h'' of the support-function contour."""
    return radius - 3.0 * epsilon * math.cos(2.0 * theta)


def R_theta(theta, radius=p.SUPPORT_RADIUS_MM, epsilon=p.SUPPORT_EPSILON_MM):
    """Alias matching the differential-geometry notation R(theta)."""
    return curvature_radius(theta, radius, epsilon)


def boundary_point(theta, radius=p.SUPPORT_RADIUS_MM, epsilon=p.SUPPORT_EPSILON_MM):
    """Meridian boundary point in body coordinates, origin at support centre.

    The returned coordinates are (x,z), with z positive toward the crown.
    At theta=0 the point is the bottom contact point (0,-H0).
    """
    h = support_h(theta, radius, epsilon)
    hp = support_hp(theta, radius, epsilon)
    s = math.sin(theta)
    c = math.cos(theta)
    return (h * s + hp * c, -h * c + hp * s)


def upright_boundary_point(theta, radius=p.SUPPORT_RADIUS_MM, epsilon=p.SUPPORT_EPSILON_MM):
    """Boundary point translated so the upright bottom point has z=0."""
    x, z = boundary_point(theta, radius, epsilon)
    return (x, z + radius + epsilon)


def evolute_point(theta, radius=p.SUPPORT_RADIUS_MM, epsilon=p.SUPPORT_EPSILON_MM):
    """Centre-of-curvature/evolute point in upright z=0 contact coordinates."""
    x, z = upright_boundary_point(theta, radius, epsilon)
    rho = curvature_radius(theta, radius, epsilon)
    # n=(sin theta,-cos theta) is the outward normal.  The centre of curvature
    # of this convex clockwise-oriented meridian is rho units along -n.
    nx = math.sin(theta)
    nz = -math.cos(theta)
    return (x - rho * nx, z - rho * nz)


def _sin3_cos_integral(n):
    """Exact int_0^(pi/2) sin(alpha)^3 cos(alpha)^n d alpha for integer n>=0."""
    if n < 0:
        raise ValueError('negative cosine exponent')
    # u=cos(alpha): integral is int_0^1 (1-u^2)u^n du.
    return Fraction(1, n + 1) - Fraction(1, n + 3)


def _integrate_sin3_polynomial(coefficients, shift=0):
    """Integrate sin^3(alpha) * sum_k coefficients[k] cos(alpha)^(2k+shift)."""
    total = Fraction(0)
    for power, coefficient in enumerate(coefficients):
        if coefficient:
            total += coefficient * _sin3_cos_integral(2 * power + shift)
    return total


def outer_half_oval_volume_moment(radius=p.SUPPORT_RADIUS_MM, epsilon=p.SUPPORT_EPSILON_MM):
    """Exact volume and z first moment of the lower half-oval envelope.

    Returns coefficients multiplying pi.  The height integration interval is
    alpha in [0,pi/2], so the solid extends from the bottom contact point to
    the equator plane.  Fractions preserve exact rational arithmetic for the
    terminating-decimal design dimensions.
    """
    r = frac(radius)
    e = frac(epsilon)
    # x = sin(a)*(R-eps-2eps*cos^2(a))
    # dz/da = sin(a)*(R+3eps-6eps*cos^2(a))
    a0 = r - e
    b0 = r + 3 * e
    q1 = -2 * e
    q2 = -6 * e
    # (a0+q1 q)^2 (b0+q2 q), where q=cos^2(alpha).
    a2 = a0 * a0
    coefficients = [
        a2 * b0,
        (2 * a0 * q1) * b0 + a2 * q2,
        (q1 * q1) * b0 + (2 * a0 * q1) * q2,
        (q1 * q1) * q2,
    ]
    volume_coefficient = _integrate_sin3_polynomial(coefficients, 0)
    height0 = r + e
    # z_abs = H0-(R+3eps)cos(a)+2eps cos(a)^3.
    moment_coefficient = (
        height0 * _integrate_sin3_polynomial(coefficients, 0)
        - (r + 3 * e) * _integrate_sin3_polynomial(coefficients, 1)
        + 2 * e * _integrate_sin3_polynomial(coefficients, 3)
    )
    if volume_coefficient <= 0 or moment_coefficient <= 0:
        raise ValueError('outer half-oval exact integrals must be positive')
    return {
        'volume_coefficient': volume_coefficient,
        'moment_coefficient': moment_coefficient,
        'volume_mm3': float(math.pi * volume_coefficient),
        'moment_mm4': float(math.pi * moment_coefficient),
        'centroid_z': moment_coefficient / volume_coefficient,
        'centroid_z_mm': float(moment_coefficient / volume_coefficient),
        'height_mm': float(height0),
        'equator_radius_mm': float(r - e),
    }


def frustum_profile_volume_moment(profile):
    """Exact pi-coefficients for a solid of revolution with linear r(z).

    profile is a sequence of (z,radius), strictly increasing in z.  Each
    segment is a conical frustum.  The returned moment is about z=0.
    """
    points = [(frac(z), frac(r)) for z, r in profile]
    if len(points) < 2:
        raise ValueError('profile needs at least two points')
    volume = Fraction(0)
    moment = Fraction(0)
    last_z = None
    for (z0, r0), (z1, r1) in zip(points, points[1:]):
        h = z1 - z0
        if h <= 0:
            raise ValueError('profile z coordinates must strictly increase')
        dr = r1 - r0
        # pi*h*int_0^1 (z0+h*x)*(r0+dr*x)^2 dx.
        inner = (
            z0 * r0 * r0
            + z0 * r0 * dr
            + h * r0 * r0 / 2
            + z0 * dr * dr / 3
            + 2 * h * r0 * dr / 3
            + h * dr * dr / 4
        )
        volume += h * (r0 * r0 + r0 * r1 + r1 * r1) / 3
        moment += h * inner
        last_z = z1
    if volume < 0 or moment < 0:
        raise ValueError('invalid negative frustum profile integral')
    return {'volume_coefficient': volume, 'moment_coefficient': moment}


def _properties_from_coefficients(volume_coefficient, moment_coefficient):
    if volume_coefficient <= 0:
        raise ValueError('volume coefficient must be positive')
    centroid = moment_coefficient / volume_coefficient
    return {
        'volume_coefficient': volume_coefficient,
        'moment_coefficient': moment_coefficient,
        'volume_mm3': float(math.pi * volume_coefficient),
        'moment_mm4': float(math.pi * moment_coefficient),
        'centroid_z': centroid,
        'centroid_z_mm': float(centroid),
    }


def cavity_volume_moment():
    """Exact empty ballast-cavity volume/moment, including cone and cylinder."""
    h_top = frac(p.LOWER_HEIGHT_MM)
    radius = frac(p.CAVITY_RADIUS_MM)
    z_wall = frac(p.CAVITY_WALL_BOTTOM_Z_MM)
    z_apex = frac(p.CAVITY_APEX_Z_MM)
    cylinder_height = h_top - z_wall
    cone_height = z_wall - z_apex
    if cylinder_height <= 0 or cone_height <= 0:
        raise ValueError('bad cavity dimensions')
    cylinder_volume = radius * radius * cylinder_height
    cylinder_moment = radius * radius * (h_top * h_top - z_wall * z_wall) / 2
    cone_volume = radius * radius * cone_height / 3
    cone_centroid = z_apex + 3 * cone_height / 4
    cone_moment = cone_volume * cone_centroid
    return _properties_from_coefficients(cylinder_volume + cone_volume, cylinder_moment + cone_moment)


def ballast_fill_volume_moment(fill_fraction=p.BALLAST_VERTICAL_FILL_FRACTION):
    """Exact settled-ballast volume/moment for bottom-up vertical filling."""
    fraction = frac(fill_fraction)
    if not 0 < fraction < 1:
        raise ValueError('fill fraction must lie strictly inside (0,1)')
    z_apex = frac(p.CAVITY_APEX_Z_MM)
    z_wall = frac(p.CAVITY_WALL_BOTTOM_Z_MM)
    h_top = frac(p.LOWER_HEIGHT_MM)
    radius = frac(p.CAVITY_RADIUS_MM)
    fill_height = fraction * (h_top - z_apex)
    z_fill = z_apex + fill_height
    cone_height = z_wall - z_apex
    volume = radius * radius * cone_height / 3
    moment = volume * (z_apex + 3 * cone_height / 4)
    if z_fill > z_wall:
        cylinder_height = z_fill - z_wall
        cylinder_volume = radius * radius * cylinder_height
        volume += cylinder_volume
        moment += radius * radius * (z_fill * z_fill - z_wall * z_wall) / 2
    elif z_fill < z_wall:
        raise ValueError('the default fill is expected to fill the entire conical floor')
    result = _properties_from_coefficients(volume, moment)
    result['fill_height_mm'] = float(fill_height)
    result['fill_top_z_mm'] = float(z_fill)
    result['fill_fraction'] = float(fraction)
    return result


def socket_void_volume_moment():
    """Exact combined void of the three blind snap sockets in lower coordinates."""
    h_top = frac(p.LOWER_HEIGHT_MM)

    def zz(depth):
        return h_top - frac(depth)

    # z-increasing radial profile from the socket bottom to its mouth.
    profile = [
        (zz(p.SOCKET_DEPTH_MM), p.SOCKET_BOTTOM_RADIUS_MM),
        (zz(p.SOCKET_TAPER_END_MM), p.SOCKET_BOTTOM_RADIUS_MM),
        (zz(p.SOCKET_TAPER_START_MM), p.SOCKET_GROOVE_RADIUS_MM),
        (zz(p.SOCKET_GROOVE_START_MM), p.SOCKET_GROOVE_RADIUS_MM),
        (zz(p.SOCKET_RIM_DEPTH_MM), p.SOCKET_ENTRY_RADIUS_MM),
        (zz(0.0), p.SOCKET_ENTRY_RADIUS_MM),
    ]
    one = frustum_profile_volume_moment(profile)
    volume = one['volume_coefficient'] * p.PIN_COUNT
    moment = one['moment_coefficient'] * p.PIN_COUNT
    return _properties_from_coefficients(volume, moment)


def lower_structure_volume_moment():
    """Exact lower solid before density scaling: half-oval minus cavity/sockets."""
    outer = outer_half_oval_volume_moment()
    cavity = cavity_volume_moment()
    sockets = socket_void_volume_moment()
    return _properties_from_coefficients(
        outer['volume_coefficient'] - cavity['volume_coefficient'] - sockets['volume_coefficient'],
        outer['moment_coefficient'] - cavity['moment_coefficient'] - sockets['moment_coefficient'],
    )


def crown_shell_volume_moment():
    """Exact local hollow crown shell volume/moment from frustum profiles."""
    outer = frustum_profile_volume_moment(p.CROWN_OUTER_PROFILE)
    inner = frustum_profile_volume_moment(p.CROWN_INNER_PROFILE)
    return _properties_from_coefficients(
        outer['volume_coefficient'] - inner['volume_coefficient'],
        outer['moment_coefficient'] - inner['moment_coefficient'],
    )


def pin_volume_moment():
    """Exact local volume/moment of one hollow annular snap-alignment pin."""
    outer = frustum_profile_volume_moment(p.PIN_OUTER_PROFILE)
    bore_radius = frac(p.PIN_INNER_RADIUS_MM)
    length = frac(p.PIN_TOTAL_LENGTH_MM)
    bore_volume = bore_radius * bore_radius * length
    bore_moment = bore_volume * length / 2
    return _properties_from_coefficients(
        outer['volume_coefficient'] - bore_volume,
        outer['moment_coefficient'] - bore_moment,
    )


def default_mass_budget():
    """Return the exact declared mass budget and centre of mass.

    Every volume of revolution has volume pi times a rational coefficient.  The
    common pi factor cancels in z_CM, so z_CM is an exact rational consequence
    of the declared dimensions, density ratios, and infill/mass margins.
    """
    polymer = frac(p.POLYMER_DENSITY_G_MM3)
    lower_density = polymer * frac(p.LOWER_EFFECTIVE_INFILL_FRACTION)
    crown_density = polymer * frac(p.CROWN_RIB_MASS_MARGIN)
    ballast_density = frac(p.BALLAST_BULK_DENSITY_G_MM3)

    lower = lower_structure_volume_moment()
    ballast = ballast_fill_volume_moment()
    crown = crown_shell_volume_moment()
    pin = pin_volume_moment()

    components = []
    lower_weight = lower['volume_coefficient'] * lower_density
    components.append({
        'name': 'lower high-infill shell minus cavity and sockets',
        'volume_coefficient': lower['volume_coefficient'],
        'volume_mm3': lower['volume_mm3'],
        'density_g_mm3': float(lower_density),
        'weight_coefficient': lower_weight,
        'mass_g': float(math.pi * lower_weight),
        'centroid_z_mm_exact': lower['centroid_z'],
        'centroid_z_mm': float(lower['centroid_z']),
    })
    ballast_weight = ballast['volume_coefficient'] * ballast_density
    components.append({
        'name': 'settled ballast fill inside cavity',
        'volume_coefficient': ballast['volume_coefficient'],
        'volume_mm3': ballast['volume_mm3'],
        'density_g_mm3': float(ballast_density),
        'weight_coefficient': ballast_weight,
        'mass_g': float(math.pi * ballast_weight),
        'centroid_z_mm_exact': ballast['centroid_z'],
        'centroid_z_mm': float(ballast['centroid_z']),
        'fill_top_z_mm': ballast['fill_top_z_mm'],
        'fill_fraction': ballast['fill_fraction'],
    })
    crown_weight = crown['volume_coefficient'] * crown_density
    crown_centroid_assembly = frac(p.LOWER_HEIGHT_MM) + crown['centroid_z']
    components.append({
        'name': 'hollow ribbed crown shell including rib mass margin',
        'volume_coefficient': crown['volume_coefficient'],
        'volume_mm3': crown['volume_mm3'],
        'density_g_mm3': float(crown_density),
        'weight_coefficient': crown_weight,
        'mass_g': float(math.pi * crown_weight),
        'centroid_z_mm_exact': crown_centroid_assembly,
        'centroid_z_mm': float(crown_centroid_assembly),
    })
    pin_weight = pin['volume_coefficient'] * polymer
    pin_centroid_assembly = frac(p.LOWER_HEIGHT_MM) - frac(p.PIN_LENGTH_MM) + pin['centroid_z']
    components.append({
        'name': 'three hollow annular crown snap pins',
        'volume_coefficient': pin['volume_coefficient'] * p.PIN_COUNT,
        'volume_mm3': pin['volume_mm3'] * p.PIN_COUNT,
        'density_g_mm3': float(polymer),
        'weight_coefficient': pin_weight * p.PIN_COUNT,
        'mass_g': float(math.pi * pin_weight * p.PIN_COUNT),
        'centroid_z_mm_exact': pin_centroid_assembly,
        'centroid_z_mm': float(pin_centroid_assembly),
    })

    total_weight = sum(component['weight_coefficient'] for component in components)
    weighted_moment = sum(
        component['weight_coefficient'] * component['centroid_z_mm_exact']
        for component in components
    )
    z_cm = weighted_moment / total_weight
    total_mass_g = sum(component['mass_g'] for component in components)
    return {
        'components': components,
        'total_weight_coefficient': total_weight,
        'total_mass_g': total_mass_g,
        'z_cm_exact': z_cm,
        'z_cm_mm': float(z_cm),
        'mass_model_note': 'Exact for the declared idealized frustum/support/cavity mass budget; not a measurement of a physical print.',
    }


def potential_height(theta, z_cm_mm, radius=p.SUPPORT_RADIUS_MM, epsilon=p.SUPPORT_EPSILON_MM):
    """Exact reduced potential height h(theta)-a cos(theta), in millimetres."""
    height0 = radius + epsilon
    a = height0 - z_cm_mm
    return support_h(theta, radius, epsilon) - a * math.cos(theta)


def potential_energy_joule(theta, mass_g, z_cm_mm, radius=p.SUPPORT_RADIUS_MM, epsilon=p.SUPPORT_EPSILON_MM):
    return (mass_g / 1000.0) * p.GRAVITY_M_S2 * potential_height(theta, z_cm_mm, radius, epsilon) / 1000.0


def stability_certificate():
    """Exact differential-geometric stability certificate for the default design."""
    budget = default_mass_budget()
    radius = frac(p.SUPPORT_RADIUS_MM)
    epsilon = frac(p.SUPPORT_EPSILON_MM)
    height0 = radius + epsilon
    z_cm = budget['z_cm_exact']
    a = height0 - z_cm
    gm = (radius - 3 * epsilon) - z_cm  # exactly R(0)-z_CM; algebraically a-4epsilon
    ratio = a / (4 * epsilon)
    certificate = {
        'support_function': 'h(theta)=R+epsilon*cos(2 theta)',
        'curvature_function': 'Rho(theta)=h+hpp=R-3 epsilon cos(2 theta)',
        'potential_height_function': 'Y(theta)=h(theta)-a cos(theta), a=H0-z_CM',
        'derivative_factorization': 'Yprime(theta)=sin(theta)*(a-4 epsilon cos(theta))',
        'second_derivative': 'Ysecond(theta)=-4 epsilon cos(2 theta)+a cos(theta)',
        'radius_mm': float(radius),
        'epsilon_mm': float(epsilon),
        'upright_support_height_mm': float(height0),
        'z_cm_exact': z_cm,
        'z_cm_mm': float(z_cm),
        'cm_below_support_origin_a_exact': a,
        'cm_below_support_origin_a_mm': float(a),
        'metacentric_height_gm_exact': gm,
        'metacentric_height_gm_mm': float(gm),
        'curvature_radius_at_zero_mm': float(radius - 3 * epsilon),
        'curvature_radius_min_mm': float(radius - 3 * epsilon),
        'curvature_radius_max_mm': float(radius + 3 * epsilon),
        'unique_equilibrium_ratio_a_over_4epsilon_exact': ratio,
        'unique_equilibrium_ratio': float(ratio),
        'stable_equilibrium_theta': 0.0,
        'unstable_equilibrium_theta': math.pi,
        'stable_second_derivative_mm': float(gm),
        'unstable_second_derivative_mm': float(-4 * epsilon - a),
        'upright_potential_height_mm': float(z_cm),
        'inverted_potential_height_mm': float(height0 + a),
        'mass_budget': budget,
        'scope_note': 'Exact planar support-function model of the ballasted effective convex envelope; not a claim of homogeneous Gömböc behaviour or a full 3D impact/contact proof.',
    }
    if gm <= 0:
        raise ValueError('default design is not statically self-righting: GM<=0')
    if ratio <= 1:
        raise ValueError('additional equilibria are possible because a/(4 epsilon)<=1')
    if radius <= 3 * epsilon:
        raise ValueError('support contour is not strictly convex')
    return certificate


def sample_energy_audit(sample_count=721):
    """Deterministic numerical audit complementing the exact factorization proof."""
    if sample_count < 9 or sample_count % 2 == 0:
        raise ValueError('sample_count must be odd and at least 9')
    certificate = stability_certificate()
    zcm = certificate['z_cm_mm']
    upright = potential_height(0.0, zcm)
    inverted = potential_height(math.pi, zcm)
    min_observed = (float('inf'), None)
    max_observed = (-float('inf'), None)
    samples = []
    for index in range(sample_count):
        theta = -math.pi + math.tau * index / (sample_count - 1)
        value = potential_height(theta, zcm)
        samples.append((theta, value))
        if value < min_observed[0]:
            min_observed = (value, theta)
        if value > max_observed[0]:
            max_observed = (value, theta)
    return {
        'upright_height_mm': upright,
        'inverted_height_mm': inverted,
        'minimum_sample': min_observed,
        'maximum_sample': max_observed,
        'energy_barrier_height_mm': inverted - upright,
        'samples': samples,
    }
