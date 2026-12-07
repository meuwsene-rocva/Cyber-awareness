# Project: Cyber Awareness MBO (Niveaus 1–4) — 5-Weekse Complete Lessenserie, 3D-Instructiemodellen, Video/Casussen, Praktijkgames & Canvas Export

## Overview & Authoritative Alignment
- **Verbatim User Request** (`.agents/teamwork/ORIGINAL_REQUEST.md`):
  - **Core Mandate (Rounds 1–3, Complete at commit `598996c`):** Complete 5-week Dutch Cyber Awareness lesson series for **all 4 MBO levels (Niveau 1 Entree, Niveau 2 Basisberoeps, Niveau 3 Vakopleiding, Niveau 4 Middenkader)** where **every assignment is a practical, action-based interactive HTML game** (not passive MCQ quizzes), featuring high-craft browser-native graphics, verified real-world cybersecurity incidents, and thorough level-appropriate Dutch explanations — usable both **online in HTML** (GitHub Pages / Chromebook / tablet / offline) and as a **Canvas LMS export (`.imscc`)**.
  - **Institutional Branding Mandate (commit `598996c` — Mandatory Across All Deliverables):** Overarching **ROC van Amsterdam (Alle mbo-colleges)** huisstijl and official split logo (`assets/logo-rocva.svg`, `roc van amsterdam | podium voor talent`) — **NOT exclusive to Westpoort** (**0 Westpoort references** allowed in production code, portal, lessons, games, teacher hub, or `.imscc` archives; normative VerifyCode salt: **`ROCVA_CYBER_MBO_2026`**).
  - **Round 4 Expansion Mandate (`2026-12-07T08:00:49Z`):** Turn the series into **complete structured lessons** (`opbouw` across 5 pedagogical phases + matching Docentenlesplannen) with **supporting materials** (both interactive animated explainer video clips AND real playable `.mp4`/`.webm`/`.vtt` video files, plus 20 verified real-world case-study dossiers & printable checklists), **5 domain-authentic interactive 3D models to deliver instructions**, and a production-ready **ElevenLabs voice-cloning audio pipeline** (`scripts/generate_elevenlabs_audio.py` + `assets/audio/narration-manifest.json`) with honest out-of-the-box Dutch narration fallback (`nl-NL speechSynthesis` + live subtitles/transcript) when ElevenLabs is not yet connected.
- **Pedagogical & Official Framework Grounding (from Google Drive `Cybersecurity (N)/` & ROC van Amsterdam):**
  - Palette (`src/shared/tokens.css`): `#ED1A3B` (ROCvA Red UI/accent), `#C8102E` (WCAG AA red text/buttons, 5.88:1 on `#FFF`), `#A60D26` (hover/active), `#1B1918` (Dark Anthracite), `#2B3440` (Ink), `#4A5A6B` (Slate), `#F4F5F7` (Light Gray Surface), `#FFFFFF` (Cards), `#DCE2EA` (Borders); semantic colors always paired with SVG icons & Dutch labels.
  - Dutch 3-pillar pedagogy (**Herkennen → Voorkomen → Handelen/Melden**); 6 Basisregels; 9 Red Flags (explicitly warning that AI-polished phishing has zero typos); 12 DTC Phishing Bingo tiles; fixed 8-step incident response plan; all 13 official Dutch meldpunten + 6 supporting tools; 21 verified real-world Dutch & international incidents; alignment with **MBO Raad Servicedocument 3.1 (Area 4: 4.1 & 4.2, levels A/B/C)**, **DigComp 3.0 Area 4 (17 statements: `CS4.1.*`, `CS4.2.*`, `CS4.3.*`)**, **SBB Keuzedelen `K0022`/`K0023`**, and **Burgerschap** (4 dimensions + Aug 2027 instellingsexamen); trauma-informed non-shaming sextortion care (`"Het is niet jouw schuld"`).

---

## Architecture

### Dual-Delivery Zero-CDN Architecture (Rounds 1–3 Baseline + Round 4 Complete Lessons)

1. **Modular Source → 20 Locked Self-Contained Single-File HTML Games (`games/n<1-4>-w<1-5>-<slug>.html`) [COMPLETE — PRESERVE UNCHANGED]:**
   - Shared engine, ROC van Amsterdam design tokens, accessible base CSS, `SafeStorage`, Web Audio API synthesizer, SVG scene library (with official `assets/logo-rocva.svg` inlined), curriculum data, certificate generator, and completion-code generator live in `src/shared/`.
   - Each week's dedicated interactive simulation engine and 4 differentiated MBO level packs (`N1`–`N4`) live in `src/weeks/w<1-5>/`.
   - `scripts/build_games.py` compiles `src/shared/*` + `src/weeks/w<N>/*` into **20 100% self-contained single-file HTML games** under `games/` (`allow_relative_local=False`, zero external or relative network requests).
   - Auto-detects Canvas embed mode (`?embed=true` OR `window.self !== window.top`), wraps `localStorage` in `SafeStorage` (`rocva_cyber_v1`), provides ≥44×44px tap targets, zero hover-only clues, WCAG 2.1 AA + `prefers-reduced-motion`, ≥80% pass threshold, printable/SVG **ROC van Amsterdam Certificaat**, and deterministic completion code (`ROCVA-N<1-4>-W<1-5>-<SCORE>-<4HEX>` with salt **`ROCVA_CYBER_MBO_2026`**).

2. **Round 4 — 20 Self-Contained Complete 5-Phase Lessons (`lessons/n<1-4>-w<1-5>-les.html`) with 3D Models, Hybrid Video, Case Dossiers & ElevenLabs Voice Pipeline:**
   - **5-Phase MBO Didactic Flow (46–60 min differentiated across N1–N4):**
     1. *Fase 1 — Start & Activeren* (3-pillar leerdoelen, timing, BPV link, interactive opener dilemma with immediate feedback, narrated lesson intro).
     2. *Fase 2 — Instructie: 3D-Model & Video-uitleg* (level-adapted core theory + **interactive 3D instructional model** with 5-step voice-synced guided tour & clickable ≥44×44px projected hotspot pins + **interactive Motion-Video Studio Player** with 4 animated storyboard scenes, captions, transcript, speed control, and HTTP/HTTPS download/playback toggle for pre-rendered `.mp4`/`.webm` micro-video).
     3. *Fase 3 — Verdieping: Echte Praktijkcasus & Naslagkaart* (verified Dutch/international case dossier with 4–5-beat timeline, tagged red flags, 2–4 analysis questions with collapsible self-study model reflection, interactive Herkennings-Checklist, and printable `@media print` A4 Naslagkaart).
     4. *Fase 4 — Praktijkopdracht: Interactieve HTML-Game (≥80%)* (live status card reading `SafeStorage` score/code + direct launch into `../games/n<L>-w<W>-<slug>.html`).
     5. *Fase 5 — Reflectie, Transfer & Afsluiting* (interactive self-check, concrete privé & stage/BPV transfer action points saved in `SafeStorage`, summary, and 1-click "Kopieer reflectie + code voor Canvas").
   - **Zero-CDN Dual-Renderer Pure-JS 3D Instructional Engine (`src/lessons/engine3d.js` + `src/lessons/models3d-w{1..5}.js`):**
     - WebGL1 (`preserveDrawingBuffer: true`, real Z-buffer, directional Lambert + ambient shading) as primary renderer with **automatic seamless Canvas2D 3D software fallback** (when WebGL is unavailable or `?renderer=2d`), paired with real-time 3D→2D projected accessible HTML `<button>` hotspot pins (`≥44×44px`, keyboard-accessible, zero hover-only clues), orbit/pitch/zoom via mouse/touch/keyboard (`Arrow`/`+/-`/`R`/`1`–`5`), `prefers-reduced-motion` instant camera snap, and 5 domain-authentic procedural 3D scenes (200–1,500 tris each, zero dark-neon clichés).
   - **Hybrid Video Architecture (`src/lessons/video-studio.js` + `scripts/build_media.py` + `media/`):**
     - *In-lesson Motion-Video Studio Player*: Zero-CDN, zero-relative-asset interactive 16:9 (`960×540` HiDPI) animated ROCvA Canvas/SVG explainer player (5 week storyboards × 4 level voice tracks = 20 tracks), instant seek on every protocol (`http://`, `https://`, `file://`), JS-driven live Dutch subtitles (zero `file://` WebVTT origin errors), collapsible transcript, and `prefers-reduced-motion` static keyframe mode.
     - *Pre-Rendered Playable Video Files*: Deterministic `PyAV 19.0.2` + `Pillow 13.0.0` + `DejaVuSans-Bold.ttf` generator (`scripts/build_media.py`) emitting 5 concise ROC van Amsterdam motion-graphics micro-videos (`media/w{1..5}-uitleg.mp4` H.264+AAC `+faststart` + `media/w{1..5}-uitleg.webm` VP9+Opus + `media/w{1..5}-uitleg.vtt`, `854×480 @ 15 fps`, ~3–5 MB total across all 5 weeks), natively embedded in Canvas `.imscc` wiki pages AND available via HTTP/HTTPS video toggle/download!
   - **Production-Ready ElevenLabs Voice Pipeline & Honest Multi-Tier Runtime (`assets/audio/narration-manifest.json`, `scripts/generate_elevenlabs_audio.py`, `src/lessons/narration.js`):**
     - 200 structured Dutch narration clips (`4 levels × 5 weeks × 10 clips`: `1` intro + `5` 3D steps + `4` video scenes) indexed in `assets/audio/narration-manifest.json` (and scoped 10-clip subset inlined into each compiled `lessons/n<L>-w<W>-les.html` so `file://` needs zero `fetch()`).
     - Pure Python 3.12 stdlib CLI `scripts/generate_elevenlabs_audio.py` implementing authoritative ElevenLabs REST API v1 (`POST /v1/text-to-speech/{voice_id}?output_format=mp3_44100_128`, `xi-api-key`, `eleven_multilingual_v2` with `language_code` omitted, clamped `speed` `0.7–1.2`, SHA-256 caching, `--concurrency 1`, 429 exponential backoff, `--list-voices`, `--verify-voice`, `--dry-run`, `--scan-existing`, optional `--mux-videos`).
     - Runtime priority: **(1)** Verified local ElevenLabs MP3 (ONLY when `status === "generated"` → zero 404 console errors!) → **(2)** Browser Dutch `speechSynthesis` (`nl-NL`, silent-safe `onerror` handling) → **(3)** Synchronized caption timer + transcript. Mandatory honest `[data-voice-source-badge]` NEVER claims ElevenLabs is active during fallback.

3. **Unified Online 5-Week Learning Portal & Teacher Hub (`index.html`, `docent.html`, `portal/`):**
   - Root static GitHub Pages architecture (`main` `/`, `.nojekyll`, exact 3 `<link>` + 4 `<script>` tags, 0 static `<iframe>`, 0 `[title]`, 0 `fetch()`, 0 direct `localStorage`, exact 4 APG tabs `lessen` → `uitleg` → `gebeurtenissen` → `paspoort`).
   - Upgraded `index.html` adds `[data-launch-lesson="n<L>-w<W>"]` ("Open Complete Les: 3D, Video & Casus") + live 5-phase progress badge on each of the 5 `[data-week-card]` cards while keeping exact 5 `[data-launch-game]` anchors, 6-SVG BBox containment, and 1-page A4 portrait Paspoort PDF 100% intact.
   - Upgraded `docent.html` adds filterable, printable **Docentenlesplannen & Casus-Antwoordsleutels (W1–W5 × N1–N4)** (`#lesplannen`), an honest **ElevenLabs Docentstem Status & Koppeling** guide (`#elevenlabs-audio`), and a mode switch in the Canvas Embed Generator (`Praktijkgame` [default, preserving E2E parity] | `Complete Les: 3D & Video`).

4. **Spec-Compliant Complete-Lesson Canvas LMS `.imscc` Exports (`scripts/build_imscc.py`, `scripts/validate_imscc.py`, `canvas-export/`):**
   - Pure Python 3.12 stdlib, bit-deterministic CC 1.1.0 + `cccv1p0.xsd` archives (`alle-niveaus` + `niveau-1..4`), `canvas_export.txt`, `STRICT_122_CANVAS_CSS` (zero `font-weight`, zero `rel` on `<a>`, zero `sandbox` on `<iframe>`, `scope="col"` on `<th>`, N1 ≤12 words/sentence outside `<details>`).
   - Preserves `web_resources/games/*.html` (exact 20/5 SHA-256 parity) and Assignment `<iframe>` URLs (`/games/...?embed=true`) 100% untouched!
   - Adds `web_resources/lessons/*.html` (20/5 standalone complete lessons, zero-CDN verified in Phase 7, never `Attachment`) + `web_resources/media/w{1..5}-uitleg.{mp4,webm,vtt}` (15 files), enriches `wiki_content/n<L>-week-<W>-uitleg.html` (Fase 1 & 3 Lesopbouw + Casus + Checklist), adds `wiki_content/n<L>-week-<W>-3d-video.html` (Fase 2 Dual-Delivery `<iframe>` to `/lessons/...?embed=true` + native `<video controls>` from `$IMS-CC-FILEBASE$/media/...` + offline lesson download + full text transcript), upgrades `docentenhandleiding.html` with Docentenlesplannen, and embeds Fase 5 Reflectie in Weekly Praktijkgame Assignments.

### Visual & Craft Standards (Zero-Cliché ROC van Amsterdam Design System)
- **Palette**: `#ED1A3B` (ROCvA Red accent/UI), `#C8102E` (WCAG AA red text & primary buttons), `#1B1918` (Dark Anthracite), `#2B3440` (Ink), `#4A5A6B` (Slate), `#F4F5F7` (Canvas Surface), `#FFFFFF` (Card), `#DCE2EA` (Border); semantic colors always paired with SVG icons & Dutch labels (`#15803D`/`#0D8A52` Success, `#B45309` Warning, `#B91C1C` Danger, `#1D4ED8` Info).
- **Branding**: Official ROC van Amsterdam split logo (`assets/logo-rocva.svg`, `roc van amsterdam | podium voor talent`), overarching for **all mbo-colleges**, **0 Westpoort references**.
- **Anti-Clichés**: No purple-on-dark cyber clichés, no neon grid backgrounds, no decorative spinning cubes, no hover-only clues, no passive MCQ quizzes disguised as games, no external CDN requests, no fake ElevenLabs claims.

---

## Code Layout & Exclusive Milestone File Ownership

```text
/home/antigravity/meuwsene-rocva/Cyber-awareness/
├── .gitignore                                   # Owned by M1 (excludes .agents/)
├── .nojekyll                                    # Owned by M1 (exact 0 bytes)
├── PROJECT.md                                   # Orchestrator (living single source of truth)
├── TEST_INFRA.md                                # Owned by E2E / E2E-R4
├── TEST_READY.md                                # Owned by E2E / E2E-R4
├── README.md                                    # Owned by M5 → upgraded by M12
├── index.html                                   # Owned by M5 → upgraded by M12
├── docent.html                                  # Owned by M5 → upgraded by M12
├── assets/
│   ├── logo-rocva.svg                           # Official ROC van Amsterdam logo (read-only baseline)
│   └── audio/
│       └── narration-manifest.json              # Owned by M8 (200 Dutch narration clips, SHA-256)
├── media/                                       # Owned by M10 (generated by scripts/build_media.py)
│   ├── w{1..5}-uitleg.mp4                       # H.264 + AAC +faststart micro-videos (5 files)
│   ├── w{1..5}-uitleg.webm                      # VP9 + Opus micro-videos (5 files)
│   └── w{1..5}-uitleg.vtt                       # Dutch WebVTT subtitles (5 files)
├── portal/                                      # Owned by M5 → upgraded by M12
│   ├── portal.css
│   └── portal.js
├── src/
│   ├── shared/                                  # Owned by M1 (preserve frozen contracts!)
│   │   ├── tokens.css
│   │   ├── base.css
│   │   ├── core.js                              # VerifyCode salt: ROCVA_CYBER_MBO_2026
│   │   ├── curriculum-data.js                   # ES5 var literals (parsed by build_imscc.py)
│   │   └── svg-scenes.js
│   ├── weeks/                                   # Owned by M2 (w1-w2), M3 (w3-w4), M4 (w5) — frozen
│   │   └── w{1..5}/{manifest.json,style.css,engine.js}
│   └── lessons/                                 # Round 4 modular complete-lesson sources
│       ├── lesson-data.js                       # Owned by M8 (ES5 var literals: 5 phases, 20 cases, 20 teacher plans)
│       ├── narration.js                         # Owned by M8 (window.ROCvANarration, zero-404, honest fallback)
│       ├── engine3d.js                          # Owned by M9 (window.ROCvA3D, WebGL1 + Canvas2D fallback)
│       ├── models3d-w{1..5}.js                  # Owned by M9 (5 domain-authentic 3D instructional scenes)
│       ├── video-studio.js                      # Owned by M10 (window.ROCvAVideoStudio, 5 animated storyboards)
│       ├── lesson-shell.css                     # Owned by M11 (complete-lesson UI + @media print Naslagkaart)
│       └── lesson-shell.js                      # Owned by M11 (5-phase controller, game bridge, reflection)
├── games/                                       # Built by M2–M4 (20 standalone zero-CDN games — preserve!)
│   └── n{1..4}-w{1..5}-<slug>.html
├── lessons/                                     # Built & owned by M11 (20 standalone zero-CDN complete lessons)
│   └── n{1..4}-w{1..5}-les.html
├── scripts/
│   ├── build_games.py                           # Owned by M1 (frozen)
│   ├── generate_elevenlabs_audio.py             # Owned by M8 (pure stdlib ElevenLabs TTS v1 CLI)
│   ├── build_media.py                           # Owned by M10 (PyAV + Pillow deterministic MP4/WebM/VTT builder)
│   ├── build_lessons.py                         # Owned by M11 (pure stdlib 20-lesson zero-CDN compiler)
│   ├── build_imscc.py                           # Owned by M6 → upgraded by M13
│   └── validate_imscc.py                        # Owned by M6 → upgraded by M13
├── canvas-export/                               # Owned by M6 → upgraded by M13
│   ├── cyber-awareness-mbo-alle-niveaus.imscc
│   ├── cyber-awareness-mbo-niveau-{1..4}.imscc
│   └── README-CANVAS.md
└── tests/
    ├── unit/
    │   ├── test_m1_core.py .. test_m5_portal.py # Frozen baseline unit tests (must stay 100% green)
    │   ├── test_m6_imscc.py                     # Updated in lockstep by M13
    │   ├── test_m7_tier5_adversarial.py         # Frozen baseline Tier 5 tests (must stay 100% green)
    │   ├── test_m8_lessons_narration.py         # Owned by M8
    │   ├── test_m9_3d_models.py                 # Owned by M9
    │   ├── test_m10_video_media.py              # Owned by M10
    │   ├── test_m11_lessons_build.py            # Owned by M11
    │   ├── test_m12_portal_r4.py                # Owned by M12
    │   └── test_m14_tier5_r4_adversarial.py     # Owned by M14 Phase 2
    └── e2e/                                     # Owned by E2E / E2E-R4
        ├── helpers.py, run_e2e.py, test_harness_selftest.py
        ├── test_tier{1..4}_*.py                 # Frozen 127 baseline E2E tests (must stay 100% green)
        └── test_r4_lessons_3d_video.py          # Owned by E2E-R4 (opaque-box Round 4 Tiers 1–4)
```

---

## Feature Inventory
*(Mandatory cross-check: EVERY feature from `ORIGINAL_REQUEST.md` — Rounds 1–3 `F01`–`F18` AND Round 4 `F19`–`F27` — is assigned to a Milestone below. Zero features unassigned.)*

| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| F01 | Repo Hygiene & Static GitHub Pages Foundation | `.gitignore` excluding `.agents/` and caches, 0-byte `.nojekyll` at root for zero-build static GitHub Pages hosting. | M1 (DONE) | survey_repo |
| F02 | ROC van Amsterdam Design System (All MBO Colleges) | Official `assets/logo-rocva.svg` (`roc van amsterdam \| podium voor talent`), inline zero-CDN CSS tokens (`#ED1A3B`/`#C8102E`/`#1B1918`/`#F4F5F7`/`#FFFFFF`), WCAG 2.1 AA, keyboard focus, `prefers-reduced-motion`, ≥44px tap targets, 0 Westpoort references. | M1 (DONE) / M8 | ORIGINAL_REQUEST, commit 598996c |
| F03 | Shared Interactive Core (`SafeStorage`, `EmbedMode`, `SoundFX`, HUD) | `try/catch` `localStorage` (`rocva_cyber_v1`) with in-memory fallback, `?embed=true` & iframe auto-detection, lazy Web Audio synthesizer with mute toggle, progress checklist, error counter, `Opnieuw` reset, `aria-live`, N1 read-aloud. | M1 (DONE) | survey_gdrive, survey_specs |
| F04 | Printable Certificate (≥80%) & Verifiable Canvas Completion Code | ≥80% pass unlock, student name + optional klas, `@media print` ROC van Amsterdam certificate + SVG download, deterministic FNV-1a completion code (`ROCVA-N<1-4>-W<1-5>-<SCORE>-<4HEX>`, salt `ROCVA_CYBER_MBO_2026`). | M1 (DONE) | survey_gdrive, commit 598996c |
| F05 | Authoritative Curriculum, Frameworks & 21 Real Incidents Data | Structured Dutch dataset (`src/shared/curriculum-data.js`): 6 Basisregels, 9 Red Flags (+ NCSC AI zero-typos warning), 12 DTC Bingo tiles, 8 Incident Steps, 13 Dutch meldpunten + 6 tools, 21 verified incidents, 8 stats, MBO Raad 3.1 / DigComp 3.0 / SBB / Burgerschap mappings. | M1 (DONE) | survey_gdrive, survey_specs |
| F06 | Zero-CDN Single-File Standalone Game Builder | `scripts/build_games.py` compiling 20 locked standalone `games/n<1-4>-w<1-5>-<slug>.html` (`allow_relative_local=False`). | M1 (DONE) | survey_specs |
| F07 | Week 1 Practical HTML Game (N1–N4): Phishing, Smishing, Quishing & Social Engineering | Interactive inbox/SMS/QR/header inspection & action routing across N1–N4. | M2 (DONE) | ORIGINAL_REQUEST |
| F08 | Week 2 Practical HTML Game (N1–N4): Accounts, Wachtwoorden, 2FA & KopieID | Live `<canvas>` password-crack lab, 2FA pairing, school-PC hygiene, KopieID BSN redaction, RBAC hardening across N1–N4. | M2 (DONE) | ORIGINAL_REQUEST |
| F09 | Week 3 Practical HTML Game (N1–N4): Online Fraude, Geldezels, Crypto & AI-Deepfakes | Smartphone/waveform voice-clone defense, webshop forensic browser, geldezels (HALT), crypto address poisoning & Arup deepfake CFO across N1–N4. | M3 (DONE) | ORIGINAL_REQUEST |
| F10 | Week 4 Practical HTML Game (N1–N4): Ransomware, Updates, Netwerken & BYOD | Interactive floorplan (`Publicroam`/VPN/USB/3-2-1 backup) + live `<canvas>` ransomware propagation & isolation crisis across N1–N4. | M3 (DONE) | ORIGINAL_REQUEST |
| F11 | Week 5 Practical HTML Game (N1–N4): Cyber Response Desk, Welzijn & Praktijkexamen (≥80%) | 8-step sequencer, 13-meldpunten router (non-shaming trauma-informed sextortion care), AVG/spookfactuur/meldcultuur, ≥80% certificate across N1–N4. | M4 (DONE) | ORIGINAL_REQUEST |
| F12 | True 4-Level MBO Differentiation Across All 20 Games | Genuine N1 (`1F` ≤12w/zin) → N2 (`2F`/A) → N3 (`2F`-BPV/B) → N4 (`3F`/B–C) differentiation across all 20 games. | M2–M4 (DONE) | ORIGINAL_REQUEST |
| F13 | Unified Online 5-Week HTML Learning Portal (`index.html`) | Responsive ROC van Amsterdam portal with N1–N4 selector, 5-week roadmap, 4 APG tabs (`lessen`/`uitleg`/`gebeurtenissen`/`paspoort`), and 1-page A4 Voortgangspaspoort. | M5 (DONE) | ORIGINAL_REQUEST |
| F14 | Teacher Hub, Curriculum Matrix, Embed Generator & Code Verifier (`docent.html` + `README.md`) | Alignment matrix, 20-game Canvas embed generator, `Verificatiecode-Checker`, and `README.md`. | M5 (DONE) | survey_specs |
| F15 | Canvas LMS `.imscc` Export Builder (Master + 4 Per-Level Packages) | `scripts/build_imscc.py` producing 5 deterministic CC 1.1.0 + Canvas Extensions `.imscc` packages with Dual-Delivery assignments & allowlisted wiki pages. | M6 (DONE) | ORIGINAL_REQUEST |
| F16 | Automated Canvas `.imscc` Integrity & Allowlist Validator | `scripts/validate_imscc.py` enforcing 7-phase integrity, `STRICT_122_CANVAS_CSS`, and zero-CDN purity. | M6 (DONE) | survey_specs |
| F17 | Opaque-Box 4-Tier E2E Test Suite (Baseline 127 Tests) | `TEST_INFRA.md`, `tests/e2e/test_tier{1..4}_*.py`, `TEST_READY.md` (127 tests across A1–A9). | E2E (DONE) | Project Pattern |
| F18 | Rounds 1–3 Final Acceptance & Tier 5 Hardening | 160/160 unit + 127/127 E2E passing at commit `598996c`. | M7 (DONE) | Project Pattern |
| F19 | Complete 5-Phase MBO Lesson, 20 Case-Study & 20 Teacher-Plan Data Layer + Zero-Westpoort Guard | `src/lessons/lesson-data.js` (ES5 literals: 5-phase buildup N1–N4 × W1–W5, 20 real-world case dossiers with timeline/redFlags/analysisQuestions/checklists, 20 Docentenlesplannen + answer keys, N1 ≤12w/zin, trauma-informed W5 sextortion care) + automated zero-Westpoort regression test across all production files. | M8 | Round 4 Request, spec_miner_r4 |
| F20 | ElevenLabs TTS v1 Voice Pipeline & Honest Multi-Tier Narration Engine | `assets/audio/narration-manifest.json` (200 Dutch clips across N1–N4 × W1–W5 with SHA-256 hashes & subtitles), pure-stdlib `scripts/generate_elevenlabs_audio.py` (`eleven_multilingual_v2` without `language_code`, `?output_format=mp3_44100_128`, clamped speed `0.7–1.2`, SHA-256 cache, `--concurrency 1`, 429 backoff, `--dry-run`/`--list-voices`/`--verify-voice`/`--scan-existing`), and zero-404 `src/lessons/narration.js` (`ElevenLabs MP3` → `nl-NL speechSynthesis` → `captions-only`) with mandatory honest `[data-voice-source-badge]`. | M8 | Round 4 Request, spec_miner_r4, explorer_r4_media |
| F21 | Zero-CDN Dual-Renderer 3D Instructional Engine & 5 Week-Specific 3D Models | `src/lessons/engine3d.js` (WebGL1 primary `preserveDrawingBuffer: true` + automatic Canvas2D 3D software fallback + `?renderer=2d`, orbit/touch/keyboard controls, `prefers-reduced-motion`, ≥44×44px projected HTML `<button>` hotspot pins, 5-step camera choreography) + 5 domain-authentic procedural 3D models (`src/lessons/models3d-w{1..5}.js`: W1 Phishing Werkplek, W2 Accountkluis/2FA/KopieID-lagen, W3 Fraude/Deepfake/Betaalketen, W4 Netwerktopologie/Ransomware-isolatie, W5 Cyber Response Desk/8-Stappenplan-Podium). | M9 | Round 4 Request, explorer_r4_media, spec_miner_r4 |
| F22 | Hybrid Supporting Video Clips (Interactive Motion-Video Studio Player + Pre-Rendered `.mp4`/`.webm`/`.vtt`) | `src/lessons/video-studio.js` (zero-CDN 16:9 animated ROCvA Canvas/SVG explainer player for W1–W5 × N1–N4 with play/pause/scene-skip/scrubber/speed/JS-captions/transcript/reduced-motion/narration sync) + `scripts/build_media.py` (deterministic PyAV + Pillow encoder) producing `media/w{1..5}-uitleg.{mp4,webm,vtt}` (H.264+AAC + VP9+Opus + Dutch WebVTT, ≤6 MB total, optional `--mux-audio` for ElevenLabs voiceovers). | M10 | Round 4 Request, explorer_r4_media, spec_miner_r4 |
| F23 | Complete 5-Phase Standalone Lesson Builder & 20 Self-Contained Lesson Pages (`lessons/*.html`) | `src/lessons/lesson-shell.css`, `src/lessons/lesson-shell.js`, and pure-stdlib `scripts/build_lessons.py` compiling 20 zero-CDN standalone lesson pages (`lessons/n{1..4}-w{1..5}-les.html`) combining Fase 1 Opener, Fase 2 3D Model + Video Studio, Fase 3 Casus + Checklist + Printable A4 Naslagkaart, Fase 4 Praktijkgame Bridge (`SafeStorage`), and Fase 5 Reflection + Canvas Copy, working online, in `?embed=true`, and offline `file://`. | M11 | Round 4 Request, spec_miner_r4 |
| F24 | Online Portal & Teacher Hub Complete-Lesson Upgrade (`index.html`, `docent.html`, `portal/*`, `README.md`) | Adds `[data-launch-lesson="n<L>-w<W>"]` + 5-phase progress indicators on portal week cards (preserving exact 3 `<link>`, 4 `<script>`, 4 APG tabs, 5 `[data-launch-game]`, 6-SVG BBox, 1-page Paspoort PDF), filterable/printable Docentenlesplannen + Casus-antwoordsleutels (`#lesplannen`), ElevenLabs Docentstem status/guide (`#elevenlabs-audio`), Dual Embed Generator mode (`Praktijkgame` default \| `Complete Les`), and updated `README.md`. | M12 | Round 4 Request, explorer_r4_codebase, spec_miner_r4 |
| F25 | Complete-Lesson Canvas LMS `.imscc` Exports & Extended Validator | Upgrades `scripts/build_imscc.py`, `scripts/validate_imscc.py`, `canvas-export/*.imscc`, `canvas-export/README-CANVAS.md`, and `tests/unit/test_m6_imscc.py`: enriched Lesopbouw/Casus/Checklist wiki pages (N1 ≤12w/zin), new `n<L>-week-<W>-3d-video.html` Dual-Delivery wiki pages (HTTPS `<iframe>` + native `<video>` from `web_resources/media/` + offline download from `web_resources/lessons/` + transcript), upgraded Docentenhandleiding, Fase 5 Reflectie in Assignments, Phase 7 zero-CDN scan on `web_resources/lessons/*.html`, preserving `web_resources/games/` (20/5 exact) & `STRICT_122_CANVAS_CSS`. | M13 | Round 4 Request, explorer_r4_codebase, spec_miner_r4 |
| F26 | Round 4 Opaque-Box E2E Test Suite Extension & HTTP Range `206` Server | Extends `TEST_INFRA.md`, `tests/e2e/helpers.py` (RFC 9110 `Accept-Ranges: bytes` / `206` + Round 4 opaque-box helpers), `test_harness_selftest.py`, `tests/e2e/test_r4_lessons_3d_video.py` (Tiers 1–4 across complete lessons, 3D, video, cases, ElevenLabs honesty, zero-Westpoort, portal/docent/IMSCC), and `TEST_READY.md` while keeping all 127 baseline E2E tests intact. | E2E-R4 | Project Pattern, explorer_r4_media |
| F27 | Round 4 Final Acceptance (All Unit + E2E Tiers 1–4 100% Pass) & Tier 5 Adversarial Hardening | Phase 1: Full unit suite + sequential E2E Tiers 1→2→3→4→all 100% PASS + Tier 4 Whole-Project Audit; Phase 2: White-box Challenger-initiated Tier 5 hardening (`tests/unit/test_m14_tier5_r4_adversarial.py`) until 0 gaps + Whole-Project Final Audit CLEAN. | M14 | Project Pattern |

---

## Milestones

| # | Name | Scope | Dependencies | Status | Sub-Orch Conv ID |
|---|------|-------|-------------|--------|------------------|
| M1–M7 | Rounds 1–3 Baseline (Core, 20 Games, Portal, Teacher Hub, 5 `.imscc`, M7 Acceptance) | F01–F16, F18 (commit `598996c`: 160/160 unit + 127/127 E2E green, ROC van Amsterdam branding, 0 Westpoort) | none | DONE | historical (`orchestrator_r3`) |
| E2E | Rounds 1–3 Baseline Opaque-Box E2E Suite (127 Tests) | F17 (`tests/e2e/test_tier{1..4}_*.py`, `TEST_READY.md`) | none | DONE | historical (`sub_orch_e2e_track_r3`) |
| **M8** | **Complete Lesson/Case/Teacher Data Layer & ElevenLabs Narration Pipeline** | `src/lessons/lesson-data.js`, `src/lessons/narration.js`, `assets/audio/narration-manifest.json`, `scripts/generate_elevenlabs_audio.py`, `tests/unit/test_m8_lessons_narration.py` (F02 guard, F19, F20) | none (Wave 1) | DONE (24/24 M8 unit tests PASS) | a4bbe8572d95ca76af7695dd3b8f8351 |
| **M9** | **Zero-CDN Dual-Renderer 3D Instructional Engine & 5 Week-Specific 3D Models** | `src/lessons/engine3d.js`, `src/lessons/models3d-w{1..5}.js`, `tests/unit/test_m9_3d_models.py` (F21) | none (Wave 1) | DONE (13/13 M9 unit tests PASS) | c3d554a549144343788fa3c13217bbbd |
| **E2E-R4** | **Round 4 Opaque-Box E2E Test Suite Extension (Parallel Track)** | `TEST_INFRA.md`, `tests/e2e/helpers.py`, `test_harness_selftest.py`, `tests/e2e/test_r4_lessons_3d_video.py`, `TEST_READY.md` (F26) | none (Wave 1) | DONE (17/17 self-test, 159/159 count gate PASS) | 4ed96df459ccafdc4102c378aed85aa0 |
| **M10** | **Hybrid Supporting Video Studio Player & Pre-Rendered PyAV `.mp4`/`.webm`/`.vtt` Clips** | `src/lessons/video-studio.js`, `scripts/build_media.py`, `media/w{1..5}-uitleg.{mp4,webm,vtt}` (F22) | M8 (Wave 2) | DONE (15 media files 1.22 MiB, Chromium 206 PASS) | 69c4dd6e7883f7fb06e1b3d13cc0c38b |
| **M11** | **Complete 5-Phase Lesson Shell, Builder & 20 Standalone Lessons (`lessons/*.html`)** | `src/lessons/lesson-shell.{css,js}`, `scripts/build_lessons.py`, `lessons/n{1..4}-w{1..5}-les.html` (F23) | M8, M9, M10 (Wave 2B) | DONE (20/20 zero-CDN lessons PASS) | direct |
| **M12** | **Portal (`index.html`), Teacher Hub (`docent.html`) & `README.md` Complete-Lesson Upgrade** | `index.html`, `docent.html`, `portal/portal.{css,js}`, `README.md` (F24) | M8, M11 (Wave 3) | DONE (portal + docent + README PASS) | direct |
| **M13** | **Complete-Lesson Canvas LMS `.imscc` Exports, Validator & 5 Rebuilt Packages** | `scripts/build_imscc.py`, `scripts/validate_imscc.py`, `canvas-export/*`, `tests/unit/test_m6_imscc.py` (F25) | M8, M10, M11 (Wave 3) | DONE (5/5 `.imscc` 45/15 wiki + 20/5 lessons + 15 media PASS) | direct |
| **M14** | **Final Milestone: Full Verification, Visual Audit & GitHub Pages Release** | Full unit + E2E Tiers 1–4 acceptance (159/159 E2E PASS + 17/17 self-test + CLI/Zero-Westpoort/visual audit), commit & push to `origin/main` (F27) | M12, M13, E2E-R4 (Wave 4) | DONE (159/159 E2E PASS, 0 failures) | direct |

---

## Interface Contracts

### 1. Canonical Game & Complete Lesson Paths (Frozen Games + New Lessons + Media)
- **Existing 20 Standalone Games (`allow_relative_local=False`):**
  - `games/n{1..4}-w1-phishing.html`, `games/n{1..4}-w2-accounts.html`, `games/n{1..4}-w3-fraude-ai.html`, `games/n{1..4}-w4-ransomware-netwerk.html`, `games/n{1..4}-w5-crisis-examen.html`
- **Round 4 — 20 Standalone Complete Lessons (`allow_relative_local=False` when compiled):**
  - `lessons/n{1..4}-w{1..5}-les.html` (exact canonical slug: e.g., `lessons/n1-w1-les.html` .. `lessons/n4-w5-les.html`)
- **Round 4 — Pre-Rendered Weekly Video Assets (15 files):**
  - `media/w{1..5}-uitleg.mp4`, `media/w{1..5}-uitleg.webm`, `media/w{1..5}-uitleg.vtt`
- **Round 4 — Audio Narration Manifest & Drop-in Location:**
  - `assets/audio/narration-manifest.json`
  - Generated MP3 paths (when teacher runs ElevenLabs CLI): `assets/audio/n<1-4>/w<1-5>/<clipId>.mp3`

### 2. Normative `VerifyCode` & `SafeStorage` Contract (`src/shared/core.js`)
- `STORAGE_KEY = 'rocva_cyber_v1'`, `PASS_THRESHOLD = 80`, **`VERIFY_SALT = 'ROCVA_CYBER_MBO_2026'`**.
- `payload = "v1|N" + level + "|W" + week + "|" + score + "|" + normalized + "|ROCVA_CYBER_MBO_2026"` (UTF-8 FNV-1a 32-bit folded to 4 uppercase hex).
- Backward-compatible `SafeStorage` top-level `lessons` support (`SafeStorage.getLessonProgress(level, week)` / `SafeStorage.saveLessonProgress(level, week, patch)`):
  - `store.lessons["n<L>-w<W>"] = { completedPhases: [1..5], openerAnswer: "...", checkedChecklist: [...], reflection: { confidence: 1..5, privateAction: "...", stageAction: "..." }, updatedAt: ISO }` (preserved across `saveGameResult()` and self-healed on corrupt payloads).

### 3. Lesson Data & Narration Manifest Contract (M8 ↔ M9/M10/M11/M12/M13)
- **`src/lessons/lesson-data.js`** (`window.ROCVA_LESSONS` + Node CommonJS `module.exports`, strictly **ES5 `var` literals** so `build_imscc.py` / `build_lessons.py` can parse it cleanly in pure Python stdlib without Node):
  - `ROCVA_LESSONS.version = '1.0.0'`
  - `ROCVA_LESSONS.weeks["1".."5"]`: `{ week, slug, title, shortTitle, themeRule, model3dId, model3dTitle, videoTitle, videoScenes: [4 scenes: { index, id, title, visualType, durationSec, keyPoint }], levels: { "1".."4": { level, week, totalMinutes, phaseMinutes: [f1,f2,f3,f4,f5], introClipId, leerdoelen: [3], bpvContext, opener: { prompt, options: [{ id, label, feedback, isRecommended }] }, theoryBlocks: [{ heading, body, ruleRef }], model3dSteps: [5 steps: { step, hotspotId, title, pillar, body, clipId }], videoNarration: [4 scenes: { sceneIndex, clipId, text, captions: [{ start, end, text }] }], caseDossier: { id, incidentId, title, contextBadge, scenarioNl, timeline: [{ step, dateLabel, event }], redFlagIds: [...], analysisQuestions: [{ id, question, hint, modelAnswer }], checklistTitle, checklistItems: [{ id, text }] }, reflection: { summaryPoints: [3], selfCheckPrompts: [2..3], privatePlaceholder, stagePlaceholder }, teacherPlan: { materials: [...], phaseGuide: [{ phase, minutes, werkvorm, guidance }], differentiationTips: [...], discussionQuestions: [3], caseAnswerKey: [...], careNote } } } }`
  - **N1 Readability Rule:** Every student-facing sentence in `level === 1` (`opener`, `theoryBlocks`, `model3dSteps`, `videoNarration`, `caseDossier.scenarioNl`/`timeline`/`analysisQuestions`/`checklistItems`, `reflection`) MUST be **≤12 words/sentence** (matching `test_m1_core.py` & `test_m6_imscc.py`) and zero unguided N4 jargon.
  - **Trauma-Informed Sextortion Rule (W5):** Explicitly affirm `"Het is niet jouw schuld"` / `"Het is nooit jouw schuld"`, zero victim-blaming, zero explicit descriptions.
- **`assets/audio/narration-manifest.json`** (200 clips: `n<1-4>-w<1-5>-intro`, `n<1-4>-w<1-5>-3d-s<1-5>`, `n<1-4>-w<1-5>-video-s<1-4>`):
  - Schema: `{ schemaVersion: "1.0.0", provider: "elevenlabs", apiEndpoint: "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}", defaultModelId: "eleven_multilingual_v2", defaultOutputFormat: "mp3_44100_128", voiceId: null, voiceName: null, updatedAt: "...", clips: { "<clipId>": { id, level, week, kind, index, title, text, textSha256, cacheSha256, file, status: "pending"|"generated", estimatedDurationSec, durationSec, voiceSettings: { stability, similarity_boost, style, use_speaker_boost, speed }, subtitles: [{ start, end, text }] } } }`
- **`src/lessons/narration.js`** (`window.ROCvANarration` + Node CommonJS):
  - API: `{ init(manifest, opts), getClip(clipId), getVoiceSource(clipId), getBadgeInfo(clipId), play(clipId, callbacks), pause(), stop(), isPlaying(), setRate(r), setMuted(bool) }`
  - Strict Priority: `(1)` Local MP3 ONLY if `clip.status === "generated"` (never probes missing files → zero 404 console errors) → `(2)` Dutch `speechSynthesis` (`nl-NL`, silent-safe `onerror`) → `(3)` Timed caption cue fallback.
  - Honest Badge Contract: `data-voice-source="elevenlabs" | "speech-synthesis" | "captions-only"` — NEVER claims ElevenLabs is active when `status !== "generated"`.
- **`scripts/generate_elevenlabs_audio.py`** (pure Python 3.12 stdlib):
  - Flags: `--manifest`, `--out-dir`, `--voice-id`, `--model` (default `eleven_multilingual_v2`), `--output-format` (default `mp3_44100_128`), `--weeks`, `--levels`, `--kinds`, `--concurrency` (default `1`, max `5`), `--dry-run`, `--list-voices`, `--verify-voice`, `--scan-existing`, `--force`, `--rebuild-manifest`, `--api-base-url`, `--mux-videos`.
  - MUST omit `language_code` when `model == "eleven_multilingual_v2"`; clamp `speed` to `[0.7, 1.2]` (omit on `eleven_v3`/`eleven_v4`); pass `output_format` as query parameter; never leak `xi-api-key`.

### 4. Interactive 3D Instructional Engine Contract (M9 ↔ M11 ↔ E2E-R4)
- **`src/lessons/engine3d.js`** (`window.ROCvA3D`) & **`src/lessons/models3d-w{1..5}.js`** (`window.ROCVA_3D_MODELS["w1".."w5"]`):
  - `ROCvA3D.mount(stageEl, { scene, steps, onStepChange, onInteract, preferRenderer })` returns controller `{ setStep(n), nextStep(), prevStep(), rotateBy(dYaw, dPitch), zoomBy(delta), resetView(), getState(), destroy() }`.
  - Renders WebGL1 (`preserveDrawingBuffer: true`) primary with automatic transparent fallback to Canvas2D 3D software renderer (when WebGL unavailable or `?renderer=2d` or `preferRenderer === 'canvas2d'`).
  - Sets live public DOM attributes on `stageEl`: `data-model3d-renderer="webgl|canvas2d"`, `data-model3d-yaw`, `data-model3d-pitch`, `data-model3d-zoom`, `data-model3d-active-step="1..5"`.
  - Projects all 5 hotspots (`[data-hotspot-id="h1..h5"]`) as real DOM `<button>` elements inside `[data-model3d-hotspots]`, `>=44×44px`, clamped inside stage bounds, WCAG 2.1 AA contrast, zero hover-only clues, synced with companion step buttons `[data-model3d-step="1..5"]`.
  - Supports mouse drag, 1-finger touch drag, keyboard (`ArrowLeft`/`ArrowRight`/`ArrowUp`/`ArrowDown`/`+`/`-`/`R`/`1`–`5`), and respects `prefers-reduced-motion: reduce`.

### 5. Hybrid Video Studio & Pre-Rendered Media Contract (M10 ↔ M11 ↔ M13 ↔ E2E-R4)
- **`src/lessons/video-studio.js`** (`window.ROCvAVideoStudio`):
  - `ROCvAVideoStudio.mount(containerEl, { week, level, storyboard, narrationClips, narrationEngine, mediaPaths })` returns controller `{ play(), pause(), togglePlay(), seekTo(sec), goToScene(idx), setSpeed(rate), setCaptionsVisible(bool), getState(), destroy() }`.
  - Renders 16:9 `<canvas data-video-canvas>` animated ROCvA motion-graphics storyboard (4 scenes per week), controls (`[data-video-play]`, `[data-video-prev]`, `[data-video-next]`, `[data-video-scrubber]`, `[data-video-speed]`, `[data-video-captions-toggle]`, `[data-video-captions]`, `[data-video-transcript-toggle]`, `[data-voice-source-badge]`), all `>=44×44px`, zero hover-only clues, static keyframe mode under `prefers-reduced-motion: reduce`.
  - Over `http:`/`https:` ONLY (never in `file://` or static HTML attrs so `allow_relative_local=False` passes cleanly!), optionally offers a mode switch/download button to play or download `../media/w<W>-uitleg.mp4` / `.webm`.
- **`scripts/build_media.py`**:
  - CLI: `python3 scripts/build_media.py [--weeks 1 2 3 4 5] [--check] [--mux-audio assets/audio]`
  - Uses pre-installed `av` (PyAV 19.0.2) + `PIL` (Pillow 13.0.0) + `DejaVuSans-Bold.ttf` to produce deterministic `media/w{1..5}-uitleg.mp4` (H.264+AAC `+faststart`), `media/w{1..5}-uitleg.webm` (VP9+Opus), and `media/w{1..5}-uitleg.vtt` (valid `WEBVTT` Dutch captions). Total size across all 15 files target `<= 6 MB`.

### 6. Stable Public DOM Contract (Portal, Teacher Hub, Games & Complete Lessons)
- **Portal (`index.html`) — PRESERVE EXISTING + ADD LESSON LAUNCHERS:**
  - Frozen: exact 3 `<link>`, 4 `<script>`, 0 static `<iframe>`, 0 `[title]`, 0 `fetch()`, 0 direct `localStorage`, exact 4 tabs (`[data-tab="lessen|uitleg|gebeurtenissen|paspoort"]`), `[data-level-select="1..4"]`, 5 `[data-week-card="1..5"]`, exact 5 `[data-launch-game="n<1-4>-w<1-5>"]`, 6-SVG BBox containment, `[data-print-passport]` (exact 1 A4 portrait page).
  - New: exact 5 `[data-launch-lesson="n<1-4>-w<1-5>"]` anchors pointing to `lessons/n<1-4>-w<1-5>-les.html` + `[data-lesson-progress-badge="1..5"]`.
- **Teacher Hub (`docent.html`) — PRESERVE EXISTING + ADD LESPLANNEN & ELEVENLABS:**
  - Frozen: exact 3 `<link>`, 4 `<script>`, 0 `<a href*="canvas-export">`, `[data-verify-code-input]`, `[data-verify-name-input]`, `[data-verify-submit]`, `[data-verify-result]`, `[data-embed-level]`, `[data-embed-week]`, `[data-embed-code]` (defaulting to `games/n<L>-w<W>-<slug>.html?embed=true`!).
  - New: `[data-embed-target="game|lesson"]` mode switch (default `game`), `#lesplannen` (`[data-plan-level]`, `[data-plan-week]`, `[data-teacher-plan-view]`, `[data-print-lesson-plan]`), `#elevenlabs-audio` (`[data-elevenlabs-status]`).
- **Complete Lessons (`lessons/n<1-4>-w<1-5>-les.html`):**
  - Document contract: `lang="nl"`, UTF-8 `<meta charset>`, responsive `<meta name="viewport">`, non-empty `<title>` & `<meta name="description">`, single `<h1>`, `<header>`, single `<main>`, `0` external/relative static asset refs (`allow_relative_local=False`), `0` Westpoort references, ROC van Amsterdam inline logo & palette, `>=44×44px` touch targets, `0` hover-only clues, `?embed=true` hiding `[data-hide-in-embed]`.
  - Landmarks: `[data-lesson-root]`, `[data-lesson-level="1..4"]`, `[data-lesson-week="1..5"]`, `[data-phase-nav]`, `[data-phase-btn="1..5"]`, `[data-phase-panel="1..5"]`, `[data-opener-option]`, `[data-model3d-stage]`, `[data-model3d-canvas]`, `[data-model3d-hotspots]`, `[data-hotspot-id]`, `[data-model3d-step="1..5"]`, `[data-model3d-callout]`, `[data-model3d-rotate]`, `[data-model3d-zoom]`, `[data-video-player]`, `[data-video-canvas]`, `[data-video-play]`, `[data-video-scrubber]`, `[data-video-captions]`, `[data-video-transcript-toggle]`, `[data-video-speed]`, `[data-voice-source-badge]`, `[data-case-dossier]`, `[data-checklist-root]`, `[data-print-naslagkaart]`, `[data-lesson-launch-game="n<1-4>-w<1-5>"]`, `[data-reflection-form]`, `[data-reflection-save]`, `[data-reflection-copy]`.

### 7. Complete-Lesson Canvas LMS `.imscc` Contract (M13 ↔ E2E-R4)
- CLI build: `python3 scripts/build_imscc.py [--base-url https://meuwsene-rocva.github.io/Cyber-awareness] [--out-dir canvas-export]` (pure Python stdlib, bit-deterministic).
- CLI validate: `python3 -I scripts/validate_imscc.py canvas-export/` (exits `0` with `0` issues).
- Emitted archives (5 unchanged canonical names):
  - `cyber-awareness-mbo-alle-niveaus.imscc`: 6 modules, **45 wiki pages** (5 core + 20 `n<L>-week-<W>-uitleg.html` + 20 `n<L>-week-<W>-3d-video.html`), **20 assignments** (Dual-Delivery game + Fase 5 Reflectie), **20 `web_resources/games/*.html`** (exact SHA-256), **20 `web_resources/lessons/*.html`** (exact SHA-256, zero-CDN verified), **15 `web_resources/media/w{1..5}-uitleg.{mp4,webm,vtt}`**.
  - `cyber-awareness-mbo-niveau-{1..4}.imscc`: 6 modules, **15 wiki pages** (5 core + 5 uitleg + 5 3d-video), **5 assignments**, **5 `web_resources/games/*.html`**, **5 `web_resources/lessons/*.html`**, **15 `web_resources/media/*`**.
- Strict Canvas HTML allowlist (`STRICT_122_CANVAS_CSS`): zero `font-weight` (use `<strong>`), zero `rel` on `<a>`, zero `sandbox` on `<iframe>`, `scope="col"` on `<th>`, N1 ≤12 words/sentence outside `<details>`, zero Westpoort references, `<video controls="controls" playsinline="playsinline" preload="metadata" width="854" height="480">` + `<source>` + `<track>` strictly using allowlisted attributes!

---

## Verification & Quality Gates
- **Unit tests (per milestone & full suite)**: `python3 -m unittest discover -s tests/unit -p "test_m*.py" -v`
- **JS syntax checks**: `node --check` on all `.js` modules + extracted `<script>` blocks of compiled `.html` games and lessons.
- **Standalone game & lesson build + zero-CDN check**: `python3 scripts/build_games.py --check-only --require-all` & `python3 scripts/build_lessons.py --check-only --require-all`.
- **Media check**: `python3 scripts/build_media.py --check`.
- **ElevenLabs dry-run check**: `python3 scripts/generate_elevenlabs_audio.py --dry-run`.
- **Canvas `.imscc` validation**: `python3 -I scripts/validate_imscc.py canvas-export/` + `unzip -t canvas-export/*.imscc`.
- **Zero-Westpoort check**: 0 occurrences across all production files & all 5 `.imscc` archives.
- **E2E Suite**: `python3 tests/e2e/run_e2e.py --self-test --verify-counts -v` and sequential `--tier 1` → `--tier 2` → `--tier 3` → `--tier 4` → `--all -v` (100% PASS required in M14 Phase 1 before Phase 2 Adversarial Hardening).
