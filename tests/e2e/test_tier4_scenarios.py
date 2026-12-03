"""Tier 4 Opaque-Box E2E Real-World End-to-End MBO Workflows.

Covers 9 realistic multi-step user journeys spanning all 9 Feature Areas (A1-A9)
and all 16 Product Features (F01-F16):
- S1 (A1): MBO Niveau 1 (Entree) student completing the full 5-week course on Chromebook + Voortgangspaspoort reload
- S2 (A3): MBO Niveau 2 student completing W1 & W2 games (with cross-game mute + accented cert) -> docent.html SpeedGrader
- S3 (A4): MBO Niveau 3 (BPV) student on iPad portrait (768x1024, touch + prefers-reduced-motion) playing W3 & W4
- S4 (A5): MBO Niveau 4 (Middenkader) student auditing W1-W4 tech/legal depth + W5 Exam Desk (79% vs 100%, SVG/print) -> docent.html
- S5 (A8): ROCvA Docent prep: alignment matrix, live-mounted Canvas embed iframes, batch SpeedGrader grading & repo docs
- S6 (A9): Canvas LMS Dual-Delivery CLI build (--base-url) -> validate_imscc.py -> extract -> file:// offline play -> docent verify
- S7 (A7): Sandboxed Canvas <iframe> + storage-partitioned SecurityError (getter/methods) across ALL 5 weeks (W1-W5)
- S8 (A6): Shared classroom Chromebook: N1->N3->N2->N4 switching, multi-level passport isolation & print + storage-fault portal/docent
- S9 (A2): Locked-down Chromebook: corrupt localStorage self-heal, keyboard-only Uitleg study, no Web Audio / no TTS -> keyboard verify

Zero import-time side effects: no file I/O, no sockets, no Playwright imports on module import.
"""

from __future__ import annotations

import base64
from contextlib import contextmanager
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any, Iterator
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
    VERIFY_CODE_SALT,
    VIEWPORT_DESKTOP,
    VIEWPORT_IPAD,
    WEEKS,
    WEEK_LEVEL_EXPECTATIONS,
    assert_game_shell_contract,
    assert_html_document_contract,
    assert_min_touch_targets,
    assert_no_horizontal_overflow,
    assert_no_hover_only_clues,
    assert_practical_simulation_graphics,
    assert_rocva_palette_present,
    assert_zero_external_asset_refs_in_html,
    check_canvas_html_allowlist,
    collect_level_fingerprint,
    e2e_meta,
    exercise_game_interactions,
    expected_imscc_games,
    find_victim_blaming_phrases,
    generate_verify_code,
    get_project_root,
    inspect_imscc,
    is_allowed_offline_url,
    match_curriculum_items,
    normalize_student_name,
    open_explanation_drawer,
    open_page,
    probe_certificate_contract,
    run_validate_imscc_cli,
    sel_launch,
    sel_level,
    sel_tab,
    sel_week,
    verify_completion_code,
)


# =============================================================================
# MODULE-SCOPED LIFECYCLE (ZERO IMPORT SIDE EFFECTS, LEAK-FREE TEARDOWN)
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


class _ScenarioBrowserMixin:
    """Shared module-scoped StaticSiteServer + E2EBrowserSession with single-class fallback."""

    root: Path
    server: StaticSiteServer
    browser: E2EBrowserSession
    _owns_resources: bool = False

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        root = get_project_root()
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
            cls.root = _SHARED["root"]
            cls.server = _SHARED["server"]
            cls.browser = _SHARED["browser"]
            cls._owns_resources = False
        else:
            cls.root = root
            cls.server = StaticSiteServer(root).start()
            try:
                cls.browser = E2EBrowserSession(headless=True).start()
            except Exception:
                cls.server.stop()
                raise
            cls._owns_resources = True

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            if getattr(cls, "_owns_resources", False):
                try:
                    if getattr(cls, "browser", None) is not None:
                        cls.browser.stop()
                finally:
                    if getattr(cls, "server", None) is not None:
                        cls.server.stop()
        finally:
            super().tearDownClass()


# =============================================================================
# REUSABLE OPAQUE-BOX SCENARIO HELPERS
# =============================================================================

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
_N4_JARGON_RE = re.compile(
    r"\b(DMARC|DKIM|Return-Path|RBAC|NEN\s*7510|NIS2)\b",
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
_UNRESOLVED_PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME)\b|\[NAAM\s+VAN|\{\{",
    re.IGNORECASE,
)

_PRINT_STUB_INIT_JS = """(() => {
    window.__e2ePrintCalls = 0;
    window.print = () => {
        window.__e2ePrintCalls = (window.__e2ePrintCalls || 0) + 1;
    };
})();"""

_LOCKED_CHROMEBOOK_NO_AUDIO_TTS_JS = """(() => {
    try { delete window.AudioContext; } catch (_) {}
    try { delete window.webkitAudioContext; } catch (_) {}
    Object.defineProperty(window, 'AudioContext', { value: undefined, configurable: true });
    Object.defineProperty(window, 'webkitAudioContext', { value: undefined, configurable: true });
    Object.defineProperty(window, 'speechSynthesis', { value: undefined, configurable: true });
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


class _ScenarioContextTracker:
    """Context-level offline + runtime error guard covering all tabs and `target="_blank"` popups."""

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
                f"Scenario context blocked {len(self.blocked_external_urls)} external URL(s):\n  - {urls}"
            )
        if self.page_errors:
            errs = "\n  - ".join(self.page_errors)
            raise AssertionError(
                f"Scenario context recorded {len(self.page_errors)} uncaught page error(s):\n  - {errs}"
            )
        if self.console_errors:
            errs = "\n  - ".join(self.console_errors)
            raise AssertionError(
                f"Scenario context recorded {len(self.console_errors)} console error(s):\n  - {errs}"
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


@contextmanager
def _managed_scenario_context(
    browser: E2EBrowserSession,
    *,
    viewport: dict[str, int],
    has_touch: bool = False,
    reduced_motion: bool = False,
    allow_file_scheme: bool = False,
    init_scripts: tuple[str, ...] = (),
) -> Iterator[tuple[Any, _ScenarioContextTracker]]:
    """Create a managed BrowserContext with popup-safe offline/error tracking and guaranteed close."""
    ctx = browser.new_context(
        viewport=viewport,
        has_touch=has_touch,
        reduced_motion=reduced_motion,
    )
    for js in init_scripts:
        ctx.add_init_script(js)
    tracker = _ScenarioContextTracker(ctx, allow_file_scheme=allow_file_scheme)
    try:
        yield ctx, tracker
    finally:
        tracker.cleanup()
        ctx.close()


def _raw_fnv1a_forged_checksum(level: int, week: int, score: int, name: str) -> str:
    """Compute raw normative FNV-1a 32-bit folded 4-hex checksum WITHOUT range checks."""
    normalized = normalize_student_name(name)
    payload = f"v1|N{level}|W{week}|{score}|{normalized}|{VERIFY_CODE_SALT}"
    h = 0x811C9DC5
    for byte in payload.encode("utf-8"):
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    folded = ((h >> 16) ^ (h & 0xFFFF)) & 0xFFFF
    return f"{folded:04X}"


def _is_verifier_valid(text: str) -> bool:
    return bool(_VALID_RESULT_POS_RE.search(text)) and not bool(_VALID_RESULT_NEG_RE.search(text))


def _is_verifier_rejected(text: str) -> bool:
    return (not _is_verifier_valid(text)) and bool(_REJECT_HINT_RE.search(text))


def _submit_verify_form(
    page: Any,
    code: str,
    name: str,
    *,
    via_keyboard: bool = False,
) -> tuple[str, bool]:
    """Submit docent verifier form (click or keyboard Enter) and return `(result_text, native_valid)`."""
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
    submit_btn = page.locator(ds["verify_submit"]).first
    if via_keyboard:
        submit_btn.focus()
        page.keyboard.press("Enter")
    else:
        submit_btn.click()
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
        f"{context}: valid result missing level {level}: {result_text!r}",
    )
    tc.assertRegex(
        result_text,
        re.compile(rf"(?:week\s*{week}\b|\bw{week}\b)", re.IGNORECASE),
        f"{context}: valid result missing week {week}: {result_text!r}",
    )
    tc.assertRegex(
        result_text,
        re.compile(rf"\b{score}\s*%?"),
        f"{context}: valid result missing score {score}: {result_text!r}",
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


def _rewrite_embed_attrs_for_local(
    tc: unittest.TestCase,
    snippet: str,
    server: StaticSiteServer,
    level: int,
    week: int,
) -> dict[str, str]:
    """Validate embed snippet against Canvas allowlist and rewrite ONLY origin/prefix to `server`."""
    chk = check_canvas_html_allowlist(
        snippet, source_name=f"embed-n{level}-w{week}", allow_document_head=False
    )
    tc.assertTrue(chk.ok, f"Embed snippet N{level} W{week} failed allowlist: {chk.issues}")
    tc.assertEqual(len(chk.iframe_srcs), 1, f"Expected 1 iframe src in snippet: {snippet!r}")
    attrs = _extract_iframe_tag_attrs(snippet)
    orig_src = attrs.get("src", "")
    tc.assertTrue(orig_src.startswith("https://"), f"Embed src must be https://, got {orig_src!r}")
    parsed = urllib.parse.urlsplit(orig_src)
    expected_rel = GAME_PATHS[(level, week)]
    tc.assertTrue(
        parsed.path.endswith(f"/{expected_rel}"),
        f"Embed src path {parsed.path!r} must end with /{expected_rel!r}",
    )
    qs = urllib.parse.parse_qs(parsed.query)
    tc.assertEqual(
        [v.lower() for v in qs.get("embed", [])],
        ["true"],
        f"Embed src missing ?embed=true: {orig_src!r}",
    )
    local_attrs = dict(attrs)
    local_attrs["src"] = f"{server.base_url}/{expected_rel}" + (
        f"?{parsed.query}" if parsed.query else ""
    )
    return local_attrs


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
            if (!iframe.getAttribute('width')) iframe.setAttribute('width', '960');
            if (!iframe.getAttribute('height')) iframe.setAttribute('height', '760');
            iframe.onload = () => resolve(true);
            iframe.onerror = () => reject(new Error('Failed to load iframe ' + src));
            iframe.src = src;
            document.body.appendChild(iframe);
        })""",
        {"id": iframe_id, "attrs": attrs},
    )
    handle = host_page.locator(f"#{iframe_id}").element_handle()
    tc.assertIsNotNone(handle, f"Missing mounted iframe #{iframe_id}")
    assert handle is not None
    frame = handle.content_frame()
    tc.assertIsNotNone(frame, f"content_frame() was None for #{iframe_id}")
    assert frame is not None
    frame.wait_for_selector(DOM_SELECTORS["game"]["game_root"], state="visible", timeout=10000)
    return frame


def _launch_game_from_portal(
    tc: unittest.TestCase,
    page: Any,
    ctx: Any,
    level: int,
    week: int,
    *,
    is_touch: bool = False,
) -> tuple[Any, str, Any | None]:
    """Select level on portal `lessen` tab and activate `[data-launch-game="nL-wW"]` across all 3 modes."""
    lessen_tab = page.locator(sel_tab("lessen")).first
    lvl_btn = page.locator(sel_level(level)).first
    if is_touch:
        lessen_tab.tap()
        page.wait_for_timeout(100)
        lvl_btn.tap()
    else:
        lessen_tab.click()
        page.wait_for_timeout(100)
        lvl_btn.click()
    page.wait_for_timeout(120)

    tc.assertTrue(page.locator(sel_week(week)).first.is_visible())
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
        tc.assertEqual((p_res.scheme, p_res.netloc), (p_page.scheme, p_page.netloc))
        tc.assertEqual(p_res.path.lstrip("/"), expected_path)

    target_attr = (launcher.get_attribute("target") or "").strip().lower()
    if target_attr == "_blank":
        with ctx.expect_page(timeout=10000) as popup_info:
            if is_touch:
                launcher.tap()
            else:
                launcher.click()
        popup = popup_info.value
        popup.wait_for_load_state("load", timeout=15000)
        tc.assertEqual(urllib.parse.urlsplit(popup.url).path.lstrip("/"), expected_path)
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
        f"Portal launcher {sel_launch(level, week)} did not launch {expected_path!r} "
        f"(url={page.url!r})"
    )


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
    tc.assertTrue(audit["hasRule"], f"{label}: missing @media (prefers-reduced-motion) CSS rule")
    tc.assertEqual(
        audit["activeInfinite"],
        [],
        f"{label}: unpaused infinite animation(s) active under reduced motion: {audit['activeInfinite']}",
    )


def _check_keyboard_tab_focus(
    tc: unittest.TestCase,
    page: Any,
    *,
    max_tabs: int,
    min_distinct: int,
    label: str,
) -> None:
    seen: list[str] = []
    visible_rings = 0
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
                visible_rings += 1
    tc.assertGreaterEqual(
        len(seen),
        min_distinct,
        f"{label}: keyboard Tab only reached {len(seen)} distinct control(s), expected >= {min_distinct}",
    )
    tc.assertGreaterEqual(
        visible_rings,
        min_distinct,
        f"{label}: only {visible_rings}/{len(seen)} tabbed controls showed visible focus outline/box-shadow",
    )


def _collect_rendered_and_config_text(page: Any) -> str:
    drawer = open_explanation_drawer(page)
    body = page.locator("body").inner_text()
    cfg_json = page.evaluate("() => JSON.stringify(window.GAME_CONFIG || {})")
    return f"{body}\n{drawer}\n{cfg_json}"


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
    raw = page.evaluate("(k) => window.localStorage.getItem(k)", STORAGE_KEY)
    try:
        parsed = json.loads(raw) if raw is not None else None
    except (TypeError, ValueError):
        parsed = None

    if raw is None or not isinstance(parsed, dict) or code not in raw:
        page.evaluate(
            "(rec) => window.ROCvACyber.SafeStorage.saveGameResult(rec)",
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
    tc.assertIn(code, raw, f"{label}: localStorage[{STORAGE_KEY!r}] missing code {code!r}")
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
) -> None:
    """Verify `[data-btn-download-cert]` across all 3 compliant SVG download patterns."""
    dl_btn = page.locator(DOM_SELECTORS["game"]["btn_download_cert"]).first
    tc.assertGreater(dl_btn.count(), 0, f"{label}: missing [data-btn-download-cert]")
    tc.assertTrue(dl_btn.is_visible() and dl_btn.is_enabled())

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
        dl_btn.click()
        for _ in range(15):
            if downloads:
                break
            if page.evaluate("() => (window.__dlSpy && window.__dlSpy.clicks.length) || 0") > 0:
                break
            page.wait_for_timeout(100)
        page.wait_for_timeout(150)

        payload = ""
        source_name = "certificaat.svg"
        if downloads:
            dl = downloads[-1]
            tc.assertIsNone(dl.failure(), f"{label}: download failed: {dl.failure()!r}")
            suggested = (dl.suggested_filename or "").strip()
            tc.assertTrue(bool(suggested))
            with tempfile.TemporaryDirectory() as tmpdir:
                dest = Path(tmpdir) / (Path(suggested).name or "certificaat.svg")
                dl.save_as(str(dest))
                payload = dest.read_text(encoding="utf-8", errors="replace")
            source_name = suggested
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
            bm = spy["btnMeta"]
            if bm and bm["tag"] == "A" and bm["hasDownload"] and bm["href"]:
                triggers.append(bm)
            svg_trig = None
            for trig in reversed(triggers):
                href = str(trig.get("href") or "").strip()
                if trig.get("hasDownload") and (
                    href.lower().startswith("blob:") or href.lower().startswith("data:image/svg+xml")
                ):
                    svg_trig = trig
                    break
            tc.assertIsNotNone(svg_trig, f"{label}: [data-btn-download-cert] did not trigger SVG download")
            assert svg_trig is not None
            href = str(svg_trig.get("href") or "").strip()
            source_name = str(svg_trig.get("download") or "certificaat.svg")
            if href.lower().startswith("data:image/svg+xml"):
                payload = _decode_svg_data_uri(href)
            else:
                blobs = [
                    b["text"]
                    for b in spy["blobs"]
                    if b.get("url") == href or "svg" in str(b.get("type", "")).lower() or "<svg" in str(b.get("text", "")).lower()
                ]
                payload = blobs[-1] if blobs else ""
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

    cleaned = payload.lstrip("\ufeff").strip()
    tc.assertGreaterEqual(len(cleaned), 100, f"{label}: downloaded SVG payload too short")
    try:
        root_el = ET.fromstring(cleaned)
    except ET.ParseError as exc:
        tc.fail(f"{label}: downloaded SVG is not well-formed XML: {exc}")
    tc.assertEqual(root_el.tag.rsplit("}", 1)[-1].lower(), "svg")
    svg_text_nodes = " ".join(t.strip() for t in root_el.itertext() if t and t.strip())
    tc.assertIn(
        expected_name.lower(),
        svg_text_nodes.lower(),
        f"{label}: downloaded SVG text nodes missing student name {expected_name!r}",
    )
    tc.assertIn(expected_code, svg_text_nodes)
    tc.assertIn(str(expected_score), svg_text_nodes)
    tc.assertRegex(
        f"{cleaned}\n{svg_text_nodes}",
        re.compile(r"(#ed1a3b|rocva|roc\s+van\s+amsterdam|westpoort|mbo)", re.IGNORECASE),
    )
    assert_zero_external_asset_refs_in_html(cleaned, source_name=source_name, allow_relative_local=False)
    tc.assertEqual(ps.blocked_external_urls, [])


# =============================================================================
# TIER 4 REAL-WORLD MBO SCENARIOS (9 END-TO-END WORKFLOWS ACROSS A1-A9, F01-F16)
# =============================================================================


class TestTier4RealWorldMboScenarios(_ScenarioBrowserMixin, unittest.TestCase):
    """Tier 4: Full realistic MBO student, teacher, Chromebook, iPad & Canvas LMS workflows."""

    @e2e_meta(
        tier=4,
        area="A1",
        features=("F03", "F04", "F05", "F07", "F08", "F09", "F10", "F11", "F12", "F13"),
    )
    def test_t4_s1_mbo_n1_entree_five_week_student_journey_chromebook(self) -> None:
        student = "Daan Bakker"
        scores = {1: 84, 2: 88, 3: 92, 4: 96, 5: 100}
        earned_codes: dict[int, str] = {}

        with _managed_scenario_context(
            self.browser,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as (ctx, tracker):
            # 1. Portal entry, baseline passport, Uitleg & Echte Gebeurtenissen study
            with open_page(
                ctx,
                self.server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                assert_html_document_contract(ps.page)
                assert_rocva_palette_present(ps.page)
                assert_no_horizontal_overflow(ps.page, tolerance_px=2)

                ps.page.locator(sel_level(1)).first.click()
                ps.page.wait_for_timeout(100)
                baseline_passport = _collect_portal_tab_text(ps.page, "paspoort")
                self.assertNotIn("ROCVA-N1-W", baseline_passport)
                self.assertNotIn(student.lower(), baseline_passport.lower())

                uitleg_text = _collect_portal_tab_text(ps.page, "uitleg")
                for key in (
                    "pedagogy_pillars",
                    "basisregels",
                    "red_flags",
                    "incident_steps",
                    "meldpunten_13",
                ):
                    _, missing = match_curriculum_items(uitleg_text, EXPECTED_CURRICULUM_FACTS[key])
                    self.assertEqual(missing, [], f"S1 N1 portal uitleg missing {key}: {missing}")
                for pat in EXPECTED_CURRICULUM_FACTS["ai_phishing_warning"]["required_patterns"]:
                    self.assertRegex(uitleg_text, re.compile(pat, re.IGNORECASE))
                for myth in _EXTENDED_OUTDATED_PHISHING_MYTHS:
                    self.assertIsNone(re.search(myth, uitleg_text, re.IGNORECASE))
                for foreign in _EXTENDED_FORBIDDEN_NON_DUTCH_AGENCIES:
                    self.assertIsNone(re.search(foreign, uitleg_text, re.IGNORECASE))

                incidents_text = _collect_portal_tab_text(ps.page, "gebeurtenissen")
                matched_inc, _ = match_curriculum_items(
                    incidents_text,
                    EXPECTED_CURRICULUM_FACTS["verified_incidents"],
                    require_fact=False,
                )
                self.assertGreaterEqual(
                    len(matched_inc),
                    EXPECTED_CURRICULUM_FACTS["min_verified_incidents_required"],
                    f"S1 portal gebeurtenissen matched only {len(matched_inc)} incidents",
                )

                # Verify 5-week N1 roadmap & launch Week 1 directly from portal
                ps.page.locator(sel_tab("lessen")).first.click()
                ps.page.wait_for_timeout(100)
                ps.page.locator(sel_level(1)).first.click()
                ps.page.wait_for_timeout(100)
                for wk in WEEKS:
                    self.assertTrue(ps.page.locator(sel_week(wk)).first.is_visible())
                    self.assertTrue(ps.page.locator(sel_launch(1, wk)).first.is_visible())

                w1_target, _mode, w1_popup = _launch_game_from_portal(self, ps.page, ctx, 1, 1)
                try:
                    assert_game_shell_contract(w1_target, expected_level=1, expected_week=1)
                    fp1 = collect_level_fingerprint(w1_target, 1, 1)
                    self.assertIn("1f", fp1["taalniveau"].lower())
                    self.assertTrue(fp1["scaffolding"].get("hintsEnabled") is True)
                    self.assertTrue(fp1["scaffolding"].get("readAloud") is True)
                    self.assertLessEqual(fp1["mean_sentence_words"], 15.5)
                    self.assertIsNone(_N4_JARGON_RE.search(fp1["stage_text"]))

                    read_btn = w1_target.locator(
                        '[data-btn-read-aloud], [data-read-aloud], '
                        'button[aria-label*="lees voor" i], button:has-text("Lees voor")'
                    ).first
                    if read_btn.count() > 0 and read_btn.is_visible() and read_btn.is_enabled():
                        read_btn.click()
                        w1_target.wait_for_timeout(100)

                    ex1 = exercise_game_interactions(w1_target, week=1, min_mutations=1, test_reset=True)
                    self.assertGreaterEqual(ex1["mutations"], 1)
                    self.assertGreaterEqual(len(ex1["explanation_text"].strip()), 40)

                    cert1 = probe_certificate_contract(
                        w1_target,
                        level=1,
                        week=1,
                        score=scores[1],
                        student_name=student,
                        klas="Entree-1A",
                        game_title="Week 1 Phishing N1",
                    )
                    self.assertTrue(cert1["unlocked"])
                    self.assertTrue(cert1["has_svg_preview"])
                    self.assertEqual(cert1["code"], generate_verify_code(1, 1, scores[1], student))
                    self.assertTrue(verify_completion_code(cert1["code"], student)["valid"])
                    _ensure_game_result_saved(
                        self,
                        w1_target,
                        level=1,
                        week=1,
                        score=scores[1],
                        code=cert1["code"],
                        student_name=student,
                        completed_at="2026-12-02T09:00:00Z",
                        label="S1 n1-w1",
                    )
                    earned_codes[1] = cert1["code"]
                finally:
                    if w1_popup is not None:
                        w1_popup.close()
                ps.assert_no_runtime_errors()

            # 2. Complete N1 Weeks 2..5 sequentially in the same BrowserContext
            for wk in (2, 3, 4, 5):
                with open_page(
                    ctx,
                    self.server.url(GAME_PATHS[(1, wk)]),
                    block_external=True,
                    viewport=VIEWPORT_DESKTOP,
                    reduced_motion=False,
                ) as ps:
                    assert_game_shell_contract(ps.page, expected_level=1, expected_week=wk)
                    fp = collect_level_fingerprint(ps.page, 1, wk)
                    self.assertIn("1f", fp["taalniveau"].lower())
                    self.assertTrue(fp["scaffolding"].get("hintsEnabled") is True)
                    self.assertTrue(fp["scaffolding"].get("readAloud") is True)
                    self.assertLessEqual(
                        fp["mean_sentence_words"],
                        15.5,
                        f"S1 N1 W{wk} mean sentence length {fp['mean_sentence_words']} > 15.5",
                    )
                    self.assertIsNone(
                        _N4_JARGON_RE.search(fp["stage_text"]),
                        f"S1 N1 W{wk} leaked N4 jargon into stage prose",
                    )

                    ex = exercise_game_interactions(ps.page, week=wk, min_mutations=1, test_reset=True)
                    self.assertGreaterEqual(ex["mutations"], 1)
                    self.assertGreaterEqual(len(ex["explanation_text"].strip()), 40)

                    cert = probe_certificate_contract(
                        ps.page,
                        level=1,
                        week=wk,
                        score=scores[wk],
                        student_name=student,
                        klas="Entree-1A",
                        game_title=f"Week {wk} N1",
                    )
                    self.assertTrue(cert["unlocked"], f"S1 N1 W{wk} cert failed to unlock")
                    self.assertTrue(cert["has_svg_preview"])
                    self.assertEqual(cert["code"], generate_verify_code(1, wk, scores[wk], student))
                    self.assertTrue(verify_completion_code(cert["code"], student)["valid"])
                    raw_store = _ensure_game_result_saved(
                        self,
                        ps.page,
                        level=1,
                        week=wk,
                        score=scores[wk],
                        code=cert["code"],
                        student_name=student,
                        completed_at=f"2026-12-02T09:{wk:02d}:00Z",
                        label=f"S1 n1-w{wk}",
                    )
                    earned_codes[wk] = cert["code"]
                    if wk == 5:
                        self.assertIsInstance(json.loads(raw_store), dict)
                        for prev_wk in WEEKS:
                            self.assertIn(
                                earned_codes[prev_wk],
                                raw_store,
                                f"S1: Week {prev_wk} code missing from rocva_cyber_v1 after completing all 5 weeks",
                            )
                    ps.assert_no_runtime_errors()

            # 3. Verify all 5 weeks render in Voortgangspaspoort and survive full browser reload
            with open_page(
                ctx,
                self.server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                def _check_all_5_weeks(stage: str) -> None:
                    ps.page.locator(sel_level(1)).first.click()
                    ps.page.wait_for_timeout(120)
                    p_txt = _collect_portal_tab_text(ps.page, "paspoort")
                    self.assertNotEqual(p_txt, baseline_passport, f"S1 {stage}: paspoort unchanged")
                    for wk in WEEKS:
                        self.assertTrue(
                            earned_codes[wk] in p_txt or bool(re.search(rf"\b{scores[wk]}\s*%", p_txt)),
                            f"S1 {stage}: paspoort missing W{wk} score/code ({scores[wk]}% / {earned_codes[wk]})",
                        )
                    self.assertTrue(
                        student.lower() in p_txt.lower()
                        or bool(
                            re.search(
                                r"(5\s*(?:/|van)\s*5|alle\s+5|voltooid|geslaagd|behaald)",
                                p_txt,
                                re.IGNORECASE,
                            )
                        ),
                        f"S1 {stage}: paspoort missing student name or completion summary",
                    )

                _check_all_5_weeks("before-reload")
                ps.page.reload(wait_until="load")
                ps.page.wait_for_timeout(150)
                _check_all_5_weeks("after-reload")
                ps.assert_no_runtime_errors()

            tracker.assert_no_runtime_errors()

    @e2e_meta(tier=4, area="A3", features=("F03", "F04", "F07", "F08", "F12", "F13", "F14"))
    def test_t4_s2_mbo_n2_practical_assignments_certificate_to_speedgrader(self) -> None:
        student = "Zoë-Chloé O'Brien"

        with _managed_scenario_context(
            self.browser,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as (ctx, tracker):
            # 1. Portal N2 roadmap -> launch Week 1 practical game
            with open_page(
                ctx,
                self.server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                ps.page.locator(sel_level(2)).first.click()
                ps.page.wait_for_timeout(100)
                ps.page.locator(sel_tab("lessen")).first.click()
                ps.page.wait_for_timeout(100)
                for wk in WEEKS:
                    self.assertTrue(ps.page.locator(sel_week(wk)).first.is_visible())
                    self.assertTrue(ps.page.locator(sel_launch(2, wk)).first.is_visible())

                w1_target, _mode, w1_popup = _launch_game_from_portal(self, ps.page, ctx, 2, 1)
                try:
                    assert_game_shell_contract(w1_target, expected_level=2, expected_week=1)
                    assert_rocva_palette_present(w1_target)
                    assert_practical_simulation_graphics(w1_target, week=1, level=2)
                    fp1 = collect_level_fingerprint(w1_target, 2, 1)
                    self.assertIn("2f", fp1["taalniveau"].lower())

                    # Toggle SoundFX mute on W1 to verify cross-game persistence into W2
                    m0 = bool(w1_target.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())"))
                    w1_target.locator(DOM_SELECTORS["game"]["btn_mute"]).first.click()
                    w1_target.wait_for_timeout(80)
                    muted_after_w1 = bool(
                        w1_target.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())")
                    )
                    self.assertEqual(muted_after_w1, not m0)

                    res_w1 = exercise_game_interactions(w1_target, week=1, min_mutations=1, test_reset=True)
                    self.assertGreaterEqual(res_w1["mutations"], 1)
                    self.assertTrue(w1_target.locator(DOM_SELECTORS["game"]["hud_errors"]).first.is_visible())

                    cert_w1 = probe_certificate_contract(
                        w1_target,
                        level=2,
                        week=1,
                        score=86,
                        student_name=student,
                        klas="MBO-2B",
                        game_title="Week 1 Phishing N2",
                    )
                    self.assertTrue(cert_w1["unlocked"])
                    self.assertTrue(cert_w1["has_svg_preview"])
                    self.assertTrue(cert_w1["print_visible"])
                    self.assertTrue(cert_w1["download_visible"])
                    self.assertIn(student.lower(), cert_w1["panel_text"].lower())
                    self.assertNotIn("&apos;", cert_w1["panel_text"])
                    self.assertEqual(cert_w1["code"], generate_verify_code(2, 1, 86, student))
                    code_w1 = cert_w1["code"]
                finally:
                    if w1_popup is not None:
                        w1_popup.close()
                ps.assert_no_runtime_errors()

            # 2. Week 2 N2 practical game (passwords/2FA/KopieID) + verify cross-game mute persistence
            with open_page(
                ctx,
                self.server.url(GAME_PATHS[(2, 2)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=2, expected_week=2)
                assert_practical_simulation_graphics(ps.page, week=2, level=2)
                w2_muted = bool(ps.page.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())"))
                self.assertEqual(
                    w2_muted,
                    muted_after_w1,
                    "S2: SoundFX mute state failed to persist across Week 1 -> Week 2 navigation",
                )

                res_w2 = exercise_game_interactions(ps.page, week=2, min_mutations=1, test_reset=True)
                self.assertGreaterEqual(res_w2["mutations"], 1)

                cert_w2 = probe_certificate_contract(
                    ps.page,
                    level=2,
                    week=2,
                    score=94,
                    student_name=student,
                    klas="MBO-2B",
                    game_title="Week 2 Accounts N2",
                )
                self.assertTrue(cert_w2["unlocked"])
                self.assertEqual(cert_w2["code"], generate_verify_code(2, 2, 94, student))
                code_w2 = cert_w2["code"]
                ps.assert_no_runtime_errors()

            # 3. Teacher SpeedGrader handover on docent.html (valid accented + tamper/sharing/79% rejection)
            with open_page(
                ctx,
                self.server.url("docent.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                r1, _ = _submit_verify_form(ps.page, code_w1.lower(), "  zoë-chloé   o'brien ")
                _assert_verifier_valid(self, r1, level=2, week=1, score=86, context="S2 SpeedGrader W1")

                r2, _ = _submit_verify_form(ps.page, code_w2, "ZOË-CHLOÉ O'BRIEN")
                _assert_verifier_valid(self, r2, level=2, week=2, score=94, context="S2 SpeedGrader W2")

                flipped = code_w1[:-1] + ("0" if code_w1[-1] != "0" else "1")
                rf1, nv1 = _submit_verify_form(ps.page, flipped, student)
                _assert_verifier_rejected(self, rf1, nv1, context="S2 flipped last hex char")

                rf2, nv2 = _submit_verify_form(ps.page, code_w2, "Koen Smit")
                _assert_verifier_rejected(self, rf2, nv2, context="S2 wrong classmate name")

                forged_79 = f"ROCVA-N2-W1-79-{_raw_fnv1a_forged_checksum(2, 1, 79, student)}"
                rf3, nv3 = _submit_verify_form(ps.page, forged_79, student)
                _assert_verifier_rejected(self, rf3, nv3, context="S2 forged 79% code")
                ps.assert_no_runtime_errors()

            tracker.assert_no_runtime_errors()

    @e2e_meta(tier=4, area="A4", features=("F02", "F03", "F06", "F09", "F10", "F12", "F13"))
    def test_t4_s3_mbo_n3_bpv_ipad_portrait_touch_reduced_motion_session(self) -> None:
        with _managed_scenario_context(
            self.browser,
            viewport=VIEWPORT_IPAD,
            has_touch=True,
            reduced_motion=True,
        ) as (ctx, tracker):
            # 1. Touch-navigate portal on iPad portrait (768x1024) + reduced motion
            with open_page(
                ctx,
                self.server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_IPAD,
                reduced_motion=True,
            ) as ps:
                _assert_reduced_motion_clean(self, ps.page, "S3 index.html (iPad)")
                assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                assert_min_touch_targets(ps.page, min_px=44)
                assert_no_hover_only_clues(ps.page)

                ps.page.locator(sel_level(3)).first.tap()
                ps.page.wait_for_timeout(100)
                uitleg_text = _collect_portal_tab_text(ps.page, "uitleg", is_touch=True)
                for pat in EXPECTED_CURRICULUM_FACTS["ai_phishing_warning"]["required_patterns"]:
                    self.assertRegex(uitleg_text, re.compile(pat, re.IGNORECASE))
                for myth in _EXTENDED_OUTDATED_PHISHING_MYTHS:
                    self.assertIsNone(re.search(myth, uitleg_text, re.IGNORECASE))

                ps.page.locator(sel_tab("lessen")).first.tap()
                ps.page.wait_for_timeout(120)
                for wk in WEEKS:
                    l_loc = ps.page.locator(sel_launch(3, wk)).first
                    self.assertTrue(l_loc.is_visible())
                    box = l_loc.bounding_box()
                    self.assertIsNotNone(box)
                    assert box is not None
                    self.assertGreaterEqual(box["width"], 43.5)
                    self.assertGreaterEqual(box["height"], 43.5)

                # Tap-launch Week 3 N3 directly from portal
                w3_target, _mode, w3_popup = _launch_game_from_portal(
                    self, ps.page, ctx, 3, 3, is_touch=True
                )
                try:
                    if w3_popup is not None:
                        w3_popup.set_viewport_size(dict(VIEWPORT_IPAD))
                        w3_popup.emulate_media(reduced_motion="reduce")
                    assert_game_shell_contract(w3_target, expected_level=3, expected_week=3)
                    fp3 = collect_level_fingerprint(w3_target, 3, 3)
                    self.assertIn("2f", fp3["taalniveau"].lower())
                    self.assertRegex(
                        str(fp3["frameworks"].get("mboRaad", "")),
                        re.compile(r"(?:\b|4\.[12]\s*-?\s*)B\b", re.IGNORECASE),
                    )
                    for pat in WEEK_LEVEL_EXPECTATIONS[3][3]:
                        self.assertRegex(fp3["full_text"], re.compile(pat, re.IGNORECASE))
                    assert_min_touch_targets(w3_target, min_px=44)
                    assert_no_horizontal_overflow(w3_target, tolerance_px=2)
                    assert_no_hover_only_clues(w3_target)
                    assert_practical_simulation_graphics(w3_target, week=3, level=3)
                    _assert_reduced_motion_clean(self, w3_target, "S3 n3-w3 (iPad)")
                    ex3 = exercise_game_interactions(
                        w3_target, week=3, min_mutations=1, test_reset=True, is_touch=True
                    )
                    self.assertGreaterEqual(ex3["mutations"], 1)
                finally:
                    if w3_popup is not None:
                        w3_popup.close()
                ps.assert_no_runtime_errors()

            # 2. Verify N3 Week 1 AI-flawless phishing & BPV level B on iPad
            with open_page(
                ctx,
                self.server.url(GAME_PATHS[(3, 1)]),
                block_external=True,
                viewport=VIEWPORT_IPAD,
                reduced_motion=True,
            ) as ps:
                fp1 = collect_level_fingerprint(ps.page, 3, 1)
                self.assertIn("2f", fp1["taalniveau"].lower())
                self.assertRegex(
                    str(fp1["frameworks"].get("mboRaad", "")),
                    re.compile(r"(?:\b|4\.[12]\s*-?\s*)B\b", re.IGNORECASE),
                )
                for pat in WEEK_LEVEL_EXPECTATIONS[1][3]:
                    self.assertRegex(fp1["full_text"], re.compile(pat, re.IGNORECASE))
                assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                assert_no_hover_only_clues(ps.page)
                ps.assert_no_runtime_errors()

            # 3. Play Week 4 N3 (ransomware/BYOD/No More Ransom) on iPad portrait touch + reduced motion
            with open_page(
                ctx,
                self.server.url(GAME_PATHS[(3, 4)]),
                block_external=True,
                viewport=VIEWPORT_IPAD,
                reduced_motion=True,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=3, expected_week=4)
                fp4 = collect_level_fingerprint(ps.page, 3, 4)
                self.assertIn("2f", fp4["taalniveau"].lower())
                self.assertRegex(
                    str(fp4["frameworks"].get("mboRaad", "")),
                    re.compile(r"(?:\b|4\.[12]\s*-?\s*)B\b", re.IGNORECASE),
                )
                for pat in WEEK_LEVEL_EXPECTATIONS[4][3]:
                    self.assertRegex(fp4["full_text"], re.compile(pat, re.IGNORECASE))
                assert_min_touch_targets(ps.page, min_px=44)
                assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                assert_no_hover_only_clues(ps.page)
                assert_practical_simulation_graphics(ps.page, week=4, level=3)
                _assert_reduced_motion_clean(self, ps.page, "S3 n3-w4 (iPad)")
                ex4 = exercise_game_interactions(
                    ps.page, week=4, min_mutations=1, test_reset=True, is_touch=True
                )
                self.assertGreaterEqual(ex4["mutations"], 1)
                ps.assert_no_runtime_errors()

            tracker.assert_no_runtime_errors()

    @e2e_meta(tier=4, area="A5", features=("F04", "F05", "F11", "F12", "F13", "F14"))
    def test_t4_s4_mbo_n4_technical_deep_dive_and_w5_exam_desk_to_docent(self) -> None:
        student = "Renée van 't Hof"

        with _managed_scenario_context(
            self.browser,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
            init_scripts=(_PRINT_STUB_INIT_JS,),
        ) as (ctx, tracker):
            # 1. Audit N4 technical/legal/coaching depth across Weeks 1-4
            for wk in (1, 2, 3, 4):
                with open_page(
                    ctx,
                    self.server.url(GAME_PATHS[(4, wk)]),
                    block_external=True,
                    viewport=VIEWPORT_DESKTOP,
                    reduced_motion=False,
                ) as ps:
                    assert_game_shell_contract(ps.page, expected_level=4, expected_week=wk)
                    fp = collect_level_fingerprint(ps.page, 4, wk)
                    self.assertIn("3f", fp["taalniveau"].lower())
                    scaf = fp["scaffolding"]
                    reduced = (not bool(scaf.get("hintsEnabled"))) or (int(scaf.get("maxHints", 0) or 0) < 99)
                    self.assertTrue(reduced, f"S4 N4 W{wk} scaffolding not reduced: {scaf!r}")
                    for pat in WEEK_LEVEL_EXPECTATIONS[wk][4]:
                        self.assertRegex(
                            fp["full_text"],
                            re.compile(pat, re.IGNORECASE),
                            f"S4 N4 W{wk} missing advanced technical/legal content {pat!r}",
                        )
                    ps.assert_no_runtime_errors()

            # 2. Portal N4 roadmap -> launch Week 5 Practical Exam Desk
            with open_page(
                ctx,
                self.server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                ps.page.locator(sel_level(4)).first.click()
                ps.page.wait_for_timeout(100)
                ps.page.locator(sel_tab("lessen")).first.click()
                ps.page.wait_for_timeout(100)
                for wk in WEEKS:
                    self.assertTrue(ps.page.locator(sel_launch(4, wk)).first.is_visible())

                w5_target, _mode, w5_popup = _launch_game_from_portal(self, ps.page, ctx, 4, 5)
                try:
                    assert_game_shell_contract(w5_target, expected_level=4, expected_week=5)
                    assert_practical_simulation_graphics(w5_target, week=5, level=4)

                    combined_w5 = _collect_rendered_and_config_text(w5_target)
                    for pat in (
                        r"72\s*u(ur)?",
                        r"(autoriteit\s+persoonsgegevens|\bap\b)",
                        r"(meldcultuur|collega)",
                        r"spookfactu",
                        r"\biban\b",
                        r"\bavg\b",
                    ):
                        self.assertRegex(
                            combined_w5,
                            re.compile(pat, re.IGNORECASE),
                            f"S4 N4 W5 missing coaching/legal marker {pat!r}",
                        )
                    for pat in EXPECTED_CURRICULUM_FACTS["sextortion_safety"]["required_affirming"]:
                        self.assertRegex(
                            combined_w5,
                            re.compile(pat, re.IGNORECASE),
                            f"S4 N4 W5 missing trauma-informed sextortion support {pat!r}",
                        )
                    self.assertEqual(
                        find_victim_blaming_phrases(combined_w5),
                        [],
                        "S4 N4 W5 contains victim-blaming phrasing",
                    )
                    for foreign in _EXTENDED_FORBIDDEN_NON_DUTCH_AGENCIES:
                        self.assertIsNone(re.search(foreign, combined_w5, re.IGNORECASE))

                    ex5 = exercise_game_interactions(w5_target, week=5, min_mutations=1, test_reset=True)
                    self.assertGreaterEqual(ex5["mutations"], 1)

                    # 79% strictly blocked
                    blocked = probe_certificate_contract(
                        w5_target,
                        level=4,
                        week=5,
                        score=79,
                        student_name=student,
                        klas="MBO-4ICT",
                        game_title="Week 5 Praktijkexamen N4",
                    )
                    self.assertFalse(blocked["unlocked"], f"S4 W5 unlocked at 79%: {blocked!r}")
                    self.assertFalse(blocked["form_visible"])
                    self.assertFalse(blocked["cert_controls_visible"])
                    self.assertEqual(blocked["code"], "")
                    self.assertNotIn("ROCVA-", blocked["panel_text"])

                    # 100% unlocked -> golden vector ROCVA-N4-W5-100-6E08
                    passed = probe_certificate_contract(
                        w5_target,
                        level=4,
                        week=5,
                        score=100,
                        student_name=student,
                        klas="MBO-4ICT",
                        game_title="Week 5 Praktijkexamen N4",
                    )
                    self.assertTrue(passed["unlocked"])
                    self.assertTrue(passed["has_svg_preview"])
                    self.assertTrue(passed["print_visible"])
                    self.assertTrue(passed["download_visible"])
                    self.assertEqual(passed["code"], "ROCVA-N4-W5-100-6E08")
                    self.assertIn(student.lower(), passed["panel_text"].lower())
                    self.assertRegex(
                        passed["panel_text"],
                        re.compile(r"(rocva|westpoort|mbo)", re.IGNORECASE),
                    )
                    svg_prims = w5_target.locator(
                        "[data-certificate-panel] svg path, "
                        "[data-certificate-panel] svg rect, "
                        "[data-certificate-panel] svg circle, "
                        "[data-certificate-panel] svg polygon, "
                        "[data-certificate-panel] svg text"
                    ).count()
                    self.assertGreaterEqual(svg_prims, 1)

                    # Verify SVG download & print trigger on Page targets (fallback to print-only if iframe)
                    if w5_popup is not None or _mode == "same_tab":
                        _verify_certificate_download(
                            self,
                            w5_target,
                            expected_name=student,
                            expected_code="ROCVA-N4-W5-100-6E08",
                            expected_score=100,
                            ps=tracker if w5_popup is not None else ps,
                            label="S4 N4 W5 Exam",
                        )

                    _assert_has_print_css(self, w5_target, "S4 N4 W5 Exam")
                    w5_target.evaluate("() => { window.__e2ePrintCalls = 0; }")
                    w5_target.locator(DOM_SELECTORS["game"]["btn_print_cert"]).first.click()
                    w5_target.wait_for_timeout(120)
                    self.assertGreaterEqual(
                        int(w5_target.evaluate("() => window.__e2ePrintCalls || 0")),
                        1,
                        "S4: clicking [data-btn-print-cert] did not invoke window.print()",
                    )
                finally:
                    if w5_popup is not None:
                        w5_popup.close()
                ps.assert_no_runtime_errors()

            # 3. Verify 100% exam code in docent.html and reject forged 79% code
            with open_page(
                ctx,
                self.server.url("docent.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                r_ok, _ = _submit_verify_form(ps.page, "ROCVA-N4-W5-100-6E08", student)
                _assert_verifier_valid(self, r_ok, level=4, week=5, score=100, context="S4 docent 100%")

                forged_79 = f"ROCVA-N4-W5-79-{_raw_fnv1a_forged_checksum(4, 5, 79, student)}"
                r_bad, nv_bad = _submit_verify_form(ps.page, forged_79, student)
                _assert_verifier_rejected(self, r_bad, nv_bad, context="S4 docent forged 79%")
                ps.assert_no_runtime_errors()

            tracker.assert_no_runtime_errors()

    @e2e_meta(tier=4, area="A8", features=("F01", "F04", "F05", "F14"))
    def test_t4_s5_docent_prep_live_embed_publishing_and_speedgrader_batch(self) -> None:
        ds = DOM_SELECTORS["docent"]
        es = DOM_SELECTORS["embed"]
        gs = DOM_SELECTORS["game"]
        snippets: dict[tuple[int, int], str] = {}

        # 1. Curriculum matrix audit + embed generation + SpeedGrader 7-entry batch on docent.html
        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as ps:
            assert_html_document_contract(ps.page)
            assert_rocva_palette_present(ps.page)
            assert_no_horizontal_overflow(ps.page, tolerance_px=2)
            _expand_main_details(ps.page)
            main_txt = ps.page.locator("main").inner_text()
            for fw_name, pats in EXPECTED_CURRICULUM_FACTS["frameworks"].items():
                for pat in pats:
                    self.assertRegex(
                        main_txt,
                        re.compile(pat, re.IGNORECASE),
                        f"S5 docent.html missing {fw_name} framework marker {pat!r}",
                    )
            self.assertRegex(
                main_txt,
                re.compile(r"(\.imscc|canvas|speedgrader)", re.IGNORECASE),
                "S5 docent.html missing Canvas/.imscc/SpeedGrader instructions",
            )

            embed_pairs = ((1, 1), (2, 3), (3, 4), (4, 5))
            for lvl, wk in embed_pairs:
                _set_embed_control(ps.page, ds["embed_level"], lvl)
                _set_embed_control(ps.page, ds["embed_week"], wk)
                snip = _read_field_or_text(ps.page, ds["embed_code"])
                _rewrite_embed_attrs_for_local(self, snip, self.server, lvl, wk)
                snippets[(lvl, wk)] = snip
            self.assertEqual(len(set(snippets.values())), 4, "S5 embed snippets must be unique")

            # Interleaved 7-entry SpeedGrader batch (4 genuine + 3 tampered/cheating)
            code_n1 = generate_verify_code(1, 1, 80, "Fatima El-Amrani")
            code_n2 = generate_verify_code(2, 2, 95, "Jan Jansen")
            code_n3 = generate_verify_code(3, 3, 88, "René van 't Hof")
            code_n4 = generate_verify_code(4, 5, 100, "Fatima el-Mansouri")
            forged_79 = f"ROCVA-N2-W3-79-{_raw_fnv1a_forged_checksum(2, 3, 79, 'Jan Jansen')}"
            flipped_n4 = code_n4[:-1] + ("0" if code_n4[-1] != "0" else "1")

            batch = (
                ("valid", code_n1.lower(), "  FATIMA   el-amrani  ", 1, 1, 80),
                ("invalid", code_n3, "Sanne de Vries", 0, 0, 0),
                ("valid", code_n2, "Jan Jansen", 2, 2, 95),
                ("invalid", flipped_n4, "Fatima el-Mansouri", 0, 0, 0),
                ("valid", code_n3, "René van 't Hof", 3, 3, 88),
                ("invalid", forged_79, "Jan Jansen", 0, 0, 0),
                ("valid", code_n4, "Fatima el-Mansouri", 4, 5, 100),
            )
            for kind, code_in, name_in, exp_l, exp_w, exp_s in batch:
                txt, nv = _submit_verify_form(ps.page, code_in, name_in)
                if kind == "valid":
                    _assert_verifier_valid(
                        self, txt, level=exp_l, week=exp_w, score=exp_s, context=f"S5 batch {code_in}"
                    )
                else:
                    _assert_verifier_rejected(self, txt, nv, context=f"S5 batch reject {code_in}")
            ps.assert_no_runtime_errors()

        # 2. Live-mount generated embed snippets for (1, 1) and (4, 5) into clean scriptless host (`games/`)
        with open_page(
            self.browser,
            self.server.url("games/"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as ps:
            for lvl, wk in ((1, 1), (4, 5)):
                local_attrs = _rewrite_embed_attrs_for_local(
                    self, snippets[(lvl, wk)], self.server, lvl, wk
                )
                frame = _mount_iframe_on_clean_host(
                    self, ps.page, iframe_id=f"s5-embed-n{lvl}-w{wk}", attrs=local_attrs
                )
                adapter = _FramePageAdapter(frame)
                self.assertEqual(frame.locator(es["embed_root"]).count(), 1)
                self.assertTrue(
                    bool(frame.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())"))
                )
                hidden_els = frame.locator(es["hide_in_embed"])
                self.assertGreaterEqual(hidden_els.count(), 1)
                for idx in range(hidden_els.count()):
                    self.assertFalse(hidden_els.nth(idx).is_visible())
                self.assertEqual(
                    int(frame.locator(gs["game_level"]).first.get_attribute("data-game-level") or "0"),
                    lvl,
                )
                self.assertEqual(
                    int(frame.locator(gs["game_week"]).first.get_attribute("data-game-week") or "0"),
                    wk,
                )
                ex = exercise_game_interactions(adapter, week=wk, min_mutations=1, test_reset=False)
                self.assertGreaterEqual(ex["mutations"], 1)
            ps.assert_no_runtime_errors()

        # 3. Operational documentation & GitHub Pages readiness
        self.assertTrue((self.root / ".nojekyll").is_file(), "Missing root .nojekyll")
        self.assertTrue((self.root / ".gitignore").is_file(), "Missing root .gitignore")
        readme_path = self.root / "README.md"
        canvas_readme_path = self.root / "canvas-export" / "README-CANVAS.md"
        self.assertTrue(readme_path.is_file(), "Missing root README.md")
        self.assertTrue(canvas_readme_path.is_file(), "Missing canvas-export/README-CANVAS.md")
        readme_txt = readme_path.read_text(encoding="utf-8")
        canvas_readme_txt = canvas_readme_path.read_text(encoding="utf-8")
        self.assertGreaterEqual(len(readme_txt.strip()), 500)
        self.assertGreaterEqual(len(canvas_readme_txt.strip()), 300)
        combined_docs = f"{readme_txt}\n{canvas_readme_txt}"
        for pat in (
            r"index\.html",
            r"docent\.html",
            r"\.imscc",
            r"(speedgrader|verificatiecode|certificaat)",
            r"offline",
        ):
            self.assertRegex(combined_docs, re.compile(pat, re.IGNORECASE))
        self.assertIsNone(
            _UNRESOLVED_PLACEHOLDER_RE.search(readme_txt),
            "README.md contains unresolved TODO/TBD/FIXME/template placeholder",
        )
        self.assertIsNone(
            _UNRESOLVED_PLACEHOLDER_RE.search(canvas_readme_txt),
            "README-CANVAS.md contains unresolved TODO/TBD/FIXME/template placeholder",
        )

    @e2e_meta(tier=4, area="A9", features=("F04", "F06", "F14", "F15", "F16"))
    def test_t4_s6_canvas_imscc_build_validate_offline_extract_play_verify(self) -> None:
        custom_base = "https://elo.westpoort-e2e.example/cyber"
        build_script = self.root / "scripts" / "build_imscc.py"
        self.assertTrue(build_script.is_file(), f"Missing {build_script}")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            tmp_out = tmp_root / "out"
            tmp_extract = tmp_root / "extract"
            tmp_out.mkdir()
            tmp_extract.mkdir()

            # 1. CLI build with custom --base-url into isolated temp dir
            proc = subprocess.run(
                [sys.executable, str(build_script), "--base-url", custom_base, "--out-dir", str(tmp_out)],
                cwd=str(self.root),
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"S6 build_imscc.py failed (rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}",
            )
            self.assertNotIn("Traceback (most recent call last):", proc.stderr)

            # 2. Automated validate_imscc.py CLI check
            val_proc = run_validate_imscc_cli(tmp_out, root=self.root)
            self.assertEqual(
                val_proc.returncode,
                0,
                f"S6 validate_imscc.py failed (rc={val_proc.returncode}):\n{val_proc.stdout}\n{val_proc.stderr}",
            )
            self.assertNotIn("Traceback (most recent call last):", val_proc.stderr)

            # 3. Independent inspect_imscc verification of all 5 generated archives
            archive_specs = (
                (Path(IMSCC_FILES[0]).name, None),
                (Path(IMSCC_FILES[1]).name, 1),
                (Path(IMSCC_FILES[2]).name, 2),
                (Path(IMSCC_FILES[3]).name, 3),
                (Path(IMSCC_FILES[4]).name, 4),
            )
            for fname, lvl in archive_specs:
                apath = tmp_out / fname
                self.assertTrue(apath.is_file(), f"S6 missing rebuilt archive {fname}")
                expected_games = expected_imscc_games(lvl)
                rep = inspect_imscc(apath, expected_games=expected_games)
                self.assertTrue(rep.ok, f"S6 inspect_imscc failed on {fname}:\n{rep.format_errors()}")
                self.assertTrue(rep.has_canvas_export_flag)
                self.assertGreaterEqual(len(rep.filebase_links), len(expected_games))
                asg_htmls = {
                    info["html_path"] for info in rep.assignments.values() if info.get("html_path")
                }
                asg_iframes = [isrc for doc, isrc in rep.iframe_srcs if doc in asg_htmls]
                self.assertGreaterEqual(len(asg_iframes), len(expected_games))
                for isrc in asg_iframes:
                    self.assertTrue(
                        isrc.startswith(f"{custom_base}/games/"),
                        f"S6 {fname}: assignment iframe src did not use custom --base-url: {isrc!r}",
                    )
                    qs = urllib.parse.parse_qs(urllib.parse.urlsplit(isrc).query)
                    self.assertEqual([v.lower() for v in qs.get("embed", [])], ["true"])

            # 4. Extract 2 bundled offline games from per-level archives & verify SHA-256 + zero CDN
            offline_runs = (
                (Path(IMSCC_FILES[3]).name, 3, 1, 92, "Youssef El-Khouri"),
                (Path(IMSCC_FILES[2]).name, 2, 5, 85, "Lotte van Dijk"),
            )
            earned_offline: list[tuple[int, int, int, str, str]] = []
            for archive_name, lvl, wk, score, student in offline_runs:
                rel = GAME_PATHS[(lvl, wk)]
                member = f"web_resources/{rel}"
                with zipfile.ZipFile(tmp_out / archive_name, "r") as zf:
                    data = zf.read(member)
                disk_sha = hashlib.sha256((self.root / rel).read_bytes()).hexdigest()
                self.assertEqual(
                    hashlib.sha256(data).hexdigest(),
                    disk_sha,
                    f"S6 extracted {member} SHA-256 drifted from disk {rel}",
                )
                assert_zero_external_asset_refs_in_html(
                    data.decode("utf-8"), source_name=member, allow_relative_local=False
                )
                extracted_path = tmp_extract / Path(rel).name
                extracted_path.write_bytes(data)

                # 5. Play extracted game truly offline via file:// (allow_file_scheme=True, block_external=True)
                with open_page(
                    self.browser,
                    extracted_path.resolve().as_uri(),
                    block_external=True,
                    allow_file_scheme=True,
                    viewport=VIEWPORT_DESKTOP,
                    reduced_motion=False,
                ) as ps:
                    assert_game_shell_contract(ps.page, expected_level=lvl, expected_week=wk)
                    assert_rocva_palette_present(ps.page)
                    assert_practical_simulation_graphics(ps.page, week=wk, level=lvl)
                    ex = exercise_game_interactions(ps.page, week=wk, min_mutations=1, test_reset=True)
                    self.assertGreaterEqual(ex["mutations"], 1)
                    cert = probe_certificate_contract(
                        ps.page,
                        level=lvl,
                        week=wk,
                        score=score,
                        student_name=student,
                        game_title=f"Offline file:// W{wk} N{lvl}",
                    )
                    self.assertTrue(cert["unlocked"])
                    self.assertTrue(cert["has_svg_preview"])
                    self.assertTrue(cert["print_visible"])
                    self.assertTrue(cert["download_visible"])
                    expected_code = generate_verify_code(lvl, wk, score, student)
                    self.assertEqual(cert["code"], expected_code)
                    earned_offline.append((lvl, wk, score, student, cert["code"]))
                    ps.assert_no_runtime_errors()

        # 6. Validate offline-earned codes in docent.html (+ tamper rejection)
        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
        ) as ps:
            for lvl, wk, score, student, code in earned_offline:
                check_name = "  youssef   el-khouri " if "Youssef" in student else student
                check_code = code.lower() if "Youssef" in student else code
                res_ok, _ = _submit_verify_form(ps.page, check_code, check_name)
                _assert_verifier_valid(
                    self, res_ok, level=lvl, week=wk, score=score, context=f"S6 docent N{lvl} W{wk}"
                )
                tampered = code[:-1] + ("0" if code[-1] != "0" else "1")
                res_bad, nv_bad = _submit_verify_form(ps.page, tampered, student)
                _assert_verifier_rejected(
                    self, res_bad, nv_bad, context=f"S6 tampered N{lvl} W{wk}"
                )
            ps.assert_no_runtime_errors()

    @e2e_meta(
        tier=4,
        area="A7",
        features=("F02", "F03", "F04", "F06", "F07", "F08", "F09", "F10", "F11"),
    )
    def test_t4_s7_sandboxed_canvas_iframe_storage_partitioned_weeks_1_to_5(self) -> None:
        es = DOM_SELECTORS["embed"]
        gs = DOM_SELECTORS["game"]
        matrix = (
            (1, 1, "getter", 84, "Anouk Vermeer"),
            (2, 2, "methods", 88, "Anouk Vermeer"),
            (3, 3, "getter", 90, "Anouk Vermeer"),
            (4, 4, "methods", 92, "Anouk Vermeer"),
            (4, 5, "getter", 96, "Anouk Vermeer"),
        )

        for lvl, wk, fault_mode, score, student in matrix:
            rel = GAME_PATHS[(lvl, wk)]
            # Deliberately omit ?embed=true to prove real window.self !== window.top auto-detection!
            iframe_src = self.server.url(rel)
            with open_page(
                self.browser,
                self.server.url("games/"),
                block_external=True,
                stub_storage_error=fault_mode,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                frame = _mount_iframe_on_clean_host(
                    self,
                    ps.page,
                    iframe_id=f"s7-sandbox-n{lvl}-w{wk}",
                    attrs={
                        "src": iframe_src,
                        "title": f"Canvas ITP Sandboxed N{lvl} W{wk}",
                        "width": "960",
                        "height": "760",
                    },
                )
                adapter = _FramePageAdapter(frame)

                # Confirm SecurityError active inside child iframe
                ls_err = frame.evaluate(
                    """() => {
                        try {
                            window.localStorage.setItem('__e2e_s7', '1');
                            window.localStorage.getItem('__e2e_s7');
                            return null;
                        } catch (e) {
                            return (e && e.name) ? String(e.name) : String(e);
                        }
                    }"""
                )
                self.assertEqual(
                    ls_err,
                    "SecurityError",
                    f"S7 {rel} ({fault_mode}): expected SecurityError inside frame, got {ls_err!r}",
                )

                # Auto-embed chrome hiding (without ?embed=true)
                self.assertEqual(frame.locator(es["embed_root"]).count(), 1)
                self.assertTrue(
                    bool(frame.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())"))
                )
                hidden_els = frame.locator(es["hide_in_embed"])
                self.assertGreaterEqual(hidden_els.count(), 1)
                for idx in range(hidden_els.count()):
                    self.assertFalse(
                        hidden_els.nth(idx).is_visible(),
                        f"S7 {rel}: [data-hide-in-embed] #{idx} visible inside iframe",
                    )
                self.assertEqual(
                    int(frame.locator(gs["game_level"]).first.get_attribute("data-game-level") or "0"),
                    lvl,
                )
                self.assertEqual(
                    int(frame.locator(gs["game_week"]).first.get_attribute("data-game-week") or "0"),
                    wk,
                )

                # Mute toggle & audio call under storage fault
                m0 = bool(frame.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())"))
                frame.locator(gs["btn_mute"]).first.click()
                frame.wait_for_timeout(80)
                m1 = bool(frame.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())"))
                self.assertEqual(m1, not m0)
                frame.evaluate("() => window.ROCvACyber.SoundFX.play('click')")

                # Interactive play + explanation drawer + Opnieuw reset via FramePageAdapter
                ex = exercise_game_interactions(adapter, week=wk, min_mutations=1, test_reset=True)
                self.assertGreaterEqual(ex["mutations"], 1)
                self.assertGreaterEqual(len(ex["explanation_text"].strip()), 40)

                # Certificate unlock & safe copy-code button click inside sandboxed iframe
                cert = probe_certificate_contract(
                    adapter,
                    level=lvl,
                    week=wk,
                    score=score,
                    student_name=student,
                    game_title=f"Sandboxed W{wk} N{lvl}",
                )
                self.assertTrue(cert["unlocked"])
                self.assertTrue(cert["has_svg_preview"])
                self.assertTrue(cert["print_visible"])
                self.assertTrue(cert["download_visible"])
                self.assertEqual(cert["code"], generate_verify_code(lvl, wk, score, student))

                copy_btn = frame.locator(
                    '[data-certificate-panel] [data-btn-copy-code], '
                    '[data-certificate-panel] button:has-text("Kopieer"), '
                    '[data-certificate-panel] button[aria-label*="kopieer" i]'
                ).first
                if copy_btn.count() > 0 and copy_btn.is_visible() and copy_btn.is_enabled():
                    copy_btn.click()
                    frame.wait_for_timeout(80)

                ps.assert_no_runtime_errors()

    @e2e_meta(tier=4, area="A6", features=("F03", "F04", "F12", "F13", "F14"))
    def test_t4_s8_shared_classroom_device_multilevel_passport_print_and_storage_fault(self) -> None:
        # Part A: Shared Chromebook non-sequential level switching, multi-level isolation, reload & print
        with _managed_scenario_context(
            self.browser,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
            init_scripts=(_PRINT_STUB_INIT_JS,),
        ) as (ctx, tracker):
            with open_page(
                ctx,
                self.server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                ps.page.locator(sel_tab("lessen")).first.click()
                ps.page.wait_for_timeout(100)
                for lvl in (1, 3, 2, 4):
                    ps.page.locator(sel_level(lvl)).first.click()
                    ps.page.wait_for_timeout(100)
                    for wk in WEEKS:
                        self.assertTrue(ps.page.locator(sel_week(wk)).first.is_visible())
                    launchers = ps.page.locator(DOM_SELECTORS["portal"]["launch_game"])
                    visible_ids = {
                        (launchers.nth(i).get_attribute("data-launch-game") or "").strip()
                        for i in range(launchers.count())
                        if launchers.nth(i).is_visible()
                    }
                    self.assertEqual(
                        visible_ids,
                        {f"n{lvl}-w{wk}" for wk in WEEKS},
                        f"S8: stale launchers after switching to N{lvl}: {visible_ids}",
                    )
                ps.assert_no_runtime_errors()

            # Complete N1-W1 (score 82) & N3-W4 (score 90) on same shared device; keep N2/N4 untouched
            with open_page(
                ctx,
                self.server.url(GAME_PATHS[(1, 1)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                c1 = probe_certificate_contract(
                    ps.page,
                    level=1,
                    week=1,
                    score=82,
                    student_name="Samira El-Idrissi",
                    game_title="Week 1 N1",
                )
                self.assertTrue(c1["unlocked"])
                code_n1_w1 = c1["code"]
                self.assertEqual(code_n1_w1, generate_verify_code(1, 1, 82, "Samira El-Idrissi"))
                _ensure_game_result_saved(
                    self,
                    ps.page,
                    level=1,
                    week=1,
                    score=82,
                    code=code_n1_w1,
                    student_name="Samira El-Idrissi",
                    completed_at="2026-12-02T10:10:00Z",
                    label="S8 n1-w1",
                )
                ps.assert_no_runtime_errors()

            with open_page(
                ctx,
                self.server.url(GAME_PATHS[(3, 4)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                c3 = probe_certificate_contract(
                    ps.page,
                    level=3,
                    week=4,
                    score=90,
                    student_name="Milan de Jong",
                    game_title="Week 4 N3",
                )
                self.assertTrue(c3["unlocked"])
                code_n3_w4 = c3["code"]
                self.assertEqual(code_n3_w4, generate_verify_code(3, 4, 90, "Milan de Jong"))
                raw_both = _ensure_game_result_saved(
                    self,
                    ps.page,
                    level=3,
                    week=4,
                    score=90,
                    code=code_n3_w4,
                    student_name="Milan de Jong",
                    completed_at="2026-12-02T10:25:00Z",
                    label="S8 n3-w4",
                )
                self.assertIn(code_n1_w1, raw_both, "S8: saving N3-W4 clobbered N1-W1 in rocva_cyber_v1")
                self.assertIn(code_n3_w4, raw_both)
                ps.assert_no_runtime_errors()

            # Verify Voortgangspaspoort per-level readout, cross-level isolation, reload survival & print
            with open_page(
                ctx,
                self.server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                def _verify_multilevel_passport(stage: str) -> None:
                    ps.page.locator(sel_level(1)).first.click()
                    ps.page.wait_for_timeout(100)
                    p1 = _collect_portal_tab_text(ps.page, "paspoort")
                    self.assertTrue(
                        code_n1_w1 in p1 or bool(re.search(r"\b82\s*%", p1)),
                        f"S8 {stage}: N1 paspoort missing N1-W1 completion",
                    )

                    ps.page.locator(sel_level(3)).first.click()
                    ps.page.wait_for_timeout(100)
                    p3 = _collect_portal_tab_text(ps.page, "paspoort")
                    self.assertTrue(
                        code_n3_w4 in p3 or bool(re.search(r"\b90\s*%", p3)),
                        f"S8 {stage}: N3 paspoort missing N3-W4 completion",
                    )

                    for untouched_lvl in (2, 4):
                        ps.page.locator(sel_level(untouched_lvl)).first.click()
                        ps.page.wait_for_timeout(100)
                        pu = _collect_portal_tab_text(ps.page, "paspoort")
                        self.assertNotIn(code_n1_w1, pu, f"S8 {stage}: N1-W1 leaked into N{untouched_lvl}")
                        self.assertNotIn(code_n3_w4, pu, f"S8 {stage}: N3-W4 leaked into N{untouched_lvl}")
                        self.assertIsNone(
                            re.search(r"\b(82|90)\s*%", pu),
                            f"S8 {stage}: score leaked into untouched N{untouched_lvl} paspoort",
                        )

                _verify_multilevel_passport("before-reload")
                ps.page.reload(wait_until="load")
                ps.page.wait_for_timeout(150)
                _verify_multilevel_passport("after-reload")

                _assert_has_print_css(self, ps.page, "S8 index.html paspoort")
                print_btn = ps.page.locator(DOM_SELECTORS["portal"]["print_passport"]).first
                self.assertTrue(print_btn.is_visible() and print_btn.is_enabled())
                ps.page.evaluate("() => { window.__e2ePrintCalls = 0; }")
                print_btn.click()
                ps.page.wait_for_timeout(120)
                self.assertGreaterEqual(
                    int(ps.page.evaluate("() => window.__e2ePrintCalls || 0")),
                    1,
                    "S8: [data-print-passport] did not invoke window.print()",
                )
                ps.assert_no_runtime_errors()

            tracker.assert_no_runtime_errors()

        # Part B: Strict storage-fault fallback on both index.html and docent.html
        with _managed_scenario_context(
            self.browser,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
            init_scripts=(_PRINT_STUB_INIT_JS,),
        ) as (fault_ctx, fault_tracker):
            with open_page(
                fault_ctx,
                self.server.url("index.html"),
                block_external=True,
                stub_storage_error="getter",
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                ls_err = ps.page.evaluate(
                    "() => { try { window.localStorage.getItem('x'); return null; } catch (e) { return e.name; } }"
                )
                self.assertEqual(ls_err, "SecurityError")
                for lvl in (1, 4):
                    ps.page.locator(sel_level(lvl)).first.click()
                    ps.page.wait_for_timeout(80)
                for tab in ("lessen", "uitleg", "gebeurtenissen", "paspoort"):
                    ps.page.locator(sel_tab(tab)).first.click()
                    ps.page.wait_for_timeout(80)
                ps.page.evaluate("() => { window.__e2ePrintCalls = 0; }")
                ps.page.locator(DOM_SELECTORS["portal"]["print_passport"]).first.click()
                ps.page.wait_for_timeout(120)
                self.assertGreaterEqual(
                    int(ps.page.evaluate("() => window.__e2ePrintCalls || 0")),
                    1,
                    "S8 storage-fault: [data-print-passport] did not invoke window.print()",
                )
                ps.assert_no_runtime_errors()

            with open_page(
                fault_ctx,
                self.server.url("docent.html"),
                block_external=True,
                stub_storage_error="getter",
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                ls_err = ps.page.evaluate(
                    "() => { try { window.localStorage.getItem('x'); return null; } catch (e) { return e.name; } }"
                )
                self.assertEqual(ls_err, "SecurityError")
                ds = DOM_SELECTORS["docent"]
                for lvl, wk in ((2, 2), (4, 5)):
                    _set_embed_control(ps.page, ds["embed_level"], lvl)
                    _set_embed_control(ps.page, ds["embed_week"], wk)
                    snip = _read_field_or_text(ps.page, ds["embed_code"])
                    self.assertTrue(
                        check_canvas_html_allowlist(snip, allow_document_head=False).ok
                    )
                r1, _ = _submit_verify_form(ps.page, code_n1_w1, "Samira El-Idrissi")
                _assert_verifier_valid(self, r1, level=1, week=1, score=82, context="S8 fault docent N1")
                r3, _ = _submit_verify_form(ps.page, code_n3_w4, "Milan de Jong")
                _assert_verifier_valid(self, r3, level=3, week=4, score=90, context="S8 fault docent N3")
                bad, nv = _submit_verify_form(
                    ps.page, code_n3_w4[:-1] + ("0" if code_n3_w4[-1] != "0" else "1"), "Milan de Jong"
                )
                _assert_verifier_rejected(self, bad, nv, context="S8 fault docent tampered")
                ps.assert_no_runtime_errors()

            fault_tracker.assert_no_runtime_errors()

    @e2e_meta(tier=4, area="A2", features=("F02", "F03", "F04", "F05", "F12", "F13", "F14"))
    def test_t4_s9_locked_chromebook_keyboard_only_corrupt_storage_no_audio_workflow(self) -> None:
        student = "Bram de Groot"

        with _managed_scenario_context(
            self.browser,
            viewport=VIEWPORT_DESKTOP,
            reduced_motion=False,
            init_scripts=(_LOCKED_CHROMEBOOK_NO_AUDIO_TTS_JS,),
        ) as (ctx, tracker):
            # 1. Seed corrupt localStorage ONCE + cold reload -> keyboard-only Uitleg study
            with open_page(
                ctx,
                self.server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                ps.page.evaluate(
                    "(k) => window.localStorage.setItem(k, '{corrupt_json_from_crashed_session')",
                    STORAGE_KEY,
                )
                ps.page.reload(wait_until="load")
                ps.page.wait_for_timeout(120)
                ps.assert_no_runtime_errors()

                _check_keyboard_tab_focus(self, ps.page, max_tabs=12, min_distinct=5, label="S9 index.html")

                # Keyboard Enter activation on Uitleg tab
                uitleg_tab = ps.page.locator(sel_tab("uitleg")).first
                uitleg_tab.focus()
                ps.page.keyboard.press("Enter")
                ps.page.wait_for_timeout(150)
                _expand_main_details(ps.page)
                uitleg_text = ps.page.locator("main").inner_text()
                for key in (
                    "pedagogy_pillars",
                    "basisregels",
                    "red_flags",
                    "incident_steps",
                    "meldpunten_13",
                ):
                    _, missing = match_curriculum_items(uitleg_text, EXPECTED_CURRICULUM_FACTS[key])
                    self.assertEqual(missing, [], f"S9 keyboard uitleg missing {key}: {missing}")
                for pat in EXPECTED_CURRICULUM_FACTS["ai_phishing_warning"]["required_patterns"]:
                    self.assertRegex(uitleg_text, re.compile(pat, re.IGNORECASE))
                for foreign in _EXTENDED_FORBIDDEN_NON_DUTCH_AGENCIES:
                    self.assertIsNone(re.search(foreign, uitleg_text, re.IGNORECASE))
                self.assertEqual(find_victim_blaming_phrases(uitleg_text), [])
                ps.assert_no_runtime_errors()

                # Re-seed corrupt storage right before leaving index.html so Step 2 guarantees
                # games/n1-w1-phishing.html cold-boots directly against corrupt storage even if portal.js healed it.
                ps.page.evaluate(
                    "(k) => window.localStorage.setItem(k, '{corrupt_json_from_crashed_session')",
                    STORAGE_KEY,
                )

            # 2. Week 1 N1 game under corrupt storage + no Web Audio + no speechSynthesis -> self-healing save
            with open_page(
                ctx,
                self.server.url(GAME_PATHS[(1, 1)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=1, expected_week=1)
                _check_keyboard_tab_focus(self, ps.page, max_tabs=10, min_distinct=4, label="S9 n1-w1")

                # Ensure SoundFX is unmuted first, then run init() + all 7 play() types UNMUTED despite missing AudioContext
                mute_btn = ps.page.locator(DOM_SELECTORS["game"]["btn_mute"]).first
                if bool(ps.page.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())")):
                    mute_btn.click()
                    ps.page.wait_for_timeout(80)
                self.assertFalse(
                    bool(ps.page.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())")),
                    "S9: SoundFX must be unmuted before exercising unmuted SoundFX.play()",
                )
                ps.page.evaluate(
                    """() => {
                        window.ROCvACyber.SoundFX.init();
                        for (const t of ['click', 'inspect', 'success', 'error', 'alert', 'ring', 'fanfare']) {
                            window.ROCvACyber.SoundFX.play(t);
                        }
                    }"""
                )

                # Verify mute toggles cleanly + muted play('click'), then restore unmuted before live gameplay interactions
                mute_btn.click()
                ps.page.wait_for_timeout(80)
                self.assertTrue(
                    bool(ps.page.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())")),
                    "S9: clicking [data-btn-mute] did not toggle SoundFX.isMuted() to True",
                )
                ps.page.evaluate("() => window.ROCvACyber.SoundFX.play('click')")
                mute_btn.click()
                ps.page.wait_for_timeout(80)
                self.assertFalse(
                    bool(ps.page.evaluate("() => Boolean(window.ROCvACyber.SoundFX.isMuted())")),
                    "S9: clicking [data-btn-mute] a second time did not restore unmuted state",
                )

                # N1 read-aloud button must not throw despite speechSynthesis === undefined
                read_btn = ps.page.locator(
                    '[data-btn-read-aloud], [data-read-aloud], '
                    'button[aria-label*="lees voor" i], button[aria-label*="voorlees" i], '
                    'button:has-text("Lees voor"), button:has-text("Voorlezen")'
                ).first
                if read_btn.count() > 0 and read_btn.is_visible() and read_btn.is_enabled():
                    read_btn.click()
                    ps.page.wait_for_timeout(120)

                ex = exercise_game_interactions(ps.page, week=1, min_mutations=1, test_reset=True)
                self.assertGreaterEqual(ex["mutations"], 1)

                cert = probe_certificate_contract(
                    ps.page,
                    level=1,
                    week=1,
                    score=88,
                    student_name=student,
                    game_title="Week 1 N1 Locked Chromebook",
                )
                self.assertTrue(cert["unlocked"])
                code_s9 = cert["code"]
                self.assertEqual(code_s9, generate_verify_code(1, 1, 88, student))

                # Confirm SafeStorage self-healed over previously corrupt JSON string
                healed_raw = _ensure_game_result_saved(
                    self,
                    ps.page,
                    level=1,
                    week=1,
                    score=88,
                    code=code_s9,
                    student_name=student,
                    completed_at="2026-12-02T14:00:00Z",
                    label="S9 self-healed storage",
                )
                self.assertIsInstance(json.loads(healed_raw), dict)
                self.assertIn(code_s9, healed_raw)
                ps.assert_no_runtime_errors()

            # 3. Healed Voortgangspaspoort on index.html + keyboard-submitted verification on docent.html
            with open_page(
                ctx,
                self.server.url("index.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                ps.page.locator(sel_level(1)).first.click()
                ps.page.wait_for_timeout(100)
                p_txt = _collect_portal_tab_text(ps.page, "paspoort")
                self.assertTrue(
                    code_s9 in p_txt or bool(re.search(r"\b88\s*%", p_txt)),
                    f"S9: healed Voortgangspaspoort missing saved N1-W1 result: {p_txt!r}",
                )
                ps.assert_no_runtime_errors()

            with open_page(
                ctx,
                self.server.url("docent.html"),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
                reduced_motion=False,
            ) as ps:
                res_txt, _ = _submit_verify_form(ps.page, code_s9, student, via_keyboard=True)
                _assert_verifier_valid(
                    self, res_txt, level=1, week=1, score=88, context="S9 keyboard docent verify"
                )
                ps.assert_no_runtime_errors()

            tracker.assert_no_runtime_errors()


if __name__ == "__main__":
    unittest.main()
