/* ==========================================================================
   ROC van Amsterdam — Alle mbo-colleges
   Zero-CDN Dual-Renderer 3D Instructional Engine (WebGL1 + Canvas2D Fallback)
   Pure ES5 UMD/CommonJS | window.ROCvA3D + module.exports
   ========================================================================== */
(function (root, factory) {
  'use strict';
  var api = factory(root);
  if (typeof module === 'object' && module && module.exports) {
    module.exports = api;
  }
  if (typeof window !== 'undefined') {
    window.ROCvA3D = api;
  } else if (root && typeof root === 'object') {
    root.ROCvA3D = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : (typeof window !== 'undefined' ? window : this), function (root) {
  'use strict';

  var DEG2RAD = Math.PI / 180;
  var TWO_PI = Math.PI * 2;

  var CONSTANTS = {
    PITCH_MIN: -42,
    PITCH_MAX: 15,
    ZOOM_MIN: 0.65,
    ZOOM_MAX: 1.75,
    FOV_DEG: 38,
    DEFAULT_DISTANCE: 6.5,
    KEY_YAW_STEP: 15,
    KEY_PITCH_STEP: 10,
    KEY_ZOOM_STEP: 0.15,
    HOTSPOT_SIZE_PX: 44,
    HOTSPOT_PAD_PX: 6,
    HOTSPOT_MIN_SEP_PX: 48,
    TWEEN_DURATION_MS: 280
  };

  var STUDIO_BG_TOP = [244 / 255, 245 / 255, 247 / 255];    /* #F4F5F7 */
  var STUDIO_BG_BOT = [232 / 255, 236 / 255, 241 / 255];    /* #E8ECF1 */
  var FLOOR_GRID_RGB = [210 / 255, 218 / 255, 228 / 255];   /* #D2DAE4 */
  var SHADOW_INNER_RGB = [207 / 255, 215 / 255, 226 / 255]; /* #CFD7E2 */
  var SHADOW_OUTER_RGB = [227 / 255, 232 / 255, 239 / 255]; /* #E3E8EF */
  var HIGHLIGHT_RED = [237 / 255, 26 / 255, 59 / 255];      /* #ED1A3B */

  var KEY_LIGHT = normalize3([0.55, 0.85, 0.45]);
  var FILL_LIGHT = normalize3([-0.60, 0.35, -0.50]);

  /* ------------------------------------------------------------------------
     Numeric & Vector / Matrix Math (Right-Handed Y-Up, Column-Major Mat4)
     ------------------------------------------------------------------------ */

  function isFiniteNum(v) {
    return typeof v === 'number' && isFinite(v);
  }

  function safeNum(v, fallback) {
    return isFiniteNum(v) ? v : fallback;
  }

  function clamp(v, lo, hi) {
    if (!isFiniteNum(v)) {
      return lo;
    }
    if (v < lo) { return lo; }
    if (v > hi) { return hi; }
    return v;
  }

  function normalizeYawDeg(deg) {
    if (!isFiniteNum(deg)) {
      return 0;
    }
    var r = ((deg + 180) % 360 + 360) % 360 - 180;
    if (r <= -180) {
      r = 180;
    }
    if (Math.abs(r) < 1e-9) {
      r = 0;
    }
    return r;
  }

  function lerpAngleDeg(a, b, t) {
    var aa = normalizeYawDeg(a);
    var bb = normalizeYawDeg(b);
    var diff = bb - aa;
    while (diff > 180) { diff -= 360; }
    while (diff < -180) { diff += 360; }
    return normalizeYawDeg(aa + diff * clamp(t, 0, 1));
  }

  function formatSigned(val, decimals) {
    var d = typeof decimals === 'number' ? decimals : 1;
    var n = safeNum(val, 0);
    var eps = 0.5 * Math.pow(10, -d);
    if (Math.abs(n) < eps) {
      n = 0;
    }
    return n.toFixed(d);
  }

  function parseColor(col) {
    if (Array.isArray(col) && col.length >= 3) {
      var r0 = safeNum(col[0], 0.5);
      var g0 = safeNum(col[1], 0.5);
      var b0 = safeNum(col[2], 0.5);
      if (r0 > 1 || g0 > 1 || b0 > 1) {
        return [clamp(r0 / 255, 0, 1), clamp(g0 / 255, 0, 1), clamp(b0 / 255, 0, 1)];
      }
      return [clamp(r0, 0, 1), clamp(g0, 0, 1), clamp(b0, 0, 1)];
    }
    if (typeof col === 'string') {
      var s = col.trim();
      if (s.charAt(0) === '#') {
        s = s.slice(1);
      }
      if (s.length === 3) {
        s = s.charAt(0) + s.charAt(0) + s.charAt(1) + s.charAt(1) + s.charAt(2) + s.charAt(2);
      }
      if (s.length === 6 && /^[0-9a-fA-F]{6}$/.test(s)) {
        return [
          parseInt(s.slice(0, 2), 16) / 255,
          parseInt(s.slice(2, 4), 16) / 255,
          parseInt(s.slice(4, 6), 16) / 255
        ];
      }
    }
    return [0.46, 0.52, 0.58];
  }

  function normalize3(v) {
    var len = Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
    if (!isFiniteNum(len) || len < 1e-8) {
      return [0, 1, 0];
    }
    return [v[0] / len, v[1] / len, v[2] / len];
  }

  function cross3(a, b) {
    return [
      a[1] * b[2] - a[2] * b[1],
      a[2] * b[0] - a[0] * b[2],
      a[0] * b[1] - a[1] * b[0]
    ];
  }

  function dot3(a, b) {
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  }

  function sub3(a, b) {
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  }

  function mat4Identity() {
    var m = new Float32Array(16);
    m[0] = 1;
    m[5] = 1;
    m[10] = 1;
    m[15] = 1;
    return m;
  }

  function mat4Multiply(a, b) {
    var out = new Float32Array(16);
    var c, r;
    for (c = 0; c < 4; c++) {
      var b0 = b[c * 4];
      var b1 = b[c * 4 + 1];
      var b2 = b[c * 4 + 2];
      var b3 = b[c * 4 + 3];
      for (r = 0; r < 4; r++) {
        out[c * 4 + r] =
          a[r] * b0 +
          a[4 + r] * b1 +
          a[8 + r] * b2 +
          a[12 + r] * b3;
      }
    }
    return out;
  }

  function mat4Perspective(fovDeg, aspect, near, far) {
    var fov = clamp(safeNum(fovDeg, CONSTANTS.FOV_DEG), 15, 120);
    var asp = clamp(safeNum(aspect, 1.6), 0.2, 6.0);
    var n = Math.max(0.01, safeNum(near, 0.1));
    var fFar = Math.max(n + 1.0, safeNum(far, 100.0));
    var f = 1.0 / Math.tan(fov * DEG2RAD * 0.5);
    var nf = 1.0 / (n - fFar);
    var out = new Float32Array(16);
    out[0] = f / asp;
    out[5] = f;
    out[10] = (fFar + n) * nf;
    out[11] = -1;
    out[14] = 2 * fFar * n * nf;
    return out;
  }

  function mat4LookAt(eye, target, up) {
    var u = up || [0, 1, 0];
    var zRaw = sub3(eye, target);
    var zLen = Math.sqrt(zRaw[0] * zRaw[0] + zRaw[1] * zRaw[1] + zRaw[2] * zRaw[2]);
    var z = zLen > 1e-6 ? [zRaw[0] / zLen, zRaw[1] / zLen, zRaw[2] / zLen] : [0, 0, 1];
    var xRaw = cross3(u, z);
    var xLen = Math.sqrt(xRaw[0] * xRaw[0] + xRaw[1] * xRaw[1] + xRaw[2] * xRaw[2]);
    var x = xLen > 1e-6 ? [xRaw[0] / xLen, xRaw[1] / xLen, xRaw[2] / xLen] : [1, 0, 0];
    var y = cross3(z, x);

    var out = new Float32Array(16);
    out[0] = x[0]; out[1] = y[0]; out[2] = z[0]; out[3] = 0;
    out[4] = x[1]; out[5] = y[1]; out[6] = z[1]; out[7] = 0;
    out[8] = x[2]; out[9] = y[2]; out[10] = z[2]; out[11] = 0;
    out[12] = -dot3(x, eye);
    out[13] = -dot3(y, eye);
    out[14] = -dot3(z, eye);
    out[15] = 1;
    return out;
  }

  function mat4FromTRS(pos, rotDeg, scale) {
    var px = pos ? safeNum(pos[0], 0) : 0;
    var py = pos ? safeNum(pos[1], 0) : 0;
    var pz = pos ? safeNum(pos[2], 0) : 0;

    var rx = (rotDeg ? safeNum(rotDeg[0], 0) : 0) * DEG2RAD;
    var ry = (rotDeg ? safeNum(rotDeg[1], 0) : 0) * DEG2RAD;
    var rz = (rotDeg ? safeNum(rotDeg[2], 0) : 0) * DEG2RAD;

    var sx = 1;
    var sy = 1;
    var sz = 1;
    if (typeof scale === 'number') {
      sx = sy = sz = safeNum(scale, 1);
    } else if (Array.isArray(scale)) {
      sx = safeNum(scale[0], 1);
      sy = safeNum(scale[1], 1);
      sz = safeNum(scale[2], 1);
    }

    var cx = Math.cos(rx), srx = Math.sin(rx);
    var cy = Math.cos(ry), sry = Math.sin(ry);
    var cz = Math.cos(rz), srz = Math.sin(rz);

    /* Right-handed Y * X * Z rotation */
    var r00 = cy * cz + sry * srx * srz;
    var r01 = -cy * srz + sry * srx * cz;
    var r02 = sry * cx;

    var r10 = cx * srz;
    var r11 = cx * cz;
    var r12 = -srx;

    var r20 = -sry * cz + cy * srx * srz;
    var r21 = sry * srz + cy * srx * cz;
    var r22 = cy * cx;

    var out = new Float32Array(16);
    out[0] = r00 * sx; out[1] = r10 * sx; out[2] = r20 * sx; out[3] = 0;
    out[4] = r01 * sy; out[5] = r11 * sy; out[6] = r21 * sy; out[7] = 0;
    out[8] = r02 * sz; out[9] = r12 * sz; out[10] = r22 * sz; out[11] = 0;
    out[12] = px;      out[13] = py;      out[14] = pz;      out[15] = 1;
    return out;
  }

  function transformPoint(m, x, y, z) {
    return [
      m[0] * x + m[4] * y + m[8] * z + m[12],
      m[1] * x + m[5] * y + m[9] * z + m[13],
      m[2] * x + m[6] * y + m[10] * z + m[14]
    ];
  }

  function mat3Det(m) {
    var a00 = m[0], a10 = m[1], a20 = m[2];
    var a01 = m[4], a11 = m[5], a21 = m[6];
    var a02 = m[8], a12 = m[9], a22 = m[10];
    return (
      a00 * (a11 * a22 - a12 * a21) -
      a01 * (a10 * a22 - a12 * a20) +
      a02 * (a10 * a21 - a11 * a20)
    );
  }

  function transformNormal(m, nx, ny, nz) {
    var a00 = m[0], a10 = m[1], a20 = m[2];
    var a01 = m[4], a11 = m[5], a21 = m[6];
    var a02 = m[8], a12 = m[9], a22 = m[10];

    var c00 = a11 * a22 - a12 * a21;
    var c01 = -(a10 * a22 - a12 * a20);
    var c02 = a10 * a21 - a11 * a20;

    var c10 = -(a01 * a22 - a02 * a21);
    var c11 = a00 * a22 - a02 * a20;
    var c12 = -(a00 * a21 - a01 * a20);

    var c20 = a01 * a12 - a02 * a11;
    var c21 = -(a00 * a12 - a02 * a10);
    var c22 = a00 * a11 - a01 * a10;

    var det = a00 * c00 + a01 * c01 + a02 * c02;
    var sign = det < 0 ? -1 : 1;

    return normalize3([
      (c00 * nx + c01 * ny + c02 * nz) * sign,
      (c10 * nx + c11 * ny + c12 * nz) * sign,
      (c20 * nx + c21 * ny + c22 * nz) * sign
    ]);
  }

  function computeCamera(params) {
    var p = params || {};
    var yaw = normalizeYawDeg(safeNum(p.yaw, 0));
    var pitch = clamp(safeNum(p.pitch, -22), CONSTANTS.PITCH_MIN, CONSTANTS.PITCH_MAX);
    var zoom = clamp(safeNum(p.zoom, 1.0), CONSTANTS.ZOOM_MIN, CONSTANTS.ZOOM_MAX);
    var baseDist = Math.max(1.5, safeNum(p.distance, CONSTANTS.DEFAULT_DISTANCE));
    var fov = clamp(safeNum(p.fov, CONSTANTS.FOV_DEG), 15, 120);
    var aspect = clamp(safeNum(p.aspect, 1.6), 0.2, 6.0);
    var tgt = Array.isArray(p.target) && p.target.length >= 3
      ? [safeNum(p.target[0], 0), safeNum(p.target[1], 0.55), safeNum(p.target[2], 0)]
      : [0, 0.55, 0];

    /* Negative pitchDeg = camera elevated above looking downward */
    var elevRad = -pitch * DEG2RAD;
    var yawRad = yaw * DEG2RAD;
    var dist = baseDist / zoom;
    var cosElev = Math.cos(elevRad);

    var eye = [
      tgt[0] + dist * cosElev * Math.sin(yawRad),
      tgt[1] + dist * Math.sin(elevRad),
      tgt[2] + dist * cosElev * Math.cos(yawRad)
    ];

    var view = mat4LookAt(eye, tgt, [0, 1, 0]);
    var proj = mat4Perspective(fov, aspect, 0.1, 100.0);
    var mvp = mat4Multiply(proj, view);

    return {
      eye: eye,
      target: tgt,
      yaw: yaw,
      pitch: pitch,
      zoom: zoom,
      distance: baseDist,
      fov: fov,
      aspect: aspect,
      view: view,
      proj: proj,
      mvp: mvp
    };
  }

  function projectPoint(mvp, pt, cssW, cssH) {
    var x = safeNum(pt[0], 0);
    var y = safeNum(pt[1], 0);
    var z = safeNum(pt[2], 0);
    var w = Math.max(1, safeNum(cssW, 640));
    var h = Math.max(1, safeNum(cssH, 400));

    var cx = mvp[0] * x + mvp[4] * y + mvp[8] * z + mvp[12];
    var cy = mvp[1] * x + mvp[5] * y + mvp[9] * z + mvp[13];
    var cz = mvp[2] * x + mvp[6] * y + mvp[10] * z + mvp[14];
    var cw = mvp[3] * x + mvp[7] * y + mvp[11] * z + mvp[15];

    if (!isFiniteNum(cw) || cw <= 1e-4) {
      return {
        visible: false,
        u: w * 0.5,
        v: h * 0.5,
        ndcX: 0,
        ndcY: 0,
        ndcZ: 2,
        cw: safeNum(cw, 0)
      };
    }

    var ndcX = cx / cw;
    var ndcY = cy / cw;
    var ndcZ = cz / cw;

    return {
      visible: cw > 0.05 && ndcZ >= -1.05 && ndcZ <= 1.05,
      u: (ndcX * 0.5 + 0.5) * w,
      v: (0.5 - ndcY * 0.5) * h,
      ndcX: ndcX,
      ndcY: ndcY,
      ndcZ: ndcZ,
      cw: cw
    };
  }

  /* ------------------------------------------------------------------------
     Declarative Procedural MeshBuilder (8 Primitive Families, Zero DOM)
     ------------------------------------------------------------------------ */

  function createBuilder() {
    return {
      positions: [],
      normals: [],
      colors: [],
      emissives: [],
      animData: [],
      triPartIds: [],
      triHighlightable: []
    };
  }

  function parseAnimHint(anim) {
    if (!anim || typeof anim !== 'object') {
      return [0, 0, 0, 0];
    }
    var mode = String(anim.mode || '').toLowerCase();
    var speed = clamp(safeNum(anim.speed, 1.8), 0.1, 12.0);
    var amp = clamp(safeNum(anim.amp, 0.03), 0, 0.5);
    var phase = safeNum(anim.phase, 0);
    if (mode === 'pulse') {
      return [0, speed, phase, clamp(safeNum(anim.amp, 0.22), 0, 0.8)];
    }
    if (mode === 'float' || mode === 'bob') {
      return [amp, speed, phase, 0];
    }
    return [0, 0, 0, 0];
  }

  function emitWorldTri(builder, w0, w1, w2, nOut, meta) {
    var e1 = sub3(w1, w0);
    var e2 = sub3(w2, w0);
    var fn = cross3(e1, e2);
    var len = Math.sqrt(fn[0] * fn[0] + fn[1] * fn[1] + fn[2] * fn[2]);
    var a = w0, b = w1, c = w2;
    var normal;

    if (len < 1e-10) {
      normal = nOut ? normalize3(nOut) : [0, 1, 0];
    } else {
      normal = [fn[0] / len, fn[1] / len, fn[2] / len];
      if (nOut && dot3(normal, nOut) < 0) {
        b = w2;
        c = w1;
        normal = [-normal[0], -normal[1], -normal[2]];
      }
    }

    var col = meta.color;
    var emis = meta.emissive;
    var anim = meta.anim;

    builder.positions.push(
      a[0], a[1], a[2],
      b[0], b[1], b[2],
      c[0], c[1], c[2]
    );
    builder.normals.push(
      normal[0], normal[1], normal[2],
      normal[0], normal[1], normal[2],
      normal[0], normal[1], normal[2]
    );
    builder.colors.push(
      col[0], col[1], col[2],
      col[0], col[1], col[2],
      col[0], col[1], col[2]
    );
    builder.emissives.push(emis, emis, emis);
    builder.animData.push(
      anim[0], anim[1], anim[2], anim[3],
      anim[0], anim[1], anim[2], anim[3],
      anim[0], anim[1], anim[2], anim[3]
    );
    builder.triPartIds.push(meta.partId);
    builder.triHighlightable.push(meta.highlightable ? 1 : 0);
  }

  function emitLocalTri(builder, mat, p0, p1, p2, localOutward, meta) {
    var w0 = transformPoint(mat, p0[0], p0[1], p0[2]);
    var w1 = transformPoint(mat, p1[0], p1[1], p1[2]);
    var w2 = transformPoint(mat, p2[0], p2[1], p2[2]);
    var wn = localOutward ? transformNormal(mat, localOutward[0], localOutward[1], localOutward[2]) : null;
    if (!wn && mat3Det(mat) < 0) {
      emitWorldTri(builder, w0, w2, w1, null, meta);
      return;
    }
    emitWorldTri(builder, w0, w1, w2, wn, meta);
  }

  function emitLocalQuad(builder, mat, p0, p1, p2, p3, localOutward, meta) {
    emitLocalTri(builder, mat, p0, p1, p2, localOutward, meta);
    emitLocalTri(builder, mat, p0, p2, p3, localOutward, meta);
  }

  function buildMeta(p) {
    var partId = typeof p.partId === 'string' && p.partId.length > 0 ? p.partId : null;
    return {
      color: parseColor(p.color),
      partId: partId,
      highlightable: p.highlightable !== undefined ? !!p.highlightable : (partId !== null),
      emissive: clamp(safeNum(p.emissive, 0), 0, 1),
      anim: parseAnimHint(p.animated),
      doubleSided: p.doubleSided === true
    };
  }

  function addBox(builder, p) {
    var size = Array.isArray(p.size) ? p.size : [1, 1, 1];
    var hx = Math.max(1e-4, Math.abs(safeNum(size[0], 1))) * 0.5;
    var hy = Math.max(1e-4, Math.abs(safeNum(size[1], 1))) * 0.5;
    var hz = Math.max(1e-4, Math.abs(safeNum(size[2], 1))) * 0.5;
    var mat = mat4FromTRS(p.pos, p.rot, p.scale);
    var meta = buildMeta(p);

    /* +Z */
    emitLocalQuad(builder, mat, [-hx, -hy, hz], [hx, -hy, hz], [hx, hy, hz], [-hx, hy, hz], [0, 0, 1], meta);
    /* -Z */
    emitLocalQuad(builder, mat, [hx, -hy, -hz], [-hx, -hy, -hz], [-hx, hy, -hz], [hx, hy, -hz], [0, 0, -1], meta);
    /* +X */
    emitLocalQuad(builder, mat, [hx, -hy, hz], [hx, -hy, -hz], [hx, hy, -hz], [hx, hy, hz], [1, 0, 0], meta);
    /* -X */
    emitLocalQuad(builder, mat, [-hx, -hy, -hz], [-hx, -hy, hz], [-hx, hy, hz], [-hx, hy, -hz], [-1, 0, 0], meta);
    /* +Y */
    emitLocalQuad(builder, mat, [-hx, hy, hz], [hx, hy, hz], [hx, hy, -hz], [-hx, hy, -hz], [0, 1, 0], meta);
    /* -Y */
    emitLocalQuad(builder, mat, [-hx, -hy, -hz], [hx, -hy, -hz], [hx, -hy, hz], [-hx, -hy, hz], [0, -1, 0], meta);
  }

  function addPrism(builder, p) {
    var size = Array.isArray(p.size) ? p.size : [1, 1, 1];
    var hx = Math.max(1e-4, Math.abs(safeNum(size[0], 1))) * 0.5;
    var hy = Math.max(1e-4, Math.abs(safeNum(size[1], 1))) * 0.5;
    var hz = Math.max(1e-4, Math.abs(safeNum(size[2], 1))) * 0.5;
    var mat = mat4FromTRS(p.pos, p.rot, p.scale);
    var meta = buildMeta(p);

    /* Optional frustum prism when topScale is provided (12 tris) */
    if (Array.isArray(p.topScale) && p.topScale.length >= 2) {
      var tx = hx * clamp(safeNum(p.topScale[0], 0.6), 0.02, 2.0);
      var tz = hz * clamp(safeNum(p.topScale[1], 0.6), 0.02, 2.0);
      emitLocalQuad(builder, mat, [-hx, -hy, hz], [hx, -hy, hz], [tx, hy, tz], [-tx, hy, tz], [0, 0.2, 1], meta);
      emitLocalQuad(builder, mat, [hx, -hy, -hz], [-hx, -hy, -hz], [-tx, hy, -tz], [tx, hy, -tz], [0, 0.2, -1], meta);
      emitLocalQuad(builder, mat, [hx, -hy, hz], [hx, -hy, -hz], [tx, hy, -tz], [tx, hy, tz], [1, 0.2, 0], meta);
      emitLocalQuad(builder, mat, [-hx, -hy, -hz], [-hx, -hy, hz], [-tx, hy, tz], [-tx, hy, -tz], [-1, 0.2, 0], meta);
      emitLocalQuad(builder, mat, [-tx, hy, tz], [tx, hy, tz], [tx, hy, -tz], [-tx, hy, -tz], [0, 1, 0], meta);
      emitLocalQuad(builder, mat, [-hx, -hy, -hz], [hx, -hy, -hz], [hx, -hy, hz], [-hx, -hy, hz], [0, -1, 0], meta);
      return;
    }

    if (p.shape === 'ramp' || p.wedge === true) {
      /* Right-angled ramp wedge: 8 tris */
      emitLocalQuad(builder, mat, [-hx, -hy, -hz], [hx, -hy, -hz], [hx, -hy, hz], [-hx, -hy, hz], [0, -1, 0], meta);
      emitLocalQuad(builder, mat, [hx, -hy, hz], [hx, -hy, -hz], [hx, hy, -hz], [hx, hy, hz], [1, 0, 0], meta);
      emitLocalTri(builder, mat, [-hx, -hy, hz], [hx, -hy, hz], [hx, hy, hz], [0, 0, 1], meta);
      emitLocalTri(builder, mat, [hx, -hy, -hz], [-hx, -hy, -hz], [hx, hy, -hz], [0, 0, -1], meta);
      emitLocalQuad(builder, mat, [-hx, -hy, -hz], [-hx, -hy, hz], [hx, hy, hz], [hx, hy, -hz], [-hy, hx, 0], meta);
      return;
    }

    /* Default symmetric triangular prism / crest: 8 tris */
    emitLocalQuad(builder, mat, [-hx, -hy, -hz], [hx, -hy, -hz], [hx, -hy, hz], [-hx, -hy, hz], [0, -1, 0], meta);
    emitLocalTri(builder, mat, [-hx, -hy, hz], [hx, -hy, hz], [0, hy, hz], [0, 0, 1], meta);
    emitLocalTri(builder, mat, [hx, -hy, -hz], [-hx, -hy, -hz], [0, hy, -hz], [0, 0, -1], meta);
    emitLocalQuad(builder, mat, [hx, -hy, hz], [hx, -hy, -hz], [0, hy, -hz], [0, hy, hz], [2 * hy, hx, 0], meta);
    emitLocalQuad(builder, mat, [-hx, -hy, -hz], [-hx, -hy, hz], [0, hy, hz], [0, hy, -hz], [-2 * hy, hx, 0], meta);
  }

  function addWedge(builder, p) {
    var copy = {};
    var keys = Object.keys(p || {});
    for (var i = 0; i < keys.length; i++) {
      copy[keys[i]] = p[keys[i]];
    }
    copy.shape = 'ramp';
    addPrism(builder, copy);
  }

  function addCylinder(builder, p) {
    var defaultR = Math.max(0.001, Math.abs(safeNum(p.radius, 0.5)));
    var rt = p.radiusTop !== undefined ? Math.max(0, safeNum(p.radiusTop, defaultR)) : defaultR;
    var rb = p.radiusBottom !== undefined ? Math.max(0, safeNum(p.radiusBottom, defaultR)) : defaultR;
    if (rt < 1e-6 && rb < 1e-6) {
      rb = defaultR;
    }
    var h = Math.max(1e-4, Math.abs(safeNum(p.height, 1.0)));
    var hy = h * 0.5;
    var segs = Math.round(clamp(safeNum(p.segments, 12), 3, 32));
    var capTop = p.capTop !== false;
    var capBottom = p.capBottom !== false;
    var mat = mat4FromTRS(p.pos, p.rot, p.scale);
    var meta = buildMeta(p);

    var i, a0, a1, c0, s0, c1, s1, cm, sm;
    var b0, b1, t0, t1, sideOut;
    var topCenter = [0, hy, 0];
    var botCenter = [0, -hy, 0];

    for (i = 0; i < segs; i++) {
      a0 = (i / segs) * TWO_PI;
      a1 = ((i + 1) / segs) * TWO_PI;
      c0 = Math.cos(a0); s0 = Math.sin(a0);
      c1 = Math.cos(a1); s1 = Math.sin(a1);
      cm = Math.cos((a0 + a1) * 0.5);
      sm = Math.sin((a0 + a1) * 0.5);

      b0 = [rb * c0, -hy, rb * s0];
      b1 = [rb * c1, -hy, rb * s1];
      t0 = [rt * c0, hy, rt * s0];
      t1 = [rt * c1, hy, rt * s1];

      var slopeY = (rb - rt) / h;
      sideOut = [cm, slopeY, sm];

      if (rt <= 1e-6) {
        emitLocalTri(builder, mat, b0, topCenter, b1, sideOut, meta);
      } else if (rb <= 1e-6) {
        emitLocalTri(builder, mat, botCenter, t0, t1, sideOut, meta);
      } else {
        emitLocalTri(builder, mat, b0, t0, t1, sideOut, meta);
        emitLocalTri(builder, mat, b0, t1, b1, sideOut, meta);
      }

      if (capTop && rt > 1e-6) {
        emitLocalTri(builder, mat, topCenter, t1, t0, [0, 1, 0], meta);
      }
      if (capBottom && rb > 1e-6) {
        emitLocalTri(builder, mat, botCenter, b0, b1, [0, -1, 0], meta);
      }
    }
  }

  function addCone(builder, p) {
    var copy = {};
    var keys = Object.keys(p || {});
    for (var i = 0; i < keys.length; i++) {
      copy[keys[i]] = p[keys[i]];
    }
    copy.radiusTop = 0;
    copy.radiusBottom = safeNum(p.radiusBottom !== undefined ? p.radiusBottom : p.radius, 0.5);
    copy.segments = p.segments !== undefined ? p.segments : 12;
    addCylinder(builder, copy);
  }

  function addPyramid(builder, p) {
    var copy = {};
    var keys = Object.keys(p || {});
    for (var i = 0; i < keys.length; i++) {
      copy[keys[i]] = p[keys[i]];
    }
    copy.radiusTop = 0;
    copy.radiusBottom = safeNum(p.radiusBottom !== undefined ? p.radiusBottom : p.radius, 0.5);
    copy.segments = p.segments !== undefined ? p.segments : 4;
    addCylinder(builder, copy);
  }

  function addTorus(builder, p) {
    var R = Math.max(0.02, safeNum(p.radius, 0.5));
    var r = Math.max(0.005, safeNum(p.tubeRadius, 0.08));
    var rSegs = Math.round(clamp(safeNum(p.radialSegments, 14), 3, 32));
    var tSegs = Math.round(clamp(safeNum(p.tubularSegments, 6), 3, 24));
    var arcRad = clamp(safeNum(p.arcDeg, 360), 10, 360) * DEG2RAD;
    var mat = mat4FromTRS(p.pos, p.rot, p.scale);
    var meta = buildMeta(p);

    var i, j, u0, u1, v0, v1;
    function torusPt(u, v) {
      var cu = Math.cos(u), su = Math.sin(u);
      var cv = Math.cos(v), sv = Math.sin(v);
      return [(R + r * cv) * cu, r * sv, (R + r * cv) * su];
    }

    for (i = 0; i < rSegs; i++) {
      u0 = (i / rSegs) * arcRad;
      u1 = ((i + 1) / rSegs) * arcRad;
      var um = (u0 + u1) * 0.5;
      var centerM = [R * Math.cos(um), 0, R * Math.sin(um)];
      for (j = 0; j < tSegs; j++) {
        v0 = (j / tSegs) * TWO_PI;
        v1 = ((j + 1) / tSegs) * TWO_PI;
        var p00 = torusPt(u0, v0);
        var p10 = torusPt(u1, v0);
        var p11 = torusPt(u1, v1);
        var p01 = torusPt(u0, v1);
        var mid = [
          (p00[0] + p10[0] + p11[0] + p01[0]) * 0.25,
          (p00[1] + p10[1] + p11[1] + p01[1]) * 0.25,
          (p00[2] + p10[2] + p11[2] + p01[2]) * 0.25
        ];
        var outN = sub3(mid, centerM);
        emitLocalQuad(builder, mat, p00, p01, p11, p10, outN, meta);
      }
    }
  }

  function addRing(builder, p) {
    /* Supports BOTH architectural square-profile hollow ring { innerRadius, outerRadius, height, segments }
       (exact 8 * segments tris) AND torus form { radius, tubeRadius, radialSegments, tubularSegments }. */
    if (p.innerRadius === undefined && p.outerRadius === undefined && p.tubeRadius !== undefined) {
      addTorus(builder, p);
      return;
    }

    var ir = Math.max(0.01, safeNum(p.innerRadius, safeNum(p.radius, 0.4) * 0.72));
    var or = Math.max(ir + 0.01, safeNum(p.outerRadius, safeNum(p.radius, 0.4)));
    var h = Math.max(0.005, Math.abs(safeNum(p.height, 0.08)));
    var hy = h * 0.5;
    var segs = Math.round(clamp(safeNum(p.segments !== undefined ? p.segments : p.radialSegments, 12), 3, 32));
    var mat = mat4FromTRS(p.pos, p.rot, p.scale);
    var meta = buildMeta(p);

    var i, a0, a1, c0, s0, c1, s1, cm, sm;
    for (i = 0; i < segs; i++) {
      a0 = (i / segs) * TWO_PI;
      a1 = ((i + 1) / segs) * TWO_PI;
      c0 = Math.cos(a0); s0 = Math.sin(a0);
      c1 = Math.cos(a1); s1 = Math.sin(a1);
      cm = Math.cos((a0 + a1) * 0.5);
      sm = Math.sin((a0 + a1) * 0.5);

      var ob0 = [or * c0, -hy, or * s0];
      var ob1 = [or * c1, -hy, or * s1];
      var ot0 = [or * c0, hy, or * s0];
      var ot1 = [or * c1, hy, or * s1];

      var ib0 = [ir * c0, -hy, ir * s0];
      var ib1 = [ir * c1, -hy, ir * s1];
      var it0 = [ir * c0, hy, ir * s0];
      var it1 = [ir * c1, hy, ir * s1];

      /* Outer wall (+radial) */
      emitLocalQuad(builder, mat, ob0, ot0, ot1, ob1, [cm, 0, sm], meta);
      /* Inner wall (-radial) */
      emitLocalQuad(builder, mat, ib0, ib1, it1, it0, [-cm, 0, -sm], meta);
      /* Top annulus (+Y) */
      emitLocalQuad(builder, mat, it0, it1, ot1, ot0, [0, 1, 0], meta);
      /* Bottom annulus (-Y) */
      emitLocalQuad(builder, mat, ib0, ob0, ob1, ib1, [0, -1, 0], meta);
    }
  }

  function addTube(builder, p) {
    var rawPts = Array.isArray(p.points) ? p.points : [];
    var pts = [];
    var i, j;
    for (i = 0; i < rawPts.length; i++) {
      if (Array.isArray(rawPts[i]) && rawPts[i].length >= 3) {
        var pt = [safeNum(rawPts[i][0], 0), safeNum(rawPts[i][1], 0), safeNum(rawPts[i][2], 0)];
        if (pts.length === 0) {
          pts.push(pt);
        } else {
          var prev = pts[pts.length - 1];
          var d = sub3(pt, prev);
          if (Math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]) > 1e-5) {
            pts.push(pt);
          }
        }
      }
    }
    if (pts.length < 2) {
      return;
    }

    var radius = Math.max(0.004, Math.abs(safeNum(p.radius, 0.03)));
    var rSegs = Math.round(clamp(safeNum(p.radialSegments !== undefined ? p.radialSegments : p.segments, 6), 3, 20));
    var capEnds = p.capEnds !== false;
    var mat = mat4FromTRS(p.pos, p.rot, p.scale);
    var meta = buildMeta(p);

    /* Parallel-transport frames along polyline (avoids twist on vertical pipes) */
    var tangents = [];
    for (i = 0; i < pts.length; i++) {
      var tVec;
      if (i === 0) {
        tVec = sub3(pts[1], pts[0]);
      } else if (i === pts.length - 1) {
        tVec = sub3(pts[i], pts[i - 1]);
      } else {
        var tPrev = normalize3(sub3(pts[i], pts[i - 1]));
        var tNext = normalize3(sub3(pts[i + 1], pts[i]));
        var tSum = [tPrev[0] + tNext[0], tPrev[1] + tNext[1], tPrev[2] + tNext[2]];
        var sumLen = Math.sqrt(tSum[0] * tSum[0] + tSum[1] * tSum[1] + tSum[2] * tSum[2]);
        tVec = sumLen > 1e-5 ? tSum : tNext;
      }
      tangents.push(normalize3(tVec));
    }

    var normals = [];
    var binormals = [];
    var t0 = tangents[0];
    var refUp = Math.abs(dot3(t0, [0, 1, 0])) > 0.9 ? [1, 0, 0] : [0, 1, 0];
    var n0 = normalize3(cross3(t0, refUp));
    var b0 = normalize3(cross3(t0, n0));
    normals.push(n0);
    binormals.push(b0);

    for (i = 1; i < pts.length; i++) {
      var prevN = normals[i - 1];
      var ti = tangents[i];
      var proj = dot3(prevN, ti);
      var cand = [prevN[0] - ti[0] * proj, prevN[1] - ti[1] * proj, prevN[2] - ti[2] * proj];
      var cLen = Math.sqrt(cand[0] * cand[0] + cand[1] * cand[1] + cand[2] * cand[2]);
      var ni = cLen > 1e-5 ? [cand[0] / cLen, cand[1] / cLen, cand[2] / cLen] : normalize3(cross3(ti, [0, 1, 0]));
      var bi = normalize3(cross3(ti, ni));
      normals.push(ni);
      binormals.push(bi);
    }

    var rings = [];
    for (i = 0; i < pts.length; i++) {
      var ringPts = [];
      var center = pts[i];
      var niVec = normals[i];
      var biVec = binormals[i];
      for (j = 0; j < rSegs; j++) {
        var ang = (j / rSegs) * TWO_PI;
        var ca = Math.cos(ang) * radius;
        var sa = Math.sin(ang) * radius;
        ringPts.push([
          center[0] + niVec[0] * ca + biVec[0] * sa,
          center[1] + niVec[1] * ca + biVec[1] * sa,
          center[2] + niVec[2] * ca + biVec[2] * sa
        ]);
      }
      rings.push(ringPts);
    }

    for (i = 0; i < pts.length - 1; i++) {
      var cMid = [
        (pts[i][0] + pts[i + 1][0]) * 0.5,
        (pts[i][1] + pts[i + 1][1]) * 0.5,
        (pts[i][2] + pts[i + 1][2]) * 0.5
      ];
      for (j = 0; j < rSegs; j++) {
        var jNext = (j + 1) % rSegs;
        var p00 = rings[i][j];
        var p01 = rings[i][jNext];
        var p11 = rings[i + 1][jNext];
        var p10 = rings[i + 1][j];
        var qMid = [
          (p00[0] + p01[0] + p11[0] + p10[0]) * 0.25,
          (p00[1] + p01[1] + p11[1] + p10[1]) * 0.25,
          (p00[2] + p01[2] + p11[2] + p10[2]) * 0.25
        ];
        var outN = sub3(qMid, cMid);
        emitLocalQuad(builder, mat, p00, p10, p11, p01, outN, meta);
      }
    }

    if (capEnds) {
      var startN = [-tangents[0][0], -tangents[0][1], -tangents[0][2]];
      var endIdx = pts.length - 1;
      var endN = tangents[endIdx];
      for (j = 0; j < rSegs; j++) {
        var jNext2 = (j + 1) % rSegs;
        emitLocalTri(builder, mat, pts[0], rings[0][jNext2], rings[0][j], startN, meta);
        emitLocalTri(builder, mat, pts[endIdx], rings[endIdx][j], rings[endIdx][jNext2], endN, meta);
      }
    }
  }

  function addPlane(builder, p) {
    var size = Array.isArray(p.size) ? p.size : [1, 1];
    var hw = Math.max(1e-4, Math.abs(safeNum(size[0], 1))) * 0.5;
    var hh = Math.max(1e-4, Math.abs(safeNum(size[1], 1))) * 0.5;
    var mat = mat4FromTRS(p.pos, p.rot, p.scale);
    var meta = buildMeta(p);
    var isDouble = p.doubleSided !== false;

    emitLocalQuad(builder, mat, [-hw, -hh, 0.0005], [hw, -hh, 0.0005], [hw, hh, 0.0005], [-hw, hh, 0.0005], [0, 0, 1], meta);
    if (isDouble) {
      emitLocalQuad(builder, mat, [hw, -hh, -0.0005], [-hw, -hh, -0.0005], [-hw, hh, -0.0005], [hw, hh, -0.0005], [0, 0, -1], meta);
    }
  }

  function addArc(builder, p) {
    var from = Array.isArray(p.from) && p.from.length >= 3 ? p.from : [-0.5, 0.2, 0];
    var to = Array.isArray(p.to) && p.to.length >= 3 ? p.to : [0.5, 0.2, 0];
    var height = safeNum(p.height, 0.75);
    var steps = Math.round(clamp(safeNum(p.steps, 10), 2, 24));
    var pts = [];
    for (var i = 0; i <= steps; i++) {
      var t = i / steps;
      pts.push([
        safeNum(from[0], 0) + (safeNum(to[0], 0) - safeNum(from[0], 0)) * t,
        safeNum(from[1], 0) + (safeNum(to[1], 0) - safeNum(from[1], 0)) * t + 4 * height * t * (1 - t),
        safeNum(from[2], 0) + (safeNum(to[2], 0) - safeNum(from[2], 0)) * t
      ]);
    }
    addTube(builder, {
      points: pts,
      radius: p.radius !== undefined ? p.radius : 0.025,
      radialSegments: p.radialSegments !== undefined ? p.radialSegments : 6,
      capEnds: p.capEnds !== false,
      color: p.color,
      partId: p.partId,
      highlightable: p.highlightable,
      emissive: p.emissive,
      animated: p.animated
    });
  }

  var MeshBuilder = {
    createBuilder: createBuilder,
    addBox: addBox,
    addPrism: addPrism,
    addWedge: addWedge,
    addCylinder: addCylinder,
    addRing: addRing,
    addTorus: addTorus,
    addCone: addCone,
    addPyramid: addPyramid,
    addTube: addTube,
    addCable: addTube,
    addPlane: addPlane,
    addCard: addPlane,
    addArc: addArc
  };

  /* ------------------------------------------------------------------------
     Scene Compiler & Deterministic FNV-1a Stats (Node-Callable, Zero DOM)
     ------------------------------------------------------------------------ */

  function fnv1aHex(str) {
    var h = 0x811c9dc5;
    for (var i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i) & 0xff;
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    var hex = (h >>> 0).toString(16).toUpperCase();
    while (hex.length < 8) {
      hex = '0' + hex;
    }
    return hex;
  }

  function buildFloorGeometry(bounds) {
    var cx = (bounds.min[0] + bounds.max[0]) * 0.5;
    var cz = (bounds.min[2] + bounds.max[2]) * 0.5;
    var halfX = Math.max(1.5, (bounds.max[0] - bounds.min[0]) * 0.52);
    var halfZ = Math.max(1.0, (bounds.max[2] - bounds.min[2]) * 0.54);
    var innerX = halfX * 0.72;
    var innerZ = halfZ * 0.72;
    var outerX = halfX * 1.12;
    var outerZ = halfZ * 1.14;
    var segs = 24;
    var shadowPos = [];
    var shadowCol = [];
    var yShadow = 0.001;
    var i, a0, a1, c0, s0, c1, s1;

    /* Single-sided +Y contact shadow disc (CCW from above -> culled when looking up from below y=0) */
    for (i = 0; i < segs; i++) {
      a0 = (i / segs) * TWO_PI;
      a1 = ((i + 1) / segs) * TWO_PI;
      c0 = Math.cos(a0); s0 = Math.sin(a0);
      c1 = Math.cos(a1); s1 = Math.sin(a1);

      var ix0 = cx + innerX * c0, iz0 = cz + innerZ * s0;
      var ix1 = cx + innerX * c1, iz1 = cz + innerZ * s1;
      var ox0 = cx + outerX * c0, oz0 = cz + outerZ * s0;
      var ox1 = cx + outerX * c1, oz1 = cz + outerZ * s1;

      /* Inner fan triangle: center -> p1 -> p0 (+Y CCW) */
      shadowPos.push(cx, yShadow, cz, ix1, yShadow, iz1, ix0, yShadow, iz0);
      shadowCol.push(
        SHADOW_INNER_RGB[0], SHADOW_INNER_RGB[1], SHADOW_INNER_RGB[2],
        SHADOW_INNER_RGB[0], SHADOW_INNER_RGB[1], SHADOW_INNER_RGB[2],
        SHADOW_INNER_RGB[0], SHADOW_INNER_RGB[1], SHADOW_INNER_RGB[2]
      );

      /* Outer soft ring quad: i0 -> i1 -> o1 -> o0 (+Y CCW) */
      shadowPos.push(ix0, yShadow, iz0, ix1, yShadow, iz1, ox1, yShadow, oz1);
      shadowCol.push(
        SHADOW_OUTER_RGB[0], SHADOW_OUTER_RGB[1], SHADOW_OUTER_RGB[2],
        SHADOW_OUTER_RGB[0], SHADOW_OUTER_RGB[1], SHADOW_OUTER_RGB[2],
        SHADOW_OUTER_RGB[0], SHADOW_OUTER_RGB[1], SHADOW_OUTER_RGB[2]
      );
      shadowPos.push(ix0, yShadow, iz0, ox1, yShadow, oz1, ox0, yShadow, oz0);
      shadowCol.push(
        SHADOW_OUTER_RGB[0], SHADOW_OUTER_RGB[1], SHADOW_OUTER_RGB[2],
        SHADOW_OUTER_RGB[0], SHADOW_OUTER_RGB[1], SHADOW_OUTER_RGB[2],
        SHADOW_OUTER_RGB[0], SHADOW_OUTER_RGB[1], SHADOW_OUTER_RGB[2]
      );
    }

    /* Subtle studio floor grid lines at y = 0.002 */
    var gridLines = [];
    var yGrid = 0.002;
    var extent = 3.0;
    var step = 0.75;
    var g;
    for (g = -extent; g <= extent + 0.001; g += step) {
      gridLines.push(-extent, yGrid, g, extent, yGrid, g);
      gridLines.push(g, yGrid, -extent, g, yGrid, extent);
    }

    return {
      shadowPositions: new Float32Array(shadowPos),
      shadowColors: new Float32Array(shadowCol),
      shadowVertexCount: shadowPos.length / 3,
      gridLines: new Float32Array(gridLines),
      gridVertexCount: gridLines.length / 3
    };
  }

  function compileScene(sceneDef) {
    var def = sceneDef && typeof sceneDef === 'object' ? sceneDef : {};
    var primitives = Array.isArray(def.primitives) ? def.primitives : [];
    var builder = createBuilder();
    var i;

    for (i = 0; i < primitives.length; i++) {
      var p = primitives[i];
      if (!p || typeof p !== 'object') {
        continue;
      }
      var kind = String(p.type || 'box').toLowerCase();
      if (kind === 'box') {
        addBox(builder, p);
      } else if (kind === 'prism') {
        addPrism(builder, p);
      } else if (kind === 'wedge') {
        addWedge(builder, p);
      } else if (kind === 'cylinder') {
        addCylinder(builder, p);
      } else if (kind === 'ring') {
        addRing(builder, p);
      } else if (kind === 'torus') {
        addTorus(builder, p);
      } else if (kind === 'cone') {
        addCone(builder, p);
      } else if (kind === 'pyramid') {
        addPyramid(builder, p);
      } else if (kind === 'tube' || kind === 'cable') {
        addTube(builder, p);
      } else if (kind === 'plane' || kind === 'card') {
        addPlane(builder, p);
      } else if (kind === 'arc') {
        addArc(builder, p);
      } else {
        addBox(builder, p);
      }
    }

    var positions = new Float32Array(builder.positions);
    var normals = new Float32Array(builder.normals);
    var colors = new Float32Array(builder.colors);
    var emissives = new Float32Array(builder.emissives);
    var animData = new Float32Array(builder.animData);
    var triCount = builder.triPartIds.length;
    var vertexCount = triCount * 3;
    var highlights = new Float32Array(vertexCount);
    var triHighlightable = new Uint8Array(builder.triHighlightable);

    var hasNaN = false;
    var hasAnimated = false;
    var minX = Infinity, minY = Infinity, minZ = Infinity;
    var maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;

    for (i = 0; i < positions.length; i += 3) {
      var px = positions[i];
      var py = positions[i + 1];
      var pz = positions[i + 2];
      if (!isFiniteNum(px) || !isFiniteNum(py) || !isFiniteNum(pz)) {
        hasNaN = true;
        positions[i] = 0;
        positions[i + 1] = 0;
        positions[i + 2] = 0;
        continue;
      }
      if (px < minX) { minX = px; }
      if (py < minY) { minY = py; }
      if (pz < minZ) { minZ = pz; }
      if (px > maxX) { maxX = px; }
      if (py > maxY) { maxY = py; }
      if (pz > maxZ) { maxZ = pz; }
    }

    for (i = 0; i < normals.length; i++) {
      if (!isFiniteNum(normals[i])) {
        hasNaN = true;
        normals[i] = (i % 3 === 1) ? 1 : 0;
      }
    }

    for (i = 0; i < animData.length; i += 4) {
      if (animData[i] !== 0 || animData[i + 3] !== 0) {
        hasAnimated = true;
        break;
      }
    }

    if (triCount === 0) {
      minX = -1; minY = 0; minZ = -1;
      maxX = 1; maxY = 1; maxZ = 1;
    }

    var center = [(minX + maxX) * 0.5, (minY + maxY) * 0.5, (minZ + maxZ) * 0.5];
    var dx = maxX - center[0];
    var dy = maxY - center[1];
    var dz = maxZ - center[2];
    var radius = Math.sqrt(dx * dx + dy * dy + dz * dz);

    var partSet = {};
    var partToTris = {};
    for (i = 0; i < triCount; i++) {
      var pid = builder.triPartIds[i];
      if (pid) {
        partSet[pid] = true;
        if (!partToTris[pid]) {
          partToTris[pid] = [];
        }
        partToTris[pid].push(i);
      }
    }
    var partIds = Object.keys(partSet).sort();

    /* Deterministic geometry + palette + partIds fingerprint */
    var fpParts = [String(def.id || ''), String(triCount), partIds.join(',')];
    for (i = 0; i < positions.length; i += 9) {
      fpParts.push(
        Math.round(positions[i] * 100) + ':' +
        Math.round(positions[i + 1] * 100) + ':' +
        Math.round(positions[i + 2] * 100) + ':' +
        Math.round(colors[i] * 255) + ':' +
        Math.round(colors[i + 1] * 255) + ':' +
        Math.round(colors[i + 2] * 255)
      );
    }
    var fingerprint = fnv1aHex(fpParts.join('|'));

    var bounds = {
      min: [minX, minY, minZ],
      max: [maxX, maxY, maxZ],
      center: center,
      radius: radius
    };

    var floor = buildFloorGeometry(bounds);

    return {
      positions: positions,
      normals: normals,
      colors: colors,
      emissives: emissives,
      animData: animData,
      highlights: highlights,
      triPartIds: builder.triPartIds,
      triHighlightable: triHighlightable,
      partToTris: partToTris,
      hasAnimated: hasAnimated,
      floor: floor,
      stats: {
        triangleCount: triCount,
        vertexCount: vertexCount,
        primitiveCount: primitives.length,
        partCount: partIds.length,
        partIds: partIds,
        bounds: bounds,
        hasNaN: hasNaN,
        fingerprint: fingerprint
      }
    };
  }

  function getSceneStats(sceneDef) {
    return compileScene(sceneDef).stats;
  }

  /* ------------------------------------------------------------------------
     Renderer Preference Resolution
     ------------------------------------------------------------------------ */

  function parseQueryParam(searchStr, key) {
    var s = typeof searchStr === 'string' ? searchStr : '';
    if (!s) {
      return null;
    }
    try {
      if (typeof URLSearchParams === 'function') {
        var params = new URLSearchParams(s);
        if (params.has(key)) {
          return params.get(key);
        }
      }
    } catch (_e) {
      /* fallback regex below */
    }
    var re = new RegExp('[?&]' + key + '=([^&#]+)', 'i');
    var m = re.exec(s);
    if (!m) {
      return null;
    }
    try {
      return decodeURIComponent(m[1]);
    } catch (_e2) {
      return m[1];
    }
  }

  function resolveRendererPreference(options, searchStr) {
    var search = typeof searchStr === 'string'
      ? searchStr
      : (typeof window !== 'undefined' && window.location && typeof window.location.search === 'string'
        ? window.location.search
        : '');

    var qRenderer = parseQueryParam(search, 'renderer');
    if (qRenderer) {
      var qLow = String(qRenderer).trim().toLowerCase();
      if (qLow === '2d' || qLow === 'canvas2d') {
        return 'canvas2d';
      }
    }

    if (options && options.preferRenderer) {
      var pref = String(options.preferRenderer).trim().toLowerCase();
      if (pref === '2d' || pref === 'canvas2d') {
        return 'canvas2d';
      }
    }

    return 'webgl';
  }

  /* ------------------------------------------------------------------------
     Idempotent Zero-CDN Stylesheet Injection
     ------------------------------------------------------------------------ */

  var STYLE_CSS = [
    '[data-model3d-stage]{position:relative;overflow:hidden;max-width:100%;box-sizing:border-box;background:#F4F5F7;user-select:none;-webkit-user-select:none;}',
    '[data-model3d-stage]:focus-visible{outline:3px solid #ED1A3B;outline-offset:2px;}',
    '[data-model3d-stage] [data-model3d-canvas]{display:block;width:100%;height:100%;touch-action:none;cursor:grab;}',
    '[data-model3d-stage].is-dragging [data-model3d-canvas]{cursor:grabbing;}',
    '[data-model3d-hotspots]{position:absolute;top:0;right:0;bottom:0;left:0;overflow:hidden;pointer-events:none;z-index:2;}',
    '.hotspot-3d{position:absolute;pointer-events:auto;box-sizing:border-box;width:44px;height:44px;min-width:44px;min-height:44px;padding:0;margin:0;border-radius:9999px;border:2px solid #FFFFFF;background-color:#C8102E;color:#FFFFFF;font-family:system-ui,-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;font-size:15px;font-weight:700;line-height:1;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;box-shadow:0 2px 6px rgba(27,25,24,0.28);transition:background-color 140ms ease,border-color 140ms ease,box-shadow 140ms ease;}',
    '.hotspot-3d:hover{background-color:#A60D26;}',
    '.hotspot-3d.is-active,.hotspot-3d[aria-pressed="true"]{background-color:#1B1918;color:#FFFFFF;border-color:#ED1A3B;box-shadow:0 0 0 2px #FFFFFF,0 4px 10px rgba(27,25,24,0.36);}',
    '.hotspot-3d:focus-visible{outline:3px solid #ED1A3B;outline-offset:2px;}',
    '@media (prefers-reduced-motion: reduce){.hotspot-3d,[data-model3d-stage]{transition:none !important;animation:none !important;}}'
  ].join('\n');

  function ensureStylesInjected(doc) {
    if (!doc || !doc.createElement) {
      return;
    }
    if (doc.querySelector && doc.querySelector('style[data-rocva-3d-styles]')) {
      return;
    }
    var styleEl = doc.createElement('style');
    styleEl.setAttribute('data-rocva-3d-styles', '1');
    styleEl.textContent = STYLE_CSS;
    var parent = doc.head || doc.documentElement || doc.body;
    if (parent) {
      parent.appendChild(styleEl);
    }
  }

  /* ------------------------------------------------------------------------
     WebGL1 Shaders & Renderer Lifecycle
     ------------------------------------------------------------------------ */

  var BG_VS = [
    'attribute vec2 aPos2D;',
    'varying float vY;',
    'void main() {',
    '  vY = aPos2D.y * 0.5 + 0.5;',
    '  gl_Position = vec4(aPos2D, 0.999, 1.0);',
    '}'
  ].join('\n');

  var BG_FS = [
    'precision mediump float;',
    'uniform vec3 uTopCol;',
    'uniform vec3 uBotCol;',
    'varying float vY;',
    'void main() {',
    '  gl_FragColor = vec4(mix(uBotCol, uTopCol, clamp(vY, 0.0, 1.0)), 1.0);',
    '}'
  ].join('\n');

  var LINE_VS = [
    'attribute vec3 aPos;',
    'uniform mat4 uMVP;',
    'void main() {',
    '  gl_Position = uMVP * vec4(aPos, 1.0);',
    '}'
  ].join('\n');

  var LINE_FS = [
    'precision mediump float;',
    'uniform vec3 uColor;',
    'void main() {',
    '  gl_FragColor = vec4(uColor, 1.0);',
    '}'
  ].join('\n');

  var FLAT_VS = [
    'attribute vec3 aPos;',
    'attribute vec3 aCol;',
    'uniform mat4 uMVP;',
    'varying vec3 vColor;',
    'void main() {',
    '  vColor = aCol;',
    '  gl_Position = uMVP * vec4(aPos, 1.0);',
    '}'
  ].join('\n');

  var FLAT_FS = [
    'precision mediump float;',
    'varying vec3 vColor;',
    'void main() {',
    '  gl_FragColor = vec4(vColor, 1.0);',
    '}'
  ].join('\n');

  var MESH_VS = [
    'attribute vec3 aPos;',
    'attribute vec3 aNor;',
    'attribute vec3 aCol;',
    'attribute float aEmissive;',
    'attribute float aHighlight;',
    'attribute vec4 aAnim;',
    'uniform mat4 uMVP;',
    'uniform float uTime;',
    'uniform float uPulse;',
    'uniform float uAnimEnable;',
    'varying vec3 vColor;',
    'void main() {',
    '  vec3 pos = aPos;',
    '  float wave = sin(uTime * aAnim.y + aAnim.z);',
    '  pos.y += uAnimEnable * aAnim.x * wave;',
    '  float animGlow = uAnimEnable * aAnim.w * (0.5 + 0.5 * wave);',
    '  vec3 keyDir = normalize(vec3(0.55, 0.85, 0.45));',
    '  vec3 fillDir = normalize(vec3(-0.60, 0.35, -0.50));',
    '  vec3 n = normalize(aNor);',
    '  float diffKey = max(dot(n, keyDir), 0.0);',
    '  float diffFill = max(dot(n, fillDir), 0.0);',
    '  float hemi = 0.34 + 0.06 * (n.y * 0.5 + 0.5);',
    '  float hi = aHighlight;',
    '  vec3 tintCol = mix(aCol, vec3(0.92941, 0.10196, 0.23137), hi * (0.28 + 0.16 * uPulse));',
    '  vec3 lit = tintCol * (hemi + 0.56 * diffKey * vec3(1.0, 0.99, 0.97) + 0.18 * diffFill * vec3(0.88, 0.93, 1.0));',
    '  float emis = clamp(aEmissive + hi * (0.16 + 0.14 * uPulse) + animGlow, 0.0, 1.0);',
    '  vColor = clamp(mix(lit, tintCol, emis), 0.0, 1.0);',
    '  gl_Position = uMVP * vec4(pos, 1.0);',
    '}'
  ].join('\n');

  var MESH_FS = [
    'precision mediump float;',
    'varying vec3 vColor;',
    'void main() {',
    '  gl_FragColor = vec4(vColor, 1.0);',
    '}'
  ].join('\n');

  function compileShader(gl, type, src) {
    var sh = gl.createShader(type);
    if (!sh) { return null; }
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      gl.deleteShader(sh);
      return null;
    }
    return sh;
  }

  function linkProgram(gl, vsSrc, fsSrc, attribBindings) {
    var vs = compileShader(gl, gl.VERTEX_SHADER, vsSrc);
    var fs = compileShader(gl, gl.FRAGMENT_SHADER, fsSrc);
    if (!vs || !fs) {
      if (vs) { gl.deleteShader(vs); }
      if (fs) { gl.deleteShader(fs); }
      return null;
    }
    var prog = gl.createProgram();
    if (!prog) {
      gl.deleteShader(vs);
      gl.deleteShader(fs);
      return null;
    }
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    for (var i = 0; i < attribBindings.length; i++) {
      gl.bindAttribLocation(prog, attribBindings[i][0], attribBindings[i][1]);
    }
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      gl.deleteProgram(prog);
      gl.deleteShader(vs);
      gl.deleteShader(fs);
      return null;
    }
    return { program: prog, vs: vs, fs: fs };
  }

  function createBuffer(gl, data, usage) {
    var buf = gl.createBuffer();
    if (!buf) { return null; }
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, data, usage || gl.STATIC_DRAW);
    return buf;
  }

  function destroyWebGLResources(gl, res) {
    if (!gl || !res) { return; }
    try {
      var bufs = res.buffers || [];
      var i;
      for (i = 0; i < bufs.length; i++) {
        if (bufs[i]) { gl.deleteBuffer(bufs[i]); }
      }
      var progs = res.programs || [];
      for (i = 0; i < progs.length; i++) {
        if (progs[i]) {
          if (progs[i].program) { gl.deleteProgram(progs[i].program); }
          if (progs[i].vs) { gl.deleteShader(progs[i].vs); }
          if (progs[i].fs) { gl.deleteShader(progs[i].fs); }
        }
      }
    } catch (_e) {
      /* ignore cleanup errors on already lost context */
    }
  }

  function initWebGLResources(gl, compiled) {
    var bgLink = linkProgram(gl, BG_VS, BG_FS, [[0, 'aPos2D']]);
    var lineLink = linkProgram(gl, LINE_VS, LINE_FS, [[0, 'aPos']]);
    var flatLink = linkProgram(gl, FLAT_VS, FLAT_FS, [[0, 'aPos'], [1, 'aCol']]);
    var meshLink = linkProgram(gl, MESH_VS, MESH_FS, [
      [0, 'aPos'],
      [1, 'aNor'],
      [2, 'aCol'],
      [3, 'aEmissive'],
      [4, 'aHighlight'],
      [5, 'aAnim']
    ]);

    if (!bgLink || !lineLink || !flatLink || !meshLink) {
      destroyWebGLResources(gl, { programs: [bgLink, lineLink, flatLink, meshLink], buffers: [] });
      return null;
    }

    var bgQuad = new Float32Array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1]);
    var bgBuf = createBuffer(gl, bgQuad, gl.STATIC_DRAW);
    var gridBuf = createBuffer(gl, compiled.floor.gridLines, gl.STATIC_DRAW);
    var shadowPosBuf = createBuffer(gl, compiled.floor.shadowPositions, gl.STATIC_DRAW);
    var shadowColBuf = createBuffer(gl, compiled.floor.shadowColors, gl.STATIC_DRAW);
    var posBuf = createBuffer(gl, compiled.positions, gl.STATIC_DRAW);
    var norBuf = createBuffer(gl, compiled.normals, gl.STATIC_DRAW);
    var colBuf = createBuffer(gl, compiled.colors, gl.STATIC_DRAW);
    var emisBuf = createBuffer(gl, compiled.emissives, gl.STATIC_DRAW);
    var hiBuf = createBuffer(gl, compiled.highlights, gl.DYNAMIC_DRAW);
    var animBuf = createBuffer(gl, compiled.animData, gl.STATIC_DRAW);

    var allBufs = [bgBuf, gridBuf, shadowPosBuf, shadowColBuf, posBuf, norBuf, colBuf, emisBuf, hiBuf, animBuf];
    for (var i = 0; i < allBufs.length; i++) {
      if (!allBufs[i]) {
        destroyWebGLResources(gl, { programs: [bgLink, lineLink, flatLink, meshLink], buffers: allBufs });
        return null;
      }
    }

    return {
      programs: [bgLink, lineLink, flatLink, meshLink],
      buffers: allBufs,
      bg: {
        prog: bgLink.program,
        buf: bgBuf,
        uTopCol: gl.getUniformLocation(bgLink.program, 'uTopCol'),
        uBotCol: gl.getUniformLocation(bgLink.program, 'uBotCol')
      },
      line: {
        prog: lineLink.program,
        buf: gridBuf,
        count: compiled.floor.gridVertexCount,
        uMVP: gl.getUniformLocation(lineLink.program, 'uMVP'),
        uColor: gl.getUniformLocation(lineLink.program, 'uColor')
      },
      flat: {
        prog: flatLink.program,
        posBuf: shadowPosBuf,
        colBuf: shadowColBuf,
        count: compiled.floor.shadowVertexCount,
        uMVP: gl.getUniformLocation(flatLink.program, 'uMVP')
      },
      mesh: {
        prog: meshLink.program,
        posBuf: posBuf,
        norBuf: norBuf,
        colBuf: colBuf,
        emisBuf: emisBuf,
        hiBuf: hiBuf,
        animBuf: animBuf,
        count: compiled.stats.vertexCount,
        uMVP: gl.getUniformLocation(meshLink.program, 'uMVP'),
        uTime: gl.getUniformLocation(meshLink.program, 'uTime'),
        uPulse: gl.getUniformLocation(meshLink.program, 'uPulse'),
        uAnimEnable: gl.getUniformLocation(meshLink.program, 'uAnimEnable')
      }
    };
  }

  function disableExtraAttribs(gl, fromLoc, maxLoc) {
    for (var loc = fromLoc; loc <= maxLoc; loc++) {
      gl.disableVertexAttribArray(loc);
    }
  }

  function renderWebGLFrame(gl, res, cam, timeSec, pulse, animEnable, backingW, backingH) {
    if (!gl || !res || gl.isContextLost()) {
      return false;
    }

    gl.viewport(0, 0, backingW, backingH);
    gl.clearColor(STUDIO_BG_TOP[0], STUDIO_BG_TOP[1], STUDIO_BG_TOP[2], 1.0);
    gl.clearDepth(1.0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

    /* 1. Fullscreen Studio Gradient Backdrop */
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.CULL_FACE);
    gl.depthMask(false);
    disableExtraAttribs(gl, 1, 5);
    gl.useProgram(res.bg.prog);
    gl.uniform3fv(res.bg.uTopCol, STUDIO_BG_TOP);
    gl.uniform3fv(res.bg.uBotCol, STUDIO_BG_BOT);
    gl.bindBuffer(gl.ARRAY_BUFFER, res.bg.buf);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.TRIANGLES, 0, 6);

    gl.depthMask(true);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.enable(gl.CULL_FACE);
    gl.cullFace(gl.BACK);
    gl.frontFace(gl.CCW);

    /* 2. Single-Sided +Y Contact Shadow Disc (culled cleanly if camera dips below y=0) */
    if (res.flat.count > 0) {
      disableExtraAttribs(gl, 2, 5);
      gl.useProgram(res.flat.prog);
      gl.uniformMatrix4fv(res.flat.uMVP, false, cam.mvp);
      gl.bindBuffer(gl.ARRAY_BUFFER, res.flat.posBuf);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, res.flat.colBuf);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.TRIANGLES, 0, res.flat.count);
    }

    /* 3. Subtle Studio Floor Grid (only when eye above floor y=0.002) */
    if (res.line.count > 0 && cam.eye[1] > 0.01) {
      disableExtraAttribs(gl, 1, 5);
      gl.useProgram(res.line.prog);
      gl.uniformMatrix4fv(res.line.uMVP, false, cam.mvp);
      gl.uniform3fv(res.line.uColor, FLOOR_GRID_RGB);
      gl.bindBuffer(gl.ARRAY_BUFFER, res.line.buf);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.LINES, 0, res.line.count);
    }

    /* 4. Main Shaded 3D Scene Meshes */
    if (res.mesh.count > 0) {
      gl.useProgram(res.mesh.prog);
      gl.uniformMatrix4fv(res.mesh.uMVP, false, cam.mvp);
      gl.uniform1f(res.mesh.uTime, timeSec);
      gl.uniform1f(res.mesh.uPulse, pulse);
      gl.uniform1f(res.mesh.uAnimEnable, animEnable);

      gl.bindBuffer(gl.ARRAY_BUFFER, res.mesh.posBuf);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);

      gl.bindBuffer(gl.ARRAY_BUFFER, res.mesh.norBuf);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);

      gl.bindBuffer(gl.ARRAY_BUFFER, res.mesh.colBuf);
      gl.enableVertexAttribArray(2);
      gl.vertexAttribPointer(2, 3, gl.FLOAT, false, 0, 0);

      gl.bindBuffer(gl.ARRAY_BUFFER, res.mesh.emisBuf);
      gl.enableVertexAttribArray(3);
      gl.vertexAttribPointer(3, 1, gl.FLOAT, false, 0, 0);

      gl.bindBuffer(gl.ARRAY_BUFFER, res.mesh.hiBuf);
      gl.enableVertexAttribArray(4);
      gl.vertexAttribPointer(4, 1, gl.FLOAT, false, 0, 0);

      gl.bindBuffer(gl.ARRAY_BUFFER, res.mesh.animBuf);
      gl.enableVertexAttribArray(5);
      gl.vertexAttribPointer(5, 4, gl.FLOAT, false, 0, 0);

      gl.drawArrays(gl.TRIANGLES, 0, res.mesh.count);
    }

    return true;
  }

  /* ------------------------------------------------------------------------
     Canvas2D Software 3D Renderer (Exact Shared MVP, Culling & Shading)
     ------------------------------------------------------------------------ */

  function shadeVertexBytes(nx, ny, nz, cr, cg, cb, emisIn, hi, pulse, animGlow, outRgb) {
    var diffKey = Math.max(0, nx * KEY_LIGHT[0] + ny * KEY_LIGHT[1] + nz * KEY_LIGHT[2]);
    var diffFill = Math.max(0, nx * FILL_LIGHT[0] + ny * FILL_LIGHT[1] + nz * FILL_LIGHT[2]);
    var hemi = 0.34 + 0.06 * (ny * 0.5 + 0.5);

    var tintMix = hi * (0.28 + 0.16 * pulse);
    var tr = cr + (HIGHLIGHT_RED[0] - cr) * tintMix;
    var tg = cg + (HIGHLIGHT_RED[1] - cg) * tintMix;
    var tb = cb + (HIGHLIGHT_RED[2] - cb) * tintMix;

    var litR = tr * (hemi + 0.56 * diffKey * 1.00 + 0.18 * diffFill * 0.88);
    var litG = tg * (hemi + 0.56 * diffKey * 0.99 + 0.18 * diffFill * 0.93);
    var litB = tb * (hemi + 0.56 * diffKey * 0.97 + 0.18 * diffFill * 1.00);

    var emis = clamp(emisIn + hi * (0.16 + 0.14 * pulse) + animGlow, 0, 1);
    outRgb[0] = Math.round(clamp(litR + (tr - litR) * emis, 0, 1) * 255);
    outRgb[1] = Math.round(clamp(litG + (tg - litG) * emis, 0, 1) * 255);
    outRgb[2] = Math.round(clamp(litB + (tb - litB) * emis, 0, 1) * 255);
  }

  function renderCanvas2DFrame(ctx, compiled, cam, timeSec, pulse, animEnable, cssW, cssH, dpr, drawList) {
    if (!ctx) {
      return false;
    }

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    /* 1. Studio Backdrop Gradient (#F4F5F7 -> #E8ECF1) */
    var grad = ctx.createLinearGradient(0, 0, 0, cssH);
    grad.addColorStop(0, '#F4F5F7');
    grad.addColorStop(1, '#E8ECF1');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, cssW, cssH);

    var m = cam.mvp;
    var i;

    /* 2. Single-Sided +Y Floor Contact Shadow & Grid (only if camera above floor) */
    if (cam.eye[1] > 0.01) {
      var sPos = compiled.floor.shadowPositions;
      var sCol = compiled.floor.shadowColors;
      for (i = 0; i < sPos.length; i += 9) {
        var sp0 = projectPoint(m, [sPos[i], sPos[i + 1], sPos[i + 2]], cssW, cssH);
        var sp1 = projectPoint(m, [sPos[i + 3], sPos[i + 4], sPos[i + 5]], cssW, cssH);
        var sp2 = projectPoint(m, [sPos[i + 6], sPos[i + 7], sPos[i + 8]], cssW, cssH);
        if (sp0.cw <= 0.08 || sp1.cw <= 0.08 || sp2.cw <= 0.08) { continue; }
        var sArea = (sp1.u - sp0.u) * (sp2.v - sp0.v) - (sp1.v - sp0.v) * (sp2.u - sp0.u);
        if (sArea >= 0) { continue; }
        var scCss = 'rgb(' + Math.round(sCol[i] * 255) + ',' + Math.round(sCol[i + 1] * 255) + ',' + Math.round(sCol[i + 2] * 255) + ')';
        ctx.beginPath();
        ctx.moveTo(sp0.u, sp0.v);
        ctx.lineTo(sp1.u, sp1.v);
        ctx.lineTo(sp2.u, sp2.v);
        ctx.closePath();
        ctx.fillStyle = scCss;
        ctx.fill();
      }

      var gLines = compiled.floor.gridLines;
      ctx.strokeStyle = '#D2DAE4';
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (i = 0; i < gLines.length; i += 6) {
        var gp0 = projectPoint(m, [gLines[i], gLines[i + 1], gLines[i + 2]], cssW, cssH);
        var gp1 = projectPoint(m, [gLines[i + 3], gLines[i + 4], gLines[i + 5]], cssW, cssH);
        if (gp0.cw <= 0.08 || gp1.cw <= 0.08) { continue; }
        ctx.moveTo(gp0.u, gp0.v);
        ctx.lineTo(gp1.u, gp1.v);
      }
      ctx.stroke();
    }

    /* 3. Per-Pixel Software Z-Buffer Rasterizer (exact WebGL1 gl.LEQUAL depth parity) */
    var bw = ctx.canvas ? ctx.canvas.width : Math.max(1, Math.round(cssW * dpr));
    var bh = ctx.canvas ? ctx.canvas.height : Math.max(1, Math.round(cssH * dpr));
    if (bw < 1 || bh < 1) { return true; }

    var imgData = ctx.getImageData(0, 0, bw, bh);
    var pixels = imgData.data;
    var pixelCount = bw * bh;
    var zbuf = drawList._zbuf;
    if (!zbuf || zbuf.length !== pixelCount) {
      zbuf = new Float32Array(pixelCount);
      drawList._zbuf = zbuf;
    }
    for (i = 0; i < pixelCount; i++) {
      zbuf[i] = 1.0001;
    }

    var halfBW = bw * 0.5;
    var halfBH = bh * 0.5;
    var pos = compiled.positions;
    var nor = compiled.normals;
    var col = compiled.colors;
    var emis = compiled.emissives;
    var hiArr = compiled.highlights;
    var anim = compiled.animData;
    var triCount = compiled.stats.triangleCount;
    var rgb = [0, 0, 0];

    for (var t = 0; t < triCount; t++) {
      var vIdx = t * 3;
      var pIdx = t * 9;
      var aIdx = vIdx * 4;

      var bobAmp = anim[aIdx];
      var bobSpeed = anim[aIdx + 1];
      var bobPhase = anim[aIdx + 2];
      var pulseAmp = anim[aIdx + 3];
      var dy = 0;
      var animGlow = 0;
      if (animEnable > 0.5 && (bobAmp !== 0 || pulseAmp !== 0)) {
        var wave = Math.sin(timeSec * bobSpeed + bobPhase);
        dy = bobAmp * wave;
        animGlow = pulseAmp * (0.5 + 0.5 * wave);
      }

      var x0 = pos[pIdx],     y0 = pos[pIdx + 1] + dy, z0 = pos[pIdx + 2];
      var x1 = pos[pIdx + 3], y1 = pos[pIdx + 4] + dy, z1 = pos[pIdx + 5];
      var x2 = pos[pIdx + 6], y2 = pos[pIdx + 7] + dy, z2 = pos[pIdx + 8];

      var cw0 = m[3] * x0 + m[7] * y0 + m[11] * z0 + m[15];
      var cw1 = m[3] * x1 + m[7] * y1 + m[11] * z1 + m[15];
      var cw2 = m[3] * x2 + m[7] * y2 + m[11] * z2 + m[15];
      if (cw0 <= 0.08 || cw1 <= 0.08 || cw2 <= 0.08) {
        continue;
      }

      var invW0 = 1 / cw0;
      var invW1 = 1 / cw1;
      var invW2 = 1 / cw2;

      var u0 = ((m[0] * x0 + m[4] * y0 + m[8] * z0 + m[12]) * invW0 + 1) * halfBW;
      var v0 = (1 - (m[1] * x0 + m[5] * y0 + m[9] * z0 + m[13]) * invW0) * halfBH;
      var u1 = ((m[0] * x1 + m[4] * y1 + m[8] * z1 + m[12]) * invW1 + 1) * halfBW;
      var v1 = (1 - (m[1] * x1 + m[5] * y1 + m[9] * z1 + m[13]) * invW1) * halfBH;
      var u2 = ((m[0] * x2 + m[4] * y2 + m[8] * z2 + m[12]) * invW2 + 1) * halfBW;
      var v2 = (1 - (m[1] * x2 + m[5] * y2 + m[9] * z2 + m[13]) * invW2) * halfBH;

      /* Screen-space CCW outward check (matches gl.CULL_FACE / gl.BACK / gl.CCW) */
      var area2 = (u1 - u0) * (v2 - v0) - (v1 - v0) * (u2 - u0);
      if (area2 >= -1e-4) {
        continue;
      }

      var nz0 = (m[2] * x0 + m[6] * y0 + m[10] * z0 + m[14]) * invW0;
      var nz1 = (m[2] * x1 + m[6] * y1 + m[10] * z1 + m[14]) * invW1;
      var nz2 = (m[2] * x2 + m[6] * y2 + m[10] * z2 + m[14]) * invW2;

      var minX = Math.floor(Math.min(u0, u1, u2));
      var maxX = Math.ceil(Math.max(u0, u1, u2));
      var minY = Math.floor(Math.min(v0, v1, v2));
      var maxY = Math.ceil(Math.max(v0, v1, v2));
      if (maxX < 0 || maxY < 0 || minX >= bw || minY >= bh) {
        continue;
      }
      if (minX < 0) { minX = 0; }
      if (minY < 0) { minY = 0; }
      if (maxX >= bw) { maxX = bw - 1; }
      if (maxY >= bh) { maxY = bh - 1; }

      shadeVertexBytes(
        nor[pIdx], nor[pIdx + 1], nor[pIdx + 2],
        col[pIdx], col[pIdx + 1], col[pIdx + 2],
        emis[vIdx], hiArr[vIdx], pulse, animGlow, rgb
      );
      var rr = rgb[0], gg = rgb[1], bb = rgb[2];

      /* Barycentric edge functions (area2 < 0 -> inside when e0 <= 0 && e1 <= 0 && e2 <= 0) */
      var invArea = 1 / area2;
      var e0dx = v1 - v2, e0dy = u2 - u1;
      var e1dx = v2 - v0, e1dy = u0 - u2;
      var e2dx = v0 - v1, e2dy = u1 - u0;

      var sx = minX + 0.5;
      var sy = minY + 0.5;
      var rowE0 = (u2 - u1) * (sy - v1) - (v2 - v1) * (sx - u1);
      var rowE1 = (u0 - u2) * (sy - v2) - (v0 - v2) * (sx - u2);
      var rowE2 = (u1 - u0) * (sy - v0) - (v1 - v0) * (sx - u0);

      for (var py = minY; py <= maxY; py++) {
        var w0 = rowE0;
        var w1 = rowE1;
        var w2 = rowE2;
        var rowOff = py * bw;
        for (var px = minX; px <= maxX; px++) {
          if (w0 <= 1e-4 && w1 <= 1e-4 && w2 <= 1e-4) {
            var b0 = w0 * invArea;
            var b1 = w1 * invArea;
            var b2 = 1 - b0 - b1;
            var z = b0 * nz0 + b1 * nz1 + b2 * nz2;
            if (z >= -1 && z <= 1) {
              var idx = rowOff + px;
              if (z <= zbuf[idx]) {
                zbuf[idx] = z;
                var p4 = idx * 4;
                pixels[p4] = rr;
                pixels[p4 + 1] = gg;
                pixels[p4 + 2] = bb;
                pixels[p4 + 3] = 255;
              }
            }
          }
          w0 += e0dx;
          w1 += e1dx;
          w2 += e2dx;
        }
        rowE0 += e0dy;
        rowE1 += e1dy;
        rowE2 += e2dy;
      }
    }

    ctx.putImageData(imgData, 0, 0);
    return true;
  }

  /* ------------------------------------------------------------------------
     Hotspot Projection + 2D Anti-Overlap Separation + Clamping
     ------------------------------------------------------------------------ */

  function layoutHotspots(hotspots, cam, cssW, cssH, activeStep) {
    var count = hotspots.length;
    var items = [];
    var halfPin = CONSTANTS.HOTSPOT_SIZE_PX * 0.5;
    var minCenterX = CONSTANTS.HOTSPOT_PAD_PX + halfPin;
    var maxCenterX = Math.max(minCenterX, cssW - CONSTANTS.HOTSPOT_PAD_PX - halfPin);
    var minCenterY = CONSTANTS.HOTSPOT_PAD_PX + halfPin;
    var maxCenterY = Math.max(minCenterY, cssH - CONSTANTS.HOTSPOT_PAD_PX - halfPin);
    var i, j, iter;

    for (i = 0; i < count; i++) {
      var hs = hotspots[i];
      var proj = projectPoint(cam.mvp, hs.anchor, cssW, cssH);
      items.push({
        cx: clamp(proj.u, minCenterX, maxCenterX),
        cy: clamp(proj.v, minCenterY, maxCenterY),
        ndcZ: proj.ndcZ,
        visible: proj.visible,
        step: hs.step,
        isActive: hs.step === activeStep
      });
    }

    /* Iterative 2D anti-overlap separation so pins stay >= 48px center-to-center */
    if (count > 1 && cssW >= 240 && cssH >= 140) {
      var minSep = CONSTANTS.HOTSPOT_MIN_SEP_PX;
      for (iter = 0; iter < 6; iter++) {
        var moved = false;
        for (i = 0; i < count; i++) {
          for (j = i + 1; j < count; j++) {
            var dx = items[j].cx - items[i].cx;
            var dy = items[j].cy - items[i].cy;
            var dist = Math.sqrt(dx * dx + dy * dy);
            if (dist < minSep) {
              moved = true;
              var ux, uy;
              if (dist < 1e-3) {
                var ang = ((i + j) * 1.1) % TWO_PI;
                ux = Math.cos(ang);
                uy = Math.sin(ang);
              } else {
                ux = dx / dist;
                uy = dy / dist;
              }
              var push = (minSep - dist) * 0.52;
              items[i].cx = clamp(items[i].cx - ux * push, minCenterX, maxCenterX);
              items[i].cy = clamp(items[i].cy - uy * push, minCenterY, maxCenterY);
              items[j].cx = clamp(items[j].cx + ux * push, minCenterX, maxCenterX);
              items[j].cy = clamp(items[j].cy + uy * push, minCenterY, maxCenterY);
            }
          }
        }
        if (!moved) { break; }
      }
    }

    var maxLeft = Math.max(CONSTANTS.HOTSPOT_PAD_PX, Math.floor(cssW - CONSTANTS.HOTSPOT_SIZE_PX - CONSTANTS.HOTSPOT_PAD_PX));
    var maxTop = Math.max(CONSTANTS.HOTSPOT_PAD_PX, Math.floor(cssH - CONSTANTS.HOTSPOT_SIZE_PX - CONSTANTS.HOTSPOT_PAD_PX));

    for (i = 0; i < count; i++) {
      items[i].left = clamp(Math.round(items[i].cx - halfPin), CONSTANTS.HOTSPOT_PAD_PX, maxLeft);
      items[i].top = clamp(Math.round(items[i].cy - halfPin), CONSTANTS.HOTSPOT_PAD_PX, maxTop);
      items[i].zIndex = Math.round(100 - clamp(items[i].ndcZ, -1, 1) * 40) + (items[i].isActive ? 25 : 0);
    }

    return items;
  }

  /* ------------------------------------------------------------------------
     Step / Scene Normalization Helpers
     ------------------------------------------------------------------------ */

  function resolveSceneInput(sceneOpt) {
    if (typeof sceneOpt === 'string') {
      var registry = (typeof window !== 'undefined' && window.ROCVA_3D_MODELS)
        ? window.ROCVA_3D_MODELS
        : (root && root.ROCVA_3D_MODELS ? root.ROCVA_3D_MODELS : null);
      if (registry && Object.prototype.hasOwnProperty.call(registry, sceneOpt) && registry[sceneOpt]) {
        return registry[sceneOpt];
      }
    }
    return sceneOpt;
  }

  function mergeStepsAndHotspots(sceneDef, stepsOpt) {
    var rawHotspots = Array.isArray(sceneDef.hotspots) ? sceneDef.hotspots : [];
    var rawSteps = Array.isArray(stepsOpt) ? stepsOpt : [];
    var stepByHotspotId = Object.create(null);
    var stepByNum = Object.create(null);
    var i;

    for (i = 0; i < rawSteps.length; i++) {
      var st = rawSteps[i];
      if (!st || typeof st !== 'object') { continue; }
      if (st.hotspotId) { stepByHotspotId[st.hotspotId] = st; }
      if (isFiniteNum(st.step)) { stepByNum[Math.round(st.step)] = st; }
    }

    var merged = [];
    for (i = 0; i < rawHotspots.length; i++) {
      var hs = rawHotspots[i];
      if (!hs || typeof hs !== 'object') { continue; }
      var stepNum = isFiniteNum(hs.step) ? Math.round(hs.step) : (i + 1);
      var id = typeof hs.id === 'string' && hs.id ? hs.id : ('h' + stepNum);
      var ext = stepByHotspotId[id] || stepByNum[stepNum] || null;
      var label = (ext && (ext.title || ext.label)) || hs.label || ('Stap ' + stepNum);
      var pillar = (ext && ext.pillar) || hs.pillar || 'Herkennen';
      var summary = (ext && (ext.body || ext.shortSummary)) || hs.shortSummary || '';
      var camOverride = (ext && ext.camera) ? ext.camera : (hs.camera || {});
      var partIds = (ext && Array.isArray(ext.partIds) && ext.partIds.length > 0)
        ? ext.partIds.slice()
        : (Array.isArray(hs.partIds) ? hs.partIds.slice() : (hs.partId ? [hs.partId] : []));
      var anchor = Array.isArray(hs.anchor) && hs.anchor.length >= 3
        ? [safeNum(hs.anchor[0], 0), safeNum(hs.anchor[1], 0.5), safeNum(hs.anchor[2], 0)]
        : [0, 0.5, 0];
      var ariaLabel = (ext && ext.title)
        ? ('Stap ' + stepNum + ': ' + ext.title)
        : (hs.ariaLabel || ('Stap ' + stepNum + ': ' + label));

      merged.push({
        id: id,
        step: stepNum,
        anchor: anchor,
        camera: {
          yaw: isFiniteNum(camOverride.yaw) ? normalizeYawDeg(camOverride.yaw) : null,
          pitch: isFiniteNum(camOverride.pitch) ? clamp(camOverride.pitch, CONSTANTS.PITCH_MIN, CONSTANTS.PITCH_MAX) : null,
          zoom: isFiniteNum(camOverride.zoom) ? clamp(camOverride.zoom, CONSTANTS.ZOOM_MIN, CONSTANTS.ZOOM_MAX) : null,
          target: Array.isArray(camOverride.target) && camOverride.target.length >= 3
            ? [safeNum(camOverride.target[0], 0), safeNum(camOverride.target[1], 0.55), safeNum(camOverride.target[2], 0)]
            : null
        },
        partIds: partIds,
        label: label,
        title: label,
        pillar: pillar,
        body: summary,
        shortSummary: summary,
        clipId: (ext && ext.clipId) || hs.clipId || null,
        ariaLabel: ariaLabel
      });
    }

    merged.sort(function (a, b) {
      return a.step - b.step;
    });
    return merged;
  }

  function replaceCanvasElement(doc, oldCanvas) {
    var fresh = doc.createElement('canvas');
    if (oldCanvas && oldCanvas.attributes) {
      for (var i = 0; i < oldCanvas.attributes.length; i++) {
        var attr = oldCanvas.attributes[i];
        fresh.setAttribute(attr.name, attr.value);
      }
    }
    if (!fresh.hasAttribute('data-model3d-canvas')) {
      fresh.setAttribute('data-model3d-canvas', '');
    }
    if (oldCanvas) {
      fresh.width = oldCanvas.width || 640;
      fresh.height = oldCanvas.height || 400;
      if (oldCanvas.parentNode) {
        oldCanvas.parentNode.replaceChild(fresh, oldCanvas);
      }
    }
    return fresh;
  }

  function isInteractiveTarget(node) {
    if (!node || !node.tagName) {
      return false;
    }
    if (typeof node.closest === 'function') {
      return !!node.closest('button, a, input, select, textarea, [role="button"]');
    }
    var tag = String(node.tagName).toUpperCase();
    return tag === 'BUTTON' || tag === 'A' || tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA';
  }

  /* ------------------------------------------------------------------------
     Main Mount Controller (Browser DOM)
     ------------------------------------------------------------------------ */

  function mount(stageEl, options) {
    if (!stageEl || typeof stageEl !== 'object' || !stageEl.setAttribute) {
      throw new TypeError('ROCvA3D.mount requires a valid DOM stage element.');
    }
    var opts = options && typeof options === 'object' ? options : {};
    var sceneDef = resolveSceneInput(opts.scene);
    if (!sceneDef || typeof sceneDef !== 'object') {
      throw new TypeError('ROCvA3D.mount requires a valid scene object or model key.');
    }

    /* Auto-destroy prior controller on same stageEl to prevent context/listener leaks */
    if (stageEl.__rocva3dActive && typeof stageEl.__rocva3dActive.destroy === 'function') {
      stageEl.__rocva3dActive.destroy();
    }

    var doc = stageEl.ownerDocument || (typeof document !== 'undefined' ? document : null);
    var win = (doc && doc.defaultView) || (typeof window !== 'undefined' ? window : null);
    ensureStylesInjected(doc);

    /* Ensure accessible keyboard-focusable stage landmark */
    if (!stageEl.hasAttribute('tabindex')) {
      stageEl.setAttribute('tabindex', '0');
    }
    if (!stageEl.hasAttribute('role')) {
      stageEl.setAttribute('role', 'application');
    }
    if (!stageEl.hasAttribute('aria-roledescription')) {
      stageEl.setAttribute('aria-roledescription', 'Interactief 3D-instructiemodel');
    }
    if (!stageEl.hasAttribute('aria-label') && sceneDef.title) {
      stageEl.setAttribute('aria-label', sceneDef.title);
    }

    var compiled = compileScene(sceneDef);
    var hotspots = mergeStepsAndHotspots(sceneDef, opts.steps);
    var stepCount = hotspots.length;

    var baseCamDef = sceneDef.defaultCamera || sceneDef.camera || {};
    var defaultYaw = normalizeYawDeg(safeNum(baseCamDef.yaw, 0));
    var defaultPitch = clamp(safeNum(baseCamDef.pitch, -22), CONSTANTS.PITCH_MIN, CONSTANTS.PITCH_MAX);
    var defaultZoom = clamp(safeNum(baseCamDef.zoom, 1.0), CONSTANTS.ZOOM_MIN, CONSTANTS.ZOOM_MAX);
    var baseDistance = Math.max(1.5, safeNum(baseCamDef.distance, CONSTANTS.DEFAULT_DISTANCE));
    var baseFov = clamp(safeNum(baseCamDef.fov, CONSTANTS.FOV_DEG), 15, 120);
    var defaultTarget = Array.isArray(baseCamDef.target) && baseCamDef.target.length >= 3
      ? [safeNum(baseCamDef.target[0], 0), safeNum(baseCamDef.target[1], 0.55), safeNum(baseCamDef.target[2], 0)]
      : [compiled.stats.bounds.center[0], Math.max(0.45, compiled.stats.bounds.center[1]), compiled.stats.bounds.center[2]];

    /* Reduced motion detection + live listener */
    var mql = null;
    var reducedMotion = false;
    try {
      if (win && typeof win.matchMedia === 'function') {
        mql = win.matchMedia('(prefers-reduced-motion: reduce)');
        reducedMotion = !!(mql && mql.matches);
      }
    } catch (_e) {
      reducedMotion = false;
    }

    /* Locate or create <canvas data-model3d-canvas> and <div data-model3d-hotspots> */
    var canvasEl = stageEl.querySelector('[data-model3d-canvas]');
    var createdCanvas = false;
    if (!canvasEl) {
      canvasEl = doc.createElement('canvas');
      canvasEl.setAttribute('data-model3d-canvas', '');
      canvasEl.setAttribute('class', 'rocva3d-canvas');
      canvasEl.setAttribute('aria-hidden', 'true');
      stageEl.insertBefore(canvasEl, stageEl.firstChild);
      createdCanvas = true;
    }

    var hotspotsEl = stageEl.querySelector('[data-model3d-hotspots]');
    var createdHotspotsRoot = false;
    if (!hotspotsEl) {
      hotspotsEl = doc.createElement('div');
      hotspotsEl.setAttribute('data-model3d-hotspots', '');
      hotspotsEl.setAttribute('class', 'rocva3d-hotspots');
      stageEl.appendChild(hotspotsEl);
      createdHotspotsRoot = true;
    }

    var state = {
      destroyed: false,
      renderer: 'canvas2d',
      yaw: defaultYaw,
      pitch: defaultPitch,
      zoom: defaultZoom,
      target: defaultTarget.slice(),
      activeStep: clamp(Math.round(safeNum(opts.initialStep, 1)), 1, Math.max(1, stepCount)),
      cssW: 640,
      cssH: 400,
      dpr: 1,
      backingW: 640,
      backingH: 400,
      isZeroSized: false,
      sizeDirty: true,
      tween: null,
      rafId: 0,
      startTimeMs: Date.now(),
      lastAmbientRenderMs: 0,
      activePointerId: null,
      activePointers: {},
      pointerCount: 0,
      lastX: 0,
      lastY: 0,
      dragged: false
    };

    var lastAttrs = { renderer: '', yaw: '', pitch: '', zoom: '', step: '' };
    var lastHotspotKey = '';

    var gl = null;
    var glRes = null;
    var ctx2d = null;
    var drawList2d = [];
    var hotspotButtons = [];

    function acquireCanvas2D() {
      if (canvasEl.__rocvaCtxType) {
        canvasEl = replaceCanvasElement(doc, canvasEl);
      }
      var c2 = null;
      try {
        c2 = canvasEl.getContext('2d');
      } catch (_e) {
        c2 = null;
      }
      if (!c2) {
        canvasEl = replaceCanvasElement(doc, canvasEl);
        try {
          c2 = canvasEl.getContext('2d');
        } catch (_e2) {
          c2 = null;
        }
      }
      ctx2d = c2;
      gl = null;
      glRes = null;
      canvasEl.__rocvaCtxType = 'canvas2d';
      state.renderer = 'canvas2d';
      state.sizeDirty = true;
      lastAttrs.renderer = 'canvas2d';
      lastHotspotKey = '';
      stageEl.setAttribute('data-model3d-renderer', 'canvas2d');
    }

    function onContextLost(ev) {
      if (ev && typeof ev.preventDefault === 'function') {
        ev.preventDefault();
      }
      if (state.destroyed || state.renderer !== 'webgl') {
        return;
      }
      try {
        canvasEl.removeEventListener('webglcontextlost', onContextLost, false);
      } catch (_e) {}
      gl = null;
      glRes = null;
      canvasEl = replaceCanvasElement(doc, canvasEl);
      acquireCanvas2D();
      syncSize(true);
      renderNow(0, false);
    }

    function initRenderer() {
      var winSearch = (win && win.location && typeof win.location.search === 'string') ? win.location.search : '';
      var desired = resolveRendererPreference(opts, winSearch);
      if (desired === 'canvas2d') {
        acquireCanvas2D();
        return;
      }

      if (canvasEl.__rocvaCtxType) {
        canvasEl = replaceCanvasElement(doc, canvasEl);
      }

      var glOpts = {
        antialias: true,
        alpha: false,
        depth: true,
        stencil: false,
        preserveDrawingBuffer: true,
        powerPreference: 'default'
      };
      var ctxGL = null;
      try {
        ctxGL = canvasEl.getContext('webgl', glOpts) || canvasEl.getContext('experimental-webgl', glOpts);
      } catch (_e) {
        ctxGL = null;
      }

      if (ctxGL && !ctxGL.isContextLost()) {
        canvasEl.__rocvaCtxType = 'webgl';
        var res = null;
        try {
          res = initWebGLResources(ctxGL, compiled);
        } catch (_e2) {
          res = null;
        }
        if (res) {
          gl = ctxGL;
          glRes = res;
          ctx2d = null;
          state.renderer = 'webgl';
          state.sizeDirty = true;
          lastAttrs.renderer = 'webgl';
          lastHotspotKey = '';
          stageEl.setAttribute('data-model3d-renderer', 'webgl');
          canvasEl.addEventListener('webglcontextlost', onContextLost, false);
          return;
        }
        /* Shaders/buffers failed after locking canvas to WebGL: replace canvas before falling back */
        try {
          var loseExt = ctxGL.getExtension('WEBGL_lose_context');
          if (loseExt) { loseExt.loseContext(); }
        } catch (_e3) {}
        canvasEl = replaceCanvasElement(doc, canvasEl);
      }

      acquireCanvas2D();
    }

    /* Update per-vertex highlight buffer for active step */
    function updateHighlights() {
      var activeHs = null;
      var i, j;
      for (i = 0; i < hotspots.length; i++) {
        if (hotspots[i].step === state.activeStep) {
          activeHs = hotspots[i];
          break;
        }
      }
      var activeMap = {};
      if (activeHs && Array.isArray(activeHs.partIds)) {
        for (i = 0; i < activeHs.partIds.length; i++) {
          activeMap[activeHs.partIds[i]] = true;
        }
      }

      var hi = compiled.highlights;
      var triCount = compiled.stats.triangleCount;
      for (i = 0; i < triCount; i++) {
        var pid = compiled.triPartIds[i];
        var val = (compiled.triHighlightable[i] && pid && activeMap[pid]) ? 1.0 : 0.0;
        var base = i * 3;
        hi[base] = val;
        hi[base + 1] = val;
        hi[base + 2] = val;
      }

      if (state.renderer === 'webgl' && gl && glRes && !gl.isContextLost()) {
        gl.bindBuffer(gl.ARRAY_BUFFER, glRes.mesh.hiBuf);
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, hi);
      }
    }

    function syncAttributes() {
      var rStr = state.renderer;
      var yStr = formatSigned(state.yaw, 1);
      var pStr = formatSigned(state.pitch, 1);
      var zStr = clamp(state.zoom, CONSTANTS.ZOOM_MIN, CONSTANTS.ZOOM_MAX).toFixed(2);
      var sStr = String(state.activeStep);
      if (lastAttrs.renderer !== rStr) {
        lastAttrs.renderer = rStr;
        stageEl.setAttribute('data-model3d-renderer', rStr);
      }
      if (lastAttrs.yaw !== yStr) {
        lastAttrs.yaw = yStr;
        stageEl.setAttribute('data-model3d-yaw', yStr);
      }
      if (lastAttrs.pitch !== pStr) {
        lastAttrs.pitch = pStr;
        stageEl.setAttribute('data-model3d-pitch', pStr);
      }
      if (lastAttrs.zoom !== zStr) {
        lastAttrs.zoom = zStr;
        stageEl.setAttribute('data-model3d-zoom', zStr);
      }
      if (lastAttrs.step !== sStr) {
        lastAttrs.step = sStr;
        stageEl.setAttribute('data-model3d-active-step', sStr);
      }
    }

    function syncSize(force) {
      var rawW = stageEl.clientWidth || canvasEl.clientWidth || 0;
      var rawH = stageEl.clientHeight || canvasEl.clientHeight || 0;

      if (rawW < 2 || rawH < 2) {
        state.isZeroSized = true;
        state.sizeDirty = true;
        state.cssW = 640;
        state.cssH = 400;
        state.dpr = 1;
        if (force || canvasEl.width !== 640 || canvasEl.height !== 400) {
          state.backingW = 640;
          state.backingH = 400;
          canvasEl.width = 640;
          canvasEl.height = 400;
          lastHotspotKey = '';
        }
        return;
      }

      state.isZeroSized = false;
      state.sizeDirty = false;
      var dpr = Math.min(2, (win && isFiniteNum(win.devicePixelRatio) && win.devicePixelRatio > 0) ? win.devicePixelRatio : 1);
      var bW = Math.max(2, Math.round(rawW * dpr));
      var bH = Math.max(2, Math.round(rawH * dpr));

      if (state.cssW !== rawW || state.cssH !== rawH) {
        lastHotspotKey = '';
      }
      state.cssW = rawW;
      state.cssH = rawH;
      state.dpr = dpr;

      if (force || canvasEl.width !== bW || canvasEl.height !== bH) {
        state.backingW = bW;
        state.backingH = bH;
        canvasEl.width = bW;
        canvasEl.height = bH;
        lastHotspotKey = '';
      }
    }

    /* Render projected DOM hotspot pins */
    function buildHotspotButtons() {
      hotspotsEl.innerHTML = '';
      hotspotButtons = [];
      lastHotspotKey = '';
      for (var i = 0; i < hotspots.length; i++) {
        (function (hs) {
          var btn = doc.createElement('button');
          btn.setAttribute('type', 'button');
          btn.setAttribute('class', 'hotspot-3d');
          btn.setAttribute('data-hotspot-id', hs.id);
          btn.setAttribute('data-step', String(hs.step));
          btn.setAttribute('aria-label', hs.ariaLabel);
          btn.setAttribute('aria-pressed', hs.step === state.activeStep ? 'true' : 'false');
          btn.textContent = String(hs.step);
          btn.addEventListener('click', function (ev) {
            ev.stopPropagation();
            setStep(hs.step);
            fireInteract('hotspot');
          }, false);
          hotspotsEl.appendChild(btn);
          hotspotButtons.push(btn);
        })(hotspots[i]);
      }
    }

    function syncHotspotStates() {
      for (var i = 0; i < hotspotButtons.length; i++) {
        var btn = hotspotButtons[i];
        var stepNum = hotspots[i].step;
        var isAct = stepNum === state.activeStep;
        btn.setAttribute('aria-pressed', isAct ? 'true' : 'false');
        if (isAct) {
          btn.classList.add('is-active');
        } else {
          btn.classList.remove('is-active');
        }
      }
    }

    function positionHotspots(cam) {
      if (hotspotButtons.length === 0) {
        return;
      }
      var poseKey =
        cam.yaw.toFixed(3) + '|' +
        cam.pitch.toFixed(3) + '|' +
        cam.zoom.toFixed(4) + '|' +
        cam.target[0].toFixed(3) + ',' + cam.target[1].toFixed(3) + ',' + cam.target[2].toFixed(3) + '|' +
        state.cssW + 'x' + state.cssH + '|' +
        state.activeStep;
      if (poseKey === lastHotspotKey) {
        return;
      }
      lastHotspotKey = poseKey;
      var layout = layoutHotspots(hotspots, cam, state.cssW, state.cssH, state.activeStep);
      for (var i = 0; i < hotspotButtons.length; i++) {
        var btn = hotspotButtons[i];
        var item = layout[i];
        btn.style.left = item.left + 'px';
        btn.style.top = item.top + 'px';
        btn.style.zIndex = String(item.zIndex);
      }
    }

    /* Companion controls discovery (scoped cleanly to controlsRoot or container, never global) */
    var controlsRoot = opts.controlsRoot ||
      (typeof stageEl.closest === 'function' ? stageEl.closest('[data-model3d-container]') : null) ||
      stageEl;
    var boundCompanionListeners = [];

    function syncCompanionControls() {
      if (!controlsRoot || !controlsRoot.querySelectorAll) {
        return;
      }
      var stepBtns = controlsRoot.querySelectorAll('[data-model3d-step]');
      for (var i = 0; i < stepBtns.length; i++) {
        var b = stepBtns[i];
        var n = parseInt(b.getAttribute('data-model3d-step'), 10);
        var active = n === state.activeStep;
        b.setAttribute('aria-pressed', active ? 'true' : 'false');
        if (active) {
          b.classList.add('is-active');
        } else {
          b.classList.remove('is-active');
        }
      }

      /* Populate callout only if caller did not supply custom onStepChange handler */
      if (!opts.onStepChange) {
        var calloutEl = controlsRoot.querySelector('[data-model3d-callout]');
        if (calloutEl) {
          var hs = getActiveHotspot();
          if (hs) {
            calloutEl.textContent = hs.label + ' (' + hs.pillar + ') — ' + hs.shortSummary;
          }
        }
      }
    }

    function wireCompanionControls() {
      if (!controlsRoot || !controlsRoot.querySelectorAll) {
        return;
      }
      var stepBtns = controlsRoot.querySelectorAll('[data-model3d-step]');
      var i;
      for (i = 0; i < stepBtns.length; i++) {
        (function (btn) {
          var n = parseInt(btn.getAttribute('data-model3d-step'), 10);
          var handler = function () {
            if (isFiniteNum(n)) {
              setStep(n);
              fireInteract('step-button');
            }
          };
          btn.addEventListener('click', handler, false);
          boundCompanionListeners.push([btn, 'click', handler]);
        })(stepBtns[i]);
      }

      var rotBtns = controlsRoot.querySelectorAll('[data-model3d-rotate]');
      for (i = 0; i < rotBtns.length; i++) {
        (function (btn) {
          var dir = String(btn.getAttribute('data-model3d-rotate') || '').toLowerCase();
          var handler = function () {
            if (dir === 'left') { rotateBy(-CONSTANTS.KEY_YAW_STEP, 0); }
            else if (dir === 'right') { rotateBy(CONSTANTS.KEY_YAW_STEP, 0); }
            else if (dir === 'up') { rotateBy(0, CONSTANTS.KEY_PITCH_STEP); }
            else if (dir === 'down') { rotateBy(0, -CONSTANTS.KEY_PITCH_STEP); }
            else if (dir === 'reset') { resetView(); }
            fireInteract('rotate-button');
          };
          btn.addEventListener('click', handler, false);
          boundCompanionListeners.push([btn, 'click', handler]);
        })(rotBtns[i]);
      }

      var zoomBtns = controlsRoot.querySelectorAll('[data-model3d-zoom]');
      for (i = 0; i < zoomBtns.length; i++) {
        (function (btn) {
          var act = String(btn.getAttribute('data-model3d-zoom') || '').toLowerCase();
          var handler = function () {
            if (act === 'in') { zoomBy(CONSTANTS.KEY_ZOOM_STEP); }
            else if (act === 'out') { zoomBy(-CONSTANTS.KEY_ZOOM_STEP); }
            else if (act === 'reset') { resetView(); }
            fireInteract('zoom-button');
          };
          btn.addEventListener('click', handler, false);
          boundCompanionListeners.push([btn, 'click', handler]);
        })(zoomBtns[i]);
      }
    }

    function getActiveHotspot() {
      for (var i = 0; i < hotspots.length; i++) {
        if (hotspots[i].step === state.activeStep) {
          return hotspots[i];
        }
      }
      return hotspots[0] || null;
    }

    function fireInteract(kind) {
      if (typeof opts.onInteract === 'function') {
        try {
          opts.onInteract({
            type: kind,
            yaw: state.yaw,
            pitch: state.pitch,
            zoom: state.zoom,
            step: state.activeStep,
            renderer: state.renderer
          });
        } catch (_e) {}
      }
    }

    /* Render Pipeline & Demand-Driven rAF Loop (0 rAF under reducedMotion!) */
    function renderNow(elapsedSec, isAmbientTick) {
      if (state.destroyed) {
        return;
      }
      if (!isAmbientTick || state.sizeDirty || state.isZeroSized) {
        syncSize(false);
      }

      var animEnable = reducedMotion ? 0.0 : 1.0;
      var tSec = reducedMotion ? 0.0 : safeNum(elapsedSec, 0);
      var pulse = reducedMotion ? 0.5 : (0.5 + 0.5 * Math.sin(tSec * 2.4));

      var cam = computeCamera({
        yaw: state.yaw,
        pitch: state.pitch,
        zoom: state.zoom,
        distance: baseDistance,
        fov: baseFov,
        aspect: state.cssW / Math.max(1, state.cssH),
        target: state.target
      });

      syncAttributes();
      positionHotspots(cam);

      if (state.renderer === 'webgl') {
        var ok = renderWebGLFrame(gl, glRes, cam, tSec, pulse, animEnable, state.backingW, state.backingH);
        if (!ok && !state.destroyed) {
          try { canvasEl.removeEventListener('webglcontextlost', onContextLost, false); } catch (_e) {}
          canvasEl = replaceCanvasElement(doc, canvasEl);
          acquireCanvas2D();
          syncSize(true);
          renderCanvas2DFrame(ctx2d, compiled, cam, tSec, pulse, animEnable, state.cssW, state.cssH, state.dpr, drawList2d);
        }
      } else {
        renderCanvas2DFrame(ctx2d, compiled, cam, tSec, pulse, animEnable, state.cssW, state.cssH, state.dpr, drawList2d);
      }
    }

    function stopRaf() {
      if (state.rafId && win && typeof win.cancelAnimationFrame === 'function') {
        win.cancelAnimationFrame(state.rafId);
      }
      state.rafId = 0;
    }

    function needsRaf() {
      if (state.destroyed || reducedMotion || state.isZeroSized) {
        return false;
      }
      if (doc && doc.hidden) {
        return false;
      }
      return !!(state.tween || compiled.hasAnimated);
    }

    function scheduleRaf() {
      if (!needsRaf() || state.rafId) {
        return;
      }
      if (!win || typeof win.requestAnimationFrame !== 'function') {
        return;
      }
      state.rafId = win.requestAnimationFrame(onRafTick);
    }

    function onRafTick() {
      state.rafId = 0;
      if (state.destroyed || reducedMotion) {
        return;
      }
      if (doc && doc.hidden) {
        return;
      }

      var now = Date.now();
      var hadTween = !!state.tween;
      if (state.tween) {
        var tw = state.tween;
        var rawT = clamp((now - tw.startMs) / tw.durationMs, 0, 1);
        var ease = 1 - Math.pow(1 - rawT, 3);
        state.yaw = lerpAngleDeg(tw.fromYaw, tw.toYaw, ease);
        state.pitch = clamp(tw.fromPitch + (tw.toPitch - tw.fromPitch) * ease, CONSTANTS.PITCH_MIN, CONSTANTS.PITCH_MAX);
        state.zoom = clamp(tw.fromZoom + (tw.toZoom - tw.fromZoom) * ease, CONSTANTS.ZOOM_MIN, CONSTANTS.ZOOM_MAX);
        state.target = [
          tw.fromTarget[0] + (tw.toTarget[0] - tw.fromTarget[0]) * ease,
          tw.fromTarget[1] + (tw.toTarget[1] - tw.fromTarget[1]) * ease,
          tw.fromTarget[2] + (tw.toTarget[2] - tw.fromTarget[2]) * ease
        ];
        if (rawT >= 1) {
          state.yaw = tw.toYaw;
          state.pitch = tw.toPitch;
          state.zoom = tw.toZoom;
          state.target = tw.toTarget.slice();
          state.tween = null;
        }
      } else if (compiled.hasAnimated) {
        /* Throttle idle ambient float/pulse to ~25fps to prevent software WebGL/Canvas2D CPU saturation */
        if (now - state.lastAmbientRenderMs < 40) {
          scheduleRaf();
          return;
        }
        state.lastAmbientRenderMs = now;
      }

      renderNow((now - state.startTimeMs) * 0.001, !hadTween);
      scheduleRaf();
    }

    function animateCameraTo(toYaw, toPitch, toZoom, toTarget, immediate) {
      var finalYaw = normalizeYawDeg(toYaw);
      var finalPitch = clamp(toPitch, CONSTANTS.PITCH_MIN, CONSTANTS.PITCH_MAX);
      var finalZoom = clamp(toZoom, CONSTANTS.ZOOM_MIN, CONSTANTS.ZOOM_MAX);
      var finalTarget = toTarget ? toTarget.slice() : defaultTarget.slice();

      if (reducedMotion || immediate) {
        state.tween = null;
        state.yaw = finalYaw;
        state.pitch = finalPitch;
        state.zoom = finalZoom;
        state.target = finalTarget;
        renderNow(0);
        return;
      }

      state.tween = {
        startMs: Date.now(),
        durationMs: CONSTANTS.TWEEN_DURATION_MS,
        fromYaw: state.yaw,
        fromPitch: state.pitch,
        fromZoom: state.zoom,
        fromTarget: state.target.slice(),
        toYaw: finalYaw,
        toPitch: finalPitch,
        toZoom: finalZoom,
        toTarget: finalTarget
      };
      renderNow((Date.now() - state.startTimeMs) * 0.001);
      scheduleRaf();
    }

    /* Public Controller Methods */
    function setStep(n, stepOpts) {
      if (state.destroyed) { return; }
      var clamped = clamp(Math.round(safeNum(n, state.activeStep)), 1, Math.max(1, stepCount));
      state.activeStep = clamped;
      updateHighlights();
      syncHotspotStates();
      syncCompanionControls();

      var hs = getActiveHotspot();
      var camY = (hs && hs.camera.yaw !== null) ? hs.camera.yaw : defaultYaw;
      var camP = (hs && hs.camera.pitch !== null) ? hs.camera.pitch : defaultPitch;
      var camZ = (hs && hs.camera.zoom !== null) ? hs.camera.zoom : defaultZoom;
      var camT = (hs && hs.camera.target) ? hs.camera.target : defaultTarget;

      var imm = !!(stepOpts && stepOpts.immediate);
      animateCameraTo(camY, camP, camZ, camT, imm);

      if (typeof opts.onStepChange === 'function' && !(stepOpts && stepOpts.silent)) {
        try {
          opts.onStepChange(clamped, hs, hs);
        } catch (_e) {}
      }
    }

    function nextStep() {
      if (stepCount <= 0) { return; }
      var nxt = state.activeStep >= stepCount ? 1 : state.activeStep + 1;
      setStep(nxt);
    }

    function prevStep() {
      if (stepCount <= 0) { return; }
      var prv = state.activeStep <= 1 ? stepCount : state.activeStep - 1;
      setStep(prv);
    }

    function rotateBy(dYaw, dPitch) {
      if (state.destroyed) { return; }
      var dy = safeNum(dYaw, 0);
      var dp = safeNum(dPitch, 0);
      state.tween = null;
      state.yaw = normalizeYawDeg(state.yaw + dy);
      state.pitch = clamp(state.pitch + dp, CONSTANTS.PITCH_MIN, CONSTANTS.PITCH_MAX);
      renderNow((Date.now() - state.startTimeMs) * 0.001);
      scheduleRaf();
    }

    function zoomBy(delta) {
      if (state.destroyed) { return; }
      var dz = safeNum(delta, 0);
      state.tween = null;
      state.zoom = clamp(state.zoom + dz, CONSTANTS.ZOOM_MIN, CONSTANTS.ZOOM_MAX);
      renderNow((Date.now() - state.startTimeMs) * 0.001);
      scheduleRaf();
    }

    function resetView(resetOpts) {
      if (state.destroyed) { return; }
      animateCameraTo(defaultYaw, defaultPitch, defaultZoom, defaultTarget, !!(resetOpts && resetOpts.immediate));
    }

    function resize() {
      if (state.destroyed) { return; }
      syncSize(true);
      renderNow((Date.now() - state.startTimeMs) * 0.001);
      scheduleRaf();
    }

    function getState() {
      return {
        renderer: state.renderer,
        yaw: state.yaw,
        pitch: state.pitch,
        zoom: state.zoom,
        activeStep: state.activeStep,
        stepCount: stepCount,
        reducedMotion: reducedMotion,
        destroyed: state.destroyed,
        width: state.cssW,
        height: state.cssH,
        stats: compiled.stats
      };
    }

    /* Input Listeners (Bound on stageEl so replacing canvasEl never breaks interaction!) */
    function onPointerDown(ev) {
      if (state.destroyed) { return; }
      if (isInteractiveTarget(ev.target)) { return; }
      if (ev.pointerType === 'mouse' && ev.button !== 0) { return; }
      var pid = String(ev.pointerId);
      if (!state.activePointers[pid]) {
        state.activePointers[pid] = true;
        state.pointerCount++;
      }
      if (state.pointerCount > 1) {
        /* Cancel orbit cleanly during multi-touch pinch */
        state.activePointerId = null;
        stageEl.classList.remove('is-dragging');
        return;
      }
      state.activePointerId = ev.pointerId;
      state.lastX = ev.clientX;
      state.lastY = ev.clientY;
      state.dragged = false;
      state.tween = null;
      stageEl.classList.add('is-dragging');
      try {
        if (typeof stageEl.setPointerCapture === 'function') {
          stageEl.setPointerCapture(ev.pointerId);
        }
      } catch (_e) {}
    }

    function onPointerMove(ev) {
      if (state.destroyed || state.activePointerId === null || ev.pointerId !== state.activePointerId) {
        return;
      }
      var dx = ev.clientX - state.lastX;
      var dy = ev.clientY - state.lastY;
      state.lastX = ev.clientX;
      state.lastY = ev.clientY;
      if (Math.abs(dx) < 0.01 && Math.abs(dy) < 0.01) {
        return;
      }
      state.dragged = true;
      rotateBy(-dx * 0.45, -dy * 0.35);
      fireInteract('drag');
    }

    function onPointerUpOrCancel(ev) {
      var pid = String(ev.pointerId);
      if (state.activePointers[pid]) {
        delete state.activePointers[pid];
        if (state.pointerCount > 0) {
          state.pointerCount--;
        }
      }
      if (ev.pointerId === state.activePointerId) {
        state.activePointerId = null;
        stageEl.classList.remove('is-dragging');
        try {
          if (typeof stageEl.releasePointerCapture === 'function') {
            stageEl.releasePointerCapture(ev.pointerId);
          }
        } catch (_e) {}
      }
    }

    function onWheel(ev) {
      if (state.destroyed) { return; }
      /* Non-hijacking scroll: ONLY intercept pinch-zoom / Ctrl+Wheel */
      if (!ev.ctrlKey && !ev.metaKey) {
        return;
      }
      ev.preventDefault();
      zoomBy(ev.deltaY < 0 ? 0.10 : -0.10);
      fireInteract('wheel-zoom');
    }

    function onKeyDown(ev) {
      if (state.destroyed) { return; }
      if (ev.ctrlKey || ev.metaKey || ev.altKey) { return; }
      var tag = ev.target && ev.target.tagName ? String(ev.target.tagName).toUpperCase() : '';
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') {
        return;
      }
      var key = ev.key;
      if (key === 'ArrowLeft') {
        ev.preventDefault();
        rotateBy(-CONSTANTS.KEY_YAW_STEP, 0);
        fireInteract('keyboard');
      } else if (key === 'ArrowRight') {
        ev.preventDefault();
        rotateBy(CONSTANTS.KEY_YAW_STEP, 0);
        fireInteract('keyboard');
      } else if (key === 'ArrowUp') {
        ev.preventDefault();
        rotateBy(0, CONSTANTS.KEY_PITCH_STEP);
        fireInteract('keyboard');
      } else if (key === 'ArrowDown') {
        ev.preventDefault();
        rotateBy(0, -CONSTANTS.KEY_PITCH_STEP);
        fireInteract('keyboard');
      } else if (key === '+' || key === '=' || ev.code === 'NumpadAdd') {
        ev.preventDefault();
        zoomBy(CONSTANTS.KEY_ZOOM_STEP);
        fireInteract('keyboard');
      } else if (key === '-' || key === '_' || ev.code === 'NumpadSubtract') {
        ev.preventDefault();
        zoomBy(-CONSTANTS.KEY_ZOOM_STEP);
        fireInteract('keyboard');
      } else if (key === 'r' || key === 'R') {
        ev.preventDefault();
        resetView();
        fireInteract('keyboard');
      } else if (/^[1-9]$/.test(key)) {
        var stepNum = parseInt(key, 10);
        if (stepNum >= 1 && stepNum <= stepCount) {
          ev.preventDefault();
          setStep(stepNum);
          fireInteract('keyboard');
        }
      }
    }

    function onWindowResize() {
      resize();
    }

    function onVisibilityChange() {
      if (state.destroyed) { return; }
      if (doc && doc.hidden) {
        stopRaf();
      } else {
        state.sizeDirty = true;
        renderNow((Date.now() - state.startTimeMs) * 0.001, false);
        scheduleRaf();
      }
    }

    function onReducedMotionChange(ev) {
      reducedMotion = !!(ev && ev.matches);
      if (reducedMotion) {
        stopRaf();
        if (state.tween) {
          state.yaw = state.tween.toYaw;
          state.pitch = state.tween.toPitch;
          state.zoom = state.tween.toZoom;
          state.target = state.tween.toTarget.slice();
          state.tween = null;
        }
        renderNow(0, false);
      } else {
        renderNow((Date.now() - state.startTimeMs) * 0.001, false);
        scheduleRaf();
      }
    }

    var resizeObserver = null;
    if (win && typeof win.ResizeObserver === 'function') {
      try {
        resizeObserver = new win.ResizeObserver(function () {
          if (!state.destroyed) {
            state.sizeDirty = true;
            syncSize(false);
            renderNow((Date.now() - state.startTimeMs) * 0.001, false);
            scheduleRaf();
          }
        });
        resizeObserver.observe(stageEl);
      } catch (_e) {
        resizeObserver = null;
      }
    }

    function destroy() {
      if (state.destroyed) {
        return;
      }
      state.destroyed = true;
      state.tween = null;
      state.activePointerId = null;
      state.activePointers = {};
      state.pointerCount = 0;
      stopRaf();

      if (stageEl.__rocva3dActive === controller) {
        stageEl.__rocva3dActive = null;
      }

      if (resizeObserver) {
        try { resizeObserver.disconnect(); } catch (_e) {}
        resizeObserver = null;
      }

      stageEl.removeEventListener('pointerdown', onPointerDown, false);
      stageEl.removeEventListener('wheel', onWheel, false);
      stageEl.removeEventListener('keydown', onKeyDown, false);
      if (win) {
        win.removeEventListener('pointermove', onPointerMove, false);
        win.removeEventListener('pointerup', onPointerUpOrCancel, false);
        win.removeEventListener('pointercancel', onPointerUpOrCancel, false);
        win.removeEventListener('resize', onWindowResize, false);
      }
      if (doc) {
        doc.removeEventListener('visibilitychange', onVisibilityChange, false);
      }
      if (mql) {
        try {
          if (typeof mql.removeEventListener === 'function') {
            mql.removeEventListener('change', onReducedMotionChange);
          } else if (typeof mql.removeListener === 'function') {
            mql.removeListener(onReducedMotionChange);
          }
        } catch (_e) {}
      }

      for (var i = 0; i < boundCompanionListeners.length; i++) {
        var rec = boundCompanionListeners[i];
        rec[0].removeEventListener(rec[1], rec[2], false);
      }
      boundCompanionListeners = [];

      /* Remove contextlost listener BEFORE calling loseContext() to keep 0 console warnings */
      if (canvasEl) {
        try { canvasEl.removeEventListener('webglcontextlost', onContextLost, false); } catch (_e) {}
      }

      if (state.renderer === 'webgl' && gl) {
        destroyWebGLResources(gl, glRes);
        try {
          var loseExt = gl.getExtension('WEBGL_lose_context');
          if (loseExt) { loseExt.loseContext(); }
        } catch (_e) {}
      }
      gl = null;
      glRes = null;
      ctx2d = null;

      if (hotspotsEl) {
        hotspotsEl.innerHTML = '';
        if (createdHotspotsRoot && hotspotsEl.parentNode === stageEl) {
          stageEl.removeChild(hotspotsEl);
        }
      }
      if (createdCanvas && canvasEl && canvasEl.parentNode === stageEl) {
        stageEl.removeChild(canvasEl);
      }
      hotspotButtons = [];
      stageEl.classList.remove('is-dragging');
    }

    var controller = {
      setStep: setStep,
      nextStep: nextStep,
      prevStep: prevStep,
      rotateBy: rotateBy,
      zoomBy: zoomBy,
      resetView: resetView,
      resize: resize,
      getState: getState,
      destroy: destroy
    };
    stageEl.__rocva3dActive = controller;

    /* Initialize renderer, hotspots, listeners & perform immediate synchronous first render */
    initRenderer();
    buildHotspotButtons();
    if (opts.autoWireControls !== false) {
      wireCompanionControls();
    }
    updateHighlights();
    syncHotspotStates();
    syncCompanionControls();
    syncSize(true);

    stageEl.addEventListener('pointerdown', onPointerDown, false);
    stageEl.addEventListener('wheel', onWheel, { passive: false });
    stageEl.addEventListener('keydown', onKeyDown, false);
    if (win) {
      win.addEventListener('pointermove', onPointerMove, false);
      win.addEventListener('pointerup', onPointerUpOrCancel, false);
      win.addEventListener('pointercancel', onPointerUpOrCancel, false);
      win.addEventListener('resize', onWindowResize, false);
    }
    if (doc) {
      doc.addEventListener('visibilitychange', onVisibilityChange, false);
    }
    if (mql) {
      try {
        if (typeof mql.addEventListener === 'function') {
          mql.addEventListener('change', onReducedMotionChange);
        } else if (typeof mql.addListener === 'function') {
          mql.addListener(onReducedMotionChange);
        }
      } catch (_e) {}
    }

    renderNow(0);
    scheduleRaf();

    return controller;
  }

  return {
    version: '1.0.0',
    constants: CONSTANTS,
    math: {
      clamp: clamp,
      normalizeYawDeg: normalizeYawDeg,
      lerpAngleDeg: lerpAngleDeg,
      parseColor: parseColor,
      mat4Identity: mat4Identity,
      mat4Multiply: mat4Multiply,
      mat4Perspective: mat4Perspective,
      mat4LookAt: mat4LookAt,
      mat4FromTRS: mat4FromTRS,
      transformPoint: transformPoint,
      transformNormal: transformNormal,
      computeCamera: computeCamera,
      projectPoint: projectPoint
    },
    MeshBuilder: MeshBuilder,
    compileScene: compileScene,
    getSceneStats: getSceneStats,
    resolveRendererPreference: resolveRendererPreference,
    mount: mount
  };
});
