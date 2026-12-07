# E2E Test Infrastructure — Cyber Awareness MBO (Niveaus 1–4, 5-Weekse Complete Lessenserie)

## 1. Purpose & Opaque-Box Testing Strategy

This repository maintains an **independent, opaque-box End-to-End (E2E) test suite** under `tests/e2e/` that validates the complete 5-week Dutch Cyber Awareness MBO lesson series (**Niveaus 1–4**, **20 practical interactive HTML games**, **20 standalone complete 5-phase lessons with interactive WebGL1/Canvas2D 3D instructional models, Motion-Video Studio & pre-rendered `.mp4`/`.webm`/`.vtt` clips**, **ElevenLabs voice-cloning CLI + honest fallback narration**, **online learning portal**, **teacher hub**, and **5 Canvas LMS `.imscc` exports**) strictly from user requirements and public interface contracts.

### Core Integrity Principles
- **Strict Opaque-Box Purity**: All tests derive exclusively from `.agents/teamwork/ORIGINAL_REQUEST.md`, `PROJECT.md` (§ Feature Inventory `F01`–`F27` & § Interface Contracts §§1–7), and authoritative Dutch curriculum / Instructure Canvas LMS specifications. Tests NEVER read, list, grep, or import internal `src/`, `tests/unit/`, or `scripts/` implementation files (documented CLIs such as `scripts/validate_imscc.py`, `scripts/build_imscc.py`, `scripts/build_lessons.py`, `scripts/build_media.py`, and `scripts/generate_elevenlabs_audio.py` are invoked strictly as black-box subprocesses).
- **Zero Cheating / Zero Rubber-Stamping**: Every test executes real headless Chromium browser interactions (including WebGL1 `gl.readPixels()` and Canvas2D `ctx.getImageData()` pixel verification, live HTML5 `<video>` frame decode & HTTP `206` seeking), real HTTP/WebSocket network interception, real `localStorage` / WebGL / `speechSynthesis` fault injection, real ZIP/XML/HTML-allowlist inspection, or real CLI subprocesses with strict assertions. Skipped tests (`0` allowed) and empty selections (`0` tests run) are treated as hard failures by `run_e2e.py`.
- **Zero Import Side Effects**: Importing `tests/e2e/helpers.py` or any `tests/e2e/test_*.py` module performs **zero file I/O**, **zero network I/O**, **zero third-party `av`/`PIL` imports**, and **zero browser launches** (`playwright.sync_api` is imported lazily when `E2EBrowserSession.start()` runs). Pure-archive / CLI tests launch zero Chromium instances.
- **Tier 5 Boundary**: Deep white-box answer-key and internal fuzzing tests belong to M7/M14 Phase 2 (Tier 5 Adversarial Hardening). Tiers 1–4 verify live interactive state mutations, 3D dual-renderer rendering/orbit/hotspots, Motion-Video Studio & real `.mp4`/`.webm`/`.vtt` playback, ElevenLabs API v1 contract & honest fallback badges, 4-level differentiation, contracted `Certificate.show` pass gating (`79%` vs `80%`), cross-surface `SafeStorage` flows, institutional ROC van Amsterdam branding, and full Canvas `.imscc` integrity strictly through public contracts.

---

## 2. Runtime Stack & Prerequisites (Zero `pip install`)

| Component | Requirement / Verified Environment |
|---|---|
| **Python** | Python `3.12+` standard library ONLY in `helpers.py` & Tier 1–4 test modules (`http.server`, `http`, `datetime`, `email.utils`, `struct`, `threading`, `urllib.parse`, `unittest`, `argparse`, `pathlib`, `re`, `json`, `zipfile`, `zlib`, `xml.etree.ElementTree`, `html.parser`, `dataclasses`, `subprocess`, `functools`, `fnmatch`, `importlib`, `hashlib`) |
| **Browser Automation** | Pre-installed `playwright.sync_api` + headless Chromium in `/opt/ms-playwright` (`PLAYWRIGHT_BROWSERS_PATH`) with built-in SwiftShader WebGL1 and H.264/AAC + VP9/Opus `<video>` decode |
| **Self-Test Media Generation** | Lazy in-method `av` (PyAV) + `PIL` (Pillow) used strictly inside `test_harness_selftest.py`'s video playback self-test method body (zero top-level import, zero `numpy`) |
| **External Network** | **NONE required** — all browser tests serve local files over loopback `127.0.0.1:0` with RFC 9110 Range `206` support and enforce a strict dual-layer HTTP + WebSocket offline guard; ElevenLabs API v1 CLI tests run against an ephemeral local `127.0.0.1:0` mock server |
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
        ├── helpers.py                                 # Unified public E2E harness, RFC 9110 Range server, 3D/video probes, VerifyCode, IMSCC inspector
        ├── run_e2e.py                                 # Executable CLI runner, discovery, count verifier
        ├── test_harness_selftest.py                   # 17 synthetic positive/negative harness self-tests (excluded from T1-T4 counts)
        ├── test_tier1_portal_content.py               # Baseline Tier 1: A1, A2, A6, A7, A8 (frozen)
        ├── test_tier1_games_imscc.py                  # Baseline Tier 1: A3, A4, A5, A9 (frozen)
        ├── test_tier2_boundaries_ui.py                # Baseline Tier 2: A1, A2, A6, A7, A8 boundaries/edge/negative (frozen)
        ├── test_tier2_boundaries_games_imscc.py       # Baseline Tier 2: A3, A4, A5, A9 boundaries/edge/negative (frozen)
        ├── test_tier3_pairwise.py                     # Baseline Tier 3: Cross-feature pairwise interactions (frozen)
        ├── test_tier4_scenarios.py                    # Baseline Tier 4: End-to-end MBO workloads (frozen)
        └── test_r4_lessons_3d_video.py                # Round 4 Tiers 1–4: 32 opaque-box tests (Complete Lessons, 3D, Video, ElevenLabs, R4 IMSCC)
```

---

## 4. Exact CLI Commands (`tests/e2e/run_e2e.py`)

Run from the repository root (or any working directory):

```bash
# 1. Verify harness integrity (17/17 self-tests) + syntax/import check across all tests/e2e/*.py
python3 tests/e2e/run_e2e.py --self-test --verify-counts -v

# 2. Scoped self-test or Round 4 only execution
python3 tests/e2e/run_e2e.py --self-test --scope "test_r4_*.py" -v
python3 tests/e2e/run_e2e.py --all --scope "test_tier*.py" -v
python3 tests/e2e/run_e2e.py --all --scope "test_r4_*.py" -v

# 3. List discovered Tier 1-4 tests & Tier x Area matrix (no browsers launched)
python3 tests/e2e/run_e2e.py --list --all
python3 tests/e2e/run_e2e.py --list --all --scope "test_r4_*.py"

# 4. Execute E2E test tiers against the repository (or a synthetic checkout via --root)
python3 tests/e2e/run_e2e.py --tier 1 -v
python3 tests/e2e/run_e2e.py --tier 2 -v
python3 tests/e2e/run_e2e.py --tier 3 -v
python3 tests/e2e/run_e2e.py --tier 4 -v
python3 tests/e2e/run_e2e.py --all --root /tmp/synthetic-checkout -v
```

### CLI Flag Reference & Exit Codes

| Flag | Description |
|---|---|
| `--tier {1,2,3,4}` | Select one or more tiers (repeatable). Executes tests unless combined with `--list`. |
| `--all` | Select all 4 tiers (`1, 2, 3, 4`). |
| `--self-test` | Compiles (in-memory, zero `.pyc` writes) & imports scoped `tests/e2e/*.py` and runs all 17 tests in `test_harness_selftest.py`. Exits `1` immediately if `--scope` matches `0` files. |
| `--verify-counts` | Audits ALL `tests/e2e/test_*.py` (strictly excluding `test_harness_selftest.py`) against Tier 1–4 & A1–A9 floors. |
| `--list` | Prints Tier × Area A1–A9 matrix and test IDs without running browser tests. |
| `--area {A1..A9}` | Filters Tier 1–4 listing/execution to specified feature area(s) (repeatable). |
| `--scope GLOB` | Glob matched via `fnmatch` on filename (e.g., `"test_r4_*.py"`, `"test_tier*.py"`). |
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
- `LEVELS = (1, 2, 3, 4)`, `WEEKS = (1, 2, 3, 4, 5)`, `PHASES = (1, 2, 3, 4, 5)`, `MODEL3D_STEPS = (1, 2, 3, 4, 5)`.
- `WEEK_SLUGS = {1: "phishing", 2: "accounts", 3: "fraude-ai", 4: "ransomware-netwerk", 5: "crisis-examen"}`.
- `GAME_PATHS`: Exact 20 canonical paths `(level, week) -> "games/n<L>-w<W>-<slug>.html"` (frozen).
- `LESSON_PATHS`: Exact 20 canonical Round 4 paths `(level, week) -> "lessons/n<L>-w<W>-les.html"`.
- `MEDIA_VIDEO_PATHS`: Exact 5×3=15 weekly media paths `week -> {"mp4": ..., "webm": ..., "vtt": ...}` (`MAX_MEDIA_TOTAL_BYTES = 6 * 1024 * 1024`).
- `NARRATION_MANIFEST_PATH = "assets/audio/narration-manifest.json"`, `VALID_VOICE_SOURCES`, `VALID_3D_RENDERERS`.
- `IMSCC_FILES`: Exact 5 canonical paths under `canvas-export/` (master + `niveau-1..4`).
- `VIEWPORT_DESKTOP` (`1366×768`), `VIEWPORT_IPAD` (`768×1024`), `VIEWPORT_IPAD_LANDSCAPE` (`1024×768`).
- `ROCVA_COLORS`: `#ED1A3B`, `#C8102E`, `#1B1918`, `#F4F5F7`, `#FFFFFF`, `#DCE2EA`, plus semantic palette tokens (ROC van Amsterdam — all MBO colleges).
- `STORAGE_KEY = "rocva_cyber_v1"`, `PASS_THRESHOLD = 80`.
- `DOM_SELECTORS`: Unified selector registry with `"portal"` (extended with `launch_lesson`, `lesson_progress_badge`), `"docent"` / `"teacher"` alias (extended with `embed_target`, `lesplannen_section`, `plan_level`, `plan_week`, `teacher_plan_view`, `print_lesson_plan`, `elevenlabs_section`, `elevenlabs_status`), `"game"`, `"embed"`, and `"lesson"` (`root`, `level`, `week`, `phase_nav`, `phase_btn`, `phase_panel`, `opener_option`, `model3d_*`, `hotspot_id`, `video_*`, `voice_source_badge`, `case_dossier`, `checklist_root`, `print_naslagkaart`, `launch_game`, `reflection_*`).
- Validated selector builders: `sel_level`, `sel_week`, `sel_tab`, `sel_launch`, `sel_launch_lesson`, `sel_lesson_progress`, `sel_lesson_launch_game`, `sel_phase_btn`, `sel_phase_panel`, `sel_model3d_step`, `sel_hotspot`.

### 5.2 Authoritative Dutch Curriculum Dataset & Matcher
- `EXPECTED_CURRICULUM_FACTS`: Regex-powered dataset covering the 3 pillars (`Herkennen`, `Voorkomen`, `Handelen/Melden`), 6 Basisregels, 9 Red Flags, mandatory NCSC AI zero-typos phishing warning (+ forbidden outdated myths), 8 Incident Steps, all 13 Dutch meldpunten + 5 supporting Dutch tools (`KopieID`, `Publicroam`, `No More Ransom`, `AP 72 uur`, `ChangeYourGame`), forbidden non-Dutch agencies (`911`, `Action Fraud`, `FTC`, `IC3`), all 20 verified real-world incidents (F05 minimum `16`), MBO Raad 3.1 / DigComp 3.0 / SBB `K0022`/`K0023` / Burgerschap 2027 frameworks, and non-shaming trauma-informed sextortion criteria.
- `WEEK_LEVEL_EXPECTATIONS`, `match_curriculum_items(...)`, `find_victim_blaming_phrases(text)`.

### 5.3 Ephemeral Static Server (`StaticSiteServer`) with RFC 9110 Range `206`/`416`
- `StaticSiteServer(root=None)`: Context manager binding `ThreadingHTTPServer(("127.0.0.1", 0), ...)` with `daemon_threads=True`, `allow_reuse_address=True`, quiet logging, `Accept-Ranges: bytes`, `Cache-Control: no-store, max-age=0`, accurate `Content-Length`, HTTP `200` HTML directory listings preserved (e.g., `server.url("games/")`), and explicit MIME mappings for `.mp4` (`video/mp4`), `.webm` (`video/webm`), `.vtt` (`text/vtt; charset=utf-8`), `.mp3` (`audio/mpeg`), `.ogg`, `.wav`, `.json` (`application/json; charset=utf-8`), `.svg`, `.imscc`, etc.
- Full RFC 9110 §14 byte-range support on `GET` and `HEAD`:
  - Single closed range `bytes=start-end` (with end clamping), open-ended `bytes=start-`, suffix `bytes=-N` (with oversized suffix clamping) → `206 Partial Content` + `Content-Range: bytes <start>-<end>/<size>`.
  - Out-of-bounds, inverted, zero-suffix, malformed `bytes=`, or range against 0-byte files → `416 Range Not Satisfiable` + `Content-Range: bytes */<size>` + `Content-Length: 0`.
  - Unknown range units (e.g., `items=0-5`) and valid multi-range headers → RFC 9110 §14.2 `200 OK` full-body fallback.
- Thread-safe request inspection: `.request_log` (list of `{method, path, range, status, content_range, length}`) and `.clear_request_log()`.

### 5.4 Playwright Browser Harness, Dual-Layer Offline Guard & Fault Stubs
- `is_allowed_offline_url(url, *, allow_file_scheme=False) -> bool`
- `E2EBrowserSession(headless=True)`
- `stub_webgl_unavailable_script() -> str`: Disables `webgl`/`experimental-webgl`/`webgl2` while keeping Canvas2D intact.
- `stub_speech_synthesis_unavailable_script() -> str`: Cleanly removes getter-only `window.speechSynthesis` / `Window.prototype.speechSynthesis` (with `Object.defineProperty` fallback) so `'speechSynthesis' in window === false`.
- `open_page(context_or_session, url, *, block_external=True, stub_storage_error=False, stub_webgl_unavailable=False, stub_no_speech=False, reduced_motion=False, has_touch=False, viewport=VIEWPORT_DESKTOP, wait_until="load", timeout=15000, allow_file_scheme=False, allow_error_status=False) -> PageSession`:
  - Dual-layer HTTP + WebSocket offline guard, media prefetch abort guard (`resource_type == "media"` ignored in transient loopback retry tracking so Chromium `<video preload="metadata">` aborts never trigger false reloads), `SecurityError` storage stubs, WebGL/speech stubs, and strict `assert_no_runtime_errors()`.

### 5.5 DOM, Visual, Accessibility, Branding & Round 4 3D/Video Probes
- `assert_html_document_contract`, `assert_no_horizontal_overflow`, `assert_min_touch_targets` (audits `data-launch-lesson` and `data-lesson-launch-game`), `find_external_asset_refs_in_html`, `assert_zero_external_asset_refs_in_html`, `assert_rocva_palette_present`, `assert_has_rich_graphics` (supports both Canvas2D and WebGL via offscreen `drawImage`), `assert_practical_simulation_graphics`, `assert_no_hover_only_clues`.
- Institutional branding & media helpers:
  - `find_westpoort_refs(root_or_text=None, source_name="<input>") -> list[str]` & `assert_zero_westpoort(root_or_text=None, source_name="<input>") -> None`: Scans `str`, Playwright `Page`, single file / `.imscc`, or public root directory (pruning `.git/`, `.agents/`, `tests/`, `src/`, `scripts/`, and repo meta docs to preserve 100% opaque-box purity while auditing all public deliverables and `.imscc` archives).
  - `inspect_mp4_faststart(path) -> dict`: Pure-stdlib ISO BMFF box parser confirming `ftyp`, `moov`, `mdat`, and `moov_offset < mdat_offset`.
- Round 4 interactive probes:
  - `probe_3d_stage(page, ...) -> dict`: Native WebGL `gl.readPixels()` verification when `data-model3d-renderer="webgl"` AND native Canvas2D `ctx.getImageData()` verification when `data-model3d-renderer="canvas2d"` (plus `preserve_drawing_buffer` via `gl.getContextAttributes().preserveDrawingBuffer` required for `context_matches_renderer` on WebGL, and offscreen `drawImage` cross-check), smart `elementFromPoint`-verified mouse drag orbit camera + pixel diff, zoom (`<button>`, container, `<input type="range">`, and keyboard `+`/`-` excluding `stageEl`), non-mutating keyboard focus (`ArrowRight`/`+`/`-`/`R`/`3`), `visible_hotspot_count` + 5 visible `<button>` hotspots (`>=44px`, clamped in stage bounds), and 5-step callout + pixel sync.
  - `probe_video_studio(page, ...) -> dict`: Verifies 16:9 `[data-video-canvas]` multi-color render, play/pause, scene prev/next pixel + caption diff, scrubber (requiring observable canvas/caption state mutation), speed (`<select>`, cycle `<button>`, or multi-button group), captions (including `opacity` visibility) & transcript toggles, and honest `[data-voice-source-badge]` (`data-voice-source`).
  - `probe_video_playback(page, video_selector="video", *, server=None, ...) -> dict`: Verifies real HTML5 `<video>` decode (`ready_state >= 2`, `video_width > 0`, `duration > 0`), rAF-synchronized initial/played/seeked frame render via offscreen `drawImage`, muted `play()` (including short videos reaching `ended`), distinct bounded seek + non-`.vtt` HTTP `206` status verification (scoped to current `<video>`), fast corrupt `<source>`/`NETWORK_NO_SOURCE` detection, and Dutch WebVTT text-track cues.
- Game & differentiation helpers: `read_game_state`, `assert_game_shell_contract`, `open_explanation_drawer`, `exercise_game_interactions`, `probe_certificate_contract`, `collect_level_fingerprint`, `assert_four_level_differentiation`.

### 5.6 Normative `VerifyCode` Reference (FNV-1a 32-bit UTF-8)
- `VERIFY_CODE_SALT = "ROCVA_CYBER_MBO_2026"`, `normalize_student_name`, `compute_verify_checksum`, `generate_verify_code`, `verify_completion_code`, `VERIFY_CODE_GOLDEN_VECTORS` (13 bit-exact vectors).

### 5.7 Normative Canvas `.imscc` Inspector, Media Allowlist & Synthetic Builders
- `ImsccIssue`, `CanvasHtmlCheckResult` (extended with `video_tags`, `media_srcs`, `track_srcs`), `ImsccReport` (extended with `bundled_lessons`, `bundled_media`, `wiki_iframe_srcs`, `all_iframe_srcs`, `video_tags`, `media_srcs`, `track_srcs`; `iframe_srcs` remains assignment-only for backward compatibility with baseline Tier 3 parity).
- `check_canvas_html_allowlist(...)`: Validates Canvas allowlist including `<video>`, `<source>`, `<track>` allowlisted attributes (`CANVAS_ALLOWED_VIDEO_ATTRS`, `CANVAS_ALLOWED_SOURCE_ATTRS`, `CANVAS_ALLOWED_TRACK_ATTRS`), rejecting `autoplay`, `controlslist`, `disablepictureinpicture`, `on*`, and invalid URL schemes (`ftp:`/`file:`/`javascript:`/`vbscript:`/`data:`).
- `check_strict_r4_canvas_html(...)`: Enforces `check_canvas_html_allowlist` PLUS Round 4 `STRICT_122_CANVAS_CSS` rules (zero `font-weight` inline CSS, zero `rel` on `<a>`, zero `sandbox` on `<iframe>`, explicit `scope="col"|"row"` on every `<th>`).
- `inspect_imscc(zip_path, *, expected_games=None, expected_lessons=None, expected_media=None) -> ImsccReport`: Full 7-phase validator enforcing zero `Attachment` items referencing `web_resources/lessons/*.html` (`lesson_as_attachment`), Phase 7 zero-CDN scan (`allow_relative_local=False`) on both `web_resources/games/*.html` AND `web_resources/lessons/*.html` (`external_asset_in_lesson`), non-empty binary media checks (`empty_media_file`), and `.vtt` UTF-8 + `WEBVTT` header checks (`invalid_vtt_file`) without ever decoding binary video as UTF-8.
- `expected_imscc_games(level=None)`, `expected_imscc_lessons(level=None)`, `expected_imscc_media(weeks=None)`, `run_validate_imscc_cli(target_path, root=None)`.
- `SYNTHETIC_IMSCC_MUTATIONS` (exact 16 baseline mutations, unchanged) + `create_synthetic_imscc(...)` AND `SYNTHETIC_R4_IMSCC_MUTATIONS` (6 Round 4 mutations: `external_cdn_in_lesson`, `lesson_as_attachment`, `broken_media_filebase_link`, `disallowed_video_attr`, `invalid_vtt_header`, `westpoort_in_wiki`) + `create_synthetic_r4_imscc(...)`.

### 5.8 Metadata Decorator & Count Evaluator
- `@e2e_meta(tier, area, features)`: Validates strict `int` (non-`bool`) `tier ∈ 1..4`, `area ∈ A1..A9`, `features ∈ VALID_FEATURES` (`F01`–`F27`) at import time.
- Baseline floors preserved unchanged: `TIER_COUNT_THRESHOLDS = {1: 45, 2: 45, 3: 12, 4: 8}`, `MIN_TOTAL_TESTS = 110`, `MIN_PER_AREA_TIER12 = 5`.
- Round 4 module floors exported: `R4_TIER_THRESHOLDS = {1: 10, 2: 10, 3: 4, 4: 4}`, `R4_MIN_TOTAL_TESTS = 28` (actual delivered in `test_r4_lessons_3d_video.py`: **32** tests → **159** combined total).

---

## 6. Feature Area Traceability Matrix (A1–A9 ↔ F01–F27)

| Area | Scope | Mapped Features | Test Files |
|---|---|---|---|
| **A1** | Online Portal (`index.html`), 5-Week Navigation, Lesson Launchers & Progress Badges, 4 MBO Levels, Repo Hygiene, Voortgangspaspoort | F01, F13, F24 | `test_tier1_portal_content.py`, `test_tier2_boundaries_ui.py`, `test_r4_lessons_3d_video.py` |
| **A2** | Dutch Explanations, Case Dossiers, Timelines, Checklists, Printable Naslagkaart, 6 Basisregels, 9 Red Flags, 13 Meldpunten, 20 Incidents | F05, F13, F19, F23 | `test_tier1_portal_content.py`, `test_tier2_boundaries_ui.py`, `test_r4_lessons_3d_video.py` |
| **A3** | Week 1 & Week 2 Practical HTML Games + Complete Lessons (3D WebGL1/Canvas2D Models & Motion-Video Studio) | F06, F07, F08, F21, F22, F23 | `test_tier1_games_imscc.py`, `test_tier2_boundaries_games_imscc.py`, `test_r4_lessons_3d_video.py` |
| **A4** | Week 3 & Week 4 Practical HTML Games + Complete Lessons (W3–W5 3D Distinct Models & Pre-Rendered `.mp4`/`.webm`/`.vtt` HTTP `206` Media) | F06, F09, F10, F21, F22, F23 | `test_tier1_games_imscc.py`, `test_tier2_boundaries_games_imscc.py`, `test_r4_lessons_3d_video.py` |
| **A5** | Week 5 Cyber Response Desk, Trauma-Informed Sextortion Care, Fase 4 Game Bridge, Fase 5 Reflection & Canvas Code Copy | F03, F04, F06, F11, F19, F23 | `test_tier1_games_imscc.py`, `test_tier2_boundaries_games_imscc.py`, `test_r4_lessons_3d_video.py` |
| **A6** | True 4-Level MBO Differentiation Across Games & Complete Lessons (N1 1F ≤12w/zin → N4 3F) | F12, F19, F23 | `test_tier1_portal_content.py`, `test_tier2_boundaries_ui.py`, `test_r4_lessons_3d_video.py` |
| **A7** | ROC van Amsterdam Branding (0 legacy campus leaks), Zero-CDN Offline (`file://`), WCAG/Touch ≥44px/Reduced Motion, ElevenLabs CLI + Honest Narration Badge | F02, F03, F06, F20, F23 | `test_tier1_portal_content.py`, `test_tier2_boundaries_ui.py`, `test_r4_lessons_3d_video.py` |
| **A8** | Teacher Hub (`docent.html`), Docentenlesplannen & Print, ElevenLabs Guide, Dual Embed Generator (`game`/`lesson`), Code Verifier & `README.md` | F04, F14, F20, F24 | `test_tier1_portal_content.py`, `test_tier2_boundaries_ui.py`, `test_r4_lessons_3d_video.py` |
| **A9** | Canvas LMS `.imscc` Exports (Master + 4 Per-Level: 45/15 Wiki Pages, Bundled Games + Lessons + Media, `STRICT_122_CANVAS_CSS`, `validate_imscc.py`) | F15, F16, F25 | `test_tier1_games_imscc.py`, `test_tier2_boundaries_games_imscc.py`, `test_r4_lessons_3d_video.py` |

---

## 7. 4-Tier Testing Strategy & Combined Thresholds

| Tier | Focus | Baseline Floor | Round 4 Floor | Delivered Combined |
|---|---|---:|---:|---:|
| **Tier 1** | Core Feature Verification (Happy Paths across A1–A9) | ≥ 45 (`≥5`/area) | ≥ 10 (`test_r4_*`) | **63** (51 + 12) |
| **Tier 2** | Boundary, Corner, Negative & Fault Cases | ≥ 45 (`≥5`/area) | ≥ 10 (`test_r4_*`) | **65** (53 + 12) |
| **Tier 3** | Cross-Feature Pairwise Interactions | ≥ 12 | ≥ 4 (`test_r4_*`) | **18** (14 + 4) |
| **Tier 4** | End-to-End Real-World MBO Student, iPad, Teacher & Canvas Workflows | ≥ 8 | ≥ 4 (`test_r4_*`) | **13** (9 + 4) |
| **Total** | Full Opaque-Box E2E Suite (excluding 17 self-tests) | **≥ 110** | **≥ 28** | **159** (127 + 32) |

---

## 8. Harness Self-Test Workflow & Troubleshooting

- **Always run `--self-test --verify-counts` after modifying any E2E harness or test file**:
  `python3 tests/e2e/run_e2e.py --self-test --verify-counts -v` validates syntax/imports across all 11 files in `tests/e2e/`, verifies all 159 discovered tests meet Tier × Area thresholds, and proves via isolated `tempfile.TemporaryDirectory()` fixtures that EVERY helper passes on compliant inputs and fails loudly on broken inputs (`17/17` self-tests: RFC 9110 Range `206`/`416`/`HEAD`, all 16 baseline + 6 Round 4 `.imscc` mutations, dual-renderer WebGL1 `gl.readPixels` & Canvas2D `getImageData` 3D probes, Video Studio + real PyAV MP4/VTT `206` playback, WebGL & `speechSynthesis` fault stubs, dual-layer HTTP+WebSocket offline guard, `SecurityError` storage stubs, and 4-level clone rejection).
- **Synthetic Fixture Testing (`--root`)**: Pass `--root /tmp/<fixture_dir>` (or export `CYBER_E2E_ROOT`) to run any Tier 1–4 test against a controlled pass/fail fixture checkout without modifying the real repository.
- **No Port Collisions**: `StaticSiteServer` binds `127.0.0.1:0` so multiple test processes or parallel workers can run concurrently without port conflicts.
