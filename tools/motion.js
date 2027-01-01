/* SPDX-License-Identifier: GPL-3.0-only */
/* Copyright (c) 2026 Fortney Manufacturing LLC */
/*
 * RS ULTIMATE Gen 2 - 6-DOF kinematics + adjustable vertical-actuator spacing for the
 * hardware-viewer "motion" feature, adapted for the tk-racing-pro viewer.
 *
 * Vendored from rs-ultimate @ 7986ca1 (tools/motion.js).  The tk-racing-pro GLB bakes
 * every RS node and every rig node in the TK Racing Pro frame, where the RS model origin
 * sits at RS_ORIGIN_MM = (290, 725, -300) (rs_ultimate.attach.TK_RACING_PRO_OFFSET_MM).  matrix()
 * therefore conjugates each RS model-space transform by that offset before converting to
 * glTF space; the whole rig (frame, accessories and monitor stand) uses the "rig" group.
 *
 * Slider values (all optional in `values`, missing keys default to 0 / default spacing):
 *   Pose (degrees / millimetres, each centred on 0):
 *     heave  mm   + up
 *     pitch  deg  + lean back (rear down, front up)        rotation about X through the actuator feet
 *     roll   deg  + right side down (left side up)         rotation about Y through the actuator feet
 *     surge  mm   + rearward
 *     sway   mm   + right
 *     yaw    deg  + nose right (clockwise seen from above) rotation about the vertical centre axis
 *   Vertical-actuator spacing (the 4 pucks / slick rings / vertical actuators on the D beams):
 *     spanX  mm   left-right spacing  (default 752, model range 684 .. 826)
 *     spanY  mm   front-rear spacing  (default 1020, model range 1020 .. 1100)
 *
 * Actuators (all 7 are the same RS unit: cylinder assembly + piston rod with conical foot):
 *   4 vertical actuators at the suspension pucks (+/-spanX/2, +/-spanY/2 mm), 150 mm stroke -> +/-75 mm.
 *     Cylinder bodies move with the rig (heave/pitch/roll about the foot plane Z = 200 mm); piston rods
 *     stay seated in the pucks, telescope, and are aligned with the tilted cylinder axis (the foot is
 *     a ball joint in the puck), so there is no kink between rod and body.
 *   2 Traction-Loss actuators: neutral rod end at (-/+168, -/+255, 82) mm, trunnion (motor-mount
 *     centre) 450 mm behind the rod end along the actuator axis; 100 mm working stroke -> +/-50 mm.
 *   1 Surge actuator: neutral rod end at (0, -520, 174) mm, trunnion 450 mm behind, +/-50 mm.
 *     The cylinder assembly pivots about its trunnion; the piston rod follows the upper-layer clevis, so
 *     the rod both swings and telescopes while staying collinear with the body.
 *
 * Stroke limits used by constrain() / limits():
 *   vertical corners:  |heave -/+ (spanY/2)*pitch -/+ (spanX/2)*roll| <= 75 mm
 *   horizontal:        ||T_upper(rod_end_i) - trunnion_i| - 450| <= 50 mm   (exact geometric extension)
 * The pitch / roll slider ranges shrink as the spacing grows (pure-axis travel on the 0.05 deg lattice),
 * so every slider extreme stays feasible and the dragged slider can always follow the pointer.
 */
(function (root) {
  "use strict";

  // Keep in sync with rs_ultimate.params.RSParams (checked by tests/test_motion_js.py).
  const CFG = {
    "puckX": 376, "puckY": 510, "pivotZ": 200,
    "verticalStroke": 150, "horizontalStroke": 100, "yawLimitDeg": 10,
    "tlArm": 255, "tlEyeX": 168, "tlAxisZ": 82,
    "surgeEyeY": -520, "surgeAxisZ": 174, "trunnionZ": 450,
    "spanXDefault": 752, "spanYDefault": 1020,
    "spanXMin": 684, "spanXMax": 826, "spanYMin": 1020, "spanYMax": 1100,
    "pitchStep": 0.05, "rollStep": 0.05
  };

  // RS model origin in the TK Racing Pro frame (must match rs_ultimate.attach.TK_RACING_PRO_OFFSET_MM).
  const RS_ORIGIN_MM = [290, 725, -300];

  const D2R = Math.PI / 180;
  const IDS = ["heave", "pitch", "roll", "surge", "sway", "yaw"];
  const SPAN_IDS = ["spanX", "spanY"];
  const IX = { heave: 0, pitchW: 1, rollW: 2, surge: 3, sway: 4, yawW: 5 };
  const HX = CFG.puckX;            // default half left-right spacing (mm)
  const HY = CFG.puckY;            // default half front-rear spacing (mm)
  const V_LIM = CFG.verticalStroke / 2;    // 75 mm
  const H_LIM = CFG.horizontalStroke / 2;  // 50 mm
  const ARM = CFG.tlArm;           // TL actuator Y offsets (mm)
  const L0 = CFG.trunnionZ;        // neutral rod-end-to-trunnion length (mm)

  // |a . w| <= b   (w = [heave, pitchW, rollW, surge, sway, yawW] in mm-equivalents) - vertical corners
  const V_ROWS = [
    { name: "FL", a: [1, 1, 1, 0, 0, 0], b: V_LIM },
    { name: "FR", a: [1, 1, -1, 0, 0, 0], b: V_LIM },
    { name: "RR", a: [1, -1, -1, 0, 0, 0], b: V_LIM },
    { name: "RL", a: [1, -1, 1, 0, 0, 0], b: V_LIM }
  ];

  // Horizontal actuators in the upper layer's plan view (model mm; upper motion is independent of spacing).
  // eye = neutral rod-end centre (upper layer); trunnion = A = eye + L0 * axis (fixed to the lower layer).
  const H_ACT = [
    { id: "tlRear", eye: [-CFG.tlEyeX, CFG.tlArm], trunnion: [-CFG.tlEyeX + L0, CFG.tlArm] },
    { id: "tlFront", eye: [CFG.tlEyeX, -CFG.tlArm], trunnion: [CFG.tlEyeX - L0, -CFG.tlArm] },
    { id: "surge", eye: [0, CFG.surgeEyeY], trunnion: [0, CFG.surgeEyeY + L0] }
  ];

  // Corner keys match the viewer's per-corner nodes (fl = front-left = (-X, -Y), etc.).
  const CORNERS = {
    fl: { sx: -1, sy: -1 },
    fr: { sx: 1, sy: -1 },
    rr: { sx: 1, sy: 1 },
    rl: { sx: -1, sy: 1 }
  };
  const CORNER_IDS = ["fl", "fr", "rr", "rl"];

  function num(v, fallback) {
    const n = Number(v);
    return Number.isFinite(n) ? n : fallback;
  }
  function clamp(x, lo, hi) {
    return Math.max(lo, Math.min(hi, x));
  }
  function dot(a, b) {
    let c = 0;
    for (let j = 0; j < a.length; j++) c += a[j] * b[j];
    return c;
  }

  /** Vertical-actuator spacing (clamped to the fitted range) and its half-spacings. */
  function spacing(values) {
    const src = values || {};
    const X = clamp(num(src.spanX, CFG.spanXDefault), CFG.spanXMin, CFG.spanXMax);
    const Y = clamp(num(src.spanY, CFG.spanYDefault), CFG.spanYMin, CFG.spanYMax);
    return { X: X, Y: Y, hx: X / 2, hy: Y / 2 };
  }
  /** Pure-axis pitch / roll travel (deg) for a spacing, rounded down to the slider step lattice. */
  function poseLimits(sp) {
    const rawP = V_LIM / (sp.hy * D2R);
    const rawR = V_LIM / (sp.hx * D2R);
    const pMax = Math.floor(rawP / CFG.pitchStep + 1e-9) * CFG.pitchStep;
    const rMax = Math.floor(rawR / CFG.rollStep + 1e-9) * CFG.rollStep;
    const p = Math.max(CFG.pitchStep, Math.round(pMax / CFG.pitchStep) * CFG.pitchStep);
    const r = Math.max(CFG.rollStep, Math.round(rMax / CFG.rollStep) * CFG.rollStep);
    return { pitchMax: Math.round(p * 1e4) / 1e4, rollMax: Math.round(r * 1e4) / 1e4 };
  }

  /** Effective slider ranges for the current values (used by hardware-viewer's optional limits hook). */
  function limits(values) {
    const sp = spacing(values);
    const pl = poseLimits(sp);
    return {
      heave: { min: -V_LIM, max: V_LIM },
      pitch: { min: -pl.pitchMax, max: pl.pitchMax },
      roll: { min: -pl.rollMax, max: pl.rollMax },
      surge: { min: -H_LIM, max: H_LIM },
      sway: { min: -H_LIM, max: H_LIM },
      yaw: { min: -CFG.yawLimitDeg, max: CFG.yawLimitDeg },
      spanX: { min: CFG.spanXMin, max: CFG.spanXMax },
      spanY: { min: CFG.spanYMin, max: CFG.spanYMax }
    };
  }

  /** Slider values -> mm-equivalent pose vector w (pitchW = pitchRad*hy, rollW = rollRad*hx, yawW = yawRad*ARM). */
  function toW(values) {
    const src = values || {};
    const sp = spacing(src);
    return [
      num(src.heave, 0),
      num(src.pitch, 0) * D2R * sp.hy,
      num(src.roll, 0) * D2R * sp.hx,
      num(src.surge, 0),
      num(src.sway, 0),
      num(src.yaw, 0) * D2R * ARM
    ];
  }
  function fromW(w, sp) {
    return {
      heave: w[IX.heave],
      pitch: w[IX.pitchW] / (sp.hy * D2R),
      roll: w[IX.rollW] / (sp.hx * D2R),
      surge: w[IX.surge],
      sway: w[IX.sway],
      yaw: w[IX.yawW] / (ARM * D2R)
    };
  }

  /** Upper-layer plan transform of a model XY point: Rz(yaw) * p + (sway, surge). */
  function upperXY(x, y, w) {
    const surge = w[IX.surge], sway = w[IX.sway], psi = w[IX.yawW] / ARM;
    const c = Math.cos(psi), s = Math.sin(psi);
    return [c * x - s * y + sway, s * x + c * y + surge];
  }

  /** Signed geometric extension (mm; + = rod extends out of the body) of a horizontal actuator. */
  function horizontalExtension(act, w) {
    const b = upperXY(act.eye[0], act.eye[1], w);
    const dx = b[0] - act.trunnion[0], dy = b[1] - act.trunnion[1];
    return Math.hypot(dx, dy) - L0;
  }

  /** Gradient of the extension wrt w components [surge, sway, yawW]. */
  function horizontalGradient(act, w) {
    const b = upperXY(act.eye[0], act.eye[1], w);
    const dx = b[0] - act.trunnion[0], dy = b[1] - act.trunnion[1];
    const len = Math.hypot(dx, dy) || 1;
    const ux = dx / len, uy = dy / len;
    const psi = w[IX.yawW] / ARM, c = Math.cos(psi), s = Math.sin(psi);
    const ex = act.eye[0], ey = act.eye[1];
    // d B / d psi = (-s*ex - c*ey, c*ex - s*ey);  d psi / d yawW = 1/ARM
    const dbx = (-s * ex - c * ey) / ARM, dby = (c * ex - s * ey) / ARM;
    return [uy, ux, ux * dbx + uy * dby]; // wrt [surge, sway, yawW]
  }

  // Cyclic projection of w onto the stroke constraints while holding w[fixed] (if fixed >= 0).
  function project(w, fixed) {
    for (let iter = 0; iter < 900; iter++) {
      let worst = 0;
      // 1. vertical actuator slabs
      for (let r = 0; r < V_ROWS.length; r++) {
        const a = V_ROWS[r].a, b = V_ROWS[r].b;
        const c = dot(a, w);
        const excess = Math.abs(c) - b;
        if (excess > 1e-9) {
          const sgn = c > 0 ? 1 : -1;
          let denom = 0;
          for (let j = 0; j < 6; j++) if (j !== fixed) denom += a[j] * a[j];
          if (denom > 0) {
            const f = (excess * sgn) / denom;
            for (let j = 0; j < 6; j++) if (j !== fixed) w[j] -= f * a[j];
          }
          if (excess > worst) worst = excess;
        }
      }
      // 2. horizontal actuators (exact eye-to-trunnion distance)
      const idx = [IX.surge, IX.sway, IX.yawW];
      for (let k = 0; k < H_ACT.length; k++) {
        const act = H_ACT[k];
        const g = horizontalExtension(act, w);
        const excess = Math.abs(g) - H_LIM;
        if (excess > 1e-9) {
          const grad = horizontalGradient(act, w);
          let denom = 0;
          for (let j = 0; j < 3; j++) if (idx[j] !== fixed) denom += grad[j] * grad[j];
          if (denom > 1e-12) {
            const sgn = g > 0 ? 1 : -1;
            const f = (excess * sgn) / denom;
            for (let j = 0; j < 3; j++) if (idx[j] !== fixed) w[idx[j]] -= f * grad[j];
          }
          if (excess > worst) worst = excess;
        }
      }
      if (worst < 1e-7) break;
    }
    return w;
  }

  /**
   * Return feasible slider values close to `values`; `changedId` (if given) is held fixed.
   * Spacing values are clamped to their range and the pose is clamped to the pure-axis travel
   * allowed at that spacing before projecting onto the stroke constraints.
   */
  function constrain(values, changedId) {
    const src = values || {};
    const sp = spacing(src);
    const lim = limits({ spanX: sp.X, spanY: sp.Y });
    const next = {
      heave: clamp(num(src.heave, 0), lim.heave.min, lim.heave.max),
      pitch: clamp(num(src.pitch, 0), lim.pitch.min, lim.pitch.max),
      roll: clamp(num(src.roll, 0), lim.roll.min, lim.roll.max),
      surge: clamp(num(src.surge, 0), lim.surge.min, lim.surge.max),
      sway: clamp(num(src.sway, 0), lim.sway.min, lim.sway.max),
      yaw: clamp(num(src.yaw, 0), lim.yaw.min, lim.yaw.max),
      spanX: sp.X,
      spanY: sp.Y
    };
    const w = toW(next);
    const fixed = IDS.indexOf(changedId);  // -1 for spacing changes / programmatic poses
    project(w, fixed);
    const out = fromW(w, sp);
    out.spanX = next.spanX;
    out.spanY = next.spanY;
    return out;
  }

  /** Actuator strokes (mm, signed; + = extension) for a pose. */
  function strokes(values) {
    const w = toW(values || {});
    const h = w[IX.heave], pW = w[IX.pitchW], rW = w[IX.rollW];
    return {
      vertical: { FL: h + pW + rW, FR: h + pW - rW, RR: h - pW - rW, RL: h - pW + rW },
      surge: horizontalExtension(H_ACT[2], w),
      tlFront: horizontalExtension(H_ACT[1], w),
      tlRear: horizontalExtension(H_ACT[0], w)
    };
  }

  // ---------------------------------------------------------------- model-space rigid transforms (mm, column-major)
  function identity() {
    return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  }
  function mul(a, b) {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) {
      for (let r = 0; r < 4; r++) {
        o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
      }
    }
    return o;
  }
  function translation(x, y, z) {
    return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1]);
  }
  function rotX(a) {
    const c = Math.cos(a), s = Math.sin(a);
    return new Float32Array([1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1]);
  }
  function rotY(a) {
    const c = Math.cos(a), s = Math.sin(a);
    return new Float32Array([c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1]);
  }
  function rotZ(a) {
    const c = Math.cos(a), s = Math.sin(a);
    return new Float32Array([c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  }
  function aboutPivot(m, px, py, pz) {
    return mul(translation(px, py, pz), mul(m, translation(-px, -py, -pz)));
  }
  function applyPoint(m, p) {
    return [
      m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12],
      m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13],
      m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]
    ];
  }
  /** Rotation matrix (model space) taking unit vector a to unit vector b. */
  function rotFromTo(a, b) {
    const v = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const c = dot(a, b);
    let kx = v[0], ky = v[1], kz = v[2];
    if (c > 1 - 1e-12) return identity();
    if (c < -1 + 1e-12) {
      // 180 degrees: any axis perpendicular to a
      let ax = [1, 0, 0];
      if (Math.abs(a[0]) > 0.9) ax = [0, 1, 0];
      kx = a[1] * ax[2] - a[2] * ax[1]; ky = a[2] * ax[0] - a[0] * ax[2]; kz = a[0] * ax[1] - a[1] * ax[0];
      const l = Math.hypot(kx, ky, kz) || 1; kx /= l; ky /= l; kz /= l;
      return new Float32Array([2 * kx * kx - 1, 2 * kx * ky, 2 * kx * kz, 0, 2 * kx * ky, 2 * ky * ky - 1, 2 * ky * kz, 0, 2 * kx * kz, 2 * ky * kz, 2 * kz * kz - 1, 0, 0, 0, 0, 1]);
    }
    // Rodrigues: R = I + [v]x + [v]x^2 / (1 + c)
    const f = 1 / (1 + c);
    const r00 = 1 - f * (ky * ky + kz * kz), r01 = -kz + f * kx * ky, r02 = ky + f * kx * kz;
    const r10 = kz + f * kx * ky, r11 = 1 - f * (kx * kx + kz * kz), r12 = -kx + f * ky * kz;
    const r20 = -ky + f * kx * kz, r21 = kx + f * ky * kz, r22 = 1 - f * (kx * kx + ky * ky);
    return new Float32Array([r00, r10, r20, 0, r01, r11, r21, 0, r02, r12, r22, 0, 0, 0, 0, 1]);
  }

  /**
   * Convert a model-space rigid transform (mm; x = X right, y = Y rear, z = Z up) to a glTF-space
   * matrix in metres (x = X, y = Z up, z = -Y).
   */
  function toGltf(m) {
    const tx = m[12] / 1000, ty = m[14] / 1000, tz = -m[13] / 1000;
    // glTF basis x = model X, glTF basis y = model Z, glTF basis z = -model Y
    return new Float32Array([
      m[0], m[2], -m[1], 0,      // glTF column 0 = P * R * (1,0,0)
      m[8], m[10], -m[9], 0,     // glTF column 1 = P * R * (0,0,1)
      -m[4], -m[6], m[5], 0,     // glTF column 2 = P * R * (0,-1,0)
      tx, ty, tz, 1
    ]);
  }

  // ---------------------------------------------------------------- pose transforms (model space, mm)
  function upperModel(w) {
    const yaw = w[IX.yawW] / ARM;
    return mul(translation(w[IX.sway], w[IX.surge], 0), rotZ(yaw));
  }
  /**
   * Slick Pod / pivot bridge at the platform centre: it slides laterally (sway) and pivots about the
   * vertical centre axis (yaw) with the upper layer, but stays on the B crossmember in fore-aft
   * position - the upper layer slides fore-aft over the pivot bridge for surge.  Keeping the centre
   * assembly out of the surge translation also keeps it clear of the fixed surge motor-end riser.
   */
  function centreModel(w) {
    const yaw = w[IX.yawW] / ARM;
    return mul(translation(w[IX.sway], 0, 0), rotZ(yaw));
  }
  function rigAngles(w, sp) {
    return {
      heave: w[IX.heave],
      pitch: w[IX.pitchW] / sp.hy,
      roll: w[IX.rollW] / sp.hx,
      yaw: w[IX.yawW] / ARM
    };
  }
  /** Rotation part of the rig transform: Rz(yaw) * Rx(-pitch) * Ry(roll). */
  function rigRotation(w, sp) {
    const a = rigAngles(w, sp);
    return mul(rotZ(a.yaw), mul(rotX(-a.pitch), rotY(a.roll)));
  }
  function rigModel(w, sp) {
    const a = rigAngles(w, sp);
    const vertical = mul(translation(0, 0, a.heave), aboutPivot(mul(rotX(-a.pitch), rotY(a.roll)), 0, 0, CFG.pivotZ));
    return mul(upperModel(w), vertical);
  }
  /** Offset of a corner from its default-spacing home (neutral geometry is baked at 752 x 1020 mm). */
  function cornerDelta(sp, c) {
    return [c.sx * (sp.hx - HX), c.sy * (sp.hy - HY), 0];
  }
  /** Slick ring / suspension puck on the upper layer: neutral geometry at the default corner, moved by spacing then upper motion. */
  function cornerPieceModel(w, sp, c) {
    const d = cornerDelta(sp, c);
    return mul(upperModel(w), translation(d[0], d[1], 0));
  }
  /** Vertical actuator cylinder assembly: neutral geometry at the default corner, moved by spacing then rig motion. */
  function cornerBodyModel(w, sp, c) {
    const d = cornerDelta(sp, c);
    return mul(rigModel(w, sp), translation(d[0], d[1], 0));
  }
  /**
   * Vertical actuator piston rod: foot stays on the (moved) puck, i.e. at the upper-layer transform of the
   * puck position, while the rod takes the rig rotation (so it stays collinear with its cylinder assembly).
   */
  function cornerRodModel(w, sp, c) {
    const d = cornerDelta(sp, c);
    const p0 = [c.sx * HX, c.sy * HY, CFG.pivotZ];               // neutral foot point in the baked geometry
    const moved = [p0[0] + d[0], p0[1] + d[1], p0[2]];          // foot point at the current spacing
    const foot = applyPoint(upperModel(w), moved);
    const r = rigRotation(w, sp);
    return mul(translation(foot[0], foot[1], foot[2]), mul(r, translation(-p0[0], -p0[1], -p0[2])));
  }
  /** Pivoting horizontal actuator: body rotates about its trunnion A; rod maps the rod end B0 to B'. */
  function horizontalModels(act, w) {
    const z = act.id === "surge" ? CFG.surgeAxisZ : CFG.tlAxisZ;
    const b0 = [act.eye[0], act.eye[1], z];
    const a = [act.trunnion[0], act.trunnion[1], z];
    const u0 = [act.trunnion[0] - act.eye[0], act.trunnion[1] - act.eye[1], 0];
    const l0 = Math.hypot(u0[0], u0[1]);
    u0[0] /= l0; u0[1] /= l0;
    const up = upperModel(w);
    const bp = applyPoint(up, b0);  // horizontal actuator clevises are on the upper layer
    // direction from the rod end to the trunnion must be +u0 at neutral (identity rotation)
    const d = [a[0] - bp[0], a[1] - bp[1], a[2] - bp[2]];
    const len = Math.hypot(d[0], d[1], d[2]) || 1;
    const u = [d[0] / len, d[1] / len, d[2] / len];
    const R = rotFromTo(u0, u);
    const body = mul(translation(a[0], a[1], a[2]), mul(R, translation(-a[0], -a[1], -a[2])));
    const rod = mul(translation(bp[0], bp[1], bp[2]), mul(R, translation(-b0[0], -b0[1], -b0[2])));
    return { body: body, rod: rod };
  }

  const GROUPS = {
    upper: (w, sp) => upperModel(w),
    centre: (w, sp) => centreModel(w),
    rig: (w, sp) => rigModel(w, sp),
    tl_rear_body: (w, sp) => horizontalModels(H_ACT[0], w).body,
    tl_rear_rod: (w, sp) => horizontalModels(H_ACT[0], w).rod,
    tl_front_body: (w, sp) => horizontalModels(H_ACT[1], w).body,
    tl_front_rod: (w, sp) => horizontalModels(H_ACT[1], w).rod,
    surge_body: (w, sp) => horizontalModels(H_ACT[2], w).body,
    surge_rod: (w, sp) => horizontalModels(H_ACT[2], w).rod
  };
  CORNER_IDS.forEach((k) => {
    const c = CORNERS[k];
    GROUPS["upper_corner_" + k] = (w, sp) => cornerPieceModel(w, sp, c);
    GROUPS["rig_corner_" + k] = (w, sp) => cornerBodyModel(w, sp, c);
    GROUPS["rod_" + k] = (w, sp) => cornerRodModel(w, sp, c);
  });

  /** Convert an RS model-space transform (mm) to glTF space for tk-racing-pro-frame geometry. */
  function toRigGltf(m) {
    const o = RS_ORIGIN_MM;
    const rig = mul(translation(o[0], o[1], o[2]), mul(m, translation(-o[0], -o[1], -o[2])));
    return toGltf(rig);
  }

  /**
   * glTF-space 4x4 matrix (metres, column-major) for a motion group, or null for static groups.
   *   "upper" / "centre" / "rig"   whole upper layer / Slick Pod + pivot bridge / rig
   *                         (spacing-dependent angles for rig)
   *   "upper_corner_fl..."  slick ring + puck of one corner (spacing + upper motion)
   *   "rig_corner_fl..."    vertical actuator cylinder assembly of one corner (spacing + rig motion)
   *   "rod_fl..."           vertical actuator piston rod of one corner (anchored on the puck, rig rotation)
   *   "tl_rear_body" ...    horizontal actuators: cylinder body pivots on its trunnion, rod follows upper layer
   * All geometry is baked in the TK Racing Pro frame, so RS model transforms are conjugated by
   * RS_ORIGIN_MM before conversion.
   */
  function matrix(group, values) {
    const fn = GROUPS[group];
    if (!fn) return null;
    const vals = values || {};
    return toRigGltf(fn(toW(vals), spacing(vals)));
  }

  function signed(x) {
    const v = Math.abs(x) < 5e-10 ? 0 : x;
    return (v >= 0 ? "+" : "") + v.toFixed(1);
  }
  function fmtMm(x) {
    return Math.abs(x - Math.round(x)) < 1e-9 ? String(Math.round(x)) : x.toFixed(1);
  }
  /** Stroke + spacing read-out for the sidebar status line. */
  function status(values) {
    const s = strokes(values);
    const v = s.vertical;
    const vmax = Math.max(Math.abs(v.FL), Math.abs(v.FR), Math.abs(v.RR), Math.abs(v.RL));
    const hmax = Math.max(Math.abs(s.surge), Math.abs(s.tlFront), Math.abs(s.tlRear));
    const sp = spacing(values || {});
    const pl = poseLimits(sp);
    return "Vertical " + vmax.toFixed(1) + "/" + V_LIM + " mm  (FL " + signed(v.FL) + "  FR " + signed(v.FR) +
      "  RR " + signed(v.RR) + "  RL " + signed(v.RL) + ")\n" +
      "TL rear " + signed(s.tlRear) + "  front " + signed(s.tlFront) + " mm  ·  Surge " + signed(s.surge) +
      " mm  (" + H_LIM + " mm limit, max " + hmax.toFixed(1) + ")\n" +
      "Spacing " + fmtMm(sp.X) + " × " + fmtMm(sp.Y) + " mm (L-R × F-R)  ·  pitch ±" + pl.pitchMax.toFixed(2) +
      "°  roll ±" + pl.rollMax.toFixed(2) + "°";
  }

  const api = {
    ids: IDS,
    spanIds: SPAN_IDS,
    config: CFG,
    constrain: constrain,
    limits: limits,
    matrix: matrix,
    strokes: strokes,
    status: status
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.FORTNEY_VIEWER_MOTION = api;
})(typeof window !== "undefined" ? window : globalThis);
