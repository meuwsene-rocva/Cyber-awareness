# E2E Test Suite Ready — Cyber Awareness MBO (Niveaus 1–4, 5-Weekse Lessenserie)

- **Status:** `READY FOR M7 PHASE 1 ACCEPTANCE`
- **Published (UTC):** `2026-12-02T18:59:00Z`
- **Feature:** `F17` — Independent Opaque-Box 4-Tier E2E Test Suite
- **Authoritative References:** [TEST_INFRA.md](TEST_INFRA.md) | [PROJECT.md](PROJECT.md) | `.agents/teamwork/ORIGINAL_REQUEST.md`
- **Opaque-Box & Forensic Integrity Certification:**
  - **Strict Opaque-Box Purity:** `0` reads/imports of `src/`, `0` `tests.unit` coupling, `0` `scripts/build_games` coupling, lazy Playwright import verified via `sys.addaudithook` (`playwright=[]`, `src=[]`, `unexpected_io=[]`).
  - **Zero Cheating / Zero Shortcuts:** `0` `@unittest.skip` / `SkipTest`, `0` `@unittest.expectedFailure`, `0` untagged tests, `0` duplicate test IDs (`127/127` unique), `0` tautologies, `0` bare `except:`, `1,529` transitive assertions across Tiers 1–4.
  - **Unanimous 5/5 Strict AND Gate Clearances:**
    - **Phase E2E-1 (Harness, Fixtures, CLI Runner, 13-Probe Self-Test & `TEST_INFRA.md`):** 5/5 PASS (`reviewer_e2e1_primary_r3r` APPROVE, `reviewer_e2e1_secondary_r3r` APPROVE, `challenger_e2e1_browser_r3r` APPROVE, `challenger_e2e1_imscc_r3r` APPROVE, `auditor_e2e1_r3r` CLEAN).
    - **Phase E2E-2 (Tiers 1 & 2 — 104 Tests across A1–A9):** 5/5 PASS (`reviewer_e2e2_primary_r3` APPROVE, `reviewer_e2e2_secondary_r3` APPROVE, `challenger_e2e2_portal_r3` APPROVE [55/55 + 15/15], `challenger_e2e2_games_r3` APPROVE [49/49 + 13/13 zero-browser A9 + 14/14], `auditor_e2e2_r3` CLEAN).
    - **Phase E2E-3 & Final Full-Track Integration Gate (Tiers 3 & 4 — 23 Tests → 127 Total):** 5/5 PASS (`reviewer_e2e3_primary_r4` APPROVE, `reviewer_e2e3_secondary_r4` APPROVE, `challenger_e2e3_tier3_r4` APPROVE [14/14 + 2/2 zero-Chromium pure-archive + red-team], `challenger_e2e3_tier4_r4` APPROVE [9/9 + 10/10 red-team], `auditor_e2e3_r4` CLEAN [`intermediate track audit`, 127/127 AST-audited, 9/9 prior E2E-1/E2E-2 files bit-for-bit SHA-256 immutable]).

---

## 1. Canonical Runner Commands (`tests/e2e/run_e2e.py`)

Execute from the repository root `/home/antigravity/meuwsene-rocva/Cyber-awareness`:

```bash
# 1. Pre-flight harness self-test (13/13) & Tier 1-4 count threshold gate (127 tests)
python3 tests/e2e/run_e2e.py --self-test --verify-counts -v

# 2. Full discovery & Tier x Area matrix inspection (zero browser launches)
python3 tests/e2e/run_e2e.py --list --all

# 3. Sequential M7 Phase 1 tier execution (mandatory order: Tier 1 -> 2 -> 3 -> 4)
python3 tests/e2e/run_e2e.py --tier 1 -v
python3 tests/e2e/run_e2e.py --tier 2 -v
python3 tests/e2e/run_e2e.py --tier 3 -v
python3 tests/e2e/run_e2e.py --tier 4 -v

# 4. Full combined acceptance regression run (all 127 tests across Tiers 1-4)
python3 tests/e2e/run_e2e.py --all -v

# 5. Diagnostic / targeted execution flags
python3 tests/e2e/run_e2e.py --all -v --failfast
python3 tests/e2e/run_e2e.py --tier 1 --tier 2 --area A3 --area A9 -v
python3 tests/e2e/run_e2e.py --all --root /path/to/checkout -v
```

---

## 2. Verified Tier 1–4 × Area A1–A9 Counts & File Inventory

### 2.1 Verbatim `run_e2e.py --verify-counts` Matrix (`exit 0`)

```text
=== E2E Tier 1-4 Count Threshold Verification ===
Tier   |   A1 |   A2 |   A3 |   A4 |   A5 |   A6 |   A7 |   A8 |   A9 |  Total |           Status
-------+------+------+------+------+------+------+------+------+------+--------+-----------------
Tier 1 |    5 |    5 |    6 |    6 |    6 |    6 |    6 |    5 |    6 |     51 |    [PASS] (>=45)
Tier 2 |    5 |    5 |    6 |    6 |    6 |    6 |    6 |    6 |    7 |     53 |    [PASS] (>=45)
Tier 3 |    1 |    2 |    1 |    1 |    2 |    1 |    1 |    2 |    3 |     14 |    [PASS] (>=12)
Tier 4 |    1 |    1 |    1 |    1 |    1 |    1 |    1 |    1 |    1 |      9 |     [PASS] (>=8)
-------+------+------+------+------+------+------+------+------+------+--------+-----------------
Total  |   12 |   13 |   14 |   14 |   15 |   14 |   14 |   14 |   17 |    127 |   [PASS] (>=110)

All Tier 1-4 and per-area A1-A9 count thresholds PASSED.
```

### 2.2 Complete Test File Inventory (`tests/e2e/`)

| File | Tier / Role | Areas Covered | Tests | Status |
|---|---|---|---:|---|
| `tests/e2e/test_tier1_portal_content.py` | Tier 1 — Core Portal, Curriculum, 4-Level, Visual/A11y, Teacher Hub | `A1=5, A2=5, A6=6, A7=6, A8=5` | **27** | PASS |
| `tests/e2e/test_tier1_games_imscc.py` | Tier 1 — Core Practical Games (W1–W5, N1–N4) & Canvas `.imscc` | `A3=6, A4=6, A5=6, A9=6` | **24** | PASS |
| `tests/e2e/test_tier2_boundaries_ui.py` | Tier 2 — Boundaries, Edge Cases, A11y/Offline & Teacher Hub Negatives | `A1=5, A2=5, A6=6, A7=6, A8=6` | **28** | PASS |
| `tests/e2e/test_tier2_boundaries_games_imscc.py` | Tier 2 — Game Boundaries (`79%` vs `80%`, Reset, XSS, Iframe `SecurityError`) & 16 `.imscc` Mutations | `A3=6, A4=6, A5=6, A9=7` | **25** | PASS |
| `tests/e2e/test_tier3_pairwise.py` | Tier 3 — Cross-Feature Pairwise Interactions (14 Seams; Pure-Archive #10 & #14 Zero-Chromium) | `A1`–`A9` (all 9 covered) | **14** | PASS |
| `tests/e2e/test_tier4_scenarios.py` | Tier 4 — Realistic Multi-Step MBO Student/Teacher/Chromebook/iPad/Canvas Workflows (`S1`–`S9`) | `A1`–`A9` (`1` each) | **9** | PASS |
| **Tiers 1–4 Grand Total** | **Opaque-Box Acceptance Suite** | **All `A1`–`A9` ≥ 12** | **127** | **PASS (`≥110`)** |
| `tests/e2e/test_harness_selftest.py` | Harness Self-Test (excluded from T1–T4 totals; run via `--self-test`) | Harness unit & Playwright probes | 13 | PASS (`13/13`) |

---

## 3. Feature `F01`–`F16` Traceability Checklist

*(Counts computed directly from `tests.e2e.run_e2e.discover_e2e_tests(scope=None)` — **16/16** product features traced across **ALL 4 Tiers**, `0` missing, `0` unassigned.)*

| Feature | Description (`PROJECT.md`) | Owning Milestone(s) | Primary Area(s) | Tier 1 | Tier 2 | Tier 3 | Tier 4 | Total | Verified Public Contract Summary |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| **F01** | Repo Hygiene & Static GitHub Pages Foundation | M1 | A1 | 1 | 1 | 2 | 1 | **5** | `.gitignore` actively excludes `.agents/` & cache files; `.nojekyll` present at root; relative same-origin static hosting works cleanly. |
| **F02** | ROCvA MBO College Westpoort Design System | M1 | A7 | 7 | 8 | 4 | 3 | **22** | `#ED1A3B`/`#1B1918`/`#F4F5F7`/`#FFFFFF` palette, inline SVG/Canvas rich graphics, WCAG 2.1 AA, keyboard focus rings, `prefers-reduced-motion`, ≥44×44px tap targets, zero hover-only clues. |
| **F03** | Shared Interactive Core (`SafeStorage`, `EmbedMode`, `SoundFX`, HUD) | M1 | A7 | 8 | 11 | 6 | 6 | **31** | `rocva_cyber_v1` storage persistence & `SecurityError` (`"getter"`/`"methods"`) in-memory fallback (incl. inside real `<iframe>`s), corrupt JSON self-healing, `?embed=true` & `window.self !== window.top`, `SoundFX` mute persistence & missing `AudioContext` gracefulness, `Opnieuw` reset, `aria-live="polite"`. |
| **F04** | Printable Certificate (≥80%) & Verifiable Completion Code | M1 | A5, A8 | 3 | 10 | 6 | 8 | **27** | Exact `79%` blocked vs `80%`–`100%` unlocked gate, normative FNV-1a UTF-8 `ROCVA-N<1-4>-W<1-5>-<SCORE>-<4HEX>`, SVG preview, offline XML-valid SVG download (`[data-btn-download-cert]`), `@media print` & `window.print()`, XSS-safe `maxlength="60"` names. |
| **F05** | Authoritative Curriculum, Frameworks & 16+ Real Incidents | M1 | A2 | 11 | 5 | 2 | 4 | **22** | 3 pillars, 6 Basisregels, 9 Red Flags + mandatory NCSC AI zero-typos warning (zero outdated myths), 8-Step Plan, 13 official Dutch meldpunten + 5 tools (zero foreign `911`/`FTC`/`IC3`/`Action Fraud`), 16+ factual incidents, MBO Raad 3.1 / DigComp 3.0 / SBB `K0022`/`K0023` / Burgerschap 2027. |
| **F06** | Zero-CDN Single-File Standalone Game Builder | M1 | A3, A4, A5, A7 | 4 | 3 | 3 | 3 | **13** | All 20 canonical `games/n{1..4}-w{1..5}-<slug>.html` standalone files pass dual-layer HTTP+WebSocket offline guard (`block_external=True`), static zero-CDN scan (`allow_relative_local=False`), and direct `file://` playback. |
| **F07** | Week 1 Practical HTML Game (N1–N4): Phishing, Smishing, Quishing & Social Engineering | M2 | A3 | 4 | 6 | 7 | 3 | **20** | Authentic interactive simulation graphics (non-MCQ), tap-to-inspect URL/QR/header mechanics, N1–N4 progression (pakket-SMS → QR/inbox → AI-flawless phishing → SMTP `SPF/DKIM/DMARC/Return-Path` + CEO-fraude). |
| **F08** | Week 2 Practical HTML Game (N1–N4): Accounts, Wachtwoorden, 2FA & KopieID | M2 | A3 | 4 | 6 | 4 | 3 | **17** | Interactive password-crack `<canvas>`, 2FA pairing, KopieID BSN redaction, N3 session cleanup (`checkjehack.nl`), N4 RDP/M365/RBAC hardening (`Welkom2020`, GGD, Politie). |
| **F09** | Week 3 Practical HTML Game (N1–N4): Online Fraude, Geldezels, Crypto & AI-Deepfakes | M3 | A4 | 4 | 6 | 6 | 3 | **19** | Interactive smartphone/waveform/webshop/geldezel/crypto/deepfake simulations (`geldezels`, `deepfakes`, `crypto rug-pulls`, `EBA address poisoning`, Arup CFO deepfake / 4-eyes). |
| **F10** | Week 4 Practical HTML Game (N1–N4): Ransomware, Updates, Netwerken & BYOD | M3 | A4 | 4 | 6 | 5 | 3 | **18** | Interactive floorplan scan (`Publicroam`/VPN/USB/3-2-1 backup) + live `<canvas>` ransomware node-isolation crisis (`No More Ransom`, TU/e, AVG 72h AP). |
| **F11** | Week 5 Practical HTML Game (N1–N4): Cyber Response Desk, Welzijn & Praktijkexamen | M4 | A5 | 6 | 6 | 4 | 3 | **19** | 8-step incident sequencer, 13-meldpunten router, trauma-informed non-shaming sextortion routing (`Helpwanted.nl`, `0900-8844`, `Meldknop.nl`, `Slachtofferhulp`, zero victim-blaming), AVG/spookfactuur/meldcultuur, ≥80% cert. |
| **F12** | True 4-Level MBO Differentiation Across All 20 Games | M2, M3, M4 | A6 | 11 | 6 | 4 | 6 | **27** | Genuine N1 (`1F`, short sentences, hints, graceful read-aloud, zero N4 jargon) → N2 (`2F`/A) → N3 (`2F`-BPV/B, AI-flawless phishing) → N4 (`3F`/B–C, reduced hints, technical/legal/coaching depth); 20 pairwise-distinct payloads. |
| **F13** | Unified Online 5-Week HTML Learning Portal (`index.html`) | M5 | A1, A2 | 10 | 10 | 5 | 6 | **31** | N1–N4 level selector, 5-week roadmap & tri-mode game launchers, `lessen`/`uitleg`/`gebeurtenissen`/`paspoort` tabs, level-isolated `Voortgangspaspoort` with reload persistence & `[data-print-passport]`. |
| **F14** | Teacher Hub, Curriculum Matrix, Embed Generator & Code Verifier (`docent.html` + `README.md`) | M5 | A8 | 5 | 6 | 5 | 6 | **22** | Framework matrix, 20-game Canvas-allowlisted `<iframe>` embed generator (live-mounted & URL-verified against `.imscc`), `Verificatiecode-Checker` (accents, whitespace/case invariance, tamper/forged-79%/XSS rejection), `README.md` integrity. |
| **F15** | Canvas LMS `.imscc` Export Builder (Master + 4 Per-Level Packages) | M6 | A9 | 5 | 7 | 4 | 1 | **17** | All 5 `.imscc` archives (`alle-niveaus` + `niveau-1..4`), `canvas_export.txt`, CC 1.1.0 + `cccv1p0` XMLs, Dual-Delivery assignments (`<iframe>` + `?canvas_download=1` `$IMS-CC-FILEBASE$`), byte-for-byte SHA-256 bundled offline games playable in Chromium/`file://`, Canvas-allowlisted Dutch wiki pages, `--base-url` CLI support, `README-CANVAS.md`. |
| **F16** | Automated Canvas `.imscc` Integrity & Allowlist Validator | M6 | A9 | 4 | 7 | 3 | 1 | **15** | `scripts/validate_imscc.py` CLI passes valid archives (with anti-always-fail baseline guard) and rejects ALL 16 `SYNTHETIC_IMSCC_MUTATIONS` plus non-ZIP, CRC/deflate corruption, mixed directories, and missing paths. |

---

## 4. M7 Phase 1 & Phase 2 Handoff Instructions

### 4.1 Pre-M7 Deliverable Checklist
Before starting M7 Phase 1, verify all M1–M6 production deliverables are integrated in the repository root:
- `.gitignore`, `.nojekyll`, `README.md`
- `index.html`, `docent.html`, `portal/*`
- All 20 compiled zero-CDN standalone games: `games/n{1..4}-w{1..5}-{phishing,accounts,fraude-ai,ransomware-netwerk,crisis-examen}.html`
- `scripts/build_games.py`, `scripts/build_imscc.py`, `scripts/validate_imscc.py`
- All 5 Canvas packages + guide: `canvas-export/cyber-awareness-mbo-{alle-niveaus,niveau-1,niveau-2,niveau-3,niveau-4}.imscc` and `canvas-export/README-CANVAS.md`

### 4.2 M7 Phase 1 — Sequential Opaque-Box Acceptance Protocol (100% Pass Required)
1. **Verify Harness & Counts First:** Run `python3 tests/e2e/run_e2e.py --self-test --verify-counts -v` (must exit `0` with `13/13` self-tests and `127/127` count gate).
2. **Execute Tiers Strictly Sequentially (`1 → 2 → 3 → 4`):**
   - Run `python3 tests/e2e/run_e2e.py --tier 1 -v` → fix production defects in `src/`, `portal/`, `index.html`, `docent.html`, `games/`, `scripts/`, or `canvas-export/` until **51/51 PASS**.
   - Run `python3 tests/e2e/run_e2e.py --tier 2 -v` → fix production defects until **53/53 PASS**.
   - Run `python3 tests/e2e/run_e2e.py --tier 3 -v` → fix production defects until **14/14 PASS**.
   - Run `python3 tests/e2e/run_e2e.py --tier 4 -v` → fix production defects until **9/9 PASS**.
3. **Final Combined Regression Gate:** Run `python3 tests/e2e/run_e2e.py --all -v` → must exit `0` with **127/127 PASS** (`0` failures, `0` errors, `0` skips, `0` expectedFailures).
4. **Strict Test Immutability Rule:** Never weaken, skip, or bypass opaque-box Tiers 1–4 assertions to make broken production code pass. Only amend an E2E test if an unambiguous contradiction with `PROJECT.md` is formally documented and verified.

### 4.3 Runtime Environment & Stability Notes
- **Zero External Network Required:** All browser tests serve locally on `127.0.0.1:0` with a strict dual-layer HTTP + WebSocket offline guard; `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright`.
- **Sequential Execution Guidance:** Run tier commands sequentially rather than launching overlapping heavy Playwright processes in parallel, avoiding transient Chromium `net::ERR_ABORTED` errors under extreme VM CPU contention. Always confirm zero lingering Chromium processes afterward.

### 4.4 M7 Phase 2 Boundary (Tier 5 White-Box Adversarial Hardening)
Intentionally outside opaque-box Tiers 1–4 and reserved for M7 Phase 2 white-box Challengers:
- Full step-by-step interactive answer-key playthroughs of all 20 games from `0%` → `≥80%` purely through game mechanics (without calling `Certificate.show()` directly).
- Per-week engine state-machine edge fuzzing (invalid input sequences, rapid double-clicks, boundary canvas clicks) and final Tier 4 Whole-Project Victory Audit.
