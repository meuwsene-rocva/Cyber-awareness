"""Tier 1 Opaque-Box E2E Tests — Portal, Curriculum, 4-Level Differentiation, Visual/A11y/Offline & Teacher Hub.

Covers Feature Areas:
- A1: Online Portal (`index.html`), 5-Week Navigation, Repo Hygiene, Voortgangspaspoort (F01, F13) — 5 tests
- A2: Dutch Explanations, 3 Pillars, 6 Basisregels, 9 Red Flags + AI Warning, 8-Step Plan, 13 Meldpunten, 16+ Incidents (F05, F13) — 5 tests
- A6: True 4-Level MBO Differentiation N1-N4 across Portal & Weeks 1-5 (F12, F13) — 6 tests
- A7: ROCvA Visual Craft, Zero-CDN Offline, Touch/No-Hover, Embed Mode, Web Audio Mute, Keyboard Focus (F02, F03, F06) — 6 tests
- A8: Teacher Hub (`docent.html`), Alignment Matrix, Canvas Embed Generator, Verificatiecode-Checker, README.md (F04, F14) — 5 tests

Zero import-time side effects: no file I/O, no sockets, no Playwright imports on module import.
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any
import unittest
import urllib.parse
import urllib.request

from tests.e2e.helpers import (
    DOM_SELECTORS,
    E2EBrowserSession,
    EXPECTED_CURRICULUM_FACTS,
    GAME_PATHS,
    LEVELS,
    StaticSiteServer,
    VALID_PORTAL_TABS,
    VERIFY_CODE_GOLDEN_VECTORS,
    VIEWPORT_DESKTOP,
    WEEKS,
    assert_four_level_differentiation,
    assert_has_rich_graphics,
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
    get_project_root,
    match_curriculum_items,
    open_page,
    sel_launch,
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


class _PortalBrowserMixin:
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
# OPAQUE-BOX DOM INTERACTION HELPERS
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
    """Switch to portal tab `tab_name`, expand any `<details>`, and return `<main>` text."""
    page.locator(sel_tab(tab_name)).first.click()
    page.wait_for_timeout(120)
    _expand_main_details(page)
    return page.locator("main").inner_text()


def _read_field_or_text(page: Any, selector: str) -> str:
    """Read `.value` for form fields or `.textContent`/`.innerText` for code/pre blocks."""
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
    """Set `[data-embed-level]` or `[data-embed-week]` regardless of select/input/button UI."""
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
        # Container wrapping child buttons/radios OR direct segmented controls matching selector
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
    page.wait_for_timeout(80)


def _submit_verify_form(page: Any, code: str, name: str) -> str:
    """Fill and submit the Teacher Hub Verificatiecode-Checker form and return result text."""
    ds = DOM_SELECTORS["docent"]
    page.locator(ds["verify_code_input"]).first.fill(code)
    page.locator(ds["verify_name_input"]).first.fill(name)
    page.locator(ds["verify_submit"]).first.click()
    page.wait_for_timeout(120)
    return page.locator(ds["verify_result"]).first.inner_text().strip()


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
        bool(_VALID_RESULT_POS_RE.search(result_text))
        and not bool(_VALID_RESULT_NEG_RE.search(result_text)),
        f"Expected valid verification message for {context}, got: {result_text!r}",
    )
    tc.assertRegex(
        result_text,
        re.compile(rf"(niveau\s*{level}\b|\bn{level}\b)", re.IGNORECASE),
        f"Valid verifier output missing decoded level {level} for {context}: {result_text!r}",
    )
    tc.assertRegex(
        result_text,
        re.compile(rf"(week\s*{week}\b|\bw{week}\b)", re.IGNORECASE),
        f"Valid verifier output missing decoded week {week} for {context}: {result_text!r}",
    )
    tc.assertRegex(
        result_text,
        re.compile(rf"\b{score}\s*%?"),
        f"Valid verifier output missing decoded score {score} for {context}: {result_text!r}",
    )


def _check_keyboard_tab_focus(
    page: Any,
    *,
    max_tabs: int,
    min_distinct: int,
    label: str,
) -> None:
    """Press real Tab key repeatedly, confirming focus moves without traps and shows visible focus rings."""
    focused_keys: list[str] = []
    seen_keys: set[str] = set()
    missing_rings: list[str] = []

    for _ in range(max_tabs):
        page.keyboard.press("Tab")
        page.wait_for_timeout(40)
        info = page.evaluate(
            """() => {
                const el = document.activeElement;
                if (!el || el === document.body || el === document.documentElement) {
                    return null;
                }
                const st = getComputedStyle(el);
                const rect = el.getBoundingClientRect();
                const outlineW = parseFloat(st.outlineWidth || '0') || 0;
                const hasOutline = st.outlineStyle !== 'none' && outlineW >= 1;
                const hasShadow = Boolean(st.boxShadow && st.boxShadow !== 'none');
                const dataSig = Array.from(el.attributes)
                    .filter(a => a.name.startsWith('data-') || a.name === 'id' || a.name === 'href')
                    .map(a => `${a.name}=${a.value}`)
                    .sort()
                    .join('|');
                return {
                    tag: el.tagName.toLowerCase(),
                    text: (el.innerText || el.getAttribute('aria-label') || el.value || '').trim().slice(0, 40),
                    key: `${el.tagName}:${dataSig}:${(el.innerText || '').trim().slice(0, 24)}`,
                    visible: rect.width > 0 && rect.height > 0 && st.visibility !== 'hidden',
                    hasOutline,
                    hasShadow,
                    outline: `${st.outlineStyle} ${st.outlineWidth}`,
                    boxShadow: st.boxShadow,
                };
            }"""
        )
        if info is None or not info["visible"]:
            continue
        if info["key"] not in seen_keys:
            seen_keys.add(info["key"])
            focused_keys.append(info["key"])
        if not (info["hasOutline"] or info["hasShadow"]):
            missing_rings.append(
                f"<{info['tag']}> {info['text']!r} (outline={info['outline']!r}, boxShadow={info['boxShadow']!r})"
            )

    if len(focused_keys) < min_distinct:
        raise AssertionError(
            f"{label}: expected >= {min_distinct} distinct keyboard-focusable controls via Tab, "
            f"reached only {len(focused_keys)}: {focused_keys}"
        )
    if missing_rings:
        raise AssertionError(
            f"{label}: visible focus indicator missing on focused control(s):\n  - "
            + "\n  - ".join(missing_rings[:8])
        )


def _gitignore_ignores_agents(gitignore_text: str) -> bool:
    """Evaluate `.gitignore` lines in order to verify `.agents` is ignored and not re-included."""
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
# CLASS 1: AREA A1 — ONLINE PORTAL & REPO HYGIENE (5 TESTS)
# =============================================================================


class TestTier1A1Portal(_PortalBrowserMixin, unittest.TestCase):
    """Tier 1 Area A1: Static root hygiene, online portal, 5-week roadmap, tabs & paspoort."""

    @e2e_meta(tier=1, area="A1", features=("F01",))
    def test_t1_a1_repo_hygiene_gitignore_and_nojekyll(self) -> None:
        gitignore_path = self.root / ".gitignore"
        nojekyll_path = self.root / ".nojekyll"
        self.assertTrue(gitignore_path.is_file(), f"Missing .gitignore at {gitignore_path}")
        self.assertTrue(nojekyll_path.is_file(), f"Missing .nojekyll at {nojekyll_path}")

        gitignore_text = gitignore_path.read_text(encoding="utf-8")
        self.assertTrue(
            _gitignore_ignores_agents(gitignore_text),
            ".gitignore must actively ignore .agents/ (and not re-include it via !.agents)",
        )
        self.assertTrue((self.root / "index.html").is_file(), "Missing root index.html")
        self.assertTrue((self.root / "docent.html").is_file(), "Missing root docent.html")

    @e2e_meta(tier=1, area="A1", features=("F13",))
    def test_t1_a1_portal_loads_with_document_contract_and_zero_errors(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            ps.assert_no_runtime_errors()
            assert_html_document_contract(ps.page)
            assert_no_horizontal_overflow(ps.page)

            for lvl in LEVELS:
                btn = ps.page.locator(sel_level(lvl)).first
                self.assertGreater(btn.count(), 0, f"Missing level selector {sel_level(lvl)}")
                self.assertTrue(btn.is_visible(), f"Level selector {sel_level(lvl)} not visible")

            for tab in sorted(VALID_PORTAL_TABS):
                tbtn = ps.page.locator(sel_tab(tab)).first
                self.assertGreater(tbtn.count(), 0, f"Missing portal tab {sel_tab(tab)}")
                self.assertTrue(tbtn.is_visible(), f"Portal tab {sel_tab(tab)} not visible")

            page_text = (
                ps.page.locator("header").first.inner_text()
                + "\n"
                + ps.page.locator("main").first.inner_text()
            )
            self.assertRegex(
                page_text,
                re.compile(r"cyber|awareness|westpoort|rocva|mbo", re.IGNORECASE),
                "Portal header/main must identify Cyber Awareness MBO / ROCvA Westpoort",
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A1", features=("F13",))
    def test_t1_a1_five_week_roadmap_cards_and_launch_links(self) -> None:
        week_topic_patterns = {
            1: r"(phishing|smishing|quishing|misleiding)",
            2: r"(wachtwoord|account|2fa|kopieid)",
            3: r"(fraude|geldezel|deepfake|webshop|whatsapp|ai)",
            4: r"(ransomware|update|netwerk|wi-?fi|byod)",
            5: r"(crisis|examen|meldpunt|privacy|welzijn|stappenplan|response)",
        }
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            ps.page.locator(sel_tab("lessen")).first.click()
            ps.page.locator(sel_level(2)).first.click()
            ps.page.wait_for_timeout(120)

            launch_button_without_href = False
            for wk in WEEKS:
                card = ps.page.locator(sel_week(wk)).first
                self.assertGreater(card.count(), 0, f"Missing week card {sel_week(wk)}")
                self.assertTrue(card.is_visible(), f"Week card {sel_week(wk)} not visible")
                card_text = card.inner_text().strip()
                self.assertGreaterEqual(
                    len(card_text),
                    20,
                    f"Week {wk} card has insufficient Dutch summary text: {card_text!r}",
                )
                self.assertRegex(
                    card_text,
                    re.compile(week_topic_patterns[wk], re.IGNORECASE),
                    f"Week {wk} card missing expected theme keywords: {card_text!r}",
                )

                launcher = ps.page.locator(sel_launch(2, wk)).first
                self.assertGreater(launcher.count(), 0, f"Missing launcher {sel_launch(2, wk)}")
                self.assertTrue(launcher.is_visible(), f"Launcher {sel_launch(2, wk)} not visible")

                href = launcher.get_attribute("href")
                if href:
                    resolved = urllib.parse.urljoin(ps.page.url, href)
                    parsed_page = urllib.parse.urlsplit(ps.page.url)
                    parsed_resolved = urllib.parse.urlsplit(resolved)
                    self.assertEqual(
                        (parsed_resolved.scheme, parsed_resolved.netloc),
                        (parsed_page.scheme, parsed_page.netloc),
                        f"Launcher {sel_launch(2, wk)} href must stay same-origin: {resolved!r}",
                    )
                    rel_path = parsed_resolved.path.lstrip("/")
                    self.assertEqual(
                        rel_path,
                        GAME_PATHS[(2, wk)],
                        f"Launcher {sel_launch(2, wk)} href resolved to {rel_path!r}, expected {GAME_PATHS[(2, wk)]!r}",
                    )
                    with urllib.request.urlopen(resolved, timeout=5) as resp:
                        self.assertEqual(resp.status, 200, f"Game URL {resolved} returned HTTP {resp.status}")
                elif wk == 1:
                    launch_button_without_href = True

            if launch_button_without_href:
                ps.page.locator(sel_launch(2, 1)).first.click()
                ps.page.wait_for_timeout(300)
                expected_suffix = GAME_PATHS[(2, 1)]
                nav_ok = urllib.parse.urlsplit(ps.page.url).path.lstrip("/") == expected_suffix
                iframe_srcs = ps.page.evaluate(
                    "() => Array.from(document.querySelectorAll('iframe')).map(f => f.src || '')"
                )
                iframe_ok = any(expected_suffix in s for s in iframe_srcs)
                self.assertTrue(
                    nav_ok or iframe_ok,
                    f"Clicking button launcher {sel_launch(2, 1)} neither navigated to nor mounted "
                    f"an iframe for {expected_suffix!r} (url={ps.page.url!r}, iframes={iframe_srcs!r})",
                )

            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A1", features=("F13",))
    def test_t1_a1_portal_four_tabs_navigation(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            tab_order = ("lessen", "uitleg", "gebeurtenissen", "paspoort")
            texts: dict[str, str] = {}
            for tab in tab_order:
                ps.page.locator(sel_tab(tab)).first.click()
                ps.page.wait_for_timeout(120)
                txt = re.sub(r"\s+", " ", ps.page.locator("main").inner_text()).strip()
                self.assertGreaterEqual(
                    len(txt),
                    120,
                    f"Portal tab {tab!r} rendered insufficient content ({len(txt)} chars)",
                )
                texts[tab] = txt

            self.assertEqual(
                len(set(texts.values())),
                4,
                "All 4 portal tabs (lessen, uitleg, gebeurtenissen, paspoort) must render distinct content",
            )

            ps.page.locator(sel_tab("lessen")).first.click()
            ps.page.wait_for_timeout(120)
            visible_cards = sum(
                1 for wk in WEEKS if ps.page.locator(sel_week(wk)).first.is_visible()
            )
            self.assertEqual(
                visible_cards,
                5,
                f"Returning to 'lessen' tab must restore all 5 visible week cards, got {visible_cards}",
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A1", features=("F13",))
    def test_t1_a1_voortgangspaspoort_renders_progress_and_print_trigger(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            ps.page.locator(sel_tab("paspoort")).first.click()
            ps.page.wait_for_timeout(120)

            print_btn = ps.page.locator(DOM_SELECTORS["portal"]["print_passport"]).first
            self.assertGreater(print_btn.count(), 0, "Missing [data-print-passport] button")
            self.assertTrue(print_btn.is_visible(), "[data-print-passport] button not visible")
            self.assertTrue(print_btn.is_enabled(), "[data-print-passport] button not enabled")

            main_text = ps.page.locator("main").inner_text()
            self.assertRegex(
                main_text,
                re.compile(r"(voortgang|paspoort|certificaat|week)", re.IGNORECASE),
                "Paspoort view must describe voortgang / paspoort",
            )
            for wk in WEEKS:
                self.assertRegex(
                    main_text,
                    re.compile(rf"\bweek\s*{wk}\b", re.IGNORECASE),
                    f"Paspoort view missing Week {wk} progress entry",
                )

            # Fill optional student name input if visible inside paspoort view
            name_inputs = ps.page.locator('main input[type="text"], main input:not([type])')
            for idx in range(min(name_inputs.count(), 3)):
                inp = name_inputs.nth(idx)
                if inp.is_visible() and inp.is_enabled():
                    inp.fill("Sanne de Vries")
                    break

            ps.page.evaluate(
                "() => { window.__printCalled = false; window.print = () => { window.__printCalled = true; }; }"
            )
            print_btn.click()
            ps.page.wait_for_timeout(100)
            self.assertTrue(
                ps.page.evaluate("() => Boolean(window.__printCalled)"),
                "Clicking [data-print-passport] must invoke window.print()",
            )
            ps.assert_no_runtime_errors()


# =============================================================================
# CLASS 2: AREA A2 — DUTCH CURRICULUM, MELDPUNTEN & 16+ REAL INCIDENTS (5 TESTS)
# =============================================================================


class TestTier1A2Curriculum(_PortalBrowserMixin, unittest.TestCase):
    """Tier 1 Area A2: Authoritative Dutch pedagogy, rules, red flags, 8 steps, 13 meldpunten & 16+ incidents."""

    @e2e_meta(tier=1, area="A2", features=("F05", "F13"))
    def test_t1_a2_three_pillars_and_six_basisregels_rendered(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            text = _collect_portal_tab_text(ps.page, "uitleg")

            _, missing_pillars = match_curriculum_items(
                text, EXPECTED_CURRICULUM_FACTS["pedagogy_pillars"]
            )
            self.assertEqual(
                missing_pillars,
                [],
                f"Portal 'uitleg' missing Dutch 3-pillar pedagogy item(s): {missing_pillars}",
            )

            _, missing_rules = match_curriculum_items(
                text, EXPECTED_CURRICULUM_FACTS["basisregels"]
            )
            self.assertEqual(
                missing_rules,
                [],
                f"Portal 'uitleg' missing canonical Basisregel(s): {missing_rules}",
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A2", features=("F05", "F13"))
    def test_t1_a2_nine_red_flags_and_ai_phishing_warning(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            text = _collect_portal_tab_text(ps.page, "uitleg")

            _, missing_flags = match_curriculum_items(
                text, EXPECTED_CURRICULUM_FACTS["red_flags"]
            )
            self.assertEqual(
                missing_flags,
                [],
                f"Portal 'uitleg' missing Red Flag(s): {missing_flags}",
            )

            for pat in EXPECTED_CURRICULUM_FACTS["ai_phishing_warning"]["required_patterns"]:
                self.assertRegex(
                    text,
                    re.compile(pat, re.IGNORECASE),
                    f"Portal 'uitleg' missing mandatory NCSC AI zero-typos phishing warning matching {pat!r}",
                )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A2", features=("F05", "F13"))
    def test_t1_a2_eight_step_incident_response_plan(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            text = _collect_portal_tab_text(ps.page, "uitleg")

            _, missing_steps = match_curriculum_items(
                text, EXPECTED_CURRICULUM_FACTS["incident_steps"]
            )
            self.assertEqual(
                missing_steps,
                [],
                f"Portal 'uitleg' missing incident response step(s): {missing_steps}",
            )
            self.assertRegex(
                text,
                re.compile(r"(stappenplan|8\s+stappen|stap\s+1)", re.IGNORECASE),
                "Portal 'uitleg' must explicitly present the 8-step incident response plan",
            )
            self.assertRegex(
                text,
                re.compile(r"(stap\s+8|praat\s+erover)", re.IGNORECASE),
                "Portal 'uitleg' must explicitly include Step 8 ('Praat erover')",
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A2", features=("F05", "F13"))
    def test_t1_a2_thirteen_dutch_meldpunten_and_five_tools(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            default_text = _collect_portal_tab_text(ps.page, "uitleg")
            _, missing_meldpunten = match_curriculum_items(
                default_text, EXPECTED_CURRICULUM_FACTS["meldpunten_13"]
            )
            self.assertEqual(
                missing_meldpunten,
                [],
                f"Portal 'uitleg' missing official Dutch meldpunt(en): {missing_meldpunten}",
            )

            _, missing_tools = match_curriculum_items(
                default_text, EXPECTED_CURRICULUM_FACTS["supporting_dutch_tools"]
            )
            if missing_tools:
                ps.page.locator(sel_level(4)).first.click()
                ps.page.wait_for_timeout(120)
                n4_text = _collect_portal_tab_text(ps.page, "uitleg")
                _, missing_tools = match_curriculum_items(
                    f"{default_text}\n{n4_text}",
                    EXPECTED_CURRICULUM_FACTS["supporting_dutch_tools"],
                )
            self.assertEqual(
                missing_tools,
                [],
                f"Portal 'uitleg' missing supporting Dutch cybersecurity tool(s): {missing_tools}",
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A2", features=("F05", "F13"))
    def test_t1_a2_verified_real_world_incidents_dossier_minimum_16(self) -> None:
        incidents = EXPECTED_CURRICULUM_FACTS["verified_incidents"]
        min_required = EXPECTED_CURRICULUM_FACTS["min_verified_incidents_required"]

        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            default_text = _collect_portal_tab_text(ps.page, "gebeurtenissen")
            matched, missing = match_curriculum_items(
                default_text, incidents, require_fact=True
            )
            self.assertGreaterEqual(
                len(matched),
                4,
                f"Default 'gebeurtenissen' view rendered too few verified incidents ({len(matched)})",
            )

            if len(matched) < min_required:
                chunks = [default_text]
                for lvl in LEVELS:
                    ps.page.locator(sel_level(lvl)).first.click()
                    ps.page.wait_for_timeout(100)
                    chunks.append(_collect_portal_tab_text(ps.page, "gebeurtenissen"))
                matched, missing = match_curriculum_items(
                    "\n".join(chunks), incidents, require_fact=True
                )

            self.assertGreaterEqual(
                len(matched),
                min_required,
                f"Expected >= {min_required} verified real-world incidents with factual markers, "
                f"matched {len(matched)} ({matched}); missing: {missing}",
            )
            ps.assert_no_runtime_errors()


# =============================================================================
# CLASS 3: AREA A6 — TRUE 4-LEVEL MBO DIFFERENTIATION (6 TESTS)
# =============================================================================


class TestTier1A6Differentiation(_PortalBrowserMixin, unittest.TestCase):
    """Tier 1 Area A6: Genuine 4-level MBO differentiation on portal and across all 5 weeks."""

    def _run_week_differentiation(self, week: int) -> None:
        fps: dict[int, dict[str, Any]] = {}
        for lvl in LEVELS:
            rel_path = GAME_PATHS[(lvl, week)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                ps.assert_no_runtime_errors()
                fp = collect_level_fingerprint(ps.page, lvl, week)
                self.assertGreaterEqual(
                    len(fp["normalized_tokens"]),
                    15,
                    f"Week {week} N{lvl} ({rel_path}) rendered too few substantive Dutch text tokens "
                    f"({len(fp['normalized_tokens'])})",
                )
                fps[lvl] = fp
                ps.assert_no_runtime_errors()

        metrics = assert_four_level_differentiation(week, fps)
        self.assertLess(metrics["n1_n4_jaccard"], 0.75)

    @e2e_meta(tier=1, area="A6", features=("F12", "F13"))
    def test_t1_a6_portal_level_switching_adapts_roadmap_and_links(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            ps.page.locator(sel_tab("lessen")).first.click()
            text_by_lvl: dict[int, str] = {}

            for lvl in LEVELS:
                ps.page.locator(sel_level(lvl)).first.click()
                ps.page.wait_for_timeout(120)
                text_by_lvl[lvl] = re.sub(r"\s+", " ", ps.page.locator("main").inner_text()).strip()

                for wk in WEEKS:
                    self.assertTrue(
                        ps.page.locator(sel_week(wk)).first.is_visible(),
                        f"Week {wk} card not visible after selecting MBO Niveau {lvl}",
                    )

                visible_launch_ids: set[str] = set()
                launchers = ps.page.locator(DOM_SELECTORS["portal"]["launch_game"])
                for idx in range(launchers.count()):
                    el = launchers.nth(idx)
                    if not el.is_visible():
                        continue
                    lid = (el.get_attribute("data-launch-game") or "").strip()
                    visible_launch_ids.add(lid)
                    href = el.get_attribute("href")
                    if href:
                        m = re.match(r"^n([1-4])-w([1-5])$", lid)
                        self.assertIsNotNone(m, f"Unexpected data-launch-game id {lid!r}")
                        assert m is not None
                        expected_path = GAME_PATHS[(int(m.group(1)), int(m.group(2)))]
                        resolved_url = urllib.parse.urljoin(ps.page.url, href)
                        parsed_page = urllib.parse.urlsplit(ps.page.url)
                        parsed_resolved = urllib.parse.urlsplit(resolved_url)
                        self.assertEqual(
                            (parsed_resolved.scheme, parsed_resolved.netloc),
                            (parsed_page.scheme, parsed_page.netloc),
                            f"Launcher {lid} href must stay same-origin: {resolved_url!r}",
                        )
                        resolved_path = parsed_resolved.path.lstrip("/")
                        self.assertEqual(resolved_path, expected_path)

                expected_ids = {f"n{lvl}-w{wk}" for wk in WEEKS}
                self.assertEqual(
                    visible_launch_ids,
                    expected_ids,
                    f"After selecting Niveau {lvl}, expected visible launch IDs {expected_ids}, "
                    f"got {visible_launch_ids}",
                )

            self.assertNotEqual(
                text_by_lvl[1],
                text_by_lvl[4],
                "Portal roadmap/content must genuinely adapt between MBO Niveau 1 and Niveau 4",
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A6", features=("F12",))
    def test_t1_a6_week1_four_level_differentiation(self) -> None:
        self._run_week_differentiation(1)

    @e2e_meta(tier=1, area="A6", features=("F12",))
    def test_t1_a6_week2_four_level_differentiation(self) -> None:
        self._run_week_differentiation(2)

    @e2e_meta(tier=1, area="A6", features=("F12",))
    def test_t1_a6_week3_four_level_differentiation(self) -> None:
        self._run_week_differentiation(3)

    @e2e_meta(tier=1, area="A6", features=("F12",))
    def test_t1_a6_week4_four_level_differentiation(self) -> None:
        self._run_week_differentiation(4)

    @e2e_meta(tier=1, area="A6", features=("F12",))
    def test_t1_a6_week5_four_level_differentiation(self) -> None:
        self._run_week_differentiation(5)


# =============================================================================
# CLASS 4: AREA A7 — VISUAL CRAFT, ZERO-CDN, A11Y, EMBED & AUDIO (6 TESTS)
# =============================================================================


class TestTier1A7VisualA11yOffline(_PortalBrowserMixin, unittest.TestCase):
    """Tier 1 Area A7: ROCvA branding, zero-CDN offline, touch/no-hover, embed mode, audio & keyboard."""

    @e2e_meta(tier=1, area="A7", features=("F02",))
    def test_t1_a7_rocva_westpoort_palette_and_rich_graphics(self) -> None:
        for page_name in ("index.html", "docent.html"):
            with open_page(
                self.browser,
                self.server.url(page_name),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                assert_rocva_palette_present(ps.page)
                has_white = ps.page.evaluate(
                    """() => {
                        const chunks = [];
                        for (const st of document.querySelectorAll('style')) chunks.push(st.textContent || '');
                        for (const sheet of Array.from(document.styleSheets || [])) {
                            try {
                                for (const r of Array.from(sheet.cssRules || [])) chunks.push(r.cssText || '');
                            } catch (_) {}
                        }
                        for (const el of document.querySelectorAll('body, header, main, section, article, div')) {
                            chunks.push(getComputedStyle(el).backgroundColor);
                        }
                        const hay = chunks.join('\\n').toLowerCase();
                        return /#ffffff\\b|#fff\\b|rgb\\(\\s*255\\s*,\\s*255\\s*,\\s*255\\s*\\)/.test(hay);
                    }"""
                )
                self.assertTrue(has_white, f"{page_name} missing ROCvA white card/surface token (#FFFFFF)")
                if page_name == "index.html":
                    assert_has_rich_graphics(ps.page)
                ps.assert_no_runtime_errors()

        for lvl, wk in ((1, 1), (2, 2), (4, 4)):
            with open_page(
                self.browser,
                self.server.url(GAME_PATHS[(lvl, wk)]),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                assert_rocva_palette_present(ps.page)
                assert_practical_simulation_graphics(ps.page, week=wk, level=lvl)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A7", features=("F02", "F06"))
    def test_t1_a7_zero_cdn_offline_guard_portal_and_games(self) -> None:
        # 1. Static HTML audit: portal allows relative local portal/*, games forbid ALL external & relative
        for portal_rel in ("index.html", "docent.html"):
            path = self.root / portal_rel
            self.assertTrue(path.is_file(), f"Missing {portal_rel}")
            assert_zero_external_asset_refs_in_html(
                path.read_text(encoding="utf-8"),
                source_name=portal_rel,
                allow_relative_local=True,
            )

        for rel_path in GAME_PATHS.values():
            path = self.root / rel_path
            self.assertTrue(path.is_file(), f"Missing standalone game {rel_path}")
            assert_zero_external_asset_refs_in_html(
                path.read_text(encoding="utf-8"),
                source_name=rel_path,
                allow_relative_local=False,
            )

        # 2. Live dual-layer HTTP + WebSocket offline browser audit
        live_targets = [
            "index.html",
            "docent.html",
            GAME_PATHS[(1, 1)],
            GAME_PATHS[(2, 2)],
            GAME_PATHS[(3, 3)],
            GAME_PATHS[(4, 4)],
            GAME_PATHS[(2, 5)],
        ]
        for rel in live_targets:
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                self.assertEqual(
                    ps.blocked_external_urls,
                    [],
                    f"{rel} attempted external network request(s): {ps.blocked_external_urls}",
                )
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A7", features=("F02",))
    def test_t1_a7_touch_targets_and_zero_hover_only_clues(self) -> None:
        targets = (
            "index.html",
            "docent.html",
            GAME_PATHS[(1, 1)],
            GAME_PATHS[(3, 3)],
            GAME_PATHS[(2, 5)],
        )
        for rel in targets:
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                assert_min_touch_targets(ps.page, min_px=44)
                assert_no_hover_only_clues(ps.page)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A7", features=("F03",))
    def test_t1_a7_embed_mode_query_and_iframe_auto_detection(self) -> None:
        game_rel = GAME_PATHS[(2, 1)]
        es = DOM_SELECTORS["embed"]
        gs = DOM_SELECTORS["game"]

        # 1. Direct top-level load: embed mode must be OFF
        with open_page(
            self.browser,
            self.server.url(game_rel),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            self.assertEqual(
                ps.page.locator(es["embed_root"]).count(),
                0,
                "Direct standalone game must NOT set html[data-embed='true']",
            )
            self.assertFalse(
                ps.page.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())"),
                "EmbedMode.isEmbed() must be False on top-level non-embed URL",
            )
            ps.assert_no_runtime_errors()

        # 2. Query-parameter embed mode: ?embed=true
        with open_page(
            self.browser,
            self.server.url(game_rel, query={"embed": "true"}),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            self.assertEqual(
                ps.page.locator(es["embed_root"]).count(),
                1,
                "?embed=true must set html[data-embed='true']",
            )
            self.assertTrue(
                ps.page.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())"),
                "EmbedMode.isEmbed() must be True with ?embed=true",
            )
            hidden_els = ps.page.locator(es["hide_in_embed"])
            self.assertGreaterEqual(
                hidden_els.count(),
                1,
                "Game must expose at least one [data-hide-in-embed] chrome element",
            )
            for idx in range(hidden_els.count()):
                self.assertFalse(
                    hidden_els.nth(idx).is_visible(),
                    f"[data-hide-in-embed] element #{idx} remained visible under ?embed=true",
                )
            self.assertTrue(ps.page.locator(gs["game_root"]).first.is_visible())
            assert_no_horizontal_overflow(ps.page)
            ps.assert_no_runtime_errors()

        # 3. Automatic iframe detection (window.self !== window.top, WITHOUT ?embed=true)
        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            game_url = self.server.url(game_rel)
            ps.page.evaluate(
                """(src) => new Promise((resolve, reject) => {
                    const iframe = document.createElement('iframe');
                    iframe.id = 'e2e-embed-frame';
                    iframe.title = 'Ingebedde praktijkgame test';
                    iframe.width = '900';
                    iframe.height = '720';
                    iframe.onload = () => resolve(true);
                    iframe.onerror = () => reject(new Error('Failed to load embedded game iframe'));
                    iframe.src = src;
                    document.body.appendChild(iframe);
                })""",
                game_url,
            )
            frame_handle = ps.page.locator("#e2e-embed-frame").element_handle()
            self.assertIsNotNone(frame_handle)
            assert frame_handle is not None
            child_frame = frame_handle.content_frame()
            self.assertIsNotNone(child_frame)
            assert child_frame is not None
            child_frame.wait_for_selector(gs["game_root"], state="visible", timeout=10000)

            self.assertEqual(
                child_frame.locator(es["embed_root"]).count(),
                1,
                "Game inside <iframe> without ?embed=true must auto-set html[data-embed='true']",
            )
            self.assertTrue(
                child_frame.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())"),
                "EmbedMode.isEmbed() must return True inside an <iframe>",
            )
            child_hidden = child_frame.locator(es["hide_in_embed"])
            self.assertGreaterEqual(child_hidden.count(), 1)
            for idx in range(child_hidden.count()):
                self.assertFalse(
                    child_hidden.nth(idx).is_visible(),
                    f"[data-hide-in-embed] element #{idx} remained visible inside <iframe>",
                )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A7", features=("F03",))
    def test_t1_a7_web_audio_mute_toggle_and_persistence(self) -> None:
        gs = DOM_SELECTORS["game"]
        with open_page(
            self.browser,
            self.server.url(GAME_PATHS[(2, 1)]),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            mute_btn = ps.page.locator(gs["btn_mute"]).first
            self.assertTrue(mute_btn.is_visible(), "[data-btn-mute] not visible")

            m0 = ps.page.evaluate("() => window.ROCvACyber.SoundFX.isMuted()")
            self.assertIsInstance(m0, bool, f"SoundFX.isMuted() must return boolean, got {m0!r}")

            mute_btn.click()
            ps.page.wait_for_timeout(80)
            m1 = ps.page.evaluate("() => window.ROCvACyber.SoundFX.isMuted()")
            self.assertEqual(m1, not m0, "Clicking [data-btn-mute] must flip SoundFX.isMuted()")

            # Exercise all 7 contracted SoundFX sound types safely
            ps.page.evaluate(
                """() => {
                    for (const t of ['click', 'inspect', 'success', 'error', 'alert', 'ring', 'fanfare']) {
                        window.ROCvACyber.SoundFX.play(t);
                    }
                }"""
            )
            ps.assert_no_runtime_errors()

            # Reload within same BrowserContext to verify SafeStorage mute persistence
            ps.page.reload(wait_until="load")
            m_after_reload = ps.page.evaluate("() => window.ROCvACyber.SoundFX.isMuted()")
            self.assertEqual(
                m_after_reload,
                m1,
                "SoundFX mute state must persist across reload via SafeStorage",
            )

            ps.page.locator(gs["btn_mute"]).first.click()
            ps.page.wait_for_timeout(80)
            m2 = ps.page.evaluate("() => window.ROCvACyber.SoundFX.isMuted()")
            self.assertEqual(m2, m0, "Second [data-btn-mute] click must restore original mute state")
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A7", features=("F02", "F03"))
    def test_t1_a7_keyboard_navigation_and_focus_visibility(self) -> None:
        with open_page(
            self.browser,
            self.server.url("index.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            _check_keyboard_tab_focus(
                ps.page, max_tabs=12, min_distinct=5, label="index.html"
            )
            uitleg_tab = ps.page.locator(sel_tab("uitleg")).first
            uitleg_tab.focus()
            ps.page.keyboard.press("Enter")
            ps.page.wait_for_timeout(120)
            main_text = ps.page.locator("main").inner_text()
            self.assertRegex(
                main_text,
                re.compile(r"(basisregel|herkennen|rode\s+vlag|red\s+flag|stappenplan|meldpunt)", re.IGNORECASE),
                "Activating 'uitleg' tab with keyboard Enter must display Dutch explanation content",
            )
            ps.assert_no_runtime_errors()

        with open_page(
            self.browser,
            self.server.url(GAME_PATHS[(1, 1)]),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            _check_keyboard_tab_focus(
                ps.page, max_tabs=10, min_distinct=4, label=GAME_PATHS[(1, 1)]
            )
            ps.assert_no_runtime_errors()


# =============================================================================
# CLASS 5: AREA A8 — TEACHER HUB, EMBED GENERATOR, VERIFIER & README (5 TESTS)
# =============================================================================


class TestTier1A8TeacherHub(_PortalBrowserMixin, unittest.TestCase):
    """Tier 1 Area A8: Teacher hub alignment matrix, Canvas embeds, Verificatiecode-Checker & README."""

    @e2e_meta(tier=1, area="A8", features=("F14",))
    def test_t1_a8_docent_hub_loads_and_shows_curriculum_alignment_matrix(self) -> None:
        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            ps.assert_no_runtime_errors()
            assert_html_document_contract(ps.page)
            assert_no_horizontal_overflow(ps.page)
            assert_rocva_palette_present(ps.page)

            _expand_main_details(ps.page)
            main_text = ps.page.locator("main").inner_text()

            for fw_name, patterns in EXPECTED_CURRICULUM_FACTS["frameworks"].items():
                for pat in patterns:
                    self.assertRegex(
                        main_text,
                        re.compile(pat, re.IGNORECASE),
                        f"docent.html curriculum alignment matrix missing {fw_name} marker matching {pat!r}",
                    )

            self.assertRegex(
                main_text,
                re.compile(r"(\.imscc|canvas|import|speedgrader)", re.IGNORECASE),
                "docent.html must include Canvas LMS .imscc import / SpeedGrader teacher instructions",
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A8", features=("F14",))
    def test_t1_a8_canvas_iframe_embed_generator_across_levels_and_weeks(self) -> None:
        ds = DOM_SELECTORS["docent"]
        combos = ((1, 1), (2, 2), (3, 3), (4, 4), (4, 5), (1, 5))

        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            for key in ("embed_level", "embed_week", "embed_code"):
                el = ps.page.locator(ds[key]).first
                self.assertGreater(el.count(), 0, f"Missing teacher embed control {ds[key]}")
                self.assertTrue(el.is_visible(), f"Teacher embed control {ds[key]} not visible")

            snippets: list[str] = []
            for lvl, wk in combos:
                _set_embed_control(ps.page, ds["embed_level"], lvl)
                _set_embed_control(ps.page, ds["embed_week"], wk)
                snippet = _read_field_or_text(ps.page, ds["embed_code"])
                self.assertIn("<iframe", snippet.lower(), f"Embed code for N{lvl}-W{wk} missing <iframe>")
                self.assertIn("https://", snippet.lower(), f"Embed code for N{lvl}-W{wk} must use HTTPS")
                self.assertIn(
                    GAME_PATHS[(lvl, wk)],
                    snippet,
                    f"Embed code for N{lvl}-W{wk} missing canonical path {GAME_PATHS[(lvl, wk)]!r}: {snippet!r}",
                )
                self.assertIn("embed=true", snippet, f"Embed code for N{lvl}-W{wk} missing embed=true")

                chk = check_canvas_html_allowlist(
                    snippet,
                    source_name=f"docent-embed-n{lvl}-w{wk}",
                    allow_document_head=False,
                )
                self.assertTrue(
                    chk.ok,
                    f"Embed code for N{lvl}-W{wk} failed Canvas HTML allowlist: {chk.issues}",
                )
                self.assertEqual(
                    len(chk.iframe_srcs),
                    1,
                    f"Expected exactly 1 <iframe> src for N{lvl}-W{wk}, got {chk.iframe_srcs}",
                )
                snippets.append(snippet)

            self.assertEqual(
                len(set(snippets)),
                len(combos),
                "Embed generator must produce unique snippets for distinct (level, week) pairs",
            )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A8", features=("F04", "F14"))
    def test_t1_a8_verificatiecode_checker_accepts_golden_vectors(self) -> None:
        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            for vec in VERIFY_CODE_GOLDEN_VECTORS[:5]:
                res_text = _submit_verify_form(ps.page, vec["expected"], vec["name"])
                _assert_verifier_valid(
                    self,
                    res_text,
                    level=vec["level"],
                    week=vec["week"],
                    score=vec["score"],
                    context=f"{vec['expected']} / {vec['name']!r}",
                )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A8", features=("F04", "F14"))
    def test_t1_a8_verificatiecode_checker_case_and_whitespace_insensitivity(self) -> None:
        cases = (
            ("  rocva-n1-w1-80-d9c0  ", "  FATIMA   el-amrani  ", 1, 1, 80),
            ("ROCVA-N1-W1-80-D9C0", "Fatima El-Amrani", 1, 1, 80),
            (
                VERIFY_CODE_GOLDEN_VECTORS[5]["expected"],
                VERIFY_CODE_GOLDEN_VECTORS[5]["name"],
                VERIFY_CODE_GOLDEN_VECTORS[5]["level"],
                VERIFY_CODE_GOLDEN_VECTORS[5]["week"],
                VERIFY_CODE_GOLDEN_VECTORS[5]["score"],
            ),
            (
                VERIFY_CODE_GOLDEN_VECTORS[6]["expected"],
                VERIFY_CODE_GOLDEN_VECTORS[6]["name"],
                VERIFY_CODE_GOLDEN_VECTORS[6]["level"],
                VERIFY_CODE_GOLDEN_VECTORS[6]["week"],
                VERIFY_CODE_GOLDEN_VECTORS[6]["score"],
            ),
            (
                VERIFY_CODE_GOLDEN_VECTORS[7]["expected"],
                VERIFY_CODE_GOLDEN_VECTORS[7]["name"],
                VERIFY_CODE_GOLDEN_VECTORS[7]["level"],
                VERIFY_CODE_GOLDEN_VECTORS[7]["week"],
                VERIFY_CODE_GOLDEN_VECTORS[7]["score"],
            ),
        )
        with open_page(
            self.browser,
            self.server.url("docent.html"),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            for code, name, lvl, wk, score in cases:
                res_text = _submit_verify_form(ps.page, code, name)
                _assert_verifier_valid(
                    self,
                    res_text,
                    level=lvl,
                    week=wk,
                    score=score,
                    context=f"{code!r} / {name!r}",
                )
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A8", features=("F14",))
    def test_t1_a8_readme_documents_complete_series_and_commands(self) -> None:
        readme_path = self.root / "README.md"
        self.assertTrue(readme_path.is_file(), f"Missing README.md at {readme_path}")
        text = readme_path.read_text(encoding="utf-8")
        self.assertGreaterEqual(len(text), 500, f"README.md too short ({len(text)} chars)")

        required_patterns = (
            (r"(niveau\s*1|n1)", "MBO Niveau 1"),
            (r"(niveau\s*4|n4)", "MBO Niveau 4"),
            (r"(5[\s-]*wee?k|week\s*5)", "5-week lesson series"),
            (r"index\.html", "Online portal (index.html)"),
            (r"docent\.html", "Teacher hub (docent.html)"),
            (r"games/", "Standalone games directory"),
            (r"(canvas-export|\.imscc)", "Canvas .imscc export"),
            (r"(offline|zero-?cdn|zonder\s+cdn|geen\s+externe)", "Offline / zero-CDN design"),
            (r"build_games\.py", "build_games.py CLI"),
            (r"build_imscc\.py", "build_imscc.py CLI"),
            (r"validate_imscc\.py", "validate_imscc.py CLI"),
        )
        for pat, desc in required_patterns:
            self.assertRegex(
                text,
                re.compile(pat, re.IGNORECASE),
                f"README.md missing documentation for {desc} (pattern {pat!r})",
            )
