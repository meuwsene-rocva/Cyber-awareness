"""
Milestone M1 Comprehensive Unit, Cross-Runtime & Browser Test Suite (F01–F06).

Covers:
  - .gitignore, .nojekyll, tokens.css WCAG 2.1 AA contrast matrix, base.css contracts
  - src/shared/curriculum-data.js (4 levels, 5 weeks, 20 games, 11 themes 0 orphans,
    6 basisregels, 9 red flags, 12 bingo tiles, 8 steps, 13 meldpunten + 6 tools,
    21 verified incidents, 8 stats, frameworks, legalFacts, careGuidelines, deepFreeze)
  - src/shared/svg-scenes.js (22 icons, crest, XML-safe certificate, ID-kaart, 4 scenes,
    smartphone/laptop frames, reduced-motion canvas celebration)
  - src/shared/core.js (11 FNV-1a cross-runtime vectors, SafeStorage, EmbedMode, SoundFX,
    HUD, N1 read-aloud, Certificate, Explanation Drawer)
  - scripts/build_games.py (CLI flags, safe JSON escaping, CDATA-aware --check/--check-only)
  - Playwright Headless Chromium tests across 1366x768, 768x1024, 390x844, ?embed=true,
    real <iframe>, throwing localStorage getter, QuotaExceededError, @media print, and
    prefers-reduced-motion.

Strict Isolation: All mock weeks and compiled test games are created strictly inside
tempfile.TemporaryDirectory(); src/weeks/ and games/ are NEVER touched.
"""

from __future__ import annotations

import base64
import codecs
from functools import partial
import html
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
import xml.etree.ElementTree as ET
import zlib


REPO_ROOT = Path(__file__).resolve().parents[2]
SHARED_DIR = REPO_ROOT / "src" / "shared"
BUILD_SCRIPT = REPO_ROOT / "scripts" / "build_games.py"

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_games  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers: Reference FNV-1a, WCAG 2.1 Contrast, Node runner & Mock Week Builder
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


def relative_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r = int(h[0:2], 16)
    g = int(h[2:4], 16)
    b = int(h[4:6], 16)
    return 0.2126 * _srgb_channel(r) + 0.7152 * _srgb_channel(g) + 0.0722 * _srgb_channel(b)


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = relative_luminance(fg_hex)
    l2 = relative_luminance(bg_hex)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def run_node_json(js_code: str) -> object:
    proc = subprocess.run(
        ["node", "-e", js_code],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def parse_css_custom_properties(css_text: str) -> dict[str, str]:
    props: dict[str, str] = {}
    for m in re.finditer(r"(--[a-z0-9-]+)\s*:\s*(#[0-9A-Fa-f]{6})\b", css_text):
        props[m.group(1)] = m.group(2).upper()
    return props


def read_png_pixel_rgb(png_bytes: bytes, x: int, y: int) -> tuple[int, int, int]:
    """Decode an 8-bit RGB/RGBA PNG using Python stdlib and return (r, g, b) at (x, y)."""
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n", "Invalid PNG signature"
    pos = 8
    width = height = color_type = 0
    idat_chunks: list[bytes] = []
    while pos + 8 <= len(png_bytes):
        length, ctype = struct.unpack(">I4s", png_bytes[pos : pos + 8])
        pos += 8
        chunk_data = png_bytes[pos : pos + length]
        pos += length + 4  # skip CRC
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(">IIBBBBB", chunk_data)
            assert bit_depth == 8 and interlace == 0 and color_type in (2, 6)
        elif ctype == b"IDAT":
            idat_chunks.append(chunk_data)
        elif ctype == b"IEND":
            break
    assert 0 <= x < width and 0 <= y < height, f"Pixel ({x},{y}) out of {width}x{height}"
    bpp = 4 if color_type == 6 else 3
    stride = width * bpp
    raw = zlib.decompress(b"".join(idat_chunks))
    prev = bytearray(stride)
    idx = 0
    for row in range(y + 1):
        ftype = raw[idx]
        idx += 1
        cur = bytearray(raw[idx : idx + stride])
        idx += stride
        if ftype == 1:  # Sub
            for i in range(bpp, stride):
                cur[i] = (cur[i] + cur[i - bpp]) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                cur[i] = (cur[i] + prev[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                cur[i] = (cur[i] + ((a + b) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                cur[i] = (cur[i] + pr) & 0xFF
        prev = cur
    off = x * bpp
    return (prev[off], prev[off + 1], prev[off + 2])


def create_mock_week(
    src_root: Path,
    week_num: int,
    slug: str | None = None,
    extra_adversarial_text: str = "",
) -> Path:
    week_slug = slug or build_games.CANONICAL_SLUGS[week_num]
    wdir = src_root / "weeks" / f"w{week_num}"
    wdir.mkdir(parents=True, exist_ok=True)

    levels: dict[str, dict] = {}
    for lvl in (1, 2, 3, 4):
        levels[str(lvl)] = {
            "level": lvl,
            "levelName": f"MBO Niveau {lvl}",
            "taalniveau": "1F" if lvl == 1 else ("2F" if lvl in (2, 3) else "3F"),
            "gameTitle": f"Praktijkgame Week {week_num} Niveau {lvl}",
            "subtitle": (
                f"Oefenopdracht week {week_num} voor niveau {lvl}. {extra_adversarial_text} (einde)"
                if extra_adversarial_text
                else f"Oefenopdracht week {week_num} voor niveau {lvl}."
            ),
            "introHtml": "<p>Controleer elk signaal zorgvuldig voordat je klikt.</p>",
            "leerdoelen": [
                "Herkennen: verdachte signalen zien",
                "Voorkomen: veilig handelen zonder klikken",
                "Handelen: juiste meldpunt kiezen",
            ],
            "frameworks": {
                "mboRaad": "4.1/4.2 Niveau A",
                "digComp": ["CS4.2.03"],
                "sbb": "K0022",
                "burgerschap": "Economisch & Sociaal",
            },
            "incidentIds": ["belastingdienst-phishing", "um-2019"],
            "passThreshold": 80,
            "scaffolding": {
                "hintsEnabled": lvl <= 2,
                "readAloud": lvl == 1,
                "maxHints": 99 if lvl == 1 else 2,
            },
            "tasks": [
                {
                    "id": f"w{week_num}-n{lvl}-t1",
                    "prompt": "Inspecteer de verdachte link https://belastingdienst-teruggave.example/inloggen",
                    "action": "melden",
                    "note": extra_adversarial_text,
                }
            ],
        }

    manifest = {
        "week": week_num,
        "slug": week_slug,
        "title": f"Week {week_num}: Praktijkmodule",
        "shortTitle": f"Week {week_num}",
        "themeRule": "Eerst checken, dan klikken.",
        "levels": levels,
    }
    (wdir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (wdir / "style.css").write_text(
        ".mock-stage-box { padding: 16px; background: var(--roc-surface); border: 1px solid var(--roc-border); border-radius: 12px; }\n",
        encoding="utf-8",
    )
    (wdir / "engine.js").write_text(
        """(function () {
  window.initWeekGame = function (cfg, core) {
    window.__MOCK_INIT_COUNT = (window.__MOCK_INIT_COUNT || 0) + 1;
    window.__MOCK_RESET_COUNT = 0;
    var root = document.querySelector('[data-game-root]');
    var certPanel = document.querySelector('[data-certificate-panel]');
    var hudHost = document.querySelector('[data-game-hud]');

    // Re-mount HUD intentionally to prove idempotent listener cleanup
    core.HUD.mount(hudHost, {
      level: cfg.level,
      week: cfg.week,
      totalTasks: cfg.tasks.length,
      passThreshold: cfg.passThreshold || 80,
      readAloud: Boolean(cfg.scaffolding && cfg.scaffolding.readAloud),
      onReset: function () {
        window.__MOCK_RESET_COUNT += 1;
      }
    });

    if (!root) return;
    var sceneSvg = core.SVGScenes
      ? core.SVGScenes.buildWorkplaceFrameSVG({
          scene: 'desk',
          hotspots: [{ id: 'usb', x: 140, y: 340, label: 'Gevonden USB-stick', status: 'risk' }]
        })
      : '';

    root.innerHTML =
      '<div class="scene-workspace">' +
      '  <div class="scene-stage"><div class="scene-frame">' + sceneSvg + '</div></div>' +
      '  <div class="scene-panel"><div class="panel-card">' +
      '    <h2>Simulatie-acties</h2>' +
      '    <p>Test interactieve acties voor MBO Niveau ' + cfg.level + '.</p>' +
      '    <div class="btn-group">' +
      '      <button type="button" class="btn btn-primary" data-mock-action="pass">Simuleer 88% behaald</button>' +
      '      <button type="button" class="btn btn-secondary" data-mock-action="fail">Simuleer 79% gezakt</button>' +
      '    </div>' +
      '  </div></div>' +
      '</div>';

    root.querySelector('[data-mock-action="pass"]').addEventListener('click', function () {
      core.HUD.setProgress(1, 1);
      core.HUD.setScore(88);
      core.HUD.setFeedback('success', 'Uitstekend!', 'Je herkende de phishinglink.', 'Regel 1: Eerst checken, dan klikken.');
      core.Certificate.show(certPanel, {
        level: cfg.level,
        week: cfg.week,
        gameTitle: cfg.gameTitle,
        weekTitle: cfg.weekTitle,
        score: 88,
        passThreshold: 80,
        onRetry: function () {
          window.__MOCK_RETRY_CALLED = true;
        }
      });
    });

    root.querySelector('[data-mock-action="fail"]').addEventListener('click', function () {
      core.HUD.setProgress(1, 1);
      core.HUD.setScore(79);
      core.HUD.incrementErrors();
      core.HUD.setFeedback('error', 'Let op!', 'Net onder de 80%-grens.');
      core.Certificate.show(certPanel, {
        level: cfg.level,
        week: cfg.week,
        gameTitle: cfg.gameTitle,
        weekTitle: cfg.weekTitle,
        score: 79,
        passThreshold: 80,
        onRetry: function () {
          window.__MOCK_RETRY_CALLED = true;
        }
      });
    });
  };
})();
""",
        encoding="utf-8",
    )
    return wdir


def prepare_temp_src(tmp_dir: Path) -> Path:
    src_copy = tmp_dir / "src"
    shutil.copytree(SHARED_DIR, src_copy / "shared")
    return src_copy


class _ScriptExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self._in_script = False
        self._id: str | None = None
        self._chunks: list[str] = []
        self.scripts: list[tuple[str | None, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "script":
            self._in_script = True
            self._id = dict(attrs).get("id")
            self._chunks = []

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self._in_script:
            self._in_script = False
            self.scripts.append((self._id, "".join(self._chunks)))

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self._chunks.append(data)


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


# ---------------------------------------------------------------------------
# 1. Repo Hygiene & Design System (F01, F02)
# ---------------------------------------------------------------------------

class TestM1RepoAndDesignSystem(unittest.TestCase):
    def test_nojekyll_exists_and_is_zero_bytes(self) -> None:
        nojekyll = REPO_ROOT / ".nojekyll"
        self.assertTrue(nojekyll.is_file(), ".nojekyll must exist at repo root")
        self.assertEqual(nojekyll.stat().st_size, 0, ".nojekyll must be exact 0 bytes")

    def test_gitignore_patterns_and_deliverables_preserved(self) -> None:
        gitignore = REPO_ROOT / ".gitignore"
        self.assertTrue(gitignore.is_file(), ".gitignore must exist at repo root")

        must_ignore = [
            ".agents/",
            ".agents/teamwork/ORIGINAL_REQUEST.md",
            "__pycache__/",
            "module.pyc",
            ".pytest_cache/",
            "node_modules/",
            "test-results/",
            "playwright-report/",
            ".DS_Store",
            "scratch.tmp",
            ".vscode/",
            ".idea/",
        ]
        for path_str in must_ignore:
            res = subprocess.run(
                ["git", "check-ignore", "-q", path_str],
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(res.returncode, 0, f".gitignore MUST ignore {path_str}")

        must_not_ignore = [
            "games/n1-w1-phishing.html",
            "canvas-export/cyber-awareness-mbo-alle-niveaus.imscc",
            "portal/portal.js",
            "src/shared/core.js",
            "scripts/build_games.py",
            "tests/unit/test_m1_core.py",
        ]
        for path_str in must_not_ignore:
            res = subprocess.run(
                ["git", "check-ignore", "-q", path_str],
                cwd=str(REPO_ROOT),
            )
            self.assertNotEqual(res.returncode, 0, f".gitignore must NOT ignore deliverable {path_str}")

    def test_shared_files_exist_utf8_zero_cdn_and_js_syntax(self) -> None:
        for fname in ("tokens.css", "base.css", "curriculum-data.js", "svg-scenes.js", "core.js"):
            p = SHARED_DIR / fname
            self.assertTrue(p.is_file(), f"Missing shared asset {fname}")
            text = p.read_text(encoding="utf-8")
            self.assertTrue(len(text) > 100)

        for css_name in ("tokens.css", "base.css"):
            css_text = (SHARED_DIR / css_name).read_text(encoding="utf-8")
            for forbidden in ("@import", "http://", "https://", "fonts.googleapis", "cdn."):
                self.assertNotIn(forbidden, css_text.lower(), f"Forbidden external reference '{forbidden}' in {css_name}")

        proc = subprocess.run(
            [
                "node",
                "--check",
                str(SHARED_DIR / "curriculum-data.js"),
                str(SHARED_DIR / "svg-scenes.js"),
                str(SHARED_DIR / "core.js"),
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"node --check failed: {proc.stderr}")

    def test_tokens_css_mathematical_wcag_21_aa_contrast(self) -> None:
        tokens_text = (SHARED_DIR / "tokens.css").read_text(encoding="utf-8")
        tokens = parse_css_custom_properties(tokens_text)

        required_exact = {
            "--roc-red": "#ED1A3B",
            "--roc-red-dark": "#C8102E",
            "--roc-red-text": "#C8102E",
            "--roc-red-active": "#A60D26",
            "--roc-red-soft": "#FEF1F3",
            "--roc-anthracite": "#1B1918",
            "--roc-ink": "#2B3440",
            "--roc-slate": "#4A5A6B",
            "--roc-muted": "#596775",
            "--roc-bg": "#F4F5F7",
            "--roc-surface": "#FFFFFF",
            "--roc-border": "#DCE2EA",
            "--roc-border-control": "#768394",
            "--color-success": "#15803D",
            "--color-success-accent": "#0D8A52",
            "--color-success-dark": "#116631",
            "--color-warning": "#B45309",
            "--color-danger": "#B91C1C",
            "--color-info": "#1D4ED8",
        }
        for k, expected_hex in required_exact.items():
            self.assertEqual(tokens.get(k), expected_hex, f"Token {k} mismatch")

        # Normal text / solid button fill pairings MUST be >= 4.5:1
        normal_pairs = [
            ("--roc-red-dark", "--roc-surface"),
            ("--roc-red-dark", "--roc-bg"),
            ("--roc-red-dark", "--roc-red-soft"),
            ("--roc-red-dark", "--roc-bg-subtle"),
            ("--roc-on-dark", "--roc-red-dark"),
            ("--roc-on-dark", "--roc-red-active"),
            ("--roc-red-on-dark", "--roc-anthracite"),
            ("--roc-anthracite", "--roc-surface"),
            ("--roc-anthracite", "--roc-bg"),
            ("--roc-ink", "--roc-surface"),
            ("--roc-ink", "--roc-bg"),
            ("--roc-slate", "--roc-surface"),
            ("--roc-slate", "--roc-bg"),
            ("--roc-muted", "--roc-surface"),
            ("--roc-muted", "--roc-bg"),
            ("--roc-on-dark", "--roc-anthracite"),
            ("--roc-on-dark-muted", "--roc-anthracite"),
            ("--color-success", "--roc-surface"),
            ("--color-success", "--roc-bg"),
            ("--color-success", "--color-success-bg"),
            ("--color-success-dark", "--color-success-bg"),
            ("--color-success-dark", "--color-success-tint"),
            ("--roc-on-dark", "--color-success"),
            ("--color-warning", "--roc-surface"),
            ("--color-warning", "--roc-bg"),
            ("--color-warning", "--color-warning-bg"),
            ("--color-warning-dark", "--color-warning-bg"),
            ("--color-warning-dark", "--color-warning-tint"),
            ("--roc-on-dark", "--color-warning"),
            ("--color-danger", "--roc-surface"),
            ("--color-danger", "--roc-bg"),
            ("--color-danger", "--color-danger-bg"),
            ("--color-danger-dark", "--color-danger-bg"),
            ("--color-danger-dark", "--color-danger-tint"),
            ("--roc-on-dark", "--color-danger"),
            ("--color-info", "--roc-surface"),
            ("--color-info", "--roc-bg"),
            ("--color-info", "--color-info-bg"),
            ("--color-info-dark", "--color-info-bg"),
            ("--color-info-dark", "--color-info-tint"),
            ("--roc-on-dark", "--color-info"),
            ("--cert-gold", "--roc-surface"),
            ("--code-green", "--code-bg"),
            ("--code-amber", "--code-bg"),
            ("--code-red", "--code-bg"),
            ("--code-blue", "--code-bg"),
        ]
        for fg_tok, bg_tok in normal_pairs:
            ratio = contrast_ratio(tokens[fg_tok], tokens[bg_tok])
            self.assertGreaterEqual(
                ratio,
                4.5,
                f"WCAG AA normal text FAIL: {fg_tok} ({tokens[fg_tok]}) on {bg_tok} ({tokens[bg_tok]}) = {ratio:.2f}:1",
            )

        # UI accents, focus rings & control boundaries MUST be >= 3.0:1
        ui_pairs = [
            ("--roc-red", "--roc-surface"),
            ("--roc-red", "--roc-bg"),
            ("--roc-red", "--roc-red-soft"),
            ("--roc-red", "--roc-anthracite"),
            ("--roc-border-control", "--roc-surface"),
            ("--roc-border-control", "--roc-bg"),
            ("--roc-border-control", "--roc-bg-subtle"),
            ("--color-success-accent", "--roc-surface"),
            ("--color-success-accent", "--roc-bg"),
        ]
        for fg_tok, bg_tok in ui_pairs:
            ratio = contrast_ratio(tokens[fg_tok], tokens[bg_tok])
            self.assertGreaterEqual(
                ratio,
                3.0,
                f"WCAG AA UI/large FAIL: {fg_tok} ({tokens[fg_tok]}) on {bg_tok} ({tokens[bg_tok]}) = {ratio:.2f}:1",
            )

    def test_base_css_public_contracts(self) -> None:
        base_css = (SHARED_DIR / "base.css").read_text(encoding="utf-8")
        for expected in (
            '[data-embed="true"] [data-hide-in-embed]',
            ":focus-visible",
            "outline: 3px solid var(--roc-red)",
            "outline-offset: 2px",
            'body[data-mbo-level="1"]',
            '[data-game-level="1"]',
            '[data-feedback-kind="danger"]',
            '[data-feedback-kind="error"]',
            "@media (prefers-reduced-motion: reduce)",
            "@media print",
            "@page rocva-cert-landscape",
            "size: A4 landscape",
            "page: rocva-cert-landscape",
            'body[data-standalone-game="true"]',
            ".cert-print-sheet",
        ):
            self.assertIn(expected, base_css, f"Missing expected selector/rule in base.css: {expected}")

        # Ensure NO unscoped @page { rule leaks landscape orientation to M5 Portal printing
        self.assertIsNone(
            re.search(r"@page\s*\{", base_css),
            "base.css must NOT contain an unscoped @page { ... } rule; use named @page rocva-cert-landscape",
        )

        # Ensure .device-phone__appsubtitle does NOT dilute white text contrast with opacity
        subtitle_match = re.search(r"\.device-phone__appsubtitle\s*\{([^}]*)\}", base_css)
        self.assertIsNotNone(subtitle_match)
        self.assertNotIn("opacity", subtitle_match.group(1), ".device-phone__appsubtitle must keep full opacity for >=4.5:1 AA contrast")


# ---------------------------------------------------------------------------
# 2. Curriculum Data & 21 Verified Real-World Incidents (F05)
# ---------------------------------------------------------------------------

class TestM1CurriculumData(unittest.TestCase):
    def test_full_curriculum_integrity_and_helpers(self) -> None:
        result = run_node_json(
            """
            const c = require('./src/shared/curriculum-data.js');
            const out = {
              frozenTop: Object.isFrozen(c),
              frozenIncidents: Object.isFrozen(c.incidents),
              frozenFirstIncident: Object.isFrozen(c.incidents[0]),
              levelKeys: Object.keys(c.levels),
              getLevelsLen: c.getLevels().length,
              weekSlugs: c.weeks.map(w => w.slug),
              gamesCount: c.games.length,
              basisregelsCount: c.basisregels.length,
              redFlagsCount: c.redFlags.length,
              redFlagsAiWarning: c.redFlagsAiWarning,
              bingoCount: c.dtcPhishingBingo.length,
              stepsCount: c.incidentSteps.length,
              stepNums: c.incidentSteps.map(s => s.step),
              meldpuntenCount: c.meldpunten.length,
              toolsCount: c.supportingTools.length,
              incidentsCount: c.incidents.length,
              statsCount: c.stats.length,
              sextortionMsg: c.careGuidelines.sextortion.coreMessage,
              byIds: c.getIncidentsByIds(['belastingdienst-phishing', 'um-2019', 'nonexistent']).map(i => i.id),
              n1w1Path: c.getGameMeta(1, 1).path,
              n4w5Path: c.getGameMeta('N4', 'crisis-examen').path,
              n1GamesCount: c.getGamesForLevel(1).length,
              invalidLevel: c.getLevel(5),
              invalidWeek: c.getWeek(99),
              invalidInc: c.getIncidentsByIds('not-array'),
              fraudePhone: c.getMeldpunt('fraudehelpdesk').phone,
              cmiPhone: c.getMeldpunt('cmi').phone,
              slachtofferPhone: c.getMeldpunt('slachtofferhulp').phone,
              noMoreRansomDomain: c.getMeldpunt('nomoreransom').domain,
              regel1: c.getBasisregel(1).rule,
              regel5: c.getBasisregel('regel-5').number,
              n1ReadAloud: c.getLevel(1).scaffolding.readAloud,
              w1StatsCount: c.getStatsForWeek(1).length,
              w4N4IncidentsCount: c.getIncidentsForWeek(4, 4).length,
              jsonRoundTripIncidents: JSON.parse(JSON.stringify(c)).incidents.length,
              raw: JSON.parse(JSON.stringify(c))
            };
            console.log(JSON.stringify(out));
            """
        )
        assert isinstance(result, dict)
        self.assertTrue(result["frozenTop"])
        self.assertTrue(result["frozenIncidents"])
        self.assertTrue(result["frozenFirstIncident"])
        self.assertEqual(result["levelKeys"], ["1", "2", "3", "4"])
        self.assertEqual(result["getLevelsLen"], 4)
        self.assertEqual(
            result["weekSlugs"],
            ["phishing", "accounts", "fraude-ai", "ransomware-netwerk", "crisis-examen"],
        )
        self.assertEqual(result["gamesCount"], 20)
        self.assertEqual(result["basisregelsCount"], 6)
        self.assertEqual(result["redFlagsCount"], 9)
        self.assertIn("AI", result["redFlagsAiWarning"])
        self.assertEqual(result["bingoCount"], 12)
        self.assertEqual(result["stepsCount"], 8)
        self.assertEqual(result["stepNums"], [1, 2, 3, 4, 5, 6, 7, 8])
        self.assertEqual(result["meldpuntenCount"], 13)
        self.assertEqual(result["toolsCount"], 6)
        self.assertEqual(result["incidentsCount"], 21)
        self.assertEqual(result["statsCount"], 8)
        self.assertIn("Het is niet jouw schuld", result["sextortionMsg"])
        self.assertEqual(result["byIds"], ["belastingdienst-phishing", "um-2019"])
        self.assertEqual(result["n1w1Path"], "games/n1-w1-phishing.html")
        self.assertEqual(result["n4w5Path"], "games/n4-w5-crisis-examen.html")
        self.assertEqual(result["n1GamesCount"], 5)
        self.assertIsNone(result["invalidLevel"])
        self.assertIsNone(result["invalidWeek"])
        self.assertEqual(result["invalidInc"], [])
        self.assertEqual(result["fraudePhone"], "088-786 73 72")
        self.assertEqual(result["cmiPhone"], "088-900 1000")
        self.assertEqual(result["slachtofferPhone"], "0900-0101")
        self.assertEqual(result["noMoreRansomDomain"], "nomoreransom.org")
        self.assertEqual(result["regel1"], "Eerst checken, dan klikken.")
        self.assertEqual(result["regel5"], 5)
        self.assertTrue(result["n1ReadAloud"])
        self.assertGreater(result["w1StatsCount"], 0)
        self.assertGreater(result["w4N4IncidentsCount"], 0)
        self.assertEqual(result["jsonRoundTripIncidents"], 21)

        raw = result["raw"]
        # Zero-orphan check: all 11 Kennisoverzicht themes 4.1..4.11 present across weeks
        mapped_themes = {t for w in raw["weeks"] for t in w["kennisoverzichtThemes"]}
        for idx in range(1, 12):
            self.assertIn(f"4.{idx}", mapped_themes, f"Orphan Kennisoverzicht theme 4.{idx}")

        # Verify all 21 incidents have dual lessons & zero fabricated years on undated PDF cases
        incident_map = {inc["id"]: inc for inc in raw["incidents"]}
        self.assertEqual(len(incident_map), 21)
        for inc in raw["incidents"]:
            self.assertTrue(inc["lessonSimpleNl"].strip())
            self.assertTrue(inc["lessonDetailedNl"].strip())
            self.assertTrue(inc["mechanism"].strip())
            self.assertTrue(inc["impact"].strip())
        for undated_id in ("bol-brabantia-phishing", "crelan-bank-belgie", "belastingdienst-phishing", "dnc-hack-vs"):
            self.assertIsNone(incident_map[undated_id]["year"], f"{undated_id} must not fabricate a year")

        # Referential integrity across weeks, games, steps & careGuidelines
        meldpunt_ids = {m["id"] for m in raw["meldpunten"]} | {t["id"] for t in raw["supportingTools"]}
        rule_ids = {r["id"] for r in raw["basisregels"]}
        rf_ids = {r["id"] for r in raw["redFlags"]}
        stat_ids = {s["id"] for s in raw["stats"]}

        for wk in raw["weeks"]:
            self.assertIn(wk["themeRuleId"], rule_ids)
            for iid in wk["incidentIds"]:
                self.assertIn(iid, incident_map)
            for mid in wk["meldpuntIds"]:
                self.assertIn(mid, meldpunt_ids)
            for tid in wk["supportingToolIds"]:
                self.assertIn(tid, meldpunt_ids)
            for rid in wk["basisregelIds"]:
                self.assertIn(rid, rule_ids)
            for rfid in wk["redFlagIds"]:
                self.assertIn(rfid, rf_ids)
            for sid in wk["statIds"]:
                self.assertIn(sid, stat_ids)

        for game in raw["games"]:
            expected_path = f"games/n{game['level']}-w{game['week']}-{build_games.CANONICAL_SLUGS[game['week']]}.html"
            self.assertEqual(game["path"], expected_path)
            self.assertEqual(game["passThreshold"], 80)
            for iid in game["incidentIds"]:
                self.assertIn(iid, incident_map)

        for step in raw["incidentSteps"]:
            for mid in step["meldpuntIds"]:
                self.assertIn(mid, meldpunt_ids)

        for hid in raw["careGuidelines"]["sextortion"]["helplineIds"]:
            self.assertIn(hid, meldpunt_ids)

    def test_curriculum_bidirectional_symmetry_case_insensitive_dedup_and_n1_sentence_cap(self) -> None:
        res = run_node_json(
            """
            const c = require('./src/shared/curriculum-data.js');
            const dedup = c.getIncidentsByIds([
              'UM-2019',
              ' um-2019 ',
              'BELASTINGDIENST-PHISHING',
              'um-2019',
              'nonexistent'
            ]).map(i => i.id);
            console.log(JSON.stringify({
              dedup,
              raw: JSON.parse(JSON.stringify(c))
            }));
            """
        )
        assert isinstance(res, dict)
        self.assertEqual(res["dedup"], ["um-2019", "belastingdienst-phishing"])

        raw = res["raw"]
        weeks_by_num = {w["week"]: w for w in raw["weeks"]}

        # Bi-directional symmetry across ALL collections declaring .weeks vs weeks[i].*Ids
        symmetry_checks = [
            ("meldpunten", "meldpuntIds"),
            ("supportingTools", "supportingToolIds"),
            ("incidents", "incidentIds"),
            ("basisregels", "basisregelIds"),
            ("redFlags", "redFlagIds"),
            ("stats", "statIds"),
        ]
        for coll_key, week_field in symmetry_checks:
            for item in raw[coll_key]:
                item_id = item["id"]
                declared_weeks = set(item["weeks"])
                referenced_weeks = {
                    wk_num for wk_num, wk_obj in weeks_by_num.items() if item_id in wk_obj[week_field]
                }
                self.assertEqual(
                    declared_weeks,
                    referenced_weeks,
                    f"Bi-directional symmetry mismatch for {coll_key}['{item_id}']: "
                    f"item.weeks={sorted(declared_weeks)} vs weeks.{week_field}={sorted(referenced_weeks)}",
                )

        # DigComp statement weeks vs weeks[].digCompCodes bi-directional symmetry
        for code, stmt in raw["frameworks"]["digComp"]["statements"].items():
            self.assertEqual(stmt["code"], code)
            declared_weeks = set(stmt["weeks"])
            referenced_weeks = {
                wk_num for wk_num, wk_obj in weeks_by_num.items() if code in wk_obj["digCompCodes"]
            }
            self.assertEqual(
                declared_weeks,
                referenced_weeks,
                f"Bi-directional DigComp mismatch for {code}: {declared_weeks} vs {referenced_weeks}",
            )

        # N1 simple-Dutch sentence length cap: EVERY individual sentence <= 12 words
        max_words = raw["levels"]["1"]["scaffolding"]["maxSentenceWords"]
        self.assertEqual(max_words, 12)
        n1_texts: list[tuple[str, str]] = [("levels[1].summaryNl", raw["levels"]["1"]["summaryNl"])]
        for wk in raw["weeks"]:
            n1_texts.append((f"weeks[{wk['week']}].summarySimpleNl", wk["summarySimpleNl"]))
        for b in raw["basisregels"]:
            n1_texts.append((f"basisregels[{b['id']}].simpleNl", b["simpleNl"]))
        for rf in raw["redFlags"]:
            n1_texts.append((f"redFlags[{rf['id']}].simpleNl", rf["simpleNl"]))
        for st in raw["incidentSteps"]:
            n1_texts.append((f"incidentSteps[{st['step']}].simpleNl", st["simpleNl"]))
        for inc in raw["incidents"]:
            n1_texts.append((f"incidents[{inc['id']}].lessonSimpleNl", inc["lessonSimpleNl"]))

        for label, text in n1_texts:
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
            self.assertGreater(len(sentences), 0, f"Empty N1 text at {label}")
            for sent in sentences:
                words = [w for w in sent.split() if w]
                self.assertLessEqual(
                    len(words),
                    max_words,
                    f"N1 sentence exceeds {max_words} words ({len(words)}) in {label}: {sent!r}",
                )


# ---------------------------------------------------------------------------
# 3. SVG Scenes & XML Safety (F02, F04)
# ---------------------------------------------------------------------------

class TestM1SVGScenesAndXML(unittest.TestCase):
    def test_all_svgs_xml_valid_and_xss_escaped(self) -> None:
        data = run_node_json(
            r"""
            const svg = require('./src/shared/svg-scenes.js');
            const icons = {};
            for (const name of svg.ICON_NAMES) {
              icons[name] = svg.icon(name);
            }
            const out = {
              iconCount: svg.ICON_NAMES.length,
              icons,
              labeledIcon: svg.icon('shield', { size: 24, label: 'Veilig & gecontroleerd' }),
              errorStatusIcon: svg.getStatusIcon('error'),
              unknownIcon: svg.icon('does-not-exist'),
              crestMarkLight: svg.buildRocvaCrest({ variant: 'mark', theme: 'light' }),
              crestLockupDark: svg.getRocvaLogoSVG({ variant: 'lockup', theme: 'dark', decorative: true }),
              certPreview: svg.buildCertificateSVG({
                studentName: "Sanne 't Hof & <script>\"Alert\"</script>\x07 — Ééëïöü",
                studentClass: "MBO4 & <A>",
                level: 4,
                levelName: "MBO Niveau 4 (Middenkader)",
                week: 5,
                weekTitle: "Week 5: Cyber Response Desk & Praktijkexamen",
                gameTitle: "SOC Crisis Command, AVG 72u & Praktijkexamen (Niveau 4)",
                score: 96,
                verifyCode: "ROCVA-N4-W5-96-ABCD",
                issuedDate: "1 december 2026"
              }),
              certDownload: svg.buildCertificateSVG({
                studentName: "Mohammed-Amine van der Vlugt-El Mansouri & Partners & VeryLongSuffix",
                level: 2,
                week: 1,
                gameTitle: "Phishing Inspector",
                score: 84,
                code: "ROCVA-N2-W1-84-1234",
                dateStr: "1 december 2026"
              }, { xmlProlog: true }),
              idCard: svg.buildDutchIdCardSVG({
                redactedFields: ['bsn', 'photo'],
                watermarkText: 'Kopie voor Stage & <Test>',
                interactive: true
              }),
              scenes: {
                desk: svg.buildWorkplaceFrameSVG({ scene: 'desk', hotspots: [{ id: 'h1', x: 140, y: 340, label: 'USB & stick', status: 'risk' }] }),
                office: svg.buildWorkplaceFrameSVG({ scene: 'office', hotspots: [{ id: 'h2', x: 400, y: 150, label: 'Router', status: 'fixed' }] }),
                train: svg.buildWorkplaceFrameSVG({ scene: 'train', hotspots: [{ id: 'h3', x: 400, y: 70, label: 'Open wifi', status: 'idle' }] }),
                shop: svg.buildWorkplaceFrameSVG({ scene: 'shop', hotspots: [{ id: 'h4', x: 200, y: 200, label: 'Kassa', status: 'safe' }] })
              },
              phoneHtml: svg.wrapSmartphoneFrame({
                appTitle: 'WhatsApp & <script>x</script>',
                appSubtitle: 'Onbekend nummer',
                contentHtml: '<p>Hoi mam</p>'
              }),
              laptopHtml: svg.wrapLaptopFrame({
                mode: 'browser',
                title: 'Webmail',
                url: 'https://login.example.nl/?a=1&b=<b>2</b>',
                showSecurityWarning: true,
                contentHtml: '<p>Inhoud</p>'
              }),
              truncateAndEscape: svg.escapeXML(svg.truncateText('A & B & C & D & E & F', 10))
            };
            console.log(JSON.stringify(out));
            """
        )
        assert isinstance(data, dict)
        self.assertEqual(data["iconCount"], 22)

        for name, markup in data["icons"].items():
            elem = ET.fromstring(markup)
            self.assertTrue(elem.tag.endswith("svg"), f"Icon {name} root must be <svg>")
            self.assertEqual(elem.attrib.get("aria-hidden"), "true")

        labeled = ET.fromstring(data["labeledIcon"])
        self.assertEqual(labeled.attrib.get("role"), "img")
        self.assertEqual(labeled.attrib.get("aria-label"), "Veilig & gecontroleerd")

        ET.fromstring(data["errorStatusIcon"])
        ET.fromstring(data["unknownIcon"])
        ET.fromstring(data["crestMarkLight"])
        crest_dark = ET.fromstring(data["crestLockupDark"])
        self.assertEqual(crest_dark.attrib.get("aria-hidden"), "true")

        # Certificate preview (no prolog) & download (with prolog)
        self.assertFalse(data["certPreview"].startswith("<?xml"))
        self.assertTrue(data["certDownload"].startswith('<?xml version="1.0" encoding="UTF-8"?>'))
        cert_root = ET.fromstring(data["certPreview"])
        cert_dl_root = ET.fromstring(data["certDownload"])
        self.assertEqual(cert_root.attrib.get("viewBox"), "0 0 1120 794")
        # Ensure ZERO raw <script> or <foreignObject> elements exist anywhere in parsed SVG tree
        for root_el in (cert_root, cert_dl_root):
            tags = [el.tag.split("}")[-1].lower() for el in root_el.iter()]
            self.assertNotIn("script", tags)
            self.assertNotIn("foreignobject", tags)
        # Ensure alias fields code/dateStr rendered cleanly
        dl_text = "".join(cert_dl_root.itertext())
        self.assertIn("ROCVA-N2-W1-84-1234", dl_text)
        self.assertIn("1 december 2026", dl_text)

        # Dutch ID card SVG
        id_root = ET.fromstring(data["idCard"])
        id_text = "".join(id_root.itertext())
        self.assertIn("SPECIMEN", id_text)
        self.assertIn("AFGESCHERMD", id_text)
        bsn_nodes = [el for el in id_root.iter() if el.attrib.get("data-id-field") == "bsn"]
        self.assertEqual(len(bsn_nodes), 1)
        self.assertEqual(bsn_nodes[0].attrib.get("aria-pressed"), "true")

        # 4 Workplace scenes
        for scene_name, markup in data["scenes"].items():
            sc_root = ET.fromstring(markup)
            self.assertEqual(sc_root.attrib.get("viewBox"), "0 0 800 460", f"Scene {scene_name}")
            hit_circles = [el for el in sc_root.iter() if el.tag.endswith("circle") and el.attrib.get("r") == "24"]
            self.assertGreaterEqual(len(hit_circles), 1, f"Scene {scene_name} must include r=24 touch hit circle")

        # Smartphone & Laptop frames: zero <foreignObject>, escaped metadata
        self.assertNotIn("<foreignObject", data["phoneHtml"])
        self.assertNotIn("<script>", data["phoneHtml"])
        self.assertIn("&lt;script&gt;", data["phoneHtml"])
        self.assertNotIn("<foreignObject", data["laptopHtml"])
        self.assertIn("&lt;b&gt;2&lt;/b&gt;", data["laptopHtml"])

        # Truncate before escape must never split an XML entity
        self.assertNotRegex(data["truncateAndEscape"], r"&[a-zA-Z]+(?![a-zA-Z]*;)")
        trunc_root = ET.fromstring(f"<t>{data['truncateAndEscape']}</t>")
        self.assertEqual(trunc_root.text, "A & B & C…")

    def test_svg_xml10_sanitization_dimensions_aria_roles_wraplines_and_pasfoto_contrast(self) -> None:
        data = run_node_json(
            r"""
            const svg = require('./src/shared/svg-scenes.js');
            const out = {
              certNonChars: svg.buildCertificateSVG({
                studentName: "Jan\uFFFE\uFFFF\uD800\uDC00 De Vries 🛡️",
                studentClass: "MBO2\uFFFE",
                level: -5,
                week: 99,
                score: 250,
                gameTitle: "A".repeat(65) + " " + "B".repeat(65),
                verifyCode: "ROCVA-N1-W1-100-ABCD",
                issuedDate: "1 december 2026"
              }),
              certBlankControl: svg.buildCertificateSVG({
                studentName: "\x00\x07\x1B   ",
                levelName: "\x00\x07   ",
                weekTitle: "\x00   ",
                gameTitle: "\x00   ",
                verifyCode: "\x00   ",
                issuedDate: "\x00   "
              }),
              idCardNonChars: svg.buildDutchIdCardSVG({
                holderName: "Test\uFFFE\uFFFF\uD800",
                firstNames: "\x00\x07  ",
                interactive: true
              }),
              idCardStatic: svg.buildDutchIdCardSVG({ interactive: false }),
              workplaceInteractive: svg.buildWorkplaceFrameSVG({
                scene: 'train',
                hotspots: [{ id: 'wifi', x: 400, y: 70, label: 'Open wifi', status: 'risk' }]
              }),
              workplaceStatic: svg.buildWorkplaceFrameSVG({ scene: 'desk', hotspots: [] }),
              phoneBlankApp: svg.wrapSmartphoneFrame({ appTitle: "\x00\x07   ", contentHtml: "<p>Hi</p>" }),
              crestMarkBadDims: svg.buildRocvaCrest({ variant: 'mark', width: NaN, height: Infinity }),
              crestLockupBadDims: svg.buildRocvaCrest({ variant: 'lockup', width: -100, height: 0 }),
              iconBadSize: svg.icon('shield', { size: Infinity }),
              iconNegSize: svg.icon('shield', { size: -12 }),
              statusProto: svg.getStatusIcon('constructor')
            };
            console.log(JSON.stringify(out));
            """
        )
        assert isinstance(data, dict)

        # 1. XML 1.0 illegal noncharacters & unpaired surrogates stripped cleanly; valid emoji survives
        cert_nc = ET.fromstring(data["certNonChars"])
        cert_nc_text = "".join(cert_nc.itertext())
        self.assertIn("🛡️", cert_nc_text)
        self.assertIn("≥80%", cert_nc_text)
        self.assertNotIn(">=80%", cert_nc_text)
        # Level/week/score validated & clamped cleanly
        self.assertNotIn("Niveau -5", cert_nc_text)
        self.assertNotIn("Week 99", cert_nc_text)
        self.assertIn("100%", cert_nc_text)
        # Long single-word wrapLines lines strictly <= 48 chars
        tspans = [el.text or "" for el in cert_nc.iter() if el.tag.endswith("tspan")]
        self.assertEqual(len(tspans), 2)
        for line_txt in tspans:
            self.assertLessEqual(len(line_txt), 48, f"wrapLines exceeded 48 chars: {len(line_txt)}")

        # 2. Control-char / whitespace-only inputs fall back to non-blank defaults
        cert_blank = ET.fromstring(data["certBlankControl"])
        self.assertIn("Student MBO", cert_blank.attrib.get("aria-label", ""))
        self.assertIn("Student MBO", "".join(cert_blank.itertext()))
        self.assertNotIn("device-phone__appbar", data["phoneBlankApp"])

        # 3. ID Card XML validity, WAI-ARIA 1.2 role=group vs role=img, and PASFOTO contrast
        id_inter = ET.fromstring(data["idCardNonChars"])
        id_static = ET.fromstring(data["idCardStatic"])
        self.assertEqual(id_inter.attrib.get("role"), "group")
        self.assertEqual(id_static.attrib.get("role"), "img")
        self.assertIn("Sanne Marie", "".join(id_inter.itertext()))

        pasfoto_texts = [el for el in id_static.iter() if el.tag.endswith("text") and (el.text or "").strip() == "PASFOTO"]
        self.assertEqual(len(pasfoto_texts), 1)
        pasfoto_fill = pasfoto_texts[0].attrib.get("fill", "").upper()
        self.assertEqual(pasfoto_fill, "#2B3440")
        self.assertGreaterEqual(contrast_ratio(pasfoto_fill, "#DCE2EA"), 4.5)

        # 4. Workplace WAI-ARIA 1.2 role=group vs role=img & train window clipPath
        wp_inter = ET.fromstring(data["workplaceInteractive"])
        wp_static = ET.fromstring(data["workplaceStatic"])
        self.assertEqual(wp_inter.attrib.get("role"), "group")
        self.assertEqual(wp_static.attrib.get("role"), "img")
        clip_paths = [el for el in wp_inter.iter() if el.tag.endswith("clipPath")]
        self.assertGreaterEqual(len(clip_paths), 1, "Train scene must define a window <clipPath>")
        clipped_horizon = [el for el in wp_inter.iter() if el.tag.endswith("path") and el.attrib.get("clip-path")]
        self.assertGreaterEqual(len(clipped_horizon), 1, "Train horizon path must be clipped to rounded window")

        # 5. Dimension validation on crest & icon (no NaN/Infinity/-100/0)
        mark_el = ET.fromstring(data["crestMarkBadDims"])
        self.assertEqual(mark_el.attrib.get("width"), "44")
        self.assertEqual(mark_el.attrib.get("height"), "44")
        lockup_el = ET.fromstring(data["crestLockupBadDims"])
        self.assertEqual(lockup_el.attrib.get("width"), "280")
        self.assertEqual(lockup_el.attrib.get("height"), "56")
        icon_el1 = ET.fromstring(data["iconBadSize"])
        icon_el2 = ET.fromstring(data["iconNegSize"])
        self.assertEqual(icon_el1.attrib.get("width"), "20")
        self.assertEqual(icon_el2.attrib.get("width"), "20")
        ET.fromstring(data["statusProto"])


# ---------------------------------------------------------------------------
# 4. Cross-Runtime VerifyCode (11 Vectors) & Node SafeStorage (F03, F04)
# ---------------------------------------------------------------------------

class TestM1VerifyCodeCrossRuntime(unittest.TestCase):
    VECTORS = [
        (1, 1, 80, "Jan de Vries", "ROCVA-N1-W1-80-9B55"),
        (2, 2, 85, "René van 't Hof", "ROCVA-N2-W2-85-FAC7"),
        (3, 3, 92, "Zoë-Élodie  de   Vries", "ROCVA-N3-W3-92-9249"),
        (3, 3, 92, "  Zoë-Élodie   de\t\nVries  ", "ROCVA-N3-W3-92-9249"),
        (4, 5, 100, "Sanae El-Amrani", "ROCVA-N4-W5-100-5466"),
        (1, 5, 80, "Çiğdem Öztürk", "ROCVA-N1-W5-80-40F2"),
        (1, 1, 80, "Student 33", "ROCVA-N1-W1-80-0022"),
        (2, 3, 90, "Leerling 6", "ROCVA-N2-W3-90-03AE"),
        (4, 1, 95, "A", "ROCVA-N4-W1-95-EEB9"),
        (2, 4, 88, "Jan   de\u00A0Vries", "ROCVA-N2-W4-88-4A35"),
        (3, 5, 100, "Jürgen Müller-Weiß", "ROCVA-N3-W5-100-8F46"),
    ]

    def test_all_11_vectors_identical_python_and_node(self) -> None:
        # First verify Python reference produces every canonical vector
        for level, week, score, name, expected in self.VECTORS:
            self.assertEqual(py_verify_code(level, week, score, name), expected)

        vectors_json = json.dumps(self.VECTORS, ensure_ascii=False)
        res = run_node_json(
            f"""
            const core = require('./src/shared/core.js');
            const vectors = {vectors_json};
            const results = vectors.map(([l, w, s, n, exp]) => {{
              const gen = core.VerifyCode.generate(l, w, s, n);
              const ver = core.VerifyCode.verify(gen, n);
              return {{ gen, exp, valid: ver.valid, level: ver.level, week: ver.week, score: ver.score }};
            }});
            console.log(JSON.stringify(results));
            """
        )
        assert isinstance(res, list)
        self.assertEqual(len(res), 11)
        for item in res:
            self.assertEqual(item["gen"], item["exp"])
            self.assertTrue(item["valid"])

    def test_verify_code_negative_boundary_and_tamper_cases(self) -> None:
        res = run_node_json(
            """
            const { VerifyCode, SafeStorage } = require('./src/shared/core.js');
            function throwsRange(fn) {
              try { fn(); return false; } catch (e) { return e instanceof RangeError; }
            }

            // Test Node in-memory SafeStorage non-destructive replay
            SafeStorage.clearAll();
            SafeStorage.saveGameResult({ level: 1, week: 1, score: 92, passed: true, code: 'ROCVA-N1-W1-92-ABCD', studentName: 'Jan' });
            SafeStorage.saveGameResult({ level: 1, week: 1, score: 55, passed: false, code: '' });
            const prog = SafeStorage.loadProgress();

            console.log(JSON.stringify({
              tScore79: throwsRange(() => VerifyCode.generate(1, 1, 79, 'Jan de Vries')),
              tScore101: throwsRange(() => VerifyCode.generate(1, 1, 101, 'Jan de Vries')),
              tScoreFloat: throwsRange(() => VerifyCode.generate(1, 1, 85.5, 'Jan de Vries')),
              tScoreNaN: throwsRange(() => VerifyCode.generate(1, 1, NaN, 'Jan de Vries')),
              tLevel0: throwsRange(() => VerifyCode.generate(0, 1, 80, 'Jan')),
              tLevel5: throwsRange(() => VerifyCode.generate(5, 1, 80, 'Jan')),
              tWeek0: throwsRange(() => VerifyCode.generate(1, 0, 80, 'Jan')),
              tWeek6: throwsRange(() => VerifyCode.generate(1, 6, 80, 'Jan')),
              tEmptyName: throwsRange(() => VerifyCode.generate(1, 1, 80, '   \\t\\n ')),
              vMessyValid: VerifyCode.verify('  rocva-n1-w1-80-9b55  ', '  JAN   DE  VRIES '),
              vTamperHex: VerifyCode.verify('ROCVA-N1-W1-80-9B56', 'Jan de Vries'),
              vTamperLevel: VerifyCode.verify('ROCVA-N2-W1-80-9B55', 'Jan de Vries'),
              vTamperWeek: VerifyCode.verify('ROCVA-N1-W2-80-9B55', 'Jan de Vries'),
              vTamperScore79: VerifyCode.verify('ROCVA-N1-W1-79-9B55', 'Jan de Vries'),
              vTamperScore101: VerifyCode.verify('ROCVA-N1-W1-101-9B55', 'Jan de Vries'),
              vWrongName: VerifyCode.verify('ROCVA-N1-W1-80-9B55', 'Piet de Vries'),
              vLeadingZeroScore: VerifyCode.verify('ROCVA-N1-W1-080-9B55', 'Jan de Vries'),
              vLeadingZeroLevel: VerifyCode.verify('ROCVA-N01-W1-80-9B55', 'Jan de Vries'),
              vNullInputs: VerifyCode.verify(null, undefined),
              nodeRec: prog.games['n1-w1'],
              nodeCompleted: prog.summary.completedCount
            }));
            """
        )
        assert isinstance(res, dict)
        for key in (
            "tScore79", "tScore101", "tScoreFloat", "tScoreNaN",
            "tLevel0", "tLevel5", "tWeek0", "tWeek6", "tEmptyName",
        ):
            self.assertTrue(res[key], f"Expected RangeError for {key}")

        self.assertTrue(res["vMessyValid"]["valid"])
        self.assertEqual(res["vMessyValid"]["level"], 1)
        self.assertEqual(res["vMessyValid"]["week"], 1)
        self.assertEqual(res["vMessyValid"]["score"], 80)

        for key in (
            "vTamperHex", "vTamperLevel", "vTamperWeek", "vTamperScore79",
            "vTamperScore101", "vWrongName", "vLeadingZeroScore", "vLeadingZeroLevel",
            "vNullInputs",
        ):
            self.assertFalse(res[key]["valid"], f"Expected valid=False for {key}")
            self.assertTrue(res[key]["reason"])

        self.assertTrue(res["nodeRec"]["passed"])
        self.assertEqual(res["nodeRec"]["bestScore"], 92)
        self.assertEqual(res["nodeRec"]["lastScore"], 55)
        self.assertEqual(res["nodeRec"]["code"], "ROCVA-N1-W1-92-ABCD")
        self.assertEqual(res["nodeCompleted"], 1)

    def test_safestorage_and_hud_iteration2_regressions(self) -> None:
        res = run_node_json(
            """
            const fs = require('fs');
            const vm = require('vm');
            const code = fs.readFileSync('./src/shared/core.js', 'utf8');

            // Create a genuine localStorage mock inside a clean VM context
            const backing = Object.create(null);
            const mockLS = {
              getItem(k) { return Object.prototype.hasOwnProperty.call(backing, k) ? backing[k] : null; },
              setItem(k, v) { backing[k] = String(v); },
              removeItem(k) { delete backing[k]; },
              clear() { for (const k of Object.keys(backing)) delete backing[k]; }
            };

            // Minimal DOM mock for HUD.setFeedback + fallbackIconSvg without window.ROCvASVG
            const bannerAttrs = {};
            const iconSlot = { innerHTML: '' };
            const titleSlot = { textContent: '' };
            const expSlot = { textContent: '' };
            const ruleSlot = { textContent: '', hidden: true };
            const bannerEl = {
              setAttribute(k, v) { bannerAttrs[k] = v; },
              querySelector(sel) {
                if (sel === '.feedback-banner__icon') return iconSlot;
                if (sel === '[data-feedback-title]') return titleSlot;
                if (sel === '[data-feedback-explanation]') return expSlot;
                if (sel === '[data-feedback-rule]') return ruleSlot;
                return null;
              }
            };
            const hudHost = {
              _html: '',
              set innerHTML(v) { this._html = v; },
              get innerHTML() { return this._html; },
              querySelector(sel) {
                if (sel === '[data-feedback-banner]') return bannerEl;
                return null;
              }
            };

            const ctx = vm.createContext({
              localStorage: mockLS,
              document: {
                querySelectorAll() { return []; },
                addEventListener() {}
              },
              console
            });
            vm.runInContext('this.window = this;', ctx);
            vm.runInContext(code, ctx);
            const { SafeStorage, HUD } = ctx.ROCvACyber;

            // 1. Stale-memory resurrection after localStorage.clear() & removeItem()
            SafeStorage.set('foo', 'bar');
            const beforeClear = SafeStorage.get('foo', null);
            mockLS.clear();
            const afterClear = SafeStorage.get('foo', null);

            SafeStorage.set('baz', 123);
            mockLS.removeItem('rocva_cyber_v1');
            const afterRemoveItem = SafeStorage.get('baz', 'GONE');

            // 2. Replay 95% -> 84% preserves score:95 & 95% code (never downgrades or desyncs)
            SafeStorage.clearAll();
            SafeStorage.saveGameResult({
              level: 1, week: 1, score: 95, passed: true,
              code: 'ROCVA-N1-W1-95-AAAA', studentName: 'Jan', studentClass: 'MBO1-A',
              completedAt: '2026-12-01T10:00:00.000Z'
            });
            const afterLowerPass = SafeStorage.saveGameResult({
              level: 1, week: 1, score: 84, passed: true,
              code: 'ROCVA-N1-W1-84-BBBB', studentName: 'Andere Naam', studentClass: 'MBO1-B',
              completedAt: '2026-12-01T11:00:00.000Z'
            });

            // 3. passThreshold > 80: explicit passed:false at score 85 stays passed:false
            SafeStorage.clearAll();
            const fail85 = SafeStorage.saveGameResult({
              level: 4, week: 1, score: 85, passed: false, code: ''
            });
            const progFail85 = SafeStorage.loadProgress();

            // 3b. Project >=80% floor: explicit passed:true at score 75 stays passed:false
            const floor75 = SafeStorage.saveGameResult({
              level: 2, week: 2, score: 75, passed: true, code: 'FAKE'
            });

            // 3c. Prev passed WITHOUT code at 95%, then replay at 85% WITH code keeps score consistent with code
            SafeStorage.saveGameResult({ level: 3, week: 1, score: 95, passed: true, code: '' });
            const codeAdded = SafeStorage.saveGameResult({
              level: 3, week: 1, score: 85, passed: true, code: 'ROCVA-N3-W1-85-CCCC', studentName: 'Sanne'
            });

            // 4. Circular object & BigInt return false cleanly without throwing or corrupting state
            SafeStorage.clearAll();
            SafeStorage.set('keep', 'intact');
            const circ = { a: 1 };
            circ.self = circ;
            const circOk = SafeStorage.set('circ', circ);
            const bigOk = SafeStorage.set('big', BigInt(42));
            const keepAfter = SafeStorage.get('keep', null);
            const circGet = SafeStorage.get('circ', 'ABSENT');

            // 5. Prototype-key safety: __proto__ round-trip without polluting Object.prototype
            const protoSetOk = SafeStorage.set('__proto__', { pollutedProp: 'YES' });
            const protoGot = SafeStorage.get('__proto__', null);
            const pollutedOnObj = ({}).pollutedProp;

            // 5b. Corrupt level:"toString" in localStorage does NOT inflate completedCount or mutate Object.prototype.toString
            mockLS.setItem('rocva_cyber_v1', JSON.stringify({
              version: 1,
              prefs: {},
              games: { 'n1-w1': { level: 'toString', passed: true } },
              kv: {}
            }));
            const corruptProg = SafeStorage.loadProgress();
            const toStringCompleted = Object.prototype.toString.completed;

            // 6. HUD.setFeedback & fallbackIconSvg prototype-key safety
            HUD.mount(hudHost, { level: 1, week: 1, totalTasks: 1 });
            HUD.setFeedback('constructor', 'Titel', 'Uitleg');

            console.log(JSON.stringify({
              beforeClear,
              afterClear,
              afterRemoveItem,
              afterLowerPass,
              fail85,
              fail85CompletedCount: progFail85.summary.completedCount,
              floor75,
              codeAdded,
              circOk,
              bigOk,
              keepAfter,
              circGet,
              protoSetOk,
              protoGot,
              pollutedOnObj: typeof pollutedOnObj,
              corruptCompleted: corruptProg.summary.completedCount,
              toStringCompleted: typeof toStringCompleted,
              hudFeedbackKind: bannerAttrs['data-feedback-kind'],
              fallbackIconHtml: iconSlot.innerHTML
            }));
            """
        )
        assert isinstance(res, dict)
        self.assertEqual(res["beforeClear"], "bar")
        self.assertIsNone(res["afterClear"])
        self.assertEqual(res["afterRemoveItem"], "GONE")

        lp = res["afterLowerPass"]
        self.assertEqual(lp["score"], 95)
        self.assertEqual(lp["bestScore"], 95)
        self.assertEqual(lp["lastScore"], 84)
        self.assertEqual(lp["code"], "ROCVA-N1-W1-95-AAAA")
        self.assertEqual(lp["studentName"], "Jan")
        self.assertEqual(lp["studentClass"], "MBO1-A")
        self.assertEqual(lp["completedAt"], "2026-12-01T10:00:00.000Z")
        self.assertEqual(lp["attempts"], 2)
        self.assertTrue(lp["passed"])

        self.assertFalse(res["fail85"]["passed"])
        self.assertEqual(res["fail85"]["code"], "")
        self.assertEqual(res["fail85CompletedCount"], 0)
        self.assertFalse(res["floor75"]["passed"])
        self.assertEqual(res["floor75"]["code"], "")

        self.assertEqual(res["codeAdded"]["score"], 85)
        self.assertEqual(res["codeAdded"]["bestScore"], 95)
        self.assertEqual(res["codeAdded"]["code"], "ROCVA-N3-W1-85-CCCC")

        self.assertFalse(res["circOk"])
        self.assertFalse(res["bigOk"])
        self.assertEqual(res["keepAfter"], "intact")
        self.assertEqual(res["circGet"], "ABSENT")

        self.assertTrue(res["protoSetOk"])
        self.assertEqual(res["protoGot"], {"pollutedProp": "YES"})
        self.assertEqual(res["pollutedOnObj"], "undefined")
        self.assertEqual(res["corruptCompleted"], 0)
        self.assertEqual(res["toStringCompleted"], "undefined")

        self.assertEqual(res["hudFeedbackKind"], "neutral")
        self.assertNotIn("function Object", res["fallbackIconHtml"])
        ET.fromstring(res["fallbackIconHtml"])

    def test_safestorage_non_serializable_and_threshold_iteration3_regressions(self) -> None:
        res = run_node_json(
            """
            const fs = require('fs');
            const vm = require('vm');
            const code = fs.readFileSync('./src/shared/core.js', 'utf8');

            const backing = Object.create(null);
            const mockLS = {
              getItem(k) { return Object.prototype.hasOwnProperty.call(backing, k) ? backing[k] : null; },
              setItem(k, v) { backing[k] = String(v); },
              removeItem(k) { delete backing[k]; },
              clear() { for (const k of Object.keys(backing)) delete backing[k]; }
            };

            const ctx = vm.createContext({
              localStorage: mockLS,
              document: { querySelectorAll() { return []; }, addEventListener() {} },
              console
            });
            vm.runInContext('this.window = this;', ctx);
            vm.runInContext(code, ctx);
            const { SafeStorage } = ctx.ROCvACyber;

            // Defect 3: undefined, Symbol, function, and toJSON()->undefined must return false & preserve existing keys
            const setInitial = SafeStorage.set('existing', 'KEEP_ME');
            const setUndef = SafeStorage.set('existing', undefined);
            const afterUndef = SafeStorage.get('existing', 'WIPED');

            const setSym = SafeStorage.set('existing', Symbol('s'));
            const afterSym = SafeStorage.get('existing', 'WIPED');

            const setFn = SafeStorage.set('existing', function () { return 123; });
            const afterFn = SafeStorage.get('existing', 'WIPED');

            const setToJsonUndef = SafeStorage.set('existing', { toJSON() { return undefined; } });
            const afterToJsonUndef = SafeStorage.get('existing', 'WIPED');

            // Sound mute preference must also stay intact when undefined is passed
            SafeStorage.set('sound_muted', true);
            const muteUndef = SafeStorage.set('sound_muted', undefined);
            const muteAfter = SafeStorage.get('sound_muted', false);

            // Consistency: saveGameResult must reject booleans rather than coercing true -> 1
            const VmRangeError = vm.runInContext('RangeError', ctx);
            function throwsRange(fn) {
              try { fn(); return false; } catch (e) { return e instanceof VmRangeError; }
            }
            const boolLevelThrows = throwsRange(() => SafeStorage.saveGameResult({ level: true, week: 1, score: 90 }));
            const boolWeekThrows = throwsRange(() => SafeStorage.saveGameResult({ level: 1, week: true, score: 90 }));
            const strLevelThrows = throwsRange(() => SafeStorage.saveGameResult({ level: '1', week: 1, score: 90 }));

            console.log(JSON.stringify({
              setInitial,
              setUndef,
              afterUndef,
              setSym,
              afterSym,
              setFn,
              afterFn,
              setToJsonUndef,
              afterToJsonUndef,
              muteUndef,
              muteAfter,
              boolLevelThrows,
              boolWeekThrows,
              strLevelThrows
            }));
            """
        )
        assert isinstance(res, dict)
        self.assertTrue(res["setInitial"])
        self.assertFalse(res["setUndef"])
        self.assertEqual(res["afterUndef"], "KEEP_ME")
        self.assertFalse(res["setSym"])
        self.assertEqual(res["afterSym"], "KEEP_ME")
        self.assertFalse(res["setFn"])
        self.assertEqual(res["afterFn"], "KEEP_ME")
        self.assertFalse(res["setToJsonUndef"])
        self.assertEqual(res["afterToJsonUndef"], "KEEP_ME")
        self.assertFalse(res["muteUndef"])
        self.assertTrue(res["muteAfter"])
        self.assertTrue(res["boolLevelThrows"])
        self.assertTrue(res["boolWeekThrows"])
        self.assertTrue(res["strLevelThrows"])


# ---------------------------------------------------------------------------
# 5. Standalone Game Build Pipeline & --check Validator (F06)
# ---------------------------------------------------------------------------

class TestM1BuildGamesPipeline(unittest.TestCase):
    def test_build_single_week_script_order_escaping_and_node_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src_dir = prepare_temp_src(tmp_path)
            out_dir = tmp_path / "games"
            adversarial = "</script><!-- comment -->\u2028\u2029"
            create_mock_week(src_dir, 1, extra_adversarial_text=adversarial)

            proc = subprocess.run(
                [
                    sys.executable,
                    str(BUILD_SCRIPT),
                    "--weeks", "1",
                    "--src-dir", str(src_dir),
                    "--out-dir", str(out_dir),
                    "--check",
                    "--verbose",
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, f"Build failed:\n{proc.stdout}\n{proc.stderr}")

            built_files = sorted(p.name for p in out_dir.glob("*.html"))
            self.assertEqual(
                built_files,
                [
                    "n1-w1-phishing.html",
                    "n2-w1-phishing.html",
                    "n3-w1-phishing.html",
                    "n4-w1-phishing.html",
                ],
            )

            sample_html = (out_dir / "n1-w1-phishing.html").read_text(encoding="utf-8")
            self.assertIn('data-standalone-game="true"', sample_html)
            self.assertIn('<header class="game-header" data-hide-in-embed>', sample_html)
            self.assertIn('<svg class="brand-crest" xmlns="http://www.w3.org/2000/svg"', sample_html)

            extractor = _ScriptExtractor()
            extractor.feed(sample_html)
            script_ids = [sid for sid, _ in extractor.scripts]
            self.assertEqual(
                script_ids,
                [
                    "rocva-game-config",
                    "rocva-curriculum-data",
                    "rocva-svg-scenes",
                    "rocva-core",
                    "rocva-week-engine",
                    "rocva-bootstrap",
                ],
            )

            # Verify adversarial characters survived JSON round-trip intact
            cfg_script = extractor.scripts[0][1].strip()
            cfg_json = cfg_script[len("window.GAME_CONFIG = ") : -1]
            parsed_cfg = json.loads(cfg_json)
            self.assertIn(adversarial, parsed_cfg["subtitle"])
            self.assertEqual(parsed_cfg["tasks"][0]["note"], adversarial)

            # Verify every extracted <script> block passes node --check
            for idx, (sid, code) in enumerate(extractor.scripts):
                js_file = tmp_path / f"extracted_{idx}_{sid}.js"
                js_file.write_text(code, encoding="utf-8")
                check_proc = subprocess.run(
                    ["node", "--check", str(js_file)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(check_proc.returncode, 0, f"Extracted script {sid} invalid JS: {check_proc.stderr}")

    def test_require_all_enforces_20_canonical_games(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src_dir = prepare_temp_src(tmp_path)
            out_dir = tmp_path / "games"
            create_mock_week(src_dir, 1)

            # Fails with exit 1 when only week 1 exists
            fail_proc = subprocess.run(
                [sys.executable, str(BUILD_SCRIPT), "--src-dir", str(src_dir), "--out-dir", str(out_dir), "--require-all"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(fail_proc.returncode, 1)

            # Fails with exit 2 when combined with partial --weeks
            conflict_proc = subprocess.run(
                [sys.executable, str(BUILD_SCRIPT), "--weeks", "1", "--require-all"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(conflict_proc.returncode, 2)

            # Add remaining weeks 2..5 and succeed with all 20 games
            for wk in (2, 3, 4, 5):
                create_mock_week(src_dir, wk)

            ok_proc = subprocess.run(
                [
                    sys.executable,
                    str(BUILD_SCRIPT),
                    "--src-dir", str(src_dir),
                    "--out-dir", str(out_dir),
                    "--require-all",
                    "--check",
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(ok_proc.returncode, 0, f"--require-all failed:\n{ok_proc.stdout}\n{ok_proc.stderr}")
            self.assertEqual(len(list(out_dir.glob("*.html"))), 20)

    def test_check_only_catches_all_injected_violations_without_false_positives(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src_dir = prepare_temp_src(tmp_path)
            out_dir = tmp_path / "games"
            create_mock_week(src_dir, 1)
            built = build_games.build_week(1, src_dir=src_dir, out_dir=out_dir)
            valid_html = built[0].read_text(encoding="utf-8")

            # Baseline valid file passes cleanly (despite informational https:// URLs in GAME_CONFIG & curriculum-data.js)
            self.assertEqual(build_games.validate_game_html(valid_html, "baseline"), [])

            mutations = [
                ("external_script", valid_html.replace("</body>", '<script src="https://cdn.example/x.js"></script></body>')),
                ("external_link", valid_html.replace("</head>", '<link rel="stylesheet" href="https://fonts.googleapis.com/css2"></head>')),
                ("external_img", valid_html.replace("</main>", '<img src="https://evil.example/a.png" alt="x"></main>')),
                ("external_svg_image", valid_html.replace("</main>", '<svg xmlns="http://www.w3.org/2000/svg"><image href="https://evil.example/bg.png"/></svg></main>')),
                ("css_import", valid_html.replace("</style>", '@import url("other.css");\n</style>', 1)),
                ("css_url_http", valid_html.replace("</style>", 'body { background: url(https://evil.example/bg.png); }\n</style>', 1)),
                ("inline_style_url", valid_html.replace("<main ", '<main style="background:url(//cdn.example/x.png)" ')),
                ("missing_lang_nl", valid_html.replace('<html lang="nl">', '<html lang="en">')),
                ("zero_h1", re.sub(r"<h1>.*?</h1>", "<h2>Title</h2>", valid_html, count=1)),
                ("two_h1", valid_html.replace("</main>", "<h1>Extra</h1></main>")),
                ("missing_rocva_red", valid_html.replace("#ED1A3B", "#000000").replace("#ed1a3b", "#000000")),
                ("broken_config_json", valid_html.replace("window.GAME_CONFIG = {", "window.GAME_CONFIG = { BROKEN")),
                # Iteration 2: All 12 previously evaded zero-CDN vectors
                ("img_srcset", valid_html.replace("</main>", '<img srcset="https://evil.test/a.png 2x" alt="x"></main>')),
                ("source_srcset", valid_html.replace("</main>", '<picture><source srcset="https://evil.test/a.webp 1x"></picture></main>')),
                ("link_imagesrcset", valid_html.replace("</head>", '<link rel="preload" as="image" imagesrcset="https://evil.test/f.png 1x"></head>')),
                ("svg_use_href", valid_html.replace("</main>", '<svg xmlns="http://www.w3.org/2000/svg"><use href="https://evil.test/s.svg#x"/></svg></main>')),
                ("svg_use_xlink", valid_html.replace("</main>", '<svg xmlns="http://www.w3.org/2000/svg"><use xlink:href="https://evil.test/s.svg#x"/></svg></main>')),
                ("svg_feimage", valid_html.replace("</main>", '<svg xmlns="http://www.w3.org/2000/svg"><filter id="f"><feImage href="https://evil.test/a.png"/></filter></svg></main>')),
                ("input_image_src", valid_html.replace("</main>", '<input type="image" src="https://evil.test/btn.png" alt="go"></main>')),
                ("track_src", valid_html.replace("</main>", '<video><track src="https://evil.test/sub.vtt"></video></main>')),
                ("base_href", valid_html.replace("</head>", '<base href="https://evil.test/"></head>')),
                ("css_relative_url", valid_html.replace("</style>", '.x { background: url("assets/bg.png"); }\n</style>', 1)),
                ("css_comment_url", valid_html.replace("</style>", '.x { background: url(/*c*/"assets/bg.png"); }\n</style>', 1)),
                ("css_image_set", valid_html.replace("</style>", '.x { background-image: image-set("https://evil.test/bg.png" 1x); }\n</style>', 1)),
                ("css_webkit_image_set", valid_html.replace("</style>", '.x { background-image: -webkit-image-set("assets/bg.png" 1x); }\n</style>', 1)),
                (
                    "intro_html_external_img",
                    valid_html.replace(
                        r'"introHtml": "<p>Controleer elk signaal zorgvuldig voordat je klikt.<\/p>"',
                        r'"introHtml": "<p>Intro <img src=\"https://evil.test/tracker.png\" alt=\"x\"><\/p>"',
                    ),
                ),
            ]

            for label, mutated_html in mutations:
                self.assertNotEqual(mutated_html, valid_html, f"Mutation '{label}' did not modify valid_html")
                errs = build_games.validate_game_html(mutated_html, label)
                self.assertTrue(len(errs) > 0, f"Validator MUST reject mutation '{label}'")

            # Verify ZERO false positives on valid inline data:, #fragment, xmlns, and data: srcset/image-set
            valid_inline_html = (
                valid_html.replace(
                    "</style>",
                    '.ok-url { fill: url(#local-grad); background-image: image-set("data:image/png;base64,iVBORw0=" 1x); }\n</style>',
                    1,
                ).replace(
                    "</main>",
                    '<svg xmlns="http://www.w3.org/2000/svg"><defs><g id="ic"></g></defs><use href="#ic"/></svg>'
                    '<img src="data:image/png;base64,iVBORw0=" srcset="data:image/png;base64,iVBORw0= 1x, data:image/png;base64,AAAA 2x" alt="ok">'
                    "</main>",
                )
            )
            self.assertEqual(
                build_games.validate_game_html(valid_inline_html, "valid_inline"),
                [],
                "Valid inline data:/#fragment/xmlns markup must produce ZERO false positives",
            )

            # Verify build_week ALSO rejects external resources inside manifest introHtml during build
            bad_manifest_path = src_dir / "weeks" / "w1" / "manifest.json"
            bad_manifest = json.loads(bad_manifest_path.read_text(encoding="utf-8"))
            bad_manifest["levels"]["1"]["introHtml"] = '<p>Tracker <img src="https://evil.test/t.png" alt="x"></p>'
            bad_manifest_path.write_text(json.dumps(bad_manifest, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(ValueError):
                build_games.build_week(1, src_dir=src_dir, out_dir=tmp_path / "bad_out")

            # Verify --check-only CLI catches bad UTF-8 without overwriting the file
            tampered_path = out_dir / "n1-w1-phishing.html"
            tampered_bytes = b"\xff\xfe<!DOCTYPE html>invalid utf8"
            tampered_path.write_bytes(tampered_bytes)

            proc = subprocess.run(
                [sys.executable, str(BUILD_SCRIPT), "--out-dir", str(out_dir), "--check-only"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(tampered_path.read_bytes(), tampered_bytes, "--check-only must NOT overwrite files")

    def test_zero_cdn_iteration3_parser_differentials_and_svg_srcset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src_dir = prepare_temp_src(tmp_path)
            out_dir = tmp_path / "games"
            create_mock_week(src_dir, 1)
            built = build_games.build_week(1, src_dir=src_dir, out_dir=out_dir)
            valid_html = built[0].read_text(encoding="utf-8")

            baseline_intro = r'"introHtml": "<p>Controleer elk signaal zorgvuldig voordat je klikt.<\/p>"'
            self.assertIn(baseline_intro, valid_html)

            def with_intro(snippet: str) -> str:
                encoded = build_games.safe_json_for_script(snippet)
                return valid_html.replace(baseline_intro, f'"introHtml": {encoded}', 1)

            # Defect 1A-1E full-HTML and introHtml bypass vectors (ALL MUST be rejected)
            full_html_attacks = [
                # 1A: HTML5 duplicate-attribute differential
                (
                    "1A_dup_img_src",
                    valid_html.replace(
                        "</main>",
                        '<img src="https://evil.test/dup-img.png" src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" alt="x"></main>',
                    ),
                ),
                (
                    "1A_dup_inline_style",
                    valid_html.replace(
                        "</main>",
                        '<div style="background-image:url(\'https://evil.test/dup-style.png\')" style="color:red">x</div></main>',
                    ),
                ),
                (
                    "1A_dup_svg_image_href",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><image href="https://evil.test/dup-svg.png" href="data:image/gif;base64,R0lGODlhAQABAAAAACw=" width="10" height="10"/></svg></main>',
                    ),
                ),
                (
                    "1A_dup_img_srcset",
                    valid_html.replace(
                        "</main>",
                        '<img srcset="https://evil.test/dup-srcset.png 1x" srcset="data:image/gif;base64,R0lGODlhAQABAAAAACw= 1x" alt="x"></main>',
                    ),
                ),
                (
                    "1A_dup_html_lang_first_wins",
                    valid_html.replace('<html lang="nl">', '<html lang="en" lang="nl">'),
                ),
                # 1B: Unclosed <style>, non-self-closing <style/>, and cross-block unclosed comment
                (
                    "1B_unclosed_style_eof",
                    valid_html.replace(
                        "</body>",
                        '<style>body{background:url("https://evil.test/unclosed-doc.png")}</body>',
                    ),
                ),
                (
                    "1B_self_closing_style_in_html",
                    valid_html.replace(
                        "</main>",
                        '<style/>body{background:url("https://evil.test/selfclose-style.png")}</style></main>',
                    ),
                ),
                (
                    "1B_cross_block_unclosed_comment",
                    valid_html.replace(
                        "</head>",
                        '<style>/* unclosed</style><style>body{background:url("https://evil.test/block2.png")}</style></head>',
                    ),
                ),
                # 1C: String-masked CSS comments in <style> and inline style + unescaped newline string break
                (
                    "1C_style_string_masked_comment",
                    valid_html.replace(
                        "</style>",
                        '.a::before { content: "/*"; } body { background-image: url("https://evil.test/str-mask.png"); } .b::after { content: "*/"; }\n</style>',
                        1,
                    ),
                ),
                (
                    "1C_inline_style_string_masked_comment",
                    valid_html.replace(
                        "</main>",
                        """<div style='content:"/*"; background-image: url("https://evil.test/inline-mask.png"); --x:"*/"'>x</div></main>""",
                    ),
                ),
                (
                    "1C_escaped_quote_string_mask",
                    valid_html.replace(
                        "</style>",
                        r'.a{content:"\"/*"} body{background:url("https://evil.test/esc-quote.png")} .b{content:"*/"}' + "\n</style>",
                        1,
                    ),
                ),
                (
                    "1C_unescaped_newline_ends_string",
                    valid_html.replace(
                        "</style>",
                        '.a{content:"unclosed\n} body{background:url("https://evil.test/nl-break.png")}\n</style>',
                        1,
                    ),
                ),
                # 1D: Missing external-resource HTML/SVG elements & attributes
                (
                    "1D_svg_script_href",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><script href="https://evil.test/svg-script.js"></script></svg></main>',
                    ),
                ),
                (
                    "1D_svg_script_xlink_href",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><script xlink:href="https://evil.test/svg-xscript.js"></script></svg></main>',
                    ),
                ),
                (
                    "1D_iframe_srcdoc",
                    valid_html.replace(
                        "</main>",
                        '<iframe srcdoc="<img src=&quot;https://evil.test/srcdoc.png&quot;>"></iframe></main>',
                    ),
                ),
                (
                    "1D_iframe_nested_srcdoc",
                    valid_html.replace(
                        "</main>",
                        '<iframe srcdoc="&lt;iframe srcdoc=&quot;&amp;lt;img src=https://evil.test/nested-srcdoc.png&amp;gt;&quot;&gt;&lt;/iframe&gt;"></iframe></main>',
                    ),
                ),
                (
                    "1D_iframe_data_html",
                    valid_html.replace(
                        "</main>",
                        '<iframe src="data:text/html,<img src=https://evil.test/iframe-data.png>"></iframe></main>',
                    ),
                ),
                (
                    "1D_iframe_data_html_base64",
                    valid_html.replace(
                        "</main>",
                        '<iframe src="data:text/html;base64,PGltZyBzcmM9Imh0dHBzOi8vZXZpbC50ZXN0L2lmcmFtZS1iNjQucG5nIj4="></iframe></main>',
                    ),
                ),
                (
                    "1D_object_data_html",
                    valid_html.replace(
                        "</main>",
                        '<object data="data:text/html,<img src=https://evil.test/obj-data.png>"></object></main>',
                    ),
                ),
                (
                    "1D_body_background",
                    valid_html.replace("<body ", '<body background="https://evil.test/body-bg.png" '),
                ),
                (
                    "1D_table_background",
                    valid_html.replace(
                        "</main>",
                        '<table background="https://evil.test/table-bg.png"><tr><td background="https://evil.test/td-bg.png">x</td></tr></table></main>',
                    ),
                ),
                (
                    "1D_meta_refresh",
                    valid_html.replace(
                        "</head>",
                        '<meta http-equiv="refresh" content="0;url=https://evil.test/redir"></head>',
                    ),
                ),
                (
                    "1D_meta_refresh_dup",
                    valid_html.replace(
                        "</head>",
                        '<meta http-equiv="REFRESH" http-equiv="content-type" content="0;url=https://evil.test/redir2"></head>',
                    ),
                ),
                # 1E: Foreign-content <svg>/<math><style> HTML entities & CSS backslash escapes
                (
                    "1E_svg_style_charref",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><style>body { background-image: &#117;rl("https://evil.test/svg-ent.png"); }</style></svg></main>',
                    ),
                ),
                (
                    "1E_math_style_charref",
                    valid_html.replace(
                        "</main>",
                        '<math><style>body { background-image: &#x75;rl("https://evil.test/math-ent.png"); }</style></math></main>',
                    ),
                ),
                (
                    "1E_css_hex_import",
                    valid_html.replace("</style>", r'@\69 mport "https://evil.test/hex-imp.css";' + "\n</style>", 1),
                ),
                (
                    "1E_css_hex6_import",
                    valid_html.replace("</style>", r'@\000069mport "https://evil.test/hex6-imp.css";' + "\n</style>", 1),
                ),
                (
                    "1E_css_hex_url",
                    valid_html.replace("</style>", r'body { background-image: \75 rl("https://evil.test/hex-url.png"); }' + "\n</style>", 1),
                ),
                (
                    "1E_css_lit_escape_url",
                    valid_html.replace("</style>", r'body { background-image: \u\r\l("https://evil.test/lit-url.png"); }' + "\n</style>", 1),
                ),
                (
                    "1E_css_hex_inside_url_str",
                    valid_html.replace("</style>", r'body { background-image: url("https://\65 vil.test/in-str.png"); }' + "\n</style>", 1),
                ),
                (
                    "1E_css_line_continuation",
                    valid_html.replace("</style>", 'body { background-image: url("ht\\\ntps://evil.test/cont.png"); }\n</style>', 1),
                ),
                (
                    "1E_css_hex_image_set",
                    valid_html.replace("</style>", r'body { background-image: image-\73 et("https://evil.test/hex-is.png" 1x); }' + "\n</style>", 1),
                ),
                # Defect 2 malicious trailing srcset candidates after SVG path-comma & comma-terminated data: URLs
                (
                    "2_svg_srcset_trailing_external",
                    valid_html.replace(
                        "</main>",
                        '<img srcset="data:image/svg+xml,%3Csvg%20xmlns=%22http://www.w3.org/2000/svg%22%3E%3Cpath%20d=%22M0,0L20,20%22/%3E%3C/svg%3E 1x, https://evil.test/a.png 2x" alt="x"></main>',
                    ),
                ),
                (
                    "2_comma_terminated_data_plus_external",
                    valid_html.replace(
                        "</main>",
                        '<img srcset="data:image/png;base64,iVBORw0=, https://evil.test/space.png 2x" alt="x"></main>',
                    ),
                ),
                (
                    "2_svg_srcset_parens_descriptor_plus_relative",
                    valid_html.replace(
                        "</main>",
                        '<img srcset="data:image/svg+xml,%3Csvg%3E%3Cpath%20d=%22M0,0L20,20%22/%3E%3C/svg%3E (1,2) 1x, assets/rel.png 2x" alt="x"></main>',
                    ),
                ),
            ]

            for label, mutated in full_html_attacks:
                self.assertNotEqual(mutated, valid_html, f"Mutation '{label}' did not modify valid_html")
                errs = build_games.validate_game_html(mutated, label)
                self.assertTrue(len(errs) > 0, f"Validator MUST reject full-HTML attack '{label}'")

            # Verify introHtml bypasses are caught by BOTH validate_game_html AND validate_manifest
            intro_attacks = [
                ("intro_dup_img", '<img src="https://evil.test/dup.png" src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" alt="x">'),
                ("intro_dup_style", '<div style="background-image:url(\'https://evil.test/s.png\')" style="color:red">x</div>'),
                ("intro_unclosed_style", '<p>Hi</p><style>body{background-image:url("https://evil.test/i5-unclosed.png")}'),
                ("intro_string_mask", '<style>.a{content:"/*"} body{background:url("https://evil.test/imask.png")} .b{content:"*/"}</style>'),
                ("intro_iframe_srcdoc", '<iframe srcdoc="<img src=&quot;https://evil.test/i10.png&quot;>"></iframe>'),
                ("intro_svg_style_ent", '<svg xmlns="http://www.w3.org/2000/svg"><style>body{background-image:&#117;rl("https://evil.test/i11.png")}</style></svg>'),
                ("intro_svg_script_href", '<svg xmlns="http://www.w3.org/2000/svg"><script href="https://evil.test/i12.js"></script></svg>'),
                ("intro_meta_refresh", '<meta http-equiv="refresh" content="0;url=https://evil.test/i13">'),
            ]
            for label, snippet in intro_attacks:
                mutated = with_intro(snippet)
                self.assertNotEqual(mutated, valid_html)
                self.assertTrue(
                    len(build_games.validate_game_html(mutated, label)) > 0,
                    f"validate_game_html MUST reject introHtml attack '{label}'",
                )
                self.assertTrue(
                    len(build_games.validate_html_fragment_resources(snippet, label)) > 0,
                    f"validate_html_fragment_resources MUST reject '{label}'",
                )

            # Deeply nested srcdoc (> MAX_SRCDOC_DEPTH) must fail closed
            nested_doc = "<p>safe</p>"
            for _ in range(build_games.MAX_SRCDOC_DEPTH + 1):
                nested_doc = f'<iframe srcdoc="{html.escape(nested_doc, quote=True)}"></iframe>'
            depth_errs = build_games.validate_html_fragment_resources(nested_doc, "deep_srcdoc")
            self.assertTrue(
                any("recursion depth" in e for e in depth_errs),
                f"Expected recursion depth violation, got {depth_errs}",
            )

            # Defect 2 & 1C/1D/1E ZERO FALSE POSITIVES check:
            # - Valid data:image/svg+xml srcset containing SVG path commas M0,0L20,20
            # - Real CSS comment mentioning url("https://example.com/commented.png") & @import
            # - Benign <iframe srcdoc> containing escaped text (no double-unescape false positive)
            # - Self-closing <svg/> followed by normal HTML <style>
            svg_comma_srcset = (
                "data:image/svg+xml,%3Csvg%20xmlns=%22http://www.w3.org/2000/svg%22%20width=%2220%22%20height=%2220%22%3E"
                "%3Cpath%20d=%22M0,0L20,20%22%20stroke=%22red%22/%3E%3C/svg%3E 1x"
            )
            valid_complex_html = (
                valid_html.replace(
                    "</style>",
                    '/* Benign comment: @import "nope.css"; background: url("https://example.com/ignored.png"); */\n'
                    '.ok-data { background-image: url("data:image/svg+xml,<svg a=\\"1\\"/*ok*/></svg>"); }\n</style>',
                    1,
                ).replace(
                    "</main>",
                    f'<img srcset="{svg_comma_srcset}" alt="svg">'
                    f'<img srcset="{svg_comma_srcset}, data:image/png;base64,iVBORw0= 2x" alt="svg2">'
                    '<svg xmlns="http://www.w3.org/2000/svg"/>'
                    '<style>.after-self-closing-svg { color: #1B1918; }</style>'
                    '<iframe srcdoc="&lt;p&gt;Voorbeeld tekst: &amp;lt;img src=&amp;quot;https://example.com/x.png&amp;quot;&amp;gt;&lt;/p&gt;"></iframe>'
                    "</main>",
                )
            )
            self.assertEqual(
                build_games.validate_game_html(valid_complex_html, "valid_complex"),
                [],
                "Valid SVG-comma srcset, benign CSS comments, and benign srcdoc must produce 0 violations",
            )

    def test_zero_cdn_iteration4_architectural_hardening(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src_dir = prepare_temp_src(tmp_path)
            out_dir = tmp_path / "games"
            create_mock_week(src_dir, 1)
            built = build_games.build_week(1, src_dir=src_dir, out_dir=out_dir)
            valid_html = built[0].read_text(encoding="utf-8")

            baseline_intro = r'"introHtml": "<p>Controleer elk signaal zorgvuldig voordat je klikt.<\/p>"'
            self.assertIn(baseline_intro, valid_html)

            def with_intro(snippet: str) -> str:
                encoded = build_games.safe_json_for_script(snippet)
                return valid_html.replace(baseline_intro, f'"introHtml": {encoded}', 1)

            def rawtext_mask_css(tag_id: str) -> str:
                return (
                    '.a{content:"&quot;/*";} '
                    f'body{{background-image:url("https://evil.test/{tag_id}.png");}} '
                    '.b{content:"*/&quot;";}'
                )

            def b64_bytes(raw: bytes) -> str:
                return base64.b64encode(raw).decode("ascii")

            img_payload = '<img src="https://evil.test/u16.png">'
            svg_payload = (
                '<svg xmlns="http://www.w3.org/2000/svg">'
                '<image href="https://evil.test/obj-u16.png" width="10" height="10"/>'
                "</svg>"
            )
            xhtml_payload = (
                '<html xmlns="http://www.w3.org/1999/xhtml">'
                '<body><img src="https://evil.test/xhtml-u16.png"/></body>'
                "</html>"
            )

            u16le_img_b64 = b64_bytes(img_payload.encode("utf-16-le"))
            u16be_img_b64 = b64_bytes(img_payload.encode("utf-16-be"))
            bom_le_img_b64 = b64_bytes(codecs.BOM_UTF16_LE + img_payload.encode("utf-16-le"))
            bom_be_img_b64 = b64_bytes(codecs.BOM_UTF16_BE + img_payload.encode("utf-16-be"))
            u16le_img_pct = urllib.parse.quote_from_bytes(img_payload.encode("utf-16-le"))
            bom_le_img_pct = urllib.parse.quote_from_bytes(codecs.BOM_UTF16_LE + img_payload.encode("utf-16-le"))
            u16le_svg_b64 = b64_bytes(svg_payload.encode("utf-16-le"))
            u16be_svg_b64 = b64_bytes(svg_payload.encode("utf-16-be"))
            bom_le_svg_b64 = b64_bytes(codecs.BOM_UTF16_LE + svg_payload.encode("utf-16-le"))
            u16le_xhtml_b64 = b64_bytes(xhtml_payload.encode("utf-16-le"))

            unpadded_spaced_b64 = u16le_img_b64.rstrip("=")
            unpadded_spaced_b64 = unpadded_spaced_b64[:8] + "%20" + unpadded_spaced_b64[8:] + "#frag"

            xml_pi_svg = urllib.parse.quote(
                '<?xml-stylesheet type="text/css" href="https://evil.test/pi.css"?>'
                '<svg xmlns="http://www.w3.org/2000/svg"/>'
            )
            xml_entity_svg = urllib.parse.quote(
                '<!DOCTYPE svg [<!ENTITY x "https://evil.test/ent.png">]>'
                '<svg xmlns="http://www.w3.org/2000/svg"><image href="&x;"/></svg>'
            )
            xml_prefixed_xhtml = urllib.parse.quote(
                '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:h="http://www.w3.org/1999/xhtml">'
                '<body><h:img src="https://evil.test/h-img.png"/></body></html>'
            )
            xml_base_xhtml = urllib.parse.quote(
                '<html xmlns="http://www.w3.org/1999/xhtml" xml:base="https://evil.test/">'
                "<body><p>ok</p></body></html>"
            )

            full_html_attacks: list[tuple[str, str]] = [
                # --- Group 1A: CSS Syntax Level 3 Tokenizer & Unquoted <url-token> ---
                (
                    "1A_unquoted_url_comment_mask_style",
                    valid_html.replace(
                        "</style>",
                        '.a{background:url(data:text/plain,/*);} '
                        'body{background-image:url("https://evil.test/unquoted-url-mask.png");} '
                        '.b{background:url(data:text/plain,*/);}\n</style>',
                        1,
                    ),
                ),
                (
                    "1A_unquoted_url_comment_mask_inline",
                    valid_html.replace(
                        "</main>",
                        """<div style='background:url(data:text/plain,/*); background-image:url("https://evil.test/inline-unquoted-mask.png"); --x:url(data:text/plain,*/)'>x</div></main>""",
                    ),
                ),
                (
                    "1A_escaped_unquoted_url_comment_mask",
                    valid_html.replace(
                        "</style>",
                        r'.a{background:\75 rl(data:text/plain,/*);} '
                        'body{background-image:url("https://evil.test/1a-esc.png");} '
                        '.b{background:url(data:text/plain,*/);}\n</style>',
                        1,
                    ),
                ),
                (
                    "1A_unquoted_url_quote_bad_url_mask",
                    valid_html.replace(
                        "</style>",
                        '.a{background:url(data:text/plain,"/*);} '
                        'body{background-image:url("https://evil.test/bad-url-mask.png");} '
                        '.b{content:"*/";}\n</style>',
                        1,
                    ),
                ),
                (
                    "1A_unquoted_url_space_bad_url_mask",
                    valid_html.replace(
                        "</style>",
                        '.a{background:url(data:text/plain,a /*);} '
                        'body{background-image:url("https://evil.test/space-bad-url.png");} '
                        '.b{content:"*/";}\n</style>',
                        1,
                    ),
                ),
                (
                    "1A_unquoted_url_eof_external",
                    valid_html.replace(
                        "</style>",
                        "body{background:url(https://evil.test/eof-unq.png\n</style>",
                        1,
                    ),
                ),
                (
                    "1A_cdo_import",
                    valid_html.replace(
                        "</style>",
                        '<!-- @import "https://evil.test/cdo.css"; -->\n</style>',
                        1,
                    ),
                ),
                (
                    "1A_css_src_fn",
                    valid_html.replace(
                        "</style>",
                        'body{background-image:src("https://evil.test/css-src.png");}\n</style>',
                        1,
                    ),
                ),
                (
                    "1A_css_image_fn",
                    valid_html.replace(
                        "</style>",
                        'body{background-image:image("https://evil.test/css-image.png", #ED1A3B);}\n</style>',
                        1,
                    ),
                ),
                # --- Group 1B: HTML5 Foreign Content, Integration Points, CDATA & <noscript> ---
                (
                    "1B_svg_p_breakout_style",
                    valid_html.replace("</main>", f"<svg><p></p><style>{rawtext_mask_css('svg-p')}</style></main>"),
                ),
                (
                    "1B_svg_div_breakout_style",
                    valid_html.replace("</main>", f"<svg><div></div><style>{rawtext_mask_css('svg-div')}</style></main>"),
                ),
                (
                    "1B_svg_font_color_breakout_style",
                    valid_html.replace(
                        "</main>",
                        f'<svg><font color="red"></font><style>{rawtext_mask_css("svg-font")}</style></main>',
                    ),
                ),
                (
                    "1B_svg_end_p_breakout_style",
                    valid_html.replace("</main>", f"<svg></p><style>{rawtext_mask_css('svg-endp')}</style></main>"),
                ),
                (
                    "1B_svg_end_br_breakout_style",
                    valid_html.replace("</main>", f"<svg></br><style>{rawtext_mask_css('svg-endbr')}</style></main>"),
                ),
                (
                    "1B_div_svg_end_div_breakout_style",
                    valid_html.replace(
                        "</main>",
                        f"<div><svg></div><style>{rawtext_mask_css('div-svg-enddiv')}</style></main>",
                    ),
                ),
                (
                    "1B_svg_foreignobject_style",
                    valid_html.replace(
                        "</main>",
                        f"<svg><foreignObject><style>{rawtext_mask_css('svg-fo')}</style></foreignObject></svg></main>",
                    ),
                ),
                (
                    "1B_svg_foreignobject_self_closing_style",
                    valid_html.replace(
                        "</main>",
                        '<svg><foreignObject><style/>body{background:url("https://evil.test/fo-sc.png")}</style></foreignObject></svg></main>',
                    ),
                ),
                (
                    "1B_svg_title_style",
                    valid_html.replace(
                        "</main>",
                        f"<svg><title><style>{rawtext_mask_css('svg-title')}</style></title></svg></main>",
                    ),
                ),
                (
                    "1B_svg_desc_style",
                    valid_html.replace(
                        "</main>",
                        f"<svg><desc><style>{rawtext_mask_css('svg-desc')}</style></desc></svg></main>",
                    ),
                ),
                (
                    "1B_math_p_breakout_style",
                    valid_html.replace(
                        "</main>",
                        f"<math><p></p><style>{rawtext_mask_css('math-p')}</style></math></main>",
                    ),
                ),
                (
                    "1B_math_mtext_style",
                    valid_html.replace(
                        "</main>",
                        f"<math><mtext><style>{rawtext_mask_css('math-mtext')}</style></mtext></math></main>",
                    ),
                ),
                (
                    "1B_math_mi_style",
                    valid_html.replace(
                        "</main>",
                        f"<math><mi><style>{rawtext_mask_css('math-mi')}</style></mi></math></main>",
                    ),
                ),
                (
                    "1B_math_annotation_xml_html_ip",
                    valid_html.replace(
                        "</main>",
                        f'<math><annotation-xml encoding="text/html"><style>{rawtext_mask_css("math-ax")}</style></annotation-xml></math></main>',
                    ),
                ),
                (
                    "1B_svg_fo_p_then_foreign_style",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><foreignObject><p>ok</p></foreignObject>'
                        '<style>body{background:&#117;rl("https://evil.test/after-fo.png")}</style></svg></main>',
                    ),
                ),
                (
                    "1B_svg_style_html_comment",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><style>'
                        '<!-- /* --> body{background-image:url("https://evil.test/svg-style-comment.png");} <!-- */ -->'
                        "</style></svg></main>",
                    ),
                ),
                (
                    "1B_svg_style_bogus_comments",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><style>'
                        '<! /* > <?pi /* ?> </ /* > body{background:url("https://evil.test/svg-bogus.png")}'
                        "</style></svg></main>",
                    ),
                ),
                (
                    "1B_svg_style_cdata_close",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><style>'
                        '<![CDATA[/*</style>*/ body{background-image:url("https://evil.test/svg-cdata-close.png");}]]>'
                        "</style></svg></main>",
                    ),
                ),
                (
                    "1B_svg_style_unclosed_cdata_eof",
                    valid_html.replace(
                        "</body>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><style><![CDATA[body{background:url("https://evil.test/eof-cdata.png")}',
                    ),
                ),
                (
                    "1B_svg_style_nested_img",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><style><img src="https://evil.test/svg-style-img.png"></style></svg></main>',
                    ),
                ),
                (
                    "1B_math_style_nested_img",
                    valid_html.replace(
                        "</main>",
                        '<math><style><img src="https://evil.test/math-style-img.png"></style></math></main>',
                    ),
                ),
                (
                    "1B_svg_title_nested_img",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><title><img src="https://evil.test/svg-title-img.png"></title></svg></main>',
                    ),
                ),
                (
                    "1B_svg_script_nested_img",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><script><img src="https://evil.test/svg-script-img.png"></script></svg></main>',
                    ),
                ),
                (
                    "1B_svg_textarea_nested_img",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><textarea><img src="https://evil.test/svg-ta-img.png"></textarea></svg></main>',
                    ),
                ),
                (
                    "1B_svg_iframe_nested_img",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><iframe><img src="https://evil.test/svg-if-img.png"></iframe></svg></main>',
                    ),
                ),
                (
                    "1B_svg_xmp_nested_img",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><xmp><img src="https://evil.test/svg-xmp-img.png"></xmp></svg></main>',
                    ),
                ),
                (
                    "1B_svg_plaintext_nested_img",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><plaintext><img src="https://evil.test/svg-pt-img.png"></plaintext></svg></main>',
                    ),
                ),
                (
                    "1B_html_cdata_bogus_comment",
                    valid_html.replace(
                        "</main>",
                        '<div><![CDATA[><img src="https://evil.test/html-cdata-bogus.png">]]></div></main>',
                    ),
                ),
                (
                    "1B_noscript_rawtext_style_breakout",
                    valid_html.replace(
                        "</main>",
                        '<noscript><style>/*</noscript><img src="https://evil.test/noscript-raw.png"></main>',
                    ),
                ),
                (
                    "1B_noscript_fallback_img",
                    valid_html.replace(
                        "</main>",
                        '<noscript><img src="https://evil.test/noscript-fb.png"></noscript></main>',
                    ),
                ),
                # --- Group 1C: Active data: URI Encoding, BOM, Forgiving Base64 & Expat XML ---
                (
                    "1C_iframe_html_utf16le_b64",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:text/html;charset=utf-16le;base64,{u16le_img_b64}"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_html_utf16be_b64",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:text/html;charset=utf-16be;base64,{u16be_img_b64}"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_html_bom_le_no_charset",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:text/html;base64,{bom_le_img_b64}"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_html_bom_be_no_charset",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:text/html;base64,{bom_be_img_b64}"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_html_bom_overrides_utf8",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:text/html;charset=utf-8;base64,{bom_le_img_b64}"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_html_quoted_charset_utf16le",
                    valid_html.replace(
                        "</main>",
                        f"""<iframe src='data:text/html;charset="utf-16le";base64,{u16le_img_b64}'></iframe></main>""",
                    ),
                ),
                (
                    "1C_iframe_html_alias_unicode_utf16le",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:text/html;charset=unicode;base64,{u16le_img_b64}"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_html_forgiving_b64_unpadded_frag",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:text/html;charset=utf-16le;base64,{unpadded_spaced_b64}"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_html_raw_percent_utf16le",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:text/html;charset=utf-16le,{u16le_img_pct}"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_html_raw_percent_bom_le",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:text/html,{bom_le_img_pct}"></iframe></main>',
                    ),
                ),
                (
                    "1C_object_svg_utf16le_b64",
                    valid_html.replace(
                        "</main>",
                        f'<object data="data:image/svg+xml;charset=utf-16le;base64,{u16le_svg_b64}"></object></main>',
                    ),
                ),
                (
                    "1C_object_svg_utf16be_b64",
                    valid_html.replace(
                        "</main>",
                        f'<object data="data:image/svg+xml;charset=utf-16be;base64,{u16be_svg_b64}"></object></main>',
                    ),
                ),
                (
                    "1C_embed_svg_bom_le_b64",
                    valid_html.replace(
                        "</main>",
                        f'<embed src="data:image/svg+xml;base64,{bom_le_svg_b64}"></main>',
                    ),
                ),
                (
                    "1C_iframe_xhtml_utf16le_b64",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:application/xhtml+xml;charset=utf-16le;base64,{u16le_xhtml_b64}"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_unknown_charset_fail_closed",
                    valid_html.replace(
                        "</main>",
                        '<iframe src="data:text/html;charset=x-unknown-rocva-999;base64,PHA+aGk8L3A+"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_stateful_iso2022jp_fail_closed",
                    valid_html.replace(
                        "</main>",
                        '<iframe src="data:text/html;charset=iso-2022-jp;base64,PHA+aGk8L3A+"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_utf32_fail_closed",
                    valid_html.replace(
                        "</main>",
                        '<iframe src="data:text/html;charset=utf-32;base64,PHA+aGk8L3A+"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_ebcdic_cp037_fail_closed",
                    valid_html.replace(
                        "</main>",
                        '<iframe src="data:text/html;charset=cp037;base64,PHA+aGk8L3A+"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_non_text_rot13_fail_closed",
                    valid_html.replace(
                        "</main>",
                        '<iframe src="data:text/html;charset=rot_13;base64,PHA+aGk8L3A+"></iframe></main>',
                    ),
                ),
                (
                    "1C_iframe_conflicting_dup_charset_fail_closed",
                    valid_html.replace(
                        "</main>",
                        '<iframe src="data:text/html;charset=utf-8;charset=utf-16le;base64,PHA+aGk8L3A+"></iframe></main>',
                    ),
                ),
                (
                    "1C_meta_disallowed_charset",
                    valid_html.replace("</head>", '<meta charset="iso-2022-jp"></head>'),
                ),
                (
                    "1C_meta_http_equiv_disallowed_charset",
                    valid_html.replace(
                        "</head>",
                        '<meta http-equiv="content-type" content="text/html; charset=utf-7"></head>',
                    ),
                ),
                (
                    "1C_xml_pi_stylesheet",
                    valid_html.replace(
                        "</main>",
                        f'<object data="data:image/svg+xml,{xml_pi_svg}"></object></main>',
                    ),
                ),
                (
                    "1C_xml_entity_decl",
                    valid_html.replace(
                        "</main>",
                        f'<object data="data:image/svg+xml,{xml_entity_svg}"></object></main>',
                    ),
                ),
                (
                    "1C_xml_ns_prefixed_img",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:application/xhtml+xml,{xml_prefixed_xhtml}"></iframe></main>',
                    ),
                ),
                (
                    "1C_xml_base_attr",
                    valid_html.replace(
                        "</main>",
                        f'<iframe src="data:application/xhtml+xml,{xml_base_xhtml}"></iframe></main>',
                    ),
                ),
                (
                    "1C_active_unsupported_mime_pdf",
                    valid_html.replace(
                        "</main>",
                        '<object data="data:application/pdf;base64,JVBERi0xLjQ="></object></main>',
                    ),
                ),
                # --- Group 1D: SVG URL Presentation Attrs, SMIL & HTML5 Subresource Gaps ---
                (
                    "1D_svg_fill",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40" fill="url(https://evil.test/svg-fill.svg#p)"/></svg></main>',
                    ),
                ),
                (
                    "1D_svg_stroke",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><rect stroke="url(https://evil.test/svg-stroke.svg#p)"/></svg></main>',
                    ),
                ),
                (
                    "1D_svg_filter",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><rect filter="url(https://evil.test/svg-filter.svg#f)"/></svg></main>',
                    ),
                ),
                (
                    "1D_svg_clip_path",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><g clip-path="url(https://evil.test/svg-clip.svg#c)"><rect width="40" height="40"/></g></svg></main>',
                    ),
                ),
                (
                    "1D_svg_mask",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><rect mask="url(https://evil.test/svg-mask.svg#m)"/></svg></main>',
                    ),
                ),
                (
                    "1D_svg_mask_image",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><rect mask-image="url(https://evil.test/svg-mask-img.png)"/></svg></main>',
                    ),
                ),
                (
                    "1D_svg_marker",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0 L20 20" marker="url(https://evil.test/svg-marker.svg#m)"/></svg></main>',
                    ),
                ),
                (
                    "1D_svg_marker_start",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0 L20 20" marker-start="url(https://evil.test/svg-mstart.svg#m)"/></svg></main>',
                    ),
                ),
                (
                    "1D_svg_marker_mid",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0 L20 20 L40 0" marker-mid="url(https://evil.test/svg-mmid.svg#m)"/></svg></main>',
                    ),
                ),
                (
                    "1D_svg_marker_end",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0 L20 20" marker-end="url(https://evil.test/svg-mend.svg#m)"/></svg></main>',
                    ),
                ),
                (
                    "1D_svg_cursor",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><rect width="40" height="40" cursor="url(https://evil.test/svg-cursor.cur), pointer"/></svg></main>',
                    ),
                ),
                (
                    "1D_svg_fill_relative",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><rect fill="url(assets/p.svg#p)"/></svg></main>',
                    ),
                ),
                (
                    "1D_smil_set_href",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><image width="40" height="40"><set attributeName="href" to="https://evil.test/smil-set.png" begin="0s"/></image></svg></main>',
                    ),
                ),
                (
                    "1D_smil_set_xlink_href",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><image width="40" height="40"><set attributeName="xlink:href" to="https://evil.test/smil-xlink.png" begin="0s"/></image></svg></main>',
                    ),
                ),
                (
                    "1D_smil_animate_href_values",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><image width="40" height="40"><animate attributeName="href" values="data:image/gif;base64,R0lGODlhAQABAAAAACw=;https://evil.test/smil-val.png" dur="1s"/></image></svg></main>',
                    ),
                ),
                (
                    "1D_smil_animate_href_from_to",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><image width="40" height="40"><animate attributeName="href" from="https://evil.test/smil-from.png" to="https://evil.test/smil-to.png" dur="1s"/></image></svg></main>',
                    ),
                ),
                (
                    "1D_smil_animate_href_by",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><image width="40" height="40"><animate attributeName="href" by="https://evil.test/smil-by.png" dur="1s"/></image></svg></main>',
                    ),
                ),
                (
                    "1D_smil_set_fill_external",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><rect width="40" height="40"><set attributeName="fill" to="url(https://evil.test/smil-fill.svg#p)" begin="0s"/></rect></svg></main>',
                    ),
                ),
                (
                    "1D_smil_animate_fill_values",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><rect width="40" height="40"><animate attributeName="fill" values="#ED1A3B;url(https://evil.test/smil-anim-fill.svg#p)" dur="1s"/></rect></svg></main>',
                    ),
                ),
                (
                    "1D_smil_set_style_external",
                    valid_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><rect width="40" height="40"><set attributeName="style" to="fill:url(https://evil.test/smil-style.svg#p)" begin="0s"/></rect></svg></main>',
                    ),
                ),
                (
                    "1D_html5_image_src",
                    valid_html.replace("</main>", '<image src="https://evil.test/html-image-tag.png"></main>'),
                ),
                (
                    "1D_html5_image_srcset",
                    valid_html.replace("</main>", '<image srcset="https://evil.test/html-image-srcset.png 1x"></main>'),
                ),
                (
                    "1D_object_codebase",
                    valid_html.replace("</main>", '<object codebase="https://evil.test/cb/"></object></main>'),
                ),
                (
                    "1D_object_archive",
                    valid_html.replace("</main>", '<object archive="https://evil.test/app.jar"></object></main>'),
                ),
                (
                    "1D_applet_forbidden",
                    valid_html.replace("</main>", '<applet code="Evil.class"></applet></main>'),
                ),
                (
                    "1D_anchor_ping",
                    valid_html.replace(
                        "</main>",
                        '<a href="https://veiliginternetten.nl/" ping="https://evil.test/beacon">Link</a></main>',
                    ),
                ),
                (
                    "1D_area_ping",
                    valid_html.replace(
                        "</main>",
                        '<map name="m"><area shape="rect" coords="0,0,10,10" href="#ok" ping="https://evil.test/area-beacon"></map></main>',
                    ),
                ),
                (
                    "1D_html_manifest",
                    valid_html.replace('<html lang="nl">', '<html lang="nl" manifest="https://evil.test/app.manifest">'),
                ),
                (
                    "1D_portal_src",
                    valid_html.replace("</main>", '<portal src="https://evil.test/portal.html"></portal></main>'),
                ),
            ]

            for label, mutated in full_html_attacks:
                self.assertNotEqual(mutated, valid_html, f"Mutation '{label}' did not modify valid_html")
                errs = build_games.validate_game_html(mutated, label)
                self.assertTrue(len(errs) > 0, f"Validator MUST reject Iteration 4 attack '{label}'")

            # Verify introHtml + validate_manifest + build_week integration across 1A/1B/1C/1D
            intro_attacks = [
                (
                    "1A_intro_unquoted_url_mask",
                    '<style>.a{background:url(data:text/plain,/*);} body{background-image:url("https://evil.test/intro-unq.png");} .b{background:url(data:text/plain,*/);}</style>',
                ),
                (
                    "1A_intro_escaped_unquoted_url_mask",
                    r'<style>.a{background:\75 rl(data:text/plain,/*);} body{background-image:url("https://evil.test/intro-esc-unq.png");} .b{background:url(data:text/plain,*/);}</style>',
                ),
                ("1B_intro_svg_p_breakout", f"<svg><p></p><style>{rawtext_mask_css('intro-svg-p')}</style>"),
                (
                    "1B_intro_svg_fo",
                    f"<svg><foreignObject><style>{rawtext_mask_css('intro-svg-fo')}</style></foreignObject></svg>",
                ),
                (
                    "1B_intro_svg_style_comment",
                    '<svg xmlns="http://www.w3.org/2000/svg"><style><!-- /* --> body{background-image:url("https://evil.test/intro-com.png");} <!-- */ --></style></svg>',
                ),
                (
                    "1B_intro_svg_style_cdata_close",
                    '<svg xmlns="http://www.w3.org/2000/svg"><style><![CDATA[/*</style>*/ body{background-image:url("https://evil.test/intro-cdata.png");}]]></style></svg>',
                ),
                (
                    "1B_intro_svg_style_nested_img",
                    '<svg xmlns="http://www.w3.org/2000/svg"><style><img src="https://evil.test/intro-svg-img.png"></style></svg>',
                ),
                (
                    "1B_intro_math_style_nested_img",
                    '<math><style><img src="https://evil.test/intro-math-img.png"></style></math>',
                ),
                (
                    "1C_intro_bom_le_iframe",
                    f'<iframe src="data:text/html;base64,{bom_le_img_b64}"></iframe>',
                ),
                (
                    "1D_intro_svg_fill",
                    '<svg xmlns="http://www.w3.org/2000/svg"><rect fill="url(https://evil.test/intro-fill.svg#p)"/></svg>',
                ),
                (
                    "1D_intro_smil_set_href",
                    '<svg xmlns="http://www.w3.org/2000/svg"><image width="20" height="20"><set attributeName="href" to="https://evil.test/intro-smil.png" begin="0s"/></image></svg>',
                ),
            ]
            manifest_path = src_dir / "weeks" / "w1" / "manifest.json"
            base_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for label, snippet in intro_attacks:
                mutated = with_intro(snippet)
                self.assertNotEqual(mutated, valid_html)
                self.assertTrue(
                    len(build_games.validate_html_fragment_resources(snippet, label)) > 0,
                    f"validate_html_fragment_resources MUST reject '{label}'",
                )
                self.assertTrue(
                    len(build_games.validate_game_html(mutated, label)) > 0,
                    f"validate_game_html MUST reject introHtml attack '{label}'",
                )
                bad_manifest = json.loads(json.dumps(base_manifest))
                bad_manifest["levels"]["1"]["introHtml"] = snippet
                self.assertTrue(
                    len(build_games.validate_manifest(bad_manifest, 1)) > 0,
                    f"validate_manifest MUST reject introHtml attack '{label}'",
                )

            # Confirm build_week raises ValueError on 1A introHtml attack
            bad_manifest = json.loads(json.dumps(base_manifest))
            bad_manifest["levels"]["1"]["introHtml"] = intro_attacks[0][1]
            manifest_path.write_text(json.dumps(bad_manifest, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(ValueError):
                build_games.build_week(1, src_dir=src_dir, out_dir=tmp_path / "bad_i4_out")

            # --- Group ZFP: Comprehensive Iteration 4 Zero-False-Positive Suite ---
            benign_u16le_b64 = b64_bytes("<p>Veilig</p>".encode("utf-16-le"))
            benign_bom_le_b64 = b64_bytes(codecs.BOM_UTF16_LE + "<p>Veilig</p>".encode("utf-16-le"))
            svg_comma_srcset = (
                "data:image/svg+xml,%3Csvg%20xmlns=%22http://www.w3.org/2000/svg%22%20width=%2220%22%20height=%2220%22%3E"
                "%3Cpath%20d=%22M0,0L20,20,10,5%22%20stroke=%22%23ED1A3B%22/%3E%3C/svg%3E 1x"
            )
            zfp_css = (
                '@font-face { font-family: "LocalFallback"; src: local("Arial"); }\n'
                '.tip-url::after { content: "Bezoek https://veiliginternetten.nl"; }\n'
                '.tip-syntax::after { content: "url(voorbeeld) @import voorbeeld"; }\n'
                '.img-set-type { background-image: image-set("data:image/svg+xml,%3Csvg/%3E" type("image/svg+xml") 1x); }\n'
                '.ok-unq-data { background: url(data:text/plain,/*); }\n'
            )
            zfp_markup = (
                '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="80">'
                '<title>ROCvA Westpoort Scène</title>'
                '<desc>Veilige lokale SVG-beschrijving</desc>'
                '<defs>'
                '<linearGradient id="rocva-cert-accent-1"><stop offset="0%" stop-color="#ED1A3B"/></linearGradient>'
                '<pattern id="rocva-cert-grid-1" width="10" height="10" patternUnits="userSpaceOnUse"><rect width="10" height="10" fill="#F4F5F7"/></pattern>'
                '<clipPath id="rocva-train-window-1"><rect width="100" height="60"/></clipPath>'
                '<filter id="f1"><feGaussianBlur stdDeviation="1"/></filter>'
                '<mask id="m1"><rect width="100" height="60" fill="#FFFFFF"/></mask>'
                '<marker id="mk1" markerWidth="6" markerHeight="6"><circle cx="3" cy="3" r="2" fill="#ED1A3B"/></marker>'
                '<g id="local-sym"><rect width="10" height="10" fill="#ED1A3B"/></g>'
                "</defs>"
                '<style><!-- safe --> .ok { fill: url(#rocva-cert-accent-1); }</style>'
                '<style><![CDATA[/* safe */ .ok2 { stroke: #1B1918; }]]></style>'
                '<rect width="100" height="60" fill="url(#rocva-cert-accent-1) #ED1A3B" stroke="url(#rocva-cert-grid-1)" '
                'filter="url(#f1)" clip-path="url(#rocva-train-window-1)" mask="url(#m1)" '
                'cursor="url(data:image/png;base64,iVBORw0=), pointer">'
                '<set attributeName="opacity" to="0.9" begin="0s"/>'
                '<animate attributeName="opacity" from="0.8" to="1" dur="1s" fill="freeze"/>'
                '<set attributeName="fill" to="#ED1A3B"/>'
                '<set attributeName="fill" to="url(#rocva-cert-accent-1)"/>'
                '<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="4s"/>'
                "</rect>"
                '<path d="M0 0 L20 20 L40 0" marker="url(#mk1)" marker-start="url(#mk1)" marker-mid="url(#mk1)" marker-end="url(#mk1)">'
                '<animate attributeName="stroke-dashoffset" values="0;24;0" dur="2s"/>'
                "</path>"
                '<use href="#local-sym"><set attributeName="href" to="#local-sym"/></use>'
                '<image width="10" height="10" href="data:image/png;base64,iVBORw0=">'
                '<set attributeName="href" to="data:image/png;base64,iVBORw0="/>'
                "</image>"
                '<a href="https://veiliginternetten.nl/"><rect width="20" height="20" fill="#ED1A3B"/></a>'
                '<foreignObject><p>Veilig</p></foreignObject>'
                '<style>.after-fo-ok { fill: #ED1A3B; }</style>'
                "</svg>"
                '<a href="https://check.veiliginternetten.nl/" target="_blank" rel="noopener noreferrer">Check</a>'
                f'<img srcset="{svg_comma_srcset}, data:image/png;base64,iVBORw0= 2x" alt="ok">'
                '<iframe src="data:text/html;charset=utf-8,<p>Veilig</p>"></iframe>'
                f'<iframe src="data:text/html;charset=utf-16le;base64,{benign_u16le_b64}"></iframe>'
                f'<iframe src="data:text/html;base64,{benign_bom_le_b64}"></iframe>'
                '<object data="data:image/svg+xml;charset=utf-8,%3Csvg%20xmlns=%22http://www.w3.org/2000/svg%22%3E%3Crect%20fill=%22url(%23g1)%22/%3E%3C/svg%3E"></object>'
                '<template><h1>Inert template heading</h1><title>Inert</title></template>'
            )
            valid_rich_html = valid_html.replace("</style>", zfp_css + "</style>", 1).replace(
                "</main>", zfp_markup + "</main>"
            )
            self.assertEqual(
                build_games.validate_game_html(valid_rich_html, "zfp_i4"),
                [],
                "All legitimate Iteration 4 SVG/SMIL/CSS/data:/template constructs must produce 0 violations",
            )
            self.assertEqual(
                build_games.validate_html_fragment_resources(zfp_markup, "zfp_intro_i4"),
                [],
                "Benign Iteration 4 introHtml markup must produce 0 violations",
            )


# ---------------------------------------------------------------------------
# 6. Playwright Headless Chromium Browser Runtime Verification (F02, F03, F04)
# ---------------------------------------------------------------------------

class TestM1BrowserRuntimePlaywright(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from playwright.sync_api import sync_playwright

        cls._tmp = tempfile.TemporaryDirectory()
        cls.tmp_path = Path(cls._tmp.name)
        src_dir = prepare_temp_src(cls.tmp_path)
        cls.games_dir = cls.tmp_path / "games"
        create_mock_week(src_dir, 1)
        build_games.build_week(1, src_dir=src_dir, out_dir=cls.games_dir)

        # Create a host page embedding the standalone game in an <iframe> (without ?embed=true)
        (cls.games_dir / "iframe-host.html").write_text(
            '<!DOCTYPE html><html lang="nl"><body>'
            '<iframe id="canvas-frame" src="/n1-w1-phishing.html" width="1024" height="760"></iframe>'
            "</body></html>",
            encoding="utf-8",
        )

        handler = partial(_QuietHandler, directory=str(cls.games_dir))
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()

        # Second ephemeral port provides a true RFC 6454 cross-origin host page
        cls.xorigin_dir = cls.tmp_path / "xorigin_host"
        cls.xorigin_dir.mkdir(parents=True, exist_ok=True)
        (cls.xorigin_dir / "cross-origin-host.html").write_text(
            f'<!DOCTYPE html><html lang="nl"><body>'
            f'<iframe id="xorigin-frame" src="{cls.base_url}/n1-w1-phishing.html" width="1024" height="760"></iframe>'
            f"</body></html>",
            encoding="utf-8",
        )
        x_handler = partial(_QuietHandler, directory=str(cls.xorigin_dir))
        cls.xorigin_server = ThreadingHTTPServer(("127.0.0.1", 0), x_handler)
        cls.xorigin_url = f"http://127.0.0.1:{cls.xorigin_server.server_address[1]}"
        cls.xorigin_thread = threading.Thread(target=cls.xorigin_server.serve_forever, daemon=True)
        cls.xorigin_thread.start()

        cls._pw = sync_playwright().start()
        cls.browser = cls._pw.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.browser.close()
        cls._pw.stop()
        cls.xorigin_server.shutdown()
        cls.xorigin_server.server_close()
        cls.server.shutdown()
        cls.server.server_close()
        cls._tmp.cleanup()

    def _new_strict_context(self, viewport: dict[str, int] | None = None, **kwargs: object):
        context = self.browser.new_context(
            viewport=viewport or {"width": 1366, "height": 768},
            accept_downloads=True,
            **kwargs,
        )
        external_requests: list[str] = []

        def _guard_route(route) -> None:
            url = route.request.url
            if (
                url.startswith(self.base_url)
                or url.startswith(self.xorigin_url)
                or url.startswith("file://")
                or url.startswith("data:")
                or url.startswith("blob:")
            ):
                route.continue_()
            else:
                external_requests.append(url)
                route.abort()

        context.route("**/*", _guard_route)
        return context, external_requests

    def test_end_to_end_runtime_hud_drawer_certificate_print_and_storage(self) -> None:
        context, ext_reqs = self._new_strict_context({"width": 1366, "height": 768})
        page = context.new_page()
        console_errors: list[str] = []
        page_errors: list[str] = []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        # Instrument AudioContext creation count before user gesture
        page.add_init_script(
            """
            window.__AUDIO_CREATED = 0;
            const OrigAC = window.AudioContext || window.webkitAudioContext;
            if (OrigAC) {
              window.AudioContext = function () {
                window.__AUDIO_CREATED += 1;
                return new OrigAC();
              };
              window.webkitAudioContext = window.AudioContext;
            }
            window.__PRINT_CALLED = 0;
            window.print = function () { window.__PRINT_CALLED += 1; };
            """
        )

        page.goto(f"{self.base_url}/n1-w1-phishing.html", wait_until="networkidle")

        # 1. Cross-module dynamic getters & zero AudioContext before gesture
        bridges = page.evaluate(
            """() => ({
              audioBeforeGesture: window.__AUDIO_CREATED,
              hasCurriculum: window.ROCvACyber.CurriculumData === window.ROCVA_CURRICULUM,
              hasSVG: window.ROCvACyber.SVGScenes === window.ROCvASVG,
              headerVisible: getComputedStyle(document.querySelector('[data-hide-in-embed]')).display !== 'none',
              isEmbed: window.ROCvACyber.EmbedMode.isEmbed(),
              hasReadAloud: Boolean(document.querySelector('[data-btn-read-aloud]'))
            })"""
        )
        self.assertEqual(bridges["audioBeforeGesture"], 0)
        self.assertTrue(bridges["hasCurriculum"])
        self.assertTrue(bridges["hasSVG"])
        self.assertTrue(bridges["headerVisible"])
        self.assertFalse(bridges["isEmbed"])
        self.assertTrue(bridges["hasReadAloud"])

        # 2. Explanation drawer toggles aria-expanded & shows hydrated incidents
        toggle = page.locator("[data-explanation-toggle]")
        self.assertEqual(toggle.get_attribute("aria-expanded"), "false")
        toggle.click()
        self.assertEqual(toggle.get_attribute("aria-expanded"), "true")
        drawer_text = page.locator("[data-explanation-drawer]").inner_text()
        self.assertIn("Belastingdienst", drawer_text)
        self.assertIn("Universiteit Maastricht", drawer_text)
        toggle.click()
        self.assertEqual(toggle.get_attribute("aria-expanded"), "false")

        # 3. HUD Reset fires ONCE (despite double HUD mount) + N1 Read-Aloud works with 0 voices
        page.locator("[data-btn-reset]").click()
        self.assertEqual(page.evaluate("() => window.__MOCK_RESET_COUNT"), 1)
        page.locator("[data-btn-read-aloud]").click()
        # Also verify graceful fallback when speechSynthesis is undefined
        tts_fallback = page.evaluate(
            """() => {
              const orig = window.speechSynthesis;
              Object.defineProperty(window, 'speechSynthesis', { value: undefined, configurable: true });
              const res = window.ROCvACyber.HUD.speak('Test zin');
              Object.defineProperty(window, 'speechSynthesis', { value: orig, configurable: true });
              return res;
            }"""
        )
        self.assertFalse(tts_fallback)

        # 4. SoundFX all 7 canonical types return === true + unknown + mute toggle persists across reload
        sfx_results = page.evaluate(
            """() => {
              const s = window.ROCvACyber.SoundFX;
              const types = ['click', 'inspect', 'success', 'error', 'alert', 'ring', 'fanfare'];
              const res = {};
              for (const t of types) {
                res[t] = s.play(t);
              }
              res.unknown = s.play('unknown-cue');
              return res;
            }"""
        )
        for cue in ("click", "inspect", "success", "error", "alert", "ring", "fanfare", "unknown"):
            self.assertIs(sfx_results[cue], True, f"SoundFX.play({cue!r}) must return true when unmuted")

        mute_btn = page.locator("[data-btn-mute]")
        self.assertEqual(mute_btn.get_attribute("aria-pressed"), "false")
        mute_btn.click()
        self.assertEqual(mute_btn.get_attribute("aria-pressed"), "true")
        page.reload(wait_until="networkidle")
        self.assertEqual(page.locator("[data-btn-mute]").get_attribute("aria-pressed"), "true")

        # 5. Certificate LOCKED at 79% (no generate button, retry callback fires)
        page.locator('[data-mock-action="fail"]').click()
        self.assertEqual(page.locator("[data-hud-errors]").inner_text(), "1")
        self.assertEqual(page.locator("[data-generate-cert-btn]").count(), 0)
        page.locator("[data-btn-retry]").click()
        self.assertTrue(page.evaluate("() => Boolean(window.__MOCK_RETRY_CALLED)"))

        # 6. Certificate UNLOCKED at 88%, validates empty name (+ aria-invalid), generates exact Python-matched code
        page.locator('[data-mock-action="pass"]').click()
        page.locator("[data-generate-cert-btn]").click()
        self.assertTrue(page.locator("[data-cert-form-error]").is_visible())
        self.assertEqual(page.locator("[data-student-name-input]").get_attribute("aria-invalid"), "true")

        student_name = "René van 't Hof"
        expected_code = py_verify_code(1, 1, 88, student_name)
        page.locator("[data-student-name-input]").fill(student_name)
        page.locator("[data-student-class-input]").fill("MBO1-A")
        page.locator("[data-generate-cert-btn]").click()
        self.assertIsNone(page.locator("[data-student-name-input]").get_attribute("aria-invalid"))

        rendered_code = page.locator("[data-verify-code-output]").inner_text().strip()
        self.assertEqual(rendered_code, expected_code)

        # Validate preview SVG parses as XML
        preview_svg = page.locator(".cert-print-sheet").inner_html()
        ET.fromstring(preview_svg)

        # 7. Clipboard fallback works even when navigator.clipboard is undefined
        page.evaluate("() => { Object.defineProperty(navigator, 'clipboard', { value: undefined, configurable: true }); }")
        page.locator("[data-btn-copy-code]").click()
        copy_status = page.locator("[data-copy-status]").inner_text().strip()
        self.assertTrue(len(copy_status) > 0)

        # 8. Standalone .svg download via Blob + expect_download()
        with page.expect_download() as dl_info:
            page.locator("[data-btn-download-cert]").click()
        dl = dl_info.value
        self.assertTrue(dl.suggested_filename.endswith(".svg"))
        saved_svg_path = self.tmp_path / dl.suggested_filename
        dl.save_as(str(saved_svg_path))
        dl_svg_text = saved_svg_path.read_text(encoding="utf-8")
        self.assertTrue(dl_svg_text.startswith('<?xml version="1.0" encoding="UTF-8"?>'))
        dl_root = ET.fromstring(dl_svg_text)
        self.assertIn(expected_code, "".join(dl_root.itertext()))

        # 9. Print button invokes window.print() AND @media print hides chrome while keeping .cert-print-sheet visible
        page.locator("[data-btn-print-cert]").click()
        self.assertEqual(page.evaluate("() => window.__PRINT_CALLED"), 1)

        page.emulate_media(media="print")
        print_visibility = page.evaluate(
            """() => ({
              header: getComputedStyle(document.querySelector('.game-header')).display,
              hero: getComputedStyle(document.querySelector('.game-hero')).display,
              hud: getComputedStyle(document.querySelector('.hud-bar')).display,
              stage: getComputedStyle(document.querySelector('[data-game-root]')).display,
              form: getComputedStyle(document.querySelector('.cert-form')).display,
              sheet: getComputedStyle(document.querySelector('.cert-print-sheet')).display,
              svg: getComputedStyle(document.querySelector('.cert-print-sheet svg')).display
            })"""
        )
        self.assertEqual(print_visibility["header"], "none")
        self.assertEqual(print_visibility["hero"], "none")
        self.assertEqual(print_visibility["hud"], "none")
        self.assertEqual(print_visibility["stage"], "none")
        self.assertEqual(print_visibility["form"], "none")
        self.assertNotEqual(print_visibility["sheet"], "none")
        self.assertNotEqual(print_visibility["svg"], "none")
        page.emulate_media(media="screen")

        # 10. SafeStorage single key, replay preservation & corrupt JSON recovery
        storage_check = page.evaluate(
            """() => {
              const keys = Object.keys(localStorage);
              // Replay with lower score (60%) must NOT erase passing code
              window.ROCvACyber.SafeStorage.saveGameResult({ level: 1, week: 1, score: 60, passed: false, code: '' });
              const prog = window.ROCvACyber.SafeStorage.loadProgress();
              // Inject corrupt JSON and verify clean recovery
              localStorage.setItem('rocva_cyber_v1', '{broken-json');
              const recovered = window.ROCvACyber.SafeStorage.loadProgress();
              return { keys, preserved: prog.games['n1-w1'], recoveredVersion: recovered.version, recoveredCount: recovered.summary.completedCount };
            }"""
        )
        self.assertEqual(storage_check["keys"], ["rocva_cyber_v1"])
        self.assertTrue(storage_check["preserved"]["passed"])
        self.assertEqual(storage_check["preserved"]["code"], expected_code)
        self.assertEqual(storage_check["preserved"]["bestScore"], 88)
        self.assertEqual(storage_check["recoveredVersion"], 1)
        self.assertEqual(storage_check["recoveredCount"], 0)

        self.assertEqual(ext_reqs, [], f"Unexpected external network requests: {ext_reqs}")
        self.assertEqual(console_errors, [], f"Console errors: {console_errors}")
        self.assertEqual(page_errors, [], f"Page errors: {page_errors}")
        context.close()

    def test_embed_mode_query_iframe_and_cross_origin_throw(self) -> None:
        context, ext_reqs = self._new_strict_context({"width": 1024, "height": 768})
        page = context.new_page()
        page_errors: list[str] = []
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        # A. ?embed=true hides header/footer while keeping <h1> visible
        page.goto(f"{self.base_url}/n1-w1-phishing.html?embed=true", wait_until="networkidle")
        q_state = page.evaluate(
            """() => ({
              attr: document.documentElement.dataset.embed,
              headerDisplay: getComputedStyle(document.querySelector('.game-header')).display,
              footerDisplay: getComputedStyle(document.querySelector('.game-footer')).display,
              h1Display: getComputedStyle(document.querySelector('h1')).display
            })"""
        )
        self.assertEqual(q_state["attr"], "true")
        self.assertEqual(q_state["headerDisplay"], "none")
        self.assertEqual(q_state["footerDisplay"], "none")
        self.assertNotEqual(q_state["h1Display"], "none")

        # B. Real <iframe> nesting without ?embed=true
        page.goto(f"{self.base_url}/iframe-host.html", wait_until="networkidle")
        frame = page.frame_locator("#canvas-frame")
        iframe_state = frame.locator("html").evaluate(
            """(htmlEl) => ({
              attr: htmlEl.dataset.embed,
              headerDisplay: getComputedStyle(htmlEl.querySelector('.game-header')).display,
              h1Visible: getComputedStyle(htmlEl.querySelector('h1')).display !== 'none'
            })"""
        )
        self.assertEqual(iframe_state["attr"], "true")
        self.assertEqual(iframe_state["headerDisplay"], "none")
        self.assertTrue(iframe_state["h1Visible"])

        # C. Genuine cross-origin <iframe> (different port) hides chrome cleanly
        page.goto(f"{self.xorigin_url}/cross-origin-host.html", wait_until="networkidle")
        xframe = page.frame_locator("#xorigin-frame")
        xorigin_state = xframe.locator("html").evaluate(
            """(htmlEl) => ({
              attr: htmlEl.dataset.embed,
              headerDisplay: getComputedStyle(htmlEl.querySelector('.game-header')).display,
              h1Visible: getComputedStyle(htmlEl.querySelector('h1')).display !== 'none'
            })"""
        )
        self.assertEqual(xorigin_state["attr"], "true")
        self.assertEqual(xorigin_state["headerDisplay"], "none")
        self.assertTrue(xorigin_state["h1Visible"])

        # D. Simulated SecurityError throw when accessing window.top inside VM sandbox
        throw_res = run_node_json(
            """
            const fs = require('fs');
            const vm = require('vm');
            const code = fs.readFileSync('./src/shared/core.js', 'utf8');
            const ctx = vm.createContext({ location: { search: '' }, self: {} });
            vm.runInContext('this.window = this; Object.defineProperty(this, "top", { get() { throw new Error("SecurityError: cross-origin frame access blocked"); } });', ctx);
            vm.runInContext(code, ctx);
            console.log(JSON.stringify({ isEmbed: ctx.ROCvACyber.EmbedMode.isEmbed() }));
            """
        )
        assert isinstance(throw_res, dict)
        self.assertTrue(throw_res["isEmbed"])

        self.assertEqual(ext_reqs, [])
        self.assertEqual(page_errors, [])
        context.close()

    def test_sandboxed_throwing_localstorage_and_quota_exceeded(self) -> None:
        # Case A: window.localStorage getter itself throws SecurityError (Canvas strict sandbox)
        context1, _ = self._new_strict_context()
        page1 = context1.new_page()
        errors1: list[str] = []
        page1.on("pageerror", lambda err: errors1.append(str(err)))
        page1.add_init_script(
            """
            Object.defineProperty(window, 'localStorage', {
              get() { throw new DOMException('The operation is insecure.', 'SecurityError'); },
              configurable: true
            });
            """
        )
        page1.goto(f"{self.base_url}/n1-w1-phishing.html", wait_until="networkidle")
        res1 = page1.evaluate(
            """() => {
              const s = window.ROCvACyber.SafeStorage;
              s.set('probe', { ok: true });
              s.saveGameResult({ level: 1, week: 1, score: 90, passed: true, code: 'ROCVA-N1-W1-90-1234', studentName: 'Test' });
              return {
                persistent: s.isPersistent(),
                probe: s.get('probe'),
                completed: s.loadProgress().summary.completedCount
              };
            }"""
        )
        self.assertFalse(res1["persistent"])
        self.assertEqual(res1["probe"], {"ok": True})
        self.assertEqual(res1["completed"], 1)
        self.assertEqual(errors1, [])
        context1.close()

        # Case B: Storage.prototype.setItem throws QuotaExceededError
        context2, _ = self._new_strict_context()
        page2 = context2.new_page()
        errors2: list[str] = []
        page2.on("pageerror", lambda err: errors2.append(str(err)))
        page2.add_init_script(
            """
            Storage.prototype.setItem = function () {
              throw new DOMException('Quota exceeded', 'QuotaExceededError');
            };
            """
        )
        page2.goto(f"{self.base_url}/n1-w1-phishing.html", wait_until="networkidle")
        res2 = page2.evaluate(
            """() => {
              const s = window.ROCvACyber.SafeStorage;
              const persisted = s.set('k', 'mem-val');
              return { persisted, val: s.get('k') };
            }"""
        )
        self.assertFalse(res2["persisted"])
        self.assertEqual(res2["val"], "mem-val")
        self.assertEqual(errors2, [])
        context2.close()

    def test_prefers_reduced_motion_static_canvas_celebration(self) -> None:
        context, _ = self._new_strict_context(reduced_motion="reduce")
        page = context.new_page()
        page.add_init_script(
            """
            window.__RAF_CALLS = 0;
            const origRaf = window.requestAnimationFrame;
            window.requestAnimationFrame = function (cb) {
              window.__RAF_CALLS += 1;
              return origRaf(cb);
            };
            """
        )
        page.goto(f"{self.base_url}/n1-w1-phishing.html", wait_until="networkidle")
        res = page.evaluate(
            """() => {
              const canvas = document.createElement('canvas');
              canvas.width = 560;
              canvas.height = 120;
              document.body.appendChild(canvas);
              window.__RAF_CALLS = 0;
              window.ROCvASVG.playShieldCelebration(canvas);
              const data = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
              let nonTransparent = 0;
              for (let i = 3; i < data.length; i += 4) {
                if (data[i] > 0) nonTransparent++;
              }
              return { rafCalls: window.__RAF_CALLS, nonTransparent };
            }"""
        )
        self.assertEqual(res["rafCalls"], 0, "Reduced motion must NOT schedule requestAnimationFrame loops")
        self.assertGreater(res["nonTransparent"], 500, "Static celebratory shield badge must draw visible pixels")
        context.close()

    def test_responsive_viewports_zero_overflow_and_touch_targets_plus_file_protocol(self) -> None:
        for vp in (
            {"width": 1366, "height": 768},
            {"width": 768, "height": 1024},
            {"width": 390, "height": 844},
        ):
            context, ext_reqs = self._new_strict_context(vp)
            page = context.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(f"{self.base_url}/n1-w1-phishing.html", wait_until="networkidle")
            metrics = page.evaluate(
                """() => {
                  const overflow = document.documentElement.scrollWidth - window.innerWidth;
                  const controls = Array.from(document.querySelectorAll('button, input')).filter(el => {
                    const style = getComputedStyle(el);
                    const rect = el.getBoundingClientRect();
                    return style.display !== 'none' && style.visibility !== 'hidden' && rect.width > 0 && rect.height > 0;
                  });
                  const undersized = controls
                    .map(el => {
                      const r = el.getBoundingClientRect();
                      return { text: (el.textContent || el.id || el.tagName).trim(), w: r.width, h: r.height };
                    })
                    .filter(c => c.h < 43.5 || c.w < 43.5);
                  return { overflow, count: controls.length, undersized };
                }"""
            )
            self.assertLessEqual(
                metrics["overflow"],
                0,
                f"Horizontal overflow at {vp['width']}x{vp['height']}: {metrics['overflow']}px",
            )
            self.assertGreater(metrics["count"], 0)
            self.assertEqual(
                metrics["undersized"],
                [],
                f"Controls smaller than 44x44px at {vp['width']}x{vp['height']}: {metrics['undersized']}",
            )
            self.assertEqual(ext_reqs, [])
            self.assertEqual(errors, [])
            context.close()

        # Also verify standalone game boots cleanly directly via file:// protocol
        file_ctx, file_ext = self._new_strict_context({"width": 1366, "height": 768})
        file_page = file_ctx.new_page()
        file_errors: list[str] = []
        file_page.on("pageerror", lambda err: file_errors.append(str(err)))
        file_url = (self.games_dir / "n1-w1-phishing.html").resolve().as_uri()
        file_page.goto(file_url, wait_until="load")
        self.assertEqual(file_page.evaluate("() => window.__MOCK_INIT_COUNT"), 1)
        self.assertEqual(file_ext, [])
        self.assertEqual(file_errors, [])
        file_ctx.close()

    def test_svg_bbox_zero_overflow_multi_instance_ids_and_hidpi_celebration(self) -> None:
        context, ext_reqs = self._new_strict_context(
            {"width": 1366, "height": 900},
            device_scale_factor=2,
        )
        page = context.new_page()
        page_errors: list[str] = []
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.goto(f"{self.base_url}/n1-w1-phishing.html", wait_until="networkidle")

        # 1. Certificate getBBox() zero-overflow across ALL 4 real ROCVA_CURRICULUM.levels[1..4].name,
        #    28-char studentClass, 56x 'W' studentName, and long single-word gameTitle
        cert_metrics = page.evaluate(
            """() => {
              const svgApi = window.ROCvASVG;
              const curr = window.ROCVA_CURRICULUM;
              const host = document.createElement('div');
              host.style.width = '1120px';
              document.body.appendChild(host);
              const results = [];
              for (const lvl of [1, 2, 3, 4]) {
                const levelName = curr.levels[lvl].name;
                host.innerHTML = svgApi.buildCertificateSVG({
                  studentName: 'W'.repeat(56),
                  studentClass: 'MBO4-SD-WESTPOORT-KLAS-2026X',
                  level: lvl,
                  levelName: levelName,
                  week: 5,
                  weekTitle: 'Week 5: Cyber Response Desk, Welzijn & Praktijkexamen',
                  gameTitle: 'A'.repeat(65) + ' ' + 'B'.repeat(65),
                  score: 96,
                  verifyCode: 'ROCVA-N' + lvl + '-W5-96-ABCD',
                  issuedDate: '31 september 2026'
                });
                const svgEl = host.querySelector('svg');
                const texts = Array.from(svgEl.querySelectorAll('text'));
                const findText = (needle) => texts.find(t => (t.textContent || '').includes(needle));
                const nameEl = findText('WWWW');
                const col1El = findText('MBO Niveau');
                const col2El = findText('MBO4-SD-WESTPOORT');
                const col3El = findText('31 september 2026');
                const gtEl = findText('AAAA');
                const boxOf = (el) => {
                  const b = el.getBBox();
                  return { x: b.x, right: b.x + b.width, width: b.width };
                };
                results.push({
                  level: lvl,
                  levelName,
                  name: boxOf(nameEl),
                  col1: boxOf(col1El),
                  col2: boxOf(col2El),
                  col3: boxOf(col3El),
                  gameTitle: boxOf(gtEl)
                });
              }
              host.remove();
              return results;
            }"""
        )
        for item in cert_metrics:
            lvl = item["level"]
            self.assertGreaterEqual(item["name"]["x"], 136, f"N{lvl} nameplate left overflow: {item['name']}")
            self.assertLessEqual(item["name"]["right"], 984, f"N{lvl} nameplate right overflow: {item['name']}")
            self.assertLess(item["col1"]["right"], 492, f"N{lvl} Col 1 ({item['levelName']}) overflows divider x=496: {item['col1']}")
            self.assertGreaterEqual(item["col2"]["x"], 514, f"N{lvl} Col 2 starts left of 516: {item['col2']}")
            self.assertLess(item["col2"]["right"], 796, f"N{lvl} Col 2 overflows divider x=800: {item['col2']}")
            self.assertGreaterEqual(item["col3"]["x"], 818, f"N{lvl} Col 3 starts left of 820: {item['col3']}")
            self.assertLessEqual(item["col3"]["right"], 1040, f"N{lvl} Col 3 overflows right border 1044: {item['col3']}")
            self.assertGreaterEqual(item["gameTitle"]["x"], 76, f"N{lvl} gameTitle left overflow: {item['gameTitle']}")
            self.assertLessEqual(item["gameTitle"]["right"], 1044, f"N{lvl} gameTitle right overflow: {item['gameTitle']}")

        # 2. Dutch ID card getBBox() header clearance & max-length field containment
        id_metrics = page.evaluate(
            """() => {
              const svgApi = window.ROCvASVG;
              const host = document.createElement('div');
              host.style.width = '540px';
              document.body.appendChild(host);
              host.innerHTML = svgApi.buildDutchIdCardSVG({
                holderName: 'W'.repeat(32),
                firstNames: 'M'.repeat(32),
                nationality: 'W'.repeat(24),
                birthDate: 'W'.repeat(24),
                docNumber: 'X'.repeat(20),
                validUntil: 'W'.repeat(24),
                bsn: '9'.repeat(20),
                interactive: true
              });
              const svgEl = host.querySelector('svg');
              const texts = Array.from(svgEl.querySelectorAll('text'));
              const headerTitle = texts.find(t => (t.textContent || '').includes('KONINKRIJK DER NEDERLANDEN'));
              const headerBBox = headerTitle.getBBox();
              const specimenRect = Array.from(svgEl.querySelectorAll('rect')).find(
                r => r.getAttribute('fill') === '#1B1918' && r.getAttribute('y') === '24'
              );
              const specimenX = Number(specimenRect.getAttribute('x'));

              const fieldOverflows = [];
              for (const g of svgEl.querySelectorAll('[data-id-field]')) {
                const key = g.getAttribute('data-id-field');
                if (key === 'photo') continue;
                const rect = g.querySelector('rect');
                const rx = Number(rect.getAttribute('x'));
                const rw = Number(rect.getAttribute('width'));
                for (const t of g.querySelectorAll('text')) {
                  const b = t.getBBox();
                  if (b.x < rx || b.x + b.width > rx + rw + 0.5) {
                    fieldOverflows.push({ key, text: t.textContent, bx: b.x, bright: b.x + b.width, rx, rright: rx + rw });
                  }
                }
              }
              host.remove();
              return {
                headerRight: headerBBox.x + headerBBox.width,
                specimenX,
                fieldOverflows
              };
            }"""
        )
        self.assertLessEqual(
            id_metrics["headerRight"],
            id_metrics["specimenX"] - 16,
            f"ID header collides with SPECIMEN badge: {id_metrics}",
        )
        self.assertEqual(id_metrics["fieldOverflows"], [], f"ID field text overflowed box: {id_metrics['fieldOverflows']}")

        # 3. Multi-instance DOM ID uniqueness (2 certificates + 2 ID cards) & gradient paint when first cert is display:none
        dup_info = page.evaluate(
            """() => {
              const svgApi = window.ROCvASVG;
              const wrap = document.createElement('div');
              wrap.id = 'multi-svg-test-host';
              wrap.innerHTML =
                '<div id="cert-hidden" style="display:none">' + svgApi.buildCertificateSVG({ studentName: 'Hidden One', score: 90 }) + '</div>' +
                '<div id="cert-visible" style="width:1120px;height:794px;">' + svgApi.buildCertificateSVG({ studentName: 'Visible Two', score: 95 }) + '</div>' +
                '<div id="id-one">' + svgApi.buildDutchIdCardSVG({ interactive: false }) + '</div>' +
                '<div id="id-two">' + svgApi.buildDutchIdCardSVG({ interactive: true }) + '</div>';
              document.body.appendChild(wrap);
              const counts = {};
              for (const el of document.querySelectorAll('[id]')) {
                counts[el.id] = (counts[el.id] || 0) + 1;
              }
              const duplicates = Object.entries(counts).filter(([, c]) => c > 1);
              return { duplicates };
            }"""
        )
        self.assertEqual(dup_info["duplicates"], [], f"Duplicate DOM IDs found across multi-SVG mount: {dup_info['duplicates']}")

        # Screenshot the visible second certificate and verify its top accent bar renders ROCvA red (not blank white!)
        cert_vis_png = page.locator("#cert-visible svg").screenshot()
        # At device_scale_factor=2 on 1120x794 SVG, top accent bar rect y=24..40 -> center y=32 (scaled y=64), x=100 (scaled x=200)
        r, g, b = read_png_pixel_rgb(cert_vis_png, 200, 64)
        self.assertGreater(r, 180, f"Visible certificate top accent bar did not paint ROCvA red (got RGB {(r, g, b)})")
        self.assertLess(g, 80, f"Visible certificate top accent bar did not paint ROCvA red (got RGB {(r, g, b)})")
        self.assertLess(b, 90, f"Visible certificate top accent bar did not paint ROCvA red (got RGB {(r, g, b)})")
        page.evaluate("() => { const el = document.getElementById('multi-svg-test-host'); if (el) el.remove(); }")

        # 4. playShieldCelebration: HiDPI double-call width preservation & RAF dedup, missing getAttribute, and 0x0 no-op
        canvas_res = page.evaluate(
            """() => {
              const svgApi = window.ROCvASVG;
              const origRaf = window.requestAnimationFrame;
              const origCaf = window.cancelAnimationFrame;
              const active = new Set();
              let nextId = 1000;
              window.requestAnimationFrame = function () {
                const id = ++nextId;
                active.add(id);
                return id;
              };
              window.cancelAnimationFrame = function (id) {
                active.delete(id);
              };

              try {
                const c = document.createElement('canvas');
                c.setAttribute('width', '560');
                c.setAttribute('height', '120');
                document.body.appendChild(c);

                const h1 = svgApi.playShieldCelebration(c);
                const after1 = { width: c.width, height: c.height, activeRafs: active.size };
                const h2 = svgApi.playShieldCelebration(c);
                const after2 = { width: c.width, height: c.height, activeRafs: active.size };
                h2.stop();
                const afterStop = { activeRafs: active.size };
                c.remove();

                // Missing getAttribute on minimal canvas-like mock
                const stubCtx = {
                  setTransform() {}, clearRect() {}, save() {}, restore() {},
                  translate() {}, scale() {}, rotate() {}, beginPath() {},
                  moveTo() {}, lineTo() {}, bezierCurveTo() {}, closePath() {},
                  fill() {}, stroke() {}, fillRect() {}, rect() {}
                };
                const minimalCanvas = { width: 200, height: 100, getContext: () => stubCtx };
                let minimalThrew = false;
                try {
                  const hm = svgApi.playShieldCelebration(minimalCanvas, { reducedMotion: true });
                  hm.stop();
                } catch (_err) {
                  minimalThrew = true;
                }

                // Explicit 0x0 canvas returns no-op without resizing or scheduling RAF
                const zeroCanvas = document.createElement('canvas');
                zeroCanvas.setAttribute('width', '0');
                zeroCanvas.setAttribute('height', '0');
                document.body.appendChild(zeroCanvas);
                const hz = svgApi.playShieldCelebration(zeroCanvas);
                const zeroState = { width: zeroCanvas.width, height: zeroCanvas.height, activeRafs: active.size };
                hz.stop();
                zeroCanvas.remove();

                return { dpr: window.devicePixelRatio, after1, after2, afterStop, minimalThrew, zeroState };
              } finally {
                window.requestAnimationFrame = origRaf;
                window.cancelAnimationFrame = origCaf;
              }
            }"""
        )
        self.assertEqual(canvas_res["dpr"], 2)
        self.assertEqual(canvas_res["after1"], {"width": 1120, "height": 240, "activeRafs": 1})
        self.assertEqual(canvas_res["after2"], {"width": 1120, "height": 240, "activeRafs": 1})
        self.assertEqual(canvas_res["afterStop"], {"activeRafs": 0})
        self.assertFalse(canvas_res["minimalThrew"])
        self.assertEqual(canvas_res["zeroState"], {"width": 0, "height": 0, "activeRafs": 0})

        self.assertEqual(ext_reqs, [])
        self.assertEqual(page_errors, [])
        context.close()

    def test_iteration3_pass_threshold_safestorage_and_svg_srcset_browser(self) -> None:
        context, ext_reqs = self._new_strict_context({"width": 1366, "height": 768})
        page = context.new_page()
        console_errors: list[str] = []
        page_errors: list[str] = []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        page.goto(f"{self.base_url}/n1-w1-phishing.html", wait_until="networkidle")

        # Defect 3 & Defect 4 in real Chromium DOM
        browser_res = page.evaluate(
            """() => {
              const { SafeStorage, HUD, Certificate } = window.ROCvACyber;

              // 1. SafeStorage.set with undefined / Symbol / function preserves existing value
              SafeStorage.clearAll();
              SafeStorage.set('existing', 'KEEP_ME');
              const rUndef = SafeStorage.set('existing', undefined);
              const rSym = SafeStorage.set('existing', Symbol('s'));
              const rFn = SafeStorage.set('existing', () => 123);
              const existingVal = SafeStorage.get('existing', 'WIPED');

              // 2. HUD.mount with NaN / Infinity / -Infinity / 50 / 120 passThreshold
              const hudHost = document.createElement('div');
              document.body.appendChild(hudHost);

              HUD.mount(hudHost, { level: 1, week: 1, totalTasks: 3, passThreshold: NaN });
              const hudNanText = hudHost.querySelector('[data-feedback-explanation]').textContent;
              HUD.setScore(80);
              const hudNanPassing80 = hudHost.querySelector('[data-hud-score]').dataset.passing;
              const hudNanState = HUD.getState().passThreshold;

              HUD.mount(hudHost, { level: 1, week: 1, totalTasks: Infinity, passThreshold: Infinity });
              const hudInfState = HUD.getState();

              HUD.mount(hudHost, { level: 1, week: 1, totalTasks: 3, passThreshold: -Infinity });
              const hudNegInfThreshold = HUD.getState().passThreshold;

              HUD.mount(hudHost, { level: 1, week: 1, totalTasks: 3, passThreshold: 50 });
              const hudLowThreshold = HUD.getState().passThreshold;

              HUD.mount(hudHost, { level: 1, week: 1, totalTasks: 3, passThreshold: 120 });
              const hudHighThreshold = HUD.getState().passThreshold;
              hudHost.remove();

              // 3. Certificate.show with NaN / Infinity / -Infinity / 50 / 120 passThreshold & Infinity score
              const certHost = document.createElement('div');
              document.body.appendChild(certHost);

              Certificate.show(certHost, { level: 1, week: 1, score: 95, passThreshold: NaN });
              const certNanPass = certHost.dataset.passed;
              const certNanHasBtn = Boolean(certHost.querySelector('[data-generate-cert-btn]'));

              Certificate.show(certHost, { level: 1, week: 1, score: 75, passThreshold: NaN });
              const certNanFail = certHost.dataset.passed;
              const certNanFailText = certHost.textContent;

              Certificate.show(certHost, { level: 1, week: 1, score: 95, passThreshold: Infinity });
              const certInfPass = certHost.dataset.passed;

              Certificate.show(certHost, { level: 1, week: 1, score: 75, passThreshold: 50 });
              const certFloor50Fail = certHost.dataset.passed;

              Certificate.show(certHost, { level: 1, week: 1, score: 100, passThreshold: 120 });
              const certCap120Pass = certHost.dataset.passed;

              Certificate.show(certHost, { level: 1, week: 1, score: Infinity, passThreshold: 80 });
              const certInfScoreFail = certHost.dataset.passed;
              certHost.remove();

              return {
                rUndef, rSym, rFn, existingVal,
                hudNanText, hudNanPassing80, hudNanState,
                hudInfThreshold: hudInfState.passThreshold,
                hudInfTotal: hudInfState.total,
                hudNegInfThreshold, hudLowThreshold, hudHighThreshold,
                certNanPass, certNanHasBtn, certNanFail, certNanFailText,
                certInfPass, certFloor50Fail, certCap120Pass, certInfScoreFail
              };
            }"""
        )

        self.assertFalse(browser_res["rUndef"])
        self.assertFalse(browser_res["rSym"])
        self.assertFalse(browser_res["rFn"])
        self.assertEqual(browser_res["existingVal"], "KEEP_ME")

        self.assertIn("Minimaal 80% is nodig", browser_res["hudNanText"])
        self.assertNotIn("NaN", browser_res["hudNanText"])
        self.assertEqual(browser_res["hudNanPassing80"], "true")
        self.assertEqual(browser_res["hudNanState"], 80)
        self.assertEqual(browser_res["hudInfThreshold"], 80)
        self.assertEqual(browser_res["hudInfTotal"], 0)
        self.assertEqual(browser_res["hudNegInfThreshold"], 80)
        self.assertEqual(browser_res["hudLowThreshold"], 80)
        self.assertEqual(browser_res["hudHighThreshold"], 100)

        self.assertEqual(browser_res["certNanPass"], "true")
        self.assertTrue(browser_res["certNanHasBtn"])
        self.assertEqual(browser_res["certNanFail"], "false")
        self.assertIn("80%", browser_res["certNanFailText"])
        self.assertNotIn("NaN", browser_res["certNanFailText"])
        self.assertEqual(browser_res["certInfPass"], "true")
        self.assertEqual(browser_res["certFloor50Fail"], "false")
        self.assertEqual(browser_res["certCap120Pass"], "true")
        self.assertEqual(browser_res["certInfScoreFail"], "false")

        # Defect 2: Live Chromium render of valid inline data:image/svg+xml srcset with path commas
        svg_srcset_metrics = page.evaluate(
            """() => new Promise((resolve) => {
              const img = document.createElement('img');
              img.alt = 'svg';
              img.srcset = 'data:image/svg+xml,%3Csvg%20xmlns=%22http://www.w3.org/2000/svg%22%20width=%2220%22%20height=%2220%22%3E%3Cpath%20d=%22M0,0L20,20%22%20stroke=%22red%22/%3E%3C/svg%3E 1x';
              img.onload = () => resolve({ complete: img.complete, w: img.naturalWidth, h: img.naturalHeight });
              img.onerror = () => resolve({ complete: false, w: 0, h: 0 });
              document.body.appendChild(img);
            })"""
        )
        self.assertTrue(svg_srcset_metrics["complete"])
        self.assertEqual(svg_srcset_metrics["w"], 20)
        self.assertEqual(svg_srcset_metrics["h"], 20)

        self.assertEqual(ext_reqs, [])
        self.assertEqual(console_errors, [])
        self.assertEqual(page_errors, [])
        context.close()

    def test_iteration4_live_chromium_svg_smil_srcset_and_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src_dir = prepare_temp_src(tmp_path)
            create_mock_week(src_dir, 1)

            rich_intro_html = (
                '<p>Controleer altijd de afzender via '
                '<a href="https://veiliginternetten.nl/" target="_blank" rel="noopener noreferrer">Veiliginternetten.nl</a>.</p>'
                '<svg xmlns="http://www.w3.org/2000/svg" id="i4-rich-svg" width="120" height="60">'
                '<defs>'
                '<linearGradient id="rocva-i4-grad"><stop offset="0%" stop-color="#ED1A3B"/><stop offset="100%" stop-color="#C8102E"/></linearGradient>'
                '<clipPath id="rocva-i4-clip"><rect width="100" height="50" rx="8"/></clipPath>'
                "</defs>"
                '<rect id="i4-rect" width="120" height="60" fill="url(#rocva-i4-grad)" clip-path="url(#rocva-i4-clip)">'
                '<set attributeName="opacity" to="0.9" begin="0s"/>'
                '<animate attributeName="opacity" from="0.8" to="1" dur="1s" fill="freeze"/>'
                "</rect>"
                "</svg>"
                '<img id="i4-svg-srcset" alt="svg" '
                'srcset="data:image/svg+xml,%3Csvg%20xmlns=%22http://www.w3.org/2000/svg%22%20width=%2220%22%20height=%2220%22%3E'
                '%3Cpath%20d=%22M0,0L20,20,10,5%22%20stroke=%22%23ED1A3B%22/%3E%3C/svg%3E 1x">'
            )
            w1_manifest_path = src_dir / "weeks" / "w1" / "manifest.json"
            w1_manifest = json.loads(w1_manifest_path.read_text(encoding="utf-8"))
            w1_manifest["levels"]["1"]["introHtml"] = rich_intro_html
            w1_manifest_path.write_text(json.dumps(w1_manifest, ensure_ascii=False, indent=2), encoding="utf-8")

            w1_style_path = src_dir / "weeks" / "w1" / "style.css"
            w1_style_path.write_text(
                w1_style_path.read_text(encoding="utf-8")
                + '\n.i4-tip::after { content: "url(voorbeeld)"; }\n',
                encoding="utf-8",
            )

            i4_out_dir = self.games_dir / "i4_rich"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(BUILD_SCRIPT),
                    "--weeks", "1",
                    "--src-dir", str(src_dir),
                    "--out-dir", str(i4_out_dir),
                    "--check",
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, f"Rich Iteration 4 --check failed:\n{proc.stdout}\n{proc.stderr}")

            built_file = i4_out_dir / "n1-w1-phishing.html"
            self.assertEqual(build_games.validate_game_file(built_file), [])

            # 1. Verify rich compiled game renders SVG gradients, clipPath, SMIL, and SVG-comma srcset with 0 external requests
            context, ext_reqs = self._new_strict_context({"width": 1366, "height": 768})
            page = context.new_page()
            console_errors: list[str] = []
            page_errors: list[str] = []
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.goto(f"{self.base_url}/i4_rich/n1-w1-phishing.html", wait_until="networkidle")
            page.locator("[data-explanation-toggle]").click()
            page.wait_for_function(
                """() => {
                  const img = document.getElementById('i4-svg-srcset');
                  return Boolean(img && img.complete && img.naturalWidth === 20 && img.naturalHeight === 20);
                }"""
            )
            dom_check = page.evaluate(
                """() => {
                  const rect = document.getElementById('i4-rect');
                  const img = document.getElementById('i4-svg-srcset');
                  return {
                    fill: rect ? rect.getAttribute('fill') : null,
                    clipPath: rect ? rect.getAttribute('clip-path') : null,
                    imgW: img ? img.naturalWidth : 0,
                    imgH: img ? img.naturalHeight : 0,
                  };
                }"""
            )
            self.assertEqual(dom_check["fill"], "url(#rocva-i4-grad)")
            self.assertEqual(dom_check["clipPath"], "url(#rocva-i4-clip)")
            self.assertEqual(dom_check["imgW"], 20)
            self.assertEqual(dom_check["imgH"], 20)
            self.assertEqual(ext_reqs, [], f"Rich valid game triggered external requests: {ext_reqs}")
            self.assertEqual(console_errors, [], f"Console errors: {console_errors}")
            self.assertEqual(page_errors, [], f"Page errors: {page_errors}")
            context.close()

            # 2. Non-tautological live Chromium cross-check: confirm representative 1A/1B/1C/1D vectors
            #    ACTUALLY trigger intercepted outbound requests in Chromium AND are rejected by validate_game_html()
            base_html = built_file.read_text(encoding="utf-8")
            bom_u16le_b64 = base64.b64encode(
                codecs.BOM_UTF16_LE + '<img src="https://evil.test/i4-live-1c.png">'.encode("utf-16-le")
            ).decode("ascii")
            live_probes = [
                (
                    "live_1A_escaped_unquoted_url",
                    base_html.replace(
                        "</style>",
                        r'.a{background:\75 rl(data:text/plain,/*);} '
                        'body{background-image:url("https://evil.test/i4-live-1a.png");} '
                        '.b{background:url(data:text/plain,*/);}\n</style>',
                        1,
                    ),
                    "i4-live-1a.png",
                ),
                (
                    "live_1B_svg_style_nested_img",
                    base_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg"><style><img src="https://evil.test/i4-live-1b.png"></style></svg></main>',
                    ),
                    "i4-live-1b.png",
                ),
                (
                    "live_1C_bom_overrides_utf8_iframe",
                    base_html.replace(
                        "</main>",
                        f'<iframe src="data:text/html;charset=utf-8;base64,{bom_u16le_b64}"></iframe></main>',
                    ),
                    "i4-live-1c.png",
                ),
                (
                    "live_1D_smil_set_href",
                    base_html.replace(
                        "</main>",
                        '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><image width="40" height="40">'
                        '<set attributeName="href" to="https://evil.test/i4-live-1d.png" begin="0s"/></image></svg></main>',
                    ),
                    "i4-live-1d.png",
                ),
            ]
            probes_dir = self.games_dir / "i4_probes"
            probes_dir.mkdir(parents=True, exist_ok=True)
            for probe_name, mutated_html, marker in live_probes:
                # Static validator MUST reject the payload
                errs = build_games.validate_game_html(mutated_html, probe_name)
                self.assertTrue(len(errs) > 0, f"validate_game_html MUST reject live probe '{probe_name}'")

                # Live Chromium MUST actually attempt the outbound request
                probe_file = probes_dir / f"{probe_name}.html"
                probe_file.write_text(mutated_html, encoding="utf-8")
                p_ctx, p_ext = self._new_strict_context({"width": 1366, "height": 768})
                p_page = p_ctx.new_page()
                p_page.goto(f"{self.base_url}/i4_probes/{probe_name}.html", wait_until="load")
                p_page.wait_for_timeout(150)
                p_ctx.close()
                self.assertTrue(
                    any(marker in u for u in p_ext),
                    f"Live Chromium cross-check '{probe_name}' expected outbound request matching {marker!r}, got {p_ext}",
                )

    def test_iteration5_style_direct_child_preload_scanner_and_hygiene(self) -> None:
        base_file = self.games_dir / "n1-w1-phishing.html"
        base_html = base_file.read_text(encoding="utf-8")
        self.assertEqual(build_games.validate_game_html(base_html, "i5_baseline"), [])

        # --- 1. Defect 1: Direct-child-only <style> text collection (HTML/SVG/XML/Expat/introHtml) ---
        svg_xml_comment_mask = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40">'
            "<style><g>/*</g>rect{fill:url('https://evil.test/i5-expat-svg-comment.svg#p');}<g>*/</g></style>"
            '<rect width="40" height="40"/>'
            "</svg>"
        )
        svg_xml_quote_mask = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40">'
            '<style><g>"</g>rect{fill:url(\'https://evil.test/i5-expat-svg-quote.svg#p\');}<g>"</g></style>'
            '<rect width="40" height="40"/>'
            "</svg>"
        )
        xhtml_xml_span_mask = (
            '<html xmlns="http://www.w3.org/1999/xhtml"><head>'
            "<style><span>/*</span>body{background-image:url('https://evil.test/i5-expat-xhtml-span.png');}<span>*/</span></style>"
            "</head><body>x</body></html>"
        )
        svg_xml_comment_uri = "data:image/svg+xml;charset=utf-8," + urllib.parse.quote(svg_xml_comment_mask, safe="")
        svg_xml_quote_uri = "data:image/svg+xml;charset=utf-8," + urllib.parse.quote(svg_xml_quote_mask, safe="")
        xhtml_xml_span_uri = "data:application/xhtml+xml;charset=utf-8," + urllib.parse.quote(xhtml_xml_span_mask, safe="")
        data_html_svg_g = (
            '<svg xmlns="http://www.w3.org/2000/svg"><style><g>/*</g>'
            'body{background-image:url("https://evil.test/i5-data-html-g.png");}<g>*/</g></style></svg>'
        )
        data_html_svg_g_uri = "data:text/html;charset=utf-8," + urllib.parse.quote(data_html_svg_g, safe="")

        defect1_fragments = [
            (
                "d1_svg_style_g_comment",
                '<svg xmlns="http://www.w3.org/2000/svg"><style><g>/*</g>'
                'body{background-image:url("https://evil.test/i5-d1-g-comment.png");}<g>*/</g></style></svg>',
            ),
            (
                "d1_svg_style_g_quote",
                '<svg xmlns="http://www.w3.org/2000/svg"><style><g>"</g>'
                'body{background-image:url("https://evil.test/i5-d1-g-quote.png");}<g>"</g></style></svg>',
            ),
            (
                "d1_svg_style_g_cdata_comment",
                '<svg xmlns="http://www.w3.org/2000/svg"><style><g><![CDATA[/*]]></g>'
                'body{background-image:url("https://evil.test/i5-d1-g-cdata.png");}<g><![CDATA[*/]]></g></style></svg>',
            ),
            (
                "d1_svg_style_script_comment",
                '<svg xmlns="http://www.w3.org/2000/svg"><style><script>/*</script>'
                'body{background-image:url("https://evil.test/i5-d1-script.png");}<script>*/</script></style></svg>',
            ),
            (
                "d1_svg_style_foreignobject_comment",
                '<svg xmlns="http://www.w3.org/2000/svg"><style><foreignObject>/*</foreignObject>'
                'body{background-image:url("https://evil.test/i5-d1-fo.png");}<foreignObject>*/</foreignObject></style></svg>',
            ),
            (
                "d1_svg_style_split_selfclosing_child",
                '<svg xmlns="http://www.w3.org/2000/svg"><style>body{back<g/>ground-image:url("https://evil.test/i5-d1-split.png");}</style></svg>',
            ),
            (
                "d1_expat_svg_comment",
                f'<object data="{svg_xml_comment_uri}" width="40" height="40"></object>',
            ),
            (
                "d1_expat_svg_quote",
                f'<object data="{svg_xml_quote_uri}" width="40" height="40"></object>',
            ),
            (
                "d1_expat_xhtml_span",
                f'<iframe src="{xhtml_xml_span_uri}"></iframe>',
            ),
            (
                "d1_data_text_html_svg_g",
                f'<iframe src="{data_html_svg_g_uri}"></iframe>',
            ),
            (
                "d1_srcdoc_svg_g",
                '<iframe srcdoc="&lt;svg&gt;&lt;style&gt;&lt;g&gt;/*&lt;/g&gt;'
                'body{background-image:url(https://evil.test/i5-d1-srcdoc.png);}&lt;g&gt;*/&lt;/g&gt;&lt;/style&gt;&lt;/svg&gt;"></iframe>',
            ),
        ]
        for name, frag in defect1_fragments:
            mutated = base_html.replace("</main>", f"{frag}</main>", 1)
            self.assertNotEqual(mutated, base_html)
            self.assertTrue(
                len(build_games.validate_game_html(mutated, name)) > 0,
                f"Defect 1 validate_game_html MUST reject '{name}'",
            )
            self.assertTrue(
                len(build_games.validate_html_fragment_resources(frag, name)) > 0,
                f"Defect 1 validate_html_fragment_resources MUST reject '{name}'",
            )

        # End-to-end introHtml verification through validate_manifest() + build_week()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src_dir = prepare_temp_src(tmp_path)
            create_mock_week(src_dir, 1)
            m_path = src_dir / "weeks" / "w1" / "manifest.json"
            m_data = json.loads(m_path.read_text(encoding="utf-8"))
            m_data["levels"]["1"]["introHtml"] = defect1_fragments[0][1]
            m_path.write_text(json.dumps(m_data, ensure_ascii=False, indent=2), encoding="utf-8")

            m_errs = build_games.validate_manifest(m_data, 1)
            self.assertTrue(
                len(m_errs) > 0,
                "validate_manifest MUST reject Defect 1 <svg><style><g>/*</g> in introHtml",
            )
            with self.assertRaises(ValueError):
                build_games.build_week(1, src_dir=src_dir, out_dir=tmp_path / "out")

        # --- 2. Defect 2: Chromium HTMLPreloadScanner foreign CDATA & RAWTEXT/RCDATA breakouts ---
        defect2_fragments = [
            (
                "d2_svg_cdata_img",
                '<svg xmlns="http://www.w3.org/2000/svg"><![CDATA[><img src="https://evil.test/i5-d2-cdata-img.png">]]></svg>',
            ),
            (
                "d2_svg_cdata_link",
                '<svg xmlns="http://www.w3.org/2000/svg"><![CDATA[><link rel="stylesheet" href="https://evil.test/i5-d2-cdata-ln.css">]]></svg>',
            ),
            (
                "d2_svg_g_cdata_img",
                '<svg><g><![CDATA[text><img src="https://evil.test/i5-d2-g-cdata.png">]]></g></svg>',
            ),
            (
                "d2_math_mi_cdata_img",
                '<math><mi><![CDATA[><img src="https://evil.test/i5-d2-math-cdata.png">]]></mi></math>',
            ),
            (
                "d2_svg_style_comment_breakout",
                '<svg xmlns="http://www.w3.org/2000/svg"><style><!-- </style><img src="https://evil.test/i5-d2-style-c.png"> --></style></svg>',
            ),
            (
                "d2_svg_style_cdata_breakout",
                '<svg xmlns="http://www.w3.org/2000/svg"><style><![CDATA[/*</style><img src="https://evil.test/i5-d2-style-cd.png">*/]]></style></svg>',
            ),
            (
                "d2_svg_style_attr_breakout",
                '<svg><style><g title="</style><img src=https://evil.test/i5-d2-style-attr.png>"/></style></svg>',
            ),
            (
                "d2_svg_selfclosing_style_comment",
                '<svg><style/><!-- </style><img src="https://evil.test/i5-d2-sc-style.png"> --></svg>',
            ),
            (
                "d2_svg_script_comment_breakout",
                '<svg><script><!-- </script><img src="https://evil.test/i5-d2-script-c.png"> --></script></svg>',
            ),
            (
                "d2_svg_script_cdata_breakout",
                '<svg><script><![CDATA[</script><img src="https://evil.test/i5-d2-script-cd.png">]]></script></svg>',
            ),
            (
                "d2_svg_script_attr_breakout",
                '<svg><script><g title="</script><img src=https://evil.test/i5-d2-script-attr.png>"/></script></svg>',
            ),
            (
                "d2_svg_title_attr_breakout",
                '<svg><title><span title="</title><img src=https://evil.test/i5-d2-title-attr.png>"></span></title></svg>',
            ),
            (
                "d2_svg_title_comment_breakout",
                '<svg><title><!-- </title><img src="https://evil.test/i5-d2-title-c.png"> --></title></svg>',
            ),
            (
                "d2_svg_textarea_comment_breakout",
                '<svg><textarea><!-- </textarea><img src="https://evil.test/i5-d2-ta-c.png"> --></textarea></svg>',
            ),
            (
                "d2_svg_xmp_comment_breakout",
                '<svg><xmp><!-- </xmp><img src="https://evil.test/i5-d2-xmp-c.png"> --></xmp></svg>',
            ),
            (
                "d2_svg_iframe_comment_breakout",
                '<svg><iframe><!-- </iframe><img src="https://evil.test/i5-d2-iframe-c.png"> --></iframe></svg>',
            ),
            (
                "d2_svg_noembed_comment_breakout",
                '<svg><noembed><!-- </noembed><img src="https://evil.test/i5-d2-noembed-c.png"> --></noembed></svg>',
            ),
            (
                "d2_svg_noframes_comment_breakout",
                '<svg><noframes><!-- </noframes><img src="https://evil.test/i5-d2-noframes-c.png"> --></noframes></svg>',
            ),
            (
                "d2_svg_noscript_comment_breakout",
                '<svg><noscript><!-- </noscript><img src="https://evil.test/i5-d2-noscript-c.png"> --></noscript></svg>',
            ),
            (
                "d2_srcdoc_foreign_cdata_img",
                '<iframe srcdoc="&lt;svg&gt;&lt;![CDATA[&gt;&lt;img src=&quot;https://evil.test/i5-d2-srcdoc-cd.png&quot;&gt;]]&gt;&lt;/svg&gt;"></iframe>',
            ),
        ]
        for name, frag in defect2_fragments:
            mutated = base_html.replace("</main>", f"{frag}</main>", 1)
            self.assertNotEqual(mutated, base_html)
            self.assertTrue(
                len(build_games.validate_game_html(mutated, name)) > 0,
                f"Defect 2 validate_game_html MUST reject '{name}'",
            )
            self.assertTrue(
                len(build_games.validate_html_fragment_resources(frag, name)) > 0,
                f"Defect 2 validate_html_fragment_resources MUST reject '{name}'",
            )

        # --- 3. Hygiene Nits (i) annotation-xml exact ASCII match & (ii) non-semicolon meta charset ---
        nit_rejects = [
            (
                "nit1_annot_xml_leading_trailing_space",
                '<math><annotation-xml encoding=" text/html "><style><img src="https://evil.test/i5-nit1-annot.png"></style></annotation-xml></math>',
            ),
            (
                "nit1_annot_xml_xhtml_space",
                '<math><annotation-xml encoding=" application/xhtml+xml "><style><img src="https://evil.test/i5-nit1-xhtml.png"></style></annotation-xml></math>',
            ),
            (
                "nit2_meta_non_semicolon_charset",
                '<meta http-equiv="content-type" content="text/html charset=iso-2022-jp">',
            ),
            (
                "nit2_meta_mixed_param_non_semicolon_charset",
                '<meta http-equiv="content-type" content="text/html; foo=1 charset=iso-2022-jp">',
            ),
            (
                "nit2_meta_quoted_non_semicolon_charset",
                '<meta http-equiv="content-type" content=\'text/html charset="iso-2022-jp" bar=2\'>',
            ),
        ]
        for name, frag in nit_rejects:
            mutated = base_html.replace("</main>", f"{frag}</main>", 1)
            self.assertNotEqual(mutated, base_html)
            self.assertTrue(
                len(build_games.validate_game_html(mutated, name)) > 0,
                f"Hygiene nit validate_game_html MUST reject '{name}'",
            )
            self.assertTrue(
                len(build_games.validate_html_fragment_resources(frag, name)) > 0,
                f"Hygiene nit validate_html_fragment_resources MUST reject '{name}'",
            )

        # --- 4. Zero-False-Positive suite (static + live Playwright Chromium) ---
        zfp_html_frag = (
            '<!-- Veilige HTML-opmerking: <img src="https://example.com/comment-only.png"> -->'
            '<textarea aria-label="Voorbeeld"><img src="https://example.com/ta-only.png"></textarea>'
            '<svg xmlns="http://www.w3.org/2000/svg" width="80" height="40">'
            "<title>ROCvA Westpoort Schild</title>"
            "<style><!-- veilige comment --> .rocva-i5-box { fill: #ED1A3B; }</style>"
            "<style><![CDATA[/* veilige CDATA */ .rocva-i5-stroke { stroke: #1B1918; }]]></style>"
            '<rect class="rocva-i5-box rocva-i5-stroke" width="80" height="40" rx="6"/>'
            "</svg>"
            '<math><annotation-xml encoding="TEXT/HTML"><p>Veilige HTML-integratie</p></annotation-xml></math>'
            '<meta http-equiv="content-type" content="text/html; charset=utf-8">'
            '<meta http-equiv="content-type" content="text/html charset=utf-8">'
            '<meta http-equiv="content-type" content=\'text/html; charset="UTF-8" foo=bar\'>'
            '<a href="https://veiliginternetten.nl/" target="_blank" rel="noopener noreferrer">Veiliginternetten.nl</a>'
            '<script>window.__i5Demo = \'<img src="https://example.com/js-string-only.png">\';</script>'
        )
        zfp_full_html = base_html.replace("</main>", f"{zfp_html_frag}</main>", 1)
        self.assertEqual(
            build_games.validate_game_html(zfp_full_html, "i5_zfp_full"),
            [],
            "Zero-false-positive Iteration 5 constructs must produce 0 errors in validate_game_html",
        )
        self.assertEqual(
            build_games.validate_html_fragment_resources(zfp_html_frag, "i5_zfp_frag"),
            [],
            "Zero-false-positive Iteration 5 constructs must produce 0 errors in validate_html_fragment_resources",
        )

        # --- 5. Live Playwright Chromium verification (ZFP clean + live attack cross-check) ---
        probes_dir = self.games_dir / "i5_probes"
        probes_dir.mkdir(parents=True, exist_ok=True)

        zfp_file = probes_dir / "i5_zfp_clean.html"
        zfp_file.write_text(zfp_full_html, encoding="utf-8")
        z_ctx, z_ext = self._new_strict_context({"width": 1366, "height": 768})
        z_page = z_ctx.new_page()
        z_console_errs: list[str] = []
        z_page_errs: list[str] = []
        z_page.on("console", lambda m: z_console_errs.append(m.text) if m.type == "error" else None)
        z_page.on("pageerror", lambda err: z_page_errs.append(str(err)))
        z_page.goto(f"{self.base_url}/i5_probes/i5_zfp_clean.html", wait_until="networkidle")
        self.assertEqual(z_page.evaluate("() => window.__i5Demo"), '<img src="https://example.com/js-string-only.png">')
        self.assertEqual(z_ext, [], f"ZFP page unexpectedly triggered outbound requests: {z_ext}")
        self.assertEqual(z_console_errs, [], f"ZFP page console errors: {z_console_errs}")
        self.assertEqual(z_page_errs, [], f"ZFP page errors: {z_page_errs}")
        z_ctx.close()

        live_i5_probes = [
            ("live_d1_svg_style_g_comment", defect1_fragments[0][1], "i5-d1-g-comment.png"),
            ("live_d1_expat_svg_comment", defect1_fragments[6][1], "i5-expat-svg-comment.svg"),
            ("live_d1_expat_xhtml_span", defect1_fragments[8][1], "i5-expat-xhtml-span.png"),
            ("live_d2_svg_cdata_img", defect2_fragments[0][1], "i5-d2-cdata-img.png"),
            ("live_d2_svg_cdata_link", defect2_fragments[1][1], "i5-d2-cdata-ln.css"),
            ("live_d2_svg_style_comment", defect2_fragments[4][1], "i5-d2-style-c.png"),
            ("live_d2_svg_style_cdata", defect2_fragments[5][1], "i5-d2-style-cd.png"),
            ("live_d2_svg_style_attr", defect2_fragments[6][1], "i5-d2-style-attr.png"),
            ("live_d2_svg_title_attr", defect2_fragments[11][1], "i5-d2-title-attr.png"),
            ("live_d2_svg_noscript_comment", defect2_fragments[18][1], "i5-d2-noscript-c.png"),
            ("live_nit1_annot_xml_space", nit_rejects[0][1], "i5-nit1-annot.png"),
        ]
        for probe_name, frag, marker in live_i5_probes:
            mutated_html = base_html.replace("</main>", f"{frag}</main>", 1)
            self.assertNotEqual(mutated_html, base_html)
            errs = build_games.validate_game_html(mutated_html, probe_name)
            self.assertTrue(len(errs) > 0, f"validate_game_html MUST reject live I5 probe '{probe_name}'")

            probe_file = probes_dir / f"{probe_name}.html"
            probe_file.write_text(mutated_html, encoding="utf-8")
            p_ctx, p_ext = self._new_strict_context({"width": 1366, "height": 768})
            p_page = p_ctx.new_page()
            p_page.goto(f"{self.base_url}/i5_probes/{probe_name}.html", wait_until="load")
            p_page.wait_for_timeout(150)
            p_ctx.close()
            self.assertTrue(
                any(marker in u for u in p_ext),
                f"Live Chromium cross-check '{probe_name}' expected outbound request matching {marker!r}, got {p_ext}",
            )


if __name__ == "__main__":
    unittest.main()
