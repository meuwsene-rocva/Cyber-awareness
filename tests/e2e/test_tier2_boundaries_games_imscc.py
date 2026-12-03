"""Tier 2 Opaque-Box E2E Boundary, Edge & Negative Tests — Practical Games (W1-W5) & Canvas `.imscc`.

Covers Feature Areas:
- A3 Boundaries (W1 & W2): hover-only clues, ?embed=true & iframe auto-embed, SafeStorage SecurityError, iPad touch/overflow, repeated reset & mute, strict zero-relative/file:// (F02, F03, F06, F07, F08) — 6 tests
- A4 Boundaries (W3 & W4): hover-only clues, ?embed=true & iframe auto-embed, SafeStorage SecurityError, iPad touch/overflow, prefers-reduced-motion safety, strict zero-CDN/file:// & reset stability (F02, F03, F06, F09, F10) — 6 tests
- A5 Boundaries (W5 Exam): exact 79% blocked vs 80%/100% unlocked, empty/whitespace name rejection, accented/multi-space normalization, XSS escaping, SafeStorage+embed cert unlock, iPad ergonomics with cert (F02, F03, F04, F11) — 6 tests
- A9 Boundaries (Canvas `.imscc`): anti-always-fail baseline + all 16 SYNTHETIC_IMSCC_MUTATIONS + non-ZIP/CRC-corrupt/mixed-dir/missing-path CLI checks + strict real-archive allowlist/zero-CDN audit + Canvas pitfalls & `--base-url` custom build (F15, F16) — 7 tests

Zero import-time side effects: no file I/O, no sockets, no Playwright imports on module import.
"""

from __future__ import annotations

from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
from typing import Any
import unittest
import urllib.parse
import zipfile

from tests.e2e.helpers import (
    DOM_SELECTORS,
    E2EBrowserSession,
    GAME_PATHS,
    IMSCC_FILES,
    LEVELS,
    StaticSiteServer,
    VALID_ASSIGNMENT_WORKFLOW_STATES,
    VALID_MODULE_WORKFLOW_STATES,
    VALID_WIKI_WORKFLOW_STATES,
    VERIFY_CODE_SALT,
    VIEWPORT_DESKTOP,
    VIEWPORT_IPAD,
    assert_game_shell_contract,
    assert_min_touch_targets,
    assert_no_horizontal_overflow,
    assert_no_hover_only_clues,
    assert_practical_simulation_graphics,
    assert_zero_external_asset_refs_in_html,
    check_canvas_html_allowlist,
    create_synthetic_imscc,
    e2e_meta,
    exercise_game_interactions,
    expected_imscc_games,
    generate_verify_code,
    get_project_root,
    inspect_imscc,
    normalize_student_name,
    open_explanation_drawer,
    open_page,
    probe_certificate_contract,
    read_game_state,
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


class _BrowserGameBoundaryMixin:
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
# SHARED OPAQUE-BOX BOUNDARY HELPERS
# =============================================================================


def _raw_fnv1a_forged_checksum(level: int, week: int, score: int, name: str) -> str:
    """Compute raw normative FNV-1a 32-bit folded 4-hex checksum without range guard."""
    normalized = normalize_student_name(name)
    payload = f"v1|N{level}|W{week}|{score}|{normalized}|{VERIFY_CODE_SALT}"
    h = 0x811C9DC5
    for byte in payload.encode("utf-8"):
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    folded = ((h >> 16) ^ (h & 0xFFFF)) & 0xFFFF
    return f"{folded:04X}"


_VERIFY_CODE_RE = re.compile(r"ROCVA-N[1-4]-W[1-5]-[0-9]{2,3}-[0-9A-F]{4}\b")


def _assert_iframe_auto_embed(
    tc: unittest.TestCase,
    browser: E2EBrowserSession,
    parent_url: str,
    game_url: str,
    expected_level: int,
    expected_week: int,
    *,
    stub_storage_error: bool | str = False,
) -> None:
    """Mount `game_url` (WITHOUT `?embed=true`) inside an `<iframe>` and verify auto-embed (+ optional storage fault)."""
    es = DOM_SELECTORS["embed"]
    gs = DOM_SELECTORS["game"]
    with open_page(
        browser,
        parent_url,
        block_external=True,
        stub_storage_error=stub_storage_error,
        viewport=VIEWPORT_DESKTOP,
    ) as ps:
        ps.page.evaluate(
            """(src) => new Promise((resolve, reject) => {
                const iframe = document.createElement('iframe');
                iframe.id = 'canvas-embed-sim';
                iframe.title = 'Canvas iframe simulatie';
                iframe.width = '960';
                iframe.height = '760';
                iframe.onload = () => resolve(true);
                iframe.onerror = () => reject(new Error('Failed to load game iframe'));
                iframe.src = src;
                document.body.appendChild(iframe);
            })""",
            game_url,
        )
        handle = ps.page.locator("#canvas-embed-sim").element_handle()
        tc.assertIsNotNone(handle, f"Failed to mount iframe for {game_url}")
        assert handle is not None
        frame = handle.content_frame()
        tc.assertIsNotNone(frame, f"content_frame() was None for {game_url}")
        assert frame is not None
        frame.wait_for_selector(gs["game_root"], state="visible", timeout=10000)

        tc.assertEqual(
            frame.locator(es["embed_root"]).count(),
            1,
            f"Game {game_url} inside <iframe> failed to auto-set html[data-embed='true']",
        )
        tc.assertTrue(
            frame.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())"),
            f"EmbedMode.isEmbed() returned False inside <iframe> for {game_url}",
        )
        lvl_attr = frame.locator(gs["game_level"]).first.get_attribute("data-game-level")
        wk_attr = frame.locator(gs["game_week"]).first.get_attribute("data-game-week")
        tc.assertEqual(int(lvl_attr or -1), expected_level)
        tc.assertEqual(int(wk_attr or -1), expected_week)

        hidden_els = frame.locator(es["hide_in_embed"])
        tc.assertGreaterEqual(
            hidden_els.count(),
            1,
            f"{game_url} missing [data-hide-in-embed] chrome elements",
        )
        for idx in range(hidden_els.count()):
            tc.assertFalse(
                hidden_els.nth(idx).is_visible(),
                f"[data-hide-in-embed] element #{idx} remained visible inside <iframe> for {game_url}",
            )

        if stub_storage_error:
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
            tc.assertEqual(
                direct_ls_err,
                "SecurityError",
                f"Expected direct window.localStorage inside <iframe> to throw SecurityError "
                f"(mode={stub_storage_error!r}), got {direct_ls_err!r}",
            )
            mem_roundtrip = frame.evaluate(
                """() => {
                    const ss = window.ROCvACyber.SafeStorage;
                    ss.set('e2e_iframe_probe', { ok: true, mode: 'iframe' });
                    const got = ss.get('e2e_iframe_probe', null);
                    ss.remove('e2e_iframe_probe');
                    const after = ss.get('e2e_iframe_probe', 'gone');
                    return { got, after };
                }"""
            )
            tc.assertEqual(
                mem_roundtrip,
                {"got": {"ok": True, "mode": "iframe"}, "after": "gone"},
                f"SafeStorage in-memory fallback failed inside <iframe> under {stub_storage_error!r}: {mem_roundtrip!r}",
            )
        ps.assert_no_runtime_errors()


def _assert_score_and_progress_reset(
    tc: unittest.TestCase,
    initial: dict[str, Any],
    during_play: dict[str, Any],
    after_reset: dict[str, Any],
    label: str,
) -> None:
    """Verify `Opnieuw` resets errors, and reverts score/progress if they increased during play."""
    tc.assertIn(
        after_reset["errors_count"],
        (0, None),
        f"{label}: errors_count non-zero after Opnieuw reset: {after_reset['errors_count']!r}",
    )
    if (
        during_play["score_pct"] is not None
        and during_play["score_pct"] > 0
        and (initial["score_pct"] is None or during_play["score_pct"] > initial["score_pct"])
    ):
        expected_scores: set[int | None] = {0, initial["score_pct"]}
        tc.assertIn(
            after_reset["score_pct"],
            expected_scores,
            f"{label}: score_pct increased to {during_play['score_pct']}% during play but "
            f"did not reset to baseline {expected_scores!r} after Opnieuw "
            f"(got {after_reset['score_pct']!r})",
        )
    if (
        during_play["progress_done"] is not None
        and during_play["progress_done"] > 0
        and (initial["progress_done"] is None or during_play["progress_done"] > initial["progress_done"])
    ):
        expected_done: set[int | None] = {0, initial["progress_done"]}
        tc.assertIn(
            after_reset["progress_done"],
            expected_done,
            f"{label}: progress_done increased to {during_play['progress_done']} during play but "
            f"did not reset to baseline {expected_done!r} after Opnieuw "
            f"(got {after_reset['progress_done']!r})",
        )


def _assert_cert_hidden_after_reset(
    tc: unittest.TestCase,
    page: Any,
    *,
    label: str,
    generated_code: str = "",
    is_touch: bool = False,
) -> None:
    """Click `[data-btn-reset]` while `[data-certificate-panel]` is visible and verify it hides cleanly."""
    gs = DOM_SELECTORS["game"]
    tc.assertTrue(
        read_game_state(page)["cert_visible"],
        f"{label}: expected [data-certificate-panel] to be visible before clicking Opnieuw",
    )
    reset_btn = page.locator(gs["btn_reset"]).first
    if is_touch:
        reset_btn.tap()
    else:
        reset_btn.click()
    page.wait_for_timeout(150)

    after_reset = read_game_state(page)
    tc.assertFalse(
        after_reset["cert_visible"],
        f"{label}: clicking [data-btn-reset] (Opnieuw) failed to hide visible [data-certificate-panel]",
    )
    visible_body = page.locator("body").inner_text()
    if generated_code:
        tc.assertNotIn(
            generated_code,
            visible_body,
            f"{label}: generated completion code {generated_code!r} remained visible on page after clicking Opnieuw",
        )
    out_loc = page.locator(gs["verify_code_output"]).first
    if out_loc.count() > 0 and out_loc.is_visible():
        out_val = page.evaluate(
            """(sel) => {
                const el = document.querySelector(sel);
                if (!el) return '';
                return ((el.value !== undefined && el.value !== '' ? el.value : el.textContent) || '').trim();
            }""",
            gs["verify_code_output"],
        )
        tc.assertIsNone(
            _VERIFY_CODE_RE.search(out_val),
            f"{label}: visible [data-verify-code-output] retained completion code {out_val!r} after Opnieuw",
        )


def _assert_visible_cert_cleared_by_reset(
    tc: unittest.TestCase,
    page: Any,
    *,
    level: int,
    week: int,
    label: str,
    is_touch: bool = False,
) -> None:
    """Reveal `[data-certificate-panel]` via public `Certificate.show`, then prove `Opnieuw` hides it."""
    gs = DOM_SELECTORS["game"]
    had_inline_display = page.evaluate(
        """(sel) => {
            const panel = document.querySelector(sel);
            return panel ? (panel.style.display || '') : '';
        }""",
        gs["certificate_panel"],
    )
    cert_res = probe_certificate_contract(
        page,
        level=level,
        week=week,
        score=90,
        student_name="Reset Test",
        game_title=f"Week {week} N{level}",
    )
    tc.assertTrue(
        cert_res["unlocked"],
        f"{label}: Certificate.show did not unlock at 90% before reset check (res={cert_res!r})",
    )
    if not had_inline_display:
        page.evaluate(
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
    _assert_cert_hidden_after_reset(
        tc,
        page,
        label=label,
        generated_code=cert_res["code"],
        is_touch=is_touch,
    )


def _read_mute_ui_state(mute_btn: Any) -> dict[str, str | None]:
    return {
        "aria_pressed": mute_btn.get_attribute("aria-pressed"),
        "aria_label": (mute_btn.get_attribute("aria-label") or "").strip(),
        "text": (mute_btn.inner_text() or "").strip(),
    }


def _assert_reset_idempotency_and_mute(
    tc: unittest.TestCase,
    page: Any,
    *,
    level: int,
    week: int,
    label: str,
) -> None:
    """Exercise live actions, score/progress/cert reset, 3x consecutive resets, 2nd cycle & flexible mute sync."""
    gs = DOM_SELECTORS["game"]
    initial = read_game_state(page)
    res1 = exercise_game_interactions(page, week=week, min_mutations=1, test_reset=True)
    tc.assertIsNotNone(res1["after_reset"])
    assert res1["after_reset"] is not None
    _assert_score_and_progress_reset(tc, initial, res1["after"], res1["after_reset"], label)

    reset_btn = page.locator(gs["btn_reset"]).first
    for _ in range(3):
        reset_btn.click()
        page.wait_for_timeout(80)

    mid_state = read_game_state(page)
    _assert_score_and_progress_reset(tc, initial, res1["after"], mid_state, label)
    tc.assertFalse(
        mid_state["cert_visible"],
        f"{label}: certificate panel visible after 3x Opnieuw reset",
    )
    if mid_state["score_pct"] is not None:
        tc.assertGreaterEqual(mid_state["score_pct"], 0)
        tc.assertLessEqual(mid_state["score_pct"], 100)

    # Second live interaction cycle proves repeated resets leave all controls interactive and reset cleanly
    res2 = exercise_game_interactions(page, week=week, min_mutations=1, test_reset=True)
    tc.assertGreaterEqual(res2["mutations"], 1)
    tc.assertIsNotNone(res2["after_reset"])
    assert res2["after_reset"] is not None
    _assert_score_and_progress_reset(tc, initial, res2["after"], res2["after_reset"], label)

    # Explicitly display certificate panel and verify Opnieuw hides it and clears visible code
    _assert_visible_cert_cleared_by_reset(tc, page, level=level, week=week, label=label)

    # Mute button: SoundFX.isMuted() must always toggle; UI sync via aria-pressed OR aria-label/visible text
    mute_btn = page.locator(gs["btn_mute"]).first
    m0 = page.evaluate("() => window.ROCvACyber.SoundFX.isMuted()")
    ui0 = _read_mute_ui_state(mute_btn)
    uses_aria_pressed = ui0["aria_pressed"] in ("true", "false")

    mute_btn.click()
    page.wait_for_timeout(80)
    m1 = page.evaluate("() => window.ROCvACyber.SoundFX.isMuted()")
    ui1 = _read_mute_ui_state(mute_btn)
    tc.assertEqual(m1, not m0, f"{label}: [data-btn-mute] did not toggle SoundFX.isMuted()")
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
            f"{label}: [data-btn-mute] lacks aria-pressed and neither aria-label nor button text changed on toggle "
            f"(before={ui0!r}, after={ui1!r})",
        )

    mute_btn.click()
    page.wait_for_timeout(80)
    m2 = page.evaluate("() => window.ROCvACyber.SoundFX.isMuted()")
    ui2 = _read_mute_ui_state(mute_btn)
    tc.assertEqual(m2, m0, f"{label}: [data-btn-mute] did not restore SoundFX.isMuted() on 2nd click")
    if uses_aria_pressed:
        tc.assertEqual(ui2["aria_pressed"], ui0["aria_pressed"])
    else:
        tc.assertEqual(ui2["aria_label"], ui0["aria_label"])
        tc.assertEqual(ui2["text"], ui0["text"])


def _assert_locked_standalone_boundary(tc: unittest.TestCase, page: Any, label: str) -> None:
    tc.assertEqual(
        page.locator(DOM_SELECTORS["portal"]["launch_game"]).count(),
        0,
        f"{label}: locked standalone game must not embed portal [data-launch-game] controls",
    )
    tc.assertEqual(
        page.locator(DOM_SELECTORS["portal"]["level_select"]).count(),
        0,
        f"{label}: locked standalone game must not embed portal [data-level-select] switcher",
    )


# =============================================================================
# CLASS 1: AREA A3 BOUNDARIES — WEEK 1 & WEEK 2 (N1-N4) — 6 TESTS
# =============================================================================


class TestTier2A3BoundariesW1W2(_BrowserGameBoundaryMixin, unittest.TestCase):
    """Tier 2 Area A3: Hover-only, embed/iframe, SafeStorage, iPad touch, reset/mute & file:// on W1-W2."""

    @e2e_meta(tier=2, area="A3", features=("F02", "F07", "F08"))
    def test_t2_a3_zero_hover_only_clues_all_w1_w2_games(self) -> None:
        for week in (1, 2):
            for level in LEVELS:
                rel_path = GAME_PATHS[(level, week)]
                with open_page(
                    self.browser,
                    self.server.url(rel_path),
                    block_external=True,
                    viewport=VIEWPORT_DESKTOP,
                ) as ps:
                    assert_no_hover_only_clues(ps.page)
                    open_explanation_drawer(ps.page)
                    assert_no_hover_only_clues(ps.page)
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A3", features=("F03", "F07", "F08"))
    def test_t2_a3_embed_mode_query_and_iframe_auto_detection_w1_w2(self) -> None:
        es = DOM_SELECTORS["embed"]
        gs = DOM_SELECTORS["game"]

        # Direct non-embed load must have isEmbed() == False
        with open_page(
            self.browser,
            self.server.url(GAME_PATHS[(1, 1)]),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            self.assertFalse(
                ps.page.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())")
            )
            ps.assert_no_runtime_errors()

        # ?embed=true query mode across W1 & W2
        for lvl, wk in ((1, 1), (4, 1), (2, 2), (3, 2)):
            rel = GAME_PATHS[(lvl, wk)]
            with open_page(
                self.browser,
                self.server.url(rel, query={"embed": "true"}),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                self.assertEqual(ps.page.locator(es["embed_root"]).count(), 1)
                self.assertTrue(
                    ps.page.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())")
                )
                hidden_els = ps.page.locator(es["hide_in_embed"])
                self.assertGreaterEqual(hidden_els.count(), 1)
                for idx in range(hidden_els.count()):
                    self.assertFalse(hidden_els.nth(idx).is_visible())
                self.assertTrue(ps.page.locator(gs["game_root"]).first.is_visible())
                assert_no_horizontal_overflow(ps.page)
                ps.assert_no_runtime_errors()

        # Real <iframe> auto-detection WITHOUT ?embed=true
        for lvl, wk in ((2, 1), (4, 2)):
            _assert_iframe_auto_embed(
                self,
                self.browser,
                self.server.url("games/"),
                self.server.url(GAME_PATHS[(lvl, wk)]),
                expected_level=lvl,
                expected_week=wk,
            )

    @e2e_meta(tier=2, area="A3", features=("F03", "F07", "F08"))
    def test_t2_a3_safestorage_security_error_resilience_during_w1_w2_play(self) -> None:
        gs = DOM_SELECTORS["game"]
        cases = (
            (1, 1, "getter"),
            (3, 1, "getter"),
            (2, 2, "methods"),
            (4, 2, "methods"),
        )
        for lvl, wk, mode in cases:
            with open_page(
                self.browser,
                self.server.url(GAME_PATHS[(lvl, wk)]),
                block_external=True,
                stub_storage_error=mode,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=lvl, expected_week=wk)
                exercise_game_interactions(ps.page, week=wk, min_mutations=1, test_reset=True)
                ps.page.locator(gs["btn_mute"]).first.click()
                ps.page.wait_for_timeout(80)
                mem_val = ps.page.evaluate(
                    """() => {
                        window.ROCvACyber.SafeStorage.set('e2e_mem', { ok: true });
                        return window.ROCvACyber.SafeStorage.get('e2e_mem', null);
                    }"""
                )
                self.assertEqual(mem_val, {"ok": True})
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A3", features=("F02", "F07", "F08"))
    def test_t2_a3_ipad_touch_targets_and_zero_overflow_w1_w2(self) -> None:
        touch_play_set = {(1, 1), (4, 1), (2, 2), (4, 2)}
        for week in (1, 2):
            for level in LEVELS:
                rel = GAME_PATHS[(level, week)]
                with open_page(
                    self.browser,
                    self.server.url(rel),
                    block_external=True,
                    viewport=VIEWPORT_IPAD,
                    has_touch=True,
                ) as ps:
                    assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                    assert_min_touch_targets(ps.page, min_px=44)
                    if (level, week) in touch_play_set:
                        exercise_game_interactions(
                            ps.page,
                            week=week,
                            min_mutations=1,
                            test_reset=True,
                            is_touch=True,
                        )
                        assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A3", features=("F03", "F07", "F08"))
    def test_t2_a3_repeated_reset_idempotency_and_mute_toggle_w1_w2(self) -> None:
        for lvl, wk in ((1, 1), (2, 1), (4, 1), (1, 2), (3, 2)):
            rel = GAME_PATHS[(lvl, wk)]
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                _assert_reset_idempotency_and_mute(self, ps.page, level=lvl, week=wk, label=rel)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A3", features=("F06", "F07", "F08"))
    def test_t2_a3_strict_standalone_zero_relative_assets_and_file_uri_w1_w2(self) -> None:
        for week in (1, 2):
            for level in LEVELS:
                rel = GAME_PATHS[(level, week)]
                path = self.root / rel
                self.assertTrue(path.is_file(), f"Missing standalone game: {path}")
                assert_zero_external_asset_refs_in_html(
                    path.read_text(encoding="utf-8"),
                    source_name=rel,
                    allow_relative_local=False,
                )

        for lvl, wk in ((1, 1), (4, 2)):
            rel = GAME_PATHS[(lvl, wk)]
            uri = (self.root / rel).resolve().as_uri()
            with open_page(
                self.browser,
                uri,
                block_external=True,
                allow_file_scheme=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=lvl, expected_week=wk)
                _assert_locked_standalone_boundary(self, ps.page, rel)
                ps.assert_no_runtime_errors()


# =============================================================================
# CLASS 2: AREA A4 BOUNDARIES — WEEK 3 & WEEK 4 (N1-N4) — 6 TESTS
# =============================================================================


class TestTier2A4BoundariesW3W4(_BrowserGameBoundaryMixin, unittest.TestCase):
    """Tier 2 Area A4: Hover-only, embed/iframe, SafeStorage, iPad touch, reduced-motion & file:// on W3-W4."""

    @e2e_meta(tier=2, area="A4", features=("F02", "F09", "F10"))
    def test_t2_a4_zero_hover_only_clues_all_w3_w4_games(self) -> None:
        for week in (3, 4):
            for level in LEVELS:
                rel = GAME_PATHS[(level, week)]
                with open_page(
                    self.browser,
                    self.server.url(rel),
                    block_external=True,
                    viewport=VIEWPORT_DESKTOP,
                ) as ps:
                    assert_no_hover_only_clues(ps.page)
                    open_explanation_drawer(ps.page)
                    assert_no_hover_only_clues(ps.page)
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A4", features=("F03", "F09", "F10"))
    def test_t2_a4_embed_mode_query_and_iframe_auto_detection_w3_w4(self) -> None:
        es = DOM_SELECTORS["embed"]
        gs = DOM_SELECTORS["game"]

        with open_page(
            self.browser,
            self.server.url(GAME_PATHS[(1, 3)]),
            block_external=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            self.assertFalse(
                ps.page.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())")
            )
            ps.assert_no_runtime_errors()

        for lvl, wk in ((1, 3), (4, 3), (2, 4), (4, 4)):
            rel = GAME_PATHS[(lvl, wk)]
            with open_page(
                self.browser,
                self.server.url(rel, query={"embed": "true"}),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                self.assertEqual(ps.page.locator(es["embed_root"]).count(), 1)
                self.assertTrue(
                    ps.page.evaluate("() => Boolean(window.ROCvACyber.EmbedMode.isEmbed())")
                )
                hidden_els = ps.page.locator(es["hide_in_embed"])
                self.assertGreaterEqual(hidden_els.count(), 1)
                for idx in range(hidden_els.count()):
                    self.assertFalse(hidden_els.nth(idx).is_visible())
                self.assertTrue(ps.page.locator(gs["game_root"]).first.is_visible())
                assert_no_horizontal_overflow(ps.page)
                ps.assert_no_runtime_errors()

        for lvl, wk in ((3, 3), (1, 4)):
            _assert_iframe_auto_embed(
                self,
                self.browser,
                self.server.url("games/"),
                self.server.url(GAME_PATHS[(lvl, wk)]),
                expected_level=lvl,
                expected_week=wk,
            )

    @e2e_meta(tier=2, area="A4", features=("F03", "F09", "F10"))
    def test_t2_a4_safestorage_security_error_resilience_during_w3_w4_play(self) -> None:
        gs = DOM_SELECTORS["game"]
        cases = (
            (1, 3, "getter"),
            (4, 3, "getter"),
            (2, 4, "methods"),
            (3, 4, "methods"),
        )
        for lvl, wk, mode in cases:
            with open_page(
                self.browser,
                self.server.url(GAME_PATHS[(lvl, wk)]),
                block_external=True,
                stub_storage_error=mode,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=lvl, expected_week=wk)
                exercise_game_interactions(ps.page, week=wk, min_mutations=1, test_reset=True)
                ps.page.locator(gs["btn_mute"]).first.click()
                ps.page.wait_for_timeout(80)
                mem_val = ps.page.evaluate(
                    """() => {
                        window.ROCvACyber.SafeStorage.set('e2e_mem', { ok: true });
                        return window.ROCvACyber.SafeStorage.get('e2e_mem', null);
                    }"""
                )
                self.assertEqual(mem_val, {"ok": True})
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A4", features=("F02", "F09", "F10"))
    def test_t2_a4_ipad_touch_targets_and_zero_overflow_w3_w4(self) -> None:
        touch_play_set = {(1, 3), (3, 3), (2, 4), (4, 4)}
        for week in (3, 4):
            for level in LEVELS:
                rel = GAME_PATHS[(level, week)]
                with open_page(
                    self.browser,
                    self.server.url(rel),
                    block_external=True,
                    viewport=VIEWPORT_IPAD,
                    has_touch=True,
                ) as ps:
                    assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                    assert_min_touch_targets(ps.page, min_px=44)
                    if (level, week) in touch_play_set:
                        exercise_game_interactions(
                            ps.page,
                            week=week,
                            min_mutations=1,
                            test_reset=True,
                            is_touch=True,
                        )
                        assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A4", features=("F02", "F09", "F10"))
    def test_t2_a4_prefers_reduced_motion_safety_on_w3_w4_animations(self) -> None:
        targets = ((1, 3), (3, 3), (4, 3), (1, 4), (2, 4), (4, 4))
        for lvl, wk in targets:
            rel = GAME_PATHS[(lvl, wk)]
            html = (self.root / rel).read_text(encoding="utf-8")
            self.assertRegex(
                html,
                re.compile(r"prefers-reduced-motion\s*:\s*reduce", re.IGNORECASE),
                f"{rel}: standalone CSS missing @media (prefers-reduced-motion: reduce) rule",
            )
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
                    )
                )
                assert_game_shell_contract(ps.page, expected_level=lvl, expected_week=wk)
                assert_practical_simulation_graphics(ps.page, week=wk, level=lvl)
                exercise_game_interactions(ps.page, week=wk, min_mutations=1, test_reset=True)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A4", features=("F03", "F06", "F09", "F10"))
    def test_t2_a4_strict_standalone_zero_cdn_file_uri_and_reset_stability_w3_w4(self) -> None:
        for week in (3, 4):
            for level in LEVELS:
                rel = GAME_PATHS[(level, week)]
                path = self.root / rel
                self.assertTrue(path.is_file(), f"Missing standalone game: {path}")
                assert_zero_external_asset_refs_in_html(
                    path.read_text(encoding="utf-8"),
                    source_name=rel,
                    allow_relative_local=False,
                )

        for lvl, wk in ((2, 3), (4, 4)):
            rel = GAME_PATHS[(lvl, wk)]
            uri = (self.root / rel).resolve().as_uri()
            with open_page(
                self.browser,
                uri,
                block_external=True,
                allow_file_scheme=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                assert_game_shell_contract(ps.page, expected_level=lvl, expected_week=wk)
                _assert_locked_standalone_boundary(self, ps.page, rel)
                _assert_reset_idempotency_and_mute(self, ps.page, level=lvl, week=wk, label=rel)
                ps.assert_no_runtime_errors()


# =============================================================================
# CLASS 3: AREA A5 BOUNDARIES — WEEK 5 EXAM, 79% VS 80%, NAMES & XSS — 6 TESTS
# =============================================================================


class TestTier2A5BoundariesW5Exam(_BrowserGameBoundaryMixin, unittest.TestCase):
    """Tier 2 Area A5: Exact 79% vs 80%/100% pass gate, empty/accented/XSS names, storage+embed & iPad."""

    @e2e_meta(tier=2, area="A5", features=("F04", "F11"))
    def test_t2_a5_certificate_exact_threshold_79_blocked_80_and_100_unlocked(self) -> None:
        # 1. Below threshold: score=79 on all 4 levels (+ score=0 on N1) MUST stay locked
        below_cases = [(lvl, 79) for lvl in LEVELS] + [(1, 0)]
        for lvl, score in below_cases:
            rel = GAME_PATHS[(lvl, 5)]
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                res = probe_certificate_contract(
                    ps.page,
                    level=lvl,
                    week=5,
                    score=score,
                    student_name="Sanne de Vries",
                )
                self.assertFalse(
                    res["unlocked"],
                    f"{rel}: certificate MUST NOT unlock at score={score}% (res={res!r})",
                )
                self.assertFalse(
                    res["form_visible"],
                    f"{rel}: certificate name/generate form must remain hidden at score={score}%",
                )
                self.assertFalse(
                    res["cert_controls_visible"],
                    f"{rel}: print/download controls must remain hidden at score={score}%",
                )
                self.assertEqual(res["code"], "", f"{rel}: code must be empty at score={score}%")
                self.assertIsNone(
                    _VERIFY_CODE_RE.search(res["panel_text"]),
                    f"{rel}: leaked completion code in panel_text at score={score}%: {res['panel_text']!r}",
                )
                ps.assert_no_runtime_errors()

        # 2. Exact pass threshold: score=80 on all 4 levels MUST unlock
        for lvl in LEVELS:
            rel = GAME_PATHS[(lvl, 5)]
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                res = probe_certificate_contract(
                    ps.page,
                    level=lvl,
                    week=5,
                    score=80,
                    student_name="Sanne de Vries",
                )
                self.assertTrue(res["unlocked"], f"{rel}: certificate MUST unlock at exact 80%")
                self.assertTrue(res["has_svg_preview"])
                self.assertTrue(res["print_visible"])
                self.assertTrue(res["download_visible"])
                self.assertEqual(
                    res["code"],
                    generate_verify_code(lvl, 5, 80, "Sanne de Vries"),
                )
                ps.assert_no_runtime_errors()

        # 3. Upper boundary: score=100 on N1 & N4 + out-of-range VerifyCode.verify rejection
        for lvl in (1, 4):
            rel = GAME_PATHS[(lvl, 5)]
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                res = probe_certificate_contract(
                    ps.page,
                    level=lvl,
                    week=5,
                    score=100,
                    student_name="Fatima el-Mansouri",
                )
                self.assertTrue(res["unlocked"])
                self.assertEqual(
                    res["code"],
                    generate_verify_code(lvl, 5, 100, "Fatima el-Mansouri"),
                )
                forged_79 = f"ROCVA-N1-W5-79-{_raw_fnv1a_forged_checksum(1, 5, 79, 'Sanne de Vries')}"
                forged_101 = f"ROCVA-N1-W5-101-{_raw_fnv1a_forged_checksum(1, 5, 101, 'Sanne de Vries')}"
                for bad_code in ("ROCVA-N1-W5-79-0000", "ROCVA-N1-W5-101-0000", forged_79, forged_101):
                    v = ps.page.evaluate(
                        "([c, n]) => window.ROCvACyber.VerifyCode.verify(c, n)",
                        [bad_code, "Sanne de Vries"],
                    )
                    self.assertFalse(
                        bool(isinstance(v, dict) and v.get("valid")),
                        f"{rel}: JS VerifyCode.verify must reject out-of-range {bad_code!r}, got {v!r}",
                    )
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A5", features=("F04", "F11"))
    def test_t2_a5_certificate_rejects_empty_and_whitespace_student_names(self) -> None:
        for lvl, score in ((1, 85), (4, 95)):
            rel = GAME_PATHS[(lvl, 5)]
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                for bad_name in ("", "     ", "\t  \n  "):
                    res = probe_certificate_contract(
                        ps.page,
                        level=lvl,
                        week=5,
                        score=score,
                        student_name=bad_name,
                    )
                    self.assertEqual(
                        res["code"],
                        "",
                        f"{rel}: must not generate code for blank/whitespace name {bad_name!r}",
                    )
                    self.assertFalse(
                        res["unlocked"],
                        f"{rel}: must not mark certificate unlocked for blank name {bad_name!r}",
                    )
                    self.assertIsNone(
                        _VERIFY_CODE_RE.search(res["panel_text"]),
                        f"{rel}: leaked code for blank name {bad_name!r}",
                    )

                # Valid name recovery on the same page
                rec = probe_certificate_contract(
                    ps.page,
                    level=lvl,
                    week=5,
                    score=score,
                    student_name="Sanne de Vries",
                )
                self.assertTrue(rec["unlocked"])
                self.assertEqual(
                    rec["code"],
                    generate_verify_code(lvl, 5, score, "Sanne de Vries"),
                )
                ws_verify = ps.page.evaluate(
                    "([c, n]) => window.ROCvACyber.VerifyCode.verify(c, n)",
                    [rec["code"], "   "],
                )
                self.assertFalse(
                    bool(isinstance(ws_verify, dict) and ws_verify.get("valid")),
                    f"{rel}: VerifyCode.verify must reject whitespace-only name",
                )
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A5", features=("F04", "F11"))
    def test_t2_a5_certificate_accented_and_multispace_name_normalization(self) -> None:
        cases = (
            (1, 80, "  Sanne   de   Vries  ", generate_verify_code(1, 5, 80, "sanne de vries"), "SANNE DE VRIES"),
            (4, 100, "Renée van 't Hof", "ROCVA-N4-W5-100-6E08", "renée van 't hof"),
            (4, 100, "Fatima el-Mansouri", "ROCVA-N4-W5-100-62B3", "  FATIMA   EL-MANSOURI "),
            (2, 84, "Zoë-Chloé O'Brien", generate_verify_code(2, 5, 84, "Zoë-Chloé O'Brien"), "zoë-chloé o'brien"),
            (3, 92, "Groß\tMüller", generate_verify_code(3, 5, 92, "Groß\tMüller"), "groß müller"),
        )
        for lvl, score, raw_name, expected_code, alt_name in cases:
            rel = GAME_PATHS[(lvl, 5)]
            with open_page(
                self.browser,
                self.server.url(rel),
                block_external=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                res = probe_certificate_contract(
                    ps.page,
                    level=lvl,
                    week=5,
                    score=score,
                    student_name=raw_name,
                )
                self.assertTrue(res["unlocked"])
                self.assertEqual(
                    res["code"],
                    expected_code,
                    f"{rel}: code mismatch for {raw_name!r}: got {res['code']!r}, expected {expected_code!r}",
                )
                self.assertTrue(verify_completion_code(res["code"], alt_name)["valid"])

                # Wrong student name & 1-char tampered checksum MUST fail JS verify
                wrong_name_res = ps.page.evaluate(
                    "([c, n]) => window.ROCvACyber.VerifyCode.verify(c, n)",
                    [res["code"], "Andere Student"],
                )
                self.assertFalse(bool(isinstance(wrong_name_res, dict) and wrong_name_res.get("valid")))

                last_ch = res["code"][-1]
                flipped_ch = "0" if last_ch != "0" else "1"
                tampered_code = res["code"][:-1] + flipped_ch
                tampered_res = ps.page.evaluate(
                    "([c, n]) => window.ROCvACyber.VerifyCode.verify(c, n)",
                    [tampered_code, raw_name],
                )
                self.assertFalse(bool(isinstance(tampered_res, dict) and tampered_res.get("valid")))
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A5", features=("F04", "F11"))
    def test_t2_a5_certificate_xss_payload_student_name_escaped_safely(self) -> None:
        payloads = (
            "<img src=x onerror=alert(1)>",
            "<script>window.__xss_probe=true</script>",
            '" onclick="window.__xss_probe=true" a="',
        )
        for lvl, score in ((2, 90), (4, 88)):
            rel = GAME_PATHS[(lvl, 5)]
            for payload in payloads:
                with open_page(
                    self.browser,
                    self.server.url(rel),
                    block_external=True,
                    viewport=VIEWPORT_DESKTOP,
                ) as ps:
                    dialogs: list[str] = []

                    def _on_dialog(d: Any) -> None:
                        dialogs.append(d.message)
                        try:
                            d.dismiss()
                        except Exception:
                            pass

                    ps.page.on("dialog", _on_dialog)
                    res = probe_certificate_contract(
                        ps.page,
                        level=lvl,
                        week=5,
                        score=score,
                        student_name=payload,
                    )
                    self.assertEqual(dialogs, [], f"{rel}: XSS dialog fired for payload {payload!r}")
                    self.assertFalse(
                        res["has_script_injection"],
                        f"{rel}: script injection detected for payload {payload!r}",
                    )
                    self.assertFalse(
                        ps.page.evaluate("() => Boolean(window.__xss_probe)"),
                        f"{rel}: window.__xss_probe triggered for payload {payload!r}",
                    )
                    injected = ps.page.locator(
                        '[data-certificate-panel] script, '
                        '[data-certificate-panel] img[onerror], '
                        '[data-certificate-panel] [onclick*="xss"]'
                    ).count()
                    self.assertEqual(
                        injected,
                        0,
                        f"{rel}: unescaped XSS DOM element found inside [data-certificate-panel]",
                    )

                    # Read actual accepted input value (handles spec-compliant maxlength attributes cleanly)
                    input_info = ps.page.evaluate(
                        """(sel) => {
                            const el = document.querySelector(sel);
                            if (!el) return { value: null, maxLength: -1 };
                            return {
                                value: el.value,
                                maxLength: typeof el.maxLength === 'number' ? el.maxLength : -1,
                            };
                        }""",
                        DOM_SELECTORS["game"]["student_name_input"],
                    )
                    if input_info["value"]:
                        accepted_name = input_info["value"]
                    elif input_info["maxLength"] and input_info["maxLength"] > 0:
                        accepted_name = payload[: input_info["maxLength"]]
                    else:
                        accepted_name = payload

                    self.assertTrue(
                        bool(accepted_name.strip()),
                        f"{rel}: accepted student name was empty for XSS payload {payload!r}",
                    )
                    self.assertTrue(
                        any(ch in accepted_name for ch in ("<", ">", '"', "'")),
                        f"{rel}: dangerous XSS characters were unexpectedly stripped before escaping: {accepted_name!r}",
                    )
                    expected_code = generate_verify_code(lvl, 5, score, accepted_name)
                    self.assertEqual(res["code"], expected_code)
                    self.assertTrue(verify_completion_code(res["code"], accepted_name)["valid"])
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A5", features=("F03", "F04", "F11"))
    def test_t2_a5_certificate_and_exam_under_safestorage_error_and_embed_mode(self) -> None:
        es = DOM_SELECTORS["embed"]
        gs = DOM_SELECTORS["game"]
        for lvl, mode in ((1, "getter"), (3, "methods")):
            rel = GAME_PATHS[(lvl, 5)]
            with open_page(
                self.browser,
                self.server.url(rel, query={"embed": "true"}),
                block_external=True,
                stub_storage_error=mode,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                self.assertEqual(ps.page.locator(es["embed_root"]).count(), 1)
                hidden_els = ps.page.locator(es["hide_in_embed"])
                self.assertGreaterEqual(hidden_els.count(), 1)
                for idx in range(hidden_els.count()):
                    self.assertFalse(hidden_els.nth(idx).is_visible())

                initial = read_game_state(ps.page)
                res_play = exercise_game_interactions(ps.page, week=5, min_mutations=1, test_reset=True)
                self.assertIsNotNone(res_play["after_reset"])
                assert res_play["after_reset"] is not None
                _assert_score_and_progress_reset(
                    self, initial, res_play["after"], res_play["after_reset"], rel
                )

                had_inline_display = ps.page.evaluate(
                    """(sel) => {
                        const panel = document.querySelector(sel);
                        return panel ? (panel.style.display || '') : '';
                    }""",
                    gs["certificate_panel"],
                )
                res = probe_certificate_contract(
                    ps.page,
                    level=lvl,
                    week=5,
                    score=88,
                    student_name="Bram van Dijk",
                )
                self.assertTrue(res["unlocked"], f"{rel}: certificate failed under embed + {mode} SecurityError")
                self.assertTrue(res["has_svg_preview"])
                self.assertTrue(res["print_visible"])
                self.assertTrue(res["download_visible"])
                self.assertEqual(
                    res["code"],
                    generate_verify_code(lvl, 5, 88, "Bram van Dijk"),
                )
                if not had_inline_display:
                    ps.page.evaluate(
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
                _assert_cert_hidden_after_reset(
                    self, ps.page, label=rel, generated_code=res["code"]
                )
                ps.assert_no_runtime_errors()

        # Verify automatic <iframe> detection WITHOUT ?embed=true combined with localStorage SecurityError (both modes)
        for lvl, mode in ((4, "getter"), (2, "methods")):
            _assert_iframe_auto_embed(
                self,
                self.browser,
                self.server.url("games/"),
                self.server.url(GAME_PATHS[(lvl, 5)]),
                expected_level=lvl,
                expected_week=5,
                stub_storage_error=mode,
            )

    @e2e_meta(tier=2, area="A5", features=("F02", "F04", "F11"))
    def test_t2_a5_ipad_touch_targets_no_hover_clues_and_zero_overflow_with_cert(self) -> None:
        gs = DOM_SELECTORS["game"]
        for lvl in LEVELS:
            rel = GAME_PATHS[(lvl, 5)]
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

                if lvl in (1, 4):
                    initial = read_game_state(ps.page)
                    res_play = exercise_game_interactions(
                        ps.page,
                        week=5,
                        min_mutations=1,
                        test_reset=True,
                        is_touch=True,
                    )
                    self.assertIsNotNone(res_play["after_reset"])
                    assert res_play["after_reset"] is not None
                    _assert_score_and_progress_reset(
                        self, initial, res_play["after"], res_play["after_reset"], rel
                    )
                    had_inline_display = ps.page.evaluate(
                        """(sel) => {
                            const panel = document.querySelector(sel);
                            return panel ? (panel.style.display || '') : '';
                        }""",
                        gs["certificate_panel"],
                    )
                    res = probe_certificate_contract(
                        ps.page,
                        level=lvl,
                        week=5,
                        score=90,
                        student_name="Sanne de Vries",
                    )
                    self.assertTrue(res["unlocked"])
                    assert_no_horizontal_overflow(ps.page, tolerance_px=2)
                    assert_min_touch_targets(ps.page, min_px=44)
                    if not had_inline_display:
                        ps.page.evaluate(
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
                    _assert_cert_hidden_after_reset(
                        self, ps.page, label=rel, generated_code=res["code"], is_touch=True
                    )
                ps.assert_no_runtime_errors()


# =============================================================================
# CLASS 4: AREA A9 BOUNDARIES — ALL 16 MUTATIONS, CONTAINER/CLI & PITFALLS (7 TESTS)
# =============================================================================


class TestTier2A9BoundariesCanvasImscc(unittest.TestCase):
    """Tier 2 Area A9: Full 16-mutation CLI negative matrix, ZIP/CRC faults, strict audits & --base-url."""

    _baseline_validated_roots: set[str] = set()

    def _ensure_valid_baseline_passes_cli(self, root: Path) -> None:
        """Anti-always-fail guard cached once per class & `--root` so any standalone A9 test catches always-1 CLI."""
        root_key = str(root.resolve())
        if root_key in self._baseline_validated_roots:
            return
        with tempfile.TemporaryDirectory() as tmpdir:
            valid_path = Path(tmpdir) / "valid-baseline.imscc"
            create_synthetic_imscc(valid_path, mutation=None)
            rep = inspect_imscc(valid_path)
            self.assertTrue(
                rep.ok,
                f"Synthetic valid baseline failed inspect_imscc:\n{rep.format_errors()}",
            )
            proc = run_validate_imscc_cli(valid_path, root=root)
            self.assertEqual(
                proc.returncode,
                0,
                f"validate_imscc.py rejected valid baseline synthetic .imscc (exit {proc.returncode}):\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )
        self._baseline_validated_roots.add(root_key)

    def _assert_mutation_rejected(
        self,
        mutation: str,
        expected_inspector_codes: set[str],
    ) -> None:
        root = get_project_root()
        self._ensure_valid_baseline_passes_cli(root)
        with tempfile.TemporaryDirectory() as tmpdir:
            mut_path = Path(tmpdir) / f"mut-{mutation}.imscc"
            create_synthetic_imscc(mut_path, mutation=mutation)

            rep = inspect_imscc(mut_path)
            self.assertFalse(
                rep.ok,
                f"Independent inspect_imscc unexpectedly accepted mutation {mutation!r}",
            )
            self.assertTrue(
                bool(rep.error_codes & expected_inspector_codes),
                f"inspect_imscc codes {rep.error_codes!r} did not overlap expected "
                f"{expected_inspector_codes!r} for mutation {mutation!r}",
            )

            proc = run_validate_imscc_cli(mut_path, root=root)
            self.assertNotEqual(
                proc.returncode,
                0,
                f"validate_imscc.py FALSELY EXITED 0 on defective archive mutation={mutation!r}!\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )
            combined_out = (proc.stdout + proc.stderr).strip()
            self.assertTrue(
                bool(combined_out),
                f"validate_imscc.py exited {proc.returncode} on {mutation!r} without any diagnostic message",
            )
            self.assertNotIn(
                "Traceback (most recent call last):",
                proc.stderr,
                f"validate_imscc.py crashed with unhandled Python traceback on {mutation!r}:\n{proc.stderr}",
            )

    @e2e_meta(tier=2, area="A9", features=("F15", "F16"))
    def test_t2_a9_cli_baseline_valid_and_rejects_flag_nested_malformed(self) -> None:
        root = get_project_root()
        self._ensure_valid_baseline_passes_cli(root)

        self._assert_mutation_rejected(
            "missing_canvas_export",
            {"missing_canvas_export_resource", "missing_canvas_export_file"},
        )
        self._assert_mutation_rejected(
            "nested_manifest",
            {"nested_manifest", "missing_root_manifest"},
        )
        self._assert_mutation_rejected(
            "malformed_xml",
            {"xml_parse_error"},
        )

    @e2e_meta(tier=2, area="A9", features=("F15", "F16"))
    def test_t2_a9_cli_rejects_xs_id_subheader_and_files_meta_faults(self) -> None:
        self._assert_mutation_rejected("bad_xs_id", {"invalid_xs_id"})
        self._assert_mutation_rejected("duplicate_xs_id", {"duplicate_xs_id"})
        self._assert_mutation_rejected("subheader_with_ref", {"subheader_with_identifierref"})
        self._assert_mutation_rejected("bad_files_meta_prefix", {"invalid_files_meta_path"})

    @e2e_meta(tier=2, area="A9", features=("F15", "F16"))
    def test_t2_a9_cli_rejects_canvas_html_allowlist_and_sandbox_faults(self) -> None:
        self._assert_mutation_rejected("disallowed_script_in_wiki", {"disallowed_html_tag"})
        self._assert_mutation_rejected(
            "disallowed_css_in_wiki",
            {"disallowed_css_property", "disallowed_css_position"},
        )
        self._assert_mutation_rejected(
            "disallowed_event_handler_in_wiki",
            {"disallowed_html_attr", "disallowed_url_scheme"},
        )
        self._assert_mutation_rejected("bad_iframe_sandbox", {"disallowed_iframe_sandbox"})

    @e2e_meta(tier=2, area="A9", features=("F15", "F16"))
    def test_t2_a9_cli_rejects_broken_tokens_and_dangling_references(self) -> None:
        self._assert_mutation_rejected("broken_filebase_link", {"broken_filebase_link"})
        self._assert_mutation_rejected("broken_wiki_reference", {"broken_wiki_reference"})
        self._assert_mutation_rejected(
            "missing_assignment_settings",
            {"missing_assignment_settings"},
        )
        self._assert_mutation_rejected(
            "dangling_assignment_group_ref",
            {"broken_assignment_group_ref"},
        )

    @e2e_meta(tier=2, area="A9", features=("F15", "F16"))
    def test_t2_a9_cli_rejects_external_cdn_corrupt_zip_and_mixed_dir(self) -> None:
        root = get_project_root()

        # 1. Mutation #16: external CDN script in bundled game
        self._assert_mutation_rejected("external_cdn_in_game", {"external_asset_in_game"})

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)

            # 2. Non-ZIP garbage file
            not_zip = tmp / "not-a-zip.imscc"
            not_zip.write_bytes(b"NOT A ZIP FILE\n")
            rep_nz = inspect_imscc(not_zip)
            self.assertFalse(rep_nz.ok)
            self.assertIn("invalid_zip", rep_nz.error_codes)
            proc_nz = run_validate_imscc_cli(not_zip, root=root)
            self.assertNotEqual(proc_nz.returncode, 0, "CLI must reject non-ZIP file")
            self.assertNotIn("Traceback (most recent call last):", proc_nz.stderr)

            # 3. CRC / DEFLATE payload-corrupted ZIP (preserves ZIP headers/EOCD so is_zipfile stays True)
            corrupt_zip = tmp / "corrupt-crc.imscc"
            create_synthetic_imscc(corrupt_zip, mutation=None)
            raw = bytearray(corrupt_zip.read_bytes())
            with zipfile.ZipFile(corrupt_zip, "r") as zf:
                info = zf.getinfo("web_resources/games/n1-w1-phishing.html")
                fname_len, local_extra_len = struct.unpack_from("<HH", raw, info.header_offset + 26)
                payload_start = info.header_offset + 30 + fname_len + local_extra_len
                flip_pos = payload_start + max(0, info.compress_size // 2)
            raw[flip_pos] ^= 0xFF
            corrupt_zip.write_bytes(bytes(raw))
            self.assertTrue(
                zipfile.is_zipfile(corrupt_zip),
                "Corrupted-payload ZIP fixture should retain valid ZIP directory structure",
            )
            rep_crc = inspect_imscc(corrupt_zip)
            self.assertFalse(rep_crc.ok)
            self.assertIn("corrupt_zip_crc", rep_crc.error_codes)
            proc_crc = run_validate_imscc_cli(corrupt_zip, root=root)
            self.assertNotEqual(proc_crc.returncode, 0, "CLI must reject CRC-corrupted ZIP archive")
            self.assertNotIn("Traceback (most recent call last):", proc_crc.stderr)

            # 4. Mixed directory (broken sorted first + valid sorted last -> MUST exit non-zero)
            mixed_dir = tmp / "mixed"
            mixed_dir.mkdir()
            create_synthetic_imscc(mixed_dir / "a_broken.imscc", mutation="broken_filebase_link")
            create_synthetic_imscc(mixed_dir / "z_valid.imscc", mutation=None)
            proc_mixed = run_validate_imscc_cli(mixed_dir, root=root)
            self.assertNotEqual(
                proc_mixed.returncode,
                0,
                "CLI must exit non-zero when ANY archive in a directory fails validation",
            )
            self.assertNotIn("Traceback (most recent call last):", proc_mixed.stderr)

            # 5. Missing target path
            missing_path = tmp / "does-not-exist.imscc"
            proc_miss = run_validate_imscc_cli(missing_path, root=root)
            self.assertNotEqual(proc_miss.returncode, 0, "CLI must exit non-zero on missing path")
            self.assertNotIn("Traceback (most recent call last):", proc_miss.stderr)

    @e2e_meta(tier=2, area="A9", features=("F15", "F16"))
    def test_t2_a9_real_archives_strict_allowlist_links_and_zero_cdn_audit(self) -> None:
        root = get_project_root()
        archive_specs: list[tuple[str, int | None]] = [
            (IMSCC_FILES[0], None),
            (IMSCC_FILES[1], 1),
            (IMSCC_FILES[2], 2),
            (IMSCC_FILES[3], 3),
            (IMSCC_FILES[4], 4),
        ]

        for rel_archive, lvl in archive_specs:
            archive_path = root / rel_archive
            self.assertTrue(archive_path.is_file(), f"Missing archive {archive_path}")

            with zipfile.ZipFile(archive_path, "r") as zf:
                self.assertIsNone(zf.testzip(), f"{rel_archive} failed ZIP CRC integrity check")
                names = zf.namelist()
                self.assertEqual(
                    len(names),
                    len(set(names)),
                    f"{rel_archive} contains duplicate ZIP entries",
                )
                for name in names:
                    self.assertNotIn("\\", name, f"{rel_archive} contains backslash path {name!r}")
                    self.assertFalse(
                        name.startswith("/") or ".." in name.split("/"),
                        f"{rel_archive} contains unsafe traversal path {name!r}",
                    )
                self.assertIn("imsmanifest.xml", names, f"{rel_archive} missing root imsmanifest.xml")
                nested = [n for n in names if n != "imsmanifest.xml" and n.endswith("/imsmanifest.xml")]
                self.assertEqual(nested, [], f"{rel_archive} contains nested manifest(s): {nested}")

            report = inspect_imscc(archive_path, expected_games=expected_imscc_games(lvl))
            self.assertTrue(
                report.ok,
                f"{rel_archive} failed strict inspect_imscc:\n{report.format_errors()}",
            )

            with zipfile.ZipFile(archive_path, "r") as zf:
                for winfo in report.wiki_pages.values():
                    wpath = winfo["path"]
                    chk = check_canvas_html_allowlist(
                        zf.read(wpath).decode("utf-8"),
                        source_name=f"{rel_archive}:{wpath}",
                        is_wiki_page=True,
                    )
                    self.assertTrue(chk.ok, f"Allowlist violation in {rel_archive}:{wpath}: {chk.issues}")

                for ainfo in report.assignments.values():
                    hpath = ainfo["html_path"]
                    self.assertTrue(hpath)
                    chk = check_canvas_html_allowlist(
                        zf.read(hpath).decode("utf-8"),
                        source_name=f"{rel_archive}:{hpath}",
                        allow_document_head=True,
                    )
                    self.assertTrue(chk.ok, f"Allowlist violation in {rel_archive}:{hpath}: {chk.issues}")

                if "course_settings/syllabus.html" in report.entries:
                    chk = check_canvas_html_allowlist(
                        zf.read("course_settings/syllabus.html").decode("utf-8"),
                        source_name=f"{rel_archive}:course_settings/syllabus.html",
                        allow_document_head=True,
                    )
                    self.assertTrue(chk.ok, f"Allowlist violation in syllabus.html: {chk.issues}")

                for game_entry in report.bundled_games:
                    assert_zero_external_asset_refs_in_html(
                        zf.read(game_entry).decode("utf-8"),
                        source_name=f"{rel_archive}:{game_entry}",
                        allow_relative_local=False,
                    )

    @e2e_meta(tier=2, area="A9", features=("F15", "F16"))
    def test_t2_a9_real_archives_canvas_pitfall_boundaries_and_custom_base_url(self) -> None:
        root = get_project_root()

        # 1. Audit Canvas runtime pitfalls across all 5 real archives
        for rel_archive in IMSCC_FILES:
            archive_path = root / rel_archive
            report = inspect_imscc(archive_path)
            self.assertTrue(report.ok, f"{rel_archive} failed inspection:\n{report.format_errors()}")

            for mod in report.modules:
                if mod.get("workflow_state"):
                    self.assertIn(
                        mod["workflow_state"],
                        VALID_MODULE_WORKFLOW_STATES,
                        f"{rel_archive}: invalid module workflow_state {mod['workflow_state']!r}",
                    )
                for item in mod.get("items", []):
                    if item.get("workflow_state"):
                        self.assertIn(item["workflow_state"], VALID_MODULE_WORKFLOW_STATES)
                    if item["content_type"] == "ContextModuleSubHeader":
                        self.assertIsNone(
                            item["identifierref"],
                            f"{rel_archive}: ContextModuleSubHeader {item['identifier']!r} must omit identifierref",
                        )
                    if item["content_type"] == "Attachment":
                        target_wr = report.web_resources.get(item["identifierref"] or "", "")
                        self.assertFalse(
                            target_wr.startswith("web_resources/games/") and target_wr.endswith(".html"),
                            f"{rel_archive}: Attachment module item points directly to game {target_wr!r} "
                            "(blocked by Canvas files preview sandbox without allow-scripts)",
                        )

            for winfo in report.wiki_pages.values():
                if winfo.get("workflow_state"):
                    self.assertIn(winfo["workflow_state"], VALID_WIKI_WORKFLOW_STATES)

            for ainfo in report.assignments.values():
                if ainfo.get("workflow_state"):
                    self.assertIn(ainfo["workflow_state"], VALID_ASSIGNMENT_WORKFLOW_STATES)

            if report.default_view == "wiki":
                self.assertTrue(
                    any(bool(w.get("front_page")) for w in report.wiki_pages.values()),
                    f"{rel_archive}: default_view='wiki' requires at least one wiki page with front_page=true",
                )

        # 2. Configurable --base-url CLI re-packaging in an isolated temp dir (never touches repo canvas-export/)
        build_script = root / "scripts" / "build_imscc.py"
        self.assertTrue(build_script.is_file(), f"Missing Canvas builder CLI: {build_script}")

        custom_base = "https://elo.rocva-custom.example/cyber"
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_out = Path(tmpdir)
            proc = subprocess.run(
                [
                    sys.executable,
                    str(build_script),
                    "--base-url",
                    custom_base,
                    "--out-dir",
                    str(tmp_out),
                ],
                cwd=str(root),
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"build_imscc.py --base-url failed (exit {proc.returncode}):\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
            )

            val_proc = run_validate_imscc_cli(tmp_out, root=root)
            self.assertEqual(
                val_proc.returncode,
                0,
                f"validate_imscc.py failed on custom --base-url output:\n"
                f"STDOUT:\n{val_proc.stdout}\nSTDERR:\n{val_proc.stderr}",
            )

            expected_specs: list[tuple[str, int | None]] = [
                ("cyber-awareness-mbo-alle-niveaus.imscc", None),
                ("cyber-awareness-mbo-niveau-1.imscc", 1),
                ("cyber-awareness-mbo-niveau-2.imscc", 2),
                ("cyber-awareness-mbo-niveau-3.imscc", 3),
                ("cyber-awareness-mbo-niveau-4.imscc", 4),
            ]
            for fname, lvl in expected_specs:
                built_path = tmp_out / fname
                self.assertTrue(built_path.is_file(), f"build_imscc.py did not emit {fname}")
                rep = inspect_imscc(built_path, expected_games=expected_imscc_games(lvl))
                self.assertTrue(
                    rep.ok,
                    f"Custom --base-url archive {fname} failed inspection:\n{rep.format_errors()}",
                )
                asg_html_paths = {a["html_path"] for a in rep.assignments.values() if a.get("html_path")}
                asg_iframes = [
                    (src_doc, isrc) for src_doc, isrc in rep.iframe_srcs if src_doc in asg_html_paths
                ]
                self.assertGreaterEqual(
                    len(asg_iframes),
                    len(expected_imscc_games(lvl)),
                    f"Custom --base-url archive {fname} missing assignment iframes",
                )
                for src_doc, isrc in asg_iframes:
                    self.assertTrue(
                        isrc.startswith(f"{custom_base}/games/"),
                        f"{fname}:{src_doc} iframe src {isrc!r} did not honor --base-url {custom_base!r}",
                    )
                    q = urllib.parse.parse_qs(urllib.parse.urlsplit(isrc).query)
                    self.assertEqual(q.get("embed"), ["true"])
                self.assertGreaterEqual(len(rep.filebase_links), len(expected_imscc_games(lvl)))
