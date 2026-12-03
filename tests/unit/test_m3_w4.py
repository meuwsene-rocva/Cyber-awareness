"""Unit & Playwright end-to-end tests for Milestone M3-W4 (Week 4: ransomware-netwerk).

Covers:
- Build & zero-CDN validation across games/n{1..4}-w4-ransomware-netwerk.html
- node --check on src/weeks/w4/engine.js and all extracted <script> blocks
- Curriculum, verified incidents, non-MCQ structure, strict N1 <=12-word sentence cap
- Genuine 4-level MBO differentiation (N1-N4)
- Live headless Chromium Playwright playthroughs for ALL 4 levels to >=80% certificate
- Exact organic 79% block vs 80% unlock boundary + Python FNV-1a checksum verification
- Mid-outbreak & post-certificate Opnieuw reset timer/rAF cancellation
- HiDPI <canvas> pointer hit-testing synced with keyboard node/link buttons
- Responsive 0px overflow, >=44px touch targets, zero hover-only clues, file://, ?embed=true,
  explanation drawer, prefers-reduced-motion zero-RAF stepped mode, and throwing localStorage.
"""

from __future__ import annotations

import functools
import hashlib
import http.server
import json
import re
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Tuple

from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
W4_DIR = REPO_ROOT / "src" / "weeks" / "w4"
GAMES_DIR = REPO_ROOT / "games"
SCRIPTS_DIR = REPO_ROOT / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_games  # noqa: E402

CANONICAL_FILES = {
    1: GAMES_DIR / "n1-w4-ransomware-netwerk.html",
    2: GAMES_DIR / "n2-w4-ransomware-netwerk.html",
    3: GAMES_DIR / "n3-w4-ransomware-netwerk.html",
    4: GAMES_DIR / "n4-w4-ransomware-netwerk.html",
}

FORBIDDEN_PURPLE_HEXES = (
    "#8b5cf6",
    "#a855f7",
    "#c026d3",
    "#d946ef",
    "#9333ea",
    "#7c3aed",
)


def compute_fnv1a_verify_code(level: int, week: int, score: int, name: str) -> str:
    """Normative Python reference implementation of ROCvA FNV-1a completion code."""
    normalized = re.sub(r"\s+", " ", name.strip().lower())
    payload = f"v1|N{level}|W{week}|{score}|{normalized}|ROCVA_CYBER_WESTPOORT_2026".encode("utf-8")
    h = 0x811C9DC5
    for b in payload:
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    folded = ((h >> 16) ^ (h & 0xFFFF)) & 0xFFFF
    return f"ROCVA-N{level}-W{week}-{score}-{folded:04X}"


class _ScriptExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.scripts: List[Tuple[str, str]] = []
        self._in_script = False
        self._script_id = ""
        self._buf: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, str | None]]) -> None:
        if tag.lower() == "script":
            self._in_script = True
            attr_map = dict(attrs)
            self._script_id = attr_map.get("id") or f"script_{len(self.scripts)}"
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self._in_script:
            self.scripts.append((self._script_id, "".join(self._buf)))
            self._in_script = False
            self._buf = []


class _QuietHTTPHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class _ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


_MODULE_PW = None
_MODULE_BROWSER: Browser | None = None
_MODULE_SERVER: _ThreadingHTTPServer | None = None
_MODULE_THREAD: threading.Thread | None = None
_MODULE_BASE_URL: str = ""


def setUpModule() -> None:
    global _MODULE_PW, _MODULE_BROWSER, _MODULE_SERVER, _MODULE_THREAD, _MODULE_BASE_URL
    handler = functools.partial(_QuietHTTPHandler, directory=str(GAMES_DIR))
    _MODULE_SERVER = _ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = _MODULE_SERVER.server_address[1]
    _MODULE_BASE_URL = f"http://127.0.0.1:{port}"
    _MODULE_THREAD = threading.Thread(target=_MODULE_SERVER.serve_forever, daemon=True)
    _MODULE_THREAD.start()

    _MODULE_PW = sync_playwright().start()
    _MODULE_BROWSER = _MODULE_PW.chromium.launch(headless=True)


def tearDownModule() -> None:
    global _MODULE_PW, _MODULE_BROWSER, _MODULE_SERVER, _MODULE_THREAD, _MODULE_BASE_URL
    if _MODULE_BROWSER is not None:
        _MODULE_BROWSER.close()
        _MODULE_BROWSER = None
    if _MODULE_PW is not None:
        _MODULE_PW.stop()
        _MODULE_PW = None
    if _MODULE_SERVER is not None:
        _MODULE_SERVER.shutdown()
        _MODULE_SERVER.server_close()
        _MODULE_SERVER = None
    _MODULE_THREAD = None
    _MODULE_BASE_URL = ""


class _PlaywrightHarness(unittest.TestCase):
    """Shared headless Chromium + loopback HTTP server with strict zero-CDN guard."""

    @classmethod
    def setUpClass(cls) -> None:
        if _MODULE_BROWSER is None or not _MODULE_BASE_URL:
            setUpModule()
        cls.browser = _MODULE_BROWSER
        cls.base_url = _MODULE_BASE_URL

    def new_guarded_context(
        self,
        *,
        viewport: Dict[str, int] | None = None,
        reduced_motion: str = "no-preference",
        device_scale_factor: float = 1.0,
        init_script: str | None = None,
    ) -> Tuple[BrowserContext, Page, List[str], List[str], List[str]]:
        assert self.browser is not None
        ctx = self.browser.new_context(
            viewport=viewport or {"width": 1366, "height": 768},
            reduced_motion=reduced_motion,
            device_scale_factor=device_scale_factor,
        )
        console_errors: List[str] = []
        page_errors: List[str] = []
        external_requests: List[str] = []

        def _guard_route(route) -> None:
            url = route.request.url
            if (
                url.startswith(self.base_url)
                or url.startswith("file://")
                or url.startswith("data:")
                or url.startswith("blob:")
            ):
                route.continue_()
            else:
                external_requests.append(url)
                route.abort()

        ctx.route("**/*", _guard_route)
        ctx.route_web_socket("**/*", lambda ws: external_requests.append(ws.url) or ws.close())

        if init_script:
            ctx.add_init_script(init_script)

        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        return ctx, page, console_errors, page_errors, external_requests

    def assert_clean_runtime(
        self,
        console_errors: List[str],
        page_errors: List[str],
        external_requests: List[str],
    ) -> None:
        self.assertEqual(console_errors, [], f"Console errors: {console_errors}")
        self.assertEqual(page_errors, [], f"Page errors: {page_errors}")
        self.assertEqual(external_requests, [], f"External requests blocked: {external_requests}")

    def game_url(self, level: int, query: str = "") -> str:
        return f"{self.base_url}/n{level}-w4-ransomware-netwerk.html{query}"

    def complete_phase_a(self, page: Page, level: int, extra_errors: int = 0) -> None:
        """Genuinely operate every Phase A workbench control for the given MBO level."""
        errors_left = extra_errors

        if level == 1:
            # 1. n1-wifi (already pre-selected)
            if errors_left > 0:
                page.locator('[data-wb-action="select-wifi-free"]').click()
                errors_left -= 1
            page.locator('[data-wb-action="select-wifi-publicroam"]').click()
            page.locator('[data-wb-apply]').click()

            # 2. n1-update
            page.locator('[data-hotspot-id="n1-update"]').click()
            while errors_left > 0:
                page.locator('[data-wb-action="defer"]').click()
                errors_left -= 1
            page.locator('[data-wb-action="patch-laptop-os"]').click()
            page.locator('[data-wb-apply]').click()

            # 3. n1-usb
            page.locator('[data-hotspot-id="n1-usb"]').click()
            page.locator('[data-wb-action="quarantine"]').click()
            page.locator('[data-wb-action="hand-in"]').click()

            # 4. n1-lock
            page.locator('[data-hotspot-id="n1-lock"]').click()
            page.locator('[data-wb-toggle="screen_lock"]').click()
            page.locator('[data-wb-toggle="no_save_pw"]').click()
            page.locator('[data-wb-action="privacy-100"]').click()
            page.locator('[data-wb-apply]').click()

        elif level == 2:
            # 1. n2-wifi
            page.locator('[data-hotspot-id="n2-wifi"]').click()
            page.locator('[data-wb-action="select-wifi-publicroam"]').click()
            page.locator('[data-wb-apply]').click()

            # 2. n2-updates (kassa-os, wifi-router, smart-bell)
            page.locator('[data-hotspot-id="n2-updates"]').click()
            while errors_left > 0:
                page.locator('[data-wb-action="defer"]').click()
                errors_left -= 1
            page.locator('[data-wb-action="patch-kassa-os"]').click()
            page.locator('[data-wb-action="patch-wifi-router"]').click()
            page.locator('[data-wb-action="patch-smart-bell"]').click()
            page.locator('[data-wb-apply]').click()

            # 3. n2-usb
            page.locator('[data-hotspot-id="n2-usb"]').click()
            page.locator('[data-wb-action="quarantine"]').click()
            page.locator('[data-wb-action="hand-in"]').click()

            # 4. n2-lock
            page.locator('[data-hotspot-id="n2-lock"]').click()
            page.locator('[data-wb-toggle="screen_lock"]').click()
            page.locator('[data-wb-toggle="no_save_pw"]').click()
            page.locator('[data-wb-action="privacy-100"]').click()
            page.locator('[data-wb-apply]').click()

            # 5. n2-backup
            page.locator('[data-hotspot-id="n2-backup"]').click()
            page.locator('[data-wb-toggle="three_copies"]').click()
            page.locator('[data-wb-toggle="two_media"]').click()
            page.locator('[data-wb-toggle="one_offline"]').click()
            page.locator('[data-wb-apply]').click()

        elif level == 3:
            # 1. n3-wifi (Publicroam + VPN)
            page.locator('[data-hotspot-id="n3-wifi"]').click()
            page.locator('[data-wb-action="select-wifi-publicroam"]').click()
            page.locator('[data-wb-toggle="vpn_on"]').click()
            page.locator('[data-wb-apply]').click()

            # 2. n3-privacy
            page.locator('[data-hotspot-id="n3-privacy"]').click()
            page.locator('[data-wb-toggle="screen_lock"]').click()
            page.locator('[data-wb-toggle="no_save_pw"]').click()
            page.locator('[data-wb-toggle="clean_desk"]').click()
            page.locator('[data-wb-action="privacy-100"]').click()
            page.locator('[data-wb-apply]').click()

            # 3. n3-usb
            page.locator('[data-hotspot-id="n3-usb"]').click()
            page.locator('[data-wb-action="quarantine"]').click()
            page.locator('[data-wb-action="hand-in"]').click()

            # 4. n3-byod (private_cloud_sync starts ON -> flip OFF!)
            page.locator('[data-hotspot-id="n3-byod"]').click()
            page.locator('[data-wb-toggle="work_profile"]').click()
            page.locator('[data-wb-toggle="auto_updates"]').click()
            page.locator('[data-wb-toggle="remote_wipe"]').click()
            page.locator('[data-wb-toggle="private_cloud_sync"]').click()
            page.locator('[data-wb-apply]').click()

            # 5. n3-backup (+ firmware patch)
            page.locator('[data-hotspot-id="n3-backup"]').click()
            page.locator('[data-wb-toggle="three_copies"]').click()
            page.locator('[data-wb-toggle="two_media"]').click()
            page.locator('[data-wb-toggle="one_offline"]').click()
            page.locator('[data-wb-toggle="firmware_patch"]').click()
            page.locator('[data-wb-apply]').click()

        elif level == 4:
            # 1. n4-receptie-lock
            page.locator('[data-hotspot-id="n4-receptie-lock"]').click()
            page.locator('[data-wb-toggle="screen_lock"]').click()
            page.locator('[data-wb-toggle="no_save_pw"]').click()
            page.locator('[data-wb-toggle="clean_desk"]').click()
            page.locator('[data-wb-action="privacy-100"]').click()
            page.locator('[data-wb-apply]').click()

            # 2. n4-patchkast (3 patches + SMBv1 disable)
            page.locator('[data-hotspot-id="n4-patchkast"]').click()
            page.locator('[data-wb-action="patch-srv-ms17"]').click()
            page.locator('[data-wb-action="patch-core-router"]').click()
            page.locator('[data-wb-action="patch-iot-deurbel"]').click()
            page.locator('[data-wb-toggle="smb_off"]').click()
            page.locator('[data-wb-apply]').click()

            # 3. n4-backup
            page.locator('[data-hotspot-id="n4-backup"]').click()
            page.locator('[data-wb-toggle="three_copies"]').click()
            page.locator('[data-wb-toggle="two_media"]').click()
            page.locator('[data-wb-toggle="one_offline"]').click()
            page.locator('[data-wb-apply]').click()

            # 4. n4-usb
            page.locator('[data-hotspot-id="n4-usb"]').click()
            page.locator('[data-wb-action="quarantine"]').click()
            page.locator('[data-wb-action="hand-in"]').click()

            # 5. n4-wifi-vpn
            page.locator('[data-hotspot-id="n4-wifi-vpn"]').click()
            page.locator('[data-wb-action="select-wifi-publicroam"]').click()
            page.locator('[data-wb-toggle="vpn_on"]').click()
            page.locator('[data-wb-apply]').click()

            # 6. n4-byod-policy
            page.locator('[data-hotspot-id="n4-byod-policy"]').click()
            page.locator('[data-wb-toggle="work_profile"]').click()
            page.locator('[data-wb-toggle="auto_updates"]').click()
            page.locator('[data-wb-toggle="remote_wipe"]').click()
            page.locator('[data-wb-toggle="private_cloud_sync"]').click()
            page.locator('[data-wb-apply]').click()

    def canvas_metrics(self, page: Page) -> Dict[str, object]:
        return page.evaluate(
            """() => {
                const c = document.querySelector('canvas[data-w4-network-canvas]');
                if (!c) return null;
                const ctx = c.getContext('2d');
                const img = ctx.getImageData(0, 0, c.width, c.height).data;
                const colors = new Set();
                let hash = 2166136261;
                for (let i = 0; i < img.length; i += 4 * 17) {
                    const r = img[i], g = img[i + 1], b = img[i + 2], a = img[i + 3];
                    if (a > 0) {
                        colors.add((r >> 4) + ',' + (g >> 4) + ',' + (b >> 4));
                    }
                    hash ^= (r ^ (g << 1) ^ (b << 2));
                    hash = Math.imul(hash, 16777619) >>> 0;
                }
                return { width: c.width, height: c.height, distinctColors: colors.size, digest: hash };
            }"""
        )

    def click_canvas_logical(self, page: Page, lx: float, ly: float) -> None:
        canvas = page.locator('canvas[data-w4-network-canvas]')
        canvas.scroll_into_view_if_needed()
        box = canvas.bounding_box()
        assert box is not None
        px = (lx / 720.0) * box["width"]
        py = (ly / 400.0) * box["height"]
        canvas.click(position={"x": px, "y": py})


class TestM3W4StaticBuildAndCurriculum(unittest.TestCase):
    """Tests 1–5: Build pipeline, zero-CDN, JS syntax, N1 word-count cap, 4-level differentiation."""

    def test_01_build_week4_and_zero_cdn_check(self) -> None:
        # 1. Read-only validation against committed games/n{1..4}-w4-ransomware-netwerk.html
        proc_check = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "build_games.py"), "--weeks", "4", "--check-only", "--verbose"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_check.returncode, 0, f"build_games --check-only failed:\n{proc_check.stdout}\n{proc_check.stderr}")

        # 2. Isolated deterministic rebuild into temp dir & byte-for-byte SHA-256 identity check
        with tempfile.TemporaryDirectory(prefix="w4_det_build_") as tmpdir:
            tmp_out = Path(tmpdir)
            proc_build = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "build_games.py"),
                    "--weeks",
                    "4",
                    "--out-dir",
                    str(tmp_out),
                    "--check",
                    "--verbose",
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_build.returncode, 0, f"isolated build_games failed:\n{proc_build.stdout}\n{proc_build.stderr}")

            for level, path in CANONICAL_FILES.items():
                self.assertTrue(path.is_file(), f"Missing built game for N{level}: {path}")
                violations = build_games.validate_game_file(path)
                self.assertEqual(violations, [], f"Violations in {path.name}: {violations}")
                rebuilt = tmp_out / path.name
                self.assertTrue(rebuilt.is_file(), f"Missing isolated rebuilt game: {rebuilt}")
                committed_sha = hashlib.sha256(path.read_bytes()).hexdigest()
                rebuilt_sha = hashlib.sha256(rebuilt.read_bytes()).hexdigest()
                self.assertEqual(
                    committed_sha,
                    rebuilt_sha,
                    f"Committed {path.name} differs from fresh rebuild ({committed_sha} != {rebuilt_sha})",
                )

        style_text = (W4_DIR / "style.css").read_text(encoding="utf-8").lower()
        engine_text = (W4_DIR / "engine.js").read_text(encoding="utf-8").lower()
        for bad_hex in FORBIDDEN_PURPLE_HEXES:
            self.assertNotIn(bad_hex, style_text, f"Forbidden purple neon hex {bad_hex} in style.css")
            self.assertNotIn(bad_hex, engine_text, f"Forbidden purple neon hex {bad_hex} in engine.js")
        self.assertNotIn("@import", style_text)
        self.assertNotIn("</style", style_text)

    def test_02_node_check_engine_and_all_extracted_scripts(self) -> None:
        proc_engine = subprocess.run(
            ["node", "--check", str(W4_DIR / "engine.js")],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_engine.returncode, 0, f"node --check engine.js failed: {proc_engine.stderr}")

        with tempfile.TemporaryDirectory(prefix="w4_js_check_") as tmpdir:
            tmp_path = Path(tmpdir)
            for level, html_path in CANONICAL_FILES.items():
                parser = _ScriptExtractor()
                parser.feed(html_path.read_text(encoding="utf-8"))
                self.assertGreaterEqual(len(parser.scripts), 5, f"Expected >=5 scripts in N{level}")
                for idx, (sid, code) in enumerate(parser.scripts):
                    js_file = tmp_path / f"n{level}_{idx}_{sid}.js"
                    js_file.write_text(code, encoding="utf-8")
                    res = subprocess.run(
                        ["node", "--check", str(js_file)],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(
                        res.returncode,
                        0,
                        f"node --check failed for N{level} script {sid}: {res.stderr}",
                    )

    def test_03_manifest_curriculum_incidents_and_non_mcq_structure(self) -> None:
        manifest = json.loads((W4_DIR / "manifest.json").read_text(encoding="utf-8"))
        errs = build_games.validate_manifest(manifest, 4, require_canonical_slug=True)
        self.assertEqual(errs, [], f"Manifest schema errors: {errs}")
        self.assertEqual(manifest["week"], 4)
        self.assertEqual(manifest["slug"], "ransomware-netwerk")

        scenes = set()
        all_incident_ids = set()
        for lv_key in ("1", "2", "3", "4"):
            lv = manifest["levels"][lv_key]
            self.assertEqual(lv["passThreshold"], 80)
            scenes.add(lv["scaffolding"]["floorplanScene"])
            all_incident_ids.update(lv["incidentIds"])
            intro = lv["introHtml"]
            self.assertNotIn("<h1", intro.lower())
            self.assertNotIn('href="http', intro.lower())
            self.assertIn("nomoreransom.org", intro)
            self.assertIn("0900-8844", intro)
            self.assertIn("088-786 73 72", intro)
            self.assertIn("72 uur", intro)
            self.assertIn("112", intro)
            self.assertIn("ICT", intro)

        self.assertEqual(scenes, {"train", "shop", "desk", "office"})

        # Verify ALL incidentIds exist in src/shared/curriculum-data.js
        node_script = (
            "const c = require('./src/shared/curriculum-data.js');"
            f"const ids = {json.dumps(sorted(all_incident_ids))};"
            "const found = c.getIncidentsByIds(ids);"
            "console.log(JSON.stringify(ids.filter(id => !found.some(f => f.id === id))));"
        )
        missing = json.loads(
            subprocess.check_output(["node", "-e", node_script], cwd=str(REPO_ROOT), text=True)
        )
        self.assertEqual(missing, [], f"Unresolved incidentIds: {missing}")

        # Verify zero passive MCQ <input type="radio"> in source & compiled builds
        self.assertNotIn('type="radio"', (W4_DIR / "engine.js").read_text(encoding="utf-8"))
        for html_path in CANONICAL_FILES.values():
            html = html_path.read_text(encoding="utf-8")
            self.assertNotIn('type="radio"', html)

    def test_04_n1_sentence_length_cap_le_12_words(self) -> None:
        manifest = json.loads((W4_DIR / "manifest.json").read_text(encoding="utf-8"))
        n1 = manifest["levels"]["1"]

        skip_keys = {
            "id", "phase", "workbench", "kind", "floorplanScene", "taalniveau",
            "levelName", "ransomId", "accent", "from", "to", "status", "rogueSsid",
            "usbLabel", "sbb", "mboRaad", "burgerschap", "digComp", "incidentIds",
        }

        def walk_strings(obj: object, path: str = "n1") -> List[Tuple[str, str]]:
            items: List[Tuple[str, str]] = []
            if isinstance(obj, str):
                items.append((path, obj))
            elif isinstance(obj, list):
                for idx, val in enumerate(obj):
                    items.extend(walk_strings(val, f"{path}[{idx}]"))
            elif isinstance(obj, dict):
                for k, v in obj.items():
                    if k not in skip_keys:
                        items.extend(walk_strings(v, f"{path}.{k}"))
            return items

        violations: List[str] = []
        for path, raw in walk_strings(n1):
            plain = re.sub(r"<[^>]+>", " ", raw).replace("&amp;", "&")
            for sent in [s.strip() for s in re.split(r"(?<=[.!?])(?:\s+|$)", plain) if s.strip()]:
                words = [w for w in sent.split() if any(ch.isalnum() for ch in w)]
                if len(words) > 12:
                    violations.append(f"{path} ({len(words)}w): {sent}")

        self.assertEqual(violations, [], "N1 sentences exceeding 12 words:\n" + "\n".join(violations))

    def test_05_four_level_genuine_differentiation(self) -> None:
        manifest = json.loads((W4_DIR / "manifest.json").read_text(encoding="utf-8"))
        lv1, lv2, lv3, lv4 = [manifest["levels"][str(i)] for i in range(1, 5)]

        # Task counts strictly differentiate: 8 < 10 < 11 < 13
        counts = [len(lv["tasks"]) for lv in (lv1, lv2, lv3, lv4)]
        self.assertEqual(counts, [8, 10, 11, 13])

        # Scaffolding differentiation
        self.assertTrue(lv1["scaffolding"]["readAloud"])
        self.assertTrue(lv1["scaffolding"]["hintsEnabled"])
        self.assertEqual(lv1["scaffolding"]["maxHints"], 99)

        self.assertFalse(lv2["scaffolding"]["readAloud"])
        self.assertTrue(lv2["scaffolding"]["hintsEnabled"])
        self.assertEqual(lv2["scaffolding"]["maxHints"], 2)

        self.assertFalse(lv3["scaffolding"]["hintsEnabled"])
        self.assertEqual(lv3["scaffolding"]["maxHints"], 0)
        self.assertFalse(lv4["scaffolding"]["hintsEnabled"])
        self.assertEqual(lv4["scaffolding"]["maxHints"], 0)

        # Phase B network topology sizes strictly increase: 4 < 5 < 6 < 7
        node_counts = []
        for lv in (lv1, lv2, lv3, lv4):
            contain = next(t for t in lv["tasks"] if t.get("kind") == "containment")
            node_counts.append(len(contain["nodes"]))
        self.assertEqual(node_counts, [4, 5, 6, 7])

        # Level-specific mechanics presence
        n2_kinds = {t.get("kind") for t in lv2["tasks"] if t["phase"] == "B"}
        n3_kinds = {t.get("kind") for t in lv3["tasks"] if t["phase"] == "B"}
        n4_kinds = {t.get("kind") for t in lv4["tasks"] if t["phase"] == "B"}
        self.assertIn("no_more_ransom", n2_kinds)
        self.assertIn("out_of_band_comms", n3_kinds)
        self.assertIn("avg_ap_72h", n4_kinds)
        n4_contain = next(t for t in lv4["tasks"] if t.get("kind") == "containment")
        self.assertTrue(n4_contain["requireVlanTrunkCut"])
        self.assertTrue(any(l["isVlanTrunk"] for l in n4_contain["links"]))


class TestM3W4PlaywrightEndToEndPlaythrough(_PlaywrightHarness):
    """Tests 6–9: Real interactive browser playthroughs across N1–N4 to ROCvA Certificate."""

    def test_06_n1_full_playthrough_to_certificate_and_code(self) -> None:
        ctx, page, c_err, p_err, ext = self.new_guarded_context()
        try:
            page.goto(self.game_url(1), wait_until="load")
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 8")
            self.assertTrue(page.locator("[data-btn-read-aloud]").is_visible())
            self.assertTrue(page.locator("[data-btn-hint]").first.is_visible())

            # Test hint button reveals tip
            page.locator("[data-btn-hint]").first.click()
            self.assertTrue(page.locator(".w4-hint-box").is_visible())

            # Complete Phase A with 1 deliberate unsafe action (errorCount=1 -> 95%)
            self.complete_phase_a(page, 1, extra_errors=1)
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "1")
            self.assertTrue(page.locator("[data-btn-start-phase-b]").is_visible())

            # Enter Phase B
            page.locator("[data-btn-start-phase-b]").click()
            m_before = self.canvas_metrics(page)
            self.assertIsNotNone(m_before)
            self.assertGreaterEqual(m_before["distinctColors"], 3)

            # Isolate kassa-1 via direct <canvas> pointer click!
            self.click_canvas_logical(page, 135, 140)
            self.assertEqual(
                page.locator('[data-w4-containment-status]').get_attribute("data-contained"),
                "true",
            )
            self.assertEqual(
                page.locator('[data-node-id="kassa-1"]').get_attribute("data-node-status"),
                "isolated",
            )

            # Complete N1 Crisis Desk stations
            page.locator('[data-crisis-action="take-screenshot"]').click()
            page.locator('[data-crisis-action="refuse-ransom"]').click()

            m_pre_restore = self.canvas_metrics(page)
            page.locator('[data-crisis-toggle="nmr_checked"]').click()
            page.locator('[data-crisis-toggle="seal_verified"]').click()
            page.locator('[data-crisis-action="restore-backup"]').click()

            # Verify canvas visibly transitioned isolated node to restored!
            m_post_restore = self.canvas_metrics(page)
            self.assertNotEqual(m_pre_restore["digest"], m_post_restore["digest"])
            self.assertEqual(
                page.locator('[data-node-id="kassa-1"]').get_attribute("data-node-status"),
                "restored",
            )

            # Verify 95% score & certificate unlocked
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "95%")
            self.assertFalse(page.locator("[data-certificate-panel]").is_hidden())

            # Empty name validation must block submission
            page.locator("[data-generate-cert-btn]").click()
            self.assertEqual(
                page.locator("[data-student-name-input]").get_attribute("aria-invalid"),
                "true",
            )

            # Valid name generates deterministic FNV-1a code + valid XML SVG
            student_name = "Samira El-Idrissi"
            page.locator("[data-student-name-input]").fill(student_name)
            page.locator("[data-generate-cert-btn]").click()
            code = page.locator("[data-verify-code-output]").inner_text().strip()
            expected = compute_fnv1a_verify_code(1, 4, 95, student_name)
            self.assertEqual(code, expected)

            svg_xml = page.locator("[data-cert-preview] svg").evaluate("el => el.outerHTML")
            ET.fromstring(svg_xml)

            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()

    def test_07_n2_full_playthrough_shop_mediamarkt_no_more_ransom(self) -> None:
        ctx, page, c_err, p_err, ext = self.new_guarded_context()
        try:
            page.goto(self.game_url(2), wait_until="load")
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 10")
            self.assertEqual(page.locator("[data-btn-read-aloud]").count(), 0)

            self.complete_phase_a(page, 2)
            page.locator("[data-btn-start-phase-b]").click()

            # Isolate Kassa 1 (MediaMarkt 2021)
            page.locator('[data-node-id="kassa-1"]').click()
            self.assertEqual(
                page.locator('[data-w4-containment-status]').get_attribute("data-contained"),
                "true",
            )

            page.locator('[data-crisis-action="take-screenshot"]').click()
            page.locator('[data-crisis-action="refuse-ransom"]').click()
            page.locator('[data-crisis-action="check-nmr"]').click()
            page.locator('[data-crisis-toggle="seal_verified"]').click()
            page.locator('[data-crisis-action="restore-backup"]').click()

            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "100%")
            student = "Daan Vermeer"
            page.locator("[data-student-name-input]").fill(student)
            page.locator("[data-generate-cert-btn]").click()
            self.assertEqual(
                page.locator("[data-verify-code-output]").inner_text().strip(),
                compute_fnv1a_verify_code(2, 4, 100, student),
            )
            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()

    def test_08_n3_full_playthrough_desk_byod_vpn_tue_comms(self) -> None:
        ctx, page, c_err, p_err, ext = self.new_guarded_context()
        try:
            page.goto(self.game_url(3), wait_until="load")
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 11")
            self.assertEqual(page.locator("[data-btn-hint]").count(), 0)

            self.complete_phase_a(page, 3)
            page.locator("[data-btn-start-phase-b]").click()

            # Isolate BYOD laptop
            page.locator('[data-node-id="byod"]').click()
            self.assertEqual(
                page.locator('[data-w4-containment-status]').get_attribute("data-contained"),
                "true",
            )

            page.locator('[data-crisis-action="take-screenshot"]').click()
            page.locator('[data-crisis-action="refuse-ransom"]').click()
            # TU/e 2025 Out-of-Band Signal/WhatsApp
            page.locator('[data-crisis-toggle="signal_channel"]').click()
            page.locator('[data-crisis-action="send-oob"]').click()
            page.locator('[data-crisis-action="check-nmr"]').click()
            page.locator('[data-crisis-toggle="seal_verified"]').click()
            page.locator('[data-crisis-action="restore-backup"]').click()

            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "100%")
            student = "Youssef Bakker"
            page.locator("[data-student-name-input]").fill(student)
            page.locator("[data-generate-cert-btn]").click()
            self.assertEqual(
                page.locator("[data-verify-code-output]").inner_text().strip(),
                compute_fnv1a_verify_code(3, 4, 100, student),
            )
            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()

    def test_09_n4_full_playthrough_office_soc_vlan_and_avg_72h(self) -> None:
        ctx, page, c_err, p_err, ext = self.new_guarded_context()
        try:
            page.goto(self.game_url(4), wait_until="load")
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 13")
            self.assertEqual(page.locator("[data-btn-hint]").count(), 0)

            self.complete_phase_a(page, 4)
            page.locator("[data-btn-start-phase-b]").click()

            # N4 SOC VLAN Segmentation requirement: isolating endpoint alone does NOT complete
            # until at least one VLAN trunk firewall gate is severed!
            page.locator('[data-node-id="v10-kassa"]').click()
            self.assertEqual(
                page.locator('[data-w4-containment-status]').get_attribute("data-contained"),
                "false",
            )
            # Now sever inter-VLAN trunk l2 (VLAN 10 <-> Core Switch)
            page.locator('[data-link-id="l2"]').click()
            self.assertEqual(
                page.locator('[data-w4-containment-status]').get_attribute("data-contained"),
                "true",
            )

            page.locator('[data-crisis-action="take-screenshot"]').click()
            page.locator('[data-crisis-action="refuse-ransom"]').click()
            # TU/e Out-of-Band + non-shaming meldcultuur coaching
            page.locator('[data-crisis-toggle="signal_channel"]').click()
            page.locator('[data-crisis-toggle="non_shaming_coach"]').click()
            page.locator('[data-crisis-action="send-oob"]').click()
            page.locator('[data-crisis-action="check-nmr"]').click()
            # AVG 72-uur AP trigger
            page.locator('[data-crisis-toggle="ap_personal_data"]').click()
            page.locator('[data-crisis-toggle="ap_clock_72h"]').click()
            page.locator('[data-crisis-action="submit-ap"]').click()
            # Air-gapped 3-2-1 restore
            page.locator('[data-crisis-toggle="seal_verified"]').click()
            page.locator('[data-crisis-action="restore-backup"]').click()

            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "100%")
            student = "Lotte van Dijk"
            page.locator("[data-student-name-input]").fill(student)
            page.locator("[data-generate-cert-btn]").click()
            self.assertEqual(
                page.locator("[data-verify-code-output]").inner_text().strip(),
                compute_fnv1a_verify_code(4, 4, 100, student),
            )
            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()


class TestM3W4BoundariesCanvasSyncAndReset(_PlaywrightHarness):
    """Tests 10–12: Exact 79% vs 80% certificate gate, Opnieuw timer cancel, HiDPI canvas sync."""

    def test_10_certificate_79_blocked_vs_80_unlocked_organic_and_boundary(self) -> None:
        # Part A: Organic 79% on N2 (1 error = -5%, 2 compromised clean nodes = -16% -> 79% BLOCKED!)
        ctx, page, c_err, p_err, ext = self.new_guarded_context(reduced_motion="reduce")
        try:
            page.goto(self.game_url(2), wait_until="load")
            self.complete_phase_a(page, 2, extra_errors=1)
            page.locator("[data-btn-start-phase-b]").click()

            # Protect kantoor via l3 cut, then tick 6x so switch + kassa-2 compromise (2 clean nodes -> -16%)
            page.locator('[data-link-id="l3"]').click()
            for _ in range(6):
                if page.locator('[data-btn-next-tick]').count() > 0:
                    page.locator('[data-btn-next-tick]').click()
            # Finish containment by isolating kassa-1
            if page.locator('[data-w4-containment-status]').get_attribute("data-contained") != "true":
                page.locator('[data-node-id="kassa-1"]').click()

            page.locator('[data-crisis-action="take-screenshot"]').click()
            page.locator('[data-crisis-action="refuse-ransom"]').click()
            page.locator('[data-crisis-action="check-nmr"]').click()
            page.locator('[data-crisis-toggle="seal_verified"]').click()
            page.locator('[data-crisis-action="restore-backup"]').click()

            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "79%")
            self.assertFalse(page.locator("[data-certificate-panel]").is_hidden())
            self.assertEqual(page.locator("[data-certificate-panel]").get_attribute("data-passed"), "false")
            self.assertEqual(page.locator("[data-generate-cert-btn]").count(), 0)
            self.assertTrue(page.locator("[data-btn-retry]").is_visible())

            # Part B: Click Opnieuw proberen and finish organically at EXACT 80% (4 errors = -20%, 0 compromised)
            page.locator("[data-btn-retry]").click()
            self.assertTrue(page.locator("[data-certificate-panel]").is_hidden())
            self.complete_phase_a(page, 2, extra_errors=4)
            page.locator("[data-btn-start-phase-b]").click()
            page.locator('[data-node-id="kassa-1"]').click()
            page.locator('[data-crisis-action="take-screenshot"]').click()
            page.locator('[data-crisis-action="refuse-ransom"]').click()
            page.locator('[data-crisis-action="check-nmr"]').click()
            page.locator('[data-crisis-toggle="seal_verified"]').click()
            page.locator('[data-crisis-action="restore-backup"]').click()

            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "80%")
            self.assertEqual(page.locator("[data-certificate-panel]").get_attribute("data-passed"), "true")
            self.assertTrue(page.locator("[data-generate-cert-btn]").is_visible())
            student = "Mila de Vries"
            page.locator("[data-student-name-input]").fill(student)
            page.locator("[data-generate-cert-btn]").click()
            self.assertEqual(
                page.locator("[data-verify-code-output]").inner_text().strip(),
                compute_fnv1a_verify_code(2, 4, 80, student),
            )
            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()

    def test_11_opnieuw_reset_mid_outbreak_and_post_certificate_cancels_all_timers(self) -> None:
        instrument_js = """
            window.__timerTracker = {
                activeRafs: new Set(),
                activeTimeouts: new Set(),
                activeIntervals: new Set(),
                rafScheduled: 0
            };
            const origRAF = window.requestAnimationFrame.bind(window);
            const origCAF = window.cancelAnimationFrame.bind(window);
            window.requestAnimationFrame = function(cb) {
                window.__timerTracker.rafScheduled += 1;
                let id;
                id = origRAF(function(ts) {
                    window.__timerTracker.activeRafs.delete(id);
                    cb(ts);
                });
                window.__timerTracker.activeRafs.add(id);
                return id;
            };
            window.cancelAnimationFrame = function(id) {
                window.__timerTracker.activeRafs.delete(id);
                return origCAF(id);
            };
            const origSetTimeout = window.setTimeout.bind(window);
            const origClearTimeout = window.clearTimeout.bind(window);
            window.setTimeout = function(cb, ms, ...args) {
                let id;
                id = origSetTimeout(function() {
                    window.__timerTracker.activeTimeouts.delete(id);
                    if (typeof cb === 'function') cb(...args);
                }, ms);
                window.__timerTracker.activeTimeouts.add(id);
                return id;
            };
            window.clearTimeout = function(id) {
                window.__timerTracker.activeTimeouts.delete(id);
                return origClearTimeout(id);
            };
            const origSetInterval = window.setInterval.bind(window);
            const origClearInterval = window.clearInterval.bind(window);
            window.setInterval = function(cb, ms, ...args) {
                const id = origSetInterval(cb, ms, ...args);
                window.__timerTracker.activeIntervals.add(id);
                return id;
            };
            window.clearInterval = function(id) {
                window.__timerTracker.activeIntervals.delete(id);
                return origClearInterval(id);
            };
        """
        ctx, page, c_err, p_err, ext = self.new_guarded_context(init_script=instrument_js)
        try:
            page.goto(self.game_url(1), wait_until="load")
            # Fix 1 hotspot and trigger 1 error, then switch to Phase B mid-outbreak
            page.locator('[data-wb-action="select-wifi-free"]').click()
            page.locator('[data-wb-action="select-wifi-publicroam"]').click()
            page.locator('[data-wb-apply]').click()
            page.locator('[data-phase-tab="B"]').click()
            page.wait_for_timeout(120)

            mid_stats = page.evaluate(
                "() => ({ rafScheduled: window.__timerTracker.rafScheduled, activeRafs: window.__timerTracker.activeRafs.size })"
            )
            self.assertGreater(mid_stats["rafScheduled"], 0, "Expected live outbreak RAF loop active")

            # Click Opnieuw mid-outbreak
            page.locator("[data-btn-reset]").click()
            page.wait_for_timeout(120)
            after_mid_reset = page.evaluate(
                "() => ({ activeRafs: window.__timerTracker.activeRafs.size, activeIntervals: window.__timerTracker.activeIntervals.size })"
            )
            self.assertEqual(after_mid_reset["activeRafs"], 0)
            self.assertEqual(after_mid_reset["activeIntervals"], 0)
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 8")
            self.assertEqual(page.locator('[data-hotspot-status="fixed"]').count(), 0)

            # Now complete game to unlock certificate (starts shield celebration RAF), then click Opnieuw
            self.complete_phase_a(page, 1)
            page.locator("[data-btn-start-phase-b]").click()
            page.locator('[data-node-id="kassa-1"]').click()
            page.locator('[data-crisis-action="take-screenshot"]').click()
            page.locator('[data-crisis-action="refuse-ransom"]').click()
            page.locator('[data-crisis-toggle="nmr_checked"]').click()
            page.locator('[data-crisis-toggle="seal_verified"]').click()
            page.locator('[data-crisis-action="restore-backup"]').click()
            self.assertFalse(page.locator("[data-certificate-panel]").is_hidden())

            page.locator("[data-btn-reset]").click()
            page.wait_for_timeout(120)
            after_cert_reset = page.evaluate(
                "() => ({ activeRafs: window.__timerTracker.activeRafs.size, certHidden: document.querySelector('[data-certificate-panel]').hidden, certHtmlLen: document.querySelector('[data-certificate-panel]').innerHTML.trim().length })"
            )
            self.assertEqual(after_cert_reset["activeRafs"], 0)
            self.assertTrue(after_cert_reset["certHidden"])
            self.assertEqual(after_cert_reset["certHtmlLen"], 0)
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 8")
            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()

    def test_12_hidpi_canvas_pointer_hit_sync_with_keyboard_buttons(self) -> None:
        ctx, page, c_err, p_err, ext = self.new_guarded_context(
            viewport={"width": 1366, "height": 768},
            device_scale_factor=2.0,
            reduced_motion="reduce",
        )
        try:
            page.goto(self.game_url(1), wait_until="load")
            page.locator('[data-phase-tab="B"]').click()

            m0 = self.canvas_metrics(page)
            self.assertEqual(m0["width"], 1440)
            self.assertEqual(m0["height"], 800)

            # Direct pointer click on kassa-1 logical (135, 140) on HiDPI canvas
            self.click_canvas_logical(page, 135, 140)
            kassa_btn = page.locator('[data-node-id="kassa-1"]')
            self.assertEqual(kassa_btn.get_attribute("aria-pressed"), "true")
            self.assertEqual(kassa_btn.get_attribute("data-node-status"), "isolated")

            m1 = self.canvas_metrics(page)
            self.assertNotEqual(m0["digest"], m1["digest"])

            # Click synchronized keyboard link button l2 -> must update canvas pixels too
            page.locator('[data-link-id="l2"]').click()
            self.assertEqual(page.locator('[data-link-id="l2"]').get_attribute("data-link-cut"), "true")
            m2 = self.canvas_metrics(page)
            self.assertNotEqual(m1["digest"], m2["digest"])

            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()


class TestM3W4AccessibilityResponsiveEmbedAndResilience(_PlaywrightHarness):
    """Tests 13–16: Responsive/44px/file://, ?embed=true & drawer, reduced-motion, SecurityError localStorage."""

    def test_13_responsive_zero_overflow_44px_touch_targets_zero_hover_only_all_levels(self) -> None:
        viewports = [
            {"width": 1366, "height": 768},
            {"width": 768, "height": 1024},
            {"width": 390, "height": 844},
        ]
        for level in (1, 2, 3, 4):
            # Also verify offline file:// launch cleanly on each level
            ctx_f, page_f, c_err_f, p_err_f, ext_f = self.new_guarded_context()
            try:
                page_f.goto(CANONICAL_FILES[level].resolve().as_uri(), wait_until="load")
                self.assertEqual(page_f.locator("h1").count(), 1)
                self.assertTrue(page_f.locator("[data-w4-floorplan]").is_visible())
                self.assert_clean_runtime(c_err_f, p_err_f, ext_f)
            finally:
                ctx_f.close()

            for vp in viewports:
                ctx, page, c_err, p_err, ext = self.new_guarded_context(viewport=vp, reduced_motion="reduce")
                try:
                    page.goto(self.game_url(level), wait_until="load")
                    for phase in ("A", "B"):
                        if phase == "B":
                            page.locator('[data-phase-tab="B"]').click()
                        audit = page.evaluate(
                            """() => {
                                const overflow = document.documentElement.scrollWidth - window.innerWidth;
                                const smallTargets = [];
                                const titleClues = [];
                                const sel = 'button, input, [role="button"], [role="switch"], [role="tab"]';
                                document.querySelectorAll(sel).forEach(el => {
                                    const style = window.getComputedStyle(el);
                                    if (style.display === 'none' || style.visibility === 'hidden') return;
                                    const r = el.getBoundingClientRect();
                                    if (r.width === 0 && r.height === 0) return;
                                    if (r.width < 43.5 || r.height < 43.5) {
                                        smallTargets.push({
                                            tag: el.tagName,
                                            cls: el.className,
                                            text: (el.textContent || '').trim().slice(0, 30),
                                            w: Math.round(r.width * 10) / 10,
                                            h: Math.round(r.height * 10) / 10
                                        });
                                    }
                                    if (el.hasAttribute('title')) {
                                        titleClues.push(el.getAttribute('title'));
                                    }
                                });
                                const hoverOnlyReveals = [];
                                const weekSheet = document.getElementById('rocva-week-styles');
                                if (weekSheet && weekSheet.sheet) {
                                    Array.from(weekSheet.sheet.cssRules || []).forEach(rule => {
                                        if (!rule.selectorText || !rule.selectorText.includes(':hover')) return;
                                        const st = rule.style;
                                        if (st && (st.display || st.visibility || st.opacity || st.content)) {
                                            hoverOnlyReveals.push(rule.selectorText);
                                        }
                                    });
                                }
                                return { overflow, smallTargets, titleClues, hoverOnlyReveals };
                            }"""
                        )
                        self.assertLessEqual(
                            audit["overflow"],
                            0,
                            f"Horizontal overflow on N{level} Phase {phase} @ {vp}: {audit['overflow']}px",
                        )
                        self.assertEqual(
                            audit["smallTargets"],
                            [],
                            f"Touch targets <44px on N{level} Phase {phase} @ {vp}: {audit['smallTargets']}",
                        )
                        self.assertEqual(
                            audit["titleClues"],
                            [],
                            f"Found title-only clues on N{level} Phase {phase}: {audit['titleClues']}",
                        )
                        self.assertEqual(
                            audit["hoverOnlyReveals"],
                            [],
                            f"Found :hover-only reveal rules in week style on N{level}: {audit['hoverOnlyReveals']}",
                        )
                    self.assert_clean_runtime(c_err, p_err, ext)
                finally:
                    ctx.close()

    def test_14_embed_mode_and_explanation_drawer_all_levels(self) -> None:
        for level in (1, 2, 3, 4):
            ctx, page, c_err, p_err, ext = self.new_guarded_context(viewport={"width": 1024, "height": 768})
            try:
                page.goto(self.game_url(level, "?embed=true"), wait_until="load")
                self.assertEqual(page.evaluate("() => document.documentElement.dataset.embed"), "true")
                self.assertEqual(
                    page.locator(".game-header").evaluate("el => getComputedStyle(el).display"),
                    "none",
                )
                self.assertEqual(
                    page.locator(".game-footer").evaluate("el => getComputedStyle(el).display"),
                    "none",
                )
                self.assertTrue(page.locator("h1").is_visible())
                self.assertLessEqual(
                    page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth"),
                    0,
                )

                toggle = page.locator("[data-explanation-toggle]")
                self.assertEqual(toggle.get_attribute("aria-expanded"), "false")
                toggle.click()
                self.assertEqual(toggle.get_attribute("aria-expanded"), "true")

                drawer_text = page.locator("[data-explanation-drawer]").inner_text()
                for required_term in (
                    "nomoreransom.org",
                    "0900-8844",
                    "088-786 73 72",
                    "112",
                    "72 uur",
                    "Publicroam",
                ):
                    self.assertIn(
                        required_term.lower(),
                        drawer_text.lower(),
                        f"Missing '{required_term}' in N{level} explanation drawer",
                    )
                self.assertGreaterEqual(
                    page.locator("[data-explanation-drawer] .incident-dossier").count(),
                    4,
                    f"Expected >=4 hydrated real-world incident dossiers in N{level}",
                )
                self.assert_clean_runtime(c_err, p_err, ext)
            finally:
                ctx.close()

    def test_15_prefers_reduced_motion_stepped_mode_zero_raf(self) -> None:
        raf_spy = """
            window.__rafCount = 0;
            const _origRaf = window.requestAnimationFrame.bind(window);
            window.requestAnimationFrame = function(cb) {
                window.__rafCount += 1;
                return _origRaf(cb);
            };
        """
        ctx, page, c_err, p_err, ext = self.new_guarded_context(
            reduced_motion="reduce",
            init_script=raf_spy,
        )
        try:
            page.goto(self.game_url(2), wait_until="load")
            page.locator('[data-phase-tab="B"]').click()
            page.wait_for_timeout(150)

            self.assertEqual(
                page.evaluate("() => window.__rafCount"),
                0,
                "Expected 0 requestAnimationFrame calls in prefers-reduced-motion stepped mode",
            )
            self.assertEqual(
                page.locator("[data-btn-step-mode]").get_attribute("aria-pressed"),
                "true",
            )
            self.assertTrue(page.locator("[data-btn-next-tick]").is_visible())

            m_before = self.canvas_metrics(page)
            self.assertGreaterEqual(m_before["distinctColors"], 3)

            page.locator("[data-btn-next-tick]").click()
            m_after = self.canvas_metrics(page)
            self.assertNotEqual(m_before["digest"], m_after["digest"])
            self.assertEqual(page.evaluate("() => window.__rafCount"), 0)

            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()

    def test_16_security_error_throwing_localstorage_graceful_fallback(self) -> None:
        throw_storage_js = """
            Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() {
                    throw new DOMException('Storage blocked by sandboxed iframe', 'SecurityError');
                }
            });
        """
        ctx, page, c_err, p_err, ext = self.new_guarded_context(init_script=throw_storage_js)
        try:
            page.goto(self.game_url(1), wait_until="load")
            # Exercise mute toggle, reset, full playthrough, and certificate generation
            page.locator("[data-btn-mute]").click()
            self.assertEqual(page.locator("[data-btn-mute]").get_attribute("aria-pressed"), "true")

            self.complete_phase_a(page, 1)
            page.locator("[data-btn-start-phase-b]").click()
            page.locator('[data-node-id="kassa-1"]').click()
            page.locator('[data-crisis-action="take-screenshot"]').click()
            page.locator('[data-crisis-action="refuse-ransom"]').click()
            page.locator('[data-crisis-toggle="nmr_checked"]').click()
            page.locator('[data-crisis-toggle="seal_verified"]').click()
            page.locator('[data-crisis-action="restore-backup"]').click()

            student = "Koen Janssen"
            page.locator("[data-student-name-input]").fill(student)
            page.locator("[data-generate-cert-btn]").click()
            self.assertEqual(
                page.locator("[data-verify-code-output]").inner_text().strip(),
                compute_fnv1a_verify_code(1, 4, 100, student),
            )

            page.locator("[data-btn-reset]").click()
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()


def _wcag_contrast_ratio(rgb1: Tuple[int, int, int], rgb2: Tuple[int, int, int]) -> float:
    def _rel_lum(rgb: Tuple[int, int, int]) -> float:
        out = []
        for ch in rgb:
            c = ch / 255.0
            out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]

    l1 = _rel_lum(rgb1)
    l2 = _rel_lum(rgb2)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.strip().lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _rects_overlap(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


class TestM3W4Iteration2Regressions(_PlaywrightHarness):
    """Tests 17–21: Regression coverage for all Iteration 1 & Iteration 2 Reviewer & Challenger findings."""

    def test_17_canvas_geometry_typography_and_wcag_contrast_all_levels(self) -> None:
        manifest = json.loads((W4_DIR / "manifest.json").read_text(encoding="utf-8"))
        node_w, node_h = 128.0, 64.0
        half_w, half_h = node_w / 2.0, node_h / 2.0
        # Composited zone fill: rgba(41,38,36,0.72) over #1B1918 (27,25,24) -> (37, 34, 33)
        zone_bg_rgb = (37, 34, 33)

        for lv_key in ("1", "2", "3", "4"):
            lv = manifest["levels"][lv_key]
            contain = next(t for t in lv["tasks"] if t.get("kind") == "containment")
            zones = contain["zones"]
            nodes = contain["nodes"]
            links = contain["links"]

            # 1. Zone contrast (>=4.5:1 AA), bounds, telemetry clearance, and 0 zone-to-zone overlap
            zone_rects = []
            for z in zones:
                accent = z.get("accent", "#C9D1DA")
                self.assertNotEqual(accent.upper(), "#768394", f"Low-contrast #768394 zone accent in N{lv_key}")
                ratio = _wcag_contrast_ratio(_hex_to_rgb(accent), zone_bg_rgb)
                self.assertGreaterEqual(ratio, 4.5, f"N{lv_key} zone '{z['label']}' contrast {ratio:.2f}:1 < 4.5:1")
                self.assertGreaterEqual(z["x"], 10)
                self.assertGreaterEqual(z["y"], 24, f"N{lv_key} zone '{z['label']}' too close to top telemetry bar")
                self.assertLessEqual(z["x"] + z["w"], 712)
                self.assertLessEqual(z["y"] + z["h"], 394)
                zone_rects.append((z["x"], z["y"], z["x"] + z["w"], z["y"] + z["h"], z["label"]))

            for i in range(len(zone_rects)):
                for j in range(i + 1, len(zone_rects)):
                    self.assertFalse(
                        _rects_overlap(zone_rects[i][:4], zone_rects[j][:4]),
                        f"N{lv_key} overlapping zones: '{zone_rects[i][4]}' vs '{zone_rects[j][4]}'",
                    )

            # 2. Nodes inside zones with >=24px header clearance, >=6px inner margin, and 0 node-to-node overlap
            node_map = {n["id"]: n for n in nodes}
            node_rects = []
            for n in nodes:
                n_rect = (n["x"] - half_w, n["y"] - half_h, n["x"] + half_w, n["y"] + half_h)
                node_rects.append((n_rect, n["id"]))
                self.assertGreaterEqual(n_rect[0], 8)
                self.assertLessEqual(n_rect[2], 712)
                self.assertGreaterEqual(n_rect[1], 24)
                self.assertLessEqual(n_rect[3], 392)

                owner = None
                for z in zones:
                    if z["x"] <= n["x"] <= z["x"] + z["w"] and z["y"] <= n["y"] <= z["y"] + z["h"]:
                        owner = z
                        break
                self.assertIsNotNone(owner, f"N{lv_key} node '{n['id']}' is not placed inside any zone")
                assert owner is not None
                self.assertGreaterEqual(
                    n_rect[1],
                    owner["y"] + 24,
                    f"N{lv_key} node '{n['id']}' top {n_rect[1]} clips zone header '{owner['label']}' (y={owner['y']})",
                )
                self.assertGreaterEqual(n_rect[0], owner["x"] + 6, f"N{lv_key} node '{n['id']}' clips left zone edge")
                self.assertLessEqual(n_rect[2], owner["x"] + owner["w"] - 6, f"N{lv_key} node '{n['id']}' clips right zone edge")
                self.assertLessEqual(n_rect[3], owner["y"] + owner["h"] - 6, f"N{lv_key} node '{n['id']}' clips bottom zone edge")

            for i in range(len(node_rects)):
                for j in range(i + 1, len(node_rects)):
                    self.assertFalse(
                        _rects_overlap(node_rects[i][0], node_rects[j][0]),
                        f"N{lv_key} overlapping nodes: '{node_rects[i][1]}' vs '{node_rects[j][1]}'",
                    )

            # 3. VLAN-trunk badges (76x22) must not overlap any node or another trunk badge
            trunk_rects = []
            for l in links:
                if not l.get("isVlanTrunk"):
                    continue
                a, b = node_map[l["from"]], node_map[l["to"]]
                mx, my = (a["x"] + b["x"]) / 2.0, (a["y"] + b["y"]) / 2.0
                b_rect = (mx - 38.0, my - 11.0, mx + 38.0, my + 11.0)
                for n_rect, nid in node_rects:
                    self.assertFalse(
                        _rects_overlap(b_rect, n_rect),
                        f"N{lv_key} VLAN trunk badge '{l['id']}' overlaps node '{nid}'",
                    )
                for prev_rect, prev_id in trunk_rects:
                    self.assertFalse(
                        _rects_overlap(b_rect, prev_rect),
                        f"N{lv_key} VLAN trunk badge '{l['id']}' overlaps badge '{prev_id}'",
                    )
                trunk_rects.append((b_rect, l["id"]))

        # 4. Live Chromium ctx.measureText check across N1-N4 + MiniScreen SVG solid pill contrast
        ctx, page, c_err, p_err, ext = self.new_guarded_context(reduced_motion="reduce")
        try:
            for level in (1, 2, 3, 4):
                page.goto(self.game_url(level), wait_until="load")
                page.locator('[data-phase-tab="B"]').click()
                contain = next(t for t in manifest["levels"][str(level)]["tasks"] if t.get("kind") == "containment")
                widths = page.evaluate(
                    """(nodes) => {
                        const c = document.querySelector('canvas[data-w4-network-canvas]');
                        const ctx = c.getContext('2d');
                        return nodes.map(n => {
                            ctx.font = '700 11px system-ui, -apple-system, sans-serif';
                            const labelW = ctx.measureText(n.label).width;
                            ctx.font = '500 9.5px system-ui, -apple-system, sans-serif';
                            const subW = ctx.measureText(n.sublabel || '').width;
                            return { id: n.id, label: n.label, labelW, subW };
                        });
                    }""",
                    contain["nodes"],
                )
                for item in widths:
                    self.assertLessEqual(
                        item["labelW"],
                        114.0,
                        f"N{level} node '{item['id']}' label '{item['label']}' measures {item['labelW']:.1f}px > 114px",
                    )
                    self.assertLessEqual(
                        item["subW"],
                        114.0,
                        f"N{level} node '{item['id']}' sublabel measures {item['subW']:.1f}px > 114px",
                    )

            # Verify MiniScreen SVG opaque high-contrast pill across all 5 slider stops (0%, 25%, 50%, 75%, 100%) on N4
            page.goto(self.game_url(4), wait_until="load")
            for pct in (0, 25, 50, 75, 100):
                page.locator('[data-wb-slider="privacy"]').fill(str(pct))
                pill_info = page.evaluate(
                    """() => {
                        const svg = document.querySelector('.w4-mini-visual svg');
                        const rects = Array.from(svg.querySelectorAll('rect'));
                        const pill = rects.find(r => r.getAttribute('x') === '24' && r.getAttribute('y') === '98');
                        const txt = Array.from(svg.querySelectorAll('text')).find(t => t.textContent.includes('Zichtbaar'));
                        return {
                            pillFill: pill ? pill.getAttribute('fill') : null,
                            pillOpacity: pill ? pill.getAttribute('opacity') : null,
                            textFill: txt ? txt.getAttribute('fill') : null,
                            text: txt ? txt.textContent : null
                        };
                    }"""
                )
                self.assertIsNotNone(pill_info["pillFill"], f"Missing opaque contrast pill at {pct}%")
                self.assertIsNone(pill_info["pillOpacity"], f"Contrast pill must be opaque at {pct}%")
                self.assertIsNotNone(pill_info["textFill"], f"Missing status text at {pct}%")
                ratio = _wcag_contrast_ratio(_hex_to_rgb(pill_info["textFill"]), _hex_to_rgb(pill_info["pillFill"]))
                self.assertGreaterEqual(ratio, 6.5, f"MiniScreen SVG pill contrast at {pct}% is {ratio:.2f}:1")

            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()

    def test_18_locked_crisis_switches_disabled_and_post_completion_immutable(self) -> None:
        # Part A: Locked Phase B crisis switches on N4 must be disabled AND guarded in handler
        ctx, page, c_err, p_err, ext = self.new_guarded_context(reduced_motion="reduce")
        try:
            page.goto(self.game_url(4), wait_until="load")
            page.locator('[data-phase-tab="B"]').click()
            self.assertEqual(page.locator('[data-w4-containment-status]').get_attribute("data-contained"), "false")

            locked_enabled_switches = page.locator(
                '[data-crisis-station][data-crisis-status="locked"] [data-crisis-toggle]:not([disabled])'
            ).count()
            locked_enabled_actions = page.locator(
                '[data-crisis-station][data-crisis-status="locked"] [data-crisis-action]:not([disabled])'
            ).count()
            self.assertEqual(locked_enabled_switches, 0, "Locked crisis station switches must be disabled")
            self.assertEqual(locked_enabled_actions, 0, "Locked crisis station action buttons must be disabled")

            # Defense-in-depth: even if disabled attribute is stripped via DevTools, handler MUST block mutation
            page.evaluate(
                """() => {
                    const sw = document.querySelector('[data-crisis-toggle="ap_wait_week"]');
                    sw.removeAttribute('disabled');
                    sw.click();
                }"""
            )
            self.assertEqual(page.locator('[data-crisis-toggle="ap_wait_week"]').get_attribute("aria-checked"), "false")
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")

            # Part B: Post-completion immutability on N1 at exact 80% boundary (4 errors)
            page.goto(self.game_url(1), wait_until="load")
            self.complete_phase_a(page, 1, extra_errors=4)
            page.locator("[data-btn-start-phase-b]").click()
            page.locator('[data-node-id="kassa-1"]').click()
            page.locator('[data-crisis-action="take-screenshot"]').click()
            page.locator('[data-crisis-action="refuse-ransom"]').click()

            # Already-done station controls must be disabled immediately
            self.assertTrue(page.locator('[data-crisis-action="pay-ransom"]').is_disabled())

            page.locator('[data-crisis-toggle="nmr_checked"]').click()
            page.locator('[data-crisis-toggle="seal_verified"]').click()
            page.locator('[data-crisis-action="restore-backup"]').click()

            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "80%")
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "4")
            self.assertEqual(page.locator("[data-certificate-panel]").get_attribute("data-passed"), "true")

            # Verify all crisis controls & network buttons are disabled after game completion
            self.assertEqual(page.locator('[data-crisis-action]:not([disabled])').count(), 0)
            self.assertEqual(page.locator('[data-crisis-toggle]:not([disabled])').count(), 0)
            self.assertEqual(page.locator('[data-node-id]:not([disabled])').count(), 0)

            # Defense-in-depth: stripping disabled & clicking trap buttons post-finish MUST NOT mutate HUD
            page.evaluate(
                """() => {
                    ['pay-ransom', 'reboot-pc'].forEach(act => {
                        const btn = document.querySelector(`[data-crisis-action="${act}"]`);
                        if (btn) { btn.removeAttribute('disabled'); btn.click(); }
                    });
                }"""
            )
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "80%")
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "4")

            # Read-only navigation back to Phase A & viewing hotspots still works, but workbench traps stay locked
            page.locator('[data-phase-tab="A"]').click()
            page.locator('[data-hotspot-id="n1-usb"]').click()
            self.assertTrue(page.locator('[data-wb-action="plug-in"]').is_disabled())
            page.evaluate(
                """() => {
                    const btn = document.querySelector('[data-wb-action="plug-in"]');
                    if (btn) { btn.removeAttribute('disabled'); btn.click(); }
                }"""
            )
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "80%")
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "4")

            # Certificate code matches HUD score (80%)
            student = "Lotte van der Berg"
            page.locator("[data-student-name-input]").fill(student)
            page.locator("[data-generate-cert-btn]").click()
            self.assertEqual(
                page.locator("[data-verify-code-output]").inner_text().strip(),
                compute_fnv1a_verify_code(1, 4, 80, student),
            )
            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()

    def test_19_downstream_cut_auto_containment_and_ever_infected_preservation(self) -> None:
        ctx, page, c_err, p_err, ext = self.new_guarded_context(reduced_motion="reduce")
        try:
            # Part A: N2 downstream cable cuts (l2 + l3) auto-evaluate containment when switch infects
            page.goto(self.game_url(2), wait_until="load")
            page.locator('[data-phase-tab="B"]').click()
            page.locator('[data-link-id="l2"]').click()
            page.locator('[data-link-id="l3"]').click()
            for _ in range(3):
                if page.locator('[data-btn-next-tick]').count() > 0:
                    page.locator('[data-btn-next-tick]').click()

            self.assertEqual(page.locator('[data-node-id="switch"]').get_attribute("data-node-status"), "infected")
            self.assertEqual(page.locator('[data-w4-containment-status]').get_attribute("data-contained"), "true")
            self.assertEqual(page.locator('[data-btn-next-tick]').count(), 0)
            self.assertFalse(page.locator('[data-crisis-action="take-screenshot"]').is_disabled())

            # Part B: N4 cutting non-trunk l1 then exhausting spread shows VLAN-trunk guidance, then l2 completes
            page.goto(self.game_url(4), wait_until="load")
            page.locator('[data-phase-tab="B"]').click()
            page.locator('[data-link-id="l1"]').click()
            for _ in range(8):
                if page.locator('[data-btn-next-tick]').count() > 0:
                    page.locator('[data-btn-next-tick]').click()
            self.assertEqual(page.locator('[data-w4-containment-status]').get_attribute("data-contained"), "false")
            self.assertIn("vlan-trunk", page.locator("[data-feedback-banner]").inner_text().lower())
            page.locator('[data-link-id="l2"]').click()
            self.assertEqual(page.locator('[data-w4-containment-status]').get_attribute("data-contained"), "true")

            # Part C: N3 un-isolating a dynamically-infected clean node preserves 'infected' & prevents double -8%
            page.goto(self.game_url(3), wait_until="load")
            self.complete_phase_a(page, 3)
            page.locator("[data-btn-start-phase-b]").click()
            for _ in range(6):
                if page.locator('[data-btn-next-tick]').count() > 0:
                    page.locator('[data-btn-next-tick]').click()

            self.assertEqual(page.locator('[data-node-id="balie"]').get_attribute("data-node-status"), "infected")
            self.assertEqual(page.locator('[data-w4-containment-status]').get_attribute("data-contained"), "false")
            score_before = page.locator("[data-hud-score]").inner_text().strip()
            self.assertEqual(score_before, "21%")

            # Isolate balie, then un-isolate -> MUST restore to 'infected', NOT 'clean'!
            page.locator('[data-node-id="balie"]').click()
            self.assertEqual(page.locator('[data-node-id="balie"]').get_attribute("data-node-status"), "isolated")
            page.locator('[data-node-id="balie"]').click()
            self.assertEqual(page.locator('[data-node-id="balie"]').get_attribute("data-node-status"), "infected")

            # Reconnect l3 while outbreak is still live (mail still at_risk) -> balie is already infected, no double -8%
            page.locator('[data-link-id="l3"]').click()
            self.assertEqual(page.locator('[data-link-id="l3"]').get_attribute("data-link-cut"), "false")
            for _ in range(2):
                page.locator('[data-btn-next-tick]').click()
            self.assertEqual(page.locator('[data-node-id="balie"]').get_attribute("data-node-status"), "infected")
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), score_before)

            # Isolating mail now leaves 0 active threat links -> containment completes at 31% (6/11 - 3*8%, not 4*8%)
            page.locator('[data-node-id="mail"]').click()
            self.assertEqual(page.locator('[data-w4-containment-status]').get_attribute("data-contained"), "true")
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "31%")

            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()

    def test_20_auto_advance_dblclick_guard_and_keyboard_focus_tablist(self) -> None:
        ctx, page, c_err, p_err, ext = self.new_guarded_context(
            viewport={"width": 1366, "height": 768},
            reduced_motion="reduce",
        )
        try:
            # Part A: N4 Hotspot 1 mouse.dblclick on [data-wb-apply] must cause 0 false errors on Hotspot 2
            page.goto(self.game_url(4), wait_until="load")
            page.locator('[data-wb-toggle="screen_lock"]').click()
            page.locator('[data-wb-toggle="no_save_pw"]').click()
            page.locator('[data-wb-toggle="clean_desk"]').click()
            page.locator('[data-wb-action="privacy-100"]').click()

            apply_btn = page.locator('[data-wb-apply="true"]')
            box = apply_btn.bounding_box()
            assert box is not None
            page.mouse.dblclick(box["x"] + box["width"] / 2.0, box["y"] + box["height"] / 2.0)

            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "1 / 13")
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
            self.assertEqual(page.locator('[data-w4-workbench]').get_attribute("data-workbench-type"), "patch_panel")

            # Immediately configuring Hotspot 2 and clicking Apply works with zero delay/flake
            page.locator('[data-wb-action="patch-srv-ms17"]').click()
            page.locator('[data-wb-action="patch-core-router"]').click()
            page.locator('[data-wb-action="patch-iot-deurbel"]').click()
            page.locator('[data-wb-toggle="smb_off"]').click()
            page.locator('[data-wb-apply="true"]').click()
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "2 / 13")
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")

            # Part B: Keyboard focus retention across re-renders + WAI-ARIA tablist Arrow keys
            page.goto(self.game_url(4), wait_until="load")
            page.locator('[data-wb-toggle="screen_lock"]').focus()
            page.keyboard.press("Space")
            active_after_space = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, toggle: document.activeElement.getAttribute('data-wb-toggle'), checked: document.activeElement.getAttribute('aria-checked') })"
            )
            self.assertEqual(active_after_space["tag"], "BUTTON")
            self.assertEqual(active_after_space["toggle"], "screen_lock")
            self.assertEqual(active_after_space["checked"], "true")

            # Tablist ArrowRight / ArrowLeft / End / Home
            page.locator('[data-phase-tab="A"]').focus()
            page.keyboard.press("ArrowRight")
            active_tab_b = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, tab: document.activeElement.getAttribute('data-phase-tab'), selected: document.activeElement.getAttribute('aria-selected') })"
            )
            self.assertEqual(active_tab_b, {"tag": "BUTTON", "tab": "B", "selected": "true"})

            page.keyboard.press("ArrowLeft")
            active_tab_a = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, tab: document.activeElement.getAttribute('data-phase-tab'), selected: document.activeElement.getAttribute('aria-selected') })"
            )
            self.assertEqual(active_tab_a, {"tag": "BUTTON", "tab": "A", "selected": "true"})

            page.keyboard.press("End")
            self.assertEqual(page.locator('[data-phase-tab="B"]').get_attribute("aria-selected"), "true")

            # Phase B node Enter keeps focus on [data-node-id="v10-kassa"] (not BODY)
            page.locator('[data-node-id="v10-kassa"]').focus()
            page.keyboard.press("Enter")
            active_after_node = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, node: document.activeElement.getAttribute('data-node-id'), status: document.activeElement.getAttribute('data-node-status') })"
            )
            self.assertEqual(active_after_node, {"tag": "BUTTON", "node": "v10-kassa", "status": "isolated"})

            self.assert_clean_runtime(c_err, p_err, ext)
        finally:
            ctx.close()

    def test_21_dblclick_all_phase_a_submits_zero_bleed_n1_to_n4(self) -> None:
        manifest = json.loads((W4_DIR / "manifest.json").read_text(encoding="utf-8"))
        viewports = [
            {"width": 1366, "height": 768},
            {"width": 768, "height": 1024},
            {"width": 390, "height": 844},
        ]

        for level in (1, 2, 3, 4):
            lv_tasks = manifest["levels"][str(level)]["tasks"]
            phase_a_tasks = [t for t in lv_tasks if t["phase"] == "A"]
            total_tasks = len(lv_tasks)

            for vp in viewports:
                ctx, page, c_err, p_err, ext = self.new_guarded_context(
                    viewport=vp,
                    reduced_motion="reduce",
                )
                try:
                    page.goto(self.game_url(level), wait_until="load")
                    vp_tag = f"N{level}@{vp['width']}x{vp['height']}"

                    for idx, task in enumerate(phase_a_tasks):
                        wb = task["workbench"]
                        # Operate every control of the current hotspot cleanly via single clicks
                        if wb == "wifi_panel":
                            page.locator('[data-wb-action="select-wifi-publicroam"]').click()
                            if task.get("requireVpn"):
                                page.locator('[data-wb-toggle="vpn_on"]').click()
                            submit_sel = '[data-wb-apply="true"]'
                        elif wb == "patch_panel":
                            for dev in task.get("devices", []):
                                page.locator(f'[data-wb-action="patch-{dev["id"]}"]').click()
                            if task.get("requireSmbDisable"):
                                page.locator('[data-wb-toggle="smb_off"]').click()
                            submit_sel = '[data-wb-apply="true"]'
                        elif wb == "usb_tray":
                            page.locator('[data-wb-action="quarantine"]').click()
                            submit_sel = '[data-wb-action="hand-in"]'
                        elif wb == "screen_privacy_panel":
                            page.locator('[data-wb-toggle="screen_lock"]').click()
                            if task.get("requireNoSavePassword"):
                                page.locator('[data-wb-toggle="no_save_pw"]').click()
                            if task.get("requireCleanDesk"):
                                page.locator('[data-wb-toggle="clean_desk"]').click()
                            page.locator('[data-wb-action="privacy-100"]').click()
                            submit_sel = '[data-wb-apply="true"]'
                        elif wb == "byod_policy_panel":
                            page.locator('[data-wb-toggle="work_profile"]').click()
                            page.locator('[data-wb-toggle="auto_updates"]').click()
                            page.locator('[data-wb-toggle="remote_wipe"]').click()
                            page.locator('[data-wb-toggle="private_cloud_sync"]').click()
                            submit_sel = '[data-wb-apply="true"]'
                        elif wb == "backup_321_panel":
                            page.locator('[data-wb-toggle="three_copies"]').click()
                            page.locator('[data-wb-toggle="two_media"]').click()
                            page.locator('[data-wb-toggle="one_offline"]').click()
                            if task.get("requireFirmwarePatch"):
                                page.locator('[data-wb-toggle="firmware_patch"]').click()
                            submit_sel = '[data-wb-apply="true"]'
                        else:
                            self.fail(f"Unknown workbench type {wb} on {vp_tag}")

                        submit_btn = page.locator(submit_sel)
                        submit_btn.scroll_into_view_if_needed()
                        box = submit_btn.bounding_box()
                        assert box is not None, f"Missing bounding box for {submit_sel} on {vp_tag} {task['id']}"
                        page.mouse.dblclick(box["x"] + box["width"] / 2.0, box["y"] + box["height"] / 2.0)

                        # 1. Zero false errors and exact progress increment
                        self.assertEqual(
                            page.locator("[data-hud-errors]").inner_text().strip(),
                            "0",
                            f"False error after dblclick on {vp_tag} {task['id']} ({wb})",
                        )
                        self.assertEqual(
                            page.locator("[data-hud-progress]").inner_text().strip(),
                            f"{idx + 1} / {total_tasks}",
                            f"Unexpected progress after dblclick on {vp_tag} {task['id']}",
                        )

                        # 2. Success feedback banner MUST NOT be overwritten by Click 2
                        self.assertEqual(
                            page.locator("[data-feedback-banner]").get_attribute("data-feedback-kind"),
                            "success",
                            f"Feedback kind overwritten after dblclick on {vp_tag} {task['id']}",
                        )
                        self.assertEqual(
                            page.locator("[data-feedback-title]").inner_text().strip(),
                            task["successTitle"],
                            f"Success feedback title overwritten after dblclick on {vp_tag} {task['id']}",
                        )

                        # 3. Auto-advanced next hotspot MUST stay 100% pristine (zero bleed mutations)
                        if idx + 1 < len(phase_a_tasks):
                            next_task = phase_a_tasks[idx + 1]
                            next_wb = next_task["workbench"]
                            self.assertEqual(
                                page.locator("[data-w4-workbench]").get_attribute("data-workbench-type"),
                                next_wb,
                                f"Expected auto-advance to {next_task['id']} ({next_wb}) on {vp_tag}",
                            )
                            self.assertEqual(
                                page.locator("[data-w4-workbench]").get_attribute("data-workbench-fixed"),
                                "false",
                            )
                            self.assertEqual(
                                page.locator(".w4-hint-box").count(),
                                0,
                                f"Hint accidentally opened on {vp_tag} {task['id']}->{next_task['id']}",
                            )

                            # Every role=switch toggle on next hotspot must match its pristine initial state
                            toggles = page.evaluate(
                                """() => Array.from(document.querySelectorAll('[data-wb-toggle]')).map(el => ({
                                    key: el.getAttribute('data-wb-toggle'),
                                    checked: el.getAttribute('aria-checked')
                                }))"""
                            )
                            for tog in toggles:
                                expected_checked = "true" if tog["key"] == "private_cloud_sync" else "false"
                                self.assertEqual(
                                    tog["checked"],
                                    expected_checked,
                                    f"Toggle '{tog['key']}' silently mutated on {vp_tag} {task['id']}->{next_task['id']}",
                                )

                            if next_wb == "usb_tray":
                                q_cls = page.locator('[data-wb-action="quarantine"]').get_attribute("class") or ""
                                self.assertNotIn(
                                    "btn-success",
                                    q_cls,
                                    f"Premature USB quarantine bleed on {vp_tag} {task['id']}->{next_task['id']}",
                                )
                            elif next_wb == "patch_panel":
                                patched_btns = page.locator('[data-wb-action^="patch-"].btn-success').count()
                                self.assertEqual(
                                    patched_btns,
                                    0,
                                    f"Premature patch bleed on {vp_tag} {task['id']}->{next_task['id']}",
                                )
                            elif next_wb == "wifi_panel":
                                self.assertEqual(
                                    page.locator('[data-wb-action="select-wifi-free"]').get_attribute("aria-pressed"),
                                    "true",
                                    f"Unexpected wifi selection mutation on {vp_tag} {task['id']}->{next_task['id']}",
                                )
                                self.assertEqual(
                                    page.locator('[data-wb-action="select-wifi-publicroam"]').get_attribute("aria-pressed"),
                                    "false",
                                    f"Premature safe wifi selection bleed on {vp_tag} {task['id']}->{next_task['id']}",
                                )
                            elif next_wb == "screen_privacy_panel":
                                self.assertEqual(
                                    page.locator('[data-wb-slider="privacy"]').input_value(),
                                    "0",
                                    f"Privacy slider mutated by Click 2 on {vp_tag} {task['id']}->{next_task['id']}",
                                )

                            # Verify fast single-click + intentional same-hotspot double-toggle still work immediately!
                            if level == 4 and vp["width"] == 1366 and task["id"] == "n4-usb":
                                vpn_btn = page.locator('[data-wb-toggle="vpn_on"]')
                                vpn_btn.click()
                                self.assertEqual(vpn_btn.get_attribute("aria-checked"), "true")
                                vpn_btn.scroll_into_view_if_needed()
                                vbox = vpn_btn.bounding_box()
                                assert vbox is not None
                                # Intentional double-click on same toggle flips true -> false -> true (2 flips)
                                page.mouse.dblclick(vbox["x"] + vbox["width"] / 2.0, vbox["y"] + vbox["height"] / 2.0)
                                self.assertEqual(vpn_btn.get_attribute("aria-checked"), "true")
                                # Single-click back to pristine false so the loop above configures it cleanly
                                vpn_btn.click()
                                self.assertEqual(vpn_btn.get_attribute("aria-checked"), "false")

                    self.assert_clean_runtime(c_err, p_err, ext)
                finally:
                    ctx.close()


if __name__ == "__main__":
    unittest.main()
