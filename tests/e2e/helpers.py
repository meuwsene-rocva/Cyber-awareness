"""Opaque-box E2E test harness & shared helpers for Cyber Awareness MBO (N1-N4).

Strictly stdlib + lazy Playwright (`playwright.sync_api`). Importing this module
performs ZERO file I/O, ZERO network I/O, and ZERO browser launches.

All constants, selectors, curriculum facts, verification algorithms, and Canvas
`.imscc` validation rules derive solely from `ORIGINAL_REQUEST.md`,
`PROJECT.md § Feature Inventory & Interface Contracts`, `SCOPE.md`, and the
Step 0 survey specifications (strict opaque-box boundary).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import functools
import hashlib
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
from typing import Any, Callable, Iterable, Sequence
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
import zlib


# =============================================================================
# 1. PATHS, CANONICAL CONSTANTS & SELECTORS
# =============================================================================


def get_project_root() -> Path:
    """Return project root directory, honoring `CYBER_E2E_ROOT` override."""
    env_root = os.environ.get("CYBER_E2E_ROOT", "").strip()
    if env_root:
        return Path(env_root).resolve()
    return Path(__file__).resolve().parents[2]


LEVELS: tuple[int, ...] = (1, 2, 3, 4)
WEEKS: tuple[int, ...] = (1, 2, 3, 4, 5)

WEEK_SLUGS: dict[int, str] = {
    1: "phishing",
    2: "accounts",
    3: "fraude-ai",
    4: "ransomware-netwerk",
    5: "crisis-examen",
}

GAME_PATHS: dict[tuple[int, int], str] = {
    (level, week): f"games/n{level}-w{week}-{WEEK_SLUGS[week]}.html"
    for week in WEEKS
    for level in LEVELS
}

IMSCC_FILES: tuple[str, ...] = (
    "canvas-export/cyber-awareness-mbo-alle-niveaus.imscc",
    "canvas-export/cyber-awareness-mbo-niveau-1.imscc",
    "canvas-export/cyber-awareness-mbo-niveau-2.imscc",
    "canvas-export/cyber-awareness-mbo-niveau-3.imscc",
    "canvas-export/cyber-awareness-mbo-niveau-4.imscc",
)

VIEWPORT_DESKTOP: dict[str, int] = {"width": 1366, "height": 768}
VIEWPORT_IPAD: dict[str, int] = {"width": 768, "height": 1024}
VIEWPORT_IPAD_LANDSCAPE: dict[str, int] = {"width": 1024, "height": 768}

ROCVA_COLORS: dict[str, str] = {
    "red": "#ED1A3B",
    "red_hover": "#C8102E",
    "red_soft": "#FEF1F3",
    "anthracite": "#1B1918",
    "ink": "#2B3440",
    "slate": "#4A5A6B",
    "surface": "#F4F5F7",
    "card": "#FFFFFF",
    "border": "#DCE2EA",
    "success": "#0D8A52",
    "warning": "#B45309",
    "danger": "#B91C1C",
    "info": "#1D4ED8",
}

STORAGE_KEY: str = "rocva_cyber_v1"
PASS_THRESHOLD: int = 80

_DOCENT_SELECTORS: dict[str, str] = {
    "verify_code_input": "[data-verify-code-input]",
    "verify_name_input": "[data-verify-name-input]",
    "verify_submit": "[data-verify-submit]",
    "verify_result": "[data-verify-result]",
    "embed_level": "[data-embed-level]",
    "embed_week": "[data-embed-week]",
    "embed_code": "[data-embed-code]",
}

DOM_SELECTORS: dict[str, dict[str, str]] = {
    "portal": {
        "level_select": "[data-level-select]",
        "week_card": "[data-week-card]",
        "tab": "[data-tab]",
        "tab_lessen": '[data-tab="lessen"]',
        "tab_uitleg": '[data-tab="uitleg"]',
        "tab_gebeurtenissen": '[data-tab="gebeurtenissen"]',
        "tab_paspoort": '[data-tab="paspoort"]',
        "launch_game": "[data-launch-game]",
        "print_passport": "[data-print-passport]",
    },
    "docent": _DOCENT_SELECTORS,
    "teacher": _DOCENT_SELECTORS,
    "game": {
        "game_root": "[data-game-root]",
        "root": "[data-game-root]",
        "game_level": "[data-game-level]",
        "level": "[data-game-level]",
        "game_week": "[data-game-week]",
        "week": "[data-game-week]",
        "hud_score": "[data-hud-score]",
        "hud_errors": "[data-hud-errors]",
        "hud_progress": "[data-hud-progress]",
        "btn_reset": "[data-btn-reset]",
        "btn_mute": "[data-btn-mute]",
        "feedback_banner": "[data-feedback-banner]",
        "explanation_toggle": "[data-explanation-toggle]",
        "certificate_panel": "[data-certificate-panel]",
        "student_name_input": "[data-student-name-input]",
        "generate_cert_btn": "[data-generate-cert-btn]",
        "verify_code_output": "[data-verify-code-output]",
        "btn_print_cert": "[data-btn-print-cert]",
        "btn_download_cert": "[data-btn-download-cert]",
    },
    "embed": {
        "hide_in_embed": "[data-hide-in-embed]",
        "embed_root": 'html[data-embed="true"]',
    },
}

VALID_PORTAL_TABS: frozenset[str] = frozenset(
    {"lessen", "uitleg", "gebeurtenissen", "paspoort"}
)


def sel_level(level: int) -> str:
    """Return `[data-level-select="<level>"]` selector for MBO level 1..4."""
    if isinstance(level, bool) or level not in LEVELS:
        raise ValueError(f"Invalid MBO level {level!r}; expected 1..4")
    return f'[data-level-select="{level}"]'


def sel_week(week: int) -> str:
    """Return `[data-week-card="<week>"]` selector for week 1..5."""
    if isinstance(week, bool) or week not in WEEKS:
        raise ValueError(f"Invalid week {week!r}; expected 1..5")
    return f'[data-week-card="{week}"]'


def sel_tab(name: str) -> str:
    """Return `[data-tab="<name>"]` selector for portal tab."""
    if name not in VALID_PORTAL_TABS:
        raise ValueError(
            f"Invalid portal tab {name!r}; expected one of {sorted(VALID_PORTAL_TABS)}"
        )
    return f'[data-tab="{name}"]'


def sel_launch(level: int, week: int) -> str:
    """Return `[data-launch-game="n<level>-w<week>"]` selector."""
    if isinstance(level, bool) or level not in LEVELS:
        raise ValueError(f"Invalid MBO level {level!r}; expected 1..4")
    if isinstance(week, bool) or week not in WEEKS:
        raise ValueError(f"Invalid week {week!r}; expected 1..5")
    return f'[data-launch-game="n{level}-w{week}"]'


# =============================================================================
# 2. AUTHORITATIVE DUTCH CURRICULUM FACTS & MATCHER
# =============================================================================

EXPECTED_CURRICULUM_FACTS: dict[str, Any] = {
    "pedagogy_pillars": [
        {"id": "herkennen", "label": "Herkennen", "pattern": r"\bherkennen\b"},
        {"id": "voorkomen", "label": "Voorkomen", "pattern": r"\bvoorkomen\b"},
        {"id": "handelen", "label": "Handelen / Melden", "pattern": r"\b(handelen|melden)\b"},
    ],
    "basisregels": [
        {
            "id": "br1_eerst_checken",
            "canonical": "Eerst checken, dan klikken.",
            "pattern": r"eerst\s+checken[,\s]+dan\s+klikken",
        },
        {
            "id": "br2_hang_op_bel_bank",
            "canonical": "Hang op, klik weg, bel je bank.",
            "pattern": r"hang\s+op[,\s]+klik\s+weg[,\s]+bel\s+je\s+bank",
        },
        {
            "id": "br3_niet_gebeld_geen_geld",
            "canonical": "Niet gebeld = geen geld.",
            "pattern": r"niet\s+gebeld\s*(=|is)\s*geen\s+geld",
        },
        {
            "id": "br4_te_mooi_om_waar",
            "canonical": "Te mooi om waar te zijn, is het meestal ook.",
            "pattern": r"te\s+mooi\s+om\s+waar\s+te\s+zijn",
        },
        {
            "id": "br5_deel_nooit",
            "canonical": "Deel nooit je bankgegevens, identiteitsbewijs, wachtwoorden of inlogcodes.",
            "pattern": r"deel\s+nooit[\s\S]{0,60}(bankgegevens|identiteitsbewijs|wachtwoord|inlogcode|pincode)",
        },
        {
            "id": "br6_twijfel_niet_doen",
            "canonical": "Twijfel je? Doe het niet.",
            "pattern": r"twijfel\s+je\??\s*doe\s+het\s+niet",
        },
    ],
    "red_flags": [
        {
            "id": "rf1_spoed",
            "label": "Kunstmatige spoed / tijdsdruk",
            "pattern": r"(spoed|urgent|tijdsdruk|direct\s+handelen|snel\s+reageren|verloopt)",
        },
        {
            "id": "rf2_geld_codes_id",
            "label": "Vraag om geld, codes, bankpas of ID",
            "pattern": r"(geld|inlogcode|pincode|bankpas|id-?kopie|identiteitsbewijs|wachtwoord)",
        },
        {
            "id": "rf3_link_qr_bijlage",
            "label": "Link, QR-code, bijlage of software installeren",
            "pattern": r"(qr-?code|bijlage|software\s+installeren|anydesk|teamviewer|link)",
        },
        {
            "id": "rf4_onverwachte_afzender",
            "label": "Onverwachte afzender / geen klant",
            "pattern": r"(onverwacht|geen\s+klant|onbekende\s+afzender)",
        },
        {
            "id": "rf5_subtiel_domein",
            "label": "Subtiel aangepast e-mailadres of domein",
            "pattern": r"(domein|afzenderadres|e-?mailadres|subtiel|verkeerd\s+gespeld|@)",
        },
        {
            "id": "rf6_nieuw_nummer",
            "label": "Nieuw telefoonnummer / verwijder oude nummer",
            "pattern": r"(nieuw\s+(telefoon)?nummer|oude\s+nummer)",
        },
        {
            "id": "rf7_prijs_beloning",
            "label": "Beloning te hoog of prijs te laag",
            "pattern": r"(te\s+mooi|prijs\s+te\s+laag|beloning\s+te\s+hoog|snel\s+geld|te\s+goedkoop)",
        },
        {
            "id": "rf8_geheimhouding",
            "label": "Geheimhouding ('vertel het niemand')",
            "pattern": r"(geheim|vertel\s+het\s+niemand|niemand\s+vertellen|stil\s+houden)",
        },
        {
            "id": "rf9_buiten_platform",
            "label": "Weglokken van officieel platform",
            "pattern": r"(buiten\s+(het\s+)?(offici[eë]le\s+)?platform|ander\s+platform|naar\s+whatsapp|naar\s+telegram|weg\s+van\s+(marktplaats|indeed))",
        },
    ],
    "ai_phishing_warning": {
        "required_patterns": [
            r"\b(ai|kunstmatige\s+intelligentie|generatieve)\b",
            r"(spelfout|taalfout|foutloo?s|foutloze|net\s+nederlands|zonder\s+spelfouten)",
        ],
        "forbidden_outdated_myths": [
            r"phishing\s+heeft\s+altijd\s+spelfouten",
            r"herken\s+phishing\s+altijd\s+aan\s+slecht\s+nederlands",
            r"zonder\s+spelfouten\s+is\s+(het\s+)?altijd\s+echt",
        ],
    },
    "incident_steps": [
        {"step": 1, "id": "step1_stop_112", "label": "Stop / bel 112 bij lopende scam", "pattern": r"(stop|112)"},
        {"step": 2, "id": "step2_bewijs", "label": "Bewijs bewaren", "pattern": r"(bewijs\s+bewaren|screenshot|schermafbeelding|bewijs)"},
        {"step": 3, "id": "step3_bank", "label": "Eigen bank bellen", "pattern": r"(eigen\s+bank|bel\s+je\s+bank|bank\s+bellen)"},
        {"step": 4, "id": "step4_accounts", "label": "Accounts beveiligen", "pattern": r"(account(s)?\s+beveiligen|wachtwoord(en)?\s+(wijzigen|veranderen)|2fa|sessies)"},
        {"step": 5, "id": "step5_fraudehelpdesk", "label": "Melden bij Fraudehelpdesk", "pattern": r"(fraudehelpdesk|088[\s-]*786\s*73\s*72)"},
        {"step": 6, "id": "step6_politie", "label": "Aangifte bij politie", "pattern": r"(aangifte|politie|0900[\s-]*8844)"},
        {"step": 7, "id": "step7_extra_meldingen", "label": "Extra meldingen (CMI/Helpwanted/Meldknop/Slachtofferhulp/AP)", "pattern": r"(extra\s+melding|cmi|helpwanted|meldknop|slachtofferhulp|0900[\s-]*0101|autoriteit\s+persoonsgegevens)"},
        {"step": 8, "id": "step8_praat_erover", "label": "Praat erover (geen schaamte)", "pattern": r"(praat\s+erover|schaam|vertrouwenspersoon|mentor|iemand\s+die\s+je\s+vertrouwt)"},
    ],
    "meldpunten_13": [
        {"id": "fraudehelpdesk", "name": "Fraudehelpdesk", "pattern": r"088[\s-]*786\s*73\s*72", "alt_pattern": r"fraudehelpdesk\.nl"},
        {"id": "politie", "name": "Politie (geen spoed / aangifte)", "pattern": r"0900[\s-]*8844", "alt_pattern": r"politie\.nl"},
        {"id": "alarm_112", "name": "112 (spoed / lopende oplichting)", "pattern": r"\b112\b"},
        {"id": "eigen_bank", "name": "Eigen bank", "pattern": r"(eigen\s+bank|bel\s+je\s+bank)"},
        {"id": "check_veiliginternetten", "name": "check.veiliginternetten.nl", "pattern": r"check\.veiliginternetten\.nl"},
        {"id": "checkdeverkoper", "name": "politie.nl/checkdeverkoper", "pattern": r"politie\.nl/checkdeverkoper"},
        {"id": "stopheling", "name": "stopheling.nl", "pattern": r"stopheling\.nl"},
        {"id": "checkjehack", "name": "checkjehack.nl", "pattern": r"checkjehack\.nl"},
        {"id": "cmi", "name": "CMI (Identiteitsfraude)", "pattern": r"088[\s-]*900\s*1000", "alt_pattern": r"(rvig\.nl/cmi|\bcmi\b)"},
        {"id": "helpwanted", "name": "Helpwanted.nl", "pattern": r"helpwanted\.nl"},
        {"id": "meldknop", "name": "Meldknop.nl", "pattern": r"meldknop\.nl"},
        {"id": "slachtofferhulp", "name": "Slachtofferhulp Nederland", "pattern": r"0900[\s-]*0101"},
        {"id": "veiliginternetten", "name": "veiliginternetten.nl", "pattern": r"veiliginternetten\.nl"},
    ],
    "supporting_dutch_tools": [
        {"id": "kopieid", "name": "KopieID-app", "pattern": r"\bkopieid\b"},
        {"id": "publicroam", "name": "Publicroam", "pattern": r"\bpublicroam\b"},
        {"id": "nomoreransom", "name": "No More Ransom", "pattern": r"(nomoreransom\.org|no\s+more\s+ransom)"},
        {"id": "ap_72h", "name": "Autoriteit Persoonsgegevens (72 uur)", "pattern": r"((autoriteit\s+persoonsgegevens|\bap\b)[\s\S]{0,140}72\s*u(ur)?|72\s*u(ur)?[\s\S]{0,140}(autoriteit\s+persoonsgegevens|\bap\b|datalek))"},
        {"id": "changeyourgame", "name": "ChangeYourGame (Politie/HALT)", "pattern": r"changeyourgame"},
    ],
    "forbidden_non_dutch_agencies": [
        r"\bbel\s+911\b",
        r"\baction\s+fraud\b",
        r"\bftc\.gov\b",
        r"\bic3\.gov\b",
    ],
    "verified_incidents": [
        {"id": "bol_brabantia", "name": "Bol.com & Brabantia", "name_pattern": r"(bol\.com|brabantia)", "fact_pattern": r"(750\.?000|750k|spookfactu|ceo|phishing)"},
        {"id": "crelan", "name": "Crelan Bank (België)", "name_pattern": r"\bcrelan\b", "fact_pattern": r"(70\s*(miljoen|mln|m)|ceo|belgi[eë])"},
        {"id": "belastingdienst", "name": "Belastingdienst phishing", "name_pattern": r"belastingdienst", "fact_pattern": r"(160\.?000|160k|melding|sms|phishing)"},
        {"id": "dnc", "name": "DNC (VS)", "name_pattern": r"(\bdnc\b|democratisch\s+comit[eé])", "fact_pattern": r"(phishing|hack|e-?mail|vs|amerika)"},
        {"id": "diginotar", "name": "DigiNotar (2011)", "name_pattern": r"diginotar", "fact_pattern": r"(2011|531|ssl|certifica|digid)"},
        {"id": "wannacry", "name": "WannaCry (2017)", "name_pattern": r"wannacry", "fact_pattern": r"(2017|eternalblue|smb|ms17-010|nhs|230\.?000|300\.?000)"},
        {"id": "notpetya_maersk", "name": "NotPetya / Maersk (2017)", "name_pattern": r"(notpetya|maersk)", "fact_pattern": r"(2017|rotterdam|256|m\.e\.doc|45\.?000|4\.?000)"},
        {"id": "pathe", "name": "Pathé Nederland (2018)", "name_pattern": r"path[eé]", "fact_pattern": r"(2018|19[.,]2|ceo-?fraude)"},
        {"id": "um_2019", "name": "Universiteit Maastricht (2019)", "name_pattern": r"universiteit\s+maastricht", "fact_pattern": r"(2019|197\.?000|267|clop|bitcoin|phishing)"},
        {"id": "hof_van_twente", "name": "Gemeente Hof van Twente (2020)", "name_pattern": r"hof\s+van\s+twente", "fact_pattern": r"welkom2020"},
        {"id": "ggd_2021", "name": "GGD CoronIT / HPZone (2021)", "name_pattern": r"\bggd\b", "fact_pattern": r"(2021|coronit|26\.?000|6[.,]5|hpzone|datalek)"},
        {"id": "bakker_logistiek_ah", "name": "Bakker Logistiek / Albert Heijn (2021)", "name_pattern": r"bakker\s+logistiek", "fact_pattern": r"(2021|kaas|albert\s+heijn|\bah\b|ransomware)"},
        {"id": "vdl_2021", "name": "VDL Groep (2021)", "name_pattern": r"\bvdl\b", "fact_pattern": r"(2021|105|werkmaatschappij|asml|philips)"},
        {"id": "mediamarkt_2021", "name": "MediaMarkt Benelux (2021)", "name_pattern": r"mediamarkt", "fact_pattern": r"(2021|hive|kassa|kabel|ransomware)"},
        {"id": "knvb_2023", "name": "KNVB (2023)", "name_pattern": r"\bknvb\b", "fact_pattern": r"(2023|lockbit|305\s*gb|cronos|dubbele\s+afpersing)"},
        {"id": "arup_2024", "name": "Arup Deepfake (2024)", "name_pattern": r"\barup\b", "fact_pattern": r"(2024|deepfake|25\s*(miljoen|mln|m)|200\s*miljoen|cfo)"},
        {"id": "politie_nl_2024", "name": "Politie Nederland M365 (2024)", "name_pattern": r"politie(\s+nederland|\s+nl)?", "fact_pattern": r"(63\.?000|m365|microsoft\s+365|global\s+address)"},
        {"id": "tue_2025", "name": "TU Eindhoven (2025)", "name_pattern": r"(tu\s*eindhoven|tu/e)", "fact_pattern": r"(2025|stekker|14\.?000|signal|shutdown|preventie)"},
        {"id": "clinical_diagnostics_2025", "name": "Clinical Diagnostics / Bevolkingsonderzoek (2025)", "name_pattern": r"(clinical\s+diagnostics|bevolkingsonderzoek)", "fact_pattern": r"(2025|nen\s*7510|igj|rijswijk|medisch)"},
        {"id": "canvas_ah_2026", "name": "Canvas LMS & Albert Heijn / Ahold Delhaize (2026)", "name_pattern": r"(shinyhunters|ahold\s+delhaize|(canvas[\s\S]{0,80}2026)|(albert\s+heijn[\s\S]{0,80}2026))", "fact_pattern": r"(2026|3[.,]65\s*tb|250\s*(miljoen|mln)|7\s+nl|universiteit|distributie)"},
    ],
    "min_verified_incidents_required": 16,
    "frameworks": {
        "mbo_raad": [r"mbo\s+raad", r"3\.1", r"\b4\.1\b", r"\b4\.2\b"],
        "digcomp": [r"digcomp\s*3\.0", r"cs4\.1", r"cs4\.2", r"cs4\.3"],
        "sbb": [r"\bsbb\b", r"\bk0022\b", r"\bk0023\b"],
        "burgerschap": [
            r"burgerschap",
            r"politiek-?juridisch",
            r"economisch",
            r"sociaal-?maatschappelijk",
            r"vitaal",
            r"\b2027\b",
        ],
    },
    "sextortion_safety": {
        "required_affirming": [
            r"(?:niet|nooit)\s+(jouw|je|hun)\s+(?:eigen\s+)?schuld",
            r"(geen\s+schaamte|schaam\s+je\s+niet|niet\s+te\s+schamen|zonder\s+schaamte)",
            r"(betaal\s+niet|nooit\s+betalen|niet\s+betalen)",
            r"helpwanted\.nl",
            r"meldknop\.nl",
            r"(0900[\s-]*8844|zeden)",
            r"0900[\s-]*0101",
        ],
        "forbidden_victim_blaming": [
            (
                r"(?<!\bniet )(?<!\bnooit )(?<!\bgeen )"
                r"(?<!\bniet je )(?<!\bnooit je )"
                r"(?<!\bniet jouw )(?<!\bnooit jouw )"
                r"(?<!\bniet hun )(?<!\bnooit hun )"
                r"(?<!\bniet zijn )(?<!\bnooit zijn )"
                r"(?<!\bniet haar )(?<!\bnooit haar )"
                r"eigen\s+schuld"
            ),
            r"had\s+je\s+maar\s+niet",
            r"(?<!\bniet )(?<!\bnooit )(?<!\bgeen )(?:je|jouw)\s+eigen\s+fout",
            r"(?<!\bniet )(?<!\bnooit )zelf\s+om\s+gevraagd",
            r"dom\s+dat\s+je",
            (
                r"(?<!\bniet de )(?<!\bnooit de )"
                r"(?<!\bgeen )(?<!\bniet )(?<!\bnooit )"
                r"schuld\s+van\s+het\s+slachtoffer"
            ),
            r"deel\s+(je|jouw)\s+eigen\s+(ervaring|verhaal|casus)\s+in\s+de\s+klas",
        ],
    },
}

WEEK_LEVEL_EXPECTATIONS: dict[int, dict[int, list[str]]] = {
    1: {
        1: [r"(pakket|sms|link|phishing|checken)"],
        2: [r"(qr|smishing|quishing|link|inbox|phishing)"],
        3: [r"(\bai\b|foutloo?s|spelfout|social\s+engineering)"],
        4: [r"(spf|dkim|dmarc|return-path|ceo-?fraude|path[eé]|bol\.com)"],
    },
    2: {
        1: [r"(wachtwoord|2fa|kopieid|bsn|school|uitlog)"],
        2: [r"(wachtwoord|2fa|kopieid|bsn|watermerk|code)"],
        3: [r"(sessie|doorstuur|checkjehack|wachtwoord|2fa)"],
        4: [r"(welkom2020|rdp|least\s+privilege|minimale\s+rechten|rbac|ggd|politie)"],
    },
    3: {
        1: [r"(hoi\s+mam|niet\s+gebeld|webshop|marktplaats|geldezel|anydesk|teamviewer)"],
        2: [r"(bankhelpdesk|anydesk|teamviewer|webshop|marktplaats|geldezel|stopheling|checkdeverkoper)"],
        3: [r"(seed\s+phrase|herstelzin|address\s+poisoning|deepfake|geldezel|crypto|nepvacature)"],
        4: [r"(address\s+poisoning|deepfake|arup|4-?ogen|recovery\s+scam|cfo)"],
    },
    4: {
        1: [r"(wifi|wi-fi|publicroam|update|usb|back-?up|kassa)"],
        2: [r"(wifi|wi-fi|publicroam|update|usb|back-?up|kassa|mediamarkt)"],
        3: [r"(byod|ransomware|no\s+more\s+ransom|nomoreransom|vpn|back-?up)"],
        4: [r"(segmentatie|isolatie|72\s*uur|autoriteit\s+persoonsgegevens|tu/e|tu\s*eindhoven|notpetya|wannacry)"],
    },
    5: {
        1: [r"(112|088[\s-]*786\s*73\s*72|0900[\s-]*8844|helpwanted\.nl|meldknop\.nl|0900[\s-]*0101|niet\s+(jouw|je)\s+schuld)"],
        2: [r"(112|088[\s-]*786\s*73\s*72|0900[\s-]*8844|helpwanted\.nl|meldknop\.nl|0900[\s-]*0101|cmi)"],
        3: [r"(avg|spookfactu|iban|helpwanted\.nl|088[\s-]*786\s*73\s*72|0900[\s-]*8844)"],
        4: [r"(72\s*uur|autoriteit\s+persoonsgegevens|\bap\b|meldcultuur|collega|spookfactu|iban)"],
    },
}


def match_curriculum_items(
    text: str,
    items: Sequence[dict[str, Any]],
    *,
    require_fact: bool = False,
) -> tuple[list[str], list[str]]:
    """Match regex-defined curriculum items against rendered Dutch text.

    Supports both standard items (`pattern` + optional `alt_pattern`) and
    incident items (`name_pattern` + `fact_pattern`). Returns `(matched_ids, missing_ids)`.
    """
    normalized = re.sub(r"\s+", " ", text or "")
    matched: list[str] = []
    missing: list[str] = []
    for item in items:
        item_id = str(item.get("id") or item.get("name") or item.get("label") or "<unknown>")
        is_match = False
        if "name_pattern" in item:
            name_ok = bool(re.search(item["name_pattern"], normalized, re.IGNORECASE))
            if require_fact and "fact_pattern" in item:
                fact_ok = bool(re.search(item["fact_pattern"], normalized, re.IGNORECASE))
                is_match = name_ok and fact_ok
            else:
                is_match = name_ok
        else:
            primary = item.get("pattern", "")
            alt = item.get("alt_pattern", "")
            if primary and re.search(primary, normalized, re.IGNORECASE):
                is_match = True
            elif alt and re.search(alt, normalized, re.IGNORECASE):
                is_match = True
        if is_match:
            matched.append(item_id)
        else:
            missing.append(item_id)
    return matched, missing


_VICTIM_BLAMING_BASE_PATTERNS: tuple[str, ...] = (
    r"eigen\s+schuld",
    r"had\s+je\s+maar\s+niet",
    r"(?:je|jouw)\s+eigen\s+fout",
    r"zelf\s+om\s+gevraagd",
    r"dom\s+dat\s+je",
    r"schuld\s+van\s+het\s+slachtoffer",
    r"deel\s+(?:je|jouw)\s+eigen\s+(?:ervaring|verhaal|casus)\s+in\s+de\s+klas",
)
_DUTCH_NEGATION_RE = re.compile(r"\b(?:niet|nooit|geen)\b", re.IGNORECASE)
_CLAUSE_BOUNDARY_RE = re.compile(r"[.!?;:,\n]")


def find_victim_blaming_phrases(text: str) -> list[str]:
    """Return un-negated Dutch victim-blaming phrases found in `text`.

    Each match is inspected against up to ~40 characters preceding it within the
    same clause/sentence (stopping at `.`, `!`, `?`, `;`, `:`, `,`, or newline)
    for Dutch negation words (`niet`, `nooit`, `geen`), so trauma-informed
    affirming prose like "Het is niet jouw eigen schuld" or "Het is nooit de
    schuld van het slachtoffer" is never false-flagged while genuine blaming
    phrases are rejected.
    """
    normalized = re.sub(r"[ \t\r\f\v]+", " ", text or "")
    hits: list[str] = []
    for pat in _VICTIM_BLAMING_BASE_PATTERNS:
        for m in re.finditer(pat, normalized, re.IGNORECASE):
            window_start = max(0, m.start() - 40)
            prefix = normalized[window_start : m.start()]
            # Restrict negation check to the current clause after the last boundary
            parts = _CLAUSE_BOUNDARY_RE.split(prefix)
            clause_prefix = parts[-1] if parts else prefix
            if _DUTCH_NEGATION_RE.search(clause_prefix):
                continue
            hits.append(m.group(0))
    return hits


# =============================================================================
# 3. EPHEMERAL LOCAL STATIC HTTP SERVER
# =============================================================================


class _QuietThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 64

    def handle_error(self, request: Any, client_address: Any) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError)):
            return
        super().handle_error(request, client_address)


class _StaticHandler(SimpleHTTPRequestHandler):
    """Quiet static file handler with explicit UTF-8 MIME headers and no-store caching."""

    _CUSTOM_MIME: dict[str, str] = {
        ".html": "text/html; charset=utf-8",
        ".htm": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "text/javascript; charset=utf-8",
        ".mjs": "text/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml; charset=utf-8",
        ".xml": "application/xml; charset=utf-8",
        ".txt": "text/plain; charset=utf-8",
        ".md": "text/markdown; charset=utf-8",
        ".imscc": "application/vnd.ims.imsccv1p1",
    }

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def guess_type(self, path: str) -> str:
        ext = os.path.splitext(path)[1].lower()
        if ext in self._CUSTOM_MIME:
            return self._CUSTOM_MIME[ext]
        guessed = super().guess_type(path)
        if guessed.startswith("text/") and "charset=" not in guessed.lower():
            return f"{guessed}; charset=utf-8"
        return guessed

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()

    def copyfile(self, source: Any, outputfile: Any) -> None:
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionResetError):
            return


class StaticSiteServer:
    """Ephemeral `127.0.0.1:0` static HTTP server for opaque-box E2E tests."""

    def __init__(self, root: Path | str | None = None) -> None:
        self.root: Path = Path(root).resolve() if root is not None else get_project_root()
        self._server: _QuietThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._port: int | None = None

    def start(self) -> "StaticSiteServer":
        if self._server is not None:
            return self
        handler_factory = functools.partial(_StaticHandler, directory=str(self.root))
        self._server = _QuietThreadingHTTPServer(("127.0.0.1", 0), handler_factory)
        self._port = int(self._server.server_address[1])
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
            name=f"e2e-static-{self._port}",
        )
        self._thread.start()
        return self

    def stop(self) -> None:
        server = self._server
        thread = self._thread
        self._server = None
        self._thread = None
        if server is not None:
            try:
                server.shutdown()
            finally:
                server.server_close()
        if thread is not None and thread.is_alive():
            thread.join(timeout=3.0)

    def __enter__(self) -> "StaticSiteServer":
        return self.start()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.stop()

    @property
    def port(self) -> int:
        if self._port is None:
            raise RuntimeError("StaticSiteServer has not been started")
        return self._port

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def url(
        self,
        rel_path: str = "",
        query: dict[str, Any] | str | None = None,
    ) -> str:
        cleaned_path = rel_path.lstrip("/")
        full = f"{self.base_url}/{cleaned_path}" if cleaned_path else f"{self.base_url}/"
        if query is None:
            return full
        if isinstance(query, str):
            q = query.lstrip("?")
            return f"{full}?{q}" if q else full
        encoded = urllib.parse.urlencode(query, doseq=True)
        return f"{full}?{encoded}" if encoded else full


# =============================================================================
# 4. PLAYWRIGHT BROWSER HARNESS & DUAL-LAYER OFFLINE GUARD
# =============================================================================

ALLOWED_OFFLINE_SCHEMES: frozenset[str] = frozenset({"data", "blob", "about"})
ALLOWED_OFFLINE_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})

STORAGE_SECURITY_ERROR_GETTER_JS: str = """
(() => {
  const throwSec = () => {
    throw new DOMException("Blocked in sandboxed iframe", "SecurityError");
  };
  Object.defineProperty(window, "localStorage", {
    configurable: true,
    enumerable: true,
    get: throwSec,
  });
})();
""".strip()

STORAGE_SECURITY_ERROR_METHODS_JS: str = """
(() => {
  const throwSec = () => {
    throw new DOMException("Blocked in sandboxed iframe", "SecurityError");
  };
  const fakeStorage = Object.freeze({
    getItem: throwSec,
    setItem: throwSec,
    removeItem: throwSec,
    clear: throwSec,
    key: throwSec,
    get length() { return throwSec(); },
  });
  Object.defineProperty(window, "localStorage", {
    configurable: true,
    enumerable: true,
    get: () => fakeStorage,
  });
})();
""".strip()


def is_allowed_offline_url(url: str, *, allow_file_scheme: bool = False) -> bool:
    """Return True iff `url` is strictly local/inline (zero external network)."""
    if not isinstance(url, str) or not url.strip():
        return False
    parsed = urllib.parse.urlsplit(url.strip())
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    if scheme in ALLOWED_OFFLINE_SCHEMES:
        return True
    if allow_file_scheme and scheme == "file":
        return True
    if scheme in {"http", "https", "ws", "wss"} and host in ALLOWED_OFFLINE_HOSTS:
        return True
    return False


class E2EBrowserSession:
    """Managed headless Chromium lifecycle with guaranteed cleanup and zero zombie processes."""

    def __init__(self, *, headless: bool = True) -> None:
        self.headless = headless
        self._playwright: Any = None
        self._browser: Any = None
        self._contexts: list[Any] = []

    def start(self) -> "E2EBrowserSession":
        if self._browser is not None:
            return self
        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()
        try:
            self._browser = self._playwright.chromium.launch(
                headless=self.headless,
                args=["--disable-dev-shm-usage"],
            )
        except Exception:
            self._playwright.stop()
            self._playwright = None
            raise
        return self

    def stop(self) -> None:
        for ctx in list(self._contexts):
            try:
                ctx.close()
            except Exception:
                pass
        self._contexts.clear()
        if self._browser is not None:
            try:
                self._browser.close()
            except Exception:
                pass
            self._browser = None
        if self._playwright is not None:
            try:
                self._playwright.stop()
            except Exception:
                pass
            self._playwright = None

    def __enter__(self) -> "E2EBrowserSession":
        return self.start()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.stop()

    @property
    def browser(self) -> Any:
        if self._browser is None:
            raise RuntimeError("E2EBrowserSession has not been started")
        return self._browser

    def new_context(
        self,
        *,
        viewport: dict[str, int] | None = VIEWPORT_DESKTOP,
        has_touch: bool = False,
        is_mobile: bool = False,
        reduced_motion: bool = False,
        locale: str = "nl-NL",
    ) -> Any:
        kwargs: dict[str, Any] = {
            "has_touch": has_touch,
            "is_mobile": is_mobile,
            "reduced_motion": "reduce" if reduced_motion else "no-preference",
            "locale": locale,
        }
        if viewport is not None:
            kwargs["viewport"] = dict(viewport)
        ctx = self.browser.new_context(**kwargs)
        self._contexts.append(ctx)
        return ctx

    def _forget_context(self, ctx: Any) -> None:
        try:
            self._contexts.remove(ctx)
        except ValueError:
            pass


@dataclass
class PageSession:
    """Tracked Playwright page recording runtime errors and blocked external requests."""

    page: Any
    context: Any
    console_errors: list[str] = field(default_factory=list)
    page_errors: list[str] = field(default_factory=list)
    blocked_external_urls: list[str] = field(default_factory=list)
    block_external: bool = True
    _owns_context: bool = False
    _owner_session: E2EBrowserSession | None = None
    _unroute_cb: Callable[[], None] | None = None
    _closed: bool = False

    def assert_no_runtime_errors(self) -> None:
        """Fail loudly on any blocked external URL, uncaught pageerror, or console.error."""
        if self.block_external and self.blocked_external_urls:
            urls = "\n  - ".join(self.blocked_external_urls)
            raise AssertionError(
                f"Blocked {len(self.blocked_external_urls)} external network request(s):\n  - {urls}"
            )
        if self.page_errors:
            errs = "\n  - ".join(self.page_errors)
            raise AssertionError(
                f"Uncaught page error(s) ({len(self.page_errors)}):\n  - {errs}"
            )
        if self.console_errors:
            errs = "\n  - ".join(self.console_errors)
            raise AssertionError(
                f"Console error(s) ({len(self.console_errors)}):\n  - {errs}"
            )

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._unroute_cb is not None:
            try:
                self._unroute_cb()
            except Exception:
                pass
            self._unroute_cb = None
        if self._owns_context:
            if self._owner_session is not None:
                self._owner_session._forget_context(self.context)
            try:
                self.context.close()
            except Exception:
                pass
        else:
            try:
                self.page.close()
            except Exception:
                pass

    def __enter__(self) -> "PageSession":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


_LOOPBACK_TRANSPORT_ABORT_TOKENS: tuple[str, ...] = (
    "net::ERR_ABORTED",
    "net::ERR_CONNECTION_RESET",
)
_OPEN_PAGE_MAX_LOOPBACK_RETRIES: int = 2


def _is_loopback_http_url(url: str) -> bool:
    """Return True iff `url` is an `http://` URL targeting a local loopback host."""
    if not isinstance(url, str) or not url.strip():
        return False
    parsed = urllib.parse.urlsplit(url.strip())
    return (
        parsed.scheme.lower() == "http"
        and (parsed.hostname or "").lower() in ALLOWED_OFFLINE_HOSTS
    )


def _is_loopback_transport_abort(msg: str) -> bool:
    """Return True iff `msg` indicates a transient loopback transport abort."""
    return any(token in msg for token in _LOOPBACK_TRANSPORT_ABORT_TOKENS)


def open_page(
    context_or_session: Any,
    url: str,
    *,
    block_external: bool = True,
    stub_storage_error: bool | str = False,
    reduced_motion: bool = False,
    has_touch: bool = False,
    viewport: dict[str, int] | None = VIEWPORT_DESKTOP,
    wait_until: str = "load",
    timeout: int = 15000,
    allow_file_scheme: bool = False,
    allow_error_status: bool = False,
) -> PageSession:
    """Open `url` in a monitored `PageSession` with dual-layer offline & storage guards.

    `context_or_session` may be either an `E2EBrowserSession` (creates a fresh
    owned `BrowserContext`) or an existing Playwright `BrowserContext` (reuses
    storage/cookies across pages while cleanly unrouting HTTP guards on close).
    """
    owns_context = isinstance(context_or_session, E2EBrowserSession)
    owner_session: E2EBrowserSession | None = context_or_session if owns_context else None

    if owns_context:
        ctx = context_or_session.new_context(
            viewport=viewport,
            has_touch=has_touch,
            reduced_motion=reduced_motion,
        )
    else:
        ctx = context_or_session

    console_errors: list[str] = []
    page_errors: list[str] = []
    blocked_external_urls: list[str] = []
    unroute_cb: Callable[[], None] | None = None
    page: Any = None

    try:
        page = ctx.new_page()
        if not owns_context:
            if viewport is not None:
                page.set_viewport_size(dict(viewport))
            page.emulate_media(
                reduced_motion="reduce" if reduced_motion else "no-preference"
            )

        if block_external:
            def _http_guard(route: Any) -> None:
                if not owns_context:
                    try:
                        req_page = route.request.frame.page
                    except Exception:
                        req_page = None
                    if req_page is not None and req_page != page:
                        route.fallback()
                        return
                req_url = route.request.url
                if is_allowed_offline_url(req_url, allow_file_scheme=allow_file_scheme):
                    route.fallback()
                else:
                    blocked_external_urls.append(req_url)
                    route.abort("blockedbyclient")

            def _ws_guard(ws_route: Any) -> None:
                ws_url = ws_route.url
                if is_allowed_offline_url(ws_url, allow_file_scheme=allow_file_scheme):
                    ws_route.connect_to_server()
                else:
                    blocked_external_urls.append(ws_url)
                    ws_route.close(code=1008, reason="Blocked external WebSocket")

            ctx.route("**/*", _http_guard)
            unroute_cb = lambda: ctx.unroute("**/*", _http_guard)  # noqa: E731
            if owns_context:
                ctx.route_web_socket("**/*", _ws_guard)
            else:
                page.route_web_socket("**/*", _ws_guard)

        if stub_storage_error:
            if stub_storage_error is True or stub_storage_error == "getter":
                page.add_init_script(STORAGE_SECURITY_ERROR_GETTER_JS)
            elif stub_storage_error == "methods":
                page.add_init_script(STORAGE_SECURITY_ERROR_METHODS_JS)
            else:
                raise ValueError(
                    f"Unsupported stub_storage_error={stub_storage_error!r}; "
                    "expected False, True, 'getter', or 'methods'"
                )

        def _on_console(msg: Any) -> None:
            if getattr(msg, "type", "") == "error":
                console_errors.append(msg.text)

        def _on_pageerror(err: Any) -> None:
            page_errors.append(str(err))

        page.on("console", _on_console)
        page.on("pageerror", _on_pageerror)

        session = PageSession(
            page=page,
            context=ctx,
            console_errors=console_errors,
            page_errors=page_errors,
            blocked_external_urls=blocked_external_urls,
            block_external=block_external,
            _owns_context=owns_context,
            _owner_session=owner_session,
            _unroute_cb=unroute_cb,
        )
    except Exception:
        if unroute_cb is not None:
            try:
                unroute_cb()
            except Exception:
                pass
        if owns_context:
            if owner_session is not None:
                owner_session._forget_context(ctx)
            try:
                ctx.close()
            except Exception:
                pass
        elif page is not None:
            try:
                page.close()
            except Exception:
                pass
        raise

    can_retry_loopback = _is_loopback_http_url(url)
    max_attempts = 1 + _OPEN_PAGE_MAX_LOOPBACK_RETRIES if can_retry_loopback else 1
    loopback_subresource_aborts: list[str] = []

    def _on_requestfailed(req: Any) -> None:
        req_url = getattr(req, "url", "") or ""
        failure = getattr(req, "failure", "") or ""
        if _is_loopback_http_url(req_url) and _is_loopback_transport_abort(str(failure)):
            loopback_subresource_aborts.append(f"{req_url} ({failure})")

    _playwright_error: Any = ()
    if can_retry_loopback:
        from playwright.sync_api import Error as _PlaywrightError

        _playwright_error = _PlaywrightError
        page.on("requestfailed", _on_requestfailed)

    try:
        try:
            for attempt in range(1, max_attempts + 1):
                loopback_subresource_aborts.clear()
                try:
                    response = page.goto(url, wait_until=wait_until, timeout=timeout)
                except _playwright_error as exc:
                    if (
                        can_retry_loopback
                        and attempt < max_attempts
                        and not blocked_external_urls
                        and _is_loopback_transport_abort(str(exc))
                    ):
                        time.sleep(0.15 * attempt)
                        if blocked_external_urls:
                            raise
                        console_errors.clear()
                        page_errors.clear()
                        loopback_subresource_aborts.clear()
                        continue
                    raise

                if (
                    url.lower().startswith(("http://", "https://"))
                    and not allow_error_status
                    and (response is None or response.status >= 400)
                ):
                    status = response.status if response is not None else "no-response"
                    raise AssertionError(f"Failed to load {url}: HTTP {status}")

                if (
                    can_retry_loopback
                    and attempt < max_attempts
                    and response is not None
                    and response.status < 400
                    and loopback_subresource_aborts
                    and not blocked_external_urls
                ):
                    time.sleep(0.15 * attempt)
                    if blocked_external_urls:
                        break
                    try:
                        page.goto(
                            "about:blank",
                            wait_until="domcontentloaded",
                            timeout=min(timeout, 5000),
                        )
                    except Exception:
                        pass
                    if blocked_external_urls:
                        break
                    console_errors.clear()
                    page_errors.clear()
                    loopback_subresource_aborts.clear()
                    continue
                break
        finally:
            if can_retry_loopback:
                try:
                    page.remove_listener("requestfailed", _on_requestfailed)
                except Exception:
                    pass
    except Exception:
        session.close()
        raise

    return session


# =============================================================================
# 5. DOM, VISUAL, ACCESSIBILITY & ZERO-CDN HELPERS
# =============================================================================


def assert_html_document_contract(page: Any) -> dict[str, Any]:
    """Verify required Dutch semantic HTML5 document structure on `page`."""
    info = page.evaluate(
        """() => {
            const lang = (document.documentElement.getAttribute('lang') || '').trim();
            const charsetMeta = document.querySelector('meta[charset]');
            const viewportMeta = document.querySelector('meta[name="viewport" i]');
            const descMeta = document.querySelector('meta[name="description" i]');
            const h1s = Array.from(document.querySelectorAll('h1'));
            const headers = document.querySelectorAll('header');
            const mains = document.querySelectorAll('main');
            return {
                lang,
                hasCharsetMeta: Boolean(charsetMeta),
                characterSet: (document.characterSet || '').toUpperCase(),
                viewportContent: viewportMeta ? (viewportMeta.getAttribute('content') || '').trim() : '',
                title: (document.title || '').trim(),
                description: descMeta ? (descMeta.getAttribute('content') || '').trim() : '',
                h1Count: h1s.length,
                h1Texts: h1s.map(el => (el.textContent || '').trim()),
                headerCount: headers.length,
                mainCount: mains.length,
            };
        }"""
    )
    errors: list[str] = []
    if info["lang"].lower() != "nl":
        errors.append(f'html[lang] must be "nl", got {info["lang"]!r}')
    if not info["hasCharsetMeta"] or info["characterSet"] != "UTF-8":
        errors.append(
            f'Expected <meta charset="UTF-8"> and UTF-8 charset, got hasMeta={info["hasCharsetMeta"]}, charset={info["characterSet"]!r}'
        )
    if "width=device-width" not in info["viewportContent"].lower():
        errors.append(
            f'Expected <meta name="viewport"> containing "width=device-width", got {info["viewportContent"]!r}'
        )
    if not info["title"]:
        errors.append("Document <title> is empty")
    if not info["description"]:
        errors.append('Missing or empty <meta name="description">')
    if info["h1Count"] != 1 or not info["h1Texts"][0]:
        errors.append(
            f'Expected exactly 1 non-empty <h1>, got count={info["h1Count"]}, texts={info["h1Texts"]!r}'
        )
    if info["headerCount"] < 1:
        errors.append("Expected at least 1 <header> landmark")
    if info["mainCount"] != 1:
        errors.append(f'Expected exactly 1 <main> landmark, got {info["mainCount"]}')
    if errors:
        raise AssertionError("HTML document contract failed:\n  - " + "\n  - ".join(errors))
    return info


def assert_no_horizontal_overflow(page: Any, tolerance_px: int = 2) -> None:
    """Assert page has zero horizontal overflow beyond `tolerance_px`."""
    data = page.evaluate(
        """(tol) => {
            const innerWidth = window.innerWidth;
            const docScrollWidth = document.documentElement.scrollWidth;
            const bodyScrollWidth = document.body ? document.body.scrollWidth : 0;
            const offenders = [];
            if (docScrollWidth > innerWidth + tol || bodyScrollWidth > innerWidth + tol) {
                for (const el of document.querySelectorAll('*')) {
                    const style = getComputedStyle(el);
                    if (style.display === 'none' || style.visibility === 'hidden') continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) continue;
                    if (rect.right > innerWidth + tol) {
                        offenders.push({
                            tag: el.tagName.toLowerCase(),
                            id: el.id || '',
                            cls: typeof el.className === 'string' ? el.className.slice(0, 40) : '',
                            right: Math.round(rect.right),
                            width: Math.round(rect.width),
                            text: (el.innerText || '').trim().slice(0, 40),
                        });
                    }
                }
                offenders.sort((a, b) => b.right - a.right);
            }
            return {
                innerWidth,
                docScrollWidth,
                bodyScrollWidth,
                offenders: offenders.slice(0, 5),
            };
        }""",
        tolerance_px,
    )
    if (
        data["docScrollWidth"] > data["innerWidth"] + tolerance_px
        or data["bodyScrollWidth"] > data["innerWidth"] + tolerance_px
    ):
        details = "; ".join(
            f"<{o['tag']}#{o['id']}.{o['cls']}> right={o['right']}px (w={o['width']}px) {o['text']!r}"
            for o in data["offenders"]
        )
        raise AssertionError(
            f"Horizontal overflow detected: innerWidth={data['innerWidth']}px, "
            f"docScrollWidth={data['docScrollWidth']}px, bodyScrollWidth={data['bodyScrollWidth']}px "
            f"(tolerance={tolerance_px}px). Top offenders: {details or 'none'}"
        )


def assert_min_touch_targets(
    page: Any,
    selector: str = "button, a[href], input, select, [role='button']",
    min_px: int = 44,
    *,
    ignore_inline_prose_links: bool = True,
    subpixel_tolerance: float = 0.5,
) -> None:
    """Verify visible interactive controls meet minimum touch target size (`>= min_px`)."""
    offenders = page.evaluate(
        """({ selector, minPx, ignoreInline, tol }) => {
            const results = [];
            const elements = Array.from(document.querySelectorAll(selector));
            for (const el of elements) {
                if (el.tagName === 'INPUT' && (el.type || '').toLowerCase() === 'hidden') continue;
                const style = getComputedStyle(el);
                if (
                    style.display === 'none' ||
                    style.visibility !== 'visible' ||
                    parseFloat(style.opacity || '1') === 0
                ) continue;
                const rect = el.getBoundingClientRect();
                if (rect.width === 0 || rect.height === 0) continue;
                // Skip visually hidden sr-only controls (1x1 clipped, clip-path: inset(50%), or legacy clip)
                if (rect.width <= 1 && rect.height <= 1 && style.overflow === 'hidden') continue;
                const clipPath = (style.clipPath || '').replace(/\\s+/g, '').toLowerCase();
                const clipVal = (style.clip || '').replace(/\\s+/g, '').toLowerCase();
                if (
                    clipPath === 'inset(50%)' ||
                    clipPath === 'inset(100%)' ||
                    clipVal === 'rect(0px,0px,0px,0px)' ||
                    clipVal === 'rect(1px,1px,1px,1px)'
                ) continue;
                if (rect.right <= 0 || rect.bottom <= 0) continue;

                // Inline prose hyperlinks inside paragraphs/lists/tables without control roles
                if (ignoreInline && el.tagName === 'A') {
                    const isControlAttr =
                        el.hasAttribute('role') ||
                        el.hasAttribute('data-launch-game') ||
                        el.hasAttribute('data-tab') ||
                        el.hasAttribute('data-level-select') ||
                        el.hasAttribute('data-btn-print-cert') ||
                        el.hasAttribute('data-btn-download-cert');
                    if (
                        style.display === 'inline' &&
                        !isControlAttr &&
                        el.closest('p, li, td, dd, figcaption')
                    ) {
                        continue;
                    }
                }

                let effW = rect.width;
                let effH = rect.height;
                if (
                    el.tagName === 'INPUT' &&
                    ['checkbox', 'radio'].includes((el.type || '').toLowerCase())
                ) {
                    let lbl = el.closest('label');
                    if (!lbl && el.id) {
                        lbl = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
                    }
                    if (lbl) {
                        const lrect = lbl.getBoundingClientRect();
                        effW = Math.max(effW, lrect.width);
                        effH = Math.max(effH, lrect.height);
                    }
                }

                if (effW < minPx - tol || effH < minPx - tol) {
                    results.push({
                        tag: el.tagName.toLowerCase(),
                        id: el.id || '',
                        cls: typeof el.className === 'string' ? el.className.slice(0, 40) : '',
                        text: (el.innerText || el.getAttribute('aria-label') || el.value || '').trim().slice(0, 40),
                        width: Math.round(effW * 10) / 10,
                        height: Math.round(effH * 10) / 10,
                    });
                }
            }
            return results;
        }""",
        {
            "selector": selector,
            "minPx": min_px,
            "ignoreInline": ignore_inline_prose_links,
            "tol": subpixel_tolerance,
        },
    )
    if offenders:
        summary = "\n  - ".join(
            f"<{o['tag']}#{o['id']}.{o['cls']}> {o['width']}x{o['height']}px ({o['text']!r})"
            for o in offenders[:12]
        )
        raise AssertionError(
            f"{len(offenders)} interactive control(s) smaller than {min_px}x{min_px}px:\n  - {summary}"
        )


_KNOWN_CDN_HOSTS: tuple[str, ...] = (
    "cdn.tailwindcss.com",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "unpkg.com",
    "cdn.jsdelivr.net",
    "cdnjs.cloudflare.com",
    "esm.sh",
    "ajax.googleapis.com",
    "code.jquery.com",
    "stackpath.bootstrapcdn.com",
)
_EXTERNAL_URL_PREFIX_RE = re.compile(r"^(?:https?:|//)", re.IGNORECASE)
_CSS_COMMENT_STRIP_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_CSS_IMPORT_RE = re.compile(
    r"""@import(?:\s+|(?=['"]))(?:url\s*\(\s*)?(?:"([^"]*)"|'([^']*)'|([^\s'");]+))""",
    re.IGNORECASE,
)
_CSS_URL_RE = re.compile(
    r"""url\s*\(\s*(?:"([^"]*)"|'([^']*)'|([^\s'")]+))\s*\)""",
    re.IGNORECASE,
)


def _first_attr_map(attrs: list[tuple[str, str | None]]) -> dict[str, str | None]:
    """HTML5 duplicate-attribute rule (13.2.5.33): first occurrence wins."""
    amap: dict[str, str | None] = {}
    for k, v in attrs:
        kl = k.lower()
        if kl not in amap:
            amap[kl] = v
    return amap


def _is_inline_or_fragment_url(raw_url: str) -> bool:
    lower = (raw_url or "").strip().lower()
    return not lower or lower.startswith(("data:", "blob:", "#", "about:"))


def _is_external_asset_url(raw_url: str) -> bool:
    val = (raw_url or "").strip()
    if not val:
        return False
    lower = val.lower()
    if lower.startswith(("data:", "blob:", "#", "about:")):
        return False
    if _EXTERNAL_URL_PREFIX_RE.match(val):
        return True
    return any(host in lower for host in _KNOWN_CDN_HOSTS)


def _iter_srcset_urls(srcset_val: str) -> list[str]:
    """Extract candidate URLs from an HTML `srcset` without splitting commas inside `data:` URIs."""
    urls: list[str] = []
    s = srcset_val or ""
    n = len(s)
    i = 0
    while i < n:
        while i < n and (s[i].isspace() or s[i] == ","):
            i += 1
        if i >= n:
            break
        start = i
        while i < n and not s[i].isspace():
            i += 1
        token = s[start:i]
        had_trailing_comma = token.endswith(",")
        if had_trailing_comma:
            token = token.rstrip(",")
        if token:
            if token.lower().startswith("data:"):
                urls.append(token)
            elif "," in token:
                for sub in token.split(","):
                    sub_s = sub.strip()
                    if sub_s:
                        urls.append(sub_s)
            else:
                urls.append(token)
        if not had_trailing_comma:
            # Skip optional descriptor up to next comma outside parens
            paren_depth = 0
            while i < n:
                ch = s[i]
                if ch == "(":
                    paren_depth += 1
                elif ch == ")" and paren_depth > 0:
                    paren_depth -= 1
                elif ch == "," and paren_depth == 0:
                    i += 1
                    break
                i += 1
    return urls


def _scan_css_for_external_refs(
    css_text: str,
    location: str,
    *,
    allow_relative_local: bool,
) -> list[str]:
    findings: list[str] = []
    cleaned = _CSS_COMMENT_STRIP_RE.sub("", css_text or "")
    for m in _CSS_IMPORT_RE.finditer(cleaned):
        target = (m.group(1) or m.group(2) or m.group(3) or "").strip()
        if _is_external_asset_url(target) or (
            not allow_relative_local and not _is_inline_or_fragment_url(target)
        ):
            findings.append(f"{location}: CSS @import {target!r}")
    for m in _CSS_URL_RE.finditer(cleaned):
        target = (m.group(1) or m.group(2) or m.group(3) or "").strip()
        if _is_external_asset_url(target) or (
            not allow_relative_local and not _is_inline_or_fragment_url(target)
        ):
            findings.append(f"{location}: CSS url({target!r})")
    return findings


class _ExternalAssetHTMLParser(HTMLParser):
    """HTMLParser scanning ONLY browser asset-loading sinks and CSS blocks."""

    _MEDIA_ATTRS: dict[str, tuple[str, ...]] = {
        "img": ("src", "srcset"),
        "source": ("src", "srcset"),
        "audio": ("src",),
        "video": ("src", "poster"),
        "track": ("src",),
        "iframe": ("src",),
        "embed": ("src",),
        "object": ("data",),
        "image": ("href", "xlink:href"),
        "use": ("href", "xlink:href"),
    }

    _LOCAL_LINK_RELS: frozenset[str] = frozenset(
        {"stylesheet", "preload", "modulepreload", "manifest"}
    )

    def __init__(self, source_name: str, *, allow_relative_local: bool) -> None:
        super().__init__(convert_charrefs=True)
        self.source_name = source_name
        self.allow_relative_local = allow_relative_local
        self.findings: list[str] = []
        self._in_style = False
        self._style_chunks: list[str] = []

    def _check_media_url(self, tag: str, attr_name: str, val: str) -> None:
        if _is_external_asset_url(val) or (
            not self.allow_relative_local and not _is_inline_or_fragment_url(val)
        ):
            self.findings.append(f"{self.source_name} <{tag} {attr_name}={val!r}>")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        first_map = _first_attr_map(attrs)

        if t == "style":
            self._in_style = True
            self._style_chunks = []

        # Scan ALL inline `style` attributes (never let duplicate attributes overwrite the first)
        for k, v in attrs:
            if k.lower() == "style" and v and v.strip():
                self.findings.extend(
                    _scan_css_for_external_refs(
                        v.strip(),
                        f"{self.source_name} <{t} style=...>",
                        allow_relative_local=self.allow_relative_local,
                    )
                )

        if t == "base":
            for k, v in attrs:
                if k.lower() == "href":
                    href = (v or "").strip()
                    if href and (
                        _is_external_asset_url(href)
                        or (not self.allow_relative_local and not _is_inline_or_fragment_url(href))
                    ):
                        self.findings.append(f"{self.source_name} <base href={href!r}>")
            return

        if t == "script":
            for k, v in attrs:
                if k.lower() == "src":
                    src = (v or "").strip()
                    if src and (
                        _is_external_asset_url(src)
                        or (not self.allow_relative_local and not _is_inline_or_fragment_url(src))
                    ):
                        self.findings.append(f"{self.source_name} <script src={src!r}>")
            return

        if t == "link":
            rels: set[str] = set()
            for k, v in attrs:
                if k.lower() == "rel" and v:
                    rels.update(v.lower().split())
            first_rel = (first_map.get("rel") or "").strip()
            for k, v in attrs:
                if k.lower() == "href":
                    href = (v or "").strip()
                    if not href:
                        continue
                    if _is_external_asset_url(href):
                        self.findings.append(f"{self.source_name} <link href={href!r}>")
                    elif (
                        not self.allow_relative_local
                        and not _is_inline_or_fragment_url(href)
                        and (not rels or bool(rels & self._LOCAL_LINK_RELS))
                    ):
                        self.findings.append(
                            f"{self.source_name} <link rel={first_rel!r} href={href!r}>"
                        )
            return

        if t in self._MEDIA_ATTRS:
            target_attrs = self._MEDIA_ATTRS[t]
            for k, v in attrs:
                aname = k.lower()
                if aname not in target_attrs:
                    continue
                val = (v or "").strip()
                if not val:
                    continue
                if aname == "srcset":
                    for cand_url in _iter_srcset_urls(val):
                        self._check_media_url(t, "srcset", cand_url)
                else:
                    self._check_media_url(t, aname, val)

    def _flush_style(self) -> None:
        if self._in_style:
            self._in_style = False
            css_text = "".join(self._style_chunks)
            self._style_chunks = []
            self.findings.extend(
                _scan_css_for_external_refs(
                    css_text,
                    f"{self.source_name} <style>",
                    allow_relative_local=self.allow_relative_local,
                )
            )

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "style":
            self._flush_style()

    def handle_data(self, data: str) -> None:
        if self._in_style:
            self._style_chunks.append(data)

    def close(self) -> None:
        super().close()
        self._flush_style()


def find_external_asset_refs_in_html(
    html_text: str,
    source_name: str = "<html string>",
    *,
    allow_relative_local: bool = False,
) -> list[str]:
    """Return list of external CDN/asset dependency findings in `html_text`.

    Ignores `xmlns="http://www.w3.org/2000/svg"`, informational `<a href="...">`,
    `data:`/`blob:` URIs, `#fragment` SVG references, and inline `<script>` string
    data. When `allow_relative_local=False` (default for standalone single-file
    games), relative `<script src>`, `<link href>`, `<base href>`, media `src`/`srcset`,
    CSS `@import`, and CSS `url(...)` are also flagged.
    """
    parser = _ExternalAssetHTMLParser(
        source_name, allow_relative_local=allow_relative_local
    )
    parser.feed(html_text or "")
    parser.close()
    return parser.findings


def assert_zero_external_asset_refs_in_html(
    html_text: str,
    source_name: str = "<html string>",
    *,
    allow_relative_local: bool = False,
) -> None:
    """Assert `html_text` contains zero external asset/CDN dependencies."""
    findings = find_external_asset_refs_in_html(
        html_text, source_name, allow_relative_local=allow_relative_local
    )
    if findings:
        raise AssertionError(
            f"External asset dependency violation(s) in {source_name}:\n  - "
            + "\n  - ".join(findings)
        )


def assert_rocva_palette_present(page_or_html: Any) -> None:
    """Verify ROCvA Westpoort palette tokens (`#ED1A3B`, `#1B1918`, `#F4F5F7`) are present."""
    if isinstance(page_or_html, str):
        haystack = page_or_html.lower()
    else:
        haystack = page_or_html.evaluate(
            """() => {
                const chunks = [];
                for (const st of document.querySelectorAll('style')) {
                    chunks.push(st.textContent || '');
                }
                for (const sheet of Array.from(document.styleSheets || [])) {
                    try {
                        for (const rule of Array.from(sheet.cssRules || [])) {
                            chunks.push(rule.cssText || '');
                        }
                    } catch (_) {}
                }
                for (const el of [document.documentElement, document.body, ...document.querySelectorAll('header, main, button, a')]) {
                    if (!el) continue;
                    const cs = getComputedStyle(el);
                    chunks.push(cs.color, cs.backgroundColor, cs.borderColor);
                }
                return chunks.join('\\n').toLowerCase();
            }"""
        )

    required = [
        ("ROCvA Red #ED1A3B", (r"#ed1a3b\b", r"rgb\(\s*237\s*,\s*26\s*,\s*59\s*\)")),
        ("Dark Anthracite #1B1918", (r"#1b1918\b", r"rgb\(\s*27\s*,\s*25\s*,\s*24\s*\)")),
        ("Light Gray Surface #F4F5F7", (r"#f4f5f7\b", r"rgb\(\s*244\s*,\s*245\s*,\s*247\s*\)")),
    ]
    missing: list[str] = []
    for label, patterns in required:
        if not any(re.search(pat, haystack, re.IGNORECASE) for pat in patterns):
            missing.append(label)
    if missing:
        raise AssertionError(
            "ROCvA Westpoort palette token(s) missing: " + ", ".join(missing)
        )


def _sample_graphics_dom(
    page: Any,
    *,
    root_selector: str | None = None,
) -> dict[str, Any]:
    return page.evaluate(
        """(rootSel) => {
            const scope = rootSel ? (document.querySelector(rootSel) || document) : document;
            const isVisiblyOpaque = (el) => {
                let node = el;
                while (node && node.nodeType === 1) {
                    const st = getComputedStyle(node);
                    if (
                        st.display === 'none' ||
                        st.visibility === 'hidden' ||
                        parseFloat(st.opacity || '1') === 0
                    ) {
                        return false;
                    }
                    node = node.parentElement;
                }
                return true;
            };

            const svgs = [];
            let totalPrimitives = 0;
            let totalSvgCount = 0;
            for (const svg of scope.querySelectorAll('svg')) {
                if (!isVisiblyOpaque(svg)) continue;
                totalSvgCount++;
                const rect = svg.getBoundingClientRect();
                if (rect.width < 24 || rect.height < 24) continue;
                let prims = 0;
                for (const p of svg.querySelectorAll(
                    'path, rect, circle, ellipse, polygon, polyline, line, text, use'
                )) {
                    if (p.closest('defs, clipPath, mask, symbol, pattern')) continue;
                    let pVis = true;
                    let cur = p;
                    while (cur && cur !== svg && cur.nodeType === 1) {
                        const pst = getComputedStyle(cur);
                        if (
                            pst.display === 'none' ||
                            pst.visibility === 'hidden' ||
                            parseFloat(pst.opacity || '1') === 0
                        ) {
                            pVis = false;
                            break;
                        }
                        cur = cur.parentElement;
                    }
                    if (!pVis) continue;
                    const r = p.getBoundingClientRect();
                    if (r.width > 0 || r.height > 0) {
                        prims++;
                    }
                }
                totalPrimitives += prims;
                svgs.push({
                    width: Math.round(rect.width),
                    height: Math.round(rect.height),
                    primitives: prims,
                });
            }

            const canvases = [];
            let totalCanvasCount = 0;
            for (const canvas of scope.querySelectorAll('canvas')) {
                if (!isVisiblyOpaque(canvas)) continue;
                totalCanvasCount++;
                const rect = canvas.getBoundingClientRect();
                if (rect.width < 80 || rect.height < 60 || canvas.width <= 0 || canvas.height <= 0) {
                    continue;
                }
                let nonTransparent = 0;
                let distinctColors = 0;
                try {
                    const ctx = canvas.getContext('2d');
                    if (ctx) {
                        const w = canvas.width;
                        const h = canvas.height;
                        const data = ctx.getImageData(0, 0, w, h).data;
                        const colors = new Set();
                        const stepX = Math.max(1, Math.floor(w / 24));
                        const stepY = Math.max(1, Math.floor(h / 24));
                        for (let y = 0; y < h; y += stepY) {
                            for (let x = 0; x < w; x += stepX) {
                                const idx = (y * w + x) * 4;
                                const a = data[idx + 3];
                                if (a > 0) {
                                    nonTransparent++;
                                    colors.add(`${data[idx]},${data[idx + 1]},${data[idx + 2]},${a}`);
                                }
                            }
                        }
                        distinctColors = colors.size;
                    }
                } catch (_) {}
                canvases.push({
                    width: Math.round(rect.width),
                    height: Math.round(rect.height),
                    nonTransparent,
                    distinctColors,
                });
            }

            const radioCount = scope.querySelectorAll('input[type="radio"]').length;
            const actionControls = scope.querySelectorAll(
                'button, [role="button"], input:not([type="radio"]):not([type="hidden"]), ' +
                'select, [data-hotspot], [data-action], [data-node], canvas, svg [tabindex="0"]'
            ).length;

            return {
                svgs,
                totalPrimitives,
                canvases,
                totalCanvasCount,
                totalSvgCount,
                radioCount,
                actionControls,
            };
        }""",
        root_selector,
    )


def assert_has_rich_graphics(
    page: Any,
    *,
    root_selector: str | None = None,
    min_svg_primitives: int = 4,
    min_canvas_colors: int = 2,
    canvas_wait_ms: int = 600,
) -> dict[str, Any]:
    """Verify page renders substantive inline `<svg>` graphics and/or non-blank `<canvas>`."""
    data = _sample_graphics_dom(page, root_selector=root_selector)

    def _is_rich(d: dict[str, Any]) -> bool:
        has_scene_svg = any(
            max(s["width"], s["height"]) >= 80 and s["primitives"] >= min_svg_primitives
            for s in d["svgs"]
        )
        has_combined_svg = d["totalPrimitives"] >= max(8, min_svg_primitives * 2)
        has_rendered_canvas = any(
            c["nonTransparent"] > 0 and c["distinctColors"] >= min_canvas_colors
            for c in d["canvases"]
        )
        return has_scene_svg or has_combined_svg or has_rendered_canvas

    if not _is_rich(data) and data["canvases"] and canvas_wait_ms > 0:
        page.wait_for_timeout(canvas_wait_ms)
        data = _sample_graphics_dom(page, root_selector=root_selector)

    if not _is_rich(data):
        raise AssertionError(
            "Page lacks rich SVG or non-blank Canvas graphics: "
            f"svgs={data['svgs']}, totalPrimitives={data['totalPrimitives']}, canvases={data['canvases']}"
        )
    return data


def assert_practical_simulation_graphics(
    page: Any,
    week: int | None = None,
    level: int | None = None,
) -> dict[str, Any]:
    """Verify practical game visual craft and reject bare radio-only MCQ quizzes."""
    has_root = page.locator(DOM_SELECTORS["game"]["game_root"]).count() > 0
    root_sel = DOM_SELECTORS["game"]["game_root"] if has_root else None
    data = assert_has_rich_graphics(
        page,
        root_selector=root_sel,
        min_svg_primitives=6,
        min_canvas_colors=3,
        canvas_wait_ms=600,
    )
    has_substantial_svg = (
        any(s["width"] >= 120 and s["height"] >= 80 and s["primitives"] >= 6 for s in data["svgs"])
        or data["totalPrimitives"] >= 8
    )
    has_substantial_canvas = any(
        c["width"] >= 180
        and c["height"] >= 80
        and c["nonTransparent"] > 0
        and c["distinctColors"] >= 3
        for c in data["canvases"]
    )
    if not (has_substantial_svg or has_substantial_canvas):
        raise AssertionError(
            f"Game (week={week}, level={level}) lacks substantial SVG (>=120x80, >=6 primitives) "
            f"or non-blank Canvas (>=180x80, >=3 colors): {data}"
        )

    # Anti-MCQ guard: reject pages that are only radio inputs without simulation controls/workspace
    if data["radioCount"] > 0 and data["actionControls"] <= 2 and not has_substantial_canvas:
        raise AssertionError(
            f"Game (week={week}, level={level}) appears to be a passive radio-only MCQ quiz "
            f"(radios={data['radioCount']}, actionControls={data['actionControls']})"
        )

    if week in (1, 3, 5) and data["totalSvgCount"] == 0:
        raise AssertionError(f"Week {week} game must include an inline SVG workplace/device scene")
    if week in (2, 4) and data["totalCanvasCount"] == 0 and data["totalSvgCount"] == 0:
        raise AssertionError(f"Week {week} game must include SVG and/or live Canvas visuals")

    return data


def assert_no_hover_only_clues(page: Any) -> None:
    """Verify interactive clues/tooltips are reachable via tap/click/focus (zero hover-only clues)."""
    violations = page.evaluate(
        """() => {
            const issues = [];

            // Check A: title attribute hiding URL/clue data without tap/click inspect affordance
            // (Skip <iframe> where `title` is a WCAG-mandated accessible name.)
            const scope = document.querySelector('main') || document.body;
            const clueRe = /(https?:\\/\\/|@|\\.nl\\b|\\.com\\b|afzender|domein|echte\\s+link|phishing)/i;
            if (scope) {
                for (const el of scope.querySelectorAll('[title]')) {
                    if (el.tagName === 'IFRAME') continue;
                    const style = getComputedStyle(el);
                    if (
                        style.display === 'none' ||
                        style.visibility === 'hidden' ||
                        parseFloat(style.opacity || '1') === 0
                    ) continue;
                    const title = (el.getAttribute('title') || '').trim();
                    if (!title || !clueRe.test(title)) continue;
                    const visibleText = (el.innerText || el.textContent || '').trim();
                    if (visibleText.toLowerCase().includes(title.toLowerCase())) continue;
                    const hasTapFallback =
                        el.tagName === 'BUTTON' ||
                        el.getAttribute('role') === 'button' ||
                        el.hasAttribute('data-inspect') ||
                        el.hasAttribute('aria-controls') ||
                        el.hasAttribute('aria-expanded') ||
                        el.hasAttribute('aria-describedby') ||
                        Boolean(el.closest('button, [role="button"], [data-inspect]'));
                    if (!hasTapFallback) {
                        issues.push(
                            `title-only clue on <${el.tagName.toLowerCase()}>: title=${JSON.stringify(title)}`
                        );
                    }
                }
            }

            // Check B: CSS :hover-only reveal rules (descendants/siblings AND ::before/::after tooltips)
            const normSel = (sel) =>
                (sel || '')
                    .trim()
                    .replace(/\\s+/g, ' ')
                    .replace(/(^|[^:]):(before|after)\\b/gi, '$1::$2')
                    .toLowerCase();

            const isHiddenDecl = (styleDecl) => {
                const disp = (styleDecl.display || '').trim().toLowerCase();
                const vis = (styleDecl.visibility || '').trim().toLowerCase();
                const opStr = (styleDecl.opacity || '').trim();
                const op = opStr === '' ? NaN : parseFloat(opStr);
                return disp === 'none' || vis === 'hidden' || (!Number.isNaN(op) && op === 0);
            };

            const hasNonEmptyPseudoContent = (styleDecl) => {
                const c = (styleDecl.content || '').trim();
                if (!c) return false;
                const lc = c.toLowerCase();
                if (lc === 'none' || lc === 'normal' || c === '""' || c === "''") return false;
                return true;
            };

            const inspectReveal = (styleDecl) => {
                const disp = (styleDecl.display || '').trim().toLowerCase();
                const vis = (styleDecl.visibility || '').trim().toLowerCase();
                const opStr = (styleDecl.opacity || '').trim();
                const op = opStr === '' ? NaN : parseFloat(opStr);
                const revealsDisplay = Boolean(disp && disp !== 'none');
                const revealsVis = vis === 'visible';
                const revealsOpacity = !Number.isNaN(op) && op > 0;
                const revealsContent = hasNonEmptyPseudoContent(styleDecl);
                return {
                    revealsDisplay,
                    revealsVis,
                    revealsOpacity,
                    revealsContent,
                    anyReveal: revealsDisplay || revealsVis || revealsOpacity,
                };
            };

            const accessibleRe = /(:focus-within|:focus-visible|:focus|:active|\\[aria-expanded=["']?true["']?\\]|\\[data-open(?:=[^\\]]*)?\\]|\\.(?:open|is-open|active|visible|show|expanded|revealed)\\b|\\[data-state=["']?open["']?\\])/i;
            const accessibleStripRe = /(:focus-within|:focus-visible|:focus|:active|\\[aria-expanded=["']?true["']?\\]|\\[data-open(?:=[^\\]]*)?\\]|\\.(?:open|is-open|active|visible|show|expanded|revealed)\\b|\\[data-state=["']?open["']?\\])/gi;

            const allStyleRules = [];
            const walkRules = (ruleList) => {
                if (!ruleList) return;
                for (const rule of Array.from(ruleList)) {
                    if (rule.type === CSSRule.STYLE_RULE) {
                        allStyleRules.push(rule);
                    } else if (rule.cssRules) {
                        walkRules(rule.cssRules);
                    }
                }
            };
            for (const sheet of Array.from(document.styleSheets || [])) {
                try {
                    walkRules(sheet.cssRules);
                } catch (_) {}
            }

            const extractTargetAfterCombinator = (sel) => {
                const m = sel.match(/:hover[^\\s>+~]*\\s*[>+~\\s]\\s*(.+)$/i);
                return m ? m[1].trim().replace(/\\s+/g, ' ') : null;
            };

            // 1. Collect baseline-hidden selectors and pseudo-element content from non-hover rules
            const hiddenSelectors = new Set();
            const hiddenSimpleSelectors = new Set();
            const emptyContentPseudos = new Set();
            const nonEmptyContentPseudos = new Set();
            for (const rule of allStyleRules) {
                const isHidden = isHiddenDecl(rule.style);
                const rawContent = (rule.style.content || '').trim();
                const isExplicitEmptyContent = rawContent === '""' || rawContent === "''";
                const isNonEmptyContent = hasNonEmptyPseudoContent(rule.style);
                if (!isHidden && !isExplicitEmptyContent && !isNonEmptyContent) continue;

                const selectors = (rule.selectorText || '').split(',').map(s => s.trim());
                for (const s of selectors) {
                    if (!s || /:hover/i.test(s)) continue;
                    const ns = normSel(s);
                    if (isHidden) {
                        hiddenSelectors.add(ns);
                        const parts = ns.split(/[>+~\\s]+/).filter(Boolean);
                        if (parts.length === 1) {
                            hiddenSimpleSelectors.add(parts[0]);
                        }
                    }
                    if (/::(?:before|after)$/i.test(ns)) {
                        if (isExplicitEmptyContent) {
                            emptyContentPseudos.add(ns);
                        }
                        if (isNonEmptyContent) {
                            nonEmptyContentPseudos.add(ns);
                        }
                    }
                }
            }

            // 2. Collect accessible (non-hover) reveal targets & pseudo-element bases
            const accessibleTargets = new Set();
            const accessiblePseudoBases = new Set();
            for (const rule of allStyleRules) {
                const rev = inspectReveal(rule.style);
                if (!rev.anyReveal && !rev.revealsContent) continue;
                const selectors = (rule.selectorText || '').split(',').map(s => s.trim());
                for (const s of selectors) {
                    if (!s || /:hover/i.test(s) || !accessibleRe.test(s)) continue;
                    const ns = normSel(s);
                    const parts = ns.split(/[>+~\\s]+/).filter(Boolean);
                    if (parts.length > 0) {
                        accessibleTargets.add(parts[parts.length - 1]);
                    }
                    accessibleTargets.add(ns);
                    const stripped = ns.replace(accessibleStripRe, '').replace(/\\s+/g, ' ').trim();
                    accessibleTargets.add(stripped);
                    if (/::(?:before|after)$/i.test(ns)) {
                        accessiblePseudoBases.add(stripped);
                    }
                }
            }

            const isDomTargetHidden = (baseSel) => {
                if (!baseSel || /::?(?:before|after|hover|focus|active)/i.test(baseSel)) return false;
                try {
                    for (const el of document.querySelectorAll(baseSel)) {
                        const st = getComputedStyle(el);
                        const op = parseFloat(st.opacity || '1');
                        if (st.display === 'none' || st.visibility === 'hidden' || op === 0) {
                            return true;
                        }
                    }
                } catch (_) {}
                return false;
            };

            // 3. Audit all :hover reveal rules
            for (const rule of allStyleRules) {
                const rev = inspectReveal(rule.style);
                if (!rev.anyReveal && !rev.revealsContent) continue;
                const selectors = (rule.selectorText || '').split(',').map(s => s.trim());
                const listHasAccessible = selectors.some(
                    s => s && !/:hover/i.test(s) && accessibleRe.test(s)
                );
                if (listHasAccessible) continue;

                for (const s of selectors) {
                    if (!s || !/:hover/i.test(s)) continue;
                    const ns = normSel(s);
                    const baseSel = ns.replace(/:hover\\b/gi, '').replace(/\\s+/g, ' ').trim();
                    const isPseudo = /::(?:before|after)$/i.test(ns);

                    if (isPseudo) {
                        const pseudoParts = baseSel.split(/[>+~\\s]+/).filter(Boolean);
                        const pseudoLeaf = pseudoParts.length ? pseudoParts[pseudoParts.length - 1] : baseSel;
                        const isBaselineHiddenPseudo =
                            hiddenSelectors.has(baseSel) || hiddenSimpleSelectors.has(pseudoLeaf);
                        if (!(rev.revealsContent || (rev.anyReveal && isBaselineHiddenPseudo))) {
                            continue;
                        }
                        const isDecorativeEmptyPseudo =
                            (emptyContentPseudos.has(baseSel) || emptyContentPseudos.has(pseudoLeaf)) &&
                            !nonEmptyContentPseudos.has(baseSel) &&
                            !nonEmptyContentPseudos.has(pseudoLeaf);
                        if (!rev.revealsContent && isDecorativeEmptyPseudo) {
                            continue;
                        }
                        if (
                            accessiblePseudoBases.has(baseSel) ||
                            accessibleTargets.has(baseSel) ||
                            accessibleTargets.has(pseudoLeaf)
                        ) {
                            continue;
                        }
                        issues.push(`CSS :hover-only pseudo-element reveal rule: ${s}`);
                        continue;
                    }

                    if (!rev.anyReveal) continue;
                    const target = extractTargetAfterCombinator(ns);
                    if (!target) continue;
                    const targetParts = target.split(/[>+~\\s]+/).filter(Boolean);
                    const leaf = targetParts.length ? targetParts[targetParts.length - 1] : '';

                    // Only flag when the target is genuinely hidden in baseline CSS or live DOM
                    const isBaselineHidden =
                        hiddenSelectors.has(baseSel) ||
                        hiddenSelectors.has(target) ||
                        hiddenSimpleSelectors.has(leaf) ||
                        isDomTargetHidden(baseSel);
                    if (!isBaselineHidden) continue;

                    if (
                        accessibleTargets.has(target) ||
                        accessibleTargets.has(leaf) ||
                        accessibleTargets.has(baseSel)
                    ) {
                        continue;
                    }
                    issues.push(`CSS :hover-only reveal rule: ${s}`);
                }
            }

            return issues;
        }"""
    )
    if violations:
        raise AssertionError(
            "Hover-only clue(s) detected (breaks touch/tablet accessibility):\n  - "
            + "\n  - ".join(violations)
        )


# =============================================================================
# 6. OPAQUE-BOX GAME & 4-LEVEL DIFFERENTIATION HELPERS
# =============================================================================


def _parse_first_int(text: str) -> int | None:
    m = re.search(r"-?\d+", text or "")
    return int(m.group(0)) if m else None


def read_game_state(page: Any) -> dict[str, Any]:
    """Read contracted public HUD, progress, feedback, and root state from a game page."""
    raw = page.evaluate(
        """(sel) => {
            const textOf = (s) => {
                const el = document.querySelector(s);
                return el ? (el.innerText || el.textContent || '').trim() : '';
            };
            const attrOf = (s, attr) => {
                const el = document.querySelector(s);
                return el ? el.getAttribute(attr) : null;
            };
            const isVisible = (s) => {
                const el = document.querySelector(s);
                if (!el) return false;
                const st = getComputedStyle(el);
                if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) {
                    return false;
                }
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
            };
            const progEl = document.querySelector(sel.hud_progress);
            const lvlEl = document.querySelector(sel.game_level);
            const wkEl = document.querySelector(sel.game_week);
            return {
                level_attr: lvlEl ? lvlEl.getAttribute('data-game-level') : null,
                week_attr: wkEl ? wkEl.getAttribute('data-game-week') : null,
                score_text: textOf(sel.hud_score),
                errors_text: textOf(sel.hud_errors),
                progress_text: textOf(sel.hud_progress),
                progress_valuenow: progEl ? progEl.getAttribute('aria-valuenow') : null,
                progress_valuemax: progEl ? progEl.getAttribute('aria-valuemax') : null,
                feedback_text: textOf(sel.feedback_banner),
                feedback_aria_live: attrOf(sel.feedback_banner, 'aria-live'),
                mute_pressed: attrOf(sel.btn_mute, 'aria-pressed'),
                cert_visible: isVisible(sel.certificate_panel),
                root_text: textOf(sel.game_root),
            };
        }""",
        DOM_SELECTORS["game"],
    )

    score_match = re.search(r"(\d+)\s*%", raw["score_text"])
    score_pct = int(score_match.group(1)) if score_match else _parse_first_int(raw["score_text"])
    errors_count = _parse_first_int(raw["errors_text"])

    progress_done: int | None = None
    progress_total: int | None = None
    if raw["progress_valuenow"] is not None and raw["progress_valuemax"] is not None:
        progress_done = _parse_first_int(raw["progress_valuenow"])
        progress_total = _parse_first_int(raw["progress_valuemax"])
    else:
        pm = re.search(r"(\d+)\s*(?:/|van)\s*(\d+)", raw["progress_text"], re.IGNORECASE)
        if pm:
            progress_done = int(pm.group(1))
            progress_total = int(pm.group(2))

    return {
        "level": _parse_first_int(raw["level_attr"] or ""),
        "week": _parse_first_int(raw["week_attr"] or ""),
        "score_text": raw["score_text"],
        "score_pct": score_pct,
        "errors_text": raw["errors_text"],
        "errors_count": errors_count,
        "progress_text": raw["progress_text"],
        "progress_done": progress_done,
        "progress_total": progress_total,
        "feedback_text": raw["feedback_text"],
        "feedback_aria_live": raw["feedback_aria_live"],
        "mute_pressed": raw["mute_pressed"],
        "cert_visible": bool(raw["cert_visible"]),
        "root_text": re.sub(r"\s+", " ", raw["root_text"]).strip(),
    }


def assert_game_shell_contract(
    page: Any,
    expected_level: int,
    expected_week: int,
) -> dict[str, Any]:
    """Verify full public DOM and `window.ROCvACyber` / `window.GAME_CONFIG` game shell contract."""
    assert_html_document_contract(page)
    gs = DOM_SELECTORS["game"]
    state = read_game_state(page)

    if not page.locator(gs["game_root"]).first.is_visible():
        raise AssertionError("[data-game-root] is not visible")
    if state["level"] != expected_level:
        raise AssertionError(
            f"[data-game-level] expected {expected_level}, got {state['level']!r}"
        )
    if state["week"] != expected_week:
        raise AssertionError(
            f"[data-game-week] expected {expected_week}, got {state['week']!r}"
        )

    for key in (
        "hud_score",
        "hud_errors",
        "hud_progress",
        "btn_reset",
        "btn_mute",
        "explanation_toggle",
    ):
        if page.locator(gs[key]).count() == 0:
            raise AssertionError(f"Missing required game control {gs[key]}")
        if not page.locator(gs[key]).first.is_visible():
            raise AssertionError(f"Required game control {gs[key]} is not visible")

    if page.locator(gs["feedback_banner"]).count() == 0:
        raise AssertionError("Missing [data-feedback-banner]")
    if (state["feedback_aria_live"] or "").lower() != "polite":
        raise AssertionError(
            f'[data-feedback-banner] must have aria-live="polite", got {state["feedback_aria_live"]!r}'
        )

    if state["cert_visible"]:
        raise AssertionError("[data-certificate-panel] must NOT be visible on initial load")

    code_present = page.evaluate(
        """(sel) => {
            const out = document.querySelector(sel);
            if (!out) return '';
            return ((out.value !== undefined ? out.value : out.textContent) || '').trim();
        }""",
        gs["verify_code_output"],
    )
    if re.search(r"ROCVA-N\d-W\d-", code_present):
        raise AssertionError(f"Pre-unlocked completion code found on fresh load: {code_present!r}")

    runtime = page.evaluate(
        """() => {
            const cyber = window.ROCvACyber || null;
            const cfg = window.GAME_CONFIG || null;
            return {
                hasCyber: Boolean(cyber),
                cyberKeys: cyber ? Object.keys(cyber) : [],
                hasConfig: Boolean(cfg),
                cfgLevel: cfg ? cfg.level : null,
                cfgWeek: cfg ? cfg.week : null,
                cfgPass: cfg ? cfg.passThreshold : null,
            };
        }"""
    )
    if not runtime["hasCyber"]:
        raise AssertionError("window.ROCvACyber is missing")
    missing_apis = [
        k
        for k in ("SafeStorage", "EmbedMode", "SoundFX", "VerifyCode", "HUD", "Certificate")
        if k not in runtime["cyberKeys"]
    ]
    if missing_apis:
        raise AssertionError(f"window.ROCvACyber missing required APIs: {missing_apis}")
    if not runtime["hasConfig"]:
        raise AssertionError("window.GAME_CONFIG is missing")
    if runtime["cfgLevel"] != expected_level or runtime["cfgWeek"] != expected_week:
        raise AssertionError(
            f"window.GAME_CONFIG mismatch: expected level={expected_level}, week={expected_week}; "
            f"got level={runtime['cfgLevel']!r}, week={runtime['cfgWeek']!r}"
        )
    if runtime["cfgPass"] != PASS_THRESHOLD:
        raise AssertionError(
            f"window.GAME_CONFIG.passThreshold expected {PASS_THRESHOLD}, got {runtime['cfgPass']!r}"
        )
    return state


def open_explanation_drawer(page: Any) -> str:
    """Click `[data-explanation-toggle]` idempotently and verify Dutch explanation text is revealed.

    Supports both `aria-expanded`/`aria-controls` buttons and semantic
    `<details><summary data-explanation-toggle>` drawers.
    """
    toggle = page.locator(DOM_SELECTORS["game"]["explanation_toggle"]).first
    if toggle.count() == 0 or not toggle.is_visible():
        raise AssertionError("[data-explanation-toggle] is missing or not visible")

    def _read_toggle_state() -> dict[str, Any]:
        return toggle.evaluate(
            """(el) => {
                const ariaExpanded = (el.getAttribute('aria-expanded') || '').toLowerCase() === 'true';
                const isDetailsToggle = el.tagName === 'SUMMARY' || el.tagName === 'DETAILS';
                const details = isDetailsToggle ? el.closest('details') : null;
                const detailsOpen = Boolean(details && details.open);
                const controlsId = el.getAttribute('aria-controls') || '';
                let controlledText = '';
                if (controlsId) {
                    const target = document.getElementById(controlsId);
                    if (target) {
                        const st = getComputedStyle(target);
                        const r = target.getBoundingClientRect();
                        if (
                            st.display !== 'none' &&
                            st.visibility !== 'hidden' &&
                            (r.width > 0 || r.height > 0)
                        ) {
                            controlledText = (target.innerText || '').trim();
                        }
                    }
                }
                let detailsText = '';
                if (details && details.open) {
                    detailsText = (details.innerText || '').trim();
                }
                return {
                    isExpanded: ariaExpanded || detailsOpen,
                    ariaExpanded,
                    detailsOpen,
                    controlledText,
                    detailsText,
                };
            }"""
        )

    before_text = page.locator("body").inner_text()
    before_state = _read_toggle_state()
    if not before_state["isExpanded"]:
        toggle.click()
        page.wait_for_timeout(150)

    after_text = page.locator("body").inner_text()
    after_state = _read_toggle_state()
    now_expanded = bool(after_state["isExpanded"])
    drawer_text = after_state["controlledText"] or after_state["detailsText"]

    delta_len = len(after_text.strip()) - len(before_text.strip())
    if not (now_expanded or delta_len >= 40 or len(drawer_text) >= 40):
        raise AssertionError(
            f"Clicking [data-explanation-toggle] did not reveal lesson explanation "
            f"(aria-expanded={after_state['ariaExpanded']}, details-open={after_state['detailsOpen']}, "
            f"text_delta={delta_len}, drawer_len={len(drawer_text)})"
        )
    return drawer_text or after_text


def _canvas_pixel_digest(page: Any) -> str:
    return page.evaluate(
        """() => {
            const parts = [];
            for (const c of document.querySelectorAll('canvas')) {
                const st = getComputedStyle(c);
                if (st.display === 'none' || c.width === 0 || c.height === 0) continue;
                try {
                    const ctx = c.getContext('2d');
                    if (!ctx) continue;
                    const data = ctx.getImageData(0, 0, c.width, c.height).data;
                    let acc = 0;
                    const step = Math.max(4, Math.floor(data.length / 256) * 4);
                    for (let i = 0; i < data.length; i += step) {
                        acc = ((acc * 31) + data[i] + data[i + 1] + data[i + 2] + data[i + 3]) >>> 0;
                    }
                    parts.push(String(acc));
                } catch (_) {}
            }
            return parts.join('|');
        }"""
    )


def exercise_game_interactions(
    page: Any,
    *,
    week: int,
    min_mutations: int = 1,
    test_reset: bool = True,
    is_touch: bool = False,
) -> dict[str, Any]:
    """Opaque-box interactive driver verifying live action responsiveness and `Opnieuw` reset."""
    before = read_game_state(page)
    before_canvas = _canvas_pixel_digest(page)
    mutations = 0
    prev_state = before
    prev_canvas = before_canvas

    def _record_if_mutated() -> None:
        nonlocal mutations, prev_state, prev_canvas
        cur = read_game_state(page)
        cur_canvas = _canvas_pixel_digest(page)
        changed = (
            cur["feedback_text"] != prev_state["feedback_text"]
            or cur["progress_text"] != prev_state["progress_text"]
            or cur["score_text"] != prev_state["score_text"]
            or cur["errors_text"] != prev_state["errors_text"]
            or cur["root_text"] != prev_state["root_text"]
            or cur_canvas != prev_canvas
        )
        if changed:
            mutations += 1
            prev_state = cur
            prev_canvas = cur_canvas

    # 1. Exercise visible stage text/password inputs (excluding certificate panel)
    stage_inputs = page.locator(
        '[data-game-root] input[type="text"], '
        '[data-game-root] input[type="password"], '
        '[data-game-root] input[type="search"], '
        '[data-game-root] input:not([type])'
    )
    input_count = min(stage_inputs.count(), 3)
    for idx in range(input_count):
        inp = stage_inputs.nth(idx)
        try:
            in_cert = inp.evaluate("el => Boolean(el.closest('[data-certificate-panel]'))")
            if in_cert or not inp.is_visible() or not inp.is_enabled():
                continue
            if week == 2:
                inp.fill("Welkom2020")
                page.wait_for_timeout(120)
                _record_if_mutated()
                inp.fill("olifant-fiets-gitaar-kompas-84!")
                page.wait_for_timeout(120)
                _record_if_mutated()
            else:
                inp.fill("controle-test-2026")
                page.wait_for_timeout(120)
                _record_if_mutated()
        except Exception:
            continue

    # 2. Exercise up to 6 visible interactive stage controls (excluding HUD & certificate)
    stage_controls = page.locator(
        '[data-game-root] [data-hotspot], '
        '[data-game-root] [data-inspect], '
        '[data-game-root] [data-action], '
        '[data-game-root] [data-node], '
        '[data-game-root] button, '
        '[data-game-root] [role="button"]'
    )
    clicked = 0
    total_controls = stage_controls.count()
    for idx in range(total_controls):
        if clicked >= 6:
            break
        ctrl = stage_controls.nth(idx)
        try:
            excluded = ctrl.evaluate(
                """el => Boolean(
                    el.matches('[data-btn-reset],[data-btn-mute],[data-explanation-toggle]') ||
                    el.closest('[data-certificate-panel]')
                )"""
            )
            if excluded or not ctrl.is_visible() or not ctrl.is_enabled():
                continue
            if is_touch:
                ctrl.tap(timeout=3000)
            else:
                ctrl.click(timeout=3000)
            clicked += 1
            page.wait_for_timeout(120)
            _record_if_mutated()
        except Exception:
            continue

    # 3. Also tap/click interactive canvas center if present and mutations still below threshold
    if mutations < min_mutations:
        canvases = page.locator("[data-game-root] canvas")
        if canvases.count() > 0 and canvases.first.is_visible():
            box = canvases.first.bounding_box()
            if box and box["width"] > 20 and box["height"] > 20:
                cx = box["x"] + box["width"] / 2
                cy = box["y"] + box["height"] / 2
                if is_touch:
                    page.touchscreen.tap(cx, cy)
                else:
                    page.mouse.click(cx, cy)
                page.wait_for_timeout(150)
                _record_if_mutated()

    if mutations < min_mutations:
        raise AssertionError(
            f"Expected >= {min_mutations} live state mutation(s) from user actions in week {week}, "
            f"observed {mutations}"
        )

    after = read_game_state(page)
    explanation_text = open_explanation_drawer(page)

    after_reset: dict[str, Any] | None = None
    if test_reset:
        reset_btn = page.locator(DOM_SELECTORS["game"]["btn_reset"]).first
        if is_touch:
            reset_btn.tap()
        else:
            reset_btn.click()
        page.wait_for_timeout(150)
        after_reset = read_game_state(page)
        if after_reset["errors_count"] not in (0, None):
            raise AssertionError(
                f"After Opnieuw reset, errors_count expected 0, got {after_reset['errors_count']!r}"
            )
        if after_reset["cert_visible"]:
            raise AssertionError("After Opnieuw reset, [data-certificate-panel] must be hidden")

    return {
        "mutations": mutations,
        "before": before,
        "after": after,
        "after_reset": after_reset,
        "explanation_text": explanation_text,
    }


def probe_certificate_contract(
    page: Any,
    *,
    level: int,
    week: int,
    score: int,
    student_name: str,
    klas: str = "",
    game_title: str = "Praktijkgame",
) -> dict[str, Any]:
    """Probe the public `window.ROCvACyber.Certificate.show` contract and certificate DOM."""
    gs = DOM_SELECTORS["game"]
    page.evaluate(
        """({ sel, level, week, score, gameTitle }) => {
            window.__xss_probe = false;
            const panel = document.querySelector(sel.certificate_panel);
            if (!panel) throw new Error('Missing [data-certificate-panel]');
            panel.hidden = false;
            if (getComputedStyle(panel).display === 'none') {
                panel.style.display = 'block';
            }
            window.ROCvACyber.Certificate.show(panel, {
                level,
                week,
                gameTitle,
                score,
                passThreshold: 80,
                onRetry: () => {},
            });
        }""",
        {
            "sel": gs,
            "level": level,
            "week": week,
            "score": score,
            "gameTitle": game_title,
        },
    )
    page.wait_for_timeout(120)

    # Always attempt to fill & submit certificate controls when visible and enabled
    # (even for score < PASS_THRESHOLD, so buggy <80% threshold games are caught!)
    name_input = page.locator(gs["student_name_input"]).first
    name_visible = name_input.count() > 0 and name_input.is_visible()
    if name_visible and name_input.is_enabled():
        name_input.fill(student_name)
    if klas:
        klas_input = page.locator(
            '[data-certificate-panel] input[name*="klas" i], '
            '[data-certificate-panel] [data-student-klas-input]'
        ).first
        if klas_input.count() > 0 and klas_input.is_visible() and klas_input.is_enabled():
            klas_input.fill(klas)
    gen_btn = page.locator(gs["generate_cert_btn"]).first
    gen_visible = gen_btn.count() > 0 and gen_btn.is_visible()
    form_visible_before_click = bool(name_visible or gen_visible)
    if gen_visible and gen_btn.is_enabled():
        gen_btn.click()
        page.wait_for_timeout(120)

    result = page.evaluate(
        """(sel) => {
            const panel = document.querySelector(sel.certificate_panel);
            const nameInput = document.querySelector(sel.student_name_input);
            const genBtn = document.querySelector(sel.generate_cert_btn);
            const out = document.querySelector(sel.verify_code_output);
            const printBtn = document.querySelector(sel.btn_print_cert);
            const dlBtn = document.querySelector(sel.btn_download_cert);
            const code = out
                ? ((out.value !== undefined && out.value !== '' ? out.value : out.textContent) || '').trim()
                : '';
            const isVis = (el) => {
                if (!el) return false;
                const st = getComputedStyle(el);
                if (st.display === 'none' || st.visibility === 'hidden') return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
            };
            let stored = null;
            try {
                stored = window.localStorage.getItem('rocva_cyber_v1');
            } catch (_) {
                stored = null;
            }
            const hasSvg = Boolean(panel && panel.querySelector('svg'));
            const hasInjectedScript = Boolean(
                window.__xss_probe ||
                (panel && panel.querySelector('script, img[onerror]'))
            );
            const printVis = isVis(printBtn);
            const dlVis = isVis(dlBtn);
            return {
                code,
                panel_text: panel ? (panel.innerText || '').trim() : '',
                panel_html: panel ? panel.innerHTML : '',
                has_svg_preview: hasSvg,
                form_visible: Boolean(isVis(nameInput) || isVis(genBtn)),
                cert_controls_visible: Boolean(printVis || dlVis),
                print_visible: printVis,
                download_visible: dlVis,
                has_script_injection: hasInjectedScript,
                stored_raw: stored,
            };
        }""",
        gs,
    )
    result["form_visible"] = bool(form_visible_before_click or result["form_visible"])
    code_out = result["code"]
    code_match = bool(re.match(r"^ROCVA-N[1-4]-W[1-5]-[0-9]{2,3}-[0-9A-F]{4}$", code_out))
    unlocked = code_match or (
        score < PASS_THRESHOLD
        and (bool(result["form_visible"]) or bool(result["cert_controls_visible"]))
    )
    result["unlocked"] = unlocked
    return result


_LEVEL_LABEL_STRIP_RE = re.compile(
    r"\b(?:niveau\s*[1-4]|mbo\s*(?:niveau\s*)?[1-4]|entree|basisberoeps|vakopleiding|middenkader|n[1-4])\b",
    re.IGNORECASE,
)


def collect_level_fingerprint(page: Any, level: int, week: int) -> dict[str, Any]:
    """Collect normalized linguistic, scaffolding, and config fingerprint for 4-level checks."""
    # Capture stage text before and after opening explanation drawer
    stage_prose = page.evaluate(
        """() => {
            const root = document.querySelector('[data-game-root]') || document.querySelector('main') || document.body;
            const proseNodes = root.querySelectorAll('p, li, [data-feedback-banner], h2, h3');
            const chunks = [];
            for (const el of proseNodes) {
                if (el.closest('button, nav, [data-certificate-panel]')) continue;
                const st = getComputedStyle(el);
                if (st.display === 'none' || st.visibility === 'hidden') continue;
                const txt = (el.innerText || '').trim();
                if (txt) chunks.push(txt);
            }
            const scaffoldingUi = Boolean(
                document.querySelector(
                    '[data-btn-hint], [data-btn-read-aloud], [data-read-aloud], ' +
                    'button[aria-label*="hint" i], button[aria-label*="voorlees" i], ' +
                    'button[aria-label*="lees voor" i]'
                )
            ) || /\\b(hint|hulp|lees voor|voorlezen)\\b/i.test(root.innerText || '');
            return {
                stage_text: (root.innerText || '').trim(),
                prose_chunks: chunks,
                has_scaffolding_ui: scaffoldingUi,
                config: window.GAME_CONFIG || null,
            };
        }"""
    )

    explanation_text = ""
    toggle = page.locator(DOM_SELECTORS["game"]["explanation_toggle"])
    if toggle.count() > 0 and toggle.first.is_visible():
        try:
            explanation_text = open_explanation_drawer(page)
        except AssertionError:
            explanation_text = ""

    combined_text = f"{stage_prose['stage_text']}\n{explanation_text}".strip()
    stripped = _LEVEL_LABEL_STRIP_RE.sub(" ", combined_text.lower())
    tokens = {tok for tok in re.findall(r"[a-zà-ÿ0-9]{3,}", stripped)}

    sentence_lengths: list[int] = []
    for chunk in stage_prose["prose_chunks"]:
        for sent in re.split(r"[.!?]+", chunk):
            words = re.findall(r"[A-Za-zÀ-ÿ0-9'-]+", sent)
            if len(words) >= 4:
                sentence_lengths.append(len(words))
    mean_words = (
        sum(sentence_lengths) / len(sentence_lengths) if sentence_lengths else 0.0
    )

    cfg = stage_prose["config"] or {}
    tasks = cfg.get("tasks", [])
    tasks_canonical = json.dumps(tasks, sort_keys=True, ensure_ascii=False)
    tasks_hash = hashlib.sha256(tasks_canonical.encode("utf-8")).hexdigest()

    return {
        "level": level,
        "week": week,
        "stage_text": stage_prose["stage_text"],
        "full_text": combined_text,
        "normalized_tokens": tokens,
        "mean_sentence_words": round(mean_words, 2),
        "has_scaffolding_ui": bool(stage_prose["has_scaffolding_ui"]),
        "taalniveau": str(cfg.get("taalniveau", "")),
        "scaffolding": cfg.get("scaffolding") or {},
        "frameworks": cfg.get("frameworks") or {},
        "incidentIds": cfg.get("incidentIds") or [],
        "task_count": len(tasks) if isinstance(tasks, list) else 0,
        "tasks_hash": tasks_hash,
    }


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def assert_four_level_differentiation(
    week: int,
    fps: dict[int, dict[str, Any]],
) -> dict[str, Any]:
    """Verify genuine 4-level MBO differentiation across N1..N4 (rejecting cosmetic clones)."""
    for lvl in LEVELS:
        if lvl not in fps:
            raise AssertionError(f"Missing level fingerprint for N{lvl} week {week}")

    errors: list[str] = []

    hashes = {fps[lvl]["tasks_hash"] for lvl in LEVELS}
    if len(hashes) != 4:
        errors.append(
            f"Week {week}: expected 4 distinct task payloads across N1..N4, found {len(hashes)} unique hashes"
        )

    sim_n1_n4 = _jaccard(fps[1]["normalized_tokens"], fps[4]["normalized_tokens"])
    if sim_n1_n4 >= 0.75:
        errors.append(
            f"Week {week}: N1 vs N4 token Jaccard similarity too high ({sim_n1_n4:.3f} >= 0.75)"
        )

    adjacent_sims: dict[str, float] = {}
    for a, b in ((1, 2), (2, 3), (3, 4)):
        sim = _jaccard(fps[a]["normalized_tokens"], fps[b]["normalized_tokens"])
        adjacent_sims[f"N{a}-N{b}"] = round(sim, 3)
        if sim >= 0.92:
            errors.append(
                f"Week {week}: N{a} vs N{b} token Jaccard similarity too high ({sim:.3f} >= 0.92)"
            )

    expected_taal = {1: "1F", 2: "2F", 3: "2F", 4: "3F"}
    for lvl, req in expected_taal.items():
        if req.lower() not in fps[lvl]["taalniveau"].lower():
            errors.append(
                f"Week {week} N{lvl}: taalniveau {fps[lvl]['taalniveau']!r} missing {req!r}"
            )

    if fps[1]["mean_sentence_words"] > 15.5:
        errors.append(
            f"Week {week} N1: mean sentence length {fps[1]['mean_sentence_words']} exceeds 15.5 words (1F Entree limit)"
        )

    n4_jargon_re = re.compile(r"\b(DMARC|DKIM|Return-Path|RBAC|NEN\s*7510|NIS2)\b", re.IGNORECASE)
    jargon_hit = n4_jargon_re.search(fps[1]["stage_text"])
    if jargon_hit:
        errors.append(
            f"Week {week} N1: unguided N4 jargon found in stage text: {jargon_hit.group(0)!r}"
        )

    n1_scaf = fps[1]["scaffolding"]
    n4_scaf = fps[4]["scaffolding"]
    if not n1_scaf.get("hintsEnabled") or not n1_scaf.get("readAloud"):
        errors.append(
            f"Week {week} N1: expected scaffolding hintsEnabled=True and readAloud=True, got {n1_scaf!r}"
        )
    n1_max_hints = int(n1_scaf.get("maxHints", 0) or 0)
    n4_max_hints = int(n4_scaf.get("maxHints", 0) or 0)
    if n4_scaf.get("hintsEnabled") and n4_max_hints >= n1_max_hints:
        errors.append(
            f"Week {week}: N4 scaffolding ({n4_scaf!r}) is not reduced compared to N1 ({n1_scaf!r})"
        )

    # Week-authentic level signatures
    week_sigs = WEEK_LEVEL_EXPECTATIONS.get(week, {})
    for lvl, patterns in week_sigs.items():
        text = fps[lvl]["full_text"]
        for pat in patterns:
            if not re.search(pat, text, re.IGNORECASE):
                errors.append(
                    f"Week {week} N{lvl}: missing expected level-authentic content matching {pat!r}"
                )

    if errors:
        raise AssertionError(
            f"4-Level differentiation check failed for Week {week}:\n  - "
            + "\n  - ".join(errors)
        )

    return {
        "week": week,
        "n1_n4_jaccard": round(sim_n1_n4, 3),
        "adjacent_jaccard": adjacent_sims,
        "n1_mean_sentence_words": fps[1]["mean_sentence_words"],
    }


# =============================================================================
# 7. NORMATIVE DETERMINISTIC VERIFYCODE REFERENCE (FNV-1a 32-BIT UTF-8)
# =============================================================================

VERIFY_CODE_SALT: str = "ROCVA_CYBER_WESTPOORT_2026"
_VERIFY_CODE_RE = re.compile(r"^ROCVA-N([0-9]+)-W([0-9]+)-([0-9]+)-([0-9A-F]{4})$")


def normalize_student_name(name: str) -> str:
    """Normalize student name per PROJECT.md contract (`.lower()` + JS U+FEFF whitespace parity)."""
    if not isinstance(name, str):
        return ""
    return re.sub(r"[\s\ufeff]+", " ", name.lower()).strip()


def compute_verify_checksum(level: int, week: int, score: int, name: str) -> str:
    """Compute exact 4-uppercase-hex FNV-1a 32-bit UTF-8 checksum."""
    if isinstance(level, bool) or not isinstance(level, int) or not (1 <= level <= 4):
        raise ValueError(f"level must be int in 1..4, got {level!r}")
    if isinstance(week, bool) or not isinstance(week, int) or not (1 <= week <= 5):
        raise ValueError(f"week must be int in 1..5, got {week!r}")
    if isinstance(score, bool) or not isinstance(score, int) or not (80 <= score <= 100):
        raise ValueError(f"score must be int in 80..100, got {score!r}")
    normalized = normalize_student_name(name)
    if not normalized:
        raise ValueError("student name must be non-empty after normalization")

    payload = f"v1|N{level}|W{week}|{score}|{normalized}|{VERIFY_CODE_SALT}"
    h = 0x811C9DC5
    for byte in payload.encode("utf-8"):
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    folded = ((h >> 16) ^ (h & 0xFFFF)) & 0xFFFF
    return f"{folded:04X}"


def generate_verify_code(level: int, week: int, score: int, name: str) -> str:
    """Generate canonical `ROCVA-N<level>-W<week>-<score>-<4HEX>` completion code."""
    checksum = compute_verify_checksum(level, week, score, name)
    return f"ROCVA-N{level}-W{week}-{score}-{checksum}"


def verify_completion_code(code: str, name: str) -> dict[str, Any]:
    """Validate completion code against student name; returns structured dict."""
    if not isinstance(code, str):
        return {"valid": False, "reason": "empty_code"}
    cleaned = re.sub(r"^[\s\ufeff]+|[\s\ufeff]+$", "", code).upper()
    if not cleaned:
        return {"valid": False, "reason": "empty_code"}
    normalized_name = normalize_student_name(name)
    if not normalized_name:
        return {"valid": False, "reason": "empty_name"}
    m = _VERIFY_CODE_RE.match(cleaned)
    if not m:
        return {"valid": False, "reason": "invalid_format"}
    lvl_s, wk_s, sc_s, provided_hex = m.groups()
    if (
        (len(lvl_s) > 1 and lvl_s.startswith("0"))
        or (len(wk_s) > 1 and wk_s.startswith("0"))
        or (len(sc_s) > 1 and sc_s.startswith("0"))
    ):
        return {"valid": False, "reason": "invalid_format"}
    level, week, score = int(lvl_s), int(wk_s), int(sc_s)
    if not (1 <= level <= 4):
        return {"valid": False, "reason": "level_out_of_range"}
    if not (1 <= week <= 5):
        return {"valid": False, "reason": "week_out_of_range"}
    if not (80 <= score <= 100):
        return {"valid": False, "reason": "score_out_of_range"}
    expected_hex = compute_verify_checksum(level, week, score, normalized_name)
    if provided_hex != expected_hex:
        return {
            "valid": False,
            "level": level,
            "week": week,
            "score": score,
            "reason": "checksum_mismatch",
        }
    return {"valid": True, "level": level, "week": week, "score": score}


# Cross-verified bit-exact golden vectors across Python 3.12 and Node.js v22
VERIFY_CODE_GOLDEN_VECTORS: tuple[dict[str, Any], ...] = (
    {"level": 1, "week": 1, "score": 80, "name": "Sanne de Vries", "expected": "ROCVA-N1-W1-80-A500"},
    {"level": 2, "week": 2, "score": 95, "name": "  Jan   Jansen  ", "expected": "ROCVA-N2-W2-95-344F"},
    {"level": 3, "week": 3, "score": 88, "name": "René van 't Hof", "expected": "ROCVA-N3-W3-88-FB3D"},
    {"level": 4, "week": 5, "score": 100, "name": "Fatima el-Mansouri", "expected": "ROCVA-N4-W5-100-62B3"},
    {"level": 1, "week": 3, "score": 100, "name": "Daan Bakker", "expected": "ROCVA-N1-W3-100-0C42"},
    {"level": 2, "week": 4, "score": 80, "name": "Zoë-Chloé O'Brien", "expected": "ROCVA-N2-W4-80-B0B7"},
    {"level": 4, "week": 1, "score": 92, "name": "Ümit Şahin", "expected": "ROCVA-N4-W1-92-E401"},
    {"level": 3, "week": 2, "score": 85, "name": "Groß\tMüller", "expected": "ROCVA-N3-W2-85-98BE"},
    {"level": 2, "week": 1, "score": 90, "name": "<script>alert(1)</script>", "expected": "ROCVA-N2-W1-90-953E"},
    {"level": 1, "week": 1, "score": 80, "name": "Fatima El-Amrani", "expected": "ROCVA-N1-W1-80-138C"},
    {"level": 1, "week": 1, "score": 80, "name": "  FATIMA   el-amrani  ", "expected": "ROCVA-N1-W1-80-138C"},
    {"level": 4, "week": 5, "score": 100, "name": "Renée van 't Hof", "expected": "ROCVA-N4-W5-100-6E08"},
    {"level": 2, "week": 3, "score": 85, "name": "Sander de Vries", "expected": "ROCVA-N2-W3-85-9399"},
)


# =============================================================================
# 8. NORMATIVE CANVAS `.imscc` INSPECTOR, HTML ALLOWLIST & SYNTHETIC BUILDER
# =============================================================================

XS_ID_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9._-]*$")
CANVAS_SCHEMA_RE = re.compile(r"IMS(?: Thin)? Common Cartridge", re.IGNORECASE)
VALID_CC_VERSIONS: frozenset[str] = frozenset({"1.1.0", "1.3.0"})
VALID_CC_MANIFEST_NS: frozenset[str] = frozenset(
    {
        "http://www.imsglobal.org/xsd/imsccv1p1/imscp_v1p1",
        "http://www.imsglobal.org/xsd/imsccv1p3/imscp_v1p1",
    }
)
CANVAS_CC_NS: str = "http://canvas.instructure.com/xsd/cccv1p0"

VALID_MODULE_CONTENT_TYPES: frozenset[str] = frozenset(
    {
        "WikiPage",
        "Assignment",
        "Attachment",
        "ExternalUrl",
        "ContextModuleSubHeader",
        "DiscussionTopic",
        "Quizzes::Quiz",
        "ContextExternalTool",
    }
)
VALID_MODULE_WORKFLOW_STATES: frozenset[str] = frozenset({"active", "unpublished"})
VALID_WIKI_WORKFLOW_STATES: frozenset[str] = frozenset({"active", "unpublished"})
VALID_ASSIGNMENT_WORKFLOW_STATES: frozenset[str] = frozenset({"published", "unpublished"})
VALID_COURSE_DEFAULT_VIEWS: frozenset[str] = frozenset(
    {"feed", "wiki", "modules", "syllabus", "assignments"}
)

FILEBASE_TOKEN_RE = re.compile(
    r"^(?:\$IMS[-_]CC[-_]FILEBASE\$|%24IMS[-_]CC[-_]FILEBASE%24)(?:(?:/|%2f)(.*))?$",
    re.IGNORECASE,
)
WIKI_REF_PREFIX_RE = re.compile(
    r"^(?:\$WIKI_REFERENCE\$|%24WIKI_REFERENCE%24)((?:/|%2f).*)?$",
    re.IGNORECASE,
)
WIKI_REF_VALID_RE = re.compile(
    r"^(?:\$WIKI_REFERENCE\$|%24WIKI_REFERENCE%24)(?:/|%2f)(?:pages|wiki)(?:/|%2f)([^?#]+)",
    re.IGNORECASE,
)
CANVAS_OBJ_REF_RE = re.compile(
    r"^(?:\$CANVAS_OBJECT_REFERENCE\$|%24CANVAS_OBJECT_REFERENCE%24)(?:/|%2f)(assignments|attachments)(?:/|%2f)([^/?#]+)",
    re.IGNORECASE,
)

CANVAS_DISALLOWED_TAGS: frozenset[str] = frozenset(
    {
        "script",
        "style",
        "link",
        "svg",
        "canvas",
        "form",
        "input",
        "button",
        "select",
        "textarea",
        "object",
        "embed",
        "applet",
        "base",
        "frame",
        "frameset",
        "noscript",
    }
)
CANVAS_HEAD_ONLY_TAGS: frozenset[str] = frozenset({"title", "meta"})
CANVAS_DISALLOWED_DATA_ATTRS: frozenset[str] = frozenset(
    {
        "data-kyle-menu",
        "data-turn-into-dialog",
        "data-flash-message",
        "data-popup-within",
        "data-html-tooltip-title",
        "data-method",
    }
)
CANVAS_DISALLOWED_IDS: frozenset[str] = frozenset({"body", "length"})
CANVAS_URL_ATTRS: frozenset[str] = frozenset(
    {"href", "src", "action", "formaction", "poster", "cite", "longdesc"}
)
CANVAS_ALLOWED_IFRAME_SANDBOX_TOKENS: frozenset[str] = frozenset(
    {
        "allow-scripts",
        "allow-same-origin",
        "allow-forms",
        "allow-modals",
        "allow-popups",
        "allow-popups-to-escape-sandbox",
        "allow-downloads",
        "allow-presentation",
        "allow-pointer-lock",
        "allow-orientation-lock",
        "allow-storage-access-by-user-activation",
        "allow-top-navigation-by-user-activation",
    }
)
CANVAS_DISALLOWED_CSS_PROPS: frozenset[str] = frozenset(
    {
        "box-shadow",
        "transform",
        "transform-origin",
        "transform-style",
        "transition",
        "animation",
        "opacity",
        "filter",
        "backdrop-filter",
        "behavior",
    }
)
CANVAS_DISALLOWED_CSS_PREFIXES: tuple[str, ...] = ("transition-", "animation-")
_CSS_VENDOR_PREFIX_RE = re.compile(r"^(?:-webkit-|-moz-|-ms-|-o-)")
_CSS_DANGEROUS_VAL_RE = re.compile(
    r"(?:expression\s*\(|@import\b)",
    re.IGNORECASE,
)
_CSS_URL_ARG_RE = re.compile(
    r"""url\s*\(\s*(?:"([^"]*)"|'([^']*)'|([^\)]*))\s*\)""",
    re.IGNORECASE | re.DOTALL,
)
_CSS_ESCAPE_RE = re.compile(
    r"\\(?:([0-9a-fA-F]{1,6})(?:\r\n|[ \t\r\n\f])?|([^\r\n\f]))"
)
_URL_SCHEME_RE = re.compile(r"^([a-z][a-z0-9+.-]*):", re.IGNORECASE)


def _unescape_css(css_text: str) -> str:
    """Decode CSS backslash hex/character escapes per CSS Syntax Level 3 §4.3.7."""
    def _repl(m: re.Match[str]) -> str:
        if m.group(1) is not None:
            cp = int(m.group(1), 16)
            if cp == 0 or cp > 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
                return "\ufffd"
            return chr(cp)
        return m.group(2)

    return _CSS_ESCAPE_RE.sub(_repl, css_text)


@dataclass(frozen=True)
class ImsccIssue:
    code: str
    severity: str
    location: str
    message: str


@dataclass
class CanvasHtmlCheckResult:
    issues: list[ImsccIssue] = field(default_factory=list)
    iframe_srcs: list[str] = field(default_factory=list)
    tokenized_urls: list[str] = field(default_factory=list)
    head_title: str | None = None
    head_meta: dict[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return len(self.issues) == 0

    @property
    def error_codes(self) -> set[str]:
        return {i.code for i in self.issues}


@dataclass
class ImsccReport:
    zip_path: Path
    ok: bool
    errors: list[ImsccIssue] = field(default_factory=list)
    warnings: list[ImsccIssue] = field(default_factory=list)
    entries: list[str] = field(default_factory=list)
    schema: str | None = None
    schemaversion: str | None = None
    has_canvas_export_flag: bool = False
    course_title: str | None = None
    course_locale: str | None = None
    default_view: str | None = None
    modules: list[dict[str, Any]] = field(default_factory=list)
    assignment_groups: dict[str, str] = field(default_factory=dict)
    assignments: dict[str, dict[str, Any]] = field(default_factory=dict)
    wiki_pages: dict[str, dict[str, Any]] = field(default_factory=dict)
    web_resources: dict[str, str] = field(default_factory=dict)
    bundled_games: list[str] = field(default_factory=list)
    iframe_srcs: list[tuple[str, str]] = field(default_factory=list)
    filebase_links: list[tuple[str, str, str]] = field(default_factory=list)
    wiki_links: list[tuple[str, str, str]] = field(default_factory=list)
    manifest_resource_ids: set[str] = field(default_factory=set)

    @property
    def error_codes(self) -> set[str]:
        return {issue.code for issue in self.errors}

    def format_errors(self) -> str:
        if not self.errors:
            return "(no errors)"
        return "\n".join(f"[{e.code}] {e.location}: {e.message}" for e in self.errors)


class _CanvasAllowlistHTMLParser(HTMLParser):
    """Context-aware CanvasSanitize HTML/CSS/iframe allowlist validator."""

    def __init__(self, source_name: str, *, allow_document_head: bool) -> None:
        super().__init__(convert_charrefs=True)
        self.source_name = source_name
        self.allow_document_head = allow_document_head
        self.result = CanvasHtmlCheckResult()
        self._in_head = False
        self._in_body = False
        self._in_title = False
        self._title_chunks: list[str] = []

    def _err(self, code: str, message: str) -> None:
        self.result.issues.append(
            ImsccIssue(code=code, severity="error", location=self.source_name, message=message)
        )

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "head":
            self._in_head = True
            # Fall through to validate attributes on <head> (e.g., onload, style, data-*)
        elif t == "body":
            self._in_head = False
            self._in_body = True
            # Still inspect attributes on <body> (e.g., onload, style)

        if t in CANVAS_DISALLOWED_TAGS:
            self._err("disallowed_html_tag", f"Disallowed Canvas HTML tag <{t}>")
        elif t in CANVAS_HEAD_ONLY_TAGS:
            if self._in_head and self.allow_document_head:
                if t == "title":
                    self._in_title = True
                    self._title_chunks = []
                elif t == "meta":
                    # Check ALL http-equiv occurrences (HTML5 duplicate-attribute hardening)
                    for k, v in attrs:
                        if k.lower() == "http-equiv" and (v or "").strip().lower() == "refresh":
                            self._err(
                                "disallowed_html_tag",
                                "Disallowed <meta http-equiv='refresh'> in Canvas HTML",
                            )
                    # Record first-occurrence name/content per HTML5 rule
                    amap = _first_attr_map(attrs)
                    name = (amap.get("name") or "").strip().lower()
                    if name:
                        self.result.head_meta[name] = (amap.get("content") or "").strip()
            else:
                self._err(
                    "disallowed_html_tag",
                    f"Tag <{t}> is only permitted inside <head> of Canvas document pages",
                )

        flagged_iframe_src_indices: set[int] = set()
        for idx, (attr_name, attr_val) in enumerate(attrs):
            aname = attr_name.lower()
            aval = attr_val if attr_val is not None else ""

            if aname.startswith("on"):
                self._err(
                    "disallowed_html_attr",
                    f"Disallowed inline event handler attribute {aname!r} on <{t}>",
                )
            elif aname in CANVAS_DISALLOWED_DATA_ATTRS:
                self._err(
                    "disallowed_html_attr",
                    f"Disallowed Canvas internal attribute {aname!r} on <{t}>",
                )
            elif aname == "id" and aval.strip().lower() in CANVAS_DISALLOWED_IDS:
                self._err(
                    "disallowed_html_attr",
                    f"Disallowed id={aval!r} on <{t}>",
                )

            if aname in CANVAS_URL_ATTRS and attr_val is not None:
                raw_val = aval.strip()
                cleaned = re.sub(r"[\x00-\x20]+", "", raw_val).lower()
                if cleaned.startswith(("javascript:", "vbscript:")):
                    self._err(
                        "disallowed_url_scheme",
                        f"Disallowed URL scheme in <{t} {aname}={raw_val!r}>",
                    )
                    if t == "iframe" and aname == "src":
                        flagged_iframe_src_indices.add(idx)
                elif cleaned.startswith("data:"):
                    self._err(
                        "disallowed_data_uri",
                        f"Disallowed data: URI on <{t} {aname}>",
                    )
                    if t == "iframe" and aname == "src":
                        flagged_iframe_src_indices.add(idx)
                elif (
                    FILEBASE_TOKEN_RE.match(raw_val)
                    or WIKI_REF_PREFIX_RE.match(raw_val)
                    or CANVAS_OBJ_REF_RE.match(raw_val)
                ):
                    self.result.tokenized_urls.append(raw_val)
            elif aname == "srcset" and attr_val is not None:
                for cand in aval.split(","):
                    url_part = re.sub(
                        r"\s+\d+(?:\.\d+)?[wx]\s*$", "", cand.strip(), flags=re.IGNORECASE
                    )
                    cleaned_part = re.sub(r"[\x00-\x20]+", "", url_part).lower()
                    if cleaned_part.startswith(("javascript:", "vbscript:")):
                        self._err(
                            "disallowed_url_scheme",
                            f"Disallowed URL scheme in <{t} srcset={url_part!r}>",
                        )
                    elif cleaned_part.startswith("data:"):
                        self._err(
                            "disallowed_data_uri",
                            f"Disallowed data: URI in <{t} srcset>",
                        )
                    elif (
                        FILEBASE_TOKEN_RE.match(url_part)
                        or WIKI_REF_PREFIX_RE.match(url_part)
                        or CANVAS_OBJ_REF_RE.match(url_part)
                    ):
                        self.result.tokenized_urls.append(url_part)

            if aname == "style" and aval:
                self._check_inline_style(t, aval)

        if t == "iframe":
            self._check_iframe(attrs, flagged_src_indices=flagged_iframe_src_indices)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "head":
            self._in_head = False
        elif t == "body":
            self._in_body = False
        elif t == "title" and self._in_title:
            self._in_title = False
            self.result.head_title = "".join(self._title_chunks).strip()
            self._title_chunks = []

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_chunks.append(data)

    def _check_inline_style(self, tag: str, css_text: str) -> None:
        cleaned = _unescape_css(_CSS_COMMENT_STRIP_RE.sub("", css_text))
        if _CSS_DANGEROUS_VAL_RE.search(cleaned):
            self._err(
                "disallowed_css_property",
                f"Dangerous CSS value in <{tag} style=...>: {css_text!r}",
            )
        for um in _CSS_URL_ARG_RE.finditer(cleaned):
            raw_arg = (
                um.group(1)
                if um.group(1) is not None
                else (um.group(2) if um.group(2) is not None else (um.group(3) or ""))
            )
            norm_arg = re.sub(r"[\x00-\x20]+", "", raw_arg).lower()
            if norm_arg.startswith(("javascript:", "vbscript:", "data:")):
                self._err(
                    "disallowed_css_property",
                    f"Dangerous CSS url(...) scheme in <{tag} style=...>: {css_text!r}",
                )
        for decl in cleaned.split(";"):
            if ":" not in decl:
                continue
            prop_raw, val_raw = decl.split(":", 1)
            prop = prop_raw.strip().lower()
            base_prop = _CSS_VENDOR_PREFIX_RE.sub("", prop)
            val = val_raw.strip().lower()
            if (
                base_prop in CANVAS_DISALLOWED_CSS_PROPS
                or base_prop.startswith(CANVAS_DISALLOWED_CSS_PREFIXES)
            ):
                self._err(
                    "disallowed_css_property",
                    f"Disallowed Canvas inline CSS property {prop!r} on <{tag}>",
                )
            elif base_prop == "position" and re.match(
                r"^(?:fixed|(?:-webkit-)?sticky)(?:\s|!|$)", val
            ):
                self._err(
                    "disallowed_css_position",
                    f"Disallowed Canvas CSS position:{val!r} on <{tag}>",
                )

    def _check_iframe(
        self,
        attrs: list[tuple[str, str | None]],
        *,
        flagged_src_indices: set[int],
    ) -> None:
        first_map = _first_attr_map(attrs)
        if any(k.lower() == "srcdoc" for k, _ in attrs):
            self._err("disallowed_html_attr", "<iframe> attribute 'srcdoc' is stripped by Canvas")

        first_src = (first_map.get("src") or "").strip()
        if not first_src:
            self._err("invalid_iframe_src", "<iframe> missing non-empty src attribute")
        else:
            self.result.iframe_srcs.append(first_src)

        # Inspect ALL raw `src` and `sandbox` attributes so duplicates never mask a bad value
        for idx, (k, v) in enumerate(attrs):
            kl = k.lower()
            if kl == "src":
                src_val = (v or "").strip()
                if src_val and idx not in flagged_src_indices:
                    cleaned_src = re.sub(r"[\x00-\x20]+", "", src_val)
                    m = _URL_SCHEME_RE.match(cleaned_src)
                    if m and m.group(1).lower() not in {"http", "https"}:
                        self._err(
                            "invalid_iframe_src",
                            f"Disallowed <iframe> src scheme: {src_val!r}",
                        )
            elif kl == "sandbox":
                tokens = (v or "").strip().lower().split()
                if not tokens:
                    self._err(
                        "disallowed_iframe_sandbox",
                        "Empty <iframe> sandbox attribute blocks all scripts/forms",
                    )
                else:
                    for tok in tokens:
                        if tok in {
                            "allow-top-navigation",
                            "allow-top-navigation-to-custom-protocols",
                        } or tok not in CANVAS_ALLOWED_IFRAME_SANDBOX_TOKENS:
                            self._err(
                                "disallowed_iframe_sandbox",
                                f"Disallowed <iframe> sandbox token {tok!r}",
                            )


def check_canvas_html_allowlist(
    html_text: str,
    source_name: str = "<canvas html>",
    *,
    is_wiki_page: bool | None = None,
    allow_document_head: bool | None = None,
) -> CanvasHtmlCheckResult:
    """Validate HTML against Instructure Canvas `CanvasSanitize` allowlist rules.

    Allows `<title>` and `<meta>` inside `<head>` when `is_wiki_page=True` or
    `allow_document_head=True`, while banning `<script>`, `<style>`, `<link>`,
    body `<meta>`/`<title>`, event handlers, dangerous URL schemes, disallowed
    inline CSS properties/positions, and unsafe `<iframe>` sandbox tokens.
    """
    if allow_document_head is not None:
        head_ok = bool(allow_document_head)
    elif is_wiki_page is not None:
        head_ok = bool(is_wiki_page)
    else:
        head_ok = False
    parser = _CanvasAllowlistHTMLParser(source_name, allow_document_head=head_ok)
    parser.feed(html_text or "")
    parser.close()
    return parser.result


def _xml_local(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def _xml_ns(tag: str) -> str:
    return tag[1:].split("}", 1)[0] if tag.startswith("{") else ""


def _child_text(elem: ET.Element, local_name: str) -> str | None:
    for child in elem:
        if _xml_local(child.tag) == local_name:
            return (child.text or "").strip()
    return None


def _child_elem(elem: ET.Element, local_name: str) -> ET.Element | None:
    for child in elem:
        if _xml_local(child.tag) == local_name:
            return child
    return None


def inspect_imscc(
    zip_path: Path | str,
    *,
    expected_games: set[str] | None = None,
) -> ImsccReport:
    """Full 7-phase independent Canvas `.imscc` integrity, XSD/ID, ref & allowlist inspector."""
    path = Path(zip_path)
    errors: list[ImsccIssue] = []
    warnings: list[ImsccIssue] = []

    def add_err(code: str, location: str, message: str) -> None:
        errors.append(ImsccIssue(code=code, severity="error", location=location, message=message))

    def check_xs_id(val: str | None, *, doc_name: str, context: str, seen: set[str]) -> bool:
        if not val or not XS_ID_RE.match(val):
            add_err("invalid_xs_id", doc_name, f"Invalid xs:ID {val!r} on {context}")
            return False
        if val in seen:
            add_err("duplicate_xs_id", doc_name, f"Duplicate xs:ID {val!r} on {context}")
            return False
        seen.add(val)
        return True

    def make_report(**kwargs: Any) -> ImsccReport:
        return ImsccReport(
            zip_path=path,
            ok=(len(errors) == 0),
            errors=errors,
            warnings=warnings,
            **kwargs,
        )

    # Phase 1: ZIP container integrity & hygiene
    if not path.is_file() or not zipfile.is_zipfile(path):
        add_err("invalid_zip", str(path), "File does not exist or is not a valid ZIP archive")
        return make_report()

    try:
        zf = zipfile.ZipFile(path, "r")
    except (zipfile.BadZipFile, zlib.error, RuntimeError, EOFError) as exc:
        add_err("invalid_zip", str(path), f"Bad ZIP archive: {exc}")
        return make_report()

    with zf:
        try:
            bad_member = zf.testzip()
        except (zipfile.BadZipFile, zlib.error, RuntimeError, EOFError) as exc:
            add_err("corrupt_zip_crc", str(path), f"ZIP decompression/CRC error: {exc}")
        else:
            if bad_member is not None:
                add_err("corrupt_zip_crc", bad_member, f"CRC corruption in ZIP entry {bad_member!r}")

        infos = zf.infolist()
        seen_names: set[str] = set()
        zip_files: set[str] = set()
        for info in infos:
            fname = info.filename
            if fname in seen_names:
                add_err("duplicate_zip_entry", fname, f"Duplicate ZIP entry {fname!r}")
            seen_names.add(fname)
            if "\\" in fname:
                add_err("backslash_in_zip_path", fname, f"Backslash in ZIP path {fname!r}")
            if fname.startswith("/") or ".." in fname.split("/"):
                add_err("unsafe_zip_path", fname, f"Unsafe ZIP path {fname!r}")
            if any(ord(ch) > 127 for ch in fname) and (info.flag_bits & 0x800) == 0:
                add_err("non_utf8_zip_filename", fname, f"Non-ASCII filename without UTF-8 flag: {fname!r}")
            if not info.is_dir() and not fname.endswith("/"):
                zip_files.add(fname)

        entries = sorted(zip_files)
        nested = [p for p in entries if p != "imsmanifest.xml" and p.endswith("/imsmanifest.xml")]
        for npath in nested:
            add_err("nested_manifest", npath, f"Manifest nested inside subdirectory: {npath!r}")

        if "imsmanifest.xml" not in zip_files:
            add_err("missing_root_manifest", str(path), "Missing imsmanifest.xml at ZIP root")
            return make_report(entries=entries)

        def read_utf8(member: str) -> str | None:
            try:
                raw_bytes = zf.read(member)
            except (zipfile.BadZipFile, zlib.error, RuntimeError, EOFError) as exc:
                add_err(
                    "corrupt_zip_crc",
                    member,
                    f"Failed to decompress/read corrupt ZIP entry {member!r}: {exc}",
                )
                return None
            try:
                return raw_bytes.decode("utf-8")
            except UnicodeDecodeError as exc:
                add_err("invalid_utf8", member, f"Invalid UTF-8 encoding: {exc}")
                return None

        def parse_xml(member: str) -> ET.Element | None:
            text = read_utf8(member)
            if text is None:
                return None
            try:
                return ET.fromstring(text)
            except ET.ParseError as exc:
                add_err("xml_parse_error", member, f"Malformed XML: {exc}")
                return None

        # Phase 2: imsmanifest.xml
        schema: str | None = None
        schemaversion: str | None = None
        has_canvas_export_flag = False
        manifest_resource_ids: set[str] = set()
        wiki_res_by_id: dict[str, str] = {}
        wiki_res_by_path: dict[str, str] = {}
        web_resources: dict[str, str] = {}
        manifest_assignments: dict[str, dict[str, Any]] = {}
        org_item_refs: dict[str, str | None] = {}

        manifest_root = parse_xml("imsmanifest.xml")
        if manifest_root is not None:
            if _xml_local(manifest_root.tag) != "manifest":
                add_err("invalid_manifest_root", "imsmanifest.xml", f"Unexpected root tag {manifest_root.tag!r}")
            if _xml_ns(manifest_root.tag) not in VALID_CC_MANIFEST_NS:
                add_err("invalid_manifest_namespace", "imsmanifest.xml", f"Invalid CC namespace {_xml_ns(manifest_root.tag)!r}")

            manifest_ids: set[str] = set()
            check_xs_id(
                manifest_root.attrib.get("identifier"),
                doc_name="imsmanifest.xml",
                context="<manifest>",
                seen=manifest_ids,
            )

            meta_el = _child_elem(manifest_root, "metadata")
            if meta_el is not None:
                schema = _child_text(meta_el, "schema")
                schemaversion = _child_text(meta_el, "schemaversion")
            if not schema or not CANVAS_SCHEMA_RE.search(schema):
                add_err("invalid_cc_schema", "imsmanifest.xml", f"Invalid <schema>: {schema!r}")
            if schemaversion not in VALID_CC_VERSIONS:
                add_err("invalid_cc_schemaversion", "imsmanifest.xml", f"Invalid <schemaversion>: {schemaversion!r}")

            found_canvas_export_res = False
            resources_el = _child_elem(manifest_root, "resources")
            if resources_el is not None:
                for res in resources_el:
                    if _xml_local(res.tag) != "resource":
                        continue
                    res_id = (res.attrib.get("identifier") or "").strip()
                    check_xs_id(
                        res_id,
                        doc_name="imsmanifest.xml",
                        context="<resource>",
                        seen=manifest_ids,
                    )
                    if res_id:
                        manifest_resource_ids.add(res_id)

                    res_type = (res.attrib.get("type") or "").strip()
                    res_href = (res.attrib.get("href") or "").strip()
                    file_hrefs = [
                        (c.attrib.get("href") or "").strip()
                        for c in res
                        if _xml_local(c.tag) == "file"
                    ]

                    def _check_local_href(href: str, label: str) -> None:
                        if not href or href.lower().startswith(("http://", "https://")):
                            return
                        if "\\" in href or href.startswith("/"):
                            add_err("missing_manifest_file", "imsmanifest.xml", f"Invalid {label} href {href!r}")
                            return
                        if href not in zip_files and urllib.parse.unquote(href) not in zip_files:
                            add_err("missing_manifest_file", "imsmanifest.xml", f"Missing file referenced by {label}: {href!r}")

                    _check_local_href(res_href, f"resource[{res_id}]")
                    for fh in file_hrefs:
                        _check_local_href(fh, f"resource[{res_id}]/file")

                    if res_href == "course_settings/canvas_export.txt":
                        found_canvas_export_res = True

                    is_course_settings = (
                        res_href == "course_settings/canvas_export.txt"
                        or res_href.startswith("course_settings/")
                        or any(fh.startswith("course_settings/") for fh in file_hrefs)
                    )
                    if is_course_settings:
                        continue

                    if res_type == "webcontent":
                        wiki_candidates = [
                            p for p in ([res_href] + file_hrefs) if p.startswith("wiki_content/")
                        ]
                        web_candidates = [
                            p for p in ([res_href] + file_hrefs) if p.startswith("web_resources/")
                        ]
                        if wiki_candidates:
                            wpath = wiki_candidates[0]
                            wiki_res_by_id[res_id] = wpath
                            wiki_res_by_path[wpath] = res_id
                        elif web_candidates:
                            web_resources[res_id] = web_candidates[0]
                    elif res_type.endswith("learning-application-resource"):
                        settings_files = [
                            f for f in file_hrefs if f.endswith("assignment_settings.xml")
                        ]
                        html_files = [
                            f for f in ([res_href] + file_hrefs) if f.endswith((".html", ".htm"))
                        ]
                        if not settings_files or settings_files[0] not in zip_files:
                            add_err(
                                "missing_assignment_settings",
                                "imsmanifest.xml",
                                f"Assignment resource {res_id!r} missing assignment_settings.xml",
                            )
                        if not html_files or html_files[0] not in zip_files:
                            add_err(
                                "missing_assignment_html",
                                "imsmanifest.xml",
                                f"Assignment resource {res_id!r} missing assignment HTML",
                            )
                        manifest_assignments[res_id] = {
                            "html_path": html_files[0] if html_files else None,
                            "settings_path": settings_files[0] if settings_files else None,
                        }

            if not found_canvas_export_res:
                add_err(
                    "missing_canvas_export_resource",
                    "imsmanifest.xml",
                    'Missing <resource href="course_settings/canvas_export.txt"> selector',
                )
            if "course_settings/canvas_export.txt" not in zip_files:
                add_err(
                    "missing_canvas_export_file",
                    "course_settings/canvas_export.txt",
                    "Missing physical course_settings/canvas_export.txt file in ZIP",
                )
            has_canvas_export_flag = (
                found_canvas_export_res and "course_settings/canvas_export.txt" in zip_files
            )

            orgs_el = _child_elem(manifest_root, "organizations")
            org_el = _child_elem(orgs_el, "organization") if orgs_el is not None else None
            if org_el is None:
                add_err("missing_organization", "imsmanifest.xml", "Missing <organizations>/<organization>")
            else:
                check_xs_id(
                    org_el.attrib.get("identifier"),
                    doc_name="imsmanifest.xml",
                    context="<organization>",
                    seen=manifest_ids,
                )
                found_lm = False

                def _walk_items(parent: ET.Element) -> None:
                    nonlocal found_lm
                    for ch in parent:
                        if _xml_local(ch.tag) != "item":
                            continue
                        iid = (ch.attrib.get("identifier") or "").strip()
                        if iid == "LearningModules":
                            found_lm = True
                        check_xs_id(
                            iid,
                            doc_name="imsmanifest.xml",
                            context="<item>",
                            seen=manifest_ids,
                        )
                        iref = ch.attrib.get("identifierref")
                        org_item_refs[iid] = iref
                        if iref is not None:
                            if not XS_ID_RE.match(iref):
                                add_err(
                                    "invalid_xs_id",
                                    "imsmanifest.xml",
                                    f"Invalid identifierref {iref!r} on item {iid!r}",
                                )
                            if iref not in manifest_resource_ids:
                                add_err(
                                    "broken_manifest_identifierref",
                                    "imsmanifest.xml",
                                    f"Item {iid!r} references missing resource {iref!r}",
                                )
                        _walk_items(ch)

                _walk_items(org_el)
                if not found_lm:
                    add_err(
                        "missing_learning_modules_root",
                        "imsmanifest.xml",
                        'Missing <item identifier="LearningModules"> root',
                    )

        # Phase 3: course_settings/*.xml
        course_title: str | None = None
        course_locale: str | None = None
        default_view: str | None = None
        assignment_groups: dict[str, str] = {}
        modules: list[dict[str, Any]] = []

        if "course_settings/course_settings.xml" not in zip_files:
            add_err(
                "missing_course_settings",
                "course_settings/course_settings.xml",
                "Missing course_settings/course_settings.xml",
            )
        else:
            cs_root = parse_xml("course_settings/course_settings.xml")
            if cs_root is not None:
                if _xml_local(cs_root.tag) != "course" or _xml_ns(cs_root.tag) != CANVAS_CC_NS:
                    add_err(
                        "invalid_course_settings_root",
                        "course_settings/course_settings.xml",
                        f"Expected {{{CANVAS_CC_NS}}}course, got {cs_root.tag!r}",
                    )
                check_xs_id(
                    cs_root.attrib.get("identifier"),
                    doc_name="course_settings/course_settings.xml",
                    context="<course>",
                    seen=set(),
                )
                course_title = _child_text(cs_root, "title")
                course_locale = _child_text(cs_root, "locale")
                default_view = _child_text(cs_root, "default_view")
                if default_view and default_view not in VALID_COURSE_DEFAULT_VIEWS:
                    add_err(
                        "invalid_default_view",
                        "course_settings/course_settings.xml",
                        f"Invalid default_view {default_view!r}",
                    )

        if "course_settings/assignment_groups.xml" in zip_files:
            ag_root = parse_xml("course_settings/assignment_groups.xml")
            if ag_root is not None:
                if _xml_local(ag_root.tag) != "assignmentGroups" or _xml_ns(ag_root.tag) != CANVAS_CC_NS:
                    add_err(
                        "invalid_assignment_groups_root",
                        "course_settings/assignment_groups.xml",
                        f"Expected {{{CANVAS_CC_NS}}}assignmentGroups, got {ag_root.tag!r}",
                    )
                ag_ids: set[str] = set()
                for grp in ag_root:
                    if _xml_local(grp.tag) != "assignmentGroup":
                        continue
                    gid = (grp.attrib.get("identifier") or "").strip()
                    check_xs_id(
                        gid,
                        doc_name="course_settings/assignment_groups.xml",
                        context="<assignmentGroup>",
                        seen=ag_ids,
                    )
                    if gid:
                        assignment_groups[gid] = _child_text(grp, "title") or ""
        elif manifest_assignments:
            add_err(
                "missing_assignment_groups",
                "course_settings/assignment_groups.xml",
                "Missing course_settings/assignment_groups.xml while assignments exist",
            )

        if "course_settings/files_meta.xml" in zip_files:
            fm_root = parse_xml("course_settings/files_meta.xml")
            if fm_root is not None:
                if _xml_local(fm_root.tag) != "fileMeta" or _xml_ns(fm_root.tag) != CANVAS_CC_NS:
                    add_err(
                        "invalid_files_meta_root",
                        "course_settings/files_meta.xml",
                        f"Expected {{{CANVAS_CC_NS}}}fileMeta, got {fm_root.tag!r}",
                    )
                folders_el = _child_elem(fm_root, "folders")
                if folders_el is not None:
                    for folder in folders_el:
                        if _xml_local(folder.tag) != "folder":
                            continue
                        fpath = (folder.attrib.get("path") or "").strip()
                        if (
                            fpath.lower() == "web_resources"
                            or fpath.lower().startswith("web_resources/")
                            or fpath.startswith("/")
                            or "\\" in fpath
                            or ".." in fpath.split("/")
                        ):
                            add_err(
                                "invalid_files_meta_path",
                                "course_settings/files_meta.xml",
                                f"Folder path must be relative to web_resources/ without prefix: {fpath!r}",
                            )
                files_el = _child_elem(fm_root, "files")
                if files_el is not None:
                    fm_ids: set[str] = set()
                    for f_el in files_el:
                        if _xml_local(f_el.tag) != "file":
                            continue
                        fid = (f_el.attrib.get("identifier") or "").strip()
                        check_xs_id(
                            fid,
                            doc_name="course_settings/files_meta.xml",
                            context="<file>",
                            seen=fm_ids,
                        )
                        if fid not in web_resources:
                            add_err(
                                "broken_files_meta_ref",
                                "course_settings/files_meta.xml",
                                f"files_meta <file identifier={fid!r}> does not match a web_resources/ manifest entry",
                            )

        if "course_settings/context.xml" in zip_files:
            ctx_root = parse_xml("course_settings/context.xml")
            if ctx_root is not None:
                if _xml_local(ctx_root.tag) != "context_info" or _xml_ns(ctx_root.tag) != CANVAS_CC_NS:
                    add_err(
                        "invalid_context_root",
                        "course_settings/context.xml",
                        f"Expected {{{CANVAS_CC_NS}}}context_info, got {ctx_root.tag!r}",
                    )

        if "course_settings/module_meta.xml" not in zip_files:
            add_err(
                "missing_module_meta",
                "course_settings/module_meta.xml",
                "Missing course_settings/module_meta.xml",
            )
        else:
            mm_root = parse_xml("course_settings/module_meta.xml")
            if mm_root is not None:
                if _xml_local(mm_root.tag) != "modules" or _xml_ns(mm_root.tag) != CANVAS_CC_NS:
                    add_err(
                        "invalid_module_meta_root",
                        "course_settings/module_meta.xml",
                        f"Expected {{{CANVAS_CC_NS}}}modules, got {mm_root.tag!r}",
                    )
                mm_ids: set[str] = set()
                module_ids: set[str] = set()
                mod_elems = [c for c in mm_root if _xml_local(c.tag) == "module"]
                for mod in mod_elems:
                    mid = (mod.attrib.get("identifier") or "").strip()
                    check_xs_id(
                        mid,
                        doc_name="course_settings/module_meta.xml",
                        context="<module>",
                        seen=mm_ids,
                    )
                    if mid:
                        module_ids.add(mid)
                    m_state = _child_text(mod, "workflow_state")
                    if m_state and m_state not in VALID_MODULE_WORKFLOW_STATES:
                        add_err(
                            "invalid_workflow_state",
                            "course_settings/module_meta.xml",
                            f"Invalid module workflow_state {m_state!r} on {mid!r}",
                        )

                for mod in mod_elems:
                    mid = (mod.attrib.get("identifier") or "").strip()
                    prereqs_el = _child_elem(mod, "prerequisites")
                    if prereqs_el is not None:
                        for pr in prereqs_el:
                            if _xml_local(pr.tag) != "prerequisite":
                                continue
                            pref = _child_text(pr, "identifierref") or ""
                            if pref not in module_ids:
                                add_err(
                                    "broken_module_prerequisite",
                                    "course_settings/module_meta.xml",
                                    f"Module {mid!r} prerequisite {pref!r} not found",
                                )

                    items_list: list[dict[str, Any]] = []
                    items_el = _child_elem(mod, "items")
                    if items_el is not None:
                        for item in items_el:
                            if _xml_local(item.tag) != "item":
                                continue
                            iid = (item.attrib.get("identifier") or "").strip()
                            check_xs_id(
                                iid,
                                doc_name="course_settings/module_meta.xml",
                                context="<item>",
                                seen=mm_ids,
                            )
                            ctype = _child_text(item, "content_type") or ""
                            ititle = _child_text(item, "title") or ""
                            istate = _child_text(item, "workflow_state")
                            ref_el = _child_elem(item, "identifierref")
                            ref_val = (ref_el.text or "").strip() if ref_el is not None else ""

                            if ctype not in VALID_MODULE_CONTENT_TYPES:
                                add_err(
                                    "invalid_module_content_type",
                                    "course_settings/module_meta.xml",
                                    f"Invalid content_type {ctype!r} on item {iid!r}",
                                )
                            if istate and istate not in VALID_MODULE_WORKFLOW_STATES:
                                add_err(
                                    "invalid_workflow_state",
                                    "course_settings/module_meta.xml",
                                    f"Invalid item workflow_state {istate!r} on {iid!r}",
                                )

                            if ctype == "ContextModuleSubHeader":
                                if ref_el is not None:
                                    add_err(
                                        "subheader_with_identifierref",
                                        "course_settings/module_meta.xml",
                                        f"ContextModuleSubHeader {iid!r} must omit <identifierref>",
                                    )
                                if iid in org_item_refs and org_item_refs[iid] is not None:
                                    add_err(
                                        "subheader_with_identifierref",
                                        "imsmanifest.xml",
                                        f"ContextModuleSubHeader {iid!r} must omit identifierref in manifest",
                                    )
                            elif ctype in {"WikiPage", "Assignment", "Attachment"}:
                                if ref_el is None or not ref_val:
                                    add_err(
                                        "missing_module_item_ref",
                                        "course_settings/module_meta.xml",
                                        f"{ctype} item {iid!r} missing <identifierref>",
                                    )
                                else:
                                    if not XS_ID_RE.match(ref_val):
                                        add_err(
                                            "invalid_xs_id",
                                            "course_settings/module_meta.xml",
                                            f"Invalid identifierref {ref_val!r} on {iid!r}",
                                        )
                                    if ref_val not in manifest_resource_ids:
                                        add_err(
                                            "broken_module_item_ref",
                                            "course_settings/module_meta.xml",
                                            f"{ctype} item {iid!r} points to missing resource {ref_val!r}",
                                        )
                                    elif ctype == "WikiPage" and ref_val not in wiki_res_by_id:
                                        add_err(
                                            "broken_module_item_ref",
                                            "course_settings/module_meta.xml",
                                            f"WikiPage item {iid!r} ref {ref_val!r} is not a wiki resource",
                                        )
                                    elif ctype == "Assignment" and ref_val not in manifest_assignments:
                                        add_err(
                                            "broken_module_item_ref",
                                            "course_settings/module_meta.xml",
                                            f"Assignment item {iid!r} ref {ref_val!r} is not an assignment resource",
                                        )
                                    elif ctype == "Attachment" and ref_val not in web_resources:
                                        add_err(
                                            "broken_module_item_ref",
                                            "course_settings/module_meta.xml",
                                            f"Attachment item {iid!r} ref {ref_val!r} is not a web_resources entry",
                                        )
                            elif ctype == "ExternalUrl":
                                if ref_val:
                                    if not XS_ID_RE.match(ref_val):
                                        add_err("invalid_xs_id", "course_settings/module_meta.xml", f"Invalid ref {ref_val!r}")
                                    elif ref_val not in manifest_resource_ids:
                                        add_err("broken_module_item_ref", "course_settings/module_meta.xml", f"Missing ExternalUrl ref {ref_val!r}")
                                else:
                                    ext_url = _child_text(item, "url") or ""
                                    if not ext_url.lower().startswith(("http://", "https://")):
                                        add_err("missing_module_item_ref", "course_settings/module_meta.xml", f"ExternalUrl item {iid!r} missing valid <url>")
                            elif ref_val:
                                if not XS_ID_RE.match(ref_val):
                                    add_err("invalid_xs_id", "course_settings/module_meta.xml", f"Invalid ref {ref_val!r}")
                                elif ref_val not in manifest_resource_ids:
                                    add_err("broken_module_item_ref", "course_settings/module_meta.xml", f"Missing ref {ref_val!r}")

                            items_list.append(
                                {
                                    "identifier": iid,
                                    "content_type": ctype,
                                    "title": ititle,
                                    "workflow_state": istate,
                                    "identifierref": ref_val or None,
                                }
                            )

                    modules.append(
                        {
                            "identifier": mid,
                            "title": _child_text(mod, "title") or "",
                            "workflow_state": _child_text(mod, "workflow_state") or "",
                            "items": items_list,
                        }
                    )

        # Phase 4: Assignment settings cross-checks
        assignments: dict[str, dict[str, Any]] = {}
        registered_settings = {
            info["settings_path"]
            for info in manifest_assignments.values()
            if info.get("settings_path")
        }
        for zpath in entries:
            if zpath.endswith("/assignment_settings.xml") and zpath not in registered_settings:
                add_err(
                    "orphan_assignment_settings",
                    zpath,
                    f"Unregistered assignment_settings.xml in archive: {zpath!r}",
                )

        for asg_id, ainfo in manifest_assignments.items():
            spath = ainfo.get("settings_path")
            hpath = ainfo.get("html_path")
            entry: dict[str, Any] = {
                "title": None,
                "html_path": hpath,
                "settings_path": spath,
                "group_ref": None,
                "workflow_state": None,
                "submission_types": None,
                "points_possible": None,
                "grading_type": None,
            }
            if spath and spath in zip_files:
                aroot = parse_xml(spath)
                if aroot is not None:
                    if _xml_local(aroot.tag) != "assignment" or _xml_ns(aroot.tag) != CANVAS_CC_NS:
                        add_err(
                            "invalid_assignment_root",
                            spath,
                            f"Expected {{{CANVAS_CC_NS}}}assignment, got {aroot.tag!r}",
                        )
                    aid_attr = (aroot.attrib.get("identifier") or "").strip()
                    check_xs_id(aid_attr, doc_name=spath, context="<assignment>", seen=set())
                    if aid_attr != asg_id:
                        add_err(
                            "assignment_id_mismatch",
                            spath,
                            f"Assignment identifier {aid_attr!r} != manifest resource {asg_id!r}",
                        )
                    awf = _child_text(aroot, "workflow_state")
                    if awf and awf not in VALID_ASSIGNMENT_WORKFLOW_STATES:
                        add_err(
                            "invalid_workflow_state",
                            spath,
                            f"Invalid assignment workflow_state {awf!r} (expected published/unpublished)",
                        )
                    grp_ref = _child_text(aroot, "assignment_group_identifierref") or ""
                    if not grp_ref or not XS_ID_RE.match(grp_ref) or grp_ref not in assignment_groups:
                        add_err(
                            "broken_assignment_group_ref",
                            spath,
                            f"Assignment {asg_id!r} references missing assignment group {grp_ref!r}",
                        )
                    entry.update(
                        {
                            "title": _child_text(aroot, "title"),
                            "group_ref": grp_ref,
                            "workflow_state": awf,
                            "submission_types": _child_text(aroot, "submission_types"),
                            "points_possible": _child_text(aroot, "points_possible"),
                            "grading_type": _child_text(aroot, "grading_type"),
                        }
                    )
            assignments[asg_id] = entry

        # Phase 5 & Phase 6: Wiki & Assignment HTML allowlist + link extraction
        wiki_pages: dict[str, dict[str, Any]] = {}
        iframe_srcs: list[tuple[str, str]] = []
        extracted_tokens: list[tuple[str, str]] = []

        wiki_files = sorted(
            p for p in entries if p.startswith("wiki_content/") and p.endswith((".html", ".htm"))
        )
        for wpath in wiki_files:
            if wpath not in wiki_res_by_path:
                add_err(
                    "unregistered_wiki_page",
                    wpath,
                    f"Wiki HTML file not registered in imsmanifest.xml: {wpath!r}",
                )

        wiki_meta_ids: set[str] = set()
        for wpath in wiki_files:
            html_str = read_utf8(wpath)
            if html_str is None:
                continue
            chk = check_canvas_html_allowlist(html_str, wpath, is_wiki_page=True)
            errors.extend(chk.issues)
            for isrc in chk.iframe_srcs:
                iframe_srcs.append((wpath, isrc))
            for tok in chk.tokenized_urls:
                extracted_tokens.append((wpath, tok))

            meta_id = chk.head_meta.get("identifier", "").strip()
            check_xs_id(meta_id, doc_name=wpath, context='<meta name="identifier">', seen=wiki_meta_ids)
            expected_wid = wiki_res_by_path.get(wpath)
            if expected_wid and meta_id != expected_wid:
                add_err(
                    "wiki_identifier_mismatch",
                    wpath,
                    f'<meta name="identifier"> {meta_id!r} != manifest resource {expected_wid!r}',
                )
            if not chk.head_title:
                add_err("missing_wiki_title", wpath, "Wiki page missing non-empty <title>")
            wwf = chk.head_meta.get("workflow_state", "").strip()
            if wwf and wwf not in VALID_WIKI_WORKFLOW_STATES:
                add_err(
                    "invalid_workflow_state",
                    wpath,
                    f"Invalid wiki workflow_state {wwf!r}",
                )
            slug = Path(wpath).stem
            wiki_pages[meta_id or wpath] = {
                "path": wpath,
                "slug": slug,
                "title": chk.head_title,
                "workflow_state": wwf or None,
                "front_page": chk.head_meta.get("front_page", "").lower() == "true",
                "editing_roles": chk.head_meta.get("editing_roles"),
            }

        html_docs_to_check: list[str] = []
        for ainfo in assignments.values():
            hpath = ainfo.get("html_path")
            if hpath and hpath in zip_files:
                html_docs_to_check.append(hpath)
        if "course_settings/syllabus.html" in zip_files:
            html_docs_to_check.append("course_settings/syllabus.html")

        for hpath in sorted(set(html_docs_to_check)):
            html_str = read_utf8(hpath)
            if html_str is None:
                continue
            chk = check_canvas_html_allowlist(html_str, hpath, allow_document_head=True)
            errors.extend(chk.issues)
            for isrc in chk.iframe_srcs:
                iframe_srcs.append((hpath, isrc))
            for tok in chk.tokenized_urls:
                extracted_tokens.append((hpath, tok))

        # Resolve Canvas link tokens
        filebase_links: list[tuple[str, str, str]] = []
        wiki_links: list[tuple[str, str, str]] = []
        registered_web_paths = set(web_resources.values())

        for src_path, raw_url in extracted_tokens:
            fm = FILEBASE_TOKEN_RE.match(raw_url)
            if fm:
                rest = fm.group(1)
                if not rest:
                    add_err("broken_filebase_link", src_path, f"Empty $IMS-CC-FILEBASE$ link: {raw_url!r}")
                    continue
                raw_path = urllib.parse.urlsplit(rest).path
                rel_path = urllib.parse.unquote(raw_path).lstrip("/")
                if (
                    not rel_path
                    or ".." in rel_path.split("/")
                    or "\\" in rel_path
                    or rel_path.lower().startswith("web_resources/")
                ):
                    add_err("broken_filebase_link", src_path, f"Invalid $IMS-CC-FILEBASE$ path: {raw_url!r}")
                    continue
                target_zip = f"web_resources/{rel_path}"
                filebase_links.append((src_path, raw_url, target_zip))
                if target_zip not in zip_files or target_zip not in registered_web_paths:
                    add_err(
                        "broken_filebase_link",
                        src_path,
                        f"$IMS-CC-FILEBASE$ target {target_zip!r} missing or unregistered",
                    )
                continue

            if WIKI_REF_PREFIX_RE.match(raw_url):
                wm = WIKI_REF_VALID_RE.match(raw_url)
                if not wm:
                    add_err("broken_wiki_reference", src_path, f"Malformed $WIKI_REFERENCE$: {raw_url!r}")
                    continue
                slug = urllib.parse.unquote(wm.group(1)).strip("/")
                target_zip = f"wiki_content/{slug}.html"
                wiki_links.append((src_path, raw_url, target_zip))
                if target_zip not in zip_files:
                    add_err(
                        "broken_wiki_reference",
                        src_path,
                        f"$WIKI_REFERENCE$ target {target_zip!r} not found in archive",
                    )
                continue

            om = CANVAS_OBJ_REF_RE.match(raw_url)
            if om:
                kind, obj_id = om.group(1).lower(), om.group(2)
                if kind == "assignments" and obj_id not in assignments:
                    add_err("broken_object_reference", src_path, f"Missing assignment {obj_id!r} in {raw_url!r}")
                elif kind == "attachments" and obj_id not in web_resources:
                    add_err("broken_object_reference", src_path, f"Missing attachment {obj_id!r} in {raw_url!r}")

        # Phase 7: web_resources registration, zero-CDN offline games scan, optional inventory
        web_res_files = sorted(p for p in entries if p.startswith("web_resources/"))
        for wr_path in web_res_files:
            if wr_path not in registered_web_paths:
                add_err(
                    "unregistered_web_resource",
                    wr_path,
                    f"web_resources file not registered in imsmanifest.xml: {wr_path!r}",
                )

        bundled_games = sorted(
            p for p in web_res_files if p.startswith("web_resources/games/") and p.endswith(".html")
        )
        for game_path in bundled_games:
            game_html = read_utf8(game_path)
            if game_html is None:
                continue
            ext_refs = find_external_asset_refs_in_html(
                game_html, game_path, allow_relative_local=False
            )
            for finding in ext_refs:
                add_err("external_asset_in_game", game_path, finding)

        if expected_games is not None:
            actual_set = set(bundled_games)
            for missing_game in sorted(expected_games - actual_set):
                add_err(
                    "missing_expected_game",
                    missing_game,
                    f"Expected bundled game missing from archive: {missing_game!r}",
                )
            for extra_game in sorted(actual_set - expected_games):
                add_err(
                    "unexpected_bundled_game",
                    extra_game,
                    f"Unexpected extra bundled game in archive: {extra_game!r}",
                )

    return make_report(
        entries=entries,
        schema=schema,
        schemaversion=schemaversion,
        has_canvas_export_flag=has_canvas_export_flag,
        course_title=course_title,
        course_locale=course_locale,
        default_view=default_view,
        modules=modules,
        assignment_groups=assignment_groups,
        assignments=assignments,
        wiki_pages=wiki_pages,
        web_resources=web_resources,
        bundled_games=bundled_games,
        iframe_srcs=iframe_srcs,
        filebase_links=filebase_links,
        wiki_links=wiki_links,
        manifest_resource_ids=manifest_resource_ids,
    )


def expected_imscc_games(level: int | None = None) -> set[str]:
    """Return expected `web_resources/games/*.html` set (20 for master, 5 for level 1..4)."""
    if level is None:
        return {f"web_resources/{path}" for path in GAME_PATHS.values()}
    if isinstance(level, bool) or not isinstance(level, int) or level not in LEVELS:
        raise ValueError(f"Invalid MBO level: {level!r}")
    return {f"web_resources/{GAME_PATHS[(level, w)]}" for w in WEEKS}


def run_validate_imscc_cli(
    target_path: Path | str,
    root: Path | None = None,
    *,
    timeout: int = 60,
) -> subprocess.CompletedProcess[str]:
    """Invoke `python3 <root>/scripts/validate_imscc.py <target_path>`."""
    proj_root = (root or get_project_root()).resolve()
    script = proj_root / "scripts" / "validate_imscc.py"
    return subprocess.run(
        [sys.executable, str(script), str(target_path)],
        cwd=str(proj_root),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


SYNTHETIC_IMSCC_MUTATIONS: tuple[str, ...] = (
    "missing_canvas_export",
    "bad_xs_id",
    "disallowed_script_in_wiki",
    "disallowed_css_in_wiki",
    "broken_filebase_link",
    "broken_wiki_reference",
    "external_cdn_in_game",
    "subheader_with_ref",
    "bad_files_meta_prefix",
    "missing_assignment_settings",
    "nested_manifest",
    "bad_iframe_sandbox",
    "dangling_assignment_group_ref",
    "disallowed_event_handler_in_wiki",
    "malformed_xml",
    "duplicate_xs_id",
)


def create_synthetic_imscc(
    out_path: Path | str,
    *,
    mutation: str | None = None,
    base_url: str = "https://meuwsene-rocva.github.io/Cyber-awareness",
) -> Path:
    """Create a minimal spec-compliant (or surgically mutated) `.imscc` archive."""
    if mutation is not None and mutation not in SYNTHETIC_IMSCC_MUTATIONS:
        raise ValueError(
            f"Unknown mutation {mutation!r}; expected one of {SYNTHETIC_IMSCC_MUTATIONS}"
        )

    manifest_id = "i00000000000000000000000000000001"
    course_id = "i00000000000000000000000000000002"
    cs_res_id = "i00000000000000000000000000000003"
    mod1_id = "i00000000000000000000000000000010"
    subhdr_id = "i00000000000000000000000000000011"
    item_w1_id = "i00000000000000000000000000000012"
    item_w2_id = "i00000000000000000000000000000013"
    item_asg_id = "i00000000000000000000000000000014"
    wiki1_id = "i00000000000000000000000000000021"
    wiki2_id = "i00000000000000000000000000000022"
    asg1_id = "g00000000000000000000000000000031"
    group1_id = "i00000000000000000000000000000041"
    game1_id = "i00000000000000000000000000000051"

    asg_html_path = f"{asg1_id}/week-1-phishing-n1.html"
    asg_settings_path = f"{asg1_id}/assignment_settings.xml"

    files: dict[str, str] = {
        "imsmanifest.xml": f"""<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="{manifest_id}"
          xmlns="http://www.imsglobal.org/xsd/imsccv1p1/imscp_v1p1"
          xmlns:lom="http://ltsc.ieee.org/xsd/imsccv1p1/LOM/resource"
          xmlns:lomimscc="http://ltsc.ieee.org/xsd/imsccv1p1/LOM/manifest"
          xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <metadata>
    <schema>IMS Common Cartridge</schema>
    <schemaversion>1.1.0</schemaversion>
    <lomimscc:lom>
      <lomimscc:general>
        <lomimscc:title>
          <lomimscc:string language="nl">Cyber Awareness MBO — Testcursus</lomimscc:string>
        </lomimscc:title>
      </lomimscc:general>
    </lomimscc:lom>
  </metadata>
  <organizations>
    <organization identifier="org_1" structure="rooted-hierarchy">
      <item identifier="LearningModules">
        <item identifier="{mod1_id}">
          <title>Week 1 — Phishing, Smishing &amp; Quishing</title>
          <item identifier="{subhdr_id}">
            <title>Start en uitleg</title>
          </item>
          <item identifier="{item_w1_id}" identifierref="{wiki1_id}">
            <title>Welkom en start</title>
          </item>
          <item identifier="{item_w2_id}" identifierref="{wiki2_id}">
            <title>Week 1 Les &amp; Uitleg (MBO 1)</title>
          </item>
          <item identifier="{item_asg_id}" identifierref="{asg1_id}">
            <title>Praktijkgame Week 1 (MBO 1)</title>
          </item>
        </item>
      </item>
    </organization>
  </organizations>
  <resources>
    <resource identifier="{cs_res_id}" type="associatedcontent/imscc_xmlv1p1/learning-application-resource" href="course_settings/canvas_export.txt">
      <file href="course_settings/canvas_export.txt"/>
      <file href="course_settings/course_settings.xml"/>
      <file href="course_settings/module_meta.xml"/>
      <file href="course_settings/assignment_groups.xml"/>
      <file href="course_settings/files_meta.xml"/>
      <file href="course_settings/context.xml"/>
    </resource>
    <resource identifier="{wiki1_id}" type="webcontent" href="wiki_content/welkom-en-start.html">
      <file href="wiki_content/welkom-en-start.html"/>
    </resource>
    <resource identifier="{wiki2_id}" type="webcontent" href="wiki_content/n1-week-1-les.html">
      <file href="wiki_content/n1-week-1-les.html"/>
    </resource>
    <resource identifier="{asg1_id}" type="associatedcontent/imscc_xmlv1p1/learning-application-resource" href="{asg_html_path}">
      <file href="{asg_html_path}"/>
      <file href="{asg_settings_path}"/>
    </resource>
    <resource identifier="{game1_id}" type="webcontent" href="web_resources/games/n1-w1-phishing.html">
      <file href="web_resources/games/n1-w1-phishing.html"/>
    </resource>
  </resources>
</manifest>
""",
        "course_settings/canvas_export.txt": "ROCvA Westpoort Cyber Awareness Canvas Cartridge Export\n",
        "course_settings/course_settings.xml": f"""<?xml version="1.0" encoding="UTF-8"?>
<course identifier="{course_id}" xmlns="{CANVAS_CC_NS}">
  <title>Cyber Awareness MBO — Testcursus</title>
  <course_code>ROCVA-CYBER-TEST</course_code>
  <default_view>wiki</default_view>
  <locale>nl</locale>
  <time_zone>Europe/Amsterdam</time_zone>
  <license>cc_by_nc_sa</license>
  <allow_student_wiki_edits>false</allow_student_wiki_edits>
  <is_public>false</is_public>
</course>
""",
        "course_settings/module_meta.xml": f"""<?xml version="1.0" encoding="UTF-8"?>
<modules xmlns="{CANVAS_CC_NS}">
  <module identifier="{mod1_id}">
    <title>Week 1 — Phishing, Smishing &amp; Quishing</title>
    <workflow_state>active</workflow_state>
    <position>1</position>
    <items>
      <item identifier="{subhdr_id}">
        <content_type>ContextModuleSubHeader</content_type>
        <workflow_state>active</workflow_state>
        <title>Start en uitleg</title>
        <position>1</position>
      </item>
      <item identifier="{item_w1_id}">
        <content_type>WikiPage</content_type>
        <workflow_state>active</workflow_state>
        <title>Welkom en start</title>
        <identifierref>{wiki1_id}</identifierref>
        <position>2</position>
      </item>
      <item identifier="{item_w2_id}">
        <content_type>WikiPage</content_type>
        <workflow_state>active</workflow_state>
        <title>Week 1 Les &amp; Uitleg (MBO 1)</title>
        <identifierref>{wiki2_id}</identifierref>
        <position>3</position>
      </item>
      <item identifier="{item_asg_id}">
        <content_type>Assignment</content_type>
        <workflow_state>active</workflow_state>
        <title>Praktijkgame Week 1 (MBO 1)</title>
        <identifierref>{asg1_id}</identifierref>
        <position>4</position>
      </item>
    </items>
  </module>
</modules>
""",
        "course_settings/assignment_groups.xml": f"""<?xml version="1.0" encoding="UTF-8"?>
<assignmentGroups xmlns="{CANVAS_CC_NS}">
  <assignmentGroup identifier="{group1_id}">
    <title>Praktijkgames</title>
    <position>1</position>
    <group_weight>100.0</group_weight>
  </assignmentGroup>
</assignmentGroups>
""",
        "course_settings/files_meta.xml": f"""<?xml version="1.0" encoding="UTF-8"?>
<fileMeta xmlns="{CANVAS_CC_NS}">
  <folders>
    <folder path="games"/>
  </folders>
  <files>
    <file identifier="{game1_id}">
      <display_name>n1-w1-phishing.html</display_name>
      <hidden>false</hidden>
      <locked>false</locked>
    </file>
  </files>
</fileMeta>
""",
        "course_settings/context.xml": f"""<?xml version="1.0" encoding="UTF-8"?>
<context_info xmlns="{CANVAS_CC_NS}">
  <course_id>{course_id}</course_id>
  <course_name>Cyber Awareness MBO — Testcursus</course_name>
  <root_account_id>1</root_account_id>
  <root_account_uuid>rocva-westpoort-test</root_account_uuid>
</context_info>
""",
        "wiki_content/welkom-en-start.html": f"""<html>
<head>
  <meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>
  <title>Welkom en start</title>
  <meta name="identifier" content="{wiki1_id}"/>
  <meta name="editing_roles" content="teachers"/>
  <meta name="workflow_state" content="active"/>
  <meta name="front_page" content="true"/>
  <meta name="notify_of_update" content="false"/>
</head>
<body>
  <div style="background-color: #F4F5F7; border: 1px solid #DCE2EA; border-left: 4px solid #ED1A3B; padding: 16px;">
    <h2 style="color: #1B1918;">Welkom bij Cyber Awareness MBO</h2>
    <p style="color: #2B3440;">Ga naar <a href="$WIKI_REFERENCE$/pages/n1-week-1-les">Week 1 Les &amp; Uitleg</a>.</p>
  </div>
</body>
</html>
""",
        "wiki_content/n1-week-1-les.html": f"""<html>
<head>
  <meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>
  <title>Week 1 Les &amp; Uitleg (MBO 1)</title>
  <meta name="identifier" content="{wiki2_id}"/>
  <meta name="editing_roles" content="teachers"/>
  <meta name="workflow_state" content="active"/>
  <meta name="front_page" content="false"/>
  <meta name="notify_of_update" content="false"/>
</head>
<body>
  <div style="background-color: #FFFFFF; border: 1px solid #DCE2EA; padding: 16px;">
    <h2 style="color: #1B1918;">Eerst checken, dan klikken</h2>
    <p style="color: #2B3440;">Terug naar <a href="$WIKI_REFERENCE$/pages/welkom-en-start">Welkom</a>.</p>
    <p><a href="$IMS-CC-FILEBASE$/games/n1-w1-phishing.html?canvas_download=1&amp;canvas_qs_download_frd=1">Download offline praktijkgame</a></p>
  </div>
</body>
</html>
""",
        asg_html_path: f"""<html>
<head>
  <meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>
  <title>Praktijkgame Week 1 (MBO 1)</title>
</head>
<body>
  <div style="background-color: #FFFFFF; border: 1px solid #DCE2EA; padding: 16px;">
    <h2 style="color: #1B1918;">Praktijkgame Week 1 — Phishing</h2>
    <iframe src="{base_url}/games/n1-w1-phishing.html?embed=true" title="Praktijkgame Week 1 (MBO 1)" width="100%" height="760" style="width: 100%; height: 760px; border: 1px solid #DCE2EA; border-radius: 8px;" allowfullscreen="allowfullscreen" allow="fullscreen" loading="lazy"></iframe>
    <p><a href="$IMS-CC-FILEBASE$/games/n1-w1-phishing.html?canvas_download=1&amp;canvas_qs_download_frd=1">Download offline HTML-game</a></p>
  </div>
</body>
</html>
""",
        asg_settings_path: f"""<?xml version="1.0" encoding="UTF-8"?>
<assignment identifier="{asg1_id}" xmlns="{CANVAS_CC_NS}">
  <title>Praktijkgame Week 1 (MBO 1)</title>
  <workflow_state>published</workflow_state>
  <assignment_group_identifierref>{group1_id}</assignment_group_identifierref>
  <points_possible>100</points_possible>
  <grading_type>points</grading_type>
  <submission_types>online_text_entry,online_upload</submission_types>
  <allowed_extensions>pdf,png,jpg,jpeg</allowed_extensions>
</assignment>
""",
        "web_resources/games/n1-w1-phishing.html": """<!DOCTYPE html>
<html lang="nl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="Praktijkgame Week 1 Phishing MBO Niveau 1">
  <title>Week 1 Phishing — MBO Niveau 1</title>
  <style>
    body { background: #F4F5F7; color: #1B1918; font-family: system-ui, sans-serif; margin: 0; }
    header { background: #1B1918; color: #FFFFFF; border-bottom: 4px solid #ED1A3B; padding: 16px; }
  </style>
</head>
<body>
  <header><h1>Week 1: Phishing herkennen</h1></header>
  <main>
    <svg xmlns="http://www.w3.org/2000/svg" width="240" height="120" viewBox="0 0 240 120">
      <rect x="4" y="4" width="232" height="112" rx="8" fill="#FFFFFF" stroke="#DCE2EA"/>
      <rect x="16" y="16" width="208" height="24" fill="#ED1A3B"/>
      <circle cx="32" cy="70" r="14" fill="#1B1918"/>
      <line x1="60" y1="64" x2="210" y2="64" stroke="#2B3440" stroke-width="3"/>
      <line x1="60" y1="80" x2="180" y2="80" stroke="#4A5A6B" stroke-width="3"/>
      <path d="M24 70 L30 76 L40 64" stroke="#FFFFFF" fill="none" stroke-width="2"/>
    </svg>
    <p>Controleer links via <a href="https://check.veiliginternetten.nl">check.veiliginternetten.nl</a>.</p>
  </main>
  <script>
    window.__DEMO_SCENARIO = { fakePhishingUrl: "https://nep-pakket-demo.example/klik" };
  </script>
</body>
</html>
""",
    }

    # Apply requested surgical mutation
    if mutation == "missing_canvas_export":
        del files["course_settings/canvas_export.txt"]
        files["imsmanifest.xml"] = files["imsmanifest.xml"].replace(
            ' href="course_settings/canvas_export.txt"', ""
        ).replace(
            '      <file href="course_settings/canvas_export.txt"/>\n', ""
        )
    elif mutation == "bad_xs_id":
        bad_id = "12345_invalid_id"
        for k in ("imsmanifest.xml", "course_settings/module_meta.xml", "wiki_content/n1-week-1-les.html"):
            files[k] = files[k].replace(wiki2_id, bad_id)
    elif mutation == "disallowed_script_in_wiki":
        files["wiki_content/n1-week-1-les.html"] = files["wiki_content/n1-week-1-les.html"].replace(
            "</body>", "  <script>window.__evil = 1;</script>\n</body>"
        )
    elif mutation == "disallowed_css_in_wiki":
        files["wiki_content/n1-week-1-les.html"] = files["wiki_content/n1-week-1-les.html"].replace(
            "</body>",
            '  <div style="box-shadow: 0 4px 12px #000; position: fixed; opacity: 0.85;">x</div>\n</body>',
        )
    elif mutation == "broken_filebase_link":
        files[asg_html_path] = files[asg_html_path].replace(
            "$IMS-CC-FILEBASE$/games/n1-w1-phishing.html",
            "$IMS-CC-FILEBASE$/games/ontbrekende-game.html",
        )
    elif mutation == "broken_wiki_reference":
        files["wiki_content/welkom-en-start.html"] = files["wiki_content/welkom-en-start.html"].replace(
            "$WIKI_REFERENCE$/pages/n1-week-1-les",
            "$WIKI_REFERENCE$/pages/bestaat-niet",
        )
    elif mutation == "external_cdn_in_game":
        files["web_resources/games/n1-w1-phishing.html"] = files[
            "web_resources/games/n1-w1-phishing.html"
        ].replace(
            "</head>", '  <script src="https://cdn.tailwindcss.com"></script>\n</head>'
        )
    elif mutation == "subheader_with_ref":
        files["course_settings/module_meta.xml"] = files["course_settings/module_meta.xml"].replace(
            "        <title>Start en uitleg</title>\n",
            f"        <title>Start en uitleg</title>\n        <identifierref>{wiki1_id}</identifierref>\n",
        )
    elif mutation == "bad_files_meta_prefix":
        files["course_settings/files_meta.xml"] = files["course_settings/files_meta.xml"].replace(
            '<folder path="games"/>',
            '<folder path="web_resources/games"/>',
        )
    elif mutation == "missing_assignment_settings":
        del files[asg_settings_path]
        files["imsmanifest.xml"] = files["imsmanifest.xml"].replace(
            f'      <file href="{asg_settings_path}"/>\n', ""
        )
    elif mutation == "nested_manifest":
        files = {f"cyber-course/{k}": v for k, v in files.items()}
    elif mutation == "bad_iframe_sandbox":
        files[asg_html_path] = files[asg_html_path].replace(
            "<iframe ",
            '<iframe sandbox="allow-scripts allow-top-navigation" ',
        )
    elif mutation == "dangling_assignment_group_ref":
        files[asg_settings_path] = files[asg_settings_path].replace(
            f"<assignment_group_identifierref>{group1_id}</assignment_group_identifierref>",
            "<assignment_group_identifierref>i99999999999999999999999999999999</assignment_group_identifierref>",
        )
    elif mutation == "disallowed_event_handler_in_wiki":
        files["wiki_content/n1-week-1-les.html"] = files["wiki_content/n1-week-1-les.html"].replace(
            "</body>",
            '  <a href="javascript:alert(1)" onclick="return false">klik</a>\n</body>',
        )
    elif mutation == "malformed_xml":
        files["course_settings/module_meta.xml"] = "<modules><module><unclosed></modules>"
    elif mutation == "duplicate_xs_id":
        dup_item = f"""      <item identifier="{item_w1_id}">
        <content_type>WikiPage</content_type>
        <workflow_state>active</workflow_state>
        <title>Duplicaat</title>
        <identifierref>{wiki1_id}</identifierref>
        <position>5</position>
      </item>
"""
        files["course_settings/module_meta.xml"] = files["course_settings/module_meta.xml"].replace(
            "    </items>", f"{dup_item}    </items>"
        )

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel_name in sorted(files):
            zf.writestr(rel_name, files[rel_name].encode("utf-8"))
    return out


# =============================================================================
# 9. METADATA DECORATOR & COUNT THRESHOLD EVALUATOR
# =============================================================================

VALID_TIERS: frozenset[int] = frozenset({1, 2, 3, 4})
VALID_AREAS: frozenset[str] = frozenset({f"A{i}" for i in range(1, 10)})
TIER_COUNT_THRESHOLDS: dict[int, int] = {1: 45, 2: 45, 3: 12, 4: 8}
MIN_TOTAL_TESTS: int = 110
MIN_PER_AREA_TIER12: int = 5
_FEATURE_ID_RE = re.compile(r"\AF(0[1-9]|1[0-8])\Z")


def e2e_meta(
    tier: int,
    area: str,
    features: Sequence[str],
) -> Callable[[Any], Any]:
    """Attach validated Tier (1..4), Area (A1..A9), and Feature IDs (F01..F18) to a test method."""
    if isinstance(tier, bool) or not isinstance(tier, int) or tier not in VALID_TIERS:
        raise ValueError(f"Invalid e2e_meta tier={tier!r}; must be int in 1..4")
    if not isinstance(area, str) or area not in VALID_AREAS:
        raise ValueError(f"Invalid e2e_meta area={area!r}; must be in A1..A9")
    feat_tuple = tuple(features)
    if not feat_tuple or not all(
        isinstance(f, str) and _FEATURE_ID_RE.match(f) for f in feat_tuple
    ):
        raise ValueError(
            f"Invalid e2e_meta features={features!r}; expected non-empty sequence of F01..F18"
        )

    def decorator(fn: Any) -> Any:
        fn._e2e_tier = tier
        fn._e2e_area = area
        fn._e2e_features = feat_tuple
        return fn

    return decorator


def evaluate_count_thresholds(
    discovered_tests: Iterable[Any],
    *,
    untagged: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Pure evaluator verifying Tier 1-4 and per-area A1-A9 minimum count floors.

    Each item in `discovered_tests` may be a dict with keys `tier` and `area`,
    a `(tier, area)` tuple, or an object with `_e2e_tier`/`_e2e_area` or `tier`/`area`.
    """
    sorted_areas = tuple(sorted(VALID_AREAS))
    by_tier: dict[int, int] = {t: 0 for t in (1, 2, 3, 4)}
    by_tier_area: dict[int, dict[str, int]] = {
        t: {a: 0 for a in sorted_areas} for t in (1, 2, 3, 4)
    }
    untagged_list = list(untagged or [])
    total = 0

    for item in discovered_tests:
        if isinstance(item, dict):
            t = item.get("tier")
            a = item.get("area")
        elif isinstance(item, (tuple, list)) and len(item) >= 2:
            t, a = item[0], item[1]
        else:
            t = getattr(item, "tier", getattr(item, "_e2e_tier", None))
            a = getattr(item, "area", getattr(item, "_e2e_area", None))

        if (
            isinstance(t, bool)
            or not isinstance(t, int)
            or t not in VALID_TIERS
            or not isinstance(a, str)
            or a not in VALID_AREAS
        ):
            untagged_list.append(str(item))
            continue
        by_tier[t] += 1
        by_tier_area[t][a] += 1
        total += 1

    failures: list[str] = []
    if untagged_list:
        failures.append(
            f"Found {len(untagged_list)} untagged/invalid test(s): {untagged_list[:5]}"
        )
    for t in (1, 2, 3, 4):
        req = TIER_COUNT_THRESHOLDS[t]
        if by_tier[t] < req:
            failures.append(f"Tier {t} count {by_tier[t]} < required minimum {req}")
    for t in (1, 2):
        for a in sorted_areas:
            cnt = by_tier_area[t][a]
            if cnt < MIN_PER_AREA_TIER12:
                failures.append(
                    f"Tier {t} area {a} count {cnt} < required minimum {MIN_PER_AREA_TIER12}"
                )
    if total < MIN_TOTAL_TESTS:
        failures.append(f"Grand total count {total} < required minimum {MIN_TOTAL_TESTS}")

    return {
        "ok": len(failures) == 0,
        "total": total,
        "by_tier": by_tier,
        "by_tier_area": by_tier_area,
        "untagged": untagged_list,
        "failures": failures,
    }
