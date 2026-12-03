"""Tier 1 Opaque-Box E2E Tests — Practical HTML Games (W1-W5, N1-N4) & Canvas LMS `.imscc` Exports.

Covers Feature Areas:
- A3: Practical HTML Games Week 1 (Phishing/Smishing/Quishing/Headers) & Week 2 (Passwords/2FA/KopieID/RBAC), N1-N4 (F02, F03, F05, F06, F07, F08, F12) — 6 tests
- A4: Practical HTML Games Week 3 (Fraude/Webshop/Geldezel/Crypto/Deepfake) & Week 4 (Floorplan/BYOD/Ransomware/AP72h), N1-N4 (F02, F03, F05, F06, F09, F10, F12) — 6 tests
- A5: Practical HTML Games Week 5 Cyber Response Desk, Non-Shaming Sextortion Routing & >=80% Certificate/Code, N1-N4 (F02, F03, F04, F05, F06, F11, F12) — 6 tests
- A9: Canvas LMS `.imscc` Exports (Master + 4 Per-Level), Dual-Delivery Assignments, SHA-256 Parity, CLI Validator & README-CANVAS.md (F15, F16) — 6 tests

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
import zipfile

from tests.e2e.helpers import (
    CANVAS_SCHEMA_RE,
    E2EBrowserSession,
    EXPECTED_CURRICULUM_FACTS,
    FILEBASE_TOKEN_RE,
    GAME_PATHS,
    IMSCC_FILES,
    LEVELS,
    StaticSiteServer,
    VALID_CC_VERSIONS,
    VALID_COURSE_DEFAULT_VIEWS,
    VIEWPORT_DESKTOP,
    WEEK_LEVEL_EXPECTATIONS,
    assert_game_shell_contract,
    assert_has_rich_graphics,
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
    match_curriculum_items,
    open_explanation_drawer,
    open_page,
    probe_certificate_contract,
    run_validate_imscc_cli,
    verify_completion_code,
)


# =============================================================================
# MODULE-SCOPED LIFECYCLE (LAZY BROWSER START SO --area A9 SKIPS CHROMIUM)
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


class _BrowserGameMixin:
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
# SHARED OPAQUE-BOX HELPERS
# =============================================================================

_CANVAS_CAPABILITY_RE = re.compile(
    r"""<canvas\b|createElement\s*\(\s*['"]canvas['"]\s*\)""",
    re.IGNORECASE,
)


def _read_game_html(root: Path, level: int, week: int) -> tuple[Path, str]:
    rel = GAME_PATHS[(level, week)]
    path = root / rel
    if not path.is_file():
        raise AssertionError(f"Missing standalone game file: {path}")
    html = path.read_text(encoding="utf-8")
    if not html.strip():
        raise AssertionError(f"Standalone game file is empty: {path}")
    return path, html


def _collect_rendered_and_config_text(page: Any) -> tuple[str, str]:
    """Open explanation drawer and collect both rendered body text and public `window.GAME_CONFIG` text."""
    open_explanation_drawer(page)
    rendered_text = page.locator("body").inner_text()
    cfg = page.evaluate("() => window.GAME_CONFIG || null")
    cfg_json = json.dumps(cfg, ensure_ascii=False) if cfg is not None else ""
    return rendered_text, f"{rendered_text}\n{cfg_json}"


def _assert_no_forbidden_patterns(
    tc: unittest.TestCase,
    text: str,
    patterns: tuple[str, ...] | list[str],
    context: str,
) -> None:
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        tc.assertIsNone(
            m,
            f"Forbidden pattern {pat!r} matched {m.group(0) if m else ''!r} in {context}",
        )


def _assert_stage_not_passive_mcq(page: Any, rel_path: str) -> None:
    """Stage-scoped anti-MCQ check excluding HUD/certificate/chrome controls and passive `<canvas>`."""
    metrics = page.evaluate(
        """() => {
            const scope =
                document.querySelector('[data-game-root]') ||
                document.querySelector('main') ||
                document.body;
            if (!scope) {
                return { visibleRadios: 0, practicalControls: 0 };
            }
            const isVisible = (el) => {
                if (!el || el.hidden) return false;
                if (el.closest('[hidden], [aria-hidden="true"]')) return false;
                const st = getComputedStyle(el);
                if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) {
                    return false;
                }
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
            };
            const isExcludedChrome = (el) => {
                if (
                    el.matches(
                        '[data-btn-reset], [data-btn-mute], [data-explanation-toggle], ' +
                        '[data-btn-read-aloud], [data-read-aloud], [data-btn-hint], [data-hint], ' +
                        'button[aria-label*="voorlees" i], button[aria-label*="lees voor" i], ' +
                        'button[aria-label*="hint" i]'
                    ) ||
                    el.closest(
                        '[data-btn-reset], [data-btn-mute], [data-explanation-toggle], ' +
                        '[data-btn-read-aloud], [data-read-aloud], [data-btn-hint], [data-hint], ' +
                        '[data-certificate-panel], [data-hide-in-embed]'
                    )
                ) {
                    return true;
                }
                if (el.tagName && el.tagName.toUpperCase() === 'BUTTON') {
                    const txt = (el.innerText || el.textContent || '').trim().toLowerCase();
                    if (/^(lees\\s+voor|voorlezen|hint|hulp|opnieuw|uitleg)$/.test(txt)) {
                        return true;
                    }
                }
                return false;
            };
            const isRadioVisible = (el) => {
                if (isVisible(el)) return true;
                if (el.closest('[hidden], [data-certificate-panel]')) return false;
                const lbl = el.closest('label') || (
                    el.id ? document.querySelector(`label[for="${CSS.escape(el.id)}"]`) : null
                );
                return Boolean(lbl && isVisible(lbl));
            };

            let visibleRadios = 0;
            for (const r of scope.querySelectorAll('input[type="radio"]')) {
                if (isExcludedChrome(r)) continue;
                if (isRadioVisible(r)) visibleRadios++;
            }

            const controlSel =
                'button, input:not([type="radio"]):not([type="hidden"]), select, textarea, ' +
                '[role="button"], [draggable="true"], [data-action], [data-inspect], ' +
                '[data-hotspot], [data-node], svg [tabindex], svg [onclick]';
            let practicalControls = 0;
            for (const el of scope.querySelectorAll(controlSel)) {
                if (el.matches('input[type="radio"]')) continue;
                if (isExcludedChrome(el)) continue;
                if (isVisible(el)) practicalControls++;
            }

            return { visibleRadios, practicalControls };
        }"""
    )
    if metrics["visibleRadios"] > 0 and metrics["practicalControls"] <= 2:
        raise AssertionError(
            f"{rel_path}: game stage appears to be a passive radio-only MCQ quiz "
            f"(visibleRadios={metrics['visibleRadios']}, "
            f"practicalControls={metrics['practicalControls']}, "
            f"excluding HUD/certificate controls and passive <canvas>)"
        )


class _AssignmentDualDeliveryParser(HTMLParser):
    """Extract `<iframe>` `(src, title)` and `<a href>` attributes from Canvas assignment HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.iframes: list[tuple[str, str]] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        amap: dict[str, str] = {}
        for k, v in attrs:
            kl = k.lower()
            if kl not in amap and v is not None:
                amap[kl] = v.strip()
        if t == "iframe":
            self.iframes.append((amap.get("src", ""), amap.get("title", "")))
        elif t == "a" and "href" in amap:
            self.links.append(amap["href"])


def _resolve_filebase_game_link(raw_href: str) -> tuple[str, bool] | None:
    """Resolve `$IMS-CC-FILEBASE$` link to `(bundle_path, has_canvas_download_1)`."""
    fm = FILEBASE_TOKEN_RE.match(raw_href or "")
    if not fm or not fm.group(1):
        return None
    parts = urllib.parse.urlsplit(fm.group(1))
    rel_path = urllib.parse.unquote(parts.path).lstrip("/")
    if not rel_path:
        return None
    qparams = urllib.parse.parse_qs(parts.query)
    has_canvas_download = qparams.get("canvas_download") == ["1"]
    return f"web_resources/{rel_path}", has_canvas_download


# =============================================================================
# CLASS 1: AREA A3 — PRACTICAL HTML GAMES WEEK 1 & WEEK 2 (N1-N4) — 6 TESTS
# =============================================================================


class TestTier1A3GamesW1W2(_BrowserGameMixin, unittest.TestCase):
    """Tier 1 Area A3: Week 1 (Phishing/Smishing/Quishing) & Week 2 (Accounts/2FA/KopieID) N1-N4."""

    @e2e_meta(tier=1, area="A3", features=("F06", "F07", "F08"))
    def test_t1_a3_all_eight_w1_w2_games_exist_standalone_and_shell_contract(self) -> None:
        for week in (1, 2):
            for level in LEVELS:
                rel_path = GAME_PATHS[(level, week)]
                _, html = _read_game_html(self.root, level, week)
                assert_zero_external_asset_refs_in_html(
                    html, source_name=rel_path, allow_relative_local=False
                )
                with open_page(
                    self.browser,
                    self.server.url(rel_path),
                    block_external=True,
                    viewport=VIEWPORT_DESKTOP,
                ) as ps:
                    assert_game_shell_contract(ps.page, expected_level=level, expected_week=week)
                    assert_rocva_palette_present(ps.page)
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A3", features=("F02", "F07", "F08"))
    def test_t1_a3_w1_w2_practical_simulation_graphics_anti_mcq(self) -> None:
        for week in (1, 2):
            for level in LEVELS:
                rel_path = GAME_PATHS[(level, week)]
                _, html = _read_game_html(self.root, level, week)
                with open_page(
                    self.browser,
                    self.server.url(rel_path),
                    block_external=True,
                    viewport=VIEWPORT_DESKTOP,
                ) as ps:
                    data = assert_practical_simulation_graphics(ps.page, week=week, level=level)
                    _assert_stage_not_passive_mcq(ps.page, rel_path)
                    if week == 1:
                        self.assertGreaterEqual(
                            data["totalSvgCount"],
                            1,
                            f"{rel_path}: Week 1 game must render inline SVG device/workplace visuals",
                        )
                        assert_has_rich_graphics(ps.page)
                    else:
                        has_canvas = data["totalCanvasCount"] >= 1 or bool(
                            _CANVAS_CAPABILITY_RE.search(html)
                        )
                        self.assertTrue(
                            has_canvas,
                            f"{rel_path}: Week 2 game must include HTML5 <canvas> password-crack simulation",
                        )
                        self.assertGreaterEqual(
                            data["totalCanvasCount"] + data["totalSvgCount"],
                            1,
                            f"{rel_path}: Week 2 game must render rich SVG and/or Canvas graphics",
                        )
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A3", features=("F03", "F07"))
    def test_t1_a3_w1_live_interactions_explanation_and_reset_all_levels(self) -> None:
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 1)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                res = exercise_game_interactions(
                    ps.page, week=1, min_mutations=1, test_reset=True
                )
                self.assertGreaterEqual(res["mutations"], 1)
                self.assertGreaterEqual(
                    len(res["explanation_text"].strip()),
                    40,
                    f"{rel_path}: explanation drawer too short",
                )
                self.assertIsNotNone(res["after_reset"])
                assert res["after_reset"] is not None
                self.assertIn(res["after_reset"]["errors_count"], (0, None))
                self.assertFalse(res["after_reset"]["cert_visible"])
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A3", features=("F03", "F08"))
    def test_t1_a3_w2_live_interactions_password_lab_and_reset_all_levels(self) -> None:
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 2)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                res = exercise_game_interactions(
                    ps.page, week=2, min_mutations=1, test_reset=True
                )
                self.assertGreaterEqual(res["mutations"], 1)
                self.assertGreaterEqual(
                    len(res["explanation_text"].strip()),
                    40,
                    f"{rel_path}: explanation drawer too short",
                )
                self.assertIsNotNone(res["after_reset"])
                assert res["after_reset"] is not None
                self.assertIn(res["after_reset"]["errors_count"], (0, None))
                self.assertFalse(res["after_reset"]["cert_visible"])
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A3", features=("F05", "F07", "F12"))
    def test_t1_a3_w1_phishing_smishing_quishing_ai_and_headers_curriculum(self) -> None:
        combined_by_level: dict[int, str] = {}
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 1)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                rendered, combined = _collect_rendered_and_config_text(ps.page)
                for pat in WEEK_LEVEL_EXPECTATIONS[1][level]:
                    self.assertRegex(
                        rendered,
                        re.compile(pat, re.IGNORECASE),
                        f"{rel_path} rendered text missing expected level signature {pat!r}",
                    )
                _assert_no_forbidden_patterns(
                    self,
                    combined,
                    EXPECTED_CURRICULUM_FACTS["ai_phishing_warning"]["forbidden_outdated_myths"],
                    rel_path,
                )
                _assert_no_forbidden_patterns(
                    self,
                    combined,
                    EXPECTED_CURRICULUM_FACTS["forbidden_non_dutch_agencies"],
                    rel_path,
                )
                combined_by_level[level] = combined
                ps.assert_no_runtime_errors()

        # N3-N4 explicit AI zero-typos phishing warning
        n3_n4_text = f"{combined_by_level[3]}\n{combined_by_level[4]}"
        for pat in EXPECTED_CURRICULUM_FACTS["ai_phishing_warning"]["required_patterns"]:
            self.assertRegex(
                n3_n4_text,
                re.compile(pat, re.IGNORECASE),
                f"Week 1 N3-N4 missing AI zero-typos phishing warning matching {pat!r}",
            )

        # N4 technical SMTP headers + CEO-fraude / real-world incident
        self.assertRegex(
            combined_by_level[4],
            re.compile(r"\b(spf|dkim|dmarc|return-path)\b", re.IGNORECASE),
            "Week 1 N4 must cover technical SMTP headers (SPF/DKIM/DMARC/Return-Path)",
        )
        self.assertRegex(
            combined_by_level[4],
            re.compile(r"(ceo-?fraude|path[eé]|bol\.com|belastingdienst|universiteit\s+maastricht)", re.IGNORECASE),
            "Week 1 N4 must reference CEO-fraude or verified real-world phishing case",
        )

        all_w1 = "\n".join(combined_by_level.values())
        w1_pillars = (
            (r"\bphishing\b", "Phishing"),
            (r"\bsmishing\b|\bsms\b", "Smishing / SMS"),
            (r"\b(quishing|qr-?code|qr)\b", "Quishing / QR"),
            (r"(domein|afzender|url|link)", "URL/domain inspection"),
            (
                r"(check\.veiliginternetten\.nl|checkjelinkje|fraudehelpdesk|088[\s-]*786\s*73\s*72)",
                "Dutch check-tool / meldpunt",
            ),
        )
        for pat, desc in w1_pillars:
            self.assertRegex(
                all_w1,
                re.compile(pat, re.IGNORECASE),
                f"Week 1 games (N1-N4) missing F07 curriculum topic: {desc}",
            )

    @e2e_meta(tier=1, area="A3", features=("F05", "F08", "F12"))
    def test_t1_a3_w2_passwords_2fa_kopieid_hijack_and_rbac_curriculum(self) -> None:
        combined_by_level: dict[int, str] = {}
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 2)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                rendered, combined = _collect_rendered_and_config_text(ps.page)
                for pat in WEEK_LEVEL_EXPECTATIONS[2][level]:
                    self.assertRegex(
                        rendered,
                        re.compile(pat, re.IGNORECASE),
                        f"{rel_path} rendered text missing expected level signature {pat!r}",
                    )
                _assert_no_forbidden_patterns(
                    self,
                    combined,
                    EXPECTED_CURRICULUM_FACTS["forbidden_non_dutch_agencies"],
                    rel_path,
                )
                combined_by_level[level] = combined
                ps.assert_no_runtime_errors()

        all_w2 = "\n".join(combined_by_level.values())
        w2_pillars = (
            (r"(wachtwoordzin|welkom2020|wachtwoord)", "Password strength / passphrase"),
            (r"(2fa|mfa|tweestaps|authenticator)", "2FA / MFA"),
            (r"\bkopieid\b", "KopieID-Werkbank"),
            (r"\bbsn\b", "BSN redaction"),
            (r"(watermerk|doorstreep|afscherm)", "Watermark / redaction"),
            (r"(uitlog|vergrendel)", "School-PC lock/logout hygiene"),
            (r"(sessie|doorstuur|checkjehack\.nl)", "N3 hijacked-account cleanup"),
            (r"(rdp|m365|least\s+privilege|minimale\s+rechten|rbac)", "N4 RDP/M365/RBAC hardening"),
            (r"(hof\s+van\s+twente|\bggd\b|politie)", "Verified real-world account/breach incident"),
        )
        for pat, desc in w2_pillars:
            self.assertRegex(
                all_w2,
                re.compile(pat, re.IGNORECASE),
                f"Week 2 games (N1-N4) missing F08 curriculum topic: {desc}",
            )


# =============================================================================
# CLASS 2: AREA A4 — PRACTICAL HTML GAMES WEEK 3 & WEEK 4 (N1-N4) — 6 TESTS
# =============================================================================


class TestTier1A4GamesW3W4(_BrowserGameMixin, unittest.TestCase):
    """Tier 1 Area A4: Week 3 (Fraude/AI/Crypto) & Week 4 (Ransomware/Netwerk/BYOD) N1-N4."""

    @e2e_meta(tier=1, area="A4", features=("F06", "F09", "F10"))
    def test_t1_a4_all_eight_w3_w4_games_exist_standalone_and_shell_contract(self) -> None:
        for week in (3, 4):
            for level in LEVELS:
                rel_path = GAME_PATHS[(level, week)]
                _, html = _read_game_html(self.root, level, week)
                assert_zero_external_asset_refs_in_html(
                    html, source_name=rel_path, allow_relative_local=False
                )
                with open_page(
                    self.browser,
                    self.server.url(rel_path),
                    block_external=True,
                    viewport=VIEWPORT_DESKTOP,
                ) as ps:
                    assert_game_shell_contract(ps.page, expected_level=level, expected_week=week)
                    assert_rocva_palette_present(ps.page)
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A4", features=("F02", "F09", "F10"))
    def test_t1_a4_w3_w4_practical_simulation_graphics_anti_mcq(self) -> None:
        for week in (3, 4):
            for level in LEVELS:
                rel_path = GAME_PATHS[(level, week)]
                _, html = _read_game_html(self.root, level, week)
                with open_page(
                    self.browser,
                    self.server.url(rel_path),
                    block_external=True,
                    viewport=VIEWPORT_DESKTOP,
                ) as ps:
                    data = assert_practical_simulation_graphics(ps.page, week=week, level=level)
                    _assert_stage_not_passive_mcq(ps.page, rel_path)
                    has_canvas = data["totalCanvasCount"] >= 1 or bool(
                        _CANVAS_CAPABILITY_RE.search(html)
                    )
                    if week == 3:
                        self.assertGreaterEqual(
                            data["totalSvgCount"],
                            1,
                            f"{rel_path}: Week 3 game must include inline SVG smartphone/webshop visuals",
                        )
                        self.assertTrue(
                            has_canvas,
                            f"{rel_path}: Week 3 game must include <canvas> audio-waveform/visualizer",
                        )
                    else:
                        self.assertGreaterEqual(
                            data["totalSvgCount"] + data["totalCanvasCount"],
                            1,
                            f"{rel_path}: Week 4 game must include SVG floorplan and/or Canvas ransomware visuals",
                        )
                        self.assertTrue(
                            has_canvas,
                            f"{rel_path}: Week 4 game must include <canvas> ransomware propagation simulation",
                        )
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A4", features=("F03", "F09"))
    def test_t1_a4_w3_live_interactions_explanation_and_reset_all_levels(self) -> None:
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 3)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                res = exercise_game_interactions(
                    ps.page, week=3, min_mutations=1, test_reset=True
                )
                self.assertGreaterEqual(res["mutations"], 1)
                self.assertGreaterEqual(
                    len(res["explanation_text"].strip()),
                    40,
                    f"{rel_path}: explanation drawer too short",
                )
                self.assertIsNotNone(res["after_reset"])
                assert res["after_reset"] is not None
                self.assertIn(res["after_reset"]["errors_count"], (0, None))
                self.assertFalse(res["after_reset"]["cert_visible"])
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A4", features=("F03", "F10"))
    def test_t1_a4_w4_live_interactions_explanation_and_reset_all_levels(self) -> None:
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 4)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                res = exercise_game_interactions(
                    ps.page, week=4, min_mutations=1, test_reset=True
                )
                self.assertGreaterEqual(res["mutations"], 1)
                self.assertGreaterEqual(
                    len(res["explanation_text"].strip()),
                    40,
                    f"{rel_path}: explanation drawer too short",
                )
                self.assertIsNotNone(res["after_reset"])
                assert res["after_reset"] is not None
                self.assertIn(res["after_reset"]["errors_count"], (0, None))
                self.assertFalse(res["after_reset"]["cert_visible"])
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A4", features=("F05", "F09", "F12"))
    def test_t1_a4_w3_fraud_webshop_geldezel_crypto_and_deepfake_curriculum(self) -> None:
        combined_by_level: dict[int, str] = {}
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 3)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                rendered, combined = _collect_rendered_and_config_text(ps.page)
                for pat in WEEK_LEVEL_EXPECTATIONS[3][level]:
                    self.assertRegex(
                        rendered,
                        re.compile(pat, re.IGNORECASE),
                        f"{rel_path} rendered text missing expected level signature {pat!r}",
                    )
                _assert_no_forbidden_patterns(
                    self,
                    combined,
                    EXPECTED_CURRICULUM_FACTS["forbidden_non_dutch_agencies"],
                    rel_path,
                )
                combined_by_level[level] = combined
                ps.assert_no_runtime_errors()

        all_w3 = "\n".join(combined_by_level.values())
        w3_pillars = (
            (r"(hoi\s+mam|niet\s+gebeld\s*(=|is)\s*geen\s+geld|whatsapp)", "WhatsApp friend-in-need fraud"),
            (r"(anydesk|teamviewer)", "Bankhelpdesk remote-access fraud"),
            (r"check\.veiliginternetten\.nl", "check.veiliginternetten.nl"),
            (r"politie\.nl/checkdeverkoper", "politie.nl/checkdeverkoper"),
            (r"stopheling\.nl", "stopheling.nl"),
            (r"\bgeldezel", "Geldezels / money mule"),
            (r"(strafblad|\bvog\b|\bhalt\b)", "HALT legal consequences (strafblad/VOG)"),
            (r"(nepvacature|indeed)", "Nepvacature / fake job reviews"),
            (r"(seed\s+phrase|herstelzin|private\s+key|priv[eé]sleutel|wallet|crypto)", "Crypto wallet / security defense"),
            (r"(address[\s-]+poisoning|rug[\s-]+pull)", "Crypto address poisoning / rug pull"),
            (r"\bdeepfake", "AI deepfake defense"),
            (r"(\barup\b|4-?ogen|recovery\s+scam)", "Arup CFO deepfake / 4-eyes / recovery scam"),
        )
        for pat, desc in w3_pillars:
            self.assertRegex(
                all_w3,
                re.compile(pat, re.IGNORECASE),
                f"Week 3 games (N1-N4) missing F09 curriculum topic: {desc}",
            )

    @e2e_meta(tier=1, area="A4", features=("F05", "F10", "F12"))
    def test_t1_a4_w4_floorplan_wifi_byod_ransomware_and_ap72h_curriculum(self) -> None:
        combined_by_level: dict[int, str] = {}
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 4)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                rendered, combined = _collect_rendered_and_config_text(ps.page)
                for pat in WEEK_LEVEL_EXPECTATIONS[4][level]:
                    self.assertRegex(
                        rendered,
                        re.compile(pat, re.IGNORECASE),
                        f"{rel_path} rendered text missing expected level signature {pat!r}",
                    )
                _assert_no_forbidden_patterns(
                    self,
                    combined,
                    EXPECTED_CURRICULUM_FACTS["forbidden_non_dutch_agencies"],
                    rel_path,
                )
                combined_by_level[level] = combined
                ps.assert_no_runtime_errors()

        all_w4 = "\n".join(combined_by_level.values())
        w4_pillars = (
            (r"(wi-?fi)", "Public Wi-Fi defense"),
            (r"\bpublicroam\b", "Publicroam"),
            (r"(\bvpn\b|hotspot)", "VPN / mobile hotspot"),
            (r"\bupdate", "OS/router/device updates"),
            (r"\busb", "Found USB drop defense"),
            (r"\bbyod\b", "BYOD hygiene"),
            (r"(3-2-1|offline\s+back-?up|back-?up)", "3-2-1 / offline backup"),
            (r"(loskoppel|stekker|kabel|isolatie|isoleer|isoleren|verbreek|verbreken|netwerkkabel)", "Ransomware node isolation"),
            (r"(niet\s+betalen|nooit\s+betalen|losgeld)", "Refuse ransom guidance"),
            (r"(nomoreransom\.org|no\s+more\s+ransom)", "No More Ransom"),
            (r"(tu\s*eindhoven|tu/e)", "TU/e 2025 incident"),
            (r"(mediamarkt|wannacry|notpetya|bakker\s+logistiek|\bvdl\b|\bknvb\b|universiteit\s+maastricht|hof\s+van\s+twente)", "Verified ransomware case"),
            (r"72\s*u(ur)?", "AVG 72-hour breach reporting window"),
            (r"(autoriteit\s+persoonsgegevens|\bap\b)", "Autoriteit Persoonsgegevens (AP)"),
        )
        for pat, desc in w4_pillars:
            self.assertRegex(
                all_w4,
                re.compile(pat, re.IGNORECASE),
                f"Week 4 games (N1-N4) missing F10 curriculum topic: {desc}",
            )


# =============================================================================
# CLASS 3: AREA A5 — PRACTICAL HTML GAMES WEEK 5 EXAM & CERTIFICATE — 6 TESTS
# =============================================================================


class TestTier1A5GamesW5Exam(_BrowserGameMixin, unittest.TestCase):
    """Tier 1 Area A5: Week 5 Cyber Response Desk, non-shaming sextortion & >=80% certificate."""

    @e2e_meta(tier=1, area="A5", features=("F06", "F11"))
    def test_t1_a5_all_four_w5_exam_games_exist_standalone_and_shell_contract(self) -> None:
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 5)]
            _, html = _read_game_html(self.root, level, 5)
            assert_zero_external_asset_refs_in_html(
                html, source_name=rel_path, allow_relative_local=False
            )
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=level, expected_week=5)
                assert_rocva_palette_present(ps.page)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A5", features=("F02", "F11"))
    def test_t1_a5_w5_practical_exam_desk_graphics_anti_mcq(self) -> None:
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 5)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                data = assert_practical_simulation_graphics(ps.page, week=5, level=level)
                _assert_stage_not_passive_mcq(ps.page, rel_path)
                self.assertGreaterEqual(
                    data["totalSvgCount"],
                    1,
                    f"{rel_path}: Week 5 exam desk must render inline SVG visuals",
                )
                assert_has_rich_graphics(ps.page)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A5", features=("F03", "F11"))
    def test_t1_a5_w5_live_interactions_explanation_and_reset_all_levels(self) -> None:
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 5)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                res = exercise_game_interactions(
                    ps.page, week=5, min_mutations=1, test_reset=True
                )
                self.assertGreaterEqual(res["mutations"], 1)
                self.assertGreaterEqual(
                    len(res["explanation_text"].strip()),
                    40,
                    f"{rel_path}: explanation drawer too short",
                )
                self.assertIsNotNone(res["after_reset"])
                assert res["after_reset"] is not None
                self.assertIn(res["after_reset"]["errors_count"], (0, None))
                self.assertFalse(res["after_reset"]["cert_visible"])
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A5", features=("F05", "F11", "F12"))
    def test_t1_a5_w5_exam_8step_sequencer_meldpunten_avg_and_n4_coaching(self) -> None:
        combined_by_level: dict[int, str] = {}
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 5)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                rendered, combined = _collect_rendered_and_config_text(ps.page)
                for pat in WEEK_LEVEL_EXPECTATIONS[5][level]:
                    self.assertRegex(
                        rendered,
                        re.compile(pat, re.IGNORECASE),
                        f"{rel_path} rendered text missing expected level signature {pat!r}",
                    )
                _assert_no_forbidden_patterns(
                    self,
                    combined,
                    EXPECTED_CURRICULUM_FACTS["forbidden_non_dutch_agencies"],
                    rel_path,
                )
                curr_meld_count = ps.page.evaluate(
                    "() => (window.ROCVA_CURRICULUM && Array.isArray(window.ROCVA_CURRICULUM.meldpunten)) "
                    "? window.ROCVA_CURRICULUM.meldpunten.length : null"
                )
                if curr_meld_count is not None:
                    self.assertGreaterEqual(
                        curr_meld_count,
                        13,
                        f"{rel_path}: window.ROCVA_CURRICULUM.meldpunten has only {curr_meld_count} entries (< 13)",
                    )
                combined_by_level[level] = combined
                ps.assert_no_runtime_errors()

        all_w5 = "\n".join(combined_by_level.values())

        # All 8 incident steps covered across Week 5 exam
        _, missing_steps = match_curriculum_items(
            all_w5, EXPECTED_CURRICULUM_FACTS["incident_steps"]
        )
        self.assertEqual(
            missing_steps,
            [],
            f"Week 5 exam games missing 8-step incident response step(s): {missing_steps}",
        )

        # >= 10 of 13 Dutch meldpunten including all 8 mandatory response meldpunten
        matched_meld, missing_meld = match_curriculum_items(
            all_w5, EXPECTED_CURRICULUM_FACTS["meldpunten_13"]
        )
        self.assertGreaterEqual(
            len(matched_meld),
            10,
            f"Week 5 exam games matched only {len(matched_meld)}/13 meldpunten; missing: {missing_meld}",
        )
        mandatory_response_ids = {
            "alarm_112",
            "fraudehelpdesk",
            "politie",
            "eigen_bank",
            "cmi",
            "helpwanted",
            "meldknop",
            "slachtofferhulp",
        }
        missing_mandatory = sorted(mandatory_response_ids - set(matched_meld))
        self.assertEqual(
            missing_mandatory,
            [],
            f"Week 5 exam games missing mandatory response meldpunt(en): {missing_mandatory}",
        )

        # N3-N4 AVG data minimization & spookfactuur IBAN ledger + N4 coaching & 72h AP
        n3_n4_text = f"{combined_by_level[3]}\n{combined_by_level[4]}"
        self.assertRegex(n3_n4_text, re.compile(r"\bavg\b", re.IGNORECASE))
        self.assertRegex(n3_n4_text, re.compile(r"spookfactu", re.IGNORECASE))
        self.assertRegex(n3_n4_text, re.compile(r"\biban\b", re.IGNORECASE))
        self.assertRegex(
            combined_by_level[4],
            re.compile(r"(meldcultuur|collega)", re.IGNORECASE),
            "Week 5 N4 must cover colleague meldcultuur coaching",
        )
        self.assertRegex(
            combined_by_level[4],
            re.compile(r"72\s*u(ur)?", re.IGNORECASE),
            "Week 5 N4 must cover 72-hour Autoriteit Persoonsgegevens breach triage",
        )

    @e2e_meta(tier=1, area="A5", features=("F05", "F11"))
    def test_t1_a5_w5_sextortion_trauma_informed_non_shaming_routing(self) -> None:
        all_chunks: list[str] = []
        for level in LEVELS:
            rel_path = GAME_PATHS[(level, 5)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                rendered, combined = _collect_rendered_and_config_text(ps.page)
                self.assertEqual(
                    find_victim_blaming_phrases(rendered),
                    [],
                    f"Victim-blaming phrase detected in rendered text of {rel_path}",
                )
                self.assertEqual(
                    find_victim_blaming_phrases(combined),
                    [],
                    f"Victim-blaming phrase detected in config/text of {rel_path}",
                )
                all_chunks.append(combined)
                ps.assert_no_runtime_errors()

        all_w5 = "\n".join(all_chunks)
        for pat in EXPECTED_CURRICULUM_FACTS["sextortion_safety"]["required_affirming"]:
            self.assertRegex(
                all_w5,
                re.compile(pat, re.IGNORECASE),
                f"Week 5 exam games missing trauma-informed sextortion support matching {pat!r}",
            )

    @e2e_meta(tier=1, area="A5", features=("F04", "F11"))
    def test_t1_a5_w5_certificate_unlock_svg_print_download_and_verify_code_all_levels(self) -> None:
        cases = (
            (1, 80, "Sanne de Vries"),
            (2, 88, "Bram Bakker"),
            (3, 94, "Fatima el-Mansouri"),
            (4, 100, "Renée van 't Hof"),
        )
        for lvl, score, name in cases:
            rel_path = GAME_PATHS[(lvl, 5)]
            with open_page(
                self.browser,
                self.server.url(rel_path),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                res = probe_certificate_contract(
                    ps.page,
                    level=lvl,
                    week=5,
                    score=score,
                    student_name=name,
                    klas="MBO-2A",
                    game_title=f"Week 5 Praktijkexamen N{lvl}",
                )
                expected_code = generate_verify_code(lvl, 5, score, name)
                self.assertTrue(res["unlocked"], f"{rel_path}: certificate failed to unlock at {score}%")
                self.assertTrue(res["has_svg_preview"], f"{rel_path}: missing SVG certificate preview")
                self.assertTrue(res["print_visible"], f"{rel_path}: missing [data-btn-print-cert]")
                self.assertTrue(res["download_visible"], f"{rel_path}: missing [data-btn-download-cert]")
                self.assertFalse(res["has_script_injection"], f"{rel_path}: unexpected script injection")
                self.assertEqual(
                    res["code"],
                    expected_code,
                    f"{rel_path}: generated code {res['code']!r} != normative {expected_code!r}",
                )
                self.assertEqual(
                    verify_completion_code(res["code"], name),
                    {"valid": True, "level": lvl, "week": 5, "score": score},
                )
                js_verify = ps.page.evaluate(
                    "([c, n]) => window.ROCvACyber.VerifyCode.verify(c, n)",
                    [res["code"], name],
                )
                self.assertTrue(
                    isinstance(js_verify, dict) and js_verify.get("valid") is True,
                    f"{rel_path}: live JS VerifyCode.verify rejected own code: {js_verify!r}",
                )
                self.assertIn(
                    name.lower(),
                    res["panel_text"].lower(),
                    f"{rel_path}: student name missing in certificate panel",
                )
                self.assertRegex(
                    res["panel_text"],
                    re.compile(r"(rocva|westpoort|mbo)", re.IGNORECASE),
                    f"{rel_path}: ROCvA Westpoort branding missing in certificate panel",
                )
                self.assertIsNotNone(res["stored_raw"], f"{rel_path}: SafeStorage did not persist result")
                assert res["stored_raw"] is not None
                parsed_store = json.loads(res["stored_raw"])
                self.assertIsInstance(parsed_store, dict)
                ps.assert_no_runtime_errors()


# =============================================================================
# CLASS 4: AREA A9 — CANVAS LMS `.imscc` EXPORTS (6 TESTS, ZERO BROWSERS)
# =============================================================================


class TestTier1A9CanvasImscc(unittest.TestCase):
    """Tier 1 Area A9: Master + 4 per-level `.imscc` exports, Dual-Delivery, SHA-256 parity & CLI."""

    @e2e_meta(tier=1, area="A9", features=("F15", "F16"))
    def test_t1_a9_master_imscc_full_integrity_and_20_games(self) -> None:
        root = get_project_root()
        master_path = root / IMSCC_FILES[0]
        self.assertTrue(
            master_path.is_file() and master_path.stat().st_size > 0,
            f"Missing or empty master archive: {master_path}",
        )
        expected_20 = expected_imscc_games(None)
        report = inspect_imscc(master_path, expected_games=expected_20)
        self.assertTrue(
            report.ok,
            f"Master .imscc validation failed:\n{report.format_errors()}",
        )
        self.assertTrue(report.has_canvas_export_flag, "Missing course_settings/canvas_export.txt flag")
        self.assertIn(report.schemaversion, VALID_CC_VERSIONS)
        self.assertIsNotNone(report.schema)
        assert report.schema is not None
        self.assertRegex(report.schema, CANVAS_SCHEMA_RE)
        self.assertTrue(bool((report.course_title or "").strip()), "Missing course title")
        self.assertEqual((report.course_locale or "").lower(), "nl")
        self.assertIn(report.default_view, VALID_COURSE_DEFAULT_VIEWS)
        self.assertEqual(len(report.bundled_games), 20)
        self.assertEqual(set(report.bundled_games), expected_20)
        self.assertGreaterEqual(len(report.modules), 5)
        self.assertGreaterEqual(len(report.wiki_pages), 5)
        self.assertGreaterEqual(len(report.assignments), 20)
        self.assertGreaterEqual(len(report.assignment_groups), 1)
        self.assertGreaterEqual(len(report.filebase_links), 20)

    @e2e_meta(tier=1, area="A9", features=("F15", "F16"))
    def test_t1_a9_per_level_imscc_archives_integrity_and_partitioning(self) -> None:
        root = get_project_root()
        union_games: set[str] = set()
        seen_per_level: list[set[str]] = []

        for level in LEVELS:
            rel_path = f"canvas-export/cyber-awareness-mbo-niveau-{level}.imscc"
            archive_path = root / rel_path
            self.assertTrue(
                archive_path.is_file() and archive_path.stat().st_size > 0,
                f"Missing or empty per-level archive: {archive_path}",
            )
            expected_5 = expected_imscc_games(level)
            report = inspect_imscc(archive_path, expected_games=expected_5)
            self.assertTrue(
                report.ok,
                f"{rel_path} validation failed:\n{report.format_errors()}",
            )
            self.assertTrue(report.has_canvas_export_flag)
            self.assertEqual((report.course_locale or "").lower(), "nl")
            actual_set = set(report.bundled_games)
            self.assertEqual(len(report.bundled_games), 5)
            self.assertEqual(actual_set, expected_5)
            self.assertGreaterEqual(len(report.modules), 5)
            self.assertGreaterEqual(len(report.assignments), 5)
            self.assertGreaterEqual(len(report.wiki_pages), 5)
            self.assertGreaterEqual(len(report.assignment_groups), 1)

            for prev_set in seen_per_level:
                self.assertEqual(
                    prev_set & actual_set,
                    set(),
                    f"Per-level archives must be pairwise disjoint; overlap: {prev_set & actual_set}",
                )
            seen_per_level.append(actual_set)
            union_games |= actual_set

        self.assertEqual(union_games, expected_imscc_games(None))

    @e2e_meta(tier=1, area="A9", features=("F16",))
    def test_t1_a9_validate_imscc_cli_passes_directory_and_all_five_archives(self) -> None:
        root = get_project_root()
        validator = root / "scripts" / "validate_imscc.py"
        self.assertTrue(validator.is_file(), f"Missing CLI validator: {validator}")

        dir_proc = run_validate_imscc_cli(root / "canvas-export", root=root)
        self.assertEqual(
            dir_proc.returncode,
            0,
            f"validate_imscc.py failed on canvas-export/ (exit {dir_proc.returncode}):\n"
            f"STDOUT:\n{dir_proc.stdout}\nSTDERR:\n{dir_proc.stderr}",
        )
        self.assertTrue(
            bool((dir_proc.stdout + dir_proc.stderr).strip()),
            "validate_imscc.py produced no diagnostic output on directory check",
        )

        for rel_path in IMSCC_FILES:
            archive_path = root / rel_path
            proc = run_validate_imscc_cli(archive_path, root=root)
            self.assertEqual(
                proc.returncode,
                0,
                f"validate_imscc.py failed on {rel_path} (exit {proc.returncode}):\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )

    @e2e_meta(tier=1, area="A9", features=("F15",))
    def test_t1_a9_dual_delivery_assignments_iframe_and_offline_filebase(self) -> None:
        root = get_project_root()
        archive_specs: list[tuple[str, int | None]] = [
            (IMSCC_FILES[0], None),
            (IMSCC_FILES[1], 1),
            (IMSCC_FILES[2], 2),
            (IMSCC_FILES[3], 3),
            (IMSCC_FILES[4], 4),
        ]

        for rel_path, lvl in archive_specs:
            archive_path = root / rel_path
            expected_games = expected_imscc_games(lvl)
            report = inspect_imscc(archive_path, expected_games=expected_games)
            self.assertTrue(
                report.ok,
                f"{rel_path} failed baseline inspection:\n{report.format_errors()}",
            )
            covered_games: set[str] = set()

            with zipfile.ZipFile(archive_path, "r") as zf:
                for asg_id, ainfo in report.assignments.items():
                    self.assertEqual(
                        ainfo.get("workflow_state"),
                        "published",
                        f"{rel_path}:{asg_id} workflow_state must be 'published', got {ainfo.get('workflow_state')!r}",
                    )
                    sub_types = {
                        s.strip()
                        for s in (ainfo.get("submission_types") or "").split(",")
                        if s.strip()
                    }
                    self.assertTrue(
                        {"online_text_entry", "online_upload"}.issubset(sub_types),
                        f"{rel_path}:{asg_id} submission_types {sub_types!r} must include "
                        "both 'online_text_entry' and 'online_upload'",
                    )

                    hpath = ainfo.get("html_path")
                    self.assertTrue(hpath, f"{rel_path}:{asg_id} missing html_path")
                    assert hpath is not None
                    html_str = zf.read(hpath).decode("utf-8")
                    chk = check_canvas_html_allowlist(
                        html_str,
                        source_name=f"{rel_path}:{hpath}",
                        allow_document_head=True,
                    )
                    self.assertTrue(
                        chk.ok,
                        f"{rel_path}:{hpath} violated Canvas HTML allowlist: {chk.issues}",
                    )

                    parser = _AssignmentDualDeliveryParser()
                    parser.feed(html_str)
                    parser.close()

                    if not parser.iframes:
                        continue

                    filebase_links: dict[str, list[tuple[str, bool]]] = {}
                    for href in parser.links:
                        resolved_fb = _resolve_filebase_game_link(href)
                        if resolved_fb is not None:
                            tgt, has_dl = resolved_fb
                            filebase_links.setdefault(tgt, []).append((href, has_dl))

                    for iframe_src, iframe_title in parser.iframes:
                        parsed = urllib.parse.urlsplit(iframe_src)
                        self.assertEqual(
                            parsed.scheme.lower(),
                            "https",
                            f"{rel_path}:{hpath} <iframe> src must use HTTPS: {iframe_src!r}",
                        )
                        self.assertTrue(
                            bool(iframe_title),
                            f"{rel_path}:{hpath} <iframe> missing accessible non-empty title attribute",
                        )
                        m = re.search(r"/games/(n[1-4]-w[1-5]-[a-z0-9-]+\.html)$", parsed.path)
                        self.assertIsNotNone(
                            m,
                            f"{rel_path}:{hpath} <iframe> src path does not end with canonical /games/<file>.html: {iframe_src!r}",
                        )
                        assert m is not None
                        game_fname = m.group(1)
                        qparams = urllib.parse.parse_qs(parsed.query)
                        self.assertEqual(
                            qparams.get("embed"),
                            ["true"],
                            f"{rel_path}:{hpath} <iframe> src missing ?embed=true: {iframe_src!r}",
                        )

                        expected_bundle_path = f"web_resources/games/{game_fname}"
                        matched_links = filebase_links.get(expected_bundle_path, [])
                        self.assertTrue(
                            bool(matched_links),
                            f"{rel_path}:{hpath} <iframe> references {game_fname!r} without matching "
                            f"$IMS-CC-FILEBASE$ offline download link to {expected_bundle_path!r} "
                            f"(found {sorted(filebase_links.keys())!r})",
                        )
                        self.assertTrue(
                            any(has_dl for _, has_dl in matched_links),
                            f"{rel_path}:{hpath} $IMS-CC-FILEBASE$ offline download link for {game_fname!r} "
                            f"must include query parameter canvas_download=1 per PROJECT.md § Architecture "
                            f"(found {[href for href, _ in matched_links]!r})",
                        )
                        covered_games.add(expected_bundle_path)

            self.assertEqual(
                covered_games,
                expected_games,
                f"{rel_path}: Dual-Delivery Assignment game coverage mismatch.\n"
                f"Missing: {sorted(expected_games - covered_games)}\n"
                f"Extra:   {sorted(covered_games - expected_games)}",
            )

    @e2e_meta(tier=1, area="A9", features=("F15", "F16"))
    def test_t1_a9_bundled_games_zero_cdn_and_sha256_parity_with_games_dir(self) -> None:
        root = get_project_root()
        disk_sha256: dict[str, str] = {}
        for rel_game in GAME_PATHS.values():
            disk_path = root / rel_game
            self.assertTrue(disk_path.is_file(), f"Missing standalone game on disk: {disk_path}")
            disk_sha256[f"web_resources/{rel_game}"] = hashlib.sha256(
                disk_path.read_bytes()
            ).hexdigest()

        archive_specs: list[tuple[str, int | None]] = [
            (IMSCC_FILES[0], None),
            (IMSCC_FILES[1], 1),
            (IMSCC_FILES[2], 2),
            (IMSCC_FILES[3], 3),
            (IMSCC_FILES[4], 4),
        ]
        for rel_archive, lvl in archive_specs:
            archive_path = root / rel_archive
            self.assertTrue(archive_path.is_file(), f"Missing archive: {archive_path}")
            expected_entries = expected_imscc_games(lvl)
            with zipfile.ZipFile(archive_path, "r") as zf:
                zip_names = set(zf.namelist())
                for entry in sorted(expected_entries):
                    self.assertIn(
                        entry,
                        zip_names,
                        f"{rel_archive} missing expected bundled game {entry!r}",
                    )
                    raw_bytes = zf.read(entry)
                    html_text = raw_bytes.decode("utf-8")
                    assert_zero_external_asset_refs_in_html(
                        html_text,
                        source_name=f"{rel_archive}:{entry}",
                        allow_relative_local=False,
                    )
                    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
                    self.assertEqual(
                        actual_sha,
                        disk_sha256[entry],
                        f"Byte-for-byte SHA-256 mismatch between disk and {rel_archive}:{entry}",
                    )

    @e2e_meta(tier=1, area="A9", features=("F15",))
    def test_t1_a9_canvas_readme_dutch_import_guide_completeness(self) -> None:
        root = get_project_root()
        guide_path = root / "canvas-export" / "README-CANVAS.md"
        self.assertTrue(guide_path.is_file(), f"Missing Dutch Canvas guide: {guide_path}")
        text = guide_path.read_text(encoding="utf-8")
        self.assertGreaterEqual(len(text), 500, f"README-CANVAS.md too short ({len(text)} chars)")

        required_items = (
            (r"cyber-awareness-mbo-alle-niveaus\.imscc", "Master .imscc filename"),
            (r"cyber-awareness-mbo-niveau-1\.imscc", "Niveau 1 .imscc filename"),
            (r"cyber-awareness-mbo-niveau-2\.imscc", "Niveau 2 .imscc filename"),
            (r"cyber-awareness-mbo-niveau-3\.imscc", "Niveau 3 .imscc filename"),
            (r"cyber-awareness-mbo-niveau-4\.imscc", "Niveau 4 .imscc filename"),
            (r"(importeren|import|common\s+cartridge)", "Canvas import instructions"),
            (r"(iframe|--base-url)", "Dual-Delivery iframe / --base-url docs"),
            (r"(offline|download)", "Offline HTML download fallback docs"),
            (r"(verificatiecode|certificaat|80%|speedgrader|docent\.html)", "Submission & verification docs"),
            (r"validate_imscc\.py", "Automated validate_imscc.py verification"),
        )
        for pat, desc in required_items:
            self.assertRegex(
                text,
                re.compile(pat, re.IGNORECASE),
                f"canvas-export/README-CANVAS.md missing {desc} (pattern {pat!r})",
            )
