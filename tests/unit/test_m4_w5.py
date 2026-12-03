"""
Milestone M4 Comprehensive Unit, Static & Headless Chromium Playwright Test Suite
Week 5 — Cyber Response Desk, Welzijn & Praktijkexamen (N1–N4, Features F11, F12).

Covers all 11 required verification areas:
  1. Strictly read-only scripts/build_games.py --check-only --weeks 5 --verbose, validate_game_file() == [],
     plus isolated TemporaryDirectory() rebuild asserting byte-for-byte identity with committed games/
  2. node --check on src/weeks/w5/engine.js & all 6 extracted <script> blocks of N1..N4 HTML
  3. Manifest & curriculum alignment, 17-key GAME_CONFIG, 100-pt budgets, N1 <=12-word sentence cap
  4. Trauma-informed zero-shaming sextortion audit & strictly official Dutch agency audit
  5. Desktop 1366x768, iPad 768x1024, ?embed=true, real <iframe>, prefers-reduced-motion,
     >=44x44px tap targets across ALL stations, rich SVG + non-blank <canvas>, zero hover-only clues,
     Explanation Drawer Reference Pack (8 steps, 13 meldpunten, sextortion care, incidents), N1 read-aloud
  6. SafeStorage SecurityError injection resilience on N1 & N4
  7. Genuine end-to-end interactive playthrough of ALL 4 levels (N1, N2, N3, N4) to >=80% Certificate,
     FNV-1a verification code match, SVG XML parse, SVG download, and @media print hygiene
  8. Genuine sub-80% interactive playthrough blocking cert + [data-btn-retry] AND exact 79% vs 80% gating
  9. Full Opnieuw ([data-btn-reset]) reset clearing score/errors/progress/cert without duplicate listeners
 10. Genuine 4-level MBO differentiation proof (N1..N4)
 11. Iteration 2 regressions: N3 Station 4B terminal WCAG AA contrast (>=4.5:1), .w5-redaction-bar
     Forced Colors background-color fallback, Station 1 ↑/↓ arrow swaps across locked green slots,
     keyboard Enter/Space focus preservation inside [data-game-root], Station 2 filter reset on ticket
     switch, Explanation Drawer clean sextortion copy (no doubled sentence), and N1 agency roles <=12 words
"""

from __future__ import annotations

from functools import partial
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET


REPO_ROOT = Path(__file__).resolve().parents[2]
W5_DIR = REPO_ROOT / "src" / "weeks" / "w5"
GAMES_DIR = REPO_ROOT / "games"
BUILD_SCRIPT = REPO_ROOT / "scripts" / "build_games.py"

CANONICAL_W5_FILES = {
    1: GAMES_DIR / "n1-w5-crisis-examen.html",
    2: GAMES_DIR / "n2-w5-crisis-examen.html",
    3: GAMES_DIR / "n3-w5-crisis-examen.html",
    4: GAMES_DIR / "n4-w5-crisis-examen.html",
}

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_games  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers: Reference FNV-1a, Script Extractor, Victim-Blaming Scanner, Server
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


def run_node_json(js_code: str) -> object:
    proc = subprocess.run(
        ["node", "-e", js_code],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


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
    """Return any unnegated victim-blaming phrases (clause-local negation guard)."""
    hits: list[str] = []
    for pat in _VICTIM_BLAMING_PATTERNS:
        for m in pat.finditer(text):
            prefix = text[max(0, m.start() - 40) : m.start()]
            # Restrict negation check to the same clause (don't cross punctuation/newlines)
            clause_prefix = re.split(r"[.!?;:,\n]", prefix)[-1]
            if not _NEGATION_RE.search(clause_prefix):
                hits.append(f"{m.group(0)!r} in context {text[max(0, m.start() - 25):m.end() + 25]!r}")
    return hits


def is_local_offline_url(url: str) -> bool:
    if url.startswith(("data:", "blob:", "about:")):
        return True
    return bool(re.match(r"^(?:https?|wss?)://(?:127\.0\.0\.1|localhost|\[::1\])(?::\d+)?(?:/|$|\?)", url))


# ---------------------------------------------------------------------------
# Class 1: Build, JS Syntax, Curriculum Alignment, N1 Readability & Safety
# ---------------------------------------------------------------------------

class TestM4W5BuildAndStatic(unittest.TestCase):
    def test_01_build_week5_and_check_passes(self) -> None:
        # 1) Strictly read-only validation of tracked games/ deliverables (zero mutations)
        check_proc = subprocess.run(
            [sys.executable, str(BUILD_SCRIPT), "--check-only", "--weeks", "5", "--verbose"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            check_proc.returncode,
            0,
            f"build_games.py --check-only --weeks 5 failed:\nSTDOUT:\n{check_proc.stdout}\nSTDERR:\n{check_proc.stderr}",
        )
        for lvl, html_path in CANONICAL_W5_FILES.items():
            self.assertTrue(html_path.is_file(), f"Missing built file for N{lvl}: {html_path}")
            violations = build_games.validate_game_file(html_path)
            self.assertEqual(violations, [], f"Validation violations for {html_path.name}: {violations}")

        # 2) Isolated reproducibility build inside TemporaryDirectory -> exact byte-for-byte equality
        with tempfile.TemporaryDirectory() as tmp:
            rebuild_proc = subprocess.run(
                [sys.executable, str(BUILD_SCRIPT), "--weeks", "5", "--out-dir", tmp, "--check", "--verbose"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                rebuild_proc.returncode,
                0,
                f"Isolated build_games.py --weeks 5 --out-dir failed:\nSTDOUT:\n{rebuild_proc.stdout}\nSTDERR:\n{rebuild_proc.stderr}",
            )
            tmp_dir = Path(tmp)
            for lvl, html_path in CANONICAL_W5_FILES.items():
                rebuilt_path = tmp_dir / html_path.name
                self.assertTrue(rebuilt_path.is_file(), f"Isolated build missing N{lvl}: {rebuilt_path}")
                self.assertEqual(
                    rebuilt_path.read_bytes(),
                    html_path.read_bytes(),
                    f"Committed {html_path.name} is stale / differs from fresh isolated build",
                )

        css_text = (W5_DIR / "style.css").read_text(encoding="utf-8")
        css_lower = css_text.lower()
        for forbidden in ("</style", "@import", "url(", "image-set("):
            self.assertNotIn(forbidden, css_lower, f"Forbidden CSS pattern {forbidden!r} in w5/style.css")
        self.assertIn("@media print", css_lower)
        self.assertIn(".w5-desk", css_lower)

    def test_02_node_check_engine_and_all_compiled_scripts(self) -> None:
        engine_path = W5_DIR / "engine.js"
        proc = subprocess.run(
            ["node", "--check", str(engine_path)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, f"node --check failed on engine.js: {proc.stderr}")

        expected_ids = [
            "rocva-game-config",
            "rocva-curriculum-data",
            "rocva-svg-scenes",
            "rocva-core",
            "rocva-week-engine",
            "rocva-bootstrap",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            for lvl, html_path in CANONICAL_W5_FILES.items():
                parser = _ScriptExtractor()
                parser.feed(html_path.read_text(encoding="utf-8"))
                parser.close()
                ids = [sid for sid, _ in parser.scripts]
                self.assertEqual(ids, expected_ids, f"Unexpected script IDs in {html_path.name}: {ids}")
                for idx, (sid, code) in enumerate(parser.scripts):
                    js_file = tmp_path / f"n{lvl}_{idx}_{sid or 'script'}.js"
                    js_file.write_text(code, encoding="utf-8")
                    res = subprocess.run(
                        ["node", "--check", str(js_file)],
                        cwd=str(REPO_ROOT),
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(
                        res.returncode,
                        0,
                        f"node --check failed on {html_path.name} <script id={sid}>: {res.stderr}",
                    )

    def test_03_manifest_curriculum_alignment_and_n1_sentence_cap(self) -> None:
        manifest = json.loads((W5_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["week"], 5)
        self.assertEqual(manifest["slug"], "crisis-examen")
        self.assertEqual(set(manifest["levels"].keys()), {"1", "2", "3", "4"})

        # Cross-check against src/shared/curriculum-data.js via Node
        curr = run_node_json(
            """
            global.window = {};
            require('./src/shared/curriculum-data.js');
            const c = global.window.ROCVA_CURRICULUM;
            console.log(JSON.stringify({
              incidentIds: c.incidents.map(x => x.id),
              stepIds: c.incidentSteps.map(x => x.id),
              meldpuntIds: c.meldpunten.map(x => x.id),
              toolIds: c.supportingTools.map(x => x.id),
            }));
            """
        )
        assert isinstance(curr, dict)
        valid_incidents = set(curr["incidentIds"])
        expected_steps = list(curr["stepIds"])
        valid_agencies = set(curr["meldpuntIds"]) | set(curr["toolIds"])
        self.assertEqual(len(expected_steps), 8)
        self.assertEqual(len(curr["meldpuntIds"]), 13)

        expected_task_counts = {"1": 4, "2": 4, "3": 5, "4": 6}
        seen_agencies_across_levels: set[str] = set()

        for k, lvl_cfg in manifest["levels"].items():
            lvl_num = int(k)
            self.assertEqual(lvl_cfg["level"], lvl_num)
            self.assertEqual(lvl_cfg["passThreshold"], 80)
            self.assertEqual(bool(lvl_cfg["scaffolding"]["readAloud"]), lvl_num == 1)
            self.assertEqual(len(lvl_cfg["tasks"]), expected_task_counts[k])

            # All incidentIds valid
            self.assertGreaterEqual(len(lvl_cfg["incidentIds"]), 3)
            for inc_id in lvl_cfg["incidentIds"]:
                self.assertIn(inc_id, valid_incidents, f"Unknown incidentId {inc_id} in N{lvl_num}")

            # Verify exact 100-point budget and canonical steps/agencies
            total_pts = 0.0
            for task in lvl_cfg["tasks"]:
                ttype = task["type"]
                if ttype == "sequencer":
                    total_pts += sum(task["chunkWeights"])
                    flat_steps = [sid for ch in task["chunks"] for sid in ch["expectedIds"]]
                    self.assertEqual(flat_steps, expected_steps, f"N{lvl_num} sequencer must match all 8 canonical steps")
                    for ch in task["chunks"]:
                        self.assertNotEqual(ch["shuffleOrder"], ch["expectedIds"], "Bank must not be pre-sorted")
                elif ttype == "router":
                    total_pts += task["unitWeight"] * len(task["tickets"])
                    for aid in task["agencyPool"]:
                        self.assertIn(aid, valid_agencies, f"Unknown agency {aid} in N{lvl_num} pool")
                        seen_agencies_across_levels.add(aid)
                    for tkt in task["tickets"]:
                        for req in tkt["requiredAgencies"]:
                            self.assertIn(req, task["agencyPool"], f"Required agency {req} missing from N{lvl_num} pool")
                elif ttype == "redaction":
                    total_pts += task["weight"]
                elif ttype == "invoice":
                    total_pts += task["weightInspect"] + task["weightVerify"]
                elif ttype == "bpv-escalation":
                    total_pts += task["weightColleague"] + task["weightCleanup"]
                elif ttype == "coaching":
                    total_pts += task["unitWeight"] * len(task["cases"])
                elif ttype == "ap-triage":
                    total_pts += task["unitWeight"] * len(task["dossiers"])
            self.assertAlmostEqual(total_pts, 100.0, places=4, msg=f"N{lvl_num} score budget must sum to 100")

        # All 13 official meldpunten + Week 5 supporting tools present on switchboards
        for mp_id in curr["meldpuntIds"]:
            self.assertIn(mp_id, seen_agencies_across_levels, f"Official meldpunt {mp_id} missing from Week 5 router pools")
        for tool_id in ("changeyourgame", "nomoreransom", "autoriteit-persoonsgegevens"):
            self.assertIn(tool_id, seen_agencies_across_levels, f"Supporting tool {tool_id} missing from Week 5 router pools")

        # Strict N1 readability audit: every user-facing sentence <= 12 words
        skip_keys = {
            "id", "type", "code", "channel", "tone", "statusLabel", "mode", "docId", "url",
            "agencyPool", "expectedIds", "shuffleOrder", "requiredAgencies", "actionMode",
            "incidentIds", "digComp", "mboRaad", "sbb", "burgerschap", "taalniveau",
            "levelName", "gameTitle", "watermarkText",
        }
        over_limit: list[tuple[int, str, str]] = []

        def walk_n1(obj: object, path: str = "") -> None:
            if isinstance(obj, str):
                clean = re.sub(r"<[^>]+>", " ", obj)
                prot = re.sub(r"(?<=\w)\.(?=\w)", "__DOT__", clean)
                for sent in re.split(r"[.!?]+", prot):
                    sent = sent.replace("__DOT__", ".").strip()
                    if not sent:
                        continue
                    words = [w for w in re.split(r"\s+", sent) if re.search(r"[A-Za-z0-9€]", w)]
                    if len(words) > 12:
                        over_limit.append((len(words), path, sent))
            elif isinstance(obj, list):
                for idx, val in enumerate(obj):
                    walk_n1(val, f"{path}[{idx}]")
            elif isinstance(obj, dict):
                for key, val in obj.items():
                    if key in skip_keys:
                        continue
                    walk_n1(val, f"{path}.{key}")

        walk_n1(manifest["levels"]["1"])
        self.assertEqual(over_limit, [], f"N1 sentences exceeding 12 words: {over_limit}")

    def test_04_sextortion_non_shaming_and_dutch_agency_audit(self) -> None:
        manifest = json.loads((W5_DIR / "manifest.json").read_text(encoding="utf-8"))
        manifest_raw = (W5_DIR / "manifest.json").read_text(encoding="utf-8")
        engine_raw = (W5_DIR / "engine.js").read_text(encoding="utf-8")

        # Verify every level N1-N4 has a trauma-informed care sextortion ticket with 3 rules & 3 helplines
        for k in ("1", "2", "3", "4"):
            router = next(t for t in manifest["levels"][k]["tasks"] if t["type"] == "router")
            care_tickets = [tkt for tkt in router["tickets"] if tkt.get("tone") == "care"]
            self.assertEqual(len(care_tickets), 1, f"N{k} must contain exactly 1 trauma-informed care sextortion ticket")
            sext = care_tickets[0]
            self.assertIn("het is nooit jouw schuld", sext["message"].lower())
            self.assertIn("het is nooit jouw schuld", sext["reassurance"].lower())
            self.assertIn("het is nooit jouw schuld", sext["feedbackSuccess"].lower())
            self.assertEqual(set(sext["requiredAgencies"]), {"helpwanted", "meldknop", "slachtofferhulp"})
            self.assertEqual(sext["actionMode"], "multi")
            correct_labels = [a["label"].lower() for a in sext["actions"] if a["correct"]]
            self.assertEqual(len(correct_labels), 3)
            self.assertTrue(any("nooit betalen" in lbl for lbl in correct_labels))
            self.assertTrue(any("geen extra beelden" in lbl for lbl in correct_labels))
            self.assertTrue(any("bewijs bewaren" in lbl and "screenshots" in lbl for lbl in correct_labels))

        # Zero unnegated victim-blaming phrases & zero foreign agencies in sources and all 4 built HTMLs
        foreign_re = re.compile(r"\b(911|Action Fraud|FTC|IC3|FBI)\b", re.IGNORECASE)
        required_dutch_tokens = [
            "Het is nooit jouw schuld",
            "Helpwanted.nl",
            "0900-8844",
            "Meldknop.nl",
            "Slachtofferhulp",
            "0900-0101",
            "088-786 73 72",
            "088-900 1000",
            "112",
            "ChangeYourGame",
        ]

        for name, text in [("manifest.json", manifest_raw), ("engine.js", engine_raw)]:
            self.assertEqual(find_unnegated_victim_blaming(text), [], f"Victim-blaming found in {name}")
            self.assertEqual(foreign_re.findall(text), [], f"Foreign agency found in {name}")

        for lvl, html_path in CANONICAL_W5_FILES.items():
            html_text = html_path.read_text(encoding="utf-8")
            self.assertEqual(find_unnegated_victim_blaming(html_text), [], f"Victim-blaming found in {html_path.name}")
            self.assertEqual(foreign_re.findall(html_text), [], f"Foreign agency found in {html_path.name}")
            for tok in required_dutch_tokens:
                self.assertIn(tok, html_text, f"Missing required Dutch helpline/care token {tok!r} in N{lvl} HTML")


# ---------------------------------------------------------------------------
# Class 2: Live Headless Chromium Playwright Tests (All 4 Levels N1–N4)
# ---------------------------------------------------------------------------

class TestM4W5BrowserPlaywright(unittest.TestCase):
    _server: ThreadingHTTPServer
    _thread: threading.Thread
    _base_url: str
    _pw: object
    _browser: object

    @classmethod
    def setUpClass(cls) -> None:
        from playwright.sync_api import sync_playwright

        handler = partial(_QuietHandler, directory=str(GAMES_DIR))
        cls._server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls._thread = threading.Thread(target=cls._server.serve_forever, daemon=True)
        cls._thread.start()
        cls._base_url = f"http://127.0.0.1:{cls._server.server_address[1]}"

        cls._pw = sync_playwright().start()
        cls._browser = cls._pw.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            cls._browser.close()
        finally:
            cls._pw.stop()
            cls._server.shutdown()
            cls._server.server_close()

    def _open_strict_page(
        self,
        rel_url: str,
        *,
        viewport: dict[str, int] | None = None,
        reduced_motion: str = "no-preference",
        init_script: str | None = None,
    ):
        vp = viewport or {"width": 1366, "height": 768}
        ctx = self._browser.new_context(viewport=vp, reduced_motion=reduced_motion, accept_downloads=True)
        blocked_ext: list[str] = []
        console_errors: list[str] = []
        page_errors: list[str] = []

        def route_guard(route) -> None:
            url = route.request.url
            if is_local_offline_url(url):
                route.continue_()
            else:
                blocked_ext.append(url)
                route.abort()

        def ws_guard(ws) -> None:
            if not is_local_offline_url(ws.url):
                blocked_ext.append(ws.url)
                ws.close()

        ctx.route("**/*", route_guard)
        ctx.route_web_socket("**/*", ws_guard)

        page = ctx.new_page()
        if init_script:
            page.add_init_script(init_script)
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.goto(f"{self._base_url}/{rel_url}", wait_until="load")
        return ctx, page, console_errors, page_errors, blocked_ext

    def _assert_clean_runtime(self, console_errors: list[str], page_errors: list[str], blocked_ext: list[str], label: str) -> None:
        self.assertEqual(console_errors, [], f"Console errors on {label}: {console_errors}")
        self.assertEqual(page_errors, [], f"Page errors on {label}: {page_errors}")
        self.assertEqual(blocked_ext, [], f"External requests leaked on {label}: {blocked_ext}")

    def _assert_visible_tap_targets_and_overflow(self, page, label: str) -> None:
        overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        self.assertLessEqual(overflow, 1, f"Horizontal overflow ({overflow}px) on {label}")

        undersized = page.evaluate(
            """() => {
              const bad = [];
              const nodes = document.querySelectorAll('button, input, select, [role="button"]');
              for (const el of nodes) {
                const cs = window.getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) continue;
                const r = el.getBoundingClientRect();
                if (r.width === 0 && r.height === 0) continue;
                if (r.width < 43.5 || r.height < 43.5) {
                  bad.push({
                    tag: el.tagName,
                    cls: el.className && typeof el.className === 'string' ? el.className : '',
                    text: (el.textContent || '').trim().slice(0, 40),
                    w: Math.round(r.width * 10) / 10,
                    h: Math.round(r.height * 10) / 10
                  });
                }
              }
              return bad;
            }"""
        )
        self.assertEqual(undersized, [], f"Sub-44x44px visible controls on {label}: {undersized}")

    def _play_entire_level_cleanly(self, page, level_cfg: dict) -> None:
        """Genuinely click through every station, ticket, field & dossier using real DOM clicks."""
        tasks = level_cfg["tasks"]
        for idx, task in enumerate(tasks):
            # Ensure we are on the station tab
            page.locator(f'[data-w5-station-tab="{idx}"]').click()
            ttype = task["type"]

            if ttype == "sequencer":
                for chunk in task["chunks"]:
                    for step_id in chunk["expectedIds"]:
                        page.locator(f'[data-w5-bank-step="{step_id}"]').click()
                    page.locator('[data-w5-seq-check="true"]').click()

            elif ttype == "router":
                for t_idx, ticket in enumerate(task["tickets"]):
                    page.locator(f'[data-w5-ticket-tab="{t_idx}"]').click()
                    # Tap first forensic clue to test tap-to-inspect
                    if ticket.get("clues"):
                        page.locator(f'[data-w5-clue-id="{ticket["clues"][0]["id"]}"]').click()
                    # Select exact required agencies
                    for ag_id in ticket["requiredAgencies"]:
                        page.locator(f'[data-w5-agency="{ag_id}"]').click()
                    # Select exact required actions
                    for act in ticket["actions"]:
                        if act["correct"]:
                            page.locator(f'[data-w5-ticket-action="{act["id"]}"]').click()
                    page.locator('[data-w5-route-submit="true"]').click()

            elif ttype == "redaction":
                for fld in task["fields"]:
                    if fld["mustRedact"]:
                        page.locator(f'[data-w5-redact-field="{fld["id"]}"]').click()
                if task.get("watermarkRequired"):
                    page.locator('[data-w5-watermark="true"]').click()
                page.locator('[data-w5-redact-check="true"]').click()

            elif ttype == "invoice":
                for fld in task["invoice"]["fields"]:
                    if fld["tampered"]:
                        page.locator(f'[data-w5-invoice-field="{fld["id"]}"]').click()
                page.locator('[data-w5-invoice-check="true"]').click()
                correct_va = next(a for a in task["verifyActions"] if a["correct"])
                page.locator(f'[data-w5-verify-action="{correct_va["id"]}"]').click()

            elif ttype == "bpv-escalation":
                for opt in task["colleagueCase"]["options"]:
                    if opt["correct"]:
                        page.locator(f'[data-w5-bpv-colleague="{opt["id"]}"]').click()
                page.locator('[data-w5-bpv-check-colleague="true"]').click()
                for act in task["cleanupPanel"]["actions"]:
                    if act["correct"]:
                        page.locator(f'[data-w5-bpv-cleanup="{act["id"]}"]').click()
                page.locator('[data-w5-bpv-check-cleanup="true"]').click()

            elif ttype == "coaching":
                for c_idx, case_obj in enumerate(task["cases"]):
                    page.locator(f'[data-w5-coach-tab="{c_idx}"]').click()
                    for opt in case_obj["options"]:
                        if opt["correct"]:
                            page.locator(f'[data-w5-coach-opt="{opt["id"]}"]').click()
                    page.locator('[data-w5-coach-check="true"]').click()

            elif ttype == "ap-triage":
                for d_idx, dos in enumerate(task["dossiers"]):
                    page.locator(f'[data-w5-ap-tab="{d_idx}"]').click()
                    for tkey, expected_bool in dos["expectedToggles"].items():
                        if expected_bool:
                            page.locator(f'[data-w5-ap-toggle="{tkey}"]').click()
                    dec = next(d for d in dos["decisions"] if d["correct"])
                    page.locator(f'[data-w5-ap-decision="{dec["id"]}"]').click()
                    ch = next(c for c in dos["chainActions"] if c["correct"])
                    page.locator(f'[data-w5-ap-chain="{ch["id"]}"]').click()
                    page.locator('[data-w5-ap-check="true"]').click()

    def test_05_all_levels_desktop_ipad_embed_a11y_graphics_and_no_hover_only(self) -> None:
        for lvl in (1, 2, 3, 4):
            fname = CANONICAL_W5_FILES[lvl].name

            # 1) Desktop 1366x768: shell, tap targets across ALL stations, graphics, drawer, read-aloud
            ctx, page, c_err, p_err, ext = self._open_strict_page(fname, viewport={"width": 1366, "height": 768})
            try:
                self.assertEqual(page.locator("html").get_attribute("lang"), "nl")
                self.assertEqual(page.locator("h1").count(), 1)
                self.assertEqual(page.locator(f'[data-game-root][data-game-level="{lvl}"][data-game-week="5"]').count(), 1)

                # Zero passive radio MCQ & zero title="..." hover-only clues inside [data-game-root]
                self.assertEqual(page.locator('[data-game-root] input[type="radio"]').count(), 0)
                self.assertEqual(page.locator('[data-game-root] [title]').count(), 0)

                # Rich visible inline <svg> + non-blank HiDPI <canvas>
                svg_primitives = page.evaluate(
                    """() => {
                      const svgs = document.querySelectorAll('[data-game-root] svg');
                      let count = 0;
                      for (const s of svgs) {
                        const r = s.getBoundingClientRect();
                        if (r.width > 10 && r.height > 10) {
                          count += s.querySelectorAll('rect, circle, path, polygon, line, polyline').length;
                        }
                      }
                      return count;
                    }"""
                )
                self.assertGreaterEqual(svg_primitives, 20, f"N{lvl} should render rich SVG primitives")

                canvas_colors = page.evaluate(
                    """() => {
                      const c = document.querySelector('[data-w5-telemetry-canvas]');
                      if (!c) return 0;
                      const ctx2d = c.getContext('2d');
                      const data = ctx2d.getImageData(0, 0, c.width, c.height).data;
                      const uniq = new Set();
                      for (let i = 0; i < data.length; i += 64) {
                        if (data[i + 3] > 0) uniq.add((data[i] << 16) | (data[i + 1] << 8) | data[i + 2]);
                      }
                      return uniq.size;
                    }"""
                )
                self.assertGreaterEqual(canvas_colors, 4, f"N{lvl} telemetry <canvas> must be non-blank multi-color")

                # Place 2 steps in Station 1 so filled-slot ↑/↓/× buttons are also measured >=44x44px
                page.locator('[data-w5-bank-step]').first.click()
                page.locator('[data-w5-bank-step]').first.click()
                self._assert_visible_tap_targets_and_overflow(page, f"N{lvl} desktop station 1 filled slots")
                page.locator('[data-w5-move-down="0"]').click()
                page.locator('[data-w5-move-up="1"]').click()
                page.locator('[data-w5-remove-slot="1"]').click()

                # Check every station tab at 1366x768 for >=44x44px tap targets and 0px overflow
                tab_count = page.locator('[data-w5-station-tab]').count()
                for t_i in range(tab_count):
                    page.locator(f'[data-w5-station-tab="{t_i}"]').click()
                    self._assert_visible_tap_targets_and_overflow(page, f"N{lvl} desktop station {t_i + 1}")
                    # Verify zero sub-44px SVG role="button" even on N1 KopieID Station 3A
                    self.assertEqual(page.locator('[data-game-root] svg [role="button"]').count(), 0)

                # Read-aloud button ONLY on N1; mute toggle works on all levels
                self.assertEqual(page.locator('[data-btn-read-aloud]').count(), 1 if lvl == 1 else 0)
                mute_btn = page.locator('[data-btn-mute]')
                before_mute = mute_btn.get_attribute("aria-pressed")
                mute_btn.click()
                self.assertNotEqual(mute_btn.get_attribute("aria-pressed"), before_mute)

                # Explanation drawer toggle + Week 5 Reference Pack
                toggle = page.locator('[data-explanation-toggle]')
                drawer = page.locator('[data-explanation-drawer]')
                self.assertEqual(toggle.get_attribute("aria-expanded"), "false")
                toggle.click()
                self.assertEqual(toggle.get_attribute("aria-expanded"), "true")
                self.assertFalse(drawer.is_hidden())
                drawer_text = drawer.inner_text()
                self.assertIn("8-Stappenplan", drawer_text)
                self.assertIn("Het is nooit jouw schuld", drawer_text)
                self.assertIn("Helpwanted.nl", drawer_text)
                self.assertIn("0900-8844", drawer_text)
                self.assertIn("Meldknop.nl", drawer_text)
                self.assertIn("0900-0101", drawer_text)
                self.assertIn("088-786 73 72", drawer_text)
                self.assertIn("088-900 1000", drawer_text)
                self.assertGreaterEqual(drawer.locator('.incident-dossier').count(), 3)
                toggle.click()
                self.assertEqual(toggle.get_attribute("aria-expanded"), "false")

                self._assert_clean_runtime(c_err, p_err, ext, f"N{lvl} desktop")
            finally:
                ctx.close()

            # 2) iPad Portrait 768x1024 + reduced-motion canvas check
            ctx, page, c_err, p_err, ext = self._open_strict_page(
                fname,
                viewport={"width": 768, "height": 1024},
                reduced_motion="reduce",
            )
            try:
                tab_count = page.locator('[data-w5-station-tab]').count()
                for t_i in range(tab_count):
                    page.locator(f'[data-w5-station-tab="{t_i}"]').click()
                    self._assert_visible_tap_targets_and_overflow(page, f"N{lvl} iPad station {t_i + 1}")
                # Canvas still draws cleanly under prefers-reduced-motion: reduce
                rm_colors = page.evaluate(
                    """() => {
                      const c = document.querySelector('[data-w5-telemetry-canvas]');
                      const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
                      const s = new Set();
                      for (let i = 0; i < d.length; i += 64) if (d[i+3] > 0) s.add((d[i]<<16)|(d[i+1]<<8)|d[i+2]);
                      return s.size;
                    }"""
                )
                self.assertGreaterEqual(rm_colors, 4)
                self._assert_clean_runtime(c_err, p_err, ext, f"N{lvl} iPad reduced-motion")
            finally:
                ctx.close()

            # 3) ?embed=true mode
            ctx, page, c_err, p_err, ext = self._open_strict_page(f"{fname}?embed=true", viewport={"width": 1024, "height": 768})
            try:
                self.assertEqual(page.locator("html").get_attribute("data-embed"), "true")
                self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('.game-header')).display"), "none")
                self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('.game-footer')).display"), "none")
                self.assertTrue(page.locator("h1").is_visible())
                self.assertTrue(page.locator("[data-game-root]").is_visible())
                self._assert_visible_tap_targets_and_overflow(page, f"N{lvl} embed")
                self._assert_clean_runtime(c_err, p_err, ext, f"N{lvl} embed")
            finally:
                ctx.close()

            # 4) Real <iframe> auto-detection without ?embed=true query param
            if lvl in (1, 4):
                ctx, page, c_err, p_err, ext = self._open_strict_page(fname, viewport={"width": 1024, "height": 768})
                try:
                    page.set_content(
                        f'<!DOCTYPE html><html><body style="margin:0">'
                        f'<iframe id="host-frame" title="Canvas Week 5" src="{self._base_url}/{fname}" '
                        f'style="width:980px;height:740px;border:0"></iframe></body></html>',
                        wait_until="load",
                    )
                    frame = page.frame_locator("#host-frame")
                    frame.locator('[data-game-root]').wait_for(state="visible")
                    self.assertEqual(frame.locator("html").get_attribute("data-embed"), "true")
                    self.assertEqual(
                        frame.locator(".game-header").evaluate("el => getComputedStyle(el).display"),
                        "none",
                    )
                    self._assert_clean_runtime(c_err, p_err, ext, f"N{lvl} iframe")
                finally:
                    ctx.close()

    def test_06_safestorage_security_error_resilience(self) -> None:
        sec_err_stub = """
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('Storage disabled by sandbox', 'SecurityError'); }
          });
        """
        for lvl in (1, 4):
            ctx, page, c_err, p_err, ext = self._open_strict_page(
                CANONICAL_W5_FILES[lvl].name,
                init_script=sec_err_stub,
            )
            try:
                self.assertFalse(page.evaluate("() => window.ROCvACyber.SafeStorage.isPersistent()"))
                # Interact cleanly with Station 1 bank + mute button
                page.locator('[data-w5-bank-step]').first.click()
                page.locator('[data-btn-mute]').click()
                self._assert_clean_runtime(c_err, p_err, ext, f"N{lvl} SecurityError")
            finally:
                ctx.close()

    def test_07_genuine_end_to_end_playthrough_all_4_levels_to_certificate(self) -> None:
        manifest = json.loads((W5_DIR / "manifest.json").read_text(encoding="utf-8"))
        for lvl in (1, 2, 3, 4):
            lvl_cfg = manifest["levels"][str(lvl)]
            total_stations = len(lvl_cfg["tasks"])
            ctx, page, c_err, p_err, ext = self._open_strict_page(CANONICAL_W5_FILES[lvl].name)
            try:
                self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), f"0 / {total_stations}")
                self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")

                # Play every single station genuinely via real clicks
                self._play_entire_level_cleanly(page, lvl_cfg)

                self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), f"{total_stations} / {total_stations}")
                self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "100%")
                self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")

                cert_panel = page.locator("[data-certificate-panel]")
                self.assertTrue(cert_panel.is_visible(), f"Certificate panel must appear naturally after finishing N{lvl}")
                self.assertEqual(cert_panel.get_attribute("data-passed"), "true")

                # Generate ROCvA Westpoort Certificate & verify FNV-1a code
                page.locator("[data-student-name-input]").fill("Sanne de Vries")
                page.locator("[data-student-class-input]").fill(f"MBO{lvl}-W5")
                page.locator("[data-generate-cert-btn]").click()

                code_out = page.locator("[data-verify-code-output]").inner_text().strip()
                expected_code = py_verify_code(lvl, 5, 100, "Sanne de Vries")
                self.assertEqual(code_out, expected_code, f"N{lvl} verification code mismatch")

                # Parse live SVG preview XML
                svg_xml = page.locator(".cert-print-sheet").inner_html()
                root_el = ET.fromstring(svg_xml)
                self.assertTrue(root_el.tag.endswith("svg"))

                # Test SVG download
                with page.expect_download() as dl_info:
                    page.locator("[data-btn-download-cert]").click()
                dl = dl_info.value
                self.assertTrue(dl.suggested_filename.endswith(".svg"))
                dl_path = dl.path()
                self.assertIsNotNone(dl_path)
                dl_content = Path(dl_path).read_text(encoding="utf-8")
                self.assertIn(expected_code, dl_content)
                ET.fromstring(dl_content)

                # Verify @media print hides .w5-desk & shell chrome while keeping certificate visible
                page.emulate_media(media="print")
                self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('.w5-desk')).display"), "none")
                self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('.game-header')).display"), "none")
                self.assertNotEqual(page.evaluate("() => getComputedStyle(document.querySelector('.cert-print-sheet')).display"), "none")

                self._assert_clean_runtime(c_err, p_err, ext, f"N{lvl} full playthrough")
            finally:
                ctx.close()

    def test_08_sub_80_and_exact_79_vs_80_certificate_gating(self) -> None:
        manifest = json.loads((W5_DIR / "manifest.json").read_text(encoding="utf-8"))
        n1_cfg = manifest["levels"]["1"]

        # Part A: Genuine sub-80% playthrough on N1 (intentional mistakes before solving -> <80% blocks cert)
        ctx, page, c_err, p_err, ext = self._open_strict_page(CANONICAL_W5_FILES[1].name)
        try:
            # Station 1: make 3 wrong checks on Chunk 1 & Chunk 2, then solve cleanly
            seq_task = n1_cfg["tasks"][0]
            for chunk in seq_task["chunks"]:
                wrong_order = list(reversed(chunk["expectedIds"]))
                for step_id in wrong_order:
                    page.locator(f'[data-w5-bank-step="{step_id}"]').click()
                for _ in range(3):
                    page.locator('[data-w5-seq-check="true"]').click()
                page.locator('[data-w5-seq-clear="true"]').click()
                for step_id in chunk["expectedIds"]:
                    btn = page.locator(f'[data-w5-bank-step="{step_id}"]')
                    if btn.count() > 0:
                        btn.click()
                page.locator('[data-w5-seq-check="true"]').click()

            # Station 2: make 2 wrong submissions on first 3 tickets, then solve all 5
            page.locator('[data-w5-station-tab="1"]').click()
            router_task = n1_cfg["tasks"][1]
            for t_idx, ticket in enumerate(router_task["tickets"]):
                page.locator(f'[data-w5-ticket-tab="{t_idx}"]').click()
                if t_idx < 3:
                    page.locator('[data-w5-route-submit="true"]').click()
                    page.locator('[data-w5-route-submit="true"]').click()
                for ag_id in ticket["requiredAgencies"]:
                    page.locator(f'[data-w5-agency="{ag_id}"]').click()
                for act in ticket["actions"]:
                    if act["correct"]:
                        page.locator(f'[data-w5-ticket-action="{act["id"]}"]').click()
                page.locator('[data-w5-route-submit="true"]').click()

            # Station 3A: 2 wrong checks then solve
            page.locator('[data-w5-station-tab="2"]').click()
            red_task = n1_cfg["tasks"][2]
            page.locator('[data-w5-redact-check="true"]').click()
            page.locator('[data-w5-redact-check="true"]').click()
            for fld in red_task["fields"]:
                if fld["mustRedact"]:
                    page.locator(f'[data-w5-redact-field="{fld["id"]}"]').click()
            page.locator('[data-w5-watermark="true"]').click()
            page.locator('[data-w5-redact-check="true"]').click()

            # Station 3B: solve cleanly
            page.locator('[data-w5-station-tab="3"]').click()
            inv_task = n1_cfg["tasks"][3]
            for fld in inv_task["invoice"]["fields"]:
                if fld["tampered"]:
                    page.locator(f'[data-w5-invoice-field="{fld["id"]}"]').click()
            page.locator('[data-w5-invoice-check="true"]').click()
            correct_va = next(a for a in inv_task["verifyActions"] if a["correct"])
            page.locator(f'[data-w5-verify-action="{correct_va["id"]}"]').click()

            score_val = int(page.locator("[data-hud-score]").inner_text().strip().rstrip("%"))
            self.assertLess(score_val, 80, f"Expected sub-80% score after mistakes, got {score_val}%")

            cert_panel = page.locator("[data-certificate-panel]")
            self.assertTrue(cert_panel.is_visible())
            self.assertEqual(cert_panel.get_attribute("data-passed"), "false")
            self.assertEqual(page.locator(".cert-retry-card").count(), 1)
            self.assertEqual(page.locator("[data-student-name-input]").count(), 0)
            self.assertEqual(page.locator("[data-generate-cert-btn]").count(), 0)

            # Click Opnieuw proberen -> hides cert, resets HUD cleanly
            page.locator("[data-btn-retry]").click()
            self.assertTrue(cert_panel.is_hidden())
            self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
            self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
            self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), "0 / 4")
            self._assert_clean_runtime(c_err, p_err, ext, "N1 sub-80% retry")
        finally:
            ctx.close()

        # Part B: Exact 79% blocked vs 80% unlocked boundary verification
        ctx, page, c_err, p_err, ext = self._open_strict_page(CANONICAL_W5_FILES[2].name)
        try:
            page.evaluate(
                """() => {
                  const cp = document.querySelector('[data-certificate-panel]');
                  window.ROCvACyber.Certificate.show(cp, {
                    level: 2, week: 5, gameTitle: window.GAME_CONFIG.gameTitle, score: 79, passThreshold: 80
                  });
                }"""
            )
            self.assertEqual(page.locator("[data-certificate-panel]").get_attribute("data-passed"), "false")
            self.assertEqual(page.locator("[data-generate-cert-btn]").count(), 0)
            self.assertEqual(page.locator(".cert-retry-card").count(), 1)

            page.evaluate(
                """() => {
                  const cp = document.querySelector('[data-certificate-panel]');
                  window.ROCvACyber.Certificate.show(cp, {
                    level: 2, week: 5, gameTitle: window.GAME_CONFIG.gameTitle, score: 80, passThreshold: 80
                  });
                }"""
            )
            self.assertEqual(page.locator("[data-certificate-panel]").get_attribute("data-passed"), "true")
            page.locator("[data-student-name-input]").fill("Sanne de Vries")
            page.locator("[data-generate-cert-btn]").click()
            self.assertEqual(
                page.locator("[data-verify-code-output]").inner_text().strip(),
                py_verify_code(2, 5, 80, "Sanne de Vries"),
            )
            self._assert_clean_runtime(c_err, p_err, ext, "N2 exact 79% vs 80%")
        finally:
            ctx.close()

    def test_09_opnieuw_reset_clears_progress_score_errors_and_certificate(self) -> None:
        manifest = json.loads((W5_DIR / "manifest.json").read_text(encoding="utf-8"))

        # Test reset on N2 mid-game AND on N4 post-certificate
        for lvl in (2, 4):
            lvl_cfg = manifest["levels"][str(lvl)]
            total_stations = len(lvl_cfg["tasks"])
            ctx, page, c_err, p_err, ext = self._open_strict_page(CANONICAL_W5_FILES[lvl].name)
            try:
                if lvl == 2:
                    # Complete Station 1 + make 1 error on Station 2
                    for step_id in lvl_cfg["tasks"][0]["chunks"][0]["expectedIds"]:
                        page.locator(f'[data-w5-bank-step="{step_id}"]').click()
                    page.locator('[data-w5-seq-check="true"]').click()
                    page.locator('[data-w5-station-tab="1"]').click()
                    page.locator('[data-w5-route-submit="true"]').click()
                    self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "1")
                else:
                    # Complete full N4 exam so certificate is visible
                    self._play_entire_level_cleanly(page, lvl_cfg)
                    self.assertTrue(page.locator("[data-certificate-panel]").is_visible())

                # Click Opnieuw ([data-btn-reset])
                page.locator("[data-btn-reset]").click()

                self.assertEqual(page.locator("[data-hud-score]").inner_text().strip(), "0%")
                self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "0")
                self.assertEqual(page.locator("[data-hud-progress]").inner_text().strip(), f"0 / {total_stations}")
                self.assertTrue(page.locator("[data-certificate-panel]").is_hidden())
                self.assertEqual(page.locator("[data-certificate-panel]").inner_html().strip(), "")
                self.assertEqual(page.locator('[data-w5-station-tab="0"]').get_attribute("aria-current"), "step")

                # Prove zero duplicate listeners after reset: 1 wrong check on Station 2 -> errors becomes EXACTLY 1
                page.locator('[data-w5-station-tab="1"]').click()
                page.locator('[data-w5-route-submit="true"]').click()
                self.assertEqual(page.locator("[data-hud-errors]").inner_text().strip(), "1")

                self._assert_clean_runtime(c_err, p_err, ext, f"N{lvl} Opnieuw reset")
            finally:
                ctx.close()

    def test_10_genuine_four_level_differentiation_n1_to_n4(self) -> None:
        snapshots: dict[int, dict] = {}
        for lvl in (1, 2, 3, 4):
            ctx, page, c_err, p_err, ext = self._open_strict_page(CANONICAL_W5_FILES[lvl].name)
            try:
                snap = page.evaluate(
                    """() => ({
                      h1: document.querySelector('h1').textContent.trim(),
                      subtitle: document.querySelector('.game-subtitle').textContent.trim(),
                      taalniveau: window.GAME_CONFIG.taalniveau,
                      taskCount: window.GAME_CONFIG.tasks.length,
                      taskTypes: window.GAME_CONFIG.tasks.map(t => t.type),
                      readAloud: Boolean(window.GAME_CONFIG.scaffolding.readAloud),
                      hintsEnabled: Boolean(window.GAME_CONFIG.scaffolding.hintsEnabled),
                      incidentIds: window.GAME_CONFIG.incidentIds,
                      s1Story: window.GAME_CONFIG.tasks[0].story,
                      s3aMode: window.GAME_CONFIG.tasks[2].mode
                    })"""
                )
                snapshots[lvl] = snap
                self._assert_clean_runtime(c_err, p_err, ext, f"N{lvl} differentiation")
            finally:
                ctx.close()

        # Pairwise distinct titles, subtitles, taalniveau, stories, incident sets
        self.assertEqual(len({snapshots[l]["h1"] for l in (1, 2, 3, 4)}), 4)
        self.assertEqual(len({snapshots[l]["subtitle"] for l in (1, 2, 3, 4)}), 4)
        self.assertEqual(len({snapshots[l]["taalniveau"] for l in (1, 2, 3, 4)}), 4)
        self.assertEqual(len({snapshots[l]["s1Story"] for l in (1, 2, 3, 4)}), 4)
        self.assertEqual(len({tuple(snapshots[l]["incidentIds"]) for l in (1, 2, 3, 4)}), 4)

        # Exact progressive task counts & scaffolding
        self.assertEqual([snapshots[l]["taskCount"] for l in (1, 2, 3, 4)], [4, 4, 5, 6])
        self.assertEqual([snapshots[l]["readAloud"] for l in (1, 2, 3, 4)], [True, False, False, False])
        self.assertEqual([snapshots[l]["hintsEnabled"] for l in (1, 2, 3, 4)], [True, True, False, False])

        # Level-specific mechanics
        self.assertEqual(snapshots[1]["s3aMode"], "idcard")
        self.assertEqual(snapshots[2]["s3aMode"], "document")
        self.assertIn("bpv-escalation", snapshots[3]["taskTypes"])
        self.assertIn("coaching", snapshots[4]["taskTypes"])
        self.assertIn("ap-triage", snapshots[4]["taskTypes"])

    def test_11_iteration2_regressions_contrast_arrows_focus_filter_and_copy(self) -> None:
        # 1) N3 Station 4B dark terminal .w5-subpanel-hint WCAG 2.1 AA contrast >= 4.5:1 + .w5-redaction-bar fallback
        ctx, page, c_err, p_err, ext = self._open_strict_page(CANONICAL_W5_FILES[3].name)
        try:
            page.locator('[data-w5-station-tab="4"]').click()
            contrast_info = page.evaluate(
                """() => {
                  const screen = document.querySelector('.device-laptop--terminal .device-laptop__screen');
                  const hint = document.querySelector('.device-laptop--terminal .w5-subpanel-hint');
                  if (!screen || !hint) return null;
                  const parseRgb = (s) => {
                    const m = s.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)/);
                    return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : null;
                  };
                  const relLum = ([r, g, b]) => {
                    const f = (c) => {
                      const v = c / 255;
                      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
                    };
                    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
                  };
                  const fgStr = window.getComputedStyle(hint).color;
                  const bgStr = window.getComputedStyle(screen).backgroundColor;
                  const fg = parseRgb(fgStr);
                  const bg = parseRgb(bgStr);
                  const l1 = Math.max(relLum(fg), relLum(bg));
                  const l2 = Math.min(relLum(fg), relLum(bg));
                  const ratio = (l1 + 0.05) / (l2 + 0.05);
                  return { fgStr, bgStr, ratio: Math.round(ratio * 100) / 100 };
                }"""
            )
            self.assertIsNotNone(contrast_info, "N3 Station 4B terminal hint missing")
            assert isinstance(contrast_info, dict)
            self.assertGreaterEqual(
                contrast_info["ratio"],
                4.5,
                f"N3 Station 4B terminal hint fails WCAG AA contrast: {contrast_info}",
            )
            self.assertEqual(contrast_info["fgStr"], "rgb(244, 245, 247)")
            self.assertEqual(contrast_info["bgStr"], "rgb(27, 25, 24)")

            # Also verify .w5-redaction-bar has solid Forced Colors background-color fallback
            page.locator('[data-w5-station-tab="2"]').click()
            page.locator('[data-w5-redact-field]').first.click()
            redact_bg = page.evaluate(
                "() => window.getComputedStyle(document.querySelector('.w5-redaction-bar')).backgroundColor"
            )
            self.assertEqual(redact_bg, "rgb(27, 25, 24)")
            self._assert_clean_runtime(c_err, p_err, ext, "N3 terminal contrast & redaction fallback")
        finally:
            ctx.close()

        # 2) N1: Station 1 ↑/↓ swap across locked green slot + role=presentation + keyboard focus +
        #        N1 Station 2 <=12-word agency roles + clean Explanation Drawer sextortion copy
        ctx, page, c_err, p_err, ext = self._open_strict_page(CANONICAL_W5_FILES[1].name)
        try:
            # Verify phase divider <li> uses role="presentation"
            divider_roles = page.evaluate(
                "() => Array.from(document.querySelectorAll('.w5-phase-divider')).map(el => el.getAttribute('role'))"
            )
            self.assertTrue(len(divider_roles) >= 1 and all(r == "presentation" for r in divider_roles))

            # Place [step-1-stop, step-4-accounts, step-3-bank, step-2-bewijs] -> slots 0 & 2 lock green
            for sid in ("step-1-stop", "step-4-accounts", "step-3-bank", "step-2-bewijs"):
                page.locator(f'[data-w5-bank-step="{sid}"]').click()
            page.locator('[data-w5-seq-check="true"]').click()

            self.assertEqual(page.locator(".w5-slot-filled.is-locked").count(), 2)
            self.assertEqual(page.locator(".w5-slot-filled.is-wrong").count(), 2)

            # Slot 1: ↑ MUST be disabled (only locked slot 0 above), ↓ MUST be enabled (unlocked slot 3 below)
            self.assertTrue(page.locator('[data-w5-move-up="1"]').is_disabled())
            self.assertFalse(page.locator('[data-w5-move-down="1"]').is_disabled())
            # Slot 3: ↑ MUST be enabled (unlocked slot 1 above), ↓ MUST be disabled
            self.assertFalse(page.locator('[data-w5-move-up="3"]').is_disabled())
            self.assertTrue(page.locator('[data-w5-move-down="3"]').is_disabled())

            # Click ↓ on slot 1 -> swaps slot 1 <-> slot 3 cleanly across locked green slot 2
            page.locator('[data-w5-move-down="1"]').click()
            titles_after_swap = page.evaluate(
                "() => Array.from(document.querySelectorAll('.w5-slot-filled .w5-slot-title')).map(e => e.textContent.trim())"
            )
            self.assertEqual(
                titles_after_swap,
                ["Stop", "Bewijs bewaren", "Bank bellen", "Accounts beveiligen"],
                f"Expected clean swap across locked green slot 2, got {titles_after_swap}",
            )
            # Re-check now completes Phase 1 and opens Phase 2
            page.locator('[data-w5-seq-check="true"]').click()
            self.assertEqual(page.locator(".w5-chunk-summary").count(), 1)

            # Keyboard focus preservation inside [data-game-root] (NEVER drops to BODY)
            page.locator('[data-w5-bank-step]').first.focus()
            page.keyboard.press("Enter")
            focus_bank = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, inRoot: Boolean(document.activeElement.closest('[data-game-root]')) })"
            )
            self.assertEqual(focus_bank["tag"], "BUTTON")
            self.assertTrue(focus_bank["inRoot"], f"Focus dropped outside root after bank-step Enter: {focus_bank}")

            # Place second step via Space, then keyboard Enter on move-up="1"
            page.keyboard.press("Space")
            page.locator('[data-w5-move-up="1"]').focus()
            page.keyboard.press("Enter")
            focus_move = page.evaluate(
                "() => ({ tag: document.activeElement.tagName, inRoot: Boolean(document.activeElement.closest('[data-game-root]')) })"
            )
            self.assertEqual(focus_move["tag"], "BUTTON")
            self.assertTrue(focus_move["inRoot"], f"Focus dropped outside root after move-up Enter: {focus_move}")

            # Station 2: keyboard Space on agency-card preserves focus + all 9 N1 agency roles <= 12 words
            page.locator('[data-w5-station-tab="1"]').click()
            page.locator('[data-w5-agency="noodnummer-112"]').focus()
            page.keyboard.press("Space")
            focus_agency = page.evaluate(
                """() => ({
                  tag: document.activeElement.tagName,
                  agency: document.activeElement.getAttribute('data-w5-agency'),
                  pressed: document.activeElement.getAttribute('aria-pressed'),
                  inRoot: Boolean(document.activeElement.closest('[data-game-root]'))
                })"""
            )
            self.assertEqual(focus_agency["tag"], "BUTTON")
            self.assertEqual(focus_agency["agency"], "noodnummer-112")
            self.assertEqual(focus_agency["pressed"], "true")
            self.assertTrue(focus_agency["inRoot"])

            n1_roles = page.evaluate(
                "() => Array.from(document.querySelectorAll('.w5-agency-role')).map(e => e.textContent.trim())"
            )
            self.assertEqual(len(n1_roles), 9)
            for role_text in n1_roles:
                words = [w for w in re.split(r"\s+", role_text) if re.search(r"[A-Za-z0-9€]", w)]
                self.assertLessEqual(
                    len(words),
                    12,
                    f"N1 Station 2 agency role exceeds 12 words ({len(words)}): {role_text!r}",
                )

            # Station 3A: keyboard Space on redact-field preserves focus
            page.locator('[data-w5-station-tab="2"]').click()
            page.locator('[data-w5-redact-field="bsn"]').focus()
            page.keyboard.press("Space")
            focus_redact = page.evaluate(
                """() => ({
                  tag: document.activeElement.tagName,
                  field: document.activeElement.getAttribute('data-w5-redact-field'),
                  pressed: document.activeElement.getAttribute('aria-pressed'),
                  inRoot: Boolean(document.activeElement.closest('[data-game-root]'))
                })"""
            )
            self.assertEqual(focus_redact["field"], "bsn")
            self.assertEqual(focus_redact["pressed"], "true")
            self.assertTrue(focus_redact["inRoot"])

            # Explanation Drawer sextortion reassurance: single clean sentence (zero doubling)
            page.locator("[data-explanation-toggle]").click()
            care_text = page.locator(".w5-ref-care").inner_text()
            self.assertIn("Het is nooit jouw schuld.", care_text)
            self.assertNotIn("Het is nooit jouw schuld. Het is niet jouw schuld.", care_text)
            self.assertNotIn("Het is nooit jouw schuld. Het is nooit jouw schuld.", care_text)
            self._assert_clean_runtime(c_err, p_err, ext, "N1 arrows, focus, 1F roles & drawer copy")
        finally:
            ctx.close()

        # 3) N4 Station 2: category filter resets cleanly to 'all' when switching tickets
        ctx, page, c_err, p_err, ext = self._open_strict_page(CANONICAL_W5_FILES[4].name)
        try:
            page.locator('[data-w5-station-tab="1"]').click()
            self.assertEqual(page.locator(".w5-agency-card").count(), 16)
            page.locator('[data-w5-agency-filter="welzijn"]').click()
            self.assertEqual(page.locator('[data-w5-agency-filter="welzijn"]').get_attribute("aria-pressed"), "true")
            self.assertEqual(page.locator(".w5-agency-card").count(), 4)

            # Switch to Ticket 2 -> filter MUST reset to 'all' and show all 16 agencies
            page.locator('[data-w5-ticket-tab="1"]').click()
            self.assertEqual(page.locator('[data-w5-agency-filter="all"]').get_attribute("aria-pressed"), "true")
            self.assertEqual(page.locator('[data-w5-agency-filter="welzijn"]').get_attribute("aria-pressed"), "false")
            self.assertEqual(page.locator(".w5-agency-card").count(), 16)
            self._assert_clean_runtime(c_err, p_err, ext, "N4 Station 2 filter reset on ticket switch")
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
