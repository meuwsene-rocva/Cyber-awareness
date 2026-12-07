"""
Milestone M9 Comprehensive Unit, Static, Pure-Node & Headless Chromium Playwright Test Suite
Feature F21: Zero-CDN Dual-Renderer 3D Instructional Engine (src/lessons/engine3d.js) &
             5 Domain-Authentic Procedural 3D Models (src/lessons/models3d-w1..w5.js).

Strictly Read-Only on repo files: Uses tempfile.TemporaryDirectory() cleaned in tearDownClass,
single shared Playwright Chromium per test class, loopback ThreadingHTTPServer, and
dual-layer HTTP & WebSocket offline network guard.
"""

from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import unittest


REPO_ROOT = Path(__file__).resolve().parents[2]
LESSONS_SRC = REPO_ROOT / "src" / "lessons"
ENGINE_JS = LESSONS_SRC / "engine3d.js"
MODEL_FILES = [LESSONS_SRC / f"models3d-w{w}.js" for w in range(1, 6)]
ALL_M9_JS = [ENGINE_JS, *MODEL_FILES]

CANONICAL_ROCVA_PALETTE = {
    "#ED1A3B",
    "#C8102E",
    "#1B1918",
    "#2B3440",
    "#4A5A6B",
    "#F4F5F7",
    "#FFFFFF",
    "#DCE2EA",
    "#0D8A52",
    "#B45309",
    "#B91C1C",
    "#1D4ED8",
}

if str(REPO_ROOT / "tests" / "e2e") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tests" / "e2e"))

import helpers as e2e_helpers  # noqa: E402


# ---------------------------------------------------------------------------
# Reference Helpers (WCAG 2.1 Contrast, Victim-Blaming, Node Runner, HTTP)
# ---------------------------------------------------------------------------

def _srgb_channel(c_int: int) -> float:
    c = c_int / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb_contrast_ratio(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    l1 = 0.2126 * _srgb_channel(fg[0]) + 0.7152 * _srgb_channel(fg[1]) + 0.0722 * _srgb_channel(fg[2])
    l2 = 0.2126 * _srgb_channel(bg[0]) + 0.7152 * _srgb_channel(bg[1]) + 0.0722 * _srgb_channel(bg[2])
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def parse_css_rgb(css_val: str) -> tuple[int, int, int]:
    m = re.search(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", css_val or "")
    if not m:
        raise AssertionError(f"Could not parse RGB from CSS color: {css_val!r}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def run_node_json(script: str) -> dict:
    proc = subprocess.run(
        ["node", "-e", script],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"Node script failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return json.loads(proc.stdout.strip())


class _QuietHandler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def end_headers(self) -> None:
        self.close_connection = True
        self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def handle(self) -> None:
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass


class _LoopbackHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 64


# ---------------------------------------------------------------------------
# 1. Static Syntax, Zero-CDN, Zero-Legacy-Campus, Trauma-Informed & Branding Tests
# ---------------------------------------------------------------------------

class TestM9StaticPurityAndSyntax(unittest.TestCase):
    def test_js_syntax_node_check(self) -> None:
        for path in ALL_M9_JS:
            self.assertTrue(path.is_file(), f"Missing M9 source file: {path}")
        proc = subprocess.run(
            ["node", "--check", *[str(p) for p in ALL_M9_JS]],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"node --check failed:\n{proc.stderr}")

    def test_zero_legacy_campus_zero_cdn_zero_es_modules_zero_foreign_agencies(self) -> None:
        legacy_campus = "west" + "poort"
        forbidden_patterns = [
            ("legacy_campus", re.compile(re.escape(legacy_campus), re.IGNORECASE)),
            ("http_url", re.compile(r"https?://", re.IGNORECASE)),
            ("protocol_relative_cdn", re.compile(r"//cdn", re.IGNORECASE)),
            ("at_import", re.compile(r"@import\b", re.IGNORECASE)),
            ("three_js", re.compile(r"\bTHREE\b|three(?:\.min)?\.js", re.IGNORECASE)),
            ("close_script", re.compile(r"</script", re.IGNORECASE)),
            ("close_style", re.compile(r"</style", re.IGNORECASE)),
            ("html_comment_open", re.compile(r"<!--")),
            ("html_comment_close", re.compile(r"-->")),
            ("u2028_u2029", re.compile(r"[\u2028\u2029]")),
            ("fetch_call", re.compile(r"\bfetch\s*\(")),
            ("xhr", re.compile(r"\bXMLHttpRequest\b")),
            ("local_storage", re.compile(r"\blocalStorage\b")),
            ("es_module_syntax", re.compile(r"^\s*(?:import\s+[\w{*]|export\s+(?:default|const|let|var|function|class|\{))", re.MULTILINE)),
            ("foreign_911", re.compile(r"\b911\b")),
            ("foreign_agency", re.compile(r"\b(?:Action\s+Fraud|FTC|IC3|FBI)\b", re.IGNORECASE)),
        ]
        for path in ALL_M9_JS:
            text = path.read_text(encoding="utf-8")
            for label, pat in forbidden_patterns:
                m = pat.search(text)
                self.assertIsNone(
                    m,
                    f"Forbidden pattern {label!r} found in {path.name}: {m.group(0)!r}" if m else "",
                )

    def test_w5_trauma_informed_and_zero_victim_blaming(self) -> None:
        for path in MODEL_FILES:
            text = path.read_text(encoding="utf-8")
            hits = e2e_helpers.find_victim_blaming_phrases(text)
            self.assertEqual(hits, [], f"Victim-blaming phrase found in {path.name}: {hits}")
        w5_text = (LESSONS_SRC / "models3d-w5.js").read_text(encoding="utf-8").lower()
        self.assertIn("het is niet jouw schuld", w5_text)
        self.assertIn("schaam je niet", w5_text)
        self.assertIn("betaal nooit", w5_text)
        self.assertIn("helpwanted.nl", w5_text)

    def test_standalone_inlined_html_passes_zero_cdn_strict_audit(self) -> None:
        inlined_scripts = "\n".join(
            f"<script>\n{p.read_text(encoding='utf-8')}\n</script>" for p in ALL_M9_JS
        )
        html_doc = (
            "<!DOCTYPE html><html lang='nl'><head><meta charset='utf-8'>"
            "<title>M9 Standalone Audit</title></head><body>"
            "<div data-model3d-stage></div>"
            f"{inlined_scripts}</body></html>"
        )
        e2e_helpers.assert_zero_external_asset_refs_in_html(
            html_doc,
            "m9-standalone-harness.html",
            allow_relative_local=False,
        )


# ---------------------------------------------------------------------------
# 2. Pure-Node CommonJS Math, Primitives & All-5-Models Structural Tests
# ---------------------------------------------------------------------------

class TestM9NodeMathAndGeometry(unittest.TestCase):
    def test_engine3d_math_primitives_and_renderer_resolution(self) -> None:
        res = run_node_json(r"""
            const E = require('./src/lessons/engine3d.js');
            const m = E.math;

            const camNeg = m.computeCamera({ yaw: 0, pitch: -22, zoom: 1.0, distance: 7.0, target: [0, 0.5, 0], aspect: 1.6 });
            const camClamp = m.computeCamera({ yaw: 540, pitch: -99, zoom: 99, distance: 7.0, target: [0, 0.5, 0], aspect: 1.6 });
            const camClampHi = m.computeCamera({ yaw: -200, pitch: 80, zoom: 0.1, distance: 7.0, target: [0, 0.5, 0], aspect: 1.6 });
            const camNaN = m.computeCamera({ yaw: NaN, pitch: Infinity, zoom: -Infinity, distance: 7.0, target: [0, 0.5, 0], aspect: 1.6 });
            const projCenter = m.projectPoint(camNeg.mvp, [0, 0.5, 0], 800, 500);

            const lerpWrap = m.lerpAngleDeg(170, -170, 0.5);
            const rQuery2d = E.resolveRendererPreference({ preferRenderer: 'webgl' }, '?foo=1&renderer=2d');
            const rQueryCanvas2d = E.resolveRendererPreference({ preferRenderer: 'webgl' }, '?renderer=canvas2d');
            const rQueryMalformed = E.resolveRendererPreference({}, '?renderer=%ZZ');
            const rPref2d = E.resolveRendererPreference({ preferRenderer: 'canvas2d' }, '');
            const rDefault = E.resolveRendererPreference({}, '');

            let mountNullThrew = false;
            try { E.mount(null, { scene: {} }); } catch (e) { mountNullThrew = e instanceof TypeError; }
            let mountNoSceneThrew = false;
            try { E.mount({ setAttribute: function() {} }, { scene: null }); } catch (e) { mountNoSceneThrew = e instanceof TypeError; }
            const emptyStats = E.getSceneStats({ id: 'empty', primitives: [] });

            const primChecks = {
              box: E.getSceneStats({ id: 'b', primitives: [{ type: 'box', partId: 'p', pos: [0,0.5,0], size: [1,1,1], color: '#ED1A3B' }] }),
              prism: E.getSceneStats({ id: 'pr', primitives: [{ type: 'prism', partId: 'p', pos: [0,0.5,0], size: [1,1,1], color: '#1D4ED8' }] }),
              wedge: E.getSceneStats({ id: 'wd', primitives: [{ type: 'wedge', partId: 'p', pos: [0,0.5,0], size: [1,1,1], color: '#B45309' }] }),
              cylinder: E.getSceneStats({ id: 'cy', primitives: [{ type: 'cylinder', partId: 'p', pos: [0,0.5,0], radius: 0.4, height: 1, segments: 10, color: '#0D8A52' }] }),
              ringArch: E.getSceneStats({ id: 'ra', primitives: [{ type: 'ring', partId: 'p', pos: [0,0.5,0], innerRadius: 0.2, outerRadius: 0.4, height: 0.1, segments: 12, color: '#1B1918' }] }),
              torus: E.getSceneStats({ id: 'to', primitives: [{ type: 'torus', partId: 'p', pos: [0,0.5,0], radius: 0.4, tubeRadius: 0.08, radialSegments: 10, tubularSegments: 6, color: '#4A5A6B' }] }),
              cone: E.getSceneStats({ id: 'co', primitives: [{ type: 'cone', partId: 'p', pos: [0,0.5,0], radius: 0.3, height: 0.8, segments: 8, color: '#C8102E' }] }),
              pyramid: E.getSceneStats({ id: 'py', primitives: [{ type: 'pyramid', partId: 'p', pos: [0,0.5,0], radius: 0.3, height: 0.8, color: '#2B3440' }] }),
              tube: E.getSceneStats({ id: 'tu', primitives: [{ type: 'tube', partId: 'p', points: [[0,0,0],[0,1,0],[1,1,0]], radius: 0.05, radialSegments: 6, color: '#B91C1C' }] }),
              plane: E.getSceneStats({ id: 'pl', primitives: [{ type: 'plane', partId: 'p', pos: [0,0.5,0], size: [1,1], color: '#FFFFFF' }] }),
              arc: E.getSceneStats({ id: 'ar', primitives: [{ type: 'arc', partId: 'p', from: [-1,0.2,0], to: [1,0.2,0], height: 0.5, steps: 6, radialSegments: 6, color: '#0D8A52' }] })
            };

            // Verify non-uniform scale cofactor normal preserves outward +Y on flattened box
            const mNonUnif = m.mat4FromTRS([0,0,0], [0,0,0], [2, 0.25, 1]);
            const nTrans = m.transformNormal(mNonUnif, 0, 1, 0);

            console.log(JSON.stringify({
              eyeYAboveTarget: camNeg.eye[1] > camNeg.target[1],
              camNegEyeY: camNeg.eye[1],
              camClamp: { yaw: camClamp.yaw, pitch: camClamp.pitch, zoom: camClamp.zoom },
              camClampHi: { yaw: camClampHi.yaw, pitch: camClampHi.pitch, zoom: camClampHi.zoom },
              camNaNFinite: isFinite(camNaN.yaw) && isFinite(camNaN.pitch) && isFinite(camNaN.zoom),
              projCenter: { u: projCenter.u, v: projCenter.v, visible: projCenter.visible },
              lerpWrap,
              rQuery2d, rQueryCanvas2d, rQueryMalformed, rPref2d, rDefault,
              mountNullThrew, mountNoSceneThrew, emptyStats,
              primChecks,
              nTrans
            }));
        """)
        self.assertTrue(res["eyeYAboveTarget"], "Negative pitchDeg must elevate eye above target!")
        self.assertGreater(res["camNegEyeY"], 3.0)
        self.assertEqual(res["camClamp"]["yaw"], 180)
        self.assertEqual(res["camClamp"]["pitch"], -42)
        self.assertAlmostEqual(res["camClamp"]["zoom"], 1.75, places=4)
        self.assertEqual(res["camClampHi"]["yaw"], 160)
        self.assertEqual(res["camClampHi"]["pitch"], 15)
        self.assertAlmostEqual(res["camClampHi"]["zoom"], 0.65, places=4)
        self.assertTrue(res["camNaNFinite"])
        self.assertTrue(res["projCenter"]["visible"])
        self.assertAlmostEqual(res["projCenter"]["u"], 400.0, delta=0.5)
        self.assertAlmostEqual(res["projCenter"]["v"], 250.0, delta=0.5)
        self.assertAlmostEqual(abs(res["lerpWrap"]), 180.0, delta=1e-4)
        self.assertEqual(res["rQuery2d"], "canvas2d")
        self.assertEqual(res["rQueryCanvas2d"], "canvas2d")
        self.assertEqual(res["rQueryMalformed"], "webgl")
        self.assertEqual(res["rPref2d"], "canvas2d")
        self.assertEqual(res["rDefault"], "webgl")
        self.assertTrue(res["mountNullThrew"])
        self.assertTrue(res["mountNoSceneThrew"])
        self.assertEqual(res["emptyStats"]["triangleCount"], 0)
        self.assertFalse(res["emptyStats"]["hasNaN"])

        pc = res["primChecks"]
        self.assertEqual(pc["box"]["triangleCount"], 12)
        self.assertEqual(pc["prism"]["triangleCount"], 8)
        self.assertEqual(pc["wedge"]["triangleCount"], 8)
        self.assertEqual(pc["cylinder"]["triangleCount"], 40)
        self.assertEqual(pc["ringArch"]["triangleCount"], 96)  # exact 8 * 12
        self.assertEqual(pc["torus"]["triangleCount"], 120)    # 2 * 10 * 6
        self.assertEqual(pc["cone"]["triangleCount"], 16)      # 2 * 8
        self.assertEqual(pc["pyramid"]["triangleCount"], 8)    # 2 * 4
        self.assertEqual(pc["tube"]["triangleCount"], 36)      # 2 * 6 * (3-1) + 2*6
        self.assertEqual(pc["plane"]["triangleCount"], 4)      # double-sided default
        self.assertEqual(pc["arc"]["triangleCount"], 84)       # 6 segs * 12 + 12 caps
        for name, st in pc.items():
            self.assertFalse(st["hasNaN"], f"Primitive {name} produced NaN")
        self.assertAlmostEqual(res["nTrans"][1], 1.0, places=5)

    def test_all_five_models_structure_palette_bounds_airgap_and_uniqueness(self) -> None:
        res = run_node_json(r"""
            const vm = require('vm');
            const fs = require('fs');
            const E = require('./src/lessons/engine3d.js');
            const out = { models: [], windowKeys: [] };

            // Also verify browser window.ROCVA_3D_MODELS registration
            const sandbox = { window: {} };
            sandbox.globalThis = sandbox;
            for (let w = 1; w <= 5; w++) {
              const code = fs.readFileSync('./src/lessons/models3d-w' + w + '.js', 'utf8');
              vm.runInNewContext(code, sandbox);
            }
            out.windowKeys = Object.keys(sandbox.window.ROCVA_3D_MODELS || {}).sort();

            for (let w = 1; w <= 5; w++) {
              const mod = require('./src/lessons/models3d-w' + w + '.js');
              const comp = E.compileScene(mod);
              let airGapCrossingTris = 0;
              if (w === 4) {
                for (let t = 0; t < comp.stats.triangleCount; t++) {
                  const xs = [comp.positions[t*9], comp.positions[t*9+3], comp.positions[t*9+6]];
                  if (Math.max(...xs) > 0.995 && Math.min(...xs) < 1.405) airGapCrossingTris++;
                }
              }
              out.models.push({
                id: mod.id,
                week: mod.week,
                title: mod.title,
                defaultCamera: mod.defaultCamera,
                hasCameraAlias: !!mod.camera,
                colors: mod.primitives.map(p => String(p.color).toUpperCase()),
                hotspots: mod.hotspots,
                stats: comp.stats,
                airGapCrossingTris
              });
            }
            console.log(JSON.stringify(out));
        """)

        self.assertEqual(res["windowKeys"], ["w1", "w2", "w3", "w4", "w5"])
        self.assertEqual(len(res["models"]), 5)

        fingerprints: set[str] = set()
        tri_counts: set[int] = set()
        valid_pillars = {"Herkennen", "Voorkomen", "Handelen"}

        for idx, m in enumerate(res["models"], start=1):
            wid = f"w{idx}"
            self.assertEqual(m["id"], wid)
            self.assertEqual(m["week"], idx)
            self.assertTrue(m["hasCameraAlias"])
            st = m["stats"]
            self.assertFalse(st["hasNaN"], f"{wid} contains NaN vertices/normals")
            self.assertGreaterEqual(st["triangleCount"], 400, f"{wid} below 400 tris")
            self.assertLessEqual(st["triangleCount"], 1200, f"{wid} exceeds 1200 tris")
            self.assertGreaterEqual(st["bounds"]["min"][1], -0.01, f"{wid} drops below floor y=0")
            fingerprints.add(st["fingerprint"])
            tri_counts.add(st["triangleCount"])

            # Verify every primitive color is in canonical 12-color ROCvA palette
            for col in m["colors"]:
                self.assertIn(col, CANONICAL_ROCVA_PALETTE, f"{wid} uses non-canonical color {col}")

            # Verify exact 5 hotspots h1..h5
            part_set = set(st["partIds"])
            hotspots = m["hotspots"]
            self.assertEqual(len(hotspots), 5, f"{wid} must define exact 5 hotspots")
            for s_idx, hs in enumerate(hotspots, start=1):
                self.assertEqual(hs["id"], f"h{s_idx}")
                self.assertEqual(hs["step"], s_idx)
                self.assertEqual(len(hs["anchor"]), 3)
                self.assertIn(hs["pillar"], valid_pillars)
                self.assertTrue(hs["label"].strip())
                self.assertTrue(hs["shortSummary"].strip())
                self.assertTrue(hs["ariaLabel"].strip())
                cam = hs["camera"]
                self.assertGreaterEqual(cam["pitch"], -42)
                self.assertLessEqual(cam["pitch"], 15)
                self.assertGreaterEqual(cam["zoom"], 0.65)
                self.assertLessEqual(cam["zoom"], 1.75)
                self.assertGreater(len(hs["partIds"]), 0)
                for pid in hs["partIds"]:
                    self.assertIn(pid, part_set, f"{wid} hotspot {hs['id']} references unknown partId {pid}")

            if idx == 4:
                self.assertEqual(m["airGapCrossingTris"], 0, "W4 physical Air Gap must have 0 bridging triangles!")

        self.assertEqual(len(fingerprints), 5, "All 5 models must have pairwise distinct geometry fingerprints!")
        self.assertEqual(len(tri_counts), 5, "All 5 models must have pairwise distinct triangle counts!")


# ---------------------------------------------------------------------------
# 3. Headless Chromium Playwright Dual-Renderer & Interactive Runtime Tests
# ---------------------------------------------------------------------------

HARNESS_HTML = """<!DOCTYPE html>
<html lang="nl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ROC van Amsterdam 3D Instructiemodel Harness</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; padding: 16px; background: #F4F5F7; color: #1B1918; font-family: system-ui, sans-serif; }
    .wrap { max-width: 820px; margin: 0 auto; }
    .stage-box { width: 100%; height: 460px; border: 1px solid #DCE2EA; border-radius: 12px; }
    .toolbar { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
    .toolbar button { min-width: 44px; min-height: 44px; padding: 8px 12px; border: 1px solid #768394; border-radius: 8px; background: #FFFFFF; color: #1B1918; font-weight: 600; cursor: pointer; }
    .toolbar button.is-active { background: #C8102E; color: #FFFFFF; border-color: #C8102E; }
    .callout { margin-top: 12px; padding: 12px; background: #FFFFFF; border: 1px solid #DCE2EA; border-radius: 8px; min-height: 48px; }
  </style>
</head>
<body>
  <main class="wrap" data-model3d-container>
    <div id="stage" class="stage-box" data-model3d-stage></div>
    <div class="toolbar">
      <button type="button" data-model3d-step="1">Stap 1</button>
      <button type="button" data-model3d-step="2">Stap 2</button>
      <button type="button" data-model3d-step="3">Stap 3</button>
      <button type="button" data-model3d-step="4">Stap 4</button>
      <button type="button" data-model3d-step="5">Stap 5</button>
      <button type="button" data-model3d-rotate="left">Links</button>
      <button type="button" data-model3d-rotate="right">Rechts</button>
      <button type="button" data-model3d-rotate="up">Omhoog</button>
      <button type="button" data-model3d-rotate="down">Omlaag</button>
      <button type="button" data-model3d-zoom="in">Zoom +</button>
      <button type="button" data-model3d-zoom="out">Zoom -</button>
      <button type="button" data-model3d-zoom="reset">Reset</button>
    </div>
    <div class="callout" data-model3d-callout aria-live="polite"></div>
  </main>
  <script src="/engine3d.js"></script>
  <script src="/models3d-w1.js"></script>
  <script src="/models3d-w2.js"></script>
  <script src="/models3d-w3.js"></script>
  <script src="/models3d-w4.js"></script>
  <script src="/models3d-w5.js"></script>
</body>
</html>
"""

SAMPLE_CANVAS_JS = """(stageSel) => {
  const stage = document.querySelector(stageSel || '#stage');
  const canvas = stage.querySelector('[data-model3d-canvas]');
  const renderer = stage.getAttribute('data-model3d-renderer');
  const w = canvas.width;
  const h = canvas.height;
  const sampleStepX = Math.max(1, Math.floor(w / 40));
  const sampleStepY = Math.max(1, Math.floor(h / 28));
  const rgbSet = new Set();
  const samples = [];
  let opaqueCount = 0;

  if (renderer === 'webgl') {
    const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
    if (!gl) return { ok: false, reason: 'webgl context null', renderer };
    const buf = new Uint8Array(w * h * 4);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, buf);
    for (let y = 0; y < h; y += sampleStepY) {
      for (let x = 0; x < w; x += sampleStepX) {
        const idx = (y * w + x) * 4;
        const r = buf[idx], g = buf[idx + 1], b = buf[idx + 2], a = buf[idx + 3];
        if (a > 0) opaqueCount++;
        rgbSet.add((r >> 2) + ',' + (g >> 2) + ',' + (b >> 2));
        samples.push(r, g, b);
      }
    }
    return { ok: true, renderer, width: w, height: h, opaqueCount, distinctColors: rgbSet.size, samples, glError: gl.getError() };
  }

  const ctx = canvas.getContext('2d');
  if (!ctx) return { ok: false, reason: '2d context null', renderer };
  const img = ctx.getImageData(0, 0, w, h).data;
  for (let y = 0; y < h; y += sampleStepY) {
    for (let x = 0; x < w; x += sampleStepX) {
      const idx = (y * w + x) * 4;
      const r = img[idx], g = img[idx + 1], b = img[idx + 2], a = img[idx + 3];
      if (a > 0) opaqueCount++;
      rgbSet.add((r >> 2) + ',' + (g >> 2) + ',' + (b >> 2));
      samples.push(r, g, b);
    }
  }
  return { ok: true, renderer, width: w, height: h, opaqueCount, distinctColors: rgbSet.size, samples };
}"""


def _count_sample_diffs(s1: list[int], s2: list[int], threshold: int = 8) -> int:
    n = min(len(s1), len(s2))
    diffs = 0
    for i in range(0, n, 3):
        if (
            abs(s1[i] - s2[i]) > threshold
            or abs(s1[i + 1] - s2[i + 1]) > threshold
            or abs(s1[i + 2] - s2[i + 2]) > threshold
        ):
            diffs += 1
    return diffs


class TestM9PlaywrightDualRendererRuntime(unittest.TestCase):
    _tmp_dir: tempfile.TemporaryDirectory[str] | None = None
    _server: _LoopbackHTTPServer | None = None
    _thread: threading.Thread | None = None
    _base_url: str = ""
    _pw = None
    _browser = None

    @classmethod
    def setUpClass(cls) -> None:
        from playwright.sync_api import sync_playwright

        cls._tmp_dir = tempfile.TemporaryDirectory(prefix="m9_3d_test_")
        root = Path(cls._tmp_dir.name)
        (root / "harness.html").write_text(HARNESS_HTML, encoding="utf-8")
        for js_path in ALL_M9_JS:
            (root / js_path.name).write_text(js_path.read_text(encoding="utf-8"), encoding="utf-8")

        handler = partial(_QuietHandler, directory=str(root))
        cls._server = _LoopbackHTTPServer(("127.0.0.1", 0), handler)
        port = cls._server.server_address[1]
        cls._base_url = f"http://127.0.0.1:{port}"
        cls._thread = threading.Thread(
            target=cls._server.serve_forever,
            kwargs={"poll_interval": 0.1},
            daemon=True,
        )
        cls._thread.start()

        cls._pw = sync_playwright().start()
        cls._browser = cls._pw.chromium.launch(
            headless=True,
            args=["--disable-dev-shm-usage"],
        )

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            if cls._browser is not None:
                cls._browser.close()
        finally:
            try:
                if cls._pw is not None:
                    cls._pw.stop()
            finally:
                try:
                    if cls._server is not None:
                        cls._server.shutdown()
                        cls._server.server_close()
                finally:
                    if cls._tmp_dir is not None:
                        cls._tmp_dir.cleanup()

    def _new_guarded_page(
        self,
        *,
        viewport: dict[str, int] | None = None,
        reduced_motion: str | None = None,
        init_script: str | None = None,
        url_path: str = "/harness.html",
    ):
        ctx_kwargs: dict[str, object] = {
            "viewport": viewport or {"width": 1366, "height": 768},
        }
        if reduced_motion is not None:
            ctx_kwargs["reduced_motion"] = reduced_motion
        context = self._browser.new_context(**ctx_kwargs)

        blocked_requests: list[str] = []
        console_errors: list[str] = []
        page_errors: list[str] = []

        def _is_allowed(url: str) -> bool:
            if url.startswith((self._base_url + "/", self._base_url, "data:", "blob:", "about:")):
                if url.startswith(self._base_url) and len(url) > len(self._base_url) and url[len(self._base_url)] not in ("/", "?", "#"):
                    return False
                return True
            return False

        allowed_alt = rf"{re.escape(self._base_url)}(?:[/\?#]|$)|data:|blob:|about:"
        ext_url_re = re.compile(rf"^(?!{allowed_alt})")

        def _guard_http(route) -> None:
            url = route.request.url
            if _is_allowed(url):
                route.continue_()
            else:
                blocked_requests.append(url)
                route.abort()

        def _guard_ws(ws) -> None:
            url = ws.url
            if not url.startswith(("ws://127.0.0.1:", "ws://localhost:")):
                blocked_requests.append(url)
                ws.close()

        context.route(ext_url_re, _guard_http)
        if hasattr(context, "route_web_socket"):
            context.route_web_socket(re.compile(r"^wss?://"), _guard_ws)
        if init_script:
            context.add_init_script(init_script)

        def _attach(p) -> None:
            p.on("request", lambda req: blocked_requests.append(req.url) if not _is_allowed(req.url) and req.url not in blocked_requests else None)
            p.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            p.on("pageerror", lambda err: page_errors.append(str(err)))

        target_url = f"{self._base_url}{url_path}"
        page = None
        for attempt in range(3):
            console_errors.clear()
            page_errors.clear()
            page = context.new_page()
            page.set_default_timeout(15000)
            page.set_default_navigation_timeout(15000)
            _attach(page)
            try:
                page.goto(target_url, wait_until="load")
                scripts_ok = page.evaluate(
                    "() => Boolean(window.ROCvA3D && window.ROCVA_3D_MODELS && Object.keys(window.ROCVA_3D_MODELS).length === 5)"
                )
                if not scripts_ok:
                    raise RuntimeError("Transient harness script load incomplete (window.ROCvA3D/ROCVA_3D_MODELS missing)")
                break
            except Exception as exc:
                msg = str(exc)
                transient = (
                    ("ERR_ABORTED" in msg)
                    or ("ERR_CONNECTION_RESET" in msg)
                    or ("Page crashed" in msg)
                    or ("Transient harness script load incomplete" in msg)
                )
                if attempt < 2 and transient:
                    try:
                        page.close()
                    except Exception:
                        pass
                    continue
                context.close()
                raise
        return context, page, console_errors, page_errors, blocked_requests

    def _assert_clean_telemetry(
        self,
        console_errors: list[str],
        page_errors: list[str],
        blocked_requests: list[str],
    ) -> None:
        self.assertEqual(console_errors, [], f"Console errors: {console_errors}")
        self.assertEqual(page_errors, [], f"Page errors: {page_errors}")
        self.assertEqual(blocked_requests, [], f"Blocked external requests: {blocked_requests}")

    def test_all_five_models_webgl_and_canvas2d_rendering_and_diffs(self) -> None:
        context, page, cerr, perr, blocked = self._new_guarded_page()
        initial_samples: dict[str, dict[str, list[int]]] = {"webgl": {}, "canvas2d": {}}
        try:
            for week_id in ("w1", "w2", "w3", "w4", "w5"):
                for mode in ("webgl", "canvas2d"):
                    with self.subTest(model=week_id, renderer=mode):
                        prefer = "webgl" if mode == "webgl" else "canvas2d"
                        mounted = page.evaluate(
                            """([wid, pref]) => {
                              const stage = document.querySelector('#stage');
                              window.__ctrl = window.ROCvA3D.mount(stage, {
                                scene: wid,
                                preferRenderer: pref,
                                initialStep: 1
                              });
                              return {
                                attrRenderer: stage.getAttribute('data-model3d-renderer'),
                                attrStep: stage.getAttribute('data-model3d-active-step'),
                                yaw: stage.getAttribute('data-model3d-yaw'),
                                pitch: stage.getAttribute('data-model3d-pitch'),
                                zoom: stage.getAttribute('data-model3d-zoom')
                              };
                            }""",
                            [week_id, prefer],
                        )
                        self.assertEqual(mounted["attrRenderer"], mode)
                        self.assertEqual(mounted["attrStep"], "1")

                        snap0 = page.evaluate(SAMPLE_CANVAS_JS, "#stage")
                        self.assertTrue(snap0["ok"], f"{week_id} {mode} readback failed: {snap0}")
                        self.assertGreater(snap0["opaqueCount"], 100)
                        self.assertGreater(snap0["distinctColors"], 15, f"{week_id} {mode} too few distinct RGB colors")
                        if mode == "webgl":
                            self.assertEqual(snap0["glError"], 0)

                        # Verify light ROCvA studio backdrop (first corner pixel avg RGB > 220, NOT dark-neon)
                        bg_avg = (snap0["samples"][0] + snap0["samples"][1] + snap0["samples"][2]) / 3.0
                        self.assertGreater(bg_avg, 220.0, f"{week_id} {mode} corner pixel not light studio: {snap0['samples'][:3]}")
                        initial_samples[mode][week_id] = snap0["samples"]

                        # Rotate and verify measurable pixel delta + attribute delta
                        page.evaluate("() => { window.__ctrl.rotateBy(38, -8); }")
                        snap_rot = page.evaluate(SAMPLE_CANVAS_JS, "#stage")
                        rot_diffs = _count_sample_diffs(snap0["samples"], snap_rot["samples"])
                        self.assertGreater(rot_diffs, 20, f"{week_id} {mode} rotateBy produced no visual pixel diff")

                        # Step 1 -> Step 4 and verify measurable pixel delta + active step attr
                        page.evaluate("() => { window.__ctrl.setStep(4, { immediate: true }); }")
                        step_attr = page.get_attribute("#stage", "data-model3d-active-step")
                        self.assertEqual(step_attr, "4")
                        snap_step4 = page.evaluate(SAMPLE_CANVAS_JS, "#stage")
                        step_diffs = _count_sample_diffs(snap_rot["samples"], snap_step4["samples"])
                        self.assertGreater(step_diffs, 20, f"{week_id} {mode} setStep(4) produced no visual pixel diff")

                        page.evaluate("() => { window.__ctrl.destroy(); }")

            # Verify all 5 models render visually distinct frames pairwise in BOTH renderers
            week_ids = ("w1", "w2", "w3", "w4", "w5")
            for mode in ("webgl", "canvas2d"):
                for i in range(len(week_ids)):
                    for j in range(i + 1, len(week_ids)):
                        wa, wb = week_ids[i], week_ids[j]
                        pair_diffs = _count_sample_diffs(initial_samples[mode][wa], initial_samples[mode][wb])
                        self.assertGreater(
                            pair_diffs,
                            20,
                            f"{mode} rendered frames for {wa} and {wb} are not visually distinct (diffs={pair_diffs})",
                        )

            self._assert_clean_telemetry(cerr, perr, blocked)
        finally:
            context.close()

    def test_fallback_paths_query_param_mock_null_and_context_lost(self) -> None:
        # Path A: ?renderer=2d URL query override
        ctx_a, page_a, cerr_a, perr_a, blk_a = self._new_guarded_page(url_path="/harness.html?renderer=2d")
        try:
            r_attr = page_a.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  window.__ctrl = window.ROCvA3D.mount(stage, { scene: 'w2', preferRenderer: 'webgl' });
                  return stage.getAttribute('data-model3d-renderer');
                }"""
            )
            self.assertEqual(r_attr, "canvas2d")
            snap_a = page_a.evaluate(SAMPLE_CANVAS_JS, "#stage")
            self.assertTrue(snap_a["ok"])
            self.assertGreater(snap_a["distinctColors"], 15)
            page_a.evaluate("() => window.__ctrl.destroy()")
            self._assert_clean_telemetry(cerr_a, perr_a, blk_a)
        finally:
            ctx_a.close()

        # Path B: Mocked getContext('webgl') -> null automatic fallback
        mock_null_webgl = """
            const origGetContext = HTMLCanvasElement.prototype.getContext;
            HTMLCanvasElement.prototype.getContext = function(type, opts) {
              if (type === 'webgl' || type === 'experimental-webgl') return null;
              return origGetContext.call(this, type, opts);
            };
        """
        ctx_b, page_b, cerr_b, perr_b, blk_b = self._new_guarded_page(init_script=mock_null_webgl)
        try:
            r_attr = page_b.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  window.__ctrl = window.ROCvA3D.mount(stage, { scene: 'w3' });
                  return stage.getAttribute('data-model3d-renderer');
                }"""
            )
            self.assertEqual(r_attr, "canvas2d")
            snap_b = page_b.evaluate(SAMPLE_CANVAS_JS, "#stage")
            self.assertTrue(snap_b["ok"])
            self.assertGreater(snap_b["distinctColors"], 15)
            page_b.evaluate("() => window.__ctrl.destroy()")
            self._assert_clean_telemetry(cerr_b, perr_b, blk_b)
        finally:
            ctx_b.close()

        # Path C: Live WEBGL_lose_context.loseContext() runtime fallback
        ctx_c, page_c, cerr_c, perr_c, blk_c = self._new_guarded_page()
        try:
            before_mode = page_c.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  window.__ctrl = window.ROCvA3D.mount(stage, { scene: 'w4' });
                  return stage.getAttribute('data-model3d-renderer');
                }"""
            )
            self.assertEqual(before_mode, "webgl")
            lost_triggered = page_c.evaluate(
                """() => {
                  const canvas = document.querySelector('#stage [data-model3d-canvas]');
                  const gl = canvas.getContext('webgl');
                  const ext = gl && gl.getExtension('WEBGL_lose_context');
                  if (!ext) return false;
                  ext.loseContext();
                  return true;
                }"""
            )
            self.assertTrue(lost_triggered)
            page_c.wait_for_function(
                "() => document.querySelector('#stage').getAttribute('data-model3d-renderer') === 'canvas2d'",
                timeout=3000,
            )
            snap_c1 = page_c.evaluate(SAMPLE_CANVAS_JS, "#stage")
            self.assertTrue(snap_c1["ok"])
            self.assertGreater(snap_c1["distinctColors"], 15)
            # Confirm interaction still works after live canvas replacement!
            page_c.evaluate("() => window.__ctrl.rotateBy(45, 0)")
            snap_c2 = page_c.evaluate(SAMPLE_CANVAS_JS, "#stage")
            self.assertGreater(_count_sample_diffs(snap_c1["samples"], snap_c2["samples"]), 20)
            page_c.evaluate("() => window.__ctrl.destroy()")
            self._assert_clean_telemetry(cerr_c, perr_c, blk_c)
        finally:
            ctx_c.close()

    def test_hotspots_wcag_aa_contrast_bounds_clicks_and_controls(self) -> None:
        context, page, cerr, perr, blocked = self._new_guarded_page()
        try:
            page.evaluate(
                """() => {
                  window.__interactions = [];
                  window.__ctrl = window.ROCvA3D.mount(document.querySelector('#stage'), {
                    scene: 'w1',
                    onInteract: (info) => window.__interactions.push(info.type)
                  });
                }"""
            )

            # Audit all 5 hotspots: >=44x44px, clamped inside stage, aria-label, aria-pressed, 0 title attrs, WCAG AA contrast
            audit = page.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  const sRect = stage.getBoundingClientRect();
                  const pins = Array.from(stage.querySelectorAll('[data-hotspot-id]'));
                  const titles = Array.from(stage.querySelectorAll('[title]')).length;
                  const pinInfo = pins.map(btn => {
                    const r = btn.getBoundingClientRect();
                    const cs = getComputedStyle(btn);
                    return {
                      id: btn.getAttribute('data-hotspot-id'),
                      step: btn.getAttribute('data-step'),
                      ariaLabel: btn.getAttribute('aria-label'),
                      ariaPressed: btn.getAttribute('aria-pressed'),
                      hasTitle: btn.hasAttribute('title'),
                      width: r.width,
                      height: r.height,
                      inside: r.left >= sRect.left - 0.5 && r.top >= sRect.top - 0.5 && r.right <= sRect.right + 0.5 && r.bottom <= sRect.bottom + 0.5,
                      color: cs.color,
                      bg: cs.backgroundColor
                    };
                  });
                  return { titles, pinInfo };
                }"""
            )
            self.assertEqual(audit["titles"], 0)
            self.assertEqual(len(audit["pinInfo"]), 5)
            for idx, p in enumerate(audit["pinInfo"], start=1):
                self.assertEqual(p["id"], f"h{idx}")
                self.assertEqual(p["step"], str(idx))
                self.assertTrue(p["ariaLabel"])
                self.assertFalse(p["hasTitle"])
                self.assertGreaterEqual(p["width"], 43.5)
                self.assertGreaterEqual(p["height"], 43.5)
                self.assertTrue(p["inside"], f"Hotspot {p['id']} outside stage bounds: {p}")
                ratio = rgb_contrast_ratio(parse_css_rgb(p["color"]), parse_css_rgb(p["bg"]))
                self.assertGreaterEqual(ratio, 4.5, f"Hotspot {p['id']} contrast {ratio:.2f}:1 < 4.5:1")
                if idx == 1:
                    self.assertEqual(p["ariaPressed"], "true")
                    self.assertEqual(parse_css_rgb(p["bg"]), (27, 25, 24))  # Active #1B1918
                else:
                    self.assertEqual(p["ariaPressed"], "false")
                    self.assertEqual(parse_css_rgb(p["bg"]), (200, 16, 46))  # Default #C8102E

            # Verify zero hover-only CSS reveal rules
            e2e_helpers.assert_no_hover_only_clues(page)

            # Click every hotspot pin via real Playwright click (verifies zero interception!)
            for step_num in (2, 3, 4, 5, 1):
                page.locator(f'#stage [data-hotspot-id="h{step_num}"]').click()
                self.assertEqual(page.get_attribute("#stage", "data-model3d-active-step"), str(step_num))
                self.assertEqual(
                    page.get_attribute(f'#stage [data-hotspot-id="h{step_num}"]', "aria-pressed"),
                    "true",
                )
                self.assertEqual(
                    page.get_attribute(f'[data-model3d-step="{step_num}"]', "aria-pressed"),
                    "true",
                )

            # Companion step, rotate, and zoom buttons
            page.locator('[data-model3d-step="3"]').click()
            self.assertEqual(page.get_attribute("#stage", "data-model3d-active-step"), "3")
            yaw_before = float(page.get_attribute("#stage", "data-model3d-yaw"))
            page.locator('[data-model3d-rotate="right"]').click()
            yaw_after = float(page.get_attribute("#stage", "data-model3d-yaw"))
            self.assertNotAlmostEqual(yaw_before, yaw_after, places=1)
            zoom_before = float(page.get_attribute("#stage", "data-model3d-zoom"))
            page.locator('[data-model3d-zoom="in"]').click()
            zoom_after = float(page.get_attribute("#stage", "data-model3d-zoom"))
            self.assertGreater(zoom_after, zoom_before)

            # Mouse drag across stage center
            box = page.locator("#stage").bounding_box()
            assert box is not None
            cx, cy = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5
            yaw_drag_before = float(page.get_attribute("#stage", "data-model3d-yaw"))
            page.mouse.move(cx, cy)
            page.mouse.down()
            page.mouse.move(cx + 80, cy - 25, steps=5)
            page.mouse.up()
            yaw_drag_after = float(page.get_attribute("#stage", "data-model3d-yaw"))
            self.assertNotAlmostEqual(yaw_drag_before, yaw_drag_after, places=1)

            # 1-finger touch pointer drag simulation
            yaw_touch_before = float(page.get_attribute("#stage", "data-model3d-yaw"))
            page.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  const r = stage.getBoundingClientRect();
                  const sx = r.left + r.width * 0.5, sy = r.top + r.height * 0.5;
                  stage.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerId: 7, pointerType: 'touch', clientX: sx, clientY: sy }));
                  window.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, pointerId: 7, pointerType: 'touch', clientX: sx - 60, clientY: sy + 20 }));
                  window.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerId: 7, pointerType: 'touch', clientX: sx - 60, clientY: sy + 20 }));
                }"""
            )
            yaw_touch_after = float(page.get_attribute("#stage", "data-model3d-yaw"))
            self.assertNotAlmostEqual(yaw_touch_before, yaw_touch_after, places=1)

            # Non-hijacking wheel zoom: plain wheel does NOT zoom; ctrlKey wheel DOES zoom
            zoom_w0 = float(page.get_attribute("#stage", "data-model3d-zoom"))
            page.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  stage.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, deltaY: -120, ctrlKey: false }));
                }"""
            )
            self.assertAlmostEqual(float(page.get_attribute("#stage", "data-model3d-zoom")), zoom_w0, places=2)
            page.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  stage.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, deltaY: 120, ctrlKey: true }));
                }"""
            )
            self.assertLess(float(page.get_attribute("#stage", "data-model3d-zoom")), zoom_w0)

            # Keyboard controls on focusable stageEl
            page.locator("#stage").focus()
            yaw_k0 = float(page.get_attribute("#stage", "data-model3d-yaw"))
            page.keyboard.press("ArrowRight")
            self.assertNotAlmostEqual(float(page.get_attribute("#stage", "data-model3d-yaw")), yaw_k0, places=1)
            page.keyboard.press("ArrowLeft")
            pitch_k0 = float(page.get_attribute("#stage", "data-model3d-pitch"))
            page.keyboard.press("ArrowUp")
            self.assertNotAlmostEqual(float(page.get_attribute("#stage", "data-model3d-pitch")), pitch_k0, places=1)
            page.keyboard.press("ArrowDown")
            zoom_k0 = float(page.get_attribute("#stage", "data-model3d-zoom"))
            page.keyboard.press("+")
            self.assertGreater(float(page.get_attribute("#stage", "data-model3d-zoom")), zoom_k0)
            page.keyboard.press("-")
            page.keyboard.press("3")
            self.assertEqual(page.get_attribute("#stage", "data-model3d-active-step"), "3")
            page.keyboard.press("r")
            page.wait_for_function(
                "() => Math.abs(parseFloat(document.querySelector('#stage').getAttribute('data-model3d-yaw')) - (-4.0)) < 0.25",
                timeout=3000,
            )
            self.assertAlmostEqual(float(page.get_attribute("#stage", "data-model3d-yaw")), -4.0, delta=0.5)

            page.evaluate("() => window.__ctrl.destroy()")
            self._assert_clean_telemetry(cerr, perr, blocked)
        finally:
            context.close()

    def test_responsive_desktop_and_ipad_zero_overflow(self) -> None:
        for label, vp in (("desktop", {"width": 1366, "height": 768}), ("ipad", {"width": 768, "height": 1024})):
            with self.subTest(viewport=label):
                context, page, cerr, perr, blocked = self._new_guarded_page(viewport=vp)
                try:
                    page.evaluate("() => { window.__ctrl = window.ROCvA3D.mount(document.querySelector('#stage'), { scene: 'w5' }); }")
                    overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                    self.assertLessEqual(overflow, 0, f"{label} horizontal overflow: {overflow}px")
                    e2e_helpers.assert_no_horizontal_overflow(page)
                    e2e_helpers.assert_min_touch_targets(page)
                    for s in range(1, 6):
                        page.locator(f'#stage [data-hotspot-id="h{s}"]').click()
                        self.assertEqual(page.get_attribute("#stage", "data-model3d-active-step"), str(s))
                    page.evaluate("() => window.__ctrl.destroy()")
                    self._assert_clean_telemetry(cerr, perr, blocked)
                finally:
                    context.close()

    def test_reduced_motion_instant_snap_and_zero_raf(self) -> None:
        raf_spy = """
            window.__rafCalls = 0;
            const origRaf = window.requestAnimationFrame;
            window.requestAnimationFrame = function(cb) {
              window.__rafCalls++;
              return origRaf.call(window, cb);
            };
        """
        context, page, cerr, perr, blocked = self._new_guarded_page(
            reduced_motion="reduce",
            init_script=raf_spy,
        )
        try:
            res = page.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  const ctrl = window.ROCvA3D.mount(stage, { scene: 'w3' });
                  const yawInit = parseFloat(stage.getAttribute('data-model3d-yaw'));
                  ctrl.setStep(4);
                  const yawStep4Immediate = parseFloat(stage.getAttribute('data-model3d-yaw'));
                  ctrl.rotateBy(20, -5);
                  ctrl.resetView();
                  const yawResetImmediate = parseFloat(stage.getAttribute('data-model3d-yaw'));
                  const hasRmRule = Array.from(document.querySelectorAll('style')).some(
                    st => (st.textContent || '').includes('prefers-reduced-motion')
                  );
                  const infiniteAnims = Array.from(document.querySelectorAll('.hotspot-3d')).filter(
                    el => getComputedStyle(el).animationIterationCount === 'infinite'
                  ).length;
                  ctrl.destroy();
                  return {
                    rafCalls: window.__rafCalls,
                    yawInit,
                    yawStep4Immediate,
                    yawResetImmediate,
                    hasRmRule,
                    infiniteAnims
                  };
                }"""
            )
            self.assertEqual(res["rafCalls"], 0, "Reduced motion MUST execute 0 requestAnimationFrame calls!")
            self.assertAlmostEqual(res["yawStep4Immediate"], 35.0, places=1)  # W3 h4 yaw=35 instant 0ms snap
            self.assertAlmostEqual(res["yawResetImmediate"], 4.0, places=1)  # W3 default yaw=4 instant 0ms snap
            self.assertTrue(res["hasRmRule"])
            self.assertEqual(res["infiniteAnims"], 0)
            self._assert_clean_telemetry(cerr, perr, blocked)
        finally:
            context.close()

    def test_hidden_zero_size_unhide_and_remount_destroy_lifecycle(self) -> None:
        raf_leak_spy = """
            window.__activeRafs = new Set();
            const oRaf = window.requestAnimationFrame;
            const oCaf = window.cancelAnimationFrame;
            window.requestAnimationFrame = function(cb) {
              const id = oRaf.call(window, function(ts) {
                window.__activeRafs.delete(id);
                cb(ts);
              });
              window.__activeRafs.add(id);
              return id;
            };
            window.cancelAnimationFrame = function(id) {
              window.__activeRafs.delete(id);
              return oCaf.call(window, id);
            };
        """
        context, page, cerr, perr, blocked = self._new_guarded_page(init_script=raf_leak_spy)
        try:

            # 1. Hidden 0x0 stage mount -> unhide recovery
            hidden_state = page.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  stage.style.display = 'none';
                  window.__ctrl = window.ROCvA3D.mount(stage, { scene: 'w1' });
                  return {
                    yaw: stage.getAttribute('data-model3d-yaw'),
                    pitch: stage.getAttribute('data-model3d-pitch'),
                    zoom: stage.getAttribute('data-model3d-zoom'),
                    clientW: stage.clientWidth
                  };
                }"""
            )
            self.assertEqual(hidden_state["clientW"], 0)
            self.assertFalse("NaN" in str(hidden_state["yaw"]))
            self.assertFalse("NaN" in str(hidden_state["pitch"]))
            self.assertFalse("NaN" in str(hidden_state["zoom"]))

            page.evaluate("() => { document.querySelector('#stage').style.display = 'block'; }")
            page.wait_for_function(
                "() => document.querySelector('#stage [data-model3d-canvas]').width > 640",
                timeout=3000,
            )
            snap_unhidden = page.evaluate(SAMPLE_CANVAS_JS, "#stage")
            self.assertTrue(snap_unhidden["ok"])
            self.assertGreater(snap_unhidden["distinctColors"], 15)

            # 2. Repeated mount/destroy cycles switching webgl <-> canvas2d + zero rAF leak
            modes_seen = page.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  const seq = ['webgl', 'canvas2d', 'webgl', 'canvas2d', 'webgl'];
                  const observed = [];
                  for (const pref of seq) {
                    const c = window.ROCvA3D.mount(stage, { scene: 'w2', preferRenderer: pref });
                    observed.push(stage.getAttribute('data-model3d-renderer'));
                    c.destroy();
                  }
                  return { observed, activeRafsAfterDestroy: window.__activeRafs.size };
                }"""
            )
            self.assertEqual(modes_seen["observed"], ["webgl", "canvas2d", "webgl", "canvas2d", "webgl"])
            self.assertEqual(modes_seen["activeRafsAfterDestroy"], 0, "destroy() leaked active requestAnimationFrame!")
            self._assert_clean_telemetry(cerr, perr, blocked)
        finally:
            context.close()

    def test_api_edge_cases_webgl_canvas2d_parity_and_mobile_viewport(self) -> None:
        # 1. API edge cases + WebGL1 vs Canvas2D exact hotspot & visual parity on desktop
        context, page, cerr, perr, blocked = self._new_guarded_page(
            viewport={"width": 1366, "height": 768},
            reduced_motion="reduce",
        )
        try:
            res = page.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  const customSteps = [
                    { step: 1, hotspotId: 'h1', title: 'Custom Stap 1', pillar: 'herkennen', body: 'Test 1', clipId: 'n1-w1-3d-s1' },
                    { step: 2, hotspotId: 'h2', title: 'Custom Stap 2', pillar: 'herkennen', body: 'Test 2', clipId: 'n1-w1-3d-s2' },
                    { step: 3, hotspotId: 'h3', title: 'Custom Stap 3', pillar: 'voorkomen', body: 'Test 3', clipId: 'n1-w1-3d-s3' },
                    { step: 4, hotspotId: 'h4', title: 'Custom Stap 4', pillar: 'voorkomen', body: 'Test 4', clipId: 'n1-w1-3d-s4' },
                    { step: 5, hotspotId: 'h5', title: 'Custom Stap 5', pillar: 'handelen', body: 'Test 5', clipId: 'n1-w1-3d-s5' }
                  ];
                  const stepEvents = [];
                  // Mount once, then double-mount WITHOUT destroy() to verify auto-destroy
                  window.ROCvA3D.mount(stage, { scene: 'w1', preferRenderer: 'webgl' });
                  const ctrl = window.ROCvA3D.mount(stage, {
                    scene: 'w1',
                    steps: customSteps,
                    preferRenderer: 'webgl',
                    onStepChange: (n, info) => stepEvents.push({ n, title: info.title, clipId: info.clipId })
                  });
                  const pinCountAfterDoubleMount = stage.querySelectorAll('[data-hotspot-id]').length;
                  const h1Aria = stage.querySelector('[data-hotspot-id="h1"]').getAttribute('aria-label');

                  // nextStep / prevStep wrap-around
                  ctrl.setStep(5);
                  ctrl.nextStep();
                  const afterNextWrap = stage.getAttribute('data-model3d-active-step');
                  ctrl.prevStep();
                  const afterPrevWrap = stage.getAttribute('data-model3d-active-step');

                  // Adversarial NaN / Infinity inputs + avoiding '-0.0'
                  ctrl.rotateBy(NaN, Infinity);
                  ctrl.zoomBy(NaN);
                  ctrl.setStep(NaN);
                  ctrl.setStep(999);
                  const stepMaxClamped = stage.getAttribute('data-model3d-active-step');
                  ctrl.setStep(-10);
                  const stepMinClamped = stage.getAttribute('data-model3d-active-step');
                  // Force yaw to exact 0 to verify no '-0.0'
                  ctrl.rotateBy(-ctrl.getState().yaw, 0);
                  const yawAtZero = stage.getAttribute('data-model3d-yaw');

                  // Compare WebGL1 vs Canvas2D hotspot coords on identical pose
                  ctrl.resetView();
                  const glPins = Array.from(stage.querySelectorAll('[data-hotspot-id]')).map(b => [b.style.left, b.style.top]);
                  const glCanvas = stage.querySelector('[data-model3d-canvas]');
                  const glW = glCanvas.width, glH = glCanvas.height;
                  const gl = glCanvas.getContext('webgl');
                  const glBuf = new Uint8Array(glW * glH * 4);
                  gl.readPixels(0, 0, glW, glH, gl.RGBA, gl.UNSIGNED_BYTE, glBuf);
                  ctrl.destroy();

                  const ctrl2 = window.ROCvA3D.mount(stage, { scene: 'w1', preferRenderer: 'canvas2d' });
                  const c2Pins = Array.from(stage.querySelectorAll('[data-hotspot-id]')).map(b => [b.style.left, b.style.top]);
                  const c2Canvas = stage.querySelector('[data-model3d-canvas]');
                  const c2Data = c2Canvas.getContext('2d').getImageData(0, 0, glW, glH).data;
                  // Compare sampled pixels (accounting for WebGL bottom-up row order)
                  let total = 0, matched = 0;
                  for (let y = 0; y < glH; y += 6) {
                    const glY = glH - 1 - y;
                    for (let x = 0; x < glW; x += 6) {
                      const gi = (glY * glW + x) * 4;
                      const ci = (y * glW + x) * 4;
                      const diff = Math.abs(glBuf[gi] - c2Data[ci]) + Math.abs(glBuf[gi+1] - c2Data[ci+1]) + Math.abs(glBuf[gi+2] - c2Data[ci+2]);
                      total++;
                      if (diff <= 36) matched++;
                    }
                  }
                  ctrl2.destroy();
                  return {
                    pinCountAfterDoubleMount,
                    h1Aria,
                    stepEventsCount: stepEvents.length,
                    firstEvent: stepEvents[0],
                    afterNextWrap,
                    afterPrevWrap,
                    stepMaxClamped,
                    stepMinClamped,
                    yawAtZero,
                    glPins,
                    c2Pins,
                    parityRatio: total > 0 ? matched / total : 0
                  };
                }"""
            )
            self.assertEqual(res["pinCountAfterDoubleMount"], 5)
            self.assertIn("Custom Stap 1", res["h1Aria"])
            self.assertGreaterEqual(res["stepEventsCount"], 3)
            self.assertEqual(res["firstEvent"]["clipId"], "n1-w1-3d-s5")
            self.assertEqual(res["afterNextWrap"], "1")
            self.assertEqual(res["afterPrevWrap"], "5")
            self.assertEqual(res["stepMaxClamped"], "5")
            self.assertEqual(res["stepMinClamped"], "1")
            self.assertEqual(res["yawAtZero"], "0.0")
            self.assertEqual(res["glPins"], res["c2Pins"], "WebGL1 and Canvas2D hotspot projections must match identically!")
            self.assertGreaterEqual(res["parityRatio"], 0.90, f"WebGL1 vs Canvas2D visual parity too low: {res['parityRatio']:.3f}")

            # Verify autoWireControls: false lets M11 bind its own toolbar buttons without duplicate firing
            yaw_unchanged = page.evaluate(
                """() => {
                  const stage = document.querySelector('#stage');
                  const c = window.ROCvA3D.mount(stage, { scene: 'w1', autoWireControls: false });
                  const y0 = stage.getAttribute('data-model3d-yaw');
                  document.querySelector('[data-model3d-rotate="right"]').click();
                  const y1 = stage.getAttribute('data-model3d-yaw');
                  c.destroy();
                  return y0 === y1;
                }"""
            )
            self.assertTrue(yaw_unchanged, "autoWireControls: false must not auto-bind external toolbar buttons")
            self._assert_clean_telemetry(cerr, perr, blocked)
        finally:
            context.close()

        # 2. Mobile 390x844 viewport zero overflow + all 5 hotspots clickable
        ctx_m, page_m, cerr_m, perr_m, blk_m = self._new_guarded_page(viewport={"width": 390, "height": 844})
        try:
            page_m.evaluate("() => { window.__ctrl = window.ROCvA3D.mount(document.querySelector('#stage'), { scene: 'w4' }); }")
            overflow = page_m.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            self.assertLessEqual(overflow, 0, f"Mobile 390x844 horizontal overflow: {overflow}px")
            e2e_helpers.assert_no_horizontal_overflow(page_m)
            e2e_helpers.assert_min_touch_targets(page_m)
            for s in range(1, 6):
                page_m.locator(f'#stage [data-hotspot-id="h{s}"]').click()
                self.assertEqual(page_m.get_attribute("#stage", "data-model3d-active-step"), str(s))
            page_m.evaluate("() => window.__ctrl.destroy()")
            self._assert_clean_telemetry(cerr_m, perr_m, blk_m)
        finally:
            ctx_m.close()


if __name__ == "__main__":
    unittest.main()
