"""
Milestone M2-W2 Comprehensive Unit, Build, Readability & Live Playwright Test Suite.

Covers Week 2 Practical Interactive HTML Games across all 4 MBO levels
(Features F08 & F12 — Accounts, Wachtwoorden, 2FA & KopieID):
  - src/weeks/w2/{manifest.json, style.css, engine.js}
  - games/n{1..4}-w2-accounts.html

Pure Python 3.12 stdlib unittest + playwright.sync_api (zero imports from tests/e2e/).
Never mutates repository files during test execution.
"""

from __future__ import annotations

from functools import partial
import hashlib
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
import xml.etree.ElementTree as ET


REPO_ROOT = Path(__file__).resolve().parents[2]
W2_DIR = REPO_ROOT / "src" / "weeks" / "w2"
GAMES_DIR = REPO_ROOT / "games"
BUILD_SCRIPT = REPO_ROOT / "scripts" / "build_games.py"
W2_GAMES = {lvl: GAMES_DIR / f"n{lvl}-w2-accounts.html" for lvl in (1, 2, 3, 4)}

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_games  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers: Reference FNV-1a, Script Extractor, Local Server & Text Analyzers
# ---------------------------------------------------------------------------

def py_normalize_name(name: str) -> str:
    return re.sub(r"[\s\ufeff]+", " ", name.strip().lower())


def py_verify_code(level: int, week: int, score: int, name: str) -> str:
    norm = py_normalize_name(name)
    payload = f"v1|N{level}|W{week}|{score}|{norm}|ROCVA_CYBER_WESTPOORT_2026"
    h = 0x811C9DC5
    for b in payload.encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    folded = ((h >> 16) ^ (h & 0xFFFF)) & 0xFFFF
    return f"ROCVA-N{level}-W{week}-{score}-{folded:04X}"


def strip_html_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", ". ", text)


def split_dutch_sentences(text: str) -> list[str]:
    clean = strip_html_tags(text)
    parts = re.split(r"[.!?]+", clean)
    return [p.strip() for p in parts if p.strip()]


def sentence_word_count(sentence: str) -> int:
    return len([w for w in re.split(r"\s+", sentence.strip()) if w])


def tokenize_dutch(text: str) -> set[str]:
    cleaned = re.sub(r"mbo\s+niveau\s+[1-4]\s*(\([^)]*\))?", " ", text.lower())
    return set(re.findall(r"[a-zà-ÿ0-9]{3,}", cleaned))


def jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    return len(a & b) / len(union) if union else 0.0


class _ScriptExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self._in_script = False
        self._cur_id = ""
        self._buf: list[str] = []
        self.scripts: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "script":
            self._in_script = True
            attr_map = dict(attrs)
            self._cur_id = attr_map.get("id") or ""
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self._in_script:
            self.scripts.append((self._cur_id, "".join(self._buf)))
            self._in_script = False
            self._cur_id = ""
            self._buf = []


class _QuietHandler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class _LocalHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 64


def _is_allowed_offline_url(url: str, port: int) -> bool:
    u = url.lower()
    if u.startswith(("data:", "blob:", "about:")):
        return True
    if u.startswith((f"http://127.0.0.1:{port}/", f"http://127.0.0.1:{port}", f"ws://127.0.0.1:{port}/")):
        return True
    return False


# ---------------------------------------------------------------------------
# Class 1: Manifest Schema, Curriculum Alignment, Incidents & N1 Readability
# ---------------------------------------------------------------------------

class TestM2W2ManifestCurriculumAndReadability(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest_path = W2_DIR / "manifest.json"
        cls.manifest = json.loads(cls.manifest_path.read_text(encoding="utf-8"))

    def test_w2_source_and_built_files_exist_utf8(self) -> None:
        required = [
            W2_DIR / "manifest.json",
            W2_DIR / "style.css",
            W2_DIR / "engine.js",
            W2_GAMES[1],
            W2_GAMES[2],
            W2_GAMES[3],
            W2_GAMES[4],
        ]
        for path in required:
            self.assertTrue(path.is_file(), f"Missing required Week 2 file: {path}")
            content = path.read_text(encoding="utf-8")
            self.assertGreater(len(content), 500, f"Unexpectedly trivial file: {path}")

    def test_manifest_schema_and_canonical_week2_metadata(self) -> None:
        errs = build_games.validate_manifest(self.manifest, 2, require_canonical_slug=True)
        self.assertEqual(errs, [], f"validate_manifest failed: {errs}")
        self.assertEqual(self.manifest["week"], 2)
        self.assertEqual(self.manifest["slug"], "accounts")
        self.assertEqual(
            self.manifest["themeRule"],
            "Deel nooit je bankgegevens, identiteitsbewijs, wachtwoorden of inlogcodes.",
        )

        expected_titles = {
            "1": "Wachtwoord-Kluis & School-PC Veilig",
            "2": "Kraak-Lab, 2FA & KopieID-Werkbank",
            "3": "Account-Herstel, 2FA & KopieID BPV",
            "4": "IAM-Audit, M365/RDP-Hardening & Least Privilege",
        }
        for lvl_key, title in expected_titles.items():
            lvl = self.manifest["levels"][lvl_key]
            self.assertEqual(lvl["gameTitle"], title)
            self.assertEqual(lvl["passThreshold"], 80)
            self.assertEqual(len(lvl["tasks"]), 4, f"Level {lvl_key} should have 4 practical stations")
            fw = lvl["frameworks"]
            self.assertTrue(fw.get("mboRaad"))
            self.assertTrue(fw.get("digComp"))
            self.assertTrue(fw.get("sbb"))
            self.assertTrue(fw.get("burgerschap"))
            leerdoel_text = " ".join(lvl["leerdoelen"]).lower()
            self.assertIn("herkennen", leerdoel_text)
            self.assertIn("voorkomen", leerdoel_text)
            self.assertRegex(leerdoel_text, r"\b(handelen|melden)\b")

    def test_week2_incidents_meldpunten_and_no_foreign_agencies(self) -> None:
        node_code = (
            "global.window = {}; "
            "require('./src/shared/curriculum-data.js'); "
            "const ids = window.ROCVA_CURRICULUM.incidents.map(i => i.id); "
            "console.log(JSON.stringify(ids));"
        )
        proc = subprocess.run(
            ["node", "-e", node_code],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
        known_ids = set(json.loads(proc.stdout))

        expected_incidents = {
            "1": ["hof-van-twente-2020"],
            "2": ["hof-van-twente-2020", "ggd-coronit-2021"],
            "3": ["hof-van-twente-2020", "ggd-coronit-2021", "politie-m365-2024"],
            "4": ["hof-van-twente-2020", "ggd-coronit-2021", "politie-m365-2024", "dnc-hack-vs"],
        }
        for lvl_key, exp in expected_incidents.items():
            inc_ids = self.manifest["levels"][lvl_key]["incidentIds"]
            self.assertEqual(inc_ids, exp)
            for iid in inc_ids:
                self.assertIn(iid, known_ids, f"Unknown incidentId: {iid}")

        combined_w2 = (
            self.manifest_path.read_text(encoding="utf-8")
            + "\n"
            + (W2_DIR / "engine.js").read_text(encoding="utf-8")
        )
        self.assertRegex(combined_w2, re.compile(r"\bkopieid\b", re.IGNORECASE))
        self.assertRegex(combined_w2, re.compile(r"checkjehack\.nl", re.IGNORECASE))
        self.assertRegex(combined_w2, re.compile(r"088[\s-]*900\s*1000"))
        self.assertRegex(combined_w2, re.compile(r"0900[\s-]*8844"))

        for forbidden in (r"\bbel\s+911\b", r"\baction\s+fraud\b", r"ftc\.gov", r"ic3\.gov"):
            self.assertNotRegex(
                combined_w2,
                re.compile(forbidden, re.IGNORECASE),
                f"Forbidden non-Dutch agency matched: {forbidden}",
            )

    def test_four_level_manifest_differentiation_and_n1_12_word_cap(self) -> None:
        task_hashes: set[str] = set()
        for lvl_key in ("1", "2", "3", "4"):
            lvl = self.manifest["levels"][lvl_key]
            h = hashlib.sha256(json.dumps(lvl["tasks"], sort_keys=True).encode("utf-8")).hexdigest()
            task_hashes.add(h)
        self.assertEqual(len(task_hashes), 4, "All 4 MBO levels must have distinct tasks payloads")

        self.assertIn("1F", self.manifest["levels"]["1"]["taalniveau"])
        self.assertIn("2F", self.manifest["levels"]["2"]["taalniveau"])
        self.assertIn("2F", self.manifest["levels"]["3"]["taalniveau"])
        self.assertIn("3F", self.manifest["levels"]["4"]["taalniveau"])

        sc1 = self.manifest["levels"]["1"]["scaffolding"]
        sc2 = self.manifest["levels"]["2"]["scaffolding"]
        sc3 = self.manifest["levels"]["3"]["scaffolding"]
        sc4 = self.manifest["levels"]["4"]["scaffolding"]
        self.assertTrue(sc1["hintsEnabled"] and sc1["readAloud"] and sc1["maxHints"] >= 5)
        self.assertTrue(sc2["hintsEnabled"] and not sc2["readAloud"])
        self.assertFalse(sc3["hintsEnabled"] or sc3["readAloud"])
        self.assertFalse(sc4["hintsEnabled"] or sc4["readAloud"])
        self.assertEqual(sc3["maxHints"], 0)
        self.assertEqual(sc4["maxHints"], 0)

        n1_json_str = json.dumps(self.manifest["levels"]["1"], ensure_ascii=False)
        self.assertNotRegex(
            n1_json_str,
            re.compile(r"\b(RBAC|DMARC|DKIM|Return-Path|NEN\s*7510|NIS2)\b", re.IGNORECASE),
            "N1 manifest must not contain N4 jargon",
        )

        # Strict N1 <= 12 words per sentence check
        skip_keys = {
            "id", "type", "frameworks", "incidentIds", "requiredRedact",
            "mustKeepVisible", "card", "defaultDate", "pairingCode",
            "clockTime", "category", "correctAction", "key", "value",
            "word", "taalniveau", "levelName", "gameTitle",
        }

        def walk_prose(obj: object, path: str) -> list[tuple[str, str]]:
            out: list[tuple[str, str]] = []
            if isinstance(obj, str):
                out.append((path, obj))
            elif isinstance(obj, list):
                for idx, item in enumerate(obj):
                    out.extend(walk_prose(item, f"{path}[{idx}]"))
            elif isinstance(obj, dict):
                for k, v in obj.items():
                    if k in skip_keys:
                        continue
                    out.extend(walk_prose(v, f"{path}.{k}"))
            return out

        offenders: list[tuple[int, str, str]] = []
        for path, text in walk_prose(self.manifest["levels"]["1"], "N1"):
            for sent in split_dutch_sentences(text):
                wc = sentence_word_count(sent)
                if wc > 12:
                    offenders.append((wc, path, sent))
        self.assertEqual(offenders, [], f"N1 sentences exceeding 12 words: {offenders}")

    def test_no_valkuil_spoilers_n2_mfa_call_alignment_and_engine_craft(self) -> None:
        # 1. Zero literal 'VALKUIL' answer spoilers in student-visible option labels/titles/details
        spoilers: list[str] = []
        for lvl_key, lvl in self.manifest["levels"].items():
            for task in lvl["tasks"]:
                for list_key in ("switches", "policyToggles", "wordTiles", "presets", "factors", "hazards", "upgradeOptions"):
                    for item in task.get(list_key, []):
                        for field in ("label", "title", "detail"):
                            val = str(item.get(field, ""))
                            if "valkuil" in val.lower():
                                spoilers.append(f"N{lvl_key}.{task['id']}.{list_key}.{field}: {val}")
                extra = task.get("extraCheck") or {}
                for opt in extra.get("options", []):
                    for field in ("label", "title", "detail"):
                        val = str(opt.get(field, ""))
                        if "valkuil" in val.lower():
                            spoilers.append(f"N{lvl_key}.{task['id']}.extraCheck.options.{field}: {val}")
        self.assertEqual(spoilers, [], f"Visible VALKUIL answer spoilers found: {spoilers}")

        # 2. N2 Station 2 Prompt 3 aligns unambiguously as a voice call for 'hangup' action
        n2_mfa = next(t for t in self.manifest["levels"]["2"]["tasks"] if t["id"] == "w2-n2-mfa-defense")
        p3 = next(p for p in n2_mfa["prompts"] if p["id"] == "n2-mfa-3")
        self.assertEqual(p3["correctAction"], "hangup")
        self.assertIn("oproep", (p3["app"] + " " + p3["device"]).lower())

        # 3. Engine SoundFX cues, WCAG AA canvas danger text accent, and zero crude mid-word slicing
        engine_js = (W2_DIR / "engine.js").read_text(encoding="utf-8")
        valid_cues = {"click", "inspect", "success", "error", "alert", "ring", "fanfare"}
        used_cues = set(re.findall(r"SoundFX\.play\(\s*['\"]([a-z]+)['\"]\s*\)", engine_js))
        self.assertTrue(used_cues.issubset(valid_cues), f"Invalid SoundFX cues: {used_cues - valid_cues}")
        self.assertNotIn("SoundFX.play(preset.safe ? 'success' : 'warning')", engine_js)
        self.assertIn("textAccent = '#FCA5A5'", engine_js)
        for bad_slice in (".slice(0, 14)", ".slice(0, 26)", ".slice(0, 38)"):
            self.assertNotIn(bad_slice, engine_js, f"Mid-word truncation slice found: {bad_slice}")


# ---------------------------------------------------------------------------
# Class 2: Build Reproducibility, Zero-CDN Compliance & JS Syntax Checks
# ---------------------------------------------------------------------------

class TestM2W2BuildZeroCdnAndJsSyntax(unittest.TestCase):
    def test_build_games_weeks_2_check_and_reproducibility(self) -> None:
        chk = subprocess.run(
            [sys.executable, str(BUILD_SCRIPT), "--weeks", "2", "--check-only", "--verbose"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(chk.returncode, 0, f"--check-only failed:\n{chk.stdout}\n{chk.stderr}")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_out = Path(tmpdir) / "games"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(BUILD_SCRIPT),
                    "--weeks",
                    "2",
                    "--out-dir",
                    str(tmp_out),
                    "--check",
                    "--verbose",
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, f"Temp build --check failed:\n{proc.stdout}\n{proc.stderr}")
            for lvl, repo_game in W2_GAMES.items():
                rebuilt = tmp_out / repo_game.name
                self.assertTrue(rebuilt.is_file(), f"Rebuilt file missing: {rebuilt}")
                self.assertEqual(
                    repo_game.read_bytes(),
                    rebuilt.read_bytes(),
                    f"{repo_game.name} is out of sync with src/weeks/w2/*",
                )

    def test_style_css_zero_cdn_and_rocva_compliance(self) -> None:
        css = (W2_DIR / "style.css").read_text(encoding="utf-8")
        low = css.lower()
        for forbidden in ("@import", "http://", "https://", "fonts.googleapis", "cdn.", "</style", "--rocva-", "@media print"):
            self.assertNotIn(forbidden, low, f"Forbidden token '{forbidden}' in src/weeks/w2/style.css")
        self.assertIn("--roc-", css)

    def test_node_check_engine_and_all_compiled_inline_scripts(self) -> None:
        proc = subprocess.run(
            ["node", "--check", str(W2_DIR / "engine.js")],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"node --check engine.js failed:\n{proc.stderr}")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            for lvl, game_file in W2_GAMES.items():
                extractor = _ScriptExtractor()
                extractor.feed(game_file.read_text(encoding="utf-8"))
                self.assertGreaterEqual(len(extractor.scripts), 5, f"Too few scripts in {game_file.name}")

                found_cfg = False
                for idx, (sid, body) in enumerate(extractor.scripts):
                    js_file = tmp_path / f"n{lvl}_script_{idx}.js"
                    js_file.write_text(body, encoding="utf-8")
                    chk = subprocess.run(
                        ["node", "--check", str(js_file)],
                        cwd=str(REPO_ROOT),
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(
                        chk.returncode,
                        0,
                        f"node --check failed for {game_file.name} script #{idx} ({sid}):\n{chk.stderr}",
                    )
                    if sid == "rocva-game-config":
                        found_cfg = True
                        m = re.search(r"window\.GAME_CONFIG\s*=\s*(\{[\s\S]*\})\s*;?", body)
                        self.assertIsNotNone(m, f"GAME_CONFIG missing in {game_file.name}")
                        cfg = json.loads(m.group(1))
                        self.assertEqual(cfg["level"], lvl)
                        self.assertEqual(cfg["week"], 2)
                        self.assertEqual(cfg["passThreshold"], 80)
                self.assertTrue(found_cfg, f"rocva-game-config script not found in {game_file.name}")


# ---------------------------------------------------------------------------
# Class 3: Live Headless Chromium Playwright Tests (All 4 Levels)
# ---------------------------------------------------------------------------

class TestM2W2PlaywrightLiveGames(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from playwright.sync_api import sync_playwright

        handler = partial(_QuietHandler, directory=str(REPO_ROOT))
        cls.httpd = _LocalHTTPServer(("127.0.0.1", 0), handler)
        cls.port = cls.httpd.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.server_thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.server_thread.start()

        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(
            headless=True,
            args=["--disable-dev-shm-usage", "--disable-gpu"],
        )
        cls._shared_contexts: dict[tuple[int, int, bool], tuple[object, list[list[str]]]] = {}

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            for ctx, _sink in list(cls._shared_contexts.values()):
                try:
                    ctx.unroute_all(behavior="ignoreErrors")
                except Exception:
                    pass
                try:
                    ctx.close()
                except Exception:
                    pass
            cls._shared_contexts.clear()
            cls.browser.close()
        finally:
            try:
                cls.pw.stop()
            finally:
                cls.httpd.shutdown()
                cls.httpd.server_close()

    def _create_routed_context(
        self,
        *,
        viewport: dict[str, int],
        has_touch: bool,
        reduced_motion: str,
    ) -> tuple[object, list[list[str]]]:
        ctx = self.browser.new_context(
            viewport=viewport,
            has_touch=has_touch,
            reduced_motion=reduced_motion,
        )
        blocked_sink: list[list[str]] = [[]]

        def handle_route(route) -> None:
            url = route.request.url
            if _is_allowed_offline_url(url, self.port):
                route.continue_()
            else:
                blocked_sink[0].append(url)
                route.abort("blockedbyclient")

        def handle_ws(ws) -> None:
            if not _is_allowed_offline_url(ws.url, self.port):
                blocked_sink[0].append(ws.url)
                ws.close()

        ctx.route("**/*", handle_route)
        ctx.route_web_socket("**/*", handle_ws)
        return ctx, blocked_sink

    def _open_strict_page(
        self,
        rel_url: str,
        *,
        viewport: dict[str, int],
        has_touch: bool = False,
        reduced_motion: str = "no-preference",
        init_script: str | None = None,
    ):
        isolated = (init_script is not None) or (reduced_motion != "no-preference")
        if isolated:
            ctx, blocked_sink = self._create_routed_context(
                viewport=viewport,
                has_touch=has_touch,
                reduced_motion=reduced_motion,
            )
        else:
            key = (viewport["width"], viewport["height"], bool(has_touch))
            cached = self._shared_contexts.get(key)
            if cached is None:
                cached = self._create_routed_context(
                    viewport=viewport,
                    has_touch=has_touch,
                    reduced_motion="no-preference",
                )
                self._shared_contexts[key] = cached
            ctx, blocked_sink = cached

        blocked: list[str] = []
        blocked_sink[0] = blocked
        console_errors: list[str] = []
        page_errors: list[str] = []

        page = ctx.new_page()
        try:
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            if init_script:
                page.add_init_script(init_script)
            page.goto(f"{self.base_url}/{rel_url}", wait_until="load", timeout=20000)
            return (ctx, page, isolated), page, blocked, console_errors, page_errors
        except Exception:
            try:
                page.close()
            finally:
                if isolated:
                    try:
                        ctx.unroute_all(behavior="ignoreErrors")
                    finally:
                        ctx.close()
            raise

    @staticmethod
    def _close_ctx(handle) -> None:
        ctx, page, isolated = handle
        try:
            if not isolated:
                try:
                    page.evaluate("() => { try { localStorage.clear(); sessionStorage.clear(); } catch (e) {} }")
                except Exception:
                    pass
            page.close()
        finally:
            if isolated:
                try:
                    ctx.unroute_all(behavior="ignoreErrors")
                finally:
                    ctx.close()

    def _assert_min_touch_targets(self, page, label: str) -> None:
        violations = page.evaluate("""() => {
            const sels = "button, a[href], input, select, [role='button']";
            const els = Array.from(document.querySelectorAll(sels));
            const bad = [];
            for (const el of els) {
                if (el.tagName === 'INPUT' && el.type === 'hidden') continue;
                const cs = window.getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility !== 'visible' || parseFloat(cs.opacity) === 0) continue;
                const r = el.getBoundingClientRect();
                if (r.width === 0 && r.height === 0) continue;
                if (r.right <= 0 || r.bottom <= 0) continue;
                if (r.width <= 1 && r.height <= 1 && cs.overflow === 'hidden') continue;
                if (r.width < 43.5 || r.height < 43.5) {
                    bad.push({
                        tag: el.tagName,
                        role: el.getAttribute('role') || '',
                        field: el.getAttribute('data-id-field') || el.getAttribute('data-pc-hotspot') || '',
                        text: (el.textContent || '').trim().slice(0, 40),
                        w: Math.round(r.width * 10) / 10,
                        h: Math.round(r.height * 10) / 10
                    });
                }
            }
            return bad;
        }""")
        self.assertEqual(violations, [], f"Touch-target <44px violations ({label}): {violations}")

    def _assert_no_hover_only_clues(self, page, label: str) -> None:
        result = page.evaluate("""() => {
            const issues = [];
            const main = document.querySelector('main') || document.body;
            for (const el of main.querySelectorAll('[title]')) {
                if (el.tagName === 'IFRAME') continue;
                issues.push('title attr on ' + el.tagName + ': ' + el.getAttribute('title'));
            }
            const fallbackRe = /:focus|:focus-visible|:focus-within|:active|\\[aria-expanded=["']?true["']?\\]|\\[data-open|\\[data-state=["']?open["']?\\]|\\.open|\\.is-open|\\.active|\\.visible|\\.show|\\.expanded|\\.revealed/i;
            function checkRules(rules) {
                for (const rule of rules) {
                    if (rule.cssRules) { checkRules(rule.cssRules); continue; }
                    if (!rule.selectorText || !rule.selectorText.includes(':hover')) continue;
                    const sel = rule.selectorText;
                    if (fallbackRe.test(sel)) continue;
                    const pseudo = /:hover::?(before|after)/i.test(sel);
                    const content = rule.style ? rule.style.getPropertyValue('content') : '';
                    if (pseudo && content && content !== 'none' && content !== '""' && content !== "''") {
                        issues.push('hover-only pseudo content: ' + sel);
                    }
                    if (/:hover\\s*[>+~\\s]+/.test(sel)) {
                        const disp = rule.style.getPropertyValue('display');
                        const vis = rule.style.getPropertyValue('visibility');
                        const op = rule.style.getPropertyValue('opacity');
                        if ((disp && disp !== 'none') || vis === 'visible' || (op && parseFloat(op) > 0)) {
                            issues.push('hover-only reveal rule: ' + sel);
                        }
                    }
                }
            }
            for (const sheet of Array.from(document.styleSheets)) {
                try { checkRules(sheet.cssRules || []); } catch (e) {}
            }
            return issues;
        }""")
        self.assertEqual(result, [], f"Hover-only clue violations ({label}): {result}")

    def _assert_canvas_non_blank(self, page, label: str) -> dict:
        data = page.evaluate("""() => {
            const c = document.querySelector('[data-game-root] canvas');
            if (!c) return { found: false };
            const r = c.getBoundingClientRect();
            const ctx = c.getContext('2d');
            const img = ctx.getImageData(0, 0, c.width, c.height).data;
            let nonTransparent = 0;
            const colors = new Set();
            const stepX = Math.max(1, Math.floor(c.width / 32));
            const stepY = Math.max(1, Math.floor(c.height / 32));
            let acc = 0;
            for (let y = 0; y < c.height; y += stepY) {
                for (let x = 0; x < c.width; x += stepX) {
                    const idx = (y * c.width + x) * 4;
                    const a = img[idx + 3];
                    if (a > 0) {
                        nonTransparent++;
                        colors.add((img[idx] >> 4) + ',' + (img[idx + 1] >> 4) + ',' + (img[idx + 2] >> 4));
                    }
                    acc = ((acc * 31) + img[idx] + img[idx + 1] * 3 + img[idx + 2] * 7 + a) >>> 0;
                }
            }
            return {
                found: true,
                cssW: r.width,
                cssH: r.height,
                pixelW: c.width,
                pixelH: c.height,
                nonTransparent,
                distinctColors: colors.size,
                digest: acc
            };
        }""")
        self.assertTrue(data["found"], f"No canvas found ({label})")
        self.assertGreaterEqual(data["cssW"], 180, f"Canvas width <180 ({label})")
        self.assertGreaterEqual(data["cssH"], 80, f"Canvas height <80 ({label})")
        self.assertGreater(data["nonTransparent"], 0, f"Canvas blank ({label})")
        self.assertGreaterEqual(data["distinctColors"], 3, f"Canvas <3 distinct colors ({label})")
        return data

    def _complete_station_1(self, page, level: int) -> None:
        inp = page.locator("[data-w2-pw-input]")
        inp.fill("olifant-fiets-gitaar-kompas-84!")
        if level == 2:
            for aid in ("canvas", "insta", "bank"):
                page.locator(f'[data-w2-unique-account="{aid}"]').click()
        if level == 4:
            page.locator('[data-w2-policy-toggle="legacy_rotate_30d"]').click()
            page.locator('[data-w2-policy-toggle="ncsc_passphrase_30"]').click()
            page.locator('[data-w2-policy-toggle="fido2_mfa_admins"]').click()
        page.locator("[data-w2-verify-pw]").click()
        page.locator("[data-w2-next-station]").first.click()

    def _complete_station_2(self, page, level: int, *, test_trap: bool = False, check_mfa_svg: bool = False) -> None:
        if level in (1, 2, 3):
            if test_trap:
                err_before = int(page.locator("[data-hud-errors]").inner_text().strip())
                page.locator('[data-w2-factor-tile="pw"]').click()
                page.locator('[data-w2-factor-tile="pin"]').click()
                page.locator("[data-w2-pair-factors]").click()
                err_after = int(page.locator("[data-hud-errors]").inner_text().strip())
                self.assertEqual(err_after, err_before + 1, f"N{level} should reject weet+weet 2FA")
                page.locator('[data-w2-factor-tile="pin"]').click()
                page.locator('[data-w2-factor-tile="app"]').click()
            else:
                page.locator('[data-w2-factor-tile="pw"]').click()
                page.locator('[data-w2-factor-tile="app"]').click()
            page.locator("[data-w2-pair-factors]").click()
            page.locator('[data-w2-pair-code="482917"]').click()

            expected_svg_fragments = {
                1: [
                    ["ROCvA Canvas", "Amsterdam (jouw lokaal)", "Jouw school-laptop"],
                    ["Nep-Helpdesk Belletje", "Telefoonoproep", "Jij bent niet aan het inloggen."],
                ],
                2: [
                    ["ROCvA Stage-Portaal", "Stage-Chromebook (ChromeOS)"],
                    ["Boekarest (Roemenië)", "IP 89.33.14.9", "Onbekende Windows-pc"],
                    ["WhatsApp-oproep", "Inkomende spraakoproep (onbekend nr)", "6-cijferige 2FA-code"],
                ],
                3: [
                    ["Stage-laptop (Windows 11 — vertrouwd)", "Amsterdam-Westpoort (NL)"],
                    ["Warschau (PL) — IP 185.107.56.14", "MFA-Fatigue: aanvaller spamt push-meldingen"],
                    ["Inkomende spraakoproep", "Beller vraagt naar je 6-cijferige TOTP-code"],
                ],
            }

            actions = (
                ["approve", "hangup"]
                if level == 1
                else (["approve", "block", "hangup"] if level == 2 else ["approve", "block", "hangup"])
            )
            for idx_p, act in enumerate(actions):
                if check_mfa_svg:
                    svg_txt = re.sub(r"\s+", " ", page.locator(".w2-mfa-svg").text_content() or "").strip()
                    for frag in expected_svg_fragments[level][idx_p]:
                        self.assertIn(frag, svg_txt, f"N{level} MFA SVG prompt {idx_p + 1} truncated '{frag}': {svg_txt}")
                page.locator("[data-w2-inspect-mfa]").first.click()
                page.locator(f'[data-w2-mfa-action="{act}"]').click()
            if level == 3:
                page.locator('[data-w2-passkey-toggle="number_matching"]').click()
                page.locator('[data-w2-passkey-toggle="report_ict"]').click()
                page.locator("[data-w2-verify-mfa-upgrade]").click()
        else:
            for sid in ("rdp_vpn", "admin_passphrase_backup", "m365_fido2", "gal_hardening"):
                page.locator(f'[data-w2-hardening-toggle="{sid}"]').click()
            page.locator("[data-w2-verify-hardening]").click()
        page.locator("[data-w2-next-station]").first.click()

    def _complete_station_3(self, page, level: int) -> None:
        if level in (1, 2):
            hazards = ["browser-save", "active-session", "screen-lock"]
            if level == 2:
                hazards.insert(2, "sticky-note")
            for hid in hazards:
                page.locator(f'[data-pc-hotspot="{hid}"]').click()
                page.locator('[data-w2-pc-action="safe"]').click()
        elif level == 3:
            page.locator("[data-w2-breach-scan]").click()
            page.locator('[data-w2-session-toggle="sess-moscow"]').click()
            page.locator('[data-w2-session-toggle="sess-vpn"]').click()
            page.locator('[data-w2-rule-toggle="rule-exfil"]').click()
            page.locator("[data-w2-recovery-remove]").click()
            page.locator("[data-w2-rotate-creds]").click()
            page.locator("[data-w2-verify-cleanup]").click()
        else:
            for cell in (
                "balie:all_bsn",
                "balie:bulk_export",
                "callcenter:all_bsn",
                "callcenter:bulk_export",
                "fg:bulk_export",
                "iam_admin:all_bsn",
                "iam_admin:bulk_export",
            ):
                page.locator(f'[data-w2-rbac-cell="{cell}"]').click()
            page.locator("[data-w2-verify-rbac]").click()
        page.locator("[data-w2-next-station]").first.click()

    def _complete_station_4(self, page, level: int) -> None:
        req = ["bsn", "docNumber", "mrz"] if level in (1, 2) else ["bsn", "docNumber", "mrz", "photo"]
        for field in req:
            page.locator(f'[data-id-field="{field}"]').click()
        page.locator("[data-w2-wm-purpose]").fill("Stage ROCvA Westpoort")
        page.locator("[data-w2-wm-date]").fill("02-12-2026")
        page.locator("[data-w2-stamp-wm]").click()

        if level == 2:
            page.locator('[data-w2-idloan="refuse"]').click()
        elif level == 3:
            page.locator('[data-w2-report-chip="cmi"]').click()
            page.locator('[data-w2-report-chip="politie"]').click()
        elif level == 4:
            page.locator('[data-w2-avg-chip="dataminimalisatie"]').click()
            page.locator('[data-w2-avg-chip="ap_72u"]').click()
        page.locator("[data-w2-verify-kopieid]").click()

    def test_all_4_levels_shell_a11y_viewports_and_embed_mode(self) -> None:
        configs = [
            ("desktop", {"width": 1366, "height": 768}, False, ""),
            ("ipad", {"width": 768, "height": 1024}, True, ""),
            ("embed", {"width": 1024, "height": 768}, False, "?embed=true"),
            ("mobile", {"width": 390, "height": 844}, True, ""),
        ]
        for lvl in (1, 2, 3, 4):
            for mode, vp, touch, query in configs:
                rel = f"games/n{lvl}-w2-accounts.html{query}"
                label = f"N{lvl}-{mode}"
                ctx, page, blocked, c_errs, p_errs = self._open_strict_page(
                    rel, viewport=vp, has_touch=touch
                )
                try:
                    doc = page.evaluate("""() => ({
                        lang: document.documentElement.lang,
                        charset: document.characterSet,
                        title: document.title,
                        desc: (document.querySelector('meta[name="description"]') || {}).content || '',
                        h1Count: document.querySelectorAll('h1').length,
                        headerCount: document.querySelectorAll('header').length,
                        mainCount: document.querySelectorAll('main').length,
                        levelAttr: document.querySelector('[data-game-level]')?.getAttribute('data-game-level'),
                        weekAttr: document.querySelector('[data-game-week]')?.getAttribute('data-game-week'),
                        radioCount: document.querySelectorAll('input[type="radio"]').length,
                        feedbackLive: document.querySelector('[data-feedback-banner]')?.getAttribute('aria-live'),
                        certHidden: document.querySelector('[data-certificate-panel]')?.hidden,
                        embedAttr: document.documentElement.dataset.embed || '',
                        headerHidden: window.getComputedStyle(document.querySelector('header')).display === 'none',
                        docOverflow: document.documentElement.scrollWidth - window.innerWidth,
                        bodyOverflow: document.body.scrollWidth - window.innerWidth
                    })""")
                    self.assertEqual(doc["lang"].lower(), "nl", label)
                    self.assertEqual(doc["charset"].upper(), "UTF-8", label)
                    self.assertTrue(doc["title"], label)
                    self.assertTrue(doc["desc"], label)
                    self.assertEqual(doc["h1Count"], 1, label)
                    self.assertGreaterEqual(doc["headerCount"], 1, label)
                    self.assertEqual(doc["mainCount"], 1, label)
                    self.assertEqual(doc["levelAttr"], str(lvl), label)
                    self.assertEqual(doc["weekAttr"], "2", label)
                    self.assertEqual(doc["radioCount"], 0, f"Passive radio MCQ forbidden ({label})")
                    self.assertEqual(doc["feedbackLive"], "polite", label)
                    self.assertTrue(doc["certHidden"], label)
                    self.assertLessEqual(doc["docOverflow"], 0, f"Horizontal overflow doc ({label}): {doc['docOverflow']}")
                    self.assertLessEqual(doc["bodyOverflow"], 0, f"Horizontal overflow body ({label}): {doc['bodyOverflow']}")

                    if mode == "embed":
                        self.assertEqual(doc["embedAttr"], "true", label)
                        self.assertTrue(doc["headerHidden"], label)
                        self.assertTrue(page.locator("h1").is_visible(), label)
                        self.assertTrue(page.locator("[data-game-root]").is_visible(), label)

                    self._assert_min_touch_targets(page, label)
                    self._assert_no_hover_only_clues(page, label)

                    # Open explanation drawer and verify Dutch theory + real incidents
                    toggle = page.locator("[data-explanation-toggle]")
                    self.assertEqual(toggle.get_attribute("aria-expanded"), "false", label)
                    toggle.click()
                    self.assertEqual(toggle.get_attribute("aria-expanded"), "true", label)
                    drawer_txt = page.locator("[data-explanation-drawer]").inner_text()
                    self.assertIn("Hof van Twente", drawer_txt, label)
                    self.assertIn("KopieID", drawer_txt, label)
                    self.assertNotIn("undefined", drawer_txt.lower(), f"Literal 'undefined' in drawer ({label})")
                    if lvl == 1:
                        self.assertIn("Klik niet zomaar op een link.", drawer_txt, label)
                    else:
                        self.assertIn("Eerst checken, dan klikken.", drawer_txt, label)
                        self.assertIn("Spoed of dreiging", drawer_txt, label)
                        self.assertIn("Geheimhouding", drawer_txt, label)

                    self.assertEqual(blocked, [], f"Blocked external URLs ({label}): {blocked}")
                    self.assertEqual(c_errs, [], f"Console errors ({label}): {c_errs}")
                    self.assertEqual(p_errs, [], f"Page errors ({label}): {p_errs}")
                finally:
                    self._close_ctx(ctx)

    def test_localstorage_security_error_and_reduced_motion_all_levels(self) -> None:
        getter_stub = """
            Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('Blocked by sandbox', 'SecurityError'); }
            });
        """
        methods_stub = """
            const throwingStorage = {
                getItem() { throw new DOMException('Blocked', 'SecurityError'); },
                setItem() { throw new DOMException('Blocked', 'SecurityError'); },
                removeItem() { throw new DOMException('Blocked', 'SecurityError'); },
                clear() { throw new DOMException('Blocked', 'SecurityError'); },
                key() { throw new DOMException('Blocked', 'SecurityError'); },
                get length() { throw new DOMException('Blocked', 'SecurityError'); }
            };
            Object.defineProperty(window, 'localStorage', { configurable: true, get: () => throwingStorage });
        """
        raf_probe = """
            window.__W2_RAF_CALLS = 0;
            const _origRaf = window.requestAnimationFrame;
            window.requestAnimationFrame = function(cb) {
                window.__W2_RAF_CALLS += 1;
                return _origRaf.call(window, cb);
            };
        """

        for lvl in (1, 2, 3, 4):
            rel = f"games/n{lvl}-w2-accounts.html"
            for stub_name, script in (("getter", getter_stub), ("methods", methods_stub)):
                ctx, page, blocked, c_errs, p_errs = self._open_strict_page(
                    rel, viewport={"width": 1366, "height": 768}, init_script=script
                )
                try:
                    persistent = page.evaluate("() => window.ROCvACyber.SafeStorage.isPersistent()")
                    self.assertFalse(persistent, f"N{lvl} {stub_name} should fall back to memory")
                    page.locator("[data-w2-pw-input]").fill("Welkom2020")
                    self._assert_canvas_non_blank(page, f"N{lvl}-{stub_name}")
                    self.assertEqual(blocked, [])
                    self.assertEqual(c_errs, [])
                    self.assertEqual(p_errs, [])
                finally:
                    self._close_ctx(ctx)

            # prefers-reduced-motion: reduce -> 0 continuous RAF calls + crisp non-blank canvas
            ctx, page, blocked, c_errs, p_errs = self._open_strict_page(
                rel,
                viewport={"width": 1366, "height": 768},
                reduced_motion="reduce",
                init_script=raf_probe,
            )
            try:
                page.locator("[data-w2-pw-input]").fill("Welkom2020")
                page.locator("[data-w2-run-crack]").click()
                page.wait_for_timeout(150)
                self._assert_canvas_non_blank(page, f"N{lvl}-reduced-motion")
                raf_calls = page.evaluate("() => window.__W2_RAF_CALLS")
                self.assertEqual(raf_calls, 0, f"N{lvl} called requestAnimationFrame under reduced-motion!")
                self.assertEqual(blocked, [])
                self.assertEqual(c_errs, [])
                self.assertEqual(p_errs, [])
            finally:
                self._close_ctx(ctx)

    def test_live_canvas_password_crack_lab_pixel_reactivity_all_levels(self) -> None:
        for lvl in (1, 2, 3, 4):
            rel = f"games/n{lvl}-w2-accounts.html"
            ctx, page, blocked, c_errs, p_errs = self._open_strict_page(
                rel, viewport={"width": 1366, "height": 768}
            )
            try:
                # Immediately non-blank on boot
                self._assert_canvas_non_blank(page, f"N{lvl}-boot")

                def snapshot_canvas_bytes() -> tuple[list[int], str, str]:
                    res = page.evaluate("""() => {
                        const c = document.querySelector('[data-w2-crack-canvas]');
                        const ctx2 = c.getContext('2d');
                        const img = ctx2.getImageData(0, 0, c.width, c.height).data;
                        const sample = [];
                        for (let i = 0; i < img.length; i += 64) sample.push(img[i], img[i+1], img[i+2], img[i+3]);
                        return {
                            sample,
                            verdict: document.querySelector('[data-w2-pw-verdict]').textContent,
                            crackTime: document.querySelector('[data-w2-pw-cracktime]').textContent
                        };
                    }""")
                    return res["sample"], res["verdict"], res["crackTime"]

                inp = page.locator("[data-w2-pw-input]")
                inp.fill("Welkom2020")
                page.wait_for_timeout(150)
                weak_px, weak_verdict, weak_time = snapshot_canvas_bytes()
                self.assertRegex((weak_verdict + " " + weak_time).lower(), r"(zwak|seconde|gekraakt)")

                inp.fill("olifant-fiets-gitaar-kompas-84!")
                page.wait_for_timeout(150)
                strong_px, strong_verdict, strong_time = snapshot_canvas_bytes()
                self.assertRegex((strong_verdict + " " + strong_time).lower(), r"(sterk|veilig|milj|eeuw)")

                self.assertNotEqual(weak_px, strong_px, f"N{lvl} canvas pixels did not change between weak and strong")
                diffs = sum(1 for a, b in zip(weak_px, strong_px) if a != b)
                self.assertGreater(diffs, 200, f"N{lvl} canvas pixel diff too small: {diffs}")

                # Regression check: clicking a Station 1 preset resets word-tile aria-pressed="false"
                first_tile = page.locator("[data-w2-word-tile]").first
                first_tile.click()
                self.assertEqual(first_tile.get_attribute("aria-pressed"), "true", f"N{lvl} word tile did not toggle on")
                page.locator("[data-w2-preset]").first.click()
                stale_tiles = page.evaluate("""() => Array.from(document.querySelectorAll('[data-w2-word-tile]'))
                    .filter(el => el.getAttribute('aria-pressed') === 'true' || el.getAttribute('data-trap-active') === 'true')
                    .length""")
                self.assertEqual(stale_tiles, 0, f"N{lvl} Station 1 preset left stale aria-pressed/trap state on word tiles")

                self.assertEqual(blocked, [])
                self.assertEqual(c_errs, [])
                self.assertEqual(p_errs, [])
            finally:
                self._close_ctx(ctx)

    def test_live_interactive_svg_kopieid_werkbank_redaction_and_watermark_all_levels(self) -> None:
        for lvl in (1, 2, 3, 4):
            rel = f"games/n{lvl}-w2-accounts.html"
            for mode, vp, touch in (
                ("desktop", {"width": 1366, "height": 768}, False),
                ("ipad", {"width": 768, "height": 1024}, True),
            ):
                ctx, page, blocked, c_errs, p_errs = self._open_strict_page(
                    rel, viewport=vp, has_touch=touch
                )
                try:
                    self._complete_station_1(page, lvl)
                    self._complete_station_2(page, lvl)
                    self._complete_station_3(page, lvl)

                    # Verify inline SVG KopieID-Werkbank geometry, primitives, SPECIMEN & >=44x44px hitboxes
                    svg_info = page.evaluate("""() => {
                        const svg = document.querySelector('[data-w2-idcard-host] svg');
                        if (!svg) return { found: false };
                        const r = svg.getBoundingClientRect();
                        const prims = svg.querySelectorAll('rect, circle, path, line, text').length;
                        return {
                            found: true,
                            w: r.width,
                            h: r.height,
                            prims,
                            text: svg.textContent || ''
                        };
                    }""")
                    self.assertTrue(svg_info["found"], f"N{lvl}-{mode} missing KopieID SVG")
                    self.assertGreaterEqual(svg_info["w"], 120)
                    self.assertGreaterEqual(svg_info["h"], 80)
                    self.assertGreaterEqual(svg_info["prims"], 6)
                    self.assertIn("SPECIMEN", svg_info["text"])

                    self._assert_min_touch_targets(page, f"N{lvl}-{mode}-KopieID")

                    # Tap/click bsn, docNumber, mrz on the SVG directly and check aria-pressed + AFGESCHERMD
                    for field in ("bsn", "docNumber", "mrz"):
                        spot = page.locator(f'[data-id-field="{field}"]')
                        self.assertEqual(spot.get_attribute("aria-pressed"), "false")
                        if touch:
                            spot.tap()
                        else:
                            spot.click()
                        self.assertEqual(
                            page.locator(f'[data-id-field="{field}"]').get_attribute("aria-pressed"),
                            "true",
                            f"N{lvl}-{mode} field {field} did not toggle",
                        )

                    # Keyboard Enter toggling on photo hotspot
                    photo_spot = page.locator('[data-id-field="photo"]')
                    photo_spot.focus()
                    page.keyboard.press("Enter")
                    self.assertEqual(
                        page.locator('[data-id-field="photo"]').get_attribute("aria-pressed"),
                        "true",
                        f"N{lvl}-{mode} keyboard Enter failed on photo hotspot",
                    )

                    svg_after_redact = page.locator("[data-w2-idcard-host] svg").text_content() or ""
                    self.assertGreaterEqual(svg_after_redact.count("AFGESCHERMD"), 4)

                    # Live watermark stamping updates SVG text (+ N1 preset aria-pressed sync check)
                    if lvl == 1:
                        wm_p0 = page.locator('[data-w2-wm-preset="0"]')
                        wm_p0.click()
                        self.assertEqual(wm_p0.get_attribute("aria-pressed"), "true")
                    page.locator("[data-w2-wm-purpose]").fill("Stage ROCvA Westpoort")
                    if lvl == 1:
                        stale_wm = page.evaluate("""() => Array.from(document.querySelectorAll('[data-w2-wm-preset]'))
                            .filter(el => el.getAttribute('aria-pressed') === 'true').length""")
                        self.assertEqual(stale_wm, 0, "N1 manual watermark edit left stale aria-pressed on watermark presets")
                    page.locator("[data-w2-wm-date]").fill("02-12-2026")
                    page.locator("[data-w2-stamp-wm]").click()
                    svg_wm_text = page.locator("[data-w2-idcard-host] svg").text_content() or ""
                    self.assertIn("Stage ROCvA Westpoort", svg_wm_text)
                    self.assertIn("02-12-2026", svg_wm_text)

                    # Negative check: redacting required holderName is rejected with error increment
                    err_before = int(page.locator("[data-hud-errors]").inner_text().strip())
                    page.locator('[data-id-field="holderName"]').click()
                    page.locator("[data-w2-verify-kopieid]").click()
                    err_after = int(page.locator("[data-hud-errors]").inner_text().strip())
                    self.assertEqual(err_after, err_before + 1, f"N{lvl}-{mode} should reject redacting holderName")

                    self.assertEqual(blocked, [])
                    self.assertEqual(c_errs, [])
                    self.assertEqual(p_errs, [])
                finally:
                    self._close_ctx(ctx)

    def test_full_e2e_playthrough_all_4_levels_certificate_79_gate_errors_and_reset(self) -> None:
        student_name = "René van 't Hof"
        for lvl in (1, 2, 3, 4):
            rel = f"games/n{lvl}-w2-accounts.html"
            ctx, page, blocked, c_errs, p_errs = self._open_strict_page(
                rel, viewport={"width": 1366, "height": 768}
            )
            try:
                # 1. Wrong action increments error counter and updates Dutch feedback banner
                page.locator("[data-w2-pw-input]").fill("Welkom2020")
                page.locator("[data-w2-verify-pw]").click()
                self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "1")
                fb = page.locator("[data-feedback-banner]").inner_text().lower()
                self.assertRegex(fb, r"(zwak|hof van twente|voldoet|woordenboek)")

                # 2. Negative 79% certificate gate
                gate_79 = page.evaluate("""(lvl) => {
                    const panel = document.querySelector('[data-certificate-panel]');
                    window.ROCvACyber.Certificate.show(panel, {
                        level: lvl,
                        week: 2,
                        gameTitle: window.GAME_CONFIG.gameTitle,
                        score: 79,
                        passThreshold: 80,
                        onRetry: () => {}
                    });
                    const res = {
                        passed: panel.dataset.passed,
                        hasForm: panel.querySelectorAll('[data-generate-cert-btn]').length,
                        hasCode: (panel.textContent || '').includes('ROCVA-N')
                    };
                    panel.querySelector('[data-btn-retry]')?.click();
                    return res;
                }""", lvl)
                self.assertEqual(gate_79["passed"], "false", f"N{lvl} allowed 79%!")
                self.assertEqual(gate_79["hasForm"], 0, f"N{lvl} rendered cert form at 79%!")
                self.assertFalse(gate_79["hasCode"], f"N{lvl} leaked cert code at 79%!")

                # 3. Opnieuw reset restores clean 0%, 0 errors, 0/4 progress, hidden cert
                page.locator("[data-btn-reset]").click()
                self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
                self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
                self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 4")
                self.assertTrue(page.locator("[data-certificate-panel]").is_hidden())

                # 4. Complete all 4 stations authentically via live UI actions
                #    (incl. 2FA weet+weet trap, MFA SVG truncation checks, Stations 2 & 3 touch targets, and N4 RBAC SVG clamping)
                self._complete_station_1(page, lvl)
                self._assert_min_touch_targets(page, f"N{lvl}-desktop-station2")
                self._complete_station_2(page, lvl, test_trap=True, check_mfa_svg=True)
                self._assert_min_touch_targets(page, f"N{lvl}-desktop-station3")
                if lvl == 4:
                    extra_cells = ("balie:audit_ap", "callcenter:audit_ap", "fg:all_bsn")
                    for cell in extra_cells:
                        page.locator(f'[data-w2-rbac-cell="{cell}"]').click()
                    rbac_probe = page.evaluate("""() => {
                        const bar = document.querySelector('.w2-rbac-svg [data-rbac-bar]');
                        const txt = document.querySelector('.w2-rbac-svg [data-rbac-status]');
                        return {
                            x: bar ? parseFloat(bar.getAttribute('x')) : -1,
                            w: bar ? parseFloat(bar.getAttribute('width')) : -1,
                            status: txt ? (txt.textContent || '') : ''
                        };
                    }""")
                    self.assertLessEqual(rbac_probe["w"], 628, f"N4 RBAC bar overflowed track: {rbac_probe}")
                    self.assertLessEqual(rbac_probe["x"] + rbac_probe["w"], 654, f"N4 RBAC bar exceeded x+w<=654: {rbac_probe}")
                    num_match = re.search(r"([\d\.]+)\s+ACCOUNTS", rbac_probe["status"])
                    self.assertIsNotNone(num_match, f"Unexpected N4 RBAC status text: {rbac_probe['status']}")
                    exposed_num = int(num_match.group(1).replace(".", ""))
                    self.assertLessEqual(exposed_num, 26000, f"N4 RBAC exposed accounts > 26000: {exposed_num}")
                    for cell in extra_cells:
                        page.locator(f'[data-w2-rbac-cell="{cell}"]').click()
                self._complete_station_3(page, lvl)
                self._complete_station_4(page, lvl)

                # 5. Verify 4/4 progress, >=80% score, automatic certificate unlock & deterministic FNV-1a
                self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "4 / 4")
                score_txt = page.locator("[data-hud-score]").inner_text().strip()
                score_val = int(re.search(r"(\d+)", score_txt).group(1))
                self.assertGreaterEqual(score_val, 80, f"N{lvl} final score {score_val} < 80")
                self.assertTrue(page.locator("[data-certificate-panel]").is_visible(), f"N{lvl} cert panel not shown")

                page.locator("[data-student-name-input]").fill(student_name)
                page.locator("[data-student-class-input]").fill("MBO2-A")
                page.locator("[data-generate-cert-btn]").click()

                expected_code = py_verify_code(lvl, 2, score_val, student_name)
                actual_code = page.locator("[data-verify-code-output]").inner_text().strip()
                self.assertEqual(actual_code, expected_code, f"N{lvl} FNV-1a mismatch")
                self.assertTrue(page.locator("[data-btn-print-cert]").is_visible())
                self.assertTrue(page.locator("[data-btn-download-cert]").is_visible())

                cert_svg = page.locator("[data-cert-preview] svg").evaluate("el => el.outerHTML")
                ET.fromstring(cert_svg)

                # 6. Post-certificate Opnieuw reset restores Station 1 cleanly
                page.locator("[data-btn-reset]").click()
                self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
                self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
                self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 4")
                self.assertTrue(page.locator("[data-certificate-panel]").is_hidden())
                self.assertTrue(page.locator("[data-w2-crack-canvas]").is_visible())

                # 7. Keyboard navigation operability (Tab + Space/Enter on a word tile)
                tile = page.locator("[data-w2-word-tile]").first
                tile.focus()
                page.keyboard.press("Space")
                self.assertNotEqual(page.locator("[data-w2-pw-input]").input_value(), "")

                self.assertEqual(blocked, [])
                self.assertEqual(c_errs, [])
                self.assertEqual(p_errs, [])
            finally:
                self._close_ctx(ctx)

    def test_live_four_level_differentiation_and_week2_signatures(self) -> None:
        fps: dict[int, dict] = {}
        for lvl in (1, 2, 3, 4):
            rel = f"games/n{lvl}-w2-accounts.html"
            ctx, page, blocked, c_errs, p_errs = self._open_strict_page(
                rel, viewport={"width": 1366, "height": 768}
            )
            try:
                page.locator("[data-explanation-toggle]").click()
                fp = page.evaluate("""() => {
                    const root = document.querySelector('[data-game-root]');
                    const drawer = document.querySelector('[data-explanation-drawer]');
                    const proseNodes = Array.from(root.querySelectorAll('p, li, h2, h3'));
                    const sentences = [];
                    for (const el of proseNodes) {
                        const txt = (el.textContent || '').trim();
                        if (!txt) continue;
                        for (const s of txt.split(/[.!?]+/)) {
                            if (s.trim()) sentences.push(s.trim());
                        }
                    }
                    return {
                        stageText: (root.innerText || ''),
                        explanationText: (drawer.innerText || ''),
                        tasksJson: JSON.stringify(window.GAME_CONFIG.tasks),
                        sentences
                    };
                }""")
                fp["tokens"] = tokenize_dutch(fp["stageText"] + " " + fp["explanationText"])
                fp["tasks_hash"] = hashlib.sha256(fp["tasksJson"].encode("utf-8")).hexdigest()
                fps[lvl] = fp
                self.assertEqual(blocked, [])
                self.assertEqual(c_errs, [])
                self.assertEqual(p_errs, [])
            finally:
                self._close_ctx(ctx)

        self.assertEqual(len({fps[l]["tasks_hash"] for l in (1, 2, 3, 4)}), 4)

        j_1_4 = jaccard_similarity(fps[1]["tokens"], fps[4]["tokens"])
        self.assertLess(j_1_4, 0.75, f"Jaccard(N1, N4) too high: {j_1_4:.3f}")
        for a, b in ((1, 2), (2, 3), (3, 4)):
            j = jaccard_similarity(fps[a]["tokens"], fps[b]["tokens"])
            self.assertLess(j, 0.92, f"Adjacent Jaccard(N{a}, N{b}) too high: {j:.3f}")

        # N1 live readability + zero N4 jargon
        n1_word_counts = [sentence_word_count(s) for s in fps[1]["sentences"]]
        n1_mean = sum(n1_word_counts) / max(1, len(n1_word_counts))
        self.assertLessEqual(n1_mean, 12.0, f"N1 mean sentence words too high: {n1_mean:.2f}")
        self.assertLessEqual(max(n1_word_counts), 12, f"N1 live stage sentence >12 words: {fps[1]['sentences']}")
        self.assertNotRegex(
            fps[1]["stageText"],
            re.compile(r"\b(DMARC|DKIM|Return-Path|RBAC|NEN\s*7510|NIS2)\b", re.IGNORECASE),
        )

        # Exact WEEK_LEVEL_EXPECTATIONS[2] regex checks on initial stage + opened drawer
        patterns = {
            1: r"(wachtwoord|2fa|kopieid|bsn|school|uitlog)",
            2: r"(wachtwoord|2fa|kopieid|bsn|watermerk|code)",
            3: r"(sessie|doorstuur|checkjehack|wachtwoord|2fa)",
            4: r"(welkom2020|rdp|least\s+privilege|minimale\s+rechten|rbac|ggd|politie)",
        }
        for lvl, pat in patterns.items():
            full_text = (fps[lvl]["stageText"] + "\n" + fps[lvl]["explanationText"]).lower()
            self.assertRegex(full_text, re.compile(pat, re.IGNORECASE), f"N{lvl} failed WEEK_LEVEL_EXPECTATIONS[2]")

    def test_organic_79_percent_playthrough_blocks_certificate_and_retry_resets(self) -> None:
        ctx, page, blocked, c_errs, p_errs = self._open_strict_page(
            "games/n2-w2-accounts.html", viewport={"width": 1366, "height": 768}
        )
        try:
            # 1 error on Station 1 (25 - 7 = 18)
            page.locator("[data-w2-pw-input]").fill("Welkom2020")
            page.locator("[data-w2-verify-pw]").click()
            self._complete_station_1(page, 2)

            # 1 error on Station 2 via weet+weet trap (25 - 7 = 18)
            self._complete_station_2(page, 2, test_trap=True)

            # 0 errors on Station 3 (25)
            self._complete_station_3(page, 2)

            # 1 error on Station 4 by submitting before redacting BSN (25 - 7 = 18 -> total 79%)
            page.locator("[data-w2-verify-kopieid]").click()
            self._complete_station_4(page, 2)

            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "3")
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "79%")
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "4 / 4")

            banner = page.locator("[data-w2-station-complete]")
            self.assertEqual(banner.get_attribute("data-passed"), "false")
            banner_txt = banner.inner_text()
            self.assertIn("Bekijk eindresultaat", banner_txt)
            self.assertNotIn("Bekijk certificaat", banner_txt)

            cert = page.locator("[data-certificate-panel]")
            self.assertTrue(cert.is_visible())
            self.assertEqual(cert.get_attribute("data-passed"), "false")
            self.assertEqual(cert.locator("[data-generate-cert-btn]").count(), 0)
            self.assertNotIn("ROCVA-N2-W2-", cert.inner_text())

            # Clicking Opnieuw proberen triggers unified resetGame()
            cert.locator("[data-btn-retry]").click()
            self.assertTrue(cert.is_hidden())
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 4")
            self.assertTrue(page.locator("[data-w2-crack-canvas]").is_visible())

            self.assertEqual(blocked, [])
            self.assertEqual(c_errs, [])
            self.assertEqual(p_errs, [])
        finally:
            self._close_ctx(ctx)


if __name__ == "__main__":
    unittest.main()
