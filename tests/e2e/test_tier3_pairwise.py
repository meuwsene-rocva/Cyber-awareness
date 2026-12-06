"""Tier 3 Opaque-Box E2E Cross-Feature Pairwise Interaction Tests.

Covers 14 genuine pairwise seams spanning all 9 Feature Areas (A1-A9) and all
16 Product Features (F01-F16):
- Test  1 (A3): Standalone W1/W2 SafeStorage + SoundFX mute persistence <-> Portal roadmap, Voortgangspaspoort & print across reload
- Test  2 (A8): Standalone game >=80% Certificate code <-> docent.html Verificatiecode-Checker (accents, invariance, tampering)
- Test  3 (A8): docent.html [data-embed-code] generator <-> live local <iframe> mounting, [data-hide-in-embed] & interactive play
- Test  4 (A6): Portal N1..N4 level switching <-> per-level Voortgangspaspoort, roadmap badges & launcher isolation
- Test  5 (A2): Portal Uitleg & Echte Gebeurtenissen <-> in-game GAME_CONFIG.incidentIds, ROCVA_CURRICULUM & explanation drawers
- Test  6 (A4): Real <iframe> + embed + localStorage SecurityError (getter/methods) <-> W3/W4 SoundFX, play, Opnieuw reset & cert
- Test  7 (A7): iPad 768x1024 touch + prefers-reduced-motion <-> Portal-to-Game tap navigation, >=44px targets & zero hover clues
- Test  8 (A9): .imscc bundled web_resources/games/*.html extracted to isolated temp dir <-> live HTTP + file:// Chromium play & cert
- Test  9 (A9): .imscc Assignment <iframe src> <-> docent.html embed URLs (all 20 games) <-> build_imscc.py --base-url parity
- Test 10 (A2): .imscc wiki_content/*.html (master + N1-N4) <-> Canvas allowlist, ROCvA palette, Dutch curriculum & non-shaming tone
- Test 11 (A5): Week 5 >=80% cert unlock <-> offline SVG download, SafeStorage reload persistence & @media print / window.print()
- Test 12 (A5): All 4 MBO levels (N1-N4) Week 5 certificates for same student <-> distinct checksums & sequential docent verification
- Test 13 (A1): Static GitHub Pages root (.nojekyll/.gitignore) + index.html <-> docent.html cross-nav, palette, keyboard & offline guard
- Test 14 (A9): Master alle-niveaus.imscc <-> 4 per-level niveau-1..4.imscc <-> 20-game SHA-256 disjoint partition & validator CLI

Zero import-time side effects: no file I/O, no sockets, no Playwright imports on module import.
Pure-archive tests (#10, #14) launch ZERO Chromium instances when run standalone.
"""

from __future__ import annotations

import base64
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any
import unicodedata
import unittest
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile

from tests.e2e.helpers import (
    DOM_SELECTORS,
    E2EBrowserSession,
    EXPECTED_CURRICULUM_FACTS,
    GAME_PATHS,
    IMSCC_FILES,
    LEVELS,
    STORAGE_KEY,
    StaticSiteServer,
    VIEWPORT_DESKTOP,
    VIEWPORT_IPAD,
    WEEKS,
    assert_game_shell_contract,
    assert_html_document_contract,
    assert_min_touch_targets,
    assert_no_horizontal_overflow,
    assert_no_hover_only_clues,
    assert_practical_simulation_graphics,
    assert_rocva_palette_present,
    assert_zero_external_asset_refs_in_html,
    check_canvas_html_allowlist,
    e2e_meta,
    exercise_game_interactions,
    expected_imscc_games,
    find_victim_blaming_phrases,
    generate_verify_code,
    get_project_root,
    inspect_imscc,
    is_allowed_offline_url,
    match_curriculum_items,
    open_explanation_drawer,
    open_page,
    probe_certificate_contract,
    read_game_state,
    run_validate_imscc_cli,
    sel_launch,
    sel_level,
    sel_tab,
    sel_week,
    verify_completion_code,
)


# =============================================================================
# MODULE-SCOPED LAZY LIFECYCLE (ZERO IMPORT SIDE EFFECTS, LAZY BROWSER START)
# =============================================================================

_MODULE_ACTIVE: bool = False
_SHARED: dict[str, Any] = {"root": None, "server": None, "browser": None}


def setUpModule() -> None:
    global _MODULE_ACTIVE
    _MODULE_ACTIVE = True


def tearDownModule() -> None:
    global _MODULE_ACTIVE
    _MODULE_ACTIVE = False
    browser = _SHARED["browser"]
    server = _SHARED["server"]
    _SHARED["browser"] = None
    _SHARED["server"] = None
    _SHARED["root"] = None
    try:
        if browser is not None:
            browser.stop()
    finally:
        if server is not None:
            server.stop()


class _PairwiseBrowserMixin:
    """Lazy module-scoped StaticSiteServer + E2EBrowserSession.

    Pure-archive tests that never call `self._ensure_browser()` launch ZERO
    Chromium instances and bind ZERO HTTP sockets.
    """

    root: Path
    _local_server: StaticSiteServer | None = None
    _local_browser: E2EBrowserSession | None = None

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.root = get_project_root()
        cls._local_server = None
        cls._local_browser = None

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            br = cls._local_browser
            srv = cls._local_server
            cls._local_browser = None
            cls._local_server = None
            try:
                if br is not None:
                    br.stop()
            finally:
                if srv is not None:
                    srv.stop()
        finally:
            super().tearDownClass()

    def _ensure_browser(self) -> tuple[StaticSiteServer, E2EBrowserSession]:
        root = get_project_root()
        type(self).root = root
        if _MODULE_ACTIVE:
            if _SHARED["server"] is None or _SHARED["root"] != root:
                old_browser = _SHARED["browser"]
                old_server = _SHARED["server"]
                _SHARED["browser"] = None
                _SHARED["server"] = None
                try:
                    if old_browser is not None:
                        old_browser.stop()
                finally:
                    if old_server is not None:
                        old_server.stop()
                srv = StaticSiteServer(root).start()
                try:
                    br = E2EBrowserSession(headless=True).start()
                except Exception:
                    srv.stop()
                    raise
                _SHARED["root"] = root
                _SHARED["server"] = srv
                _SHARED["browser"] = br
            return _SHARED["server"], _SHARED["browser"]

        cls = type(self)
        if cls._local_server is None or cls._local_browser is None:
            srv = StaticSiteServer(root).start()
            try:
                br = E2EBrowserSession(headless=True).start()
            except Exception:
                srv.stop()
                raise
            cls._local_server = srv
            cls._local_browser = br
        return cls._local_server, cls._local_browser


# =============================================================================
# REUSABLE OPAQUE-BOX PAIRWISE HELPERS (HARMONIZED ANTI-BRITTLENESS CONTRACTS)
# =============================================================================

_VERIFY_CODE_RE = re.compile(r"ROCVA-N[1-4]-W[1-5]-[0-9]{2,3}-[0-9A-F]{4}\b")

_VALID_RESULT_POS_RE = re.compile(
    r"(?<!on)\bgeldige?\b|\bgeslaagd\b|\bgeverifieerd\b|\bgoedgekeurd\b|"
    r"\bcorrecte?\b|\bakkoord\b|\bklopt\b(?!\s+niet)",
    re.IGNORECASE,
)
_VALID_RESULT_NEG_RE = re.compile(
    r"\bongeldige?\b|\bniet\s+(?:geldige?|geslaagd|geverifieerd|goedgekeurd|correcte?|akkoord)\b|"
    r"\bgeen\s+geldige?\b|\b(?:vul|voer)\s+een\s+geldige?\b|\bmislukt\b|\bafgekeurd\b|"
    r"\bklopt\s+niet\b|\bonjuiste?\b|\bverkeerde?\b|\bfout(?:e|ieve)?\b",
    re.IGNORECASE,
)
_REJECT_HINT_RE = re.compile(
    r"\bongeldige?\b|\bniet\s+(?:geldige?|geslaagd|geverifieerd|goedgekeurd|correcte?|akkoord)\b|"
    r"\bgeen\s+geldige?\b|\b(?:vul|voer)\s+een\s+geldige?\b|\bmislukt\b|\bafgekeurd\b|"
    r"\bklopt\s+niet\b|\bonjuiste?\b|\bverkeerde?\b|\bfout(?:e|ieve)?\b|"
    r"\bvoer\b|\bvul\b|\ble(?:eg|ge)\b|\bchecksum\b|\bontbreekt\b|\bverplicht\b|"
    r"\bbereik\b|\bminimaal\b|\bformaat\b|\bformat\b|\bgeen\b|\bscore\b|\bnaam\b",
    re.IGNORECASE,
)
_COMPLETION_BADGE_RE = re.compile(
    r"(gehaald|geslaagd|voltooid|afgerond|behaald|klaar|certificaat|✓|✔)",
    re.IGNORECASE,
)
_EXTENDED_FORBIDDEN_NON_DUTCH_AGENCIES: tuple[str, ...] = tuple(
    EXPECTED_CURRICULUM_FACTS["forbidden_non_dutch_agencies"]
) + (
    r"\b911\b",
    r"\bFTC\b",
    r"\bFederal\s+Trade\s+Commission\b",
    r"\bIC3\b",
)
_EXTENDED_OUTDATED_PHISHING_MYTHS: tuple[str, ...] = tuple(
    EXPECTED_CURRICULUM_FACTS["ai_phishing_warning"]["forbidden_outdated_myths"]
) + (
    r"(?:phishing(?:mails?|berichten?)?|nepmails?)\s+(?:heeft|hebben|bevat(?:ten)?)\s+altijd\s+(?:spel|taal)fouten",
    r"herken\s+(?:je\s+)?phishing\s+altijd\s+aan\s+(?:spel|taal)fouten",
    r"phishing\s+always\s+has\s+typos",
)
_INCIDENT_TITLE_STOPWORDS: frozenset[str] = frozenset(
    {
        "de",
        "het",
        "een",
        "van",
        "en",
        "in",
        "op",
        "voor",
        "met",
        "aan",
        "bij",
        "naar",
        "gemeente",
        "nederland",
        "benelux",
        "groep",
        "bank",
        "hack",
        "phishing",
        "ransomware",
        "fraude",
        "datalek",
        "deepfake",
        "case",
        "incident",
        "lms",
        "cyberaanval",
        "aanval",
        "com",
        "nl",
        "org",
    }
)

_PRINT_STUB_INIT_JS = """(() => {
    window.__e2ePrintCalls = 0;
    window.print = () => {
        window.__e2ePrintCalls = (window.__e2ePrintCalls || 0) + 1;
    };
})();"""


class _FramePageAdapter:
    """Expose a Playwright Frame with Page-compatible `.mouse` and `.touchscreen`."""

    def __init__(self, frame: Any) -> None:
        self._frame = frame

    @property
    def mouse(self) -> Any:
        return self._frame.page.mouse

    @property
    def touchscreen(self) -> Any:
        return self._frame.page.touchscreen

    def __getattr__(self, name: str) -> Any:
        return getattr(self._frame, name)


class _ContextGuardTracker:
    """Context-level offline + runtime error guard covering popups (`target="_blank"`)."""

    def __init__(self, ctx: Any, *, allow_file_scheme: bool = False) -> None:
        self.ctx = ctx
        self.allow_file_scheme = allow_file_scheme
        self.console_errors: list[str] = []
        self.page_errors: list[str] = []
        self.blocked_external_urls: list[str] = []
        self._monitored_pages: set[int] = set()

        def _http_guard(route: Any) -> None:
            req_url = route.request.url
            if is_allowed_offline_url(req_url, allow_file_scheme=self.allow_file_scheme):
                route.fallback()
            else:
                self.blocked_external_urls.append(req_url)
                route.abort("blockedbyclient")

        def _ws_guard(ws_route: Any) -> None:
            ws_url = ws_route.url
            if is_allowed_offline_url(ws_url, allow_file_scheme=self.allow_file_scheme):
                ws_route.connect_to_server()
            else:
                self.blocked_external_urls.append(ws_url)
                ws_route.close(code=1008, reason="Blocked external WebSocket")

        self._http_guard = _http_guard
        self._ws_guard = _ws_guard
        self._on_page = self._attach_page
        ctx.route("**/*", self._http_guard)
        ctx.route_web_socket("**/*", self._ws_guard)
        ctx.on("page", self._on_page)
        for p in list(ctx.pages):
            self._attach_page(p)

    def _attach_page(self, page: Any) -> None:
        pid = id(page)
        if pid in self._monitored_pages:
            return
        self._monitored_pages.add(pid)
        page.on(
            "console",
            lambda msg: self.console_errors.append(msg.text)
            if getattr(msg, "type", "") == "error"
            else None,
        )
        page.on("pageerror", lambda err: self.page_errors.append(str(err)))

    def assert_no_runtime_errors(self) -> None:
        if self.blocked_external_urls:
            urls = "\n  - ".join(self.blocked_external_urls)
            raise AssertionError(
                f"Context guard blocked {len(self.blocked_external_urls)} external URL(s):\n  - {urls}"
            )
        if self.page_errors:
            errs = "\n  - ".join(self.page_errors)
            raise AssertionError(
                f"Context guard recorded {len(self.page_errors)} uncaught page error(s):\n  - {errs}"
            )
        if self.console_errors:
            errs = "\n  - ".join(self.console_errors)
            raise AssertionError(
                f"Context guard recorded {len(self.console_errors)} console error(s):\n  - {errs}"
            )

    def cleanup(self) -> None:
        try:
            self.ctx.remove_listener("page", self._on_page)
        except Exception:
            pass
        try:
            self.ctx.unroute("**/*", self._http_guard)
        except Exception:
            pass


def _is_verifier_valid(text: str) -> bool:
    return bool(_VALID_RESULT_POS_RE.search(text)) and not bool(_VALID_RESULT_NEG_RE.search(text))


def _is_verifier_rejected(text: str) -> bool:
    return (not _is_verifier_valid(text)) and bool(_REJECT_HINT_RE.search(text))


def _submit_verify_form(page: Any, code: str, name: str) -> tuple[str, bool]:
    """Submit docent verifier form and return `(result_text, form_native_valid)`."""
    ds = DOM_SELECTORS["docent"]
    page.locator(ds["verify_code_input"]).first.fill(code)
    page.locator(ds["verify_name_input"]).first.fill(name)
    native_valid = bool(
        page.evaluate(
            """([csel, nsel]) => {
                const c = document.querySelector(csel);
                const n = document.querySelector(nsel);
                const cOk = !c || typeof c.checkValidity !== 'function' || c.checkValidity();
                const nOk = !n || typeof n.checkValidity !== 'function' || n.checkValidity();
                return Boolean(cOk && nOk);
            }""",
            [ds["verify_code_input"], ds["verify_name_input"]],
        )
    )
    page.locator(ds["verify_submit"]).first.click()
    page.wait_for_timeout(120)
    res_text = page.locator(ds["verify_result"]).first.inner_text().strip()
    return res_text, native_valid


def _assert_verifier_valid(
    tc: unittest.TestCase,
    result_text: str,
    *,
    level: int,
    week: int,
    score: int,
    context: str,
) -> None:
    tc.assertTrue(
        _is_verifier_valid(result_text),
        f"{context}: expected positive Dutch verification result, got {result_text!r}",
    )
    tc.assertRegex(
        result_text,
        re.compile(rf"(?:niveau\s*{level}\b|\bn{level}\b)", re.IGNORECASE),
        f"{context}: valid result missing decoded level {level}: {result_text!r}",
    )
    tc.assertRegex(
        result_text,
        re.compile(rf"(?:week\s*{week}\b|\bw{week}\b)", re.IGNORECASE),
        f"{context}: valid result missing decoded week {week}: {result_text!r}",
    )
    tc.assertRegex(
        result_text,
        re.compile(rf"\b{score}\s*%?"),
        f"{context}: valid result missing decoded score {score}: {result_text!r}",
    )


def _assert_verifier_rejected(
    tc: unittest.TestCase,
    result_text: str,
    native_valid: bool,
    *,
    context: str,
) -> None:
    tc.assertFalse(
        _is_verifier_valid(result_text),
        f"{context}: invalid submission was falsely accepted: {result_text!r}",
    )
    tc.assertTrue(
        _is_verifier_rejected(result_text) or not native_valid,
        f"{context}: expected rejection message or HTML5 invalidity, got text={result_text!r}, native_valid={native_valid}",
    )


def _expand_main_details(page: Any) -> None:
    """Open visible collapsed `<details>` elements inside `<main>` (3-pass non-mutating)."""
    total_clicks = 0
    for _ in range(3):
        summaries = page.locator("main details > summary")
        count = summaries.count()
        clicks_this_pass = 0
        for idx in range(count):
            s = summaries.nth(idx)
            try:
                if not s.is_visible():
                    continue
                is_open = bool(
                    s.evaluate("el => Boolean(el.closest('details') && el.closest('details').open)")
                )
                if not is_open:
                    s.click()
                    clicks_this_pass += 1
                    total_clicks += 1
            except Exception:
                continue
        if clicks_this_pass == 0:
            break
        page.wait_for_timeout(60)
    if total_clicks > 0:
        page.wait_for_timeout(40)


def _collect_portal_tab_text(page: Any, tab_name: str, *, is_touch: bool = False) -> str:
    tab = page.locator(sel_tab(tab_name)).first
    if is_touch:
        tab.tap()
    else:
        tab.click()
    page.wait_for_timeout(120)
    _expand_main_details(page)
    return page.locator("main").inner_text()


def _read_field_or_text(page: Any, selector: str) -> str:
    return page.evaluate(
        """(sel) => {
            const el = document.querySelector(sel);
            if (!el) return '';
            const tag = el.tagName.toUpperCase();
            if (tag === 'TEXTAREA' || tag === 'INPUT' || tag === 'SELECT') {
                return (el.value || '').trim();
            }
            return (el.textContent || el.innerText || '').trim();
        }""",
        selector,
    )


def _set_embed_control(page: Any, selector: str, target_int: int) -> None:
    """Container-safe selector driver for `[data-embed-level]` / `[data-embed-week]`."""
    loc = page.locator(selector)
    if loc.count() == 0:
        raise AssertionError(f"Missing embed selector {selector}")

    first = loc.first
    tag = first.evaluate("el => el.tagName.toUpperCase()")
    val_str = str(target_int)

    if tag == "SELECT":
        matched_val = first.evaluate(
            """(sel, num) => {
                const opts = Array.from(sel.options || []);
                const exact = opts.find(o => o.value.trim() === num);
                if (exact) return exact.value;
                const prefixed = opts.find(o => new RegExp('^[nw]' + num + '$', 'i').test(o.value.trim()));
                if (prefixed) return prefixed.value;
                const byText = opts.find(o => new RegExp('\\\\b' + num + '\\\\b').test((o.textContent || '').trim()));
                return byText ? byText.value : null;
            }""",
            val_str,
        )
        if matched_val is None:
            raise AssertionError(f"No option matching {target_int!r} in {selector}")
        first.select_option(value=matched_val)
    elif tag == "INPUT":
        first.fill(val_str)
        first.dispatch_event("change")
    else:
        clicked = False
        if loc.count() == 1:
            child_btns = first.locator("button, [role='button'], input[type='radio']")
            if child_btns.count() > 0:
                for i in range(child_btns.count()):
                    cb = child_btns.nth(i)
                    cb_match = cb.evaluate(
                        """(el, num) => {
                            for (const a of el.attributes) {
                                if (a.value.trim() === num || new RegExp('^[nw]' + num + '$', 'i').test(a.value.trim())) {
                                    return true;
                                }
                            }
                            if ((el.value || '').trim() === num) return true;
                            const txt = (el.innerText || el.textContent || '').trim();
                            if (new RegExp('\\\\b' + num + '\\\\b').test(txt)) return true;
                            if (el.tagName === 'INPUT') {
                                const lbl = el.closest('label');
                                if (lbl && new RegExp('\\\\b' + num + '\\\\b').test((lbl.innerText || lbl.textContent || '').trim())) {
                                    return true;
                                }
                            }
                            return false;
                        }""",
                        val_str,
                    )
                    if cb_match and cb.is_visible():
                        cb.click()
                        clicked = True
                        break
        if not clicked:
            for i in range(loc.count()):
                item = loc.nth(i)
                attr_match = item.evaluate(
                    """(el, num) => {
                        for (const a of el.attributes) {
                            if (a.value.trim() === num || new RegExp('^[nw]' + num + '$', 'i').test(a.value.trim())) {
                                return true;
                            }
                        }
                        return new RegExp('\\\\b' + num + '\\\\b').test((el.innerText || el.textContent || '').trim());
                    }""",
                    val_str,
                )
                if attr_match and item.is_visible():
                    item.click()
                    clicked = True
                    break
        if not clicked:
            raise AssertionError(f"Could not select value {target_int!r} in {selector}")
    page.wait_for_timeout(60)


class _FirstIframeAttrParser(HTMLParser):
    """Extract first-occurrence HTML5 attributes from the first `<iframe>` tag."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.attrs: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.attrs is not None or tag.lower() != "iframe":
            return
        found: dict[str, str] = {}
        for k, v in attrs:
            kl = k.lower()
            if kl not in found:
                found[kl] = "" if v is None else v.strip()
        self.attrs = found


def _extract_iframe_tag_attrs(html_snippet: str) -> dict[str, str]:
    parser = _FirstIframeAttrParser()
    parser.feed(html_snippet)
    parser.close()
    if parser.attrs is None:
        raise AssertionError(f"No <iframe> tag found in snippet: {html_snippet!r}")
    return parser.attrs


class _BodyVisibleTextParser(HTMLParser):
    """Collect visible prose from HTML body (skipping `<head>`, `<script>`, `<style>`, `<title>`)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"head", "script", "style", "title", "noscript"}:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"head", "script", "style", "title", "noscript"} and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            stripped = data.strip()
            if stripped:
                self._chunks.append(stripped)

    def text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self._chunks)).strip()


def _extract_body_visible_text(html_text: str) -> str:
    p = _BodyVisibleTextParser()
    p.feed(html_text)
    p.close()
    return p.text()


def _strip_diacritics(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn").lower()


def _canonical_embed_tuple(url: str) -> tuple[str, str, str, str]:
    parsed = urllib.parse.urlsplit(url.strip())
    qs = urllib.parse.parse_qs(parsed.query)
    embed_vals = [v.strip().lower() for v in qs.get("embed", [])]
    embed_val = embed_vals[0] if embed_vals else ""
    return (parsed.scheme.lower(), parsed.netloc.lower(), parsed.path, embed_val)


def _gitignore_ignores_agents(gitignore_text: str) -> bool:
    ignored = False
    for raw_line in gitignore_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        negated = line.startswith("!")
        rule = line[1:].strip() if negated else line
        norm = rule.lstrip("/").rstrip("/")
        if norm in {".agents", ".agents/*", ".agents/**"}:
            ignored = not negated
    return ignored


def _read_mute_ui_state(mute_btn: Any) -> dict[str, str | None]:
    return {
        "aria_pressed": mute_btn.get_attribute("aria-pressed"),
        "aria_label": (mute_btn.get_attribute("aria-label") or "").strip(),
        "text": (mute_btn.inner_text() or "").strip(),
    }


def _assert_mute_toggle_and_ui_sync(
    tc: unittest.TestCase,
    target: Any,
    label: str,
    *,
    restore: bool = True,
) -> bool:
    """Click `[data-btn-mute]` and verify `SoundFX.isMuted()` flips + UI stays in sync.

    Returns the resulting `SoundFX.isMuted()` state after the call.
    """
    mute_btn = target.locator(DOM_SELECTORS["game"]["btn_mute"]).first
    m0 = bool(target.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())"))
    ui0 = _read_mute_ui_state(mute_btn)
    uses_aria_pressed = ui0["aria_pressed"] in ("true", "false")

    mute_btn.click()
    target.wait_for_timeout(80)
    m1 = bool(target.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())"))
    ui1 = _read_mute_ui_state(mute_btn)
    tc.assertEqual(m1, not m0, f"{label}: [data-btn-mute] did not flip SoundFX.isMuted()")
    if uses_aria_pressed:
        tc.assertIn(ui1["aria_pressed"], ("true", "false"))
        tc.assertNotEqual(
            ui1["aria_pressed"],
            ui0["aria_pressed"],
            f"{label}: [data-btn-mute] aria-pressed did not flip in sync",
        )
    else:
        tc.assertTrue(
            ui1["aria_label"] != ui0["aria_label"] or ui1["text"] != ui0["text"],
            f"{label}: [data-btn-mute] lacks aria-pressed and neither aria-label nor text changed",
        )

    if not restore:
        return m1

    mute_btn.click()
    target.wait_for_timeout(80)
    m2 = bool(target.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())"))
    ui2 = _read_mute_ui_state(mute_btn)
    tc.assertEqual(m2, m0, f"{label}: [data-btn-mute] did not restore SoundFX.isMuted()")
    if uses_aria_pressed:
        tc.assertEqual(ui2["aria_pressed"], ui0["aria_pressed"])
    else:
        tc.assertEqual(ui2["aria_label"], ui0["aria_label"])
        tc.assertEqual(ui2["text"], ui0["text"])
    return m2


def _assert_has_print_css(tc: unittest.TestCase, page_or_frame: Any, label: str) -> None:
    has_print = bool(
        page_or_frame.evaluate(
            """() => {
                for (const st of document.querySelectorAll('style')) {
                    if (/@media\\s+[^{]*print/i.test(st.textContent || '')) return true;
                }
                const walk = (rules) => {
                    if (!rules) return false;
                    for (const r of Array.from(rules)) {
                        if (r.type === 4 && r.media && /print/i.test(r.media.mediaText || '')) {
                            if (r.cssRules && r.cssRules.length > 0) return true;
                        }
                        if (/@media\\s+[^{]*print/i.test(r.cssText || '')) return true;
                        if (r.cssRules && walk(r.cssRules)) return true;
                    }
                    return false;
                };
                for (const sheet of Array.from(document.styleSheets || [])) {
                    try {
                        if (walk(sheet.cssRules)) return true;
                    } catch (_) {}
                }
                return false;
            }"""
        )
    )
    tc.assertTrue(has_print, f"{label}: missing non-empty @media print CSS rule")


def _assert_reduced_motion_clean(tc: unittest.TestCase, target: Any, label: str) -> None:
    tc.assertTrue(
        bool(target.evaluate("() => window.matchMedia('(prefers-reduced-motion: reduce)').matches")),
        f"{label}: prefers-reduced-motion media query did not match",
    )
    audit = target.evaluate(
        """() => {
            let hasRule = false;
            const check = (txt) => {
                if (/prefers-reduced-motion/i.test(txt || '')) hasRule = true;
            };
            for (const st of document.querySelectorAll('style')) check(st.textContent);
            const walk = (rules) => {
                if (!rules) return;
                for (const r of Array.from(rules)) {
                    check(r.cssText);
                    if (r.cssRules) walk(r.cssRules);
                }
            };
            for (const sheet of Array.from(document.styleSheets || [])) {
                try { walk(sheet.cssRules); } catch (_) {}
            }
            const parseSec = (durStr) => {
                let maxS = 0;
                for (const part of String(durStr || '').split(',')) {
                    const p = part.trim().toLowerCase();
                    if (p.endsWith('ms')) {
                        const v = parseFloat(p.slice(0, -2)) / 1000;
                        if (!Number.isNaN(v)) maxS = Math.max(maxS, v);
                    } else if (p.endsWith('s')) {
                        const v = parseFloat(p.slice(0, -1));
                        if (!Number.isNaN(v)) maxS = Math.max(maxS, v);
                    }
                }
                return maxS;
            };
            const activeInfinite = [];
            for (const el of document.querySelectorAll('*')) {
                const cs = getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility === 'hidden') continue;
                if (
                    cs.animationName &&
                    cs.animationName !== 'none' &&
                    cs.animationIterationCount === 'infinite' &&
                    cs.animationPlayState !== 'paused' &&
                    parseSec(cs.animationDuration) > 0.05
                ) {
                    activeInfinite.push({
                        tag: el.tagName.toLowerCase(),
                        anim: cs.animationName,
                        dur: cs.animationDuration,
                    });
                }
            }
            return { hasRule, activeInfinite };
        }"""
    )
    tc.assertTrue(audit["hasRule"], f"{label}: missing @media (prefers-reduced-motion) rule")
    tc.assertEqual(
        audit["activeInfinite"],
        [],
        f"{label}: unpaused infinite animation(s) active under reduced motion: {audit['activeInfinite']}",
    )


def _assert_visible_cert_cleared_by_reset(
    tc: unittest.TestCase,
    target: Any,
    *,
    level: int,
    week: int,
    label: str,
    student_name: str = "Sanne de Vries",
    is_touch: bool = False,
) -> dict[str, Any]:
    """Unlock certificate via `Certificate.show`, unwind inline display hack if CSS-class driven, then prove `Opnieuw` hides it."""
    gs = DOM_SELECTORS["game"]
    had_inline_display = target.evaluate(
        """(sel) => {
            const panel = document.querySelector(sel);
            return panel ? (panel.style.display || '') : '';
        }""",
        gs["certificate_panel"],
    )
    cert_res = probe_certificate_contract(
        target,
        level=level,
        week=week,
        score=90,
        student_name=student_name,
        game_title=f"Week {week} N{level}",
    )
    tc.assertTrue(
        cert_res["unlocked"],
        f"{label}: Certificate.show did not unlock at 90% (res={cert_res!r})",
    )
    tc.assertEqual(
        cert_res["code"],
        generate_verify_code(level, week, 90, student_name),
        f"{label}: generated code mismatch",
    )
    tc.assertTrue(
        verify_completion_code(cert_res["code"], student_name)["valid"],
        f"{label}: generated code failed normative verification",
    )

    if not had_inline_display:
        target.evaluate(
            """(sel) => {
                const panel = document.querySelector(sel);
                if (!panel || panel.style.display !== 'block') return;
                panel.style.display = '';
                const st = getComputedStyle(panel);
                const r = panel.getBoundingClientRect();
                if (st.display === 'none' || st.visibility === 'hidden' || r.width === 0 || r.height === 0) {
                    panel.style.display = 'block';
                }
            }""",
            gs["certificate_panel"],
        )

    reset_btn = target.locator(gs["btn_reset"]).first
    if is_touch:
        reset_btn.tap()
    else:
        reset_btn.click()
    target.wait_for_timeout(150)

    after_reset = read_game_state(target)
    tc.assertFalse(
        after_reset["cert_visible"],
        f"{label}: clicking [data-btn-reset] (Opnieuw) failed to hide [data-certificate-panel]",
    )
    visible_body = target.locator("body").inner_text()
    if cert_res["code"]:
        tc.assertNotIn(
            cert_res["code"],
            visible_body,
            f"{label}: generated code {cert_res['code']!r} remained visible after Opnieuw",
        )
    out_loc = target.locator(gs["verify_code_output"]).first
    if out_loc.count() > 0 and out_loc.is_visible():
        out_val = target.evaluate(
            """(sel) => {
                const el = document.querySelector(sel);
                if (!el) return '';
                return ((el.value !== undefined && el.value !== '' ? el.value : el.textContent) || '').trim();
            }""",
            gs["verify_code_output"],
        )
        tc.assertIsNone(
            _VERIFY_CODE_RE.search(out_val),
            f"{label}: visible [data-verify-code-output] retained code {out_val!r} after Opnieuw",
        )
    return cert_res


def _decode_svg_data_uri(href: str) -> str:
    if not href.lower().startswith("data:"):
        return ""
    comma = href.find(",")
    if comma < 0:
        return ""
    meta = href[5:comma].lower()
    body = href[comma + 1 :]
    if ";base64" in meta:
        return base64.b64decode(body).decode("utf-8", errors="replace")
    return urllib.parse.unquote(body)


def _verify_certificate_download(
    tc: unittest.TestCase,
    page: Any,
    *,
    expected_name: str,
    expected_code: str,
    expected_score: int,
    ps: Any,
    label: str,
    is_touch: bool = False,
) -> str:
    """Verify `[data-btn-download-cert]` across all 3 compliant SVG download patterns."""
    dl_btn = page.locator(DOM_SELECTORS["game"]["btn_download_cert"]).first
    tc.assertGreater(dl_btn.count(), 0, f"{label}: missing [data-btn-download-cert]")
    tc.assertTrue(dl_btn.is_visible(), f"{label}: [data-btn-download-cert] not visible")
    tc.assertTrue(dl_btn.is_enabled(), f"{label}: [data-btn-download-cert] not enabled")

    downloads: list[Any] = []

    def _on_download(dl: Any) -> None:
        downloads.append(dl)

    page.on("download", _on_download)
    try:
        page.evaluate(
            """() => {
                if (window.__dlSpyInstalled) {
                    window.__dlSpy = { blobs: [], clicks: [], pending: [] };
                    return;
                }
                window.__dlSpyInstalled = true;
                window.__dlSpy = { blobs: [], clicks: [], pending: [] };
                const origCreate = URL.createObjectURL.bind(URL);
                URL.createObjectURL = function(obj) {
                    const url = origCreate(obj);
                    try {
                        if (obj && typeof obj.text === 'function') {
                            const p = obj.text().then((txt) => {
                                window.__dlSpy.blobs.push({
                                    url: String(url),
                                    type: String(obj.type || ''),
                                    text: String(txt || ''),
                                });
                            }).catch(() => {});
                            window.__dlSpy.pending.push(p);
                        }
                    } catch (_) {}
                    return url;
                };
                const origClick = HTMLAnchorElement.prototype.click;
                HTMLAnchorElement.prototype.click = function(...args) {
                    try {
                        window.__dlSpy.clicks.push({
                            download: this.getAttribute('download'),
                            hasDownload: this.hasAttribute('download'),
                            href: this.getAttribute('href') || this.href || '',
                        });
                    } catch (_) {}
                    return origClick.apply(this, args);
                };
            }"""
        )

        if is_touch:
            dl_btn.tap()
        else:
            dl_btn.click()

        for _ in range(15):
            if downloads:
                break
            spy_clicks = page.evaluate("() => (window.__dlSpy && window.__dlSpy.clicks.length) || 0")
            if spy_clicks > 0:
                break
            page.wait_for_timeout(100)
        page.wait_for_timeout(150)

        payload = ""
        dl_source_name = "certificaat.svg"

        if downloads:
            dl = downloads[-1]
            tc.assertIsNone(dl.failure(), f"{label}: certificate download failed: {dl.failure()!r}")
            suggested = (dl.suggested_filename or "").strip()
            tc.assertTrue(bool(suggested), f"{label}: download had empty suggested_filename")
            with tempfile.TemporaryDirectory() as tmpdir:
                safe_name = Path(suggested).name or "certificaat.svg"
                dest = Path(tmpdir) / safe_name
                dl.save_as(str(dest))
                payload = dest.read_text(encoding="utf-8", errors="replace")
            dl_source_name = suggested
            tc.assertTrue(
                suggested.lower().endswith(".svg") or "<svg" in payload.lower(),
                f"{label}: downloaded file {suggested!r} is neither .svg nor SVG payload",
            )
        else:
            spy = page.evaluate(
                """async (sel) => {
                    const s = window.__dlSpy || { blobs: [], clicks: [], pending: [] };
                    try { await Promise.all(s.pending || []); } catch (_) {}
                    const btn = document.querySelector(sel);
                    const btnMeta = btn ? {
                        tag: btn.tagName.toUpperCase(),
                        hasDownload: btn.hasAttribute('download'),
                        download: btn.getAttribute('download'),
                        href: btn.getAttribute('href') || btn.href || '',
                    } : null;
                    return { blobs: s.blobs, clicks: s.clicks, btnMeta };
                }""",
                DOM_SELECTORS["game"]["btn_download_cert"],
            )
            triggers = list(spy["clicks"])
            btn_meta = spy["btnMeta"]
            if btn_meta and btn_meta["tag"] == "A" and btn_meta["hasDownload"] and btn_meta["href"]:
                triggers.append(btn_meta)

            svg_trigger = None
            for trig in reversed(triggers):
                href = str(trig.get("href") or "").strip()
                if trig.get("hasDownload") and (
                    href.lower().startswith("blob:") or href.lower().startswith("data:image/svg+xml")
                ):
                    svg_trigger = trig
                    break

            tc.assertIsNotNone(
                svg_trigger,
                f"{label}: clicking [data-btn-download-cert] triggered neither Playwright Download "
                f"nor an <a download href='blob:|data:image/svg+xml'> action (spy={spy!r})",
            )
            assert svg_trigger is not None
            href = str(svg_trigger.get("href") or "").strip()
            dl_source_name = str(svg_trigger.get("download") or "certificaat.svg")
            if href.lower().startswith("data:image/svg+xml"):
                payload = _decode_svg_data_uri(href)
            else:
                matched_blobs = [
                    b["text"]
                    for b in spy["blobs"]
                    if b.get("url") == href or "svg" in str(b.get("type", "")).lower() or "<svg" in str(b.get("text", "")).lower()
                ]
                payload = matched_blobs[-1] if matched_blobs else ""
                if not payload and href.lower().startswith("blob:"):
                    payload = str(
                        page.evaluate(
                            """async (u) => {
                                try {
                                    const resp = await fetch(u);
                                    return await resp.text();
                                } catch (_) {
                                    return '';
                                }
                            }""",
                            href,
                        )
                        or ""
                    )
    finally:
        try:
            page.remove_listener("download", _on_download)
        except Exception:
            pass

    cleaned_payload = payload.lstrip("\ufeff").strip()
    tc.assertGreaterEqual(
        len(cleaned_payload),
        100,
        f"{label}: downloaded SVG payload too short ({len(cleaned_payload)} chars)",
    )
    try:
        root_el = ET.fromstring(cleaned_payload)
    except ET.ParseError as exc:
        tc.fail(f"{label}: downloaded SVG is not well-formed XML: {exc}\nSnippet: {cleaned_payload[:300]!r}")
    root_local = root_el.tag.rsplit("}", 1)[-1].lower()
    tc.assertEqual(
        root_local,
        "svg",
        f"{label}: downloaded certificate root XML tag must be <svg>, got <{root_local}>",
    )
    svg_text_nodes = " ".join(t.strip() for t in root_el.itertext() if t and t.strip())
    tc.assertIn(
        expected_name.lower(),
        svg_text_nodes.lower(),
        f"{label}: downloaded SVG text nodes missing student name {expected_name!r} (got {svg_text_nodes!r})",
    )
    tc.assertIn(
        expected_code,
        svg_text_nodes,
        f"{label}: downloaded SVG text nodes missing exact verification code {expected_code!r}",
    )
    tc.assertIn(
        str(expected_score),
        svg_text_nodes,
        f"{label}: downloaded SVG text nodes missing score {expected_score}",
    )
    tc.assertRegex(
        f"{cleaned_payload}\n{svg_text_nodes}",
        re.compile(r"(#ed1a3b|rocva|roc\s+van\s+amsterdam|westpoort|mbo)", re.IGNORECASE),
        f"{label}: downloaded SVG missing ROCvA Westpoort brand marker",
    )
    assert_zero_external_asset_refs_in_html(
        cleaned_payload,
        source_name=dl_source_name,
        allow_relative_local=False,
    )
    for elem in root_el.iter():
        for attr_k, attr_v in elem.attrib.items():
            local_attr = attr_k.rsplit("}", 1)[-1].lower()
            if local_attr in {"href", "src", "style"} and re.search(
                r"https?://", attr_v or "", re.IGNORECASE
            ):
                tc.fail(
                    f"{label}: downloaded SVG contains external URL in attribute {attr_k!r}={attr_v!r}"
                )
    tc.assertEqual(
        ps.blocked_external_urls,
        [],
        f"{label}: certificate download triggered external request(s): {ps.blocked_external_urls}",
    )
    return cleaned_payload


def _ensure_game_result_saved(
    tc: unittest.TestCase,
    page: Any,
    *,
    level: int,
    week: int,
    score: int,
    code: str,
    student_name: str,
    completed_at: str,
    label: str,
) -> str:
    """Verify `rocva_cyber_v1` storage write after cert generation (invoking `SafeStorage.saveGameResult` if needed)."""
    raw = page.evaluate("(k) => window.localStorage.getItem(k)", STORAGE_KEY)
    try:
        parsed = json.loads(raw) if raw is not None else None
    except (TypeError, ValueError):
        parsed = None

    if raw is None or not isinstance(parsed, dict) or code not in raw:
        page.evaluate(
            """(rec) => window.ROCvACyber.SafeStorage.saveGameResult(rec)""",
            {
                "level": level,
                "week": week,
                "score": score,
                "passed": True,
                "code": code,
                "studentName": student_name,
                "completedAt": completed_at,
            },
        )
        raw = page.evaluate("(k) => window.localStorage.getItem(k)", STORAGE_KEY)

    tc.assertIsNotNone(raw, f"{label}: SafeStorage did not persist to localStorage[{STORAGE_KEY!r}]")
    assert raw is not None
    try:
        final_parsed = json.loads(raw)
    except (TypeError, ValueError) as exc:
        tc.fail(f"{label}: localStorage[{STORAGE_KEY!r}] contains invalid JSON after save: {exc}")
    tc.assertIsInstance(
        final_parsed, dict, f"{label}: localStorage[{STORAGE_KEY!r}] must contain a JSON object"
    )
    tc.assertIn(code, raw, f"{label}: localStorage[{STORAGE_KEY!r}] missing saved code {code!r}")
    loaded = page.evaluate("() => window.ROCvACyber.SafeStorage.loadProgress()")
    tc.assertTrue(
        bool(loaded) and isinstance(loaded, (dict, list)),
        f"{label}: SafeStorage.loadProgress() must return a truthy JSON object/list (got {loaded!r})",
    )
    tc.assertIn(
        code,
        json.dumps(loaded, ensure_ascii=False),
        f"{label}: SafeStorage.loadProgress() missing saved code {code!r}",
    )
    return raw


def _launch_game_from_portal(
    tc: unittest.TestCase,
    page: Any,
    ctx: Any,
    level: int,
    week: int,
    *,
    is_touch: bool = False,
) -> tuple[Any, str, Any | None]:
    """Launch `[data-launch-game="nL-wW"]` across all 3 compliant modes (same-tab, popup, iframe)."""
    expected_path = GAME_PATHS[(level, week)]
    launcher = page.locator(sel_launch(level, week)).first
    tc.assertGreater(launcher.count(), 0, f"Missing launcher {sel_launch(level, week)}")
    tc.assertTrue(launcher.is_visible(), f"Launcher {sel_launch(level, week)} not visible")
    tc.assertTrue(launcher.is_enabled(), f"Launcher {sel_launch(level, week)} not enabled")

    href = launcher.get_attribute("href")
    if href:
        resolved = urllib.parse.urljoin(page.url, href)
        p_page = urllib.parse.urlsplit(page.url)
        p_res = urllib.parse.urlsplit(resolved)
        tc.assertEqual(
            (p_res.scheme, p_res.netloc),
            (p_page.scheme, p_page.netloc),
            f"Launcher {sel_launch(level, week)} href must stay same-origin: {resolved!r}",
        )
        tc.assertEqual(
            p_res.path.lstrip("/"),
            expected_path,
            f"Launcher {sel_launch(level, week)} href resolved to {p_res.path!r}, expected {expected_path!r}",
        )

    target_attr = (launcher.get_attribute("target") or "").strip().lower()
    if target_attr == "_blank":
        with ctx.expect_page(timeout=10000) as popup_info:
            if is_touch:
                launcher.tap()
            else:
                launcher.click()
        popup = popup_info.value
        popup.wait_for_load_state("load", timeout=15000)
        tc.assertEqual(
            urllib.parse.urlsplit(popup.url).path.lstrip("/"),
            expected_path,
            f"Popup launcher landed on {popup.url!r}, expected {expected_path!r}",
        )
        return popup, "popup", popup

    existing_pages = set(ctx.pages)
    if is_touch:
        launcher.tap()
    else:
        launcher.click()

    for _ in range(30):
        new_pages = [p for p in ctx.pages if p not in existing_pages]
        if new_pages:
            popup = new_pages[-1]
            popup.wait_for_load_state("load", timeout=15000)
            if urllib.parse.urlsplit(popup.url).path.lstrip("/") == expected_path:
                return popup, "popup", popup
        if urllib.parse.urlsplit(page.url).path.lstrip("/") == expected_path:
            page.wait_for_load_state("load", timeout=15000)
            return page, "same_tab", None
        iframes = page.locator("iframe")
        for idx in range(iframes.count()):
            ifr = iframes.nth(idx)
            try:
                src = ifr.get_attribute("src") or ""
                if expected_path in src and ifr.is_visible():
                    handle = ifr.element_handle()
                    if handle is not None:
                        frame = handle.content_frame()
                        if frame is not None:
                            frame.wait_for_selector(
                                DOM_SELECTORS["game"]["game_root"],
                                state="visible",
                                timeout=10000,
                            )
                            return _FramePageAdapter(frame), "iframe", None
            except Exception:
                continue
        page.wait_for_timeout(100)

    tc.fail(
        f"Activating {sel_launch(level, week)} neither navigated to {expected_path!r}, "
        f"nor opened a popup, nor mounted an embedded <iframe> (current url={page.url!r})"
    )


def _find_cross_nav_link(page: Any, target_paths: set[str]) -> Any | None:
    """Return first visible same-origin `a[href]` whose resolved path is in `target_paths`."""
    p_page = urllib.parse.urlsplit(page.url)
    links = page.locator("a[href]")
    for idx in range(links.count()):
        link = links.nth(idx)
        try:
            if not link.is_visible():
                continue
            href = (link.get_attribute("href") or "").strip()
            if not href or href.startswith("#"):
                continue
            resolved = urllib.parse.urljoin(page.url, href)
            p_res = urllib.parse.urlsplit(resolved)
            if (p_res.scheme, p_res.netloc) == (p_page.scheme, p_page.netloc) and p_res.path in target_paths:
                return link
        except Exception:
            continue
    return None


def _check_keyboard_tab_focus(
    tc: unittest.TestCase,
    page: Any,
    *,
    max_tabs: int,
    min_distinct: int,
    label: str,
) -> None:
    """Verify real keyboard `Tab` reaches distinct interactive controls with visible focus rings."""
    seen: list[str] = []
    visible_ring_count = 0
    for _ in range(max_tabs):
        page.keyboard.press("Tab")
        page.wait_for_timeout(30)
        info = page.evaluate(
            """() => {
                const el = document.activeElement;
                if (!el || el === document.body || el === document.documentElement) return null;
                const st = getComputedStyle(el);
                const outlineW = parseFloat(st.outlineWidth || '0') || 0;
                const hasOutline = st.outlineStyle !== 'none' && outlineW > 0;
                const hasShadow = Boolean(st.boxShadow && st.boxShadow !== 'none');
                const key = [
                    el.tagName,
                    el.id || '',
                    el.getAttribute('href') || '',
                    el.getAttribute('data-tab') || '',
                    el.getAttribute('data-level-select') || '',
                    el.getAttribute('data-launch-game') || '',
                    (el.innerText || el.getAttribute('aria-label') || el.getAttribute('name') || '').trim().slice(0, 32),
                ].join('|');
                return { key, hasIndicator: hasOutline || hasShadow };
            }"""
        )
        if info is None:
            continue
        if info["key"] not in seen:
            seen.append(info["key"])
            if info["hasIndicator"]:
                visible_ring_count += 1
    tc.assertGreaterEqual(
        len(seen),
        min_distinct,
        f"{label}: keyboard Tab only reached {len(seen)} distinct interactive control(s), expected >= {min_distinct}: {seen}",
    )
    tc.assertGreaterEqual(
        visible_ring_count,
        min_distinct,
        f"{label}: only {visible_ring_count}/{len(seen)} tabbed controls showed visible focus outline/box-shadow",
    )


def _mount_iframe_on_clean_host(
    tc: unittest.TestCase,
    host_page: Any,
    *,
    iframe_id: str,
    attrs: dict[str, str],
) -> Any:
    """Mount an `<iframe>` carrying exact attributes into `host_page`, wait for load & return `Frame`."""
    host_page.evaluate(
        """({ id, attrs }) => new Promise((resolve, reject) => {
            const old = document.getElementById(id);
            if (old) old.remove();
            const iframe = document.createElement('iframe');
            iframe.id = id;
            const src = attrs.src;
            for (const [k, v] of Object.entries(attrs)) {
                if (k.toLowerCase() === 'src') continue;
                iframe.setAttribute(k, v);
            }
            if (!iframe.getAttribute('width')) iframe.setAttribute('width', '1024');
            if (!iframe.getAttribute('height')) iframe.setAttribute('height', '760');
            iframe.onload = () => resolve(true);
            iframe.onerror = () => reject(new Error('Failed to load iframe ' + src));
            iframe.src = src;
            document.body.appendChild(iframe);
        })""",
        {"id": iframe_id, "attrs": attrs},
    )
    handle = host_page.locator(f"#{iframe_id}").element_handle()
    tc.assertIsNotNone(handle, f"Failed to locate mounted iframe #{iframe_id}")
    assert handle is not None
    frame = handle.content_frame()
    tc.assertIsNotNone(frame, f"content_frame() was None for #{iframe_id}")
    assert frame is not None
    frame.wait_for_selector(DOM_SELECTORS["game"]["game_root"], state="visible", timeout=10000)
    return frame


# =============================================================================
# CLASS 1: PORTAL <-> GAME STORAGE, LEVEL ISOLATION & CROSS-NAVIGATION (3 TESTS)
# =============================================================================


class TestTier3PortalGameStorageSeam(_PairwiseBrowserMixin, unittest.TestCase):
    """Tier 3: Portal <-> Standalone Games SafeStorage, SoundFX mute, level isolation & cross-nav."""

    @e2e_meta(tier=3, area="A3", features=("F03", "F04", "F07", "F08", "F13"))
    def test_t3_a3_game_safestorage_updates_portal_roadmap_and_paspoort_across_reload(self) -> None:
        server, browser = self._ensure_browser()
        ctx = browser.new_context(viewport=VIEWPORT_DESKTOP, reduced_motion=False)
        ctx.add_init_script(_PRINT_STUB_INIT_JS)
        try:
            # 1. Clean baseline snapshot on index.html (Niveau 2)
            with open_page(
                ctx,
                server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                ps.page.locator(sel_level(2)).first.click()
                ps.page.wait_for_timeout(100)
                ps.page.locator(sel_tab("lessen")).first.click()
                ps.page.wait_for_timeout(100)
                base_card_w1 = ps.page.locator(sel_week(1)).first.inner_text().strip()
                base_card_w2 = ps.page.locator(sel_week(2)).first.inner_text().strip()
                base_paspoort = _collect_portal_tab_text(ps.page, "paspoort")
                self.assertNotIn("ROCVA-N2-W1-", base_paspoort)
                self.assertNotIn("ROCVA-N2-W2-", base_paspoort)
                self.assertIsNone(re.search(r"\b88\s*%", base_paspoort))
                self.assertIsNone(re.search(r"\b92\s*%", base_paspoort))
                ps.assert_no_runtime_errors()

            # 2. Complete Week 1 (N2) + toggle SoundFX mute state (verify persistence into Week 2!)
            with open_page(
                ctx,
                server.url(GAME_PATHS[(2, 1)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=2, expected_week=1)
                muted_after_w1 = _assert_mute_toggle_and_ui_sync(
                    self, ps.page, "n2-w1-phishing", restore=False
                )
                res_w1 = probe_certificate_contract(
                    ps.page,
                    level=2,
                    week=1,
                    score=88,
                    student_name="Sanne de Vries",
                    klas="MBO-2A",
                    game_title="Week 1 Phishing N2",
                )
                self.assertTrue(res_w1["unlocked"], f"W1 N2 cert failed to unlock: {res_w1!r}")
                code_w1 = res_w1["code"]
                self.assertEqual(code_w1, generate_verify_code(2, 1, 88, "Sanne de Vries"))
                self.assertTrue(verify_completion_code(code_w1, "Sanne de Vries")["valid"])
                _ensure_game_result_saved(
                    self,
                    ps.page,
                    level=2,
                    week=1,
                    score=88,
                    code=code_w1,
                    student_name="Sanne de Vries",
                    completed_at="2026-12-02T12:00:00Z",
                    label="n2-w1-phishing",
                )
                ps.assert_no_runtime_errors()

            # 3. Complete Week 2 (N2) + verify SoundFX mute persisted from W1 + storage accumulates both weeks
            with open_page(
                ctx,
                server.url(GAME_PATHS[(2, 2)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=2, expected_week=2)
                w2_initial_muted = bool(
                    ps.page.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())")
                )
                self.assertEqual(
                    w2_initial_muted,
                    muted_after_w1,
                    "SoundFX mute state did not persist via SafeStorage from Week 1 to Week 2 game",
                )
                # Restore mute state back on W2 cleanly
                _assert_mute_toggle_and_ui_sync(self, ps.page, "n2-w2-accounts", restore=False)

                res_w2 = probe_certificate_contract(
                    ps.page,
                    level=2,
                    week=2,
                    score=92,
                    student_name="Sanne de Vries",
                    klas="MBO-2A",
                    game_title="Week 2 Accounts N2",
                )
                self.assertTrue(res_w2["unlocked"], f"W2 N2 cert failed to unlock: {res_w2!r}")
                code_w2 = res_w2["code"]
                self.assertEqual(code_w2, generate_verify_code(2, 2, 92, "Sanne de Vries"))
                self.assertTrue(verify_completion_code(code_w2, "Sanne de Vries")["valid"])
                raw_after_w2 = _ensure_game_result_saved(
                    self,
                    ps.page,
                    level=2,
                    week=2,
                    score=92,
                    code=code_w2,
                    student_name="Sanne de Vries",
                    completed_at="2026-12-02T12:15:00Z",
                    label="n2-w2-accounts",
                )
                self.assertIn(
                    code_w1,
                    raw_after_w2,
                    "Saving Week 2 clobbered Week 1 completion code in rocva_cyber_v1",
                )
                self.assertIn(
                    code_w2,
                    raw_after_w2,
                    "Week 2 completion code missing from rocva_cyber_v1",
                )
                ps.assert_no_runtime_errors()

            # 4. Return to index.html, verify live roadmap badges, Voortgangspaspoort, print trigger & reload
            with open_page(
                ctx,
                server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                def _verify_portal_state(stage_label: str) -> None:
                    ps.page.locator(sel_level(2)).first.click()
                    ps.page.wait_for_timeout(120)
                    ps.page.locator(sel_tab("lessen")).first.click()
                    ps.page.wait_for_timeout(120)
                    c1 = ps.page.locator(sel_week(1)).first.inner_text().strip()
                    c2 = ps.page.locator(sel_week(2)).first.inner_text().strip()
                    c4 = ps.page.locator(sel_week(4)).first.inner_text().strip()
                    self.assertNotEqual(c1, base_card_w1, f"{stage_label}: Week 1 card did not reflect completion")
                    self.assertNotEqual(c2, base_card_w2, f"{stage_label}: Week 2 card did not reflect completion")
                    self.assertTrue(
                        bool(re.search(r"\b88\s*%?", c1))
                        or bool(_COMPLETION_BADGE_RE.search(c1))
                        or code_w1 in c1,
                        f"{stage_label}: Week 1 card missing score/completion marker: {c1!r}",
                    )
                    self.assertTrue(
                        bool(re.search(r"\b92\s*%?", c2))
                        or bool(_COMPLETION_BADGE_RE.search(c2))
                        or code_w2 in c2,
                        f"{stage_label}: Week 2 card missing score/completion marker: {c2!r}",
                    )
                    self.assertNotIn(code_w1, c4)
                    self.assertNotIn(code_w2, c4)
                    self.assertIsNone(re.search(r"\b(88|92)\s*%", c4))

                    p_text = _collect_portal_tab_text(ps.page, "paspoort")
                    self.assertNotEqual(p_text, base_paspoort, f"{stage_label}: Voortgangspaspoort did not update")
                    self.assertTrue(
                        code_w1 in p_text or bool(re.search(r"\b88\s*%", p_text)),
                        f"{stage_label}: Voortgangspaspoort missing W1 score/code: {p_text!r}",
                    )
                    self.assertTrue(
                        code_w2 in p_text or bool(re.search(r"\b92\s*%", p_text)),
                        f"{stage_label}: Voortgangspaspoort missing W2 score/code: {p_text!r}",
                    )
                    self.assertTrue(
                        code_w1 in p_text
                        or code_w2 in p_text
                        or "sanne de vries" in p_text.lower()
                        or bool(_COMPLETION_BADGE_RE.search(p_text)),
                        f"{stage_label}: Voortgangspaspoort missing student/code/completion summary",
                    )

                _verify_portal_state("before-reload")

                # Print passport readiness (early-bound window.print stub + @media print CSS)
                _assert_has_print_css(self, ps.page, "index.html Voortgangspaspoort")
                print_btn = ps.page.locator(DOM_SELECTORS["portal"]["print_passport"]).first
                self.assertTrue(print_btn.is_visible() and print_btn.is_enabled())
                ps.page.evaluate("() => { window.__e2ePrintCalls = 0; }")
                print_btn.click()
                ps.page.wait_for_timeout(120)
                self.assertGreaterEqual(
                    int(ps.page.evaluate("() => window.__e2ePrintCalls || 0")),
                    1,
                    "Clicking [data-print-passport] did not invoke window.print()",
                )

                # Full browser reload survival
                ps.page.reload(wait_until="load")
                ps.page.wait_for_timeout(150)
                _verify_portal_state("after-reload")
                ps.assert_no_runtime_errors()
        finally:
            ctx.close()

    @e2e_meta(tier=3, area="A6", features=("F03", "F07", "F10", "F12", "F13"))
    def test_t3_a6_portal_level_switching_isolates_paspoort_and_launchers(self) -> None:
        server, browser = self._ensure_browser()
        ctx = browser.new_context(viewport=VIEWPORT_DESKTOP, reduced_motion=False)
        try:
            # 1. Complete N1-W1 (score 84) & N4-W4 (score 96); leave N2 and N3 completely untouched
            with open_page(
                ctx,
                server.url(GAME_PATHS[(1, 1)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                r1 = probe_certificate_contract(
                    ps.page,
                    level=1,
                    week=1,
                    score=84,
                    student_name="Daan Bakker",
                    game_title="Week 1 Phishing N1",
                )
                self.assertTrue(r1["unlocked"])
                code_n1_w1 = r1["code"]
                self.assertEqual(code_n1_w1, generate_verify_code(1, 1, 84, "Daan Bakker"))
                _ensure_game_result_saved(
                    self,
                    ps.page,
                    level=1,
                    week=1,
                    score=84,
                    code=code_n1_w1,
                    student_name="Daan Bakker",
                    completed_at="2026-12-02T10:00:00Z",
                    label="n1-w1-phishing",
                )
                ps.assert_no_runtime_errors()

            with open_page(
                ctx,
                server.url(GAME_PATHS[(4, 4)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                r4 = probe_certificate_contract(
                    ps.page,
                    level=4,
                    week=4,
                    score=96,
                    student_name="Fatima el-Mansouri",
                    game_title="Week 4 Ransomware N4",
                )
                self.assertTrue(r4["unlocked"])
                code_n4_w4 = r4["code"]
                self.assertEqual(code_n4_w4, generate_verify_code(4, 4, 96, "Fatima el-Mansouri"))
                _ensure_game_result_saved(
                    self,
                    ps.page,
                    level=4,
                    week=4,
                    score=96,
                    code=code_n4_w4,
                    student_name="Fatima el-Mansouri",
                    completed_at="2026-12-02T11:00:00Z",
                    label="n4-w4-ransomware-netwerk",
                )
                ps.assert_no_runtime_errors()

            # 2. Switch non-sequentially 1 -> 2 -> 4 -> 3 -> 1 on index.html and verify strict isolation
            with open_page(
                ctx,
                server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                paspoort_by_level: dict[int, str] = {}
                p_page = urllib.parse.urlsplit(ps.page.url)

                for lvl in (1, 2, 4, 3, 1):
                    ps.page.locator(sel_level(lvl)).first.click()
                    ps.page.wait_for_timeout(120)
                    ps.page.locator(sel_tab("lessen")).first.click()
                    ps.page.wait_for_timeout(120)

                    # Exact launcher isolation
                    launchers = ps.page.locator(DOM_SELECTORS["portal"]["launch_game"])
                    visible_ids: set[str] = set()
                    for idx in range(launchers.count()):
                        el = launchers.nth(idx)
                        if not el.is_visible():
                            continue
                        lid = (el.get_attribute("data-launch-game") or "").strip()
                        visible_ids.add(lid)
                        href = el.get_attribute("href")
                        if href:
                            m = re.match(r"^n([1-4])-w([1-5])$", lid)
                            self.assertIsNotNone(m, f"Malformed data-launch-game={lid!r}")
                            assert m is not None
                            resolved = urllib.parse.urljoin(ps.page.url, href)
                            p_res = urllib.parse.urlsplit(resolved)
                            self.assertEqual(
                                (p_res.scheme, p_res.netloc),
                                (p_page.scheme, p_page.netloc),
                            )
                            self.assertEqual(
                                p_res.path.lstrip("/"),
                                GAME_PATHS[(int(m.group(1)), int(m.group(2)))],
                            )
                    self.assertEqual(
                        visible_ids,
                        {f"n{lvl}-w{wk}" for wk in WEEKS},
                        f"Level {lvl}: launcher isolation broken, visible={visible_ids}",
                    )

                    # Roadmap card badge isolation
                    cards = {wk: ps.page.locator(sel_week(wk)).first.inner_text() for wk in WEEKS}
                    if lvl == 1:
                        self.assertTrue(
                            code_n1_w1 in cards[1]
                            or bool(re.search(r"\b84\s*%?", cards[1]))
                            or bool(_COMPLETION_BADGE_RE.search(cards[1])),
                            f"N1 Week 1 card missing N1-W1 completion: {cards[1]!r}",
                        )
                        self.assertNotIn(code_n4_w4, cards[4])
                        self.assertIsNone(re.search(r"\b96\s*%", cards[4]))
                    elif lvl == 4:
                        self.assertTrue(
                            code_n4_w4 in cards[4]
                            or bool(re.search(r"\b96\s*%?", cards[4]))
                            or bool(_COMPLETION_BADGE_RE.search(cards[4])),
                            f"N4 Week 4 card missing N4-W4 completion: {cards[4]!r}",
                        )
                        self.assertNotIn(code_n1_w1, cards[1])
                        self.assertIsNone(re.search(r"\b84\s*%", cards[1]))
                    else:
                        for wk in WEEKS:
                            self.assertNotIn(code_n1_w1, cards[wk], f"N1-W1 code leaked into N{lvl} Week {wk} card")
                            self.assertNotIn(code_n4_w4, cards[wk], f"N4-W4 code leaked into N{lvl} Week {wk} card")
                            self.assertIsNone(
                                re.search(r"\b(84|96)\s*%", cards[wk]),
                                f"Other-level score leaked into untouched N{lvl} Week {wk} card: {cards[wk]!r}",
                            )

                    paspoort_by_level[lvl] = _collect_portal_tab_text(ps.page, "paspoort")

                # Voortgangspaspoort isolation assertions
                p1, p2, p3, p4 = (
                    paspoort_by_level[1],
                    paspoort_by_level[2],
                    paspoort_by_level[3],
                    paspoort_by_level[4],
                )
                self.assertTrue(
                    code_n1_w1 in p1 or bool(re.search(r"\b84\s*%", p1)),
                    f"N1 Voortgangspaspoort missing N1-W1 completion: {p1!r}",
                )
                self.assertTrue(
                    code_n4_w4 in p4 or bool(re.search(r"\b96\s*%", p4)),
                    f"N4 Voortgangspaspoort missing N4-W4 completion: {p4!r}",
                )
                self.assertNotEqual(p1, p2, "Switching N1 -> N2 did not update Voortgangspaspoort")
                self.assertNotEqual(p4, p2, "Switching N4 -> N2 did not update Voortgangspaspoort")
                self.assertNotEqual(p1, p4, "N1 and N4 Voortgangspaspoort must differ")
                for untouched_lvl, pt in ((2, p2), (3, p3)):
                    self.assertNotIn(
                        code_n1_w1,
                        pt,
                        f"N1-W1 code leaked into untouched N{untouched_lvl} Voortgangspaspoort",
                    )
                    self.assertNotIn(
                        code_n4_w4,
                        pt,
                        f"N4-W4 code leaked into untouched N{untouched_lvl} Voortgangspaspoort",
                    )
                    self.assertIsNone(
                        re.search(r"\b(84|96)\s*%", pt),
                        f"Cross-level score leaked into untouched N{untouched_lvl} Voortgangspaspoort: {pt!r}",
                    )
                ps.assert_no_runtime_errors()
        finally:
            ctx.close()

    @e2e_meta(tier=3, area="A1", features=("F01", "F02", "F03", "F13", "F14"))
    def test_t3_a1_portal_docent_cross_navigation_palette_keyboard_offline_guard(self) -> None:
        server, browser = self._ensure_browser()
        root = self.root
        self.assertTrue((root / ".nojekyll").is_file(), "Missing root .nojekyll marker (F01)")
        gitignore_path = root / ".gitignore"
        self.assertTrue(gitignore_path.is_file(), "Missing root .gitignore (F01)")
        self.assertTrue(
            _gitignore_ignores_agents(gitignore_path.read_text(encoding="utf-8")),
            ".gitignore must ignore .agents/",
        )
        self.assertTrue((root / "index.html").is_file(), "Missing root index.html")
        self.assertTrue((root / "docent.html").is_file(), "Missing root docent.html")

        ctx = browser.new_context(viewport=VIEWPORT_DESKTOP, reduced_motion=False)
        tracker = _ContextGuardTracker(ctx, allow_file_scheme=False)
        extra_pages: list[Any] = []
        try:
            with open_page(
                ctx,
                server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                assert_html_document_contract(ps.page)
                assert_rocva_palette_present(ps.page)
                assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                _check_keyboard_tab_focus(self, ps.page, max_tabs=12, min_distinct=5, label="index.html")

                # Navigate index.html -> docent.html via visible link
                to_docent = _find_cross_nav_link(ps.page, {"/docent.html"})
                self.assertIsNotNone(to_docent, "index.html missing visible navigation link to docent.html")
                assert to_docent is not None
                if (to_docent.get_attribute("target") or "").strip().lower() == "_blank":
                    with ctx.expect_page(timeout=10000) as p_info:
                        to_docent.click()
                    docent_page = p_info.value
                    docent_page.wait_for_load_state("load", timeout=15000)
                    extra_pages.append(docent_page)
                else:
                    to_docent.click()
                    ps.page.wait_for_load_state("load", timeout=15000)
                    docent_page = ps.page

                self.assertEqual(
                    urllib.parse.urlsplit(docent_page.url).path,
                    "/docent.html",
                    f"Cross-nav link did not reach /docent.html: {docent_page.url!r}",
                )
                assert_html_document_contract(docent_page)
                assert_rocva_palette_present(docent_page)
                assert_no_horizontal_overflow(docent_page, tolerance_px=2)
                _check_keyboard_tab_focus(self, docent_page, max_tabs=12, min_distinct=5, label="docent.html")

                ds = DOM_SELECTORS["docent"]
                for key in ("embed_level", "verify_code_input", "verify_submit"):
                    self.assertTrue(
                        docent_page.locator(ds[key]).first.is_visible(),
                        f"docent.html missing visible {ds[key]}",
                    )
                _expand_main_details(docent_page)
                docent_main = docent_page.locator("main").inner_text()
                for fw_name, pats in EXPECTED_CURRICULUM_FACTS["frameworks"].items():
                    for pat in pats:
                        self.assertRegex(
                            docent_main,
                            re.compile(pat, re.IGNORECASE),
                            f"docent.html missing {fw_name} pattern {pat!r}",
                        )

                # Navigate docent.html -> index.html via visible return link
                to_portal = _find_cross_nav_link(docent_page, {"/", "/index.html"})
                self.assertIsNotNone(to_portal, "docent.html missing visible return link to index.html")
                assert to_portal is not None
                if (to_portal.get_attribute("target") or "").strip().lower() == "_blank":
                    with ctx.expect_page(timeout=10000) as p_info2:
                        to_portal.click()
                    returned_page = p_info2.value
                    returned_page.wait_for_load_state("load", timeout=15000)
                    extra_pages.append(returned_page)
                else:
                    to_portal.click()
                    docent_page.wait_for_load_state("load", timeout=15000)
                    returned_page = docent_page

                self.assertIn(
                    urllib.parse.urlsplit(returned_page.url).path,
                    {"/", "/index.html"},
                    f"Return link from docent.html did not reach index.html: {returned_page.url!r}",
                )
                self.assertTrue(returned_page.locator(sel_level(1)).first.is_visible())
                for wk in WEEKS:
                    self.assertTrue(returned_page.locator(sel_week(wk)).first.is_visible())

                ps.assert_no_runtime_errors()
                tracker.assert_no_runtime_errors()
        finally:
            for ep in extra_pages:
                try:
                    ep.close()
                except Exception:
                    pass
            tracker.cleanup()
            ctx.close()


# =============================================================================
# CLASS 2: TEACHER VERIFICATION & LIVE EMBED GENERATOR SEAMS (2 TESTS)
# =============================================================================


class TestTier3TeacherVerificationEmbedSeam(_PairwiseBrowserMixin, unittest.TestCase):
    """Tier 3: Game cert code <-> docent.html verifier & docent embed generator <-> live iframe."""

    @e2e_meta(tier=3, area="A8", features=("F04", "F07", "F09", "F14"))
    def test_t3_a8_game_certificate_code_verified_end_to_end_in_docent_checker(self) -> None:
        server, browser = self._ensure_browser()

        # 1. Generate live DOM certificate codes across 2 games with accented/Unicode Dutch names
        with open_page(
            browser,
            server.url(GAME_PATHS[(3, 3)]),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as ps:
            r_rene = probe_certificate_contract(
                ps.page,
                level=3,
                week=3,
                score=88,
                student_name="René van 't Hof",
                game_title="Week 3 Fraude & AI N3",
            )
            self.assertTrue(r_rene["unlocked"])
            code_rene = r_rene["code"]
            self.assertEqual(code_rene, generate_verify_code(3, 3, 88, "René van 't Hof"))
            self.assertEqual(code_rene, "ROCVA-N3-W3-88-410B")
            self.assertIn("rené van 't hof", r_rene["panel_text"].lower())
            ps.assert_no_runtime_errors()

        with open_page(
            browser,
            server.url(GAME_PATHS[(4, 1)]),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as ps:
            r_umit = probe_certificate_contract(
                ps.page,
                level=4,
                week=1,
                score=92,
                student_name="Ümit Şahin",
                game_title="Week 1 Phishing N4",
            )
            self.assertTrue(r_umit["unlocked"])
            code_umit = r_umit["code"]
            self.assertEqual(code_umit, generate_verify_code(4, 1, 92, "Ümit Şahin"))
            self.assertEqual(code_umit, "ROCVA-N4-W1-92-4C1B")
            ps.assert_no_runtime_errors()

        # 2. Verify in docent.html: exact, case/whitespace invariant, 2nd Unicode name, wrong name & tampered score
        with open_page(
            browser,
            server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as ps:
            res1, _ = _submit_verify_form(ps.page, code_rene, "René van 't Hof")
            _assert_verifier_valid(self, res1, level=3, week=3, score=88, context="exact René")

            res2, _ = _submit_verify_form(
                ps.page, f"  {code_rene.lower()}  ", "  RENÉ   VAN 'T   HOF\t "
            )
            _assert_verifier_valid(
                self, res2, level=3, week=3, score=88, context="case/whitespace invariant René"
            )

            res3, _ = _submit_verify_form(ps.page, code_umit, "Ümit Şahin")
            _assert_verifier_valid(self, res3, level=4, week=1, score=92, context="exact Ümit Şahin")

            res_wrong_name, nv_wrong = _submit_verify_form(ps.page, code_rene, "Jan Jansen")
            _assert_verifier_rejected(
                self, res_wrong_name, nv_wrong, context="wrong student name anti-sharing"
            )

            tampered_score = code_rene.replace("-88-", "-98-")
            res_tampered, nv_tamp = _submit_verify_form(ps.page, tampered_score, "René van 't Hof")
            _assert_verifier_rejected(
                self, res_tampered, nv_tamp, context="tampered score 88->98 keeping checksum"
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=3, area="A8", features=("F03", "F07", "F09", "F10", "F14"))
    def test_t3_a8_docent_embed_generator_mounts_live_playable_iframe(self) -> None:
        server, browser = self._ensure_browser()
        ds = DOM_SELECTORS["docent"]
        es = DOM_SELECTORS["embed"]
        gs = DOM_SELECTORS["game"]
        samples = ((1, 1), (3, 3), (4, 4))
        prepared: list[tuple[int, int, dict[str, str]]] = []

        # 1. Generate & validate Canvas-allowlisted embed snippets in docent.html
        with open_page(
            browser,
            server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as ps:
            for lvl, wk in samples:
                _set_embed_control(ps.page, ds["embed_level"], lvl)
                _set_embed_control(ps.page, ds["embed_week"], wk)
                snippet = _read_field_or_text(ps.page, ds["embed_code"])
                chk = check_canvas_html_allowlist(
                    snippet, source_name=f"docent-embed-n{lvl}-w{wk}", allow_document_head=False
                )
                self.assertTrue(
                    chk.ok,
                    f"Embed snippet for N{lvl} W{wk} failed Canvas allowlist: {chk.issues}",
                )
                attrs = _extract_iframe_tag_attrs(snippet)
                raw_src = attrs.get("src", "")
                self.assertTrue(
                    raw_src.startswith("https://"),
                    f"Embed src for N{lvl} W{wk} must use https://, got {raw_src!r}",
                )
                parsed = urllib.parse.urlsplit(raw_src)
                expected_rel = GAME_PATHS[(lvl, wk)]
                self.assertTrue(
                    parsed.path.endswith(f"/{expected_rel}"),
                    f"Embed src path {parsed.path!r} does not end with /{expected_rel!r}",
                )
                qs = urllib.parse.parse_qs(parsed.query)
                self.assertEqual(
                    [v.lower() for v in qs.get("embed", [])],
                    ["true"],
                    f"Embed src for N{lvl} W{wk} missing ?embed=true: {raw_src!r}",
                )
                self.assertTrue(
                    bool(attrs.get("title", "").strip()),
                    f"Embed <iframe> for N{lvl} W{wk} missing non-empty accessible title attribute",
                )

                # Rewrite ONLY origin/prefix to local ephemeral server while preserving query & ALL emitted attributes
                local_attrs = dict(attrs)
                local_attrs["src"] = f"{server.base_url}/{expected_rel}" + (
                    f"?{parsed.query}" if parsed.query else ""
                )
                prepared.append((lvl, wk, local_attrs))
            ps.assert_no_runtime_errors()

        # 2. Mount each generated iframe into clean scriptless host page (`games/`) and play inside it
        with open_page(
            browser,
            server.url("games/"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as ps:
            for lvl, wk, local_attrs in prepared:
                frame = _mount_iframe_on_clean_host(
                    self,
                    ps.page,
                    iframe_id=f"docent-embed-n{lvl}-w{wk}",
                    attrs=local_attrs,
                )
                adapter = _FramePageAdapter(frame)
                self.assertEqual(
                    frame.locator(es["embed_root"]).count(),
                    1,
                    f"Mounted N{lvl} W{wk} iframe missing html[data-embed='true']",
                )
                self.assertTrue(
                    bool(frame.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())")),
                    f"Mounted N{lvl} W{wk} iframe reported EmbedMode.isEmbed() === false",
                )
                self.assertEqual(
                    int(frame.locator(gs["game_level"]).first.get_attribute("data-game-level") or "0"),
                    lvl,
                )
                self.assertEqual(
                    int(frame.locator(gs["game_week"]).first.get_attribute("data-game-week") or "0"),
                    wk,
                )
                hidden_els = frame.locator(es["hide_in_embed"])
                self.assertGreaterEqual(hidden_els.count(), 1)
                for idx in range(hidden_els.count()):
                    self.assertFalse(
                        hidden_els.nth(idx).is_visible(),
                        f"Mounted N{lvl} W{wk} iframe left [data-hide-in-embed] #{idx} visible",
                    )
                res = exercise_game_interactions(adapter, week=wk, min_mutations=1, test_reset=True)
                self.assertGreaterEqual(res["mutations"], 1)
                ps.page.evaluate(
                    "(id) => { const el = document.getElementById(id); if (el) el.remove(); }",
                    f"docent-embed-n{lvl}-w{wk}",
                )
            ps.assert_no_runtime_errors()


# =============================================================================
# CLASS 3: CURRICULUM ALIGNMENT SEAMS (PORTAL <-> GAMES & IMSCC WIKI) (2 TESTS)
# =============================================================================


class TestTier3CurriculumAlignmentSeam(_PairwiseBrowserMixin, unittest.TestCase):
    """Tier 3: Portal <-> Games curriculum/incident alignment & IMSCC wiki Canvas compliance."""

    @e2e_meta(tier=3, area="A2", features=("F05", "F07", "F08", "F09", "F10", "F11", "F13"))
    def test_t3_a2_portal_uitleg_incidents_align_with_game_config_and_drawers(self) -> None:
        server, browser = self._ensure_browser()

        # 1. Capture authoritative Portal Uitleg & Echte Gebeurtenissen text
        with open_page(
            browser,
            server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as ps:
            uitleg_text = _collect_portal_tab_text(ps.page, "uitleg")
            incidents_text = _collect_portal_tab_text(ps.page, "gebeurtenissen")

            for key in ("pedagogy_pillars", "basisregels", "meldpunten_13"):
                _, missing = match_curriculum_items(uitleg_text, EXPECTED_CURRICULUM_FACTS[key])
                self.assertEqual(missing, [], f"Portal uitleg missing {key}: {missing}")
            for pat in EXPECTED_CURRICULUM_FACTS["ai_phishing_warning"]["required_patterns"]:
                self.assertRegex(uitleg_text, re.compile(pat, re.IGNORECASE))

            matched_inc, _ = match_curriculum_items(
                incidents_text,
                EXPECTED_CURRICULUM_FACTS["verified_incidents"],
                require_fact=True,
            )
            self.assertGreaterEqual(
                len(matched_inc),
                EXPECTED_CURRICULUM_FACTS["min_verified_incidents_required"],
                f"Portal gebeurtenissen matched only {len(matched_inc)} factual incidents",
            )
            ps.assert_no_runtime_errors()

        norm_portal_incidents = _strip_diacritics(incidents_text)

        # 2. Sample 6 games across all 5 weeks & all 4 levels and verify cross-surface alignment
        sampled = ((1, 1), (2, 2), (3, 3), (4, 4), (4, 5), (1, 5))
        for lvl, wk in sampled:
            rel = GAME_PATHS[(lvl, wk)]
            with open_page(
                browser,
                server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=lvl, expected_week=wk)
                meta = ps.page.evaluate(
                    """() => ({
                        incidentIds: (window.GAME_CONFIG && window.GAME_CONFIG.incidentIds) || null,
                        incidents: (window.ROCVA_CURRICULUM && window.ROCVA_CURRICULUM.incidents) || null,
                    })"""
                )
                inc_ids = meta["incidentIds"]
                catalog = meta["incidents"]
                self.assertIsInstance(inc_ids, list, f"{rel}: GAME_CONFIG.incidentIds must be a list")
                self.assertGreater(len(inc_ids), 0, f"{rel}: GAME_CONFIG.incidentIds is empty")
                self.assertTrue(
                    isinstance(catalog, (list, dict)) and len(catalog) > 0,
                    f"{rel}: window.ROCVA_CURRICULUM.incidents missing or empty",
                )

                # Build lookup map supporting both Array-of-objects and keyed Object map
                catalog_map: dict[str, dict[str, Any]] = {}
                if isinstance(catalog, list):
                    for item in catalog:
                        if isinstance(item, dict) and item.get("id"):
                            catalog_map[str(item["id"]).strip()] = item
                elif isinstance(catalog, dict):
                    for k, v in catalog.items():
                        if isinstance(v, dict):
                            catalog_map[str(k).strip()] = v
                            if v.get("id"):
                                catalog_map[str(v["id"]).strip()] = v

                resolved_tokens: list[str] = []
                for raw_id in inc_ids:
                    self.assertIsInstance(raw_id, str)
                    iid = raw_id.strip()
                    self.assertIn(
                        iid,
                        catalog_map,
                        f"{rel}: dangling GAME_CONFIG.incidentIds entry {iid!r} not in ROCVA_CURRICULUM.incidents",
                    )
                    entry = catalog_map[iid]
                    display = str(
                        entry.get("title")
                        or entry.get("name")
                        or entry.get("org")
                        or entry.get("organization")
                        or entry.get("label")
                        or entry.get("caseName")
                        or iid
                    )
                    norm_disp = _strip_diacritics(display)
                    words = [
                        w
                        for w in re.findall(r"[a-z0-9]{2,}", norm_disp)
                        if w not in _INCIDENT_TITLE_STOPWORDS and not re.fullmatch(r"20\d{2}", w)
                    ]
                    key_tokens = [
                        w
                        for w in words
                        if len(w) >= 4
                        or w in {"um", "ggd", "vdl", "dnc", "tue", "tu/e", "ah", "bol", "knvb", "arup"}
                    ]
                    if "tu/e" in norm_disp or "tue" in words:
                        key_tokens.extend(["tu/e", "eindhoven"])
                    if "um" in words:
                        key_tokens.append("maastricht")
                    key_tokens = list(dict.fromkeys(key_tokens))
                    self.assertTrue(
                        bool(norm_disp and norm_disp in norm_portal_incidents)
                        or any(tok in norm_portal_incidents for tok in key_tokens),
                        f"{rel}: incident {iid!r} ({display!r}, tokens={key_tokens}) missing from Portal gebeurtenissen",
                    )
                    resolved_tokens.extend(key_tokens)

                drawer_text = open_explanation_drawer(ps.page)
                self.assertGreaterEqual(
                    len(drawer_text.strip()),
                    60,
                    f"{rel}: explanation drawer too short ({len(drawer_text.strip())} chars)",
                )
                for myth in _EXTENDED_OUTDATED_PHISHING_MYTHS:
                    self.assertIsNone(
                        re.search(myth, drawer_text, re.IGNORECASE),
                        f"{rel}: outdated phishing myth in drawer matching {myth!r}",
                    )
                for foreign in _EXTENDED_FORBIDDEN_NON_DUTCH_AGENCIES:
                    self.assertIsNone(
                        re.search(foreign, drawer_text, re.IGNORECASE),
                        f"{rel}: forbidden non-Dutch agency in drawer matching {foreign!r}",
                    )
                self.assertEqual(
                    find_victim_blaming_phrases(drawer_text),
                    [],
                    f"{rel}: victim-blaming phrase in explanation drawer",
                )
                full_game_norm = _strip_diacritics(
                    f"{drawer_text}\n{ps.page.locator('body').inner_text()}"
                )
                has_alignment = any(tok in full_game_norm for tok in resolved_tokens) or bool(
                    re.search(
                        r"(herkennen|voorkomen|handelen|melden|basisregel|fraudehelpdesk|politie|helpwanted|phishing|wachtwoord|ransomware|deepfake)",
                        full_game_norm,
                    )
                )
                self.assertTrue(
                    has_alignment,
                    f"{rel}: drawer/game prose lacked incident or Dutch curriculum alignment",
                )
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=3, area="A2", features=("F02", "F05", "F15", "F16"))
    def test_t3_a2_imscc_wiki_pages_canvas_allowlist_dutch_curriculum_non_shaming(self) -> None:
        # Pure-archive test: intentionally does NOT call self._ensure_browser() (zero Chromium launch)
        root = get_project_root()

        def _audit_archive_wiki(archive_rel: str, *, require_full_master: bool) -> None:
            zpath = root / archive_rel
            self.assertTrue(zpath.is_file(), f"Missing Canvas archive: {zpath}")
            report = inspect_imscc(zpath)
            self.assertTrue(
                report.ok,
                f"{archive_rel}: inspect_imscc failed:\n{report.format_errors()}",
            )
            self.assertGreaterEqual(
                len(report.wiki_pages),
                5,
                f"{archive_rel}: expected >= 5 wiki_content/*.html pages, got {len(report.wiki_pages)}",
            )

            all_visible_chunks: list[str] = []
            all_raw_html: list[str] = []
            wiki_paths = sorted(
                str(winfo["path"]) for winfo in report.wiki_pages.values() if winfo.get("path")
            )
            self.assertGreaterEqual(
                len(wiki_paths),
                5,
                f"{archive_rel}: expected >= 5 wiki_content/*.html paths, got {len(wiki_paths)}",
            )
            with zipfile.ZipFile(zpath, "r") as zf:
                for wpath in wiki_paths:
                    raw_html = zf.read(wpath).decode("utf-8")
                    chk = check_canvas_html_allowlist(raw_html, wpath, is_wiki_page=True)
                    self.assertTrue(
                        chk.ok,
                        f"{archive_rel}:{wpath} failed Canvas HTML allowlist: {chk.issues}",
                    )
                    vis_text = _extract_body_visible_text(raw_html)
                    self.assertGreaterEqual(
                        len(vis_text),
                        40,
                        f"{archive_rel}:{wpath} visible body text too short",
                    )
                    for foreign in _EXTENDED_FORBIDDEN_NON_DUTCH_AGENCIES:
                        self.assertIsNone(
                            re.search(foreign, vis_text, re.IGNORECASE),
                            f"{archive_rel}:{wpath} contains non-Dutch agency matching {foreign!r}",
                        )
                    for myth in _EXTENDED_OUTDATED_PHISHING_MYTHS:
                        self.assertIsNone(
                            re.search(myth, vis_text, re.IGNORECASE),
                            f"{archive_rel}:{wpath} contains outdated phishing myth matching {myth!r}",
                        )
                    self.assertEqual(
                        find_victim_blaming_phrases(vis_text),
                        [],
                        f"{archive_rel}:{wpath} contains victim-blaming phrasing",
                    )
                    all_visible_chunks.append(vis_text)
                    all_raw_html.append(raw_html)

            combined_vis = "\n".join(all_visible_chunks)
            combined_raw = "\n".join(all_raw_html)
            _, miss_pillars = match_curriculum_items(
                combined_vis, EXPECTED_CURRICULUM_FACTS["pedagogy_pillars"]
            )
            self.assertEqual(
                miss_pillars,
                [],
                f"{archive_rel}: wiki pages missing 3 pedagogy pillars: {miss_pillars}",
            )

            if require_full_master:
                for key in ("basisregels", "incident_steps", "meldpunten_13"):
                    _, miss = match_curriculum_items(combined_vis, EXPECTED_CURRICULUM_FACTS[key])
                    self.assertEqual(
                        miss,
                        [],
                        f"{archive_rel}: master wiki pages missing {key}: {miss}",
                    )
                for pat in EXPECTED_CURRICULUM_FACTS["ai_phishing_warning"]["required_patterns"]:
                    self.assertRegex(
                        combined_vis,
                        re.compile(pat, re.IGNORECASE),
                        f"{archive_rel}: master wiki pages missing AI phishing warning matching {pat!r}",
                    )
                # ROCvA Westpoort inline palette tokens in Canvas-allowlisted wiki styles
                for token_re, color_label in (
                    (r"(#ed1a3b|rgb\(\s*237\s*,\s*26\s*,\s*59\s*\))", "#ED1A3B ROCvA Red"),
                    (r"(#1b1918|rgb\(\s*27\s*,\s*25\s*,\s*24\s*\))", "#1B1918 Anthracite"),
                    (r"(#f4f5f7|rgb\(\s*244\s*,\s*245\s*,\s*247\s*\))", "#F4F5F7 Surface"),
                ):
                    self.assertRegex(
                        combined_raw,
                        re.compile(token_re, re.IGNORECASE),
                        f"{archive_rel}: master wiki inline CSS missing ROCvA palette color {color_label}",
                    )

        _audit_archive_wiki(IMSCC_FILES[0], require_full_master=True)
        for lvl in LEVELS:
            _audit_archive_wiki(IMSCC_FILES[lvl], require_full_master=False)


# =============================================================================
# CLASS 4: SANDBOXED IFRAME + STORAGE FAULT & IPAD TOUCH SEAMS (2 TESTS)
# =============================================================================


class TestTier3SandboxTouchAccessibilitySeam(_PairwiseBrowserMixin, unittest.TestCase):
    """Tier 3: Sandboxed iframe + Storage SecurityError & iPad touch + reduced-motion navigation."""

    @e2e_meta(tier=3, area="A4", features=("F03", "F04", "F09", "F10"))
    def test_t3_a4_iframe_embed_storage_security_error_soundfx_play_reset_cert(self) -> None:
        server, browser = self._ensure_browser()
        es = DOM_SELECTORS["embed"]
        # Matrix A: ?embed=true + getter SecurityError (W3 N2)
        # Matrix B: NO ?embed=true (proves real window.self !== window.top auto-embed!) + methods SecurityError (W4 N3)
        matrix = (
            (GAME_PATHS[(2, 3)], 2, 3, True, "getter"),
            (GAME_PATHS[(3, 4)], 3, 4, False, "methods"),
        )
        for rel, lvl, wk, use_query, fault_mode in matrix:
            iframe_src = (
                server.url(rel, query={"embed": "true"}) if use_query else server.url(rel)
            )
            with open_page(
                browser,
                server.url("games/"),
                block_external=True,
                stub_storage_error=fault_mode,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                frame = _mount_iframe_on_clean_host(
                    self,
                    ps.page,
                    iframe_id=f"sandbox-n{lvl}-w{wk}-{fault_mode}",
                    attrs={
                        "src": iframe_src,
                        "title": f"Sandboxed N{lvl} W{wk}",
                        "width": "1024",
                        "height": "760",
                    },
                )
                adapter = _FramePageAdapter(frame)

                # Confirm raw localStorage ACTUALLY throws SecurityError inside iframe
                ls_err = frame.evaluate(
                    """() => {
                        try {
                            window.localStorage.setItem('__e2e_probe', '1');
                            window.localStorage.getItem('__e2e_probe');
                            return null;
                        } catch (e) {
                            return (e && e.name) ? String(e.name) : String(e);
                        }
                    }"""
                )
                self.assertEqual(
                    ls_err,
                    "SecurityError",
                    f"{rel} ({fault_mode}): expected SecurityError inside iframe, got {ls_err!r}",
                )

                # Embed chrome hidden
                self.assertEqual(frame.locator(es["embed_root"]).count(), 1)
                self.assertTrue(
                    bool(frame.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())"))
                )
                hidden_els = frame.locator(es["hide_in_embed"])
                self.assertGreaterEqual(hidden_els.count(), 1)
                for idx in range(hidden_els.count()):
                    self.assertFalse(
                        hidden_els.nth(idx).is_visible(),
                        f"{rel} ({fault_mode}): [data-hide-in-embed] #{idx} remained visible in iframe",
                    )

                # SoundFX mute toggle + audio playback + restore under SecurityError
                _assert_mute_toggle_and_ui_sync(
                    self, frame, f"{rel} iframe ({fault_mode})", restore=False
                )
                frame.evaluate(
                    """() => {
                        window.ROCvACyber.SoundFX.init();
                        window.ROCvACyber.SoundFX.play('click');
                        window.ROCvACyber.SoundFX.play('alert');
                    }"""
                )
                _assert_mute_toggle_and_ui_sync(
                    self, frame, f"{rel} iframe restore ({fault_mode})", restore=False
                )

                # Interactive gameplay + Opnieuw reset via FramePageAdapter (safe on <canvas> fallback!)
                res = exercise_game_interactions(adapter, week=wk, min_mutations=1, test_reset=True)
                self.assertGreaterEqual(res["mutations"], 1)

                # Certificate unlock + CSS-class-safe Opnieuw re-hide under SecurityError
                _assert_visible_cert_cleared_by_reset(
                    self,
                    adapter,
                    level=lvl,
                    week=wk,
                    label=f"{rel} iframe ({fault_mode})",
                    student_name="Sanne de Vries",
                )
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=3, area="A7", features=("F02", "F07", "F08", "F09", "F12", "F13"))
    def test_t3_a7_ipad_touch_reduced_motion_portal_to_game_navigation(self) -> None:
        server, browser = self._ensure_browser()
        ctx = browser.new_context(
            viewport=VIEWPORT_IPAD,
            has_touch=True,
            reduced_motion=True,
        )
        tracker = _ContextGuardTracker(ctx, allow_file_scheme=False)
        extra_pages: list[Any] = []
        try:
            with open_page(
                ctx,
                server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_IPAD,
                reduced_motion=True,
            ) as ps:
                _assert_reduced_motion_clean(self, ps.page, "index.html (iPad)")
                assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                assert_min_touch_targets(ps.page, min_px=44)
                assert_no_hover_only_clues(ps.page)

                # Tap uitleg tab and verify ergonomics, then tap back to lessen
                ps.page.locator(sel_tab("uitleg")).first.tap()
                ps.page.wait_for_timeout(120)
                assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                assert_min_touch_targets(ps.page, min_px=44)
                ps.page.locator(sel_tab("lessen")).first.tap()
                ps.page.wait_for_timeout(120)

                for lvl, wk in ((1, 1), (2, 3)):
                    if urllib.parse.urlsplit(ps.page.url).path not in {"/", "/index.html"}:
                        ps.page.goto(server.url("index.html"), wait_until="load")
                        ps.page.wait_for_timeout(100)
                    ps.page.locator(sel_tab("lessen")).first.tap()
                    ps.page.wait_for_timeout(100)
                    ps.page.locator(sel_level(lvl)).first.tap()
                    ps.page.wait_for_timeout(120)

                    # Verify launcher itself meets >=44x44px touch target
                    box = ps.page.locator(sel_launch(lvl, wk)).first.bounding_box()
                    self.assertIsNotNone(box, f"Missing bounding box for {sel_launch(lvl, wk)}")
                    assert box is not None
                    self.assertGreaterEqual(box["width"], 43.5)
                    self.assertGreaterEqual(box["height"], 43.5)

                    target, mode, popup = _launch_game_from_portal(
                        self, ps.page, ctx, lvl, wk, is_touch=True
                    )
                    if popup is not None:
                        extra_pages.append(popup)
                        popup.set_viewport_size(dict(VIEWPORT_IPAD))
                        popup.emulate_media(reduced_motion="reduce")

                    assert_game_shell_contract(target, expected_level=lvl, expected_week=wk)
                    assert_no_horizontal_overflow(target, tolerance_px=2)
                    assert_min_touch_targets(target, min_px=44)
                    assert_no_hover_only_clues(target)
                    _assert_reduced_motion_clean(self, target, f"n{lvl}-w{wk} ({mode}, iPad)")

                    res = exercise_game_interactions(
                        target, week=wk, min_mutations=1, test_reset=True, is_touch=True
                    )
                    self.assertGreaterEqual(res["mutations"], 1)

                    if popup is not None:
                        popup.close()
                        extra_pages.remove(popup)
                    elif mode == "iframe":
                        ps.page.goto(server.url("index.html"), wait_until="load")
                        ps.page.wait_for_timeout(120)

                ps.assert_no_runtime_errors()
                tracker.assert_no_runtime_errors()
        finally:
            for ep in extra_pages:
                try:
                    ep.close()
                except Exception:
                    pass
            tracker.cleanup()
            ctx.close()


# =============================================================================
# CLASS 5: WEEK 5 CERTIFICATE, SVG DOWNLOAD, PRINT & 4-LEVEL SEAMS (2 TESTS)
# =============================================================================


class TestTier3Week5CertificateSeam(_PairwiseBrowserMixin, unittest.TestCase):
    """Tier 3: Week 5 offline SVG download/print/reload & 4-level distinctness in docent.html."""

    @e2e_meta(tier=3, area="A5", features=("F02", "F03", "F04", "F06", "F11"))
    def test_t3_a5_week5_cert_unlock_offline_svg_download_storage_and_print_ready(self) -> None:
        server, browser = self._ensure_browser()
        gs = DOM_SELECTORS["game"]
        ctx = browser.new_context(viewport=VIEWPORT_DESKTOP, reduced_motion=False)
        ctx.add_init_script(_PRINT_STUB_INIT_JS)
        try:
            with open_page(
                ctx,
                server.url(GAME_PATHS[(2, 5)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                # 1. Threshold gate: 79% blocked
                blocked = probe_certificate_contract(
                    ps.page,
                    level=2,
                    week=5,
                    score=79,
                    student_name="Zoë-Chloé O'Brien",
                    klas="MBO-2B",
                    game_title="Week 5 Praktijkexamen N2",
                )
                self.assertFalse(blocked["unlocked"], f"W5 N2 unlocked at 79%: {blocked!r}")
                self.assertEqual(blocked["code"], "")

                # 2. >=80% unlock (85%)
                passed = probe_certificate_contract(
                    ps.page,
                    level=2,
                    week=5,
                    score=85,
                    student_name="Zoë-Chloé O'Brien",
                    klas="MBO-2B",
                    game_title="Week 5 Praktijkexamen N2",
                )
                self.assertTrue(passed["unlocked"])
                self.assertTrue(passed["has_svg_preview"])
                self.assertTrue(passed["print_visible"])
                self.assertTrue(passed["download_visible"])
                code = passed["code"]
                self.assertEqual(code, generate_verify_code(2, 5, 85, "Zoë-Chloé O'Brien"))
                self.assertTrue(verify_completion_code(code, "Zoë-Chloé O'Brien")["valid"])
                self.assertIn("zoë-chloé o'brien", passed["panel_text"].lower())

                # 3. Offline SVG download (handles all 3 compliant patterns + validates well-formed XML & zero CDN)
                _verify_certificate_download(
                    self,
                    ps.page,
                    expected_name="Zoë-Chloé O'Brien",
                    expected_code=code,
                    expected_score=85,
                    ps=ps,
                    label="n2-w5-crisis-examen",
                )

                # 4. @media print CSS + early-bound window.print() stub + print-media visibility
                _assert_has_print_css(self, ps.page, "n2-w5-crisis-examen")
                ps.page.evaluate("() => { window.__e2ePrintCalls = 0; }")
                ps.page.locator(gs["btn_print_cert"]).first.click()
                ps.page.wait_for_timeout(120)
                self.assertGreaterEqual(
                    int(ps.page.evaluate("() => window.__e2ePrintCalls || 0")),
                    1,
                    "Clicking [data-btn-print-cert] did not invoke window.print()",
                )
                ps.page.emulate_media(media="print")
                try:
                    print_check = ps.page.evaluate(
                        """(sel) => {
                            const panel = document.querySelector(sel);
                            if (!panel) return null;
                            const st = getComputedStyle(panel);
                            const r = panel.getBoundingClientRect();
                            return {
                                display: st.display,
                                visibility: st.visibility,
                                width: r.width,
                                height: r.height,
                                text: (panel.innerText || '').trim(),
                            };
                        }""",
                        gs["certificate_panel"],
                    )
                    self.assertIsNotNone(print_check)
                    assert print_check is not None
                    self.assertNotEqual(print_check["display"], "none", "Certificate hidden in @media print")
                    self.assertNotEqual(print_check["visibility"], "hidden", "Certificate invisible in @media print")
                    self.assertGreater(print_check["width"], 100)
                    self.assertGreater(print_check["height"], 100)
                    self.assertIn("zoë-chloé o'brien", print_check["text"].lower())
                    self.assertIn(code, print_check["text"])
                finally:
                    ps.page.emulate_media(media="screen")

                # 5. SafeStorage persistence across full page reload
                _ensure_game_result_saved(
                    self,
                    ps.page,
                    level=2,
                    week=5,
                    score=85,
                    code=code,
                    student_name="Zoë-Chloé O'Brien",
                    completed_at="2026-12-02T13:00:00Z",
                    label="n2-w5-crisis-examen",
                )
                ps.page.reload(wait_until="load")
                ps.page.wait_for_timeout(120)
                raw_after_reload = ps.page.evaluate("(k) => window.localStorage.getItem(k)", STORAGE_KEY)
                self.assertIsNotNone(raw_after_reload)
                assert raw_after_reload is not None
                self.assertIsInstance(json.loads(raw_after_reload), dict)
                self.assertIn(code, raw_after_reload)
                prog_after_reload = ps.page.evaluate("() => window.ROCvACyber.SafeStorage.loadProgress()")
                prog_dump = json.dumps(prog_after_reload, ensure_ascii=False)
                self.assertIn(code, prog_dump)
                self.assertIn("85", prog_dump)
                ps.assert_no_runtime_errors()
        finally:
            ctx.close()

    @e2e_meta(tier=3, area="A5", features=("F04", "F11", "F12", "F14"))
    def test_t3_a5_all_four_levels_week5_certs_distinct_and_verified_in_docent(self) -> None:
        server, browser = self._ensure_browser()
        student = "Fatima El-Amrani"
        score = 90
        codes: dict[int, str] = {}

        # 1. Unlock Week 5 certs across all 4 MBO levels for the exact same student & score
        for lvl in LEVELS:
            with open_page(
                browser,
                server.url(GAME_PATHS[(lvl, 5)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=lvl, expected_week=5)
                res = probe_certificate_contract(
                    ps.page,
                    level=lvl,
                    week=5,
                    score=score,
                    student_name=student,
                    game_title=f"Week 5 Praktijkexamen N{lvl}",
                )
                self.assertTrue(res["unlocked"], f"W5 N{lvl} did not unlock at 90%")
                expected = generate_verify_code(lvl, 5, score, student)
                self.assertEqual(res["code"], expected)
                codes[lvl] = res["code"]
                ps.assert_no_runtime_errors()

        # 2. Strict distinctness: 4 unique codes AND 4 unique 4-hex checksums
        self.assertEqual(len(set(codes.values())), 4, f"Expected 4 distinct codes: {codes}")
        checksums = {c.rsplit("-", 1)[1] for c in codes.values()}
        self.assertEqual(len(checksums), 4, f"Expected 4 distinct checksums across N1..N4: {codes}")

        # 3. Sequential verification + cross-level & cross-week tampering rejection in docent.html
        with open_page(
            browser,
            server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as ps:
            for lvl in LEVELS:
                res_txt, _ = _submit_verify_form(ps.page, codes[lvl], student)
                _assert_verifier_valid(
                    self, res_txt, level=lvl, week=5, score=score, context=f"docent sequential W5 N{lvl}"
                )

            # Cross-level forgery N1 -> N4 and N2 -> N3
            forged_n1_to_n4 = codes[1].replace("-N1-", "-N4-")
            r_f1, nv1 = _submit_verify_form(ps.page, forged_n1_to_n4, student)
            _assert_verifier_rejected(self, r_f1, nv1, context="cross-level forgery N1->N4")

            forged_n2_to_n3 = codes[2].replace("-N2-", "-N3-")
            r_f2, nv2 = _submit_verify_form(ps.page, forged_n2_to_n3, student)
            _assert_verifier_rejected(self, r_f2, nv2, context="cross-level forgery N2->N3")

            # Cross-week forgery W5 -> W1
            forged_w5_to_w1 = codes[4].replace("-W5-", "-W1-")
            r_f3, nv3 = _submit_verify_form(ps.page, forged_w5_to_w1, student)
            _assert_verifier_rejected(self, r_f3, nv3, context="cross-week forgery W5->W1")

            ps.assert_no_runtime_errors()


# =============================================================================
# CLASS 6: CANVAS LMS `.imscc` PACKAGING, EXTRACTION & PARITY SEAMS (3 TESTS)
# =============================================================================


class TestTier3CanvasImsccSeam(_PairwiseBrowserMixin, unittest.TestCase):
    """Tier 3: .imscc extracted offline games, embed/base-url parity & SHA-256 partition."""

    @e2e_meta(tier=3, area="A9", features=("F04", "F06", "F07", "F08", "F09", "F10", "F11", "F15"))
    def test_t3_a9_imscc_extracted_offline_games_playable_reset_and_cert_in_chromium(self) -> None:
        _, browser = self._ensure_browser()
        root = self.root
        samples = (
            (IMSCC_FILES[1], 1, 1),
            (IMSCC_FILES[2], 2, 2),
            (IMSCC_FILES[3], 3, 3),
            (IMSCC_FILES[4], 4, 4),
            (IMSCC_FILES[0], 4, 5),
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            extracted: list[tuple[int, int, Path, str]] = []
            for archive_rel, lvl, wk in samples:
                zpath = root / archive_rel
                self.assertTrue(zpath.is_file(), f"Missing archive: {zpath}")
                game_fname = Path(GAME_PATHS[(lvl, wk)]).name
                member = f"web_resources/games/{game_fname}"
                with zipfile.ZipFile(zpath, "r") as zf:
                    self.assertIn(member, zf.namelist(), f"{archive_rel} missing {member}")
                    html_bytes = zf.read(member)
                out_file = tmp_path / game_fname
                out_file.write_bytes(html_bytes)
                html_text = html_bytes.decode("utf-8")
                assert_zero_external_asset_refs_in_html(
                    html_text, source_name=f"{archive_rel}:{member}", allow_relative_local=False
                )
                extracted.append((lvl, wk, out_file, game_fname))

            # Serve ONLY the isolated extracted HTML files (zero sibling CSS/JS/shared files!)
            with StaticSiteServer(tmp_path) as tmp_server:
                for lvl, wk, _out_file, fname in extracted:
                    with open_page(
                        browser,
                        tmp_server.url(fname),
                        block_external=True,
                        viewport=VIEWPORT_DESKTOP,
                        reduced_motion=False,
                    ) as ps:
                        assert_game_shell_contract(ps.page, expected_level=lvl, expected_week=wk)
                        assert_rocva_palette_present(ps.page)
                        assert_practical_simulation_graphics(ps.page, week=wk, level=lvl)
                        res = exercise_game_interactions(
                            ps.page, week=wk, min_mutations=1, test_reset=True
                        )
                        self.assertGreaterEqual(res["mutations"], 1)
                        cert = probe_certificate_contract(
                            ps.page,
                            level=lvl,
                            week=wk,
                            score=88,
                            student_name="Sanne de Vries",
                            game_title=f"Offline Extracted W{wk} N{lvl}",
                        )
                        self.assertTrue(cert["unlocked"], f"Extracted {fname} cert did not unlock")
                        self.assertEqual(
                            cert["code"], generate_verify_code(lvl, wk, 88, "Sanne de Vries")
                        )
                        self.assertTrue(verify_completion_code(cert["code"], "Sanne de Vries")["valid"])
                        ps.assert_no_runtime_errors()

            # Direct file:// offline Chromebook download playback on extracted n1-w1-phishing.html
            n1_w1_path = extracted[0][2]
            with open_page(
                browser,
                n1_w1_path.resolve().as_uri(),
                block_external=True,
                allow_file_scheme=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=1, expected_week=1)
                res_file = exercise_game_interactions(
                    ps.page, week=1, min_mutations=1, test_reset=True
                )
                self.assertGreaterEqual(res_file["mutations"], 1)
                cert_file = probe_certificate_contract(
                    ps.page,
                    level=1,
                    week=1,
                    score=85,
                    student_name="Daan Bakker",
                    game_title="Offline File W1 N1",
                )
                self.assertTrue(cert_file["unlocked"])
                self.assertEqual(cert_file["code"], generate_verify_code(1, 1, 85, "Daan Bakker"))
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=3, area="A9", features=("F01", "F14", "F15", "F16"))
    def test_t3_a9_imscc_assignment_iframe_urls_match_docent_embed_and_base_url(self) -> None:
        server, browser = self._ensure_browser()
        root = self.root
        self.assertTrue((root / ".nojekyll").is_file(), "Missing root .nojekyll")
        for rel in GAME_PATHS.values():
            self.assertTrue((root / rel).is_file(), f"Missing game file at static root: {rel}")

        # 1. Collect all 20 canonical embed URLs from docent.html
        ds = DOM_SELECTORS["docent"]
        docent_urls: dict[tuple[int, int], tuple[str, str, str, str]] = {}
        docent_bases: set[str] = set()
        with open_page(
            browser,
            server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as ps:
            for lvl in LEVELS:
                _set_embed_control(ps.page, ds["embed_level"], lvl)
                for wk in WEEKS:
                    _set_embed_control(ps.page, ds["embed_week"], wk)
                    snippet = _read_field_or_text(ps.page, ds["embed_code"])
                    chk = check_canvas_html_allowlist(
                        snippet, source_name=f"docent-n{lvl}-w{wk}", allow_document_head=False
                    )
                    self.assertTrue(chk.ok, f"docent.html N{lvl} W{wk} embed failed allowlist: {chk.issues}")
                    self.assertEqual(len(chk.iframe_srcs), 1)
                    src = chk.iframe_srcs[0]
                    canon = _canonical_embed_tuple(src)
                    rel = GAME_PATHS[(lvl, wk)]
                    self.assertEqual(canon[0], "https", f"Expected https embed URL, got {src!r}")
                    self.assertTrue(
                        canon[2].endswith(f"/{rel}"),
                        f"docent embed path {canon[2]!r} does not end with /{rel!r}",
                    )
                    self.assertEqual(canon[3], "true", f"docent embed missing ?embed=true: {src!r}")
                    prefix = canon[2][: -len(f"/{rel}")]
                    docent_bases.add(f"{canon[0]}://{canon[1]}{prefix}")
                    docent_urls[(lvl, wk)] = canon
            ps.assert_no_runtime_errors()

        self.assertEqual(
            len(docent_bases),
            1,
            f"docent.html emitted inconsistent base URLs across 20 games: {docent_bases}",
        )

        # 2. Verify default master .imscc assignment iframe URLs match all 20 docent.html URLs exactly
        master_rep = inspect_imscc(root / IMSCC_FILES[0], expected_games=expected_imscc_games(None))
        self.assertTrue(master_rep.ok, f"Master .imscc failed:\n{master_rep.format_errors()}")
        master_asg_htmls = {
            info["html_path"] for info in master_rep.assignments.values() if info.get("html_path")
        }
        master_iframe_urls = {
            _canonical_embed_tuple(isrc)
            for doc_path, isrc in master_rep.iframe_srcs
            if doc_path in master_asg_htmls
        }
        self.assertEqual(
            master_iframe_urls,
            set(docent_urls.values()),
            "Master .imscc assignment <iframe src> URLs do not match docent.html's 20 embed URLs",
        )

        # 3. Verify each per-level .imscc matches exact 5 docent URLs for that level
        for lvl in LEVELS:
            rep = inspect_imscc(root / IMSCC_FILES[lvl], expected_games=expected_imscc_games(lvl))
            self.assertTrue(rep.ok, f"Level {lvl} .imscc failed:\n{rep.format_errors()}")
            lvl_asg_htmls = {
                info["html_path"] for info in rep.assignments.values() if info.get("html_path")
            }
            lvl_urls = {
                _canonical_embed_tuple(isrc)
                for doc_path, isrc in rep.iframe_srcs
                if doc_path in lvl_asg_htmls
            }
            expected_lvl_urls = {docent_urls[(lvl, wk)] for wk in WEEKS}
            self.assertEqual(
                lvl_urls,
                expected_lvl_urls,
                f"niveau-{lvl}.imscc assignment iframe URLs mismatch docent.html N{lvl} URLs",
            )

        # 4. Rebuild into isolated temp dir with custom --base-url and verify CLI validator + 20 custom URLs
        custom_base = "https://elo-custom.rocva-westpoort.nl/cyber2026"
        build_script = root / "scripts" / "build_imscc.py"
        self.assertTrue(build_script.is_file(), f"Missing {build_script}")
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_out = Path(tmpdir)
            proc = subprocess.run(
                [sys.executable, str(build_script), "--base-url", custom_base, "--out-dir", str(tmp_out)],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"build_imscc.py --base-url failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )
            val_proc = run_validate_imscc_cli(tmp_out, root=root)
            self.assertEqual(
                val_proc.returncode,
                0,
                f"validate_imscc.py rejected custom --base-url build:\nSTDOUT:\n{val_proc.stdout}\nSTDERR:\n{val_proc.stderr}",
            )
            rebuilt_master = tmp_out / Path(IMSCC_FILES[0]).name
            rep_custom = inspect_imscc(rebuilt_master, expected_games=expected_imscc_games(None))
            self.assertTrue(rep_custom.ok, f"Custom master .imscc failed:\n{rep_custom.format_errors()}")
            custom_asg_htmls = {
                info["html_path"] for info in rep_custom.assignments.values() if info.get("html_path")
            }
            custom_urls = {
                _canonical_embed_tuple(isrc)
                for doc_path, isrc in rep_custom.iframe_srcs
                if doc_path in custom_asg_htmls
            }
            expected_custom = {
                _canonical_embed_tuple(f"{custom_base}/{rel}?embed=true")
                for rel in GAME_PATHS.values()
            }
            self.assertEqual(
                custom_urls,
                expected_custom,
                "Custom --base-url rebuilt master .imscc iframe URLs mismatch expected 20 custom URLs",
            )
            for _doc_path, isrc in rep_custom.iframe_srcs:
                self.assertNotIn(
                    "github.io",
                    isrc.lower(),
                    f"Stale github.io URL remained after --base-url override: {isrc!r}",
                )

    @e2e_meta(tier=3, area="A9", features=("F06", "F12", "F15", "F16"))
    def test_t3_a9_master_and_per_level_imscc_sha256_partition_and_validator_parity(self) -> None:
        # Pure-archive test: intentionally does NOT call self._ensure_browser() (zero Chromium launch)
        root = get_project_root()

        # 1. All 20 disk games exist and have 20 pairwise distinct SHA-256 digests
        disk_hashes: dict[str, str] = {}
        for rel in GAME_PATHS.values():
            fpath = root / rel
            self.assertTrue(fpath.is_file(), f"Missing canonical game file: {fpath}")
            disk_hashes[f"web_resources/{rel}"] = hashlib.sha256(fpath.read_bytes()).hexdigest()
        self.assertEqual(
            len(set(disk_hashes.values())),
            20,
            "All 20 built standalone HTML games must have pairwise distinct SHA-256 hashes (no cloned levels)",
        )

        # 2. Master archive inspection + 20/20 byte-for-byte SHA-256 parity with disk
        master_path = root / IMSCC_FILES[0]
        master = inspect_imscc(master_path, expected_games=expected_imscc_games(None))
        self.assertTrue(master.ok, f"Master .imscc failed:\n{master.format_errors()}")
        self.assertTrue(master.has_canvas_export_flag)
        self.assertEqual((master.course_locale or "").lower(), "nl")
        self.assertEqual(len(master.bundled_games), 20)
        self.assertGreaterEqual(len(master.assignments), 20)
        self.assertGreaterEqual(len(master.modules), 5)

        master_hashes: dict[str, str] = {}
        with zipfile.ZipFile(master_path, "r") as zf:
            for gpath in master.bundled_games:
                master_hashes[gpath] = hashlib.sha256(zf.read(gpath)).hexdigest()
        self.assertEqual(
            master_hashes,
            disk_hashes,
            "Master .imscc bundled games drifted out of SHA-256 parity with disk games/",
        )

        # 3. 4 per-level archives: disjoint 5+5+5+5 partition, SHA-256 parity, strict level scoping
        union_games: set[str] = set()
        course_titles: list[str] = [(master.course_title or "").strip()]
        for lvl in LEVELS:
            lvl_path = root / IMSCC_FILES[lvl]
            expected_lvl = expected_imscc_games(lvl)
            rep = inspect_imscc(lvl_path, expected_games=expected_lvl)
            self.assertTrue(rep.ok, f"niveau-{lvl}.imscc failed:\n{rep.format_errors()}")
            self.assertTrue(rep.has_canvas_export_flag)
            self.assertEqual((rep.course_locale or "").lower(), "nl")
            self.assertEqual(len(rep.bundled_games), 5)
            self.assertEqual(set(rep.bundled_games), expected_lvl)
            self.assertTrue(
                union_games.isdisjoint(rep.bundled_games),
                f"niveau-{lvl}.imscc overlaps earlier level games",
            )
            union_games |= set(rep.bundled_games)

            with zipfile.ZipFile(lvl_path, "r") as zf:
                for gpath in rep.bundled_games:
                    h = hashlib.sha256(zf.read(gpath)).hexdigest()
                    self.assertEqual(h, disk_hashes[gpath], f"niveau-{lvl}.imscc:{gpath} != disk SHA-256")
                    self.assertEqual(h, master_hashes[gpath], f"niveau-{lvl}.imscc:{gpath} != master SHA-256")

            self.assertGreaterEqual(len(rep.modules), 5)
            self.assertEqual(
                len(rep.assignments),
                5,
                f"niveau-{lvl}.imscc must contain exactly 5 assignments, found {len(rep.assignments)}",
            )
            for asg_id, ainfo in rep.assignments.items():
                self.assertEqual(
                    ainfo.get("workflow_state"),
                    "published",
                    f"niveau-{lvl}.imscc assignment {asg_id} not published",
                )
                sub_types = {
                    s.strip() for s in str(ainfo.get("submission_types") or "").split(",") if s.strip()
                }
                self.assertTrue(
                    {"online_text_entry", "online_upload"}.issubset(sub_types),
                    f"niveau-{lvl}.imscc assignment {asg_id} submission_types={sub_types!r}",
                )

            game_filebase = [
                resolved for _src, _raw, resolved in rep.filebase_links if resolved.startswith("web_resources/games/")
            ]
            self.assertGreaterEqual(len(game_filebase), 5)
            for resolved in game_filebase:
                self.assertTrue(
                    resolved.startswith(f"web_resources/games/n{lvl}-w"),
                    f"niveau-{lvl}.imscc cross-level filebase leak: {resolved!r}",
                )

            self.assertGreaterEqual(len(rep.iframe_srcs), 5)
            for _src_doc, isrc in rep.iframe_srcs:
                self.assertRegex(
                    urllib.parse.urlsplit(isrc).path,
                    re.compile(rf"/games/n{lvl}-w[1-5]-"),
                    f"niveau-{lvl}.imscc cross-level iframe leak: {isrc!r}",
                )

            ctitle = (rep.course_title or "").strip()
            self.assertRegex(
                ctitle,
                re.compile(rf"(?:niveau|mbo)\s*{lvl}\b", re.IGNORECASE),
                f"niveau-{lvl}.imscc course_title {ctitle!r} does not identify level {lvl}",
            )
            course_titles.append(ctitle)

        self.assertEqual(union_games, set(master.bundled_games), "4 per-level archives do not partition master 20 games")
        self.assertEqual(len(set(course_titles)), 5, f"All 5 archives must have distinct titles: {course_titles}")

        # 4. Automated CLI validator cross-parity on canvas-export/
        val_proc = run_validate_imscc_cli(root / "canvas-export", root=root)
        self.assertEqual(
            val_proc.returncode,
            0,
            f"validate_imscc.py failed on canvas-export/ (rc={val_proc.returncode}):\n"
            f"STDOUT:\n{val_proc.stdout}\nSTDERR:\n{val_proc.stderr}",
        )


if __name__ == "__main__":
    unittest.main()
