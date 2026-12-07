# Cyber Awareness MBO (Niveaus 1–4) — 5-Weekse Praktijkmodule

**ROC van Amsterdam — Alle mbo-colleges**

Een volledige, praktijkgerichte **5-weekse lessenserie Cyber Awareness** voor **alle vier de niveaus van het mbo** (Niveau 1 Entree, Niveau 2 Basisberoeps, Niveau 3 Vakopleiding en Niveau 4 Middenkader). Elke opdracht is een **praktische, actiegestuurde HTML-game** met browser-native SVG- en HTML5 Canvas 2D-graphics, 21 geverifieerde echte cyberincidenten (2011–2026) en heldere Nederlandse uitleg volgens de 3-pijlerdidactiek **Herkennen → Voorkomen → Handelen & Melden**.

- **100% Zero-CDN & Offline-first**: werkt identiek op GitHub Pages (HTTPS), lokale HTTP, `file://`, Chromebooks, iPads en in Canvas LMS.
- **20 Zelfstandige Single-File HTML-Games**: 5 lesweken × 4 echt gedifferentieerde MBO-niveaus.
- **ROCvA Certificaat (≥80%) & Verificatiecodes**: deterministische FNV-1a-code (`ROCVA-N<1-4>-W<1-5>-<SCORE>-<4HEX>`) voor directe controle in Canvas SpeedGrader.
- **Dual-Delivery Canvas LMS `.imscc`-exports**: 1 masterpakket voor alle niveaus + 4 losse pakketten per MBO-niveau.

---

## Direct starten (Online & Offline)

- **Online via GitHub Pages**: `https://meuwsene-rocva.github.io/Cyber-awareness/`
- **Studentenportaal (5-Weekse Route, Uitleg, 21 Incidenten & Voortgangspaspoort)**: [index.html](index.html)
- **Docentenhub (Verificatiecode-Checker, Canvas Embed-Generator & Dekkingsmatrix)**: [docent.html](docent.html)
- **Lokaal openen zonder server**: dubbelklik direct op [index.html](index.html), [docent.html](docent.html) of een van de 20 losse games in `games/` (`file://` wordt volledig ondersteund zonder CORS-fouten).
- **Lokaal testen via HTTP**:
  ```bash
  python3 -m http.server 8000
  # Open http://127.0.0.1:8000/index.html en http://127.0.0.1:8000/docent.html
  ```

---

## Lesopbouw: 4 MBO-niveaus & Officiële Kaders

Elke lesweek is inhoudelijk, taalkundig en interactief gedifferentieerd over alle vier de MBO-niveaus:

| MBO-niveau | NLQF / EQF | Taalniveau | MBO Raad 3.1 (Gebied 4) | SBB Keuzedeel | Didactische ondersteuning |
|---|---|---|---|---|---|
| **Niveau 1 — Entree** | NLQF 1 / EQF 1 | 1F / A2–B1 | Oriëntatie op Niveau A (`4.1` & `4.2`) | Voorbereiding `K0022` | Korte zinnen (≤12 woorden), grote ≥44px knoppen, onbeperkte hints, ingebouwde voorleesknop (`speechSynthesis`) |
| **Niveau 2 — Basisberoeps** | NLQF 2 / EQF 2 | 2F / B1 | Niveau A (`4.1` & `4.2`) | `K0022` Digitale vaardigheden basis | Praktische scenario's voor privé, school en eerste stage; begeleide check-tools & 2FA/KopieID |
| **Niveau 3 — Vakopleiding** | NLQF 3 / EQF 3 | 2F (BPV) / B1–B2 | Niveau B (`4.1` & `4.2`) | `K0022` / opstap `K0023` | Zelfstandige BPV-casuïstiek, foutloze AI-phishing, account-herstel, BYOD, voice-cloning & crypto |
| **Niveau 4 — Middenkader** | NLQF 4 / EQF 4 | 3F / B2 | Niveau B–C (`4.1` & `4.2`) | `K0023` Digitale vaardigheden gevorderd | SMTP-headers (`SPF/DKIM/DMARC`), IAM/RBAC, 4-ogenprincipe, SOC-isolatie, AVG 72u AP-meldplicht & collega's coachen |

### Verankering in Nederlandse & Europese Kaders
- **MBO Raad Servicedocument 3.1 (mei 2026)**: Gebied 4 Veiligheid (`4.1 Beveiligen van apparaten`, `4.2 Beschermen van persoonlijke gegevens en privacy`, niveaus A/B/C; `4.3` is gemarkeerd als `nvt` in MBO Raad 3.1 en wordt in deze module expliciet geborgd via DigComp 3.0 Area 4.3 & Vitaal burgerschap).
- **DigComp 3.0 Area 4 (JRC 2025)**: alle 17 statements uit `CS4.1.*`, `CS4.2.*` en `CS4.3.*`, inclusief de expliciete `[AI-E]`-statements `CS4.1.07` en `CS4.1.10`.
- **SBB Keuzedelen**: `K0022` (Digitale vaardigheden basis) en `K0023` (Digitale vaardigheden gevorderd).
- **Burgerschap (WEB)**: alle 4 dimensies (*Politiek-juridisch*, *Economisch*, *Sociaal-maatschappelijk*, *Vitaal*) voorbereid op het verplichte **instellingsexamen burgerschap per 1 augustus 2027**.
- **Inhoudelijke kern**: 6 Gouden Basisregels, 9 Universele Red Flags (met nadrukkelijke NCSC-waarschuwing dat AI-gepolijste phishing nul spelfouten heeft), 12 DTC Phishing Bingo-signalen, vast 8-Stappenplan, alle 13 officiële Nederlandse meldpunten + 6 ondersteunende Nederlandse tools (`KopieID-app`, `Publicroam`, `No More Ransom`, `Autoriteit Persoonsgegevens AP 72u`, `ChangeYourGame`, `AFM-registers`) en 21 geverifieerde cyberincidenten (o.a. DigiNotar, WannaCry, NotPetya/Maersk, Pathé, Universiteit Maastricht, Hof van Twente `Welkom2020`, GGD, Bakker Logistiek/AH, VDL, MediaMarkt, KNVB, Arup Deepfake, Politie NL, TU Eindhoven, Clinical Diagnostics, Canvas LMS, Ahold Delhaize, Bol.com/Brabantia, Crelan, Belastingdienst, DNC).

---

## Alle 20 Complete 5-Fasen Lessen (3D-Model, Uitlegvideo, Casus & Praktijkgame)

Elke complete les biedt een 5-fasen opbouw (*Start → 3D-Instructiemodel & Uitlegvideo → Echte Praktijkcasus & A4-Naslagkaart → Praktijkgame ≥80% → Reflectie & Canvas-kopie*) en werkt 100% Zero-CDN & offline:

| Lesweek & 3D-Model | Niveau 1 (Entree) | Niveau 2 (Basisberoeps) | Niveau 3 (Vakopleiding) | Niveau 4 (Middenkader) |
|---|---|---|---|---|
| **Week 1** — 3D Phishing Werkplek & QR-Desk | [Complete Les N1 W1](lessons/n1-w1-les.html) | [Complete Les N2 W1](lessons/n2-w1-les.html) | [Complete Les N3 W1](lessons/n3-w1-les.html) | [Complete Les N4 W1](lessons/n4-w1-les.html) |
| **Week 2** — 3D Accountkluis, 2FA & KopieID-Lagen | [Complete Les N1 W2](lessons/n1-w2-les.html) | [Complete Les N2 W2](lessons/n2-w2-les.html) | [Complete Les N3 W2](lessons/n3-w2-les.html) | [Complete Les N4 W2](lessons/n4-w2-les.html) |
| **Week 3** — 3D Fraude, Deepfake & Betaalketen | [Complete Les N1 W3](lessons/n1-w3-les.html) | [Complete Les N2 W3](lessons/n2-w3-les.html) | [Complete Les N3 W3](lessons/n3-w3-les.html) | [Complete Les N4 W3](lessons/n4-w3-les.html) |
| **Week 4** — 3D Netwerktopologie & Ransomware-Isolatie | [Complete Les N1 W4](lessons/n1-w4-les.html) | [Complete Les N2 W4](lessons/n2-w4-les.html) | [Complete Les N3 W4](lessons/n3-w4-les.html) | [Complete Les N4 W4](lessons/n4-w4-les.html) |
| **Week 5** — 3D Cyber Response Desk & 8-Stappenplan | [Complete Les N1 W5](lessons/n1-w5-les.html) | [Complete Les N2 W5](lessons/n2-w5-les.html) | [Complete Les N3 W5](lessons/n3-w5-les.html) | [Complete Les N4 W5](lessons/n4-w5-les.html) |

---

## Alle 20 Praktische HTML-Games (5 Weken × 4 Niveaus)

Elke link hieronder opent rechtstreeks de zelfstandige, zero-CDN HTML-game:

| Lesweek & Thema | Niveau 1 (Entree) | Niveau 2 (Basisberoeps) | Niveau 3 (Vakopleiding) | Niveau 4 (Middenkader) |
|---|---|---|---|---|
| **Week 1** — Phishing, Smishing, Quishing & Social Engineering | [Berichten-Check: Nep of Echt?](games/n1-w1-phishing.html) | [Phishing, Smishing & QR-Inspector](games/n2-w1-phishing.html) | [AI-Phishing & Stage-Balie Detective](games/n3-w1-phishing.html) | [E-mailheaders (SPF/DKIM/DMARC) & CEO-Fraude Lab](games/n4-w1-phishing.html) |
| **Week 2** — Accounts, Wachtwoorden, 2FA & KopieID | [Wachtwoord-Kluis & School-PC Veilig](games/n1-w2-accounts.html) | [Kraak-Lab, 2FA & KopieID-Werkbank](games/n2-w2-accounts.html) | [Account-Herstel, 2FA & KopieID BPV](games/n3-w2-accounts.html) | [IAM-Audit, M365/RDP-Hardening & Least Privilege](games/n4-w2-accounts.html) |
| **Week 3** — Online Fraude, Geldezels, Crypto & AI-Deepfakes | [Niet Gebeld = Geen Geld & Veilige Deal](games/n1-w3-fraude-ai.html) | [Smartphone-, Webshop- & Geldezel-Check](games/n2-w3-fraude-ai.html) | [Voice-Cloning, Nepbaan & Crypto-Scanner](games/n3-w3-fraude-ai.html) | [Deepfake CFO-Call, Address Poisoning & 4-Ogen-Protocol](games/n4-w3-fraude-ai.html) |
| **Week 4** — Ransomware, Updates, Netwerken & BYOD | [Veilige Werkplek, Wifi & Updates](games/n1-w4-ransomware-netwerk.html) | [Winkel- & Stage-Crisis: Stekker Eruit & Back-up](games/n2-w4-ransomware-netwerk.html) | [BYOD-Werkplek, Patch-Lab & Ransomware-Isolatie](games/n3-w4-ransomware-netwerk.html) | [SOC Netwerk-Segmentatie, Containment & AVG 72u](games/n4-w4-ransomware-netwerk.html) |
| **Week 5** — Cyber Response Desk, Welzijn & Praktijkexamen (≥80%) | [Hulp-Balie & Praktijkexamen (Niveau 1)](games/n1-w5-crisis-examen.html) | [Cyber Response Desk & Praktijkexamen (Niveau 2)](games/n2-w5-crisis-examen.html) | [Cyber Response Desk, Welzijn & Praktijkexamen (Niveau 3)](games/n3-w5-crisis-examen.html) | [SOC Crisis Command, AVG 72u & Praktijkexamen (Niveau 4)](games/n4-w5-crisis-examen.html) |

---

## ElevenLabs Docentstem & Ondersteunende Micro-Video's

- **Ondersteunende video's (`media/w{1..5}-uitleg.{mp4,webm,vtt}`)**: 5 compacte ROC van Amsterdam uitlegvideo's (H.264+AAC `+faststart` + VP9+Opus + Nederlandse WebVTT-ondertiteling) voor directe weergave in Canvas LMS en online lessen, plus de zero-CDN interactieve Motion-Video Studio in elke les.
- **ElevenLabs-pipeline (`scripts/generate_elevenlabs_audio.py`)**: 200 Nederlandse inspreekscripts in `assets/audio/narration-manifest.json` met eerlijke automatische fallback (`nl-NL speechSynthesis` + ondertiteling zolang er nog geen lokale MP3-bestanden zijn gegenereerd).

```bash
# 1. Beschikbare stemmen bekijken en veilig droogdraaien (zonder API-kosten)
export ELEVENLABS_API_KEY="sk_..."
python3 scripts/generate_elevenlabs_audio.py --list-voices
python3 scripts/generate_elevenlabs_audio.py --dry-run

# 2. Eigen docentstem genereren, in de 5 uitlegvideo's muxen en lessen + Canvas-pakketten hercompileren
python3 scripts/generate_elevenlabs_audio.py --voice-id JOUW_VOICE_ID --mux-videos
python3 scripts/build_lessons.py --require-all --check
python3 scripts/build_imscc.py --out-dir canvas-export
```

---

## ROCvA Certificaat (≥80%) & Verificatiecodes

- Elke praktijkgame ontgrendelt bij een score van **≥80%** het printbare/PDF/SVG **ROC van Amsterdam Certificaat** en een deterministische verificatiecode in het formaat:
  `ROCVA-N<1-4>-W<1-5>-<80-100>-<4HEX>`
- De 4-tekens hex-checksum wordt berekend met **FNV-1a 32-bit** over het UTF-8-payload met genormaliseerde studentnaam, niveau, week en score.
- Studenten leveren hun code (via **Tekstinvoer**) of certificaat (PDF/SVG) in via Canvas, kopiëren hun Fase 5 reflectie + code met één klik, of drukken hun complete 5-weken **Voortgangspaspoort** af in [index.html](index.html).
- Docenten controleren elke code binnen 2 seconden en 100% lokaal in de browser via de **Verificatiecode-Checker** en raadplegen alle 20 **Docentenlesplannen** in [docent.html](docent.html).

---

## Canvas LMS `.imscc`-pakketten & Dual-Delivery

De Canvas-exportpakketten (IMS Common Cartridge 1.1.0 + Canvas Extensions) staan onder `canvas-export/`:

- `canvas-export/cyber-awareness-mbo-alle-niveaus.imscc` — Masterpakket (alle 4 MBO-niveaus × 5 weken: 45 wikipagina's, 20 opdrachten, 20 games, 20 complete lessen, 15 mediabestanden)
- `canvas-export/cyber-awareness-mbo-niveau-1.imscc` — MBO Niveau 1 (Entree / 1F)
- `canvas-export/cyber-awareness-mbo-niveau-2.imscc` — MBO Niveau 2 (Basisberoeps / 2F)
- `canvas-export/cyber-awareness-mbo-niveau-3.imscc` — MBO Niveau 3 (Vakopleiding / 2F-BPV)
- `canvas-export/cyber-awareness-mbo-niveau-4.imscc` — MBO Niveau 4 (Middenkader / 3F)
- Zie ook `canvas-export/README-CANVAS.md` en de importhandleiding in [docent.html](docent.html).

### Importeren in Canvas LMS
1. Open je Canvas-cursus en ga naar **Instellingen**.
2. Klik op **Cursusinhoud importeren**.
3. Kies **Canvas Cursus Exportpakket** (*Canvas Course Export Package*).
4. Selecteer het gewenste `.imscc`-bestand, kies **Alle inhoud** en klik op **Importeren**.

### Waarom Dual-Delivery?
Omdat Canvas Files geüploade HTML-previews standaard sandboxed zonder JavaScript (`allow-scripts`), combineert elke les en opdracht in de `.imscc`-pakketten twee volledig werkende routes:
1. **Interactieve HTTPS `<iframe>`-embed (`?embed=true`)**: verbergt automatisch de buitenste header/footer en speelt direct met 3D-modellen, Video Studio, SVG, Canvas 2D en Web Audio in Canvas.
2. **Offline HTML-fallback & native `<video>`**: exact dezelfde zelfstandige zero-CDN HTML-lessen (`web_resources/lessons/*.html`), games (`web_resources/games/*.html`) en lokale MP4/WebM/VTT-uitlegvideo's (`web_resources/media/*`) via `$IMS-CC-FILEBASE$`.

---

## CLI-commando's (Bouwen, Valideren & Testen)

De game- en lesbuilders ([scripts/build_games.py](scripts/build_games.py), [scripts/build_lessons.py](scripts/build_lessons.py)), mediabuilder ([scripts/build_media.py](scripts/build_media.py)), ElevenLabs-CLI ([scripts/generate_elevenlabs_audio.py](scripts/generate_elevenlabs_audio.py)) en Canvas-exportscripts (`scripts/build_imscc.py`, `scripts/validate_imscc.py`):

```bash
# Alle 20 standalone HTML-games & 20 complete lessen bouwen & zero-CDN valideren
python3 scripts/build_games.py --require-all --check
python3 scripts/build_lessons.py --require-all --check
python3 scripts/build_media.py --check
python3 scripts/generate_elevenlabs_audio.py --dry-run

# Alle 5 Canvas LMS .imscc-pakketten bouwen & streng valideren
python3 scripts/build_imscc.py --base-url https://meuwsene-rocva.github.io/Cyber-awareness --out-dir canvas-export
python3 -I scripts/validate_imscc.py canvas-export/

# JavaScript-syntax en unit- & Playwright-tests uitvoeren
node --check portal/portal.js
python3 -m unittest discover -s tests/unit -p "test_m*.py" -v

# Opaque-box E2E-suite (zie TEST_INFRA.md)
python3 tests/e2e/run_e2e.py --list
python3 tests/e2e/run_e2e.py --all -v
```

---

## Projectstructuur & Documentatie

```text
Cyber-awareness/
├── index.html                  # Studentenportaal (5-Weekse Route + Complete Lessen, Uitleg, 21 Incidenten, Paspoort)
├── docent.html                 # Docentenhub (Verificatiecode-Checker, Dual Embed, Docentenlesplannen, ElevenLabs)
├── portal/                     # ROC van Amsterdam portaal- & printstijlen + runtime
├── assets/
│   ├── logo-rocva.svg          # Officieel ROC van Amsterdam split-logo
│   └── audio/narration-manifest.json # 200 Nederlandse spraakscripts (ElevenLabs v1)
├── media/                      # 15 pre-rendered micro-video's (w1..w5 .mp4/.webm/.vtt)
├── src/
│   ├── shared/                 # Gedeelde tokens, basis-CSS, curriculum-data, SVG-bibliotheek en kernruntime
│   ├── weeks/w1..w5/           # Weekmodules voor de 20 praktijkgames
│   └── lessons/                # Complete-les data, 3D-engine, 5 3D-modellen, Video Studio, narratie & shell
├── games/                      # 20 zelfstandige single-file HTML-games (n1..n4 × w1..w5)
├── lessons/                    # 20 zelfstandige complete 5-fasen HTML-lessen (n1..n4 × w1..w5)
├── scripts/                    # Build-, media-, ElevenLabs- en Canvas .imscc-scripts
├── canvas-export/              # 5 Canvas LMS .imscc-pakketten + README-CANVAS.md
├── tests/                      # Unit-, browser- (Playwright) en opaque-box E2E-tests
├── PROJECT.md                  # Architectuur, contracten en volledige feature-inventaris
└── TEST_INFRA.md               # Onafhankelijke E2E-testarchitectuur en kwaliteitseisen
```

- Zie [PROJECT.md](PROJECT.md) voor de volledige architectuur, data- en verificatiecontracten.
- Zie [TEST_INFRA.md](TEST_INFRA.md) voor de onafhankelijke 4-tier E2E-testinfrastructuur.

---

## Bronnen & Pedagogische Zorg

- **Nederlandse & Europese kernbronnen**: ROC van Amsterdam (alle mbo-colleges), NCSC / Veiliginternetten.nl, Digital Trust Center (DTC), Alert Online, Politie Nederland, Fraudehelpdesk, HALT (incl. `ChangeYourGame`), Rijksoverheid (`KopieID-app`, CMI), Autoriteit Persoonsgegevens (AP), EBA (European Banking Authority), MBO Raad Servicedocument 3.1 (mei 2026) en Europese Commissie / JRC DigComp 3.0 (2025).
- **Trauma-informed zorgregel (Sextortion & Deepnudes)**: alle lesmaterialen en praktijkgames hanteren strikt een niet-beschuldigende benadering (*"Het is nooit jouw schuld. Het is niet jouw schuld."*) met directe routering naar **Helpwanted.nl**, **Politie afdeling Zeden (`0900-8844`)**, **Meldknop.nl** en **Slachtofferhulp Nederland (`0900-0101`)**, en stimuleren een open, veilige meldcultuur op school en stage.
