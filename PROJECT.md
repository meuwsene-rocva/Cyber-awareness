# Project: Cyber Awareness MBO (Niveaus 1–4) — 5-Weekse Lessenserie & Praktijkgames

## Overview & Authoritative Alignment
- **Verbatim User Request** (`.agents/teamwork/ORIGINAL_REQUEST.md`): Complete 5-week Dutch Cyber Awareness lesson series for **all 4 MBO levels (Niveau 1 Entree, Niveau 2 Basisberoeps, Niveau 3 Vakopleiding, Niveau 4 Middenkader)** where **every assignment is a practical, action-based interactive HTML game** (not passive MCQ quizzes), featuring high-craft browser-native graphics, verified real-world cybersecurity incidents, and thorough level-appropriate Dutch explanations — usable both **online in HTML** (GitHub Pages / Chromebook / tablet / offline) and as a **Canvas LMS export (`.imscc`)**.
- **Institutional Context (from Google Drive `Cybersecurity (N)/` & ROCvA repo precedent)**: **MBO College Westpoort (ROC van Amsterdam)** — `#ED1A3B` (ROCvA Red), `#1B1918` (Dark Anthracite), `#F4F5F7` (Light Gray Surface), `#FFFFFF` (Cards), `#DCE2EA` (Borders); Dutch 3-pillar pedagogy (**Herkennen → Voorkomen → Handelen/Melden**); 6 Basisregels; 9 Red Flags (explicitly warning that AI-polished phishing has zero typos); fixed 8-step incident response plan; all 13 official Dutch meldpunten & check-tools; alignment with **MBO Raad Servicedocument 3.1 (Area 4: 4.1 & 4.2, levels A/B/C)**, **DigComp 3.0 Area 4 (`CS4.1.*`, `CS4.2.*`, `CS4.3.*`)**, **SBB Keuzedelen `K0022`/`K0023`**, and **Burgerschap** (4 dimensions + Aug 2027 instellingsexamen).

---

## Architecture

### Dual-Delivery Zero-CDN Architecture
1. **Modular Source → 20 Locked Self-Contained Single-File HTML Games (`games/n<1-4>-w<1-5>-<slug>.html`)**:
   - Shared engine, ROCvA design tokens, accessible base CSS, `SafeStorage`, Web Audio API synthesizer, SVG scene library, curriculum data, certificate generator, and completion-code generator live in `src/shared/`.
   - Each week's dedicated interactive simulation engine and 4 genuinely differentiated MBO level packs (`N1`, `N2`, `N3`, `N4`) live in `src/weeks/w<1-5>/`.
   - `scripts/build_games.py` compiles `src/shared/*` + `src/weeks/w<N>/*` into **20 100% self-contained single-file HTML games** under `games/` with **zero external CDN, font, script, stylesheet, or remote image requests** (works identically on GitHub Pages HTTPS, local HTTP, `file://`, offline Chromebooks, iPads, and Canvas).
   - Every game auto-detects Canvas embed mode (`?embed=true` OR `window.self !== window.top`), wraps `localStorage` in `SafeStorage` (`try/catch` + in-memory fallback under key `rocva_cyber_v1`), provides ≥44×44px tap targets with zero hover-only clues, respects WCAG 2.1 AA + `prefers-reduced-motion`, enforces a **≥80% pass threshold**, and unlocks a printable/PDF/SVG **ROCvA Westpoort Certificaat** + deterministic **verifiable completion code** (`ROCVA-N<1-4>-W<1-5>-<SCORE>-<4HEX>`).
2. **Unified Online 5-Week Learning Portal & Teacher Hub (`index.html`, `docent.html`, `portal/`)**:
   - Root static GitHub Pages architecture (`main` `/`, `.nojekyll`, zero build step required at runtime).
   - Students choose their MBO level (`Niveau 1`–`Niveau 4`), navigate the 5-week learning path with live progress badges, read level-adapted **Uitleg** (6 Basisregels, 9 Red Flags, 8-Stappenplan, 13 Dutch meldpunten) and **Echte Gebeurtenissen** dossiers (16+ verified Dutch & international incidents), play each week's practical game, and print/save their **Voortgangspaspoort**.
   - `docent.html` provides the MBO Raad 3.1 / DigComp 3.0 / SBB / Burgerschap alignment matrix, 1-click Canvas `<iframe>` embed codes for all 20 games, `.imscc` import instructions, and an interactive **Verificatiecode-Checker** to verify student codes submitted in Canvas SpeedGrader.
3. **Spec-Compliant Canvas LMS `.imscc` Export (`scripts/build_imscc.py`, `scripts/validate_imscc.py`, `canvas-export/`)**:
   - Emits CC 1.1.0 + Canvas Extensions (`cccv1p0.xsd`) archives with the mandatory `instructure/canvas-lms` detection flag (`<schema>IMS Common Cartridge</schema>` + `<resource href="course_settings/canvas_export.txt">`), `xs:ID`-valid identifiers (`i`/`g` + 32 hex), Canvas-allowlist-compliant `wiki_content/*.html` explanation pages, and native Canvas Assignments (`submission_types="online_text_entry,online_upload"`).
   - Solves Canvas's `app/views/files/show.html.erb:62` JS sandbox restriction via **Dual-Delivery Assignments**: embeds the hosted HTTPS game URL (`--base-url`, default `https://meuwsene-rocva.github.io/Cyber-awareness/games/...html?embed=true`) via Canvas-allowlisted `<iframe>` AND bundles the identical 100% self-contained `.html` file inside `web_resources/games/` with a `$IMS-CC-FILEBASE$/games/...html?canvas_download=1&canvas_qs_download_frd=1` offline download link.
   - Generates **5 ready-to-import packages**: 1 master all-levels package (`cyber-awareness-mbo-alle-niveaus.imscc`) + 4 per-level packages (`cyber-awareness-mbo-niveau-1.imscc` .. `niveau-4.imscc`).

### Visual & Craft Standards (Zero-Cliché ROCvA Westpoort Design System)
- **Palette**: `#ED1A3B` (ROCvA Red, hover `#C8102E`, soft `#FEF1F3`), `#1B1918` (Dark Anthracite), `#2B3440` (Ink), `#4A5A6B` (Slate), `#F4F5F7` (Canvas Surface), `#FFFFFF` (Card), `#DCE2EA` (Border); semantic colors always paired with SVG icons & Dutch labels (Success `#0D8A52`, Warning `#B45309`, Danger `#B91C1C`, Info `#1D4ED8`).
- **Graphics**: Authentic, detailed inline SVG workplace/device scenes (smartphone bezel + WhatsApp/SMS UI, laptop email client + header bar, Dutch ID-kaart with interactive KopieID redaction canvas, office/shop/train floorplan with interactive routers/PCs/USB/cables, SOC incident desk) + live HTML5 `<canvas>` 2D simulations (live password cracking visualizer, voice-clone audio waveform, real-time ransomware propagation & node-isolation graph, shield celebration).
- **Explicit Anti-Clichés**: No purple-on-dark cyber clichés, no glowing neon grid backgrounds, no biscuit pulsing headline pills, no over-nested cards, no passive MCQ quizzes disguised as games, no external CDN dependencies.

---

## Code Layout & Exclusive Milestone File Ownership

```text
/home/antigravity/meuwsene-rocva/Cyber-awareness/
├── .gitignore                                   # Owned by M1 (MUST exclude .agents/)
├── .nojekyll                                    # Owned by M1 (GitHub Pages static marker)
├── PROJECT.md                                   # Orchestrator (living single source of truth)
├── TEST_INFRA.md                                # Owned by E2E Testing Track
├── TEST_READY.md                                # Owned by E2E Testing Track
├── README.md                                    # Owned by M5
├── index.html                                   # Owned by M5 (Unified online 5-week portal)
├── docent.html                                  # Owned by M5 (Teacher hub & code verifier)
├── portal/                                      # Owned by M5 (Portal CSS/JS/data views)
│   ├── portal.css
│   └── portal.js
├── src/
│   ├── shared/                                  # Owned by M1
│   │   ├── tokens.css                           # ROCvA Westpoort design tokens
│   │   ├── base.css                             # Layout, components, a11y, @media print certificate
│   │   ├── core.js                              # SafeStorage, EmbedMode, SoundFX, VerifyCode, HUD, Certificate
│   │   ├── curriculum-data.js                   # 5 weeks × 4 MBO levels metadata, 16+ incidents, meldpunten, frameworks
│   │   └── svg-scenes.js                        # ROCvA SVG emblem, realistic device/workplace SVG builders
│   └── weeks/
│       ├── w1/                                  # Owned by M2 (manifest.json, style.css, engine.js)
│       ├── w2/                                  # Owned by M2 (manifest.json, style.css, engine.js)
│       ├── w3/                                  # Owned by M3 (manifest.json, style.css, engine.js)
│       ├── w4/                                  # Owned by M3 (manifest.json, style.css, engine.js)
│       └── w5/                                  # Owned by M4 (manifest.json, style.css, engine.js)
├── games/                                       # Built outputs (zero-CDN single-file standalone HTML)
│   ├── n{1..4}-w1-phishing.html                 # Built & owned by M2
│   ├── n{1..4}-w2-accounts.html                 # Built & owned by M2
│   ├── n{1..4}-w3-fraude-ai.html                # Built & owned by M3
│   ├── n{1..4}-w4-ransomware-netwerk.html       # Built & owned by M3
│   └── n{1..4}-w5-crisis-examen.html            # Built & owned by M4
├── scripts/
│   ├── build_games.py                           # Owned by M1 (supports --weeks <N...>, --check, --require-all)
│   ├── build_imscc.py                           # Owned by M6 (supports --base-url, --out-dir)
│   └── validate_imscc.py                        # Owned by M6 (strict CC 1.1.0 + Canvas allowlist validator)
├── canvas-export/                               # Owned by M6
│   ├── cyber-awareness-mbo-alle-niveaus.imscc   # Master Canvas export (all 4 levels × 5 weeks)
│   ├── cyber-awareness-mbo-niveau-1.imscc       # Level 1 Entree 5-week Canvas export
│   ├── cyber-awareness-mbo-niveau-2.imscc       # Level 2 Basisberoeps 5-week Canvas export
│   ├── cyber-awareness-mbo-niveau-3.imscc       # Level 3 Vakopleiding 5-week Canvas export
│   ├── cyber-awareness-mbo-niveau-4.imscc       # Level 4 Middenkader 5-week Canvas export
│   └── README-CANVAS.md                         # Dutch Canvas LMS import & verification guide
└── tests/
    ├── unit/                                    # Owned per milestone (test_m1_core.py .. test_m6_imscc.py)
    └── e2e/                                     # Owned by E2E Testing Track (opaque-box Tiers 1–4 + Tier 5 in M7)
```

---

## Feature Inventory
*(Mandatory cross-check: EVERY feature from `ORIGINAL_REQUEST.md` and all 3 Step 0 Survey reports is assigned to a Milestone below. Zero features unassigned.)*

| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| F01 | Repo Hygiene & Static GitHub Pages Foundation | `.gitignore` excluding `.agents/` and caches, `.nojekyll` at root for zero-build static GitHub Pages hosting. | M1 | survey_repo |
| F02 | ROCvA MBO College Westpoort Design System | Inline zero-CDN CSS design tokens (`#ED1A3B`, `#1B1918`, `#F4F5F7`, `#FFFFFF`, semantic colors + icons), ROCvA SVG emblem, WCAG 2.1 AA contrast, keyboard focus, `prefers-reduced-motion`, ≥44px tablet-proof tap targets. | M1 | survey_gdrive, survey_repo, survey_specs |
| F03 | Shared Interactive Core (`SafeStorage`, `EmbedMode`, `SoundFX`, HUD) | `try/catch` `localStorage` (`rocva_cyber_v1`) with in-memory fallback, `?embed=true` & `window.self !== window.top` auto-detection hiding outer chrome, lazy Web Audio synthesizer with mute toggle, progress checklist, error counter (`foutenteller`), `Opnieuw` reset, `aria-live` feedback, optional N1 read-aloud (`speechSynthesis`). | M1 | survey_gdrive, survey_repo, survey_specs |
| F04 | Printable Certificate (≥80%) & Verifiable Canvas Completion Code | ≥80% pass unlock, student name + optional klas input, `@media print` ROCvA certificate (Print/Save as PDF + Download SVG fallback), deterministic FNV-1a completion code (`ROCVA-N<1-4>-W<1-5>-<SCORE>-<4HEX>`) + copy button. | M1 | survey_gdrive, survey_specs |
| F05 | Authoritative Curriculum, Frameworks & 16+ Real Incidents Data | Structured Dutch dataset: 6 Basisregels, 9 Red Flags (incl. AI-polished phishing), 8-Step Incident Plan, all 13 Dutch meldpunten/check-tools, MBO Raad 3.1 / DigComp 3.0 / SBB `K0022`/`K0023` / Burgerschap mappings, and 16+ verified Dutch & international incidents (Bol.com/Brabantia €750k, Crelan €70M, Belastingdienst >160k, DNC, DigiNotar 2011, WannaCry 2017, NotPetya/Maersk 2017, Pathé 2018, UM 2019, Hof van Twente `Welkom2020`, GGD 2021, Bakker Logistiek/AH 2021, VDL 2021, MediaMarkt 2021, KNVB 2023, Arup Deepfake 2024, Politie NL 2024, TU/e 2025, Clinical Diagnostics 2025, Canvas & AH 2026 + NVB/Alert Online stats). | M1 | survey_gdrive, survey_specs |
| F06 | Zero-CDN Single-File Standalone Game Builder | `scripts/build_games.py` assembling `src/shared/*` + `src/weeks/w<N>/*` into locked standalone `games/n<1-4>-w<1-5>-<slug>.html` with `--weeks` scoping and `--check` external-asset verification. | M1 | survey_gdrive, survey_specs |
| F07 | Week 1 Practical HTML Game (N1–N4): Phishing, Smishing, Quishing & Social Engineering | Interactive SVG laptop inbox, smartphone SMS/WhatsApp, physical QR-sticker scanner, tap-to-inspect URL/header magnifier (zero hover-only clues), DTC Phishing Bingo red-flag tagger, action routing (`Veilig` / `Checkjelinkje` / `Melden`). Differentiated across N1 (1F guided pakket-SMS) → N2 (QR & mixed inbox) → N3 (AI-flawless Dutch phishing + physical desk social engineering) → N4 (SMTP `SPF/DKIM/DMARC/Return-Path` headers + Pathé/Bol.com CEO-fraude + coaching colleague). | M2 | ORIGINAL_REQUEST, survey_gdrive, survey_specs |
| F08 | Week 2 Practical HTML Game (N1–N4): Accounts, Wachtwoorden, 2FA & KopieID | Live `<canvas>` 2D password-cracking & entropy lab (`Welkom2020` vs 30-char passphrase), SVG 2FA authenticator pairing (*weet/hebt/bent*) & fake code-scam blocking, school-PC lock/logout hygiene, interactive SVG **KopieID-Werkbank** (active BSN redaction + custom watermark stamp), N3 hijacked-account session/forwarding-rule cleanup (`checkjehack.nl`), N4 RDP/M365 hardening & least-privilege RBAC audit (GGD/Politie). | M2 | ORIGINAL_REQUEST, survey_gdrive, survey_specs |
| F09 | Week 3 Practical HTML Game (N1–N4): Online Fraude, Geldezels, Crypto & AI-Deepfakes | Split-screen SVG smartphone with `<canvas>` 2D audio-waveform & Web Audio ring/voice-clone feedback ("hoi mam" WhatsApp, bankhelpdesk asking for AnyDesk/TeamViewer, interactive dialpad to hang up & call saved old number + codeword), interactive Webshop & Marktplaats forensic browser (clickable keurmerk test, `check.veiliginternetten.nl`, `politie.nl/checkdeverkoper`, `stopheling.nl`), DM triage for geldezels (HALT legal impact: strafblad/VOG), nepvacatures ("Indeed reviews"), crypto rug-pulls, N3–N4 **EBA address poisoning** hex comparator & Arup-style CFO deepfake video-call / 4-eyes payment defense & recovery-scam rejection. | M3 | ORIGINAL_REQUEST, survey_gdrive, survey_specs |
| F10 | Week 4 Practical HTML Game (N1–N4): Ransomware, Updates, Netwerken & BYOD | Interactive SVG office/shop/train floorplan scan (switch off rogue `"Free_NS_WiFi"` → `Publicroam`/VPN/hotspot, install OS/router/smart-doorbell updates, remove found USB, lock screen, privacy filter, BYOD check, 3-2-1 backup) + live `<canvas>` 2D interactive ransomware network-propagation crisis (unplug infected kassa's/nodes before spread, take evidence screenshot, refuse ransom, TU/e out-of-band crisis comms, **No More Ransom**, restore offline backup; N4 SOC segmentation & AVG 72-hour AP trigger). | M3 | ORIGINAL_REQUEST, survey_gdrive, survey_specs |
| F11 | Week 5 Practical HTML Game (N1–N4): Cyber Response Desk, Welzijn & Praktijkexamen (≥80%) | Multi-station practical exam desk: interactive 8-step incident-response sequencer, live 13-meldpunten router (incl. trauma-informed, non-shaming bystander/blufmail **sextortion** routing to `Helpwanted.nl`, Politie Zeden `0900-8844`, `Meldknop.nl`, `Slachtofferhulp 0900-0101`; live scam `112`; ID theft `CMI`; HALT `ChangeYourGame`), AVG data-minimization redaction & spookfactuur IBAN ledger check, N4 colleague meldcultuur coaching & 72h AP breach triage, ≥80% ROCvA Certificate + verifiable code. | M4 | ORIGINAL_REQUEST, survey_gdrive, survey_specs |
| F12 | True 4-Level MBO Differentiation Across All 20 Games | Genuine N1 (Entree / 1F simple Dutch, ≤12-word sentences, hints, read-aloud), N2 (Basisberoeps / 2F / MBO Raad A), N3 (Vakopleiding / 2F-BPV / MBO Raad B / AI-flawless phishing), N4 (Middenkader / 3F / MBO Raad B–C / technical/legal/coaching depth) across all 5 weeks (20 distinct playable `.html` builds). | M2, M3, M4 | ORIGINAL_REQUEST, survey_gdrive, survey_specs |
| F13 | Unified Online 5-Week HTML Learning Portal (`index.html`) | Responsive ROCvA portal with MBO 1–4 level selector, 5-week course roadmap, live progress tracking (`SafeStorage`), thorough level-adapted Dutch **Uitleg** (theorie, 6 Basisregels, 9 Red Flags, 8-Stappenplan, 13 Meldpunten), interactive **Echte Gebeurtenissen** dossiers (16+ incidents), embedded/direct game launcher, and printable **Voortgangspaspoort**. | M5 | ORIGINAL_REQUEST, survey_gdrive, survey_repo |
| F14 | Teacher Hub, Curriculum Matrix, Embed Generator & Code Verifier (`docent.html` + `README.md`) | ROCvA docentenhandleiding with MBO Raad 3.1 / DigComp 3.0 / SBB `K0022`/`K0023` / Burgerschap alignment table, 1-click Canvas `<iframe>` embed code generator for all 20 games, interactive **Verificatiecode-Checker** validating `ROCVA-N*-W*-*` codes, and comprehensive project `README.md`. | M5 | survey_gdrive, survey_repo, survey_specs |
| F15 | Canvas LMS `.imscc` Export Builder (Master + 4 Per-Level Packages) | `scripts/build_imscc.py` generating CC 1.1.0 + `cccv1p0.xsd` `.imscc` archives (`cyber-awareness-mbo-alle-niveaus.imscc` + `niveau-1..4.imscc`) with `course_settings/canvas_export.txt`, `course_settings.xml`, `module_meta.xml`, `assignment_groups.xml`, `files_meta.xml`, `context.xml`, Canvas-allowlisted `wiki_content/*.html` explanation pages, native Assignments (`online_text_entry,online_upload`) with configurable `--base-url` `<iframe>` embeds AND bundled offline `web_resources/games/*.html` via `$IMS-CC-FILEBASE$`, plus `canvas-export/README-CANVAS.md`. | M6 | ORIGINAL_REQUEST, survey_specs |
| F16 | Automated Canvas `.imscc` Integrity & Allowlist Validator | `scripts/validate_imscc.py` checking ZIP integrity, UTF-8 root `imsmanifest.xml`, XML well-formedness, `canvas_export.txt` detection flag, `xs:ID` compliance, manifest↔ZIP↔module_meta↔assignment_groups↔files_meta↔wiki meta referential integrity, `ContextModuleSubHeader` & `files_meta` path rules, Canvas HTML allowlist compliance (zero stripped tags/CSS), zero broken `$IMS-CC-FILEBASE$`/`$WIKI_REFERENCE$` links, and zero external resource loads in `web_resources/games/*.html`. | M6 | survey_specs |
| F17 | Opaque-Box 4-Tier E2E Test Suite (`TEST_INFRA.md`, `tests/e2e/`, `TEST_READY.md`) | Independent requirement-driven Playwright + IMSCC test suite covering Tier 1 (≥5/feature), Tier 2 (≥5 boundary/corner per feature), Tier 3 (cross-feature pairwise), Tier 4 (realistic MBO student/teacher/Canvas workflows) across desktop (1366×768) & iPad (768×1024). | E2E | Project Pattern |
| F18 | Final Acceptance (Tiers 1–4 100% Pass) & Tier 5 Adversarial Coverage Hardening | Phase 1: Sequential Tiers 1→2→3→4 E2E verification & fixes until 100% pass; Phase 2: White-box Challenger-initiated Tier 5 adversarial testing & bug remediation until 0 remaining gaps. | M7 | Project Pattern |

---

## Milestones

| # | Name | Scope | Dependencies | Status | Sub-Orch Conv ID |
|---|------|-------|-------------|--------|------------------|
| M1 | Core Engine, Curriculum Data & Build Pipeline | `.gitignore`, `.nojekyll`, `src/shared/*`, `scripts/build_games.py`, `tests/unit/test_m1_core.py` (F01–F06) | none | DONE (Iter 5, 5/5 PASS, 27/27 OK) | 346929a82c7f69b43878dc6c4eb19623 |
| M2 | Week 1 & Week 2 Interactive HTML Games (N1–N4: 8 Games) | `src/weeks/w1/*`, `src/weeks/w2/*`, `games/n{1..4}-w{1,2}-*.html`, `tests/unit/test_m2_*.py` (F07, F08, F12) | M1 | DONE (10/10 PASS: W1 12/12 + W2 15/15 OK) | c106c48ccb09e4dc4dc82413c7b4224b |
| M3 | Week 3 & Week 4 Interactive HTML Games (N1–N4: 8 Games) | `src/weeks/w3/*`, `src/weeks/w4/*`, `games/n{1..4}-w{3,4}-*.html`, `tests/unit/test_m3_*.py` (F09, F10, F12) | M1 | DONE (10/10 PASS: W3 11/11 + W4 21/21 OK) | 90b173aaf424489efe9e28063c39ea11 |
| M4 | Week 5 Crisis Desk & Practical Exam Games (N1–N4: 4 Games) | `src/weeks/w5/*`, `games/n{1..4}-w5-*.html`, `tests/unit/test_m4_w5.py` (F11, F12) | M1 | DONE (Iter 2, 5/5 PASS, 11/11 OK, 12/12 E2E A5) | a3230c52a15be018e10fdacdb914ebee |
| M5 | Online 5-Week Learning Portal & Teacher Hub | `index.html`, `docent.html`, `portal/*`, `README.md`, `tests/unit/test_m5_portal.py` (F13, F14) | M1, M2, M3, M4 | DONE (Iter 3, 5/5 PASS, 12/12 OK, 0 WCAG/SVG/print fails) | 7d71ecf6ee90f1f01f971e0319dd08fa |
| M6 | Canvas LMS `.imscc` Export Builder, Packages & Validator | `scripts/build_imscc.py`, `scripts/validate_imscc.py`, `canvas-export/*`, `tests/unit/test_m6_imscc.py` (F15, F16) | M1, M2, M3, M4 | DONE (Iter 2, 5/5 PASS, 36/36 OK, 5/5 `.imscc` E2E-compat) | 6692ba460f4ca809ef0e6d39eed7d11b |
| E2E | E2E Testing Track (Parallel Opaque-Box Suite) | `TEST_INFRA.md`, `tests/e2e/*`, `TEST_READY.md` (F17) | none (starts now) | DONE (15/15 PASS across E2E-1/2/3; 127 tests; TEST_READY.md published) | 6305d6ca762c8f7eed9dba9ab824b6d0 |
| M7 | Final Milestone: E2E Tiers 1–4 Pass & Tier 5 Hardening | Phase 1 (Tiers 1→2→3→4 100% pass) + Phase 2 (Tier 5 Adversarial Hardening) (F18) | M5, M6, E2E (`TEST_READY.md`) | IN_PROGRESS | a9d2336f1a8413c8122d8e8e81ed5624 |

---

## Interface Contracts

### 1. Canonical Game Filenames & URLs (M1 ↔ M2/M3/M4 ↔ M5 ↔ M6 ↔ E2E)
All 20 standalone single-file HTML games live at exact paths:
- Week 1: `games/n1-w1-phishing.html`, `games/n2-w1-phishing.html`, `games/n3-w1-phishing.html`, `games/n4-w1-phishing.html`
- Week 2: `games/n1-w2-accounts.html`, `games/n2-w2-accounts.html`, `games/n3-w2-accounts.html`, `games/n4-w2-accounts.html`
- Week 3: `games/n1-w3-fraude-ai.html`, `games/n2-w3-fraude-ai.html`, `games/n3-w3-fraude-ai.html`, `games/n4-w3-fraude-ai.html`
- Week 4: `games/n1-w4-ransomware-netwerk.html`, `games/n2-w4-ransomware-netwerk.html`, `games/n3-w4-ransomware-netwerk.html`, `games/n4-w4-ransomware-netwerk.html`
- Week 5: `games/n1-w5-crisis-examen.html`, `games/n2-w5-crisis-examen.html`, `games/n3-w5-crisis-examen.html`, `games/n4-w5-crisis-examen.html`

### 2. Week Module ↔ Build Script Contract (`src/weeks/w<N>/` ↔ `scripts/build_games.py`)
Each `src/weeks/w<N>/` folder (`N` ∈ `1..5`) MUST contain:
- `manifest.json`:
  ```json
  {
    "week": 1,
    "slug": "phishing",
    "title": "Week 1: Phishing, Smishing, Quishing & Social Engineering",
    "shortTitle": "Phishing & Misleiding",
    "themeRule": "Eerst checken, dan klikken",
    "levels": {
      "1": {
        "level": 1,
        "levelName": "MBO Niveau 1 (Entree)",
        "taalniveau": "1F / A2-B1",
        "gameTitle": "...",
        "subtitle": "...",
        "introHtml": "...",
        "leerdoelen": ["Herkennen: ...", "Voorkomen: ...", "Handelen: ..."],
        "frameworks": { "mboRaad": "4.1/4.2 Instap-A", "digComp": ["CS4.2.03"], "sbb": "Voorbereiding K0022", "burgerschap": "Economisch & Sociaal" },
        "incidentIds": ["belastingdienst-phishing", "um-2019"],
        "passThreshold": 80,
        "scaffolding": { "hintsEnabled": true, "readAloud": true, "maxHints": 99 },
        "tasks": [ /* week-engine-specific practical tasks */ ]
      }
      /* "2", "3", "4" */
    }
  }
  ```
- `style.css`: Week-specific styles (no external `@import` or remote `url(http...)`).
- `engine.js`: Self-invoking module registering `window.initWeekGame(config, core)` (called automatically on `DOMContentLoaded` by the compiled HTML template with `window.GAME_CONFIG` and `window.ROCvACyber`).
- **Build CLI (`scripts/build_games.py`)**:
  - `python3 scripts/build_games.py` — builds all present weeks under `src/weeks/w*`.
  - `python3 scripts/build_games.py --weeks 1 2` — builds only specified week numbers (enabling parallel conflict-free builds by M2/M3/M4).
  - `python3 scripts/build_games.py --require-all` — exits non-zero unless all 5 weeks (`w1..w5`) exist and produce all 20 games.
  - `python3 scripts/build_games.py --check` — validates zero external resource loads (`<script src>`, `<link href>`, `<img src="http...">`, CSS `url(http...)`), valid UTF-8, ROCvA palette tokens, single `<h1>`, and intact `window.GAME_CONFIG` JSON.

### 3. Shared Runtime Contract (`window.ROCvACyber` in `src/shared/core.js`)
Exposed globally in every compiled standalone game and usable by `portal/`:
- `SafeStorage`: `{ get(key, fallback), set(key, value), remove(key), loadProgress(), saveGameResult({ level, week, score, passed, code, studentName, completedAt }) }` — namespaced under `rocva_cyber_v1`, wrapped in `try/catch` with in-memory fallback.
- `EmbedMode`: `{ isEmbed(), apply() }` — `true` when `?embed=true` OR `window.self !== window.top`; sets `document.documentElement.dataset.embed = "true"` and hides `[data-hide-in-embed]` elements.
- `SoundFX`: `{ init(), play(type), isMuted(), setMuted(bool), toggleMute() }` — lazy `AudioContext` on user gesture; types: `'click'`, `'inspect'`, `'success'`, `'error'`, `'alert'`, `'ring'`, `'fanfare'`; mute state persisted via `SafeStorage`.
- `VerifyCode`: `{ normalizeName(name), computeChecksum(level, week, score, name), generate(level, week, score, name), verify(code, name) }`
  - **Exact Deterministic Algorithm (normative across JS & Python)**:
    - `normalized = name.trim().toLowerCase().replace(/\s+/g, ' ')`
    - `payload = "v1|N" + level + "|W" + week + "|" + score + "|" + normalized + "|ROCVA_CYBER_WESTPOORT_2026"`
    - UTF-8 bytes of `payload` hashed with **FNV-1a 32-bit** (`offset = 0x811c9dc5`, `prime = 0x01000193`), folded via `((h >>> 16) ^ (h & 0xffff)) & 0xffff`, formatted as 4 uppercase hex digits (`0000`–`FFFF`).
    - Output format: `ROCVA-N<level>-W<week>-<score>-<4HEX>` (requires integer `level` ∈ `1..4`, `week` ∈ `1..5`, `score` ∈ `80..100`, non-empty `normalized`).
    - `verify(code, name)` returns `{ valid: boolean, level?, week?, score?, reason? }`.
- `HUD`: `{ mount(containerEl, opts), setProgress(done, total), setScore(pct), incrementErrors(), setFeedback(kind, title, explanation, ruleRef?), onReset(fn) }` — renders accessible progress checklist, error counter (`foutenteller`), live score %, `Opnieuw` reset button, mute button, optional N1 read-aloud toggle, and `aria-live="polite"` feedback region.
- `Certificate`: `{ show(containerEl, { level, week, gameTitle, score, passThreshold, onRetry }) }` — unlocks when `score >= 80`; renders student name + optional klas form, live ROCvA Westpoort SVG certificate preview, `Printen / Opslaan als PDF` (`window.print()`), `Download Certificaat (SVG)`, and `Kopieer verificatiecode` (`ROCVA-N*-W*-*`).
- `CurriculumData` (`window.ROCVA_CURRICULUM` from `src/shared/curriculum-data.js`): exposes `levels` (1..4), `weeks` (1..5), `basisregels` (6), `redFlags` (9), `incidentSteps` (8), `meldpunten` (13), `incidents` (16+ verified), and `frameworks`.
- `SVGScenes` (`window.ROCvASVG` from `src/shared/svg-scenes.js`): ROCvA Westpoort emblem SVG, realistic device frames, semantic status icons, shield celebration canvas helper.

### 4. Stable Public DOM / Accessibility Contract (Portal, Games & E2E)
- Every HTML page has `lang="nl"`, `<meta charset="UTF-8">`, responsive `<meta name="viewport">`, descriptive `<title>`, `<meta name="description">`, exactly **one `<h1>`**, semantic `<header>`, `<main>`, and unique descriptive `id`/`data-testid` attributes on primary interactive landmarks:
  - Portal (`index.html`): `[data-level-select="1..4"]`, `[data-week-card="1..5"]`, `[data-tab="lessen|uitleg|gebeurtenissen|paspoort"]`, `[data-launch-game="n<1-4>-w<1-5>"]`, `[data-print-passport]`.
  - Teacher Hub (`docent.html`): `[data-verify-code-input]`, `[data-verify-name-input]`, `[data-verify-submit]`, `[data-verify-result]`, `[data-embed-level]`, `[data-embed-week]`, `[data-embed-code]`.
  - Standalone Games (`games/n*-w*-*.html`): `[data-game-root]`, `[data-game-level]`, `[data-game-week]`, `[data-hud-score]`, `[data-hud-errors]`, `[data-hud-progress]`, `[data-btn-reset]`, `[data-btn-mute]`, `[data-feedback-banner]` (`aria-live="polite"`), `[data-explanation-toggle]` (collapsible lesson explanation + real-world incident drawer), `[data-certificate-panel]`, `[data-student-name-input]`, `[data-generate-cert-btn]`, `[data-verify-code-output]`, `[data-btn-print-cert]`, `[data-btn-download-cert]`.

### 5. Canvas LMS `.imscc` Contract (M6 ↔ E2E)
- CLI build: `python3 scripts/build_imscc.py [--base-url https://meuwsene-rocva.github.io/Cyber-awareness] [--out-dir canvas-export]`
- CLI validate: `python3 scripts/validate_imscc.py canvas-export/` (exits `0` if ALL `.imscc` files pass every integrity, schema, reference, Canvas allowlist, and zero-CDN check; exits non-zero with detailed diagnostics on any violation).
- Emitted archives:
  1. `canvas-export/cyber-awareness-mbo-alle-niveaus.imscc`
  2. `canvas-export/cyber-awareness-mbo-niveau-1.imscc`
  3. `canvas-export/cyber-awareness-mbo-niveau-2.imscc`
  4. `canvas-export/cyber-awareness-mbo-niveau-3.imscc`
  5. `canvas-export/cyber-awareness-mbo-niveau-4.imscc`

---

## Verification & Quality Gates
- **Unit tests (per milestone)**: `python3 -m unittest discover -s tests/unit -p "test_m<N>_*.py" -v` (and full `tests/unit/` suite on primary Reviewer).
- **JS syntax checks**: `node --check` on all `.js` modules + extracted `<script>` blocks of compiled `.html` games.
- **Standalone game build & zero-CDN check**: `python3 scripts/build_games.py --weeks <...> --check`.
- **Browser runtime verification (Playwright headless Chromium)**: zero `console.error`, zero `pageerror`, desktop (`1366×768`) + iPad (`768×1024`), `?embed=true` mode, real interactive play through to ≥80% certificate + valid `ROCVA-N*-W*-*` code generation!
- **Canvas `.imscc` validation**: `python3 scripts/validate_imscc.py canvas-export/` + `unzip -t canvas-export/*.imscc`.
- **E2E Suite**: Defined in `TEST_INFRA.md` / `TEST_READY.md` (`tests/e2e/`); 100% pass required in M7 Phase 1 before Phase 2 Adversarial Hardening.
