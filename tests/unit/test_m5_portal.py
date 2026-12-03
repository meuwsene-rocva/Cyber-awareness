"""
Milestone M5 Comprehensive Unit, Static & Headless Chromium Playwright Test Suite
Features F13 (Unified Online 5-Week Learning Portal: index.html) &
         F14 (Teacher Hub, VerifyCode-Checker, Canvas Embed Generator & README: docent.html, README.md).

Strictly Read-Only: Never modifies any repository file.
Uses Python stdlib unittest + single-browser-reuse headless Chromium Playwright +
local ThreadingHTTPServer + dual-layer HTTP & WebSocket offline network guard.
"""

from __future__ import annotations

from functools import partial
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import subprocess
import threading
import unittest


REPO_ROOT = Path(__file__).resolve().parents[2]
INDEX_HTML = REPO_ROOT / "index.html"
DOCENT_HTML = REPO_ROOT / "docent.html"
PORTAL_CSS = REPO_ROOT / "portal" / "portal.css"
PORTAL_JS = REPO_ROOT / "portal" / "portal.js"
README_MD = REPO_ROOT / "README.md"

WEEK_SLUGS = {
    1: "phishing",
    2: "accounts",
    3: "fraude-ai",
    4: "ransomware-netwerk",
    5: "crisis-examen",
}

CANONICAL_IMSCC_PATHS = [
    "canvas-export/cyber-awareness-mbo-alle-niveaus.imscc",
    "canvas-export/cyber-awareness-mbo-niveau-1.imscc",
    "canvas-export/cyber-awareness-mbo-niveau-2.imscc",
    "canvas-export/cyber-awareness-mbo-niveau-3.imscc",
    "canvas-export/cyber-awareness-mbo-niveau-4.imscc",
]

GITHUB_PAGES_BASE = "https://meuwsene-rocva.github.io/Cyber-awareness"


# ---------------------------------------------------------------------------
# Reference Helpers: FNV-1a, WCAG Contrast, Victim-Blaming, HTML Auditor
# ---------------------------------------------------------------------------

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


def _srgb_channel(c_int: int) -> float:
    c = c_int / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb_contrast_ratio(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    l1 = 0.2126 * _srgb_channel(fg[0]) + 0.7152 * _srgb_channel(fg[1]) + 0.0722 * _srgb_channel(fg[2])
    l2 = 0.2126 * _srgb_channel(bg[0]) + 0.7152 * _srgb_channel(bg[1]) + 0.0722 * _srgb_channel(bg[2])
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


_VICTIM_BLAMING_PATTERNS = [
    re.compile(r"\beigen\s+schuld\b", re.IGNORECASE),
    re.compile(r"\bzelf\s+schuld\b", re.IGNORECASE),
    re.compile(r"\bhad\s+je\s+maar\s+(?:geen|niet)\b", re.IGNORECASE),
    re.compile(r"\bje\s+had\s+(?:geen|niet)\s+moeten\b", re.IGNORECASE),
    re.compile(r"\bdom\s+van\s+je\b", re.IGNORECASE),
    re.compile(r"\bdom\s+dat\s+je\b", re.IGNORECASE),
    re.compile(r"\bjouw\s+eigen\s+fout\b", re.IGNORECASE),
    re.compile(r"\bje\s+moet\s+je\s+schamen\b", re.IGNORECASE),
]

_NEGATION_RE = re.compile(r"\b(niet|nooit|geen)\b", re.IGNORECASE)


def find_unnegated_victim_blaming(text: str) -> list[str]:
    """Return any unnegated victim-blaming phrases (clause-local Dutch negation guard)."""
    hits: list[str] = []
    for pat in _VICTIM_BLAMING_PATTERNS:
        for m in pat.finditer(text):
            prefix = text[max(0, m.start() - 40) : m.start()]
            clause_prefix = re.split(r"[.!?;:,\n]", prefix)[-1]
            if not _NEGATION_RE.search(clause_prefix):
                hits.append(f"{m.group(0)!r} in context {text[max(0, m.start() - 25):m.end() + 25]!r}")
    return hits


_FOREIGN_AGENCY_PATTERNS = [
    re.compile(r"\b911\b"),
    re.compile(r"\bAction\s+Fraud\b", re.IGNORECASE),
    re.compile(r"\bFTC\b"),
    re.compile(r"\bIC3\b"),
    re.compile(r"\bFBI\b"),
]


def find_foreign_agencies(text: str) -> list[str]:
    hits: list[str] = []
    for pat in _FOREIGN_AGENCY_PATTERNS:
        for m in pat.finditer(text):
            hits.append(m.group(0))
    return hits


class _HtmlStaticAuditor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: str | None = None
        self.has_charset_utf8 = False
        self.has_viewport = False
        self.has_description = False
        self.title_text = ""
        self._in_title = False
        self.h1_count = 0
        self.header_count = 0
        self.main_count = 0
        self.footer_count = 0
        self.iframe_count = 0
        self.has_skip_link = False
        self.body_attrs: dict[str, str | None] = {}
        self.script_tags: list[dict[str, str | None]] = []
        self.link_tags: list[dict[str, str | None]] = []
        self.img_tags: list[dict[str, str | None]] = []
        self.title_attrs_found: list[tuple[str, str | None]] = []
        self.inline_scripts: list[str] = []
        self._in_inline_script = False
        self._script_chunks: list[str] = []
        self.verify_form_attrs: dict[str, str | None] | None = None
        self.verify_code_input_attrs: dict[str, str | None] | None = None
        self.verify_name_input_attrs: dict[str, str | None] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        ad = {k.lower(): v for k, v in attrs}
        if "title" in ad:
            self.title_attrs_found.append((t, ad.get("title")))
        if t == "html":
            self.html_lang = ad.get("lang")
        elif t == "body":
            self.body_attrs = ad
        elif t == "meta":
            if (ad.get("charset") or "").lower() == "utf-8":
                self.has_charset_utf8 = True
            if (ad.get("name") or "").lower() == "viewport" and "width=device-width" in (ad.get("content") or ""):
                self.has_viewport = True
            if (ad.get("name") or "").lower() == "description" and len((ad.get("content") or "").strip()) >= 20:
                self.has_description = True
        elif t == "title":
            self._in_title = True
        elif t == "h1":
            self.h1_count += 1
        elif t == "header":
            self.header_count += 1
        elif t == "main":
            self.main_count += 1
        elif t == "footer":
            self.footer_count += 1
        elif t == "iframe":
            self.iframe_count += 1
        elif t == "a":
            cls = (ad.get("class") or "").split()
            if "skip-link" in cls:
                self.has_skip_link = True
        elif t == "link":
            self.link_tags.append(ad)
        elif t == "img":
            self.img_tags.append(ad)
        elif t == "script":
            self.script_tags.append(ad)
            if not ad.get("src"):
                self._in_inline_script = True
                self._script_chunks = []
        elif t == "form" and "data-verify-form" in ad:
            self.verify_form_attrs = ad
        elif t == "input":
            if "data-verify-code-input" in ad:
                self.verify_code_input_attrs = ad
            if "data-verify-name-input" in ad:
                self.verify_name_input_attrs = ad

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self._in_title = False
        elif t == "script" and self._in_inline_script:
            self._in_inline_script = False
            self.inline_scripts.append("".join(self._script_chunks))

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_text += data
        if self._in_inline_script:
            self._script_chunks.append(data)


class _QuietHandler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Connection", "close")
        super().end_headers()

    def copyfile(self, source, outputfile) -> None:
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionResetError):
            return

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class _LocalStaticServer(ThreadingHTTPServer):
    request_queue_size = 64
    allow_reuse_address = True
    daemon_threads = True


# ---------------------------------------------------------------------------
# Class 1: Static Contract, JS Syntax, Zero-CDN, Safety & README Links
# ---------------------------------------------------------------------------

class TestM5PortalAndTeacherStatic(unittest.TestCase):
    def test_01_files_syntax_html_contract_and_zero_cdn(self) -> None:
        for path in (INDEX_HTML, DOCENT_HTML, PORTAL_CSS, PORTAL_JS, README_MD):
            self.assertTrue(path.is_file(), f"Missing required M5 deliverable: {path}")
            path.read_text(encoding="utf-8")

        # 1) JS syntax check via node --check
        proc = subprocess.run(
            ["node", "--check", str(PORTAL_JS)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"node --check portal/portal.js failed:\n{proc.stderr}")

        # 2) CSS zero-CDN & zero hover-only tooltip check
        css_text = PORTAL_CSS.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"@import\b", css_text, re.IGNORECASE), "portal.css must not use @import")
        self.assertIsNone(
            re.search(r"url\(\s*['\"]?(?:https?:)?//", css_text, re.IGNORECASE),
            "portal.css must not reference remote URLs",
        )
        self.assertIsNone(
            re.search(r":hover\s*::(?:before|after)", css_text, re.IGNORECASE),
            "portal.css must not create :hover::before/:hover::after tooltips",
        )

        # 3) Static HTML contract & zero-CDN audit on index.html and docent.html
        for html_path in (INDEX_HTML, DOCENT_HTML):
            raw = html_path.read_text(encoding="utf-8")
            auditor = _HtmlStaticAuditor()
            auditor.feed(raw)

            self.assertEqual(auditor.html_lang, "nl", f"{html_path.name}: lang='nl' required")
            self.assertTrue(auditor.has_charset_utf8, f"{html_path.name}: UTF-8 charset required")
            self.assertTrue(auditor.has_viewport, f"{html_path.name}: responsive viewport required")
            self.assertTrue(auditor.has_description, f"{html_path.name}: meta description required")
            self.assertGreaterEqual(len(auditor.title_text.strip()), 15, f"{html_path.name}: descriptive <title> required")
            self.assertEqual(auditor.h1_count, 1, f"{html_path.name}: exactly one <h1> required")
            self.assertGreaterEqual(auditor.header_count, 1, f"{html_path.name}: <header> required")
            self.assertEqual(auditor.main_count, 1, f"{html_path.name}: single <main> required")
            self.assertGreaterEqual(auditor.footer_count, 1, f"{html_path.name}: <footer> required")
            self.assertTrue(auditor.has_skip_link, f"{html_path.name}: .skip-link required")
            self.assertEqual(auditor.iframe_count, 0, f"{html_path.name}: zero live <iframe> tags allowed in static HTML")
            self.assertEqual(auditor.title_attrs_found, [], f"{html_path.name}: zero title= hover attributes allowed")

            # Verify all <link href> are local relative assets that exist on disk
            self.assertEqual(len(auditor.link_tags), 3, f"{html_path.name}: expected exactly 3 local stylesheets")
            for link in auditor.link_tags:
                href = link.get("href") or ""
                self.assertFalse(
                    href.startswith(("http://", "https://", "//")),
                    f"{html_path.name}: forbidden remote stylesheet {href!r}",
                )
                self.assertTrue((REPO_ROOT / href).is_file(), f"{html_path.name}: missing stylesheet {href!r}")

            # Verify all <script> are classic local relative scripts (zero type='module')
            self.assertEqual(len(auditor.script_tags), 4, f"{html_path.name}: expected exactly 4 classic scripts")
            for sc in auditor.script_tags:
                self.assertNotEqual((sc.get("type") or "").lower(), "module", f"{html_path.name}: ES modules forbidden")
                src = sc.get("src") or ""
                self.assertTrue(src, f"{html_path.name}: expected external local script src")
                self.assertFalse(
                    src.startswith(("http://", "https://", "//")),
                    f"{html_path.name}: forbidden remote script {src!r}",
                )
                self.assertTrue((REPO_ROOT / src).is_file(), f"{html_path.name}: missing script {src!r}")

            # Verify zero remote <img>
            for img in auditor.img_tags:
                src = img.get("src") or ""
                self.assertFalse(src.startswith(("http://", "https://", "//")), f"{html_path.name}: remote img {src!r}")

            # Verify zero inline scripts with syntax issues
            for idx, snippet in enumerate(auditor.inline_scripts):
                chk = subprocess.run(["node", "--check", "-"], input=snippet, text=True, capture_output=True)
                self.assertEqual(chk.returncode, 0, f"{html_path.name} inline script #{idx} failed syntax check")

    def test_02_dutch_safety_zero_victim_blaming_and_docent_form_hygiene(self) -> None:
        for path in (INDEX_HTML, DOCENT_HTML, PORTAL_JS, PORTAL_CSS, README_MD):
            content = path.read_text(encoding="utf-8")
            self.assertEqual(find_foreign_agencies(content), [], f"Foreign agency found in {path.name}")
            self.assertEqual(find_unnegated_victim_blaming(content), [], f"Victim-blaming found in {path.name}")

        # Verify zero direct fetch() or window.localStorage calls in portal.js
        js_text = PORTAL_JS.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\bfetch\s*\(", js_text), "portal.js must not call fetch()")
        self.assertIsNone(re.search(r"\blocalStorage\b", js_text), "portal.js must use ROCvACyber.SafeStorage only")

        # Verify body attributes (NO data-standalone-game='true')
        idx_auditor = _HtmlStaticAuditor()
        idx_auditor.feed(INDEX_HTML.read_text(encoding="utf-8"))
        self.assertEqual(idx_auditor.body_attrs.get("data-portal-page"), "student")
        self.assertNotIn("data-standalone-game", idx_auditor.body_attrs)

        doc_auditor = _HtmlStaticAuditor()
        doc_auditor.feed(DOCENT_HTML.read_text(encoding="utf-8"))
        self.assertEqual(doc_auditor.body_attrs.get("data-portal-page"), "docent")
        self.assertNotIn("data-standalone-game", doc_auditor.body_attrs)

        # Verify docent.html VerifyCode form has novalidate and inputs omit required/pattern
        self.assertIsNotNone(doc_auditor.verify_form_attrs, "Missing [data-verify-form]")
        self.assertIn("novalidate", doc_auditor.verify_form_attrs or {})
        self.assertIsNotNone(doc_auditor.verify_code_input_attrs, "Missing [data-verify-code-input]")
        self.assertNotIn("required", doc_auditor.verify_code_input_attrs or {})
        self.assertNotIn("pattern", doc_auditor.verify_code_input_attrs or {})
        self.assertIsNotNone(doc_auditor.verify_name_input_attrs, "Missing [data-verify-name-input]")
        self.assertNotIn("required", doc_auditor.verify_name_input_attrs or {})
        self.assertNotIn("pattern", doc_auditor.verify_name_input_attrs or {})

    def test_03_readme_all_20_games_and_zero_broken_relative_links(self) -> None:
        raw = README_MD.read_text(encoding="utf-8")
        # Strip fenced code blocks before scanning links
        no_code = re.sub(r"```[\s\S]*?```", "", raw)

        # Zero external image badges
        self.assertIsNone(re.search(r"!\[[^\]]*\]\(https?://", no_code), "README.md must not include external image badges")

        # Extract all Markdown links [label](target)
        links = re.findall(r"(?<!!)\[[^\]]+\]\(([^)]+)\)", no_code)
        rel_links = [
            target.split("#", 1)[0].strip()
            for target in links
            if not target.strip().startswith(("http://", "https://", "mailto:", "#"))
        ]
        self.assertGreaterEqual(len(rel_links), 22, f"Expected >=22 relative links, got {len(rel_links)}")

        # Every single relative link MUST resolve to an existing file on disk
        for target in rel_links:
            resolved = (REPO_ROOT / target).resolve()
            self.assertTrue(resolved.is_file(), f"Broken relative Markdown link in README.md: {target!r}")

        rel_set = set(rel_links)
        self.assertIn("index.html", rel_set)
        self.assertIn("docent.html", rel_set)
        for lvl in range(1, 5):
            for wk, slug in WEEK_SLUGS.items():
                expected = f"games/n{lvl}-w{wk}-{slug}.html"
                self.assertIn(expected, rel_set, f"README.md missing relative link to {expected}")

        # Verify all 5 canonical .imscc archive names and CLI commands are documented
        for imscc_path in CANONICAL_IMSCC_PATHS:
            self.assertIn(imscc_path, raw, f"README.md missing .imscc archive reference: {imscc_path}")
        for cmd_token in ("build_games.py", "build_imscc.py", "validate_imscc.py", "unittest", "node --check"):
            self.assertIn(cmd_token, raw, f"README.md missing CLI token: {cmd_token}")


# ---------------------------------------------------------------------------
# Class 2: Live Headless Chromium Playwright Tests (HTTP, file://, Faults, E2E)
# ---------------------------------------------------------------------------

class TestM5PortalAndTeacherBrowser(unittest.TestCase):
    _server: ThreadingHTTPServer
    _server_thread: threading.Thread
    _base_url: str
    _pw: object
    _browser: object

    @classmethod
    def setUpClass(cls) -> None:
        from playwright.sync_api import sync_playwright

        handler = partial(_QuietHandler, directory=str(REPO_ROOT))
        cls._server = _LocalStaticServer(("127.0.0.1", 0), handler)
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
            if getattr(cls, "_browser", None) is not None:
                cls._browser.close()
        finally:
            try:
                if getattr(cls, "_pw", None) is not None:
                    cls._pw.stop()
            finally:
                if getattr(cls, "_server", None) is not None:
                    cls._server.shutdown()
                    cls._server.server_close()

    def _new_guarded_context(
        self,
        *,
        viewport: dict[str, int] | None = None,
        has_touch: bool = False,
        allow_file: bool = False,
        init_script: str | None = None,
    ):
        ctx = self._browser.new_context(
            viewport=viewport or {"width": 1366, "height": 768},
            has_touch=has_touch,
        )
        blocked_ext: list[str] = []
        console_errors: list[str] = []
        page_errors: list[str] = []

        def _is_allowed(url: str) -> bool:
            if url.startswith((self._base_url + "/", self._base_url, "data:", "blob:", "about:")):
                if url.startswith(self._base_url) and len(url) > len(self._base_url) and url[len(self._base_url)] not in ("/", "?", "#"):
                    return False
                return True
            if allow_file and url.startswith("file://"):
                return True
            return False

        allowed_alt = rf"{re.escape(self._base_url)}(?:[/\?#]|$)|data:|blob:|about:"
        if allow_file:
            allowed_alt += r"|file://"
        ext_url_re = re.compile(rf"^(?!{allowed_alt})")

        def _route_handler(route) -> None:
            url = route.request.url
            if _is_allowed(url):
                route.continue_()
            else:
                blocked_ext.append(url)
                route.abort()

        ctx.route(ext_url_re, _route_handler)

        def _ws_handler(ws) -> None:
            url = ws.url
            if not _is_allowed(url):
                blocked_ext.append(url)
                ws.close()

        if hasattr(ctx, "route_web_socket"):
            ctx.route_web_socket(re.compile(r"^wss?://"), _ws_handler)

        if init_script:
            ctx.add_init_script(init_script)

        page = ctx.new_page()
        page.on("request", lambda req: blocked_ext.append(req.url) if not _is_allowed(req.url) and req.url not in blocked_ext else None)
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))
        return ctx, page, console_errors, page_errors, blocked_ext

    def _assert_clean_run(self, console_errors: list[str], page_errors: list[str], blocked_ext: list[str]) -> None:
        self.assertEqual(console_errors, [], f"Unexpected console errors: {console_errors}")
        self.assertEqual(page_errors, [], f"Unexpected page errors: {page_errors}")
        self.assertEqual(blocked_ext, [], f"Unexpected external network requests: {blocked_ext}")

    def _audit_layout_touch_contrast_and_svg(self, page, label: str) -> None:
        # 1) Strict 0px horizontal overflow
        overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        self.assertLessEqual(overflow, 0, f"{label}: horizontal overflow of {overflow}px detected")

        # 2) Zero [title] attributes anywhere in DOM (no hover-only clues)
        title_count = page.evaluate("() => document.querySelectorAll('[title]').length")
        self.assertEqual(title_count, 0, f"{label}: found {title_count} hover-only [title] attributes")

        # 3) Every visible interactive control >= 44x44px (43.5px float tolerance)
        small_targets = page.evaluate("""() => {
            const sel = 'button, input, select, textarea, summary, [role="button"], [role="tab"], a';
            const bad = [];
            for (const el of document.querySelectorAll(sel)) {
                if (el.classList.contains('skip-link')) continue;
                const style = window.getComputedStyle(el);
                if (style.display === 'none' || style.visibility === 'hidden') continue;
                const r = el.getBoundingClientRect();
                if (r.width === 0 && r.height === 0) continue;
                if (r.width < 43.5 || r.height < 43.5) {
                    bad.push({
                        tag: el.tagName,
                        cls: el.className,
                        txt: (el.textContent || '').trim().slice(0, 40),
                        w: Math.round(r.width * 10) / 10,
                        h: Math.round(r.height * 10) / 10
                    });
                }
            }
            return bad;
        }""")
        self.assertEqual(small_targets, [], f"{label}: interactive controls < 44x44px: {small_targets}")

        # 4) Visible inline ROCvA SVG crest (>= 3 primitives)
        svg_info = page.evaluate("""() => {
            const svgs = Array.from(document.querySelectorAll('header svg'));
            return svgs.map(s => {
                const r = s.getBoundingClientRect();
                return { w: r.width, h: r.height, primitives: s.querySelectorAll('path,rect,circle,line,polygon').length };
            });
        }""")
        self.assertTrue(
            any(s["w"] > 20 and s["primitives"] >= 3 for s in svg_info),
            f"{label}: missing visible inline ROCvA crest SVG: {svg_info}",
        )

        # 5) Computed WCAG 2.1 AA contrast check on key elements
        samples = page.evaluate("""() => {
            function parseRgb(str) {
                const m = str && str.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/);
                if (!m) return null;
                return { r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4] };
            }
            function effectiveBg(el) {
                let cur = el;
                while (cur) {
                    const c = parseRgb(window.getComputedStyle(cur).backgroundColor);
                    if (c && c.a > 0.05) return [c.r, c.g, c.b];
                    cur = cur.parentElement;
                }
                return [255, 255, 255];
            }
            const selectors = [
                '.brand-org',
                'h1',
                'body',
                '.btn-primary',
                '.btn-secondary',
                '.btn-header-docent',
                '.portal-tab[aria-selected="true"]',
                '.level-btn.is-active',
                '.docent-jump-link',
                'thead th'
            ];
            const out = [];
            for (const s of selectors) {
                const el = document.querySelector(s);
                if (!el) continue;
                const st = window.getComputedStyle(el);
                if (st.display === 'none' || st.visibility === 'hidden') continue;
                const r = el.getBoundingClientRect();
                if (r.width === 0 || r.height === 0) continue;
                const fg = parseRgb(st.color);
                if (!fg) continue;
                out.push({
                    selector: s,
                    fg: [fg.r, fg.g, fg.b],
                    bg: effectiveBg(el),
                    fontSize: parseFloat(st.fontSize) || 16,
                    fontWeight: parseInt(st.fontWeight, 10) || 400
                });
            }
            return out;
        }""")
        self.assertGreaterEqual(len(samples), 4, f"{label}: too few contrast samples collected")
        for sample in samples:
            ratio = rgb_contrast_ratio(tuple(sample["fg"]), tuple(sample["bg"]))
            is_large = sample["fontSize"] >= 24.0 or (sample["fontSize"] >= 18.66 and sample["fontWeight"] >= 700)
            threshold = 3.0 if is_large else 4.5
            self.assertGreaterEqual(
                ratio,
                threshold,
                f"{label} {sample['selector']}: WCAG AA contrast {ratio:.2f}:1 < {threshold}:1 "
                f"(fg={sample['fg']}, bg={sample['bg']})",
            )

    def test_04_responsive_viewports_overflow_touch_targets_contrast_and_file_protocol(self) -> None:
        viewports = [
            ("desktop-1366x768", {"width": 1366, "height": 768}, False),
            ("ipad-768x1024", {"width": 768, "height": 1024}, True),
            ("mobile-390x844", {"width": 390, "height": 844}, True),
        ]

        for vp_name, vp, has_touch in viewports:
            ctx, page, cerr, perr, blocked = self._new_guarded_context(viewport=vp, has_touch=has_touch)
            try:
                # Audit index.html across ALL 4 tabs (and all 4 active levels on mobile 390px)
                page.goto(f"{self._base_url}/index.html", wait_until="load")
                if vp_name == "mobile-390x844":
                    for lv in range(1, 5):
                        page.locator(f'[data-level-select="{lv}"]').click()
                        overflow_lv = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                        self.assertLessEqual(overflow_lv, 0, f"index.html[mobile-390x844][level={lv}]: overflow {overflow_lv}px")
                for tab_id in ("lessen", "uitleg", "gebeurtenissen", "paspoort"):
                    page.locator(f'[data-tab="{tab_id}"]').click()
                    self._audit_layout_touch_contrast_and_svg(page, f"index.html[{vp_name}][{tab_id}]")

                # Audit docent.html
                page.goto(f"{self._base_url}/docent.html", wait_until="load")
                self._audit_layout_touch_contrast_and_svg(page, f"docent.html[{vp_name}]")
                self._assert_clean_run(cerr, perr, blocked)
            finally:
                ctx.close()

        # Direct file:// protocol test on BOTH index.html and docent.html
        ctx, page, cerr, perr, blocked = self._new_guarded_context(allow_file=True)
        try:
            page.goto(INDEX_HTML.resolve().as_uri(), wait_until="load")
            page.locator('[data-level-select="1"]').click()
            self.assertEqual(page.locator("body").get_attribute("data-mbo-level"), "1")
            page.locator('[data-tab="uitleg"]').click()
            self.assertFalse(page.locator("#panel-uitleg").is_hidden())
            page.locator('[data-tab="gebeurtenissen"]').click()
            self.assertEqual(page.locator("[data-incident-card]").count(), 21)
            page.locator('[data-tab="paspoort"]').click()
            self.assertFalse(page.locator("#panel-paspoort").is_hidden())

            page.goto(DOCENT_HTML.resolve().as_uri(), wait_until="load")
            page.locator("[data-embed-level]").select_option("3")
            page.locator("[data-embed-week]").select_option("4")
            self.assertIn("games/n3-w4-ransomware-netwerk.html?embed=true", page.locator("[data-embed-code]").input_value())
            code = py_verify_code(2, 1, 90, "Sanne de Vries")
            page.locator("[data-verify-code-input]").fill(code)
            page.locator("[data-verify-name-input]").fill("Sanne de Vries")
            page.locator("[data-verify-submit]").click()
            self.assertEqual(page.locator("[data-verify-result]").get_attribute("data-verify-status"), "valid")

            self._assert_clean_run(cerr, perr, blocked)
        finally:
            ctx.close()

    def test_05_safestorage_security_error_fault_injection(self) -> None:
        fault_scripts = [
            (
                "getter-SecurityError",
                "Object.defineProperty(window, 'localStorage', { configurable: true, get() { throw new DOMException('Blocked by sandbox', 'SecurityError'); } });",
            ),
            (
                "methods-SecurityError",
                """
                Storage.prototype.getItem = function() { throw new DOMException('Blocked', 'SecurityError'); };
                Storage.prototype.setItem = function() { throw new DOMException('Blocked', 'SecurityError'); };
                Storage.prototype.removeItem = function() { throw new DOMException('Blocked', 'SecurityError'); };
                """,
            ),
        ]

        for label, script in fault_scripts:
            ctx, page, cerr, perr, blocked = self._new_guarded_context(init_script=script)
            try:
                # 1) Student portal under SecurityError
                page.goto(f"{self._base_url}/index.html", wait_until="load")
                self.assertFalse(page.evaluate("() => window.ROCvACyber.SafeStorage.isPersistent()"), label)
                page.locator('[data-level-select="4"]').click()
                self.assertEqual(page.locator("body").get_attribute("data-mbo-level"), "4")
                page.locator('[data-tab="paspoort"]').click()
                page.locator("[data-passport-name]").fill("Nadia Bakker")
                self.assertEqual(page.locator("[data-passport-display-name]").text_content(), "Nadia Bakker")

                # 2) Teacher hub under SecurityError
                page.goto(f"{self._base_url}/docent.html", wait_until="load")
                self.assertFalse(page.evaluate("() => window.ROCvACyber.SafeStorage.isPersistent()"), label)
                page.locator("[data-embed-level]").select_option("4")
                page.locator("[data-embed-week]").select_option("5")
                self.assertIn("games/n4-w5-crisis-examen.html?embed=true", page.locator("[data-embed-code]").input_value())
                code = py_verify_code(4, 5, 96, "Nadia Bakker")
                page.locator("[data-verify-code-input]").fill(code)
                page.locator("[data-verify-name-input]").fill("Nadia Bakker")
                page.locator("[data-verify-submit]").click()
                self.assertEqual(page.locator("[data-verify-result]").get_attribute("data-verify-status"), "valid")

                self._assert_clean_run(cerr, perr, blocked)
            finally:
                ctx.close()

    def test_06_portal_four_levels_five_weeks_and_live_launch_all_20_games(self) -> None:
        ctx, page, cerr, perr, blocked = self._new_guarded_context()
        try:
            page.goto(f"{self._base_url}/index.html", wait_until="load")

            # Verify WAI-ARIA APG keyboard navigation on tablist
            tab_lessen = page.locator('[data-tab="lessen"]')
            tab_lessen.focus()
            page.keyboard.press("ArrowRight")
            self.assertEqual(page.locator('[data-tab="uitleg"]').get_attribute("aria-selected"), "true")
            self.assertEqual(page.locator('[data-tab="uitleg"]').get_attribute("tabindex"), "0")
            self.assertEqual(tab_lessen.get_attribute("tabindex"), "-1")
            page.keyboard.press("End")
            self.assertEqual(page.locator('[data-tab="paspoort"]').get_attribute("aria-selected"), "true")
            page.keyboard.press("Home")
            self.assertEqual(tab_lessen.get_attribute("aria-selected"), "true")

            discovered_hrefs: list[tuple[int, int, str]] = []
            level_week1_titles: set[str] = set()

            for lvl in range(1, 5):
                page.locator(f'[data-level-select="{lvl}"]').click()
                self.assertEqual(page.locator(f'[data-level-select="{lvl}"]').get_attribute("aria-pressed"), "true")
                self.assertEqual(page.locator("body").get_attribute("data-mbo-level"), str(lvl))

                # N1 Entree support bar + read-aloud visible ONLY on N1
                n1_bar = page.locator("[data-n1-support-bar]")
                if lvl == 1:
                    self.assertFalse(n1_bar.is_hidden())
                    n1_bar.locator("[data-portal-read-aloud]").click()
                else:
                    self.assertTrue(n1_bar.is_hidden())

                # Exactly 5 week cards & strictly 5 unique [data-launch-game] anchors
                self.assertEqual(page.locator("[data-week-card]").count(), 5)
                self.assertEqual(page.locator("[data-launch-game]").count(), 5)
                self.assertIn(f"NLQF {lvl}", page.locator(".portal-hero").text_content() or "")

                w1_title = (page.locator('[data-week-card="1"] .week-card__game-title').text_content() or "").strip()
                level_week1_titles.add(w1_title)

                for wk, slug in WEEK_SLUGS.items():
                    launch = page.locator(f'[data-launch-game="n{lvl}-w{wk}"]')
                    self.assertEqual(launch.count(), 1)
                    href = launch.get_attribute("href")
                    expected = f"games/n{lvl}-w{wk}-{slug}.html"
                    self.assertEqual(href, expected)
                    discovered_hrefs.append((lvl, wk, href))

            # Genuine differentiation across all 4 levels
            self.assertEqual(len(level_week1_titles), 4, f"Expected 4 distinct W1 titles, got {level_week1_titles}")
            self.assertEqual(len(discovered_hrefs), 20)

            # Live launch ALL 20 standalone games resolved from portal hrefs
            for lvl, wk, href in discovered_hrefs:
                resp = page.goto(f"{self._base_url}/{href}", wait_until="load")
                self.assertIsNotNone(resp)
                self.assertEqual(resp.status, 200, f"Failed to load {href}")
                root = page.locator(f'[data-game-root][data-game-level="{lvl}"][data-game-week="{wk}"]')
                self.assertEqual(root.count(), 1, f"Missing [data-game-root] on {href}")
                self.assertEqual(page.locator("h1").count(), 1, f"Expected single <h1> on {href}")

            self._assert_clean_run(cerr, perr, blocked)
        finally:
            ctx.close()

    def test_07_portal_uitleg_tab_full_curriculum_and_non_shaming_sextortion(self) -> None:
        ctx, page, cerr, perr, blocked = self._new_guarded_context()
        try:
            page.goto(f"{self._base_url}/index.html", wait_until="load")
            page.locator('[data-tab="uitleg"]').click()

            # Check level adaptation: N1 vs N4 uitleg text differs meaningfully
            page.locator('[data-level-select="1"]').click()
            n1_text = page.locator("#panel-uitleg").text_content() or ""
            page.locator('[data-level-select="4"]').click()
            n4_text = page.locator("#panel-uitleg").text_content() or ""
            self.assertNotEqual(n1_text, n4_text)
            self.assertIn("Entree", n1_text)
            self.assertIn("Middenkader", n4_text)

            # Pillars, 6 Basisregels, 9 Red Flags, NCSC AI warning, 12 DTC Bingo, 8 steps
            for pillar in ("Herkennen", "Voorkomen", "Handelen"):
                self.assertIn(pillar, n4_text)
            self.assertEqual(page.locator("#panel-uitleg [data-basisregel]").count(), 6)
            self.assertEqual(page.locator("#panel-uitleg [data-red-flag]").count(), 9)
            self.assertIn("nul spelfouten", n4_text.lower())
            self.assertEqual(page.locator("#panel-uitleg .bingo-tile").count(), 12)
            self.assertEqual(page.locator("#panel-uitleg [data-incident-step]").count(), 8)

            # All 13 Dutch meldpunten + all 6 supporting tools = 19 cards visible by default
            self.assertEqual(page.locator("#panel-uitleg [data-meldpunt-id]").count(), 19)
            for must_have in (
                "Fraudehelpdesk",
                "088-786 73 72",
                "0900-8844",
                "112",
                "veiligbankieren.nl",
                "check.veiliginternetten.nl",
                "politie.nl/checkdeverkoper",
                "stopheling.nl",
                "checkjehack.nl",
                "088-900 1000",
                "Helpwanted.nl",
                "Meldknop.nl",
                "0900-0101",
                "veiliginternetten.nl",
                "No More Ransom",
                "KopieID-app",
                "Publicroam",
                "ChangeYourGame",
                "AFM-registers",
                "Autoriteit Persoonsgegevens",
                "72 uur",
            ):
                self.assertIn(must_have, n4_text, f"Missing expected Dutch agency/tool in Uitleg: {must_have!r}")

            # Verify eigen-bank does NOT emit a broken tel: link, while 112/politie do
            self.assertEqual(page.locator('[data-meldpunt-id="eigen-bank"] a[href^="tel:"]').count(), 0)
            self.assertEqual(page.locator('[data-meldpunt-id="noodnummer-112"] a[href="tel:112"]').count(), 1)

            # Exercise meldpunt filter chips
            page.locator('[data-meldpunt-filter="welzijn"]').click()
            filtered_mp = page.locator("#panel-uitleg [data-meldpunt-id]").count()
            self.assertGreater(filtered_mp, 0)
            self.assertLess(filtered_mp, 19)
            page.locator('[data-meldpunt-filter="all"]').click()
            self.assertEqual(page.locator("#panel-uitleg [data-meldpunt-id]").count(), 19)

            # Trauma-informed zero-shaming sextortion check & zero foreign agencies
            care_text = page.locator("[data-sextortion-care]").text_content() or ""
            self.assertIn("Het is nooit jouw schuld", care_text)
            self.assertIn("Het is niet jouw schuld", care_text)
            self.assertEqual(find_unnegated_victim_blaming(n4_text), [])
            self.assertEqual(find_foreign_agencies(n4_text), [])

            self._assert_clean_run(cerr, perr, blocked)
        finally:
            ctx.close()

    def test_08_portal_gebeurtenissen_tab_all_21_incidents_and_filtering(self) -> None:
        ctx, page, cerr, perr, blocked = self._new_guarded_context()
        try:
            page.goto(f"{self._base_url}/index.html", wait_until="load")
            page.locator('[data-tab="gebeurtenissen"]').click()

            self.assertEqual(page.locator("#panel-gebeurtenissen .stat-tile").count(), 8)
            self.assertEqual(page.locator("[data-incident-card]").count(), 21)

            panel_text = page.locator("#panel-gebeurtenissen").text_content() or ""
            for keyword in (
                "DigiNotar",
                "WannaCry",
                "NotPetya",
                "Pathé",
                "Universiteit Maastricht",
                "Hof van Twente",
                "Welkom2020",
                "GGD",
                "Bakker Logistiek",
                "VDL",
                "MediaMarkt",
                "KNVB",
                "Arup",
                "Politie Nederland",
                "TU Eindhoven",
                "Clinical Diagnostics",
                "Canvas LMS",
                "Ahold Delhaize",
                "Bol.com",
                "Crelan",
                "Belastingdienst",
                "DNC",
            ):
                self.assertIn(keyword, panel_text, f"Missing verified incident keyword: {keyword!r}")

            # Ensure year: null incidents never render literal 'null'
            self.assertNotIn("null", panel_text.lower())

            # Filter by week 3
            page.locator('[data-incident-week-filter="3"]').click()
            w3_count = page.locator("[data-incident-card]").count()
            self.assertGreater(w3_count, 0)
            self.assertLess(w3_count, 21)

            # Filter by AI & Deepfakes -> strictly matches Arup (1 incident)
            page.locator('[data-incident-cat-filter="ai"]').click()
            self.assertEqual(page.locator("[data-incident-card]").count(), 1)
            self.assertEqual(page.locator('[data-incident-card="arup-deepfake-2024"]').count(), 1)

            # Direct jump link uses data-incident-game-link (not data-launch-game)
            self.assertEqual(page.locator('#panel-gebeurtenissen [data-launch-game]').count(), 0)
            self.assertEqual(page.locator('#panel-gebeurtenissen [data-incident-game-link]').count(), 1)

            # Reset restores all 21
            page.locator("[data-incident-reset-filter]").first.click()
            self.assertEqual(page.locator("[data-incident-card]").count(), 21)

            self._assert_clean_run(cerr, perr, blocked)
        finally:
            ctx.close()

    def test_09_portal_paspoort_real_rocva_cyber_v1_progress_and_print(self) -> None:
        ctx, page, cerr, perr, blocked = self._new_guarded_context()
        try:
            page.goto(f"{self._base_url}/index.html", wait_until="load")

            code_w1 = py_verify_code(2, 1, 92, "Sanne de Vries")
            code_w2 = py_verify_code(2, 2, 84, "Sanne de Vries")

            # Seed real game results through SafeStorage.saveGameResult (exact game runtime path)
            page.evaluate(
                """([c1, c2]) => {
                    window.ROCvACyber.SafeStorage.saveGameResult({
                        level: 2, week: 1, score: 92, passed: true, code: c1,
                        studentName: 'Sanne de Vries', studentClass: 'MBO2-A'
                    });
                    window.ROCvACyber.SafeStorage.saveGameResult({
                        level: 2, week: 2, score: 84, passed: true, code: c2,
                        studentName: 'Sanne de Vries', studentClass: 'MBO2-A'
                    });
                    window.ROCvACyber.SafeStorage.saveGameResult({
                        level: 2, week: 3, score: 70, passed: false, code: '',
                        studentName: 'Sanne de Vries', studentClass: 'MBO2-A'
                    });
                }""",
                [code_w1, code_w2],
            )

            page.reload(wait_until="load")
            page.locator('[data-level-select="2"]').click()

            # Check live badges on lessen tab
            self.assertIn("2 van 5 weken gehaald", page.locator("[data-portal-progress-summary]").text_content() or "")
            self.assertIn("92%", page.locator('[data-week-card="1"]').text_content() or "")
            self.assertIn(code_w1, page.locator('[data-week-card="1"]').text_content() or "")
            self.assertIn("70%", page.locator('[data-week-card="3"]').text_content() or "")

            # Switch to Voortgangspaspoort tab
            page.locator('[data-tab="paspoort"]').click()
            sheet_text = page.locator("[data-passport-sheet]").text_content() or ""
            self.assertIn("Sanne de Vries", sheet_text)
            self.assertIn("MBO2-A", sheet_text)
            self.assertIn("2 / 5 weken", sheet_text)
            self.assertIn("92%", sheet_text)
            self.assertIn("84%", sheet_text)
            self.assertIn("70%", sheet_text)
            self.assertIn(code_w1, sheet_text)
            self.assertIn(code_w2, sheet_text)

            # Verify XSS-safe student name update on passport
            page.locator("[data-passport-name]").fill("<img src=x onerror=alert(1)>")
            self.assertEqual(page.locator("[data-passport-sheet] img").count(), 0)
            self.assertEqual(page.locator("[data-passport-display-name]").text_content(), "<img src=x onerror=alert(1)>")

            # Stub window.print() and click [data-print-passport]
            page.evaluate("() => { window.__PRINT_CALLS = 0; window.print = () => { window.__PRINT_CALLS += 1; }; }")
            page.locator("[data-print-passport]").click()
            self.assertEqual(page.evaluate("() => window.__PRINT_CALLS"), 1)

            # Emulate @media print and verify passport sheet visible while chrome is hidden
            page.emulate_media(media="print")
            print_state = page.evaluate("""() => ({
                headerDisplay: window.getComputedStyle(document.querySelector('.portal-header')).display,
                navDisplay: window.getComputedStyle(document.querySelector('.portal-nav')).display,
                controlsDisplay: window.getComputedStyle(document.querySelector('.passport-controls')).display,
                sheetDisplay: window.getComputedStyle(document.querySelector('.passport-sheet')).display
            })""")
            self.assertEqual(print_state["headerDisplay"], "none")
            self.assertEqual(print_state["navDisplay"], "none")
            self.assertEqual(print_state["controlsDisplay"], "none")
            self.assertNotEqual(print_state["sheetDisplay"], "none")

            self._assert_clean_run(cerr, perr, blocked)
        finally:
            ctx.close()

    def test_10_docent_alignment_matrix_imscc_guide_care_notes_and_all_20_embed_codes(self) -> None:
        ctx, page, cerr, perr, blocked = self._new_guarded_context()
        try:
            page.goto(f"{self._base_url}/docent.html", wait_until="load")

            body_text = page.locator("main").text_content() or ""

            # 1) Alignment matrix & frameworks verification
            for token in (
                "MBO Raad",
                "4.1",
                "4.2",
                "4.3",
                "DigComp 3.0",
                "CS4.1.07",
                "CS4.1.10",
                "[AI-E]",
                "CS4.3.15",
                "K0022",
                "K0023",
                "Politiek-juridisch",
                "Economisch",
                "Sociaal-maatschappelijk",
                "Vitaal",
                "1 augustus 2027",
            ):
                self.assertIn(token, body_text, f"docent.html missing curriculum token: {token!r}")

            self.assertEqual(page.locator("[data-digcomp-statements-list] li").count(), 17)
            self.assertEqual(page.locator("[data-docent-levels-tbody] tr").count(), 4)
            self.assertEqual(page.locator("[data-docent-matrix-tbody] tr").count(), 5)
            self.assertEqual(page.locator("[data-matrix-select-embed]").count(), 20)

            # 2) Canvas .imscc guide & trauma-informed care notes
            for imscc in CANONICAL_IMSCC_PATHS:
                self.assertIn(imscc, body_text)
            self.assertEqual(page.locator('a[href*="canvas-export"]').count(), 0, "Do not emit broken <a href> to canvas-export/")
            for care_tok in ("Dual-Delivery", "SpeedGrader", "Helpwanted.nl", "0900-8844", "Meldknop.nl", "0900-0101"):
                self.assertIn(care_tok, body_text)
            self.assertEqual(find_unnegated_victim_blaming(body_text), [])

            # 3) Exhaustively test ALL 4x5 = 20 Canvas <iframe> embed codes
            disallowed_css = ("box-shadow", "transform", "transition", "animation", "opacity", "filter", "position: fixed", "position: sticky", "sandbox=")
            embed_ta = page.locator("[data-embed-code]")
            open_link = page.locator("[data-embed-open-link]")

            for lvl in range(1, 5):
                for wk, slug in WEEK_SLUGS.items():
                    page.locator("[data-embed-level]").select_option(str(lvl))
                    page.locator("[data-embed-week]").select_option(str(wk))
                    val = embed_ta.input_value()
                    txt = embed_ta.text_content() or ""
                    self.assertEqual(val, txt, f"Dual-write mismatch on N{lvl}-W{wk}")

                    expected_src = f'{GITHUB_PAGES_BASE}/games/n{lvl}-w{wk}-{slug}.html?embed=true'
                    self.assertIn(f'<iframe src="{expected_src}"', val)
                    self.assertIn("</iframe>", val)
                    for forbidden in disallowed_css:
                        self.assertNotIn(forbidden, val.lower(), f"Disallowed Canvas attribute/CSS {forbidden!r} in embed snippet")
                    self.assertEqual(open_link.get_attribute("href"), f"games/n{lvl}-w{wk}-{slug}.html")

            # 4) Matrix quick-select 'Embed' button & Copy button status announcement
            page.locator('[data-matrix-select-embed="n2-w3"]').click()
            self.assertIn("games/n2-w3-fraude-ai.html?embed=true", embed_ta.input_value())
            page.locator("[data-embed-copy-btn]").click()
            page.wait_for_function(
                "() => (document.querySelector('[data-embed-copy-status]')?.textContent || '').trim().length > 5",
                timeout=3000,
            )
            copy_status = (page.locator("[data-embed-copy-status]").text_content() or "").strip()
            self.assertGreater(len(copy_status), 5, "Expected Dutch status message after clicking Copy")

            self._assert_clean_run(cerr, perr, blocked)
        finally:
            ctx.close()

    def test_11_docent_verifycode_checker_golden_tamper_empty_and_xss(self) -> None:
        ctx, page, cerr, perr, blocked = self._new_guarded_context()
        try:
            page.goto(f"{self._base_url}/docent.html", wait_until="load")
            page.evaluate("""() => {
                window.__XSS_FIRED = false;
                window.alert = () => { window.__XSS_FIRED = true; };
            }""")

            code_in = page.locator("[data-verify-code-input]")
            name_in = page.locator("[data-verify-name-input]")
            submit = page.locator("[data-verify-submit]")
            result = page.locator("[data-verify-result]")

            # 1) Golden valid vectors (incl. lowercase/spaces/diacritics & leading-zero hex)
            valid_vectors = [
                (py_verify_code(1, 1, 80, "Jan de Vries"), "Jan de Vries", "Niveau 1", "Week 1", "80%"),
                ("  " + py_verify_code(3, 3, 92, "Zoë-Élodie de Vries").lower() + "  ", "  Zoë-Élodie   de   Vries ", "Niveau 3", "Week 3", "92%"),
                (py_verify_code(1, 1, 80, "Student 33"), "Student 33", "Niveau 1", "Week 1", "80%"),
                (py_verify_code(4, 5, 100, "Sanae El-Amrani"), "Sanae El-Amrani", "Niveau 4", "Week 5", "100%"),
            ]
            # Confirm Student 33 exercises leading-zero 4HEX
            self.assertTrue(py_verify_code(1, 1, 80, "Student 33").endswith("-0022"))

            for code_str, name_str, exp_lvl, exp_wk, exp_score in valid_vectors:
                code_in.fill(code_str)
                name_in.fill(name_str)
                submit.click()
                self.assertEqual(result.get_attribute("data-verify-status"), "valid", f"Expected valid for {code_str}")
                res_txt = result.text_content() or ""
                self.assertIn("Geldige verificatiecode", res_txt)
                self.assertIn(exp_lvl, res_txt)
                self.assertIn(exp_wk, res_txt)
                self.assertIn(exp_score, res_txt)

            # 2) Negative, tampered, boundary & empty vectors (must never be blocked by HTML5 validation)
            base_valid = py_verify_code(1, 1, 80, "Jan de Vries")
            tampered_hex = base_valid[:-1] + ("0" if base_valid[-1] != "0" else "1")
            invalid_vectors = [
                (tampered_hex, "Jan de Vries"),
                (base_valid.replace("-N1-", "-N2-"), "Jan de Vries"),
                ("ROCVA-N1-W1-79-ABCD", "Jan de Vries"),
                ("ROCVA-N01-W1-80-9B55", "Jan de Vries"),
                (base_valid, "Piet de Vries"),
                ("NOT-A-VALID-CODE", "Jan de Vries"),
                ("", ""),
                (base_valid, "   "),
            ]
            for code_str, name_str in invalid_vectors:
                code_in.fill(code_str)
                name_in.fill(name_str)
                submit.click()
                self.assertEqual(result.get_attribute("data-verify-status"), "invalid", f"Expected invalid for ({code_str!r}, {name_str!r})")
                res_txt = result.text_content() or ""
                self.assertIn("Ongeldige verificatiecode", res_txt)
                self.assertGreater(len(res_txt.strip()), 25)

            # 3) Strict XSS defense: invalid XSS input + VALID XSS-name vector
            xss_payload = "<img src=x onerror=alert(1)><script>window.__XSS_FIRED=true</script>"
            code_in.fill(xss_payload)
            name_in.fill(xss_payload)
            submit.click()
            self.assertEqual(result.get_attribute("data-verify-status"), "invalid")
            self.assertFalse(page.evaluate("() => window.__XSS_FIRED"))
            self.assertEqual(result.locator("img").count(), 0)
            self.assertEqual(result.locator("script").count(), 0)

            xss_name = "<img src=x onerror=alert(1)>"
            valid_xss_code = py_verify_code(2, 4, 88, xss_name)
            code_in.fill(valid_xss_code)
            name_in.fill(xss_name)
            submit.click()
            self.assertEqual(result.get_attribute("data-verify-status"), "valid")
            self.assertFalse(page.evaluate("() => window.__XSS_FIRED"))
            self.assertEqual(result.locator("img").count(), 0)
            self.assertEqual(result.locator("script").count(), 0)
            self.assertIn(xss_name, result.text_content() or "")

            self._assert_clean_run(cerr, perr, blocked)
        finally:
            ctx.close()

    def test_12_svg_bbox_containment_and_a4_print_pdf_layout(self) -> None:
        svg_audit_js = """() => {
            const svgs = [
                { name: 'hero-pathway', el: document.querySelector('.hero-pathway-svg') },
                ...Array.from(document.querySelectorAll('.week-card__visual svg')).map((el, i) => ({
                    name: 'week-' + (i + 1),
                    el
                }))
            ];
            const out = [];
            for (const item of svgs) {
                if (!item.el) continue;
                const svg = item.el;
                const rects = Array.from(svg.querySelectorAll('rect')).map((r) => {
                    const w = parseFloat(r.getAttribute('width') || '0');
                    const h = parseFloat(r.getAttribute('height') || '0');
                    return {
                        x: parseFloat(r.getAttribute('x') || '0'),
                        y: parseFloat(r.getAttribute('y') || '0'),
                        w,
                        h,
                        area: w * h
                    };
                });
                const circles = Array.from(svg.querySelectorAll('circle')).map((c) => {
                    const r = parseFloat(c.getAttribute('r') || '0');
                    return {
                        cx: parseFloat(c.getAttribute('cx') || '0'),
                        cy: parseFloat(c.getAttribute('cy') || '0'),
                        r,
                        area: Math.PI * r * r
                    };
                });
                const textChecks = [];
                const textBoxes = [];
                for (const tx of Array.from(svg.querySelectorAll('text'))) {
                    const bb = tx.getBBox();
                    const cx = bb.x + bb.width / 2;
                    const cy = bb.y + bb.height / 2;
                    const cands = [];
                    for (const rc of rects) {
                        if (cx >= rc.x && cx <= rc.x + rc.w && cy >= rc.y && cy <= rc.y + rc.h) {
                            cands.push({
                                type: 'rect',
                                area: rc.area,
                                padL: bb.x - rc.x,
                                padR: (rc.x + rc.w) - (bb.x + bb.width),
                                padT: bb.y - rc.y,
                                padB: (rc.y + rc.h) - (bb.y + bb.height)
                            });
                        }
                    }
                    for (const cc of circles) {
                        if (Math.hypot(cx - cc.cx, cy - cc.cy) <= cc.r) {
                            const corners = [
                                [bb.x, bb.y],
                                [bb.x + bb.width, bb.y],
                                [bb.x, bb.y + bb.height],
                                [bb.x + bb.width, bb.y + bb.height]
                            ];
                            const maxDist = Math.max(...corners.map(([x, y]) => Math.hypot(x - cc.cx, y - cc.cy)));
                            cands.push({
                                type: 'circle',
                                area: cc.area,
                                radialPad: cc.r - maxDist,
                                padL: bb.x - (cc.cx - cc.r),
                                padR: (cc.cx + cc.r) - (bb.x + bb.width)
                            });
                        }
                    }
                    cands.sort((a, b) => a.area - b.area);
                    textChecks.push({ text: tx.textContent, tight: cands[0] || null });
                    textBoxes.push({ text: tx.textContent, x: bb.x, y: bb.y, w: bb.width });
                }
                const subLabels = ['Phishing', 'Accounts', 'Fraude', 'Netwerk', 'Examen'];
                const subBoxes = subLabels
                    .map((lbl) => textBoxes.find((b) => b.text === lbl))
                    .filter(Boolean);
                const subGaps = [];
                for (let i = 0; i + 1 < subBoxes.length; i++) {
                    subGaps.push({
                        pair: subBoxes[i].text + '<->' + subBoxes[i + 1].text,
                        gap: subBoxes[i + 1].x - (subBoxes[i].x + subBoxes[i].w)
                    });
                }
                out.push({ name: item.name, texts: textChecks, subGaps });
            }
            return out;
        }"""

        headings_js = """() => {
            const visible = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).filter((el) => {
                let cur = el;
                while (cur) {
                    if (cur.hasAttribute && cur.hasAttribute('hidden')) return false;
                    if (window.getComputedStyle(cur).display === 'none') return false;
                    cur = cur.parentElement;
                }
                return true;
            }).map((el) => ({ level: parseInt(el.tagName.slice(1), 10), text: (el.textContent || '').trim().slice(0, 50) }));
            const skips = [];
            for (let i = 1; i < visible.length; i++) {
                if (visible[i].level > visible[i - 1].level + 1) {
                    skips.push({ prev: visible[i - 1], curr: visible[i] });
                }
            }
            return {
                h1Count: visible.filter((h) => h.level === 1).length,
                firstLevel: visible.length ? visible[0].level : 0,
                count: visible.length,
                skips
            };
        }"""

        def _assert_svg_containment(audit_rows: list[dict], state_label: str) -> None:
            self.assertEqual(len(audit_rows), 6, f"{state_label}: expected hero + 5 week SVGs")
            for row in audit_rows:
                for tx in row["texts"]:
                    tg = tx["tight"]
                    self.assertIsNotNone(tg, f"{state_label} {row['name']} {tx['text']!r}: no enclosing shape found")
                    if tg["type"] == "rect":
                        self.assertGreaterEqual(
                            tg["padL"], 2.0, f"{state_label} {row['name']} {tx['text']!r} left overflow: {tg}"
                        )
                        self.assertGreaterEqual(
                            tg["padR"], 2.0, f"{state_label} {row['name']} {tx['text']!r} right overflow: {tg}"
                        )
                        self.assertGreaterEqual(
                            tg["padT"], 0.5, f"{state_label} {row['name']} {tx['text']!r} top overflow: {tg}"
                        )
                        self.assertGreaterEqual(
                            tg["padB"], 0.5, f"{state_label} {row['name']} {tx['text']!r} bottom overflow: {tg}"
                        )
                    else:
                        self.assertGreaterEqual(
                            tg["radialPad"], 2.0, f"{state_label} {row['name']} {tx['text']!r} circle corner clip: {tg}"
                        )
                        self.assertGreaterEqual(
                            tg["padL"], 2.0, f"{state_label} {row['name']} {tx['text']!r} circle left clip: {tg}"
                        )
                        self.assertGreaterEqual(
                            tg["padR"], 2.0, f"{state_label} {row['name']} {tx['text']!r} circle right clip: {tg}"
                        )
                if row["name"] == "hero-pathway":
                    self.assertEqual(len(row["subGaps"]), 4)
                    for g in row["subGaps"]:
                        self.assertGreaterEqual(
                            g["gap"], 4.0, f"{state_label} hero sub-label collision {g['pair']}: {g['gap']:.2f}px"
                        )

        ctx, page, cerr, perr, blocked = self._new_guarded_context(viewport={"width": 1366, "height": 768})
        try:
            # 1) SVG getBBox containment on 0 / 5 GEHAALD + all 5 week vignettes
            page.goto(f"{self._base_url}/index.html?level=2&tab=lessen", wait_until="load")
            _assert_svg_containment(page.evaluate(svg_audit_js), "0/5 GEHAALD")

            # 2) Passport class-only persistence + resolvePassportProfile merge cases (DEFECT-M5-I2-01)
            page.locator('[data-tab="paspoort"]').click()
            page.locator("[data-passport-name]").fill("")
            page.locator("[data-passport-class]").fill("ENTREE-1A")
            page.locator('[data-level-select="1"]').click()
            self.assertEqual(page.locator("[data-passport-class]").input_value(), "ENTREE-1A")
            self.assertEqual(page.locator("[data-passport-display-class]").text_content(), "ENTREE-1A")
            self.assertEqual(page.locator("[data-passport-name]").input_value(), "")

            # 2a) Class-only ('ENTREE-1A', empty name) + subsequent saveGameResult with studentClass='' & newer completedAt
            page.evaluate("""() => {
                const code = window.ROCvACyber.VerifyCode.generate(1, 1, 88, 'Ali Bakker');
                window.ROCvACyber.SafeStorage.saveGameResult({
                    level: 1,
                    week: 1,
                    score: 88,
                    passed: true,
                    code,
                    studentName: 'Ali Bakker',
                    studentClass: '',
                    completedAt: new Date(Date.now() + 5000).toISOString()
                });
            }""")
            page.goto(f"{self._base_url}/index.html?level=1&tab=paspoort", wait_until="load")
            page.reload(wait_until="load")
            self.assertEqual(page.locator("[data-passport-name]").input_value(), "Ali Bakker")
            self.assertEqual(page.locator("[data-passport-display-name]").text_content(), "Ali Bakker")
            self.assertEqual(page.locator("[data-passport-class]").input_value(), "ENTREE-1A")
            self.assertEqual(page.locator("[data-passport-display-class]").text_content(), "ENTREE-1A")

            # 2b) Full passport ('Sanne de Vries', 'MBO2-A') + subsequent saveGameResult omitting studentClass & newer completedAt
            page.evaluate("() => window.localStorage.clear()")
            page.goto(f"{self._base_url}/index.html?level=2&tab=paspoort", wait_until="load")
            page.locator("[data-passport-name]").fill("Sanne de Vries")
            page.locator("[data-passport-class]").fill("MBO2-A")
            page.evaluate("""() => {
                const code = window.ROCvACyber.VerifyCode.generate(2, 1, 92, 'Sanne de Vries');
                window.ROCvACyber.SafeStorage.saveGameResult({
                    level: 2,
                    week: 1,
                    score: 92,
                    passed: true,
                    code,
                    studentName: 'Sanne de Vries',
                    completedAt: new Date(Date.now() + 5000).toISOString()
                });
            }""")
            page.reload(wait_until="load")
            self.assertEqual(page.locator("[data-passport-name]").input_value(), "Sanne de Vries")
            self.assertEqual(page.locator("[data-passport-display-name]").text_content(), "Sanne de Vries")
            self.assertEqual(page.locator("[data-passport-class]").input_value(), "MBO2-A")
            self.assertEqual(page.locator("[data-passport-display-class]").text_content(), "MBO2-A")

            # 2c) Subsequent saveGameResult with explicit newer studentClass='ENTREE-1B' overrides earlier portal class
            page.evaluate("""() => {
                const code = window.ROCvACyber.VerifyCode.generate(2, 2, 90, 'Sanne de Vries');
                window.ROCvACyber.SafeStorage.saveGameResult({
                    level: 2,
                    week: 2,
                    score: 90,
                    passed: true,
                    code,
                    studentName: 'Sanne de Vries',
                    studentClass: 'ENTREE-1B',
                    completedAt: new Date(Date.now() + 10000).toISOString()
                });
            }""")
            page.reload(wait_until="load")
            self.assertEqual(page.locator("[data-passport-name]").input_value(), "Sanne de Vries")
            self.assertEqual(page.locator("[data-passport-class]").input_value(), "ENTREE-1B")
            self.assertEqual(page.locator("[data-passport-display-class]").text_content(), "ENTREE-1B")

            # Clear storage so step 4 seeds a clean 5/5 state with its own timestamps
            page.evaluate("() => window.localStorage.clear()")

            # 3) Strict sequential heading hierarchy on index.html (all 4 tabs) & docent.html
            for tab in ("lessen", "uitleg", "gebeurtenissen", "paspoort"):
                page.goto(f"{self._base_url}/index.html?level=2&tab={tab}", wait_until="load")
                h_info = page.evaluate(headings_js)
                self.assertEqual(h_info["h1Count"], 1, f"index.html?tab={tab}: expected 1 h1")
                self.assertEqual(h_info["firstLevel"], 1, f"index.html?tab={tab}: first heading must be h1")
                self.assertEqual(h_info["skips"], [], f"index.html?tab={tab}: heading-level skips {h_info['skips']}")

            # 4) Seed full 5/5 progress for N4 and N1 -> check 5 / 5 GEHAALD SVG & 1-page A4 Paspoort PDF
            page.goto(f"{self._base_url}/index.html?level=4&tab=lessen", wait_until="load")
            page.evaluate("""() => {
                for (let lv of [1, 4]) {
                    for (let w = 1; w <= 5; w++) {
                        const name = 'Maximiliaan van der Waals-De Jong';
                        const code = window.ROCvACyber.VerifyCode.generate(lv, w, 92, name);
                        window.ROCvACyber.SafeStorage.saveGameResult({
                            level: lv,
                            week: w,
                            score: 92,
                            passed: true,
                            code,
                            studentName: name,
                            studentClass: lv === 4 ? 'MBO4-ICT-BPV2' : 'ENTREE-1A',
                            completedAt: '2026-12-01T14:30:00.000Z'
                        });
                    }
                }
            }""")
            page.goto(f"{self._base_url}/index.html?level=4&tab=lessen", wait_until="load")
            hero_5_text = page.locator(".hero-pathway-svg").text_content() or ""
            self.assertIn("5 / 5 GEHAALD", hero_5_text)
            _assert_svg_containment(page.evaluate(svg_audit_js), "5/5 GEHAALD")

            for lv in (4, 1):
                page.goto(f"{self._base_url}/index.html?level={lv}&tab=paspoort", wait_until="load")
                pdf_bytes = page.pdf(format="A4", print_background=True, prefer_css_page_size=True)
                self.assertTrue(pdf_bytes.startswith(b"%PDF-"), f"Paspoort N{lv}: invalid PDF header")
                page_count = len(re.findall(rb"/Type\s*/Page\b(?!s)", pdf_bytes))
                self.assertEqual(
                    page_count,
                    1,
                    f"Paspoort N{lv} A4 portrait PDF must fit on exactly 1 page, got {page_count} pages",
                )

            # Verify 4-column summary grid holds at A4 portrait printable width (700px) in print media
            page.set_viewport_size({"width": 700, "height": 1000})
            page.emulate_media(media="print")
            cell_tops = page.evaluate("""() => Array.from(document.querySelectorAll('.passport-meta-cell')).map(
                (el) => Math.round(el.getBoundingClientRect().top)
            )""")
            self.assertEqual(len(cell_tops), 4)
            self.assertLessEqual(
                max(cell_tops) - min(cell_tops),
                2,
                f"Expected 4-column single row for .passport-summary-grid in print media, got tops={cell_tops}",
            )

            # 5) docent.html heading hierarchy + A4 print 0px table overflow & hidden .matrix-cell__actions
            page.emulate_media(media="screen")
            page.set_viewport_size({"width": 1366, "height": 768})
            page.goto(f"{self._base_url}/docent.html", wait_until="load")
            doc_h = page.evaluate(headings_js)
            self.assertEqual(doc_h["h1Count"], 1)
            self.assertEqual(doc_h["firstLevel"], 1)
            self.assertEqual(doc_h["skips"], [], f"docent.html heading-level skips: {doc_h['skips']}")

            doc_pdf = page.pdf(format="A4", print_background=True, prefer_css_page_size=True)
            self.assertTrue(doc_pdf.startswith(b"%PDF-"))
            self.assertGreaterEqual(len(re.findall(rb"/Type\s*/Page\b(?!s)", doc_pdf)), 1)

            page.set_viewport_size({"width": 700, "height": 1000})
            page.emulate_media(media="print")
            doc_print = page.evaluate("""() => {
                const tables = Array.from(document.querySelectorAll('.table-scroll-wrap')).map((wrap, i) => {
                    const tbl = wrap.querySelector('table');
                    const wr = wrap.getBoundingClientRect();
                    const tr = tbl.getBoundingClientRect();
                    return {
                        idx: i + 1,
                        cls: tbl.className,
                        overflowPx: Math.round((tr.right - wr.right) * 10) / 10
                    };
                });
                const actions = Array.from(document.querySelectorAll('.matrix-cell__actions'));
                const visibleActions = actions.filter((a) => window.getComputedStyle(a).display !== 'none').length;
                return {
                    tables,
                    totalActions: actions.length,
                    visibleActions,
                    pageOverflow: document.documentElement.scrollWidth - window.innerWidth
                };
            }""")
            self.assertEqual(doc_print["totalActions"], 20)
            self.assertEqual(doc_print["visibleActions"], 0, "Expected .matrix-cell__actions hidden in @media print")
            self.assertLessEqual(doc_print["pageOverflow"], 0, f"docent.html print page overflow: {doc_print}")
            for tbl_info in doc_print["tables"]:
                self.assertLessEqual(
                    tbl_info["overflowPx"],
                    0.5,
                    f"docent.html table #{tbl_info['idx']} ({tbl_info['cls']}) overflows wrapper in print: {tbl_info}",
                )

            self._assert_clean_run(cerr, perr, blocked)
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
