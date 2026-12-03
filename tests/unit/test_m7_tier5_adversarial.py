"""M7 Phase 2 — Tier 5 White-Box Adversarial Hardening & Full Organic Playthrough Suite.

Permanent white-box regression and adversarial integration suite covering:
1. Class 1 (`TestM7Tier5All20GamesOrganicPlaythroughAndStateMachine`):
   - Full organic student DOM playthroughs (0% -> >=80% purely through real UI actions)
     across ALL 20 standalone single-file HTML games (`games/n{1..4}-w{1..5}-*.html`),
     verifying genuine certificate unlock, independent Python FNV-1a completion-code
     parity, XML-valid SVG certificate rendering, `SafeStorage` (`rocva_cyber_v1`)
     persistence, and full `Opnieuw` reset with zero leaked timers/rAF callbacks.
   - Direct regression tests for all 5 Round 1 Challenger engine defects:
     - Bug 1 (`src/weeks/w1/engine.js`): `[data-btn-next-case]` double-click bleed into Case 2.
     - Bug 2 (`src/weeks/w2/engine.js`): post-completion certificate wipe & error inflation.
     - Bug 3 (`src/weeks/w2/engine.js`): `mfa_defense` & `pc_hygiene` auto-advance double-click bleed.
     - Bug 4 (`src/weeks/w3/engine.js`): `address_poisoning` & `dm_triage` auto-advance double-click bleed.
     - Bug 5 (`src/weeks/w4/engine.js`): out-of-order `n4-byod-policy` double-click slider nudge at 1366x768.
   - Boundary `<canvas>` clicks across W2/W3/W4/W5, mid-propagation Phase B `Opnieuw` reset,
     organic `<80%` fail gate + `[data-btn-retry]`, and whitespace student-name rejection.

2. Class 2 (`TestM7Tier5IntegrationDocentAndCanvasImscc`):
   - Multi-week & multi-level organic playthrough rollup from `index.html` through
     `SafeStorage` (`rocva_cyber_v1`) into `Voortgangspaspoort`, reload survival,
     rapid tab/level switching with strict per-level isolation, cross-tab live `storage`
     sync, and replay downgrade protection via organic `<80%` fail.
   - Adversarial `localStorage["rocva_cyber_v1"]` corruption, malformed `games` entries,
     XSS organic game->portal->docent roundtrip, and `SecurityError` (`getter` + `methods`)
     directly regressing Bugs 6, 7, and 8 (`src/shared/core.js` & `portal/portal.js`).
   - Teacher Hub (`docent.html`) Verificatiecode-Checker organic codes + forgery matrix,
     all 20 Canvas `<iframe>` embed snippets validated via `validate_imscc.validate_canvas_html`
     with zero duplicated `(Niveau L) (MBO Niveau L)` titles (regressing Bug 9), 40/40
     `.imscc` assignment embed URL parity, and custom `--base-url` build/validate roundtrip.
   - Extraction of all 40/40 bundled `web_resources/games/*.html` from all 5 `.imscc`
     archives (SHA-256 parity + zero-CDN validation) and live organic Chromium playthroughs
     of 5 distinct extracted games (1 per `.imscc` archive, spanning W1..W5 and N1..N4)
     across all 4 delivery modes: isolated loopback HTTP, direct `file://`, `?embed=true`,
     and real sandboxed `<iframe>` triggering native browser `SecurityError`.

Playwright hygiene:
- Reuses ONE headless Chromium browser per test class via `setUpClass`/`tearDownClass`
  with `args=["--disable-dev-shm-usage"]`, closed cleanly inside `try/finally`.
- Loopback `ThreadingHTTPServer(("127.0.0.1", 0), ...)` with `request_queue_size = 64`
  and `(BrokenPipeError, ConnectionResetError)` suppression.
- Dual-layer HTTP + WebSocket non-loopback offline guard on every browser context.
"""

from __future__ import annotations

import asyncio
import functools
import hashlib
import html as html_lib
import http.server
import json
import re
import socketserver
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from playwright.async_api import Frame, Page, async_playwright


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_games  # noqa: E402
import validate_imscc  # noqa: E402


GAME_FILES: dict[tuple[int, int], str] = {
    (lv, 1): f"games/n{lv}-w1-phishing.html" for lv in range(1, 5)
} | {
    (lv, 2): f"games/n{lv}-w2-accounts.html" for lv in range(1, 5)
} | {
    (lv, 3): f"games/n{lv}-w3-fraude-ai.html" for lv in range(1, 5)
} | {
    (lv, 4): f"games/n{lv}-w4-ransomware-netwerk.html" for lv in range(1, 5)
} | {
    (lv, 5): f"games/n{lv}-w5-crisis-examen.html" for lv in range(1, 5)
}

IMSCC_ARCHIVES: tuple[str, ...] = (
    "cyber-awareness-mbo-alle-niveaus.imscc",
    "cyber-awareness-mbo-niveau-1.imscc",
    "cyber-awareness-mbo-niveau-2.imscc",
    "cyber-awareness-mbo-niveau-3.imscc",
    "cyber-awareness-mbo-niveau-4.imscc",
)

MANIFEST_CACHE: dict[int, dict[str, Any]] = {}


def load_week_manifest(week: int) -> dict[str, Any]:
    if week not in MANIFEST_CACHE:
        path = REPO_ROOT / "src" / "weeks" / f"w{week}" / "manifest.json"
        MANIFEST_CACHE[week] = json.loads(path.read_text(encoding="utf-8"))
    return MANIFEST_CACHE[week]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def py_verify_code_checksum(level: int, week: int, score: int, name: str) -> str:
    """Independent Python oracle for FNV-1a 32-bit folded 4-hex checksum."""
    normalized = re.sub(r"\s+", " ", name.strip().lower())
    payload = f"v1|N{level}|W{week}|{score}|{normalized}|ROCVA_CYBER_WESTPOORT_2026".encode("utf-8")
    h = 0x811C9DC5
    for byte in payload:
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    folded = ((h >> 16) ^ (h & 0xFFFF)) & 0xFFFF
    return f"{folded:04X}"


def py_verify_code(level: int, week: int, score: int, name: str) -> str:
    """Build canonical ROCVA-N<L>-W<W>-<SCORE>-<4HEX> completion code."""
    return f"ROCVA-N{level}-W{week}-{score}-{py_verify_code_checksum(level, week, score, name)}"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


class _LoopbackHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 64

    def handle_error(self, request: Any, client_address: Any) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError)):
            return
        super().handle_error(request, client_address)


def start_loopback_server(directory: Path) -> tuple[_LoopbackHTTPServer, threading.Thread, str]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    server = _LoopbackHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f"http://127.0.0.1:{port}"


def stop_loopback_server(server: _LoopbackHTTPServer, thread: threading.Thread) -> None:
    server.shutdown()
    server.server_close()
    thread.join(timeout=5.0)


def is_allowed_offline_url(url: str, *, allow_file: bool = False) -> bool:
    if not url:
        return True
    parsed = urllib.parse.urlparse(url)
    scheme = (parsed.scheme or "").lower()
    if scheme in ("data", "blob", "about"):
        return True
    if scheme == "file":
        return allow_file
    if scheme in ("http", "https", "ws", "wss"):
        host = (parsed.hostname or "").lower()
        return host in ("127.0.0.1", "localhost", "::1")
    return False


TIMER_RAF_SPY_SCRIPT = r"""
(() => {
  if (window.__t5Spy) return;
  const activeRafs = new Set();
  const activeTimeouts = new Set();
  const activeIntervals = new Set();
  const spy = {
    rafCallbacks: 0,
    timeoutCallbacks: 0,
    intervalCallbacks: 0,
    resetCounters() {
      this.rafCallbacks = 0;
      this.timeoutCallbacks = 0;
      this.intervalCallbacks = 0;
    },
    snapshot() {
      return {
        pendingRaf: activeRafs.size,
        pendingTimers: activeTimeouts.size,
        pendingIntervals: activeIntervals.size,
        rafCallbacks: this.rafCallbacks,
        timeoutCallbacks: this.timeoutCallbacks,
        intervalCallbacks: this.intervalCallbacks
      };
    }
  };
  const origRaf = window.requestAnimationFrame.bind(window);
  const origCaf = window.cancelAnimationFrame.bind(window);
  const origSetT = window.setTimeout.bind(window);
  const origClrT = window.clearTimeout.bind(window);
  const origSetI = window.setInterval.bind(window);
  const origClrI = window.clearInterval.bind(window);

  window.requestAnimationFrame = function(cb) {
    let id;
    id = origRaf((ts) => {
      activeRafs.delete(id);
      spy.rafCallbacks += 1;
      return cb(ts);
    });
    activeRafs.add(id);
    return id;
  };
  window.cancelAnimationFrame = function(id) {
    activeRafs.delete(id);
    return origCaf(id);
  };
  window.setTimeout = function(fn, delay, ...rest) {
    let id;
    if (typeof fn === 'function') {
      id = origSetT(() => {
        activeTimeouts.delete(id);
        spy.timeoutCallbacks += 1;
        fn(...rest);
      }, delay);
    } else {
      id = origSetT(fn, delay, ...rest);
    }
    activeTimeouts.add(id);
    return id;
  };
  window.clearTimeout = function(id) {
    activeTimeouts.delete(id);
    return origClrT(id);
  };
  window.setInterval = function(fn, delay, ...rest) {
    let id;
    if (typeof fn === 'function') {
      id = origSetI(() => {
        spy.intervalCallbacks += 1;
        fn(...rest);
      }, delay);
    } else {
      id = origSetI(fn, delay, ...rest);
    }
    activeIntervals.add(id);
    return id;
  };
  window.clearInterval = function(id) {
    activeIntervals.delete(id);
    return origClrI(id);
  };
  window.__t5Spy = spy;
})();
"""


async def create_guarded_context(
    browser: Any,
    *,
    viewport: tuple[int, int] = (1366, 768),
    allow_file: bool = False,
    install_spy: bool = False,
    reduced_motion: str = "no-preference",
) -> tuple[Any, Page, list[str], list[str], list[str]]:
    """Create an async browser context with dual-layer HTTP + WebSocket offline guard."""
    context = await browser.new_context(
        viewport={"width": viewport[0], "height": viewport[1]},
        reduced_motion=reduced_motion,
    )
    console_errors: list[str] = []
    page_errors: list[str] = []
    blocked_external: list[str] = []

    async def _route_guard(route: Any) -> None:
        url = route.request.url
        if is_allowed_offline_url(url, allow_file=allow_file):
            await route.fallback()
        else:
            blocked_external.append(f"HTTP:{url}")
            await route.abort("blockedbyclient")

    async def _ws_guard(ws_route: Any) -> None:
        url = ws_route.url
        if is_allowed_offline_url(url, allow_file=allow_file):
            ws_route.connect_to_server()
        else:
            blocked_external.append(f"WS:{url}")
            await ws_route.close(code=1008, reason="Blocked external WebSocket")

    await context.route("**/*", _route_guard)
    await context.route_web_socket("**/*", _ws_guard)
    if install_spy:
        await context.add_init_script(TIMER_RAF_SPY_SCRIPT)

    def _attach_page_listeners(p: Page) -> None:
        p.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        p.on("pageerror", lambda err: page_errors.append(str(err)))
        p.on(
            "websocket",
            lambda ws: (
                blocked_external.append(f"WS:{ws.url}")
                if not is_allowed_offline_url(ws.url, allow_file=allow_file)
                else None
            ),
        )

    context.on("page", _attach_page_listeners)
    page = await context.new_page()
    return context, page, console_errors, page_errors, blocked_external


async def goto_guarded(
    page: Page,
    url: str,
    console_errors: list[str],
    page_errors: list[str],
) -> None:
    """Navigate to loopback URL, retrying on transient loopback subresource transport abort."""
    parsed = urllib.parse.urlparse(url)
    is_loopback = parsed.scheme == "http" and (parsed.hostname or "").lower() in ("127.0.0.1", "localhost", "::1")
    max_attempts = 3 if is_loopback else 1
    for attempt in range(max_attempts):
        sub_aborts: list[str] = []
        c_mark = len(console_errors)
        p_mark = len(page_errors)

        def _on_failed(req: Any) -> None:
            r_url = req.url
            r_err = str(req.failure or "")
            if is_loopback and r_url.startswith(f"http://{parsed.netloc}/") and (
                "net::ERR_ABORTED" in r_err or "net::ERR_CONNECTION_RESET" in r_err
            ):
                sub_aborts.append(f"{r_url} ({r_err})")

        page.on("requestfailed", _on_failed)
        try:
            await page.goto(url, wait_until="load")
        except Exception as exc:
            msg = str(exc)
            if attempt + 1 < max_attempts and is_loopback and (
                "net::ERR_ABORTED" in msg or "net::ERR_CONNECTION_RESET" in msg
            ):
                del console_errors[c_mark:]
                del page_errors[p_mark:]
                continue
            raise
        finally:
            page.remove_listener("requestfailed", _on_failed)

        if not sub_aborts or attempt + 1 >= max_attempts:
            return
        del console_errors[c_mark:]
        del page_errors[p_mark:]


async def parse_hud_score(target: Page | Frame) -> int:
    raw = (await target.locator("[data-hud-score]").text_content() or "").strip()
    m = re.search(r"(\d+)", raw)
    return int(m.group(1)) if m else -1


async def parse_hud_errors(target: Page | Frame) -> int:
    raw = (await target.locator("[data-hud-errors]").text_content() or "").strip()
    m = re.search(r"(\d+)", raw)
    return int(m.group(1)) if m else -1


async def assert_xml_valid_cert_svg(test_case: unittest.TestCase, target: Page | Frame, expected_code: str) -> None:
    """Assert rendered inline certificate SVG is well-formed XML containing the code."""
    svg_html = await target.locator("[data-cert-preview] svg").first.evaluate("el => el.outerHTML")
    test_case.assertTrue(svg_html.strip().startswith("<svg"), "Certificate preview missing <svg> root")
    root = ET.fromstring(svg_html)
    test_case.assertTrue(root.tag.endswith("svg"), f"Unexpected SVG root tag: {root.tag}")
    test_case.assertIn(expected_code, svg_html, "Rendered SVG certificate missing completion code")


# ---------------------------------------------------------------------------
# 100% Organic Student UI Playthrough Drivers (Weeks 1..5, Levels 1..4)
# Driven exclusively from manifest task specs via genuine Playwright DOM clicks
# ---------------------------------------------------------------------------


async def play_week1_organically(
    target: Page | Frame,
    level: int,
    *,
    deliberate_fail: bool = False,
) -> None:
    manifest = load_week_manifest(1)
    tasks = manifest["levels"][str(level)]["tasks"]
    for idx, task in enumerate(tasks):
        if deliberate_fail:
            for act in task.get("actions", []):
                if not act.get("correct"):
                    loc = target.locator(f'[data-action="{act["id"]}"]')
                    if await loc.count() > 0 and await loc.first.is_enabled():
                        await loc.first.click()
            for act in task.get("actions", []):
                if act.get("correct"):
                    await target.locator(f'[data-action="{act["id"]}"]').first.click()
                    break
        else:
            for hs in task.get("hotspots", []):
                if hs.get("required") is not False:
                    await target.locator(f'[data-inspect="{hs["id"]}"]').first.click()
                    if hs.get("checkTool"):
                        ct_loc = target.locator(f'[data-action-checktool="{hs["id"]}"]')
                        if await ct_loc.count() > 0:
                            await ct_loc.first.click()
            for fl in task.get("flags", []):
                if fl.get("correct"):
                    await target.locator(f'[data-flag-id="{fl["id"]}"]').first.click()
            for act in task.get("actions", []):
                if act.get("correct"):
                    await target.locator(f'[data-action="{act["id"]}"]').first.click()
                    break

        if idx < len(tasks) - 1:
            await target.locator("[data-btn-next-case]").first.click()


async def solve_w2_station(target: Page | Frame, task: dict[str, Any]) -> None:
    """Organically solve a single Week 2 station through genuine student UI interactions."""
    t_type = task["type"]
    if t_type == "password_lab":
        min_words = int(task.get("minWords", 4))
        min_chars = int(task.get("minChars", 20))
        picked: list[str] = []
        for wt in task.get("wordTiles", []):
            if wt.get("trap"):
                continue
            word = wt["word"]
            await target.locator(f'[data-w2-word-tile="{word}"]').first.click()
            picked.append(word)
            if len(picked) >= min_words and len("-".join(picked)) >= min_chars:
                break
        for acc in task.get("reuseAccounts", []):
            await target.locator(f'[data-w2-unique-account="{acc["id"]}"]').first.click()
        for pt in task.get("policyToggles", []):
            if bool(pt.get("initial")) != bool(pt.get("required")):
                await target.locator(f'[data-w2-policy-toggle="{pt["id"]}"]').first.click()
        await target.locator("[data-w2-verify-pw]").first.click()

    elif t_type == "mfa_defense":
        seen_cats: set[str] = set()
        chosen_factors: list[str] = []
        for fac in task.get("factors", []):
            cat = fac["category"]
            if cat not in seen_cats:
                seen_cats.add(cat)
                chosen_factors.append(fac["id"])
                if len(chosen_factors) == 2:
                    break
        for fid in chosen_factors:
            await target.locator(f'[data-w2-factor-tile="{fid}"]').first.click()
        await target.locator("[data-w2-pair-factors]").first.click()
        await target.locator(f'[data-w2-pair-code="{task["pairingCode"]}"]').first.click()

        for pr in task.get("prompts", []):
            for item in pr.get("inspectItems", []):
                await target.locator(f'[data-w2-inspect-mfa="{item["key"]}"]').first.click()
            await target.locator(f'[data-w2-mfa-action="{pr["correctAction"]}"]').first.click()

        upgrades = task.get("upgradeOptions") or []
        if upgrades:
            for upg in upgrades:
                await target.locator(f'[data-w2-passkey-toggle="{upg["id"]}"]').first.click()
            await target.locator("[data-w2-verify-mfa-upgrade]").first.click()

    elif t_type == "enterprise_hardening":
        for sw in task.get("switches", []):
            if sw.get("requiredOn"):
                await target.locator(f'[data-w2-hardening-toggle="{sw["id"]}"]').first.click()
        await target.locator("[data-w2-verify-hardening]").first.click()

    elif t_type == "pc_hygiene":
        for hz in task.get("hazards", []):
            await target.locator(f'[data-w2-pc-select="{hz["id"]}"]').first.click()
            await target.locator('[data-w2-pc-action="safe"]').first.click()

    elif t_type == "account_cleanup":
        await target.locator("[data-w2-breach-scan]").first.click()
        for sess in task.get("sessions", []):
            if sess.get("rogue"):
                await target.locator(f'[data-w2-session-toggle="{sess["id"]}"]').first.click()
        for rule in task.get("rules", []):
            if rule.get("rogue"):
                await target.locator(f'[data-w2-rule-toggle="{rule["id"]}"]').first.click()
        await target.locator("[data-w2-recovery-remove]").first.click()
        await target.locator("[data-w2-rotate-creds]").first.click()
        await target.locator("[data-w2-verify-cleanup]").first.click()

    elif t_type == "rbac_audit":
        cols = task.get("columns", [])
        for role in task.get("roles", []):
            for col in cols:
                cid = col["id"]
                if bool(role["initial"].get(cid)) != bool(role["target"].get(cid)):
                    await target.locator(f'[data-w2-rbac-cell="{role["id"]}:{cid}"]').first.click()
        await target.locator("[data-w2-verify-rbac]").first.click()

    elif t_type == "kopieid":
        req_redact = list(task.get("requiredRedact", []))
        if "bsn" in req_redact:
            await target.locator('[data-w2-idcard-host] [data-id-field="bsn"]').first.click()
        for field_key in req_redact:
            if field_key == "bsn":
                continue
            await target.locator(f'[data-w2-id-toggle="{field_key}"]').first.click()

        wm_presets = task.get("watermarkPresets")
        if wm_presets:
            safe_idx = next(
                (i for i, p in enumerate(wm_presets) if isinstance(p, dict) and p.get("safe")),
                0,
            )
            await target.locator(f'[data-w2-wm-preset="{safe_idx}"]').first.click()
            await target.locator("[data-w2-stamp-wm]").first.click()
        else:
            purpose_text = str(task.get("watermarkExample") or "Kopie Sportschool")
            date_text = str(task.get("defaultDate") or "02-12-2026")
            await target.locator("[data-w2-wm-purpose]").first.fill(purpose_text)
            await target.locator("[data-w2-wm-date]").first.fill(date_text)
            await target.locator("[data-w2-stamp-wm]").first.click()

        extra = task.get("extraCheck")
        if extra:
            ekind = extra.get("kind")
            if ekind == "id_loan":
                await target.locator('[data-w2-idloan="refuse"]').first.click()
            elif ekind == "report_route":
                for opt in extra.get("options", []):
                    if opt.get("required"):
                        await target.locator(f'[data-w2-report-chip="{opt["id"]}"]').first.click()
            elif ekind == "avg_compliance":
                for opt in extra.get("options", []):
                    if opt.get("required"):
                        await target.locator(f'[data-w2-avg-chip="{opt["id"]}"]').first.click()
        await target.locator("[data-w2-verify-kopieid]").first.click()


async def play_week2_organically(target: Page | Frame, level: int) -> None:
    manifest = load_week_manifest(2)
    tasks = manifest["levels"][str(level)]["tasks"]
    for idx, task in enumerate(tasks):
        await solve_w2_station(target, task)
        if idx < len(tasks) - 1:
            await target.locator("[data-w2-next-station]").first.click()


async def play_week3_organically(target: Page | Frame, level: int) -> None:
    manifest = load_week_manifest(3)
    tasks = manifest["levels"][str(level)]["tasks"]
    for idx, task in enumerate(tasks):
        t_type = task["type"]
        if t_type == "phone_call_lab":
            for clue in task.get("clues", []):
                await target.locator(f'[data-clue-id="{clue["id"]}"]').first.click()
            for anom in task.get("waveformAnomalies", []):
                loc = target.locator(f'[data-waveform-marker="{anom["id"]}"]')
                if await loc.count() > 0:
                    await loc.first.click()
            await target.locator('[data-call-action="hangup"]').first.click()
            trusted_contact = next(
                (c for c in task.get("savedContacts", []) if c.get("isTrusted")),
                None,
            )
            if trusted_contact:
                await target.locator(f'[data-saved-contact="{trusted_contact["number"]}"]').first.click()
            else:
                expected_num = re.sub(r"\D", "", str(task.get("expectedCallbackNumber", "")))
                for ch in expected_num:
                    await target.locator(f'[data-dial-key="{ch}"]').first.click()
            await target.locator('[data-dial-key="call"]').first.click()
            correct_opt = next(o for o in task.get("verifyOptions", []) if o.get("isCorrect"))
            await target.locator(f'[data-verify-option="{correct_opt["id"]}"]').first.click()

        elif t_type == "webshop_forensics":
            tabs = task.get("tabs", [])
            for t_idx, tab in enumerate(tabs):
                if len(tabs) > 1:
                    await target.locator(f'[data-shop-tab="{t_idx}"]').first.click()
                if tab.get("keurmerk"):
                    km_loc = target.locator("[data-keurmerk-btn]")
                    if await km_loc.count() > 0:
                        await km_loc.first.click()
                for zone in tab.get("forensicZones", []):
                    await target.locator(f'[data-forensic-zone="{zone["id"]}"]').first.click()
            for tool in task.get("checkTools", []):
                if tool.get("required") is not False:
                    await target.locator(f'[data-check-tool="{tool["id"]}"]').first.click()
            for ctrl in task.get("policyControls", []):
                if ctrl.get("shouldEnable"):
                    await target.locator(f'[data-shop-policy-toggle="{ctrl["id"]}"]').first.click()
            safe_dec = next(d for d in task.get("decisions", []) if d.get("isSafe"))
            await target.locator(f'[data-shop-decision="{safe_dec["id"]}"]').first.click()

        elif t_type == "dm_triage":
            for case in task.get("cases", []):
                for fl in case.get("flags", []):
                    await target.locator(f'[data-dm-flag="{fl["id"]}"]').first.click()
                if case.get("checkWidget"):
                    await target.locator("[data-dm-check-btn]").first.click()
                safe_act = next(a for a in case.get("actions", []) if a.get("isSafe"))
                await target.locator(f'[data-dm-action="{safe_act["id"]}"]').first.click()

        elif t_type == "address_poisoning":
            for case in task.get("cases", []):
                for seg_idx in case.get("mismatchedIndices", []):
                    await target.locator(f'[data-hex-seg="{seg_idx}"]').first.click()
                await target.locator('[data-poison-action="block_restore"]').first.click()

        elif t_type == "deepfake_cfo":
            for anom in task.get("anomalies", []):
                await target.locator(f'[data-cfo-anomaly="{anom["id"]}"]').first.click()
            if task.get("liveChallenge"):
                await target.locator("[data-cfo-challenge]").first.click()
            await target.locator('[data-cfo-action="reject_call"]').first.click()
            correct_oob = next(o for o in task.get("oobOptions", []) if o.get("isCorrect"))
            await target.locator(f'[data-oob-channel="{correct_oob["id"]}"]').first.click()
            for pt in task.get("policyToggles", []):
                if pt.get("shouldEnable"):
                    await target.locator(f'[data-policy-toggle="{pt["id"]}"]').first.click()
            await target.locator('[data-cfo-action="activate_protocol"]').first.click()

        if idx < len(tasks) - 1:
            await target.locator("[data-btn-next-station]").first.click()


async def play_week4_organically(
    target: Page | Frame,
    mouse_page: Page,
    level: int,
    *,
    one_deliberate_error: bool = False,
) -> None:
    manifest = load_week_manifest(4)
    tasks = manifest["levels"][str(level)]["tasks"]
    phase_a_tasks = [t for t in tasks if t.get("phase") == "A"]
    phase_b_tasks = [t for t in tasks if t.get("phase") == "B"]
    did_error = False

    # Phase A: Interactive floorplan / workbench controls
    for task in phase_a_tasks:
        await target.locator(f'[data-hotspot-list-btn="{task["id"]}"]').first.click()
        wb = task["workbench"]
        if wb == "wifi_panel":
            if one_deliberate_error and not did_error:
                unsafe_opt = next((o for o in task.get("options", []) if not o.get("safe")), None)
                if unsafe_opt:
                    await target.locator(f'[data-wb-action="select-wifi-{unsafe_opt["id"]}"]').first.click()
                    did_error = True
            await target.locator('[data-wb-toggle="rogue_off"]').first.click()
            safe_opt = next(o for o in task.get("options", []) if o.get("safe"))
            await target.locator(f'[data-wb-action="select-wifi-{safe_opt["id"]}"]').first.click()
            if task.get("requireVpn"):
                await target.locator('[data-wb-toggle="vpn_on"]').first.click()
            await target.locator("[data-wb-apply]").first.click()

        elif wb == "patch_panel":
            for dev in task.get("devices", []):
                await target.locator(f'[data-wb-action="patch-{dev["id"]}"]').first.click()
            if task.get("requireSmbDisable"):
                await target.locator('[data-wb-toggle="smb_off"]').first.click()
            await target.locator("[data-wb-apply]").first.click()

        elif wb == "usb_tray":
            await target.locator('[data-wb-action="quarantine"]').first.click()
            await target.locator('[data-wb-action="hand-in"]').first.click()

        elif wb == "screen_privacy_panel":
            await target.locator('[data-wb-toggle="screen_lock"]').first.click()
            if task.get("requireNoSavePassword"):
                await target.locator('[data-wb-toggle="no_save_pw"]').first.click()
            if task.get("requireCleanDesk"):
                await target.locator('[data-wb-toggle="clean_desk"]').first.click()
            await target.locator('[data-wb-slider="privacy"]').first.fill("100")
            await target.locator("[data-wb-apply]").first.click()

        elif wb == "byod_policy_panel":
            for tg_name in ("work_profile", "auto_updates", "remote_wipe", "private_cloud_sync"):
                await target.locator(f'[data-wb-toggle="{tg_name}"]').first.click()
            await target.locator("[data-wb-apply]").first.click()

        elif wb == "backup_321_panel":
            for tg_name in ("three_copies", "two_media", "one_offline"):
                await target.locator(f'[data-wb-toggle="{tg_name}"]').first.click()
            if task.get("requireFirmwarePatch"):
                await target.locator('[data-wb-toggle="firmware_patch"]').first.click()
            await target.locator("[data-wb-apply]").first.click()

    await target.locator("[data-btn-start-phase-b]").first.click()

    # Phase B: Real <canvas> coordinate click containment + crisis desk actions
    contain_task = next(t for t in phase_b_tasks if t.get("kind") == "containment")
    canvas_loc = target.locator('canvas[data-w4-network-canvas="true"]').first
    await canvas_loc.scroll_into_view_if_needed()
    box = await canvas_loc.bounding_box()
    assert box is not None and box["width"] > 0 and box["height"] > 0

    async def _click_logical(lx: float, ly: float) -> None:
        px = box["x"] + (lx / 720.0) * box["width"]
        py = box["y"] + (ly / 400.0) * box["height"]
        await mouse_page.mouse.click(px, py)

    nodes_by_id = {n["id"]: n for n in contain_task["nodes"]}
    for node in contain_task["nodes"]:
        if node.get("status") == "infected":
            await _click_logical(float(node["x"]), float(node["y"]))

    if contain_task.get("requireVlanTrunkCut"):
        trunk = next(lk for lk in contain_task["links"] if lk.get("isVlanTrunk"))
        n_from = nodes_by_id[trunk["from"]]
        n_to = nodes_by_id[trunk["to"]]
        await _click_logical(
            (float(n_from["x"]) + float(n_to["x"])) / 2.0,
            (float(n_from["y"]) + float(n_to["y"])) / 2.0,
        )

    await target.locator('[data-w4-containment-status][data-contained="true"]').wait_for(
        state="visible", timeout=5000
    )

    for task in phase_b_tasks:
        kind = task.get("kind")
        tid = task["id"]
        if kind == "containment":
            continue
        elif kind == "evidence_screenshot":
            await target.locator(f'[data-crisis-action="take-screenshot"][data-task-id="{tid}"]').first.click()
        elif kind == "refuse_ransom":
            await target.locator(f'[data-crisis-action="refuse-ransom"][data-task-id="{tid}"]').first.click()
        elif kind == "out_of_band_comms":
            await target.locator('[data-crisis-toggle="signal_channel"]').first.click()
            if task.get("includeCoachingToggle"):
                await target.locator('[data-crisis-toggle="non_shaming_coach"]').first.click()
            await target.locator(f'[data-crisis-action="send-oob"][data-task-id="{tid}"]').first.click()
        elif kind == "no_more_ransom":
            await target.locator(f'[data-crisis-action="check-nmr"][data-task-id="{tid}"]').first.click()
        elif kind == "avg_ap_72h":
            await target.locator('[data-crisis-toggle="ap_personal_data"]').first.click()
            await target.locator('[data-crisis-toggle="ap_clock_72h"]').first.click()
            await target.locator(f'[data-crisis-action="submit-ap"][data-task-id="{tid}"]').first.click()
        elif kind == "offline_backup_restore":
            if task.get("includeNoMoreRansomCheck"):
                await target.locator('[data-crisis-toggle="nmr_checked"]').first.click()
            await target.locator('[data-crisis-toggle="seal_verified"]').first.click()
            await target.locator(f'[data-crisis-action="restore-backup"][data-task-id="{tid}"]').first.click()


async def play_week5_organically(target: Page | Frame, level: int) -> None:
    manifest = load_week_manifest(5)
    tasks = manifest["levels"][str(level)]["tasks"]
    for idx, task in enumerate(tasks):
        t_type = task["type"]
        if t_type == "sequencer":
            for chunk in task.get("chunks", []):
                for step_id in chunk["expectedIds"]:
                    await target.locator(f'[data-w5-bank-step="{step_id}"]').first.click()
                await target.locator("[data-w5-seq-check]").first.click()

        elif t_type == "router":
            tickets = task.get("tickets", [])
            for tk_idx, tk in enumerate(tickets):
                for ag_id in tk.get("requiredAgencies", []):
                    await target.locator(f'[data-w5-agency="{ag_id}"]').first.click()
                for act in tk.get("actions", []):
                    if act.get("correct"):
                        await target.locator(f'[data-w5-ticket-action="{act["id"]}"]').first.click()
                await target.locator("[data-w5-route-submit]").first.click()
                if tk_idx < len(tickets) - 1:
                    await target.locator("[data-w5-next-ticket]").first.click()

        elif t_type == "redaction":
            for fld in task.get("fields", []):
                if fld.get("mustRedact"):
                    await target.locator(f'[data-w5-redact-field="{fld["id"]}"]').first.click()
            if task.get("watermarkRequired"):
                await target.locator("[data-w5-watermark]").first.click()
            await target.locator("[data-w5-redact-check]").first.click()

        elif t_type == "invoice":
            for fld in task.get("invoice", {}).get("fields", []):
                if fld.get("tampered"):
                    await target.locator(f'[data-w5-invoice-field="{fld["id"]}"]').first.click()
            await target.locator("[data-w5-invoice-check]").first.click()
            for v_act in task.get("verifyActions", []):
                if v_act.get("correct"):
                    await target.locator(f'[data-w5-verify-action="{v_act["id"]}"]').first.click()
                    break

        elif t_type == "bpv-escalation":
            for opt in task["colleagueCase"]["options"]:
                if opt.get("correct"):
                    await target.locator(f'[data-w5-bpv-colleague="{opt["id"]}"]').first.click()
            await target.locator("[data-w5-bpv-check-colleague]").first.click()
            for act in task["cleanupPanel"]["actions"]:
                if act.get("correct"):
                    await target.locator(f'[data-w5-bpv-cleanup="{act["id"]}"]').first.click()
            await target.locator("[data-w5-bpv-check-cleanup]").first.click()

        elif t_type == "coaching":
            cases = task.get("cases", [])
            for c_idx, cs in enumerate(cases):
                for opt in cs.get("options", []):
                    if opt.get("correct"):
                        await target.locator(f'[data-w5-coach-opt="{opt["id"]}"]').first.click()
                await target.locator("[data-w5-coach-check]").first.click()
                if c_idx < len(cases) - 1:
                    await target.locator("[data-w5-next-coach]").first.click()

        elif t_type == "ap-triage":
            dossiers = task.get("dossiers", [])
            for d_idx, dos in enumerate(dossiers):
                for t_key, should_on in dos.get("expectedToggles", {}).items():
                    if should_on:
                        await target.locator(f'[data-w5-ap-toggle="{t_key}"]').first.click()
                for dec in dos.get("decisions", []):
                    if dec.get("correct"):
                        await target.locator(f'[data-w5-ap-decision="{dec["id"]}"]').first.click()
                        break
                for ch in dos.get("chainActions", []):
                    if ch.get("correct"):
                        await target.locator(f'[data-w5-ap-chain="{ch["id"]}"]').first.click()
                        break
                await target.locator("[data-w5-ap-check]").first.click()
                if d_idx < len(dossiers) - 1:
                    await target.locator("[data-w5-next-ap]").first.click()

        if idx < len(tasks) - 1:
            await target.locator("[data-w5-next-station]").first.click()


async def play_game_organically(
    target: Page | Frame,
    mouse_page: Page,
    level: int,
    week: int,
    *,
    deliberate_fail: bool = False,
    one_deliberate_error: bool = False,
) -> None:
    if week == 1:
        await play_week1_organically(target, level, deliberate_fail=deliberate_fail)
    elif week == 2:
        await play_week2_organically(target, level)
    elif week == 3:
        await play_week3_organically(target, level)
    elif week == 4:
        await play_week4_organically(target, mouse_page, level, one_deliberate_error=one_deliberate_error)
    elif week == 5:
        await play_week5_organically(target, level)
    else:
        raise ValueError(f"Unsupported week: {week}")


async def generate_and_verify_organic_certificate(
    test_case: unittest.TestCase,
    target: Page | Frame,
    level: int,
    week: int,
    student_name: str,
    student_class: str = "",
) -> tuple[int, str]:
    """Verify organic certificate panel unlocked, submit real form, check FNV-1a + SVG."""
    cert_panel = target.locator('[data-certificate-panel][data-passed="true"]')
    await cert_panel.wait_for(state="visible", timeout=5000)

    final_score = await parse_hud_score(target)
    test_case.assertGreaterEqual(final_score, 80, f"N{level}-W{week}: organic score <80% ({final_score})")

    await target.locator("[data-student-name-input]").first.fill(student_name)
    class_loc = target.locator("[data-student-class-input]")
    if student_class and await class_loc.count() > 0:
        await class_loc.first.fill(student_class)
    await target.locator("[data-generate-cert-btn]").first.click()

    await target.locator("[data-cert-result]").first.wait_for(state="visible", timeout=5000)
    emitted_code = (await target.locator("[data-verify-code-output]").first.text_content() or "").strip()
    expected_code = py_verify_code(level, week, final_score, student_name)
    test_case.assertEqual(
        emitted_code,
        expected_code,
        f"N{level}-W{week}: FNV-1a mismatch (emitted={emitted_code!r} vs py={expected_code!r})",
    )
    await assert_xml_valid_cert_svg(test_case, target, emitted_code)
    return final_score, emitted_code


# ===========================================================================
# CLASS 1: All 20 Games Organic Playthroughs + Bugs 1..5 + Edge State Machine
# ===========================================================================


class TestM7Tier5All20GamesOrganicPlaythroughAndStateMachine(unittest.TestCase):
    """Organic 0%->100% UI playthroughs of ALL 20 games + state-machine regressions."""

    _server: _LoopbackHTTPServer
    _thread: threading.Thread
    _base_url: str
    _loop: asyncio.AbstractEventLoop
    _pw: Any
    _browser: Any
    _ctx: Any
    _page: Page
    _cerr: list[str]
    _perr: list[str]
    _blocked: list[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls._server, cls._thread, cls._base_url = start_loopback_server(REPO_ROOT)
        cls._loop = asyncio.new_event_loop()
        cls._pw = None
        cls._browser = None
        cls._ctx = None

        async def _boot() -> None:
            cls._pw = await async_playwright().start()
            cls._browser = await cls._pw.chromium.launch(
                headless=True,
                args=["--disable-dev-shm-usage", "--disable-gpu"],
            )
            cls._ctx, cls._page, cls._cerr, cls._perr, cls._blocked = await create_guarded_context(
                cls._browser, viewport=(1366, 768), install_spy=True
            )

        try:
            cls._loop.run_until_complete(_boot())
        except Exception:
            cls._loop.run_until_complete(cls._async_teardown())
            cls._loop.close()
            stop_loopback_server(cls._server, cls._thread)
            raise

    @classmethod
    async def _async_teardown(cls) -> None:
        try:
            if cls._ctx is not None:
                await cls._ctx.close()
        finally:
            try:
                if cls._browser is not None:
                    await cls._browser.close()
            finally:
                if cls._pw is not None:
                    await cls._pw.stop()

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            cls._loop.run_until_complete(cls._async_teardown())
        finally:
            try:
                cls._loop.close()
            finally:
                stop_loopback_server(cls._server, cls._thread)

    async def _open_clean_game(self, rel_path: str) -> tuple[Page, list[str], list[str], list[str]]:
        page = self._page
        if page.url.startswith(self._base_url):
            await page.evaluate("() => { try { window.localStorage.clear(); } catch (e) {} }")
        self._cerr.clear()
        self._perr.clear()
        self._blocked.clear()
        await goto_guarded(page, f"{self._base_url}/{rel_path}", self._cerr, self._perr)
        return page, self._cerr, self._perr, self._blocked

    async def _verify_single_organic_game_isolated(
        self,
        level: int,
        week: int,
        student_name: str,
        student_class: str,
    ) -> None:
        """Play one game 0%->100% in an isolated context of the single shared Chromium browser."""
        rel_path = GAME_FILES[(level, week)]
        manifest = load_week_manifest(week)
        total_tasks = len(manifest["levels"][str(level)]["tasks"])

        # W3/W4/W5 run active rAF canvas animations -> keep full motion; W1/W2 have no organic rAF loop
        rm_mode = "reduce" if week in (1, 2) else "no-preference"
        ctx, page, cerr, perr, blocked = await create_guarded_context(
            self._browser, viewport=(1366, 768), install_spy=True, reduced_motion=rm_mode
        )
        try:
            await goto_guarded(page, f"{self._base_url}/{rel_path}", cerr, perr)
            self.assertEqual(await parse_hud_score(page), 0, f"{rel_path}: initial score must be 0%")
            self.assertEqual(await parse_hud_errors(page), 0, f"{rel_path}: initial errors must be 0")
            self.assertEqual(
                (await page.locator("[data-hud-progress]").text_content() or "").strip(),
                f"0 / {total_tasks}",
                f"{rel_path}: initial progress mismatch",
            )
            self.assertFalse(
                await page.locator("[data-certificate-panel]").is_visible(),
                f"{rel_path}: certificate panel must be hidden at start",
            )

            # Organic student UI playthrough from 0% to >=80%
            await play_game_organically(page, page, level, week)

            self.assertEqual(await parse_hud_errors(page), 0, f"{rel_path}: clean organic run had unexpected errors")
            self.assertEqual(
                (await page.locator("[data-hud-progress]").text_content() or "").strip(),
                f"{total_tasks} / {total_tasks}",
                f"{rel_path}: final progress mismatch",
            )

            final_score, code = await generate_and_verify_organic_certificate(
                self, page, level, week, student_name, student_class
            )
            self.assertEqual(final_score, 100, f"{rel_path}: clean organic playthrough expected 100%")

            # Verify SafeStorage persistence under canonical key rocva_cyber_v1
            stored = await page.evaluate(
                """(gid) => {
                    const raw = window.localStorage.getItem('rocva_cyber_v1');
                    return { raw, prog: window.ROCvACyber.SafeStorage.loadProgress(), rec: window.ROCvACyber.SafeStorage.loadProgress().games[gid] };
                }""",
                f"n{level}-w{week}",
            )
            self.assertIsNotNone(stored["raw"], f"{rel_path}: rocva_cyber_v1 not written")
            rec = stored["rec"]
            self.assertIsNotNone(rec, f"{rel_path}: missing games[n{level}-w{week}] record")
            self.assertTrue(rec["passed"])
            self.assertEqual(rec["score"], final_score)
            self.assertEqual(rec["bestScore"], final_score)
            self.assertEqual(rec["code"], code)
            self.assertEqual(rec["studentName"], student_name.strip())

            # Full Opnieuw reset + read-only timer/rAF leak check
            await page.locator("[data-btn-reset]").first.click()
            self.assertEqual(await parse_hud_score(page), 0, f"{rel_path}: score not reset to 0%")
            self.assertEqual(await parse_hud_errors(page), 0, f"{rel_path}: errors not reset to 0")
            self.assertEqual(
                (await page.locator("[data-hud-progress]").text_content() or "").strip(),
                f"0 / {total_tasks}",
                f"{rel_path}: progress not reset to 0 / {total_tasks}",
            )
            self.assertFalse(
                await page.locator("[data-certificate-panel]").is_visible(),
                f"{rel_path}: certificate panel still visible after Opnieuw",
            )

            if week == 5:
                # Week 5 telemetry canvas runs a finite 620ms ease-out score tween on reset
                await page.wait_for_timeout(720)
            await page.evaluate("() => window.__t5Spy.resetCounters()")
            await page.wait_for_timeout(250)
            snap = await page.evaluate("() => window.__t5Spy.snapshot()")
            self.assertEqual(snap["pendingTimers"], 0, f"{rel_path}: leaked timers after Opnieuw: {snap}")
            self.assertEqual(snap["pendingIntervals"], 0, f"{rel_path}: leaked intervals after Opnieuw: {snap}")
            if week == 3:
                # Week 3 Station 1 runs a single live audio-waveform rAF loop on reset
                self.assertLessEqual(
                    snap["pendingRaf"],
                    1,
                    f"{rel_path}: leaked duplicate rAF loop after Opnieuw: {snap}",
                )
            else:
                self.assertEqual(snap["pendingRaf"], 0, f"{rel_path}: leaked pending rAF after Opnieuw: {snap}")
                self.assertEqual(snap["rafCallbacks"], 0, f"{rel_path}: leaked rAF callbacks after Opnieuw: {snap}")

            self.assertEqual(cerr, [], f"{rel_path}: console errors: {cerr}")
            self.assertEqual(perr, [], f"{rel_path}: page errors: {perr}")
            self.assertEqual(blocked, [], f"{rel_path}: blocked external requests: {blocked}")
        finally:
            await ctx.close()

    def _run_week_4_levels(self, week: int, names: dict[int, tuple[str, str]]) -> None:
        """Run all 4 levels of a week organically using 2 isolated tabs in 1 shared Chromium."""
        async def _go() -> None:
            for pair in ((1, 2), (3, 4)):
                await asyncio.gather(
                    *(
                        self._verify_single_organic_game_isolated(lv, week, names[lv][0], names[lv][1])
                        for lv in pair
                    )
                )

        self._loop.run_until_complete(_go())

    def test_01_week1_all_4_levels_organic_playthrough(self) -> None:
        self._run_week_4_levels(
            1,
            {
                1: ("Sanne de Vries", "ENT-1A"),
                2: ("Bram Bakker", "MBO2-A"),
                3: ("Lina Öztürk", "MBO3-BPV"),
                4: ("Jöhan Østergaard", "MBO4-ICT"),
            },
        )

    def test_02_week2_all_4_levels_organic_playthrough(self) -> None:
        self._run_week_4_levels(
            2,
            {
                1: ("  Youssef   El-Mansouri ", "ENT-1B"),
                2: ("Esmée Visser", "MBO2-B"),
                3: ("Milan de Jong", "MBO3-A"),
                4: ("Amira El-Amrani", "MBO4-SEC"),
            },
        )

    def test_03_week3_all_4_levels_organic_playthrough(self) -> None:
        self._run_week_4_levels(
            3,
            {
                1: ("Noa van 't Hof", "ENT-1A"),
                2: ("Jayden Koster", "MBO2-C"),
                3: ("Chloë Vermeer", "MBO3-B"),
                4: ("Thijs Smit", "MBO4-FIN"),
            },
        )

    def test_04_week4_all_4_levels_organic_playthrough(self) -> None:
        self._run_week_4_levels(
            4,
            {
                1: ("Daan Mulder", "ENT-1A"),
                2: ("Zeynep Yılmaz", "MBO2-A"),
                3: ("Rami Al-Hassan", "MBO3-IT"),
                4: ("Sofie Vermeulen", "MBO4-SOC"),
            },
        )

    def test_05_week5_all_4_levels_organic_playthrough(self) -> None:
        self._run_week_4_levels(
            5,
            {
                1: ("Fatima Benali", "ENT-1C"),
                2: ("Timo Hendriks", "MBO2-A"),
                3: ("Lotte van Dijk", "MBO3-BPV"),
                4: ("Anouk Peeters", "MBO4-ICT"),
            },
        )

    def test_06_w1_next_case_double_click_no_case2_bleed(self) -> None:
        """Regression for Bug 1: double-clicking [data-btn-next-case] must never bleed into Case 2."""
        manifest = load_week_manifest(1)

        async def _run() -> None:
            for lv in range(1, 5):
                rel_path = GAME_FILES[(lv, 1)]
                case0 = manifest["levels"][str(lv)]["tasks"][0]
                with self.subTest(game=rel_path):
                    page, cerr, perr, blocked = await self._open_clean_game(rel_path)
                    for hs in case0.get("hotspots", []):
                        if hs.get("required") is not False:
                            await page.locator(f'[data-inspect="{hs["id"]}"]').first.click()
                            if hs.get("checkTool"):
                                ct = page.locator(f'[data-action-checktool="{hs["id"]}"]')
                                if await ct.count() > 0:
                                    await ct.first.click()
                    for fl in case0.get("flags", []):
                        if fl.get("correct"):
                            await page.locator(f'[data-flag-id="{fl["id"]}"]').first.click()
                    correct_act = next(a for a in case0["actions"] if a.get("correct"))
                    await page.locator(f'[data-action="{correct_act["id"]}"]').first.click()

                    self.assertEqual(await parse_hud_errors(page), 0)
                    await page.locator("[data-btn-next-case]").first.dblclick()

                    self.assertEqual(
                        await parse_hud_errors(page),
                        0,
                        f"{rel_path}: dblclick on [data-btn-next-case] bled a phantom error into Case 2",
                    )
                    self.assertEqual(
                        await page.locator("[data-action]:disabled").count(),
                        0,
                        f"{rel_path}: Case 2 action was disabled by double-click bleed",
                    )
                    self.assertEqual(
                        await page.locator('[data-flag-id][aria-pressed="true"]').count(),
                        0,
                        f"{rel_path}: Case 2 flag was toggled by double-click bleed",
                    )
                    fb_kind = await page.locator("[data-feedback-banner]").get_attribute("data-feedback-kind")
                    self.assertEqual(fb_kind, "info", f"{rel_path}: Case 2 info banner overwritten by {fb_kind!r}")
                    self.assertEqual(
                        await page.locator('[data-step-current="true"]').get_attribute("data-case-index"),
                        "1",
                    )
                    self.assertEqual(cerr + perr + blocked, [])

        self._loop.run_until_complete(_run())

    def test_07_w2_post_completion_cert_preserved_and_errors_frozen(self) -> None:
        """Regression for Bug 2: post-completion verify clicks must preserve cert/code & freeze errors."""
        rel_path = GAME_FILES[(2, 2)]

        async def _run() -> None:
            page, cerr, perr, blocked = await self._open_clean_game(rel_path)
            await play_week2_organically(page, 2)
            score, code = await generate_and_verify_organic_certificate(self, page, 2, 2, "Sanne de Vries", "MBO2-A")
            self.assertEqual(score, 100)
            self.assertEqual(await parse_hud_errors(page), 0)

            await page.locator("[data-w2-verify-kopieid]").first.click()
            self.assertTrue(
                await page.locator("[data-cert-result]").is_visible(),
                "W2 Bug 2 regression: [data-cert-result] wiped after re-clicking KopieID verify",
            )
            self.assertEqual(
                (await page.locator("[data-verify-code-output]").text_content() or "").strip(),
                code,
                "W2 Bug 2 regression: verification code cleared after re-clicking KopieID verify",
            )

            for _ in range(3):
                await page.locator("[data-w2-prev-station]").first.click()
            await page.locator("[data-w2-verify-pw]").first.click()
            self.assertTrue(await page.locator("[data-cert-result]").is_visible())
            self.assertEqual((await page.locator("[data-verify-code-output]").text_content() or "").strip(), code)

            await page.locator("[data-w2-pw-clear]").first.click()
            await page.locator("[data-w2-verify-pw]").first.click()
            self.assertEqual(
                await parse_hud_errors(page),
                0,
                "W2 Bug 2 regression: post-completion interaction inflated HUD Fouten counter",
            )
            self.assertEqual(await parse_hud_score(page), 100)
            self.assertTrue(await page.locator("[data-cert-result]").is_visible())
            self.assertEqual((await page.locator("[data-verify-code-output]").text_content() or "").strip(), code)
            self.assertEqual(cerr + perr + blocked, [])

        self._loop.run_until_complete(_run())

    def test_08_w2_mfa_and_pc_hygiene_double_click_no_bleed(self) -> None:
        """Regression for Bug 3: double-clicks in mfa_defense and pc_hygiene must never bleed."""
        manifest = load_week_manifest(2)

        async def _run() -> None:
            for lv, dbl_prompt_idx in ((2, 1), (3, 0)):
                rel_path = GAME_FILES[(lv, 2)]
                lv_tasks = manifest["levels"][str(lv)]["tasks"]
                mfa_task = lv_tasks[1]
                with self.subTest(mode="mfa_defense", game=rel_path, prompt=dbl_prompt_idx):
                    page, cerr, perr, blocked = await self._open_clean_game(rel_path)
                    await solve_w2_station(page, lv_tasks[0])
                    await page.locator("[data-w2-next-station]").first.click()

                    seen_cats: set[str] = set()
                    for fac in mfa_task["factors"]:
                        if fac["category"] not in seen_cats:
                            seen_cats.add(fac["category"])
                            await page.locator(f'[data-w2-factor-tile="{fac["id"]}"]').first.click()
                            if len(seen_cats) == 2:
                                break
                    await page.locator("[data-w2-pair-factors]").first.click()
                    await page.locator(f'[data-w2-pair-code="{mfa_task["pairingCode"]}"]').first.click()

                    for p_idx, pr in enumerate(mfa_task["prompts"]):
                        first_item = pr["inspectItems"][0]
                        await page.locator(f'[data-w2-inspect-mfa="{first_item["key"]}"]').first.click()
                        act_loc = page.locator(f'[data-w2-mfa-action="{pr["correctAction"]}"]').first
                        if p_idx == dbl_prompt_idx:
                            await act_loc.dblclick()
                            self.assertEqual(
                                await parse_hud_errors(page),
                                0,
                                f"{rel_path}: mfa_defense dblclick on prompt {p_idx} caused phantom error",
                            )
                            self.assertEqual(
                                await page.locator("[data-feedback-banner]").get_attribute("data-feedback-kind"),
                                "success",
                                f"{rel_path}: mfa_defense success feedback overwritten on prompt {p_idx}",
                            )
                            break
                        else:
                            await act_loc.click()
                    self.assertEqual(cerr + perr + blocked, [])

            for lv in (1, 2):
                rel_path = GAME_FILES[(lv, 2)]
                lv_tasks = manifest["levels"][str(lv)]["tasks"]
                with self.subTest(mode="pc_hygiene", game=rel_path):
                    page, cerr, perr, blocked = await self._open_clean_game(rel_path)
                    await solve_w2_station(page, lv_tasks[0])
                    await page.locator("[data-w2-next-station]").first.click()
                    await solve_w2_station(page, lv_tasks[1])
                    await page.locator("[data-w2-next-station]").first.click()
                    self.assertEqual(await page.locator('[data-w2-pc-select][data-fixed="true"]').count(), 0)

                    await page.locator('[data-w2-pc-action="safe"]').first.dblclick()
                    fixed_after = await page.locator('[data-w2-pc-select][data-fixed="true"]').count()
                    self.assertEqual(
                        fixed_after,
                        1,
                        f"{rel_path}: pc_hygiene dblclick silently skipped/solved Hazard 2 (fixed={fixed_after})",
                    )
                    self.assertEqual(await parse_hud_errors(page), 0)
                    self.assertEqual(cerr + perr + blocked, [])

        self._loop.run_until_complete(_run())

    def test_09_w3_address_poisoning_and_dm_triage_double_click_no_bleed(self) -> None:
        """Regression for Bug 4: double-clicks in address_poisoning (N3/N4) & dm_triage (N2-N4)."""
        manifest = load_week_manifest(3)

        async def _run() -> None:
            for lv in (3, 4):
                rel_path = GAME_FILES[(lv, 3)]
                poison_task = manifest["levels"][str(lv)]["tasks"][1]
                case0 = poison_task["cases"][0]
                with self.subTest(mode="address_poisoning", game=rel_path):
                    page, cerr, perr, blocked = await self._open_clean_game(rel_path)
                    await page.locator('[data-station-tab="1"]').first.click()
                    for seg_idx in case0["mismatchedIndices"]:
                        await page.locator(f'[data-hex-seg="{seg_idx}"]').first.click()
                    self.assertEqual(await parse_hud_errors(page), 0)

                    await page.locator('[data-poison-action="block_restore"]').first.dblclick()
                    self.assertEqual(
                        await parse_hud_errors(page),
                        0,
                        f"{rel_path}: address_poisoning dblclick bled a phantom error into Case 2",
                    )
                    self.assertEqual(
                        await page.locator("[data-feedback-banner]").get_attribute("data-feedback-kind"),
                        "success",
                        f"{rel_path}: address_poisoning success feedback overwritten by Case 2 warning",
                    )
                    self.assertEqual(
                        await page.locator('[data-poison-tab][aria-selected="true"]').get_attribute("data-poison-tab"),
                        "1",
                    )
                    self.assertEqual(cerr + perr + blocked, [])

            for lv in (2, 3, 4):
                rel_path = GAME_FILES[(lv, 3)]
                dm_task = manifest["levels"][str(lv)]["tasks"][2]
                case0 = dm_task["cases"][0]
                with self.subTest(mode="dm_triage", game=rel_path):
                    page, cerr, perr, blocked = await self._open_clean_game(rel_path)
                    await page.locator('[data-station-tab="2"]').first.click()
                    for fl in case0["flags"]:
                        await page.locator(f'[data-dm-flag="{fl["id"]}"]').first.click()
                    if case0.get("checkWidget"):
                        await page.locator("[data-dm-check-btn]").first.click()
                    safe_act = next(a for a in case0["actions"] if a.get("isSafe"))
                    await page.locator(f'[data-dm-action="{safe_act["id"]}"]').first.dblclick()

                    self.assertEqual(
                        await parse_hud_errors(page),
                        0,
                        f"{rel_path}: dm_triage dblclick caused phantom error",
                    )
                    self.assertEqual(
                        await page.locator("[data-feedback-banner]").get_attribute("data-feedback-kind"),
                        "success",
                    )
                    self.assertEqual(cerr + perr + blocked, [])

        self._loop.run_until_complete(_run())

    def test_10_w4_out_of_order_byod_double_click_no_privacy_slider_nudge(self) -> None:
        """Regression for Bug 5: 1366x768 out-of-order n4-byod-policy dblclick must not nudge slider."""
        rel_path = GAME_FILES[(4, 4)]

        async def _run() -> None:
            page, cerr, perr, blocked = await self._open_clean_game(rel_path)
            await page.locator('[data-hotspot-list-btn="n4-byod-policy"]').first.click()
            for tg in ("work_profile", "auto_updates", "remote_wipe", "private_cloud_sync"):
                await page.locator(f'[data-wb-toggle="{tg}"]').first.click()

            await page.locator("[data-wb-apply]").first.dblclick()

            slider = page.locator('[data-wb-slider="privacy"]').first
            await slider.wait_for(state="visible", timeout=5000)
            self.assertEqual(
                await slider.input_value(),
                "0",
                "W4 Bug 5 regression: Click 2 mousedown nudged [data-wb-slider='privacy'] away from 0%",
            )
            self.assertEqual(
                (await page.locator(".w4-slider-head span").first.text_content() or "").strip(),
                "0%",
            )
            self.assertEqual(await parse_hud_errors(page), 0)

            sbox = await slider.bounding_box()
            assert sbox is not None
            await page.mouse.click(sbox["x"] + sbox["width"] * 0.85, sbox["y"] + sbox["height"] / 2.0)
            self.assertGreater(
                int(await slider.input_value()),
                0,
                "W4 Bug 5 guard must NOT block intentional single-click slider interaction",
            )
            self.assertEqual(cerr + perr + blocked, [])

        self._loop.run_until_complete(_run())

    def test_11_boundary_canvas_mid_animation_reset_organic_fail_gate_and_blank_name(self) -> None:
        """Verify boundary <canvas> clicks (W2-W5), mid-propagation reset, <80% fail gate & blank cert name."""
        canvas_targets = (
            (2, 2, "canvas[data-w2-crack-canvas]", False),
            (3, 3, "canvas[data-waveform-canvas]", False),
            (4, 4, 'canvas[data-w4-network-canvas="true"]', True),
            (5, 4, "canvas[data-w5-telemetry-canvas]", False),
        )

        async def _run() -> None:
            for week, lv, sel, open_phase_b in canvas_targets:
                rel_path = GAME_FILES[(lv, week)]
                with self.subTest(boundary_canvas=rel_path):
                    page, cerr, perr, blocked = await self._open_clean_game(rel_path)
                    if open_phase_b:
                        await page.locator('[data-phase-tab="B"]').first.click()
                    canvas_loc = page.locator(sel).first
                    await canvas_loc.wait_for(state="visible", timeout=5000)
                    await canvas_loc.scroll_into_view_if_needed()
                    box = await canvas_loc.bounding_box()
                    assert box is not None and box["width"] > 0 and box["height"] > 0
                    for rx, ry in (
                        (0.5, 0.5),
                        (box["width"] - 0.5, 0.5),
                        (0.5, box["height"] - 0.5),
                        (box["width"] - 0.5, box["height"] - 0.5),
                    ):
                        await page.mouse.click(box["x"] + rx, box["y"] + ry)

                    if open_phase_b:
                        await page.wait_for_timeout(120)
                        await page.locator("[data-btn-reset]").first.click()
                        await page.evaluate("() => window.__t5Spy.resetCounters()")
                        await page.wait_for_timeout(300)
                        snap = await page.evaluate("() => window.__t5Spy.snapshot()")
                        self.assertEqual(snap["pendingRaf"], 0, f"W4 mid-propagation reset leaked rAF: {snap}")
                        self.assertEqual(snap["rafCallbacks"], 0, f"W4 mid-propagation reset fired rAF: {snap}")
                        self.assertEqual(snap["pendingTimers"], 0, f"W4 mid-propagation reset leaked timers: {snap}")

                    self.assertEqual(cerr + perr + blocked, [], f"{rel_path}: errors during boundary canvas clicks")

            # Organic <80% fail gate + [data-btn-retry] + blank student name rejection on organic pass
            page, cerr, perr, blocked = await self._open_clean_game(GAME_FILES[(1, 1)])
            await play_week1_organically(page, 1, deliberate_fail=True)

            fail_score = await parse_hud_score(page)
            self.assertLess(fail_score, 80, f"Expected organic fail <80%, got {fail_score}%")
            cert_panel = page.locator("[data-certificate-panel]")
            await cert_panel.wait_for(state="visible", timeout=5000)
            self.assertEqual(await cert_panel.get_attribute("data-passed"), "false")
            self.assertEqual(await page.locator("[data-student-name-input]").count(), 0)
            self.assertEqual(await page.locator("[data-verify-code-output]").count(), 0)
            retry_btn = page.locator("[data-btn-retry]").first
            self.assertTrue(await retry_btn.is_visible())

            await retry_btn.click()
            self.assertEqual(await parse_hud_score(page), 0)
            self.assertFalse(await cert_panel.is_visible())

            await play_week1_organically(page, 1, deliberate_fail=False)
            await page.locator('[data-certificate-panel][data-passed="true"]').wait_for(state="visible", timeout=5000)
            await page.locator("[data-student-name-input]").first.fill("     ")
            await page.locator("[data-generate-cert-btn]").first.click()
            self.assertTrue(
                await page.locator("[data-cert-form-error]").is_visible(),
                "Whitespace student name must trigger [data-cert-form-error]",
            )
            self.assertFalse(
                await page.locator("[data-cert-result]").is_visible(),
                "Whitespace student name must NOT reveal [data-cert-result]",
            )
            self.assertEqual(cerr + perr + blocked, [])

        self._loop.run_until_complete(_run())


# ===========================================================================
# CLASS 2: Portal/Docent Integration, Storage Hardening & 5-Archive IMSCC
# ===========================================================================


class TestM7Tier5IntegrationDocentAndCanvasImscc(unittest.TestCase):
    """Cross-module integration: Portal <-> 20 Games <-> SafeStorage <-> Docent <-> 5 .imscc."""

    _server: _LoopbackHTTPServer
    _thread: threading.Thread
    _base_url: str
    _loop: asyncio.AbstractEventLoop
    _pw: Any
    _browser: Any
    _earned_organic_codes: list[tuple[int, int, str, int, str]]

    @classmethod
    def setUpClass(cls) -> None:
        cls._server, cls._thread, cls._base_url = start_loopback_server(REPO_ROOT)
        cls._loop = asyncio.new_event_loop()
        cls._pw = None
        cls._browser = None
        cls._earned_organic_codes = []

        async def _boot() -> None:
            cls._pw = await async_playwright().start()
            cls._browser = await cls._pw.chromium.launch(
                headless=True,
                args=["--disable-dev-shm-usage", "--disable-gpu"],
            )

        try:
            cls._loop.run_until_complete(_boot())
        except Exception:
            cls._loop.run_until_complete(cls._async_teardown())
            cls._loop.close()
            stop_loopback_server(cls._server, cls._thread)
            raise

    @classmethod
    async def _async_teardown(cls) -> None:
        try:
            if cls._browser is not None:
                await cls._browser.close()
        finally:
            if cls._pw is not None:
                await cls._pw.stop()

    @classmethod
    def tearDownClass(cls) -> None:
        try:
            cls._loop.run_until_complete(cls._async_teardown())
        finally:
            try:
                cls._loop.close()
            finally:
                stop_loopback_server(cls._server, cls._thread)

    def test_01_portal_organic_multiweek_multilevel_rollup_reload_live_sync_and_downgrade_guard(self) -> None:
        """Organic multi-week + multi-level playthroughs -> Portal rollup, reload, live sync & downgrade guard."""

        async def _run() -> None:
            ctx, page, cerr, perr, blocked = await create_guarded_context(
                self._browser, reduced_motion="reduce"
            )
            try:
                await goto_guarded(page, f"{self._base_url}/index.html", cerr, perr)
                await page.locator('[data-level-select="2"]').click()
                self.assertEqual(
                    (await page.locator("[data-portal-progress-summary]").text_content() or "").strip(),
                    "0 van 5 weken gehaald (Niveau 2 · 0%)",
                )

                run_specs = (
                    (2, 1, "René van 't Hof", "MBO2-A", False),
                    (2, 2, "René van 't Hof", "MBO2-A", False),
                    (2, 3, "René van 't Hof", "MBO2-A", False),
                    (1, 4, "Zoë-Chloé", "ENT-1B", True),
                    (3, 5, "Ümit Şahin", "MBO3-BPV", False),
                    (4, 1, "Sanne de Vries", "MBO4-ICT", False),
                )
                earned_codes: dict[str, tuple[int, str]] = {}
                type(self)._earned_organic_codes = []
                for lv, wk, s_name, s_class, one_err in run_specs:
                    await goto_guarded(page, f"{self._base_url}/index.html?level={lv}&tab=lessen", cerr, perr)
                    await page.locator(f'[data-launch-game="n{lv}-w{wk}"]').first.click()
                    await page.wait_for_load_state("load")
                    await play_game_organically(page, page, lv, wk, one_deliberate_error=one_err)
                    sc, code = await generate_and_verify_organic_certificate(self, page, lv, wk, s_name, s_class)
                    if one_err:
                        self.assertLess(sc, 100)
                        self.assertGreaterEqual(sc, 80)
                    else:
                        self.assertEqual(sc, 100)
                    earned_codes[f"n{lv}-w{wk}"] = (sc, code)
                    type(self)._earned_organic_codes.append((lv, wk, s_name, sc, code))

                # Return to Portal -> inspect N2 multi-week rollup & Voortgangspaspoort
                await goto_guarded(page, f"{self._base_url}/index.html?level=2&tab=lessen", cerr, perr)
                self.assertEqual(
                    (await page.locator("[data-portal-progress-summary]").text_content() or "").strip(),
                    "3 van 5 weken gehaald (Niveau 2 · 60%)",
                )
                self.assertIn("3 / 5 GEHAALD", await page.locator(".hero-pathway-svg").text_content() or "")
                for wk in (1, 2, 3):
                    card_txt = await page.locator(f'[data-week-card="{wk}"]').text_content() or ""
                    self.assertIn("Gehaald · 100%", card_txt)
                    self.assertIn(earned_codes[f"n2-w{wk}"][1], card_txt)
                for wk in (4, 5):
                    self.assertIn("Nog te spelen", await page.locator(f'[data-week-card="{wk}"]').text_content() or "")

                await page.locator('[data-tab="paspoort"]').click()
                sheet_txt = await page.locator("[data-passport-sheet]").text_content() or ""
                self.assertIn("3 / 5 weken (60%)", sheet_txt)
                self.assertEqual(await page.locator('[role="progressbar"]').first.get_attribute("aria-valuenow"), "3")
                for wk in (1, 2, 3):
                    self.assertIn(earned_codes[f"n2-w{wk}"][1], sheet_txt)
                self.assertIn("6 van 20 praktijkgames", sheet_txt)

                # Full reload survival
                await page.reload(wait_until="load")
                self.assertEqual(await page.locator("body").get_attribute("data-mbo-level"), "2")
                self.assertEqual(await page.locator("body").get_attribute("data-active-tab"), "paspoort")
                self.assertEqual(
                    (await page.locator("[data-portal-progress-summary]").text_content() or "").strip(),
                    "3 van 5 weken gehaald (Niveau 2 · 60%)",
                )
                reloaded_sheet = await page.locator("[data-passport-sheet]").text_content() or ""
                self.assertIn("3 / 5 weken (60%)", reloaded_sheet)
                for wk in (1, 2, 3):
                    self.assertIn(earned_codes[f"n2-w{wk}"][1], reloaded_sheet)

                # Rapid tab switching (3 cycles) & rapid level switching (strict per-level isolation)
                for _ in range(3):
                    for tab_id in ("lessen", "uitleg", "gebeurtenissen", "paspoort"):
                        await page.locator(f'[data-tab="{tab_id}"]').click()
                await page.locator('[data-tab="lessen"]').click()

                expected_level_checks = {
                    1: ("1 van 5 weken gehaald (Niveau 1 · 20%)", 4, earned_codes["n1-w4"][0], True),
                    2: ("3 van 5 weken gehaald (Niveau 2 · 60%)", 1, 100, False),
                    3: ("1 van 5 weken gehaald (Niveau 3 · 20%)", 5, 100, False),
                    4: ("1 van 5 weken gehaald (Niveau 4 · 20%)", 1, 100, False),
                }
                for lv in (1, 2, 3, 4, 2, 1, 4, 3):
                    await page.locator(f'[data-level-select="{lv}"]').click()
                    exp_summary, exp_wk, exp_sc, n1_bar_vis = expected_level_checks[lv]
                    self.assertEqual(
                        (await page.locator("[data-portal-progress-summary]").text_content() or "").strip(),
                        exp_summary,
                    )
                    self.assertIn(
                        f"Gehaald · {exp_sc}%",
                        await page.locator(f'[data-week-card="{exp_wk}"]').text_content() or "",
                    )
                    self.assertEqual(await page.locator("[data-n1-support-bar]").is_visible(), n1_bar_vis)
                    for wk in range(1, 6):
                        self.assertEqual(
                            await page.locator(f'[data-week-card="{wk}"] [data-launch-game]').get_attribute("data-launch-game"),
                            f"n{lv}-w{wk}",
                        )

                # Cross-tab live storage sync
                await page.locator('[data-level-select="2"]').click()
                self.assertEqual(
                    (await page.locator("[data-portal-progress-summary]").text_content() or "").strip(),
                    "3 van 5 weken gehaald (Niveau 2 · 60%)",
                )
                tab2 = await ctx.new_page()
                try:
                    await goto_guarded(tab2, f"{self._base_url}/{GAME_FILES[(2, 4)]}", cerr, perr)
                    await play_week4_organically(tab2, tab2, 2)
                    sc_w4, code_w4 = await generate_and_verify_organic_certificate(
                        self, tab2, 2, 4, "René van 't Hof", "MBO2-A"
                    )
                    self.assertEqual(sc_w4, 100)
                    await page.wait_for_function(
                        "() => (document.querySelector('[data-portal-progress-summary]')?.textContent || '').includes('4 van 5 weken gehaald')",
                        timeout=5000,
                    )
                    self.assertEqual(
                        (await page.locator("[data-portal-progress-summary]").text_content() or "").strip(),
                        "4 van 5 weken gehaald (Niveau 2 · 80%)",
                    )
                    w4_card_txt = await page.locator('[data-week-card="4"]').text_content() or ""
                    self.assertIn("Gehaald · 100%", w4_card_txt)
                    self.assertIn(code_w4, w4_card_txt)

                    # Replay downgrade protection via organic <80% fail
                    await goto_guarded(tab2, f"{self._base_url}/{GAME_FILES[(2, 1)]}", cerr, perr)
                    await play_week1_organically(tab2, 2, deliberate_fail=True)
                    await tab2.locator('[data-certificate-panel][data-passed="false"]').wait_for(
                        state="visible", timeout=5000
                    )
                    fail_score = await parse_hud_score(tab2)
                    self.assertLess(fail_score, 80)

                    preserved = await tab2.evaluate("() => window.ROCvACyber.SafeStorage.loadProgress().games['n2-w1']")
                    self.assertTrue(preserved["passed"])
                    self.assertEqual(preserved["score"], 100)
                    self.assertEqual(preserved["bestScore"], 100)
                    self.assertEqual(preserved["code"], earned_codes["n2-w1"][1])
                    self.assertEqual(preserved["lastScore"], fail_score)
                finally:
                    await tab2.close()

                self.assertEqual(cerr + perr + blocked, [])
            finally:
                await ctx.close()

        self._loop.run_until_complete(_run())

    def test_02_adversarial_localstorage_corruption_malformed_games_xss_and_security_error(self) -> None:
        """Regresses Bugs 6, 7, 8: corrupt/malformed localStorage, XSS roundtrip & SecurityError."""
        corruption_cases: list[tuple[str, str, int | None, str | None]] = [
            ("corrupt_truncated_json", "{broken", 0, None),
            ("top_level_null", "null", 0, None),
            ("top_level_array", "[]", 0, None),
            ("top_level_number", "123", 0, None),
            ("top_level_string", '"hello"', 0, None),
            ("top_level_bool", "true", 0, None),
            ("malformed_containers_primitives", json.dumps({"prefs": "bad", "games": "bad", "kv": "bad"}), 0, None),
            ("malformed_containers_arrays", json.dumps({"prefs": [], "games": [], "kv": []}), 0, None),
            (
                "malformed_prefs_and_kv",
                json.dumps({
                    "prefs": {"selectedLevel": 99, "studentName": 123, "studentClass": ["bad"]},
                    "kv": {"portal_passport_profile": "bad"},
                }),
                0,
                None,
            ),
            (
                "malformed_games_non_string_name",
                json.dumps({
                    "games": {
                        "n2-w1": {
                            "passed": True,
                            "level": 2,
                            "week": 1,
                            "score": 90,
                            "bestScore": 90,
                            "studentName": 12345,
                            "studentClass": ["bad"],
                            "completedAt": "2026-12-02T10:00:00Z",
                        }
                    }
                }),
                1,
                "Gehaald · 90%",
            ),
            (
                "malformed_games_non_string_class_only",
                json.dumps({
                    "games": {
                        "n2-w1": {
                            "passed": True,
                            "level": 2,
                            "week": 1,
                            "score": 90,
                            "bestScore": 90,
                            "studentName": "OK",
                            "studentClass": {"bad": 1},
                            "completedAt": "2026-12-02T10:00:00Z",
                        }
                    }
                }),
                1,
                "Gehaald · 90%",
            ),
            (
                "malformed_games_non_objects",
                json.dumps({
                    "games": {
                        "n2-w1": "corrupted",
                        "n2-w2": None,
                        "n2-w3": 42,
                        "n2-w4": [],
                        "n2-w5": {},
                    }
                }),
                0,
                None,
            ),
            (
                "malformed_games_missing_bestScore",
                json.dumps({
                    "games": {
                        "n2-w1": {"passed": True, "level": 2, "week": 1, "score": 92}
                    }
                }),
                1,
                "Gehaald · 92%",
            ),
            (
                "malformed_games_bogus_keys_inflation",
                json.dumps({
                    "games": {
                        f"bogus-{i}": {"passed": True, "level": 2, "score": 100}
                        for i in range(1, 7)
                    }
                }),
                0,
                None,
            ),
            (
                "proto_pollution_payload",
                '{"__proto__":{"polluted":true},"games":{"__proto__":{"polluted":true,"passed":true,"level":2,"score":100}}}',
                0,
                None,
            ),
        ]

        sec_scripts = {
            "getter": (
                "Object.defineProperty(window, 'localStorage', {"
                "  configurable: true,"
                "  get() { throw new DOMException('Blocked by sandbox', 'SecurityError'); }"
                "});"
            ),
            "methods": (
                "(() => {"
                "  const throwSec = () => { throw new DOMException('Blocked method', 'SecurityError'); };"
                "  Storage.prototype.getItem = throwSec;"
                "  Storage.prototype.setItem = throwSec;"
                "  Storage.prototype.removeItem = throwSec;"
                "  Storage.prototype.clear = throwSec;"
                "})();"
            ),
        }

        async def _run() -> None:
            ctx, page, cerr, perr, blocked = await create_guarded_context(
                self._browser, reduced_motion="reduce"
            )
            try:
                await goto_guarded(page, f"{self._base_url}/index.html", cerr, perr)
                for case_name, raw_payload, expected_completed, expected_w1_text in corruption_cases:
                    with self.subTest(corruption=case_name):
                        cerr.clear()
                        perr.clear()
                        blocked.clear()
                        await page.evaluate(
                            "(raw) => { window.localStorage.clear(); window.localStorage.setItem('rocva_cyber_v1', raw); }",
                            raw_payload,
                        )
                        await goto_guarded(page, f"{self._base_url}/index.html?level=2&tab=lessen", cerr, perr)

                        self.assertEqual(perr, [], f"{case_name}: uncaught pageerror: {perr}")
                        self.assertEqual(cerr, [], f"{case_name}: console error: {cerr}")
                        self.assertEqual(blocked, [], f"{case_name}: external request: {blocked}")

                        self.assertGreater(
                            await page.locator("#panel-paspoort [data-passport-tbody]").count(),
                            0,
                            f"{case_name}: #panel-paspoort failed to hydrate [data-passport-tbody]",
                        )
                        self.assertGreater(
                            await page.locator("#panel-paspoort [data-passport-name]").count(),
                            0,
                            f"{case_name}: #panel-paspoort failed to hydrate [data-passport-name]",
                        )

                        lessen_txt = await page.locator("#panel-lessen").text_content() or ""
                        paspoort_txt = await page.locator("#panel-paspoort").text_content() or ""
                        self.assertNotIn("undefined%", lessen_txt, f"{case_name}: 'undefined%' leaked in #panel-lessen")
                        self.assertNotIn("undefined%", paspoort_txt, f"{case_name}: 'undefined%' leaked in #panel-paspoort")
                        if expected_w1_text:
                            self.assertIn(expected_w1_text, await page.locator('[data-week-card="1"]').text_content() or "")

                        prog_check = await page.evaluate(
                            """() => ({
                                summary: window.ROCvACyber.SafeStorage.loadProgress().summary,
                                polluted: ({}).polluted
                            })"""
                        )
                        self.assertIsNone(prog_check["polluted"], f"{case_name}: Object.prototype polluted")
                        summary = prog_check["summary"]
                        self.assertLessEqual(summary["completedCount"], 20)
                        for lv_key in ("1", "2", "3", "4"):
                            self.assertLessEqual(
                                summary["byLevel"][lv_key]["completed"],
                                5,
                                f"{case_name}: byLevel[{lv_key}].completed exceeded 5",
                            )
                        if expected_completed is not None:
                            self.assertEqual(
                                summary["completedCount"],
                                expected_completed,
                                f"{case_name}: unexpected completedCount {summary}",
                            )

                # Organic cross-module XSS roundtrip: n1-w1 -> index.html -> docent.html
                await page.evaluate("() => window.localStorage.clear()")
                xss_name = "<script>window.__xss=11</script>"
                xss_class = "<img src=x onerror=__xss=12>"
                await goto_guarded(page, f"{self._base_url}/{GAME_FILES[(1, 1)]}", cerr, perr)
                await play_week1_organically(page, 1)
                _, xss_code = await generate_and_verify_organic_certificate(self, page, 1, 1, xss_name, xss_class)
                self.assertIsNone(await page.evaluate("() => window.__xss"))

                await goto_guarded(page, f"{self._base_url}/index.html?level=1&tab=paspoort", cerr, perr)
                self.assertIsNone(await page.evaluate("() => window.__xss"))
                self.assertEqual(await page.locator("[data-passport-display-name]").text_content(), xss_name)
                self.assertEqual(await page.locator("[data-passport-display-class]").text_content(), xss_class)
                self.assertEqual(await page.locator("[data-passport-sheet] img").count(), 0)

                await goto_guarded(page, f"{self._base_url}/docent.html", cerr, perr)
                await page.locator("[data-verify-code-input]").fill(xss_code)
                await page.locator("[data-verify-name-input]").fill(xss_name)
                await page.locator("[data-verify-submit]").click()
                self.assertEqual(await page.locator("[data-verify-result]").get_attribute("data-verify-status"), "valid")
                self.assertIsNone(await page.evaluate("() => window.__xss"))
                self.assertEqual(cerr + perr + blocked, [])
            finally:
                await ctx.close()

            for mode, init_js in sec_scripts.items():
                with self.subTest(security_error_mode=mode):
                    ctx2, pg2, c2, p2, b2 = await create_guarded_context(
                        self._browser, reduced_motion="reduce"
                    )
                    try:
                        await ctx2.add_init_script(init_js)
                        await goto_guarded(pg2, f"{self._base_url}/index.html?level=2&tab=paspoort", c2, p2)
                        await pg2.locator("[data-passport-name]").fill("Fallback Student")
                        self.assertEqual(
                            await pg2.locator("[data-passport-display-name]").text_content(),
                            "Fallback Student",
                        )
                        self.assertFalse(await pg2.evaluate("() => window.ROCvACyber.SafeStorage.isPersistent()"))

                        await goto_guarded(pg2, f"{self._base_url}/docent.html", c2, p2)
                        valid_code = py_verify_code(2, 1, 100, "Fallback Student")
                        await pg2.locator("[data-verify-code-input]").fill(valid_code)
                        await pg2.locator("[data-verify-name-input]").fill("Fallback Student")
                        await pg2.locator("[data-verify-submit]").click()
                        self.assertEqual(
                            await pg2.locator("[data-verify-result]").get_attribute("data-verify-status"),
                            "valid",
                        )

                        await goto_guarded(pg2, f"{self._base_url}/{GAME_FILES[(2, 1)]}", c2, p2)
                        await play_week1_organically(pg2, 2)
                        sc, code = await generate_and_verify_organic_certificate(self, pg2, 2, 1, "Fallback Student")
                        self.assertEqual(sc, 100)
                        self.assertEqual(code, valid_code)
                        self.assertEqual(c2 + p2 + b2, [])
                    finally:
                        await ctx2.close()

        self._loop.run_until_complete(_run())

    def test_03_docent_checker_organic_codes_forgeries_and_20_embeds_vs_all_5_imscc_archives(self) -> None:
        """Verify Docent code checker (organic + forgeries), 20 embeds (Bug 9), 40/40 IMSCC parity & custom --base-url."""

        async def _run() -> None:
            ctx, page, cerr, perr, blocked = await create_guarded_context(
                self._browser, reduced_motion="reduce"
            )
            try:
                organic_codes: list[tuple[int, int, str, int, str]] = list(type(self)._earned_organic_codes)
                if not organic_codes:
                    await goto_guarded(page, f"{self._base_url}/{GAME_FILES[(1, 1)]}", cerr, perr)
                    await play_game_organically(page, page, 1, 1)
                    sc, code = await generate_and_verify_organic_certificate(self, page, 1, 1, "René van 't Hof")
                    organic_codes.append((1, 1, "René van 't Hof", sc, code))

                await goto_guarded(page, f"{self._base_url}/docent.html", cerr, perr)

                async def _submit_verify(raw_code: str, raw_name: str) -> str:
                    await page.locator("[data-verify-code-input]").fill(raw_code)
                    await page.locator("[data-verify-name-input]").fill(raw_name)
                    await page.locator("[data-verify-submit]").click()
                    return await page.locator("[data-verify-result]").get_attribute("data-verify-status") or ""

                for _, _, s_name, _, code in organic_codes:
                    self.assertEqual(await _submit_verify(code, s_name), "valid")

                rene_code = next(c[4] for c in organic_codes if c[2] == "René van 't Hof")
                self.assertEqual(await _submit_verify(f"  {rene_code.lower()}  ", "  RENÉ   van 'T  hof  "), "valid")

                xss_nm = "<img src=x onerror=window.__xss=22>"
                self.assertEqual(await _submit_verify(py_verify_code(3, 2, 88, xss_nm), xss_nm), "valid")
                self.assertIsNone(await page.evaluate("() => window.__xss"))

                self.assertEqual(await _submit_verify(py_verify_code(2, 5, 80, "Sanne de Vries"), "Sanne de Vries"), "valid")
                long_name = ("A" * 249) + " " + ("B" * 250)
                self.assertEqual(await _submit_verify(py_verify_code(4, 5, 100, long_name), long_name), "valid")

                valid_ref = py_verify_code(2, 1, 90, "Sanne de Vries")
                flipped_hex = "0" if valid_ref[-1] != "0" else "1"
                forgeries = (
                    (py_verify_code(2, 1, 79, "Sanne de Vries"), "Sanne de Vries"),
                    (py_verify_code(2, 1, 101, "Sanne de Vries"), "Sanne de Vries"),
                    (valid_ref[:-1] + flipped_hex, "Sanne de Vries"),
                    (valid_ref.replace("N2", "N3"), "Sanne de Vries"),
                    (valid_ref.replace("W1", "W2"), "Sanne de Vries"),
                    (f"ROCVA-N02-W01-090-{py_verify_code_checksum(2, 1, 90, 'Sanne de Vries')}", "Sanne de Vries"),
                    ("", "Sanne de Vries"),
                    (valid_ref, ""),
                    ("   ", "   "),
                    ("X" * 500, "Sanne de Vries"),
                    ("<img src=x onerror=window.__xss=23>", "Sanne de Vries"),
                )
                for bad_code, bad_name in forgeries:
                    self.assertEqual(
                        await _submit_verify(bad_code, bad_name),
                        "invalid",
                        f"Forgery unexpectedly accepted: code={bad_code!r}, name={bad_name!r}",
                    )
                self.assertIsNone(await page.evaluate("() => window.__xss"))

                await page.locator("[data-verify-reset]").click()
                self.assertIsNone(await page.locator("[data-verify-result]").get_attribute("data-verify-status"))

                dup_suffix_re = re.compile(r"\(Niveau\s+\d+\).*\(MBO\s+Niveau\s+\d+\)")
                iframe_src_re = re.compile(r'<iframe[^>]+src="([^"]+)"')
                iframe_title_re = re.compile(r'<iframe[^>]+title="([^"]+)"')

                docent_urls: dict[tuple[int, int], str] = {}
                for lv in range(1, 5):
                    for wk in range(1, 6):
                        await page.locator("[data-embed-level]").select_option(str(lv))
                        await page.locator("[data-embed-week]").select_option(str(wk))
                        val = await page.locator("[data-embed-code]").input_value()
                        txt = await page.locator("[data-embed-code]").text_content() or ""
                        self.assertEqual(val, txt, f"docent embed value != textContent for N{lv}-W{wk}")

                        issues = validate_imscc.validate_canvas_html(val, f"docent_embed_n{lv}_w{wk}")
                        self.assertEqual(issues, [], f"docent embed N{lv}-W{wk} failed Canvas allowlist: {issues}")

                        m_src = iframe_src_re.search(val)
                        m_title = iframe_title_re.search(val)
                        self.assertIsNotNone(m_src, f"docent embed N{lv}-W{wk} missing iframe src")
                        self.assertIsNotNone(m_title, f"docent embed N{lv}-W{wk} missing iframe title")
                        assert m_src is not None and m_title is not None
                        decoded_title = html_lib.unescape(m_title.group(1))
                        self.assertIsNone(
                            dup_suffix_re.search(decoded_title),
                            f"Bug 9 regression: duplicated level suffix in docent embed N{lv}-W{wk}: {decoded_title!r}",
                        )
                        self.assertIn(f"(MBO Niveau {lv})", decoded_title)
                        docent_urls[(lv, wk)] = m_src.group(1)

                await page.locator('[data-matrix-select-embed="n4-w5"]').first.click()
                self.assertEqual(await page.locator("[data-embed-level]").input_value(), "4")
                self.assertEqual(await page.locator("[data-embed-week]").input_value(), "5")
                self.assertIn(docent_urls[(4, 5)], await page.locator("[data-embed-code]").input_value())

                checked_assignment_embeds = 0
                game_id_re = re.compile(r"/games/n([1-4])-w([1-5])-[^/?]+\.html\?embed=true$")
                for arch_name in IMSCC_ARCHIVES:
                    arch_path = REPO_ROOT / "canvas-export" / arch_name
                    with zipfile.ZipFile(arch_path, "r") as zf:
                        for member in zf.namelist():
                            if member.startswith("g") and member.endswith(".html") and "/" in member:
                                body = zf.read(member).decode("utf-8")
                                m_src = iframe_src_re.search(body)
                                self.assertIsNotNone(m_src, f"{arch_name}::{member} missing iframe src")
                                assert m_src is not None
                                src_url = m_src.group(1)
                                m_gid = game_id_re.search(src_url)
                                self.assertIsNotNone(m_gid, f"Unexpected game embed URL: {src_url}")
                                assert m_gid is not None
                                lv_i, wk_i = int(m_gid.group(1)), int(m_gid.group(2))
                                self.assertEqual(
                                    src_url,
                                    docent_urls[(lv_i, wk_i)],
                                    f"{arch_name}::{member} URL != docent.html embed URL",
                                )
                                checked_assignment_embeds += 1
                self.assertEqual(checked_assignment_embeds, 40)

                custom_base = "https://cyber-custom.rocva-stage.nl/mbo-2026"
                with tempfile.TemporaryDirectory() as tmpdir:
                    build_proc = subprocess.run(
                        [sys.executable, str(SCRIPTS_DIR / "build_imscc.py"), "--base-url", custom_base, "--out-dir", tmpdir],
                        cwd=str(REPO_ROOT),
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(build_proc.returncode, 0, f"Custom build_imscc failed: {build_proc.stderr}")
                    val_proc = subprocess.run(
                        [sys.executable, str(SCRIPTS_DIR / "validate_imscc.py"), tmpdir],
                        cwd=str(REPO_ROOT),
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(
                        val_proc.returncode,
                        0,
                        f"Custom validate_imscc failed: {val_proc.stdout}\n{val_proc.stderr}",
                    )

                    rewritten_embeds = 0
                    for arch_name in IMSCC_ARCHIVES:
                        with zipfile.ZipFile(Path(tmpdir) / arch_name, "r") as zf:
                            for member in zf.namelist():
                                if member.endswith((".html", ".xml", ".txt")):
                                    content = zf.read(member).decode("utf-8", errors="replace")
                                    if not member.startswith("web_resources/games/"):
                                        self.assertNotIn(
                                            "meuwsene-rocva.github.io",
                                            content,
                                            f"Stale default base URL in {arch_name}::{member}",
                                        )
                                    if member.startswith("g") and member.endswith(".html") and "/" in member:
                                        self.assertIn(f"{custom_base}/games/", content)
                                        rewritten_embeds += 1
                    self.assertEqual(rewritten_embeds, 40)

                self.assertEqual(cerr + perr + blocked, [])
            finally:
                await ctx.close()

        self._loop.run_until_complete(_run())

    def test_04_extracted_imscc_offline_games_from_all_5_archives_four_delivery_modes(self) -> None:
        """Extract all 40/40 bundled games from all 5 .imscc archives & organically play 5 across 4 modes."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            extracted_count = 0
            extracted_map: dict[tuple[str, str], Path] = {}

            for arch_name in IMSCC_ARCHIVES:
                arch_path = REPO_ROOT / "canvas-export" / arch_name
                arch_out = tmp_path / arch_name.replace(".imscc", "")
                arch_out.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(arch_path, "r") as zf:
                    for member in zf.namelist():
                        if member.startswith("web_resources/games/") and member.endswith(".html"):
                            fname = Path(member).name
                            data = zf.read(member)
                            disk_path = REPO_ROOT / "games" / fname
                            self.assertTrue(disk_path.exists(), f"Missing disk game {disk_path}")
                            self.assertEqual(
                                sha256_bytes(data),
                                sha256_file(disk_path),
                                f"SHA-256 mismatch between {arch_name}::{member} and games/{fname}",
                            )
                            out_file = arch_out / fname
                            out_file.write_bytes(data)
                            violations = build_games.validate_game_file(out_file)
                            self.assertEqual(violations, [], f"Zero-CDN violations in {arch_name}::{member}: {violations}")
                            extracted_map[(arch_name, fname)] = out_file
                            extracted_count += 1
            self.assertEqual(extracted_count, 40)

            selected_runs = (
                ("cyber-awareness-mbo-niveau-1.imscc", 1, 4, "n1-w4-ransomware-netwerk.html", "Noor Al-Mansoor"),
                ("cyber-awareness-mbo-niveau-2.imscc", 2, 2, "n2-w2-accounts.html", "Lucas van den Berg"),
                ("cyber-awareness-mbo-niveau-3.imscc", 3, 3, "n3-w3-fraude-ai.html", "Aylin Demir"),
                ("cyber-awareness-mbo-niveau-4.imscc", 4, 1, "n4-w1-phishing.html", "Pieter-Jan Kroon"),
                ("cyber-awareness-mbo-alle-niveaus.imscc", 2, 5, "n2-w5-crisis-examen.html", "Mila Jansen"),
            )

            async def _run_mode_on_slot(
                slot: tuple[Any, Page, list[str], list[str], list[str]],
                arch_name: str,
                lv: int,
                wk: int,
                fname: str,
                student_name: str,
                total_tasks: int,
                iso_base: str,
                iso_game: Path,
                mode: str,
            ) -> None:
                _, page, cerr, perr, blocked = slot
                cerr.clear()
                perr.clear()
                blocked.clear()

                target: Page | Frame
                if mode == "isolated_http":
                    await goto_guarded(page, f"{iso_base}/{fname}", cerr, perr)
                    await page.evaluate("() => { try { window.localStorage.clear(); } catch (e) {} }")
                    target = page
                elif mode == "file_uri":
                    await page.goto(iso_game.as_uri(), wait_until="load")
                    target = page
                elif mode == "embed_true":
                    await goto_guarded(page, f"{iso_base}/{fname}?embed=true", cerr, perr)
                    await page.evaluate("() => { try { window.localStorage.clear(); } catch (e) {} }")
                    self.assertEqual(
                        await page.evaluate("() => document.documentElement.dataset.embed"),
                        "true",
                    )
                    hidden_nodes = page.locator("[data-hide-in-embed]")
                    for hi in range(await hidden_nodes.count()):
                        self.assertFalse(
                            await hidden_nodes.nth(hi).is_visible(),
                            f"{fname}?embed=true: [data-hide-in-embed] #{hi} still visible",
                        )
                    target = page
                else:
                    await goto_guarded(page, f"{iso_base}/sandbox_host.html", cerr, perr)
                    iframe_el = await page.locator("#game-frame").element_handle()
                    assert iframe_el is not None
                    frame = await iframe_el.content_frame()
                    assert frame is not None
                    await frame.wait_for_load_state("load")
                    sandbox_diag = await frame.evaluate(
                        """() => {
                            let lsErr = null;
                            try { void window.localStorage; } catch (e) { lsErr = e.name || String(e); }
                            return {
                                lsErr,
                                inIframe: window.self !== window.top,
                                embedAttr: document.documentElement.dataset.embed,
                                isPersistent: window.ROCvACyber.SafeStorage.isPersistent()
                            };
                        }"""
                    )
                    self.assertEqual(sandbox_diag["lsErr"], "SecurityError")
                    self.assertTrue(sandbox_diag["inIframe"])
                    self.assertEqual(sandbox_diag["embedAttr"], "true")
                    self.assertFalse(sandbox_diag["isPersistent"])
                    target = frame

                self.assertEqual(await parse_hud_score(target), 0)
                await play_game_organically(target, page, lv, wk)
                sc, code = await generate_and_verify_organic_certificate(
                    self, target, lv, wk, student_name
                )
                self.assertEqual(sc, 100)
                self.assertEqual(code, py_verify_code(lv, wk, 100, student_name))

                await target.locator("[data-btn-reset]").first.click()
                self.assertEqual(await parse_hud_score(target), 0)
                self.assertEqual(await parse_hud_errors(target), 0)
                self.assertEqual(
                    (await target.locator("[data-hud-progress]").text_content() or "").strip(),
                    f"0 / {total_tasks}",
                )
                self.assertFalse(await target.locator("[data-certificate-panel]").is_visible())

                self.assertEqual(cerr, [], f"{arch_name}/{fname} ({mode}): console errors: {cerr}")
                self.assertEqual(perr, [], f"{arch_name}/{fname} ({mode}): page errors: {perr}")
                self.assertEqual(blocked, [], f"{arch_name}/{fname} ({mode}): external requests: {blocked}")

            async def _run_all_archives() -> None:
                slot_http_a = await create_guarded_context(self._browser, allow_file=False, reduced_motion="reduce")
                slot_http_b = await create_guarded_context(self._browser, allow_file=False, reduced_motion="reduce")
                slot_file = await create_guarded_context(self._browser, allow_file=True, reduced_motion="reduce")
                try:
                    for arch_name, lv, wk, fname, student_name in selected_runs:
                        src_file = extracted_map[(arch_name, fname)]
                        total_tasks = len(load_week_manifest(wk)["levels"][str(lv)]["tasks"])

                        iso_dir = tmp_path / f"iso_n{lv}_w{wk}"
                        iso_dir.mkdir(parents=True, exist_ok=True)
                        iso_game = iso_dir / fname
                        iso_game.write_bytes(src_file.read_bytes())

                        sandbox_host = iso_dir / "sandbox_host.html"
                        sandbox_host.write_text(
                            "<!DOCTYPE html><html lang='nl'><head><meta charset='UTF-8'><title>Canvas Sandbox Host</title></head>"
                            "<body style='margin:0;padding:0;'>"
                            f"<iframe id='game-frame' src='/{fname}?embed=true' "
                            "sandbox='allow-scripts allow-forms allow-modals allow-downloads' "
                            "style='width:1366px;height:768px;border:0;'></iframe>"
                            "</body></html>",
                            encoding="utf-8",
                        )

                        iso_srv, iso_thr, iso_base = start_loopback_server(iso_dir)
                        try:
                            await asyncio.gather(
                                _run_mode_on_slot(
                                    slot_http_a, arch_name, lv, wk, fname, student_name,
                                    total_tasks, iso_base, iso_game, "isolated_http",
                                ),
                                _run_mode_on_slot(
                                    slot_file, arch_name, lv, wk, fname, student_name,
                                    total_tasks, iso_base, iso_game, "file_uri",
                                ),
                            )
                            await asyncio.gather(
                                _run_mode_on_slot(
                                    slot_http_a, arch_name, lv, wk, fname, student_name,
                                    total_tasks, iso_base, iso_game, "embed_true",
                                ),
                                _run_mode_on_slot(
                                    slot_http_b, arch_name, lv, wk, fname, student_name,
                                    total_tasks, iso_base, iso_game, "sandboxed_iframe",
                                ),
                            )
                        finally:
                            stop_loopback_server(iso_srv, iso_thr)
                finally:
                    for sl in (slot_http_a, slot_http_b, slot_file):
                        await sl[0].close()

            self._loop.run_until_complete(_run_all_archives())


if __name__ == "__main__":
    unittest.main()
