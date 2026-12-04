/* Offline exact support-function mathematics for MonostaticBalanceLab. */
(function attachMonostaticMath(global) {
  'use strict';

  var P = {
    R: 48.0,
    EPS: 1.2,
    H0: 49.2,
    zCm: 34.735137611034162,
    massG: 292.4968857332883,
    gm: 9.664862388965842,
    crownHeight: 40.0,
    lowerHeight: 49.2,
    alignmentRingInnerRadius: 40.0,
    alignmentRingOuterRadius: 43.0,
    alignmentRingThickness: 3.0,
    gravityMeters: 9.80665
  };
  P.a = P.H0 - P.zCm;

  function supportH(theta) { return P.R + P.EPS * Math.cos(2 * theta); }
  function supportHp(theta) { return -2 * P.EPS * Math.sin(2 * theta); }
  function supportHpp(theta) { return -4 * P.EPS * Math.cos(2 * theta); }
  function curvatureRadius(theta) { return P.R - 3 * P.EPS * Math.cos(2 * theta); }
  function curvature(theta) { return 1 / curvatureRadius(theta); }

  function boundaryPoint(theta) {
    var h = supportH(theta);
    var hp = supportHp(theta);
    var s = Math.sin(theta);
    var c = Math.cos(theta);
    return { x: h * s + hp * c, z: -h * c + hp * s };
  }

  function uprightBoundaryPoint(theta) {
    var q = boundaryPoint(theta);
    return { x: q.x, z: q.z + P.H0 };
  }

  function evolutePoint(theta) {
    var q = uprightBoundaryPoint(theta);
    var rho = curvatureRadius(theta);
    var nx = Math.sin(theta);
    var nz = -Math.cos(theta);
    return { x: q.x - rho * nx, z: q.z - rho * nz };
  }

  function potentialHeight(theta) {
    return supportH(theta) - P.a * Math.cos(theta);
  }

  function potentialEnergyJoule(theta) {
    return (P.massG / 1000) * P.gravityMeters * potentialHeight(theta) / 1000;
  }

  function potentialDerivative(theta) {
    return -2 * P.EPS * Math.sin(2 * theta) + P.a * Math.sin(theta);
  }

  function derivativeFactorization(theta) {
    return Math.sin(theta) * (P.a - 4 * P.EPS * Math.cos(theta));
  }

  function potentialSecondDerivative(theta) {
    return -4 * P.EPS * Math.cos(2 * theta) + P.a * Math.cos(theta);
  }

  function exactEnergyExcess(theta) {
    var half = theta * 0.5;
    var sh = Math.sin(half);
    var ch = Math.cos(half);
    return 2 * sh * sh * (P.a - 4 * P.EPS * ch * ch);
  }

  function sampleEnergy(count) {
    var rows = [];
    var minimum = { theta: 0, value: Infinity };
    var maximum = { theta: 0, value: -Infinity };
    for (var i = 0; i < count; i += 1) {
      var theta = -Math.PI + 2 * Math.PI * i / (count - 1);
      var value = potentialHeight(theta);
      rows.push({ theta: theta, value: value });
      if (value < minimum.value) { minimum = { theta: theta, value: value }; }
      if (value > maximum.value) { maximum = { theta: theta, value: value }; }
    }
    return { rows: rows, minimum: minimum, maximum: maximum };
  }

  function selfTest() {
    var maxDerivativeResidual = 0;
    var maxEnergyResidual = 0;
    var minCurvatureRadius = Infinity;
    var maxCurvatureRadius = 0;
    var upright = potentialHeight(0);
    for (var i = 0; i < 721; i += 1) {
      var theta = -Math.PI + 2 * Math.PI * i / 720;
      maxDerivativeResidual = Math.max(maxDerivativeResidual, Math.abs(potentialDerivative(theta) - derivativeFactorization(theta)));
      maxEnergyResidual = Math.max(maxEnergyResidual, Math.abs((potentialHeight(theta) - upright) - exactEnergyExcess(theta)));
      var rho = curvatureRadius(theta);
      minCurvatureRadius = Math.min(minCurvatureRadius, rho);
      maxCurvatureRadius = Math.max(maxCurvatureRadius, rho);
    }
    var samples = sampleEnergy(1441);
    var ratio = P.a / (4 * P.EPS);
    var checks = {
      positiveGm: P.gm > 0,
      ratioExceedsOne: ratio > 1,
      convex: minCurvatureRadius > 0,
      stableSecondDerivative: potentialSecondDerivative(0) > 0,
      unstableSecondDerivative: potentialSecondDerivative(Math.PI) < 0,
      derivativeFactorizes: maxDerivativeResidual < 2e-11,
      energyFactorizes: maxEnergyResidual < 2e-10,
      uniqueSampleMinimum: Math.abs(samples.minimum.theta) < 0.006,
      uniqueSampleMaximum: Math.abs(Math.abs(samples.maximum.theta) - Math.PI) < 0.006,
      barrierPositive: 2 * P.a > 0
    };
    var pass = Object.keys(checks).every(function each(key) { return checks[key]; });
    return {
      pass: pass,
      checks: checks,
      maxDerivativeResidual: maxDerivativeResidual,
      maxEnergyResidual: maxEnergyResidual,
      minCurvatureRadius: minCurvatureRadius,
      maxCurvatureRadius: maxCurvatureRadius,
      ratio: ratio,
      uprightHeight: upright,
      invertedHeight: potentialHeight(Math.PI),
      barrier: 2 * P.a
    };
  }

  global.MonostaticMath = {
    PARAMS: P,
    supportH: supportH,
    supportHp: supportHp,
    supportHpp: supportHpp,
    curvatureRadius: curvatureRadius,
    curvature: curvature,
    boundaryPoint: boundaryPoint,
    uprightBoundaryPoint: uprightBoundaryPoint,
    evolutePoint: evolutePoint,
    potentialHeight: potentialHeight,
    potentialEnergyJoule: potentialEnergyJoule,
    potentialDerivative: potentialDerivative,
    derivativeFactorization: derivativeFactorization,
    potentialSecondDerivative: potentialSecondDerivative,
    exactEnergyExcess: exactEnergyExcess,
    sampleEnergy: sampleEnergy,
    selfTest: selfTest
  };
}(window));
