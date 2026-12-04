/* Offline MonostaticBalanceLab HTML5 Canvas studio. No network or external library. */
(function attachStudio(global) {
  'use strict';

  var math = global.MonostaticMath;
  var P = math.PARAMS;
  var CROWN_PROFILE = [
    [0.0, 48.0], [5.0, 46.8], [12.0, 43.5], [20.0, 37.5],
    [24.0, 34.5], [28.0, 28.0], [34.0, 16.0], [38.0, 6.0], [40.0, 4.0]
  ];

  var state = {
    theta: -2.35,
    omega: 0,
    damping: 1.15,
    running: true,
    accumulator: 0,
    lastFrame: null,
    simTime: 0,
    inertiaRadius: 68.0,
    demo: {
      active: false,
      startTime: 0,
      saved: null,
      finished: false
    }
  };

  function byId(id) { return document.getElementById(id); }
  function clamp(value, lo, hi) { return Math.max(lo, Math.min(hi, value)); }
  function fixed(value, places) { return Number(value).toFixed(places === undefined ? 3 : places); }
  function rad(degrees) { return degrees * Math.PI / 180; }
  function deg(radians) { return radians * 180 / Math.PI; }

  function rotate(point, angle) {
    var c = Math.cos(angle);
    var s = Math.sin(angle);
    return { x: c * point.x - s * point.z, z: s * point.x + c * point.z };
  }

  function sculptureOutline() {
    var points = [];
    var i;
    var alpha;
    var q;
    for (i = 0; i <= 48; i += 1) {
      alpha = (Math.PI * 0.5) * i / 48;
      q = math.boundaryPoint(alpha);
      points.push({ x: q.x, z: q.z });
    }
    for (i = 1; i < CROWN_PROFILE.length; i += 1) {
      points.push({ x: CROWN_PROFILE[i][1], z: CROWN_PROFILE[i][0] });
    }
    for (i = CROWN_PROFILE.length - 2; i >= 0; i -= 1) {
      points.push({ x: -CROWN_PROFILE[i][1], z: CROWN_PROFILE[i][0] });
    }
    for (i = 48; i >= 0; i -= 1) {
      alpha = (Math.PI * 0.5) * i / 48;
      q = math.boundaryPoint(alpha);
      points.push({ x: -q.x, z: q.z });
    }
    return points;
  }
  var outline = sculptureOutline();

  function rollingFrame(theta) {
    // In the exact support model the world-down direction measured in the body
    // is alpha=theta.  Rotating the body by -theta brings that normal vertical.
    var phi = -theta;
    var contactBody = math.boundaryPoint(theta);
    var contactRotated = rotate(contactBody, phi);
    return {
      phi: phi,
      tx: -contactRotated.x,
      tz: -contactRotated.z,
      contactBody: contactBody,
      contactRotated: contactRotated
    };
  }

  function bodyToWorld(point, frame) {
    var q = rotate(point, frame.phi);
    return { x: q.x + frame.tx, z: q.z + frame.tz };
  }

  function fitCanvas(canvas) {
    var ratio = global.devicePixelRatio || 1;
    var box = canvas.getBoundingClientRect();
    var width = Math.max(300, Math.round((box.width || canvas.width) * ratio));
    var height = Math.max(180, Math.round((box.height || canvas.height) * ratio));
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    return { width: width, height: height, ratio: ratio };
  }

  function line(ctx, a, b, color, width) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width || 1;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
  }

  function drawRolling() {
    var canvas = byId('roll-canvas');
    var ctx = canvas.getContext('2d');
    var size = fitCanvas(canvas);
    var w = size.width;
    var h = size.height;
    var scale = Math.min(w / 132, h / 118);
    var cx = w * 0.5;
    var floorY = h * 0.79;
    var frame = rollingFrame(state.theta);

    function project(point) {
      return { x: cx + point.x * scale, y: floorY - point.z * scale };
    }

    var gradient = ctx.createLinearGradient(0, 0, 0, h);
    gradient.addColorStop(0, '#081522');
    gradient.addColorStop(1, '#0b1e2c');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, w, h);

    ctx.save();
    ctx.globalAlpha = 0.7;
    for (var gx = -6; gx <= 6; gx += 1) {
      var x = cx + gx * 12 * scale;
      line(ctx, { x: x, y: floorY }, { x: x + 18 * scale, y: h }, 'rgba(88,214,255,0.08)', 1);
    }
    ctx.restore();

    ctx.fillStyle = 'rgba(88,214,255,0.08)';
    ctx.fillRect(0, floorY, w, h - floorY);
    line(ctx, { x: 0, y: floorY }, { x: w, y: floorY }, 'rgba(238,248,255,0.72)', 2);

    var screenPoints = outline.map(function each(point) {
      return project(bodyToWorld(point, frame));
    });
    ctx.beginPath();
    ctx.moveTo(screenPoints[0].x, screenPoints[0].y);
    for (var i = 1; i < screenPoints.length; i += 1) {
      ctx.lineTo(screenPoints[i].x, screenPoints[i].y);
    }
    ctx.closePath();
    var bodyGradient = ctx.createLinearGradient(0, h * 0.15, 0, floorY);
    bodyGradient.addColorStop(0, 'rgba(255,138,76,0.90)');
    bodyGradient.addColorStop(0.42, 'rgba(255,176,77,0.82)');
    bodyGradient.addColorStop(0.55, 'rgba(54,174,218,0.91)');
    bodyGradient.addColorStop(1, 'rgba(32,112,169,0.96)');
    ctx.fillStyle = bodyGradient;
    ctx.fill();
    ctx.strokeStyle = 'rgba(238,248,255,0.82)';
    ctx.lineWidth = 1.7;
    ctx.stroke();

    // Schematic crown ribs: meridian lines on the visible silhouette.  The STL
    // ribs are corrugations around the axis of revolution, not extra point masses.
    if (byId('show-crown').checked) {
      ctx.save();
      ctx.strokeStyle = 'rgba(118,38,20,0.40)';
      ctx.lineWidth = 2.2;
      [0.22, 0.5, 0.78].forEach(function eachFraction(fraction) {
        ctx.beginPath();
        for (var j = 1; j < CROWN_PROFILE.length; j += 1) {
          var z = CROWN_PROFILE[j][0];
          var r = CROWN_PROFILE[j][1] * fraction;
          var world = bodyToWorld({ x: r, z: z }, frame);
          var sp = project(world);
          if (j === 1) { ctx.moveTo(sp.x, sp.y); } else { ctx.lineTo(sp.x, sp.y); }
        }
        ctx.stroke();
        ctx.beginPath();
        for (var k = 1; k < CROWN_PROFILE.length; k += 1) {
          var zz = CROWN_PROFILE[k][0];
          var rr = -CROWN_PROFILE[k][1] * fraction;
          var ww = bodyToWorld({ x: rr, z: zz }, frame);
          var pp = project(ww);
          if (k === 1) { ctx.moveTo(pp.x, pp.y); } else { ctx.lineTo(pp.x, pp.y); }
        }
        ctx.stroke();
      });
      ctx.restore();
    }

    // Separate annular alignment-ring schematic in the side projection.
    if (byId('show-alignment').checked) {
      [-1, 1].forEach(function eachSide(side) {
        var inner = bodyToWorld({ x: side * P.alignmentRingInnerRadius, z: 0 }, frame);
        var outer = bodyToWorld({ x: side * P.alignmentRingOuterRadius, z: 0 }, frame);
        line(ctx, project(inner), project(outer), 'rgba(168,240,106,0.90)', 5);
        line(ctx, project(inner), project(outer), 'rgba(5,30,20,0.65)', 1.5);
      });
    }

    var cmWorld = bodyToWorld({ x: 0, z: P.zCm - P.H0 }, frame);
    var cm = project(cmWorld);
    var origin = project(bodyToWorld({ x: 0, z: 0 }, frame));
    var contact = project(bodyToWorld(frame.contactBody, frame));
    ctx.save();
    ctx.setLineDash([6, 5]);
    line(ctx, origin, cm, 'rgba(255,255,255,0.62)', 1.3);
    ctx.restore();
    ctx.fillStyle = '#a8f06a';
    ctx.beginPath();
    ctx.arc(cm.x, cm.y, Math.max(4, 1.7 * scale), 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#ff6bd6';
    ctx.beginPath();
    ctx.arc(contact.x, contact.y, Math.max(3, 1.1 * scale), 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = 'rgba(238,248,255,0.88)';
    ctx.font = Math.max(12, 3.2 * scale) + 'px ui-sans-serif, system-ui';
    ctx.fillText('green: exact mass-budget centre of mass', 18, 28);
    ctx.fillText('magenta: rolling contact normal point', 18, 48);
    ctx.fillStyle = 'rgba(168,191,208,0.82)';
    ctx.fillText('side-view schematic — exact STLs remain authoritative', 18, h - 18);

    byId('theta-readout').textContent = fixed(deg(state.theta), 2) + '°';
    byId('omega-readout').textContent = fixed(state.omega, 3) + ' rad/s';
    byId('energy-readout').textContent = fixed(math.potentialEnergyJoule(state.theta), 4) + ' J';
  }

  function energyExtents() {
    var samples = math.sampleEnergy(721).rows;
    var min = Infinity;
    var max = -Infinity;
    samples.forEach(function each(row) {
      min = Math.min(min, row.value);
      max = Math.max(max, row.value);
    });
    return { rows: samples, min: min, max: max };
  }

  function drawEnergyOn(canvas, compact) {
    var ctx = canvas.getContext('2d');
    var size = fitCanvas(canvas);
    var w = size.width;
    var h = size.height;
    var data = energyExtents();
    var padL = compact ? 34 : 48;
    var padR = 18;
    var padT = compact ? 15 : 24;
    var padB = compact ? 24 : 38;
    var range = Math.max(1e-9, data.max - data.min);

    function xy(theta, value) {
      return {
        x: padL + (theta + Math.PI) / (2 * Math.PI) * (w - padL - padR),
        y: h - padB - (value - data.min) / range * (h - padT - padB)
      };
    }

    ctx.fillStyle = '#07121c';
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = 'rgba(139,190,220,0.17)';
    ctx.lineWidth = 1;
    for (var tick = -2; tick <= 2; tick += 1) {
      var thetaTick = tick * Math.PI / 2;
      var a = xy(thetaTick, data.min);
      var b = xy(thetaTick, data.max);
      line(ctx, a, b, 'rgba(139,190,220,0.13)', 1);
    }
    var zeroA = xy(-Math.PI, P.zCm);
    var zeroB = xy(Math.PI, P.zCm);
    line(ctx, zeroA, zeroB, 'rgba(168,240,106,0.28)', 1.5);

    ctx.beginPath();
    data.rows.forEach(function each(row, index) {
      var q = xy(row.theta, row.value);
      if (index === 0) { ctx.moveTo(q.x, q.y); } else { ctx.lineTo(q.x, q.y); }
    });
    ctx.strokeStyle = '#58d6ff';
    ctx.lineWidth = compact ? 2 : 3;
    ctx.stroke();

    var stable = xy(0, math.potentialHeight(0));
    var unstable = xy(Math.PI, math.potentialHeight(Math.PI));
    ctx.fillStyle = '#a8f06a';
    ctx.beginPath(); ctx.arc(stable.x, stable.y, compact ? 4 : 7, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#ff6b76';
    ctx.beginPath(); ctx.arc(unstable.x, unstable.y, compact ? 4 : 7, 0, Math.PI * 2); ctx.fill();
    var wrapped = ((state.theta + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    var current = xy(wrapped, math.potentialHeight(state.theta));
    ctx.fillStyle = '#ffad4d';
    ctx.beginPath(); ctx.arc(current.x, current.y, compact ? 4 : 6, 0, Math.PI * 2); ctx.fill();

    ctx.fillStyle = 'rgba(238,248,255,0.86)';
    ctx.font = (compact ? 10 : 13) + 'px ui-sans-serif, system-ui';
    if (!compact) {
      ctx.fillText('U(θ)/mg = h(θ) − a cosθ', padL, 17);
      ctx.fillText('stable min θ=0', stable.x + 9, stable.y - 8);
      ctx.fillText('unstable max θ=π', unstable.x - 120, unstable.y + 20);
      ctx.fillStyle = 'rgba(168,191,208,0.78)';
      ctx.fillText('barrier 2a = ' + fixed(2 * P.a, 3) + ' mm of height', padL, h - 12);
    }
  }

  function drawEnergy() {
    drawEnergyOn(byId('energy-canvas'), false);
    drawEnergyOn(byId('mini-energy-canvas'), true);
  }

  function drawEvolute() {
    var canvas = byId('evolute-canvas');
    var ctx = canvas.getContext('2d');
    var size = fitCanvas(canvas);
    var w = size.width;
    var h = size.height;
    var pad = 42;
    var minX = -55;
    var maxX = 55;
    var minZ = -3;
    var maxZ = 102;
    var sx = (w - 2 * pad) / (maxX - minX);
    var sz = (h - 2 * pad) / (maxZ - minZ);
    var scale = Math.min(sx, sz);
    function project(point) {
      return {
        x: w * 0.5 + point.x * scale,
        y: h - pad - (point.z - minZ) * scale
      };
    }

    ctx.fillStyle = '#07121c';
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = 'rgba(238,248,255,0.88)';
    ctx.font = '13px ui-sans-serif, system-ui';
    ctx.fillText('Exact support contour and evolute caustic: ρ(θ)=h+h″', pad, 22);

    var i;
    var theta;
    var boundary = [];
    var evolute = [];
    for (i = 0; i <= 360; i += 1) {
      theta = 2 * Math.PI * i / 360;
      boundary.push(math.uprightBoundaryPoint(theta));
      evolute.push(math.evolutePoint(theta));
    }

    ctx.save();
    ctx.globalAlpha = 0.24;
    ctx.strokeStyle = '#58d6ff';
    ctx.lineWidth = 1;
    for (i = 0; i < 360; i += 15) {
      theta = 2 * Math.PI * i / 360;
      line(ctx, project(math.uprightBoundaryPoint(theta)), project(math.evolutePoint(theta)), 'rgba(88,214,255,0.22)', 1);
    }
    ctx.restore();

    ctx.beginPath();
    boundary.forEach(function each(point, index) {
      var q = project(point);
      if (index === 0) { ctx.moveTo(q.x, q.y); } else { ctx.lineTo(q.x, q.y); }
    });
    ctx.closePath();
    ctx.strokeStyle = '#58d6ff';
    ctx.lineWidth = 2.5;
    ctx.stroke();

    ctx.beginPath();
    evolute.forEach(function each(point, index) {
      var q = project(point);
      if (index === 0) { ctx.moveTo(q.x, q.y); } else { ctx.lineTo(q.x, q.y); }
    });
    ctx.closePath();
    ctx.strokeStyle = '#ff6bd6';
    ctx.lineWidth = 2.3;
    ctx.stroke();

    var wrapped = ((state.theta + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    var bp = project(math.uprightBoundaryPoint(wrapped));
    var ep = project(math.evolutePoint(wrapped));
    line(ctx, bp, ep, 'rgba(255,173,77,0.8)', 2);
    ctx.fillStyle = '#ffad4d';
    ctx.beginPath(); ctx.arc(bp.x, bp.y, 5, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#ff6bd6';
    ctx.beginPath(); ctx.arc(ep.x, ep.y, 5, 0, Math.PI * 2); ctx.fill();

    ctx.fillStyle = 'rgba(168,191,208,0.84)';
    ctx.fillText('cyan: effective convex support oval', pad, h - 32);
    ctx.fillText('magenta: centre-of-curvature caustic', pad, h - 14);
    ctx.fillText('ρmin ' + fixed(P.R - 3 * P.EPS, 2) + ' mm; ρmax ' + fixed(P.R + 3 * P.EPS, 2) + ' mm', w - 255, h - 14);
  }

  function integratePhysics(dt) {
    // Reduced planar rigid-body equation.  The exact derivative factorization
    // supplies the generalized gravitational torque; inertiaRadius is a clearly
    // visual dynamics parameter rather than a measured physical inertia.
    var gmm = 9806.65;
    var torqueShape = Math.sin(state.theta) * (P.a - 4 * P.EPS * Math.cos(state.theta));
    var acceleration = -(gmm / (state.inertiaRadius * state.inertiaRadius)) * torqueShape - state.damping * state.omega;
    state.omega += acceleration * dt;
    state.theta += state.omega * dt;
    state.simTime += dt;
  }

  function updateDemo(now) {
    if (!state.demo.active) { return; }
    var elapsed = (now - state.demo.startTime) / 1000;
    var remaining = Math.max(0, 30 - elapsed);
    byId('demo-countdown').textContent = fixed(remaining, 1) + ' s';
    byId('demo-progress').style.width = fixed(clamp(elapsed / 30, 0, 1) * 100, 2) + '%';
    if (elapsed < 10) {
      byId('demo-status').textContent = 'Demo 1/3: damped self-righting roll from a large release angle.';
      state.running = true;
      byId('show-crown').checked = true;
      byId('show-alignment').checked = true;
    } else if (elapsed < 20) {
      byId('demo-status').textContent = 'Demo 2/3: curvature radius and evolute caustic of the exact support contour.';
      state.running = true;
      state.damping = Math.max(state.damping, 1.4);
    } else if (elapsed < 30) {
      byId('demo-status').textContent = 'Demo 3/3: potential-energy minimum at θ=0 and maximum at θ=π.';
    } else {
      finishDemo();
    }
  }

  function startDemo() {
    state.demo.saved = {
      theta: state.theta,
      omega: state.omega,
      damping: state.damping,
      running: state.running
    };
    state.demo.active = true;
    state.demo.finished = false;
    state.demo.startTime = performance.now();
    state.theta = rad(155);
    state.omega = 0;
    state.damping = 1.15;
    state.running = true;
    byId('judge-demo').disabled = true;
    byId('cancel-demo').disabled = false;
    byId('replay-demo').disabled = true;
    byId('demo-status').textContent = 'Demo starting: deterministic three-part local sequence.';
  }

  function finishDemo() {
    state.demo.active = false;
    state.demo.finished = true;
    byId('judge-demo').disabled = false;
    byId('cancel-demo').disabled = true;
    byId('replay-demo').disabled = false;
    byId('demo-countdown').textContent = 'Done';
    byId('demo-progress').style.width = '100%';
    byId('demo-status').textContent = 'Demo complete. Replay keeps the same scripted sequence; cancel restores prior controls.';
  }

  function cancelDemo() {
    if (state.demo.saved) {
      state.theta = state.demo.saved.theta;
      state.omega = state.demo.saved.omega;
      state.damping = state.demo.saved.damping;
      state.running = state.demo.saved.running;
    }
    state.demo.active = false;
    byId('judge-demo').disabled = false;
    byId('cancel-demo').disabled = true;
    byId('replay-demo').disabled = false;
    byId('demo-countdown').textContent = 'Cancelled';
    byId('demo-progress').style.width = '0%';
    byId('demo-status').textContent = 'Demo cancelled locally; prior release state restored.';
  }

  function animate(now) {
    if (state.lastFrame === null) { state.lastFrame = now; }
    var elapsed = Math.min(0.06, Math.max(0, (now - state.lastFrame) / 1000));
    state.lastFrame = now;
    updateDemo(now);
    if (state.running) {
      state.accumulator += elapsed;
      var dt = 1 / 240;
      var guard = 0;
      while (state.accumulator >= dt && guard < 40) {
        integratePhysics(dt);
        state.accumulator -= dt;
        guard += 1;
      }
    }
    drawRolling();
    drawEnergy();
    drawEvolute();
    requestAnimationFrame(animate);
  }

  function releaseFromSlider() {
    state.theta = rad(Number(byId('release-angle').value));
    state.omega = 0;
    state.running = true;
    state.accumulator = 0;
    byId('release-angle-value').textContent = fixed(Number(byId('release-angle').value), 0) + '°';
    byId('play-pause').textContent = 'Pause roll';
  }

  function updateStaticAudit() {
    byId('zcm-readout').textContent = fixed(P.zCm, 3) + ' mm';
    byId('gm-readout').textContent = fixed(P.gm, 3) + ' mm';
    byId('barrier-readout').textContent = fixed(2 * P.a, 3) + ' mm height';
    byId('support-readout').textContent = 'R=' + fixed(P.R, 1) + ' mm, ε=' + fixed(P.EPS, 1) + ' mm';
  }

  function runSelfTest() {
    var result = math.selfTest();
    byId('selftest-readout').textContent = (result.pass ? 'PASS' : 'CHECK') +
      ': derivative residual ' + result.maxDerivativeResidual.toExponential(2) +
      ', energy residual ' + result.maxEnergyResidual.toExponential(2);
    byId('curvature-readout').textContent = 'ρ ∈ [' + fixed(result.minCurvatureRadius, 2) + ', ' + fixed(result.maxCurvatureRadius, 2) + '] mm';
    return result;
  }

  function svgPath(points, xoff, yoff, scale) {
    return points.map(function each(point, index) {
      return (index === 0 ? 'M' : 'L') + (xoff + point.x * scale).toFixed(4) + ' ' + (yoff - point.z * scale).toFixed(4);
    }).join(' ');
  }

  function exportSvg() {
    var width = 1100;
    var height = 720;
    var boundary = [];
    var evolute = [];
    var i;
    for (i = 0; i <= 240; i += 1) {
      var theta = 2 * Math.PI * i / 240;
      boundary.push(math.uprightBoundaryPoint(theta));
      evolute.push(math.evolutePoint(theta));
    }
    var energy = math.sampleEnergy(361).rows;
    var eMin = Infinity;
    var eMax = -Infinity;
    energy.forEach(function each(row) { eMin = Math.min(eMin, row.value); eMax = Math.max(eMax, row.value); });
    var energyPath = energy.map(function each(row, index) {
      var x = 90 + (row.theta + Math.PI) / (2 * Math.PI) * 920;
      var y = 635 - (row.value - eMin) / (eMax - eMin) * 150;
      return (index === 0 ? 'M' : 'L') + x.toFixed(4) + ' ' + y.toFixed(4);
    }).join(' ');
    var svg = [
      '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="720" viewBox="0 0 1100 720">',
      '<rect width="1100" height="720" fill="#07121c"/>',
      '<text x="42" y="48" fill="#eef8ff" font-family="sans-serif" font-size="30" font-weight="700">MonostaticBalanceLab exact support audit</text>',
      '<text x="42" y="78" fill="#a8bfd0" font-family="sans-serif" font-size="15">h(θ)=R+εcos2θ, ρ=h+h″, U/mg=h−a cosθ; z_CM=' + P.zCm.toFixed(4) + ' mm, GM=' + P.gm.toFixed(4) + ' mm</text>',
      '<path d="' + svgPath(boundary, 550, 410, 2.45) + ' Z" fill="none" stroke="#58d6ff" stroke-width="3"/>',
      '<path d="' + svgPath(evolute, 550, 410, 2.45) + ' Z" fill="none" stroke="#ff6bd6" stroke-width="2.5"/>',
      '<path d="' + energyPath + '" fill="none" stroke="#a8f06a" stroke-width="3"/>',
      '<line x1="90" y1="635" x2="1010" y2="635" stroke="#8bbedc" stroke-width="1"/>',
      '<text x="90" y="675" fill="#a8bfd0" font-family="sans-serif" font-size="14">potential-height curve from −π to π; unique stable minimum at θ=0 and unstable maximum at θ=π in the declared planar model</text>',
      '<text x="42" y="704" fill="#ffad4d" font-family="sans-serif" font-size="13">CAD-render-only export; generated locally with deterministic fixed-precision coordinates.</text>',
      '</svg>'
    ].join('\n');
    var blob = new Blob([svg], { type: 'image/svg+xml' });
    var url = URL.createObjectURL(blob);
    var anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = 'monostatic_support_audit.svg';
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(function revoke() { URL.revokeObjectURL(url); }, 1000);
    byId('export-status').textContent = 'Deterministic SVG export created locally; no network upload occurred.';
  }

  function bindControls() {
    byId('release-angle').addEventListener('input', releaseFromSlider);
    byId('damping').addEventListener('input', function onDamping() {
      state.damping = Number(byId('damping').value);
      byId('damping-value').textContent = fixed(state.damping, 2) + ' s⁻¹';
    });
    byId('release-button').addEventListener('click', releaseFromSlider);
    byId('play-pause').addEventListener('click', function onPlayPause() {
      state.running = !state.running;
      byId('play-pause').textContent = state.running ? 'Pause roll' : 'Resume roll';
    });
    byId('reset-view').addEventListener('click', function onReset() {
      state.theta = -2.35;
      state.omega = 0;
      state.running = true;
      byId('release-angle').value = '-135';
      byId('release-angle-value').textContent = '-135°';
      byId('play-pause').textContent = 'Pause roll';
    });
    byId('run-selftest').addEventListener('click', runSelfTest);
    byId('judge-demo').addEventListener('click', startDemo);
    byId('replay-demo').addEventListener('click', startDemo);
    byId('cancel-demo').addEventListener('click', cancelDemo);
    byId('export-svg').addEventListener('click', exportSvg);
  }

  function boot() {
    updateStaticAudit();
    bindControls();
    releaseFromSlider();
    runSelfTest();
    requestAnimationFrame(animate);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
}(window));
