"""Tier 2 Opaque-Box E2E Boundary, Negative & Accessibility Tests — Portal, Curriculum, 4-Level, Visual/A11y/Offline & Teacher Hub.

Covers Feature Areas:
- A1: Corrupt localStorage, SecurityError fault, responsive viewports, hygiene negative checks, rapid idempotency (F01, F13) — 5 tests
- A2: AI zero-typos / zero outdated myths, zero non-Dutch agencies, incident factual depth, complete inventory, zero victim-blaming (F05, F13) — 5 tests
- A6: N1 1F scaffolding/readability/no-jargon, N3 AI/BPV, N4 technical/reduced scaffolding, clone rejection & 20 unique payloads, non-sequential switching, missing speechSynthesis (F03, F12, F13) — 6 tests
- A7: iPad portrait touch/overflow/no-hover, file:// offline + strict zero-CDN across all 20 games, SafeStorage SecurityError getter/methods, embed+storage fault, prefers-reduced-motion, missing Web Audio API (F02, F03, F06) — 6 tests
- A8: Tampered checksum/wrong name, raw FNV-1a out-of-range bounds, empty/whitespace names, XSS escaping, all 20 embed combos under storage fault, README link/placeholder hygiene (F04, F14) — 6 tests

Zero import-time side effects: no file I/O, no sockets, no Playwright imports on module import.
"""

from __future__ import annotations

import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from typing import Any
import unittest
import urllib.parse

from tests.e2e.helpers import (
    DOM_SELECTORS,
    E2EBrowserSession,
    EXPECTED_CURRICULUM_FACTS,
    GAME_PATHS,
    LEVELS,
    STORAGE_KEY,
    StaticSiteServer,
    VERIFY_CODE_GOLDEN_VECTORS,
    VERIFY_CODE_SALT,
    VIEWPORT_DESKTOP,
    VIEWPORT_IPAD,
    VIEWPORT_IPAD_LANDSCAPE,
    WEEKS,
    WEEK_LEVEL_EXPECTATIONS,
    assert_four_level_differentiation,
    assert_game_shell_contract,
    assert_html_document_contract,
    assert_min_touch_targets,
    assert_no_horizontal_overflow,
    assert_no_hover_only_clues,
    assert_rocva_palette_present,
    assert_zero_external_asset_refs_in_html,
    check_canvas_html_allowlist,
    collect_level_fingerprint,
    e2e_meta,
    find_victim_blaming_phrases,
    generate_verify_code,
    get_project_root,
    match_curriculum_items,
    normalize_student_name,
    open_explanation_drawer,
    open_page,
    sel_level,
    sel_tab,
    sel_week,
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


class _PortalBoundaryMixin:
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
# OPAQUE-BOX HELPERS FOR BOUNDARY & NEGATIVE PROBING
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


def _is_verifier_valid(text: str) -> bool:
    return bool(_VALID_RESULT_POS_RE.search(text)) and not bool(_VALID_RESULT_NEG_RE.search(text))


def _is_verifier_rejected(text: str) -> bool:
    return (not _is_verifier_valid(text)) and bool(_REJECT_HINT_RE.search(text))


def _raw_fnv1a_forged_checksum(level: int, week: int, score: int, name: str) -> str:
    """Compute raw normative FNV-1a 32-bit folded 4-hex checksum WITHOUT range checks (for boundary testing)."""
    normalized = normalize_student_name(name)
    payload = f"v1|N{level}|W{week}|{score}|{normalized}|{VERIFY_CODE_SALT}"
    h = 0x811C9DC5
    for byte in payload.encode("utf-8"):
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    folded = ((h >> 16) ^ (h & 0xFFFF)) & 0xFFFF
    return f"{folded:04X}"


def _expand_main_details(page: Any) -> None:
    """Open any visible collapsed `<details>` elements inside `<main>` (supports nested `<details>`)."""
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
                    s.evaluate(
                        "el => Boolean(el.closest('details') && el.closest('details').open)"
                    )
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


def _collect_portal_tab_text(page: Any, tab_name: str) -> str:
    page.locator(sel_tab(tab_name)).first.click()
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


def _submit_verify_form(page: Any, code: str, name: str) -> tuple[str, bool]:
    """Submit docent verifier form and return `(result_text, form_native_valid)`."""
    ds = DOM_SELECTORS["docent"]
    code_inp = page.locator(ds["verify_code_input"]).first
    name_inp = page.locator(ds["verify_name_input"]).first
    code_inp.fill(code)
    name_inp.fill(name)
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


class _LocalStaticRefParser(HTMLParser):
    """Extract relative local `<link rel="stylesheet" href>` and `<script src>` references."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        amap: dict[str, str] = {}
        for k, v in attrs:
            kl = k.lower()
            if kl not in amap and v is not None:
                amap[kl] = v.strip()
        if t == "script" and "src" in amap:
            val = amap["src"]
            if val and not val.lower().startswith(("http://", "https://", "data:", "blob:", "//")):
                self.refs.append(val)
        elif t == "link" and "href" in amap:
            rels = set((amap.get("rel") or "").lower().split())
            val = amap["href"]
            if (
                "stylesheet" in rels
                and val
                and not val.lower().startswith(("http://", "https://", "data:", "blob:", "//"))
            ):
                self.refs.append(val)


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


# =============================================================================
# CLASS 1: AREA A1 BOUNDARIES — PORTAL FAULTS, VIEWPORTS & HYGIENE (5 TESTS)
# =============================================================================


class TestTier2A1PortalBoundaries(_PortalBoundaryMixin, unittest.TestCase):
    """Tier 2 Area A1: Corrupt storage, SecurityError, viewports, hygiene & rapid switching."""

    @e2e_meta(tier=2, area="A1", features=("F13",))
    def test_t2_a1_corrupt_localstorage_payloads_recover_cleanly(self) -> None:
        corrupt_payloads = (
            "{not valid json:::",
            "null",
            '{"selectedLevel":99,"level":"bad","completed":"not-an-object","results":42}',
        )
        for payload in corrupt_payloads:
            ctx = self.browser.new_context(viewport=VIEWPORT_DESKTOP)
            try:
                ctx.add_init_script(
                    f"try {{ window.localStorage.setItem({json.dumps(STORAGE_KEY)}, {json.dumps(payload)}); }} catch (_) {{}}"
                )
                with open_page(
                    ctx,
                    self.server.url("index.html"),
                    block_external=True,
                    viewport=VIEWPORT_DESKTOP,
                ) as ps:
                    ps.assert_no_runtime_errors()
                    for wk in WEEKS:
                        self.assertTrue(
                            ps.page.locator(sel_week(wk)).first.is_visible(),
                            f"Week {wk} card failed to render under corrupt storage payload {payload!r}",
                        )
                    launchers = ps.page.locator(DOM_SELECTORS["portal"]["launch_game"])
                    visible_levels: set[int] = set()
                    for idx in range(launchers.count()):
                        el = launchers.nth(idx)
                        if not el.is_visible():
                            continue
                        lid = (el.get_attribute("data-launch-game") or "").strip()
                        m = re.match(r"^n([1-4])-w([1-5])$", lid)
                        self.assertIsNotNone(
                            m,
                            f"Invalid launch target {lid!r} under corrupt storage payload {payload!r}",
                        )
                        assert m is not None
                        visible_levels.add(int(m.group(1)))
                    self.assertEqual(
                        len(visible_levels),
                        1,
                        f"Expected 1 valid active MBO level (1..4) after corrupt storage, got {visible_levels}",
                    )
                    ps.page.locator(sel_level(3)).first.click()
                    ps.page.locator(sel_tab("paspoort")).first.click()
                    ps.page.wait_for_timeout(100)
                    ps.assert_no_runtime_errors()
            finally:
                self.browser._forget_context(ctx)
                ctx.close()

    @e2e_meta(tier=2, area="A1", features=("F13",))
    def test_t2_a1_localstorage_security_error_on_portal_load(self) -> None:
        for mode in ("getter", "methods"):
            with open_page(
                self.browser,
                self.server.url("index.html"),
                block_external=True,
                stub_storage_error=mode,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                ps.assert_no_runtime_errors()
                for wk in WEEKS:
                    self.assertTrue(ps.page.locator(sel_week(wk)).first.is_visible())

                ps.page.locator(sel_level(4)).first.click()
                ps.page.wait_for_timeout(100)
                visible_ids = {
                    (ps.page.locator(DOM_SELECTORS["portal"]["launch_game"]).nth(i).get_attribute("data-launch-game") or "").strip()
                    for i in range(ps.page.locator(DOM_SELECTORS["portal"]["launch_game"]).count())
                    if ps.page.locator(DOM_SELECTORS["portal"]["launch_game"]).nth(i).is_visible()
                }
                self.assertEqual(
                    visible_ids,
                    {f"n4-w{wk}" for wk in WEEKS},
                    f"Level 4 switch failed under stub_storage_error={mode!r}: {visible_ids}",
                )

                for tab in ("lessen", "uitleg", "gebeurtenissen", "paspoort"):
                    ps.page.locator(sel_tab(tab)).first.click()
                    ps.page.wait_for_timeout(80)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A1", features=("F13",))
    def test_t2_a1_responsive_viewports_zero_horizontal_overflow(self) -> None:
        viewport_specs = (
            ("desktop", VIEWPORT_DESKTOP, False, ("lessen", "uitleg", "gebeurtenissen", "paspoort")),
            ("ipad-portrait", VIEWPORT_IPAD, True, ("lessen", "uitleg", "gebeurtenissen", "paspoort")),
            ("ipad-landscape", VIEWPORT_IPAD_LANDSCAPE, True, ("lessen",)),
        )
        for label, vp, touch, tabs in viewport_specs:
            with open_page(
                self.browser,
                self.server.url("index.html"),
                block_external=True,
                viewport=vp,
                has_touch=touch,
            ) as ps:
                for tab in tabs:
                    ps.page.locator(sel_tab(tab)).first.click()
                    ps.page.wait_for_timeout(100)
                    assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A1", features=("F01",))
    def test_t2_a1_gitignore_excludes_agents_and_nojekyll_present_negative_hygiene(self) -> None:
        gitignore_path = self.root / ".gitignore"
        nojekyll_path = self.root / ".nojekyll"
        self.assertTrue(gitignore_path.is_file(), "Missing .gitignore")
        self.assertTrue(nojekyll_path.is_file(), "Missing .nojekyll")

        gi_text = gitignore_path.read_text(encoding="utf-8")
        self.assertTrue(
            _gitignore_ignores_agents(gi_text),
            ".gitignore must ignore .agents/ without later re-including it",
        )
        active_gi_lines = "\n".join(
            line.strip()
            for line in gi_text.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        )
        self.assertRegex(
            active_gi_lines,
            re.compile(r"(__pycache__|\*\.pyc|\.DS_Store)", re.IGNORECASE),
            ".gitignore must actively exclude Python/OS cache files (__pycache__ / *.pyc / .DS_Store)",
        )

        # Every local relative stylesheet/script referenced by index.html & docent.html must exist & stay inside root
        root_resolved = self.root.resolve()
        for html_name in ("index.html", "docent.html"):
            html_path = self.root / html_name
            self.assertTrue(html_path.is_file(), f"Missing {html_name}")
            parser = _LocalStaticRefParser()
            parser.feed(html_path.read_text(encoding="utf-8"))
            parser.close()
            for raw_ref in parser.refs:
                clean_rel = urllib.parse.urlsplit(raw_ref).path.lstrip("/")
                asset_path = (self.root / clean_rel).resolve()
                self.assertTrue(
                    asset_path.is_relative_to(root_resolved),
                    f"{html_name} local asset reference escapes site root: {raw_ref!r} -> {asset_path}",
                )
                self.assertTrue(
                    asset_path.is_file() and asset_path.stat().st_size > 0,
                    f"{html_name} references missing or empty local asset {raw_ref!r} -> {asset_path}",
                )

    @e2e_meta(tier=2, area="A1", features=("F13",))
    def test_t2_a1_rapid_level_and_tab_switching_idempotency(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            for _ in range(3):
                ps.page.locator(sel_level(2)).first.click()
            for lvl in (1, 4, 3, 2, 1):
                ps.page.locator(sel_level(lvl)).first.click()
            for tab in ("lessen", "uitleg", "gebeurtenissen", "paspoort", "uitleg", "lessen", "lessen"):
                ps.page.locator(sel_tab(tab)).first.click()
            ps.page.wait_for_timeout(120)

            assert_html_document_contract(ps.page)
            visible_cards = sum(
                1 for wk in WEEKS if ps.page.locator(sel_week(wk)).first.is_visible()
            )
            self.assertEqual(visible_cards, 5, f"Expected 5 visible week cards, got {visible_cards}")

            launchers = ps.page.locator(DOM_SELECTORS["portal"]["launch_game"])
            visible_ids = {
                (launchers.nth(i).get_attribute("data-launch-game") or "").strip()
                for i in range(launchers.count())
                if launchers.nth(i).is_visible()
            }
            self.assertEqual(
                visible_ids,
                {f"n1-w{wk}" for wk in WEEKS},
                f"Expected final level-1 launch targets after rapid switching, got {visible_ids}",
            )
            ps.assert_no_runtime_errors()


# =============================================================================
# CLASS 2: AREA A2 BOUNDARIES — MYTHS, NON-DUTCH, DEPTH & NON-SHAMING (5 TESTS)
# =============================================================================


class TestTier2A2CurriculumBoundaries(_PortalBoundaryMixin, unittest.TestCase):
    """Tier 2 Area A2: Negative curriculum boundaries (outdated myths, foreign agencies, stubs, victim-blaming)."""

    @e2e_meta(tier=2, area="A2", features=("F05", "F13"))
    def test_t2_a2_ai_phishing_warning_present_and_zero_outdated_myths(self) -> None:
        surfaces: dict[str, str] = {}
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            surfaces["portal:uitleg"] = _collect_portal_tab_text(ps.page, "uitleg")
            surfaces["portal:gebeurtenissen"] = _collect_portal_tab_text(ps.page, "gebeurtenissen")
            ps.assert_no_runtime_errors()

        for lvl in (1, 3):
            rel = GAME_PATHS[(lvl, 1)]
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                open_explanation_drawer(ps.page)
                surfaces[rel] = ps.page.locator("body").inner_text()
                ps.assert_no_runtime_errors()

        ai_cfg = EXPECTED_CURRICULUM_FACTS["ai_phishing_warning"]
        for surface_name in ("portal:uitleg", GAME_PATHS[(3, 1)]):
            for pat in ai_cfg["required_patterns"]:
                self.assertRegex(
                    surfaces[surface_name],
                    re.compile(pat, re.IGNORECASE),
                    f"{surface_name} missing mandatory NCSC AI zero-typos phishing warning ({pat!r})",
                )

        for surface_name, text in surfaces.items():
            for myth_pat in _EXTENDED_OUTDATED_PHISHING_MYTHS:
                m = re.search(myth_pat, text, re.IGNORECASE)
                self.assertIsNone(
                    m,
                    f"Outdated phishing myth {myth_pat!r} detected in {surface_name}: {m.group(0) if m else ''!r}",
                )

    @e2e_meta(tier=2, area="A2", features=("F05", "F13"))
    def test_t2_a2_zero_forbidden_non_dutch_agencies_across_portal_and_games(self) -> None:
        surfaces: dict[str, str] = {}
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            for tab in ("lessen", "uitleg", "gebeurtenissen", "paspoort"):
                surfaces[f"index.html#{tab}"] = _collect_portal_tab_text(ps.page, tab)
            ps.assert_no_runtime_errors()

        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            _expand_main_details(ps.page)
            surfaces["docent.html"] = ps.page.locator("body").inner_text()
            ps.assert_no_runtime_errors()

        for lvl, wk in ((1, 1), (2, 2), (3, 3), (4, 4), (4, 5)):
            rel = GAME_PATHS[(lvl, wk)]
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                open_explanation_drawer(ps.page)
                surfaces[rel] = ps.page.locator("body").inner_text()
                ps.assert_no_runtime_errors()

        for name, text in surfaces.items():
            for pat in _EXTENDED_FORBIDDEN_NON_DUTCH_AGENCIES:
                m = re.search(pat, text, re.IGNORECASE)
                self.assertIsNone(
                    m,
                    f"Forbidden non-Dutch reporting agency ({pat!r}) found in {name}: {m.group(0) if m else ''!r}",
                )

    @e2e_meta(tier=2, area="A2", features=("F05", "F13"))
    def test_t2_a2_verified_incidents_require_factual_markers_not_name_stubs(self) -> None:
        incidents = EXPECTED_CURRICULUM_FACTS["verified_incidents"]
        min_req = EXPECTED_CURRICULUM_FACTS["min_verified_incidents_required"]

        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            text = _collect_portal_tab_text(ps.page, "gebeurtenissen")
            matched_fact, _ = match_curriculum_items(text, incidents, require_fact=True)
            if len(matched_fact) < min_req:
                chunks = [text]
                for lvl in LEVELS:
                    ps.page.locator(sel_level(lvl)).first.click()
                    ps.page.wait_for_timeout(100)
                    chunks.append(_collect_portal_tab_text(ps.page, "gebeurtenissen"))
                text = "\n".join(chunks)

            matched_name, _ = match_curriculum_items(text, incidents, require_fact=False)
            matched_fact, missing_fact = match_curriculum_items(
                text, incidents, require_fact=True
            )
            self.assertGreaterEqual(
                len(matched_fact),
                min_req,
                f"Expected >= {min_req} verified incidents with factual markers, got {len(matched_fact)}; missing: {missing_fact}",
            )
            stub_only = sorted(set(matched_name) - set(matched_fact))
            if "politie_nl_2024" in stub_only and not re.search(
                r"politie\s+nederland|politie\s+nl|politie-?hack|politie-?datalek",
                text,
                re.IGNORECASE,
            ):
                stub_only.remove("politie_nl_2024")
            self.assertEqual(
                stub_only,
                [],
                f"Incident(s) appeared as name-only stub(s) without verified factual markers: {stub_only}",
            )
            self.assertGreaterEqual(
                len(text.strip()),
                1500,
                f"Real-world incidents dossier too thin ({len(text.strip())} chars < 1500)",
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A2", features=("F05", "F13"))
    def test_t2_a2_complete_curriculum_inventory_zero_missing_items(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            default_text = _collect_portal_tab_text(ps.page, "uitleg")
            ps.page.locator(sel_level(4)).first.click()
            ps.page.wait_for_timeout(120)
            n4_text = _collect_portal_tab_text(ps.page, "uitleg")
            combined = f"{default_text}\n{n4_text}"

            for list_key in (
                "basisregels",
                "red_flags",
                "incident_steps",
                "meldpunten_13",
                "supporting_dutch_tools",
            ):
                _, missing = match_curriculum_items(
                    combined, EXPECTED_CURRICULUM_FACTS[list_key]
                )
                self.assertEqual(
                    missing,
                    [],
                    f"Curriculum inventory {list_key!r} has missing item(s): {missing}",
                )

            authentic_numbers = (
                (r"088[\s-]*786\s*73\s*72", "Fraudehelpdesk 088-786 73 72"),
                (r"0900[\s-]*8844", "Politie 0900-8844"),
                (r"0900[\s-]*0101", "Slachtofferhulp 0900-0101"),
                (r"\b112\b", "112 alarmnummer"),
            )
            for pat, desc in authentic_numbers:
                self.assertRegex(
                    combined,
                    re.compile(pat),
                    f"Portal 'uitleg' missing exact authentic Dutch emergency/reporting number: {desc}",
                )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A2", features=("F05", "F13"))
    def test_t2_a2_non_shaming_trauma_informed_tone_zero_victim_blaming(self) -> None:
        surfaces: dict[str, str] = {}
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            surfaces["portal:uitleg"] = _collect_portal_tab_text(ps.page, "uitleg")
            surfaces["portal:gebeurtenissen"] = _collect_portal_tab_text(ps.page, "gebeurtenissen")
            ps.assert_no_runtime_errors()

        for lvl in (1, 4):
            rel = GAME_PATHS[(lvl, 5)]
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                open_explanation_drawer(ps.page)
                surfaces[rel] = ps.page.locator("body").inner_text()
                ps.assert_no_runtime_errors()

        for name, text in surfaces.items():
            hits = find_victim_blaming_phrases(text)
            self.assertEqual(
                hits,
                [],
                f"Victim-blaming phrase(s) detected in {name}: {hits}",
            )

        combined = "\n".join(surfaces.values())
        for pat in (
            r"helpwanted\.nl",
            r"meldknop\.nl",
            r"(0900[\s-]*8844|zeden)",
            r"0900[\s-]*0101",
            r"((?:niet|nooit)\s+(?:jouw|je|hun)\s+(?:eigen\s+)?schuld|geen\s+schaamte|schaam\s+je\s+niet)",
        ):
            self.assertRegex(
                combined,
                re.compile(pat, re.IGNORECASE),
                f"Combined portal + Week 5 text missing non-shaming sextortion support matching {pat!r}",
            )


# =============================================================================
# CLASS 3: AREA A6 BOUNDARIES — LEVEL SCAFFOLDING, CLONES & SPEECH API (6 TESTS)
# =============================================================================


class TestTier2A6DifferentiationBoundaries(_PortalBoundaryMixin, unittest.TestCase):
    """Tier 2 Area A6: Strict 1F/2F/3F level constraints, clone rejection, switching & speech fallback."""

    @e2e_meta(tier=2, area="A6", features=("F12",))
    def test_t2_a6_n1_entree_1f_scaffolding_short_sentences_and_no_n4_jargon(self) -> None:
        for wk in WEEKS:
            rel = GAME_PATHS[(1, wk)]
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                ps.assert_no_runtime_errors()
                fp = collect_level_fingerprint(ps.page, 1, wk)
                self.assertIn(
                    "1f",
                    fp["taalniveau"].lower(),
                    f"{rel}: expected 1F taalniveau, got {fp['taalniveau']!r}",
                )
                self.assertTrue(
                    fp["scaffolding"].get("hintsEnabled") is True,
                    f"{rel}: N1 must enable hintsEnabled=True, got {fp['scaffolding']!r}",
                )
                self.assertTrue(
                    fp["scaffolding"].get("readAloud") is True,
                    f"{rel}: N1 must enable readAloud=True, got {fp['scaffolding']!r}",
                )
                self.assertTrue(
                    fp["has_scaffolding_ui"],
                    f"{rel}: N1 must expose visible hint/read-aloud scaffolding UI",
                )
                self.assertGreaterEqual(
                    len(fp["normalized_tokens"]),
                    15,
                    f"{rel}: insufficient stage/explanation prose tokens",
                )
                self.assertGreater(
                    fp["mean_sentence_words"],
                    0.0,
                    f"{rel}: N1 stage must contain measurable Dutch sentences",
                )
                self.assertLessEqual(
                    fp["mean_sentence_words"],
                    15.5,
                    f"{rel}: N1 mean sentence length {fp['mean_sentence_words']} exceeds 15.5 words",
                )
                jargon = _N4_JARGON_RE.search(fp["stage_text"])
                self.assertIsNone(
                    jargon,
                    f"{rel}: unguided N4 jargon found in N1 stage text: {jargon.group(0) if jargon else ''!r}",
                )
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A6", features=("F12",))
    def test_t2_a6_n3_ai_flawless_phishing_and_bpv_depth_all_weeks(self) -> None:
        for wk in WEEKS:
            rel = GAME_PATHS[(3, wk)]
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                fp = collect_level_fingerprint(ps.page, 3, wk)
                self.assertIn(
                    "2f",
                    fp["taalniveau"].lower(),
                    f"{rel}: expected 2F taalniveau for N3, got {fp['taalniveau']!r}",
                )
                mbo_raad = str(fp["frameworks"].get("mboRaad", ""))
                self.assertRegex(
                    mbo_raad,
                    re.compile(r"(?:\b|4\.[12]\s*-?\s*)B\b", re.IGNORECASE),
                    f"{rel}: N3 frameworks.mboRaad must declare MBO Raad level B, got {mbo_raad!r}",
                )
                for pat in WEEK_LEVEL_EXPECTATIONS[wk][3]:
                    self.assertRegex(
                        fp["full_text"],
                        re.compile(pat, re.IGNORECASE),
                        f"{rel}: N3 missing expected BPV/level content matching {pat!r}",
                    )
                if wk == 1:
                    self.assertRegex(
                        fp["full_text"],
                        re.compile(r"\b(ai|kunstmatige\s+intelligentie|generatieve)\b", re.IGNORECASE),
                        f"{rel}: Week 1 N3 must address AI-generated phishing",
                    )
                    self.assertRegex(
                        fp["full_text"],
                        re.compile(r"(spelfout|foutloo?s|foutloze|social\s+engineering)", re.IGNORECASE),
                        f"{rel}: Week 1 N3 must address zero-typos phishing / social engineering",
                    )
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A6", features=("F12",))
    def test_t2_a6_n4_smtp_rbac_deepfake_soc_ap72h_and_reduced_scaffolding(self) -> None:
        for wk in WEEKS:
            # Read N1 maxHints dynamically for fair relative comparison
            with open_page(
                self.browser,
                self.server.url(GAME_PATHS[(1, wk)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps1:
                n1_max = int(
                    ps1.page.evaluate(
                        "() => (window.GAME_CONFIG && window.GAME_CONFIG.scaffolding && window.GAME_CONFIG.scaffolding.maxHints) || 0"
                    )
                )
                ps1.assert_no_runtime_errors()

            rel4 = GAME_PATHS[(4, wk)]
            with open_page(
                self.browser,
                self.server.url(rel4),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps4:
                fp4 = collect_level_fingerprint(ps4.page, 4, wk)
                self.assertIn(
                    "3f",
                    fp4["taalniveau"].lower(),
                    f"{rel4}: expected 3F taalniveau for N4, got {fp4['taalniveau']!r}",
                )
                n4_scaf = fp4["scaffolding"]
                n4_max = int(n4_scaf.get("maxHints", 0) or 0)
                reduced = (not bool(n4_scaf.get("hintsEnabled"))) or (n4_max < n1_max)
                self.assertTrue(
                    reduced,
                    f"{rel4}: N4 scaffolding ({n4_scaf!r}) is not strictly reduced vs N1 maxHints={n1_max}",
                )
                for pat in WEEK_LEVEL_EXPECTATIONS[wk][4]:
                    self.assertRegex(
                        fp4["full_text"],
                        re.compile(pat, re.IGNORECASE),
                        f"{rel4}: N4 missing expected advanced content matching {pat!r}",
                    )
                ps4.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A6", features=("F12",))
    def test_t2_a6_clone_rejection_and_unique_20_game_payloads(self) -> None:
        # 1. Verify all 20 canonical game files exist & expose distinct (level, week) + distinct task hashes
        all_week_hashes: dict[int, set[str]] = {w: set() for w in WEEKS}
        global_hashes: set[str] = set()
        fps_w1: dict[int, dict[str, Any]] = {}

        for wk in WEEKS:
            for lvl in LEVELS:
                rel = GAME_PATHS[(lvl, wk)]
                self.assertTrue((self.root / rel).is_file(), f"Missing canonical game file: {rel}")
                with open_page(
                    self.browser,
                    self.server.url(rel),
                    block_external=True,
                    viewport=VIEWPORT_DESKTOP,
                ) as ps:
                    ps.assert_no_runtime_errors()
                    if wk == 1:
                        fp = collect_level_fingerprint(ps.page, lvl, wk)
                        fps_w1[lvl] = fp
                        thash = fp["tasks_hash"]
                    else:
                        cfg = ps.page.evaluate("() => window.GAME_CONFIG || null")
                        self.assertIsInstance(cfg, dict, f"{rel}: window.GAME_CONFIG missing")
                        self.assertEqual(cfg.get("level"), lvl, f"{rel}: GAME_CONFIG.level mismatch")
                        self.assertEqual(cfg.get("week"), wk, f"{rel}: GAME_CONFIG.week mismatch")
                        tasks = cfg.get("tasks")
                        self.assertIsInstance(tasks, list, f"{rel}: GAME_CONFIG.tasks must be a list")
                        self.assertGreater(len(tasks), 0, f"{rel}: GAME_CONFIG.tasks is empty")
                        thash = hashlib.sha256(
                            json.dumps(tasks, sort_keys=True, ensure_ascii=False).encode("utf-8")
                        ).hexdigest()
                    all_week_hashes[wk].add(thash)
                    global_hashes.add(thash)

        for wk in WEEKS:
            self.assertEqual(
                len(all_week_hashes[wk]),
                4,
                f"Week {wk} must have 4 distinct level task payloads across N1..N4, found {len(all_week_hashes[wk])}",
            )
        self.assertEqual(
            len(global_hashes),
            20,
            f"Expected 20 globally distinct task payloads across 4 levels x 5 weeks, found {len(global_hashes)}",
        )

        # 2. Positive check + negative clone-rejection guard
        assert_four_level_differentiation(1, fps_w1)
        cloned_fps = {1: fps_w1[1], 2: fps_w1[1], 3: fps_w1[1], 4: fps_w1[1]}
        with self.assertRaises(AssertionError):
            assert_four_level_differentiation(1, cloned_fps)

    @e2e_meta(tier=2, area="A6", features=("F12", "F13"))
    def test_t2_a6_portal_non_sequential_level_switching_consistency(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            ps.page.locator(sel_tab("lessen")).first.click()
            for lvl in (4, 1, 3, 2, 4, 1):
                ps.page.locator(sel_level(lvl)).first.click()
                ps.page.wait_for_timeout(100)

                visible_cards = sum(
                    1 for wk in WEEKS if ps.page.locator(sel_week(wk)).first.is_visible()
                )
                self.assertEqual(visible_cards, 5, f"Expected 5 visible cards on level {lvl}")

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
                        self.assertIsNotNone(m)
                        assert m is not None
                        resolved_url = urllib.parse.urljoin(ps.page.url, href)
                        parsed_page = urllib.parse.urlsplit(ps.page.url)
                        parsed_resolved = urllib.parse.urlsplit(resolved_url)
                        self.assertEqual(
                            (parsed_resolved.scheme, parsed_resolved.netloc),
                            (parsed_page.scheme, parsed_page.netloc),
                            f"Launcher {lid} href must stay same-origin: {resolved_url!r}",
                        )
                        resolved = parsed_resolved.path.lstrip("/")
                        self.assertEqual(resolved, GAME_PATHS[(int(m.group(1)), int(m.group(2)))])

                self.assertEqual(
                    visible_ids,
                    {f"n{lvl}-w{wk}" for wk in WEEKS},
                    f"Stale or mismatched launch buttons after switching to level {lvl}: {visible_ids}",
                )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A6", features=("F03", "F12"))
    def test_t2_a6_n1_read_aloud_graceful_when_speech_synthesis_unavailable(self) -> None:
        ctx = self.browser.new_context(viewport=VIEWPORT_DESKTOP)
        try:
            ctx.add_init_script(
                'Object.defineProperty(window, "speechSynthesis", { value: undefined, configurable: true });'
            )
            with open_page(
                ctx,
                self.server.url(GAME_PATHS[(1, 1)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                ps.assert_no_runtime_errors()
                assert_game_shell_contract(ps.page, expected_level=1, expected_week=1)

                read_btn = ps.page.locator(
                    '[data-btn-read-aloud], [data-read-aloud], '
                    'button[aria-label*="lees voor" i], button[aria-label*="voorlees" i], '
                    'button:has-text("Lees voor"), button:has-text("Voorlezen")'
                ).first
                if read_btn.count() > 0 and read_btn.is_visible() and read_btn.is_enabled():
                    read_btn.click()
                    ps.page.wait_for_timeout(150)
                ps.assert_no_runtime_errors()
        finally:
            self.browser._forget_context(ctx)
            ctx.close()


# =============================================================================
# CLASS 4: AREA A7 BOUNDARIES — IPAD, FILE://, STORAGE, REDUCED MOTION & AUDIO (6 TESTS)
# =============================================================================


class TestTier2A7VisualA11yOfflineBoundaries(_PortalBoundaryMixin, unittest.TestCase):
    """Tier 2 Area A7: iPad portrait, file:// offline, SafeStorage faults, embed+fault, reduced-motion & audio."""

    @e2e_meta(tier=2, area="A7", features=("F02",))
    def test_t2_a7_ipad_portrait_touch_targets_and_overflow(self) -> None:
        targets = (
            "index.html",
            "docent.html",
            GAME_PATHS[(1, 1)],
            GAME_PATHS[(2, 2)],
            GAME_PATHS[(3, 4)],
            GAME_PATHS[(4, 5)],
        )
        for rel in targets:
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_IPAD,
                has_touch=True,
            ) as ps:
                assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                assert_min_touch_targets(ps.page, min_px=44)
                assert_no_hover_only_clues(ps.page)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A7", features=("F06",))
    def test_t2_a7_offline_file_scheme_and_zero_external_refs_all_20_games(self) -> None:
        for rel_path in GAME_PATHS.values():
            path = self.root / rel_path
            self.assertTrue(path.is_file(), f"Missing standalone game: {path}")
            assert_zero_external_asset_refs_in_html(
                path.read_text(encoding="utf-8"),
                source_name=rel_path,
                allow_relative_local=False,
            )

        for lvl, wk in ((1, 1), (4, 5)):
            file_uri = (self.root / GAME_PATHS[(lvl, wk)]).resolve().as_uri()
            with open_page(
                self.browser,
                file_uri,
                block_external=True,
                allow_file_scheme=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                ps.assert_no_runtime_errors()
                assert_game_shell_contract(ps.page, expected_level=lvl, expected_week=wk)
                assert_rocva_palette_present(ps.page)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A7", features=("F03",))
    def test_t2_a7_safestorage_security_error_getter_and_methods_in_games(self) -> None:
        gs = DOM_SELECTORS["game"]
        for lvl, wk in ((2, 1), (3, 2)):
            code = generate_verify_code(lvl, wk, 90, "Sanne de Vries")
            for mode in ("getter", "methods"):
                with open_page(
                    self.browser,
                    self.server.url(GAME_PATHS[(lvl, wk)]),
                    block_external=True,
                    stub_storage_error=mode,
                    viewport=VIEWPORT_DESKTOP,
                ) as ps:
                    ps.assert_no_runtime_errors()
                    assert_game_shell_contract(ps.page, expected_level=lvl, expected_week=wk)

                    probe_out = ps.page.evaluate(
                        """({ lvl, wk, code }) => {
                            const ss = window.ROCvACyber.SafeStorage;
                            ss.set('e2e_probe', { v: 42 });
                            const got = ss.get('e2e_probe', null);
                            ss.remove('e2e_probe');
                            const afterRemove = ss.get('e2e_probe', 'fallback');
                            ss.saveGameResult({
                                level: lvl,
                                week: wk,
                                score: 90,
                                passed: true,
                                code,
                                studentName: 'Sanne de Vries',
                                completedAt: '2026-12-02T08:00:00Z',
                            });
                            const prog = ss.loadProgress();
                            return { got, afterRemove, hasProgress: prog !== null && typeof prog === 'object' };
                        }""",
                        {"lvl": lvl, "wk": wk, "code": code},
                    )
                    self.assertEqual(probe_out["got"], {"v": 42})
                    self.assertEqual(probe_out["afterRemove"], "fallback")
                    self.assertTrue(probe_out["hasProgress"])

                    ps.page.locator(gs["btn_mute"]).first.click()
                    ps.page.wait_for_timeout(80)
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A7", features=("F03",))
    def test_t2_a7_embed_mode_with_storage_fault_and_hidden_chrome(self) -> None:
        es = DOM_SELECTORS["embed"]
        gs = DOM_SELECTORS["game"]
        for lvl, wk in ((3, 1), (4, 5)):
            with open_page(
                self.browser,
                self.server.url(GAME_PATHS[(lvl, wk)], query={"embed": "true"}),
                block_external=True,
                stub_storage_error="getter",
                viewport=VIEWPORT_IPAD,
                has_touch=True,
            ) as ps:
                self.assertEqual(ps.page.locator(es["embed_root"]).count(), 1)
                self.assertTrue(
                    ps.page.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())")
                )
                hidden_els = ps.page.locator(es["hide_in_embed"])
                self.assertGreaterEqual(hidden_els.count(), 1)
                for idx in range(hidden_els.count()):
                    self.assertFalse(
                        hidden_els.nth(idx).is_visible(),
                        f"[data-hide-in-embed] #{idx} visible under ?embed=true + SecurityError",
                    )
                self.assertTrue(ps.page.locator(gs["game_root"]).first.is_visible())
                assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                assert_min_touch_targets(ps.page, min_px=44)
                ps.assert_no_runtime_errors()

        # Real <iframe> auto-embed combined with localStorage SecurityError (Safari/ITP / Canvas iframe)
        iframe_game_url = self.server.url(GAME_PATHS[(2, 1)])
        with open_page(
            self.browser,
            self.server.url("games/"),
            block_external=True,
            stub_storage_error="getter",
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            ps.page.evaluate(
                """(src) => new Promise((resolve, reject) => {
                    const iframe = document.createElement('iframe');
                    iframe.id = 'a7-storage-fault-iframe';
                    iframe.title = 'Canvas iframe SecurityError test';
                    iframe.width = '960';
                    iframe.height = '760';
                    iframe.onload = () => resolve(true);
                    iframe.onerror = () => reject(new Error('Failed to load game iframe'));
                    iframe.src = src;
                    document.body.appendChild(iframe);
                })""",
                iframe_game_url,
            )
            handle = ps.page.locator("#a7-storage-fault-iframe").element_handle()
            self.assertIsNotNone(handle, "Failed to mount iframe for SecurityError test")
            assert handle is not None
            frame = handle.content_frame()
            self.assertIsNotNone(frame, "content_frame() was None for SecurityError iframe test")
            assert frame is not None
            frame.wait_for_selector(gs["game_root"], state="visible", timeout=10000)

            direct_ls_err = frame.evaluate(
                """() => {
                    try {
                        window.localStorage.setItem('__e2e_direct_probe', '1');
                        window.localStorage.getItem('__e2e_direct_probe');
                        return null;
                    } catch (e) {
                        return (e && e.name) ? String(e.name) : String(e);
                    }
                }"""
            )
            self.assertEqual(
                direct_ls_err,
                "SecurityError",
                f"Expected direct window.localStorage inside <iframe> to throw SecurityError, got {direct_ls_err!r}",
            )
            self.assertEqual(frame.locator(es["embed_root"]).count(), 1)
            self.assertTrue(
                frame.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())"),
                "EmbedMode.isEmbed() returned False inside <iframe> under localStorage SecurityError",
            )
            hidden_in_frame = frame.locator(es["hide_in_embed"])
            self.assertGreaterEqual(hidden_in_frame.count(), 1)
            for idx in range(hidden_in_frame.count()):
                self.assertFalse(
                    hidden_in_frame.nth(idx).is_visible(),
                    f"[data-hide-in-embed] #{idx} visible inside <iframe> under SecurityError",
                )
            mem_roundtrip = frame.evaluate(
                """() => {
                    const ss = window.ROCvACyber.SafeStorage;
                    ss.set('e2e_iframe_a7', { ok: 1 });
                    const got = ss.get('e2e_iframe_a7', null);
                    ss.remove('e2e_iframe_a7');
                    const after = ss.get('e2e_iframe_a7', 'missing');
                    return { got, after };
                }"""
            )
            self.assertEqual(mem_roundtrip, {"got": {"ok": 1}, "after": "missing"})
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A7", features=("F02",))
    def test_t2_a7_prefers_reduced_motion_respected(self) -> None:
        targets = (
            "index.html",
            GAME_PATHS[(2, 2)],
            GAME_PATHS[(4, 4)],
        )
        for rel in targets:
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                reduced_motion=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                self.assertTrue(
                    ps.page.evaluate(
                        "() => window.matchMedia('(prefers-reduced-motion: reduce)').matches"
                    ),
                    f"{rel}: prefers-reduced-motion media query did not match",
                )
                motion_audit = ps.page.evaluate(
                    """() => {
                        let hasReducedMotionRule = false;
                        const checkCss = (txt) => {
                            if (/prefers-reduced-motion/i.test(txt || '')) hasReducedMotionRule = true;
                        };
                        for (const st of document.querySelectorAll('style')) checkCss(st.textContent);
                        const walk = (rules) => {
                            if (!rules) return;
                            for (const r of Array.from(rules)) {
                                checkCss(r.cssText);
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

                        const infiniteAnims = [];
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
                                infiniteAnims.push({
                                    tag: el.tagName.toLowerCase(),
                                    anim: cs.animationName,
                                    dur: cs.animationDuration,
                                });
                            }
                        }
                        return { hasReducedMotionRule, infiniteAnims };
                    }"""
                )
                self.assertTrue(
                    motion_audit["hasReducedMotionRule"],
                    f"{rel}: CSS must declare a @media (prefers-reduced-motion: reduce) rule",
                )
                self.assertEqual(
                    motion_audit["infiniteAnims"],
                    [],
                    f"{rel}: unpaused infinite CSS animation(s) active under prefers-reduced-motion: "
                    f"{motion_audit['infiniteAnims']}",
                )
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A7", features=("F03",))
    def test_t2_a7_web_audio_unavailable_or_blocked_graceful_fallback(self) -> None:
        gs = DOM_SELECTORS["game"]
        ctx = self.browser.new_context(viewport=VIEWPORT_DESKTOP)
        try:
            ctx.add_init_script(
                """(() => {
                    try { delete window.AudioContext; } catch (_) {}
                    try { delete window.webkitAudioContext; } catch (_) {}
                    Object.defineProperty(window, 'AudioContext', { value: undefined, configurable: true });
                    Object.defineProperty(window, 'webkitAudioContext', { value: undefined, configurable: true });
                })();"""
            )
            with open_page(
                ctx,
                self.server.url(GAME_PATHS[(1, 1)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=1, expected_week=1)
                ps.page.evaluate(
                    """() => {
                        window.ROCvACyber.SoundFX.init();
                        for (const t of ['click', 'inspect', 'success', 'error', 'alert', 'ring', 'fanfare']) {
                            window.ROCvACyber.SoundFX.play(t);
                        }
                    }"""
                )
                m0 = ps.page.evaluate("() => window.ROCvACyber.SoundFX.isMuted()")
                ps.page.locator(gs["btn_mute"]).first.click()
                ps.page.wait_for_timeout(80)
                m1 = ps.page.evaluate("() => window.ROCvACyber.SoundFX.isMuted()")
                self.assertEqual(m1, not m0)
                ps.page.locator(gs["btn_mute"]).first.click()
                ps.page.wait_for_timeout(80)
                m2 = ps.page.evaluate("() => window.ROCvACyber.SoundFX.isMuted()")
                self.assertEqual(m2, m0)
                ps.assert_no_runtime_errors()
        finally:
            self.browser._forget_context(ctx)
            ctx.close()


# =============================================================================
# CLASS 5: AREA A8 BOUNDARIES — VERIFIER NEGATIVE/XSS, ALL 20 EMBEDS & README (6 TESTS)
# =============================================================================


class TestTier2A8TeacherHubBoundaries(_PortalBoundaryMixin, unittest.TestCase):
    """Tier 2 Area A8: Forged/out-of-range/empty/XSS verifier checks, 20 embeds under fault & README."""

    @e2e_meta(tier=2, area="A8", features=("F04", "F14"))
    def test_t2_a8_verificatiecode_checker_rejects_tampered_checksum_and_wrong_name(self) -> None:
        vec0 = VERIFY_CODE_GOLDEN_VECTORS[0]  # ROCVA-N1-W1-80-87E7 / Sanne de Vries
        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            # First establish a valid state so we prove subsequent tampered inputs replace/clear it
            ok_text, _ = _submit_verify_form(ps.page, vec0["expected"], vec0["name"])
            self.assertTrue(
                _is_verifier_valid(ok_text),
                f"Baseline golden vector should pass before tampered checks: {ok_text!r}",
            )

            tampered_cases = (
                ("checksum-1hex-flip", "ROCVA-N1-W1-80-87E8", "Sanne de Vries"),
                ("wrong-student-name", "ROCVA-N1-W1-80-87E7", "Piet Jansen"),
                ("tampered-score", "ROCVA-N1-W1-100-87E7", "Sanne de Vries"),
                ("tampered-level-week", "ROCVA-N4-W5-80-87E7", "Sanne de Vries"),
            )
            for label, code, name in tampered_cases:
                res_text, _ = _submit_verify_form(ps.page, code, name)
                self.assertTrue(
                    _is_verifier_rejected(res_text),
                    f"Tampered case {label} ({code} / {name!r}) must be explicitly rejected, got: {res_text!r}",
                )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A8", features=("F04", "F14"))
    def test_t2_a8_verificatiecode_checker_rejects_out_of_range_scores_and_ids(self) -> None:
        student = "Sanne de Vries"
        forged_cases = [
            ("score-79-exact-hash", f"ROCVA-N1-W1-79-{_raw_fnv1a_forged_checksum(1, 1, 79, student)}"),
            ("score-0-exact-hash", f"ROCVA-N1-W1-0-{_raw_fnv1a_forged_checksum(1, 1, 0, student)}"),
            ("score-101-exact-hash", f"ROCVA-N1-W1-101-{_raw_fnv1a_forged_checksum(1, 1, 101, student)}"),
            ("level-0-exact-hash", f"ROCVA-N0-W1-85-{_raw_fnv1a_forged_checksum(0, 1, 85, student)}"),
            ("level-5-exact-hash", f"ROCVA-N5-W1-85-{_raw_fnv1a_forged_checksum(5, 1, 85, student)}"),
            ("week-0-exact-hash", f"ROCVA-N1-W0-85-{_raw_fnv1a_forged_checksum(1, 0, 85, student)}"),
            ("week-6-exact-hash", f"ROCVA-N1-W6-85-{_raw_fnv1a_forged_checksum(1, 6, 85, student)}"),
            ("leading-zero-level", "ROCVA-N01-W1-80-87E7"),
            ("malformed-garbage", "NIET-EEN-CODE"),
        ]
        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            for label, code in forged_cases:
                res_text, native_valid = _submit_verify_form(ps.page, code, student)
                self.assertFalse(
                    _is_verifier_valid(res_text),
                    f"Out-of-range/malformed case {label} ({code!r}) must never validate, got: {res_text!r}",
                )
                self.assertTrue(
                    _is_verifier_rejected(res_text) or not native_valid,
                    f"Out-of-range/malformed case {label} ({code!r}) must be rejected or fail HTML5 validation, got: {res_text!r}",
                )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A8", features=("F04", "F14"))
    def test_t2_a8_verificatiecode_checker_rejects_empty_and_whitespace_name(self) -> None:
        valid_code = VERIFY_CODE_GOLDEN_VECTORS[0]["expected"]
        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            # Empty name: either explicit rejection OR native HTML5 required constraint blocking valid result
            res_empty, valid_empty = _submit_verify_form(ps.page, valid_code, "")
            self.assertFalse(
                _is_verifier_valid(res_empty),
                f"Empty name must never validate: {res_empty!r}",
            )
            self.assertTrue(
                _is_verifier_rejected(res_empty) or not valid_empty,
                f"Empty name must either display rejection or fail HTML5 constraint validation: {res_empty!r}",
            )

            # Whitespace-only & BOM-only names MUST be rejected explicitly or blocked by HTML5 pattern validation
            for label, bad_name in (("spaces-tabs", "   \t  "), ("bom-spaces", "\ufeff   ")):
                res_ws, valid_ws = _submit_verify_form(ps.page, valid_code, bad_name)
                self.assertFalse(
                    _is_verifier_valid(res_ws),
                    f"Whitespace name ({label}) must never validate, got: {res_ws!r}",
                )
                self.assertTrue(
                    _is_verifier_rejected(res_ws) or not valid_ws,
                    f"Whitespace name ({label}) must be explicitly rejected or fail HTML5 constraint validation, got: {res_ws!r}",
                )

            # Empty code with valid name
            res_empty_code, valid_empty_code = _submit_verify_form(ps.page, "", "Sanne de Vries")
            self.assertFalse(
                _is_verifier_valid(res_empty_code),
                f"Empty code must never validate: {res_empty_code!r}",
            )
            self.assertTrue(
                _is_verifier_rejected(res_empty_code) or not valid_empty_code,
                f"Empty code must either display rejection or fail HTML5 constraint validation: {res_empty_code!r}",
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A8", features=("F04", "F14"))
    def test_t2_a8_verificatiecode_checker_xss_payload_safely_escaped(self) -> None:
        ds = DOM_SELECTORS["docent"]
        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            dialogs: list[str] = []

            def _on_dialog(dialog: Any) -> None:
                dialogs.append(dialog.message)
                try:
                    dialog.dismiss()
                except Exception:
                    pass

            ps.page.on("dialog", _on_dialog)
            ps.page.evaluate("() => { window.__xss_hit = false; }")

            xss_cases = (
                (VERIFY_CODE_GOLDEN_VECTORS[8]["expected"], VERIFY_CODE_GOLDEN_VECTORS[8]["name"], True),
                ("ROCVA-N1-W1-80-87E7", '<img src=x onerror="window.__xss_hit=true">', False),
                ('<svg onload="window.__xss_hit=true">', "Sanne de Vries", False),
            )
            for code, name, expect_valid in xss_cases:
                res_text, native_valid = _submit_verify_form(ps.page, code, name)
                self.assertFalse(
                    ps.page.evaluate("() => Boolean(window.__xss_hit)"),
                    f"XSS payload executed for code={code!r}, name={name!r}",
                )
                self.assertEqual(dialogs, [], f"Unexpected alert/dialog fired: {dialogs!r}")
                injected_nodes = ps.page.locator(
                    f'{ds["verify_result"]} script, '
                    f'{ds["verify_result"]} img[onerror], '
                    f'{ds["verify_result"]} svg[onload]'
                ).count()
                self.assertEqual(
                    injected_nodes,
                    0,
                    f"Unescaped HTML/XSS node injected into [data-verify-result] for {code!r} / {name!r}",
                )
                if expect_valid:
                    self.assertTrue(
                        _is_verifier_valid(res_text),
                        f"Expected valid golden XSS-named vector {code!r} / {name!r} to verify cleanly, got: {res_text!r}",
                    )
                else:
                    self.assertFalse(
                        _is_verifier_valid(res_text),
                        f"Invalid XSS payload case {code!r} / {name!r} must NOT validate, got: {res_text!r}",
                    )
                    self.assertTrue(
                        _is_verifier_rejected(res_text) or not native_valid,
                        f"Invalid XSS payload case {code!r} / {name!r} must be rejected or blocked by HTML5 validation, got: {res_text!r}",
                    )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A8", features=("F14",))
    def test_t2_a8_embed_generator_all_20_combinations_and_storage_fault(self) -> None:
        ds = DOM_SELECTORS["docent"]
        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            stub_storage_error="getter",
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            snippets: list[str] = []
            for lvl in LEVELS:
                for wk in WEEKS:
                    _set_embed_control(ps.page, ds["embed_level"], lvl)
                    _set_embed_control(ps.page, ds["embed_week"], wk)
                    snippet = _read_field_or_text(ps.page, ds["embed_code"])
                    self.assertIn("https://", snippet.lower())
                    self.assertIn(GAME_PATHS[(lvl, wk)], snippet)
                    self.assertIn("embed=true", snippet)
                    self.assertRegex(
                        snippet,
                        re.compile(r'title\s*=\s*["\'][^"\']+["\']', re.IGNORECASE),
                        f"Embed snippet for N{lvl}-W{wk} missing accessible non-empty title attribute",
                    )
                    chk = check_canvas_html_allowlist(
                        snippet,
                        source_name=f"embed-n{lvl}-w{wk}",
                        allow_document_head=False,
                    )
                    self.assertTrue(
                        chk.ok,
                        f"Embed snippet for N{lvl}-W{wk} failed Canvas allowlist: {chk.issues}",
                    )
                    snippets.append(snippet)

            self.assertEqual(
                len(set(snippets)),
                20,
                f"Expected 20 unique Canvas embed snippets across N1-N4 x W1-W5, got {len(set(snippets))}",
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A8", features=("F14",))
    def test_t2_a8_readme_no_broken_relative_links_or_placeholders(self) -> None:
        readme_path = self.root / "README.md"
        self.assertTrue(readme_path.is_file(), f"Missing README.md at {readme_path}")
        raw_text = readme_path.read_text(encoding="utf-8")

        # Strip fenced code blocks before auditing markdown links
        no_code = re.sub(r"```[\s\S]*?```", "", raw_text)
        broken_links: list[str] = []
        for m in re.finditer(r"(?<!!)\[[^\]]+\]\(([^)]+)\)", no_code):
            raw_target = m.group(1).strip()
            if raw_target.startswith("<"):
                end_angle = raw_target.find(">")
                target = raw_target[1:end_angle].strip() if end_angle != -1 else raw_target.strip("<>")
            else:
                target = re.split(r"\s+", raw_target, maxsplit=1)[0].strip()
            if not target or target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            if any(ch in target for ch in ("<", ">", "{", "}", "*")):
                continue
            rel = urllib.parse.urlsplit(target).path.lstrip("/")
            if not rel:
                continue
            if not (self.root / rel).exists():
                broken_links.append(target)
        self.assertEqual(
            broken_links,
            [],
            f"README.md contains broken relative link(s): {broken_links}",
        )

        for placeholder_pat in (
            r"\b(TODO|FIXME|TBD)\b",
            r"Lorem\s+ipsum",
            r"\[NAAM\s+VAN\s+HET\s+KD-BESTAND",
        ):
            m = re.search(placeholder_pat, raw_text, re.IGNORECASE)
            self.assertIsNone(
                m,
                f"README.md contains unresolved placeholder matching {placeholder_pat!r}",
            )

        for pat in _EXTENDED_FORBIDDEN_NON_DUTCH_AGENCIES:
            m = re.search(pat, raw_text, re.IGNORECASE)
            self.assertIsNone(
                m,
                f"README.md contains forbidden non-Dutch agency matching {pat!r}",
            )
