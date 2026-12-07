"""Opaque-box Round 4 E2E test suite (Tiers 1-4): Complete Lessons, 3D Models, Video & ElevenLabs.

Covers 32 independent opaque-box tests (12 Tier 1, 12 Tier 2, 4 Tier 3, 4 Tier 4)
across Round 4 features F19-F25 + F02 (and cross-feature parity with F03, F04, F05,
F06, F12, F13, F14, F15, F16).

Strictly stdlib + `tests.e2e.helpers` (lazy Playwright import; ZERO top-level file,
network, or subprocess I/O; ZERO imports or reads of `src/`, `tests/unit/`, or
`scripts/` internals). Pure-archive / static / CLI test classes launch ZERO Chromium
instances.
"""

from __future__ import annotations

from contextlib import contextmanager
import hashlib
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
from typing import Any, Iterator
import unittest
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from tests.e2e.helpers import (
    DOM_SELECTORS,
    EXPECTED_CURRICULUM_FACTS,
    GAME_PATHS,
    IMSCC_FILES,
    LESSON_PATHS,
    LEVELS,
    MAX_MEDIA_TOTAL_BYTES,
    MEDIA_VIDEO_PATHS,
    MODEL3D_STEPS,
    NARRATION_MANIFEST_PATH,
    PHASES,
    STORAGE_KEY,
    SYNTHETIC_R4_IMSCC_MUTATIONS,
    VALID_PORTAL_TABS,
    VIEWPORT_DESKTOP,
    VIEWPORT_IPAD,
    WEEKS,
    E2EBrowserSession,
    StaticSiteServer,
    assert_has_rich_graphics,
    assert_html_document_contract,
    assert_min_touch_targets,
    assert_no_horizontal_overflow,
    assert_no_hover_only_clues,
    assert_rocva_palette_present,
    assert_zero_external_asset_refs_in_html,
    assert_zero_westpoort,
    check_canvas_html_allowlist,
    check_strict_r4_canvas_html,
    create_synthetic_r4_imscc,
    e2e_meta,
    expected_imscc_games,
    expected_imscc_lessons,
    expected_imscc_media,
    find_external_asset_refs_in_html,
    find_victim_blaming_phrases,
    generate_verify_code,
    get_project_root,
    inspect_imscc,
    inspect_mp4_faststart,
    is_allowed_offline_url,
    open_page,
    probe_3d_stage,
    probe_certificate_contract,
    probe_video_playback,
    probe_video_studio,
    run_validate_imscc_cli,
    sel_launch,
    sel_launch_lesson,
    sel_lesson_launch_game,
    sel_lesson_progress,
    sel_level,
    sel_phase_btn,
    sel_phase_panel,
    sel_tab,
    sel_week,
    stub_speech_synthesis_unavailable_script,
    stub_webgl_unavailable_script,
)


# =============================================================================
# MODULE-LEVEL LAZY BROWSER LIFECYCLE (ZERO IMPORT-TIME SIDE EFFECTS)
# =============================================================================

_SHARED: dict[str, Any] = {"root": None, "server": None, "browser": None}
_MODULE_MANAGED = False


def setUpModule() -> None:
    global _MODULE_MANAGED
    _MODULE_MANAGED = True


def tearDownModule() -> None:
    global _MODULE_MANAGED
    _MODULE_MANAGED = False
    _teardown_shared()


def _teardown_shared() -> None:
    browser: E2EBrowserSession | None = _SHARED.get("browser")
    server: StaticSiteServer | None = _SHARED.get("server")
    _SHARED["browser"] = None
    _SHARED["server"] = None
    _SHARED["root"] = None
    if browser is not None:
        browser.stop()
    if server is not None:
        server.stop()


class _R4BrowserMixin(unittest.TestCase):
    """Lazy shared StaticSiteServer + E2EBrowserSession supporting `--root` & isolated runs."""

    _local_server: StaticSiteServer | None = None
    _local_browser: E2EBrowserSession | None = None

    @classmethod
    def tearDownClass(cls) -> None:
        if cls._local_browser is not None:
            cls._local_browser.stop()
            cls._local_browser = None
        if cls._local_server is not None:
            cls._local_server.stop()
            cls._local_server = None
        super().tearDownClass()

    def _ensure_browser(self) -> tuple[Path, StaticSiteServer, E2EBrowserSession]:
        root = get_project_root()
        if _MODULE_MANAGED:
            if _SHARED["root"] != root:
                _teardown_shared()
            if _SHARED["server"] is None:
                _SHARED["server"] = StaticSiteServer(root).start()
            if _SHARED["browser"] is None:
                _SHARED["browser"] = E2EBrowserSession(headless=True).start()
            _SHARED["root"] = root
            return root, _SHARED["server"], _SHARED["browser"]

        cls = type(self)
        if cls._local_server is None or cls._local_server.root != root:
            if cls._local_browser is not None:
                cls._local_browser.stop()
                cls._local_browser = None
            if cls._local_server is not None:
                cls._local_server.stop()
            cls._local_server = StaticSiteServer(root).start()
        if cls._local_browser is None:
            cls._local_browser = E2EBrowserSession(headless=True).start()
        return root, cls._local_server, cls._local_browser


# =============================================================================
# OPAQUE-BOX SHARED HELPERS (PURE STDLIB + PUBLIC DOM CONTRACTS ONLY)
# =============================================================================

_PRINT_STUB_INIT_JS = """
(() => {
  window.__e2ePrintCalls = 0;
  window.print = () => { window.__e2ePrintCalls += 1; };
})();
""".strip()

_CLIPBOARD_STUB_INIT_JS = """
(() => {
  window.__e2eCopiedTexts = [];
  const fakeClip = {
    writeText: async (text) => {
      window.__e2eCopiedTexts.push(String(text || ''));
    },
    readText: async () => window.__e2eCopiedTexts[window.__e2eCopiedTexts.length - 1] || '',
  };
  try {
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      get: () => fakeClip,
    });
  } catch (_) {
    try { navigator.clipboard = fakeClip; } catch (__) {}
  }
})();
""".strip()

_N4_JARGON_RE = re.compile(
    r"\b(?:DMARC|DKIM|Return-Path|RBAC|NEN\s*7510|NIS2)\b", re.IGNORECASE
)
_URL_TOKEN_RE = re.compile(
    r"https?://\S+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:nl|org|com|eu|gov|net)(?:/\S*)?",
    re.IGNORECASE,
)
_DECIMAL_TOKEN_RE = re.compile(r"\b\d+[.,]\d+\b")
_ABBREV_RE = re.compile(r"\b(?:o\.a|bijv|d\.w\.z|m\.b\.v|e\.d|z\.g\.a|t\.b\.v|i\.v\.m|etc)\.", re.IGNORECASE)
_VTT_CUE_TIME_RE = re.compile(
    r"^(?:(\d{2}):)?(\d{2}):(\d{2})\.(\d{3})\s+-->\s+(?:(\d{2}):)?(\d{2}):(\d{2})\.(\d{3})(?:\s.*)?$"
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _run_py_script(
    root: Path,
    rel_script: str,
    args: list[str],
    *,
    env: dict[str, str] | None = None,
    isolated: bool = False,
    timeout: int = 120,
) -> subprocess.CompletedProcess[str]:
    script_path = root / rel_script
    cmd = [sys.executable]
    if isolated:
        cmd.append("-I")
    cmd.append(str(script_path))
    cmd.extend(args)
    return subprocess.run(
        cmd,
        cwd=str(root),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _expected_200_clip_ids() -> set[str]:
    ids: set[str] = set()
    for lvl in LEVELS:
        for wk in WEEKS:
            ids.add(f"n{lvl}-w{wk}-intro")
            for s in range(1, 6):
                ids.add(f"n{lvl}-w{wk}-3d-s{s}")
            for v in range(1, 5):
                ids.add(f"n{lvl}-w{wk}-video-s{v}")
    return ids


def _allowed_voice_sources_for_video(root: Path, level: int, week: int) -> set[str]:
    """Allow `'elevenlabs'` ONLY if a video clip is `'generated'` in manifest AND its MP3 exists on disk."""
    allowed = {"speech-synthesis", "captions-only"}
    manifest_path = root / NARRATION_MANIFEST_PATH
    if manifest_path.is_file():
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            clips = data.get("clips") or {}
            for scene_num in (1, 2, 3, 4):
                clip = clips.get(f"n{level}-w{week}-video-s{scene_num}")
                if (
                    isinstance(clip, dict)
                    and clip.get("status") == "generated"
                    and clip.get("file")
                    and (root / str(clip["file"])).is_file()
                ):
                    allowed.add("elevenlabs")
                    break
        except (OSError, ValueError, TypeError):
            pass
    return allowed


def _parse_vtt_cues(vtt_text: str) -> list[tuple[float, float, str]]:
    """Parse WebVTT cues and verify header + monotonic timestamps."""
    cleaned = vtt_text.lstrip("\ufeff")
    if not re.match(r"^WEBVTT(?:[ \t\r\n]|$)", cleaned):
        raise AssertionError("WebVTT missing valid WEBVTT header")

    def _to_sec(h: str | None, m: str, s: str, ms: str) -> float:
        return int(h or "0") * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0

    cues: list[tuple[float, float, str]] = []
    lines = cleaned.splitlines()
    i = 0
    while i < len(lines):
        m = _VTT_CUE_TIME_RE.match(lines[i].strip())
        if m:
            start = _to_sec(m.group(1), m.group(2), m.group(3), m.group(4))
            end = _to_sec(m.group(5), m.group(6), m.group(7), m.group(8))
            body_lines: list[str] = []
            i += 1
            while i < len(lines) and lines[i].strip():
                body_lines.append(lines[i].strip())
                i += 1
            cues.append((start, end, " ".join(body_lines).strip()))
        else:
            i += 1
    return cues


class _ProseOutsideDetailsParser(HTMLParser):
    """Extract `<p>` and `<li>` prose blocks strictly outside `<details>` & non-prose tags."""

    _SKIP_TAGS = frozenset(
        {"details", "script", "style", "head", "svg", "button", "code", "pre", "nav", "header", "footer"}
    )

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._block_stack: list[tuple[str, list[str]]] = []
        self.blocks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in self._SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        if t == "br":
            if self._block_stack:
                self._block_stack[-1][1].append("\n")
            return
        if t in {"p", "li"}:
            self._block_stack.append((t, []))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self._SKIP_TAGS:
            if self._skip_depth > 0:
                self._skip_depth -= 1
            return
        if self._skip_depth > 0:
            return
        if t in {"p", "li"} and self._block_stack:
            for idx in range(len(self._block_stack) - 1, -1, -1):
                if self._block_stack[idx][0] == t:
                    _, chunks = self._block_stack.pop(idx)
                    raw = "".join(chunks).replace("\r\n", "\n").replace("\r", "\n")
                    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in raw.split("\n")]
                    txt = "\n".join(ln for ln in lines if ln)
                    if txt:
                        self.blocks.append(txt)
                    break

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0 and self._block_stack:
            self._block_stack[-1][1].append(data)


def _extract_prose_sentences(html_text: str) -> list[tuple[str, int]]:
    """Return `(sentence, word_count)` pairs from `<p>`/`<li>` outside `<details>`."""
    parser = _ProseOutsideDetailsParser()
    parser.feed(html_text or "")
    parser.close()
    return _sentences_from_blocks(parser.blocks)


def _sentences_from_blocks(blocks: list[str]) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for block in blocks:
        for line in re.split(r"\r?\n+", block):
            line_stripped = line.strip()
            if not line_stripped:
                continue
            norm = _URL_TOKEN_RE.sub("LINK", line_stripped)
            norm = _DECIMAL_TOKEN_RE.sub("NUM", norm)
            norm = _ABBREV_RE.sub("ABBR", norm)
            # Strip leading numbered list markers like "1. "
            norm = re.sub(r"^\s*\d+[.)]\s+", "", norm)
            for raw_sent in re.split(r"[.!?]+(?=\s|$)", norm):
                s = raw_sent.strip()
                if not s:
                    continue
                words = re.findall(r"[A-Za-zÀ-ÿ0-9]+(?:[-'][A-Za-zÀ-ÿ0-9]+)*", s)
                if len(words) >= 3:
                    out.append((s, len(words)))
    return out


def _activate_lesson_phase(page: Any, phase: int) -> None:
    """Click `[data-phase-btn="<phase>"]` if visible and wait for panel activation."""
    btn = page.locator(sel_phase_btn(phase)).first
    if btn.count() > 0:
        try:
            btn.scroll_into_view_if_needed(timeout=2000)
        except Exception:
            pass
        if btn.is_visible():
            btn.click(timeout=3000)
            page.wait_for_timeout(100)


def _select_control_value(page: Any, base_attr: str, value: str) -> None:
    """Select `value` on either a `<select [data-...]>`, radio, or `[data-...="val"]` button."""
    exact_loc = page.locator(f'[{base_attr}="{value}"]').first
    if exact_loc.count() > 0:
        tag = exact_loc.evaluate("el => el.tagName.toLowerCase()")
        if tag in {"button", "a", "label"}:
            exact_loc.click(timeout=3000)
            page.wait_for_timeout(80)
            return
        if tag == "input":
            exact_loc.check(timeout=3000)
            page.wait_for_timeout(80)
            return
    generic_loc = page.locator(f"[{base_attr}]").first
    if generic_loc.count() > 0:
        tag = generic_loc.evaluate("el => el.tagName.toLowerCase()")
        if tag == "select":
            generic_loc.select_option(value)
            page.wait_for_timeout(80)
            return
        generic_loc.click(timeout=3000)
        page.wait_for_timeout(80)


def _read_embed_code_text(page: Any) -> str:
    return page.evaluate(
        """(sel) => {
            const el = document.querySelector(sel);
            if (!el) return '';
            return String(el.value !== undefined && el.value !== '' ? el.value : (el.textContent || '')).trim();
        }""",
        DOM_SELECTORS["docent"]["embed_code"],
    )


def _extract_iframe_src_from_snippet(snippet: str) -> str:
    chk = check_canvas_html_allowlist(snippet, "<embed snippet>", allow_document_head=False)
    if not chk.iframe_srcs:
        raise AssertionError(f"Embed snippet contains no <iframe src>: {snippet!r}")
    return chk.iframe_srcs[0]


def _fill_and_save_reflection(
    page: Any,
    *,
    private_text: str = "Ik controleer elke link en bel zelf het echte nummer.",
    stage_text: str = "Op mijn stage meld ik verdachte mails direct bij IT.",
) -> None:
    """Fill visible Fase 5 reflection inputs inside `[data-reflection-form]` and save."""
    _activate_lesson_phase(page, 5)
    form = page.locator(DOM_SELECTORS["lesson"]["reflection_form"]).first
    form.wait_for(state="visible", timeout=5000)

    # Fill textareas / text inputs (distinguishing privé vs stage when >= 2 fields)
    fields = form.locator(
        'textarea, input[type="text"], input:not([type])'
    )
    count = fields.count()
    filled = 0
    for i in range(count):
        fld = fields.nth(i)
        if not fld.is_visible() or not fld.is_enabled():
            continue
        ident = (
            (fld.get_attribute("name") or "")
            + " "
            + (fld.get_attribute("id") or "")
            + " "
            + (fld.get_attribute("placeholder") or "")
            + " "
            + (fld.get_attribute("data-reflection-field") or "")
        ).lower()
        if "stage" in ident or "bpv" in ident or "werk" in ident or filled == 1:
            fld.fill(stage_text)
        else:
            fld.fill(private_text)
        filled += 1
    if filled < 1:
        raise AssertionError(
            "Expected at least 1 visible enabled text/textarea input inside [data-reflection-form]"
        )

    # Also select a confidence input (range/radio/select/button) if present
    conf_range = form.locator('input[type="range"]').first
    if conf_range.count() > 0 and conf_range.is_visible():
        conf_range.evaluate(
            """el => {
                el.value = el.max ? String(Math.min(4, Number(el.max))) : '4';
                el.dispatchEvent(new Event('input', { bubbles: true }));
                el.dispatchEvent(new Event('change', { bubbles: true }));
            }"""
        )
    else:
        conf_radio = form.locator('input[type="radio"]').last
        if conf_radio.count() > 0 and conf_radio.is_visible():
            conf_radio.check()
        else:
            conf_sel = form.locator("select").first
            if conf_sel.count() > 0 and conf_sel.is_visible():
                opts = conf_sel.evaluate("el => Array.from(el.options).map(o => o.value)")
                if opts:
                    conf_sel.select_option(opts[-1])

    save_btn = page.locator(DOM_SELECTORS["lesson"]["reflection_save"]).first
    save_btn.scroll_into_view_if_needed(timeout=2000)
    save_btn.click(timeout=3000)
    page.wait_for_timeout(120)


@contextmanager
def _managed_shared_context(
    browser: E2EBrowserSession,
    *,
    viewport: dict[str, int] = VIEWPORT_DESKTOP,
    has_touch: bool = False,
    reduced_motion: bool = False,
    init_scripts: list[str] | None = None,
) -> Iterator[Any]:
    ctx = browser.new_context(
        viewport=viewport,
        has_touch=has_touch,
        reduced_motion=reduced_motion,
    )
    try:
        for script in init_scripts or []:
            ctx.add_init_script(script)
        yield ctx
    finally:
        browser._forget_context(ctx)
        try:
            ctx.close()
        except Exception:
            pass


@contextmanager
def _temp_media_player_server(
    media_dir: Path,
    html_body: str,
) -> Iterator[tuple[StaticSiteServer, str]]:
    """Serve a temporary HTML wrapper alongside symlinked `media/` via `StaticSiteServer`."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        (tmp / "media").symlink_to(media_dir.resolve(), target_is_directory=True)
        (tmp / "player.html").write_text(
            f"""<!DOCTYPE html>
<html lang="nl">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Media Playback Probe</title></head>
<body><main>{html_body}</main></body>
</html>""",
            encoding="utf-8",
        )
        with StaticSiteServer(tmp) as srv:
            yield srv, srv.url("player.html")


# =============================================================================
# TIER 1 — STATIC, ARCHIVE & CLI CORE VERIFICATION (ZERO CHROMIUM)
# =============================================================================


class TestR4Tier1StaticAndCli(unittest.TestCase):
    """Tier 1 Round 4 static, manifest, zero-Westpoort & IMSCC checks (0 browsers)."""

    @e2e_meta(tier=1, area="A7", features=("F02", "F19"))
    def test_r4_t1_a7_zero_westpoort_and_rocva_branding_across_all_deliverables(self) -> None:
        root = get_project_root()
        # 1. Zero Westpoort references across ALL public files & all 5 .imscc archives
        assert_zero_westpoort(root, "public-deliverables")

        # 2. Official ROC van Amsterdam split logo SVG (glyph paths + split #ED1A3B/#FFF palette, zero external URLs)
        logo_path = root / "assets" / "logo-rocva.svg"
        self.assertTrue(logo_path.is_file(), f"Missing official logo: {logo_path}")
        logo_svg = logo_path.read_text(encoding="utf-8")
        logo_low = logo_svg.lower()
        self.assertIn("<svg", logo_low)
        self.assertIn("#ed1a3b", logo_low, "Official ROCvA logo SVG missing #ED1A3B brand red")
        self.assertTrue(
            "#fff" in logo_low or "#ffffff" in logo_low,
            "Official ROCvA logo SVG missing #FFF/#FFFFFF split palette",
        )
        self.assertGreaterEqual(
            len(re.findall(r"<path\b", logo_low)),
            10,
            "Official ROCvA logo SVG must contain >= 10 vector <path> glyph outlines",
        )
        self.assertEqual(
            find_external_asset_refs_in_html(
                logo_svg, "assets/logo-rocva.svg", allow_relative_local=False
            ),
            [],
            "Official ROCvA logo SVG must contain zero external/relative asset URLs",
        )
        assert_zero_westpoort(logo_svg, "assets/logo-rocva.svg")

        # 3. HTML deliverables (portal, docent hub, sampled compiled lessons) carry ROC van Amsterdam branding
        for rel_html in ("index.html", "docent.html"):
            hpath = root / rel_html
            self.assertTrue(hpath.is_file(), f"Missing HTML deliverable {rel_html}")
            self.assertRegex(
                hpath.read_text(encoding="utf-8").lower(),
                r"roc\s+van\s+amsterdam",
                f"{rel_html} missing ROC van Amsterdam institutional branding",
            )
        for key in ((1, 1), (4, 5)):
            lpath = root / LESSON_PATHS[key]
            self.assertTrue(lpath.is_file(), f"Missing lesson file {lpath}")
            lhtml = lpath.read_text(encoding="utf-8")
            assert_rocva_palette_present(lhtml)
            self.assertRegex(lhtml.lower(), r"roc\s+van\s+amsterdam")

    @e2e_meta(tier=1, area="A7", features=("F20", "F19"))
    def test_r4_t1_a7_narration_manifest_200_clips_and_elevenlabs_cli_dry_run(self) -> None:
        root = get_project_root()
        manifest_path = root / NARRATION_MANIFEST_PATH
        self.assertTrue(manifest_path.is_file(), f"Missing {NARRATION_MANIFEST_PATH}")
        raw_text = manifest_path.read_text(encoding="utf-8")
        assert_zero_westpoort(raw_text, NARRATION_MANIFEST_PATH)

        data = json.loads(raw_text)
        self.assertEqual(data.get("schemaVersion"), "1.0.0")
        self.assertEqual(data.get("provider"), "elevenlabs")
        self.assertEqual(data.get("defaultModelId"), "eleven_multilingual_v2")
        self.assertEqual(data.get("defaultOutputFormat"), "mp3_44100_128")
        self.assertIn("{voice_id}", str(data.get("apiEndpoint", "")))

        clips = data.get("clips")
        self.assertIsInstance(clips, dict)
        expected_ids = _expected_200_clip_ids()
        self.assertEqual(
            set(clips.keys()),
            expected_ids,
            f"Expected exact 200 clip IDs; missing={len(expected_ids - set(clips.keys()))}, "
            f"extra={len(set(clips.keys()) - expected_ids)}",
        )

        hex64_re = re.compile(r"^[0-9a-f]{64}$")
        for cid, clip in clips.items():
            self.assertEqual(clip.get("id"), cid)
            self.assertIn(clip.get("level"), LEVELS)
            self.assertIn(clip.get("week"), WEEKS)
            self.assertTrue((clip.get("text") or "").strip(), f"Empty text on clip {cid}")
            self.assertRegex(str(clip.get("textSha256", "")), hex64_re, f"Bad textSha256 on {cid}")
            self.assertIn("cacheSha256", clip, f"Missing cacheSha256 key on {cid}")
            status = clip.get("status")
            self.assertIn(status, ("pending", "generated"), f"Bad status on {cid}: {status!r}")
            if status == "generated" or clip.get("cacheSha256") is not None:
                self.assertRegex(str(clip.get("cacheSha256", "")), hex64_re, f"Bad cacheSha256 on {cid}")
            rel_file = str(clip.get("file", ""))
            self.assertTrue(
                rel_file.startswith("assets/audio/") and rel_file.endswith(".mp3"),
                f"Unexpected clip file path on {cid}: {rel_file!r}",
            )
            if status == "generated":
                self.assertTrue(
                    (root / rel_file).is_file(),
                    f"Clip {cid} claims status='generated' but {rel_file} is missing on disk!",
                )
            self.assertGreater(float(clip.get("estimatedDurationSec", 0)), 0.0)
            vs = clip.get("voiceSettings") or {}
            speed = float(vs.get("speed", -1))
            self.assertTrue(0.7 <= speed <= 1.2, f"Clip {cid} speed {speed} outside [0.7, 1.2]")
            subs = clip.get("subtitles") or []
            self.assertGreaterEqual(len(subs), 1, f"Clip {cid} missing subtitles")
            for sub in subs:
                self.assertGreaterEqual(float(sub["start"]), 0.0)
                self.assertGreater(float(sub["end"]), float(sub["start"]))
                self.assertTrue(str(sub.get("text", "")).strip())

        # Subprocess CLI dry-run (isolated, offline, no API key required)
        clean_env = {k: v for k, v in os.environ.items() if "ELEVENLABS" not in k.upper()}
        proc = _run_py_script(
            root,
            "scripts/generate_elevenlabs_audio.py",
            ["--dry-run"],
            env=clean_env,
            isolated=True,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"generate_elevenlabs_audio.py --dry-run failed (rc={proc.returncode}):\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertNotIn("Traceback (most recent call last):", proc.stderr)
        self.assertTrue(
            (proc.stdout + proc.stderr).strip(),
            "Expected --dry-run to print a plan summary",
        )

    @e2e_meta(tier=1, area="A9", features=("F25", "F22", "F23"))
    def test_r4_t1_a9_imscc_r4_complete_lessons_45_wiki_media_and_validator(self) -> None:
        root = get_project_root()

        # 1. Official validator CLI passes all 5 archives with 0 issues
        cli = run_validate_imscc_cli(root / "canvas-export", root=root)
        self.assertEqual(
            cli.returncode,
            0,
            f"validate_imscc.py failed:\nSTDOUT:\n{cli.stdout}\nSTDERR:\n{cli.stderr}",
        )

        # Pre-compute disk SHA-256 maps for games, lessons, and media
        disk_games = {f"web_resources/{rel}": _sha256_file(root / rel) for rel in GAME_PATHS.values()}
        disk_lessons = {f"web_resources/{rel}": _sha256_file(root / rel) for rel in LESSON_PATHS.values()}
        disk_media = {
            f"web_resources/{rel}": _sha256_file(root / rel)
            for wk in WEEKS
            for rel in MEDIA_VIDEO_PATHS[wk].values()
        }

        # 2. Master archive: 6 modules, 45 wiki pages, 20 assignments, 20 games, 20 lessons, 15 media
        master_path = root / IMSCC_FILES[0]
        master_rep = inspect_imscc(
            master_path,
            expected_games=expected_imscc_games(None),
            expected_lessons=expected_imscc_lessons(None),
            expected_media=expected_imscc_media(None),
        )
        self.assertTrue(master_rep.ok, f"Master IMSCC failed:\n{master_rep.format_errors()}")
        self.assertEqual(len(master_rep.modules), 6)
        self.assertEqual(len(master_rep.wiki_pages), 45)
        self.assertEqual(len(master_rep.assignments), 20)
        self.assertEqual(len(master_rep.bundled_games), 20)
        self.assertEqual(len(master_rep.bundled_lessons), 20)
        self.assertEqual(len(master_rep.bundled_media), 15)
        self.assertGreaterEqual(len(master_rep.wiki_iframe_srcs), 20)
        self.assertGreaterEqual(len(master_rep.video_tags), 20)
        self.assertGreaterEqual(len(master_rep.media_srcs), 40)
        self.assertGreaterEqual(len(master_rep.track_srcs), 20)

        with zipfile.ZipFile(master_path, "r") as zf:
            for gpath in master_rep.bundled_games:
                self.assertEqual(_sha256_bytes(zf.read(gpath)), disk_games[gpath], f"SHA-256 mismatch on {gpath}")
            for lpath in master_rep.bundled_lessons:
                self.assertEqual(_sha256_bytes(zf.read(lpath)), disk_lessons[lpath], f"SHA-256 mismatch on {lpath}")
            for mpath in master_rep.bundled_media:
                self.assertEqual(_sha256_bytes(zf.read(mpath)), disk_media[mpath], f"SHA-256 mismatch on {mpath}")

            # Verify 20 uitleg + 20 3d-video wiki pages carry Dual-Delivery & transcript
            for lvl in LEVELS:
                for wk in WEEKS:
                    uitleg_p = f"wiki_content/n{lvl}-week-{wk}-uitleg.html"
                    vid_p = f"wiki_content/n{lvl}-week-{wk}-3d-video.html"
                    self.assertIn(uitleg_p, master_rep.entries)
                    self.assertIn(vid_p, master_rep.entries)
                    vhtml = zf.read(vid_p).decode("utf-8")
                    self.assertIn(f"/lessons/n{lvl}-w{wk}-les.html?embed=true", vhtml)
                    self.assertIn(f"$IMS-CC-FILEBASE$/media/w{wk}-uitleg.mp4", vhtml)
                    self.assertIn(f"$IMS-CC-FILEBASE$/media/w{wk}-uitleg.vtt", vhtml)
                    self.assertIn(f"$IMS-CC-FILEBASE$/lessons/n{lvl}-w{wk}-les.html", vhtml)
                    self.assertTrue(
                        "<details" in vhtml.lower()
                        or bool(re.search(r"transcript|uitgeschreven", vhtml, re.IGNORECASE)),
                        f"{vid_p} missing transcript (<details> or transcript/uitgeschreven section)",
                    )

        # 3. All 4 per-level archives: 6 modules, 15 wiki pages, 5 assignments, 5 games, 5 lessons, 15 media
        for lvl in LEVELS:
            lvl_path = root / IMSCC_FILES[lvl]
            rep = inspect_imscc(
                lvl_path,
                expected_games=expected_imscc_games(lvl),
                expected_lessons=expected_imscc_lessons(lvl),
                expected_media=expected_imscc_media(None),
            )
            self.assertTrue(rep.ok, f"Niveau {lvl} IMSCC failed:\n{rep.format_errors()}")
            self.assertEqual(len(rep.modules), 6)
            self.assertEqual(len(rep.wiki_pages), 15)
            self.assertEqual(len(rep.assignments), 5)
            self.assertEqual(len(rep.bundled_games), 5)
            self.assertEqual(len(rep.bundled_lessons), 5)
            self.assertEqual(len(rep.bundled_media), 15)
            self.assertEqual(len(rep.wiki_iframe_srcs), 5)
            for _src_doc, isrc in rep.wiki_iframe_srcs:
                self.assertRegex(
                    urllib.parse.urlsplit(isrc).path,
                    re.compile(rf"/lessons/n{lvl}-w[1-5]-les\.html$"),
                    f"niveau-{lvl}.imscc wiki iframe leak: {isrc!r}",
                )
            for _src_doc, isrc in rep.iframe_srcs:
                self.assertRegex(
                    urllib.parse.urlsplit(isrc).path,
                    re.compile(rf"/games/n{lvl}-w[1-5]-"),
                    f"niveau-{lvl}.imscc assignment iframe leak: {isrc!r}",
                )


# =============================================================================
# TIER 1 — LIVE BROWSER CORE VERIFICATION
# =============================================================================


class TestR4Tier1BrowserLessons(_R4BrowserMixin):
    """Tier 1 Round 4 live headless Chromium happy-path tests."""

    @e2e_meta(tier=1, area="A1", features=("F24", "F13"))
    def test_r4_t1_a1_portal_lesson_launchers_badges_and_preserved_contract(self) -> None:
        root, server, browser = self._ensure_browser()
        with open_page(browser, server.url("index.html"), viewport=VIEWPORT_DESKTOP) as ps:
            page = ps.page
            assert_html_document_contract(page)
            assert_rocva_palette_present(page)
            assert_zero_westpoort(page, "index.html")

            # Frozen portal invariants must remain 100% intact
            inv = page.evaluate(
                """() => ({
                    links: document.querySelectorAll('link').length,
                    scripts: document.querySelectorAll('script').length,
                    iframes: document.querySelectorAll('iframe').length,
                    titles: document.querySelectorAll('[title]').length,
                    tabs: Array.from(document.querySelectorAll('[data-tab]')).map(el => el.getAttribute('data-tab')),
                })"""
            )
            self.assertEqual(inv["links"], 3)
            self.assertEqual(inv["scripts"], 4)
            self.assertEqual(inv["iframes"], 0)
            self.assertEqual(inv["titles"], 0)
            self.assertEqual(set(inv["tabs"]), VALID_PORTAL_TABS)

            # Across all 4 levels: exact 5 [data-launch-lesson], 5 [data-launch-game], 5 progress badges
            for lvl in LEVELS:
                page.locator(sel_level(lvl)).first.click()
                page.wait_for_timeout(80)
                self.assertEqual(page.locator(DOM_SELECTORS["portal"]["launch_game"]).count(), 5)
                self.assertEqual(page.locator(DOM_SELECTORS["portal"]["launch_lesson"]).count(), 5)
                self.assertEqual(page.locator(DOM_SELECTORS["portal"]["lesson_progress_badge"]).count(), 5)
                for wk in WEEKS:
                    ll = page.locator(sel_launch_lesson(lvl, wk)).first
                    self.assertEqual(ll.count(), 1, f"Missing {sel_launch_lesson(lvl, wk)}")
                    self.assertTrue(ll.is_visible())
                    href = (ll.get_attribute("href") or "").strip()
                    self.assertEqual(href, LESSON_PATHS[(lvl, wk)])
                    self.assertTrue((root / href).is_file())
                    self.assertTrue(page.locator(sel_lesson_progress(wk)).first.is_visible())

            # Verify HTTP 200 on a launched lesson target
            with urllib.request.urlopen(server.url(LESSON_PATHS[(1, 1)])) as resp:
                self.assertEqual(resp.status, 200)
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A2", features=("F19", "F23", "F02"))
    def test_r4_t1_a2_all_20_lessons_exist_zero_cdn_and_five_phase_case_naslagkaart(self) -> None:
        root, server, browser = self._ensure_browser()

        # 1. All 20 standalone lessons exist, are pairwise distinct & pass static zero-CDN check
        digests: set[str] = set()
        for key, rel in LESSON_PATHS.items():
            fpath = root / rel
            self.assertTrue(fpath.is_file(), f"Missing standalone lesson {rel}")
            html = fpath.read_text(encoding="utf-8")
            assert_zero_external_asset_refs_in_html(html, source_name=rel, allow_relative_local=False)
            digests.add(_sha256_bytes(html.encode("utf-8")))
        self.assertEqual(len(digests), 20, "All 20 standalone lessons must be pairwise distinct")

        # 2. build_lessons.py --check-only --require-all exits 0
        chk_proc = _run_py_script(
            root, "scripts/build_lessons.py", ["--check-only", "--require-all"]
        )
        self.assertEqual(
            chk_proc.returncode,
            0,
            f"build_lessons.py --check-only --require-all failed:\n{chk_proc.stdout}\n{chk_proc.stderr}",
        )

        # 3. Live 5-phase navigation, Fase 1 opener feedback, Fase 3 case + checklist + print Naslagkaart
        with _managed_shared_context(browser, init_scripts=[_PRINT_STUB_INIT_JS]) as ctx:
            with open_page(ctx, server.url(LESSON_PATHS[(2, 1)]), viewport=VIEWPORT_DESKTOP) as ps:
                page = ps.page
                assert_html_document_contract(page)
                assert_rocva_palette_present(page)
                assert_zero_westpoort(page, LESSON_PATHS[(2, 1)])

                self.assertEqual(page.locator(DOM_SELECTORS["lesson"]["root"]).count(), 1)
                self.assertEqual(
                    page.locator(DOM_SELECTORS["lesson"]["level"]).first.get_attribute("data-lesson-level"),
                    "2",
                )
                self.assertEqual(
                    page.locator(DOM_SELECTORS["lesson"]["week"]).first.get_attribute("data-lesson-week"),
                    "1",
                )
                self.assertGreaterEqual(page.locator(DOM_SELECTORS["lesson"]["phase_nav"]).count(), 1)
                self.assertEqual(page.locator(DOM_SELECTORS["lesson"]["phase_btn"]).count(), 5)
                self.assertEqual(page.locator(DOM_SELECTORS["lesson"]["phase_panel"]).count(), 5)

                # Fase 1 opener interactive feedback
                _activate_lesson_phase(page, 1)
                self.assertTrue(page.locator(sel_phase_panel(1)).first.is_visible())
                opener_opts = page.locator(DOM_SELECTORS["lesson"]["opener_option"])
                self.assertGreaterEqual(opener_opts.count(), 2)
                panel1_before = page.locator(sel_phase_panel(1)).first.inner_text()
                opener_opts.first.click()
                page.wait_for_timeout(120)
                panel1_after = page.locator(sel_phase_panel(1)).first.inner_text()
                self.assertNotEqual(panel1_before, panel1_after, "Fase 1 opener click must show immediate feedback")

                # Fase 3 case dossier, analysis reflection, checklist mutation & printable Naslagkaart
                _activate_lesson_phase(page, 3)
                self.assertTrue(page.locator(sel_phase_panel(3)).first.is_visible())
                dossier = page.locator(DOM_SELECTORS["lesson"]["case_dossier"]).first
                self.assertTrue(dossier.is_visible())
                self.assertGreater(len(dossier.inner_text().strip()), 80)

                chk_root = page.locator(DOM_SELECTORS["lesson"]["checklist_root"]).first
                self.assertTrue(chk_root.is_visible())
                chk_boxes = chk_root.locator('input[type="checkbox"]')
                self.assertGreaterEqual(chk_boxes.count(), 2)
                chk_boxes.first.check()
                self.assertTrue(chk_boxes.first.is_checked())

                has_print_css = page.evaluate(
                    """() => {
                        for (const s of document.styleSheets) {
                            try {
                                for (const r of s.cssRules) {
                                    if (r.type === CSSRule.MEDIA_RULE && /print/i.test(r.conditionText || r.media.mediaText || '')) {
                                        return true;
                                    }
                                }
                            } catch (_) {}
                        }
                        return false;
                    }"""
                )
                self.assertTrue(has_print_css, "Lesson must include @media print CSS for A4 Naslagkaart")
                print_btn = page.locator(DOM_SELECTORS["lesson"]["print_naslagkaart"]).first
                self.assertTrue(print_btn.is_visible())
                print_btn.click()
                page.wait_for_timeout(80)
                self.assertGreaterEqual(page.evaluate("() => window.__e2ePrintCalls"), 1)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A3", features=("F21", "F23"))
    def test_r4_t1_a3_w1_w2_lessons_3d_webgl_render_orbit_zoom_hotspots(self) -> None:
        _, server, browser = self._ensure_browser()
        for wk in (1, 2):
            with self.subTest(week=wk):
                with open_page(browser, server.url(LESSON_PATHS[(2, wk)]), viewport=VIEWPORT_DESKTOP) as ps:
                    _activate_lesson_phase(ps.page, 2)
                    p3d = probe_3d_stage(ps.page)
                    self.assertTrue(p3d["found"], f"W{wk} missing [data-model3d-stage]")
                    self.assertEqual(p3d["renderer"], "webgl", f"W{wk} expected primary WebGL1 renderer")
                    self.assertTrue(p3d["context_matches_renderer"], f"W{wk} WebGL context mismatch")
                    self.assertIs(p3d["preserve_drawing_buffer"], True, f"W{wk} WebGL preserveDrawingBuffer must be True")
                    self.assertGreater(p3d["non_transparent_pixels"], 0, f"W{wk} blank 3D canvas")
                    self.assertGreaterEqual(p3d["distinct_colors"], 3, f"W{wk} < 3 rendered 3D colors")
                    self.assertEqual(p3d["hotspot_count"], 5, f"W{wk} expected 5 projected hotspots")
                    self.assertEqual(p3d["visible_hotspot_count"], 5, f"W{wk} expected all 5 hotspots visible")
                    self.assertTrue(p3d["hotspots_are_buttons"], f"W{wk} hotspots must be <button>")
                    self.assertTrue(p3d["hotspots_min_44px"], f"W{wk} hotspots must be >= 44x44px")
                    self.assertTrue(p3d["hotspots_in_bounds"], f"W{wk} hotspots must stay clamped inside stage")
                    self.assertEqual(p3d["step_count"], 5, f"W{wk} expected 5 companion step buttons")
                    self.assertTrue(p3d["drag_changed_camera"], f"W{wk} drag did not change camera")
                    self.assertTrue(p3d["drag_changed_pixels"], f"W{wk} drag did not change rendered pixels")
                    self.assertTrue(p3d["zoom_changed"], f"W{wk} zoom control did not change zoom")
                    self.assertTrue(p3d["keyboard_changed_state"], f"W{wk} keyboard controls had no effect")
                    self.assertTrue(p3d["hotspot_click_changed_step"], f"W{wk} hotspot click did not update step")
                    self.assertTrue(p3d["step_click_changed_callout"], f"W{wk} step clicks did not update callout")
                    assert_has_rich_graphics(ps.page)
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A3", features=("F22", "F20", "F23"))
    def test_r4_t1_a3_video_studio_interactive_playback_all_5_weeks_and_honest_badge(self) -> None:
        root, server, browser = self._ensure_browser()
        digests: set[str] = set()
        captions: set[str] = set()
        for wk in WEEKS:
            with self.subTest(week=wk):
                server.clear_request_log()
                with open_page(browser, server.url(LESSON_PATHS[(2, wk)]), viewport=VIEWPORT_DESKTOP) as ps:
                    _activate_lesson_phase(ps.page, 2)
                    vs = probe_video_studio(ps.page)
                    self.assertTrue(vs["found"], f"W{wk} missing [data-video-player]")
                    self.assertTrue(vs["is_16_9"], f"W{wk} Video Studio canvas not 16:9: {vs['aspect_ratio']}")
                    self.assertGreater(vs["non_transparent_pixels"], 0)
                    self.assertGreaterEqual(vs["distinct_colors"], 3)
                    self.assertTrue(vs["play_toggled"], f"W{wk} play/pause button did not toggle")
                    self.assertTrue(vs["scene_next_changed_pixels"], f"W{wk} next scene did not redraw canvas")
                    self.assertTrue(vs["scene_next_changed_captions"], f"W{wk} next scene did not update captions")
                    self.assertTrue(vs["scene_prev_worked"], f"W{wk} prev scene did not work")
                    self.assertTrue(vs["scrubber_present"] and vs["scrubber_changed"], f"W{wk} scrubber broken")
                    self.assertTrue(vs["speed_control_present"] and vs["speed_changed"], f"W{wk} speed broken")
                    self.assertTrue(vs["captions_toggled"], f"W{wk} captions toggle broken")
                    self.assertTrue(vs["transcript_toggled"], f"W{wk} transcript toggle broken")

                    # Honest voice-source badge: allow 'elevenlabs' ONLY if manifest clip is generated & on disk
                    allowed_sources = _allowed_voice_sources_for_video(root, 2, wk)
                    self.assertIn(
                        vs["voice_source"],
                        allowed_sources,
                        f"W{wk} dishonest or invalid data-voice-source: {vs['voice_source']!r} (allowed={allowed_sources})",
                    )
                    if "elevenlabs" not in allowed_sources:
                        self.assertNotIn("elevenlabs actief", vs["badge_text"].lower())
                    bad_http = [e for e in server.request_log if e["status"] >= 400]
                    self.assertEqual(bad_http, [], f"W{wk} unexpected HTTP >=400 requests: {bad_http}")

                    digests.add(vs["initial_digest"])
                    if vs["initial_caption"]:
                        captions.add(vs["initial_caption"])
                    ps.assert_no_runtime_errors()
        self.assertGreaterEqual(
            len(digests),
            4,
            f"Weekly Video Studio storyboards must render distinct visuals across W1-W5, got {len(digests)} unique digests",
        )
        self.assertGreaterEqual(len(captions), 4, "Weekly Video Studio storyboards must have distinct Dutch captions")

    @e2e_meta(tier=1, area="A4", features=("F21", "F23"))
    def test_r4_t1_a4_w3_w4_w5_lessons_3d_models_distinct_and_interactive(self) -> None:
        _, server, browser = self._ensure_browser()
        week_digests: dict[int, str] = {}
        week_callouts: dict[int, str] = {}
        for wk in WEEKS:
            with open_page(browser, server.url(LESSON_PATHS[(3, wk)]), viewport=VIEWPORT_DESKTOP) as ps:
                _activate_lesson_phase(ps.page, 2)
                full_test = wk in (3, 4, 5)
                p3d = probe_3d_stage(
                    ps.page,
                    test_drag=full_test,
                    test_keyboard=full_test,
                    test_hotspots=full_test,
                    test_steps=True,
                    test_zoom=full_test,
                )
                self.assertTrue(p3d["found"])
                self.assertEqual(p3d["renderer"], "webgl")
                self.assertTrue(p3d["context_matches_renderer"])
                self.assertIs(p3d["preserve_drawing_buffer"], True)
                self.assertGreaterEqual(p3d["distinct_colors"], 3)
                if full_test:
                    self.assertEqual(p3d["hotspot_count"], 5)
                    self.assertEqual(p3d["visible_hotspot_count"], 5)
                    self.assertTrue(p3d["hotspots_min_44px"])
                    self.assertTrue(p3d["hotspots_in_bounds"])
                    self.assertTrue(p3d["drag_changed_camera"])
                    self.assertTrue(p3d["drag_changed_pixels"])
                    self.assertTrue(p3d["hotspot_click_changed_step"])
                    self.assertTrue(p3d["step_click_changed_callout"])
                week_digests[wk] = p3d["initial_digest"]
                week_callouts[wk] = " | ".join(p3d["callout_texts"])
                ps.assert_no_runtime_errors()

        # Anti-clone verification: W1..W5 3D scenes & step callouts must be domain-distinct
        self.assertGreaterEqual(
            len(set(week_digests.values())),
            4,
            f"Expected genuinely distinct 3D visuals across W1-W5, got digests={week_digests}",
        )
        self.assertEqual(
            len(set(week_callouts.values())),
            5,
            "All 5 weekly 3D models must have distinct Dutch instructional step texts",
        )

    @e2e_meta(tier=1, area="A4", features=("F22",))
    def test_r4_t1_a4_prerendered_mp4_webm_vtt_budget_and_chromium_206_playback(self) -> None:
        root, _, browser = self._ensure_browser()

        # 1. All 15 media files exist, total size <= 6 MB, faststart/EBML/WEBVTT valid
        total_bytes = 0
        for wk in WEEKS:
            mp4_p = root / MEDIA_VIDEO_PATHS[wk]["mp4"]
            webm_p = root / MEDIA_VIDEO_PATHS[wk]["webm"]
            vtt_p = root / MEDIA_VIDEO_PATHS[wk]["vtt"]
            for f in (mp4_p, webm_p, vtt_p):
                self.assertTrue(f.is_file(), f"Missing media asset {f}")
                self.assertGreater(f.stat().st_size, 0, f"Empty media asset {f}")
                total_bytes += f.stat().st_size
            self.assertTrue(inspect_mp4_faststart(mp4_p)["faststart"], f"{mp4_p.name} missing +faststart")
            self.assertTrue(webm_p.read_bytes().startswith(b"\x1a\x45\xdf\xa3"), f"{webm_p.name} bad EBML header")
            cues = _parse_vtt_cues(vtt_p.read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(cues), 1, f"{vtt_p.name} has 0 cues")

        self.assertLessEqual(
            total_bytes,
            MAX_MEDIA_TOTAL_BYTES,
            f"Total media size {total_bytes} exceeds 6 MB budget ({MAX_MEDIA_TOTAL_BYTES})",
        )

        # 2. scripts/build_media.py --check exits 0
        chk = _run_py_script(root, "scripts/build_media.py", ["--check"])
        self.assertEqual(chk.returncode, 0, f"build_media.py --check failed:\n{chk.stdout}\n{chk.stderr}")

        # 3. Live Chromium playback of BOTH MP4+VTT (W1) and WebM+VTT (W2) over StaticSiteServer (206)
        html_body = """
          <video id="vid-mp4" controls playsinline preload="metadata" width="427" height="240">
            <source src="/media/w1-uitleg.mp4" type="video/mp4">
            <track kind="subtitles" srclang="nl" label="Nederlands" src="/media/w1-uitleg.vtt" default>
          </video>
          <video id="vid-webm" controls playsinline preload="metadata" width="427" height="240">
            <source src="/media/w2-uitleg.webm" type="video/webm">
            <track kind="subtitles" srclang="nl" label="Nederlands" src="/media/w2-uitleg.vtt" default>
          </video>
        """
        with _temp_media_player_server(root / "media", html_body) as (msrv, url):
            with open_page(browser, url, viewport=VIEWPORT_DESKTOP) as ps:
                for sel in ("#vid-mp4", "#vid-webm"):
                    with self.subTest(video=sel):
                        pv = probe_video_playback(ps.page, sel, server=msrv)
                        self.assertTrue(pv["found"])
                        self.assertIsNone(pv["media_error_code"], f"{sel} media error: {pv}")
                        self.assertGreaterEqual(pv["ready_state"], 2)
                        self.assertGreater(pv["video_width"], 0)
                        self.assertGreater(pv["video_height"], 0)
                        self.assertGreater(pv["duration"], 0.5)
                        self.assertTrue(pv["frame_non_blank"])
                        self.assertTrue(pv["played"])
                        self.assertTrue(pv["seeked"])
                        self.assertGreaterEqual(pv["cue_count"], 1)
                        self.assertTrue(pv["server_206_observed"], f"{sel} did not trigger HTTP 206")
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A5", features=("F19", "F23", "F03"))
    def test_r4_t1_a5_w5_lesson_trauma_care_game_bridge_and_reflection_flow(self) -> None:
        _, server, browser = self._ensure_browser()
        with _managed_shared_context(browser, init_scripts=[_CLIPBOARD_STUB_INIT_JS]) as ctx:
            with open_page(ctx, server.url(LESSON_PATHS[(1, 5)]), viewport=VIEWPORT_DESKTOP) as ps:
                page = ps.page
                # Phases 1-3: Trauma-informed sextortion affirmation across visible lesson sequence
                phase_chunks: list[str] = []
                for ph in (1, 2, 3):
                    _activate_lesson_phase(page, ph)
                    phase_chunks.append(page.locator(sel_phase_panel(ph)).first.inner_text())
                case_text = page.locator(DOM_SELECTORS["lesson"]["case_dossier"]).first.inner_text()
                combined = "\n".join(phase_chunks + [case_text])
                self.assertRegex(
                    combined,
                    re.compile(r"(?:niet|nooit)\s+(?:jouw|je)\s+(?:eigen\s+)?schuld", re.IGNORECASE),
                    "Week 5 lesson must affirm non-shaming trauma-informed sextortion care",
                )
                self.assertEqual(find_victim_blaming_phrases(combined), [])

                # Fase 4: Praktijkgame launch bridge
                _activate_lesson_phase(page, 4)
                launch_game = page.locator(sel_lesson_launch_game(1, 5)).first
                self.assertEqual(launch_game.count(), 1)
                self.assertTrue(launch_game.is_visible())
                self.assertEqual(
                    (launch_game.get_attribute("href") or "").strip(),
                    f"../{GAME_PATHS[(1, 5)]}",
                )

                # Fase 5: Reflection save into rocva_cyber_v1.lessons["n1-w5"] + copy button
                _fill_and_save_reflection(page)
                raw = page.evaluate(f"() => window.localStorage.getItem({STORAGE_KEY!r})")
                self.assertIsNotNone(raw, "Saving reflection must persist rocva_cyber_v1")
                stored = json.loads(raw)
                lessons_map = stored.get("lessons") or {}
                self.assertIn("n1-w5", lessons_map)
                self.assertIn("reflection", lessons_map["n1-w5"])

                copy_btn = page.locator(DOM_SELECTORS["lesson"]["reflection_copy"]).first
                self.assertTrue(copy_btn.is_visible())
                copy_btn.click()
                page.wait_for_timeout(100)
                copied = page.evaluate("() => window.__e2eCopiedTexts || []")
                self.assertTrue(
                    bool(copied) and len(copied[-1].strip()) > 10,
                    f"Expected [data-reflection-copy] to copy reflection summary, got {copied!r}",
                )
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=1, area="A6", features=("F12", "F19", "F23"))
    def test_r4_t1_a6_four_level_lesson_differentiation_across_n1_to_n4(self) -> None:
        _, server, browser = self._ensure_browser()
        level_texts: dict[int, str] = {}
        level_tokens: dict[int, set[str]] = {}
        strip_re = re.compile(
            r"\b(?:niveau\s*[1-4]|mbo\s*(?:niveau\s*)?[1-4]|entree|basisberoeps|vakopleiding|middenkader|n[1-4])\b",
            re.IGNORECASE,
        )
        for lvl in LEVELS:
            with open_page(browser, server.url(LESSON_PATHS[(lvl, 1)]), viewport=VIEWPORT_DESKTOP) as ps:
                chunks: list[str] = []
                for ph in PHASES:
                    _activate_lesson_phase(ps.page, ph)
                    chunks.append(ps.page.locator(sel_phase_panel(ph)).first.inner_text())
                combined = "\n".join(chunks)
                level_texts[lvl] = combined
                norm = strip_re.sub(" ", combined.lower())
                level_tokens[lvl] = set(re.findall(r"[a-zà-ÿ0-9]{3,}", norm))
                ps.assert_no_runtime_errors()

        # All 4 levels distinct & N1 vs N4 genuinely differentiated
        self.assertEqual(len(set(level_texts.values())), 4)
        inter = len(level_tokens[1] & level_tokens[4])
        union = len(level_tokens[1] | level_tokens[4])
        jaccard_1_4 = inter / union if union else 1.0
        self.assertLess(
            jaccard_1_4,
            0.80,
            f"N1 vs N4 lesson Jaccard similarity too high ({jaccard_1_4:.3f} >= 0.80)",
        )
        # N4 W1 must include deeper authentication/enterprise context absent in N1
        self.assertRegex(
            level_texts[4],
            re.compile(r"(spf|dkim|dmarc|return-path|ceo|directie|stagebedrijf|protocol)", re.IGNORECASE),
        )

    @e2e_meta(tier=1, area="A8", features=("F20", "F24", "F14"))
    def test_r4_t1_a8_docent_lesplannen_elevenlabs_guide_and_dual_embed_generator(self) -> None:
        _, server, browser = self._ensure_browser()
        with open_page(browser, server.url("docent.html"), viewport=VIEWPORT_DESKTOP) as ps:
            page = ps.page
            ds = DOM_SELECTORS["docent"]
            assert_html_document_contract(page)
            assert_zero_westpoort(page, "docent.html")

            # Frozen invariants preserved
            inv = page.evaluate(
                """() => ({
                    links: document.querySelectorAll('link').length,
                    scripts: document.querySelectorAll('script').length,
                    canvasExportLinks: document.querySelectorAll('a[href*="canvas-export"]').length,
                })"""
            )
            self.assertEqual(inv["links"], 3)
            self.assertEqual(inv["scripts"], 4)
            self.assertEqual(inv["canvasExportLinks"], 0)

            # 1. #lesplannen filters dynamically across levels & weeks
            self.assertEqual(page.locator(ds["lesplannen_section"]).count(), 1)
            plan_view = page.locator(ds["teacher_plan_view"]).first
            self.assertTrue(plan_view.is_visible())
            _select_control_value(page, "data-plan-level", "1")
            _select_control_value(page, "data-plan-week", "1")
            plan_n1_w1 = plan_view.inner_text().strip()
            self.assertGreater(len(plan_n1_w1), 60)

            _select_control_value(page, "data-plan-level", "4")
            _select_control_value(page, "data-plan-week", "5")
            plan_n4_w5 = plan_view.inner_text().strip()
            self.assertGreater(len(plan_n4_w5), 60)
            self.assertNotEqual(plan_n1_w1, plan_n4_w5, "Teacher lesson plan view must update when level/week changes")
            self.assertTrue(page.locator(ds["print_lesson_plan"]).first.is_visible())

            # 2. #elevenlabs-audio section & honest status
            self.assertEqual(page.locator(ds["elevenlabs_section"]).count(), 1)
            el_status = page.locator(ds["elevenlabs_status"]).first
            self.assertTrue(el_status.is_visible())
            self.assertGreater(len(el_status.inner_text().strip()), 10)

            # 3. Dual Embed Generator: default MUST be game, switching to lesson outputs /lessons/...?embed=true
            default_snippet = _read_embed_code_text(page)
            self.assertIn("/games/", default_snippet)
            self.assertIn("?embed=true", default_snippet)
            self.assertTrue(
                check_canvas_html_allowlist(default_snippet, "default_embed", allow_document_head=False).ok
            )

            _select_control_value(page, "data-embed-level", "3")
            _select_control_value(page, "data-embed-week", "4")
            _select_control_value(page, "data-embed-target", "lesson")
            lesson_snippet = _read_embed_code_text(page)
            self.assertIn("/lessons/n3-w4-les.html?embed=true", lesson_snippet)
            self.assertTrue(
                check_canvas_html_allowlist(lesson_snippet, "lesson_embed", allow_document_head=False).ok
            )
            ps.assert_no_runtime_errors()


# =============================================================================
# TIER 2 — STATIC, ARCHIVE & CLI BOUNDARIES / NEGATIVES (ZERO CHROMIUM)
# =============================================================================


class TestR4Tier2StaticAndCli(unittest.TestCase):
    """Tier 2 Round 4 HTTP Range, ElevenLabs mock API, IMSCC & N1 readability negatives (0 browsers)."""

    @e2e_meta(tier=2, area="A4", features=("F22",))
    def test_r4_t2_a4_media_http_range_edge_cases_faststart_and_vtt_syntax(self) -> None:
        root = get_project_root()
        with StaticSiteServer(root) as srv:
            mp4_rel = MEDIA_VIDEO_PATHS[1]["mp4"]
            mp4_bytes = (root / mp4_rel).read_bytes()
            total = len(mp4_bytes)
            self.assertGreater(total, 1024)

            # 206 start slice & suffix slice
            req_slice = urllib.request.Request(srv.url(mp4_rel), headers={"Range": "bytes=0-1023"})
            with urllib.request.urlopen(req_slice) as r1:
                self.assertEqual(r1.status, 206)
                self.assertEqual(r1.headers["Content-Range"], f"bytes 0-1023/{total}")
                self.assertEqual(r1.read(), mp4_bytes[:1024])

            req_suf = urllib.request.Request(srv.url(mp4_rel), headers={"Range": "bytes=-256"})
            with urllib.request.urlopen(req_suf) as r2:
                self.assertEqual(r2.status, 206)
                self.assertEqual(r2.headers["Content-Range"], f"bytes {total - 256}-{total - 1}/{total}")
                self.assertEqual(r2.read(), mp4_bytes[-256:])

            # HEAD 206 parity
            req_head = urllib.request.Request(
                srv.url(mp4_rel), method="HEAD", headers={"Range": "bytes=0-511"}
            )
            with urllib.request.urlopen(req_head) as rh:
                self.assertEqual(rh.status, 206)
                self.assertEqual(rh.headers["Content-Length"], "512")
                self.assertEqual(rh.read(), b"")

            # 416 out-of-bounds / inverted / zero-suffix
            for bad_rng in ("bytes=99999999-", "bytes=500-100", "bytes=-0"):
                req_bad = urllib.request.Request(srv.url(mp4_rel), headers={"Range": bad_rng})
                with self.assertRaises(urllib.error.HTTPError) as exc:
                    urllib.request.urlopen(req_bad)
                self.assertEqual(exc.exception.code, 416)
                self.assertEqual(exc.exception.headers["Content-Range"], f"bytes */{total}")
                exc.exception.close()

            # Unknown unit falls back to 200 OK
            req_unk = urllib.request.Request(srv.url(mp4_rel), headers={"Range": "frames=0-5"})
            with urllib.request.urlopen(req_unk) as ru:
                self.assertEqual(ru.status, 200)
                self.assertEqual(len(ru.read()), total)

        # Strict monotonic WebVTT cue checks across all 5 weeks
        for wk in WEEKS:
            vtt_text = (root / MEDIA_VIDEO_PATHS[wk]["vtt"]).read_text(encoding="utf-8")
            cues = _parse_vtt_cues(vtt_text)
            self.assertGreaterEqual(len(cues), 1)
            prev_start = -1.0
            for start, end, body in cues:
                self.assertGreater(end, start, f"W{wk} VTT cue end <= start")
                self.assertGreaterEqual(start, prev_start, f"W{wk} VTT non-monotonic cues")
                self.assertTrue(body, f"W{wk} VTT empty cue text")
                prev_start = start

    @e2e_meta(tier=2, area="A7", features=("F20",))
    def test_r4_t2_a7_elevenlabs_cli_mock_api_v1_contract_speed_clamp_and_zero_key_leak(self) -> None:
        root = get_project_root()
        manifest_src = json.loads((root / NARRATION_MANIFEST_PATH).read_text(encoding="utf-8"))
        canary_key = "sk_canary_rocva_e2e_secret_987654321"
        recorded_posts: list[dict[str, Any]] = []
        post_lock = threading.Lock()
        # Minimal valid MP3 frame payload
        mp3_payload = b"ID3\x03\x00\x00\x00\x00\x00\x00\xff\xfb\x90\x00" + (b"\x00" * 413)

        class _MockElevenLabsHandler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

            def do_GET(self) -> None:
                parsed = urllib.parse.urlsplit(self.path)
                if re.fullmatch(r"(?:/v1)?/voices(?:/[^/]+)?", parsed.path):
                    body = json.dumps(
                        {
                            "voice_id": "voice_e2e_01",
                            "name": "Docent E2E",
                            "voices": [{"voice_id": "voice_e2e_01", "name": "Docent E2E"}],
                        }
                    ).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                self.send_response(404)
                self.end_headers()

            def do_POST(self) -> None:
                parsed = urllib.parse.urlsplit(self.path)
                if not re.fullmatch(r"(?:/v1)?/text-to-speech/[^/]+", parsed.path):
                    self.send_response(404)
                    self.end_headers()
                    return
                clen = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(clen) if clen > 0 else b"{}"
                try:
                    parsed_body = json.loads(raw_body.decode("utf-8"))
                except Exception:
                    parsed_body = {}
                with post_lock:
                    attempt = len(recorded_posts) + 1
                    recorded_posts.append(
                        {
                            "path": parsed.path,
                            "query": urllib.parse.parse_qs(parsed.query),
                            "xi_api_key": self.headers.get("xi-api-key", ""),
                            "body": parsed_body,
                            "attempt": attempt,
                        }
                    )
                if attempt == 1:
                    # Simulate transient 429 rate limit with zero delay to test backoff retry
                    err_body = b'{"detail":"rate_limited"}'
                    self.send_response(429)
                    self.send_header("Retry-After", "0")
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(err_body)))
                    self.end_headers()
                    self.wfile.write(err_body)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Content-Length", str(len(mp3_payload)))
                self.end_headers()
                self.wfile.write(mp3_payload)

        httpd = ThreadingHTTPServer(("127.0.0.1", 0), _MockElevenLabsHandler)
        httpd.daemon_threads = True
        port = int(httpd.server_address[1])
        srv_thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        srv_thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp = Path(tmpdir)
                out_dir = tmp / "audio_out"
                out_dir.mkdir()
                # Copy manifest with single clip speed deliberately out of range (1.9) to test clamping!
                clip_copy = dict(manifest_src["clips"]["n1-w1-intro"])
                clip_kind = str(clip_copy.get("kind") or "intro")
                vs_copy = dict(clip_copy.get("voiceSettings") or {})
                vs_copy["speed"] = 1.9
                clip_copy["voiceSettings"] = vs_copy
                clip_copy["status"] = "pending"
                tmp_manifest_data = dict(manifest_src)
                tmp_manifest_data["clips"] = {"n1-w1-intro": clip_copy}
                tmp_manifest = tmp / "narration-manifest.json"
                tmp_manifest.write_text(json.dumps(tmp_manifest_data, indent=2), encoding="utf-8")

                env = dict(os.environ)
                env["ELEVENLABS_API_KEY"] = canary_key
                base_api = f"http://127.0.0.1:{port}"

                # Run 1: generates clip after retrying 429
                p1 = _run_py_script(
                    root,
                    "scripts/generate_elevenlabs_audio.py",
                    [
                        "--manifest", str(tmp_manifest),
                        "--out-dir", str(out_dir),
                        "--api-base-url", base_api,
                        "--voice-id", "voice_e2e_01",
                        "--model", "eleven_multilingual_v2",
                        "--output-format", "mp3_44100_128",
                        "--weeks", "1",
                        "--levels", "1",
                        "--kinds", clip_kind,
                        "--concurrency", "1",
                    ],
                    env=env,
                    isolated=True,
                )
                combined1 = p1.stdout + "\n" + p1.stderr
                self.assertNotIn(canary_key, combined1, "CRITICAL: ELEVENLABS_API_KEY leaked in CLI output!")
                self.assertEqual(p1.returncode, 0, f"ElevenLabs mock run failed:\n{combined1}")
                self.assertGreaterEqual(len(recorded_posts), 2, "Expected 429 retry + 200 success POST")

                req = recorded_posts[-1]
                self.assertEqual(req["xi_api_key"], canary_key)
                self.assertEqual(req["query"].get("output_format"), ["mp3_44100_128"])
                body = req["body"]
                self.assertEqual(body.get("model_id"), "eleven_multilingual_v2")
                self.assertNotIn(
                    "language_code",
                    body,
                    "eleven_multilingual_v2 MUST omit language_code in request payload",
                )
                sent_speed = float((body.get("voice_settings") or {}).get("speed", -1))
                self.assertTrue(
                    0.7 <= sent_speed <= 1.2,
                    f"CLI failed to clamp speed=1.9 into [0.7, 1.2], sent {sent_speed}",
                )

                # Run 2: SHA-256 cache hit skips network POST
                posts_before_r2 = len(recorded_posts)
                p2 = _run_py_script(
                    root,
                    "scripts/generate_elevenlabs_audio.py",
                    [
                        "--manifest", str(tmp_manifest),
                        "--out-dir", str(out_dir),
                        "--api-base-url", base_api,
                        "--voice-id", "voice_e2e_01",
                        "--weeks", "1",
                        "--levels", "1",
                        "--kinds", clip_kind,
                    ],
                    env=env,
                    isolated=True,
                )
                self.assertNotIn(canary_key, p2.stdout + p2.stderr)
                self.assertEqual(p2.returncode, 0, f"Cache-hit run failed:\n{p2.stdout}\n{p2.stderr}")
                self.assertEqual(
                    len(recorded_posts),
                    posts_before_r2,
                    "Second identical run must hit SHA-256 cache with 0 new API POSTs",
                )

                # Negative: missing manifest exits non-zero cleanly without key leak
                p_bad = _run_py_script(
                    root,
                    "scripts/generate_elevenlabs_audio.py",
                    ["--manifest", str(tmp / "does-not-exist.json"), "--dry-run"],
                    env=env,
                    isolated=True,
                )
                self.assertNotEqual(p_bad.returncode, 0)
                self.assertNotIn(canary_key, p_bad.stdout + p_bad.stderr)
                self.assertNotIn("Traceback (most recent call last):", p_bad.stderr)
        finally:
            httpd.shutdown()
            httpd.server_close()
            srv_thread.join(timeout=3.0)

    @e2e_meta(tier=2, area="A9", features=("F25", "F16"))
    def test_r4_t2_a9_imscc_strict_r4_allowlist_no_attachment_and_mutation_rejection(self) -> None:
        root = get_project_root()

        # 1. All 5 live archives obey STRICT_122_CANVAS_CSS & zero Attachment items for lessons
        for rel in IMSCC_FILES:
            arc = root / rel
            rep = inspect_imscc(arc)
            self.assertTrue(rep.ok, f"{rel} failed inspect_imscc:\n{rep.format_errors()}")
            self.assertNotIn("lesson_as_attachment", rep.error_codes)
            for mod in rep.modules:
                for item in mod.get("items", []):
                    if item.get("content_type") == "Attachment":
                        target = rep.web_resources.get(item.get("identifierref") or "", "")
                        self.assertFalse(
                            target.startswith("web_resources/lessons/"),
                            f"{rel}: lesson {target!r} must never be a module Attachment",
                        )
            with zipfile.ZipFile(arc, "r") as zf:
                for winfo in rep.wiki_pages.values():
                    wpath = winfo["path"]
                    html = zf.read(wpath).decode("utf-8")
                    strict_res = check_strict_r4_canvas_html(html, f"{rel}!{wpath}", allow_document_head=True)
                    self.assertTrue(
                        strict_res.ok,
                        f"STRICT_122_CANVAS_CSS violation in {rel}!{wpath}: {strict_res.issues}",
                    )
                for ainfo in rep.assignments.values():
                    hpath = ainfo.get("html_path")
                    if hpath and hpath in rep.entries:
                        html = zf.read(hpath).decode("utf-8")
                        strict_res = check_strict_r4_canvas_html(html, f"{rel}!{hpath}", allow_document_head=True)
                        self.assertTrue(
                            strict_res.ok,
                            f"STRICT_122_CANVAS_CSS violation in {rel}!{hpath}: {strict_res.issues}",
                        )

        # 2. Positive baseline passes, then both inspect_imscc() and scripts/validate_imscc.py reject Round 4 mutations
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            valid_r4 = create_synthetic_r4_imscc(tmp / "valid_r4.imscc")
            valid_rep = inspect_imscc(valid_r4)
            self.assertTrue(valid_rep.ok, f"Valid synthetic R4 archive failed inspect_imscc:\n{valid_rep.format_errors()}")
            valid_cli = run_validate_imscc_cli(valid_r4, root=root)
            self.assertEqual(
                valid_cli.returncode,
                0,
                f"validate_imscc.py CLI rejected valid synthetic R4 baseline:\n"
                f"STDOUT:\n{valid_cli.stdout}\nSTDERR:\n{valid_cli.stderr}",
            )
            for mut in SYNTHETIC_R4_IMSCC_MUTATIONS:
                if mut == "westpoort_in_wiki":
                    continue
                with self.subTest(mutation=mut):
                    mzip = create_synthetic_r4_imscc(tmp / f"{mut}.imscc", mutation=mut)
                    mrep = inspect_imscc(mzip)
                    self.assertFalse(mrep.ok, f"inspect_imscc missed R4 mutation {mut!r}")
                    cli = run_validate_imscc_cli(mzip, root=root)
                    self.assertNotEqual(
                        cli.returncode,
                        0,
                        f"validate_imscc.py CLI unexpectedly exited 0 on mutation {mut!r}!",
                    )

    @e2e_meta(tier=2, area="A9", features=("F25", "F12", "F19"))
    def test_r4_t2_a9_imscc_custom_base_url_rewrites_lessons_and_n1_wiki_sentence_cap(self) -> None:
        root = get_project_root()

        # 1. Custom --base-url rewrites BOTH /games/ AND /lessons/ iframes with zero github.io
        custom_base = "https://elo.rocva-r4-e2e.example/cyber"
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            bproc = _run_py_script(
                root,
                "scripts/build_imscc.py",
                ["--base-url", custom_base, "--out-dir", str(out_dir)],
            )
            self.assertEqual(bproc.returncode, 0, f"build_imscc.py failed:\n{bproc.stdout}\n{bproc.stderr}")

            vcli = run_validate_imscc_cli(out_dir, root=root)
            self.assertEqual(vcli.returncode, 0, f"validate_imscc.py failed:\n{vcli.stdout}\n{vcli.stderr}")

            rebuilt_master = out_dir / Path(IMSCC_FILES[0]).name
            rep = inspect_imscc(
                rebuilt_master,
                expected_games=expected_imscc_games(None),
                expected_lessons=expected_imscc_lessons(None),
                expected_media=expected_imscc_media(None),
            )
            self.assertTrue(rep.ok, rep.format_errors())
            self.assertEqual(len(rep.iframe_srcs), 20)
            self.assertEqual(len(rep.wiki_iframe_srcs), 20)
            for doc, isrc in rep.all_iframe_srcs:
                self.assertTrue(
                    isrc.startswith(custom_base + "/"),
                    f"Rebuilt {doc} iframe did not rewrite base-url: {isrc!r}",
                )
                self.assertNotIn("github.io", isrc.lower())

        # 2. N1 wiki pages outside <details> obey <= 12 words/sentence readability cap
        n1_arc = root / IMSCC_FILES[1]
        with zipfile.ZipFile(n1_arc, "r") as zf:
            n1_wikis = [
                n for n in zf.namelist()
                if n.startswith("wiki_content/n1-week-") and n.endswith(".html")
            ]
            self.assertEqual(len(n1_wikis), 10)
            offenders: list[str] = []
            for wpath in sorted(n1_wikis):
                html = zf.read(wpath).decode("utf-8")
                for sent, wc in _extract_prose_sentences(html):
                    if wc > 12:
                        offenders.append(f"{wpath} ({wc}w): {sent!r}")
            self.assertEqual(
                offenders,
                [],
                "N1 wiki sentences outside <details> exceed 12-word cap:\n  - "
                + "\n  - ".join(offenders[:10]),
            )


# =============================================================================
# TIER 2 — LIVE BROWSER BOUNDARIES, FAULTS & ACCESSIBILITY
# =============================================================================


class TestR4Tier2BrowserBoundaries(_R4BrowserMixin):
    """Tier 2 Round 4 browser edge cases, fallbacks, XSS, offline file:// & a11y."""

    @e2e_meta(tier=2, area="A1", features=("F24", "F03"))
    def test_r4_t2_a1_portal_lesson_progress_corrupt_storage_and_security_error(self) -> None:
        _, server, browser = self._ensure_browser()

        # 1. Corrupt rocva_cyber_v1 JSON & wrong lessons type self-heal cleanly
        for bad_json in ("{not-valid-json", '{"lessons": "corrupted", "levels": 42}'):
            with self.subTest(bad_json=bad_json):
                init_js = f"try {{ localStorage.setItem({STORAGE_KEY!r}, {bad_json!r}); }} catch (_) {{}}"
                with _managed_shared_context(browser, init_scripts=[init_js]) as ctx:
                    with open_page(ctx, server.url("index.html"), viewport=VIEWPORT_DESKTOP) as ps:
                        self.assertEqual(ps.page.locator(DOM_SELECTORS["portal"]["launch_lesson"]).count(), 5)
                        self.assertEqual(ps.page.locator(DOM_SELECTORS["portal"]["lesson_progress_badge"]).count(), 5)
                        ps.assert_no_runtime_errors()

        # 2. SecurityError on localStorage getter & methods
        for mode in ("getter", "methods"):
            with self.subTest(storage_fault=mode):
                with open_page(
                    browser, server.url("index.html"), stub_storage_error=mode, viewport=VIEWPORT_DESKTOP
                ) as ps:
                    self.assertEqual(ps.page.locator(DOM_SELECTORS["portal"]["launch_lesson"]).count(), 5)
                    self.assertEqual(ps.page.locator(DOM_SELECTORS["portal"]["lesson_progress_badge"]).count(), 5)
                    ps.page.locator(sel_level(3)).first.click()
                    ps.page.wait_for_timeout(80)
                    self.assertEqual(ps.page.locator(sel_launch_lesson(3, 1)).count(), 1)
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A2", features=("F19", "F05"))
    def test_r4_t2_a2_w5_case_dossiers_zero_victim_blaming_and_zero_foreign_agencies(self) -> None:
        _, server, browser = self._ensure_browser()
        forbidden_agencies = EXPECTED_CURRICULUM_FACTS["forbidden_non_dutch_agencies"]
        forbidden_myths = EXPECTED_CURRICULUM_FACTS["ai_phishing_warning"]["forbidden_outdated_myths"]

        targets = [(lvl, 5) for lvl in LEVELS] + [(1, 1), (4, 3)]
        for lvl, wk in targets:
            with self.subTest(level=lvl, week=wk):
                with open_page(browser, server.url(LESSON_PATHS[(lvl, wk)]), viewport=VIEWPORT_DESKTOP) as ps:
                    chunks: list[str] = []
                    for ph in PHASES:
                        _activate_lesson_phase(ps.page, ph)
                        chunks.append(ps.page.locator(sel_phase_panel(ph)).first.inner_text())
                    full_text = "\n".join(chunks)
                    self.assertEqual(
                        find_victim_blaming_phrases(full_text),
                        [],
                        f"N{lvl} W{wk} contains victim-blaming phrasing",
                    )
                    for pat in forbidden_agencies:
                        self.assertIsNone(
                            re.search(pat, full_text, re.IGNORECASE),
                            f"N{lvl} W{wk} contains forbidden non-Dutch agency {pat!r}",
                        )
                    for mpat in forbidden_myths:
                        self.assertIsNone(
                            re.search(mpat, full_text, re.IGNORECASE),
                            f"N{lvl} W{wk} contains outdated phishing myth {mpat!r}",
                        )
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A3", features=("F21", "F23"))
    def test_r4_t2_a3_3d_canvas2d_fallback_webgl_disabled_and_query_override(self) -> None:
        _, server, browser = self._ensure_browser()

        # 1. Explicit ?renderer=2d query override
        with open_page(
            browser, server.url(LESSON_PATHS[(2, 1)], {"renderer": "2d"}), viewport=VIEWPORT_DESKTOP
        ) as ps:
            _activate_lesson_phase(ps.page, 2)
            p2d = probe_3d_stage(ps.page)
            self.assertTrue(p2d["found"])
            self.assertEqual(p2d["renderer"], "canvas2d")
            self.assertTrue(p2d["context_matches_renderer"])
            self.assertIsNone(p2d["preserve_drawing_buffer"])
            self.assertIn("canvas2d_getImageData", p2d["readback_method"])
            self.assertGreaterEqual(p2d["distinct_colors"], 3)
            self.assertEqual(p2d["hotspot_count"], 5)
            self.assertEqual(p2d["visible_hotspot_count"], 5)
            self.assertTrue(p2d["hotspots_min_44px"])
            self.assertTrue(p2d["hotspots_in_bounds"])
            self.assertTrue(p2d["drag_changed_camera"])
            self.assertTrue(p2d["drag_changed_pixels"])
            self.assertTrue(p2d["hotspot_click_changed_step"])
            ps.assert_no_runtime_errors()

        # 2. Automatic transparent fallback when WebGL is unavailable via init-script stub
        with open_page(
            browser,
            server.url(LESSON_PATHS[(3, 4)]),
            stub_webgl_unavailable=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            _activate_lesson_phase(ps.page, 2)
            pfb = probe_3d_stage(ps.page)
            self.assertTrue(pfb["found"])
            self.assertEqual(pfb["renderer"], "canvas2d")
            self.assertTrue(pfb["context_matches_renderer"])
            self.assertIsNone(pfb["preserve_drawing_buffer"])
            self.assertGreaterEqual(pfb["distinct_colors"], 3)
            self.assertEqual(pfb["hotspot_count"], 5)
            self.assertEqual(pfb["visible_hotspot_count"], 5)
            self.assertTrue(pfb["hotspots_min_44px"])
            self.assertTrue(pfb["hotspots_in_bounds"])
            self.assertTrue(pfb["drag_changed_camera"])
            self.assertTrue(pfb["drag_changed_pixels"])
            self.assertTrue(pfb["step_click_changed_callout"])
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A4", features=("F02", "F21", "F22"))
    def test_r4_t2_a4_3d_and_video_studio_prefers_reduced_motion(self) -> None:
        _, server, browser = self._ensure_browser()
        with open_page(
            browser,
            server.url(LESSON_PATHS[(2, 3)]),
            reduced_motion=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            self.assertTrue(
                ps.page.evaluate("() => window.matchMedia('(prefers-reduced-motion: reduce)').matches")
            )
            _activate_lesson_phase(ps.page, 2)
            p3d = probe_3d_stage(ps.page, test_drag=True, test_steps=True)
            self.assertTrue(p3d["found"])
            self.assertGreaterEqual(p3d["distinct_colors"], 3)
            self.assertTrue(p3d["step_click_changed_callout"])

            vs = probe_video_studio(ps.page)
            self.assertTrue(vs["found"])
            self.assertGreaterEqual(vs["distinct_colors"], 3)
            self.assertTrue(vs["scene_next_changed_pixels"])
            self.assertTrue(vs["scene_next_changed_captions"])

            # Zero unpaused infinite CSS animations under reduced motion
            running_infinite = ps.page.evaluate(
                """() => {
                    let bad = 0;
                    for (const el of document.querySelectorAll('*')) {
                        const cs = getComputedStyle(el);
                        if (
                            cs.animationName &&
                            cs.animationName !== 'none' &&
                            cs.animationIterationCount === 'infinite' &&
                            cs.animationPlayState !== 'paused' &&
                            parseFloat(cs.animationDuration || '0') > 0.01
                        ) {
                            bad += 1;
                        }
                    }
                    return bad;
                }"""
            )
            self.assertEqual(running_infinite, 0, "Found running infinite CSS animation under prefers-reduced-motion")
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A5", features=("F03", "F23"))
    def test_r4_t2_a5_lesson_reflection_xss_escape_and_corrupt_storage_recovery(self) -> None:
        _, server, browser = self._ensure_browser()
        xss_payload = '<img src=x onerror="window.__r4Xss=1"><b>test</b>'
        with _managed_shared_context(browser) as ctx:
            with open_page(ctx, server.url(LESSON_PATHS[(2, 5)]), viewport=VIEWPORT_DESKTOP) as ps:
                # Seed corrupt storage then reload to prove self-healing
                ps.page.evaluate(f"() => localStorage.setItem({STORAGE_KEY!r}, '{{broken_json')")
                ps.page.reload(wait_until="load")
                _fill_and_save_reflection(
                    ps.page,
                    private_text=xss_payload,
                    stage_text=xss_payload,
                )
                xss_fired_save = ps.page.evaluate(
                    """() => Boolean(window.__r4Xss || document.querySelector('img[onerror]'))"""
                )
                self.assertFalse(
                    xss_fired_save,
                    "XSS payload executed or injected raw <img> immediately on reflection save!",
                )
                ps.page.reload(wait_until="load")
                _activate_lesson_phase(ps.page, 5)
                xss_fired_reload = ps.page.evaluate(
                    """() => Boolean(window.__r4Xss || document.querySelector('img[onerror]'))"""
                )
                self.assertFalse(
                    xss_fired_reload,
                    "XSS payload executed or injected raw <img> after reload inside reflection!",
                )
                raw = ps.page.evaluate(f"() => localStorage.getItem({STORAGE_KEY!r})")
                self.assertIsNotNone(raw)
                parsed = json.loads(raw)
                lessons_map = parsed.get("lessons") or {}
                self.assertIn("n2-w5", lessons_map)
                def _leaf_strings(obj: Any) -> list[str]:
                    if isinstance(obj, str):
                        return [obj]
                    if isinstance(obj, dict):
                        out: list[str] = []
                        for v in obj.values():
                            out.extend(_leaf_strings(v))
                        return out
                    if isinstance(obj, list):
                        out = []
                        for item in obj:
                            out.extend(_leaf_strings(item))
                        return out
                    return []

                stored_strings = _leaf_strings(lessons_map["n2-w5"])
                self.assertTrue(
                    any(xss_payload in s for s in stored_strings),
                    f"Expected XSS payload string to persist safely as text inside lessons['n2-w5'], got {stored_strings!r}",
                )
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A6", features=("F19", "F12"))
    def test_r4_t2_a6_n1_lessons_strict_readability_max_12_words_and_zero_n4_jargon(self) -> None:
        _, server, browser = self._ensure_browser()
        for wk in WEEKS:
            with self.subTest(week=wk):
                with open_page(browser, server.url(LESSON_PATHS[(1, wk)]), viewport=VIEWPORT_DESKTOP) as ps:
                    blocks: list[str] = []
                    visible_panel_texts: list[str] = []
                    for ph in PHASES:
                        _activate_lesson_phase(ps.page, ph)
                        ph_data = ps.page.evaluate(
                            """(panelSel) => {
                                const panel = document.querySelector(panelSel);
                                if (!panel) return { blocks: [], visibleText: '' };
                                const out = [];
                                const seen = new Set();
                                const isVisibleEl = (el) => {
                                    if (!el) return false;
                                    if (el.closest('[hidden]')) return false;
                                    const st = getComputedStyle(el);
                                    return st.display !== 'none' && st.visibility !== 'hidden';
                                };
                                for (const el of panel.querySelectorAll('p, li, dd')) {
                                    if (el.closest('details, button, nav, code, pre, script, style, [data-video-captions]')) continue;
                                    if (el.tagName.toLowerCase() === 'li' && el.querySelector('p, ul, ol')) continue;
                                    if (!isVisibleEl(el)) continue;
                                    const txt = (el.innerText || '').trim();
                                    if (txt && !seen.has(el)) {
                                        seen.add(el);
                                        out.push(txt);
                                    }
                                }
                                for (const container of panel.querySelectorAll('[data-case-dossier], [data-model3d-callout]')) {
                                    const candidates = [container, ...Array.from(container.querySelectorAll('div, blockquote'))];
                                    for (const el of candidates) {
                                        if (seen.has(el)) continue;
                                        if (el.closest('details, button, nav, code, pre, script, style, [data-video-captions]')) continue;
                                        if (!isVisibleEl(el)) continue;
                                        if (el.querySelector('p, li, dd, ul, ol, div, section, article, table, details, h1, h2, h3, h4, h5, h6, button, input, label, form')) continue;
                                        const txt = (el.innerText || '').trim();
                                        if (txt) {
                                            seen.add(el);
                                            out.push(txt);
                                        }
                                    }
                                }
                                const textChunks = [];
                                const walker = document.createTreeWalker(panel, NodeFilter.SHOW_TEXT);
                                let node = walker.nextNode();
                                while (node) {
                                    const parent = node.parentElement;
                                    const val = (node.nodeValue || '').trim();
                                    if (
                                        val &&
                                        parent &&
                                        !parent.closest('details, script, style, noscript, svg') &&
                                        isVisibleEl(parent)
                                    ) {
                                        textChunks.push(val);
                                    }
                                    node = walker.nextNode();
                                }
                                return { blocks: out, visibleText: textChunks.join('\\n') };
                            }""",
                            sel_phase_panel(ph),
                        )
                        blocks.extend(ph_data["blocks"])
                        if ph_data["visibleText"]:
                            visible_panel_texts.append(ph_data["visibleText"])

                    combined_for_jargon = "\n".join(visible_panel_texts + blocks)
                    jargon_hit = _N4_JARGON_RE.search(combined_for_jargon)
                    self.assertIsNone(
                        jargon_hit,
                        f"N1 W{wk} contains unguided N4 jargon: {jargon_hit.group(0) if jargon_hit else ''!r}",
                    )
                    sents = _sentences_from_blocks(blocks)
                    self.assertGreater(len(sents), 0, f"N1 W{wk} extracted 0 student sentences")
                    mean_w = sum(wc for _, wc in sents) / len(sents)
                    self.assertLessEqual(
                        mean_w,
                        12.0,
                        f"N1 W{wk} mean sentence length {mean_w:.2f} exceeds 12 words",
                    )
                    too_long = [(s, wc) for s, wc in sents if wc > 12]
                    self.assertEqual(
                        too_long,
                        [],
                        f"N1 W{wk} student sentence(s) exceed 12-word cap: {too_long[:5]}",
                    )
                    ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A7", features=("F20", "F23", "F06"))
    def test_r4_t2_a7_narration_captions_only_when_speech_removed_and_file_offline(self) -> None:
        root, server, browser = self._ensure_browser()

        # 1. With window.speechSynthesis removed -> strictly data-voice-source="captions-only" & 0 404s
        server.clear_request_log()
        with open_page(
            browser,
            server.url(LESSON_PATHS[(1, 1)]),
            stub_no_speech=True,
            viewport=VIEWPORT_DESKTOP,
        ) as ps:
            self.assertFalse(ps.page.evaluate("() => 'speechSynthesis' in window"))
            _activate_lesson_phase(ps.page, 2)
            vs = probe_video_studio(ps.page)
            self.assertTrue(vs["found"])
            self.assertEqual(
                vs["voice_source"],
                "captions-only",
                f"Expected strict captions-only when speechSynthesis removed, got {vs['voice_source']!r}",
            )
            self.assertTrue(vs["scene_next_changed_captions"])
            bad_http = [e for e in server.request_log if e["status"] >= 400]
            self.assertEqual(bad_http, [], f"Expected 0 HTTP 404/4xx during fallback, got {bad_http}")
            ps.assert_no_runtime_errors()

        # 2. Direct file:// offline playback (zero CORS/fetch/console errors, 3D + Video Studio work)
        for key in ((1, 1), (4, 5)):
            file_uri = (root / LESSON_PATHS[key]).resolve().as_uri()
            self.assertTrue(is_allowed_offline_url(file_uri, allow_file_scheme=True))
            with open_page(
                browser,
                file_uri,
                block_external=True,
                allow_file_scheme=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                _activate_lesson_phase(ps.page, 2)
                p3d = probe_3d_stage(ps.page, test_drag=True, test_keyboard=False, test_zoom=False)
                self.assertTrue(p3d["found"] and p3d["distinct_colors"] >= 3)
                vs = probe_video_studio(ps.page)
                self.assertTrue(vs["found"] and vs["distinct_colors"] >= 3 and vs["scene_next_changed_captions"])
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=2, area="A8", features=("F23", "F24", "F02", "F03"))
    def test_r4_t2_a8_lesson_embed_storage_fault_ipad_touch_and_docent_print_fault(self) -> None:
        root, server, browser = self._ensure_browser()

        # 1. Real <iframe> embed mode under localStorage SecurityError (getter & methods)
        for mode in ("getter", "methods"):
            with self.subTest(embed_storage_fault=mode):
                with open_page(
                    browser,
                    server.url("games/"),
                    stub_storage_error=mode,
                    viewport=VIEWPORT_DESKTOP,
                ) as ps:
                    iframe_url = server.url(LESSON_PATHS[(2, 2)], {"embed": "true"})
                    ps.page.evaluate(
                        """(src) => {
                            const f = document.createElement('iframe');
                            f.id = 'lesson-embed-frame';
                            f.src = src;
                            f.width = '1100';
                            f.height = '820';
                            document.body.appendChild(f);
                        }""",
                        iframe_url,
                    )
                    ps.page.wait_for_function(
                        """() => {
                            const f = document.getElementById('lesson-embed-frame');
                            return Boolean(f && f.contentDocument && f.contentDocument.readyState === 'complete'
                                && f.contentDocument.querySelector('[data-lesson-root]'));
                        }""",
                        timeout=10000,
                    )
                    frame = ps.page.frame_locator("#lesson-embed-frame")
                    # [data-hide-in-embed] elements must be hidden in embed mode
                    hidden_ok = ps.page.evaluate(
                        """() => {
                            const doc = document.getElementById('lesson-embed-frame').contentDocument;
                            const els = Array.from(doc.querySelectorAll('[data-hide-in-embed]'));
                            return els.length > 0 && els.every(el => el.hidden || getComputedStyle(el).display === 'none');
                        }"""
                    )
                    self.assertTrue(hidden_ok, "Expected [data-hide-in-embed] hidden inside ?embed=true iframe")
                    frame.locator(sel_phase_btn(5)).first.click()
                    ps.page.wait_for_timeout(100)
                    self.assertTrue(frame.locator(DOM_SELECTORS["lesson"]["reflection_form"]).first.is_visible())
                    ps.assert_no_runtime_errors()

        # 2. iPad portrait (768x1024, touch): zero overflow, >=44px targets, zero hover-only clues
        with open_page(
            browser,
            server.url(LESSON_PATHS[(2, 1)]),
            viewport=VIEWPORT_IPAD,
            has_touch=True,
        ) as ps:
            for ph in PHASES:
                _activate_lesson_phase(ps.page, ph)
                assert_no_horizontal_overflow(ps.page)
                assert_min_touch_targets(ps.page, min_px=44)
                assert_no_hover_only_clues(ps.page)
            ps.assert_no_runtime_errors()

        # 3. docent.html under localStorage fault: all 20 lesson embeds valid + print plan + README hygiene
        with _managed_shared_context(browser, init_scripts=[_PRINT_STUB_INIT_JS]) as ctx:
            with open_page(
                ctx, server.url("docent.html"), stub_storage_error="getter", viewport=VIEWPORT_DESKTOP
            ) as ps:
                page = ps.page
                _select_control_value(page, "data-embed-target", "lesson")
                for lvl in LEVELS:
                    _select_control_value(page, "data-embed-level", str(lvl))
                    for wk in WEEKS:
                        _select_control_value(page, "data-embed-week", str(wk))
                        snip = _read_embed_code_text(page)
                        self.assertIn(f"/lessons/n{lvl}-w{wk}-les.html?embed=true", snip)
                        self.assertTrue(
                            check_canvas_html_allowlist(snip, f"embed_n{lvl}_w{wk}", allow_document_head=False).ok
                        )
                page.locator(DOM_SELECTORS["docent"]["print_lesson_plan"]).first.click()
                page.wait_for_timeout(80)
                self.assertGreaterEqual(page.evaluate("() => window.__e2ePrintCalls"), 1)
                ps.assert_no_runtime_errors()

        readme_txt = (root / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("{{", readme_txt, "README.md must not contain {{ template syntax")
        self.assertNotRegex(readme_txt, re.compile(r"\b(TODO|FIXME|TBD)\b"))


# =============================================================================
# TIER 3 — CROSS-FEATURE PAIRWISE INTERACTIONS (4 SEAMS)
# =============================================================================


class TestR4Tier3Pairwise(_R4BrowserMixin):
    """Tier 3 Round 4 cross-feature seams (Portal ↔ Lesson ↔ Game ↔ Docent ↔ IMSCC)."""

    @e2e_meta(tier=3, area="A1", features=("F13", "F23", "F24", "F03", "F04"))
    def test_r4_t3_a1_portal_lesson_game_safestorage_progress_sync(self) -> None:
        _, server, browser = self._ensure_browser()
        with _managed_shared_context(browser, viewport=VIEWPORT_DESKTOP) as ctx:
            # 1. Portal (record N1 baseline & launch Niveau 2 Week 1 Complete Lesson)
            with open_page(ctx, server.url("index.html"), viewport=VIEWPORT_DESKTOP) as ps:
                ps.page.locator(sel_level(1)).first.click()
                ps.page.wait_for_timeout(80)
                n1_badge_before = ps.page.locator(sel_lesson_progress(1)).first.inner_text().strip()
                ps.page.locator(sel_level(2)).first.click()
                ps.page.wait_for_timeout(80)
                badge_before = ps.page.locator(sel_lesson_progress(1)).first.inner_text().strip()
                lesson_href = ps.page.locator(sel_launch_lesson(2, 1)).first.get_attribute("href")
                self.assertEqual(lesson_href, LESSON_PATHS[(2, 1)])
                ps.assert_no_runtime_errors()

            # 2. Complete phases in Lesson N2 W1 -> launch Game N2 W1
            with open_page(ctx, server.url(LESSON_PATHS[(2, 1)]), viewport=VIEWPORT_DESKTOP) as ps:
                _activate_lesson_phase(ps.page, 1)
                ps.page.locator(DOM_SELECTORS["lesson"]["opener_option"]).first.click()
                _activate_lesson_phase(ps.page, 3)
                ps.page.locator(f"{DOM_SELECTORS['lesson']['checklist_root']} input[type='checkbox']").first.check()
                _fill_and_save_reflection(ps.page)
                _activate_lesson_phase(ps.page, 4)
                game_href = ps.page.locator(sel_lesson_launch_game(2, 1)).first.get_attribute("href")
                self.assertEqual(game_href, f"../{GAME_PATHS[(2, 1)]}")
                ps.assert_no_runtime_errors()

            # 3. Complete Praktijkgame N2 W1 (>=80% via contracted Certificate.show)
            with open_page(ctx, server.url(GAME_PATHS[(2, 1)]), viewport=VIEWPORT_DESKTOP) as ps:
                cert = probe_certificate_contract(
                    ps.page, level=2, week=1, score=92, student_name="Sanne de Vries"
                )
                expected_code = generate_verify_code(2, 1, 92, "Sanne de Vries")
                self.assertEqual(cert["code"], expected_code)
                ps.assert_no_runtime_errors()

            # 4. Sync back to Lesson Fase 4 live score/code card
            with open_page(ctx, server.url(LESSON_PATHS[(2, 1)]), viewport=VIEWPORT_DESKTOP) as ps:
                _activate_lesson_phase(ps.page, 4)
                fase4_text = ps.page.locator(sel_phase_panel(4)).first.inner_text()
                self.assertTrue(
                    "92" in fase4_text or expected_code in fase4_text,
                    f"Lesson Fase 4 did not reflect completed game score/code: {fase4_text!r}",
                )
                ps.assert_no_runtime_errors()

            # 5. Sync back to Portal N2 badge & verify strict level isolation (N1 untouched!)
            with open_page(ctx, server.url("index.html"), viewport=VIEWPORT_DESKTOP) as ps:
                ps.page.locator(sel_level(2)).first.click()
                ps.page.wait_for_timeout(80)
                badge_after = ps.page.locator(sel_lesson_progress(1)).first.inner_text().strip()
                self.assertNotEqual(
                    badge_before,
                    badge_after,
                    f"Portal N2 W1 lesson progress badge did not update: {badge_after!r}",
                )
                ps.page.locator(sel_level(1)).first.click()
                ps.page.wait_for_timeout(80)
                n1_badge = ps.page.locator(sel_lesson_progress(1)).first.inner_text().strip()
                self.assertEqual(
                    n1_badge,
                    n1_badge_before,
                    f"N2 activity leaked into N1 W1 lesson progress badge: {n1_badge_before!r} -> {n1_badge!r}",
                )
                self.assertNotIn("92%", n1_badge)
                self.assertNotIn(expected_code, n1_badge)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=3, area="A5", features=("F19", "F23", "F04", "F03"))
    def test_r4_t3_a5_lesson_fase5_reflection_and_game_code_copy_flow(self) -> None:
        _, server, browser = self._ensure_browser()
        with _managed_shared_context(
            browser, viewport=VIEWPORT_DESKTOP, init_scripts=[_CLIPBOARD_STUB_INIT_JS]
        ) as ctx:
            # Earn genuine game completion code first
            with open_page(ctx, server.url(GAME_PATHS[(2, 1)]), viewport=VIEWPORT_DESKTOP) as ps:
                cert = probe_certificate_contract(
                    ps.page, level=2, week=1, score=88, student_name="Daan Bakker"
                )
                expected_code = generate_verify_code(2, 1, 88, "Daan Bakker")
                self.assertEqual(cert["code"], expected_code)
                ps.assert_no_runtime_errors()

            # Complete Fase 5 reflection & trigger 1-click "Kopieer reflectie + code voor Canvas"
            priv = "Thuis check ik het domein voor ik klik."
            stage = "Op stage meld ik verdachte mails direct."
            with open_page(ctx, server.url(LESSON_PATHS[(2, 1)]), viewport=VIEWPORT_DESKTOP) as ps:
                _fill_and_save_reflection(ps.page, private_text=priv, stage_text=stage)
                ps.page.locator(DOM_SELECTORS["lesson"]["reflection_copy"]).first.click()
                ps.page.wait_for_timeout(100)
                copied_list = ps.page.evaluate("() => window.__e2eCopiedTexts || []")
                self.assertTrue(copied_list, "Expected clipboard write on [data-reflection-copy]")
                copied = copied_list[-1]
                self.assertIn(expected_code, copied, f"Copied Canvas text missing game code {expected_code}")
                self.assertTrue(
                    priv in copied or stage in copied,
                    f"Copied Canvas text missing student reflection: {copied!r}",
                )

                # Reload preserves saved reflection
                ps.page.reload(wait_until="load")
                _activate_lesson_phase(ps.page, 5)
                panel5_vals = ps.page.evaluate(
                    """(sel) => Array.from(document.querySelectorAll(`${sel} textarea, ${sel} input`))
                        .map(el => el.value || '').join(' ')""",
                    DOM_SELECTORS["lesson"]["reflection_form"],
                )
                self.assertTrue(priv in panel5_vals or stage in panel5_vals)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=3, area="A8", features=("F14", "F24", "F25", "F21", "F22"))
    def test_r4_t3_a8_docent_lesson_embed_imscc_wiki_parity_and_live_iframe(self) -> None:
        root, server, browser = self._ensure_browser()

        # 1. Obtain lesson embed snippet from docent.html for N2 W1
        with open_page(browser, server.url("docent.html"), viewport=VIEWPORT_DESKTOP) as ps:
            _select_control_value(ps.page, "data-embed-level", "2")
            _select_control_value(ps.page, "data-embed-week", "1")
            _select_control_value(ps.page, "data-embed-target", "lesson")
            snippet = _read_embed_code_text(ps.page)
            ps.assert_no_runtime_errors()

        chk = check_canvas_html_allowlist(snippet, "docent_lesson_embed", allow_document_head=False)
        self.assertTrue(chk.ok, f"Docent lesson embed snippet failed allowlist: {chk.issues}")
        embed_src = _extract_iframe_src_from_snippet(snippet)
        embed_parts = urllib.parse.urlsplit(embed_src)
        self.assertTrue(embed_parts.path.endswith("/lessons/n2-w1-les.html"))
        self.assertIn("embed=true", embed_parts.query)

        # 2. Verify exact URL path/query parity with niveau-2.imscc 3d-video wiki iframe
        rep = inspect_imscc(root / IMSCC_FILES[2])
        self.assertTrue(rep.ok, rep.format_errors())
        wiki_n2_w1 = [
            isrc for doc, isrc in rep.wiki_iframe_srcs if doc == "wiki_content/n2-week-1-3d-video.html"
        ]
        self.assertEqual(len(wiki_n2_w1), 1)
        imscc_parts = urllib.parse.urlsplit(wiki_n2_w1[0])
        self.assertEqual(embed_parts.path, imscc_parts.path)
        self.assertEqual(embed_parts.query, imscc_parts.query)

        # 3. Live-mount rewritten iframe on local StaticSiteServer and verify 3D + Video inside iframe
        local_src = server.url(LESSON_PATHS[(2, 1)], {"embed": "true"})
        with open_page(browser, server.url("games/"), viewport=VIEWPORT_DESKTOP) as ps:
            ps.page.evaluate(
                """(src) => {
                    const f = document.createElement('iframe');
                    f.id = 'r4-embed-check';
                    f.src = src;
                    f.width = '1150';
                    f.height = '820';
                    document.body.appendChild(f);
                }""",
                local_src,
            )
            ps.page.wait_for_function(
                """() => {
                    const f = document.getElementById('r4-embed-check');
                    return Boolean(f && f.contentDocument && f.contentDocument.readyState === 'complete'
                        && f.contentDocument.querySelector('[data-lesson-root]'));
                }""",
                timeout=10000,
            )
            target_frame = next(
                (fr for fr in ps.page.frames if "n2-w1-les.html" in (fr.url or "")), None
            )
            self.assertIsNotNone(target_frame)
            _activate_lesson_phase(target_frame, 2)
            p3d = probe_3d_stage(target_frame, test_drag=False, test_keyboard=False, test_zoom=False)
            self.assertTrue(p3d["found"] and p3d["distinct_colors"] >= 3 and p3d["hotspot_count"] == 5)
            vs = probe_video_studio(target_frame, exercise_controls=False)
            self.assertTrue(vs["found"] and vs["distinct_colors"] >= 3)
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=3, area="A9", features=("F22", "F23", "F25", "F02"))
    def test_r4_t3_a9_imscc_bundled_lesson_sha256_file_offline_and_media_206_playback(self) -> None:
        root, _, browser = self._ensure_browser()
        arc = root / IMSCC_FILES[3]
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            with zipfile.ZipFile(arc, "r") as zf:
                lesson_bytes = zf.read("web_resources/lessons/n3-w4-les.html")
                mp4_bytes = zf.read("web_resources/media/w4-uitleg.mp4")
                webm_bytes = zf.read("web_resources/media/w4-uitleg.webm")
                vtt_bytes = zf.read("web_resources/media/w4-uitleg.vtt")
                wiki_html = zf.read("wiki_content/n3-week-4-3d-video.html").decode("utf-8")

            # 1. Exact SHA-256 parity with disk deliverables
            self.assertEqual(_sha256_bytes(lesson_bytes), _sha256_file(root / LESSON_PATHS[(3, 4)]))
            self.assertEqual(_sha256_bytes(mp4_bytes), _sha256_file(root / MEDIA_VIDEO_PATHS[4]["mp4"]))
            self.assertEqual(_sha256_bytes(webm_bytes), _sha256_file(root / MEDIA_VIDEO_PATHS[4]["webm"]))
            self.assertEqual(_sha256_bytes(vtt_bytes), _sha256_file(root / MEDIA_VIDEO_PATHS[4]["vtt"]))

            extracted_lesson = tmp / "n3-w4-les.html"
            extracted_lesson.write_bytes(lesson_bytes)
            assert_zero_westpoort(extracted_lesson)

            # 2. Standalone file:// offline playback of extracted bundled lesson (3D + Video Studio)
            with open_page(
                browser,
                extracted_lesson.resolve().as_uri(),
                block_external=True,
                allow_file_scheme=True,
                viewport=VIEWPORT_DESKTOP,
            ) as ps:
                _activate_lesson_phase(ps.page, 2)
                p3d = probe_3d_stage(ps.page, test_drag=True, test_keyboard=False, test_zoom=False)
                self.assertTrue(p3d["found"] and p3d["distinct_colors"] >= 3 and p3d["drag_changed_pixels"])
                vs = probe_video_studio(ps.page)
                self.assertTrue(vs["found"] and vs["distinct_colors"] >= 3 and vs["scene_next_changed_captions"])
                ps.assert_no_runtime_errors()

            # 3. Extracted bundled media plays cleanly over StaticSiteServer with HTTP 206 + VTT cues
            (tmp / "media").mkdir()
            (tmp / "media" / "w4-uitleg.mp4").write_bytes(mp4_bytes)
            (tmp / "media" / "w4-uitleg.webm").write_bytes(webm_bytes)
            (tmp / "media" / "w4-uitleg.vtt").write_bytes(vtt_bytes)
            rewritten_wiki = wiki_html.replace("$IMS-CC-FILEBASE$/media/", "/media/")
            # Strip remote github.io iframe so offline guard stays 100% strict while testing bundled <video>
            rewritten_wiki = re.sub(r"<iframe\b[^>]*>.*?</iframe>", "", rewritten_wiki, flags=re.IGNORECASE | re.DOTALL)
            (tmp / "wiki_video.html").write_text(rewritten_wiki, encoding="utf-8")

            with StaticSiteServer(tmp) as msrv:
                with open_page(browser, msrv.url("wiki_video.html"), viewport=VIEWPORT_DESKTOP) as ps:
                    pv = probe_video_playback(ps.page, "video", server=msrv)
                    self.assertTrue(pv["found"])
                    self.assertIsNone(pv["media_error_code"])
                    self.assertGreaterEqual(pv["ready_state"], 2)
                    self.assertGreater(pv["duration"], 0.5)
                    self.assertTrue(pv["frame_non_blank"])
                    self.assertTrue(pv["played"])
                    self.assertTrue(pv["seeked"])
                    self.assertGreaterEqual(pv["cue_count"], 1)
                    self.assertTrue(pv["server_206_observed"])
                    ps.assert_no_runtime_errors()


# =============================================================================
# TIER 4 — REAL-WORLD END-TO-END MBO SCENARIOS (4 WORKLOADS)
# =============================================================================


class TestR4Tier4Scenarios(_R4BrowserMixin):
    """Tier 4 Round 4 full real-world MBO student, iPad, teacher & Canvas workloads."""

    @e2e_meta(tier=4, area="A6", features=("F02", "F12", "F19", "F20", "F21", "F22", "F23", "F24"))
    def test_r4_t4_s1_n1_entree_chromebook_full_5_phase_lesson_walkthrough(self) -> None:
        root, server, browser = self._ensure_browser()
        with _managed_shared_context(
            browser,
            viewport=VIEWPORT_DESKTOP,
            init_scripts=[_PRINT_STUB_INIT_JS, _CLIPBOARD_STUB_INIT_JS],
        ) as ctx:
            # Step 1: Student opens portal, selects Niveau 1 Entree, launches Week 1 Complete Lesson
            with open_page(ctx, server.url("index.html"), viewport=VIEWPORT_DESKTOP) as ps:
                ps.page.locator(sel_level(1)).first.click()
                ps.page.wait_for_timeout(80)
                badge_initial = ps.page.locator(sel_lesson_progress(1)).first.inner_text().strip()
                self.assertTrue(ps.page.locator(sel_launch_lesson(1, 1)).first.is_visible())
                ps.assert_no_runtime_errors()

            # Step 2: Walk through Fase 1 -> Fase 2 (3D + Video Studio) -> Fase 3 (Casus + Checklist + Print)
            with open_page(ctx, server.url(LESSON_PATHS[(1, 1)]), viewport=VIEWPORT_DESKTOP) as ps:
                page = ps.page
                assert_zero_westpoort(page, "n1-w1-les")
                _activate_lesson_phase(page, 1)
                page.locator(DOM_SELECTORS["lesson"]["opener_option"]).first.click()
                page.wait_for_timeout(80)

                _activate_lesson_phase(page, 2)
                p3d = probe_3d_stage(page, test_drag=True, test_keyboard=True, test_hotspots=True, test_steps=True)
                self.assertTrue(p3d["found"] and p3d["distinct_colors"] >= 3 and p3d["drag_changed_pixels"])
                vs = probe_video_studio(page)
                self.assertTrue(vs["found"] and vs["distinct_colors"] >= 3 and vs["scene_next_changed_captions"])
                self.assertIn(vs["voice_source"], _allowed_voice_sources_for_video(root, 1, 1))

                _activate_lesson_phase(page, 3)
                page.locator(f"{DOM_SELECTORS['lesson']['checklist_root']} input[type='checkbox']").first.check()
                page.locator(DOM_SELECTORS["lesson"]["print_naslagkaart"]).first.click()
                page.wait_for_timeout(80)
                self.assertGreaterEqual(page.evaluate("() => window.__e2ePrintCalls"), 1)
                ps.assert_no_runtime_errors()

            # Step 3: Fase 4 Praktijkgame bridge -> earn >=80% cert + completion code
            with open_page(ctx, server.url(GAME_PATHS[(1, 1)]), viewport=VIEWPORT_DESKTOP) as ps:
                cert = probe_certificate_contract(
                    ps.page, level=1, week=1, score=85, student_name="Fatima El-Amrani"
                )
                code = generate_verify_code(1, 1, 85, "Fatima El-Amrani")
                self.assertEqual(cert["code"], code)
                ps.assert_no_runtime_errors()

            # Step 4: Fase 5 Reflection save + Canvas copy
            with open_page(ctx, server.url(LESSON_PATHS[(1, 1)]), viewport=VIEWPORT_DESKTOP) as ps:
                _fill_and_save_reflection(
                    ps.page,
                    private_text="Ik check elke sms eerst.",
                    stage_text="Ik vraag mijn stagebegeleider om hulp.",
                )
                ps.page.locator(DOM_SELECTORS["lesson"]["reflection_copy"]).first.click()
                ps.page.wait_for_timeout(100)
                page_copied = ps.page.evaluate("() => window.__e2eCopiedTexts || []")
                self.assertTrue(page_copied and code in page_copied[-1])
                ps.assert_no_runtime_errors()

            # Step 5: Back to Portal -> confirm badge updated & Paspoort persists across reload
            with open_page(ctx, server.url("index.html"), viewport=VIEWPORT_DESKTOP) as ps:
                ps.page.locator(sel_level(1)).first.click()
                ps.page.wait_for_timeout(80)
                badge_final = ps.page.locator(sel_lesson_progress(1)).first.inner_text().strip()
                self.assertNotEqual(badge_initial, badge_final)
                ps.page.locator(sel_tab("paspoort")).first.click()
                ps.page.wait_for_timeout(100)
                paspoort_text = ps.page.locator("main").first.inner_text()
                self.assertTrue("85" in paspoort_text or code in paspoort_text)
                ps.assert_no_runtime_errors()

    @e2e_meta(tier=4, area="A7", features=("F02", "F12", "F19", "F21", "F22", "F23"))
    def test_r4_t4_s2_n4_middenkader_ipad_touch_3d_soc_case_reflection(self) -> None:
        _, server, browser = self._ensure_browser()

        # 1. N4 Middenkader iPad portrait (768x1024, touch) with WebGL + SOC casus + reflection
        with _managed_shared_context(browser, viewport=VIEWPORT_IPAD, has_touch=True) as ctx:
            with open_page(ctx, server.url(LESSON_PATHS[(4, 4)]), viewport=VIEWPORT_IPAD) as ps:
                page = ps.page
                assert_zero_westpoort(page, "n4-w4-les")
                assert_no_horizontal_overflow(page)
                assert_min_touch_targets(page, min_px=44)
                assert_no_hover_only_clues(page)

                _activate_lesson_phase(page, 2)
                assert_no_horizontal_overflow(page)
                p3d = probe_3d_stage(page, test_drag=True, test_keyboard=True, test_hotspots=True, test_steps=True)
                self.assertTrue(p3d["found"] and p3d["distinct_colors"] >= 3)
                self.assertEqual(p3d["hotspot_count"], 5)
                self.assertTrue(p3d["hotspots_min_44px"])
                self.assertTrue(p3d["hotspots_in_bounds"])
                self.assertTrue(p3d["keyboard_changed_state"])
                vs = probe_video_studio(page)
                self.assertTrue(vs["found"] and vs["distinct_colors"] >= 3)

                _activate_lesson_phase(page, 3)
                assert_no_horizontal_overflow(page)
                case_txt = page.locator(DOM_SELECTORS["lesson"]["case_dossier"]).first.inner_text()
                self.assertRegex(
                    case_txt,
                    re.compile(r"(ransomware|isolatie|netwerk|segmentatie|back-?up|72\s*uur|tu|mediamarkt|notpetya|wannacry)", re.IGNORECASE),
                )
                page.locator(f"{DOM_SELECTORS['lesson']['checklist_root']} input[type='checkbox']").first.check()

                _fill_and_save_reflection(
                    page,
                    private_text="Ik houd offline 3-2-1 back-ups bij.",
                    stage_text="Bij ransomware-signalen isoleer ik het segment en meld binnen 72 uur.",
                )
                assert_no_horizontal_overflow(page)
                assert_min_touch_targets(page, min_px=44)
                ps.assert_no_runtime_errors()

        # 2. Verify Canvas2D fallback on iPad touch device with WebGL disabled
        with open_page(
            browser,
            server.url(LESSON_PATHS[(4, 4)]),
            viewport=VIEWPORT_IPAD,
            has_touch=True,
            stub_webgl_unavailable=True,
        ) as ps:
            _activate_lesson_phase(ps.page, 2)
            p2d = probe_3d_stage(ps.page, test_drag=True, test_keyboard=True, test_hotspots=True, test_steps=True)
            self.assertEqual(p2d["renderer"], "canvas2d")
            self.assertTrue(p2d["context_matches_renderer"])
            self.assertGreaterEqual(p2d["distinct_colors"], 3)
            self.assertTrue(p2d["hotspots_min_44px"] and p2d["hotspots_in_bounds"])
            assert_no_horizontal_overflow(ps.page)
            ps.assert_no_runtime_errors()

    @e2e_meta(tier=4, area="A8", features=("F02", "F14", "F19", "F20", "F24"))
    def test_r4_t4_s3_teacher_classroom_prep_lesplannen_elevenlabs_and_dual_embed(self) -> None:
        root, server, browser = self._ensure_browser()
        with _managed_shared_context(
            browser, viewport=VIEWPORT_DESKTOP, init_scripts=[_PRINT_STUB_INIT_JS]
        ) as ctx:
            with open_page(ctx, server.url("docent.html"), viewport=VIEWPORT_DESKTOP) as ps:
                page = ps.page
                ds = DOM_SELECTORS["docent"]
                assert_zero_westpoort(page, "docent.html")

                # 1. Inspect & filter Docentenlesplannen + Casus-antwoordsleutel + print
                _select_control_value(page, "data-plan-level", "3")
                _select_control_value(page, "data-plan-week", "3")
                plan_txt = page.locator(ds["teacher_plan_view"]).first.inner_text()
                self.assertGreater(len(plan_txt.strip()), 80)
                page.locator(ds["print_lesson_plan"]).first.click()
                page.wait_for_timeout(80)
                self.assertGreaterEqual(page.evaluate("() => window.__e2ePrintCalls"), 1)

                # 2. Inspect ElevenLabs docentstem status section
                el_txt = page.locator(ds["elevenlabs_status"]).first.inner_text()
                self.assertGreater(len(el_txt.strip()), 10)

                # 3. Verify Canvas Dual Embed (game default + lesson switch)
                game_snip = _read_embed_code_text(page)
                self.assertIn("/games/", game_snip)
                self.assertTrue(check_canvas_html_allowlist(game_snip, "t4_game_embed").ok)
                _select_control_value(page, "data-embed-level", "3")
                _select_control_value(page, "data-embed-week", "3")
                _select_control_value(page, "data-embed-target", "lesson")
                lesson_snip = _read_embed_code_text(page)
                self.assertIn("/lessons/n3-w3-les.html?embed=true", lesson_snip)
                self.assertTrue(check_canvas_html_allowlist(lesson_snip, "t4_lesson_embed").ok)

                # 4. Verify Verificatiecode-Checker still works end-to-end
                code = generate_verify_code(3, 3, 95, "René van 't Hof")
                page.locator(ds["verify_code_input"]).first.fill(code)
                page.locator(ds["verify_name_input"]).first.fill("René van 't Hof")
                page.locator(ds["verify_submit"]).first.click()
                page.wait_for_timeout(80)
                vres = page.locator(ds["verify_result"]).first.inner_text().lower()
                self.assertRegex(vres, r"(geldig|juist|geverifieerd|akkoord|95)")
                ps.assert_no_runtime_errors()

        # 5. Teacher runs ElevenLabs CLI dry-run offline
        clean_env = {k: v for k, v in os.environ.items() if "ELEVENLABS" not in k.upper()}
        cli = _run_py_script(
            root, "scripts/generate_elevenlabs_audio.py", ["--dry-run"], env=clean_env, isolated=True
        )
        self.assertEqual(cli.returncode, 0, f"CLI dry-run failed:\n{cli.stdout}\n{cli.stderr}")

    @e2e_meta(tier=4, area="A9", features=("F02", "F15", "F16", "F22", "F23", "F25"))
    def test_r4_t4_s4_canvas_lms_complete_import_package_e2e_verification(self) -> None:
        root = get_project_root()

        # 1. Rebuild all 5 Canvas packages cleanly with custom institutional base URL
        custom_base = "https://elo.rocva-mbo-e2e.example/cyber"
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            bproc = _run_py_script(
                root,
                "scripts/build_imscc.py",
                ["--base-url", custom_base, "--out-dir", str(out_dir)],
            )
            self.assertEqual(bproc.returncode, 0, f"build_imscc.py failed:\n{bproc.stdout}\n{bproc.stderr}")

            vproc = run_validate_imscc_cli(out_dir, root=root)
            self.assertEqual(vproc.returncode, 0, f"validate_imscc.py failed:\n{vproc.stdout}\n{vproc.stderr}")

            # 2. Audit master + 4 per-level rebuilt archives
            for idx, rel in enumerate(IMSCC_FILES):
                lvl = None if idx == 0 else idx
                arc = out_dir / Path(rel).name
                self.assertTrue(arc.is_file(), f"Missing rebuilt archive {arc.name}")
                assert_zero_westpoort(arc, arc.name)
                rep = inspect_imscc(
                    arc,
                    expected_games=expected_imscc_games(lvl),
                    expected_lessons=expected_imscc_lessons(lvl),
                    expected_media=expected_imscc_media(None),
                )
                self.assertTrue(rep.ok, f"{arc.name} failed:\n{rep.format_errors()}")
                self.assertEqual(len(rep.modules), 6)
                self.assertEqual(len(rep.wiki_pages), 45 if lvl is None else 15)
                self.assertEqual(len(rep.assignments), 20 if lvl is None else 5)
                self.assertEqual(len(rep.bundled_games), 20 if lvl is None else 5)
                self.assertEqual(len(rep.bundled_lessons), 20 if lvl is None else 5)
                self.assertEqual(len(rep.bundled_media), 15)
                self.assertEqual(len(rep.wiki_iframe_srcs), 20 if lvl is None else 5)
                for _doc, isrc in rep.all_iframe_srcs:
                    self.assertTrue(isrc.startswith(custom_base + "/"))

        # 3. Validate live repo canvas-export/ packages & README-CANVAS.md
        live_cli = run_validate_imscc_cli(root / "canvas-export", root=root)
        self.assertEqual(live_cli.returncode, 0, f"Live validate_imscc.py failed:\n{live_cli.stdout}\n{live_cli.stderr}")
        for rel in IMSCC_FILES:
            assert_zero_westpoort(root / rel, rel)
        readme_canvas = (root / "canvas-export" / "README-CANVAS.md").read_text(encoding="utf-8")
        assert_zero_westpoort(readme_canvas, "canvas-export/README-CANVAS.md")
        self.assertNotIn("{{", readme_canvas)


if __name__ == "__main__":
    unittest.main()
