"""
Sub-Milestone M2-W1 Comprehensive Unit & Playwright Browser Test Suite
(Week 1 Practical Interactive HTML Games: N1–N4, Features F07 & F12).

Covers all 11 verification domains:
  1. CLI build (`build_games.py --weeks 1 --check --verbose`) & byte-for-byte reproducibility
  2. `node --check` on `src/weeks/w1/engine.js` AND all extracted inline `<script>` blocks
  3. Zero-CDN static audit of `style.css` and all 4 compiled `games/n{1..4}-w1-phishing.html`
  4. Manifest schema, curriculum incident IDs, strict N1 <= 12-word per-sentence cap, anti-myth hygiene
  5. Live Chromium shell contract, ROCvA palette, rich inline SVG (>=120x80 & >=6 primitives), anti-MCQ
  6. Desktop (1366x768) & iPad (768x1024) + Mobile (390x844) touch targets (>=44x44px), 0px overflow,
     zero hover-only clues, keyboard focus rings, prefers-reduced-motion
  7. `?embed=true`, real `<iframe>`, `file://`, throwing `localStorage` (`SecurityError` getter & methods),
     missing Web Audio & missing `speechSynthesis` resilience
  8. Full genuine interactive gameplay walkthroughs from Case 1 through >=80% Certificate unlock +
     exact Python FNV-1a `ROCVA-N<1-4>-W1-<SCORE>-<4HEX>` verification + valid SVG download (ALL 4 levels!)
  9. Real wrong-action error counter, formative feedback, `<80%` retry card blocking cert, AND exact 79% vs 80% boundary
 10. Full `Opnieuw` reset idempotency (3x reset, 2nd cycle, visible certificate cleared & code removed)
 11. Authentic level scenarios (N1 1F, N2 QR/smishing/Checkjelinkje, N3 AI-flawless + BPV desk SE,
     N4 SMTP SPF/DKIM/DMARC + CEO-fraude + colleague coaching) & 4-level differentiation metrics.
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
import urllib.parse
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright


REPO_ROOT = Path(__file__).resolve().parents[2]
W1_DIR = REPO_ROOT / "src" / "weeks" / "w1"
GAMES_DIR = REPO_ROOT / "games"
BUILD_SCRIPT = REPO_ROOT / "scripts" / "build_games.py"
CURRICULUM_JS = REPO_ROOT / "src" / "shared" / "curriculum-data.js"
W1_FILES = {lvl: GAMES_DIR / f"n{lvl}-w1-phishing.html" for lvl in (1, 2, 3, 4)}

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_games  # noqa: E402


# ---------------------------------------------------------------------------
# Normative FNV-1a VerifyCode Reference & HTML/Script Extraction Helpers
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


class _ScriptExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self._in_script = False
        self._cur_id = ""
        self._buf: list[str] = []
        self.scripts: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "script":
            attr_map = dict(attrs)
            self._in_script = True
            self._cur_id = str(attr_map.get("id") or f"script-{len(self.scripts)}")
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self._in_script:
            self.scripts.append((self._cur_id, "".join(self._buf)))
            self._in_script = False
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self._buf.append(data)


class _TextStripper(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in ("p", "li", "br", "div", "h2", "h3", "h4"):
            self._chunks.append("\n")

    def handle_data(self, data: str) -> None:
        self._chunks.append(data)

    def get_text(self) -> str:
        return "".join(self._chunks).strip()


def strip_html_text(fragment: str) -> str:
    parser = _TextStripper()
    parser.feed(fragment)
    parser.close()
    return parser.get_text()


def split_sentences(text: str) -> list[str]:
    out: list[str] = []
    for block in text.splitlines():
        block = block.strip()
        if not block:
            continue
        for sent in re.split(r"(?<=[.!?])\s+", block):
            cleaned = sent.strip()
            if cleaned:
                out.append(cleaned)
    return out


def count_words(sentence: str) -> int:
    # Keep domain names (e.g. check.veiliginternetten.nl) and hyphenated Dutch words intact
    tokens = re.findall(r"[A-Za-zÀ-ÿ0-9]+(?:[.'’:/-][A-Za-zÀ-ÿ0-9]+)*", sentence)
    return len(tokens)


def extract_curriculum_incident_ids() -> set[str]:
    proc = subprocess.run(
        [
            "node",
            "-e",
            (
                "global.window = global;"
                f"require({json.dumps(str(CURRICULUM_JS))});"
                "console.log(JSON.stringify(window.ROCVA_CURRICULUM.incidents.map(i => i.id)));"
            ),
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    return set(json.loads(proc.stdout))


# ---------------------------------------------------------------------------
# Local Loopback Static Server & Strict Offline Playwright Harness
# ---------------------------------------------------------------------------

class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


def _is_allowed_local_url(url: str, allow_file: bool = False) -> bool:
    parsed = urllib.parse.urlsplit(url)
    scheme = (parsed.scheme or "").lower()
    if scheme in ("data", "blob", "about"):
        return True
    if scheme == "file":
        return allow_file
    if scheme in ("http", "https", "ws", "wss"):
        host = (parsed.hostname or "").lower()
        return host in ("127.0.0.1", "localhost", "::1")
    return False


class _PlaywrightBrowserBase(unittest.TestCase):
    _server: ThreadingHTTPServer
    _server_thread: threading.Thread
    _base_url: str
    _pw: object
    _browser: object

    @classmethod
    def setUpClass(cls) -> None:
        handler = partial(_QuietHandler, directory=str(REPO_ROOT))
        cls._server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        port = cls._server.server_address[1]
        cls._base_url = f"http://127.0.0.1:{port}"
        cls._server_thread = threading.Thread(target=cls._server.serve_forever, daemon=True)
        cls._server_thread.start()
        cls._pw = sync_playwright().start()
        cls._browser = cls._pw.chromium.launch(
            headless=True,
            args=["--disable-dev-shm-usage"],
        )

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            cls._browser.close()
        finally:
            try:
                cls._pw.stop()
            finally:
                cls._server.shutdown()
                cls._server.server_close()

    def _new_strict_context(
        self,
        *,
        viewport: dict[str, int] | None = None,
        has_touch: bool = False,
        allow_file: bool = False,
        reduced_motion: str | None = None,
        accept_downloads: bool = False,
    ):
        ctx_opts: dict[str, object] = {
            "viewport": viewport or {"width": 1366, "height": 768},
            "has_touch": has_touch,
            "accept_downloads": accept_downloads,
        }
        if reduced_motion:
            ctx_opts["reduced_motion"] = reduced_motion
        context = self._browser.new_context(**ctx_opts)
        blocked_external: list[str] = []
        console_errors: list[str] = []
        page_errors: list[str] = []

        def _route_handler(route) -> None:
            req_url = route.request.url
            if _is_allowed_local_url(req_url, allow_file=allow_file):
                route.continue_()
            else:
                blocked_external.append(f"HTTP:{req_url}")
                route.abort("blockedbyclient")

        def _ws_handler(ws) -> None:
            ws_url = ws.url
            if not _is_allowed_local_url(ws_url, allow_file=allow_file):
                blocked_external.append(f"WS:{ws_url}")
                ws.close(code=1008, reason="offline-guard")

        context.route("**/*", _route_handler)
        context.route_web_socket("**/*", _ws_handler)

        page = context.new_page()
        page.set_default_timeout(15000)
        page.on(
            "console",
            lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
        )
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        return context, page, console_errors, page_errors, blocked_external

    def _assert_clean_runtime(
        self,
        console_errors: list[str],
        page_errors: list[str],
        blocked_external: list[str],
        label: str,
    ) -> None:
        self.assertEqual(console_errors, [], f"{label}: unexpected console.error: {console_errors}")
        self.assertEqual(page_errors, [], f"{label}: unexpected pageerror: {page_errors}")
        self.assertEqual(blocked_external, [], f"{label}: external network request(s): {blocked_external}")

    def _assert_no_overflow(self, page, label: str) -> None:
        metrics = page.evaluate(
            """() => ({
                innerW: window.innerWidth,
                docScrollW: document.documentElement.scrollWidth,
                bodyScrollW: document.body ? document.body.scrollWidth : 0
            })"""
        )
        self.assertLessEqual(
            metrics["docScrollW"],
            metrics["innerW"] + 2,
            f"{label}: documentElement horizontal overflow: {metrics}",
        )
        self.assertLessEqual(
            metrics["bodyScrollW"],
            metrics["innerW"] + 2,
            f"{label}: body horizontal overflow: {metrics}",
        )

    def _assert_min_touch_targets(self, page, label: str, min_px: float = 43.5) -> None:
        offenders = page.evaluate(
            """(minPx) => {
                const issues = [];
                const sel = "button, a[href], input, select, [role='button']";
                for (const el of document.querySelectorAll(sel)) {
                    const st = getComputedStyle(el);
                    if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity || '1') === 0) continue;
                    if (el.classList.contains('sr-only') || el.classList.contains('skip-link')) continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) continue;
                    if (el.tagName === 'A' && st.display === 'inline' && el.closest('p, li, td, dd, figcaption')) continue;
                    if (rect.width < minPx || rect.height < minPx) {
                        issues.push({
                            tag: el.tagName.toLowerCase(),
                            cls: String(el.className || ''),
                            text: (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 40),
                            w: Math.round(rect.width * 10) / 10,
                            h: Math.round(rect.height * 10) / 10,
                        });
                    }
                }
                return issues;
            }""",
            min_px,
        )
        self.assertEqual(offenders, [], f"{label}: touch targets < 44x44px: {offenders}")

    def _assert_no_hover_only_clues(self, page, label: str) -> None:
        issues = page.evaluate(
            """() => {
                const problems = [];
                const clueRe = /(https?:\\/\\/|@|\\.nl\\b|\\.com\\b|afzender|domein|echte\\s+link|phishing)/i;
                const scope = document.querySelector('main') || document.body;
                for (const el of scope.querySelectorAll('[title]')) {
                    if (el.tagName === 'IFRAME') continue;
                    const t = (el.getAttribute('title') || '').trim();
                    if (t && clueRe.test(t)) {
                        problems.push('title-clue: ' + t);
                    }
                }
                const walk = (rules) => {
                    for (const rule of Array.from(rules || [])) {
                        if (rule.type === CSSRule.STYLE_RULE) {
                            const sel = rule.selectorText || '';
                            if (/:hover/i.test(sel)) {
                                const disp = (rule.style.display || '').trim().toLowerCase();
                                const vis = (rule.style.visibility || '').trim().toLowerCase();
                                const op = (rule.style.opacity || '').trim();
                                const content = (rule.style.content || '').trim();
                                const reveals = (disp && disp !== 'none') || vis === 'visible' || (op !== '' && parseFloat(op) > 0);
                                const pseudoContent = /::?(?:before|after)/i.test(sel) && content && content !== 'none' && content !== 'normal' && content !== '""' && content !== "''";
                                if ((reveals && /:hover[^\\s>+~]*\\s*[>+~\\s]/.test(sel)) || pseudoContent) {
                                    problems.push('hover-reveal-css: ' + sel);
                                }
                            }
                        } else if (rule.cssRules) {
                            walk(rule.cssRules);
                        }
                    }
                };
                for (const sheet of Array.from(document.styleSheets || [])) {
                    try { walk(sheet.cssRules); } catch (_) {}
                }
                return problems;
            }"""
        )
        self.assertEqual(issues, [], f"{label}: hover-only clues detected: {issues}")


# ===========================================================================
# Class 1: Build, Syntax, Zero-CDN, Manifest & N1 1F Readability
# ===========================================================================

class TestM2W1BuildStaticAndManifest(unittest.TestCase):
    def test_build_games_cli_week1_check_and_reproducibility(self) -> None:
        """1. CLI --weeks 1 --check-only --verbose validates read-only & output is byte-for-byte deterministic."""
        proc = subprocess.run(
            [sys.executable, str(BUILD_SCRIPT), "--weeks", "1", "--check-only", "--verbose"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"build_games.py --weeks 1 --check-only failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("0 violations", proc.stdout)

        manifest = json.loads((W1_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(build_games.validate_manifest(manifest, 1, require_canonical_slug=True), [])

        for lvl, path in W1_FILES.items():
            self.assertTrue(path.is_file(), f"Missing compiled game for N{lvl}: {path}")
            content = path.read_text(encoding="utf-8")
            self.assertGreater(len(content), 150_000, f"{path} unexpectedly small")
            self.assertEqual(build_games.validate_game_file(path), [], f"Validator failed for {path}")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_out = Path(tmpdir)
            repro = subprocess.run(
                [sys.executable, str(BUILD_SCRIPT), "--weeks", "1", "--out-dir", str(tmp_out), "--check"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(repro.returncode, 0, repro.stdout + repro.stderr)
            for lvl, committed_path in W1_FILES.items():
                rebuilt = tmp_out / committed_path.name
                self.assertEqual(
                    committed_path.read_bytes(),
                    rebuilt.read_bytes(),
                    f"Committed {committed_path.name} is stale vs fresh build!",
                )

    def test_js_syntax_node_check_engine_and_all_compiled_inline_scripts(self) -> None:
        """2. node --check passes on engine.js AND every extracted <script> block in all 4 compiled games."""
        engine_path = W1_DIR / "engine.js"
        res = subprocess.run(["node", "--check", str(engine_path)], capture_output=True, text=True, check=False)
        self.assertEqual(res.returncode, 0, f"node --check engine.js failed: {res.stderr}")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            for lvl, html_path in W1_FILES.items():
                extractor = _ScriptExtractor()
                extractor.feed(html_path.read_text(encoding="utf-8"))
                extractor.close()
                self.assertGreaterEqual(
                    len(extractor.scripts),
                    6,
                    f"Expected >= 6 script blocks in {html_path.name}, got {len(extractor.scripts)}",
                )
                for idx, (sid, body) in enumerate(extractor.scripts):
                    js_file = tmp_path / f"n{lvl}_{idx}_{re.sub(r'[^a-zA-Z0-9_-]', '_', sid)}.js"
                    js_file.write_text(body, encoding="utf-8")
                    chk = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True, check=False)
                    self.assertEqual(
                        chk.returncode,
                        0,
                        f"node --check failed on {html_path.name} script #{idx} ({sid}): {chk.stderr}",
                    )

    def test_zero_cdn_static_audit_style_and_compiled_games(self) -> None:
        """3. Zero external CDN/CSS/@import/url(http)/</style references in style.css & compiled HTML."""
        css_text = (W1_DIR / "style.css").read_text(encoding="utf-8")
        self.assertNotIn("</style", css_text.lower(), "style.css must never contain </style")
        self.assertNotRegex(css_text, r"@import\b", "style.css must never use @import")
        self.assertNotRegex(css_text, r"url\s*\(", "style.css should have zero external/relative url()")
        self.assertNotRegex(css_text, r"outline\s*:\s*(none|0)\b", "style.css must preserve focus outlines")
        self.assertEqual(build_games._validate_css_resources(css_text, "src/weeks/w1/style.css"), [])

        for lvl, html_path in W1_FILES.items():
            html_text = html_path.read_text(encoding="utf-8")
            self.assertEqual(build_games.validate_game_file(html_path), [])
            # Verify no <script src=...> or <link ... href=...> anywhere
            self.assertNotRegex(html_text, r"<script[^>]+src\s*=", f"N{lvl} has external script src")
            self.assertNotRegex(html_text, r"<link[^>]+href\s*=", f"N{lvl} has external link href")
            self.assertNotRegex(html_text, r"<input[^>]+type\s*=\s*['\"]?radio", f"N{lvl} contains MCQ radio input")

    def test_manifest_curriculum_alignment_incident_ids_and_n1_sentence_cap(self) -> None:
        """4. Valid incidentIds, N3 Niveau B, strict N1 <= 12-word sentences, zero myths/non-Dutch agencies."""
        manifest_text = (W1_DIR / "manifest.json").read_text(encoding="utf-8")
        engine_text = (W1_DIR / "engine.js").read_text(encoding="utf-8")
        manifest = json.loads(manifest_text)
        valid_incidents = extract_curriculum_incident_ids()

        self.assertEqual(manifest["week"], 1)
        self.assertEqual(manifest["slug"], "phishing")

        # Negative hygiene checks across both manifest and engine
        combined_src = manifest_text + "\n" + engine_text
        forbidden_myths = [
            r"phishing\s+heeft\s+altijd\s+spelfouten",
            r"phishingmails\s+bevatten\s+altijd\s+taalfouten",
            r"herken\s+(?:je\s+)?phishing\s+altijd\s+aan\s+(?:slecht\s+nederlands|spelfouten)",
            r"zonder\s+spelfouten\s+is\s+(?:het\s+)?altijd\s+echt",
            r"phishing\s+always\s+has\s+typos",
        ]
        for pat in forbidden_myths:
            self.assertIsNone(re.search(pat, combined_src, re.IGNORECASE), f"Outdated myth matched: {pat}")

        forbidden_foreign = [
            r"\b911\b",
            r"action\s+fraud",
            r"\bftc\.gov\b",
            r"federal\s+trade\s+commission",
            r"\bic3\.gov\b",
        ]
        for pat in forbidden_foreign:
            self.assertIsNone(re.search(pat, combined_src, re.IGNORECASE), f"Non-Dutch agency matched: {pat}")

        task_hashes: set[str] = set()
        for lvl_str in ("1", "2", "3", "4"):
            lvl_cfg = manifest["levels"][lvl_str]
            self.assertEqual(lvl_cfg["passThreshold"], 80)
            self.assertGreaterEqual(len(lvl_cfg["tasks"]), 5)
            # At least 1 safe case per level so students cannot blindly click "phishing"
            self.assertTrue(
                any(t.get("isSafe") is True for t in lvl_cfg["tasks"]),
                f"N{lvl_str} must contain at least one safe/legitimate case",
            )
            for inc_id in lvl_cfg["incidentIds"]:
                self.assertIn(inc_id, valid_incidents, f"Unknown incidentId {inc_id!r} in N{lvl_str}")
            for task in lvl_cfg["tasks"]:
                debrief_inc = (task.get("debrief") or {}).get("incidentId")
                if debrief_inc:
                    self.assertIn(debrief_inc, valid_incidents, f"Unknown debrief incidentId {debrief_inc!r}")
                correct_actions = [a for a in task["actions"] if a.get("correct")]
                self.assertEqual(len(correct_actions), 1, f"Task {task['id']} must have exactly 1 correct action")
                self.assertGreaterEqual(len(task["actions"]), 3)
            task_hashes.add(hashlib.sha256(json.dumps(lvl_cfg["tasks"], sort_keys=True).encode("utf-8")).hexdigest())

        self.assertEqual(len(task_hashes), 4, "All 4 levels must have distinct task payloads")

        # Level metadata & scaffolding contracts
        n1 = manifest["levels"]["1"]
        n2 = manifest["levels"]["2"]
        n3 = manifest["levels"]["3"]
        n4 = manifest["levels"]["4"]
        self.assertIn("1F", n1["taalniveau"])
        self.assertIn("2F", n2["taalniveau"])
        self.assertIn("2F", n3["taalniveau"])
        self.assertIn("3F", n4["taalniveau"])
        self.assertRegex(n3["frameworks"]["mboRaad"], r"(?:\b|4\.[12]\s*-?\s*)B\b")
        self.assertTrue(n1["scaffolding"]["hintsEnabled"])
        self.assertTrue(n1["scaffolding"]["readAloud"])
        self.assertGreaterEqual(n1["scaffolding"]["maxHints"], 10)
        self.assertFalse(n3["scaffolding"]["hintsEnabled"])
        self.assertFalse(n4["scaffolding"]["hintsEnabled"])

        # Strict N1 <= 12 words/sentence check across ALL student-facing prose in N1 manifest
        n1_texts: list[tuple[str, str]] = [
            ("subtitle", n1["subtitle"]),
            ("introHtml", strip_html_text(n1["introHtml"])),
        ]
        for i, ld in enumerate(n1["leerdoelen"]):
            n1_texts.append((f"leerdoelen[{i}]", ld))
        for t in n1["tasks"]:
            tid = t["id"]
            n1_texts.append((f"{tid}.brief", t["brief"]))
            if t.get("hint"):
                n1_texts.append((f"{tid}.hint", t["hint"]))
            sd = t.get("sceneData", {})
            for j, line in enumerate(sd.get("messageLines", [])):
                n1_texts.append((f"{tid}.messageLines[{j}]", line))
            for j, line in enumerate(sd.get("bodyParagraphs", [])):
                n1_texts.append((f"{tid}.bodyParagraphs[{j}]", line))
            for j, line in enumerate(sd.get("posterLines", [])):
                n1_texts.append((f"{tid}.posterLines[{j}]", line))
            for hs in t.get("hotspots", []):
                n1_texts.append((f"{tid}.{hs['id']}.analysis", hs["analysis"]))
                if hs.get("checkTool"):
                    n1_texts.append((f"{tid}.{hs['id']}.verdictText", hs["checkTool"]["verdictText"]))
            for act in t.get("actions", []):
                n1_texts.append((f"{tid}.{act['id']}.feedbackTitle", act["feedbackTitle"]))
                n1_texts.append((f"{tid}.{act['id']}.feedback", act["feedback"]))
            if t.get("debrief", {}).get("summary"):
                n1_texts.append((f"{tid}.debrief.summary", t["debrief"]["summary"]))

        overlong: list[str] = []
        n4_jargon_re = re.compile(r"\b(SPF|DKIM|DMARC|Return-Path|RBAC|NEN\s*7510|NIS2)\b", re.IGNORECASE)
        for loc, text in n1_texts:
            self.assertIsNone(n4_jargon_re.search(text), f"N1 jargon forbidden in {loc}: {text!r}")
            for sent in split_sentences(text):
                wc = count_words(sent)
                if wc > 12:
                    overlong.append(f"{loc}: ({wc} words) {sent!r}")
        self.assertEqual(overlong, [], "N1 sentences exceeding 12 words:\n  " + "\n  ".join(overlong))


# ===========================================================================
# Class 2: Browser Shell, Visuals, Responsive Touch, Hover-Free, Embed & Faults
# ===========================================================================

class TestM2W1BrowserContractsAndErgonomics(_PlaywrightBrowserBase):
    def test_shell_contract_rocva_palette_rich_svg_and_anti_mcq_all_levels(self) -> None:
        """5. Shell landmarks, ROCvA tokens, rich inline SVG (>=120x80 & >=6 primitives), anti-MCQ, drawer."""
        for lvl in (1, 2, 3, 4):
            ctx, page, c_err, p_err, blocked = self._new_strict_context()
            try:
                url = f"{self._base_url}/games/n{lvl}-w1-phishing.html"
                page.goto(url, wait_until="load")

                shell = page.evaluate(
                    """() => {
                        const root = document.querySelector('[data-game-root]');
                        const cert = document.querySelector('[data-certificate-panel]');
                        const banner = document.querySelector('[data-feedback-banner]');
                        const svgs = [];
                        let totalPrims = 0;
                        if (root) {
                            for (const s of root.querySelectorAll('svg')) {
                                const r = s.getBoundingClientRect();
                                if (r.width < 24 || r.height < 24) continue;
                                let prims = 0;
                                for (const p of s.querySelectorAll('path,rect,circle,ellipse,polygon,polyline,line,text')) {
                                    if (p.closest('defs,clipPath,mask,symbol,pattern')) continue;
                                    const pr = p.getBoundingClientRect();
                                    if (pr.width > 0 || pr.height > 0) prims += 1;
                                }
                                totalPrims += prims;
                                svgs.push({ w: Math.round(r.width), h: Math.round(r.height), prims });
                            }
                        }
                        const stylesText = Array.from(document.querySelectorAll('style')).map(s => s.textContent || '').join('\\n').toLowerCase();
                        return {
                            lang: document.documentElement.lang,
                            title: document.title,
                            h1Count: document.querySelectorAll('h1').length,
                            headerCount: document.querySelectorAll('header').length,
                            mainCount: document.querySelectorAll('main').length,
                            rootLevel: root ? root.getAttribute('data-game-level') : null,
                            rootWeek: root ? root.getAttribute('data-game-week') : null,
                            scoreText: (document.querySelector('[data-hud-score]') || {}).textContent || '',
                            errorsText: (document.querySelector('[data-hud-errors]') || {}).textContent || '',
                            progressText: (document.querySelector('[data-hud-progress]') || {}).textContent || '',
                            ariaLive: banner ? banner.getAttribute('aria-live') : null,
                            certHidden: cert ? cert.hidden : null,
                            hasReset: Boolean(document.querySelector('[data-btn-reset]')),
                            hasMute: Boolean(document.querySelector('[data-btn-mute]')),
                            hasToggle: Boolean(document.querySelector('[data-explanation-toggle]')),
                            launchCount: document.querySelectorAll('[data-launch-game], [data-level-select]').length,
                            radioCount: root ? root.querySelectorAll('input[type="radio"]').length : -1,
                            stageButtons: root ? root.querySelectorAll('button:not([disabled])').length : 0,
                            svgs,
                            totalPrims,
                            hasRocvaPalette: stylesText.includes('#ed1a3b') && stylesText.includes('#1b1918') && stylesText.includes('#f4f5f7'),
                            hasCore: Boolean(window.ROCvACyber && window.ROCvACyber.HUD && window.ROCvACyber.Certificate && window.ROCvACyber.VerifyCode),
                            cfgLevel: window.GAME_CONFIG ? window.GAME_CONFIG.level : null,
                            cfgWeek: window.GAME_CONFIG ? window.GAME_CONFIG.week : null,
                        };
                    }"""
                )

                self.assertEqual(shell["lang"], "nl")
                self.assertTrue(shell["title"])
                self.assertEqual(shell["h1Count"], 1)
                self.assertGreaterEqual(shell["headerCount"], 1)
                self.assertEqual(shell["mainCount"], 1)
                self.assertEqual(shell["rootLevel"], str(lvl))
                self.assertEqual(shell["rootWeek"], "1")
                self.assertEqual(shell["cfgLevel"], lvl)
                self.assertEqual(shell["cfgWeek"], 1)
                self.assertEqual(shell["scoreText"].strip(), "0%")
                self.assertEqual(shell["errorsText"].strip(), "0")
                self.assertEqual(shell["progressText"].strip(), "0 / 5")
                self.assertEqual(shell["ariaLive"], "polite")
                self.assertTrue(shell["certHidden"])
                self.assertTrue(shell["hasReset"] and shell["hasMute"] and shell["hasToggle"])
                self.assertEqual(shell["launchCount"], 0)
                self.assertEqual(shell["radioCount"], 0, f"N{lvl} must NOT contain passive MCQ radios")
                self.assertGreaterEqual(shell["stageButtons"], 5)
                self.assertTrue(shell["hasRocvaPalette"])
                self.assertTrue(shell["hasCore"])

                # Rich inline SVG graphics on Task 1 load
                self.assertTrue(
                    any(s["w"] >= 240 and s["h"] >= 120 and s["prims"] >= 12 for s in shell["svgs"]),
                    f"N{lvl} Task 1 lacks rich inline SVG (>=240x120 & >=12 primitives): {shell['svgs']}",
                )

                # Open explanation drawer & verify Dutch theory + hydrated real-world incidents
                toggle = page.locator("[data-explanation-toggle]")
                self.assertEqual(toggle.get_attribute("aria-expanded"), "false")
                toggle.click()
                self.assertEqual(toggle.get_attribute("aria-expanded"), "true")
                drawer = page.locator("[data-explanation-drawer]")
                self.assertTrue(drawer.is_visible())
                drawer_text = drawer.inner_text()
                self.assertGreaterEqual(len(drawer_text.strip()), 80)
                self.assertGreaterEqual(drawer.locator("[data-incident-id]").count(), 2)

                self._assert_clean_runtime(c_err, p_err, blocked, f"shell-N{lvl}")
            finally:
                ctx.close()

    def test_desktop_and_ipad_responsive_touch_targets_zero_overflow_and_no_hover_only(self) -> None:
        """6. Desktop 1366x768, iPad 768x1024, Mobile 390x844: 0px overflow, >=44px touch, 0 hover-only, Tab focus, reduced-motion."""
        viewports = [
            ("desktop", {"width": 1366, "height": 768}, False),
            ("ipad", {"width": 768, "height": 1024}, True),
            ("mobile", {"width": 390, "height": 844}, True),
        ]
        for vp_name, vp, is_touch in viewports:
            ctx, page, c_err, p_err, blocked = self._new_strict_context(viewport=vp, has_touch=is_touch)
            try:
                for lvl in (1, 2, 3, 4):
                    page.goto(f"{self._base_url}/games/n{lvl}-w1-phishing.html", wait_until="load")
                    lbl = f"N{lvl}-{vp_name}"
                    self._assert_no_overflow(page, lbl + "-initial")
                    self._assert_min_touch_targets(page, lbl + "-initial")
                    self._assert_no_hover_only_clues(page, lbl + "-initial")

                    # Also check after opening drawer AND clicking first inspectable hotspot
                    page.locator("[data-explanation-toggle]").click()
                    page.locator("[data-game-root] [data-inspect]").first.click()
                    self._assert_no_overflow(page, lbl + "-active")
                    self._assert_min_touch_targets(page, lbl + "-active")
                    self._assert_no_hover_only_clues(page, lbl + "-active")

                self._assert_clean_runtime(c_err, p_err, blocked, f"responsive-{vp_name}")
            finally:
                ctx.close()

        # Keyboard Tab navigation + visible focus rings on N1 & N4
        for lvl in (1, 4):
            ctx, page, c_err, p_err, blocked = self._new_strict_context()
            try:
                page.goto(f"{self._base_url}/games/n{lvl}-w1-phishing.html", wait_until="load")
                reached: set[str] = set()
                for _ in range(12):
                    page.keyboard.press("Tab")
                    info = page.evaluate(
                        """() => {
                            const el = document.activeElement;
                            if (!el || el === document.body) return null;
                            const st = getComputedStyle(el);
                            const outlineW = parseFloat(st.outlineWidth || '0');
                            const hasRing = (st.outlineStyle !== 'none' && outlineW >= 1) || (st.boxShadow && st.boxShadow !== 'none');
                            return {
                                id: el.tagName + ':' + (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 30),
                                hasRing,
                            };
                        }"""
                    )
                    if info:
                        reached.add(info["id"])
                        self.assertTrue(info["hasRing"], f"N{lvl} focused element lacks visible focus ring: {info}")
                self.assertGreaterEqual(len(reached), 4, f"N{lvl} keyboard Tab reached too few controls: {reached}")
                self._assert_clean_runtime(c_err, p_err, blocked, f"keyboard-N{lvl}")
            finally:
                ctx.close()

        # prefers-reduced-motion: reduce check (zero infinite running CSS animations)
        ctx, page, c_err, p_err, blocked = self._new_strict_context(reduced_motion="reduce")
        try:
            page.goto(f"{self._base_url}/games/n4-w1-phishing.html", wait_until="load")
            bad_anims = page.evaluate(
                """() => {
                    const bad = [];
                    for (const anim of document.getAnimations()) {
                        const t = anim.effect && anim.effect.getTiming ? anim.effect.getTiming() : null;
                        if (t && t.iterations === Infinity && anim.playState === 'running') {
                            bad.push(anim.animationName || 'infinite-anim');
                        }
                    }
                    return bad;
                }"""
            )
            self.assertEqual(bad_anims, [], f"Infinite running animations under reduced-motion: {bad_anims}")
            self._assert_clean_runtime(c_err, p_err, blocked, "reduced-motion")
        finally:
            ctx.close()

    def test_embed_mode_query_iframe_file_uri_and_safestorage_audio_tts_faults(self) -> None:
        """7. ?embed=true, real <iframe>, file:// URI, SecurityError localStorage, missing Web Audio & speechSynthesis."""
        # A. ?embed=true on N1 & N4 (Desktop & iPad)
        for lvl, vp, touch in ((1, {"width": 1366, "height": 768}, False), (4, {"width": 768, "height": 1024}, True)):
            ctx, page, c_err, p_err, blocked = self._new_strict_context(viewport=vp, has_touch=touch)
            try:
                page.goto(f"{self._base_url}/games/n{lvl}-w1-phishing.html?embed=true", wait_until="load")
                embed_state = page.evaluate(
                    """() => ({
                        dataEmbed: document.documentElement.dataset.embed,
                        isEmbed: window.ROCvACyber.EmbedMode.isEmbed(),
                        visibleHiddenChrome: Array.from(document.querySelectorAll('[data-hide-in-embed]')).filter(el => getComputedStyle(el).display !== 'none').length,
                        rootVisible: getComputedStyle(document.querySelector('[data-game-root]')).display !== 'none',
                    })"""
                )
                self.assertEqual(embed_state["dataEmbed"], "true")
                self.assertTrue(embed_state["isEmbed"])
                self.assertEqual(embed_state["visibleHiddenChrome"], 0)
                self.assertTrue(embed_state["rootVisible"])
                self._assert_no_overflow(page, f"embed-N{lvl}")
                self._assert_min_touch_targets(page, f"embed-N{lvl}")
                self._assert_clean_runtime(c_err, p_err, blocked, f"embed-N{lvl}")
            finally:
                ctx.close()

        # B. Real <iframe> host WITHOUT ?embed=true auto-detects embed mode on N2
        ctx, page, c_err, p_err, blocked = self._new_strict_context(viewport={"width": 960, "height": 760})
        try:
            page.set_content(
                f'<!DOCTYPE html><html lang="nl"><body>'
                f'<iframe id="host-frame" title="Canvas Embed" src="{self._base_url}/games/n2-w1-phishing.html" '
                f'style="width:900px;height:700px;border:0"></iframe></body></html>',
                wait_until="load",
            )
            frame = page.frame_locator("#host-frame")
            frame.locator("[data-game-root]").wait_for(state="visible")
            iframe_obj = page.frame(url=re.compile(r"n2-w1-phishing\.html"))
            self.assertIsNotNone(iframe_obj)
            in_embed = iframe_obj.evaluate(
                """() => ({
                    dataEmbed: document.documentElement.dataset.embed,
                    isEmbed: window.ROCvACyber.EmbedMode.isEmbed(),
                    visibleChrome: Array.from(document.querySelectorAll('[data-hide-in-embed]')).filter(el => getComputedStyle(el).display !== 'none').length,
                })"""
            )
            self.assertEqual(in_embed["dataEmbed"], "true")
            self.assertTrue(in_embed["isEmbed"])
            self.assertEqual(in_embed["visibleChrome"], 0)
            self._assert_clean_runtime(c_err, p_err, blocked, "iframe-N2")
        finally:
            ctx.close()

        # C. localStorage SecurityError fault ("getter" on N1 & N3, "methods" on N2 & N4)
        getter_script = (
            "Object.defineProperty(window, 'localStorage', {"
            "  get() { throw new DOMException('Blocked by sandbox', 'SecurityError'); },"
            "  configurable: true"
            "});"
        )
        methods_script = (
            "const bad = {"
            "  getItem() { throw new DOMException('Blocked', 'SecurityError'); },"
            "  setItem() { throw new DOMException('Blocked', 'SecurityError'); },"
            "  removeItem() { throw new DOMException('Blocked', 'SecurityError'); },"
            "  clear() { throw new DOMException('Blocked', 'SecurityError'); }"
            "};"
            "Object.defineProperty(window, 'localStorage', { get() { return bad; }, configurable: true });"
        )
        for lvl, init_js in ((1, getter_script), (2, methods_script), (3, getter_script), (4, methods_script)):
            ctx, page, c_err, p_err, blocked = self._new_strict_context()
            try:
                page.add_init_script(init_js)
                page.goto(f"{self._base_url}/games/n{lvl}-w1-phishing.html?embed=true", wait_until="load")
                page.locator("[data-game-root] [data-inspect]").first.click()
                page.locator("[data-btn-mute]").click()
                page.locator("[data-btn-reset]").click()
                roundtrip = page.evaluate(
                    """() => {
                        window.ROCvACyber.SafeStorage.set('probe_key', 'ok_mem');
                        return window.ROCvACyber.SafeStorage.get('probe_key', null);
                    }"""
                )
                self.assertEqual(roundtrip, "ok_mem")
                self._assert_clean_runtime(c_err, p_err, blocked, f"safestorage-N{lvl}")
            finally:
                ctx.close()

        # D. Direct file:// URI load on N1 & N4
        for lvl in (1, 4):
            ctx, page, c_err, p_err, blocked = self._new_strict_context(allow_file=True)
            try:
                page.goto(W1_FILES[lvl].resolve().as_uri(), wait_until="load")
                self.assertEqual(page.locator("[data-game-root]").get_attribute("data-game-level"), str(lvl))
                page.locator("[data-game-root] [data-inspect]").first.click()
                self._assert_clean_runtime(c_err, p_err, blocked, f"file-uri-N{lvl}")
            finally:
                ctx.close()

        # E. Missing Web Audio & missing speechSynthesis on N1
        ctx, page, c_err, p_err, blocked = self._new_strict_context()
        try:
            page.add_init_script(
                "Object.defineProperty(window, 'AudioContext', { value: undefined, configurable: true });"
                "Object.defineProperty(window, 'webkitAudioContext', { value: undefined, configurable: true });"
                "Object.defineProperty(window, 'speechSynthesis', { value: undefined, configurable: true });"
            )
            page.goto(f"{self._base_url}/games/n1-w1-phishing.html", wait_until="load")
            page.locator("[data-btn-mute]").click()
            page.locator("[data-btn-read-aloud]").click()
            page.locator("[data-game-root] [data-inspect]").first.click()
            self._assert_clean_runtime(c_err, p_err, blocked, "no-audio-no-tts-N1")
        finally:
            ctx.close()

    def test_iteration2_regressions_focus_svg_bbox_chip_hover_and_qr_targets(self) -> None:
        """7b. Regressions: WCAG focus retention, SVG getBBox bounds, chip hover CSS, zero dead SVG targets, SMTP & re-init."""
        manifest = json.loads((W1_DIR / "manifest.json").read_text(encoding="utf-8"))

        # A. N1 Keyboard focus retention (Enter on hotspot, Space on Bingo chip, wrong/right action, case switch),
        #    singular "1 vlag." grammar, selected chip hover color, and listener re-init guard.
        ctx, page, c_err, p_err, blocked = self._new_strict_context()
        try:
            page.goto(f"{self._base_url}/games/n1-w1-phishing.html", wait_until="load")

            # Initial load must NOT steal focus into [data-game-root]
            in_root_on_load = page.evaluate(
                "() => Boolean(document.activeElement && document.querySelector('[data-game-root]').contains(document.activeElement))"
            )
            self.assertFalse(in_root_on_load, "Initial load must not steal focus into [data-game-root]")

            # Pressing Enter on [data-inspect] preserves focus on that exact button (never BODY)
            first_hs_id = manifest["levels"]["1"]["tasks"][0]["hotspots"][0]["id"]
            hs_btn = page.locator(f"[data-game-root] [data-inspect='{first_hs_id}']").first
            hs_btn.focus()
            page.keyboard.press("Enter")
            focused_after_inspect = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, inspect: document.activeElement.getAttribute('data-inspect') })"
            )
            self.assertEqual(focused_after_inspect["tag"], "BUTTON")
            self.assertEqual(focused_after_inspect["inspect"], first_hs_id)

            # Pressing Space on [data-flag-id] preserves focus on that exact chip, triggers singular "1 vlag.",
            # and keeps ROCvA soft-red background color while hovered!
            first_flag_id = next(f["id"] for f in manifest["levels"]["1"]["tasks"][0]["flags"] if f["correct"])
            chip = page.locator(f"[data-bingo-board] [data-flag-id='{first_flag_id}']")
            chip.focus()
            page.keyboard.press("Space")
            focused_after_flag = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, flag: document.activeElement.getAttribute('data-flag-id'), pressed: document.activeElement.getAttribute('aria-pressed') })"
            )
            self.assertEqual(focused_after_flag["tag"], "BUTTON")
            self.assertEqual(focused_after_flag["flag"], first_flag_id)
            self.assertEqual(focused_after_flag["pressed"], "true")

            banner_text = page.locator("[data-feedback-banner]").inner_text()
            self.assertIn("1 vlag.", banner_text)
            self.assertNotIn("1 vlaggen", banner_text)

            # Hover over selected Bingo chip -> MUST retain ROCvA soft-red (#FEF1F3 / rgb(254, 241, 243))
            chip.hover()
            hover_styles = chip.evaluate(
                "el => ({ bg: getComputedStyle(el).backgroundColor, border: getComputedStyle(el).borderColor })"
            )
            self.assertEqual(hover_styles["bg"], "rgb(254, 241, 243)", f"Selected chip lost red tint on hover: {hover_styles}")
            self.assertEqual(hover_styles["border"], "rgb(200, 16, 46)", f"Selected chip lost red border on hover: {hover_styles}")

            # Pressing Enter on wrong action moves focus to remaining enabled [data-action], NOT BODY
            wrong_act = next(a for a in manifest["levels"]["1"]["tasks"][0]["actions"] if not a["correct"])
            wrong_btn = page.locator(f"[data-action-router] [data-action='{wrong_act['id']}']")
            wrong_btn.focus()
            page.keyboard.press("Enter")
            focused_after_wrong = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, action: document.activeElement.getAttribute('data-action'), disabled: document.activeElement.disabled })"
            )
            self.assertEqual(focused_after_wrong["tag"], "BUTTON")
            self.assertIsNotNone(focused_after_wrong["action"])
            self.assertFalse(focused_after_wrong["disabled"])

            # Pressing Enter on correct action moves focus to [data-btn-next-case], and completed correct chip turns green!
            right_act = next(a for a in manifest["levels"]["1"]["tasks"][0]["actions"] if a["correct"])
            right_btn = page.locator(f"[data-action-router] [data-action='{right_act['id']}']")
            right_btn.focus()
            page.keyboard.press("Enter")
            focused_after_complete = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, hasNext: document.activeElement.hasAttribute('data-btn-next-case') })"
            )
            self.assertEqual(focused_after_complete["tag"], "BUTTON")
            self.assertTrue(focused_after_complete["hasNext"])
            done_chip_bg = page.locator(f"[data-bingo-board] [data-flag-id='{first_flag_id}']").evaluate(
                "el => getComputedStyle(el).backgroundColor"
            )
            self.assertEqual(done_chip_bg, "rgb(240, 253, 244)", f"Completed correct chip should stay green, got {done_chip_bg}")

            # Pressing Enter on [data-btn-next-case] focuses stepper [data-case-index="1"]
            page.keyboard.press("Enter")
            focused_after_switch = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, idx: document.activeElement.getAttribute('data-case-index') })"
            )
            self.assertEqual(focused_after_switch["tag"], "BUTTON")
            self.assertEqual(focused_after_switch["idx"], "1")

            # Pressing Enter on HUD [data-btn-reset] resets cleanly and keeps focus on BUTTON[data-btn-reset] (NOT stolen to Case 1)
            reset_btn = page.locator("[data-btn-reset]")
            reset_btn.focus()
            page.keyboard.press("Enter")
            focused_after_hud_reset = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, isReset: document.activeElement.hasAttribute('data-btn-reset'), caseIdx: document.activeElement.getAttribute('data-case-index') })"
            )
            self.assertEqual(focused_after_hud_reset["tag"], "BUTTON")
            self.assertTrue(focused_after_hud_reset["isReset"], f"HUD reset stole focus away from [data-btn-reset]: {focused_after_hud_reset}")
            self.assertIsNone(focused_after_hud_reset["caseIdx"])
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 5")

            # Re-init listener guard: re-calling initWeekGame must not attach duplicate click listeners
            page.evaluate("() => window.initWeekGame(window.GAME_CONFIG, window.ROCvACyber)")
            page.locator(f"[data-action-router] [data-action='{wrong_act['id']}']").click()
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "1")

            # N1 Case 5: zero dead SVG targets & direct SVG click on sticker-edge works
            page.locator("[data-case-index='4']").click()
            dead_n1_c5 = page.evaluate(
                """() => {
                    const hsIds = new Set(window.GAME_CONFIG.tasks[4].hotspots.map(h => h.id));
                    return Array.from(document.querySelectorAll('[data-game-root] svg [data-svg-target]'))
                        .map(el => el.getAttribute('data-svg-target'))
                        .filter(id => !hsIds.has(id));
                }"""
            )
            self.assertEqual(dead_n1_c5, [], f"N1 Case 5 has dead SVG targets: {dead_n1_c5}")
            page.locator("[data-game-root] svg [data-svg-target='sticker-edge']").click()
            self.assertIn(
                manifest["levels"]["1"]["tasks"][4]["hotspots"][0]["lensTitle"],
                page.locator("[data-forensic-lens]").inner_text(),
            )

            self._assert_clean_runtime(c_err, p_err, blocked, "iter2-N1")
        finally:
            ctx.close()

        # B. N2 hint focus when reaching 0 hints remaining (moves focus to [data-hint-box])
        ctx, page, c_err, p_err, blocked = self._new_strict_context()
        try:
            page.goto(f"{self._base_url}/games/n2-w1-phishing.html", wait_until="load")
            page.locator("[data-btn-hint]").focus()
            page.keyboard.press("Enter")  # 2 -> 1
            page.locator("[data-case-index='1']").click()
            page.locator("[data-btn-hint]").focus()
            page.keyboard.press("Enter")  # 1 -> 0
            focused_n2_hint = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, isHintBox: document.activeElement.hasAttribute('data-hint-box') })"
            )
            self.assertTrue(focused_n2_hint["isHintBox"], f"Expected focus on [data-hint-box] at 0 hints: {focused_n2_hint}")
            self._assert_clean_runtime(c_err, p_err, blocked, "iter2-N2-hint")
        finally:
            ctx.close()

        # C. N3 Case 3 Dutch compound fix ("Mededelingenbord kantine") & zero dead SVG targets across ALL 20 cases
        ctx, page, c_err, p_err, blocked = self._new_strict_context()
        try:
            for lvl in (1, 2, 3, 4):
                page.goto(f"{self._base_url}/games/n{lvl}-w1-phishing.html", wait_until="load")
                tasks = manifest["levels"][str(lvl)]["tasks"]
                for idx, _task in enumerate(tasks):
                    if idx > 0:
                        page.locator(f"[data-case-index='{idx}']").click()
                    dead_targets = page.evaluate(
                        """(idx) => {
                            const hsIds = new Set(window.GAME_CONFIG.tasks[idx].hotspots.map(h => h.id));
                            return Array.from(document.querySelectorAll('[data-game-root] svg [data-svg-target]'))
                                .map(el => el.getAttribute('data-svg-target'))
                                .filter(id => !hsIds.has(id));
                        }""",
                        idx,
                    )
                    self.assertEqual(dead_targets, [], f"N{lvl} Case {idx + 1} dead SVG targets: {dead_targets}")
                    if lvl == 3 and idx == 2:
                        svg_txt = page.locator("[data-game-root] svg.scene-svg").text_content() or ""
                        self.assertIn("Mededelingenbord kantine", svg_txt)
                        self.assertNotIn("Kantine mededelingenbord", svg_txt)
            self._assert_clean_runtime(c_err, p_err, blocked, "iter2-dead-targets-all")
        finally:
            ctx.close()

        # D. N4 Live Chromium SVG getBBox() check (Case 3 trace boxes & Case 5 ICT protocol card) across Desktop/iPad/Mobile,
        #    plus N4 Case 1 SMTP formatting/RFC precision & N4 Case 4 KvK QR sticker-edge clickability!
        for vp_name, vp in (
            ("desktop", {"width": 1366, "height": 768}),
            ("ipad", {"width": 768, "height": 1024}),
            ("mobile", {"width": 390, "height": 844}),
        ):
            ctx, page, c_err, p_err, blocked = self._new_strict_context(viewport=vp, has_touch=(vp_name != "desktop"))
            try:
                page.goto(f"{self._base_url}/games/n4-w1-phishing.html", wait_until="load")

                if vp_name == "desktop":
                    # Verify N4 Case 1 SMTP inspector clean formatting & RFC 7208/7489 text
                    page.locator("[data-game-root] [data-inspect='headers']").first.click()
                    smtp_info = page.evaluate(
                        """() => {
                            const pre = document.querySelector('[data-smtp-inspector]');
                            return {
                                text: pre ? pre.innerText : '',
                                html: pre ? pre.innerHTML : '',
                            };
                        }"""
                    )
                    self.assertNotIn("[FAIL] FAIL", smtp_info["text"])
                    self.assertNotIn("</span>\n", smtp_info["html"])
                    self.assertIn("external-mail.xyz", smtp_info["text"])
                    self.assertIn("Return-Path & DKIM niet aligned", smtp_info["text"])

                # N4 Case 3 (w1-n4-c3): all 4 email trace-box labels strictly inside their <rect> with >=4px right margin
                page.locator("[data-case-index='2']").click()
                c3_overflows = page.evaluate(
                    """() => {
                        const bad = [];
                        for (const g of document.querySelectorAll('[data-game-root] svg g[data-svg-target]')) {
                            const rect = g.querySelector('rect');
                            if (!rect) continue;
                            const rb = rect.getBBox();
                            const rectRight = rb.x + rb.width;
                            for (const t of g.querySelectorAll('text')) {
                                const tb = t.getBBox();
                                const textRight = tb.x + tb.width;
                                if (textRight > rectRight - 4) {
                                    bad.push({
                                        target: g.getAttribute('data-svg-target'),
                                        text: t.textContent,
                                        textRight: Math.round(textRight * 10) / 10,
                                        rectRight: Math.round(rectRight * 10) / 10,
                                    });
                                }
                            }
                        }
                        return bad;
                    }"""
                )
                self.assertEqual(c3_overflows, [], f"N4-C3 ({vp_name}) SVG text overflow: {c3_overflows}")

                if vp_name == "desktop":
                    # N4 Case 4 (KvK letter): direct SVG click on sticker-edge opens drukwerk lens
                    page.locator("[data-case-index='3']").click()
                    page.locator("[data-game-root] svg [data-svg-target='sticker-edge']").click()
                    self.assertIn("Professioneel nep-drukwerk", page.locator("[data-forensic-lens]").inner_text())

                # N4 Case 5 (w1-n4-c5): ICT INCIDENT-DESK PROTOCOL dark card text strictly inside rect with >=10px right padding
                page.locator("[data-case-index='4']").click()
                c5_overflows = page.evaluate(
                    """() => {
                        const g = document.querySelector('[data-game-root] svg g[data-svg-target="ict-protocol"]');
                        if (!g) return [{ err: 'missing ict-protocol group' }];
                        const cardRect = g.querySelector('rect');
                        const rb = cardRect.getBBox();
                        const rectRight = rb.x + rb.width;
                        const bad = [];
                        for (const t of g.querySelectorAll('text')) {
                            if ((t.getAttribute('text-anchor') || '') === 'middle') continue;
                            const tb = t.getBBox();
                            const textRight = tb.x + tb.width;
                            if (textRight > rectRight - 10) {
                                bad.push({
                                    text: t.textContent,
                                    textRight: Math.round(textRight * 10) / 10,
                                    rectRight: Math.round(rectRight * 10) / 10,
                                });
                            }
                        }
                        return bad;
                    }"""
                )
                self.assertEqual(c5_overflows, [], f"N4-C5 ({vp_name}) ICT protocol SVG text overflow: {c5_overflows}")

                self._assert_clean_runtime(c_err, p_err, blocked, f"iter2-N4-svg-{vp_name}")
            finally:
                ctx.close()


# ===========================================================================
# Class 3: Full Real Playthroughs, Certificate Gates, Reset & Differentiation
# ===========================================================================

class TestM2W1RealGameplayWalkthroughsAndDifferentiation(_PlaywrightBrowserBase):
    def _play_case_perfectly(self, page, task: dict) -> None:
        """Execute all 3 real practical steps on the currently active case via DOM clicks."""
        # Step 1: Tap/click EVERY forensic hotspot + run Checkjelinkje when available
        for hs in task["hotspots"]:
            btn = page.locator(f"[data-game-root] [data-inspect='{hs['id']}']").first
            self.assertTrue(btn.is_visible(), f"Hotspot {hs['id']} not visible in task {task['id']}")
            btn.click()
            lens_text = page.locator("[data-forensic-lens]").inner_text()
            self.assertIn(hs["realValue"][:16], lens_text)
            if hs.get("checkTool"):
                ct_btn = page.locator(f"[data-action-checktool='{hs['id']}']")
                self.assertTrue(ct_btn.is_visible())
                ct_btn.click()
                self.assertTrue(page.locator(f"[data-checktool-output='{hs['id']}']").is_visible())
            if hs["id"] == "headers":
                self.assertTrue(page.locator("[data-smtp-inspector]").is_visible())
            if hs["id"] == "ledger":
                self.assertTrue(page.locator("[data-iban-ledger]").is_visible())

        # Step 2: Tag EVERY correct DTC Phishing Bingo red flag
        for fl in task["flags"]:
            if fl["correct"]:
                chip = page.locator(f"[data-bingo-board] [data-flag-id='{fl['id']}']")
                chip.click()
                self.assertEqual(chip.get_attribute("aria-pressed"), "true")

        # Step 3: Execute the correct practical routing action
        correct_action = next(a for a in task["actions"] if a["correct"])
        page.locator(f"[data-action-router] [data-action='{correct_action['id']}']").click()
        self.assertTrue(page.locator("[data-case-debrief]").is_visible())

        # Regression: Every debrief real-world incident card MUST render non-empty Dutch body text (incl. N1!)
        if (task.get("debrief") or {}).get("incidentId"):
            inc_body = page.locator("[data-case-debrief] .w1-incident-mini p:nth-of-type(2)").inner_text().strip()
            self.assertGreater(
                len(inc_body),
                20,
                f"Task {task['id']} debrief .w1-incident-mini p:nth-of-type(2) is empty/too short: {inc_body!r}",
            )

    def test_full_gameplay_walkthrough_to_certificate_and_verify_code_all_4_levels(self) -> None:
        """8. Play ALL 4 levels (N1–N4) genuinely Case 1..5 to 100%, unlock cert, verify exact FNV-1a code & SVG download."""
        manifest = json.loads((W1_DIR / "manifest.json").read_text(encoding="utf-8"))
        student_name = "René van 't Hof"
        student_class = "MBO-WP-W1"

        for lvl in (1, 2, 3, 4):
            tasks = manifest["levels"][str(lvl)]["tasks"]
            ctx, page, c_err, p_err, blocked = self._new_strict_context(accept_downloads=True)
            try:
                page.goto(f"{self._base_url}/games/n{lvl}-w1-phishing.html", wait_until="load")

                # Verify hint button visibility matches scaffolding
                if lvl in (1, 2):
                    self.assertTrue(page.locator("[data-btn-hint]").is_visible())
                    page.locator("[data-btn-hint]").click()
                    self.assertTrue(page.locator("[data-hint-box]").is_visible())
                else:
                    self.assertEqual(page.locator("[data-btn-hint]").count(), 0)

                for idx, task in enumerate(tasks):
                    # Verify every single case renders a substantial inline SVG and 0px overflow
                    self._assert_no_overflow(page, f"walk-N{lvl}-c{idx + 1}")
                    svg_ok = page.evaluate(
                        """() => {
                            const root = document.querySelector('[data-game-root]');
                            for (const s of root.querySelectorAll('svg')) {
                                const r = s.getBoundingClientRect();
                                if (r.width >= 200 && r.height >= 100) {
                                    const prims = s.querySelectorAll('path,rect,circle,ellipse,polygon,polyline,line,text').length;
                                    if (prims >= 12) return true;
                                }
                            }
                            return false;
                        }"""
                    )
                    self.assertTrue(svg_ok, f"N{lvl} Case {idx + 1} ({task['id']}) lacks rich inline SVG")

                    self._play_case_perfectly(page, task)
                    self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), f"{idx + 1} / {len(tasks)}")
                    self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), f"{(idx + 1) * 20}%")
                    self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")

                    if idx < len(tasks) - 1:
                        page.locator("[data-btn-next-case]").click()

                # Certificate MUST auto-unlock on Case 5 completion at 100%
                cert_panel = page.locator("[data-certificate-panel]")
                self.assertTrue(cert_panel.is_visible(), f"N{lvl}: certificate panel did not auto-unlock!")

                # Regression: Revisiting Case 1 after all 5 cases are complete dynamically shows [data-btn-scroll-cert]
                page.locator("[data-case-index='0']").click()
                self.assertTrue(
                    page.locator("[data-case-debrief] [data-btn-scroll-cert]").is_visible(),
                    f"N{lvl}: revisiting Case 1 after all 5 done should show [data-btn-scroll-cert]",
                )
                self.assertEqual(page.locator("[data-case-debrief] [data-btn-next-case]").count(), 0)

                # Reject empty/whitespace student name
                page.locator("[data-student-name-input]").fill("   ")
                page.locator("[data-generate-cert-btn]").click()
                self.assertEqual(page.locator("[data-student-name-input]").get_attribute("aria-invalid"), "true")
                self.assertTrue(page.locator("[data-cert-form-error]").is_visible())

                # Enter valid accented name + klas and generate verifiable certificate
                page.locator("[data-student-name-input]").fill(student_name)
                page.locator("[data-student-class-input]").fill(student_class)
                page.locator("[data-generate-cert-btn]").click()

                expected_code = py_verify_code(lvl, 1, 100, student_name)
                rendered_code = page.locator("[data-verify-code-output]").inner_text().strip()
                self.assertEqual(rendered_code, expected_code, f"N{lvl}: VerifyCode mismatch")

                js_verify = page.evaluate(
                    "([code, name]) => window.ROCvACyber.VerifyCode.verify(code, name)",
                    [rendered_code, "  RENÉ   van 't hof "],
                )
                self.assertTrue(js_verify["valid"])
                self.assertEqual(js_verify["level"], lvl)
                self.assertEqual(js_verify["week"], 1)
                self.assertEqual(js_verify["score"], 100)

                # Certificate SVG preview parses cleanly as valid XML and contains the code
                cert_svg_xml = page.locator(".cert-print-sheet svg").evaluate("el => el.outerHTML")
                ET.fromstring(cert_svg_xml)
                self.assertIn(expected_code, cert_svg_xml)

                # Print & SVG download buttons visible; download emits valid SVG starting with XML prolog
                self.assertTrue(page.locator("[data-btn-print-cert]").is_visible())
                self.assertTrue(page.locator("[data-btn-download-cert]").is_visible())
                with page.expect_download() as dl_info:
                    page.locator("[data-btn-download-cert]").click()
                dl_path = dl_info.value.path()
                dl_content = Path(dl_path).read_text(encoding="utf-8")
                self.assertTrue(dl_content.startswith('<?xml version="1.0" encoding="UTF-8"?>'))
                ET.fromstring(dl_content)

                self._assert_clean_runtime(c_err, p_err, blocked, f"full-walkthrough-N{lvl}")
            finally:
                ctx.close()

    def test_wrong_answers_error_counter_feedback_and_79_percent_certificate_blocked(self) -> None:
        """9. Wrong actions increment errors + feedback; <80% real run & exact 79% block cert; 80% unlocks."""
        manifest = json.loads((W1_DIR / "manifest.json").read_text(encoding="utf-8"))
        tasks = manifest["levels"]["2"]["tasks"]

        ctx, page, c_err, p_err, blocked = self._new_strict_context()
        try:
            page.goto(f"{self._base_url}/games/n2-w1-phishing.html", wait_until="load")

            # Play all 5 cases WITHOUT inspecting/tagging and making 1 wrong action on each -> 5 x 6 = 30% (<80%)
            for idx, task in enumerate(tasks):
                wrong_act = next(a for a in task["actions"] if not a["correct"])
                right_act = next(a for a in task["actions"] if a["correct"])
                page.locator(f"[data-action-router] [data-action='{wrong_act['id']}']").click()
                self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), str(idx + 1))
                banner = page.locator("[data-feedback-banner]")
                self.assertEqual(banner.get_attribute("data-feedback-kind"), "danger")
                self.assertGreater(len(banner.inner_text().strip()), 20)

                page.locator(f"[data-action-router] [data-action='{right_act['id']}']").click()
                if idx < len(tasks) - 1:
                    page.locator("[data-btn-next-case]").click()

            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "30%")
            self.assertTrue(page.locator("[data-certificate-panel]").is_visible())
            self.assertTrue(page.locator("[data-btn-retry]").is_visible())
            self.assertEqual(page.locator("[data-generate-cert-btn]").count(), 0)
            self.assertNotRegex(page.locator("body").inner_text(), r"ROCVA-N\d-W\d-\d+-[0-9A-F]{4}")

            # Keyboard focus flow on <80% completion:
            # Enter on [data-btn-scroll-cert] -> focuses BUTTON[data-btn-retry] -> Enter on [data-btn-retry]
            # -> hides cert panel, resets state to 0% / 0 / 0 / 5, and lands focus cleanly on BUTTON[data-case-index="0"] (NOT BODY)
            scroll_cert_btn = page.locator("[data-btn-scroll-cert]")
            scroll_cert_btn.focus()
            page.keyboard.press("Enter")
            focused_retry = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, isRetry: document.activeElement.hasAttribute('data-btn-retry') })"
            )
            self.assertEqual(focused_retry["tag"], "BUTTON")
            self.assertTrue(focused_retry["isRetry"], f"Expected focus on [data-btn-retry] after scroll-cert: {focused_retry}")

            page.keyboard.press("Enter")
            focused_after_retry = page.evaluate(
                """() => ({
                    tag: document.activeElement ? document.activeElement.tagName : null,
                    caseIdx: document.activeElement ? document.activeElement.getAttribute('data-case-index') : null,
                    certHidden: Boolean(document.querySelector('[data-certificate-panel]').hidden),
                })"""
            )
            self.assertEqual(focused_after_retry["tag"], "BUTTON", f"Retry dropped focus to {focused_after_retry}")
            self.assertEqual(focused_after_retry["caseIdx"], "0", f"Retry did not focus [data-case-index='0']: {focused_after_retry}")
            self.assertTrue(focused_after_retry["certHidden"])
            self.assertFalse(page.locator("[data-certificate-panel]").is_visible())
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 5")

            # Pressing Enter on HUD [data-btn-reset] keeps focus on BUTTON[data-btn-reset] (NOT stolen to [data-case-index="0"])
            page.locator("[data-btn-reset]").focus()
            page.keyboard.press("Enter")
            focused_after_reset = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, isReset: document.activeElement.hasAttribute('data-btn-reset'), caseIdx: document.activeElement.getAttribute('data-case-index') })"
            )
            self.assertEqual(focused_after_reset["tag"], "BUTTON")
            self.assertTrue(focused_after_reset["isReset"], f"HUD reset stole focus: {focused_after_reset}")
            self.assertIsNone(focused_after_reset["caseIdx"])

            # Exact boundary check: 79% strictly blocked, 80% strictly unlocked
            page.evaluate(
                """() => {
                    const p = document.querySelector('[data-certificate-panel]');
                    window.ROCvACyber.Certificate.show(p, { level: 2, week: 1, score: 79, passThreshold: 80 });
                }"""
            )
            self.assertEqual(page.locator("[data-generate-cert-btn]").count(), 0)
            self.assertTrue(page.locator("[data-btn-retry]").is_visible())

            page.evaluate(
                """() => {
                    const p = document.querySelector('[data-certificate-panel]');
                    window.ROCvACyber.Certificate.show(p, { level: 2, week: 1, score: 80, passThreshold: 80 });
                }"""
            )
            self.assertTrue(page.locator("[data-generate-cert-btn]").is_visible())
            page.locator("[data-student-name-input]").fill("Amina El-Idrissi")
            page.locator("[data-generate-cert-btn]").click()
            self.assertEqual(
                page.locator("[data-verify-code-output]").inner_text().strip(),
                py_verify_code(2, 1, 80, "Amina El-Idrissi"),
            )

            self._assert_clean_runtime(c_err, p_err, blocked, "threshold-79-vs-80")
        finally:
            ctx.close()

    def test_opnieuw_complete_reset_idempotency_including_visible_certificate(self) -> None:
        """10. Opnieuw resets score/progress/errors/stage idempotently 3x AND clears visible certificate + code."""
        manifest = json.loads((W1_DIR / "manifest.json").read_text(encoding="utf-8"))

        for lvl in (1, 2, 3, 4):
            task1 = manifest["levels"][str(lvl)]["tasks"][0]
            wrong_act = next(a for a in task1["actions"] if not a["correct"])
            right_act = next(a for a in task1["actions"] if a["correct"])

            ctx, page, c_err, p_err, blocked = self._new_strict_context()
            try:
                page.goto(f"{self._base_url}/games/n{lvl}-w1-phishing.html", wait_until="load")

                # Mutate state (inspect + wrong + right -> progress 1/5, score > 0, errors 1)
                page.locator(f"[data-game-root] [data-inspect='{task1['hotspots'][0]['id']}']").first.click()
                page.locator(f"[data-action-router] [data-action='{wrong_act['id']}']").click()
                page.locator(f"[data-action-router] [data-action='{right_act['id']}']").click()
                self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "1 / 5")
                self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "1")

                # Click Opnieuw 3x consecutively -> stays cleanly at 0 / 5, 0%, 0 errors
                for _ in range(3):
                    page.locator("[data-btn-reset]").click()
                    self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 5")
                    self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
                    self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")

                # Second cycle works cleanly after reset
                page.locator(f"[data-game-root] [data-inspect='{task1['hotspots'][0]['id']}']").first.click()
                self.assertIn(task1["hotspots"][0]["realValue"][:12], page.locator("[data-forensic-lens]").inner_text())

                # Reveal certificate + generate code, then click Opnieuw -> panel MUST hide and code MUST disappear
                page.evaluate(
                    """(lvl) => {
                        const p = document.querySelector('[data-certificate-panel]');
                        window.ROCvACyber.Certificate.show(p, { level: lvl, week: 1, score: 90, passThreshold: 80 });
                    }""",
                    lvl,
                )
                page.locator("[data-student-name-input]").fill("Reset Test")
                page.locator("[data-generate-cert-btn]").click()
                gen_code = page.locator("[data-verify-code-output]").inner_text().strip()
                self.assertEqual(gen_code, py_verify_code(lvl, 1, 90, "Reset Test"))

                page.locator("[data-btn-reset]").click()
                self.assertFalse(
                    page.locator("[data-certificate-panel]").is_visible(),
                    f"N{lvl}: certificate panel still visible after Opnieuw!",
                )
                self.assertNotIn(gen_code, page.locator("body").inner_text())
                self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
                self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 5")
                self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")

                self._assert_clean_runtime(c_err, p_err, blocked, f"reset-N{lvl}")
            finally:
                ctx.close()

    def test_level_authentic_scenarios_n1_n2_n3_ai_n4_smtp_and_four_level_differentiation(self) -> None:
        """11. Authentic N1–N4 scenarios, all 5 F07 pillars, Jaccard differentiation, N1 1F & N3 AI & N4 SMTP."""
        strip_re = re.compile(
            r"\b(?:niveau\s*[1-4]|mbo\s*(?:niveau\s*)?[1-4]|entree|basisberoeps|vakopleiding|middenkader|n[1-4])\b",
            re.IGNORECASE,
        )
        fps: dict[int, dict[str, object]] = {}

        for lvl in (1, 2, 3, 4):
            ctx, page, c_err, p_err, blocked = self._new_strict_context()
            try:
                page.goto(f"{self._base_url}/games/n{lvl}-w1-phishing.html", wait_until="load")
                stage_data = page.evaluate(
                    """() => {
                        const root = document.querySelector('[data-game-root]');
                        const chunks = [];
                        for (const el of root.querySelectorAll('p, li, h2, h3')) {
                            if (el.closest('button, nav, [data-certificate-panel]')) continue;
                            const st = getComputedStyle(el);
                            if (st.display === 'none' || st.visibility === 'hidden') continue;
                            const t = (el.innerText || '').trim();
                            if (t) chunks.push(t);
                        }
                        return {
                            stageText: (root.innerText || '').trim(),
                            proseChunks: chunks,
                            hasHint: Boolean(document.querySelector('[data-btn-hint]')),
                            hasReadAloud: Boolean(document.querySelector('[data-btn-read-aloud]')),
                            cfg: window.GAME_CONFIG,
                        };
                    }"""
                )
                page.locator("[data-explanation-toggle]").click()
                drawer_text = page.locator("[data-explanation-drawer]").inner_text()
                full_text = f"{stage_data['stageText']}\n{drawer_text}"

                # Compute sentence length metric matching E2E collect_level_fingerprint
                lengths: list[int] = []
                for chunk in stage_data["proseChunks"]:
                    for sent in re.split(r"[.!?]+", chunk):
                        words = re.findall(r"[A-Za-zÀ-ÿ0-9'-]+", sent)
                        if len(words) >= 4:
                            lengths.append(len(words))
                mean_w = sum(lengths) / len(lengths) if lengths else 0.0

                stripped = strip_re.sub(" ", full_text.lower())
                tokens = set(re.findall(r"[a-zà-ÿ0-9]{3,}", stripped))
                tasks_hash = hashlib.sha256(
                    json.dumps(stage_data["cfg"]["tasks"], sort_keys=True, ensure_ascii=False).encode("utf-8")
                ).hexdigest()

                fps[lvl] = {
                    "stage_text": stage_data["stageText"],
                    "full_text": full_text,
                    "tokens": tokens,
                    "mean_words": mean_w,
                    "has_hint": stage_data["hasHint"],
                    "has_read_aloud": stage_data["hasReadAloud"],
                    "tasks_hash": tasks_hash,
                    "cfg_text": json.dumps(stage_data["cfg"], ensure_ascii=False),
                }
                self._assert_clean_runtime(c_err, p_err, blocked, f"fingerprint-N{lvl}")
            finally:
                ctx.close()

        # Distinct tasks hashes
        self.assertEqual(len({fps[lvl]["tasks_hash"] for lvl in (1, 2, 3, 4)}), 4)

        # Jaccard similarity bounds
        def jaccard(a: set[str], b: set[str]) -> float:
            return len(a & b) / len(a | b) if (a | b) else 1.0

        sim_n1_n4 = jaccard(fps[1]["tokens"], fps[4]["tokens"])
        self.assertLess(sim_n1_n4, 0.75, f"N1 vs N4 Jaccard too high: {sim_n1_n4:.3f}")
        for a, b in ((1, 2), (2, 3), (3, 4)):
            sim = jaccard(fps[a]["tokens"], fps[b]["tokens"])
            self.assertLess(sim, 0.92, f"N{a} vs N{b} Jaccard too high: {sim:.3f}")

        # N1 Entree 1F authenticity
        self.assertGreater(fps[1]["mean_words"], 0.0)
        self.assertLessEqual(fps[1]["mean_words"], 12.5, f"N1 mean words too high: {fps[1]['mean_words']:.2f}")
        self.assertTrue(fps[1]["has_hint"] and fps[1]["has_read_aloud"])
        self.assertRegex(fps[1]["full_text"], r"(?i)(pakket|sms|link|phishing|checken)")
        self.assertIsNone(re.search(r"\b(SPF|DKIM|DMARC|Return-Path|RBAC|NEN\s*7510|NIS2)\b", fps[1]["stage_text"], re.IGNORECASE))

        # N2 Basisberoeps authenticity
        self.assertTrue(fps[2]["has_hint"] and not fps[2]["has_read_aloud"])
        self.assertRegex(fps[2]["full_text"], r"(?i)(qr|smishing|quishing|link|inbox|phishing)")
        self.assertRegex(fps[2]["full_text"], r"(?i)(check\.veiliginternetten\.nl|checkjelinkje)")

        # N3 Vakopleiding AI-flawless + BPV physical social engineering authenticity
        self.assertFalse(fps[3]["has_hint"] or fps[3]["has_read_aloud"])
        self.assertRegex(fps[3]["full_text"], r"(?i)\b(ai|kunstmatige\s+intelligentie|generatieve)\b")
        self.assertRegex(fps[3]["full_text"], r"(?i)(spelfout|taalfout|foutloo?s|foutloze)")
        self.assertRegex(fps[3]["cfg_text"], r"(?i)(tailgating|usb|receptie|balie)")

        # N4 Middenkader SMTP + CEO-fraude + colleague coaching authenticity
        self.assertFalse(fps[4]["has_hint"] or fps[4]["has_read_aloud"])
        self.assertRegex(fps[4]["full_text"], r"(?i)\b(spf|dkim|dmarc|return-path)\b")
        self.assertRegex(fps[4]["full_text"], r"(?i)(ceo-?fraude|path[eé]|bol\.com|crelan)")
        self.assertRegex(fps[4]["cfg_text"], r"(?i)(meldcultuur|schaamte|collega|4-ogenprincipe)")

        # Combined Week 1 covers all 5 F07 curriculum pillars
        all_w1 = "\n".join(str(fps[lvl]["full_text"]) + "\n" + str(fps[lvl]["cfg_text"]) for lvl in (1, 2, 3, 4))
        for pillar in (
            r"(?i)\bphishing\b",
            r"(?i)(\bsmishing\b|\bsms\b)",
            r"(?i)\b(quishing|qr-?code|qr)\b",
            r"(?i)(domein|afzender|url|link)",
            r"(?i)(check\.veiliginternetten\.nl|checkjelinkje|fraudehelpdesk|088[\s-]*786\s*73\s*72)",
        ):
            self.assertRegex(all_w1, pillar, f"Combined Week 1 missing F07 pillar: {pillar}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
