"""
Milestone M3-W3 Comprehensive Unit, Pedagogy, Build-Parity & Playwright Test Suite
Week 3: Online Fraude, Geldezels, Crypto & AI-Deepfakes (Features F09 & F12).

Covers:
  - Owned file existence, build_games.py --weeks 3 --check-only & byte-for-byte parity
  - node --check on src/weeks/w3/engine.js and ALL extracted <script> blocks of n1..n4
  - Zero-CDN CSS, --roc-* token usage, WCAG guards, zero foreignObject, zero extra <h1>
  - Genuine 4-level MBO differentiation, zero passive MCQs, strict N1 <=12-word cap
  - Curriculum incidentId resolution, Dutch meldpunten, check-tools & real-world stats
  - Playwright Headless Chromium tests:
      * Full interactive playthrough of ALL 4 levels (n1..n4) to 100% + FNV-1a cert code
      * Exact 79% (blocked) vs 80% (unlocked) score boundary via genuine UI clicks
      * Mid-game & post-completion Opnieuw reset + RAF lifecycle cleanup + drawer idempotency
      * Live <canvas> non-blank pixel rendering & prefers-reduced-motion (0 RAF + non-blank)
      * Responsive 1366x768, 768x1024, 390x844, ?embed=true (0px overflow & >=44px targets)
      * Sandboxed throwing localStorage SecurityError fallback & direct file:// load
"""

from __future__ import annotations

from functools import partial
import html
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
import xml.etree.ElementTree as ET


REPO_ROOT = Path(__file__).resolve().parents[2]
W3_DIR = REPO_ROOT / "src" / "weeks" / "w3"
GAMES_DIR = REPO_ROOT / "games"
BUILD_SCRIPT = REPO_ROOT / "scripts" / "build_games.py"

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_games  # noqa: E402


GAME_FILES = [
    (1, GAMES_DIR / "n1-w3-fraude-ai.html"),
    (2, GAMES_DIR / "n2-w3-fraude-ai.html"),
    (3, GAMES_DIR / "n3-w3-fraude-ai.html"),
    (4, GAMES_DIR / "n4-w3-fraude-ai.html"),
]


def py_normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip().lower())


def py_verify_code(level: int, week: int, score: int, name: str) -> str:
    norm = py_normalize_name(name)
    payload = f"v1|N{level}|W{week}|{score}|{norm}|ROCVA_CYBER_WESTPOORT_2026"
    h = 0x811C9DC5
    for b in payload.encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    folded = ((h >> 16) ^ (h & 0xFFFF)) & 0xFFFF
    return f"ROCVA-N{level}-W{week}-{score}-{folded:04X}"


class _ScriptExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self._in_script = False
        self._buf: list[str] = []
        self.scripts: list[tuple[str, str]] = []
        self._cur_id = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "script":
            self._in_script = True
            self._buf = []
            amap = dict(attrs)
            self._cur_id = amap.get("id") or f"script-{len(self.scripts)}"

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self._in_script:
            self._in_script = False
            self.scripts.append((self._cur_id, "".join(self._buf)))

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self._buf.append(data)


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class _QuietHTTPServer(ThreadingHTTPServer):
    request_queue_size = 64
    daemon_threads = True


# ---------------------------------------------------------------------------
# Class 1: Static, Build-Parity, JS Syntax, Pedagogy & N1 1F Cap
# ---------------------------------------------------------------------------
class TestM3W3StaticBuildManifestAndPedagogy(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest_path = W3_DIR / "manifest.json"
        cls.css_path = W3_DIR / "style.css"
        cls.js_path = W3_DIR / "engine.js"
        cls.manifest = json.loads(cls.manifest_path.read_text(encoding="utf-8"))

    def test_owned_files_exist_and_build_parity_zero_violations(self) -> None:
        for path in (self.manifest_path, self.css_path, self.js_path):
            self.assertTrue(path.is_file(), f"Missing source file: {path}")
        for _lvl, gpath in GAME_FILES:
            self.assertTrue(gpath.is_file(), f"Missing built game file: {gpath}")

        proc = subprocess.run(
            [sys.executable, str(BUILD_SCRIPT), "--weeks", "3", "--check-only", "--verbose"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"build_games --check-only failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("0 violations", proc.stdout)

        # Rebuild into an isolated temporary directory and assert byte-for-byte parity
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_out = Path(tmpdir)
            rebuilt = build_games.build_week(
                3,
                src_dir=REPO_ROOT / "src",
                out_dir=tmp_out,
                require_canonical_slug=True,
            )
            self.assertEqual(len(rebuilt), 4)
            for _lvl, committed_path in GAME_FILES:
                fresh_path = tmp_out / committed_path.name
                self.assertTrue(fresh_path.is_file(), f"Rebuilt file missing: {fresh_path}")
                self.assertEqual(
                    committed_path.read_bytes(),
                    fresh_path.read_bytes(),
                    f"Committed {committed_path.name} drifted from source! Run build_games.py --weeks 3.",
                )

    def test_js_syntax_node_check_source_and_all_compiled_script_blocks(self) -> None:
        proc = subprocess.run(
            ["node", "--check", str(self.js_path)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"node --check engine.js failed:\n{proc.stderr}")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            for lvl, gpath in GAME_FILES:
                parser = _ScriptExtractor()
                parser.feed(gpath.read_text(encoding="utf-8"))
                self.assertEqual(
                    len(parser.scripts),
                    6,
                    f"Expected 6 inline <script> blocks in {gpath.name}, found {len(parser.scripts)}",
                )
                for idx, (sid, code) in enumerate(parser.scripts):
                    sfile = tmp / f"n{lvl}_{idx}_{sid}.js"
                    sfile.write_text(code, encoding="utf-8")
                    res = subprocess.run(
                        ["node", "--check", str(sfile)],
                        cwd=str(REPO_ROOT),
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(
                        res.returncode,
                        0,
                        f"node --check failed on {gpath.name} <script id='{sid}'>:\n{res.stderr}",
                    )

    def test_style_css_zero_cdn_roc_tokens_and_wcag_guards(self) -> None:
        css = self.css_path.read_text(encoding="utf-8")
        js = self.js_path.read_text(encoding="utf-8")

        self.assertNotIn("@import", css.lower())
        self.assertNotIn("http://", css.lower())
        self.assertNotIn("https://", css.lower())
        self.assertNotIn("</style", css.lower())
        self.assertNotIn("--rocva-", css, "Use --roc-* CSS tokens from tokens.css, never --rocva-*")
        self.assertIn("--roc-red-dark", css)
        self.assertIn("--touch-min", css)
        self.assertIn("prefers-reduced-motion: reduce", css)

        self.assertNotIn("foreignObject", js)
        self.assertNotIn("<h1", js.lower(), "Never render an extra <h1> inside [data-game-root]")
        self.assertNotIn("</script", js.lower())
        self.assertNotIn("op n3", js.lower(), "Cross-level copy leak '(en golfvorm op N3)' must not appear in engine.js")

        # Verify 100% of CSS custom properties var(--name) used in w3/style.css are defined
        tokens_css = (REPO_ROOT / "src" / "shared" / "tokens.css").read_text(encoding="utf-8")
        base_css = (REPO_ROOT / "src" / "shared" / "base.css").read_text(encoding="utf-8")
        defined_vars = set(re.findall(r"(--[a-zA-Z0-9_-]+)\s*:", tokens_css + "\n" + base_css + "\n" + css))
        used_vars = set(re.findall(r"var\(\s*(--[a-zA-Z0-9_-]+)", css))
        undefined_vars = sorted(used_vars - defined_vars)
        self.assertEqual(
            undefined_vars,
            [],
            f"Undefined CSS custom property references in src/weeks/w3/style.css: {undefined_vars}",
        )

    def test_manifest_4_level_differentiation_and_zero_passive_mcq(self) -> None:
        m = self.manifest
        self.assertEqual(m["week"], 3)
        self.assertEqual(m["slug"], "fraude-ai")
        self.assertEqual(m["themeRule"], "Niet gebeld = geen geld.")
        self.assertEqual(set(m["levels"].keys()), {"1", "2", "3", "4"})

        titles = set()
        subtitles = set()
        allowed_types = {
            "phone_call_lab",
            "webshop_forensics",
            "dm_triage",
            "address_poisoning",
            "deepfake_cfo",
        }
        forbidden_types = {"mcq", "quiz", "multiple_choice", "multiple-choice"}

        for lvl_str in ("1", "2", "3", "4"):
            lv = m["levels"][lvl_str]
            lvl_int = int(lvl_str)
            self.assertEqual(lv["level"], lvl_int)
            self.assertEqual(lv["passThreshold"], 80)
            titles.add(lv["gameTitle"])
            subtitles.add(lv["subtitle"])

            tasks = lv["tasks"]
            self.assertEqual(len(tasks), 4, f"Level {lvl_int} must have 4 hands-on stations")
            self.assertEqual(sum(t["points"] for t in tasks), 100, f"Level {lvl_int} points must sum to 100")

            # Task 0 on ALL 4 levels must render live <canvas> waveform/telemetry
            if lvl_int in (1, 2, 3):
                self.assertEqual(tasks[0]["type"], "phone_call_lab")
            else:
                self.assertEqual(tasks[0]["type"], "deepfake_cfo")

            for t in tasks:
                self.assertIn(t["type"], allowed_types)
                self.assertNotIn(t["type"].lower(), forbidden_types)

            # Verify scaffolding differentiation
            sc = lv["scaffolding"]
            if lvl_int == 1:
                self.assertTrue(sc["hintsEnabled"])
                self.assertTrue(sc["readAloud"])
                self.assertEqual(sc["maxHints"], 99)
            elif lvl_int == 2:
                self.assertTrue(sc["hintsEnabled"])
                self.assertFalse(sc["readAloud"])
                self.assertEqual(sc["maxHints"], 2)
            else:
                self.assertFalse(sc["hintsEnabled"])
                self.assertFalse(sc["readAloud"])
                self.assertEqual(sc["maxHints"], 0)

        self.assertEqual(len(titles), 4, "All 4 MBO levels must have distinct game titles")
        self.assertEqual(len(subtitles), 4, "All 4 MBO levels must have distinct subtitles")

        # Verify N3 & N4 address_poisoning invariants (identical prefix & suffix, differing middle!)
        for lvl_str in ("3", "4"):
            poison_tasks = [t for t in m["levels"][lvl_str]["tasks"] if t["type"] == "address_poisoning"]
            self.assertEqual(len(poison_tasks), 1, f"N{lvl_str} must include address_poisoning station")
            cases = poison_tasks[0]["cases"]
            self.assertEqual(len(cases), 2, f"N{lvl_str} address_poisoning must cover crypto hex + business IBAN")
            for cs in cases:
                tr = cs["trustedSegments"]
                pa = cs["pastedSegments"]
                self.assertEqual(len(tr), len(pa))
                self.assertEqual(tr[0], pa[0], "Prefix must match identically for address poisoning")
                self.assertEqual(tr[-1], pa[-1], "Suffix must match identically for address poisoning")
                actual_diffs = [i for i in range(len(tr)) if tr[i] != pa[i]]
                self.assertEqual(actual_diffs, cs["mismatchedIndices"])
                self.assertTrue(all(0 < i < len(tr) - 1 for i in actual_diffs))

    def test_n1_1f_strict_max_12_words_per_sentence(self) -> None:
        n1 = self.manifest["levels"]["1"]
        skip_keys = {
            "id", "type", "mode", "appColor", "audioCue", "waveformProfile",
            "url", "query", "number", "expectedCallbackNumber", "acceptedCallbackNumbers",
            "productIcon", "kind", "device", "verdictKind", "taalniveau", "levelName",
            "gameTitle", "mboRaad", "digComp", "sbb", "burgerschap", "incidentIds",
            "carrier", "time", "battery", "callerNumber",
        }
        violations: list[tuple[str, int, str]] = []

        def check_str(path: str, text: str) -> None:
            # Replace block tags with sentence boundaries; strip inline formatting tags cleanly
            clean = re.sub(r"</?(p|li|h[1-6]|ul|ol|div|br)\b[^>]*>", ". ", text, flags=re.I)
            clean = re.sub(r"<[^>]+>", "", clean)
            clean = html.unescape(clean)
            for sent in re.split(r"(?<=[.!?])\s+|\.\s+", clean):
                s = sent.strip(" .")
                if not s:
                    continue
                word_count = len(s.split())
                if word_count > 12:
                    violations.append((path, word_count, s))

        def walk(path: str, obj: object) -> None:
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k in skip_keys:
                        continue
                    walk(f"{path}.{k}", v)
            elif isinstance(obj, list):
                for i, v in enumerate(obj):
                    walk(f"{path}[{i}]", v)
            elif isinstance(obj, str):
                check_str(path, obj)

        walk("levels.1", n1)
        self.assertEqual(
            violations,
            [],
            "N1 student-facing sentences exceeded 12 words:\n" + "\n".join(str(v) for v in violations),
        )

    def test_curriculum_incidents_stats_and_dutch_meldpunten_coverage(self) -> None:
        # Verify 100% of manifest incidentIds resolve in src/shared/curriculum-data.js
        all_ids = sorted({iid for lv in self.manifest["levels"].values() for iid in lv["incidentIds"]})
        node_code = (
            "const C = require('./src/shared/curriculum-data.js');"
            f"const ids = {json.dumps(all_ids)};"
            "const resolved = C.getIncidentsByIds(ids).map(x => x.id);"
            "const stats = C.getStatsForWeek(3).map(x => x.id);"
            "console.log(JSON.stringify({ resolved, stats }));"
        )
        proc = subprocess.run(["node", "-e", node_code], cwd=str(REPO_ROOT), capture_output=True, text=True, check=True)
        out = json.loads(proc.stdout)
        self.assertEqual(sorted(out["resolved"]), all_ids, "Every incidentId must resolve in curriculum-data.js")
        for sid in ("nvb-bankhelpdesk-2025", "whatsapp-fraude-nl", "aankoopfraude-piek-2025"):
            self.assertIn(sid, out["stats"])

        # Verify authoritative Dutch meldpunten, check-tools, legal concepts & real-world incidents
        corpus = json.dumps(self.manifest, ensure_ascii=False).lower()
        required_terms = [
            "112",
            "088-786 73 72",
            "0900-8844",
            "088-900 1000",
            "0900-0101",
            "check.veiliginternetten.nl",
            "politie.nl/checkdeverkoper",
            "stopheling.nl",
            "afm.nl",
            "checkjeaanbieder.nl",
            "meldknop.nl",
            "kopieid",
            "halt",
            "changeyourgame",
            "vog",
            "8 jaar",
            "witwassen",
            "heling",
            "anydesk",
            "teamviewer",
            "logmein",
            "victim coaching",
            "nepkoerier",
            "valse zekerheid",
            "arup",
            "25,8 miljoen",
            "pathé",
            "bol.com",
            "brabantia",
            "seed phrase",
            "herstelzin",
            "address poisoning",
            "recovery scam",
            "permission checker",
            "4-ogenprincipe",
        ]
        missing = [term for term in required_terms if term not in corpus]
        self.assertEqual(missing, [], f"Missing required Week 3 curriculum/meldpunt terms: {missing}")


# ---------------------------------------------------------------------------
# Class 2: Live Playwright Chromium Runtime, Playthrough & Edge-Case Suite
# ---------------------------------------------------------------------------
class TestM3W3PlaywrightRuntimeAndPlaythrough(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from playwright.sync_api import sync_playwright

        cls.manifest = json.loads((W3_DIR / "manifest.json").read_text(encoding="utf-8"))
        cls.httpd = _QuietHTTPServer(
            ("127.0.0.1", 0),
            partial(_QuietHandler, directory=str(GAMES_DIR)),
        )
        cls.port = cls.httpd.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.server_thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.server_thread.start()

        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.browser.close()
        cls.pw.stop()
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def _new_strict_page(
        self,
        viewport: dict[str, int] | None = None,
        reduced_motion: str = "no-preference",
        init_script: str | None = None,
    ):
        ctx = self.browser.new_context(
            viewport=viewport or {"width": 1366, "height": 768},
            reduced_motion=reduced_motion,
        )
        if init_script:
            ctx.add_init_script(init_script)

        ext_reqs: list[str] = []
        console_errors: list[str] = []
        page_errors: list[str] = []

        def route_guard(route) -> None:
            url = route.request.url
            if (
                url.startswith(self.base_url)
                or url.startswith("file://")
                or url.startswith("data:")
                or url.startswith("blob:")
            ):
                route.continue_()
            else:
                ext_reqs.append(url)
                route.abort()

        ctx.route("**/*", route_guard)
        page = ctx.new_page()
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        return ctx, page, ext_reqs, console_errors, page_errors

    def _canvas_pixel_stats(self, page, selector: str = "[data-waveform-canvas]") -> dict[str, int]:
        return page.evaluate(
            """(sel) => {
                const c = document.querySelector(sel);
                if (!c) return { exists: 0, nonTransparent: 0, distinctRgb: 0 };
                const ctx = c.getContext('2d');
                const img = ctx.getImageData(0, 0, c.width, c.height).data;
                let nonTransparent = 0;
                const colors = new Set();
                for (let i = 0; i < img.length; i += 4) {
                    if (img[i + 3] > 0) {
                        nonTransparent++;
                        colors.add((img[i] << 16) | (img[i + 1] << 8) | img[i + 2]);
                    }
                }
                return { exists: 1, nonTransparent, distinctRgb: colors.size };
            }""",
            selector,
        )

    def _get_task_spec(self, level: int, task_id: str) -> dict:
        for t in self.manifest["levels"][str(level)]["tasks"]:
            if t["id"] == task_id:
                return t
        raise AssertionError(f"Unknown task_id {task_id} for level {level}")

    def _solve_active_station(self, page, level: int) -> None:
        """Drive genuine hands-on UI clicks to complete whichever station is currently rendered."""
        container = page.locator("[data-station-container]")
        st_type = container.get_attribute("data-station-type")
        task_id = container.get_attribute("data-task-id")
        spec = self._get_task_spec(level, task_id)

        if st_type == "phone_call_lab":
            # Play Web Audio cue on user gesture
            page.locator("[data-btn-play-audio]").click()
            # Inspect all waveform anomalies (N3 AI voice clone)
            for an in spec.get("waveformAnomalies", []):
                page.locator(f'[data-waveform-marker="{an["id"]}"]').click()
            # Inspect all clues
            for cl in spec["clues"]:
                page.locator(f'[data-clue-id="{cl["id"]}"]').click()
            # Hang up safely (if not already hung up)
            hangup = page.locator('[data-call-action="hangup"]')
            if not hangup.is_disabled():
                hangup.click()
            # Dial trusted number via manual keypad typing on N1 (proving 12-key dialpad) or saved contact
            call_btn = page.locator('[data-dial-key="call"]')
            if not call_btn.is_disabled():
                expected_num = spec["expectedCallbackNumber"]
                if level == 1 and task_id == "w3-n1-t1":
                    # Test manual digit entry + clear + re-entry
                    page.locator('[data-dial-key="9"]').click()
                    page.locator('[data-dial-key="clear"]').click()
                    for ch in expected_num:
                        page.locator(f'[data-dial-key="{ch}"]').click()
                else:
                    page.locator(f'[data-saved-contact="{expected_num}"]').click()
                page.locator('[data-dial-key="call"]').click()
            # Choose correct verification / codeword option
            correct_opt = next(o for o in spec["verifyOptions"] if o["isCorrect"])
            page.locator(f'[data-verify-option="{correct_opt["id"]}"]').click()

        elif st_type == "webshop_forensics":
            tabs = spec["tabs"]
            for idx, tab in enumerate(tabs):
                if len(tabs) > 1:
                    page.locator(f'[data-shop-tab="{idx}"]').click()
                if tab.get("keurmerk"):
                    page.locator("[data-keurmerk-btn]").click()
                for zn in tab["forensicZones"]:
                    page.locator(f'[data-forensic-zone="{zn["id"]}"]').click()
            for tl in spec["checkTools"]:
                page.locator(f'[data-check-tool="{tl["id"]}"]').click()
            for ctrl in spec.get("policyControls", []):
                if ctrl["shouldEnable"]:
                    btn = page.locator(f'[data-shop-policy-toggle="{ctrl["id"]}"]')
                    if btn.get_attribute("aria-checked") != "true":
                        btn.click()
            safe_dec = next(d for d in spec["decisions"] if d["isSafe"])
            page.locator(f'[data-shop-decision="{safe_dec["id"]}"]').click()

        elif st_type == "dm_triage":
            cases = spec["cases"]
            for idx, cs in enumerate(cases):
                if len(cases) > 1:
                    page.locator(f'[data-dm-tab="{idx}"]').click()
                for fl in cs["flags"]:
                    page.locator(f'[data-dm-flag="{fl["id"]}"]').click()
                if cs.get("checkWidget"):
                    page.locator("[data-dm-check-btn]").click()
                safe_act = next(a for a in cs["actions"] if a["isSafe"])
                page.locator(f'[data-dm-action="{safe_act["id"]}"]').click()

        elif st_type == "address_poisoning":
            cases = spec["cases"]
            for idx, cs in enumerate(cases):
                if len(cases) > 1:
                    page.locator(f'[data-poison-tab="{idx}"]').click()
                # Read trusted vs pasted segments directly from the rendered DOM
                trusted_texts = page.locator("[data-trusted-seg]").all_inner_texts()
                pasted_texts = page.locator("[data-hex-seg]").all_inner_texts()
                self.assertEqual(len(trusted_texts), len(pasted_texts))
                for seg_i, (tr_t, pa_t) in enumerate(zip(trusted_texts, pasted_texts)):
                    if tr_t.strip() != pa_t.strip():
                        page.locator(f'[data-hex-seg="{seg_i}"]').click()
                page.locator('[data-poison-action="block_restore"]').click()

        elif st_type == "deepfake_cfo":
            page.locator("[data-btn-play-audio]").click()
            for an in spec["anomalies"]:
                page.locator(f'[data-cfo-anomaly="{an["id"]}"]').click()
            if spec.get("liveChallenge"):
                page.locator("[data-cfo-challenge]").click()
            rej_btn = page.locator('[data-cfo-action="reject_call"]')
            if not rej_btn.is_disabled():
                rej_btn.click()
            correct_oob = next(o for o in spec["oobOptions"] if o["isCorrect"])
            oob_btn = page.locator(f'[data-oob-channel="{correct_oob["id"]}"]')
            if not oob_btn.is_disabled():
                oob_btn.click()
            for pol in spec["policyToggles"]:
                sw = page.locator(f'[data-policy-toggle="{pol["id"]}"]')
                is_on = sw.get_attribute("aria-checked") == "true"
                if is_on != bool(pol["shouldEnable"]):
                    sw.click()
            page.locator('[data-cfo-action="activate_protocol"]').click()
        else:
            raise AssertionError(f"Unhandled station type: {st_type}")

    def test_full_interactive_playthrough_all_4_levels_and_certificate_code(self) -> None:
        audio_spy = """
        window.__AUDIO_CTX_CREATED = 0;
        const _OrigAC = window.AudioContext || window.webkitAudioContext;
        if (_OrigAC) {
            const WrappedAC = function (...args) {
                window.__AUDIO_CTX_CREATED += 1;
                return new _OrigAC(...args);
            };
            WrappedAC.prototype = _OrigAC.prototype;
            window.AudioContext = WrappedAC;
            window.webkitAudioContext = WrappedAC;
        }
        """
        for level, gpath in GAME_FILES:
            with self.subTest(level=level, file=gpath.name):
                ctx, page, ext_reqs, console_errors, page_errors = self._new_strict_page(init_script=audio_spy)
                try:
                    page.goto(f"{self.base_url}/{gpath.name}", wait_until="domcontentloaded")
                    page.wait_for_selector("[data-station-container]")

                    # AudioContext must NOT be constructed before user gesture
                    self.assertEqual(page.evaluate("window.__AUDIO_CTX_CREATED"), 0)

                    # Task 0 <canvas> must be rendered and non-blank with >=3 RGB colors
                    pstats = self._canvas_pixel_stats(page)
                    self.assertEqual(pstats["exists"], 1)
                    self.assertGreater(pstats["nonTransparent"], 500)
                    self.assertGreaterEqual(pstats["distinctRgb"], 3)

                    # Verify Explanation Drawer toggle, incidents & Column 2 Dutch stats enrichment
                    toggle = page.locator("[data-explanation-toggle]")
                    self.assertEqual(toggle.get_attribute("aria-expanded"), "false")
                    toggle.click()
                    self.assertEqual(toggle.get_attribute("aria-expanded"), "true")
                    self.assertGreaterEqual(page.locator("[data-explanation-drawer] .incident-dossier").count(), 1)
                    self.assertEqual(page.locator("[data-w3-stats-panel] .w3-stat-card").count(), 3)
                    # Regression Fix 1: ALL 3 stat cards must render non-empty Dutch summary text on N1-N4
                    stat_summaries = page.locator("[data-w3-stats-panel] .w3-stat-card .w3-stat-summary").all_inner_texts()
                    self.assertEqual(len(stat_summaries), 3)
                    for idx_s, summary_txt in enumerate(stat_summaries):
                        self.assertGreaterEqual(
                            len(summary_txt.strip()),
                            20,
                            f"N{level} stat card #{idx_s} rendered blank/short summary: {summary_txt!r}",
                        )
                    toggle.click()
                    self.assertEqual(toggle.get_attribute("aria-expanded"), "false")

                    # Regression Fix 5: Zero cross-level 'op N3' leak in rendered student copy
                    self.assertNotIn("op n3", page.locator("[data-game-root]").inner_text().lower())

                    # N1 read-aloud toggle rendered ONLY on N1; hints toggle on N1 & N2
                    if level == 1:
                        self.assertEqual(page.locator("[data-btn-read-aloud]").count(), 1)
                    else:
                        self.assertEqual(page.locator("[data-btn-read-aloud]").count(), 0)
                    if level in (1, 2):
                        page.locator("[data-btn-hint]").click()
                        self.assertTrue(page.locator("[data-hint-box]").is_visible())

                    # Complete all 4 stations genuinely via real UI clicks
                    for step in range(4):
                        self.assertNotIn("op n3", page.locator("[data-game-root]").inner_text().lower())
                        self._solve_active_station(page, level)
                        if step < 3:
                            page.locator("[data-btn-next-station]").click()

                    self.assertIn("4 / 4", page.locator("[data-hud-progress]").inner_text())
                    self.assertIn("100%", page.locator("[data-hud-score]").inner_text())
                    self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")

                    cert_panel = page.locator("[data-certificate-panel]")
                    self.assertTrue(cert_panel.is_visible())
                    self.assertEqual(cert_panel.get_attribute("data-passed"), "true")

                    # Generate certificate & cross-check deterministic FNV-1a verification code
                    student_name = "Sanne de Vries"
                    page.locator("[data-student-name-input]").fill(student_name)
                    page.locator("[data-student-class-input]").fill(f"MBO-N{level}")
                    page.locator("[data-generate-cert-btn]").click()

                    expected_code = py_verify_code(level, 3, 100, student_name)
                    actual_code = page.locator("[data-verify-code-output]").inner_text().strip()
                    self.assertEqual(actual_code, expected_code)

                    # Verify generated certificate SVG is valid XML
                    svg_markup = page.locator("[data-cert-preview] svg").evaluate("el => el.outerHTML")
                    ET.fromstring(svg_markup)

                    self.assertEqual(ext_reqs, [])
                    self.assertEqual(console_errors, [])
                    self.assertEqual(page_errors, [])
                finally:
                    ctx.close()

    def test_score_boundaries_79_blocked_and_80_unlocked(self) -> None:
        for level, gpath in (GAME_FILES[0], GAME_FILES[3]):  # N1 and N4
            with self.subTest(level=level, file=gpath.name):
                ctx, page, ext_reqs, console_errors, page_errors = self._new_strict_page()
                try:
                    page.goto(f"{self.base_url}/{gpath.name}", wait_until="domcontentloaded")
                    page.wait_for_selector("[data-station-container]")

                    # --- Branch A: 3 critical mistakes (-21 pts -> 79% EXACT BLOCK) ---
                    if level == 1:
                        for _ in range(3):
                            page.locator('[data-unsafe-action="pay-185"]').click()
                    else:
                        for _ in range(3):
                            page.locator('[data-cfo-action="approve_transfer"]').click()

                    for step in range(4):
                        self._solve_active_station(page, level)
                        if step < 3:
                            page.locator("[data-btn-next-station]").click()

                    self.assertIn("79%", page.locator("[data-hud-score]").inner_text())
                    self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "3")
                    cert_panel = page.locator("[data-certificate-panel]")
                    self.assertTrue(cert_panel.is_visible())
                    self.assertEqual(cert_panel.get_attribute("data-passed"), "false")
                    self.assertEqual(page.locator("[data-generate-cert-btn]").count(), 0)
                    self.assertTrue(page.locator("[data-btn-retry]").is_visible())

                    # Click Opnieuw proberen -> full reset
                    page.locator("[data-btn-retry]").click()
                    self.assertIn("0%", page.locator("[data-hud-score]").inner_text())
                    self.assertIn("0 / 4", page.locator("[data-hud-progress]").inner_text())
                    self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
                    self.assertTrue(cert_panel.is_hidden())

                    # --- Branch B: 4 minor mistakes (-20 pts -> 80% EXACT UNLOCK) ---
                    if level == 1:
                        page.locator('[data-call-action="hangup"]').click()
                        for _ in range(4):
                            # Calling with empty/wrong number is a minor procedural error (-5)
                            page.locator('[data-dial-key="call"]').click()
                    else:
                        for _ in range(4):
                            # Attempting OOB callback before rejecting call / wrong channel is minor (-5)
                            page.locator('[data-oob-channel="chat-mobile"]').click()

                    for step in range(4):
                        self._solve_active_station(page, level)
                        if step < 3:
                            page.locator("[data-btn-next-station]").click()

                    self.assertIn("80%", page.locator("[data-hud-score]").inner_text())
                    self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "4")
                    self.assertTrue(cert_panel.is_visible())
                    self.assertEqual(cert_panel.get_attribute("data-passed"), "true")

                    student_name = "Youssef El Amrani"
                    page.locator("[data-student-name-input]").fill(student_name)
                    page.locator("[data-generate-cert-btn]").click()
                    self.assertEqual(
                        page.locator("[data-verify-code-output]").inner_text().strip(),
                        py_verify_code(level, 3, 80, student_name),
                    )
                    self.assertEqual(ext_reqs, [])
                    self.assertEqual(console_errors, [])
                    self.assertEqual(page_errors, [])
                finally:
                    ctx.close()

    def test_reset_mid_game_and_post_completion_cleans_raf_and_certificate(self) -> None:
        raf_spy = """
        window.__ACTIVE_RAF = new Set();
        const _origRaf = window.requestAnimationFrame.bind(window);
        const _origCaf = window.cancelAnimationFrame.bind(window);
        window.requestAnimationFrame = function (cb) {
            const id = _origRaf(function (ts) {
                window.__ACTIVE_RAF.delete(id);
                return cb(ts);
            });
            window.__ACTIVE_RAF.add(id);
            return id;
        };
        window.cancelAnimationFrame = function (id) {
            window.__ACTIVE_RAF.delete(id);
            return _origCaf(id);
        };
        """
        level, gpath = GAME_FILES[2]  # N3
        ctx, page, ext_reqs, console_errors, page_errors = self._new_strict_page(init_script=raf_spy)
        try:
            page.goto(f"{self.base_url}/{gpath.name}", wait_until="domcontentloaded")
            page.wait_for_selector("[data-station-container]")

            # Induce 1 error and complete station 0, advance to station 1
            page.locator('[data-unsafe-action="start-logmein"]').click()
            self._solve_active_station(page, level)
            page.locator("[data-btn-next-station]").click()
            self.assertEqual(page.locator("[data-station-container]").get_attribute("data-task-id"), "w3-n3-t2")
            # Station 1 has no canvas -> 0 active RAF handles!
            self.assertEqual(page.evaluate("window.__ACTIVE_RAF.size"), 0)
            # Clicking the matching prefix (index 0) must be rejected as a minor mistake
            page.locator('[data-hex-seg="0"]').click()
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "2")
            self.assertIn("exact overeen", page.locator("[data-feedback-banner]").inner_text())

            # Mid-game reset via [data-btn-reset]
            page.locator("[data-btn-reset]").click()
            self.assertIn("0%", page.locator("[data-hud-score]").inner_text())
            self.assertIn("0 / 4", page.locator("[data-hud-progress]").inner_text())
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
            self.assertEqual(page.locator("[data-station-container]").get_attribute("data-task-id"), "w3-n3-t1")
            self.assertLessEqual(page.evaluate("window.__ACTIVE_RAF.size"), 1)
            self.assertEqual(page.locator("[data-w3-stats-panel]").count(), 1)

            # Complete all 4 stations -> certificate visible -> post-completion reset
            for step in range(4):
                self._solve_active_station(page, level)
                if step < 3:
                    page.locator("[data-btn-next-station]").click()
            cert_panel = page.locator("[data-certificate-panel]")
            self.assertTrue(cert_panel.is_visible())

            page.locator("[data-btn-reset]").click()
            self.assertTrue(cert_panel.is_hidden())
            self.assertEqual(cert_panel.inner_html().strip(), "")
            self.assertIn("0%", page.locator("[data-hud-score]").inner_text())
            self.assertIn("0 / 4", page.locator("[data-hud-progress]").inner_text())
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
            self.assertLessEqual(page.evaluate("window.__ACTIVE_RAF.size"), 1)

            self.assertEqual(ext_reqs, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
        finally:
            ctx.close()

    def test_responsive_viewports_embed_reduced_motion_sandboxed_storage_and_file_protocol(self) -> None:
        # 1. Responsive viewports (1366x768, 768x1024, 390x844) + ?embed=true
        viewports = [
            ("desktop", {"width": 1366, "height": 768}, ""),
            ("ipad", {"width": 768, "height": 1024}, ""),
            ("mobile", {"width": 390, "height": 844}, ""),
            ("embed", {"width": 1024, "height": 700}, "?embed=true"),
        ]
        for vp_name, vp_size, query in viewports:
            ctx, page, ext_reqs, console_errors, page_errors = self._new_strict_page(viewport=vp_size)
            try:
                for level, gpath in GAME_FILES:
                    with self.subTest(level=level, viewport=vp_name):
                        page.goto(f"{self.base_url}/{gpath.name}{query}", wait_until="domcontentloaded")
                        page.wait_for_selector("[data-station-container]")

                        if vp_name == "embed":
                            self.assertEqual(page.evaluate("document.documentElement.dataset.embed"), "true")
                            self.assertTrue(page.locator(".game-header").is_hidden())
                            self.assertTrue(page.locator(".game-footer").is_hidden())
                            self.assertTrue(page.locator("h1").is_visible())

                        # Verify 0px horizontal overflow & >=44px tap targets across ALL 4 stations
                        for st_idx in range(4):
                            if st_idx > 0:
                                page.locator(f'[data-station-tab="{st_idx}"]').click()
                                page.wait_for_selector("[data-station-container]")

                            overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                            self.assertLessEqual(
                                overflow,
                                0,
                                f"Horizontal overflow {overflow}px on {gpath.name} station {st_idx} @ {vp_name}",
                            )

                            small_targets = page.evaluate(
                                """() => {
                                    const bad = [];
                                    const els = document.querySelectorAll('button, input, [role="switch"]');
                                    for (const el of els) {
                                        const r = el.getBoundingClientRect();
                                        const st = window.getComputedStyle(el);
                                        if (r.width === 0 || r.height === 0 || st.visibility === 'hidden' || st.display === 'none') continue;
                                        if (r.width < 43.5 || r.height < 43.5) {
                                            bad.push({ text: (el.innerText || el.getAttribute('aria-label') || el.tagName).slice(0, 40), w: r.width, h: r.height });
                                        }
                                    }
                                    return bad;
                                }"""
                            )
                            self.assertEqual(
                                small_targets,
                                [],
                                f"Tap targets <44px on {gpath.name} station {st_idx} @ {vp_name}: {small_targets}",
                            )

                self.assertEqual(ext_reqs, [])
                self.assertEqual(console_errors, [])
                self.assertEqual(page_errors, [])
            finally:
                ctx.close()

        # 2. prefers-reduced-motion: reduce -> 0 RAF calls AND non-blank static <canvas>
        raf_counter = """
        window.__RAF_CALLS = 0;
        const _r = window.requestAnimationFrame.bind(window);
        window.requestAnimationFrame = function (cb) {
            window.__RAF_CALLS += 1;
            return _r(cb);
        };
        """
        for level, gpath in GAME_FILES:
            with self.subTest(reduced_motion_level=level):
                ctx, page, ext_reqs, console_errors, page_errors = self._new_strict_page(
                    reduced_motion="reduce",
                    init_script=raf_counter,
                )
                try:
                    page.goto(f"{self.base_url}/{gpath.name}", wait_until="domcontentloaded")
                    page.wait_for_selector("[data-waveform-canvas]")
                    page.wait_for_timeout(120)
                    self.assertEqual(page.evaluate("window.__RAF_CALLS"), 0, "RAF must not run in reduced motion!")
                    pstats = self._canvas_pixel_stats(page)
                    self.assertGreater(pstats["nonTransparent"], 500)
                    self.assertGreaterEqual(pstats["distinctRgb"], 3)
                    self.assertEqual(ext_reqs, [])
                    self.assertEqual(console_errors, [])
                    self.assertEqual(page_errors, [])
                finally:
                    ctx.close()

        # 3. Sandboxed throwing localStorage SecurityError fallback (N2)
        storage_bomb = """
        Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('Blocked storage', 'SecurityError'); }
        });
        """
        ctx, page, ext_reqs, console_errors, page_errors = self._new_strict_page(init_script=storage_bomb)
        try:
            page.goto(f"{self.base_url}/{GAME_FILES[1][1].name}", wait_until="domcontentloaded")
            page.wait_for_selector("[data-station-container]")
            page.locator("[data-btn-mute]").click()
            self._solve_active_station(page, 2)
            self.assertIn("1 / 4", page.locator("[data-hud-progress]").inner_text())
            self.assertEqual(ext_reqs, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
        finally:
            ctx.close()

        # 4. Direct file:// protocol load (N3)
        ctx, page, ext_reqs, console_errors, page_errors = self._new_strict_page()
        try:
            file_uri = "file://" + urllib.parse.quote(str(GAME_FILES[2][1].resolve()))
            page.goto(file_uri, wait_until="domcontentloaded")
            page.wait_for_selector("[data-waveform-canvas]")
            pstats = self._canvas_pixel_stats(page)
            self.assertGreater(pstats["nonTransparent"], 500)
            self.assertEqual(ext_reqs, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
        finally:
            ctx.close()

    def test_iteration2_regressions_svg_bbox_keyboard_focus_n2_hints_and_badges(self) -> None:
        bbox_check_js = """(svgSelector) => {
            const svg = document.querySelector(svgSelector);
            if (!svg) return { found: false, issues: ['SVG not found: ' + svgSelector] };
            const issues = [];
            const texts = Array.from(svg.querySelectorAll('text'));
            for (const t of texts) {
                const tb = t.getBBox();
                const prev = t.previousElementSibling;
                if (!prev || prev.tagName.toLowerCase() !== 'rect') continue;
                const rb = prev.getBBox();
                const padL = tb.x - rb.x;
                const padR = (rb.x + rb.width) - (tb.x + tb.width);
                if (padL < 3.0 || padR < 3.0) {
                    issues.push({
                        text: t.textContent,
                        tb: { x: tb.x, w: tb.width },
                        rb: { x: rb.x, w: rb.width },
                        padL: Number(padL.toFixed(2)),
                        padR: Number(padR.toFixed(2))
                    });
                }
            }
            return { found: true, count: texts.length, issues };
        }"""

        # 1. N4: SVGTextElement.getBBox() pill bounds across initial, challenged, rejected
        #    + WCAG keyboard focus retention on role="switch" (Space/Enter) & hex segment (Enter)
        ctx, page, ext_reqs, console_errors, page_errors = self._new_strict_page()
        try:
            page.goto(f"{self.base_url}/{GAME_FILES[3][1].name}", wait_until="domcontentloaded")
            page.wait_for_selector(".w3-video-svg-wrap svg")

            for phase in ("initial", "challenged", "rejected"):
                if phase == "challenged":
                    page.locator("[data-cfo-challenge]").click()
                elif phase == "rejected":
                    page.locator('[data-cfo-action="reject_call"]').click()
                res = page.evaluate(bbox_check_js, ".w3-video-svg-wrap svg")
                self.assertTrue(res["found"])
                self.assertEqual(res["issues"], [], f"N4 CFO SVG pill overflow in state '{phase}': {res['issues']}")
                # Confirm every CFO-tile pill stays strictly inside CFO tile border (x=12..304)
                cfo_tile_escape = page.evaluate(
                    """() => {
                        const svg = document.querySelector('.w3-video-svg-wrap svg');
                        const bad = [];
                        for (const t of svg.querySelectorAll('text')) {
                            const tb = t.getBBox();
                            if (tb.x < 304 && (tb.x < 14 || tb.x + tb.width > 302)) {
                                bad.push({ text: t.textContent, x: tb.x, right: tb.x + tb.width });
                            }
                        }
                        return bad;
                    }"""
                )
                self.assertEqual(cfo_tile_escape, [], f"N4 CFO SVG text escaped tile in '{phase}': {cfo_tile_escape}")

            # Verify full requestedAmount detail remains visible in HTML panel
            self.assertIn("3 deelbetalingen", page.locator(".w3-email-excerpt").inner_text())

            # WCAG Keyboard focus retention: Space toggles switch ON & OFF without losing focus to BODY
            sw_dual = page.locator('[data-policy-toggle="dual_auth"]')
            sw_dual.focus()
            page.keyboard.press("Space")
            self.assertEqual(sw_dual.get_attribute("aria-checked"), "true")
            active_after_on = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, toggle: document.activeElement.getAttribute('data-policy-toggle') })"
            )
            self.assertEqual(active_after_on, {"tag": "BUTTON", "toggle": "dual_auth"})

            page.keyboard.press("Space")
            self.assertEqual(sw_dual.get_attribute("aria-checked"), "false")
            active_after_off = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, toggle: document.activeElement.getAttribute('data-policy-toggle') })"
            )
            self.assertEqual(active_after_off, {"tag": "BUTTON", "toggle": "dual_auth"})

            sw_oob = page.locator('[data-policy-toggle="oob_callback"]')
            sw_oob.focus()
            page.keyboard.press("Enter")
            self.assertEqual(sw_oob.get_attribute("aria-checked"), "true")
            active_oob = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, toggle: document.activeElement.getAttribute('data-policy-toggle') })"
            )
            self.assertEqual(active_oob, {"tag": "BUTTON", "toggle": "oob_callback"})

            # Switch to N4 Station 1 (address_poisoning) -> Enter on [data-hex-seg="1"] keeps focus
            page.locator('[data-station-tab="1"]').click()
            hex1 = page.locator('[data-hex-seg="1"]')
            hex1.focus()
            page.keyboard.press("Enter")
            active_hex = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, seg: document.activeElement.getAttribute('data-hex-seg') })"
            )
            self.assertEqual(active_hex, {"tag": "BUTTON", "seg": "1"})

            self.assertEqual(ext_reqs, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
        finally:
            ctx.close()

        # 2. N1: WCAG Keyboard focus retention on dialpad key after hangup + clean badge ratio
        ctx, page, ext_reqs, console_errors, page_errors = self._new_strict_page()
        try:
            page.goto(f"{self.base_url}/{GAME_FILES[0][1].name}", wait_until="domcontentloaded")
            page.wait_for_selector("[data-station-container]")

            # Inspect all N1 Station 0 clues -> badge must show exact N/N ratio (2/2)
            n1_clues = self.manifest["levels"]["1"]["tasks"][0]["clues"]
            for cl in n1_clues:
                page.locator(f'[data-clue-id="{cl["id"]}"]').click()
            stage_text = page.locator("[data-game-root]").inner_text()
            self.assertIn(f"Signalen: {len(n1_clues)}/{len(n1_clues)}", stage_text)
            self.assertNotIn("3/2", stage_text)

            # Hang up -> focus must remain inside [data-game-root] (not BODY)
            page.locator('[data-call-action="hangup"]').click()
            in_root_after_hangup = page.evaluate(
                "() => Boolean(document.querySelector('[data-game-root]').contains(document.activeElement))"
            )
            self.assertTrue(in_root_after_hangup, "Focus escaped [data-game-root] after hangup")

            # Dialpad key '0' pressed with Enter -> focus MUST stay on [data-dial-key='0']
            key0 = page.locator('[data-dial-key="0"]')
            key0.focus()
            page.keyboard.press("Enter")
            active_dial = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, dialKey: document.activeElement.getAttribute('data-dial-key') })"
            )
            self.assertEqual(active_dial, {"tag": "BUTTON", "dialKey": "0"})
            self.assertIn("0", page.locator("[data-dial-display]").inner_text())

            self.assertEqual(ext_reqs, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
        finally:
            ctx.close()

        # 3. N2: Hint budget not burned on same-station re-toggle + Scooter SVG pill getBBox + clean badges
        ctx, page, ext_reqs, console_errors, page_errors = self._new_strict_page()
        try:
            page.goto(f"{self.base_url}/{GAME_FILES[1][1].name}", wait_until="domcontentloaded")
            page.wait_for_selector("[data-station-container]")

            hint_btn = page.locator("[data-btn-hint]")
            self.assertIn("2 over", hint_btn.inner_text())
            # Open -> Hide -> Open -> Hide -> Open on Station 0 must only burn 1 hint
            hint_btn.click()  # open #1
            self.assertTrue(page.locator("[data-hint-box]").is_visible())
            self.assertEqual(hint_btn.get_attribute("data-hints-remaining"), "1")
            hint_btn.click()  # hide #1
            self.assertTrue(page.locator("[data-hint-box]").is_hidden())
            self.assertIn("al geopend", hint_btn.inner_text())
            self.assertEqual(hint_btn.get_attribute("data-hints-remaining"), "1")
            hint_btn.click()  # open #2
            self.assertTrue(page.locator("[data-hint-box]").is_visible())
            self.assertEqual(hint_btn.get_attribute("data-hints-remaining"), "1")
            hint_btn.click()  # hide #2
            self.assertTrue(page.locator("[data-hint-box]").is_hidden())
            hint_btn.click()  # open #3
            self.assertTrue(page.locator("[data-hint-box]").is_visible())
            self.assertEqual(hint_btn.get_attribute("data-hints-remaining"), "1")

            # Inspect all 3 clues on N2 Station 0 -> badge shows 3/3 (min. 2), never 3/2
            for cl in self.manifest["levels"]["2"]["tasks"][0]["clues"]:
                page.locator(f'[data-clue-id="{cl["id"]}"]').click()
            n2_s0_text = page.locator("[data-game-root]").inner_text()
            self.assertIn("3/3 (min. 2)", n2_s0_text)
            self.assertNotIn("3/2", n2_s0_text)

            # Switch to Station 1 -> hint budget still shows 1 over, and verify Scooter SVG pill bbox
            page.locator('[data-station-tab="1"]').click()
            self.assertIn("1 over", page.locator("[data-btn-hint]").inner_text())

            # Check sneaker SVG (tab 0) & scooter SVG (tab 1) pill text bounds
            res_sneaker = page.evaluate(bbox_check_js, ".w3-product-art svg")
            self.assertTrue(res_sneaker["found"])
            self.assertEqual(res_sneaker["issues"], [], f"N2 Sneaker SVG pill overflow: {res_sneaker['issues']}")

            page.locator('[data-shop-tab="1"]').click()
            res_scooter = page.evaluate(bbox_check_js, ".w3-product-art svg")
            self.assertTrue(res_scooter["found"])
            self.assertEqual(res_scooter["issues"], [], f"N2 Scooter SVG pill overflow: {res_scooter['issues']}")

            self.assertEqual(ext_reqs, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
        finally:
            ctx.close()

        # 4. N3: Clean waveform anomaly badge (3/3 (min. 2)) + AI caller avatar SVG pill getBBox
        ctx, page, ext_reqs, console_errors, page_errors = self._new_strict_page()
        try:
            page.goto(f"{self.base_url}/{GAME_FILES[2][1].name}", wait_until="domcontentloaded")
            page.wait_for_selector("[data-station-container]")

            res_ai_avatar = page.evaluate(bbox_check_js, ".w3-caller-strip svg")
            self.assertTrue(res_ai_avatar["found"])
            self.assertEqual(res_ai_avatar["issues"], [], f"N3 AI avatar SVG pill overflow: {res_ai_avatar['issues']}")

            for an in self.manifest["levels"]["3"]["tasks"][0]["waveformAnomalies"]:
                page.locator(f'[data-waveform-marker="{an["id"]}"]').click()
            n3_text = page.locator("[data-game-root]").inner_text()
            self.assertIn("Anomalieën: 3/3 (min. 2)", n3_text)
            self.assertNotIn("3/2", n3_text)
            self.assertNotIn("op n3", n3_text.lower())

            self.assertEqual(ext_reqs, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
        finally:
            ctx.close()



if __name__ == "__main__":
    unittest.main()
