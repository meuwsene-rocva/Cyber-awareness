# E2E Test Infrastructure — Cyber Awareness MBO (Niveaus 1–4, 5-Weekse Lessenserie)

## 1. Purpose & Opaque-Box Testing Strategy

This repository maintains an **independent, opaque-box End-to-End (E2E) test suite** under `tests/e2e/` that validates the complete 5-week Dutch Cyber Awareness MBO lesson series (**Niveaus 1–4**, **20 practical interactive HTML games**, **online learning portal**, **teacher hub**, and **5 Canvas LMS `.imscc` exports**) strictly from user requirements and public interface contracts.

### Core Integrity Principles
- **Strict Opaque-Box Purity**: All tests derive exclusively from `.agents/teamwork/ORIGINAL_REQUEST.md`, `PROJECT.md` (§ Feature Inventory F01–F16 & § Interface Contracts §§1–5), `SCOPE.md`, and authoritative Dutch curriculum / Instructure Canvas LMS specifications. Tests NEVER import or depend on internal `src/` implementation files or uncontracted JS internals.
- **Zero Cheating / Zero Rubber-Stamping**: Every test executes real headless Chromium browser interactions, real HTTP/WebSocket network interception, real `localStorage` fault injection, real ZIP/XML/HTML-allowlist inspection, or real CLI subprocesses with strict assertions. Skipped tests (`0` allowed) and empty selections (`0` tests run) are treated as hard failures by `run_e2e.py`.
- **Zero Import Side Effects**: Importing `tests/e2e/helpers.py` or any `tests/e2e/test_*.py` module performs **zero file I/O**, **zero network I/O**, and **zero browser launches** (`playwright.sync_api` is imported lazily when `E2EBrowserSession.start()` runs).
- **Tier 5 Boundary**: Deep per-week white-box answer-key walkthroughs belong to M7 Phase 2 (Tier 5 Adversarial Hardening). Tiers 1–4 verify live interactive state mutations, reset behavior, visual/anti-MCQ craft, 4-level differentiation, contracted `Certificate.show` pass gating (`79%` vs `80%`), cross-page flows, and full Canvas `.imscc` integrity strictly through public contracts.

---

## 2. Runtime Stack & Prerequisites (Zero `pip install`)

| Component | Requirement / Verified Environment |
|---|---|
| **Python** | Python `3.12+` standard library ONLY (`http.server`, `threading`, `urllib.parse`, `unittest`, `argparse`, `pathlib`, `re`, `json`, `zipfile`, `zlib`, `xml.etree.ElementTree`, `html.parser`, `dataclasses`, `subprocess`, `functools`, `fnmatch`, `importlib`, `hashlib`) |
| **Browser Automation** | Pre-installed `playwright.sync_api` + headless Chromium in `/opt/ms-playwright` (`PLAYWRIGHT_BROWSERS_PATH`) |
| **External Network** | **NONE required** — all browser tests serve local files over loopback `127.0.0.1:0` and enforce a strict dual-layer HTTP + WebSocket offline guard |
| **Third-Party XML/HTML/Test Packages** | **NONE** (no `pytest`, `lxml`, or `beautifulsoup4` needed) |

---

## 3. Directory Layout

```text
/home/antigravity/meuwsene-rocva/Cyber-awareness/
├── TEST_INFRA.md                                      # This infrastructure & API reference
├── TEST_READY.md                                      # Published ONLY after full E2E Track Gate PASS
└── tests/
    └── e2e/
        ├── __init__.py                                # Zero-side-effect package marker
        ├── helpers.py                                 # Unified public E2E harness, constants, VerifyCode, IMSCC inspector
        ├── run_e2e.py                                 # Executable CLI runner, discovery, count verifier
        ├── test_harness_selftest.py                   # Synthetic positive/negative harness self-tests (excluded from T1-T4 counts)
        ├── test_tier1_portal_content.py               # Tier 1: A1, A2, A6, A7, A8 (E2E-2)
        ├── test_tier1_games_imscc.py                  # Tier 1: A3, A4, A5, A9 (E2E-2)
        ├── test_tier2_boundaries_ui.py                # Tier 2: A1, A2, A6, A7, A8 boundaries/edge/negative (E2E-2)
        ├── test_tier2_boundaries_games_imscc.py       # Tier 2: A3, A4, A5, A9 boundaries/edge/negative (E2E-2)
        ├── test_tier3_pairwise.py                     # Tier 3: Cross-feature pairwise interactions (E2E-3)
        └── test_tier4_scenarios.py                    # Tier 4: End-to-end MBO student/teacher/classroom workloads (E2E-3)
```

---

## 4. Exact CLI Commands (`tests/e2e/run_e2e.py`)

Run from the repository root (or any working directory):

```bash
# 1. Verify harness integrity + syntax/import check across all tests/e2e/*.py
python3 tests/e2e/run_e2e.py --self-test -v

# 2. Scoped self-test (safe for parallel sub-milestone runs without touching sibling files)
python3 tests/e2e/run_e2e.py --self-test --scope "test_tier[12]_*.py" -v
python3 tests/e2e/run_e2e.py --self-test --scope "test_tier[34]_*.py" -v

# 3. List discovered Tier 1-4 tests & Tier x Area matrix (no browsers launched)
python3 tests/e2e/run_e2e.py --list
python3 tests/e2e/run_e2e.py --list --tier 1 --tier 2
python3 tests/e2e/run_e2e.py --list --tier 3 --tier 4
python3 tests/e2e/run_e2e.py --list --all

# 4. Enforce mandatory Tier 1-4 and per-area A1-A9 minimum counts
python3 tests/e2e/run_e2e.py --verify-counts
python3 tests/e2e/run_e2e.py --self-test --verify-counts

# 5. Execute E2E test tiers against the repository (or an alternate checkout via --root)
python3 tests/e2e/run_e2e.py --tier 1 -v
python3 tests/e2e/run_e2e.py --tier 1 --tier 2 --area A3 --area A7 -v
python3 tests/e2e/run_e2e.py --all -v --failfast
python3 tests/e2e/run_e2e.py --all --root /tmp/synthetic-checkout -v
```

### CLI Flag Reference & Exit Codes

| Flag | Description |
|---|---|
| `--tier {1,2,3,4}` | Select one or more tiers (repeatable). Executes tests unless combined with `--list`. |
| `--all` | Select all 4 tiers (`1, 2, 3, 4`). |
| `--self-test` | Compiles (in-memory, zero `.pyc` writes) & imports scoped `tests/e2e/*.py` and runs `test_harness_selftest.py`. Exits `1` immediately if `--scope` matches `0` files. |
| `--verify-counts` | Audits ALL `tests/e2e/test_*.py` (strictly excluding `test_harness_selftest.py`) against Tier 1–4 & A1–A9 floors. |
| `--list` | Prints Tier × Area A1–A9 matrix and test IDs without running browser tests. |
| `--area {A1..A9}` | Filters Tier 1–4 listing/execution to specified feature area(s) (repeatable). |
| `--scope GLOB` | Glob matched via `fnmatch` on filename (e.g., `"test_tier[12]_*.py"`) for `--self-test`, `--list`, and `--tier`. |
| `--root PATH` | Sets `CYBER_E2E_ROOT=<resolved PATH>` BEFORE importing `helpers` or any test module. |
| `-v`, `--verbose` | Verbose `unittest` output (`verbosity=2`). |
| `--failfast` | Stop execution on first test failure or error. |

**Strict Exit Codes**:
- `0`: Every requested check/test passed with `0` failures, `0` errors, `0` skips, `0` `expectedFailures` (and `testsRun > 0` for executed suites).
- `1`: Any syntax/import failure, `--self-test --scope` matching `0` files, untagged Tier 1–4 test method, empty execution selection, skipped test, `@unittest.expectedFailure`, test failure/error, or unmet count threshold.
- `2`: Invalid CLI arguments or no action flag supplied.

---

## 5. `tests/e2e/helpers.py` Public API Reference

### 5.1 Paths, Canonical Constants & Selectors
- `get_project_root() -> Path`: Resolves `CYBER_E2E_ROOT` if set, else repository root.
- `LEVELS = (1, 2, 3, 4)`, `WEEKS = (1, 2, 3, 4, 5)`
- `WEEK_SLUGS = {1: "phishing", 2: "accounts", 3: "fraude-ai", 4: "ransomware-netwerk", 5: "crisis-examen"}`
- `GAME_PATHS`: Exact 20 canonical paths `(level, week) -> "games/n<L>-w<W>-<slug>.html"`.
- `IMSCC_FILES`: Exact 5 canonical paths under `canvas-export/` (master + `niveau-1..4`).
- `VIEWPORT_DESKTOP` (`1366×768`), `VIEWPORT_IPAD` (`768×1024`), `VIEWPORT_IPAD_LANDSCAPE` (`1024×768`).
- `ROCVA_COLORS`: `#ED1A3B`, `#1B1918`, `#F4F5F7`, `#FFFFFF`, `#DCE2EA`, plus semantic palette tokens.
- `STORAGE_KEY = "rocva_cyber_v1"`, `PASS_THRESHOLD = 80`.
- `DOM_SELECTORS`: Unified selector registry with `"portal"`, `"docent"` (and `"teacher"` alias), `"game"`, and `"embed"` sections, plus validated builders `sel_level(n)`, `sel_week(w)`, `sel_tab(name)`, `sel_launch(n, w)`.

### 5.2 Authoritative Dutch Curriculum Dataset & Matcher
- `EXPECTED_CURRICULUM_FACTS`: Regex-powered dataset covering the 3 pillars (`Herkennen`, `Voorkomen`, `Handelen/Melden`), 6 Basisregels, 9 Red Flags, mandatory NCSC AI zero-typos phishing warning (+ forbidden outdated myths), 8 Incident Steps, all 13 Dutch meldpunten + 5 supporting Dutch tools (`KopieID`, `Publicroam`, `No More Ransom`, `AP 72 uur`, `ChangeYourGame`), forbidden non-Dutch agencies (`911`, `Action Fraud`, `FTC`, `IC3`), all 20 verified real-world incidents (F05 minimum `16`), MBO Raad 3.1 / DigComp 3.0 / SBB `K0022`/`K0023` / Burgerschap 2027 frameworks, and non-shaming trauma-informed sextortion criteria (with negation-guarded `forbidden_victim_blaming` regexes).
- `WEEK_LEVEL_EXPECTATIONS`: Week-authentic N1–N4 content signatures across Weeks 1–5.
- `match_curriculum_items(text, items, *, require_fact=False) -> tuple[list[str], list[str]]`: Returns `(matched_ids, missing_ids)`.
- `find_victim_blaming_phrases(text: str) -> list[str]`: Scans Dutch sextortion/wellbeing text for victim-blaming phrases while excluding clause-local Dutch negations (`niet`, `nooit`, `geen` within ~40 characters without crossing clause/sentence boundaries `[.!?;:,\n]`) so trauma-informed prose like `"Het is niet jouw eigen schuld"` or `"Het is nooit de schuld van het slachtoffer"` passes cleanly.

### 5.3 Ephemeral Static Server (`StaticSiteServer`)
- `StaticSiteServer(root=None)`: Context manager binding `ThreadingHTTPServer(("127.0.0.1", 0), ...)` with `daemon_threads=True`, `allow_reuse_address=True`, quiet logging, explicit UTF-8 MIME headers, and `Cache-Control: no-store, max-age=0`.
- Properties/methods: `.port`, `.base_url`, `.url(rel_path="", query=None)`, `.start()`, idempotent `.stop()`.

### 5.4 Playwright Browser Harness, Dual-Layer Offline Guard & `SecurityError` Stub
- `is_allowed_offline_url(url, *, allow_file_scheme=False) -> bool`: Permits ONLY `127.0.0.1`/`localhost`/`::1` (`http`/`https`/`ws`/`wss`) and inline `data:`/`blob:`/`about:` schemes.
- `E2EBrowserSession(headless=True)`: Context manager owning headless Chromium launch/close and tracking contexts for zero-zombie teardown.
- `open_page(context_or_session, url, *, block_external=True, stub_storage_error=False, reduced_motion=False, has_touch=False, viewport=VIEWPORT_DESKTOP, wait_until="load", timeout=15000, allow_file_scheme=False, allow_error_status=False) -> PageSession`:
  - Dual-layer offline guard: `context.route("**/*", ...)` with per-page originating-frame isolation on reused contexts (keeping Web Worker coverage while preventing cross-page hijacking/misattribution across concurrent tabs) and clean `unroute` on close, **plus** `route_web_socket("**/*", ...)` so external WebSockets cannot leak.
  - Setup exceptions close any newly created page cleanly (zero leaked pages on reused contexts).
  - **Reused `BrowserContext` note**: `has_touch=True` is a context-creation option and therefore requires passing `E2EBrowserSession` (or creating the shared context via `browser_session.new_context(has_touch=True)`). When reusing an existing `BrowserContext` configured with a non-default `viewport` or `reduced_motion=True`, pass `viewport=None` (or the desired viewport) and `reduced_motion=True` explicitly so `open_page`'s defaults (`VIEWPORT_DESKTOP`, `reduced_motion=False`) do not override context settings.
  - `stub_storage_error=True` (`"getter"`) throws `DOMException("...", "SecurityError")` on `window.localStorage` getter; `stub_storage_error="methods"` throws `SecurityError` on `getItem`/`setItem`/`removeItem`/`clear`/`key`/`length` — injected via `page.add_init_script(...)` so child `<iframe>`s inherit the fault without polluting sibling pages.
  - `PageSession` records `console_errors`, `page_errors`, `blocked_external_urls`, and enforces `assert_no_runtime_errors()`.

### 5.5 DOM, Visual, Accessibility & Opaque-Box Game Helpers
- `assert_html_document_contract(page)`: Verifies `lang="nl"`, UTF-8 `<meta charset>`, responsive `<meta name="viewport">`, non-empty `<title>` and `<meta name="description">`, single `<h1>`, `<header>`, and single `<main>`.
- `assert_no_horizontal_overflow(page, tolerance_px=2)`
- `assert_min_touch_targets(page, selector=..., min_px=44, *, ignore_inline_prose_links=True, subpixel_tolerance=0.5)`: Handles `sr-only` controls (1×1 clipped, `clip-path: inset(50%)`, and legacy `clip: rect(0px, 0px, 0px, 0px)`), `<label>`-wrapped checkboxes/radios, and inline prose links without false positives while strictly failing visible controls `< 44×44px`.
- `find_external_asset_refs_in_html(html_text, source_name="", *, allow_relative_local=False)` & `assert_zero_external_asset_refs_in_html(...)`: HTML5 duplicate-attribute-safe `HTMLParser` scanner checking browser asset-loading sinks (including `<base href>`, media `src`/`srcset`, quoted CSS `url(...)` with spaces, and unclosed `<style>` blocks at EOF) while ignoring `xmlns="http://www.w3.org/2000/svg"`, Dutch meldpunt `<a href>`, `#fragment`, `data:`/`blob:`, and inline JS phishing strings; in standalone mode (`allow_relative_local=False`) flags relative media and CSS `url(...)` consistently.
- `assert_rocva_palette_present(page_or_html)`
- `assert_has_rich_graphics(page, ...)` & `assert_practical_simulation_graphics(page, week=None, level=None)`: Verifies visibly opaque (including ancestor opacity walk) inline `<svg>` with non-zero rendered primitives and/or non-blank `<canvas>` rendering, and rejects passive radio-only MCQ quizzes.
- `assert_no_hover_only_clues(page)`: Flags `title`-only URL/clue leaks (skipping WCAG-required `<iframe title>`) and CSS `:hover`-only descendant/sibling reveals on actually hidden targets (scoped to the hovered container) plus `:hover::before`/`:hover::after` pseudo-element tooltips lacking focus/tap/state fallbacks (while allowing decorative hover opacity polish on already-visible elements and explicit empty `content: ""` pseudo-elements).
- Game & differentiation helpers: `read_game_state(page)`, `assert_game_shell_contract(page, expected_level, expected_week)`, `open_explanation_drawer(page)` (idempotent on both `aria-expanded`/`aria-controls` via `document.getElementById` and `<details><summary>`), `exercise_game_interactions(page, *, week, min_mutations=1, test_reset=True, is_touch=False)`, `probe_certificate_contract(page, *, level, week, score, student_name, klas="", game_title="Praktijkgame")` (always attempts form fill/submit whenever visible & enabled regardless of `score`, returning `unlocked`, `form_visible`, `cert_controls_visible`, `code`, etc.), `collect_level_fingerprint(page, level, week)`, `assert_four_level_differentiation(week, fps)`.

### 5.6 Normative `VerifyCode` Reference (FNV-1a 32-bit UTF-8)
- `normalize_student_name(name)` (uses `.lower()`, NOT `.casefold()`, and collapses `[\s\ufeff]+` for exact ECMAScript U+FEFF BOM whitespace parity).
- `compute_verify_checksum(level, week, score, name)` → 4 uppercase hex digits (`0000`–`FFFF`).
- `generate_verify_code(level, week, score, name)` → `ROCVA-N<level>-W<week>-<score>-<4HEX>`.
- `verify_completion_code(code, name)` → `{"valid": bool, ...}` (strict ASCII `[0-9]` digits matching JS `\d`).
- `VERIFY_CODE_GOLDEN_VECTORS`: 13 cross-verified Python 3.12 ↔ Node.js v22 bit-exact vectors (including leading-zero checksum `ROCVA-N1-W3-100-0C42`, accents, whitespace collapse, `ß`, and XSS payload strings).

### 5.7 Normative Canvas `.imscc` Inspector, Allowlist Checker & 16-Mutation Builder
- `ImsccIssue`, `CanvasHtmlCheckResult`, `ImsccReport`
- `inspect_imscc(zip_path, *, expected_games=None) -> ImsccReport`: 7-phase crash-proof validator enforcing ZIP CRC/deflate integrity (`corrupt_zip_crc` on both stored CRC and deflate stream corruption), root `imsmanifest.xml`, `:canvas_cartridge` selector (`<schema>` + `<resource href="course_settings/canvas_export.txt">` + physical file), per-doc unique `xs:ID`, cross-file referential integrity (`imsmanifest` ↔ `module_meta` ↔ `assignment_groups` ↔ `files_meta` ↔ `assignment_settings` ↔ `wiki_content`), `ContextModuleSubHeader` omitting `<identifierref>`, relative `files_meta.xml` paths without `web_resources/` prefix, `$IMS-CC-FILEBASE$` (including `%2F`-encoded slashes)/`$WIKI_REFERENCE$`/`$CANVAS_OBJECT_REFERENCE$` resolution, Canvas HTML allowlist compliance, and zero-CDN scan of `web_resources/games/*.html`.
- `check_canvas_html_allowlist(html_text, source_name="<canvas html>", *, is_wiki_page=None, allow_document_head=None)`: HTML5 duplicate-attribute-hardened, context-aware `HTMLParser` permitting `<title>`/`<meta>` inside `<head>` of wiki/document pages (while validating `<head>` attributes and banning `<meta http-equiv="refresh">` and `<script>`/`<style>`/`<link>` everywhere), rejecting disallowed body tags, `on*`/internal `data-*` attributes, `javascript:`/`vbscript:`/`data:` URLs across URL attributes (including `<a href>`) and `srcset`, CSS backslash-escaped or control-char-obfuscated `url(...)` and disallowed inline CSS (`box-shadow`, `transform`, `transition`, `animation`, `opacity`, `filter`, `position: fixed|sticky`), and unsafe `<iframe>` `src`/`srcdoc`/`sandbox` tokens.
- `expected_imscc_games(level=None) -> set[str]`, `run_validate_imscc_cli(target_path, root=None, *, timeout=60)`.
- `create_synthetic_imscc(out_path, *, mutation=None, base_url=...)` & `SYNTHETIC_IMSCC_MUTATIONS` (baseline valid + 16 surgical single-defect mutations).

### 5.8 Metadata Decorator & Count Evaluator
- `@e2e_meta(tier, area, features)`: Validates strict `int` (non-`bool`) `tier ∈ 1..4`, `area ∈ A1..A9`, `features ∈ F01..F18` at import time.
- `TIER_COUNT_THRESHOLDS = {1: 45, 2: 45, 3: 12, 4: 8}`, `MIN_TOTAL_TESTS = 110`, `MIN_PER_AREA_TIER12 = 5`.
- `evaluate_count_thresholds(discovered_tests, *, untagged=None) -> dict` (strictly rejects `bool`/`float` tiers into `untagged`).

---

## 6. Feature Area Traceability Matrix (A1–A9 ↔ F01–F16)

| Area | Scope | Mapped Features | Tier 1 / Tier 2 Files |
|---|---|---|---|
| **A1** | Online Portal (`index.html`), 5-Week Navigation, 4 MBO Levels, Repo Hygiene (`.gitignore`, `.nojekyll`), Voortgangspaspoort | F01, F13 | `test_tier1_portal_content.py`, `test_tier2_boundaries_ui.py` |
| **A2** | Dutch Explanations, 3 Pillars, 6 Basisregels, 9 Red Flags (+ AI zero-typos warning), 8-Step Plan, 13 Meldpunten + 5 Tools, 16+ Real Incidents | F05, F13 | `test_tier1_portal_content.py`, `test_tier2_boundaries_ui.py` |
| **A3** | Practical HTML Games — Week 1 (Phishing/Smishing/Quishing/Headers) & Week 2 (Password Crack Lab/2FA/KopieID/RBAC), N1–N4 | F06, F07, F08 | `test_tier1_games_imscc.py`, `test_tier2_boundaries_games_imscc.py` |
| **A4** | Practical HTML Games — Week 3 (Fraude/Voice-Clone/Webshop/Geldezel/Crypto/Deepfake) & Week 4 (Floorplan/BYOD/Ransomware Network), N1–N4 | F06, F09, F10 | `test_tier1_games_imscc.py`, `test_tier2_boundaries_games_imscc.py` |
| **A5** | Practical HTML Games — Week 5 Cyber Response Desk, Non-Shaming Sextortion Routing, ≥80% Certificate & Code, N1–N4 | F04, F06, F11 | `test_tier1_games_imscc.py`, `test_tier2_boundaries_games_imscc.py` |
| **A6** | True 4-Level MBO Differentiation (N1 Entree 1F → N2 2F/A → N3 2F-BPV/B → N4 3F/B–C) | F12 | `test_tier1_portal_content.py`, `test_tier2_boundaries_ui.py` |
| **A7** | ROCvA Visual Craft, Zero-CDN Offline Capability, WCAG/Keyboard/Touch ≥44px/No Hover-Only, `?embed=true`, Web Audio Mute, `SafeStorage` | F02, F03, F06 | `test_tier1_portal_content.py`, `test_tier2_boundaries_ui.py` |
| **A8** | Teacher Hub (`docent.html`), Curriculum Alignment Matrix, Canvas Embed Generator, Verificatiecode-Checker & `README.md` | F04, F14 | `test_tier1_portal_content.py`, `test_tier2_boundaries_ui.py` |
| **A9** | Canvas LMS `.imscc` Exports (Master + 4 Per-Level Archives), `canvas_export.txt`, XSD/`xs:ID`, Referential Integrity, HTML Allowlist, Offline Games, `validate_imscc.py` | F15, F16 | `test_tier1_games_imscc.py`, `test_tier2_boundaries_games_imscc.py` |

---

## 7. 4-Tier Testing Strategy & Mandatory Thresholds

| Tier | Focus | Minimum Floor | Per-Area Requirement |
|---|---|---:|---|
| **Tier 1** | Core Feature Verification (Happy Paths across A1–A9) | **≥ 45** | **≥ 5** in EVERY area `A1`–`A9` |
| **Tier 2** | Boundary, Corner, Negative & Accessibility/Offline/IMSCC Fault Cases | **≥ 45** | **≥ 5** in EVERY area `A1`–`A9` |
| **Tier 3** | Cross-Feature Pairwise Interactions (`test_tier3_pairwise.py`) | **≥ 12** (target 14) | Cross-cutting across A1–A9 |
| **Tier 4** | Full Real-World MBO Student, Teacher, Chromebook, iPad & Canvas Workflows (`test_tier4_scenarios.py`) | **≥ 8** | End-to-end multi-step workloads |
| **Total** | Full Opaque-Box E2E Suite (excluding `test_harness_selftest.py`) | **≥ 110** | Zero untagged or skipped tests |

---

## 8. Harness Self-Test Workflow & Troubleshooting

- **Always run `--self-test` after modifying any E2E harness or test file**:
  `python3 tests/e2e/run_e2e.py --self-test -v` validates all syntax/imports and proves via isolated `tempfile.TemporaryDirectory()` fixtures that EVERY helper passes on compliant inputs and fails loudly on broken inputs (including all 16 `.imscc` mutations, dual-layer HTTP+WebSocket offline blocking, `SecurityError` getter/method stubs inside iframes, and 4-level clone rejection).
- **Synthetic Fixture Testing (`--root`)**: Pass `--root /tmp/<fixture_dir>` (or export `CYBER_E2E_ROOT`) to run any Tier 1–4 test against a controlled pass/fail fixture checkout without modifying the real repository.
- **Offline Guard Diagnostics**: If `assert_no_runtime_errors()` reports `Blocked N external network request(s)`, inspect the listed URLs — every standalone game and portal asset MUST be served from `127.0.0.1` or inline `data:`/`blob:`.
- **No Port Collisions**: `StaticSiteServer` binds `127.0.0.1:0` so multiple test processes or parallel workers can run concurrently without port conflicts.
