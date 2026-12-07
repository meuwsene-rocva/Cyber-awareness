#!/usr/bin/env python3
"""
ROC van Amsterdam — Alle mbo-colleges
Canvas LMS Common Cartridge 1.1.0 + Canvas Extensions (.imscc) Export Builder.

100% pure Python 3.12 standard library (zero Node.js subprocess, zero third-party
packages, safe under `python3 -I` from any CWD).

Emits all 5 deterministic, Dual-Delivery Canvas LMS packages into --out-dir:
  1. cyber-awareness-mbo-alle-niveaus.imscc  (Levels 1–4, 20 games, 20 assignments, 25 wiki pages)
  2. cyber-awareness-mbo-niveau-1.imscc      (Level 1 Entree, 5 games, 5 assignments, 10 wiki pages)
  3. cyber-awareness-mbo-niveau-2.imscc      (Level 2 Basisberoeps, 5 games, 5 assignments, 10 wiki pages)
  4. cyber-awareness-mbo-niveau-3.imscc      (Level 3 Vakopleiding, 5 games, 5 assignments, 10 wiki pages)
  5. cyber-awareness-mbo-niveau-4.imscc      (Level 4 Middenkader, 5 games, 5 assignments, 10 wiki pages)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from typing import Any
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile


# ---------------------------------------------------------------------------
# Constants & Canonical Definitions
# ---------------------------------------------------------------------------

DEFAULT_BASE_URL = "https://meuwsene-rocva.github.io/Cyber-awareness"
DEFAULT_OUT_DIR = "canvas-export"
DEFAULT_GAMES_DIR = "games"
DEFAULT_LESSONS_DIR = "lessons"
DEFAULT_MEDIA_DIR = "media"
DEFAULT_SRC_DIR = "src"

FIXED_ZIP_DT: tuple[int, int, int, int, int, int] = (2026, 12, 1, 12, 0, 0)
FIXED_LOM_DATE = "2026-12-01"

CC11_NS = "http://www.imsglobal.org/xsd/imsccv1p1/imscp_v1p1"
LOM_RES_NS = "http://ltsc.ieee.org/xsd/imsccv1p1/LOM/resource"
LOM_MAN_NS = "http://ltsc.ieee.org/xsd/imsccv1p1/LOM/manifest"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"
CCC_NS = "http://canvas.instructure.com/xsd/cccv1p0"

CC11_SCHEMA_LOC = (
    "http://www.imsglobal.org/xsd/imsccv1p1/imscp_v1p1 "
    "http://www.imsglobal.org/profile/cc/ccv1p1/ccv1p1_imscp_v1p2_v1p0.xsd "
    "http://ltsc.ieee.org/xsd/imsccv1p1/LOM/resource "
    "http://www.imsglobal.org/profile/cc/ccv1p1/LOM/ccv1p1_lomresource_v1p0.xsd "
    "http://ltsc.ieee.org/xsd/imsccv1p1/LOM/manifest "
    "http://www.imsglobal.org/profile/cc/ccv1p1/LOM/ccv1p1_lommanifest_v1p0.xsd"
)
CCC_SCHEMA_LOC = (
    "http://canvas.instructure.com/xsd/cccv1p0 "
    "https://canvas.instructure.com/xsd/cccv1p0.xsd"
)

CANVAS_EXPORT_TXT = (
    "Q: What did the panda say when he was forced out of his natural habitat?\n"
    "A: This is un-BEAR-able\n"
)

CANONICAL_WEEK_SLUGS: dict[int, str] = {
    1: "phishing",
    2: "accounts",
    3: "fraude-ai",
    4: "ransomware-netwerk",
    5: "crisis-examen",
}

CURRICULUM_VAR_NAMES: tuple[str, ...] = (
    "levels",
    "basisregels",
    "redFlagsAiWarning",
    "redFlags",
    "dtcPhishingBingo",
    "incidentPrinciple",
    "incidentSteps",
    "meldpunten",
    "supportingTools",
    "incidents",
    "stats",
    "weeks",
    "games",
    "frameworks",
    "legalFacts",
    "careGuidelines",
)

# Exact 1F (≤12 words/sentence) overrides for Niveau 1 student-facing prose
N1_AI_WARNING = (
    "Let op (NCSC): AI maakt nepmails zonder spelfouten. "
    "Een nette mail kan dus toch nep zijn!"
)

N1_PILLAR_SUMMARIES: dict[str, str] = {
    "herkennen": "Je ziet snel of een bericht of link verdacht is.",
    "voorkomen": "Je klikt niet zomaar op links. Je deelt nooit codes of bankgegevens.",
    "handelen": "Gaat er iets mis? Dan weet je wie je belt. Je schaamt je niet.",
}

N1_MELD_SITUATIES: dict[str, str] = {
    "fraudehelpdesk": "Melding en advies bij oplichting (vanaf 16 jaar).",
    "politie": "Aangifte doen bij oplichting of diefstal.",
    "noodnummer-112": "Spoed: de oplichter is nu bezig of aan de deur.",
    "eigen-bank": "Pas blokkeren of betaling stoppen. Zoek het nummer zelf op.",
    "check-veiliginternetten": "Link of website checken zonder zelf te klikken.",
    "politie-checkdeverkoper": "Verkoper, IBAN of telefoonnummer checken voor je betaalt.",
    "stopheling": "Checken of tweedehands spullen gestolen zijn.",
    "checkjehack": "Checken of jouw e-mail in een datalek zit.",
    "cmi": "Hulp bij gestolen ID-kaart, paspoort of rijbewijs.",
    "helpwanted": "Gratis en anonieme hulp bij afpersing met foto's (sextortion).",
    "meldknop": "Wegwijzer voor jongeren bij online oplichting of misbruik.",
    "slachtofferhulp": "Praten en gratis hulp na oplichting of afpersing.",
    "veiliginternetten": "Tips en stappenplannen van de overheid.",
}

N1_TOOL_SITUATIES: dict[str, str] = {
    "nomoreransom": "Gratis hulp van de politie bij gijzelsoftware (ransomware).",
    "kopieid": "Veilige ID-kopie maken: streep je BSN door.",
    "publicroam": "Veilige gast-wifi op stations en bij gemeenten.",
    "changeyourgame": "Legaal oefenen met hacken via de politie.",
    "afm-registers": "Checken of een crypto- of beleggingsbedrijf echt is.",
    "autoriteit-persoonsgegevens": "Bedrijven melden een datalek binnen 72 uur.",
}

N1_STAT_SHORT: dict[str, tuple[str, str]] = {
    "nvb-bankhelpdesk-2025": (
        "€25,8 miljoen",
        "Zoveel verloren Nederlanders in 2025 door nep-bankmedewerkers.",
    ),
    "whatsapp-fraude-nl": (
        "3 op de 10 Nederlanders",
        "Kregen een nep-appje via WhatsApp. Slachtoffers verliezen gemiddeld ruim €2.000.",
    ),
    "dtc-phishing-1-op-5": (
        "1 op de 5",
        "Zoveel medewerkers trappen in een nepmail.",
    ),
    "alertonline-byod-1-op-4": (
        "1 op de 4",
        "Zoveel werkgevers hebben regels voor eigen apparaten. Bij andere bedrijven ontbreken afspraken.",
    ),
    "aankoopfraude-piek-2025": (
        "Meer nepwebshops (2025)",
        "Veel meer meldingen van nepshops via sociale media.",
    ),
    "belastingdienst-meldingen": (
        "Ruim 160.000",
        "De Belastingdienst kreeg zoveel meldingen in één jaar. Dit waren nepmails en nep-sms.",
    ),
    "halt-hacken-straf": (
        "Hacken is strafbaar",
        "Tot 2 jaar cel of €20.500 boete. Ook krijg je een strafblad.",
    ),
    "digcomp-eu-2025": (
        "Digitaal in Europa",
        "92% werkt digitaal. 30% gebruikt AI op werk. 43% van de scholieren mist digitale basiskennis.",
    ),
}

# Producer-strict ROC van Amsterdam inline CSS snippets
# Strictly within CanvasSanitize::SANITIZE's exact 122 CSS properties:
# ZERO font-weight (use <strong>), ZERO box-shadow, ZERO box-sizing, ZERO rel on <a>.
# WCAG 2.1 AA contrast >= 4.5:1 on all text/background pairs (#C8102E on light, #ED1A3B accents).
STYLE_WRAP = (
    "font-family: system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif; "
    "color: #1B1918; line-height: 1.55; max-width: 1040px;"
)
STYLE_HERO = (
    "background-color: #1B1918; color: #FFFFFF; border-left: 6px solid #ED1A3B; "
    "border-radius: 8px; padding: 20px; margin-bottom: 18px;"
)
STYLE_SURFACE = (
    "background-color: #F4F5F7; color: #1B1918; border: 1px solid #DCE2EA; "
    "border-left: 5px solid #ED1A3B; border-radius: 8px; padding: 16px; margin-bottom: 16px;"
)
STYLE_CARD = (
    "background-color: #FFFFFF; color: #2B3440; border: 1px solid #DCE2EA; "
    "border-radius: 8px; padding: 16px; margin-bottom: 16px;"
)
STYLE_WARN = (
    "background-color: #FEF3C7; color: #78350F; border: 1px solid #F59E0B; "
    "border-left: 5px solid #B45309; border-radius: 8px; padding: 14px; margin-bottom: 16px;"
)
STYLE_DANGER = (
    "background-color: #FEE2E2; color: #7F1D1D; border: 1px solid #FCA5A5; "
    "border-left: 5px solid #B91C1C; border-radius: 8px; padding: 14px; margin-bottom: 16px;"
)
STYLE_CARE = (
    "background-color: #EFF6FF; color: #1E3A8A; border: 1px solid #93C5FD; "
    "border-left: 5px solid #1D4ED8; border-radius: 8px; padding: 16px; margin-bottom: 16px;"
)
STYLE_SUCCESS = (
    "background-color: #ECFDF5; color: #065F46; border: 1px solid #6EE7B7; "
    "border-left: 5px solid #0D8A52; border-radius: 8px; padding: 16px; margin-bottom: 16px;"
)
STYLE_SOFT_RED = (
    "background-color: #FEF1F3; color: #1B1918; border: 1px solid #ED1A3B; "
    "border-radius: 8px; padding: 16px; margin-bottom: 16px;"
)
STYLE_H2 = "margin: 0 0 10px 0; font-size: 20px; color: #1B1918;"
STYLE_H3 = "margin: 0 0 8px 0; font-size: 16px; color: #1B1918;"
STYLE_LINK_RED = "color: #C8102E; text-decoration: underline;"
STYLE_LINK_DARK = "color: #1B1918; text-decoration: underline;"
STYLE_BTN_RED = (
    "display: inline-block; background-color: #C8102E; color: #FFFFFF; "
    "padding: 10px 16px; border-radius: 6px; text-decoration: none;"
)
STYLE_TABLE = "width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 14px;"
STYLE_TH = (
    "text-align: left; padding: 10px; background-color: #1B1918; color: #FFFFFF; "
    "border: 1px solid #2B3440;"
)
STYLE_TD = "padding: 10px; border: 1px solid #DCE2EA; vertical-align: top; color: #1B1918;"
STYLE_TD_ALT = "padding: 10px; border: 1px solid #DCE2EA; vertical-align: top; background-color: #F4F5F7; color: #1B1918;"
STYLE_NAV_FOOTER = (
    "margin-top: 18px; padding-top: 12px; border-top: 1px solid #DCE2EA; "
    "font-size: 13px; color: #4A5A6B;"
)


# ---------------------------------------------------------------------------
# Pure Python 3.12 Stdlib JS Literal Parser (ZERO node subprocess!)
# ---------------------------------------------------------------------------


class _JSLiteralParser:
    """Recursive-descent JS literal parser for src/shared/curriculum-data.js."""

    def __init__(self, text: str, pos: int, env: dict[str, Any]) -> None:
        self.text = text
        self.pos = pos
        self.length = len(text)
        self.env = env

    def skip_ws_and_comments(self) -> None:
        while self.pos < self.length:
            ch = self.text[self.pos]
            if ch in " \t\r\n\f\v":
                self.pos += 1
            elif ch == "/" and self.pos + 1 < self.length:
                nxt = self.text[self.pos + 1]
                if nxt == "/":
                    nl = self.text.find("\n", self.pos + 2)
                    self.pos = self.length if nl == -1 else nl + 1
                elif nxt == "*":
                    end = self.text.find("*/", self.pos + 2)
                    if end == -1:
                        raise ValueError("Unterminated block comment in JS source")
                    self.pos = end + 2
                else:
                    break
            else:
                break

    def parse_value(self) -> Any:
        self.skip_ws_and_comments()
        if self.pos >= self.length:
            raise ValueError("Unexpected EOF while parsing JS value")
        ch = self.text[self.pos]
        if ch in ("'", '"'):
            return self._parse_string()
        if ch == "[":
            return self._parse_array()
        if ch == "{":
            return self._parse_object()
        if ch == "-" or ("0" <= ch <= "9"):
            return self._parse_number()
        if ch.isalpha() or ch in ("_", "$"):
            ident = self._parse_ident()
            if ident == "true":
                return True
            if ident == "false":
                return False
            if ident == "null":
                return None
            if ident in self.env:
                return self.env[ident]
            return ("__REF__", ident)
        raise ValueError(f"Unexpected character {ch!r} at offset {self.pos}")

    def _parse_ident(self) -> str:
        start = self.pos
        while self.pos < self.length and (
            self.text[self.pos].isalnum() or self.text[self.pos] in ("_", "$")
        ):
            self.pos += 1
        return self.text[start : self.pos]

    def _parse_string(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        out: list[str] = []
        escapes = {
            "'": "'",
            '"': '"',
            "\\": "\\",
            "/": "/",
            "n": "\n",
            "r": "\r",
            "t": "\t",
            "b": "\b",
            "f": "\f",
        }
        while self.pos < self.length:
            ch = self.text[self.pos]
            if ch == quote:
                self.pos += 1
                return "".join(out)
            if ch == "\\":
                self.pos += 1
                if self.pos >= self.length:
                    raise ValueError("Unterminated escape in JS string")
                esc = self.text[self.pos]
                if esc in escapes:
                    out.append(escapes[esc])
                    self.pos += 1
                elif esc == "u":
                    hex_str = self.text[self.pos + 1 : self.pos + 5]
                    if len(hex_str) != 4:
                        raise ValueError(f"Invalid \\u escape at offset {self.pos}")
                    out.append(chr(int(hex_str, 16)))
                    self.pos += 5
                elif esc == "x":
                    hex_str = self.text[self.pos + 1 : self.pos + 3]
                    if len(hex_str) != 2:
                        raise ValueError(f"Invalid \\x escape at offset {self.pos}")
                    out.append(chr(int(hex_str, 16)))
                    self.pos += 3
                elif esc == "\n":
                    self.pos += 1
                elif esc == "\r":
                    self.pos += 2 if (self.pos + 1 < self.length and self.text[self.pos + 1] == "\n") else 1
                else:
                    out.append(esc)
                    self.pos += 1
            else:
                out.append(ch)
                self.pos += 1
        raise ValueError("Unterminated JS string literal")

    def _parse_number(self) -> int | float:
        m = re.match(r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?", self.text[self.pos :])
        if not m:
            raise ValueError(f"Invalid JS number at offset {self.pos}")
        raw = m.group(0)
        self.pos += len(raw)
        if "." in raw or "e" in raw or "E" in raw:
            return float(raw)
        return int(raw)

    def _parse_array(self) -> list[Any]:
        self.pos += 1  # consume '['
        items: list[Any] = []
        while True:
            self.skip_ws_and_comments()
            if self.pos >= self.length:
                raise ValueError("Unterminated JS array")
            if self.text[self.pos] == "]":
                self.pos += 1
                return items
            items.append(self.parse_value())
            self.skip_ws_and_comments()
            if self.pos < self.length and self.text[self.pos] == ",":
                self.pos += 1
            elif self.pos < self.length and self.text[self.pos] == "]":
                self.pos += 1
                return items
            else:
                raise ValueError(f"Expected ',' or ']' in JS array at offset {self.pos}")

    def _parse_object(self) -> dict[str, Any]:
        self.pos += 1  # consume '{'
        obj: dict[str, Any] = {}
        while True:
            self.skip_ws_and_comments()
            if self.pos >= self.length:
                raise ValueError("Unterminated JS object")
            if self.text[self.pos] == "}":
                self.pos += 1
                return obj
            ch = self.text[self.pos]
            if ch in ("'", '"'):
                key = self._parse_string()
            elif "0" <= ch <= "9":
                key = str(self._parse_number())
            elif ch.isalpha() or ch in ("_", "$"):
                key = self._parse_ident()
            else:
                raise ValueError(f"Invalid JS object key at offset {self.pos}: {ch!r}")
            self.skip_ws_and_comments()
            if self.pos >= self.length or self.text[self.pos] != ":":
                raise ValueError(f"Expected ':' after key {key!r} at offset {self.pos}")
            self.pos += 1
            val = self.parse_value()
            obj[key] = val
            self.skip_ws_and_comments()
            if self.pos < self.length and self.text[self.pos] == ",":
                self.pos += 1
            elif self.pos < self.length and self.text[self.pos] == "}":
                self.pos += 1
                return obj
            else:
                raise ValueError(f"Expected ',' or '}}' in JS object at offset {self.pos}")


def load_curriculum_data(js_path: Path) -> dict[str, Any]:
    """Parse src/shared/curriculum-data.js purely in Python 3.12 stdlib."""
    src = js_path.read_text(encoding="utf-8")
    env: dict[str, Any] = {}
    for var_name in CURRICULUM_VAR_NAMES:
        m = re.search(rf"(?m)^  var {re.escape(var_name)}\s*=\s*", src)
        if not m:
            raise ValueError(f"Could not find 'var {var_name} =' in {js_path}")
        parser = _JSLiteralParser(src, m.end(), env)
        env[var_name] = parser.parse_value()

    m_root = re.search(r"(?m)^  var ROCVA_CURRICULUM\s*=\s*", src)
    if not m_root:
        raise ValueError(f"Could not find 'var ROCVA_CURRICULUM =' in {js_path}")
    root_obj = _JSLiteralParser(src, m_root.end(), env).parse_value()
    if not isinstance(root_obj, dict):
        raise ValueError("Parsed ROCVA_CURRICULUM is not an object")

    return {
        k: v
        for k, v in root_obj.items()
        if not (isinstance(v, tuple) and len(v) == 2 and v[0] == "__REF__")
    }


def load_lesson_data(js_path: Path) -> dict[str, Any]:
    """Parse src/lessons/lesson-data.js purely in Python 3.12 stdlib."""
    src = js_path.read_text(encoding="utf-8")
    env: dict[str, Any] = {}
    for var_name in ("week1", "week2", "week3", "week4", "week5", "weeks"):
        m = re.search(rf"(?m)^  var {re.escape(var_name)}\s*=\s*", src)
        if not m:
            raise ValueError(f"Could not find 'var {var_name} =' in {js_path}")
        env[var_name] = _JSLiteralParser(src, m.end(), env).parse_value()
    m_root = re.search(r"(?m)^  var ROCVA_LESSONS\s*=\s*", src)
    if not m_root:
        raise ValueError(f"Could not find 'var ROCVA_LESSONS =' in {js_path}")
    root_obj = _JSLiteralParser(src, m_root.end(), env).parse_value()
    if not isinstance(root_obj, dict):
        raise ValueError("Parsed ROCVA_LESSONS is not an object")
    return {
        k: v
        for k, v in root_obj.items()
        if not (isinstance(v, tuple) and len(v) == 2 and v[0] == "__REF__")
    }


def load_week_manifests(src_dir: Path) -> dict[int, dict[str, Any]]:
    """Load all 5 src/weeks/w{1..5}/manifest.json files."""
    manifests: dict[int, dict[str, Any]] = {}
    for week_num in range(1, 6):
        mpath = src_dir / "weeks" / f"w{week_num}" / "manifest.json"
        if not mpath.is_file():
            raise FileNotFoundError(f"Required week manifest missing: {mpath}")
        data = json.loads(mpath.read_text(encoding="utf-8"))
        if int(data.get("week", -1)) != week_num:
            raise ValueError(f"Manifest {mpath} has week={data.get('week')!r}, expected {week_num}")
        manifests[week_num] = data
    return manifests


# ---------------------------------------------------------------------------
# Helpers: Deterministic IDs, Base-URL Validation, Defensive introHtml Filter
# ---------------------------------------------------------------------------


def make_canvas_id(canonical_key: str, prefix: str = "i") -> str:
    if prefix not in ("i", "g"):
        raise ValueError(f"Canvas ID prefix must be 'i' or 'g', got {prefix!r}")
    digest = hashlib.sha256(f"rocva-cyber-imscc-v1|{canonical_key}".encode("utf-8")).hexdigest()[:32]
    return f"{prefix}{digest}"


def validate_base_url(raw_url: str) -> str:
    """Require strict https:// URL without whitespace/quotes/angle-brackets/userinfo/invalid port; strip trailing '/'."""
    if not raw_url:
        raise ValueError("--base-url must not be empty")
    if any(ch.isspace() or ch in ("'", '"', "<", ">", "`") or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in raw_url):
        raise ValueError(f"--base-url contains forbidden whitespace, quotes, or control characters: {raw_url!r}")
    normalized = raw_url.rstrip("/")
    parsed = urllib.parse.urlsplit(normalized)
    if parsed.scheme.lower() != "https":
        raise ValueError(f"--base-url must use the https:// scheme (got {parsed.scheme!r} in {raw_url!r})")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError(f"--base-url must not contain userinfo credentials (user:pass@): {raw_url!r}")
    try:
        port_val = parsed.port
    except ValueError as exc:
        raise ValueError(f"--base-url contains an invalid port: {raw_url!r} ({exc})") from exc
    if port_val is not None and not (1 <= port_val <= 65535):
        raise ValueError(f"--base-url port out of valid range 1..65535: {raw_url!r}")
    if not parsed.hostname:
        raise ValueError(f"--base-url must include a valid hostname: {raw_url!r}")
    if parsed.query or parsed.fragment:
        raise ValueError(f"--base-url must not include query string or #fragment: {raw_url!r}")
    return normalized


def _clean_game_title_for_level(game_title: str, level: int) -> str:
    """Strip redundant trailing '(Niveau L)' or '(MBO Niveau L)' before appending '(MBO Niveau L)'."""
    return re.sub(rf"\s*\((?:MBO\s+)?Niveau\s+{level}\)\s*$", "", game_title.strip())


def _format_assignment_title(week: int, game_title: str, level: int) -> str:
    """Format canonical Canvas assignment title without duplicated level suffix."""
    clean_title = _clean_game_title_for_level(game_title, level)
    return f"Opdracht Week {week}: {clean_title} (MBO Niveau {level})"


_INTRO_ALLOWED_TAGS: frozenset[str] = frozenset({"p", "strong", "em", "code", "ul", "ol", "li", "h3", "br"})


class _SafeIntroHTMLFilter(HTMLParser):
    """Defensive Canvas-allowlist filter for manifest introHtml fragments."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, _attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in _INTRO_ALLOWED_TAGS:
            if t == "h3":
                self.parts.append(f'<h3 style="{STYLE_H3}">')
            elif t == "br":
                self.parts.append("<br/>")
            else:
                self.parts.append(f"<{t}>")

    def handle_startendtag(self, tag: str, _attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "br":
            self.parts.append("<br/>")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in _INTRO_ALLOWED_TAGS and t != "br":
            self.parts.append(f"</{t}>")

    def handle_data(self, data: str) -> None:
        self.parts.append(html.escape(data, quote=False))


def sanitize_intro_html(raw_html: str) -> str:
    flt = _SafeIntroHTMLFilter()
    flt.feed(raw_html)
    flt.close()
    return "".join(flt.parts)


def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _tel_href(phone: str) -> str | None:
    """Return a clean tel: URI when phone is a real dialable Dutch number."""
    digits = re.sub(r"[^0-9+]", "", phone.split("(")[0])
    if len(digits) >= 3 and digits.isdigit():
        return f"tel:{digits}"
    return None


def _render_wiki_document(
    *,
    title: str,
    identifier: str,
    body_html: str,
    front_page: bool = False,
) -> str:
    fp_str = "true" if front_page else "false"
    return (
        "<html>\n"
        "<head>\n"
        '<meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>\n'
        f"<title>{esc(title)}</title>\n"
        f'<meta name="identifier" content="{esc(identifier)}"/>\n'
        '<meta name="editing_roles" content="teachers"/>\n'
        '<meta name="workflow_state" content="active"/>\n'
        f'<meta name="front_page" content="{fp_str}"/>\n'
        '<meta name="notify_of_update" content="false"/>\n'
        "</head>\n"
        "<body>\n"
        f'<div style="{STYLE_WRAP}">\n'
        f"{body_html}\n"
        "</div>\n"
        "</body>\n"
        "</html>\n"
    )


def _nav_footer(is_n1: bool) -> str:
    if is_n1:
        return (
            f'<p style="{STYLE_NAV_FOOTER}">'
            f'<a href="$WIKI_REFERENCE$/pages/welkom-en-start" style="{STYLE_LINK_RED}"><strong>Start</strong></a> · '
            f'<a href="$CANVAS_COURSE_REFERENCE$/modules" style="{STYLE_LINK_DARK}"><strong>Modules</strong></a> · '
            f'<a href="$WIKI_REFERENCE$/pages/basisregels-en-rode-vlaggen" style="{STYLE_LINK_DARK}"><strong>Regels</strong></a> · '
            f'<a href="$WIKI_REFERENCE$/pages/stappenplan-en-meldpunten" style="{STYLE_LINK_DARK}"><strong>Hulp</strong></a> · '
            f'<a href="$WIKI_REFERENCE$/pages/echte-gebeurtenissen" style="{STYLE_LINK_DARK}"><strong>Verhalen</strong></a>'
            "</p>"
        )
    return (
        f'<p style="{STYLE_NAV_FOOTER}">'
        f'Navigatie: <a href="$WIKI_REFERENCE$/pages/welkom-en-start" style="{STYLE_LINK_RED}"><strong>Welkom &amp; Start</strong></a> · '
        f'<a href="$CANVAS_COURSE_REFERENCE$/modules" style="{STYLE_LINK_DARK}"><strong>Alle Modules</strong></a> · '
        f'<a href="$WIKI_REFERENCE$/pages/basisregels-en-rode-vlaggen" style="{STYLE_LINK_DARK}"><strong>Basisregels &amp; Rode Vlaggen</strong></a> · '
        f'<a href="$WIKI_REFERENCE$/pages/stappenplan-en-meldpunten" style="{STYLE_LINK_DARK}"><strong>8-Stappenplan &amp; Meldpunten</strong></a> · '
        f'<a href="$WIKI_REFERENCE$/pages/echte-gebeurtenissen" style="{STYLE_LINK_DARK}"><strong>Echte Gebeurtenissen</strong></a> · '
        f'<a href="$WIKI_REFERENCE$/pages/docentenhandleiding" style="{STYLE_LINK_DARK}"><strong>Docentenhandleiding</strong></a>'
        "</p>"
    )


# ---------------------------------------------------------------------------
# Package Specification & Data Classes
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PackageSpec:
    pkg_slug: str
    filename: str
    course_code: str
    course_title: str
    levels: tuple[int, ...]

    @property
    def is_master(self) -> bool:
        return len(self.levels) > 1

    @property
    def is_n1_only(self) -> bool:
        return self.levels == (1,)


PACKAGE_SPECS: tuple[PackageSpec, ...] = (
    PackageSpec(
        pkg_slug="alle-niveaus",
        filename="cyber-awareness-mbo-alle-niveaus.imscc",
        course_code="ROCVA-CYBER-MBO-ALL",
        course_title="Cyber Awareness MBO (Niveaus 1–4) — 5-Weekse Praktijkmodule",
        levels=(1, 2, 3, 4),
    ),
    PackageSpec(
        pkg_slug="niveau-1",
        filename="cyber-awareness-mbo-niveau-1.imscc",
        course_code="ROCVA-CYBER-MBO-N1",
        course_title="Cyber Awareness MBO Niveau 1 (Entree) — 5-Weekse Praktijkmodule",
        levels=(1,),
    ),
    PackageSpec(
        pkg_slug="niveau-2",
        filename="cyber-awareness-mbo-niveau-2.imscc",
        course_code="ROCVA-CYBER-MBO-N2",
        course_title="Cyber Awareness MBO Niveau 2 (Basisberoeps) — 5-Weekse Praktijkmodule",
        levels=(2,),
    ),
    PackageSpec(
        pkg_slug="niveau-3",
        filename="cyber-awareness-mbo-niveau-3.imscc",
        course_code="ROCVA-CYBER-MBO-N3",
        course_title="Cyber Awareness MBO Niveau 3 (Vakopleiding) — 5-Weekse Praktijkmodule",
        levels=(3,),
    ),
    PackageSpec(
        pkg_slug="niveau-4",
        filename="cyber-awareness-mbo-niveau-4.imscc",
        course_code="ROCVA-CYBER-MBO-N4",
        course_title="Cyber Awareness MBO Niveau 4 (Middenkader) — 5-Weekse Praktijkmodule",
        levels=(4,),
    ),
)


# ---------------------------------------------------------------------------
# Rich Dutch Canvas HTML Renderers (Wiki Pages + Dual-Delivery Assignments)
# ---------------------------------------------------------------------------


def _render_welkom_page(
    spec: PackageSpec,
    curriculum: dict[str, Any],
    manifests: dict[int, dict[str, Any]],
    asg_ids: dict[tuple[int, int], str],
    base_url: str,
) -> str:
    is_n1 = spec.is_n1_only
    pillars = curriculum["meta"]["pillars"]
    basisregels = curriculum["basisregels"]
    levels_data = curriculum["levels"]

    parts: list[str] = []

    if is_n1:
        lvl = levels_data["1"]
        parts.append(
            f'<div style="{STYLE_HERO}">'
            '<p style="margin: 0 0 10px 0;"><span style="display: inline-block; background-color: #FFFFFF; color: #C8102E; padding: 4px 10px; font-size: 13px; border: 1px solid #DCE2EA;"><strong>roc van amsterdam</strong></span><span style="display: inline-block; background-color: #ED1A3B; color: #FFFFFF; padding: 4px 10px; font-size: 13px; border: 1px solid #ED1A3B;"><strong>podium voor talent</strong></span></p><p style="margin: 0 0 6px 0; font-size: 13px; color: #E5E7EB;"><strong>ROC van Amsterdam · Alle mbo-colleges</strong></p>'
            '<h2 style="margin: 0 0 8px 0; font-size: 24px; color: #FFFFFF;">Cyber Awareness — MBO Niveau 1</h2>'
            '<p style="margin: 0; font-size: 15px; color: #FFFFFF;">Welkom! Je leert in 5 weken veilig online werken. Elke week speel je een echte game.</p>'
            "</div>"
        )
        # 3 Pillars
        pillar_items = "".join(
            f'<li style="margin-bottom: 6px;"><strong>{esc(p["label"])}:</strong> {esc(N1_PILLAR_SUMMARIES[p["id"]])}</li>'
            for p in pillars
        )
        parts.append(
            f'<div style="{STYLE_SURFACE}">'
            f'<h2 style="{STYLE_H2}">De 3 stappen van deze les</h2>'
            f'<ol style="margin: 0; padding-left: 20px;">{pillar_items}</ol>'
            "</div>"
        )
        # 6 Basisregels (1F)
        regel_items = "".join(
            f'<li style="margin-bottom: 6px;"><strong>{esc(r["rule"])}</strong> {esc(r["simpleNl"])}</li>'
            for r in basisregels
        )
        parts.append(
            f'<div style="{STYLE_CARD}">'
            f'<h2 style="{STYLE_H2}">De 6 basisregels</h2>'
            f'<ol style="margin: 0; padding-left: 20px;">{regel_items}</ol>'
            f'<p style="margin: 10px 0 0 0;"><a href="$WIKI_REFERENCE$/pages/basisregels-en-rode-vlaggen" style="{STYLE_LINK_RED}"><strong>Bekijk alle rode vlaggen</strong></a></p>'
            "</div>"
        )
        # 5-Week Roadmap
        rows: list[str] = []
        for w in range(1, 6):
            mf = manifests[w]
            lcfg = mf["levels"]["1"]
            aid = asg_ids[(1, w)]
            td_s = STYLE_TD if w % 2 == 1 else STYLE_TD_ALT
            rows.append(
                "<tr>"
                f'<td style="{td_s}"><strong>Week {w}</strong></td>'
                f'<td style="{td_s}">{esc(mf["shortTitle"])}</td>'
                f'<td style="{td_s}"><a href="$WIKI_REFERENCE$/pages/n1-week-{w}-uitleg" style="{STYLE_LINK_DARK}"><strong>Lees uitleg</strong></a></td>'
                f'<td style="{td_s}"><a href="$CANVAS_OBJECT_REFERENCE$/assignments/{esc(aid)}" style="{STYLE_LINK_RED}"><strong>Speel: {esc(lcfg["gameTitle"])}</strong></a></td>'
                "</tr>"
            )
        parts.append(
            f'<div style="{STYLE_CARD}">'
            f'<h2 style="{STYLE_H2}">Jouw 5 weken</h2>'
            '<p style="margin: 0 0 8px 0;">Haal bij elke game minimaal 80%. Dan krijg je jouw certificaat.</p>'
            f'<table style="{STYLE_TABLE}">'
            "<thead><tr>"
            f'<th scope="col" style="{STYLE_TH}">Week</th>'
            f'<th scope="col" style="{STYLE_TH}">Thema</th>'
            f'<th scope="col" style="{STYLE_TH}">Uitleg</th>'
            f'<th scope="col" style="{STYLE_TH}">Game</th>'
            "</tr></thead>"
            f'<tbody>{"".join(rows)}</tbody>'
            "</table>"
            "</div>"
        )
        # Quick links & portal
        parts.append(
            f'<div style="{STYLE_SUCCESS}">'
            f'<h2 style="{STYLE_H2}">Snelle hulp en portaal</h2>'
            '<ul style="margin: 0; padding-left: 20px;">'
            f'<li style="margin-bottom: 6px;"><a href="$WIKI_REFERENCE$/pages/stappenplan-en-meldpunten" style="{STYLE_LINK_DARK}"><strong>8-Stappenplan en telefoonnummers</strong></a></li>'
            f'<li style="margin-bottom: 6px;"><a href="$WIKI_REFERENCE$/pages/echte-gebeurtenissen" style="{STYLE_LINK_DARK}"><strong>Echte verhalen uit het nieuws</strong></a></li>'
            f'<li style="margin-bottom: 6px;"><a href="{esc(base_url)}/index.html" target="_blank" style="{STYLE_LINK_RED}"><strong>Open het online portaal</strong></a></li>'
            f'<li style="margin-bottom: 0;"><a href="$WIKI_REFERENCE$/pages/docentenhandleiding" style="{STYLE_LINK_DARK}"><strong>Voor docenten: handleiding</strong></a></li>'
            "</ul>"
            "</div>"
        )
        # Level info
        parts.append(
            f'<div style="{STYLE_CARD}">'
            f'<p style="margin: 0; font-size: 14px; color: #2B3440;"><strong>Niveau:</strong> {esc(lvl["shortName"])} ({esc(lvl["nlqf"])}). {esc(lvl["summaryNl"])}</p>'
            "</div>"
        )
        parts.append(_nav_footer(is_n1=True))
        return "\n".join(parts)

    # Niveau 2, 3, 4 or Master (all levels)
    if spec.is_master:
        subtitle_line = (
            "Complete 5-weekse praktijkmodule voor alle 4 de MBO-niveaus "
            "(Entree t/m Middenkader): 20 interactieve HTML-games, echte gebeurtenissen en directe hulp."
        )
        badge_line = "MBO Niveaus 1–4 · NLQF 1–4 · 20 Praktijkgames · ≥80% Certificaat"
    else:
        lvl_num = spec.levels[0]
        lvl = levels_data[str(lvl_num)]
        subtitle_line = lvl["summaryNl"]
        badge_line = f'{lvl["name"]} · {lvl["nlqf"]} · {lvl["taalniveau"]} · {lvl["mboRaad"]}'

    parts.append(
        f'<div style="{STYLE_HERO}">'
        '<p style="margin: 0 0 10px 0;"><span style="display: inline-block; background-color: #FFFFFF; color: #C8102E; padding: 4px 10px; font-size: 13px; border: 1px solid #DCE2EA;"><strong>roc van amsterdam</strong></span><span style="display: inline-block; background-color: #ED1A3B; color: #FFFFFF; padding: 4px 10px; font-size: 13px; border: 1px solid #ED1A3B;"><strong>podium voor talent</strong></span></p><p style="margin: 0 0 6px 0; font-size: 13px; color: #E5E7EB;"><strong>ROC van Amsterdam · Alle mbo-colleges</strong></p>'
        f'<h2 style="margin: 0 0 8px 0; font-size: 24px; color: #FFFFFF;">{esc(spec.course_title)}</h2>'
        f'<p style="margin: 0 0 10px 0; font-size: 15px; color: #FFFFFF;">{esc(subtitle_line)}</p>'
        f'<p style="margin: 0; font-size: 13px; color: #E5E7EB;"><strong>{esc(badge_line)}</strong></p>'
        "</div>"
    )

    # 3 Pillars
    pillar_items = "".join(
        f'<li style="margin-bottom: 6px;"><strong>{esc(p["label"])}:</strong> {esc(p["summary"])}</li>'
        for p in pillars
    )
    parts.append(
        f'<div style="{STYLE_SURFACE}">'
        f'<h2 style="{STYLE_H2}">De 3 Pijlers: Herkennen → Voorkomen → Handelen &amp; Melden</h2>'
        f'<ol style="margin: 0; padding-left: 20px;">{pillar_items}</ol>'
        "</div>"
    )

    # Level Overview Cards (for Master) or Single-Level Profile
    if spec.is_master:
        lvl_rows: list[str] = []
        for l_num in (1, 2, 3, 4):
            lv = levels_data[str(l_num)]
            td_s = STYLE_TD if l_num % 2 == 1 else STYLE_TD_ALT
            lvl_rows.append(
                "<tr>"
                f'<td style="{td_s}"><strong>{esc(lv["name"])}</strong><br/>{esc(lv["nlqf"])} · {esc(lv["digComp"])}</td>'
                f'<td style="{td_s}">{esc(lv["taalniveau"])}</td>'
                f'<td style="{td_s}">{esc(lv["mboRaad"])}<br/><em>{esc(lv["sbb"])}</em></td>'
                f'<td style="{td_s}">{esc(lv["summaryNl"])}</td>'
                "</tr>"
            )
        parts.append(
            f'<div style="{STYLE_CARD}">'
            f'<h2 style="{STYLE_H2}">Kies jouw MBO-niveau (Niveaus 1–4)</h2>'
            '<p style="margin: 0 0 8px 0;">Elke week heeft eigen uitleg en een eigen interactieve praktijkgame op jouw niveau.</p>'
            f'<table style="{STYLE_TABLE}">'
            "<thead><tr>"
            f'<th scope="col" style="{STYLE_TH}">Niveau</th>'
            f'<th scope="col" style="{STYLE_TH}">Taalniveau</th>'
            f'<th scope="col" style="{STYLE_TH}">Kaders</th>'
            f'<th scope="col" style="{STYLE_TH}">Focus</th>'
            "</tr></thead>"
            f'<tbody>{"".join(lvl_rows)}</tbody>'
            "</table>"
            "</div>"
        )

    # 5-Week Roadmap Table
    week_rows: list[str] = []
    for w in range(1, 6):
        mf = manifests[w]
        td_s = STYLE_TD if w % 2 == 1 else STYLE_TD_ALT
        if spec.is_master:
            links_list = []
            for l_num in (1, 2, 3, 4):
                aid = asg_ids[(l_num, w)]
                gtitle = mf["levels"][str(l_num)]["gameTitle"]
                links_list.append(
                    f'<strong>N{l_num}:</strong> '
                    f'<a href="$WIKI_REFERENCE$/pages/n{l_num}-week-{w}-uitleg" style="{STYLE_LINK_DARK}">Uitleg</a> · '
                    f'<a href="$CANVAS_OBJECT_REFERENCE$/assignments/{esc(aid)}" style="{STYLE_LINK_RED}"><strong>{esc(gtitle)}</strong></a>'
                )
            week_rows.append(
                "<tr>"
                f'<td style="{td_s}"><strong>Week {w}</strong><br/>{esc(mf["shortTitle"])}</td>'
                f'<td style="{td_s}"><em>{esc(mf["themeRule"])}</em></td>'
                f'<td style="{td_s}">{"<br/>".join(links_list)}</td>'
                "</tr>"
            )
        else:
            l_num = spec.levels[0]
            lcfg = mf["levels"][str(l_num)]
            aid = asg_ids[(l_num, w)]
            week_rows.append(
                "<tr>"
                f'<td style="{td_s}"><strong>Week {w}</strong><br/>{esc(mf["shortTitle"])}</td>'
                f'<td style="{td_s}"><em>{esc(mf["themeRule"])}</em></td>'
                f'<td style="{td_s}"><a href="$WIKI_REFERENCE$/pages/n{l_num}-week-{w}-uitleg" style="{STYLE_LINK_DARK}"><strong>Lees uitleg Week {w}</strong></a></td>'
                f'<td style="{td_s}"><a href="$CANVAS_OBJECT_REFERENCE$/assignments/{esc(aid)}" style="{STYLE_LINK_RED}"><strong>Speel: {esc(lcfg["gameTitle"])}</strong></a></td>'
                "</tr>"
            )

    if spec.is_master:
        header_row = (
            f'<th scope="col" style="{STYLE_TH}">Week &amp; Thema</th>'
            f'<th scope="col" style="{STYLE_TH}">Kernregel</th>'
            f'<th scope="col" style="{STYLE_TH}">Uitleg &amp; Praktijkgames (N1–N4)</th>'
        )
    else:
        header_row = (
            f'<th scope="col" style="{STYLE_TH}">Week &amp; Thema</th>'
            f'<th scope="col" style="{STYLE_TH}">Kernregel</th>'
            f'<th scope="col" style="{STYLE_TH}">Uitleg</th>'
            f'<th scope="col" style="{STYLE_TH}">Praktijkopdracht (≥80%)</th>'
        )

    parts.append(
        f'<div style="{STYLE_CARD}">'
        f'<h2 style="{STYLE_H2}">5-Weken Routekaart</h2>'
        f'<table style="{STYLE_TABLE}">'
        f"<thead><tr>{header_row}</tr></thead>"
        f'<tbody>{"".join(week_rows)}</tbody>'
        "</table>"
        "</div>"
    )

    # Permanent Reference Links & Certificate Box
    parts.append(
        f'<div style="{STYLE_SUCCESS}">'
        f'<h2 style="{STYLE_H2}">Certificaat (≥80%), Naslagwerk &amp; Online Portaal</h2>'
        '<p style="margin: 0 0 8px 0;">Behaal in elke praktijkgame minimaal <strong>80%</strong> om je <strong>ROC van Amsterdam Certificaat</strong> (PDF/SVG) en unieke verificatiecode <code>ROCVA-N&lt;1-4&gt;-W&lt;1-5&gt;-&lt;SCORE&gt;-&lt;4HEX&gt;</code> vrij te spelen en in te leveren in Canvas SpeedGrader.</p>'
        '<ul style="margin: 0; padding-left: 20px;">'
        f'<li style="margin-bottom: 5px;"><a href="$WIKI_REFERENCE$/pages/basisregels-en-rode-vlaggen" style="{STYLE_LINK_RED}"><strong>De 6 Basisregels, 9 Rode Vlaggen &amp; DTC Phishing Bingo</strong></a></li>'
        f'<li style="margin-bottom: 5px;"><a href="$WIKI_REFERENCE$/pages/stappenplan-en-meldpunten" style="{STYLE_LINK_RED}"><strong>Vast 8-Stappenplan, 13 Nederlandse Meldpunten &amp; 6 Check-tools</strong></a></li>'
        f'<li style="margin-bottom: 5px;"><a href="$WIKI_REFERENCE$/pages/echte-gebeurtenissen" style="{STYLE_LINK_RED}"><strong>Dossier: 21 Echte Gebeurtenissen (2011–2026) &amp; Cijfers</strong></a></li>'
        f'<li style="margin-bottom: 5px;"><a href="$WIKI_REFERENCE$/pages/docentenhandleiding" style="{STYLE_LINK_DARK}"><strong>Docentenhandleiding, Kaders &amp; SpeedGrader-verificatie</strong></a></li>'
        f'<li style="margin-bottom: 0;"><strong>Online leerportaal:</strong> <a href="{esc(base_url)}/index.html" target="_blank" style="{STYLE_LINK_RED}"><strong>Open het online ROCvA Cyber Awareness portaal</strong></a> · <a href="{esc(base_url)}/docent.html" target="_blank" style="{STYLE_LINK_DARK}"><strong>Docentenhub &amp; Code-Checker</strong></a></li>'
        "</ul>"
        "</div>"
    )
    parts.append(_nav_footer(is_n1=False))
    return "\n".join(parts)


def _render_basisregels_page(spec: PackageSpec, curriculum: dict[str, Any]) -> str:
    is_n1 = spec.is_n1_only
    basisregels = curriculum["basisregels"]
    red_flags = curriculum["redFlags"]
    ai_warning = N1_AI_WARNING if is_n1 else curriculum["redFlagsAiWarning"]
    bingo = curriculum["dtcPhishingBingo"]

    parts: list[str] = []
    if is_n1:
        parts.append(
            f'<div style="{STYLE_HERO}">'
            '<h2 style="margin: 0 0 6px 0; font-size: 22px; color: #FFFFFF;">De 6 Basisregels &amp; 9 Rode Vlaggen</h2>'
            '<p style="margin: 0; font-size: 15px; color: #FFFFFF;">Gebruik deze regels bij elk bericht. Zo blijf je veilig online.</p>'
            "</div>"
        )
    else:
        parts.append(
            f'<div style="{STYLE_HERO}">'
            '<h2 style="margin: 0 0 6px 0; font-size: 22px; color: #FFFFFF;">De 6 Basisregels, 9 Rode Vlaggen &amp; DTC Phishing Bingo</h2>'
            '<p style="margin: 0; font-size: 15px; color: #FFFFFF;">Het vaste herkenningskader van het ROC van Amsterdam tegen phishing, smishing, quishing en online fraude.</p>'
            "</div>"
        )

    # 6 Basisregels
    r_rows: list[str] = []
    for r in basisregels:
        num = r["number"]
        td_s = STYLE_TD if num % 2 == 1 else STYLE_TD_ALT
        desc = r["simpleNl"] if is_n1 else r["explanation"]
        r_rows.append(
            "<tr>"
            f'<td style="{td_s}"><strong>{num}</strong></td>'
            f'<td style="{td_s}"><strong>{esc(r["rule"])}</strong></td>'
            f'<td style="{td_s}">{esc(desc)}</td>'
            "</tr>"
        )
    parts.append(
        f'<div style="{STYLE_CARD}">'
        f'<h2 style="{STYLE_H2}">De 6 Basisregels</h2>'
        f'<table style="{STYLE_TABLE}">'
        "<thead><tr>"
        f'<th scope="col" style="{STYLE_TH}">#</th>'
        f'<th scope="col" style="{STYLE_TH}">Regel</th>'
        f'<th scope="col" style="{STYLE_TH}">Uitleg</th>'
        "</tr></thead>"
        f'<tbody>{"".join(r_rows)}</tbody>'
        "</table>"
        "</div>"
    )

    # Mandatory NCSC AI Warning
    parts.append(
        f'<div style="{STYLE_WARN}">'
        f'<h2 style="margin: 0 0 6px 0; font-size: 18px; color: #78350F;">Belangrijke AI-waarschuwing (NCSC)</h2>'
        f'<p style="margin: 0; font-size: 15px; color: #78350F;"><strong>{esc(ai_warning)}</strong></p>'
        "</div>"
    )

    # 9 Red Flags
    rf_rows: list[str] = []
    for rf in red_flags:
        num = rf["number"]
        td_s = STYLE_TD if num % 2 == 1 else STYLE_TD_ALT
        desc = rf["simpleNl"] if is_n1 else rf["description"]
        rf_rows.append(
            "<tr>"
            f'<td style="{td_s}"><strong>{num}</strong></td>'
            f'<td style="{td_s}"><strong>{esc(rf["label"])}</strong></td>'
            f'<td style="{td_s}">{esc(desc)}</td>'
            "</tr>"
        )
    parts.append(
        f'<div style="{STYLE_CARD}">'
        f'<h2 style="{STYLE_H2}">De 9 Rode Vlaggen</h2>'
        f'<table style="{STYLE_TABLE}">'
        "<thead><tr>"
        f'<th scope="col" style="{STYLE_TH}">#</th>'
        f'<th scope="col" style="{STYLE_TH}">Rode vlag</th>'
        f'<th scope="col" style="{STYLE_TH}">Waar let je op?</th>'
        "</tr></thead>"
        f'<tbody>{"".join(rf_rows)}</tbody>'
        "</table>"
        "</div>"
    )

    # DTC Phishing Bingo (12 signals)
    b_items: list[str] = []
    for b in bingo:
        note = ""
        if b["note"]:
            if is_n1:
                if b["id"] == "bingo-7":
                    note = "<br/>Let op: ook met jouw naam kan een mail nep zijn."
                elif b["id"] == "bingo-11":
                    note = "<br/>Let op: AI maakt nepmails zonder spelfouten."
            else:
                note = f' — <em>{esc(b["note"])}</em>'
        b_items.append(
            f'<li style="margin-bottom: 5px;"><strong>{esc(b["label"])}</strong>{note}</li>'
        )
    parts.append(
        f'<div style="{STYLE_SURFACE}">'
        f'<h2 style="{STYLE_H2}">DTC Phishing Bingo (12 signalen)</h2>'
        + (
            '<p style="margin: 0 0 8px 0;">Zie je deze signalen in een mail? Check dan extra goed!</p>'
            if is_n1
            else '<p style="margin: 0 0 8px 0;">De 12 bekende phishing-signalen van het Digital Trust Center (DTC). Hoe meer vakjes je afvinkt, hoe groter het risico:</p>'
        )
        + f'<ol style="margin: 0; padding-left: 20px;">{"".join(b_items)}</ol>'
        "</div>"
    )

    parts.append(_nav_footer(is_n1=is_n1))
    return "\n".join(parts)


def _render_stappenplan_meldpunten_page(spec: PackageSpec, curriculum: dict[str, Any]) -> str:
    is_n1 = spec.is_n1_only
    principle = curriculum["incidentPrinciple"]
    steps = curriculum["incidentSteps"]
    meldpunten = curriculum["meldpunten"]
    tools = curriculum["supportingTools"]
    sextortion = curriculum["careGuidelines"]["sextortion"]
    meldcultuur = curriculum["careGuidelines"]["meldcultuur"]

    parts: list[str] = []
    if is_n1:
        parts.append(
            f'<div style="{STYLE_HERO}">'
            '<h2 style="margin: 0 0 6px 0; font-size: 22px; color: #FFFFFF;">8-Stappenplan &amp; Nederlandse Meldpunten</h2>'
            '<p style="margin: 0; font-size: 15px; color: #FFFFFF;">Ging er iets mis? Blijf rustig. Volg deze 8 stappen.</p>'
            "</div>"
        )
    else:
        parts.append(
            f'<div style="{STYLE_HERO}">'
            '<h2 style="margin: 0 0 6px 0; font-size: 22px; color: #FFFFFF;">Vast 8-Stappenplan, 13 Meldpunten &amp; 6 Check-tools</h2>'
            '<p style="margin: 0; font-size: 15px; color: #FFFFFF;">Wat doe je als het (bijna) misgaat? Alle officiële Nederlandse nummers, check-tools en hulp bij sextortion op één plek.</p>'
            "</div>"
        )

    # Principle + 8 Steps
    phase_labels = {
        "schade-stoppen": "Fase 1: Schade stoppen",
        "melden": "Fase 2: Melden",
        "herstel": "Fase 3: Herstel",
    }
    step_rows: list[str] = []
    for st in steps:
        num = st["step"]
        td_s = STYLE_TD if num % 2 == 1 else STYLE_TD_ALT
        action_txt = st["simpleNl"] if is_n1 else st["action"]
        step_rows.append(
            "<tr>"
            f'<td style="{td_s}"><strong>Stap {num}</strong><br/><span style="font-size: 12px; color: #4A5A6B;">{esc(phase_labels.get(st["phase"], st["phase"]))}</span></td>'
            f'<td style="{td_s}"><strong>{esc(st["title"])}</strong></td>'
            f'<td style="{td_s}">{esc(action_txt)}</td>'
            "</tr>"
        )
    parts.append(
        f'<div style="{STYLE_CARD}">'
        f'<h2 style="{STYLE_H2}">Het Vaste 8-Stappenplan</h2>'
        f'<p style="margin: 0 0 10px 0;"><strong>{esc(principle)}</strong></p>'
        f'<table style="{STYLE_TABLE}">'
        "<thead><tr>"
        f'<th scope="col" style="{STYLE_TH}">Stap</th>'
        f'<th scope="col" style="{STYLE_TH}">Actie</th>'
        f'<th scope="col" style="{STYLE_TH}">Wat doe je?</th>'
        "</tr></thead>"
        f'<tbody>{"".join(step_rows)}</tbody>'
        "</table>"
        "</div>"
    )

    # Trauma-Informed Zero-Shaming Sextortion Care Box
    if is_n1:
        care_body = (
            '<p style="margin: 0 0 8px 0;"><strong>Het is niet jouw schuld.</strong> Niemand mag jou afpersen met echte beelden of AI-beelden (deepnudes).</p>'
            '<ul style="margin: 0; padding-left: 20px;">'
            '<li style="margin-bottom: 5px;">Betaal niet. Stuur geen nieuwe foto\'s of video\'s.</li>'
            '<li style="margin-bottom: 5px;">Maak screenshots van de chat als bewijs.</li>'
            f'<li style="margin-bottom: 5px;">Vraag gratis hulp bij <a href="https://helpwanted.nl/" target="_blank" style="{STYLE_LINK_DARK}"><strong>Helpwanted.nl</strong></a> of <a href="https://meldknop.nl/" target="_blank" style="{STYLE_LINK_DARK}"><strong>Meldknop.nl</strong></a>.</li>'
            '<li style="margin-bottom: 5px;">Bel Politie afdeling Zeden via <a href="tel:09008844" style="color: #1E3A8A;"><strong>0900-8844</strong></a>.</li>'
            '<li style="margin-bottom: 0;">Praat met Slachtofferhulp via <a href="tel:09000101" style="color: #1E3A8A;"><strong>0900-0101</strong></a> of je mentor.</li>'
            "</ul>"
        )
    else:
        care_body = (
            f'<p style="margin: 0 0 8px 0;"><strong>{esc(sextortion["coreMessage"])}</strong></p>'
            '<ul style="margin: 0 0 8px 0; padding-left: 20px;">'
            '<li style="margin-bottom: 4px;"><strong>Betaal nooit</strong> en stuur nooit extra foto\'s of video\'s — betalen stopt afpersing zelden.</li>'
            '<li style="margin-bottom: 4px;"><strong>Bewaar bewijs:</strong> maak screenshots van chats, profielen en betaalverzoeken (stuur intieme beelden niet door).</li>'
            f'<li style="margin-bottom: 4px;"><strong>Directe, vertrouwelijke hulp:</strong> <a href="https://helpwanted.nl/" target="_blank" style="{STYLE_LINK_DARK}"><strong>Helpwanted.nl</strong></a> · Politie afdeling Zeden (<a href="tel:09008844" style="color: #1E3A8A;"><strong>0900-8844</strong></a>) · <a href="https://meldknop.nl/" target="_blank" style="{STYLE_LINK_DARK}"><strong>Meldknop.nl</strong></a> · Slachtofferhulp Nederland (<a href="tel:09000101" style="color: #1E3A8A;"><strong>0900-0101</strong></a>).</li>'
            "</ul>"
            f'<p style="margin: 0; font-size: 14px;"><strong>Meldcultuur:</strong> {esc(meldcultuur["coreMessage"])} {esc(meldcultuur["actionGuidance"])}</p>'
        )
    parts.append(
        f'<div style="{STYLE_CARE}">'
        '<h2 style="margin: 0 0 8px 0; font-size: 18px; color: #1E3A8A;">Hulp bij Sextortion, Deepnudes &amp; Afpersing (Zonder Schaamte)</h2>'
        f"{care_body}"
        "</div>"
    )

    # All 13 Official Dutch Meldpunten
    mp_rows: list[str] = []
    for idx, mp in enumerate(meldpunten, start=1):
        td_s = STYLE_TD if idx % 2 == 1 else STYLE_TD_ALT
        sit = N1_MELD_SITUATIES.get(mp["id"], mp["situatie"]) if is_n1 else mp["situatie"]
        contact_bits: list[str] = []
        if mp["phone"]:
            thref = _tel_href(mp["phone"])
            if thref:
                contact_bits.append(f'<a href="{esc(thref)}" style="{STYLE_LINK_RED}"><strong>{esc(mp["phone"])}</strong></a>')
            else:
                contact_bits.append(f'<strong>{esc(mp["phone"])}</strong>')
        if mp["url"] and mp["domain"]:
            contact_bits.append(f'<a href="{esc(mp["url"])}" target="_blank" style="{STYLE_LINK_DARK}">{esc(mp["domain"])}</a>')
        mp_rows.append(
            "<tr>"
            f'<td style="{td_s}"><strong>{esc(mp["name"])}</strong></td>'
            f'<td style="{td_s}">{esc(sit)}</td>'
            f'<td style="{td_s}">{"<br/>".join(contact_bits) or "—"}</td>'
            "</tr>"
        )
    parts.append(
        f'<div style="{STYLE_CARD}">'
        f'<h2 style="{STYLE_H2}">Alle 13 Officiële Nederlandse Meldpunten</h2>'
        f'<table style="{STYLE_TABLE}">'
        "<thead><tr>"
        f'<th scope="col" style="{STYLE_TH}">Meldpunt / Tool</th>'
        f'<th scope="col" style="{STYLE_TH}">Wanneer gebruik je dit?</th>'
        f'<th scope="col" style="{STYLE_TH}">Contact / Website</th>'
        "</tr></thead>"
        f'<tbody>{"".join(mp_rows)}</tbody>'
        "</table>"
        "</div>"
    )

    # All 6 Supporting Tools
    t_rows: list[str] = []
    for idx, tool in enumerate(tools, start=1):
        td_s = STYLE_TD if idx % 2 == 1 else STYLE_TD_ALT
        sit = N1_TOOL_SITUATIES.get(tool["id"], tool["situatie"]) if is_n1 else tool["situatie"]
        link_html = (
            f'<a href="{esc(tool["url"])}" target="_blank" style="{STYLE_LINK_RED}"><strong>{esc(tool["domain"])}</strong></a>'
            if tool["url"] and tool["domain"]
            else esc(tool["domain"] or "—")
        )
        t_rows.append(
            "<tr>"
            f'<td style="{td_s}"><strong>{esc(tool["name"])}</strong></td>'
            f'<td style="{td_s}">{esc(sit)}</td>'
            f'<td style="{td_s}">{link_html}</td>'
            "</tr>"
        )
    parts.append(
        f'<div style="{STYLE_SURFACE}">'
        f'<h2 style="{STYLE_H2}">6 Extra Hulpmiddelen &amp; Check-tools</h2>'
        f'<table style="{STYLE_TABLE}">'
        "<thead><tr>"
        f'<th scope="col" style="{STYLE_TH}">Tool / Organisatie</th>'
        f'<th scope="col" style="{STYLE_TH}">Waarvoor?</th>'
        f'<th scope="col" style="{STYLE_TH}">Website</th>'
        "</tr></thead>"
        f'<tbody>{"".join(t_rows)}</tbody>'
        "</table>"
        "</div>"
    )

    parts.append(_nav_footer(is_n1=is_n1))
    return "\n".join(parts)


def _render_echte_gebeurtenissen_page(spec: PackageSpec, curriculum: dict[str, Any]) -> str:
    is_n1 = spec.is_n1_only
    incidents = curriculum["incidents"]
    stats = curriculum["stats"]

    parts: list[str] = []
    if is_n1:
        parts.append(
            f'<div style="{STYLE_HERO}">'
            '<h2 style="margin: 0 0 6px 0; font-size: 22px; color: #FFFFFF;">Echte Gebeurtenissen (21 Verhalen)</h2>'
            '<p style="margin: 0; font-size: 15px; color: #FFFFFF;">Deze aanvallen zijn echt gebeurd. Zo zie je waarom opletten helpt.</p>'
            "</div>"
        )
        # Compact 1F stats (all 8 curriculum stats mapped with plain 1F metric + explanation)
        stat_items_list: list[str] = []
        for st in stats:
            n1_entry = N1_STAT_SHORT.get(st["id"])
            if n1_entry is not None:
                n1_metric, n1_text = n1_entry
            else:
                n1_metric, n1_text = st["metric"], st["label"]
            stat_items_list.append(
                f'<li style="margin-bottom: 5px;"><strong>{esc(n1_metric)}:</strong> {esc(n1_text)}</li>'
            )
        stat_items = "".join(stat_items_list)
        parts.append(
            f'<div style="{STYLE_SURFACE}">'
            f'<h2 style="{STYLE_H2}">Belangrijke cijfers</h2>'
            f'<ul style="margin: 0; padding-left: 20px;">{stat_items}</ul>'
            "</div>"
        )
        # All 21 verified incidents using ≤11-word lessonSimpleNl
        n1_primary = [inc for inc in incidents if 1 in inc.get("levels", [])]
        n1_extra = [inc for inc in incidents if 1 not in inc.get("levels", [])]

        def _render_n1_inc_table(inc_list: list[dict[str, Any]]) -> str:
            rows: list[str] = []
            for idx, inc in enumerate(inc_list, start=1):
                td_s = STYLE_TD if idx % 2 == 1 else STYLE_TD_ALT
                wks = ", ".join(f"W{w}" for w in inc["weeks"])
                rows.append(
                    "<tr>"
                    f'<td style="{td_s}"><strong>{esc(inc["title"])}</strong><br/><span style="font-size: 12px; color: #4A5A6B;">{esc(inc["dateLabel"])} · {esc(inc["region"])} · {esc(wks)}</span></td>'
                    f'<td style="{td_s}">{esc(inc["lessonSimpleNl"])}</td>'
                    "</tr>"
                )
            return (
                f'<table style="{STYLE_TABLE}">'
                "<thead><tr>"
                f'<th scope="col" style="{STYLE_TH}">Gebeurtenis</th>'
                f'<th scope="col" style="{STYLE_TH}">Wat leer je hiervan?</th>'
                "</tr></thead>"
                f'<tbody>{"".join(rows)}</tbody>'
                "</table>"
            )

        parts.append(
            f'<div style="{STYLE_CARD}">'
            f'<h2 style="{STYLE_H2}">Verhalen voor Niveau 1</h2>'
            f"{_render_n1_inc_table(n1_primary)}"
            "</div>"
        )
        if n1_extra:
            parts.append(
                f'<div style="{STYLE_CARD}">'
                f'<h2 style="{STYLE_H2}">Meer echte verhalen</h2>'
                '<p style="margin: 0 0 8px 0;">Wil je meer lezen? Bekijk ook deze echte aanvallen.</p>'
                f"{_render_n1_inc_table(n1_extra)}"
                "</div>"
            )
        parts.append(_nav_footer(is_n1=True))
        return "\n".join(parts)

    # Full N2–N4 / Master Dossier
    parts.append(
        f'<div style="{STYLE_HERO}">'
        '<h2 style="margin: 0 0 6px 0; font-size: 22px; color: #FFFFFF;">Dossier Echte Gebeurtenissen (21 Geverifieerde Incidenten, 2011–2026)</h2>'
        '<p style="margin: 0; font-size: 15px; color: #FFFFFF;">Alle 21 geverifieerde Nederlandse en internationale cyberincidenten uit deze lessenserie — met aanvalsmethode, impact, les en bronnen.</p>'
        "</div>"
    )

    stat_rows: list[str] = []
    for idx, st in enumerate(stats, start=1):
        td_s = STYLE_TD if idx % 2 == 1 else STYLE_TD_ALT
        stat_rows.append(
            "<tr>"
            f'<td style="{td_s}"><strong>{esc(st["metric"])}</strong></td>'
            f'<td style="{td_s}"><strong>{esc(st["label"])}</strong><br/>{esc(st["detail"])}</td>'
            f'<td style="{td_s}">{esc(st["source"])}</td>'
            "</tr>"
        )
    parts.append(
        f'<div style="{STYLE_SURFACE}">'
        f'<h2 style="{STYLE_H2}">8 Kerncijfers (Nederland &amp; EU)</h2>'
        f'<table style="{STYLE_TABLE}">'
        "<thead><tr>"
        f'<th scope="col" style="{STYLE_TH}">Cijfer</th>'
        f'<th scope="col" style="{STYLE_TH}">Betekenis</th>'
        f'<th scope="col" style="{STYLE_TH}">Bron</th>'
        "</tr></thead>"
        f'<tbody>{"".join(stat_rows)}</tbody>'
        "</table>"
        "</div>"
    )

    parts.append(
        '<h2 style="margin: 18px 0 12px 0; font-size: 20px; color: #1B1918;">'
        "Alle 21 Geverifieerde Incidenten (2011–2026)"
        "</h2>"
    )
    for inc in incidents:
        wks = ", ".join(f"Week {w}" for w in inc["weeks"])
        srcs = ", ".join(inc.get("sources", []))
        parts.append(
            f'<div style="{STYLE_CARD}">'
            f'<p style="margin: 0 0 4px 0; font-size: 12px; color: #4A5A6B;"><strong>{esc(inc["dateLabel"])}</strong> · {esc(inc["region"])} · {esc(wks)}</p>'
            f'<h3 style="{STYLE_H3}">{esc(inc["title"])}</h3>'
            f'<p style="margin: 0 0 6px 0; font-size: 14px;"><strong>Wat gebeurde er:</strong> {esc(inc["mechanism"])}</p>'
            f'<p style="margin: 0 0 6px 0; font-size: 14px;"><strong>Gevolg / impact:</strong> {esc(inc["impact"])}</p>'
            f'<p style="margin: 0 0 6px 0; font-size: 14px; color: #1B1918;"><strong>Belangrijkste les:</strong> {esc(inc["lessonDetailedNl"])}</p>'
            f'<p style="margin: 0; font-size: 12px; color: #4A5A6B;"><em>Bronnen: {esc(srcs)}</em></p>'
            "</div>"
        )

    parts.append(_nav_footer(is_n1=False))
    return "\n".join(parts)


def _render_docentenhandleiding_page(
    spec: PackageSpec,
    curriculum: dict[str, Any],
    base_url: str,
) -> str:
    fw = curriculum["frameworks"]
    levels_data = curriculum["levels"]
    care = curriculum["careGuidelines"]
    legal = curriculum["legalFacts"]

    parts: list[str] = []
    parts.append(
        f'<div style="{STYLE_HERO}">'
        '<p style="margin: 0 0 10px 0;"><span style="display: inline-block; background-color: #FFFFFF; color: #C8102E; padding: 4px 10px; font-size: 13px; border: 1px solid #DCE2EA;"><strong>roc van amsterdam</strong></span><span style="display: inline-block; background-color: #ED1A3B; color: #FFFFFF; padding: 4px 10px; font-size: 13px; border: 1px solid #ED1A3B;"><strong>podium voor talent</strong></span></p><p style="margin: 0 0 6px 0; font-size: 13px; color: #E5E7EB;"><strong>ROC van Amsterdam · Alle mbo-colleges · Docentenhandleiding</strong></p>'
        '<h2 style="margin: 0 0 8px 0; font-size: 22px; color: #FFFFFF;">Verantwoording, Kaders &amp; Beoordeling in Canvas SpeedGrader</h2>'
        f'<p style="margin: 0; font-size: 14px; color: #FFFFFF;">Pakket: <strong>{esc(spec.course_title)}</strong> ({esc(spec.course_code)})</p>'
        "</div>"
    )

    # 1. SpeedGrader & Verification Code
    parts.append(
        f'<div style="{STYLE_SUCCESS}">'
        f'<h2 style="{STYLE_H2}">1. Nakijken in Canvas SpeedGrader &amp; Verificatiecode (FNV-1a)</h2>'
        '<p style="margin: 0 0 8px 0;">Elke praktijkgame ontgrendelt bij <strong>≥80%</strong> score een printbaar/downloadbaar <strong>ROC van Amsterdam Certificaat</strong> (PDF/SVG) én een unieke verificatiecode in het formaat:</p>'
        '<p style="margin: 0 0 8px 0;"><code>ROCVA-N&lt;1-4&gt;-W&lt;1-5&gt;-&lt;SCORE&gt;-&lt;4HEX&gt;</code></p>'
        '<ul style="margin: 0 0 10px 0; padding-left: 20px;">'
        '<li style="margin-bottom: 5px;"><strong>Inlevering door student:</strong> via Canvas-opdracht (<code>online_text_entry</code> voor naam + code, of <code>online_upload</code> voor PDF/SVG/PNG/JPG-certificaat).</li>'
        '<li style="margin-bottom: 5px;"><strong>Algoritme (deterministisch FNV-1a 32-bit):</strong> naam wordt genormaliseerd (trim, lowercase, enkele spaties), gecombineerd tot <code>v1|N&lt;L&gt;|W&lt;W&gt;|&lt;SCORE&gt;|&lt;naam&gt;|ROCVA_CYBER_MBO_2026</code>, gehasht met FNV-1a (<code>0x811c9dc5</code> / <code>0x01000193</code>) en gevouwen tot 4 hex-tekens.</li>'
        f'<li style="margin-bottom: 0;"><strong>Direct controleren:</strong> open de <a href="{esc(base_url)}/docent.html" target="_blank" style="{STYLE_LINK_RED}"><strong>ROCvA Docentenhub &amp; Verificatiecode-Checker (docent.html)</strong></a> om studentcodes in 1 klik te verifiëren en extra Canvas-embedcodes te kopiëren.</li>'
        "</ul>"
        "</div>"
    )

    # 2. Dual-Delivery & Offline Explanation
    parts.append(
        f'<div style="{STYLE_SURFACE}">'
        f'<h2 style="{STYLE_H2}">2. Dual-Delivery: Online Iframe + Offline Standalone Games</h2>'
        '<p style="margin: 0 0 8px 0;">Canvas blokkeert standaard JavaScript bij directe previews in <em>Canvas Bestanden</em> (<code>sandbox="allow-same-origin"</code> zonder <code>allow-scripts</code>). Daarom gebruikt elke opdracht Dual-Delivery:</p>'
        '<ol style="margin: 0 0 8px 0; padding-left: 20px;">'
        f'<li style="margin-bottom: 5px;"><strong>Online in Canvas:</strong> elke opdracht toont de gehoste game via een Canvas-goedgekeurde <code>&lt;iframe&gt;</code> vanaf <code>{esc(base_url)}/games/...html?embed=true</code> (inclusief link om in een nieuw tabblad te openen).</li>'
        '<li style="margin-bottom: 5px;"><strong>100% Offline Fallback:</strong> alle gebruikte losse HTML-games zitten identiek gebundeld onder <em>Bestanden → <code>games/</code></em> en zijn in elke opdracht direct te downloaden (nul externe CDN\'s, werken offline op Chromebooks en iPads).</li>'
        '<li style="margin-bottom: 0;"><strong>Eigen hosting-URL:</strong> wilt u de games op een eigen ROCvA-domein hosten? Bouw de pakketten opnieuw met <code>python3 scripts/build_imscc.py --base-url https://uw-domein.nl/pad</code>.</li>'
        "</ol>"
        "</div>"
    )

    # 3. 4-Level Differentiation Matrix
    lvl_rows: list[str] = []
    for l_num in (1, 2, 3, 4):
        lv = levels_data[str(l_num)]
        td_s = STYLE_TD if l_num % 2 == 1 else STYLE_TD_ALT
        sc = lv["scaffolding"]
        sc_text = f'Hints: {"Aan (" + str(sc["maxHints"]) + ")" if sc["hintsEnabled"] else "Uit"} · Voorlezen: {"Aan" if sc["readAloud"] else "Uit"} · Max zinslengte: {sc["maxSentenceWords"]}w'
        lvl_rows.append(
            "<tr>"
            f'<td style="{td_s}"><strong>{esc(lv["name"])}</strong><br/>{esc(lv["nlqf"])} / {esc(lv["eqf"])}</td>'
            f'<td style="{td_s}">{esc(lv["taalniveau"])}</td>'
            f'<td style="{td_s}"><strong>MBO Raad:</strong> {esc(lv["mboRaad"])}<br/><strong>DigComp:</strong> {esc(lv["digComp"])}<br/><strong>SBB:</strong> {esc(lv["sbb"])}</td>'
            f'<td style="{td_s}">{esc(sc_text)}</td>'
            "</tr>"
        )
    parts.append(
        f'<div style="{STYLE_CARD}">'
        f'<h2 style="{STYLE_H2}">3. Differentiatie over MBO Niveaus 1–4</h2>'
        f'<table style="{STYLE_TABLE}">'
        "<thead><tr>"
        f'<th scope="col" style="{STYLE_TH}">Niveau</th>'
        f'<th scope="col" style="{STYLE_TH}">Taalniveau</th>'
        f'<th scope="col" style="{STYLE_TH}">Kwalificatiekaders</th>'
        f'<th scope="col" style="{STYLE_TH}">Scaffolding in games</th>'
        "</tr></thead>"
        f'<tbody>{"".join(lvl_rows)}</tbody>'
        "</table>"
        "</div>"
    )

    # 4. Qualification Frameworks Matrix
    mbo = fw["mboRaad"]
    dc = fw["digComp"]
    sbb = fw["sbb"]
    bg = fw["burgerschap"]

    dc_rows: list[str] = []
    for idx, (_code, stmt) in enumerate(sorted(dc["statements"].items()), start=1):
        td_s = STYLE_TD if idx % 2 == 1 else STYLE_TD_ALT
        wks = ", ".join(f"W{w}" for w in stmt["weeks"])
        dc_rows.append(
            "<tr>"
            f'<td style="{td_s}"><strong>{esc(stmt["code"])}</strong></td>'
            f'<td style="{td_s}">{esc(stmt["summary"])}</td>'
            f'<td style="{td_s}">{esc(wks)}</td>'
            "</tr>"
        )

    bg_items = "".join(
        f'<li style="margin-bottom: 4px;"><strong>{esc(dim.capitalize())}:</strong> {esc(desc)}</li>'
        for dim, desc in bg["dimensions"].items()
    )
    parts.append(
        f'<div style="{STYLE_CARD}">'
        f'<h2 style="{STYLE_H2}">4. Kwalificatiekaders: MBO Raad 3.1, DigComp 3.0, SBB &amp; Burgerschap 2027</h2>'
        f'<p style="margin: 0 0 6px 0;"><strong>{esc(mbo["title"])} ({esc(mbo["area"])}):</strong></p>'
        '<ul style="margin: 0 0 10px 0; padding-left: 20px;">'
        f'<li style="margin-bottom: 4px;"><strong>4.1 {esc(mbo["competencies"]["4.1"]["title"])}:</strong> {esc(mbo["competencies"]["4.1"]["summary"])}</li>'
        f'<li style="margin-bottom: 4px;"><strong>4.2 {esc(mbo["competencies"]["4.2"]["title"])}:</strong> {esc(mbo["competencies"]["4.2"]["summary"])}</li>'
        f'<li style="margin-bottom: 4px;"><strong>4.3 Welzijn:</strong> {esc(mbo["4.3Note"])}</li>'
        "</ul>"
        f'<p style="margin: 0 0 6px 0;"><strong>SBB Keuzedelen:</strong> <code>{esc(sbb["K0022"]["code"])}</code> ({esc(sbb["K0022"]["title"])}) &amp; <code>{esc(sbb["K0023"]["code"])}</code> ({esc(sbb["K0023"]["title"])}).</p>'
        f'<p style="margin: 0 0 6px 0;"><strong>{esc(bg["title"])}:</strong> {esc(bg["exam2027"]["summary"])}</p>'
        f'<ul style="margin: 0 0 12px 0; padding-left: 20px;">{bg_items}</ul>'
        f'<h3 style="{STYLE_H3}">{esc(dc["title"])} — {esc(dc["area"])} (17 codes)</h3>'
        f'<table style="{STYLE_TABLE}">'
        "<thead><tr>"
        f'<th scope="col" style="{STYLE_TH}">Code</th>'
        f'<th scope="col" style="{STYLE_TH}">Competentiebeschrijving</th>'
        f'<th scope="col" style="{STYLE_TH}">Weken</th>'
        "</tr></thead>"
        f'<tbody>{"".join(dc_rows)}</tbody>'
        "</table>"
        "</div>"
    )

    # 5. Classroom Safety, Sextortion & Legal Facts
    parts.append(
        f'<div style="{STYLE_CARE}">'
        '<h2 style="margin: 0 0 8px 0; font-size: 18px; color: #1E3A8A;">5. Pedagogische Zorgvuldigheid (Sextortion, Meldcultuur &amp; Juridisch)</h2>'
        f'<p style="margin: 0 0 6px 0;"><strong>Sextortion in de klas:</strong> {esc(care["sextortion"]["classroomGuidance"])}</p>'
        f'<p style="margin: 0 0 6px 0;"><strong>Spelontwerp:</strong> {esc(care["sextortion"]["gameplayGuidance"])}</p>'
        f'<p style="margin: 0 0 6px 0;"><strong>Juridische kernfeiten (HALT / Politie / AVG):</strong> Hacken ({esc(legal["hacken"]["maxPrison"])} / {esc(legal["hacken"]["maxFine"])}, alternatief: {esc(legal["hacken"]["positiveAlternative"]["name"])}); Geldezels (witwassen ook bij €0 saldo, strafblad &amp; VOG); ID-uitlenen (Halt / boete / RPS); AVG datalek ({esc(legal["avgDatalek"]["deadlineHours"])} uur bij {esc(legal["avgDatalek"]["authority"])}).</p>'
        '<p style="margin: 0;"><strong>AVG &amp; Privacy:</strong> alle praktijkgames draaien 100% lokaal in de browser (<code>SafeStorage</code> onder sleutel <code>rocva_cyber_v1</code>) zonder cookies van derden, externe trackers of externe CDN-verzoeken.</p>'
        "</div>"
    )

    # 6. Complete 5-Phase Lessons, 3D Models, Supporting Videos & ElevenLabs
    parts.append(
        f'<div style="{STYLE_CARD}">'
        f'<h2 style="{STYLE_H2}">6. Complete 5-Fasen Lessen, 3D-Modellen, Video\'s &amp; ElevenLabs Docentstem</h2>'
        '<p style="margin: 0 0 8px 0;">Elke weekmodule biedt een volledige 5-fasen lesopbouw: <strong>Fase 1 Start &amp; Activeren</strong> → <strong>Fase 2 Interactief 3D-Instructiemodel &amp; Uitlegvideo</strong> → <strong>Fase 3 Echte Praktijkcasus &amp; Checklist</strong> → <strong>Fase 4 Praktijkgame (≥80%)</strong> → <strong>Fase 5 Reflectie &amp; Transfer</strong>.</p>'
        '<ul style="margin: 0; padding-left: 20px;">'
        '<li style="margin-bottom: 5px;"><strong>3D-Modellen &amp; Video-uitleg:</strong> elke week heeft een eigen Canvas-pagina <code>3D-Model &amp; Video-uitleg</code> met zowel de gehoste complete les (<code>?embed=true</code>), een lokaal gebundelde <code>MP4/WebM/VTT</code>-uitlegvideo als de volledige offline lesdownload (<code>Bestanden → lessons/</code>).</li>'
        f'<li style="margin-bottom: 5px;"><strong>Docentenlesplannen &amp; Casus-antwoordsleutels:</strong> alle 20 uitgewerkte lesplannen met werkvormen en bespreekvragen staan printklaar in <a href="{esc(base_url)}/docent.html#lesplannen" target="_blank" style="{STYLE_LINK_RED}"><strong>docent.html#lesplannen</strong></a>.</li>'
        '<li style="margin-bottom: 0;"><strong>Eigen stem via ElevenLabs:</strong> genereer alle 200 Nederlandse clips met <code>python3 scripts/generate_elevenlabs_audio.py --voice-id &lt;ID&gt; --mux-videos</code>. Zolang er geen MP3-bestanden gegenereerd zijn, gebruiken lessen automatisch de browser-voorleesstem (<code>nl-NL</code>) en ondertiteling.</li>'
        "</ul>"
        "</div>"
    )

    parts.append(_nav_footer(is_n1=False))
    return "\n".join(parts)


def _render_week_uitleg_page(
    *,
    level: int,
    week: int,
    curriculum: dict[str, Any],
    manifest: dict[str, Any],
    asg_id: str,
    lesson_week: dict[str, Any] | None = None,
) -> str:
    is_n1 = level == 1
    lcfg = manifest["levels"][str(level)]
    week_meta = next(w for w in curriculum["weeks"] if int(w["week"]) == week)
    lvl_meta = curriculum["levels"][str(level)]

    incidents_by_id = {inc["id"]: inc for inc in curriculum["incidents"]}
    meld_by_id = {m["id"]: m for m in curriculum["meldpunten"]}
    tools_by_id = {t["id"]: t for t in curriculum["supportingTools"]}
    regels_by_id = {r["id"]: r for r in curriculum["basisregels"]}
    rfs_by_id = {rf["id"]: rf for rf in curriculum["redFlags"]}
    stats_by_id = {st["id"]: st for st in curriculum["stats"]}

    parts: list[str] = []

    # Hero
    if is_n1:
        parts.append(
            f'<div style="{STYLE_HERO}">'
            f'<p style="margin: 0 0 6px 0; font-size: 13px; color: #E5E7EB;"><strong>Week {week} van 5 · MBO Niveau 1 (Entree)</strong></p>'
            f'<h2 style="margin: 0 0 6px 0; font-size: 22px; color: #FFFFFF;">{esc(manifest["shortTitle"])}</h2>'
            f'<p style="margin: 0 0 8px 0; font-size: 15px; color: #FFFFFF;">{esc(lcfg["subtitle"])}</p>'
            f'<p style="margin: 0; font-size: 14px; color: #E5E7EB;"><strong>Kernregel:</strong> {esc(manifest["themeRule"])}</p>'
            "</div>"
        )
    else:
        parts.append(
            f'<div style="{STYLE_HERO}">'
            f'<p style="margin: 0 0 6px 0; font-size: 13px; color: #E5E7EB;"><strong>Week {week} van 5 · {esc(lcfg["levelName"])} · {esc(lcfg["taalniveau"])}</strong></p>'
            f'<h2 style="margin: 0 0 6px 0; font-size: 22px; color: #FFFFFF;">{esc(manifest["title"])}</h2>'
            f'<p style="margin: 0 0 8px 0; font-size: 15px; color: #FFFFFF;">{esc(lcfg["subtitle"])}</p>'
            f'<p style="margin: 0; font-size: 14px; color: #E5E7EB;"><strong>Kernregel:</strong> {esc(manifest["themeRule"])}</p>'
            "</div>"
        )

    # 1. Leerdoelen
    ld_items = "".join(f'<li style="margin-bottom: 5px;">{esc(item)}</li>' for item in lcfg["leerdoelen"])
    parts.append(
        f'<div style="{STYLE_SURFACE}">'
        f'<h2 style="{STYLE_H2}">Wat leer je deze week?</h2>'
        f'<ul style="margin: 0; padding-left: 20px;">{ld_items}</ul>'
        "</div>"
    )

    # 2. Manifest introHtml (defensively Canvas-filtered; h3 sits under h2)
    safe_intro = sanitize_intro_html(lcfg["introHtml"])
    parts.append(
        f'<div style="{STYLE_CARD}">'
        f'<h2 style="{STYLE_H2}">Lesuitleg &amp; Achtergrond</h2>'
        f"{safe_intro}"
        "</div>"
    )

    # 3. Week-Specific Highlight Box (AI Warning in W1/W3, Sextortion Care in W5, Legal in W2/W3/W4)
    if week == 1:
        ai_txt = N1_AI_WARNING if is_n1 else curriculum["redFlagsAiWarning"]
        parts.append(
            f'<div style="{STYLE_WARN}">'
            f'<h2 style="margin: 0 0 6px 0; font-size: 17px; color: #78350F;">Let op voor AI-nepmails (NCSC)</h2>'
            f'<p style="margin: 0; color: #78350F;"><strong>{esc(ai_txt)}</strong></p>'
            "</div>"
        )
    elif week == 2:
        if is_n1:
            parts.append(
                f'<div style="{STYLE_DANGER}">'
                '<h2 style="margin: 0 0 6px 0; font-size: 17px; color: #7F1D1D;">Leen nooit je ID of wachtwoord uit</h2>'
                '<p style="margin: 0; color: #7F1D1D;">Een ID uitlenen is strafbaar. Gebruik de KopieID-app en streep je BSN door.</p>'
                "</div>"
            )
        else:
            lf_id = curriculum["legalFacts"]["identiteitsfraude"]
            lf_hk = curriculum["legalFacts"]["hacken"]
            parts.append(
                f'<div style="{STYLE_DANGER}">'
                '<h2 style="margin: 0 0 6px 0; font-size: 17px; color: #7F1D1D;">Juridisch &amp; KopieID-app</h2>'
                f'<p style="margin: 0 0 6px 0; color: #7F1D1D;"><strong>{esc(lf_id["offense"])}:</strong> {", ".join(esc(c) for c in lf_id["consequences"])}.</p>'
                f'<p style="margin: 0; color: #7F1D1D;"><strong>{esc(lf_hk["offense"])}:</strong> max. {esc(lf_hk["maxPrison"])} of {esc(lf_hk["maxFine"])} boete ({esc(lf_hk["collateral"])}). Positief alternatief: {esc(lf_hk["positiveAlternative"]["name"])}.</p>'
                "</div>"
            )
    elif week == 3:
        if is_n1:
            parts.append(
                f'<div style="{STYLE_DANGER}">'
                '<h2 style="margin: 0 0 6px 0; font-size: 17px; color: #7F1D1D;">Word nooit een geldezel</h2>'
                '<p style="margin: 0; color: #7F1D1D;">Leen nooit je bankpas of pincode uit. Ook bij 0 euro ben je strafbaar.</p>'
                "</div>"
            )
        else:
            lf_ge = curriculum["legalFacts"]["geldezels"]
            parts.append(
                f'<div style="{STYLE_DANGER}">'
                '<h2 style="margin: 0 0 6px 0; font-size: 17px; color: #7F1D1D;">Geldezels, Nepwebshops &amp; AI-Deepfakes</h2>'
                f'<p style="margin: 0 0 6px 0; color: #7F1D1D;"><strong>{esc(lf_ge["offense"])}:</strong> ook bij €0 saldo strafbaar als witwassen — gevolgen: {", ".join(esc(c) for c in lf_ge["consequences"])}.</p>'
                '<p style="margin: 0; color: #7F1D1D;">Check verkopers vooraf op <code>politie.nl/checkdeverkoper</code>, tweedehands spullen op <code>stopheling.nl</code> en crypto-/beleggingsaanbieders via de <strong>AFM-registers</strong>. Hang bij bankhelpdeskfraude (AnyDesk/TeamViewer) direct op!</p>'
                "</div>"
            )
    elif week == 4:
        if is_n1:
            parts.append(
                f'<div style="{STYLE_WARN}">'
                '<h2 style="margin: 0 0 6px 0; font-size: 17px; color: #78350F;">Veilige wifi, updates en back-ups</h2>'
                '<p style="margin: 0; color: #78350F;">Gebruik Publicroam of je eigen 4G/5G. Installeer updates snel. Maak een losse back-up.</p>'
                "</div>"
            )
        else:
            lf_avg = curriculum["legalFacts"]["avgDatalek"]
            parts.append(
                f'<div style="{STYLE_WARN}">'
                '<h2 style="margin: 0 0 6px 0; font-size: 17px; color: #78350F;">Ransomware, Publicroam, No More Ransom &amp; AVG 72-uursmeldplicht</h2>'
                '<p style="margin: 0 0 6px 0; color: #78350F;">Kies onderweg voor <strong>Publicroam</strong>, eigen hotspot of VPN. Pas de <strong>3-2-1 back-upregel</strong> toe (inclusief offline kopie). Betaal bij ransomware nooit zomaar losgeld: koppel besmette apparaten direct los van het netwerk, bewaar bewijs en check gratis decryptietools op <strong>No More Ransom (nomoreransom.org)</strong>.</p>'
                f'<p style="margin: 0; color: #78350F;"><strong>AVG-meldplicht ({esc(lf_avg["deadlineHours"])} uur):</strong> {esc(lf_avg["trigger"])}</p>'
                "</div>"
            )
    elif week == 5:
        if is_n1:
            parts.append(
                f'<div style="{STYLE_CARE}">'
                '<h2 style="margin: 0 0 6px 0; font-size: 17px; color: #1E3A8A;">Sextortion: het is niet jouw schuld</h2>'
                '<p style="margin: 0 0 6px 0; color: #1E3A8A;"><strong>Het is niet jouw schuld.</strong> Betaal niet en stuur geen nieuwe beelden.</p>'
                '<p style="margin: 0; color: #1E3A8A;">Vraag hulp bij <strong>Helpwanted.nl</strong> of <strong>Meldknop.nl</strong>. Bel Politie Zeden (<strong>0900-8844</strong>) of Slachtofferhulp (<strong>0900-0101</strong>).</p>'
                "</div>"
            )
        else:
            sx = curriculum["careGuidelines"]["sextortion"]
            mc = curriculum["careGuidelines"]["meldcultuur"]
            parts.append(
                f'<div style="{STYLE_CARE}">'
                '<h2 style="margin: 0 0 6px 0; font-size: 17px; color: #1E3A8A;">Welzijn, Sextortion &amp; Open Meldcultuur</h2>'
                f'<p style="margin: 0 0 6px 0; color: #1E3A8A;"><strong>{esc(sx["coreMessage"])}</strong> Betaal niet, stuur niets extra, bewaar screenshots en schakel direct <strong>Helpwanted.nl</strong>, Politie afdeling Zeden (<strong>0900-8844</strong>), <strong>Meldknop.nl</strong> of Slachtofferhulp (<strong>0900-0101</strong>) in.</p>'
                f'<p style="margin: 0; color: #1E3A8A;"><strong>Meldcultuur:</strong> {esc(mc["coreMessage"])} {esc(mc["actionGuidance"])}</p>'
                "</div>"
            )

    # 4. Basisregels & Rode Vlaggen for this week
    week_regels = [regels_by_id[rid] for rid in week_meta["basisregelIds"] if rid in regels_by_id]
    week_rfs = [rfs_by_id[rfid] for rfid in week_meta["redFlagIds"] if rfid in rfs_by_id]
    reg_lis = "".join(
        (
            f'<li style="margin-bottom: 6px;"><strong>{esc(r["rule"])}</strong><br/>{esc(r["simpleNl"])}</li>'
            if is_n1
            else f'<li style="margin-bottom: 5px;"><strong>{esc(r["rule"])}</strong> {esc(r["explanation"])}</li>'
        )
        for r in week_regels
    )
    rf_lis = "".join(
        (
            f'<li style="margin-bottom: 6px;"><strong>{esc(rf["label"])}</strong><br/>{esc(rf["simpleNl"])}</li>'
            if is_n1
            else f'<li style="margin-bottom: 5px;"><strong>{esc(rf["label"])}:</strong> {esc(rf["description"])}</li>'
        )
        for rf in week_rfs
    )
    parts.append(
        f'<div style="{STYLE_CARD}">'
        f'<h2 style="{STYLE_H2}">Basisregels &amp; Rode Vlaggen (Week {week})</h2>'
        f'<ul style="margin: 0 0 10px 0; padding-left: 20px;">{reg_lis}</ul>'
        + (f'<h3 style="{STYLE_H3}">Let extra op deze rode vlaggen</h3><ul style="margin: 0; padding-left: 20px;">{rf_lis}</ul>' if rf_lis else "")
        + "</div>"
    )

    # 5. Level-specific depth card for N3 & N4
    if level == 3:
        topics = ", ".join(week_meta.get("primaryTopics", []))
        parts.append(
            f'<div style="{STYLE_SURFACE}">'
            f'<h2 style="{STYLE_H2}">BPV &amp; Stage-verdieping (MBO Niveau 3 — {esc(lvl_meta["mboRaad"])})</h2>'
            f'<p style="margin: 0 0 6px 0;"><strong>Beroepsfocus:</strong> {esc(lvl_meta["autonomyNl"])}</p>'
            f'<p style="margin: 0;"><strong>Kernonderwerpen deze week:</strong> {esc(topics)}.</p>'
            "</div>"
        )
    elif level == 4:
        topics = ", ".join(week_meta.get("primaryTopics", []))
        n4_focus = {
            1: "Analyseer e-mailheaders (SPF, DKIM, DMARC, Return-Path), doorzie CEO-fraude (Pathé/Bol.com) en coach een collega zonder te beschuldigen.",
            2: "Beoordeel RDP/M365-hardening, least-privilege RBAC (GGD/Politie NL) en stel een praktisch account-herstelprotocol op.",
            3: "Herken EBA address poisoning (volledige hex-vergelijking), verdedig het 4-ogenprincipe tegen AI-deepfakes (Arup $25M) en wijs recovery scams af.",
            4: "Pas SOC-netwerksegmentatie, out-of-band crisiscommunicatie (TU/e 2025) en de AVG 72-uursmeldplicht (AP) toe bij een ransomware-uitbraak.",
            5: "Beoordeel een complexe incidentketen op juridische/AVG-meldplicht, IBAN-spookfactuurcontrole en stimuleer een veilige meldcultuur (DigComp CS4.1.11 / CS4.2.18).",
        }[week]
        parts.append(
            f'<div style="{STYLE_SURFACE}">'
            f'<h2 style="{STYLE_H2}">Middenkader &amp; Governance-verdieping (MBO Niveau 4 — {esc(lvl_meta["mboRaad"])})</h2>'
            f'<p style="margin: 0 0 6px 0;"><strong>Professionele rol:</strong> {esc(n4_focus)}</p>'
            f'<p style="margin: 0;"><strong>Kernonderwerpen:</strong> {esc(topics)}.</p>'
            "</div>"
        )

    # 6. Verified Real-World Incidents for this Level & Week (using manifest incidentIds!)
    inc_cards: list[str] = []
    for inc_id in lcfg["incidentIds"]:
        inc = incidents_by_id.get(inc_id)
        if not inc:
            continue
        if is_n1:
            inc_cards.append(
                f'<li style="margin-bottom: 8px;"><strong>{esc(inc["title"])}</strong><br/>{esc(inc["lessonSimpleNl"])}</li>'
            )
        else:
            inc_cards.append(
                f'<li style="margin-bottom: 10px;"><strong>{esc(inc["title"])} ({esc(inc["dateLabel"])}, {esc(inc["region"])}):</strong> '
                f'{esc(inc["mechanism"])} <em>Impact:</em> {esc(inc["impact"])} '
                f'<strong>Les:</strong> {esc(inc["lessonDetailedNl"])}</li>'
            )
    if inc_cards:
        parts.append(
            f'<div style="{STYLE_CARD}">'
            f'<h2 style="{STYLE_H2}">Echte Gebeurtenissen bij Week {week}</h2>'
            f'<ul style="margin: 0 0 8px 0; padding-left: 20px;">{"".join(inc_cards)}</ul>'
            f'<p style="margin: 0; font-size: 14px;"><a href="$WIKI_REFERENCE$/pages/echte-gebeurtenissen" style="{STYLE_LINK_RED}"><strong>'
            + ("Bekijk alle 21 verhalen" if is_n1 else "Bekijk het volledige dossier met alle 21 geverifieerde incidenten")
            + "</strong></a></p>"
            "</div>"
        )

    # 7. Relevant Stats (N2–N4)
    if not is_n1:
        w_stats = [stats_by_id[sid] for sid in week_meta.get("statIds", []) if sid in stats_by_id]
        if w_stats:
            st_items = "".join(
                f'<li style="margin-bottom: 4px;"><strong>{esc(st["metric"])}</strong> — {esc(st["detail"])} <em>({esc(st["source"])})</em></li>'
                for st in w_stats
            )
            parts.append(
                f'<div style="{STYLE_CARD}">'
                f'<h2 style="{STYLE_H2}">Cijfers uit de praktijk</h2>'
                f'<ul style="margin: 0; padding-left: 20px;">{st_items}</ul>'
                "</div>"
            )

    # 8. Week Meldpunten & Supporting Tools Quick Card
    m_items: list[str] = []
    for mid in week_meta.get("meldpuntIds", []):
        mp = meld_by_id.get(mid)
        if not mp:
            continue
        sit = N1_MELD_SITUATIES.get(mid, mp["situatie"]) if is_n1 else mp["situatie"]
        if is_n1:
            phone_lbl = f' · {esc(mp["phone"])}' if mp["phone"] and mid != "eigen-bank" else ""
            dom_lbl = f' ({esc(mp["domain"])})' if mp["domain"] else ""
            m_items.append(
                f'<li style="margin-bottom: 6px;"><strong>{esc(mp["name"])}{phone_lbl}</strong>{dom_lbl}<br/>{esc(sit)}</li>'
            )
        else:
            extra = f' — <strong>{esc(mp["phone"])}</strong>' if mp["phone"] else ""
            dom = f' ({esc(mp["domain"])})' if mp["domain"] else ""
            m_items.append(f'<li style="margin-bottom: 4px;"><strong>{esc(mp["name"])}{dom}{extra}:</strong> {esc(sit)}</li>')
    for tid in week_meta.get("supportingToolIds", []):
        tl = tools_by_id.get(tid)
        if not tl:
            continue
        sit = N1_TOOL_SITUATIES.get(tid, tl["situatie"]) if is_n1 else tl["situatie"]
        if is_n1:
            m_items.append(
                f'<li style="margin-bottom: 6px;"><strong>{esc(tl["name"])}</strong> ({esc(tl["domain"])})<br/>{esc(sit)}</li>'
            )
        else:
            m_items.append(f'<li style="margin-bottom: 4px;"><strong>{esc(tl["name"])} ({esc(tl["domain"])}):</strong> {esc(sit)}</li>')
    if m_items:
        parts.append(
            f'<div style="{STYLE_CARD}">'
            f'<h2 style="{STYLE_H2}">' + ("Hulp en meldpunten" if is_n1 else f"Meldpunten &amp; Check-tools voor Week {week}") + "</h2>"
            f'<ul style="margin: 0 0 8px 0; padding-left: 20px;">{"".join(m_items)}</ul>'
            f'<p style="margin: 0; font-size: 14px;"><a href="$WIKI_REFERENCE$/pages/stappenplan-en-meldpunten" style="{STYLE_LINK_RED}"><strong>'
            + ("Bekijk alle 13 meldpunten" if is_n1 else "Open het volledige 8-stappenplan &amp; alle 13 meldpunten")
            + "</strong></a></p>"
            "</div>"
        )

    # 8b. Round 4 Fase 3 Praktijkcasus, Checklist & 3D/Video Link (strict N1 <= 12w/zin!)
    if lesson_week and isinstance(lesson_week.get("levels"), dict):
        lv_les = lesson_week["levels"].get(str(level))
        if isinstance(lv_les, dict):
            dossier = lv_les.get("caseDossier") or {}
            chk_items = dossier.get("checklistItems") or []
            chk_li = "".join(
                f'<li style="margin-bottom: 4px;">{esc(str(ci.get("text", "")))}</li>'
                for ci in chk_items
                if isinstance(ci, dict) and ci.get("text")
            )
            if dossier.get("title") or chk_li:
                parts.append(
                    f'<div style="{STYLE_CARD}">'
                    f'<h2 style="{STYLE_H2}">'
                    + (f"Casus: {esc(str(dossier.get('title', '')))}" if is_n1 else f"Fase 3 — Echte Praktijkcasus: {esc(str(dossier.get('title', '')))}")
                    + "</h2>"
                    + (f'<p style="margin: 0 0 8px 0;">{esc(str(dossier.get("scenarioNl", "")))}</p>' if dossier.get("scenarioNl") else "")
                    + (f'<h3 style="{STYLE_H3}">{esc(str(dossier.get("checklistTitle", "Checklist")))}</h3><ul style="margin: 0; padding-left: 20px;">{chk_li}</ul>' if chk_li else "")
                    + "</div>"
                )
            vid_slug = f"n{level}-week-{week}-3d-video"
            parts.append(
                f'<div style="{STYLE_SURFACE}">'
                f'<h2 style="{STYLE_H2}">' + ("3D-model en video" if is_n1 else "Fase 2 — Interactief 3D-Model &amp; Uitlegvideo") + "</h2>"
                + (
                    '<p style="margin: 0 0 10px 0;">Bekijk het 3D-model en de korte video.</p>'
                    if is_n1
                    else f'<p style="margin: 0 0 10px 0;">Verken het 3D-model <strong>{esc(str(lesson_week.get("model3dTitle", "")))}</strong> en bekijk de uitlegvideo voor Week {week}.</p>'
                )
                + f'<p style="margin: 0;"><a href="$WIKI_REFERENCE$/pages/{esc(vid_slug)}" style="{STYLE_LINK_DARK}"><strong>'
                + ("Open 3D-model en video" if is_n1 else f"Open 3D-Model &amp; Video-uitleg Week {week} (Niveau {level})")
                + "</strong></a></p>"
                + "</div>"
            )

    # 9. CTA to Assignment
    cta_text = (
        f"Start de game: {lcfg['gameTitle']}"
        if is_n1
        else f"Ga naar Praktijkopdracht Week {week}: {lcfg['gameTitle']} (≥80%)"
    )
    parts.append(
        f'<div style="{STYLE_SOFT_RED}">'
        f'<h2 style="{STYLE_H2}">' + ("Klaar om te oefenen?" if is_n1 else "Aan de slag met de praktijkgame") + "</h2>"
        + (
            '<p style="margin: 0 0 12px 0;">Speel de game. Haal minimaal 80% voor jouw certificaat.</p>'
            if is_n1
            else f'<p style="margin: 0 0 12px 0;">Oefen de stof direct in de interactieve HTML-game en behaal minimaal <strong>{int(lcfg["passThreshold"])}%</strong> om je ROCvA Certificaat en verificatiecode in te leveren.</p>'
        )
        + f'<p style="margin: 0;"><a href="$CANVAS_OBJECT_REFERENCE$/assignments/{esc(asg_id)}" style="{STYLE_BTN_RED}"><strong>{esc(cta_text)}</strong></a></p>'
        "</div>"
    )

    # 10. Framework alignment metadata (inside <details> on N1 so main body stays ultra-clean 1F)
    fw_cfg = lcfg["frameworks"]
    dc_codes = ", ".join(fw_cfg.get("digComp", []))
    if is_n1:
        parts.append(
            '<details style="margin-bottom: 12px; font-size: 13px; color: #4A5A6B;">'
            "<summary><strong>Kaders (voor docenten)</strong></summary>"
            f'<p style="margin: 6px 0 0 0;">MBO Raad 3.1: {esc(fw_cfg["mboRaad"])}. DigComp 3.0: {esc(dc_codes)}. SBB: {esc(fw_cfg["sbb"])}. Burgerschap: {esc(fw_cfg["burgerschap"])}.</p>'
            "</details>"
        )
    else:
        parts.append(
            f'<div style="background-color: #F4F5F7; border: 1px solid #DCE2EA; border-radius: 6px; padding: 12px; margin-bottom: 12px; font-size: 13px; color: #4A5A6B;">'
            f'<strong>Kaderkoppeling Week {week} (Niveau {level}):</strong> '
            f'MBO Raad 3.1: {esc(fw_cfg["mboRaad"])} · '
            f'DigComp 3.0: <code>{esc(dc_codes)}</code> · '
            f'SBB: {esc(fw_cfg["sbb"])} · '
            f'Burgerschap: {esc(fw_cfg["burgerschap"])}'
            "</div>"
        )

    parts.append(_nav_footer(is_n1=is_n1))
    return "\n".join(parts)


def _render_week_3d_video_page(
    *,
    level: int,
    week: int,
    manifest: dict[str, Any],
    lesson_week: dict[str, Any],
    asg_id: str,
    base_url: str,
) -> str:
    """Render Canvas-allowlist-safe Fase 2 3D-Model & Video-uitleg Dual-Delivery wiki page."""
    is_n1 = level == 1
    lv_les = (lesson_week.get("levels") or {}).get(str(level)) or {}
    model_title = str(lesson_week.get("model3dTitle") or manifest["shortTitle"])
    video_title = str(lesson_week.get("videoTitle") or manifest["shortTitle"])
    lesson_filename = f"n{level}-w{week}-les.html"
    hosted_lesson_url = f"{base_url}/lessons/{lesson_filename}"
    embed_lesson_url = f"{hosted_lesson_url}?embed=true"
    offline_lesson_href = (
        f"$IMS-CC-FILEBASE$/lessons/{lesson_filename}?canvas_download=1&amp;canvas_qs_download_frd=1"
    )
    iframe_title = f"Complete Les Week {week}: {model_title} (MBO Niveau {level})"

    parts: list[str] = []
    if is_n1:
        parts.append(
            f'<div style="{STYLE_HERO}">'
            f'<p style="margin: 0 0 6px 0; font-size: 13px; color: #E5E7EB;"><strong>ROC van Amsterdam · Week {week} · Niveau 1</strong></p>'
            f'<h2 style="margin: 0 0 6px 0; font-size: 22px; color: #FFFFFF;">3D-model en video: {esc(manifest["shortTitle"])}</h2>'
            '<p style="margin: 0; font-size: 14px; color: #FFFFFF;">Draai het 3D-model. Kijk daarna de korte video.</p>'
            "</div>"
        )
    else:
        parts.append(
            f'<div style="{STYLE_HERO}">'
            f'<p style="margin: 0 0 6px 0; font-size: 13px; color: #E5E7EB;"><strong>ROC van Amsterdam (Alle mbo-colleges) · Week {week} · MBO Niveau {level}</strong></p>'
            f'<h2 style="margin: 0 0 6px 0; font-size: 22px; color: #FFFFFF;">Fase 2 — 3D-Model &amp; Video-uitleg: {esc(model_title)}</h2>'
            '<p style="margin: 0; font-size: 14px; color: #FFFFFF;">Interactieve complete les met 3D-model, uitlegvideo, echte casus en offline download.</p>'
            "</div>"
        )

    # Dual-Delivery 1: Hosted HTTPS iframe to Complete Lesson (?embed=true)
    parts.append(
        f'<div style="{STYLE_CARD}">'
        f'<h2 style="{STYLE_H2}">' + ("1. Interactief 3D-model" if is_n1 else "1. Interactieve Complete Les (3D-Model, Video &amp; Casus)") + "</h2>"
        + (
            '<p style="margin: 0 0 10px 0;">Gebruik de 5 knoppen. Zo leer je alle stappen.</p>'
            if is_n1
            else '<p style="margin: 0 0 10px 0;">Verken alle 5 stappen van het interactieve 3D-model en de geanimeerde Video Studio rechtstreeks in Canvas:</p>'
        )
        + f'<iframe src="{esc(embed_lesson_url)}" title="{esc(iframe_title)}" '
        + 'width="100%" height="860" '
        + 'style="width: 100%; height: 860px; border: 1px solid #DCE2EA; border-radius: 8px; background-color: #FFFFFF; display: block;" '
        + 'allowfullscreen="allowfullscreen" allow="fullscreen" loading="lazy"></iframe>'
        + '<p style="margin: 10px 0 0 0; font-size: 14px;">'
        + f'<a href="{esc(hosted_lesson_url)}" target="_blank" style="{STYLE_LINK_RED}"><strong>'
        + ("Open les in nieuw tabblad" if is_n1 else "Open complete les op volledig scherm")
        + "</strong></a> · "
        + f'<a href="{offline_lesson_href}" style="{STYLE_LINK_DARK}"><strong>'
        + ("Download offline les" if is_n1 else f"Download offline complete les ({esc(lesson_filename)})")
        + "</strong></a></p>"
        + "</div>"
    )

    # Dual-Delivery 2: Native Canvas HTML5 <video> with bundled MP4 + WebM + Dutch WebVTT
    parts.append(
        f'<div style="{STYLE_SURFACE}">'
        f'<h2 style="{STYLE_H2}">' + (f"2. Video: {esc(video_title)}" if is_n1 else f"2. Lokale Uitlegvideo — {esc(video_title)}") + "</h2>"
        + (
            '<p style="margin: 0 0 10px 0;">Deze video werkt ook zonder externe website.</p>'
            if is_n1
            else '<p style="margin: 0 0 10px 0;">Direct afspeelbare micro-video met Nederlandse ondertiteling (lokaal meegeleverd in dit Canvas-pakket):</p>'
        )
        + '<video controls="controls" playsinline="playsinline" preload="metadata" width="854" height="480">\n'
        + f'  <source src="$IMS-CC-FILEBASE$/media/w{week}-uitleg.mp4" type="video/mp4"/>\n'
        + f'  <source src="$IMS-CC-FILEBASE$/media/w{week}-uitleg.webm" type="video/webm"/>\n'
        + f'  <track kind="subtitles" srclang="nl" label="Nederlands" src="$IMS-CC-FILEBASE$/media/w{week}-uitleg.vtt" default="default"/>\n'
        + "</video>"
        + "</div>"
    )

    # Accessible full Dutch transcript & 5 3D step summaries inside <details>
    narr_items = lv_les.get("videoNarration") or []
    scenes = lesson_week.get("videoScenes") or []
    transcript_rows: list[str] = []
    for idx, nr in enumerate(narr_items):
        sc_t = str((scenes[idx] if idx < len(scenes) else {}).get("title") or f"Scène {idx + 1}")
        txt = str(nr.get("text") or "")
        transcript_rows.append(f'<li style="margin-bottom: 6px;"><strong>Scène {idx + 1} ({esc(sc_t)}):</strong> {esc(txt)}</li>')

    step_rows: list[str] = []
    for st in lv_les.get("model3dSteps") or []:
        step_rows.append(
            f'<li style="margin-bottom: 5px;"><strong>Stap {esc(str(st.get("step", "")))} — {esc(str(st.get("title", "")))} ({esc(str(st.get("pillar", "")))}):</strong> {esc(str(st.get("body", "")))}</li>'
        )

    parts.append(
        '<details style="background-color: #FFFFFF; border: 1px solid #DCE2EA; border-radius: 8px; padding: 14px; margin-bottom: 14px;">'
        "<summary><strong>Uitgeschreven tekst (transcript) &amp; 5 stappen uit het 3D-model</strong></summary>"
        '<h3 style="margin: 12px 0 6px 0; font-size: 16px; color: #1B1918;">Video-transcript</h3>'
        f'<ol style="margin: 0 0 12px 0; padding-left: 20px;">{"".join(transcript_rows)}</ol>'
        '<h3 style="margin: 10px 0 6px 0; font-size: 16px; color: #1B1918;">5 Stappen 3D-instructiemodel</h3>'
        f'<ol style="margin: 0; padding-left: 20px;">{"".join(step_rows)}</ol>'
        "</details>"
    )

    # Next step CTA to Assignment
    parts.append(
        f'<div style="{STYLE_SOFT_RED}">'
        '<p style="margin: 0;">'
        f'<a href="$WIKI_REFERENCE$/pages/n{level}-week-{week}-uitleg" style="{STYLE_LINK_DARK}"><strong>'
        + ("Terug naar uitleg" if is_n1 else f"Terug naar Uitleg &amp; Casus Week {week}")
        + "</strong></a> · "
        f'<a href="$CANVAS_OBJECT_REFERENCE$/assignments/{esc(asg_id)}" style="{STYLE_LINK_RED}"><strong>'
        + ("Start praktijkgame" if is_n1 else f"Ga naar Praktijkgame Week {week} (≥80%)")
        + "</strong></a></p>"
        "</div>"
    )

    parts.append(_nav_footer(is_n1=is_n1))
    return "\n".join(parts)


def _render_assignment_html(
    *,
    level: int,
    week: int,
    slug: str,
    lcfg: dict[str, Any],
    base_url: str,
) -> str:
    """Render producer-strict CanvasSanitize Dual-Delivery Assignment HTML."""
    is_n1 = level == 1
    game_title = str(lcfg["gameTitle"])
    subtitle = str(lcfg["subtitle"])
    level_name = str(lcfg["levelName"])
    game_filename = f"n{level}-w{week}-{slug}.html"
    hosted_url = f"{base_url}/games/{game_filename}"
    embed_url = f"{hosted_url}?embed=true"
    offline_href = f"$IMS-CC-FILEBASE$/games/{game_filename}?canvas_download=1&amp;canvas_qs_download_frd=1"
    clean_title = _clean_game_title_for_level(game_title, level)
    iframe_title = f"Praktijkgame Week {week}: {clean_title} (MBO Niveau {level})"
    doc_title = f"Assignment: {_format_assignment_title(week, game_title, level)}"

    if is_n1:
        header_block = (
            f'<div style="{STYLE_SURFACE}">'
            f'<p style="margin: 0 0 6px 0; font-size: 13px; color: #4A5A6B;"><strong>ROC van Amsterdam</strong> · Week {week} · Niveau 1</p>'
            f'<h2 style="{STYLE_H2}">Game: {esc(game_title)}</h2>'
            f'<p style="margin: 0 0 8px 0; font-size: 15px; color: #2B3440;">{esc(subtitle)}</p>'
            f'<p style="margin: 0; font-size: 14px;">Lees eerst de <a href="$WIKI_REFERENCE$/pages/n1-week-{week}-uitleg" style="{STYLE_LINK_RED}"><strong>uitleg van Week {week}</strong></a>. Bekijk ook het <a href="$WIKI_REFERENCE$/pages/n1-week-{week}-3d-video" style="{STYLE_LINK_DARK}"><strong>3D-model en de video</strong></a>.</p>'
            "</div>"
        )
        fallback_block = (
            f'<div style="{STYLE_CARD}">'
            '<p style="margin: 0 0 8px 0; color: #1B1918;"><strong>Werkt het spel niet hier?</strong></p>'
            '<ul style="margin: 0; padding-left: 20px; color: #2B3440; font-size: 14px;">'
            f'<li style="margin-bottom: 6px;"><strong>Online:</strong> <a href="{esc(hosted_url)}" target="_blank" style="{STYLE_LINK_RED}"><strong>Open het spel in een nieuw tabblad</strong></a>.</li>'
            f'<li style="margin-bottom: 0;"><strong>Offline:</strong> <a href="{offline_href}" style="{STYLE_LINK_DARK}"><strong>Download {esc(game_filename)}</strong></a>. Open het bestand in je browser.</li>'
            "</ul>"
            "</div>"
        )
        submit_block = (
            f'<div style="{STYLE_SOFT_RED}">'
            f'<h3 style="{STYLE_H3}">Inleveren en Fase 5 Reflectie (minimaal 80%)</h3>'
            '<ol style="margin: 0; padding-left: 20px; color: #1B1918; font-size: 14px;">'
            '<li style="margin-bottom: 6px;">Speel het hele spel. Haal minimaal <strong>80%</strong>.</li>'
            '<li style="margin-bottom: 6px;">Typ je voor- en achternaam op het certificaat.</li>'
            f'<li style="margin-bottom: 6px;"><strong>Tekstinvoer:</strong> plak je code <code>ROCVA-N1-W{week}-&lt;SCORE&gt;-&lt;4HEX&gt;</code> en je naam.</li>'
            '<li style="margin-bottom: 6px;"><strong>Fase 5 Reflectie:</strong> schrijf op wat jij thuis en op stage doet.</li>'
            '<li style="margin-bottom: 0;"><strong>Of bestand:</strong> upload je <strong>ROC van Amsterdam Certificaat</strong> (PDF of SVG).</li>'
            "</ol>"
            "</div>"
        )
    else:
        header_block = (
            f'<div style="{STYLE_SURFACE}">'
            f'<p style="margin: 0 0 6px 0; font-size: 13px; color: #4A5A6B;"><strong>ROC van Amsterdam (Alle mbo-colleges)</strong> · Week {week} · {esc(level_name)}</p>'
            f'<h2 style="{STYLE_H2}">Praktijkgame — {esc(game_title)}</h2>'
            f'<p style="margin: 0 0 8px 0; font-size: 15px; color: #2B3440;">{esc(subtitle)}</p>'
            f'<p style="margin: 0; font-size: 14px; color: #1B1918;">Bekijk eerst de <a href="$WIKI_REFERENCE$/pages/n{level}-week-{week}-uitleg" style="{STYLE_LINK_RED}"><strong>uitleg &amp; casus van Week {week}</strong></a> en het <a href="$WIKI_REFERENCE$/pages/n{level}-week-{week}-3d-video" style="{STYLE_LINK_DARK}"><strong>3D-model &amp; de video</strong></a>.</p>'
            "</div>"
        )
        fallback_block = (
            f'<div style="{STYLE_CARD}">'
            '<p style="margin: 0 0 8px 0; color: #1B1918;"><strong>Laadt de game niet in Canvas, werk je op een klein scherm of werk je offline?</strong></p>'
            '<ul style="margin: 0; padding-left: 20px; color: #2B3440; font-size: 14px;">'
            f'<li style="margin-bottom: 6px;"><strong>Online (volledig scherm):</strong> <a href="{esc(hosted_url)}" target="_blank" style="{STYLE_LINK_RED}"><strong>Open de praktijkgame in een nieuw tabblad</strong></a></li>'
            f'<li style="margin-bottom: 0;"><strong>Offline / schoolfirewall-alternatief:</strong> <a href="{offline_href}" style="{STYLE_LINK_DARK}"><strong>Download de losse offline HTML-game ({esc(game_filename)})</strong></a> en open het bestand direct in je browser (werkt 100% zonder internet).</li>'
            "</ul>"
            "</div>"
        )
        submit_block = (
            f'<div style="{STYLE_SOFT_RED}">'
            f'<h3 style="{STYLE_H3}">Inleveren &amp; Fase 5 Reflectie voor Canvas SpeedGrader (minimaal 80%)</h3>'
            '<ol style="margin: 0; padding-left: 20px; color: #1B1918; font-size: 14px;">'
            '<li style="margin-bottom: 6px;">Speel alle praktijkopdrachten in de game uit tot een score van <strong>minimaal 80%</strong>.</li>'
            '<li style="margin-bottom: 6px;">Vul op het certificaatscherm je <strong>volledige voor- en achternaam</strong> (en optioneel je klas) in.</li>'
            '<li style="margin-bottom: 6px;"><strong>Fase 5 Reflectie &amp; Transfer:</strong> noteer 1 concreet actiepunt voor thuis/privé en 1 voor je school of stage (BPV) — of gebruik de knop <em>Kopieer reflectie + code</em> in de complete les.</li>'
            '<li style="margin-bottom: 0;">Kies één van deze twee inlevermanieren via de knop <strong>Opdracht inleveren</strong>:'
            '<ul style="margin: 6px 0 0 0; padding-left: 18px;">'
            f'<li style="margin-bottom: 4px;"><strong>Tekstinvoer (snelst):</strong> kopieer en plak je unieke <strong>verificatiecode</strong> in het formaat <code>ROCVA-N{level}-W{week}-&lt;SCORE&gt;-&lt;4HEX&gt;</code> samen met je volledige naam en korte Fase 5 reflectie.</li>'
            '<li><strong>Bestandsupload:</strong> sla je <strong>ROC van Amsterdam Certificaat</strong> op als <strong>PDF</strong> (via <em>Printen / Opslaan als PDF</em>) of download het <strong>SVG-certificaat</strong> (<code>.pdf</code>, <code>.svg</code>, <code>.png</code>, <code>.jpg</code>) en upload dit bestand.</li>'
            "</ul>"
            "</li>"
            "</ol>"
            "</div>"
        )

    iframe_block = (
        '<div style="margin-bottom: 14px;">'
        f'<iframe src="{esc(embed_url)}" title="{esc(iframe_title)}" '
        'width="100%" height="860" '
        'style="width: 100%; height: 860px; border: 1px solid #DCE2EA; border-radius: 8px; background-color: #FFFFFF; display: block;" '
        'allowfullscreen="allowfullscreen" allow="fullscreen" loading="lazy"></iframe>'
        "</div>"
    )

    return (
        "<html>\n"
        "<head>\n"
        '<meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>\n'
        f"<title>{esc(doc_title)}</title>\n"
        "</head>\n"
        "<body>\n"
        f'<div style="{STYLE_WRAP}">\n'
        f"{header_block}\n"
        f"{iframe_block}\n"
        f"{fallback_block}\n"
        f"{submit_block}\n"
        f"{_nav_footer(is_n1=is_n1)}\n"
        "</div>\n"
        "</body>\n"
        "</html>\n"
    )


# ---------------------------------------------------------------------------
# XML Builders (CC 1.1.0 + cccv1p0.xsd)
# ---------------------------------------------------------------------------


def _serialize_xml(root: ET.Element) -> bytes:
    ET.indent(root, space="  ")
    xml_body = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    if not xml_body.endswith(b"\n"):
        xml_body += b"\n"
    return xml_body


def _add_el(parent: ET.Element, tag: str, text: str | None = None, attrib: dict[str, str] | None = None) -> ET.Element:
    el = ET.SubElement(parent, tag, attrib or {})
    if text is not None:
        el.text = text
    return el


def _build_course_settings_xml(spec: PackageSpec, course_id: str) -> bytes:
    ET.register_namespace("", CCC_NS)
    ET.register_namespace("xsi", XSI_NS)
    root = ET.Element(
        f"{{{CCC_NS}}}course",
        {
            "identifier": course_id,
            f"{{{XSI_NS}}}schemaLocation": CCC_SCHEMA_LOC,
        },
    )
    children = (
        ("title", spec.course_title),
        ("course_code", spec.course_code),
        ("is_public", "false"),
        ("is_public_to_auth_users", "false"),
        ("allow_student_wiki_edits", "false"),
        ("allow_wiki_comments", "false"),
        ("default_wiki_editing_roles", "teachers"),
        ("locale", "nl"),
        ("show_total_grade_as_points", "true"),
        ("course_color", "#ED1A3B"),
        ("time_zone", "Europe/Amsterdam"),
        ("default_view", "wiki"),
        ("license", "cc_by_nc_sa"),
        ("group_weighting_scheme", "equal"),
        ("root_account_uuid", "rocva-mbo-cyber-awareness-2026"),
    )
    for tag, val in children:
        _add_el(root, f"{{{CCC_NS}}}{tag}", val)
    return _serialize_xml(root)


def _build_context_xml(spec: PackageSpec, course_id: str) -> bytes:
    ET.register_namespace("", CCC_NS)
    ET.register_namespace("xsi", XSI_NS)
    root = ET.Element(
        f"{{{CCC_NS}}}context_info",
        {f"{{{XSI_NS}}}schemaLocation": CCC_SCHEMA_LOC},
    )
    for tag, val in (
        ("course_id", course_id),
        ("course_name", spec.course_title),
        ("root_account_id", "rocva-mbo-01"),
        ("root_account_name", "ROC van Amsterdam (Alle mbo-colleges)"),
        ("root_account_uuid", "rocva-mbo-cyber-awareness-2026"),
        ("canvas_domain", "canvas.rocva.nl"),
    ):
        _add_el(root, f"{{{CCC_NS}}}{tag}", val)
    return _serialize_xml(root)


def _build_assignment_groups_xml(
    spec: PackageSpec,
    group_ids: dict[int, str],
    levels_data: dict[str, Any],
) -> bytes:
    ET.register_namespace("", CCC_NS)
    ET.register_namespace("xsi", XSI_NS)
    root = ET.Element(
        f"{{{CCC_NS}}}assignmentGroups",
        {f"{{{XSI_NS}}}schemaLocation": CCC_SCHEMA_LOC},
    )
    weight = "25.0" if spec.is_master else "100.0"
    for pos, lvl in enumerate(spec.levels, start=1):
        grp = _add_el(root, f"{{{CCC_NS}}}assignmentGroup", attrib={"identifier": group_ids[lvl]})
        lvl_name = levels_data[str(lvl)]["name"]
        _add_el(grp, f"{{{CCC_NS}}}title", f"Praktijkgames — {lvl_name}")
        _add_el(grp, f"{{{CCC_NS}}}position", str(pos))
        _add_el(grp, f"{{{CCC_NS}}}group_weight", weight)
    return _serialize_xml(root)


def _build_files_meta_xml(file_entries: list[tuple[str, str]]) -> bytes:
    """Build course_settings/files_meta.xml (NO web_resources/ prefix, NO <category>)."""
    ET.register_namespace("", CCC_NS)
    ET.register_namespace("xsi", XSI_NS)
    root = ET.Element(
        f"{{{CCC_NS}}}fileMeta",
        {f"{{{XSI_NS}}}schemaLocation": CCC_SCHEMA_LOC},
    )
    folders = _add_el(root, f"{{{CCC_NS}}}folders")
    for folder_name in ("games", "lessons", "media"):
        fld = _add_el(folders, f"{{{CCC_NS}}}folder", attrib={"path": folder_name})
        _add_el(fld, f"{{{CCC_NS}}}hidden", "false")
        _add_el(fld, f"{{{CCC_NS}}}locked", "false")

    files_el = _add_el(root, f"{{{CCC_NS}}}files")
    for file_id, display_name in file_entries:
        f_el = _add_el(files_el, f"{{{CCC_NS}}}file", attrib={"identifier": file_id})
        _add_el(f_el, f"{{{CCC_NS}}}display_name", display_name)
        _add_el(f_el, f"{{{CCC_NS}}}hidden", "false")
        _add_el(f_el, f"{{{CCC_NS}}}locked", "false")
        ur = _add_el(
            f_el,
            f"{{{CCC_NS}}}usage_rights",
            attrib={"use_justification": "creative_commons"},
        )
        _add_el(ur, f"{{{CCC_NS}}}legal_copyright", "ROC van Amsterdam (Alle mbo-colleges)")
        _add_el(ur, f"{{{CCC_NS}}}license", "cc_by_nc_sa")
    return _serialize_xml(root)


def _build_assignment_settings_xml(
    *,
    asg_id: str,
    title: str,
    group_id: str,
    position: int,
) -> bytes:
    ET.register_namespace("", CCC_NS)
    ET.register_namespace("xsi", XSI_NS)
    root = ET.Element(
        f"{{{CCC_NS}}}assignment",
        {
            "identifier": asg_id,
            f"{{{XSI_NS}}}schemaLocation": CCC_SCHEMA_LOC,
        },
    )
    fields = (
        ("title", title),
        ("assignment_group_identifierref", group_id),
        ("workflow_state", "published"),
        ("points_possible", "100"),
        ("grading_type", "points"),
        ("submission_types", "online_text_entry,online_upload"),
        ("allowed_extensions", "pdf,png,jpg,jpeg,svg"),
        ("position", str(position)),
        ("omit_from_final_grade", "false"),
        ("hide_in_gradebook", "false"),
        ("peer_reviews", "false"),
        ("automatic_peer_reviews", "false"),
        ("anonymous_peer_reviews", "false"),
        ("has_group_category", "false"),
        ("all_day", "false"),
    )
    for tag, val in fields:
        _add_el(root, f"{{{CCC_NS}}}{tag}", val)
    return _serialize_xml(root)


@dataclass(frozen=True)
class _ModuleItemSpec:
    item_id: str
    content_type: str  # ContextModuleSubHeader | WikiPage | Assignment
    title: str
    indent: int
    identifierref: str | None = None  # MUST be None for ContextModuleSubHeader


@dataclass(frozen=True)
class _ModuleSpec:
    module_id: str
    title: str
    position: int
    items: tuple[_ModuleItemSpec, ...]


def _build_module_meta_xml(modules: list[_ModuleSpec]) -> bytes:
    ET.register_namespace("", CCC_NS)
    ET.register_namespace("xsi", XSI_NS)
    root = ET.Element(
        f"{{{CCC_NS}}}modules",
        {f"{{{XSI_NS}}}schemaLocation": CCC_SCHEMA_LOC},
    )
    for mod in modules:
        m_el = _add_el(root, f"{{{CCC_NS}}}module", attrib={"identifier": mod.module_id})
        _add_el(m_el, f"{{{CCC_NS}}}title", mod.title)
        _add_el(m_el, f"{{{CCC_NS}}}workflow_state", "active")
        _add_el(m_el, f"{{{CCC_NS}}}position", str(mod.position))
        _add_el(m_el, f"{{{CCC_NS}}}locked", "false")
        _add_el(m_el, f"{{{CCC_NS}}}require_sequential_progress", "false")
        items_el = _add_el(m_el, f"{{{CCC_NS}}}items")
        for pos, item in enumerate(mod.items, start=1):
            i_el = _add_el(items_el, f"{{{CCC_NS}}}item", attrib={"identifier": item.item_id})
            _add_el(i_el, f"{{{CCC_NS}}}content_type", item.content_type)
            _add_el(i_el, f"{{{CCC_NS}}}workflow_state", "active")
            _add_el(i_el, f"{{{CCC_NS}}}title", item.title)
            if item.content_type != "ContextModuleSubHeader" and item.identifierref:
                _add_el(i_el, f"{{{CCC_NS}}}identifierref", item.identifierref)
            _add_el(i_el, f"{{{CCC_NS}}}position", str(pos))
            _add_el(i_el, f"{{{CCC_NS}}}new_tab", "false")
            _add_el(i_el, f"{{{CCC_NS}}}indent", str(item.indent))
    return _serialize_xml(root)


def _build_imsmanifest_xml(
    *,
    spec: PackageSpec,
    manifest_id: str,
    course_id: str,
    modules: list[_ModuleSpec],
    wiki_resources: list[tuple[str, str]],
    assignment_resources: list[tuple[str, str, str]],
    game_resources: list[tuple[str, str]],
) -> bytes:
    ET.register_namespace("", CC11_NS)
    ET.register_namespace("lom", LOM_RES_NS)
    ET.register_namespace("lomimscc", LOM_MAN_NS)
    ET.register_namespace("xsi", XSI_NS)

    root = ET.Element(
        f"{{{CC11_NS}}}manifest",
        {
            "identifier": manifest_id,
            f"{{{XSI_NS}}}schemaLocation": CC11_SCHEMA_LOC,
        },
    )

    # <metadata>
    md = _add_el(root, f"{{{CC11_NS}}}metadata")
    _add_el(md, f"{{{CC11_NS}}}schema", "IMS Common Cartridge")
    _add_el(md, f"{{{CC11_NS}}}schemaversion", "1.1.0")
    lom = _add_el(md, f"{{{LOM_MAN_NS}}}lom")
    gen = _add_el(lom, f"{{{LOM_MAN_NS}}}general")
    t_el = _add_el(gen, f"{{{LOM_MAN_NS}}}title")
    _add_el(t_el, f"{{{LOM_MAN_NS}}}string", spec.course_title)
    lc = _add_el(lom, f"{{{LOM_MAN_NS}}}lifeCycle")
    contrib = _add_el(lc, f"{{{LOM_MAN_NS}}}contribute")
    dt = _add_el(contrib, f"{{{LOM_MAN_NS}}}date")
    _add_el(dt, f"{{{LOM_MAN_NS}}}dateTime", FIXED_LOM_DATE)
    rights = _add_el(lom, f"{{{LOM_MAN_NS}}}rights")
    car = _add_el(rights, f"{{{LOM_MAN_NS}}}copyrightAndOtherRestrictions")
    _add_el(car, f"{{{LOM_MAN_NS}}}value", "yes")
    rdesc = _add_el(rights, f"{{{LOM_MAN_NS}}}description")
    _add_el(
        rdesc,
        f"{{{LOM_MAN_NS}}}string",
        "CC Attribution Non-Commercial Share Alike - http://creativecommons.org/licenses/by-nc-sa/4.0/",
    )

    # <organizations>
    orgs = _add_el(root, f"{{{CC11_NS}}}organizations")
    org = _add_el(
        orgs,
        f"{{{CC11_NS}}}organization",
        attrib={"identifier": "org_1", "structure": "rooted-hierarchy"},
    )
    lm_item = _add_el(org, f"{{{CC11_NS}}}item", attrib={"identifier": "LearningModules"})
    for mod in modules:
        mod_el = _add_el(lm_item, f"{{{CC11_NS}}}item", attrib={"identifier": mod.module_id})
        _add_el(mod_el, f"{{{CC11_NS}}}title", mod.title)
        for item in mod.items:
            attrib = {"identifier": item.item_id}
            # HARD RULE: ContextModuleSubHeader MUST omit identifierref in BOTH module_meta.xml AND imsmanifest.xml!
            if item.content_type != "ContextModuleSubHeader" and item.identifierref:
                attrib["identifierref"] = item.identifierref
            it_el = _add_el(mod_el, f"{{{CC11_NS}}}item", attrib=attrib)
            _add_el(it_el, f"{{{CC11_NS}}}title", item.title)

    # <resources>
    resources = _add_el(root, f"{{{CC11_NS}}}resources")

    # 1. Mandatory :canvas_cartridge detection resource
    cs_res = _add_el(
        resources,
        f"{{{CC11_NS}}}resource",
        attrib={
            "identifier": course_id,
            "type": "associatedcontent/imscc_xmlv1p1/learning-application-resource",
            "href": "course_settings/canvas_export.txt",
        },
    )
    for fpath in (
        "course_settings/course_settings.xml",
        "course_settings/module_meta.xml",
        "course_settings/assignment_groups.xml",
        "course_settings/files_meta.xml",
        "course_settings/context.xml",
        "course_settings/canvas_export.txt",
    ):
        _add_el(cs_res, f"{{{CC11_NS}}}file", attrib={"href": fpath})

    # 2. Wiki pages
    for wiki_id, wiki_href in wiki_resources:
        w_res = _add_el(
            resources,
            f"{{{CC11_NS}}}resource",
            attrib={
                "identifier": wiki_id,
                "type": "webcontent",
                "href": wiki_href,
            },
        )
        _add_el(w_res, f"{{{CC11_NS}}}file", attrib={"href": wiki_href})

    # 3. Assignments
    for asg_id, html_href, settings_href in assignment_resources:
        a_res = _add_el(
            resources,
            f"{{{CC11_NS}}}resource",
            attrib={
                "identifier": asg_id,
                "type": "associatedcontent/imscc_xmlv1p1/learning-application-resource",
                "href": html_href,
            },
        )
        _add_el(a_res, f"{{{CC11_NS}}}file", attrib={"href": html_href})
        _add_el(a_res, f"{{{CC11_NS}}}file", attrib={"href": settings_href})

    # 4. Bundled offline standalone HTML games
    for file_id, file_href in game_resources:
        g_res = _add_el(
            resources,
            f"{{{CC11_NS}}}resource",
            attrib={
                "identifier": file_id,
                "type": "webcontent",
                "href": file_href,
            },
        )
        _add_el(g_res, f"{{{CC11_NS}}}file", attrib={"href": file_href})

    return _serialize_xml(root)


# ---------------------------------------------------------------------------
# Package Assembler & Byte-Deterministic ZIP Writer
# ---------------------------------------------------------------------------


def build_package(
    *,
    spec: PackageSpec,
    curriculum: dict[str, Any],
    manifests: dict[int, dict[str, Any]],
    lessons_data: dict[str, Any],
    game_bytes_map: dict[str, bytes],
    lesson_bytes_map: dict[str, bytes],
    media_bytes_map: dict[str, bytes],
    base_url: str,
    out_dir: Path,
) -> Path:
    """Assemble and write one byte-deterministic Canvas LMS .imscc archive."""
    pkg = spec.pkg_slug
    manifest_id = make_canvas_id(f"{pkg}:manifest", "i")
    course_id = make_canvas_id(f"{pkg}:course", "i")

    group_ids: dict[int, str] = {
        lvl: make_canvas_id(f"{pkg}:asg_group:n{lvl}", "i") for lvl in spec.levels
    }

    # Pre-assign assignment IDs so wiki pages can link directly via $CANVAS_OBJECT_REFERENCE$
    asg_ids: dict[tuple[int, int], str] = {}
    for lvl in spec.levels:
        for wk in range(1, 6):
            slug = str(manifests[wk]["slug"])
            asg_ids[(lvl, wk)] = make_canvas_id(f"{pkg}:assignment:n{lvl}-w{wk}-{slug}", "g")

    entries: dict[str, bytes] = {}

    # 1. Core 5 Wiki Pages
    shared_wikis_meta: list[tuple[str, str, bool]] = [
        ("welkom-en-start", "Welkom & Start — Cyber Awareness MBO", True),
        ("basisregels-en-rode-vlaggen", "De 6 Basisregels, 9 Rode Vlaggen & Phishing Bingo", False),
        ("stappenplan-en-meldpunten", "Vast 8-Stappenplan & 13 Nederlandse Meldpunten", False),
        ("echte-gebeurtenissen", "Echte Gebeurtenissen — 21 Geverifieerde Incidenten", False),
        ("docentenhandleiding", "Docentenhandleiding, Kaders & SpeedGrader", False),
    ]
    wiki_ids: dict[str, str] = {}
    wiki_resources: list[tuple[str, str]] = []

    for slug, title, is_front in shared_wikis_meta:
        wid = make_canvas_id(f"{pkg}:wiki:{slug}", "i")
        wiki_ids[slug] = wid
        whref = f"wiki_content/{slug}.html"
        wiki_resources.append((wid, whref))

        if slug == "welkom-en-start":
            body = _render_welkom_page(spec, curriculum, manifests, asg_ids, base_url)
        elif slug == "basisregels-en-rode-vlaggen":
            body = _render_basisregels_page(spec, curriculum)
        elif slug == "stappenplan-en-meldpunten":
            body = _render_stappenplan_meldpunten_page(spec, curriculum)
        elif slug == "echte-gebeurtenissen":
            body = _render_echte_gebeurtenissen_page(spec, curriculum)
        elif slug == "docentenhandleiding":
            body = _render_docentenhandleiding_page(spec, curriculum, base_url)
        else:  # pragma: no cover
            raise AssertionError(f"Unexpected core wiki slug: {slug}")

        entries[whref] = _render_wiki_document(
            title=title,
            identifier=wid,
            body_html=body,
            front_page=is_front,
        ).encode("utf-8")

    # 2. Level-Adapted Weekly Wiki Pages:
    #    - n<L>-week-<W>-uitleg.html (Fase 1 & 3 Theorie, Casus & Checklist)
    #    - n<L>-week-<W>-3d-video.html (Fase 2 Dual-Delivery 3D-Model + Native MP4/WebM/VTT + Transcript)
    lesson_weeks = lessons_data.get("weeks") or {}
    for wk in range(1, 6):
        mf = manifests[wk]
        lw_data = lesson_weeks.get(str(wk)) or {}
        for lvl in spec.levels:
            wslug = f"n{lvl}-week-{wk}-uitleg"
            wid = make_canvas_id(f"{pkg}:wiki:{wslug}", "i")
            wiki_ids[wslug] = wid
            whref = f"wiki_content/{wslug}.html"
            wiki_resources.append((wid, whref))
            title = f"Uitleg Week {wk}: {mf['shortTitle']} (MBO Niveau {lvl})"
            body = _render_week_uitleg_page(
                level=lvl,
                week=wk,
                curriculum=curriculum,
                manifest=mf,
                asg_id=asg_ids[(lvl, wk)],
                lesson_week=lw_data,
            )
            entries[whref] = _render_wiki_document(
                title=title,
                identifier=wid,
                body_html=body,
                front_page=False,
            ).encode("utf-8")

            vslug = f"n{lvl}-week-{wk}-3d-video"
            vid = make_canvas_id(f"{pkg}:wiki:{vslug}", "i")
            wiki_ids[vslug] = vid
            vhref = f"wiki_content/{vslug}.html"
            wiki_resources.append((vid, vhref))
            vtitle = f"3D-Model & Video-uitleg Week {wk}: {mf['shortTitle']} (MBO Niveau {lvl})"
            vbody = _render_week_3d_video_page(
                level=lvl,
                week=wk,
                manifest=mf,
                lesson_week=lw_data,
                asg_id=asg_ids[(lvl, wk)],
                base_url=base_url,
            )
            entries[vhref] = _render_wiki_document(
                title=vtitle,
                identifier=vid,
                body_html=vbody,
                front_page=False,
            ).encode("utf-8")

    # 3. Assignments (HTML + assignment_settings.xml) + Bundled Games, Complete Lessons & Media
    assignment_resources: list[tuple[str, str, str]] = []
    game_resources: list[tuple[str, str]] = []
    files_meta_entries: list[tuple[str, str]] = []

    for lvl in spec.levels:
        for wk in range(1, 6):
            mf = manifests[wk]
            slug = str(mf["slug"])
            lcfg = mf["levels"][str(lvl)]
            aid = asg_ids[(lvl, wk)]
            game_filename = f"n{lvl}-w{wk}-{slug}.html"
            asg_title = _format_assignment_title(wk, str(lcfg["gameTitle"]), lvl)
            asg_html_href = f"{aid}/{game_filename}"
            asg_settings_href = f"{aid}/assignment_settings.xml"

            entries[asg_html_href] = _render_assignment_html(
                level=lvl,
                week=wk,
                slug=slug,
                lcfg=lcfg,
                base_url=base_url,
            ).encode("utf-8")
            entries[asg_settings_href] = _build_assignment_settings_xml(
                asg_id=aid,
                title=asg_title,
                group_id=group_ids[lvl],
                position=wk,
            )
            assignment_resources.append((aid, asg_html_href, asg_settings_href))

            # Bundled offline standalone game (exact byte-for-byte copy!)
            fid = make_canvas_id(f"{pkg}:file:games/{game_filename}", "i")
            fhref = f"web_resources/games/{game_filename}"
            entries[fhref] = game_bytes_map[game_filename]
            game_resources.append((fid, fhref))
            files_meta_entries.append((fid, game_filename))

            # Bundled offline standalone complete lesson (exact byte-for-byte copy, NEVER Attachment!)
            lesson_filename = f"n{lvl}-w{wk}-les.html"
            lfid = make_canvas_id(f"{pkg}:file:lessons/{lesson_filename}", "i")
            lfhref = f"web_resources/lessons/{lesson_filename}"
            entries[lfhref] = lesson_bytes_map[lesson_filename]
            game_resources.append((lfid, lfhref))
            files_meta_entries.append((lfid, lesson_filename))

    # Bundled pre-rendered weekly micro-videos & Dutch WebVTT subtitles (all 15 files in every archive)
    for media_filename in sorted(media_bytes_map):
        mfid = make_canvas_id(f"{pkg}:file:media/{media_filename}", "i")
        mfhref = f"web_resources/media/{media_filename}"
        entries[mfhref] = media_bytes_map[media_filename]
        game_resources.append((mfid, mfhref))
        files_meta_entries.append((mfid, media_filename))

    # 4. Build Exact 6 Modules (Module 1: Start & Naslagwerk; Modules 2..6: Week 1..5)
    modules: list[_ModuleSpec] = []

    mod1_key = "start"
    mod1_items = (
        _ModuleItemSpec(
            item_id=make_canvas_id(f"{pkg}:module_item:{mod1_key}:01:sh_overzicht", "i"),
            content_type="ContextModuleSubHeader",
            title="Overzicht, Basisregels & Meldpunten",
            indent=0,
            identifierref=None,
        ),
        _ModuleItemSpec(
            item_id=make_canvas_id(f"{pkg}:module_item:{mod1_key}:02:welkom", "i"),
            content_type="WikiPage",
            title="Welkom & Start — Cyber Awareness MBO",
            indent=1,
            identifierref=wiki_ids["welkom-en-start"],
        ),
        _ModuleItemSpec(
            item_id=make_canvas_id(f"{pkg}:module_item:{mod1_key}:03:basisregels", "i"),
            content_type="WikiPage",
            title="De 6 Basisregels, 9 Rode Vlaggen & Phishing Bingo",
            indent=1,
            identifierref=wiki_ids["basisregels-en-rode-vlaggen"],
        ),
        _ModuleItemSpec(
            item_id=make_canvas_id(f"{pkg}:module_item:{mod1_key}:04:meldpunten", "i"),
            content_type="WikiPage",
            title="Vast 8-Stappenplan & 13 Nederlandse Meldpunten",
            indent=1,
            identifierref=wiki_ids["stappenplan-en-meldpunten"],
        ),
        _ModuleItemSpec(
            item_id=make_canvas_id(f"{pkg}:module_item:{mod1_key}:05:incidenten", "i"),
            content_type="WikiPage",
            title="Echte Gebeurtenissen — 21 Geverifieerde Incidenten",
            indent=1,
            identifierref=wiki_ids["echte-gebeurtenissen"],
        ),
        _ModuleItemSpec(
            item_id=make_canvas_id(f"{pkg}:module_item:{mod1_key}:06:sh_docent", "i"),
            content_type="ContextModuleSubHeader",
            title="Voor Docenten (ROC van Amsterdam)",
            indent=0,
            identifierref=None,
        ),
        _ModuleItemSpec(
            item_id=make_canvas_id(f"{pkg}:module_item:{mod1_key}:07:docent", "i"),
            content_type="WikiPage",
            title="Docentenhandleiding, Kaders & SpeedGrader",
            indent=1,
            identifierref=wiki_ids["docentenhandleiding"],
        ),
    )
    modules.append(
        _ModuleSpec(
            module_id=make_canvas_id(f"{pkg}:module:{mod1_key}", "i"),
            title="Start & Naslagwerk",
            position=1,
            items=mod1_items,
        )
    )

    levels_data = curriculum["levels"]
    for wk in range(1, 6):
        mf = manifests[wk]
        mkey = f"week-{wk}"
        mitems: list[_ModuleItemSpec] = []
        pos_idx = 0
        if spec.is_master:
            for lvl in spec.levels:
                lcfg = mf["levels"][str(lvl)]
                lvl_short = levels_data[str(lvl)]["shortName"]
                pos_idx += 1
                mitems.append(
                    _ModuleItemSpec(
                        item_id=make_canvas_id(f"{pkg}:module_item:{mkey}:{pos_idx:02d}:sh_n{lvl}", "i"),
                        content_type="ContextModuleSubHeader",
                        title=f"MBO {lvl_short}",
                        indent=0,
                        identifierref=None,
                    )
                )
                pos_idx += 1
                mitems.append(
                    _ModuleItemSpec(
                        item_id=make_canvas_id(f"{pkg}:module_item:{mkey}:{pos_idx:02d}:wiki_n{lvl}", "i"),
                        content_type="WikiPage",
                        title=f"Uitleg Week {wk}: {mf['shortTitle']} (MBO Niveau {lvl})",
                        indent=1,
                        identifierref=wiki_ids[f"n{lvl}-week-{wk}-uitleg"],
                    )
                )
                pos_idx += 1
                mitems.append(
                    _ModuleItemSpec(
                        item_id=make_canvas_id(f"{pkg}:module_item:{mkey}:{pos_idx:02d}:vid_n{lvl}", "i"),
                        content_type="WikiPage",
                        title=f"3D-Model & Video-uitleg Week {wk}: {mf['shortTitle']} (MBO Niveau {lvl})",
                        indent=1,
                        identifierref=wiki_ids[f"n{lvl}-week-{wk}-3d-video"],
                    )
                )
                pos_idx += 1
                mitems.append(
                    _ModuleItemSpec(
                        item_id=make_canvas_id(f"{pkg}:module_item:{mkey}:{pos_idx:02d}:asg_n{lvl}", "i"),
                        content_type="Assignment",
                        title=_format_assignment_title(wk, str(lcfg["gameTitle"]), lvl),
                        indent=1,
                        identifierref=asg_ids[(lvl, wk)],
                    )
                )
        else:
            lvl = spec.levels[0]
            lcfg = mf["levels"][str(lvl)]
            mitems.extend(
                [
                    _ModuleItemSpec(
                        item_id=make_canvas_id(f"{pkg}:module_item:{mkey}:01:sh_theorie", "i"),
                        content_type="ContextModuleSubHeader",
                        title="1. Lesopbouw, Casus, 3D-Model & Video-uitleg",
                        indent=0,
                        identifierref=None,
                    ),
                    _ModuleItemSpec(
                        item_id=make_canvas_id(f"{pkg}:module_item:{mkey}:02:wiki_n{lvl}", "i"),
                        content_type="WikiPage",
                        title=f"Uitleg Week {wk}: {mf['shortTitle']} (MBO Niveau {lvl})",
                        indent=1,
                        identifierref=wiki_ids[f"n{lvl}-week-{wk}-uitleg"],
                    ),
                    _ModuleItemSpec(
                        item_id=make_canvas_id(f"{pkg}:module_item:{mkey}:03:vid_n{lvl}", "i"),
                        content_type="WikiPage",
                        title=f"3D-Model & Video-uitleg Week {wk}: {mf['shortTitle']} (MBO Niveau {lvl})",
                        indent=1,
                        identifierref=wiki_ids[f"n{lvl}-week-{wk}-3d-video"],
                    ),
                    _ModuleItemSpec(
                        item_id=make_canvas_id(f"{pkg}:module_item:{mkey}:04:sh_game", "i"),
                        content_type="ContextModuleSubHeader",
                        title="2. Praktijkopdracht & Reflectie (Interactieve HTML-Game ≥80%)",
                        indent=0,
                        identifierref=None,
                    ),
                    _ModuleItemSpec(
                        item_id=make_canvas_id(f"{pkg}:module_item:{mkey}:05:asg_n{lvl}", "i"),
                        content_type="Assignment",
                        title=_format_assignment_title(wk, str(lcfg["gameTitle"]), lvl),
                        indent=1,
                        identifierref=asg_ids[(lvl, wk)],
                    ),
                ]
            )
        modules.append(
            _ModuleSpec(
                module_id=make_canvas_id(f"{pkg}:module:{mkey}", "i"),
                title=str(mf["title"]),
                position=wk + 1,
                items=tuple(mitems),
            )
        )

    # 5. All 5 course_settings/*.xml + physical canvas_export.txt + root imsmanifest.xml
    entries["course_settings/canvas_export.txt"] = CANVAS_EXPORT_TXT.encode("utf-8")
    entries["course_settings/course_settings.xml"] = _build_course_settings_xml(spec, course_id)
    entries["course_settings/module_meta.xml"] = _build_module_meta_xml(modules)
    entries["course_settings/assignment_groups.xml"] = _build_assignment_groups_xml(
        spec, group_ids, levels_data
    )
    entries["course_settings/files_meta.xml"] = _build_files_meta_xml(files_meta_entries)
    entries["course_settings/context.xml"] = _build_context_xml(spec, course_id)
    entries["imsmanifest.xml"] = _build_imsmanifest_xml(
        spec=spec,
        manifest_id=manifest_id,
        course_id=course_id,
        modules=modules,
        wiki_resources=wiki_resources,
        assignment_resources=assignment_resources,
        game_resources=game_resources,
    )

    # 6. Write Byte-Deterministic ZIP Archive ("imsmanifest.xml" FIRST, then sorted paths)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / spec.filename
    ordered_paths = ["imsmanifest.xml"] + sorted(k for k in entries if k != "imsmanifest.xml")

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for arcname in ordered_paths:
            zi = zipfile.ZipInfo(filename=arcname, date_time=FIXED_ZIP_DT)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.create_system = 3  # Unix
            zi.external_attr = 0o644 << 16
            zf.writestr(zi, entries[arcname], compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)

    return out_path


def build_all_packages(
    *,
    base_url: str = DEFAULT_BASE_URL,
    out_dir: Path | str = DEFAULT_OUT_DIR,
    games_dir: Path | str = DEFAULT_GAMES_DIR,
    lessons_dir: Path | str | None = None,
    media_dir: Path | str | None = None,
    src_dir: Path | str = DEFAULT_SRC_DIR,
) -> list[Path]:
    """Load curriculum/lesson-data/manifests/20 games/20 lessons/15 media and emit all 5 .imscc archives."""
    clean_base_url = validate_base_url(base_url)
    src_path = Path(src_dir)
    games_path = Path(games_dir)
    out_path = Path(out_dir)

    repo_base = src_path.resolve().parent if src_path.is_dir() else Path(__file__).resolve().parent.parent
    lessons_path = Path(lessons_dir) if lessons_dir is not None else (
        Path(DEFAULT_LESSONS_DIR) if Path(DEFAULT_LESSONS_DIR).is_dir() else (repo_base / DEFAULT_LESSONS_DIR)
    )
    media_path = Path(media_dir) if media_dir is not None else (
        Path(DEFAULT_MEDIA_DIR) if Path(DEFAULT_MEDIA_DIR).is_dir() else (repo_base / DEFAULT_MEDIA_DIR)
    )

    curriculum_js = src_path / "shared" / "curriculum-data.js"
    if not curriculum_js.is_file():
        raise FileNotFoundError(f"Required curriculum data file missing: {curriculum_js}")
    curriculum = load_curriculum_data(curriculum_js)

    lesson_data_js = src_path / "lessons" / "lesson-data.js"
    if not lesson_data_js.is_file():
        raise FileNotFoundError(f"Required lesson data file missing: {lesson_data_js}")
    lessons_data = load_lesson_data(lesson_data_js)

    manifests = load_week_manifests(src_path)

    # Verify & load all 20 canonical standalone games byte-for-byte
    game_bytes_map: dict[str, bytes] = {}
    lesson_bytes_map: dict[str, bytes] = {}
    for wk in range(1, 6):
        slug = str(manifests[wk]["slug"])
        if slug != CANONICAL_WEEK_SLUGS[wk]:
            raise ValueError(f"Unexpected slug for week {wk}: {slug!r} (expected {CANONICAL_WEEK_SLUGS[wk]!r})")
        for lvl in (1, 2, 3, 4):
            fname = f"n{lvl}-w{wk}-{slug}.html"
            gfile = games_path / fname
            if not gfile.is_file():
                raise FileNotFoundError(f"Required standalone HTML game missing: {gfile}")
            raw_bytes = gfile.read_bytes()
            raw_bytes.decode("utf-8", errors="strict")
            game_bytes_map[fname] = raw_bytes

            lname = f"n{lvl}-w{wk}-les.html"
            lfile = lessons_path / lname
            if not lfile.is_file():
                raise FileNotFoundError(f"Required standalone HTML complete lesson missing: {lfile}")
            l_bytes = lfile.read_bytes()
            l_bytes.decode("utf-8", errors="strict")
            lesson_bytes_map[lname] = l_bytes

    # Verify & load all 15 weekly micro-video + VTT files byte-for-byte
    media_bytes_map: dict[str, bytes] = {}
    for wk in range(1, 6):
        for ext in ("mp4", "webm", "vtt"):
            mname = f"w{wk}-uitleg.{ext}"
            mfile = media_path / mname
            if not mfile.is_file():
                raise FileNotFoundError(f"Required weekly media asset missing: {mfile}")
            m_bytes = mfile.read_bytes()
            if ext == "vtt":
                m_bytes.decode("utf-8", errors="strict")
            media_bytes_map[mname] = m_bytes

    emitted: list[Path] = []
    for spec in PACKAGE_SPECS:
        pkg_path = build_package(
            spec=spec,
            curriculum=curriculum,
            manifests=manifests,
            lessons_data=lessons_data,
            game_bytes_map=game_bytes_map,
            lesson_bytes_map=lesson_bytes_map,
            media_bytes_map=media_bytes_map,
            base_url=clean_base_url,
            out_dir=out_path,
        )
        emitted.append(pkg_path)
    return emitted


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="build_imscc.py",
        description="Build all 5 deterministic Canvas LMS (.imscc) packages for Cyber Awareness MBO (N1–N4).",
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"HTTPS base URL where hosted games/lessons/portal live (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--out-dir",
        default=DEFAULT_OUT_DIR,
        help=f"Output directory for the 5 .imscc archives (default: {DEFAULT_OUT_DIR})",
    )
    parser.add_argument(
        "--games-dir",
        default=DEFAULT_GAMES_DIR,
        help=f"Directory containing all 20 built standalone HTML games (default: {DEFAULT_GAMES_DIR})",
    )
    parser.add_argument(
        "--lessons-dir",
        default=None,
        help=f"Directory containing all 20 built standalone complete lessons (default: {DEFAULT_LESSONS_DIR})",
    )
    parser.add_argument(
        "--media-dir",
        default=None,
        help=f"Directory containing all 15 weekly MP4/WebM/VTT media files (default: {DEFAULT_MEDIA_DIR})",
    )
    parser.add_argument(
        "--src-dir",
        default=DEFAULT_SRC_DIR,
        help=f"Source directory containing shared/curriculum-data.js, lessons/lesson-data.js and weeks/w1..w5/manifest.json (default: {DEFAULT_SRC_DIR})",
    )
    args = parser.parse_args(argv)

    try:
        emitted = build_all_packages(
            base_url=args.base_url,
            out_dir=args.out_dir,
            games_dir=args.games_dir,
            lessons_dir=args.lessons_dir,
            media_dir=args.media_dir,
            src_dir=args.src_dir,
        )
    except (ValueError, FileNotFoundError, UnicodeDecodeError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    for p in emitted:
        size_kb = p.stat().st_size / 1024.0
        print(f"BUILT: {p} ({size_kb:.1f} KiB)")
    print(f"OK: Generated {len(emitted)} Canvas LMS .imscc package(s) in {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
