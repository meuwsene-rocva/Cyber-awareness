# Canvas LMS Import- & Beheerhandleiding — Cyber Awareness MBO (Niveaus 1–4)

**ROC van Amsterdam (Alle mbo-colleges)**  
5-weekse praktijkmodule *Cyber Awareness MBO* als spec-conforme **IMS Common Cartridge 1.1.0 + Canvas Extensions (`cccv1p0.xsd`)** exportpakketten (`.imscc`).

---

## 1. Overzicht & Keuzetabel van de 5 `.imscc`-Pakketten

Elke cursus kan als totaalpakket (alle 4 MBO-niveaus samen) of per afzonderlijk MBO-niveau direct in Canvas LMS worden geïmporteerd. Alle 5 pakketten zijn bit-voor-bit deterministisch gebouwd met uitsluitend de Python 3.12 standaardbibliotheek.

| `.imscc`-bestand | Doelgroep / Niveau | Taalniveau & Kaders | Modules | Wiki-pagina's | Opdrachten | Opdrachtengroepen | Offline Games + Lessen | Media (MP4/WebM/VTT) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `cyber-awareness-mbo-alle-niveaus.imscc` | **Master (alle niveaus 1–4)** | 1F t/m 3F · MBO Raad A–C | 6 | 45 | 20 | 4 (25% per niveau) | 20 games + 20 lessen | 15 |
| `cyber-awareness-mbo-niveau-1.imscc` | **MBO Niveau 1 (Entree)** | 1F / A2–B1 (≤12 woorden/zin) · Oriëntatie-A | 6 | 15 | 5 | 1 (100%) | 5 games + 5 lessen | 15 |
| `cyber-awareness-mbo-niveau-2.imscc` | **MBO Niveau 2 (Basisberoeps)** | 2F basis · MBO Raad A · SBB `K0022` | 6 | 15 | 5 | 1 (100%) | 5 games + 5 lessen | 15 |
| `cyber-awareness-mbo-niveau-3.imscc` | **MBO Niveau 3 (Vakopleiding)** | 2F beroepsgericht / BPV · MBO Raad B · `K0022`/`K0023` | 6 | 15 | 5 | 1 (100%) | 5 games + 5 lessen | 15 |
| `cyber-awareness-mbo-niveau-4.imscc` | **MBO Niveau 4 (Middenkader)** | 3F · MBO Raad B–C · `K0023` | 6 | 15 | 5 | 1 (100%) | 5 games + 5 lessen | 15 |

### Inhoud per pakket
- **Module 1 — Start & Naslagwerk**:
  - `Welkom & Start` (ingesteld als **Cursusstartpagina** via `default_view = wiki` en `front_page = true`)
  - `De 6 Basisregels, 9 Rode Vlaggen & Phishing Bingo` (incl. NCSC AI-waarschuwing dat nepmails geen spelfouten meer hoeven te bevatten)
  - `Vast 8-Stappenplan & 13 Nederlandse Meldpunten` (incl. 6 check-tools en trauma-geïnformeerde, schaamtevrije hulp bij sextortion: `Helpwanted.nl`, Politie Zeden `0900-8844`, `Meldknop.nl`, Slachtofferhulp `0900-0101`)
  - `Echte Gebeurtenissen — 21 Geverifieerde Incidenten` (2011–2026: o.a. DigiNotar, WannaCry, NotPetya/Maersk, Pathé, UM, Hof van Twente `Welkom2020`, GGD, Bakker Logistiek/AH, VDL, MediaMarkt, KNVB, Arup Deepfake, Politie NL, TU/e, Clinical Diagnostics, Canvas/ShinyHunters, Ahold Delhaize, Bol.com/Brabantia, Crelan, Belastingdienst, DNC)
  - `Docentenhandleiding, Lesplannen, Kaders, ElevenLabs & SpeedGrader` (incl. 5-fasen lesopbouw, 3D-modellen, Motion-Video Studio en instructie voor optionele ElevenLabs-stemopnames)
- **Modules 2 t/m 6 — Week 1 t/m Week 5** (volledige 5-fasen lesopbouw per week):
  - Per niveau een **Uitleg & Casus-pagina** (`n<1-4>-week-<1-5>-uitleg.html`) met leerdoelen (Fase 1), lesuitleg, geverifieerde casus + praktijkchecklist (Fase 3), basisregels, echte gebeurtenissen, meldpunten en link naar de 3D- & video-uitlegpagina.
  - Per niveau een **3D-Model & Uitlegvideo-pagina** (`n<1-4>-week-<1-5>-3d-video.html`) met Dual-Delivery interactieve complete 5-fasen les (`<iframe>` naar `/lessons/n<L>-w<W>-les.html?embed=true`), native Canvas `<video controls>` uitlegfilmpje (MP4 + WebM + Nederlandse WebVTT-ondertiteling vanuit `web_resources/media/`), offline les-download en uitklapbaar `<details>`-transcript.
  - Per niveau een native **Canvas-opdracht** (`100` punten, `published`) met Dual-Delivery praktijkgame (Fase 4) en reflectievragen + certificaatinlevering (Fase 5).

---

## 2. Stap-voor-stap Importeren in Canvas LMS

1. Open uw (lege of bestaande) cursus in **Canvas LMS**.
2. Klik links in de cursusnavigatie op **Instellingen** (*Settings*).
3. Klik rechts op **Cursusinhoud importeren** (*Import Course Content*).
4. Kies bij **Inhoudstype** (*Content Type*) voor **Common Cartridge 1.x-pakket** (*Common Cartridge 1.x Package*).
   - *Let op:* alle pakketten bevatten de verplichte Canvas-herkenningsvlag (`course_settings/canvas_export.txt` + `course_settings/*.xml`), waardoor Canvas ze automatisch als volledige Canvas-cursus met modules, startpagina, opdrachtengroepen en opdrachten importeert.
5. Selecteer bij **Bron** het gewenste `.imscc`-bestand uit `canvas-export/` (bijv. `cyber-awareness-mbo-niveau-2.imscc` of `cyber-awareness-mbo-alle-niveaus.imscc`).
6. Kies bij **Inhoud** (*Content*) voor **Alle inhoud** (*All content*).
7. Klik op **Importeren** (*Import*) en wacht tot de status op **Voltooid** (*Completed*) staat (meestal 5–20 seconden, zonder foutmeldingen).

### Controle-checklist na import
- **Startpagina (Home):** opent automatisch op *Welkom & Start — Cyber Awareness MBO* met de ROC van Amsterdam-banner en 5-weken routekaart.
- **Modules:** 6 gepubliceerde modules (*Start & Naslagwerk* + *Week 1* t/m *Week 5*) met correcte subheaders en inspringing.
- **Pagina's:** alle 15 (per niveau) of 45 (master) pagina's staan netjes onder *Pagina's*, met werkende interne links (automatisch omgezet vanaf `$WIKI_REFERENCE$`, `$CANVAS_OBJECT_REFERENCE$` en `$CANVAS_COURSE_REFERENCE$`).
- **Opdrachten:** 5 (per niveau) of 20 (master) gepubliceerde opdrachten in de juiste opdrachtengroep(en), met `100` punten en inlevervormen **Tekstinvoer** en **Bestandsupload**.
- **Bestanden (`Files`):** drie overzichtelijke mappen:
  - `games/` — 5 (per niveau) of 20 (master) zelfstandige zero-CDN `.html`-praktijkgames;
  - `lessons/` — 5 (per niveau) of 20 (master) zelfstandige zero-CDN `.html`-complete 5-fasen lessen (met 3D-model, Motion-Video Studio, casus en reflectie);
  - `media/` — alle 15 vooraf gerenderde uitlegvideo's (`w1-uitleg` t/m `w5-uitleg` in `.mp4`, `.webm` en `.vtt`).

---

## 3. Dual-Delivery: Direct Spelen & Leren in Canvas én 100% Offline Fallback

Canvas LMS plaatst HTML-bestanden die rechtstreeks vanuit *Canvas Bestanden* worden geopend in een strikte browser-sandbox (`sandbox="allow-same-origin"` **zonder** `allow-scripts`). Daardoor bevriest JavaScript als een HTML-game of complete les als losse *Bijlage* (*Attachment*) aan een module wordt gekoppeld.

Deze export lost dat volledig op met **Dual-Delivery** in zowel elke opdracht als elke 3D- & video-wiki-pagina:
1. **Direct ingesloten in Canvas (Online):**
   - Elke opdracht laadt de bijbehorende praktijkgame via een Canvas-toegestane `<iframe>` vanaf `<base-url>/games/n<L>-w<W>-<slug>.html?embed=true`.
   - Elke 3D- & video-pagina laadt de volledige 5-fasen les via een Canvas-toegestane `<iframe>` vanaf `<base-url>/lessons/n<L>-w<W>-les.html?embed=true` **én** bevat een native `<video controls>`-speler (MP4 + WebM + Nederlandse WebVTT-ondertiteling vanuit `$IMS-CC-FILEBASE$/media/`).
2. **Openen in nieuw tabblad:** voor kleinere Chromebook- of tabletschermen staat direct onder elke embed een link naar volledig scherm (`target="_blank"`).
3. **100% Offline Fallback (gebundeld in `.imscc`):** zowel de single-file HTML-game (`web_resources/games/`) als de complete 5-fasen les (`web_resources/lessons/`) en alle video/VTT-bestanden (`web_resources/media/`) zitten byte-voor-byte identiek in het pakket en zijn direct te downloaden via Canvas' interne linktoken:
   ```text
   $IMS-CC-FILEBASE$/games/n<L>-w<W>-<slug>.html?canvas_download=1&canvas_qs_download_frd=1
   $IMS-CC-FILEBASE$/lessons/n<L>-w<W>-les.html?canvas_download=1&canvas_qs_download_frd=1
   ```
   Omdat elke game en complete les **nul externe CDN-verzoeken** doet (alle CSS, JS, 3D-modellen, SVG's, Motion-Video Studio en Web Audio zitten ingebakken), werken de gedownloade bestanden direct lokaal in elke browser — ook zonder internet of achter een strenge schoolfirewall.

---

## 4. Beoordelen in Canvas SpeedGrader (≥80% Certificaat & Verificatiecode)

Elke praktijkopdracht staat ingesteld op:
- **Punten:** `100` (`grading_type = points`)
- **Slagingsdrempel in game:** **≥ 80%**
- **Inlevervormen (`submission_types`):** `online_text_entry,online_upload`
- **Toegestane extensies (`allowed_extensions`):** `pdf,png,jpg,jpeg,svg`

### Hoe levert de student in?
Zodra een student minimaal **80%** haalt in de game, vult de student op het certificaatscherm zijn/haar volledige voor- en achternaam (en optioneel klas) in en kiest één van twee routes via **Opdracht inleveren**:
1. **Tekstinvoer (snelst):** student plakt naam + unieke verificatiecode in het formaat:
   ```text
   ROCVA-N<1-4>-W<1-5>-<SCORE>-<4HEX>
   ```
   *(Voorbeeld: `ROCVA-N2-W1-92-A3F4`)*
2. **Bestandsupload:** student drukt op *Printen / Opslaan als PDF* of *Download Certificaat (SVG)* en uploadt het **ROC van Amsterdam Certificaat** (`.pdf`, `.svg`, `.png` of `.jpg`).

### Hoe controleert de docent de code?
Open de **Docentenhub (`docent.html`)** op uw hosting-URL (standaard `https://meuwsene-rocva.github.io/Cyber-awareness/docent.html`) en vul de code + volledige naam van de student in de **Verificatiecode-Checker** in. De checker herberekent deterministisch de FNV-1a 32-bit checksum (`v1|N<L>|W<W>|<SCORE>|<genormaliseerde naam>|ROCVA_CYBER_MBO_2026`) — 100% lokaal in de browser, zonder server of account.

---

## 5. Eigen Hosting-URL Instellen (`--base-url`) & Opnieuw Bouwen

Standaard verwijzen alle `<iframe>`-embeds en portaallinks naar:
```text
https://meuwsene-rocva.github.io/Cyber-awareness
```

Wilt u de 20 losse HTML-games en `docent.html` op een eigen ROCvA-webserver of intranet-HTTPS-domein hosten? Bouw alle 5 `.imscc`-pakketten opnieuw met één pure-Python commando (geen Node.js of externe packages nodig):

```bash
python3 -I scripts/build_imscc.py \
  --base-url https://cyber.rocva.nl/awareness \
  --out-dir canvas-export
```

- `--base-url` **moet** met `https://` beginnen (een afsluitende `/` wordt automatisch genormaliseerd; onveilige schema's zoals `http://` of `javascript:` worden geweigerd).
- **Tip voor Canvas-beheerders (CSP / iframe-allowlist):** voeg het gekozen HTTPS-domein toe aan de toegestane iframe-bronnen in Canvas Account Settings (indien uw instelling een strikte Content Security Policy hanteert). De `<iframe>`-tags bevatten bewust geen `sandbox`-attribuut zodat Canvas de interactieve game niet degradeert naar `sandbox=""`.

---

## 6. Geautomatiseerde Validatie & Testen

Alle controle- en testcommando's draaien in pure Python 3.12 standaardbibliotheek (`python3 -I` veilig):

```bash
# 1. Strenge 7-fasen Canvas .imscc validatie op alle 5 pakketten
python3 -I scripts/validate_imscc.py canvas-export/ --verbose

# 2. ZIP CRC-32 en archiefintegriteit met Info-ZIP
unzip -t 'canvas-export/*.imscc'

# 3. Volledige M6 unit- & negatieve mutatietestsuite (read-only op canvas-export/)
python3 -m unittest discover -s tests/unit -p "test_m6_*.py" -v
```

### Overzicht van de 7 Validatiefasen in `scripts/validate_imscc.py`
1. **Fase 1 — ZIP-container & Padhygiëne:** valideert CRC-32 (`testzip()`), volledige deflate-decompressie, afwezigheid van duplicaten, encryptie en padtraversal (`..`, `/`, `\`), en vereist `imsmanifest.xml` in de ZIP-root.
2. **Fase 2 — `imsmanifest.xml` (CC 1.1.0 & `:canvas_cartridge`):** controleert UTF-8, DTD/ENTITY-vrije XML, `IMS Common Cartridge` / `1.1.0`, `org_1`/`LearningModules`, unieke `xs:ID`-waarden, en zowel de manifest-resource als het fysieke bestand `course_settings/canvas_export.txt`.
3. **Fase 3 — `course_settings/*.xml` (`cccv1p0`):** controleert alle 5 verplichte instellingenbestanden (`course_settings.xml`, `module_meta.xml`, `assignment_groups.xml`, `files_meta.xml`, `context.xml`), geldige enums, afwezigheid van `<identifierref>` op `ContextModuleSubHeader` (in zowel `module_meta.xml` als `imsmanifest.xml`), en `files_meta.xml`-paden zonder `web_resources/`-voorvoegsel.
4. **Fase 4 — 100% Kruisverwijzingen:** controleert bidirectionele integriteit tussen manifest, ZIP-bestanden (geen ontbrekende of zwevende bestanden), modules (verbiedt `web_resources/*.html` als module-`Attachment`), opdrachtengroepen, `assignment_settings.xml` (`workflow_state="published"`) + `.html`-koppeling en wiki `<meta name="identifier">`.
5. **Fase 5 — Canvas Linktokens:** controleert dat elke `$IMS-CC-FILEBASE$`, `$WIKI_REFERENCE$`, `$CANVAS_OBJECT_REFERENCE$` en `$CANVAS_COURSE_REFERENCE$` verwijzing in HTML-attributen exact oplost naar een bestaand doel in het pakket.
6. **Fase 6 — Canvas HTML/CSS Allowlist & Dual-Delivery:** controleert alle `wiki_content/*.html` en opdracht-HTML (inclusief beveiliging tegen HTML5 dubbele-attribuut-omzeiling) tegen de `CanvasSanitize::SANITIZE`-allowlist (geen `<script>`, `<style>`, `<svg>`, `<button>`, `on*`, verboden `data-*`, `box-shadow`, `position: fixed|sticky`, `url(...)`) en verifieert dat elke opdracht zowel een `https://` `<iframe>` als een `$IMS-CC-FILEBASE$/games/...`-downloadlink bevat.
7. **Fase 7 — Zero-CDN Standalone Games, Lessen & Media:** voert een zelfstandige HTML5 + SVG/MathML + CSS Syntax Level 3 + actieve `data:`-URI-scan uit op elke gebundelde `web_resources/games/*.html` én `web_resources/lessons/*.html` om nul externe netwerkverzoeken te garanderen, en verifieert alle `web_resources/media/*.{mp4,webm,vtt}` container- en WebVTT-headers (`ftyp`/`moov`, EBML, `WEBVTT`).

---

## 7. Kwalificatiekaders & Privacy (AVG)

- **MBO Raad Servicedocument 3.1 (mei 2026):** Gebied 4 *Veiligheid* — competenties `4.1` (*Beveiligen van apparaten*) en `4.2` (*Beschermen van persoonlijke gegevens en privacy*) op niveaus **A**, **B** en **C**.
- **DigComp 3.0 (5e editie, 2025):** Area 4 (*Safety, wellbeing and responsible use*) — alle 17 relevante competentiecodes (`CS4.1.*`, `CS4.2.*`, `CS4.3.*`, inclusief AI-geletterdheid `CS4.1.07` & `CS4.1.10`).
- **SBB Keuzedelen:** `K0022` (*Digitale vaardigheden basis*, MBO 2–3) en `K0023` (*Digitale vaardigheden gevorderd*, MBO 3–4).
- **Burgerschap (WEB):** alle 4 dimensies (*Politiek-juridisch*, *Economisch*, *Sociaal-maatschappelijk*, *Vitaal*) voorbereid op het verplichte instellingsexamen vanaf **1 augustus 2027**.
- **AVG / Privacy-by-Design:** alle 20 praktijkgames draaien 100% lokaal in de browser van de student (`SafeStorage` onder `rocva_cyber_v1` met in-memory fallback). Er worden geen persoonsgegevens verstuurd naar externe servers, geen third-party cookies geplaatst en geen externe scripts, lettertypen of afbeeldingen geladen.
