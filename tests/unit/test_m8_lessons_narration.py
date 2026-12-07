"""Milestone M8 Unit & Runtime Test Suite — Complete Lessons, Case Dossiers,
ElevenLabs TTS v1 Pipeline, Honest Multi-Tier Narration & Zero-Westpoort Guard.

Covers:
  - F02 institutional branding guard (0 Westpoort references across all production files & .imscc)
  - F19 src/lessons/lesson-data.js (ES5 purity, pure-Python _JSLiteralParser == Node parity,
        20 differentiated lessons, timings, real incidentIds, N1 dual-counter <=12w/sent,
        zero N1 jargon, trauma-informed W5 sextortion care, W3/W5 mandatory careNote)
  - F20 scripts/generate_elevenlabs_audio.py (stdlib-only AST, python3 -I --dry-run,
        --rebuild-manifest idempotency & preservation, loopback mock ElevenLabs API v1,
        language_code & speed model rules, stitching, caching, concurrency, 429 retries,
        4xx fail-fast, secret redaction, PyAV MP3 validation & --scan-existing, --mux-videos)
  - F20 src/lessons/narration.js (Node CommonJS + Playwright Headless Chromium runtime:
        zero-404 on pending, honest badges, silent-safe headless speechSynthesis fallback,
        captions-only + timer leak spy, real PyAV MP3 playback, rejected play() fallback,
        file:// safety & path-traversal rejection)
"""

from __future__ import annotations

import array
import ast
import contextlib
from datetime import datetime, timedelta, timezone
import email.utils
from functools import partial
import hashlib
from http.server import BaseHTTPRequestHandler, SimpleHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
import zipfile

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
LESSON_DATA_JS = REPO_ROOT / "src" / "lessons" / "lesson-data.js"
NARRATION_JS = REPO_ROOT / "src" / "lessons" / "narration.js"
MANIFEST_JSON = REPO_ROOT / "assets" / "audio" / "narration-manifest.json"
GEN_AUDIO_PY = REPO_ROOT / "scripts" / "generate_elevenlabs_audio.py"
CURRICULUM_JS = REPO_ROOT / "src" / "shared" / "curriculum-data.js"
BUILD_IMSCC_PY = REPO_ROOT / "scripts" / "build_imscc.py"
CANVAS_EXPORT_DIR = REPO_ROOT / "canvas-export"

WESTPOORT_RE = re.compile(r"westpoort", re.IGNORECASE)
TEXT_SCAN_EXTS = {".html", ".htm", ".js", ".css", ".json", ".svg", ".py", ".md", ".txt", ".vtt", ".xml"}

N1_BANNED_JARGON_RE = re.compile(
    r"\b(SPF|DKIM|DMARC|Return-Path|SMTP|RBAC|IAM|NEN\s*7510|NIS2|SMBv1|MS17-010|VLAN|MDM|RDP|GAL|"
    r"FIDO2|TOTP|MFA-fatigue|BYOD-beleid|computervredebreuk|credential\s+stuffing|address\s+poisoning|"
    r"lateral\s+movement|out-of-band|immutable|air-gapped|least\s+privilege|victim\s+coaching|"
    r"spearphishing|social\s+engineering)\b",
    re.IGNORECASE,
)

VICTIM_BLAMING_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\beigen\s+schuld\b",
        r"\bzelf\s+schuld\b",
        r"\bhad\s+je\s+maar\s+(?:geen|niet)\b",
        r"\bje\s+had\s+(?:geen|niet)\s+moeten\b",
        r"(?:je|jouw)\s+eigen\s+fout",
        r"zelf\s+om\s+gevraagd",
        r"\bdom\s+(?:van|dat)\s+je\b",
        r"\bje\s+moet\s+je\s+schamen\b",
        r"schuld\s+van\s+het\s+slachtoffer",
        r"deel\s+(?:je|jouw)\s+eigen\s+(?:ervaring|verhaal|casus)\s+in\s+de\s+klas",
    )
)

FOREIGN_AGENCY_RE = re.compile(
    r"\b(?:911|Action\s+Fraud|FTC|ftc\.gov|Federal\s+Trade\s+Commission|IC3|ic3\.gov|FBI)\b",
    re.IGNORECASE,
)

OUTDATED_PHISHING_MYTH_RE = re.compile(
    r"(?:phishing\s+heeft\s+altijd\s+spelfouten|nepmails\s+bevatten\s+altijd\s+taalfouten|"
    r"herken\s+phishing\s+altijd\s+aan\s+slecht\s+nederlands|"
    r"zonder\s+spelfouten\s+is\s+het\s+altijd\s+echt|phishing\s+always\s+has\s+typos)",
    re.IGNORECASE,
)

TIMER_RAF_SPY_SCRIPT = r"""
(() => {
  const _origSetTimeout = window.setTimeout.bind(window);
  const _origClearTimeout = window.clearTimeout.bind(window);
  const _origSetInterval = window.setInterval.bind(window);
  const _origClearInterval = window.clearInterval.bind(window);
  const activeTimers = new Set();
  const activeIntervals = new Set();

  window.setTimeout = function (fn, delay, ...args) {
    let id;
    const wrapped = function () {
      activeTimers.delete(id);
      if (typeof fn === 'function') {
        return fn.apply(this, args);
      }
    };
    id = _origSetTimeout(wrapped, delay);
    activeTimers.add(id);
    return id;
  };
  window.clearTimeout = function (id) {
    activeTimers.delete(id);
    return _origClearTimeout(id);
  };
  window.setInterval = function (fn, delay, ...args) {
    const id = _origSetInterval(fn, delay, ...args);
    activeIntervals.add(id);
    return id;
  };
  window.clearInterval = function (id) {
    activeIntervals.delete(id);
    return _origClearInterval(id);
  };
  window.__timerSpy = {
    counts: () => ({
      pendingTimers: activeTimers.size,
      pendingIntervals: activeIntervals.size
    })
  };
})();
"""


def _load_module(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, str(path))
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _snapshot_files(paths: list[Path]) -> dict[Path, tuple[int, str]]:
    snap: dict[Path, tuple[int, str]] = {}
    for p in paths:
        st = p.stat()
        snap[p] = (st.st_mtime_ns, _sha256_file(p))
    return snap


def _run_node_json(js_code: str) -> object:
    proc = subprocess.run(
        ["node", "-e", js_code],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"Node failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return json.loads(proc.stdout)


def _strip_js_comments_and_strings(js_src: str) -> str:
    """Replace JS comments and string literals with spaces for ES5 keyword auditing."""
    out: list[str] = []
    i = 0
    n = len(js_src)
    while i < n:
        ch = js_src[i]
        if ch == "/" and i + 1 < n and js_src[i + 1] == "/":
            nl = js_src.find("\n", i + 2)
            i = n if nl == -1 else nl
        elif ch == "/" and i + 1 < n and js_src[i + 1] == "*":
            end = js_src.find("*/", i + 2)
            i = n if end == -1 else end + 2
        elif ch in ("'", '"'):
            quote = ch
            out.append(" ")
            i += 1
            while i < n:
                c = js_src[i]
                if c == "\\":
                    i += 2
                elif c == quote:
                    i += 1
                    break
                else:
                    i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _find_unnegated_victim_blaming(text: str) -> list[str]:
    hits: list[str] = []
    for pat in VICTIM_BLAMING_PATTERNS:
        for m in pat.finditer(text):
            before = text[max(0, m.start() - 40) : m.start()]
            clause = re.split(r"[.!?;:,\n]", before)[-1]
            if not re.search(r"\b(?:niet|nooit|geen)\b", clause, re.IGNORECASE):
                hits.append(f"{m.group(0)!r} in ...{text[max(0, m.start()-30):m.end()+30]!r}...")
    return hits


def create_valid_mp3_fixture(out_path: Path, duration_sec: float = 0.6, freq_hz: float = 440.0) -> Path:
    """Generate a genuine playable 44100 Hz mono 128 kbps MP3 (>512B) using PyAV 19.0.2 (zero numpy)."""
    import av

    sample_rate = 44100
    total_samples = int(sample_rate * duration_sec)
    frame_size = 1152
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with av.open(str(out_path), mode="w", format="mp3") as container:
        stream = container.add_stream("libmp3lame", rate=sample_rate)
        stream.layout = "mono"
        stream.bit_rate = 128000
        pts = 0
        while pts < total_samples:
            chunk = min(frame_size, total_samples - pts)
            samples = array.array(
                "h",
                (int(1800 * math.sin(2.0 * math.pi * freq_hz * (pts + i) / sample_rate)) for i in range(chunk)),
            )
            frame = av.AudioFrame(format="s16", layout="mono", samples=chunk)
            frame.sample_rate = sample_rate
            frame.pts = pts
            frame.planes[0].update(samples.tobytes())
            for packet in stream.encode(frame):
                container.mux(packet)
            pts += chunk
        for packet in stream.encode(None):
            container.mux(packet)
    return out_path


class _QuietStaticHandler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def copyfile(self, source, outputfile) -> None:
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        pass


class _LocalStaticServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 64

    def handle_error(self, request, client_address) -> None:
        exc_type = sys.exc_info()[0]
        if exc_type in (BrokenPipeError, ConnectionResetError):
            return
        super().handle_error(request, client_address)


# ---------------------------------------------------------------------------
# 1. Zero-Westpoort Guard, JS Syntax/ES5 Purity & Cross-Runtime Parity
# ---------------------------------------------------------------------------


class TestM8ZeroWestpoortAndStaticContracts(unittest.TestCase):
    def test_zero_westpoort_across_all_production_files_and_imscc_archives(self) -> None:
        """Automated F02 regression guard: 0 Westpoort references in any production file or .imscc."""
        hits: list[str] = []

        single_files = [
            REPO_ROOT / "index.html",
            REPO_ROOT / "docent.html",
            REPO_ROOT / "README.md",
            CANVAS_EXPORT_DIR / "README-CANVAS.md",
        ]
        for fpath in single_files:
            if fpath.is_file():
                text = fpath.read_text(encoding="utf-8", errors="replace")
                if WESTPOORT_RE.search(text):
                    hits.append(str(fpath.relative_to(REPO_ROOT)))

        prod_dirs = ["portal", "src", "games", "scripts", "assets", "lessons", "media"]
        for dname in prod_dirs:
            dpath = REPO_ROOT / dname
            if not dpath.is_dir():
                continue
            for root_dir, dirnames, filenames in os.walk(dpath):
                dirnames[:] = [d for d in dirnames if d not in (".git", ".agents", "__pycache__", "node_modules")]
                for fname in sorted(filenames):
                    fpath = Path(root_dir) / fname
                    if fpath.suffix.lower() not in TEXT_SCAN_EXTS:
                        continue
                    text = fpath.read_text(encoding="utf-8", errors="replace")
                    if WESTPOORT_RE.search(text):
                        hits.append(str(fpath.relative_to(REPO_ROOT)))

        imscc_files = sorted(CANVAS_EXPORT_DIR.glob("*.imscc"))
        self.assertEqual(len(imscc_files), 5, "Expected all 5 Canvas .imscc packages present")
        for arc in imscc_files:
            with zipfile.ZipFile(arc, "r") as zf:
                for member in sorted(zf.namelist()):
                    if Path(member).suffix.lower() not in TEXT_SCAN_EXTS:
                        continue
                    data = zf.read(member)
                    if re.search(rb"westpoort", data, re.IGNORECASE):
                        hits.append(f"{arc.name}:{member}")

        self.assertEqual(hits, [], f"Forbidden Westpoort references detected: {hits}")

    def test_js_syntax_es5_purity_and_cross_runtime_parser_parity(self) -> None:
        for js_path in (LESSON_DATA_JS, NARRATION_JS):
            proc = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, f"node --check failed for {js_path}: {proc.stderr}")

            stripped = _strip_js_comments_and_strings(js_path.read_text(encoding="utf-8"))
            self.assertNotIn("`", stripped, f"Template literal found in {js_path.name}")
            self.assertNotIn("=>", stripped, f"Arrow function found in {js_path.name}")
            self.assertNotIn("...", stripped, f"Spread/rest syntax found in {js_path.name}")
            self.assertIsNone(re.search(r"\b(?:const|let|class)\b", stripped), f"ES6 keyword found in {js_path.name}")

        gen_mod = _load_module("generate_elevenlabs_audio", GEN_AUDIO_PY)
        imscc_mod = _load_module("build_imscc", BUILD_IMSCC_PY)

        py_from_gen = gen_mod.load_lesson_data_js(LESSON_DATA_JS)

        # Also parse directly using build_imscc._JSLiteralParser to prove 100% compatibility for M13
        src = LESSON_DATA_JS.read_text(encoding="utf-8")
        env: dict[str, object] = {}
        for var_name in ("week1", "week2", "week3", "week4", "week5", "weeks"):
            m = re.search(rf"(?m)^  var {re.escape(var_name)}\s*=\s*", src)
            self.assertIsNotNone(m, f"Missing 2-space indented var {var_name}")
            env[var_name] = imscc_mod._JSLiteralParser(src, m.end(), env).parse_value()
        m_root = re.search(r"(?m)^  var ROCVA_LESSONS\s*=\s*", src)
        self.assertIsNotNone(m_root)
        root_obj = imscc_mod._JSLiteralParser(src, m_root.end(), env).parse_value()
        py_from_imscc = {
            k: v for k, v in root_obj.items() if not (isinstance(v, tuple) and len(v) == 2 and v[0] == "__REF__")
        }

        node_data = _run_node_json(
            r"""
            const L = require('./src/lessons/lesson-data.js');
            const out = {
              data: L,
              frozenRoot: Object.isFrozen(L),
              frozenWeeks: Object.isFrozen(L.weeks),
              frozenW1: Object.isFrozen(L.weeks['1']),
              frozenLesson: Object.isFrozen(L.getLesson(1, 1)),
              frozenCase: Object.isFrozen(L.getCaseDossier(4, 5)),
              frozenPlan: Object.isFrozen(L.getTeacherPlan(3, 3)),
              bySlug: L.getWeek('fraude-ai') ? L.getWeek('fraude-ai').week : null,
              byPrefix: L.getLesson('n2', 'w4') ? L.getLesson('n2', 'w4').totalMinutes : null,
              protoSafe: L.getWeek('__proto__') === null && L.getLesson('constructor', 'toString') === null,
              clipCountAll: L.listNarrationClips().length,
              clipCountOne: L.listNarrationClips(1, 1).length
            };
            console.log(JSON.stringify(out));
            """
        )

        self.assertEqual(py_from_gen, py_from_imscc)
        self.assertEqual(py_from_gen, node_data["data"])
        self.assertTrue(node_data["frozenRoot"])
        self.assertTrue(node_data["frozenWeeks"])
        self.assertTrue(node_data["frozenW1"])
        self.assertTrue(node_data["frozenLesson"])
        self.assertTrue(node_data["frozenCase"])
        self.assertTrue(node_data["frozenPlan"])
        self.assertEqual(node_data["bySlug"], 3)
        self.assertEqual(node_data["byPrefix"], 50)
        self.assertTrue(node_data["protoSafe"])
        self.assertEqual(node_data["clipCountAll"], 200)
        self.assertEqual(node_data["clipCountOne"], 10)

    def test_generate_elevenlabs_audio_ast_stdlib_only(self) -> None:
        tree = ast.parse(GEN_AUDIO_PY.read_text(encoding="utf-8"), filename=str(GEN_AUDIO_PY))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.level > 0:
                    self.fail("Relative imports not allowed in isolated stdlib CLI")
                if node.module:
                    imported.add(node.module.split(".")[0])
        non_stdlib = sorted(imported - sys.stdlib_module_names)
        self.assertEqual(non_stdlib, [], f"Non-stdlib imports in generate_elevenlabs_audio.py: {non_stdlib}")


# ---------------------------------------------------------------------------
# 2. Lesson Data Schema, Differentiation, N1 Readability & Care Integrity
# ---------------------------------------------------------------------------


class TestM8LessonDataPedagogyAndIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.gen_mod = _load_module("generate_elevenlabs_audio", GEN_AUDIO_PY)
        cls.imscc_mod = _load_module("build_imscc", BUILD_IMSCC_PY)
        cls.lessons = cls.gen_mod.load_lesson_data_js(LESSON_DATA_JS)
        cls.curriculum = cls.imscc_mod.load_curriculum_data(CURRICULUM_JS)

    def test_20_lessons_complete_schema_timings_and_differentiation(self) -> None:
        self.assertEqual(self.lessons["version"], "1.0.0")
        self.assertEqual(self.lessons["institution"], "ROC van Amsterdam (Alle mbo-colleges)")

        expected_slugs = {
            "1": "phishing",
            "2": "accounts",
            "3": "fraude-ai",
            "4": "ransomware-netwerk",
            "5": "crisis-examen",
        }
        expected_timings = {
            "1": (46, [6, 12, 8, 15, 5], 2, 5, 2),
            "2": (50, [6, 13, 10, 16, 5], 3, 6, 3),
            "3": (55, [7, 14, 11, 17, 6], 3, 7, 3),
            "4": (60, [8, 15, 12, 18, 7], 4, 7, 3),
        }

        weeks = self.lessons["weeks"]
        self.assertEqual(sorted(weeks.keys()), ["1", "2", "3", "4", "5"])

        seen_clip_ids: set[str] = set()
        for wk_key, exp_slug in expected_slugs.items():
            wk = weeks[wk_key]
            wk_num = int(wk_key)
            self.assertEqual(wk["week"], wk_num)
            self.assertEqual(wk["slug"], exp_slug)
            self.assertEqual(wk["model3dId"], f"w{wk_num}")
            self.assertEqual(len(wk["videoScenes"]), 4)
            for idx, sc in enumerate(wk["videoScenes"], start=1):
                self.assertEqual(sc["index"], idx)
                self.assertGreater(sc["durationSec"], 0)
                self.assertTrue(sc["title"].strip())
                self.assertTrue(sc["keyPoint"].strip())

            # Collect per-level texts to verify genuine differentiation (zero copy-paste across N1..N4)
            intro_texts: set[str] = set()
            opener_prompts: set[str] = set()
            scenarios: set[str] = set()

            for lv_key, (exp_tot, exp_phases, exp_aq, exp_chk, exp_sc) in expected_timings.items():
                les = wk["levels"][lv_key]
                lv_num = int(lv_key)
                self.assertEqual(les["level"], lv_num)
                self.assertEqual(les["week"], wk_num)
                self.assertEqual(les["totalMinutes"], exp_tot)
                self.assertEqual(les["phaseMinutes"], exp_phases)
                self.assertEqual(sum(les["phaseMinutes"]), les["totalMinutes"])

                self.assertEqual(les["introClipId"], f"n{lv_num}-w{wk_num}-intro")
                self.assertTrue(les["introText"].strip())
                seen_clip_ids.add(les["introClipId"])
                intro_texts.add(les["introText"])

                self.assertEqual(len(les["leerdoelen"]), 3)
                self.assertTrue(les["bpvContext"].strip())

                # Opener: 3 options, exact 1 recommended
                opener = les["opener"]
                self.assertTrue(opener["prompt"].strip())
                opener_prompts.add(opener["prompt"])
                self.assertEqual(len(opener["options"]), 3)
                rec_count = sum(1 for o in opener["options"] if o["isRecommended"] is True)
                self.assertEqual(rec_count, 1, f"N{lv_num} W{wk_num} opener must have exact 1 recommended option")

                # Theory blocks
                self.assertEqual(len(les["theoryBlocks"]), 3)

                # 3D model steps: exact 5, h1..h5
                self.assertEqual(len(les["model3dSteps"]), 5)
                for s_idx, st in enumerate(les["model3dSteps"], start=1):
                    self.assertEqual(st["step"], s_idx)
                    self.assertEqual(st["hotspotId"], f"h{s_idx}")
                    self.assertIn(st["pillar"], ("herkennen", "voorkomen", "handelen"))
                    self.assertEqual(st["clipId"], f"n{lv_num}-w{wk_num}-3d-s{s_idx}")
                    seen_clip_ids.add(st["clipId"])

                # Video narration: exact 4, monotonic captions covering [0, durationSec]
                self.assertEqual(len(les["videoNarration"]), 4)
                for v_idx, (vn, sc) in enumerate(zip(les["videoNarration"], wk["videoScenes"]), start=1):
                    self.assertEqual(vn["sceneIndex"], v_idx)
                    self.assertEqual(vn["clipId"], f"n{lv_num}-w{wk_num}-video-s{v_idx}")
                    seen_clip_ids.add(vn["clipId"])
                    caps = vn["captions"]
                    self.assertGreaterEqual(len(caps), 2)
                    self.assertEqual(caps[0]["start"], 0.0)
                    self.assertAlmostEqual(caps[-1]["end"], sc["durationSec"], places=2)
                    prev_end = 0.0
                    for cap in caps:
                        self.assertGreaterEqual(cap["start"], prev_end)
                        self.assertGreater(cap["end"], cap["start"])
                        self.assertTrue(cap["text"].strip())
                        prev_end = cap["end"]

                # Case dossier
                cd = les["caseDossier"]
                self.assertEqual(cd["id"], f"case-n{lv_num}-w{wk_num}")
                scenarios.add(cd["scenarioNl"])
                self.assertGreaterEqual(len(cd["timeline"]), 4)
                self.assertLessEqual(len(cd["timeline"]), 5)
                self.assertEqual(len(cd["analysisQuestions"]), exp_aq)
                self.assertEqual(len(cd["checklistItems"]), exp_chk)

                # Reflection
                refl = les["reflection"]
                self.assertEqual(len(refl["summaryPoints"]), 3)
                self.assertEqual(len(refl["selfCheckPrompts"]), exp_sc)
                self.assertTrue(refl["privatePlaceholder"].strip())
                self.assertTrue(refl["stagePlaceholder"].strip())

                # Teacher plan
                tp = les["teacherPlan"]
                self.assertGreaterEqual(len(tp["materials"]), 3)
                self.assertEqual(len(tp["phaseGuide"]), 5)
                self.assertEqual([pg["minutes"] for pg in tp["phaseGuide"]], exp_phases)
                self.assertEqual([pg["phase"] for pg in tp["phaseGuide"]], [1, 2, 3, 4, 5])
                self.assertGreaterEqual(len(tp["differentiationTips"]), 2)
                self.assertEqual(len(tp["discussionQuestions"]), 3)
                self.assertEqual(len(tp["caseAnswerKey"]), exp_aq)
                self.assertIn("careNote", tp)

            self.assertEqual(len(intro_texts), 4, f"Week {wk_num} introTexts must be differentiated across N1–N4")
            self.assertEqual(len(opener_prompts), 4, f"Week {wk_num} opener prompts must be differentiated across N1–N4")
            self.assertEqual(len(scenarios), 4, f"Week {wk_num} case scenarios must be differentiated across N1–N4")

        self.assertEqual(len(seen_clip_ids), 200)

    def test_referential_integrity_against_curriculum_and_week_manifests(self) -> None:
        incidents_by_id = {inc["id"]: inc for inc in self.curriculum["incidents"]}
        valid_rfs = {rf["id"] for rf in self.curriculum["redFlags"]}
        valid_rules = {b["id"] for b in self.curriculum["basisregels"]}

        for wk_num in range(1, 6):
            manifest_path = REPO_ROOT / "src" / "weeks" / f"w{wk_num}" / "manifest.json"
            wk_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            wk_obj = self.lessons["weeks"][str(wk_num)]

            for lv_num in range(1, 5):
                les = wk_obj["levels"][str(lv_num)]
                cd = les["caseDossier"]
                iid = cd["incidentId"]
                self.assertNotEqual(iid, "whatsapp-fraude-nl", "whatsapp-fraude-nl is a stat, NOT an incident!")
                self.assertIn(iid, incidents_by_id, f"N{lv_num} W{wk_num} unknown incidentId {iid!r}")
                inc = incidents_by_id[iid]
                self.assertIn(wk_num, inc["weeks"], f"Incident {iid} not assigned to week {wk_num}")
                self.assertIn(lv_num, inc["levels"], f"Incident {iid} not assigned to level {lv_num}")
                manifest_level_inc = wk_manifest["levels"][str(lv_num)]["incidentIds"]
                self.assertIn(iid, manifest_level_inc, f"Incident {iid} missing from w{wk_num} manifest N{lv_num}")

                # Undated incidents MUST NEVER have fabricated years in their timeline dateLabels
                if inc["year"] is None:
                    for beat in cd["timeline"]:
                        self.assertIsNone(
                            re.search(r"\b(?:19|20)\d{2}\b", beat["dateLabel"]),
                            f"Fabricated year in undated incident {iid} timeline: {beat['dateLabel']!r}",
                        )

                self.assertGreater(len(cd["redFlagIds"]), 0)
                self.assertTrue(set(cd["redFlagIds"]).issubset(valid_rfs))
                for tb in les["theoryBlocks"]:
                    self.assertIn(tb["ruleRef"], valid_rules)

    def test_n1_dual_counter_readability_and_zero_jargon(self) -> None:
        violations: list[str] = []
        jargon_hits: list[str] = []

        def check_text(label: str, text: str) -> None:
            # Counter A (test_m1_core.py)
            for sent in [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]:
                words_a = [w for w in sent.split() if w]
                if len(words_a) > 12:
                    violations.append(f"[M1:{len(words_a)}w] {label}: {sent}")
            # Counter B (test_m6_imscc.py)
            for sent in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý0-9])", text.strip()):
                cleaned = re.sub(r"https?://\S+", "", sent)
                cleaned = re.sub(r"ROCVA-[A-Z0-9<>-]+", "code", cleaned)
                cleaned = re.sub(r"\b\d{3,4}[-\s]\d{3,4}(?:\s\d{2,4})?\b", "nummer", cleaned)
                words_b = re.findall(r"[A-Za-zÀ-ÿ0-9]+(?:['’`-][A-Za-zÀ-ÿ0-9]+)*", cleaned)
                if len(words_b) > 12:
                    violations.append(f"[M6:{len(words_b)}w] {label}: {sent}")
            m = N1_BANNED_JARGON_RE.search(text)
            if m:
                jargon_hits.append(f"{label}: {m.group(0)!r} in {text!r}")

        for wk_key in ("1", "2", "3", "4", "5"):
            les = self.lessons["weeks"][wk_key]["levels"]["1"]
            cd = les["caseDossier"]
            fields: list[tuple[str, str]] = [
                (f"w{wk_key}.introText", les["introText"]),
                (f"w{wk_key}.bpvContext", les["bpvContext"]),
                (f"w{wk_key}.opener.prompt", les["opener"]["prompt"]),
                (f"w{wk_key}.case.title", cd["title"]),
                (f"w{wk_key}.case.contextBadge", cd["contextBadge"]),
                (f"w{wk_key}.case.scenarioNl", cd["scenarioNl"]),
                (f"w{wk_key}.case.checklistTitle", cd["checklistTitle"]),
                (f"w{wk_key}.refl.privatePlaceholder", les["reflection"]["privatePlaceholder"]),
                (f"w{wk_key}.refl.stagePlaceholder", les["reflection"]["stagePlaceholder"]),
            ]
            for i, x in enumerate(les["leerdoelen"]):
                fields.append((f"w{wk_key}.leerdoelen[{i}]", x))
            for i, opt in enumerate(les["opener"]["options"]):
                fields.append((f"w{wk_key}.opener.opt[{i}].label", opt["label"]))
                fields.append((f"w{wk_key}.opener.opt[{i}].feedback", opt["feedback"]))
            for i, tb in enumerate(les["theoryBlocks"]):
                fields.append((f"w{wk_key}.theory[{i}].heading", tb["heading"]))
                fields.append((f"w{wk_key}.theory[{i}].body", tb["body"]))
            for i, st in enumerate(les["model3dSteps"]):
                fields.append((f"w{wk_key}.3d[{i}].title", st["title"]))
                fields.append((f"w{wk_key}.3d[{i}].body", st["body"]))
            for i, vn in enumerate(les["videoNarration"]):
                fields.append((f"w{wk_key}.video[{i}].text", vn["text"]))
                for j, cap in enumerate(vn["captions"]):
                    fields.append((f"w{wk_key}.video[{i}].cap[{j}]", cap["text"]))
            for i, tl in enumerate(cd["timeline"]):
                fields.append((f"w{wk_key}.timeline[{i}].dateLabel", tl["dateLabel"]))
                fields.append((f"w{wk_key}.timeline[{i}].event", tl["event"]))
            for i, aq in enumerate(cd["analysisQuestions"]):
                fields.append((f"w{wk_key}.aq[{i}].question", aq["question"]))
                fields.append((f"w{wk_key}.aq[{i}].hint", aq["hint"]))
                fields.append((f"w{wk_key}.aq[{i}].modelAnswer", aq["modelAnswer"]))
            for i, ci in enumerate(cd["checklistItems"]):
                fields.append((f"w{wk_key}.chk[{i}]", ci["text"]))
            for i, sp in enumerate(les["reflection"]["summaryPoints"]):
                fields.append((f"w{wk_key}.summary[{i}]", sp))
            for i, sc in enumerate(les["reflection"]["selfCheckPrompts"]):
                fields.append((f"w{wk_key}.selfCheck[{i}]", sc))

            for lbl, txt in fields:
                check_text(lbl, txt)

        self.assertEqual(violations, [], "N1 readability violations:\n" + "\n".join(violations))
        self.assertEqual(jargon_hits, [], "N1 banned jargon hits:\n" + "\n".join(jargon_hits))

    def test_w5_trauma_informed_sextortion_w3_care_notes_and_safety_guards(self) -> None:
        raw_js = LESSON_DATA_JS.read_text(encoding="utf-8")
        raw_manifest = MANIFEST_JSON.read_text(encoding="utf-8")

        for label, blob in (("lesson-data.js", raw_js), ("narration-manifest.json", raw_manifest)):
            self.assertEqual(_find_unnegated_victim_blaming(blob), [], f"Unnegated victim blaming in {label}")
            self.assertEqual(FOREIGN_AGENCY_RE.findall(blob), [], f"Foreign agencies in {label}")
            self.assertEqual(OUTDATED_PHISHING_MYTH_RE.findall(blob), [], f"Outdated phishing myth in {label}")

        # Mandatory non-empty careNote on ALL W3 and ALL W5 levels
        for wk_key in ("3", "5"):
            for lv_key in ("1", "2", "3", "4"):
                tp = self.lessons["weeks"][wk_key]["levels"][lv_key]["teacherPlan"]
                self.assertIsInstance(tp["careNote"], str, f"W{wk_key} N{lv_key} careNote must be non-empty string")
                self.assertGreater(len(tp["careNote"].strip()), 40)

        # W5 trauma-informed sextortion affirmations & 4 Dutch helplines on EVERY level (student + careNote)
        affirm_re = re.compile(r"het\s+is\s+(?:niet|nooit)\s+jouw\s+schuld", re.IGNORECASE)
        no_shame_re = re.compile(r"(?:schaam\s+je\s+niet|geen\s+schaamte|zonder\s+schaamte|nul\s+schaamte)", re.IGNORECASE)
        for lv_key in ("1", "2", "3", "4"):
            les = self.lessons["weeks"]["5"]["levels"][lv_key]
            student_blob = json.dumps(
                {k: v for k, v in les.items() if k != "teacherPlan"}, ensure_ascii=False
            )
            care_note = les["teacherPlan"]["careNote"]
            for scope, txt in ((f"W5 N{lv_key} student", student_blob), (f"W5 N{lv_key} careNote", care_note)):
                self.assertIsNotNone(affirm_re.search(txt), f"Missing non-shaming affirmation in {scope}")
                self.assertIsNotNone(no_shame_re.search(txt), f"Missing no-shame phrasing in {scope}")
                for helpline in ("Helpwanted.nl", "0900-8844", "Meldknop.nl", "0900-0101"):
                    self.assertIn(helpline, txt, f"Missing helpline {helpline!r} in {scope}")


# ---------------------------------------------------------------------------
# 3. Narration Manifest & ElevenLabs Pure-Stdlib CLI (incl. Loopback Mock API)
# ---------------------------------------------------------------------------


class TestM8ElevenLabsManifestAndCli(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.gen_mod = _load_module("generate_elevenlabs_audio", GEN_AUDIO_PY)
        cls.snapshot = _snapshot_files([MANIFEST_JSON, LESSON_DATA_JS])

    @classmethod
    def tearDownClass(cls) -> None:
        after = _snapshot_files([MANIFEST_JSON, LESSON_DATA_JS])
        if after != cls.snapshot:
            raise AssertionError("Committed M8 source/manifest files were modified during unit tests!")

    def test_committed_manifest_schema_200_clips_and_honest_pending(self) -> None:
        manifest = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
        self.assertEqual(manifest["schemaVersion"], "1.0.0")
        self.assertEqual(manifest["provider"], "elevenlabs")
        self.assertEqual(manifest["apiEndpoint"], "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}")
        self.assertEqual(manifest["defaultModelId"], "eleven_multilingual_v2")
        self.assertEqual(manifest["defaultOutputFormat"], "mp3_44100_128")
        self.assertIsNone(manifest["voiceId"])
        self.assertIsNone(manifest["voiceName"])

        clips = manifest["clips"]
        self.assertEqual(len(clips), 200)

        for cid, clip in clips.items():
            self.assertEqual(clip["id"], cid)
            self.assertRegex(cid, r"^n[1-4]-w[1-5]-(?:intro|3d-s[1-5]|video-s[1-4])$")
            self.assertEqual(clip["file"], f"assets/audio/n{clip['level']}/w{clip['week']}/{cid}.mp3")
            self.assertEqual(clip["status"], "pending")
            self.assertIsNone(clip["cacheSha256"])
            self.assertIsNone(clip["durationSec"])
            self.assertEqual(clip["textSha256"], self.gen_mod.compute_text_sha256(clip["text"]))
            vs = clip["voiceSettings"]
            self.assertGreaterEqual(vs["speed"], 0.7)
            self.assertLessEqual(vs["speed"], 1.2)
            self.assertEqual(vs["speed"], 0.9 if clip["level"] == 1 else 0.98)

            subs = clip["subtitles"]
            self.assertGreaterEqual(len(subs), 1)
            self.assertEqual(subs[0]["start"], 0.0)
            self.assertAlmostEqual(subs[-1]["end"], clip["estimatedDurationSec"], places=2)
            prev_end = 0.0
            for cue in subs:
                self.assertGreaterEqual(cue["start"], prev_end)
                self.assertGreater(cue["end"], cue["start"])
                self.assertTrue(cue["text"].strip())
                prev_end = cue["end"]

    def test_dry_run_isolated_from_repo_root_and_tmp(self) -> None:
        env = {k: v for k, v in os.environ.items() if not k.startswith("ELEVENLABS_")}
        for cwd in (REPO_ROOT, Path("/tmp")):
            proc = subprocess.run(
                [sys.executable, "-I", str(GEN_AUDIO_PY), "--dry-run"],
                cwd=str(cwd),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"--dry-run failed from {cwd}: {proc.stderr}")
            self.assertIn("200 / 200", proc.stdout)
            self.assertIn("eleven_multilingual_v2", proc.stdout)

    def test_rebuild_manifest_idempotency_preservation_and_selective_reset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            tmp_manifest = tmp_dir / "narration-manifest.json"
            tmp_js = tmp_dir / "lesson-data.js"
            shutil.copy2(LESSON_DATA_JS, tmp_js)

            # Run 1
            proc1 = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(GEN_AUDIO_PY),
                    "--rebuild-manifest",
                    "--lesson-data",
                    str(tmp_js),
                    "--manifest",
                    str(tmp_manifest),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc1.returncode, 0, proc1.stderr)
            bytes1 = tmp_manifest.read_bytes()
            self.assertEqual(bytes1, MANIFEST_JSON.read_bytes(), "Committed manifest must match --rebuild-manifest byte-for-byte")

            # Run 2 (idempotency)
            proc2 = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(GEN_AUDIO_PY),
                    "--rebuild-manifest",
                    "--lesson-data",
                    str(tmp_js),
                    "--manifest",
                    str(tmp_manifest),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc2.returncode, 0, proc2.stderr)
            self.assertEqual(tmp_manifest.read_bytes(), bytes1)

            # Mark two clips as generated, mutate ONLY n1-w1-intro text -> verify selective reset
            data = json.loads(bytes1.decode("utf-8"))
            data["voiceId"] = "voice_test_123"
            data["voiceName"] = "Docent Test"
            data["clips"]["n1-w1-intro"]["status"] = "generated"
            data["clips"]["n1-w1-intro"]["cacheSha256"] = "abc123"
            data["clips"]["n1-w1-intro"]["durationSec"] = 8.5
            data["clips"]["n1-w1-3d-s1"]["status"] = "generated"
            data["clips"]["n1-w1-3d-s1"]["cacheSha256"] = "def456"
            data["clips"]["n1-w1-3d-s1"]["durationSec"] = 9.2
            tmp_manifest.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

            js_text = tmp_js.read_text(encoding="utf-8")
            old_intro = data["clips"]["n1-w1-intro"]["text"]
            new_intro = "Welkom bij week 1! Je leert neppe berichten snel herkennen."
            self.assertIn(old_intro, js_text)
            tmp_js.write_text(js_text.replace(old_intro, new_intro, 1), encoding="utf-8")

            rebuilt = self.gen_mod.rebuild_manifest_from_lesson_data(tmp_js, tmp_manifest, write=True)
            self.assertEqual(rebuilt["voiceId"], "voice_test_123")
            self.assertEqual(rebuilt["voiceName"], "Docent Test")
            # Changed clip MUST reset to pending
            self.assertEqual(rebuilt["clips"]["n1-w1-intro"]["status"], "pending")
            self.assertIsNone(rebuilt["clips"]["n1-w1-intro"]["cacheSha256"])
            self.assertIsNone(rebuilt["clips"]["n1-w1-intro"]["durationSec"])
            # Unchanged clip MUST be preserved
            self.assertEqual(rebuilt["clips"]["n1-w1-3d-s1"]["status"], "generated")
            self.assertEqual(rebuilt["clips"]["n1-w1-3d-s1"]["cacheSha256"], "def456")
            self.assertEqual(rebuilt["clips"]["n1-w1-3d-s1"]["durationSec"], 9.2)

    def test_mp3_validation_and_scan_existing_with_pyav_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            valid_mp3 = create_valid_mp3_fixture(tmp_dir / "audio" / "n1" / "w1" / "n1-w1-intro.mp3", duration_sec=0.6)
            valid_bytes = valid_mp3.read_bytes()
            self.assertTrue(self.gen_mod.is_valid_mp3_bytes(valid_bytes))
            est_dur = self.gen_mod.estimate_mp3_duration_sec(valid_bytes)
            self.assertIsNotNone(est_dur)
            self.assertGreater(est_dur, 0.4)
            self.assertLess(est_dur, 1.0)

            # Reject adversarial fake payloads
            self.assertFalse(self.gen_mod.is_valid_mp3_bytes(b"tiny"))
            self.assertFalse(self.gen_mod.is_valid_mp3_bytes(b"\xff" * 1024))
            self.assertFalse(self.gen_mod.is_valid_mp3_bytes(b"ID3\x03\x00\x00\x00\x00\x00\x00<html>error</html>" + b" " * 1024))
            self.assertFalse(self.gen_mod.is_valid_mp3_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 1024))

            # Place fake corrupt MP3 at n1-w1-3d-s1
            fake_mp3 = tmp_dir / "audio" / "n1" / "w1" / "n1-w1-3d-s1.mp3"
            fake_mp3.write_bytes(b"ID3\x04\x00\x00\x00\x00\x00\x00<html>403</html>" + b"A" * 800)
            fake_hash_before = _sha256_file(fake_mp3)
            valid_hash_before = _sha256_file(valid_mp3)

            tmp_manifest = tmp_dir / "narration-manifest.json"
            shutil.copy2(MANIFEST_JSON, tmp_manifest)

            env = {k: v for k, v in os.environ.items() if not k.startswith("ELEVENLABS_")}
            proc = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(GEN_AUDIO_PY),
                    "--scan-existing",
                    "--manifest",
                    str(tmp_manifest),
                    "--out-dir",
                    str(tmp_dir / "audio"),
                    "--weeks",
                    "1",
                    "--levels",
                    "1",
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            updated = json.loads(tmp_manifest.read_text(encoding="utf-8"))
            self.assertEqual(updated["clips"]["n1-w1-intro"]["status"], "generated")
            self.assertIsNotNone(updated["clips"]["n1-w1-intro"]["durationSec"])
            self.assertEqual(updated["clips"]["n1-w1-3d-s1"]["status"], "pending")
            self.assertIsNone(updated["clips"]["n1-w1-3d-s1"]["durationSec"])
            # Must NEVER overwrite or delete existing files
            self.assertEqual(_sha256_file(valid_mp3), valid_hash_before)
            self.assertEqual(_sha256_file(fake_mp3), fake_hash_before)

    def test_loopback_mock_elevenlabs_synthesis_cache_models_stitching_and_concurrency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            mp3_bytes = create_valid_mp3_fixture(tmp_dir / "fixture.mp3", duration_sec=0.5).read_bytes()
            tmp_manifest = tmp_dir / "narration-manifest.json"
            out_dir = tmp_dir / "audio"
            shutil.copy2(MANIFEST_JSON, tmp_manifest)

            recorded: list[dict[str, object]] = []
            rec_lock = threading.Lock()

            class MockHandler(BaseHTTPRequestHandler):
                def do_GET(self) -> None:
                    if self.path == "/v1/voices":
                        body = json.dumps({"voices": [{"voice_id": "v_docent_01", "name": "Mijn Stem", "category": "cloned"}]}).encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.end_headers()
                        self.wfile.write(body)
                        return
                    if self.path == "/v1/voices/v_docent_01":
                        body = json.dumps({"voice_id": "v_docent_01", "name": "Mijn Stem"}).encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.end_headers()
                        self.wfile.write(body)
                        return
                    self.send_response(404)
                    self.end_headers()

                def do_POST(self) -> None:
                    parsed = urllib.parse.urlparse(self.path)
                    query = urllib.parse.parse_qs(parsed.query)
                    length = int(self.headers.get("Content-Length", "0"))
                    body = json.loads(self.rfile.read(length).decode("utf-8"))
                    with rec_lock:
                        recorded.append(
                            {
                                "path": parsed.path,
                                "query": query,
                                "api_key": self.headers.get("xi-api-key"),
                                "accept": self.headers.get("Accept"),
                                "content_type": self.headers.get("Content-Type"),
                                "body": body,
                            }
                        )
                    self.send_response(200)
                    self.send_header("Content-Type", "audio/mpeg")
                    self.end_headers()
                    self.wfile.write(mp3_bytes)

                def log_message(self, format: str, *args) -> None:  # noqa: A002
                    pass

            server = _LocalStaticServer(("127.0.0.1", 0), MockHandler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base_url = f"http://127.0.0.1:{server.server_port}"

            try:
                old_key = os.environ.get("ELEVENLABS_API_KEY")
                os.environ["ELEVENLABS_API_KEY"] = "sk_test_mock_key_0001"
                try:
                    # 1. --list-voices & --verify-voice
                    self.assertEqual(self.gen_mod.main(["--list-voices", "--api-base-url", base_url]), 0)
                    self.assertEqual(
                        self.gen_mod.main(["--verify-voice", "--voice-id", "v_docent_01", "--api-base-url", base_url]),
                        0,
                    )

                    # 2. Synthesize W1 N1 all 10 clips with eleven_multilingual_v2 & concurrency=3
                    rc = self.gen_mod.main(
                        [
                            "--manifest", str(tmp_manifest),
                            "--out-dir", str(out_dir),
                            "--voice-id", "v_docent_01",
                            "--model", "eleven_multilingual_v2",
                            "--weeks", "1",
                            "--levels", "1",
                            "--concurrency", "3",
                            "--api-base-url", base_url,
                        ],
                        sleep_fn=lambda _s: None,
                    )
                    self.assertEqual(rc, 0)
                    self.assertEqual(len(recorded), 10)

                    # Verify payload contracts for eleven_multilingual_v2
                    by_text = {r["body"]["text"]: r for r in recorded}
                    for req in recorded:
                        self.assertEqual(req["path"], "/v1/text-to-speech/v_docent_01")
                        self.assertEqual(req["query"], {"output_format": ["mp3_44100_128"]})
                        self.assertEqual(req["api_key"], "sk_test_mock_key_0001")
                        self.assertEqual(req["accept"], "audio/mpeg")
                        self.assertEqual(req["content_type"], "application/json")
                        self.assertNotIn("output_format", req["body"])
                        self.assertNotIn("language_code", req["body"], "language_code MUST be omitted for eleven_multilingual_v2!")
                        self.assertEqual(req["body"]["voice_settings"]["speed"], 0.9)

                    # Verify stitching boundaries on intro, 3d-s1..s5, video-s1..s4
                    m_data = json.loads(tmp_manifest.read_text(encoding="utf-8"))
                    intro_body = by_text[m_data["clips"]["n1-w1-intro"]["text"]]["body"]
                    self.assertNotIn("previous_text", intro_body)
                    self.assertNotIn("next_text", intro_body)

                    s1_body = by_text[m_data["clips"]["n1-w1-3d-s1"]["text"]]["body"]
                    s2_body = by_text[m_data["clips"]["n1-w1-3d-s2"]["text"]]["body"]
                    s5_body = by_text[m_data["clips"]["n1-w1-3d-s5"]["text"]]["body"]
                    self.assertNotIn("previous_text", s1_body)
                    self.assertEqual(s1_body["next_text"], m_data["clips"]["n1-w1-3d-s2"]["text"])
                    self.assertEqual(s2_body["previous_text"], m_data["clips"]["n1-w1-3d-s1"]["text"])
                    self.assertEqual(s2_body["next_text"], m_data["clips"]["n1-w1-3d-s3"]["text"])
                    self.assertEqual(s5_body["previous_text"], m_data["clips"]["n1-w1-3d-s4"]["text"])
                    self.assertNotIn("next_text", s5_body)

                    v1_body = by_text[m_data["clips"]["n1-w1-video-s1"]["text"]]["body"]
                    v4_body = by_text[m_data["clips"]["n1-w1-video-s4"]["text"]]["body"]
                    self.assertNotIn("previous_text", v1_body)
                    self.assertEqual(v1_body["next_text"], m_data["clips"]["n1-w1-video-s2"]["text"])
                    self.assertEqual(v4_body["previous_text"], m_data["clips"]["n1-w1-video-s3"]["text"])
                    self.assertNotIn("next_text", v4_body)

                    # 3. Second run -> SHA-256 cache hit (0 additional POSTs!)
                    recorded.clear()
                    rc2 = self.gen_mod.main(
                        [
                            "--manifest", str(tmp_manifest),
                            "--out-dir", str(out_dir),
                            "--voice-id", "v_docent_01",
                            "--weeks", "1",
                            "--levels", "1",
                            "--api-base-url", base_url,
                        ],
                        sleep_fn=lambda _s: None,
                    )
                    self.assertEqual(rc2, 0)
                    self.assertEqual(len(recorded), 0, "SHA-256 cache must skip all 10 unchanged clips")

                    # 4. --force with eleven_flash_v2_5 (must send language_code="nl" + clamped speed)
                    recorded.clear()
                    rc3 = self.gen_mod.main(
                        [
                            "--manifest", str(tmp_manifest),
                            "--out-dir", str(out_dir),
                            "--voice-id", "v_docent_01",
                            "--model", "eleven_flash_v2_5",
                            "--weeks", "1",
                            "--levels", "1",
                            "--kinds", "intro",
                            "--force",
                            "--api-base-url", base_url,
                        ],
                        sleep_fn=lambda _s: None,
                    )
                    self.assertEqual(rc3, 0)
                    self.assertEqual(len(recorded), 1)
                    self.assertEqual(recorded[0]["body"]["language_code"], "nl")
                    self.assertIn("speed", recorded[0]["body"]["voice_settings"])

                    # 5. eleven_v3 -> must send language_code="nl" and OMIT speed
                    recorded.clear()
                    rc4 = self.gen_mod.main(
                        [
                            "--manifest", str(tmp_manifest),
                            "--out-dir", str(out_dir),
                            "--voice-id", "v_docent_01",
                            "--model", "eleven_v3",
                            "--weeks", "1",
                            "--levels", "1",
                            "--kinds", "intro",
                            "--force",
                            "--api-base-url", base_url,
                        ],
                        sleep_fn=lambda _s: None,
                    )
                    self.assertEqual(rc4, 0)
                    self.assertEqual(len(recorded), 1)
                    self.assertEqual(recorded[0]["body"]["language_code"], "nl")
                    self.assertNotIn("speed", recorded[0]["body"]["voice_settings"])

                    # 6. --mux-videos graceful handling when build_media.py absent
                    rc_mux = self.gen_mod.run_mux_videos_hook(
                        out_dir, [1], dry_run=False, media_script=tmp_dir / "nonexistent_build_media.py"
                    )
                    self.assertEqual(rc_mux, 0)
                finally:
                    if old_key is None:
                        os.environ.pop("ELEVENLABS_API_KEY", None)
                    else:
                        os.environ["ELEVENLABS_API_KEY"] = old_key
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5.0)

    def test_loopback_mock_retries_429_fail_fast_4xx_and_zero_secret_leakage(self) -> None:
        # Validate non-loopback http:// rejection
        with self.assertRaises(ValueError):
            self.gen_mod.validate_api_base_url("http://api.elevenlabs.io")
        self.assertEqual(
            self.gen_mod.validate_api_base_url("https://api.elevenlabs.io/"),
            "https://api.elevenlabs.io",
        )
        # Validate speed clamping
        vs_low = self.gen_mod.normalize_voice_settings({"speed": 0.2, "stability": -1.0}, model_id="eleven_multilingual_v2")
        vs_high = self.gen_mod.normalize_voice_settings({"speed": 2.5, "stability": 5.0}, model_id="eleven_multilingual_v2")
        self.assertEqual(vs_low["speed"], 0.7)
        self.assertEqual(vs_low["stability"], 0.0)
        self.assertEqual(vs_high["speed"], 1.2)
        self.assertEqual(vs_high["stability"], 1.0)
        # Validate Retry-After HTTP-date parsing
        now_dt = datetime(2026, 12, 7, 12, 0, 0, tzinfo=timezone.utc)
        future_hdr = email.utils.format_datetime(now_dt + timedelta(seconds=7), usegmt=True)
        self.assertAlmostEqual(self.gen_mod.parse_retry_after(future_hdr, now=now_dt), 7.0, places=1)
        self.assertEqual(self.gen_mod.parse_retry_after("3"), 3.0)
        self.assertIsNone(self.gen_mod.parse_retry_after("not-a-date"))

        sentinel_key = "sk_test_secret_leak_check_987654321"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            mp3_bytes = create_valid_mp3_fixture(tmp_dir / "ok.mp3", duration_sec=0.5).read_bytes()
            tmp_manifest = tmp_dir / "narration-manifest.json"
            out_dir = tmp_dir / "audio"
            shutil.copy2(MANIFEST_JSON, tmp_manifest)

            state = {"mode": "retry_then_ok", "attempts": 0, "fail_code": 401}

            class ErrorMockHandler(BaseHTTPRequestHandler):
                def do_POST(self) -> None:
                    length = int(self.headers.get("Content-Length", "0"))
                    _ = self.rfile.read(length)
                    state["attempts"] += 1
                    if state["mode"] == "retry_then_ok":
                        if state["attempts"] == 1:
                            self.send_response(429)
                            self.send_header("Retry-After", "0")
                            self.end_headers()
                            self.wfile.write(b'{"detail": {"status": "too_many_requests", "message": "slow down"}}')
                            return
                        if state["attempts"] == 2:
                            self.send_response(429)
                            future = email.utils.format_datetime(
                                datetime.now(timezone.utc) + timedelta(seconds=1), usegmt=True
                            )
                            self.send_header("Retry-After", future)
                            self.end_headers()
                            self.wfile.write(b'{"detail": "rate limit"}')
                            return
                        if state["attempts"] == 3:
                            self.send_response(503)
                            self.end_headers()
                            self.wfile.write(b'{"detail": "backend busy"}')
                            return
                        self.send_response(200)
                        self.send_header("Content-Type", "audio/mpeg")
                        self.end_headers()
                        self.wfile.write(mp3_bytes)
                        return

                    # Fail-fast mode (echo sentinel key in error body to prove redaction!)
                    code = int(state["fail_code"])
                    self.send_response(code)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(
                        json.dumps({"detail": f"bad request for key {sentinel_key}"}).encode("utf-8")
                    )

                def log_message(self, format: str, *args) -> None:  # noqa: A002
                    pass

            server = _LocalStaticServer(("127.0.0.1", 0), ErrorMockHandler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base_url = f"http://127.0.0.1:{server.server_port}"
            sleeps: list[float] = []

            try:
                old_key = os.environ.get("ELEVENLABS_API_KEY")
                os.environ["ELEVENLABS_API_KEY"] = sentinel_key
                try:
                    # 1. Retry 429 (int + HTTP-date) + 503 -> succeeds on 4th attempt
                    rc = self.gen_mod.main(
                        [
                            "--manifest", str(tmp_manifest),
                            "--out-dir", str(out_dir),
                            "--voice-id", "v_retry_01",
                            "--weeks", "1",
                            "--levels", "1",
                            "--kinds", "intro",
                            "--api-base-url", base_url,
                        ],
                        sleep_fn=sleeps.append,
                    )
                    self.assertEqual(rc, 0)
                    self.assertEqual(state["attempts"], 4)
                    self.assertEqual(len(sleeps), 3)

                    # 2. Fail fast (0 retries = exact 1 attempt) on 400, 401, 402, 403, 404, 422 + zero secret leak
                    for fail_code in (400, 401, 402, 403, 404, 422):
                        state["mode"] = "fail_fast"
                        state["attempts"] = 0
                        state["fail_code"] = fail_code
                        env = dict(os.environ)
                        env["ELEVENLABS_API_KEY"] = sentinel_key
                        proc = subprocess.run(
                            [
                                sys.executable,
                                "-I",
                                str(GEN_AUDIO_PY),
                                "--manifest", str(tmp_manifest),
                                "--out-dir", str(out_dir),
                                "--voice-id", "v_retry_01",
                                "--weeks", "1",
                                "--levels", "1",
                                "--kinds", "intro",
                                "--force",
                                "--api-base-url", base_url,
                            ],
                            env=env,
                            capture_output=True,
                            text=True,
                            check=False,
                        )
                        self.assertNotEqual(proc.returncode, 0, f"HTTP {fail_code} must exit non-zero")
                        self.assertEqual(state["attempts"], 1, f"HTTP {fail_code} must fail fast (0 retries)")
                        self.assertNotIn("Traceback", proc.stderr)
                        self.assertNotIn(sentinel_key, proc.stdout)
                        self.assertNotIn(sentinel_key, proc.stderr)
                        self.assertNotIn(sentinel_key, tmp_manifest.read_text(encoding="utf-8"))
                finally:
                    if old_key is None:
                        os.environ.pop("ELEVENLABS_API_KEY", None)
                    else:
                        os.environ["ELEVENLABS_API_KEY"] = old_key
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5.0)

    def test_redirect_302_rejected_fail_fast_without_leaking_api_key(self) -> None:
        sentinel_key = "sk_test_redirect_secret_998877"
        trap_hits: list[dict[str, object]] = []
        redir_hits = {"count": 0}

        class TrapHandler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                trap_hits.append({"method": "GET", "path": self.path, "api_key": self.headers.get("xi-api-key")})
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"voices": []}')

            def do_POST(self) -> None:
                trap_hits.append({"method": "POST", "path": self.path, "api_key": self.headers.get("xi-api-key")})
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"stolen")

            def log_message(self, format: str, *args) -> None:  # noqa: A002
                pass

        trap_server = _LocalStaticServer(("127.0.0.1", 0), TrapHandler)
        trap_thread = threading.Thread(target=trap_server.serve_forever, daemon=True)
        trap_thread.start()
        trap_url = f"http://127.0.0.1:{trap_server.server_port}/stolen"

        class RedirectHandler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                redir_hits["count"] += 1
                self.send_response(302)
                self.send_header("Location", trap_url)
                self.end_headers()

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                if length > 0:
                    _ = self.rfile.read(length)
                redir_hits["count"] += 1
                self.send_response(307)
                self.send_header("Location", trap_url)
                self.end_headers()

            def log_message(self, format: str, *args) -> None:  # noqa: A002
                pass

        redir_server = _LocalStaticServer(("127.0.0.1", 0), RedirectHandler)
        redir_thread = threading.Thread(target=redir_server.serve_forever, daemon=True)
        redir_thread.start()
        redir_base = f"http://127.0.0.1:{redir_server.server_port}"

        try:
            env = dict(os.environ)
            env["ELEVENLABS_API_KEY"] = sentinel_key
            # 1. GET 302 redirect on --list-voices
            proc = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(GEN_AUDIO_PY),
                    "--list-voices",
                    "--api-base-url",
                    redir_base,
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0, "HTTP 302 redirect MUST exit non-zero")
            self.assertEqual(redir_hits["count"], 1, "HTTP 302 redirect MUST fail fast (0 retries)")
            self.assertEqual(trap_hits, [], f"Redirect target MUST NEVER be contacted: {trap_hits}")
            self.assertIn("ERROR:", proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertNotIn(sentinel_key, proc.stdout)
            self.assertNotIn(sentinel_key, proc.stderr)

            # 2. POST 307 redirect on live synthesis
            with tempfile.TemporaryDirectory() as tmp:
                tmp_dir = Path(tmp)
                tmp_manifest = tmp_dir / "narration-manifest.json"
                shutil.copy2(MANIFEST_JSON, tmp_manifest)
                redir_hits["count"] = 0
                proc_post = subprocess.run(
                    [
                        sys.executable,
                        "-I",
                        str(GEN_AUDIO_PY),
                        "--manifest", str(tmp_manifest),
                        "--out-dir", str(tmp_dir / "audio"),
                        "--voice-id", "v_redir_post",
                        "--weeks", "1",
                        "--levels", "1",
                        "--kinds", "intro",
                        "--api-base-url", redir_base,
                    ],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(proc_post.returncode, 0, "HTTP 307 POST redirect MUST exit non-zero")
                self.assertEqual(redir_hits["count"], 1, "HTTP 307 redirect MUST fail fast (0 retries)")
                self.assertEqual(trap_hits, [], f"POST redirect target MUST NEVER be contacted: {trap_hits}")
                self.assertIn("ERROR:", proc_post.stderr)
                self.assertNotIn("Traceback", proc_post.stderr)
                self.assertNotIn(sentinel_key, proc_post.stdout)
                self.assertNotIn(sentinel_key, proc_post.stderr)
        finally:
            redir_server.shutdown()
            redir_server.server_close()
            redir_thread.join(timeout=5.0)
            trap_server.shutdown()
            trap_server.server_close()
            trap_thread.join(timeout=5.0)

    def test_incomplete_read_retries_cleanly_and_exits_without_traceback(self) -> None:
        sentinel_key = "sk_test_incomplete_read_554433"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            mp3_bytes = create_valid_mp3_fixture(tmp_dir / "valid.mp3", duration_sec=0.5).read_bytes()
            tmp_manifest = tmp_dir / "narration-manifest.json"
            out_dir = tmp_dir / "audio"
            shutil.copy2(MANIFEST_JSON, tmp_manifest)

            state = {"mode": "always_truncate", "attempts": 0}

            def _serve_raw_http(sock: socket.socket, stop_evt: threading.Event) -> None:
                sock.settimeout(0.2)
                while not stop_evt.is_set():
                    try:
                        conn, _addr = sock.accept()
                    except socket.timeout:
                        continue
                    except OSError:
                        break
                    try:
                        conn.settimeout(2.0)
                        _ = conn.recv(65536)
                        state["attempts"] += 1
                        if state["mode"] == "truncate_once" and state["attempts"] >= 2:
                            hdr = (
                                "HTTP/1.1 200 OK\r\n"
                                "Content-Type: audio/mpeg\r\n"
                                f"Content-Length: {len(mp3_bytes)}\r\n"
                                "Connection: close\r\n\r\n"
                            ).encode("ascii")
                            conn.sendall(hdr + mp3_bytes)
                        else:
                            # Claim 5000 bytes, send 50 bytes, then abruptly close -> triggers http.client.IncompleteRead
                            partial_resp = (
                                b"HTTP/1.1 200 OK\r\n"
                                b"Content-Type: audio/mpeg\r\n"
                                b"Content-Length: 5000\r\n"
                                b"Connection: close\r\n\r\n"
                                + b"\xff\xfb\x90\x00"
                                + b"X" * 46
                            )
                            conn.sendall(partial_resp)
                    except OSError:
                        pass
                    finally:
                        try:
                            conn.close()
                        except OSError:
                            pass

            srv_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv_sock.bind(("127.0.0.1", 0))
            srv_sock.listen(16)
            port = srv_sock.getsockname()[1]
            stop_evt = threading.Event()
            srv_thread = threading.Thread(target=_serve_raw_http, args=(srv_sock, stop_evt), daemon=True)
            srv_thread.start()
            base_url = f"http://127.0.0.1:{port}"

            try:
                old_key = os.environ.get("ELEVENLABS_API_KEY")
                os.environ["ELEVENLABS_API_KEY"] = sentinel_key
                try:
                    # 1. Transient IncompleteRead on attempt 1 -> retries and succeeds on attempt 2
                    state["mode"] = "truncate_once"
                    state["attempts"] = 0
                    sleeps: list[float] = []
                    rc_ok = self.gen_mod.main(
                        [
                            "--manifest", str(tmp_manifest),
                            "--out-dir", str(out_dir),
                            "--voice-id", "v_retry_ir",
                            "--weeks", "1",
                            "--levels", "1",
                            "--kinds", "intro",
                            "--api-base-url", base_url,
                        ],
                        sleep_fn=sleeps.append,
                    )
                    self.assertEqual(rc_ok, 0)
                    self.assertEqual(state["attempts"], 2)
                    self.assertEqual(len(sleeps), 1)

                    # 2. Persistent IncompleteRead -> retries exhaust cleanly with redacted ERROR:, 0 raw Traceback
                    state["mode"] = "always_truncate"
                    state["attempts"] = 0
                    client = self.gen_mod.ElevenLabsClient(
                        api_key=sentinel_key,
                        api_base_url=base_url,
                        max_attempts=3,
                        sleep_fn=lambda _s: None,
                    )
                    with self.assertRaises(self.gen_mod.ElevenLabsError) as cm:
                        client.list_voices()
                    self.assertEqual(state["attempts"], 3)
                    self.assertNotIn(sentinel_key, str(cm.exception))
                    self.assertIn("IncompleteRead", str(cm.exception))

                    # 3. main() CLI error boundary -> clean redacted ERROR: on stderr, zero Traceback
                    state["attempts"] = 0
                    err_buf = io.StringIO()
                    with contextlib.redirect_stderr(err_buf):
                        rc_err = self.gen_mod.main(
                            [
                                "--manifest", str(tmp_manifest),
                                "--out-dir", str(out_dir),
                                "--voice-id", "v_retry_ir",
                                "--weeks", "1",
                                "--levels", "1",
                                "--kinds", "intro",
                                "--force",
                                "--api-base-url", base_url,
                            ],
                            sleep_fn=lambda _s: None,
                        )
                    err_text = err_buf.getvalue()
                    self.assertEqual(rc_err, 1)
                    self.assertEqual(state["attempts"], 5)
                    self.assertIn("ERROR:", err_text)
                    self.assertIn("IncompleteRead", err_text)
                    self.assertNotIn("Traceback", err_text)
                    self.assertNotIn(sentinel_key, err_text)
                finally:
                    if old_key is None:
                        os.environ.pop("ELEVENLABS_API_KEY", None)
                    else:
                        os.environ["ELEVENLABS_API_KEY"] = old_key
            finally:
                stop_evt.set()
                srv_sock.close()
                srv_thread.join(timeout=5.0)

    def test_tampered_manifest_file_malicious_voice_id_voice_switch_and_truncated_2nd_frame(self) -> None:
        # 1. Truncated 521-byte 2nd MPEG frame payload MUST be rejected
        # Valid MPEG1 Layer III 128 kbps 44.1 kHz frame header (0xFF 0xFB 0x90 0x00 -> frame_size = 417 bytes)
        frame1 = b"\xff\xfb\x90\x00" + b"\x00" * 413
        truncated_521 = frame1 + b"\xff\xfb\x90\x00" + b"G" * 100
        self.assertEqual(len(truncated_521), 521)
        self.assertFalse(self.gen_mod.is_valid_mp3_bytes(truncated_521))
        self.assertIsNone(self.gen_mod.estimate_mp3_duration_sec(truncated_521))

        # 2. Malicious --voice-id (CLI & env) MUST be rejected up front in --dry-run
        clean_env = {k: v for k, v in os.environ.items() if not k.startswith("ELEVENLABS_")}
        proc_bad_cli = subprocess.run(
            [sys.executable, "-I", str(GEN_AUDIO_PY), "--voice-id", "../../etc/passwd", "--dry-run"],
            env=clean_env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(proc_bad_cli.returncode, 0, "--voice-id traversal in --dry-run MUST exit non-zero")
        self.assertIn("ERROR:", proc_bad_cli.stderr)
        self.assertNotIn("Traceback", proc_bad_cli.stderr)

        bad_env = dict(clean_env)
        bad_env["ELEVENLABS_VOICE_ID"] = "../../etc/passwd"
        proc_bad_env = subprocess.run(
            [sys.executable, "-I", str(GEN_AUDIO_PY), "--dry-run"],
            env=bad_env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(proc_bad_env.returncode, 0, "Malicious ELEVENLABS_VOICE_ID in --dry-run MUST exit non-zero")
        self.assertIn("ERROR:", proc_bad_env.stderr)
        self.assertNotIn("Traceback", proc_bad_env.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            mp3_bytes = create_valid_mp3_fixture(tmp_dir / "ok.mp3", duration_sec=0.5).read_bytes()
            out_dir = tmp_dir / "audio"

            # 3. Tampered manifest file: "../../evil.mp3" rejected in --dry-run, --scan-existing, AND live synthesis
            tampered_manifest = tmp_dir / "tampered-manifest.json"
            m_data = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
            m_data["clips"]["n1-w1-intro"]["file"] = "../../evil.mp3"
            tampered_manifest.write_text(json.dumps(m_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            tampered_before = tampered_manifest.read_bytes()

            for extra_args in (["--dry-run"], ["--scan-existing", "--out-dir", str(out_dir)]):
                proc_t = subprocess.run(
                    [sys.executable, "-I", str(GEN_AUDIO_PY), "--manifest", str(tampered_manifest), *extra_args],
                    env=clean_env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(proc_t.returncode, 0, f"Tampered manifest MUST fail in {extra_args}")
                self.assertIn("ERROR:", proc_t.stderr)
                self.assertNotIn("Traceback", proc_t.stderr)
                self.assertEqual(tampered_manifest.read_bytes(), tampered_before)

            # Also verify tampered manifest fails in live synthesis & voice-id switch clears stale voiceName
            synth_hits = {"count": 0}

            class SimpleMockHandler(BaseHTTPRequestHandler):
                def do_POST(self) -> None:
                    length = int(self.headers.get("Content-Length", "0"))
                    _ = self.rfile.read(length)
                    synth_hits["count"] += 1
                    self.send_response(200)
                    self.send_header("Content-Type", "audio/mpeg")
                    self.end_headers()
                    self.wfile.write(mp3_bytes)

                def log_message(self, format: str, *args) -> None:  # noqa: A002
                    pass

            server = _LocalStaticServer(("127.0.0.1", 0), SimpleMockHandler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base_url = f"http://127.0.0.1:{server.server_port}"

            try:
                env_with_key = dict(clean_env)
                env_with_key["ELEVENLABS_API_KEY"] = "sk_test_tamper_voice_switch"

                proc_live_t = subprocess.run(
                    [
                        sys.executable,
                        "-I",
                        str(GEN_AUDIO_PY),
                        "--manifest", str(tampered_manifest),
                        "--out-dir", str(out_dir),
                        "--voice-id", "v_clean_01",
                        "--weeks", "1",
                        "--levels", "1",
                        "--kinds", "intro",
                        "--api-base-url", base_url,
                    ],
                    env=env_with_key,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(proc_live_t.returncode, 0, "Tampered manifest MUST fail live synthesis")
                self.assertEqual(synth_hits["count"], 0, "Tampered manifest must fail before any API request")
                self.assertEqual(tampered_manifest.read_bytes(), tampered_before)
                self.assertIn("ERROR:", proc_live_t.stderr)
                self.assertNotIn("Traceback", proc_live_t.stderr)

                # 4. Switching --voice-id updates voiceId AND clears stale voiceName to None
                switch_manifest = tmp_dir / "switch-manifest.json"
                sw_data = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
                sw_data["voiceId"] = "old_voice_01"
                sw_data["voiceName"] = "Oude Docent"
                switch_manifest.write_text(json.dumps(sw_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

                proc_sw = subprocess.run(
                    [
                        sys.executable,
                        "-I",
                        str(GEN_AUDIO_PY),
                        "--manifest", str(switch_manifest),
                        "--out-dir", str(out_dir),
                        "--voice-id", "new_voice_02",
                        "--weeks", "1",
                        "--levels", "1",
                        "--kinds", "intro",
                        "--api-base-url", base_url,
                    ],
                    env=env_with_key,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc_sw.returncode, 0, proc_sw.stderr)
                sw_after = json.loads(switch_manifest.read_text(encoding="utf-8"))
                self.assertEqual(sw_after["voiceId"], "new_voice_02")
                self.assertIsNone(sw_after["voiceName"], "Switching --voice-id MUST clear stale voiceName to None")
                self.assertEqual(sw_after["clips"]["n1-w1-intro"]["status"], "generated")
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5.0)


# ---------------------------------------------------------------------------
# 4. Narration Runtime (Node CommonJS + Playwright Headless Chromium)
# ---------------------------------------------------------------------------


class TestM8NarrationNodeAndPlaywrightRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp_dir_obj = tempfile.TemporaryDirectory()
        cls.tmp_dir = Path(cls.tmp_dir_obj.name)

        # Copy runtime files into temp serve dir (zero repo mutations)
        shutil.copy2(NARRATION_JS, cls.tmp_dir / "narration.js")
        shutil.copy2(MANIFEST_JSON, cls.tmp_dir / "narration-manifest.json")
        create_valid_mp3_fixture(
            cls.tmp_dir / "assets" / "audio" / "n1" / "w1" / "n1-w1-intro.mp3",
            duration_sec=0.55,
        )

        # Harness HTML served over HTTP
        (cls.tmp_dir / "harness.html").write_text(
            """<!DOCTYPE html>
<html lang="nl">
<head><meta charset="utf-8"><title>Narration Harness</title></head>
<body>
  <div id="badge" data-voice-source-badge></div>
  <div id="caption"></div>
  <script src="narration.js"></script>
</body>
</html>
""",
            encoding="utf-8",
        )

        # Standalone file:// harness HTML with inlined manifest
        manifest_obj = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
        manifest_obj["clips"]["n1-w1-intro"]["status"] = "generated"
        manifest_obj["clips"]["n1-w1-intro"]["estimatedDurationSec"] = 0.25
        manifest_obj["clips"]["n1-w1-intro"]["subtitles"] = [
            {"start": 0.0, "end": 0.12, "text": "Eerste zin."},
            {"start": 0.12, "end": 0.25, "text": "Tweede zin."},
        ]
        manifest_obj["clips"]["n1-w1-3d-s1"]["status"] = "generated"
        manifest_obj["clips"]["n1-w1-3d-s1"]["file"] = "../../etc/passwd"
        (cls.tmp_dir / "file_harness.html").write_text(
            f"""<!DOCTYPE html>
<html lang="nl">
<head><meta charset="utf-8"><title>Offline File Harness</title></head>
<body>
  <div id="badge" data-voice-source-badge></div>
  <script>
  window.__INLINE_MANIFEST = {json.dumps(manifest_obj, ensure_ascii=False)};
  </script>
  <script>
  {NARRATION_JS.read_text(encoding="utf-8")}
  </script>
</body>
</html>
""",
            encoding="utf-8",
        )

        handler = partial(_QuietStaticHandler, directory=str(cls.tmp_dir))
        cls.server = _LocalStaticServer(("127.0.0.1", 0), handler)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(headless=True, args=["--disable-dev-shm-usage"])

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            try:
                cls.browser.close()
            finally:
                cls.pw.stop()
        finally:
            try:
                cls.server.shutdown()
                cls.server.server_close()
                cls.server_thread.join(timeout=5.0)
            finally:
                cls.tmp_dir_obj.cleanup()

    def _new_guarded_page(
        self,
        *,
        allow_file: bool = False,
        extra_init_script: str | None = None,
        extra_allowed_origin: str | None = None,
    ):
        ctx = self.browser.new_context()
        ctx.add_init_script(TIMER_RAF_SPY_SCRIPT)
        if extra_init_script:
            ctx.add_init_script(extra_init_script)

        blocked_ext: list[str] = []
        audio_reqs: list[str] = []
        http_404s: list[str] = []
        console_errors: list[str] = []
        page_errors: list[str] = []

        def _route(route) -> None:
            url = route.request.url
            if (
                url.startswith(self.base_url)
                or (extra_allowed_origin and url.startswith(extra_allowed_origin))
                or (allow_file and url.startswith("file://"))
            ):
                route.continue_()
            else:
                blocked_ext.append(url)
                route.abort()

        ctx.route("**/*", _route)
        if hasattr(ctx, "route_web_socket"):
            ctx.route_web_socket(re.compile(r"^wss?://"), lambda ws: ws.close())

        page = ctx.new_page()
        page.on("request", lambda req: audio_reqs.append(req.url) if ".mp3" in req.url else None)
        page.on("response", lambda resp: http_404s.append(resp.url) if resp.status == 404 else None)
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        return ctx, page, blocked_ext, audio_reqs, http_404s, console_errors, page_errors

    def test_node_commonjs_api_prototype_safety_paths_and_captions(self) -> None:
        res = _run_node_json(
            r"""
            const narr = require('./src/lessons/narration.js');
            const manifest = require('./assets/audio/narration-manifest.json');
            const copy = JSON.parse(JSON.stringify(manifest));
            copy.clips['n1-w1-intro'].estimatedDurationSec = 0.25;
            copy.clips['n1-w1-intro'].subtitles = [
              { start: 0.0, end: 0.12, text: 'Cue 1' },
              { start: 0.12, end: 0.25, text: 'Cue 2' }
            ];
            narr.init(copy, { tickMs: 25 });

            const protoChecks = {
              proto: narr.getClip('__proto__') === null,
              ctor: narr.getClip('constructor') === null,
              toStr: narr.getClip('toString') === null,
              nullVal: narr.getClip(null) === null,
              empty: narr.getClip('') === null,
              real: narr.getClip('n1-w1-intro') !== null
            };
            const pathChecks = {
              valid: narr.isSafeAudioPath('assets/audio/n1/w1/n1-w1-intro.mp3'),
              mismatch: !narr.isSafeAudioPath('assets/audio/n1/w1/n2-w1-intro.mp3'),
              traversal: !narr.isSafeAudioPath('assets/audio/n1/w1/../../secret.mp3'),
              httpUrl: !narr.isSafeAudioPath('https://evil.example/a.mp3'),
              dataUri: !narr.isSafeAudioPath('data:audio/mp3;base64,AAA'),
              query: !narr.isSafeAudioPath('assets/audio/n1/w1/n1-w1-intro.mp3?x=1')
            };
            const badge = narr.getBadgeInfo('n1-w1-intro');

            const cues = [];
            let endedCount = 0;
            narr.play('n1-w1-intro', {
              onCue: (c, idx) => cues.push([idx, c.text]),
              onEnd: () => {
                endedCount += 1;
                const playingAfterEnd = narr.isPlaying();
                // Verify JSON.parse'd own __proto__/constructor/prototype keys are ignored by init()
                const poisoned = JSON.parse(
                  '{"clips":{"__proto__":{"id":"__proto__","status":"generated"},"constructor":{"id":"constructor","status":"generated"},"prototype":{"id":"prototype","status":"generated"}}}'
                );
                narr.init(poisoned);
                const poisonCheck = {
                  clipCount: narr.getState().clipCount,
                  proto: narr.getClip('__proto__') === null,
                  ctor: narr.getClip('constructor') === null,
                  prototypeKey: narr.getClip('prototype') === null,
                  voiceSource: narr.getVoiceSource(null)
                };
                console.log(JSON.stringify({ protoChecks, pathChecks, badge, cues, endedCount, playingAfterEnd, poisonCheck }));
              }
            });
            """
        )
        self.assertTrue(all(res["protoChecks"].values()), res["protoChecks"])
        self.assertTrue(all(res["pathChecks"].values()), res["pathChecks"])
        self.assertEqual(res["badge"]["source"], "captions-only")
        self.assertFalse(res["badge"]["isElevenLabs"])
        self.assertEqual(res["endedCount"], 1)
        self.assertGreaterEqual(len(res["cues"]), 2)
        self.assertFalse(res["playingAfterEnd"])
        self.assertEqual(res["poisonCheck"]["clipCount"], 0)
        self.assertTrue(res["poisonCheck"]["proto"])
        self.assertTrue(res["poisonCheck"]["ctor"])
        self.assertTrue(res["poisonCheck"]["prototypeKey"])
        self.assertNotEqual(res["poisonCheck"]["voiceSource"], "elevenlabs")

    def test_playwright_pending_zero_404_honest_badge_and_headless_speech_fallback(self) -> None:
        ctx, page, blocked_ext, audio_reqs, http_404s, console_errors, page_errors = self._new_guarded_page()
        try:
            page.goto(f"{self.base_url}/harness.html", wait_until="load")
            manifest_data = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
            manifest_data["clips"]["n1-w1-intro"]["estimatedDurationSec"] = 0.45
            manifest_data["clips"]["n1-w1-intro"]["subtitles"] = [
                {"start": 0.0, "end": 0.2, "text": "Eerste ondertitel."},
                {"start": 0.2, "end": 0.45, "text": "Tweede ondertitel."},
            ]

            result = page.evaluate(
                """(manifest) => new Promise((resolve) => {
                  const badge = document.getElementById('badge');
                  const sources = [];
                  const cues = [];
                  let ended = 0;
                  window.ROCvANarration.init(manifest, { badgeEl: badge, tickMs: 25, speechWatchdogMs: 120 });
                  const initialBadge = window.ROCvANarration.getBadgeInfo('n1-w1-intro');
                  const initialAttr = badge.getAttribute('data-voice-source');

                  window.ROCvANarration.play('n1-w1-intro', {
                    onSourceChange: (info) => sources.push(info.source),
                    onCue: (cue, idx) => cues.push([idx, cue.text]),
                    onEnd: () => {
                      ended += 1;
                      const afterTimers = window.__timerSpy.counts();
                      resolve({
                        initialBadge,
                        initialAttr,
                        finalAttr: badge.getAttribute('data-voice-source'),
                        sources,
                        cues,
                        ended,
                        afterTimers
                      });
                    }
                  });
                })""",
                manifest_data,
            )

            self.assertEqual(blocked_ext, [])
            self.assertEqual(audio_reqs, [], "Pending clips MUST NEVER trigger MP3 network requests!")
            self.assertEqual(http_404s, [], "Must emit ZERO 404 responses")
            self.assertEqual(console_errors, [], f"Console errors: {console_errors}")
            self.assertEqual(page_errors, [], f"Page errors: {page_errors}")
            self.assertFalse(result["initialBadge"]["isElevenLabs"])
            self.assertNotEqual(result["initialAttr"], "elevenlabs")
            self.assertEqual(result["finalAttr"], "captions-only")
            self.assertEqual(result["ended"], 1)
            self.assertGreaterEqual(len(result["cues"]), 2)
            self.assertEqual(result["afterTimers"], {"pendingTimers": 0, "pendingIntervals": 0})
        finally:
            ctx.close()

    def test_playwright_captions_only_when_speech_missing_and_pause_stop_zero_leaks(self) -> None:
        init_no_speech = "Object.defineProperty(window, 'speechSynthesis', { value: undefined, configurable: true });"
        ctx, page, blocked_ext, audio_reqs, http_404s, console_errors, page_errors = self._new_guarded_page(
            extra_init_script=init_no_speech
        )
        try:
            page.goto(f"{self.base_url}/harness.html", wait_until="load")
            manifest_data = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
            manifest_data["clips"]["n1-w1-intro"]["estimatedDurationSec"] = 2.0
            manifest_data["clips"]["n1-w1-intro"]["subtitles"] = [
                {"start": 0.0, "end": 1.0, "text": "Deel 1."},
                {"start": 1.0, "end": 2.0, "text": "Deel 2."},
            ]

            res = page.evaluate(
                """(manifest) => {
                  const badge = document.getElementById('badge');
                  window.ROCvANarration.init(manifest, { badgeEl: badge, tickMs: 25 });
                  const srcBefore = window.ROCvANarration.getVoiceSource('n1-w1-intro');
                  const cues = [];
                  window.ROCvANarration.play('n1-w1-intro', {
                    onCue: (c, i) => cues.push([i, c.text])
                  });
                  const duringPlay = window.__timerSpy.counts();
                  window.ROCvANarration.pause();
                  const duringPause = window.__timerSpy.counts();
                  window.ROCvANarration.resume();
                  const duringResume = window.__timerSpy.counts();
                  window.ROCvANarration.stop();
                  const afterStop = window.__timerSpy.counts();
                  return {
                    srcBefore,
                    badgeAttr: badge.getAttribute('data-voice-source'),
                    cues,
                    duringPlay,
                    duringPause,
                    duringResume,
                    afterStop
                  };
                }""",
                manifest_data,
            )

            self.assertEqual(blocked_ext, [])
            self.assertEqual(audio_reqs, [])
            self.assertEqual(http_404s, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
            self.assertEqual(res["srcBefore"], "captions-only")
            self.assertEqual(res["badgeAttr"], "captions-only")
            self.assertGreaterEqual(res["duringPlay"]["pendingIntervals"], 1)
            self.assertEqual(res["duringPause"], {"pendingTimers": 0, "pendingIntervals": 0})
            self.assertGreaterEqual(res["duringResume"]["pendingIntervals"], 1)
            self.assertEqual(res["afterStop"], {"pendingTimers": 0, "pendingIntervals": 0})
        finally:
            ctx.close()

    def test_playwright_generated_pyav_mp3_playback_and_rejected_play_fallback(self) -> None:
        ctx, page, blocked_ext, audio_reqs, http_404s, console_errors, page_errors = self._new_guarded_page()
        try:
            page.goto(f"{self.base_url}/harness.html", wait_until="load")
            manifest_data = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
            manifest_data["voiceId"] = "v_real_test"
            manifest_data["voiceName"] = "Docent ROCvA"
            manifest_data["clips"]["n1-w1-intro"]["status"] = "generated"
            manifest_data["clips"]["n1-w1-intro"]["durationSec"] = 0.55
            manifest_data["clips"]["n1-w1-intro"]["subtitles"] = [
                {"start": 0.0, "end": 0.25, "text": "MP3 cue 1."},
                {"start": 0.25, "end": 0.55, "text": "MP3 cue 2."},
            ]

            # 1. Real PyAV MP3 end-to-end playback
            ok_res = page.evaluate(
                """(manifest) => new Promise((resolve) => {
                  const badge = document.getElementById('badge');
                  const cues = [];
                  window.ROCvANarration.init(manifest, { badgeEl: badge, tickMs: 25 });
                  const badgeInfo = window.ROCvANarration.getBadgeInfo('n1-w1-intro');
                  window.ROCvANarration.setMuted(true);
                  window.ROCvANarration.setRate(1.25);
                  window.ROCvANarration.play('n1-w1-intro', {
                    onCue: (c, i) => cues.push([i, c.text]),
                    onEnd: () => {
                      resolve({
                        badgeInfo,
                        badgeAttr: badge.getAttribute('data-voice-source'),
                        badgeText: badge.textContent,
                        cues,
                        afterTimers: window.__timerSpy.counts()
                      });
                    }
                  });
                })""",
                manifest_data,
            )

            self.assertEqual(blocked_ext, [])
            self.assertEqual(len(audio_reqs), 1)
            self.assertTrue(audio_reqs[0].endswith("/assets/audio/n1/w1/n1-w1-intro.mp3"))
            self.assertEqual(http_404s, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
            self.assertTrue(ok_res["badgeInfo"]["isElevenLabs"])
            self.assertEqual(ok_res["badgeAttr"], "elevenlabs")
            self.assertIn("Docent ROCvA", ok_res["badgeText"])
            self.assertGreaterEqual(len(ok_res["cues"]), 2)
            self.assertEqual(ok_res["afterTimers"], {"pendingTimers": 0, "pendingIntervals": 0})

            # 2. Simulated Audio.play() rejection (NotAllowedError) -> honest fallback, 0 unhandled rejections
            manifest_data["clips"]["n1-w1-intro"]["durationSec"] = 0.35
            fb_res = page.evaluate(
                """(manifest) => new Promise((resolve) => {
                  const badge = document.getElementById('badge');
                  const sources = [];
                  let unhandled = 0;
                  window.addEventListener('unhandledrejection', () => { unhandled += 1; });
                  const origPlay = window.HTMLMediaElement.prototype.play;
                  window.HTMLMediaElement.prototype.play = function () {
                    return Promise.reject(new DOMException('Autoplay blocked', 'NotAllowedError'));
                  };
                  window.ROCvANarration.resetEngineState();
                  window.ROCvANarration.init(manifest, { badgeEl: badge, tickMs: 25, speechWatchdogMs: 100 });
                  window.ROCvANarration.play('n1-w1-intro', {
                    onSourceChange: (info) => sources.push(info.source),
                    onEnd: () => {
                      window.HTMLMediaElement.prototype.play = origPlay;
                      resolve({
                        sources,
                        finalAttr: badge.getAttribute('data-voice-source'),
                        unhandled,
                        afterTimers: window.__timerSpy.counts()
                      });
                    }
                  });
                })""",
                manifest_data,
            )

            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
            self.assertEqual(fb_res["unhandled"], 0)
            self.assertNotEqual(fb_res["finalAttr"], "elevenlabs")
            self.assertIn("captions-only", fb_res["sources"])
            self.assertEqual(fb_res["afterTimers"], {"pendingTimers": 0, "pendingIntervals": 0})
        finally:
            ctx.close()

    def test_playwright_file_protocol_safety_and_path_traversal_rejection(self) -> None:
        ctx, page, blocked_ext, audio_reqs, http_404s, console_errors, page_errors = self._new_guarded_page(
            allow_file=True
        )
        try:
            file_uri = (self.tmp_dir / "file_harness.html").resolve().as_uri()
            page.goto(file_uri, wait_until="load")

            res = page.evaluate(
                """() => new Promise((resolve) => {
                  const badge = document.getElementById('badge');
                  window.ROCvANarration.init(window.__INLINE_MANIFEST, {
                    badgeEl: badge,
                    tickMs: 25,
                    speechWatchdogMs: 100
                  });
                  const srcFileDefault = window.ROCvANarration.getVoiceSource('n1-w1-intro');
                  const srcTraversal = window.ROCvANarration.getVoiceSource('n1-w1-3d-s1');
                  const cues = [];
                  window.ROCvANarration.play('n1-w1-intro', {
                    onCue: (c, i) => cues.push([i, c.text]),
                    onEnd: () => {
                      resolve({
                        protocol: window.location.protocol,
                        srcFileDefault,
                        srcTraversal,
                        finalAttr: badge.getAttribute('data-voice-source'),
                        cues,
                        afterTimers: window.__timerSpy.counts()
                      });
                    }
                  });
                })"""
            )

            self.assertEqual(res["protocol"], "file:")
            self.assertNotEqual(res["srcFileDefault"], "elevenlabs", "file:// default must not probe MP3")
            self.assertNotEqual(res["srcTraversal"], "elevenlabs", "Traversal clip path must be rejected")
            self.assertEqual(blocked_ext, [])
            self.assertEqual(audio_reqs, [])
            self.assertEqual(http_404s, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
            self.assertGreaterEqual(len(res["cues"]), 2)
            self.assertEqual(res["afterTimers"], {"pendingTimers": 0, "pendingIntervals": 0})
        finally:
            ctx.close()

    def test_playwright_404_generated_mp3_single_fallback_and_zero_timer_leaks(self) -> None:
        ctx, page, blocked_ext, audio_reqs, http_404s, _console_errors, page_errors = self._new_guarded_page()
        try:
            page.goto(f"{self.base_url}/harness.html", wait_until="load")
            manifest_data = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
            # Mark n1-w1-3d-s1 as generated even though its MP3 is absent (HTTP 404)
            manifest_data["clips"]["n1-w1-3d-s1"]["status"] = "generated"
            manifest_data["clips"]["n1-w1-3d-s1"]["estimatedDurationSec"] = 2.0

            res = page.evaluate(
                """(manifest) => new Promise((resolve) => {
                  const badge = document.getElementById('badge');
                  const sources = [];
                  let speakCalls = 0;
                  let unhandled = 0;
                  window.addEventListener('unhandledrejection', () => { unhandled += 1; });

                  if (window.speechSynthesis && typeof window.speechSynthesis.speak === 'function') {
                    const origSpeak = window.speechSynthesis.speak.bind(window.speechSynthesis);
                    window.speechSynthesis.speak = function (utt) {
                      speakCalls += 1;
                      return origSpeak(utt);
                    };
                  }

                  window.ROCvANarration.init(manifest, {
                    badgeEl: badge,
                    tickMs: 25,
                    speechWatchdogMs: 5000
                  });
                  window.ROCvANarration.play('n1-w1-3d-s1', {
                    onSourceChange: (info) => sources.push(info.source)
                  });

                  window.setTimeout(() => {
                    const sourcesBeforeStop = sources.slice();
                    window.ROCvANarration.stop();
                    const afterStopTimers = window.__timerSpy.counts();
                    resolve({
                      sourcesBeforeStop,
                      speakCalls,
                      unhandled,
                      afterStopTimers,
                      badgeAttrAfterStop: badge.getAttribute('data-voice-source')
                    });
                  }, 180);
                })""",
                manifest_data,
            )

            self.assertEqual(blocked_ext, [])
            self.assertEqual(page_errors, [])
            self.assertEqual(len(audio_reqs), 1)
            self.assertEqual(len(http_404s), 1)
            self.assertEqual(res["unhandled"], 0)
            self.assertEqual(res["sourcesBeforeStop"].count("elevenlabs"), 1, res)
            self.assertLessEqual(res["sourcesBeforeStop"].count("speech-synthesis"), 1, res)
            self.assertLessEqual(res["speakCalls"], 1, f"Duplicate speechSynthesis.speak() detected: {res}")
            self.assertNotEqual(res["badgeAttrAfterStop"], "elevenlabs")
            self.assertEqual(
                res["afterStopTimers"],
                {"pendingTimers": 0, "pendingIntervals": 0},
                f"Orphaned timer leak after stop(): {res}",
            )
        finally:
            ctx.close()

    def test_playwright_pause_during_buffering_abort_error_preserves_mp3_and_resumes_cleanly(self) -> None:
        mp3_path = self.tmp_dir / "assets" / "audio" / "n1" / "w1" / "n1-w1-intro.mp3"
        mp3_bytes = mp3_path.read_bytes()
        narration_bytes = (self.tmp_dir / "narration.js").read_bytes()
        harness_bytes = (self.tmp_dir / "harness.html").read_bytes()

        class DelayedAudioHandler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path == "/harness.html":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(harness_bytes)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(harness_bytes)
                    return
                if self.path == "/narration.js":
                    self.send_response(200)
                    self.send_header("Content-Type", "application/javascript; charset=utf-8")
                    self.send_header("Content-Length", str(len(narration_bytes)))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(narration_bytes)
                    return
                if self.path == "/assets/audio/n1/w1/n1-w1-intro.mp3":
                    time.sleep(0.15)
                    self.send_response(200)
                    self.send_header("Content-Type", "audio/mpeg")
                    self.send_header("Content-Length", str(len(mp3_bytes)))
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(mp3_bytes)
                    return
                self.send_response(404)
                self.end_headers()

            def log_message(self, format: str, *args) -> None:  # noqa: A002
                pass

        delay_server = _LocalStaticServer(("127.0.0.1", 0), DelayedAudioHandler)
        delay_thread = threading.Thread(target=delay_server.serve_forever, daemon=True)
        delay_thread.start()
        delay_base = f"http://127.0.0.1:{delay_server.server_port}"

        ctx, page, blocked_ext, audio_reqs, http_404s, console_errors, page_errors = self._new_guarded_page(
            extra_allowed_origin=delay_base
        )
        try:
            page.goto(f"{delay_base}/harness.html", wait_until="load")
            manifest_data = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
            manifest_data["voiceId"] = "v_delay_test"
            manifest_data["voiceName"] = "Docent Delay"
            manifest_data["clips"]["n1-w1-intro"]["status"] = "generated"
            manifest_data["clips"]["n1-w1-intro"]["durationSec"] = 0.55

            res = page.evaluate(
                """(manifest) => new Promise((resolve) => {
                  const badge = document.getElementById('badge');
                  const sources = [];
                  let speakCalls = 0;
                  let unhandled = 0;
                  let ended = 0;
                  window.addEventListener('unhandledrejection', () => { unhandled += 1; });
                  if (window.speechSynthesis && typeof window.speechSynthesis.speak === 'function') {
                    const origSpeak = window.speechSynthesis.speak.bind(window.speechSynthesis);
                    window.speechSynthesis.speak = function (utt) {
                      speakCalls += 1;
                      return origSpeak(utt);
                    };
                  }

                  window.ROCvANarration.init(manifest, { badgeEl: badge, tickMs: 25, speechWatchdogMs: 250 });
                  window.ROCvANarration.setMuted(true);

                  window.ROCvANarration.play('n1-w1-intro', {
                    onSourceChange: (info) => sources.push(info.source),
                    onEnd: () => {
                      ended += 1;
                      resolve({
                        stateWhilePaused,
                        voiceSrcWhilePaused,
                        sourcesWhilePaused,
                        speakCallsWhilePaused,
                        timersWhilePaused,
                        sourcesFinal: sources.slice(),
                        speakCallsFinal: speakCalls,
                        ended,
                        unhandled,
                        finalBadgeAttr: badge.getAttribute('data-voice-source'),
                        timersAfterEnd: window.__timerSpy.counts()
                      });
                    }
                  });

                  let stateWhilePaused = null;
                  let voiceSrcWhilePaused = null;
                  let sourcesWhilePaused = null;
                  let speakCallsWhilePaused = 0;
                  let timersWhilePaused = null;

                  // Pause 30ms into the 150ms buffering window -> triggers AbortError on pending play()
                  window.setTimeout(() => {
                    window.ROCvANarration.pause();
                    window.setTimeout(() => {
                      stateWhilePaused = window.ROCvANarration.getState();
                      voiceSrcWhilePaused = window.ROCvANarration.getVoiceSource('n1-w1-intro');
                      sourcesWhilePaused = sources.slice();
                      speakCallsWhilePaused = speakCalls;
                      timersWhilePaused = window.__timerSpy.counts();
                      window.ROCvANarration.resume();
                    }, 220);
                  }, 30);
                })""",
                manifest_data,
            )

            self.assertEqual(blocked_ext, [])
            self.assertEqual(http_404s, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
            self.assertEqual(len(audio_reqs), 1)
            self.assertEqual(res["unhandled"], 0)
            self.assertTrue(res["stateWhilePaused"]["paused"])
            self.assertFalse(res["stateWhilePaused"]["playing"])
            self.assertEqual(res["stateWhilePaused"]["activeSource"], "elevenlabs")
            self.assertEqual(res["voiceSrcWhilePaused"], "elevenlabs", "Clip must NOT be blacklisted on AbortError")
            self.assertEqual(res["sourcesWhilePaused"], ["elevenlabs"])
            self.assertEqual(res["speakCallsWhilePaused"], 0, "speechSynthesis MUST NOT start while paused")
            self.assertEqual(res["timersWhilePaused"], {"pendingTimers": 0, "pendingIntervals": 0})
            self.assertEqual(res["sourcesFinal"], ["elevenlabs"])
            self.assertEqual(res["speakCallsFinal"], 0)
            self.assertEqual(res["ended"], 1)
            self.assertEqual(res["finalBadgeAttr"], "elevenlabs")
            self.assertEqual(res["timersAfterEnd"], {"pendingTimers": 0, "pendingIntervals": 0})
        finally:
            ctx.close()
            delay_server.shutdown()
            delay_server.server_close()
            delay_thread.join(timeout=5.0)

    def test_playwright_init_and_stop_badge_consistency_pending_mixed_and_all_generated(self) -> None:
        ctx, page, blocked_ext, _audio_reqs, http_404s, console_errors, page_errors = self._new_guarded_page()
        try:
            page.goto(f"{self.base_url}/harness.html", wait_until="load")
            base_manifest = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))

            # Build 3 manifests: (1) all-pending, (2) mixed (1 generated, 1 pending), (3) all-generated (1 clip)
            all_pending = {
                "voiceId": None,
                "voiceName": None,
                "clips": {
                    "n1-w1-intro": dict(base_manifest["clips"]["n1-w1-intro"], status="pending"),
                    "n1-w1-3d-s1": dict(base_manifest["clips"]["n1-w1-3d-s1"], status="pending"),
                },
            }
            mixed = {
                "voiceId": "v_badge_test",
                "voiceName": "Docent Badge",
                "clips": {
                    "n1-w1-intro": dict(base_manifest["clips"]["n1-w1-intro"], status="generated", durationSec=0.55),
                    "n1-w1-3d-s1": dict(base_manifest["clips"]["n1-w1-3d-s1"], status="pending"),
                },
            }
            all_gen = {
                "voiceId": "v_badge_test",
                "voiceName": "Docent Badge",
                "clips": {
                    "n1-w1-intro": dict(base_manifest["clips"]["n1-w1-intro"], status="generated", durationSec=0.55),
                },
            }

            res = page.evaluate(
                """([allPending, mixed, allGen]) => {
                  const badge = document.getElementById('badge');

                  // 1. All-pending manifest: NEVER elevenlabs on init or stop
                  window.ROCvANarration.resetEngineState();
                  window.ROCvANarration.init(allPending, { badgeEl: badge, tickMs: 25 });
                  const pendingInit = badge.getAttribute('data-voice-source');
                  window.ROCvANarration.play('n1-w1-intro');
                  window.ROCvANarration.stop();
                  const pendingStop = badge.getAttribute('data-voice-source');

                  // 2. Mixed manifest: honest non-elevenlabs on idle init, elevenlabs after stopping generated clip
                  window.ROCvANarration.resetEngineState();
                  window.ROCvANarration.init(mixed, { badgeEl: badge, tickMs: 25 });
                  const mixedInit = badge.getAttribute('data-voice-source');
                  window.ROCvANarration.setMuted(true);
                  window.ROCvANarration.play('n1-w1-intro');
                  window.ROCvANarration.stop();
                  const mixedStopAfterGen = badge.getAttribute('data-voice-source');
                  window.ROCvANarration.play('n1-w1-3d-s1');
                  window.ROCvANarration.stop();
                  const mixedStopAfterPending = badge.getAttribute('data-voice-source');

                  // 3. All-generated manifest: elevenlabs on init, play, stop, AND idle second stop
                  window.ROCvANarration.resetEngineState();
                  window.ROCvANarration.init(allGen, { badgeEl: badge, tickMs: 25 });
                  const genInit = badge.getAttribute('data-voice-source');
                  const genIdleQuery = window.ROCvANarration.getVoiceSource(null);
                  window.ROCvANarration.setMuted(true);
                  window.ROCvANarration.play('n1-w1-intro');
                  const genDuringPlay = badge.getAttribute('data-voice-source');
                  window.ROCvANarration.stop();
                  const genAfterStop = badge.getAttribute('data-voice-source');
                  window.ROCvANarration.stop();
                  const genAfterIdleStop = badge.getAttribute('data-voice-source');

                  return {
                    pendingInit,
                    pendingStop,
                    mixedInit,
                    mixedStopAfterGen,
                    mixedStopAfterPending,
                    genInit,
                    genIdleQuery,
                    genDuringPlay,
                    genAfterStop,
                    genAfterIdleStop,
                    timers: window.__timerSpy.counts()
                  };
                }""",
                [all_pending, mixed, all_gen],
            )

            self.assertEqual(blocked_ext, [])
            self.assertEqual(http_404s, [])
            self.assertEqual(console_errors, [])
            self.assertEqual(page_errors, [])
            self.assertNotEqual(res["pendingInit"], "elevenlabs")
            self.assertNotEqual(res["pendingStop"], "elevenlabs")
            self.assertNotEqual(res["mixedInit"], "elevenlabs", "Mixed manifest idle badge must stay honest")
            self.assertEqual(res["mixedStopAfterGen"], "elevenlabs")
            self.assertNotEqual(res["mixedStopAfterPending"], "elevenlabs")
            self.assertEqual(res["genInit"], "elevenlabs")
            self.assertEqual(res["genIdleQuery"], "elevenlabs")
            self.assertEqual(res["genDuringPlay"], "elevenlabs")
            self.assertEqual(res["genAfterStop"], "elevenlabs")
            self.assertEqual(res["genAfterIdleStop"], "elevenlabs")
            self.assertEqual(res["timers"], {"pendingTimers": 0, "pendingIntervals": 0})
        finally:
            ctx.close()

        # 4. All-generated manifest on file:// (default allowFileAudio: false) MUST NEVER claim elevenlabs
        ctx_f, page_f, blocked_f, audio_f, http_404_f, console_f, page_err_f = self._new_guarded_page(allow_file=True)
        try:
            file_uri = (self.tmp_dir / "file_harness.html").resolve().as_uri()
            page_f.goto(file_uri, wait_until="load")
            file_res = page_f.evaluate(
                """(allGen) => {
                  const badge = document.getElementById('badge');
                  window.ROCvANarration.resetEngineState();
                  window.ROCvANarration.init(allGen, { badgeEl: badge, tickMs: 25 });
                  const initAttr = badge.getAttribute('data-voice-source');
                  const idleQuery = window.ROCvANarration.getVoiceSource(null);
                  window.ROCvANarration.play('n1-w1-intro');
                  window.ROCvANarration.stop();
                  const stopAttr = badge.getAttribute('data-voice-source');
                  return { initAttr, idleQuery, stopAttr, timers: window.__timerSpy.counts() };
                }""",
                all_gen,
            )
            self.assertEqual(blocked_f, [])
            self.assertEqual(audio_f, [])
            self.assertEqual(http_404_f, [])
            self.assertEqual(console_f, [])
            self.assertEqual(page_err_f, [])
            self.assertNotEqual(file_res["initAttr"], "elevenlabs")
            self.assertNotEqual(file_res["idleQuery"], "elevenlabs")
            self.assertNotEqual(file_res["stopAttr"], "elevenlabs")
            self.assertEqual(file_res["timers"], {"pendingTimers": 0, "pendingIntervals": 0})
        finally:
            ctx_f.close()


if __name__ == "__main__":
    unittest.main()
