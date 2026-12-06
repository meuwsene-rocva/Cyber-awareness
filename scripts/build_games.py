#!/usr/bin/env python3
"""
ROC van Amsterdam — Alle mbo-colleges
Zero-CDN Single-File Standalone HTML Game Compiler & Strict Validator.

Compiles src/shared/* + src/weeks/w<N>/* into locked standalone HTML files under
games/n{1..4}-w{N}-{slug}.html with zero external runtime dependencies.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import codecs
from dataclasses import dataclass
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from typing import Any
import urllib.parse
from xml.parsers import expat


CANONICAL_SLUGS: dict[int, str] = {
    1: "phishing",
    2: "accounts",
    3: "fraude-ai",
    4: "ransomware-netwerk",
    5: "crisis-examen",
}

REQUIRED_SHARED_FILES: tuple[str, ...] = (
    "tokens.css",
    "base.css",
    "curriculum-data.js",
    "svg-scenes.js",
    "core.js",
)

REQUIRED_ROCVA_TOKENS: tuple[str, ...] = ("#ed1a3b", "#1b1918", "#f4f5f7")

REQUIRED_DOM_ATTRS: tuple[str, ...] = (
    "data-game-root",
    "data-game-level",
    "data-game-week",
    "data-explanation-toggle",
    "data-certificate-panel",
    "data-hide-in-embed",
)

MEDIA_ATTR_RULES: dict[str, tuple[str, ...]] = {
    "img": ("src",),
    "image": ("src",),
    "video": ("src", "poster"),
    "audio": ("src",),
    "source": ("src",),
    "iframe": ("src",),
    "frame": ("src",),
    "embed": ("src",),
    "object": ("data",),
    "input": ("src",),
    "track": ("src",),
    "portal": ("src",),
    "html": ("manifest",),
    "body": ("background",),
    "table": ("background",),
    "td": ("background",),
    "th": ("background",),
    "tr": ("background",),
    "thead": ("background",),
    "tbody": ("background",),
    "tfoot": ("background",),
}

SRCSET_ATTR_RULES: dict[str, tuple[str, ...]] = {
    "img": ("srcset",),
    "image": ("srcset",),
    "source": ("srcset",),
}

# W3C SVG 1.1 / SVG 2 href-bearing elements (NEVER include "a"; "script" stays unconditionally forbidden)
SVG_HREF_TAGS: frozenset[str] = frozenset(
    {
        "image",
        "use",
        "feimage",
        "pattern",
        "lineargradient",
        "radialgradient",
        "textpath",
        "filter",
        "altglyph",
        "animate",
        "animatecolor",
        "animatemotion",
        "animatetransform",
        "color-profile",
        "cursor",
        "discard",
        "font-face-uri",
        "glyphref",
        "hatch",
        "mesh",
        "meshgradient",
        "mpath",
        "set",
        "tref",
    }
)

# W3C SVG 1.1 / SVG 2 / CSS Masking / Filter Effects / Shapes / UI URL-valued presentation attributes
SVG_URL_PRESENTATION_ATTRS: frozenset[str] = frozenset(
    {
        "fill",
        "stroke",
        "filter",
        "clip-path",
        "mask",
        "mask-image",
        "marker",
        "marker-start",
        "marker-mid",
        "marker-end",
        "cursor",
        "shape-inside",
        "shape-outside",
        "color-profile",
    }
)

SVG_SMIL_TAGS: frozenset[str] = frozenset(
    {
        "set",
        "animate",
        "animatecolor",
        "animatemotion",
        "animatetransform",
        "mpath",
        "discard",
    }
)

SMIL_HREF_TARGETS: frozenset[str] = frozenset({"href", "xlink:href"})
SMIL_SRC_TARGETS: frozenset[str] = frozenset({"src", "data", "poster"})
SMIL_SRCSET_TARGETS: frozenset[str] = frozenset({"srcset", "imagesrcset"})
SMIL_CSS_URL_TARGETS: frozenset[str] = (
    SVG_URL_PRESENTATION_ATTRS
    | frozenset(
        {
            "style",
            "background",
            "background-image",
            "border-image",
            "border-image-source",
            "list-style",
            "list-style-image",
            "mask-border",
            "mask-border-source",
            "content",
            "offset-path",
        }
    )
)

ACTIVE_DATA_URI_ATTRS: dict[str, tuple[str, ...]] = {
    "iframe": ("src",),
    "frame": ("src",),
    "object": ("data",),
    "embed": ("src",),
    "portal": ("src",),
}

# WHATWG HTML Living Standard §13.2.6.5 foreign-content & element-stack tables
HTML_VOID_ELEMENTS: frozenset[str] = frozenset(
    {
        "area", "base", "basefont", "bgsound", "br", "col", "embed", "frame",
        "hr", "image", "img", "input", "keygen", "link", "meta", "param",
        "source", "track", "wbr",
    }
)

FOREIGN_BREAKOUT_TAGS: frozenset[str] = frozenset(
    {
        "b", "big", "blockquote", "body", "br", "center", "code", "dd", "div",
        "dl", "dt", "em", "embed", "h1", "h2", "h3", "h4", "h5", "h6", "head",
        "hr", "i", "img", "li", "listing", "menu", "meta", "nobr", "ol", "p",
        "pre", "ruby", "s", "small", "span", "strong", "strike", "sub", "sup",
        "table", "tt", "u", "ul", "var",
    }
)

SVG_HTML_INTEGRATION_POINTS: frozenset[str] = frozenset({"foreignobject", "desc", "title"})
MATHML_TEXT_INTEGRATION_POINTS: frozenset[str] = frozenset({"mi", "mo", "mn", "ms", "mtext"})
HTML_SCOPE_BOUNDARY_TAGS: frozenset[str] = frozenset(
    {"applet", "caption", "html", "table", "td", "th", "marquee", "object", "template"}
)
HTML_BLOCK_END_TAGS: frozenset[str] = frozenset(
    {
        "address", "article", "aside", "blockquote", "button", "center", "dd",
        "details", "dialog", "dir", "div", "dl", "dt", "fieldset", "figcaption",
        "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6",
        "header", "hgroup", "li", "listing", "main", "menu", "nav", "ol", "p",
        "pre", "search", "section", "summary", "table", "tbody", "td", "tfoot",
        "th", "thead", "tr", "ul",
    }
)
HTML_SPECIAL_ELEMENTS: frozenset[str] = frozenset(
    {
        "address", "applet", "area", "article", "aside", "base", "basefont",
        "bgsound", "blockquote", "body", "br", "button", "caption", "center",
        "col", "colgroup", "dd", "details", "dir", "div", "dl", "dt", "embed",
        "fieldset", "figcaption", "figure", "footer", "form", "frame",
        "frameset", "h1", "h2", "h3", "h4", "h5", "h6", "head", "header",
        "hgroup", "hr", "html", "iframe", "img", "input", "keygen", "li",
        "link", "listing", "main", "marquee", "menu", "meta", "nav", "noembed",
        "noframes", "noscript", "object", "ol", "p", "param", "plaintext",
        "pre", "script", "search", "section", "select", "source", "style",
        "summary", "table", "tbody", "td", "template", "textarea", "tfoot",
        "th", "thead", "title", "tr", "track", "ul", "wbr", "xmp",
    }
)

# CSS Syntax Module Level 3 validation tables
_CSS_WS: frozenset[str] = frozenset(" \t\n")
CSS_FORBIDDEN_AT_RULES: frozenset[str] = frozenset({"import"})
CSS_URL_FUNCTIONS: frozenset[str] = frozenset({"url", "src", "image"})
CSS_IMAGE_SET_FUNCTIONS: frozenset[str] = frozenset(
    {"image-set", "-webkit-image-set", "-moz-image-set"}
)

# WHATWG URL / Fetch / Encoding Standard tables for active data: URIs
_WHATWG_URL_STRIP = str.maketrans("", "", "\t\n\r")
XML_ACTIVE_MIMES: frozenset[str] = frozenset(
    {
        "image/svg+xml",
        "application/xhtml+xml",
        "text/xml",
        "application/xml",
        "text/xsl",
        "application/xslt+xml",
    }
)
INERT_DATA_URI_MIMES: frozenset[str] = frozenset(
    {
        "text/plain",
        "image/png",
        "image/jpeg",
        "image/jpg",
        "image/gif",
        "image/webp",
        "image/avif",
        "image/bmp",
        "image/x-icon",
        "image/vnd.microsoft.icon",
    }
)
WHATWG_CHARSET_ALIASES: dict[str, str] = {
    "utf-8": "utf-8",
    "utf8": "utf-8",
    "unicode-1-1-utf-8": "utf-8",
    "unicode11utf8": "utf-8",
    "unicode20utf8": "utf-8",
    "x-unicode20utf8": "utf-8",
    "utf-16": "utf-16-le",
    "utf16": "utf-16-le",
    "utf-16le": "utf-16-le",
    "utf-16-le": "utf-16-le",
    "ucs-2": "utf-16-le",
    "unicode": "utf-16-le",
    "csunicode": "utf-16-le",
    "iso-10646-ucs-2": "utf-16-le",
    "unicodefeff": "utf-16-le",
    "utf-16be": "utf-16-be",
    "utf-16-be": "utf-16-be",
    "unicodefffe": "utf-16-be",
    "windows-1252": "cp1252",
    "cp1252": "cp1252",
    "x-cp1252": "cp1252",
    "iso-8859-1": "cp1252",
    "iso8859-1": "cp1252",
    "iso88591": "cp1252",
    "iso_8859-1": "cp1252",
    "iso_8859-1:1987": "cp1252",
    "latin1": "cp1252",
    "l1": "cp1252",
    "ascii": "cp1252",
    "us-ascii": "cp1252",
    "ansi_x3.4-1968": "cp1252",
    "ibm819": "cp1252",
    "cp819": "cp1252",
    "iso-8859-8-i": "iso8859-8",
    "windows-874": "tis-620",
    "x-mac-roman": "mac-roman",
    "mac": "mac-roman",
}
ALLOWED_DATA_URI_ENCODINGS: frozenset[str] = frozenset(
    {
        "utf-8", "utf-8-sig", "ascii",
        "utf-16-le", "utf-16-be",
        "iso8859-1", "iso8859-2", "iso8859-3", "iso8859-4", "iso8859-5",
        "iso8859-6", "iso8859-7", "iso8859-8", "iso8859-9", "iso8859-10",
        "iso8859-11", "iso8859-13", "iso8859-14", "iso8859-15", "iso8859-16",
        "cp1250", "cp1251", "cp1252", "cp1253", "cp1254", "cp1255",
        "cp1256", "cp1257", "cp1258",
        "cp866", "koi8-r", "koi8-u", "mac-roman", "tis-620",
    }
)

MAX_SRCDOC_DEPTH = 5
_ASCII_WS = frozenset(" \t\n\f\r")
_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")

RE_SLUG = re.compile(r"^[a-z0-9-]+$")
RE_CLOSE_SCRIPT = re.compile(r"</(script)", re.IGNORECASE)
RE_CLOSE_STYLE = re.compile(r"</style\b", re.IGNORECASE)
RE_DOCTYPE = re.compile(r"^\s*<!DOCTYPE\s+html\b[^>]*>", re.IGNORECASE)
RE_GAME_FILENAME = re.compile(r"^n([1-4])-w([1-5])-([a-z0-9-]+)\.html$")
RE_META_CONTENT_CHARSET = re.compile(r"(?i)(?:^|[\s;])charset\s*=")
RE_META_CHARSET_DELIM = re.compile(r"[\s;]")

ROCVA_HEADER_CREST_SVG = "<svg class=\"brand-crest\" xmlns=\"http://www.w3.org/2000/svg\" xmlns:xlink=\"http://www.w3.org/1999/xlink\" viewBox=\"0 0 340.16 170.08\" width=\"96\" height=\"48\" aria-hidden=\"true\" focusable=\"false\"><rect x=\"0\" y=\"0\" width=\"170.08\" height=\"170.08\" fill=\"#FFF\"/><rect x=\"170.08\" y=\"0\" width=\"170.08\" height=\"170.08\" fill=\"#ED1A3B\"/><g fill=\"#FFF\"><path d=\"M205.84,48.45h3.19v2.02h.06c.98-1.62,2.74-2.35,4.62-2.35,4.14,0,6.63,3.08,6.63,7.06s-2.66,7.06-6.49,7.06c-2.52,0-3.86-1.18-4.56-2.04h-.08v8.09h-3.36v-19.82ZM213.04,51.14c-2.46,0-3.95,1.93-3.95,4.03s1.48,4.03,3.95,4.03,3.95-1.93,3.95-4.03-1.48-4.03-3.95-4.03Z\"/><path d=\"M230.45,48.11c4.06,0,7.3,2.83,7.3,7.06s-3.25,7.06-7.3,7.06-7.3-2.83-7.3-7.06,3.25-7.06,7.3-7.06ZM230.45,59.2c2.46,0,3.95-1.93,3.95-4.03s-1.48-4.03-3.95-4.03-3.95,1.93-3.95,4.03,1.48,4.03,3.95,4.03Z\"/><path d=\"M251.72,59.87h-.05c-.98,1.62-2.74,2.35-4.62,2.35-4.14,0-6.63-3.08-6.63-7.06s2.66-7.06,6.49-7.06c2.52,0,3.86,1.18,4.56,2.04h.08v-9.44h3.36v21.17h-3.19v-2.02ZM247.72,59.2c2.46,0,3.95-1.93,3.95-4.03s-1.48-4.03-3.95-4.03-3.95,1.93-3.95,4.03,1.48,4.03,3.95,4.03Z\"/><path d=\"M261.08,41.87c1.23,0,2.18.87,2.18,2.02s-.95,2.02-2.18,2.02-2.13-.95-2.13-2.02.9-2.02,2.13-2.02ZM259.42,48.45h3.36v13.44h-3.36v-13.44Z\"/><path d=\"M279.16,61.89h-3.19v-2.16h-.05c-.62,1.34-1.87,2.49-4.12,2.49-3.61,0-4.9-2.55-4.9-5.29v-8.48h3.36v6.8c0,1.48.11,3.95,2.46,3.95,2.21,0,3.08-1.62,3.08-3.42v-7.34h3.36v13.44Z\"/><path d=\"M283.29,48.45h3.19v2.1h.05c.59-1.26,1.87-2.44,4.12-2.44,2.07,0,3.5.81,4.2,2.49.98-1.71,2.41-2.49,4.42-2.49,3.58,0,4.84,2.55,4.84,5.77v8.01h-3.36v-7.62c0-1.68-.5-3.14-2.49-3.14-2.1,0-2.88,1.74-2.88,3.47v7.28h-3.36v-8.01c0-1.65-.67-2.74-2.29-2.74-2.21,0-3.08,1.62-3.08,3.42v7.34h-3.36v-13.44Z\"/><path d=\"M225.02,78.45h3.67l3.58,9.41h.06l3.61-9.41h3.44l-5.29,13.44h-3.58l-5.49-13.44Z\"/><path d=\"M247.91,78.11c4.06,0,7.3,2.83,7.3,7.06s-3.25,7.06-7.3,7.06-7.3-2.83-7.3-7.06,3.25-7.06,7.3-7.06ZM247.91,89.21c2.46,0,3.95-1.93,3.95-4.04s-1.48-4.03-3.95-4.03-3.95,1.93-3.95,4.03,1.48,4.04,3.95,4.04Z\"/><path d=\"M265.26,78.11c4.06,0,7.3,2.83,7.3,7.06s-3.25,7.06-7.3,7.06-7.3-2.83-7.3-7.06,3.25-7.06,7.3-7.06ZM265.26,89.21c2.46,0,3.95-1.93,3.95-4.04s-1.48-4.03-3.95-4.03-3.95,1.93-3.95,4.03,1.48,4.04,3.95,4.04Z\"/><path d=\"M275.9,78.45h3.36v2.13h.06c.73-1.54,2.21-2.46,3.97-2.46.42,0,.81.08,1.2.2v3.25c-.56-.14-1.09-.25-1.62-.25-3.16,0-3.61,2.66-3.61,3.39v7.2h-3.36v-13.44Z\"/><path d=\"M216.1,111.31v-2.86h2.77v-3.89h3.36v3.89h3.69v2.86h-3.69v5.88c0,1.34.39,2.19,1.87,2.19.59,0,1.4-.11,1.82-.42v2.83c-.7.34-1.87.45-2.66.45-3.55,0-4.39-1.6-4.39-4.76v-6.16h-2.77Z\"/><path d=\"M238.27,120.05h-.08c-.95,1.51-2.52,2.18-4.31,2.18-2.49,0-4.9-1.37-4.9-4.03,0-4.37,5.09-4.68,8.45-4.68h.84v-.36c0-1.65-1.29-2.52-3.08-2.52-1.4,0-2.69.56-3.58,1.4l-1.76-1.77c1.48-1.51,3.58-2.16,5.71-2.16,5.74,0,5.74,4.14,5.74,6.05v7.73h-3.02v-1.85ZM238.07,115.88h-.7c-1.85,0-5.04.14-5.04,2.07,0,1.23,1.26,1.77,2.35,1.77,2.29,0,3.38-1.21,3.38-3.08v-.76Z\"/><path d=\"M245.27,100.73h3.36v21.17h-3.36v-21.17Z\"/><path d=\"M255.34,116.35c.22,1.99,1.73,3.19,3.61,3.19,1.68,0,2.77-.79,3.61-1.82l2.41,1.82c-1.57,1.93-3.55,2.69-5.68,2.69-4.06,0-7.3-2.83-7.3-7.06s3.25-7.06,7.3-7.06c3.75,0,6.3,2.63,6.3,7.31v.92h-10.24ZM262.23,113.83c-.03-1.96-1.32-3.19-3.41-3.19-1.99,0-3.22,1.26-3.47,3.19h6.88Z\"/><path d=\"M269,108.45h3.19v2.15h.06c.62-1.34,1.87-2.49,4.11-2.49,3.61,0,4.9,2.55,4.9,5.29v8.48h-3.36v-6.8c0-1.48-.11-3.95-2.46-3.95-2.21,0-3.08,1.62-3.08,3.42v7.34h-3.36v-13.44Z\"/><path d=\"M283.5,111.31v-2.86h2.77v-3.89h3.36v3.89h3.69v2.86h-3.69v5.88c0,1.34.39,2.19,1.87,2.19.59,0,1.4-.11,1.82-.42v2.83c-.7.34-1.87.45-2.66.45-3.55,0-4.39-1.6-4.39-4.76v-6.16h-2.77Z\"/></g><g fill=\"#ED1A3B\"><path d=\"M27.84,108.78h2.1l2.05,5.38h.03l2.06-5.38h1.97l-3.03,7.68h-2.05l-3.14-7.68Z\"/><path d=\"M42.04,115.4h-.05c-.54.86-1.44,1.25-2.46,1.25-1.42,0-2.8-.78-2.8-2.31,0-2.5,2.91-2.67,4.83-2.67h.48v-.21c0-.94-.74-1.44-1.76-1.44-.8,0-1.54.32-2.05.8l-1.01-1.01c.85-.86,2.05-1.23,3.27-1.23,3.28,0,3.28,2.37,3.28,3.46v4.42h-1.73v-1.06ZM41.93,113.02h-.4c-1.06,0-2.88.08-2.88,1.18,0,.7.72,1.01,1.34,1.01,1.31,0,1.94-.69,1.94-1.76v-.43Z\"/><path d=\"M46.16,108.78h1.82v1.23h.03c.35-.77,1.07-1.42,2.35-1.42,2.06,0,2.8,1.46,2.8,3.03v4.85h-1.92v-3.89c0-.85-.06-2.26-1.41-2.26-1.26,0-1.76.93-1.76,1.95v4.19h-1.92v-7.68Z\"/><path d=\"M64.12,115.4h-.05c-.54.86-1.44,1.25-2.46,1.25-1.42,0-2.8-.78-2.8-2.31,0-2.5,2.91-2.67,4.83-2.67h.48v-.21c0-.94-.74-1.44-1.76-1.44-.8,0-1.54.32-2.05.8l-1.01-1.01c.85-.86,2.05-1.23,3.27-1.23,3.28,0,3.28,2.37,3.28,3.46v4.42h-1.73v-1.06ZM64.01,113.02h-.4c-1.06,0-2.88.08-2.88,1.18,0,.7.72,1.01,1.34,1.01,1.31,0,1.94-.69,1.94-1.76v-.43Z\"/><path d=\"M68.21,108.78h1.82v1.2h.03c.34-.72,1.07-1.39,2.35-1.39,1.18,0,2,.46,2.4,1.42.56-.98,1.38-1.42,2.53-1.42,2.05,0,2.77,1.46,2.77,3.3v4.58h-1.92v-4.35c0-.96-.29-1.79-1.42-1.79-1.2,0-1.65.99-1.65,1.98v4.16h-1.92v-4.58c0-.94-.38-1.57-1.31-1.57-1.26,0-1.76.93-1.76,1.95v4.19h-1.92v-7.68Z\"/><path d=\"M86.52,110.9c-.37-.51-.85-.78-1.5-.78-.51,0-1.12.24-1.12.82,0,1.38,4.15.26,4.15,3.25,0,1.82-1.74,2.46-3.31,2.46-1.18,0-2.21-.3-2.99-1.18l1.28-1.2c.5.54,1.01.95,1.82.95.56,0,1.28-.27,1.28-.88,0-1.58-4.15-.34-4.15-3.27,0-1.71,1.54-2.48,3.09-2.48,1.02,0,2.11.32,2.74,1.17l-1.28,1.15Z\"/><path d=\"M88.97,110.41v-1.63h1.58v-2.22h1.92v2.22h2.11v1.63h-2.11v3.36c0,.77.22,1.25,1.07,1.25.34,0,.8-.06,1.04-.24v1.62c-.4.19-1.07.26-1.52.26-2.03,0-2.51-.91-2.51-2.72v-3.52h-1.58Z\"/><path d=\"M97.74,113.29c.13,1.14.99,1.82,2.06,1.82.96,0,1.58-.45,2.06-1.04l1.38,1.04c-.9,1.1-2.03,1.54-3.25,1.54-2.32,0-4.18-1.62-4.18-4.03s1.86-4.03,4.18-4.03c2.14,0,3.6,1.5,3.6,4.18v.53h-5.86ZM101.68,111.85c-.02-1.12-.75-1.83-1.95-1.83-1.14,0-1.84.72-1.98,1.83h3.94Z\"/><path d=\"M105.53,108.78h1.92v1.22h.03c.42-.88,1.26-1.41,2.27-1.41.24,0,.46.05.69.11v1.86c-.32-.08-.62-.14-.93-.14-1.81,0-2.06,1.52-2.06,1.94v4.11h-1.92v-7.68Z\"/><path d=\"M117.62,115.31h-.03c-.56.93-1.57,1.34-2.64,1.34-2.37,0-3.79-1.76-3.79-4.03s1.52-4.03,3.71-4.03c1.44,0,2.21.67,2.61,1.17h.05v-5.39h1.92v12.1h-1.82v-1.15ZM115.33,114.92c1.41,0,2.26-1.1,2.26-2.3s-.85-2.3-2.26-2.3-2.26,1.1-2.26,2.3.85,2.3,2.26,2.3Z\"/><path d=\"M126.55,115.4h-.05c-.54.86-1.44,1.25-2.46,1.25-1.42,0-2.8-.78-2.8-2.31,0-2.5,2.91-2.67,4.83-2.67h.48v-.21c0-.94-.74-1.44-1.76-1.44-.8,0-1.54.32-2.05.8l-1.01-1.01c.85-.86,2.05-1.23,3.27-1.23,3.28,0,3.28,2.37,3.28,3.46v4.42h-1.73v-1.06ZM126.43,113.02h-.4c-1.06,0-2.88.08-2.88,1.18,0,.7.72,1.01,1.34,1.01,1.31,0,1.94-.69,1.94-1.76v-.43Z\"/><path d=\"M130.47,108.78h1.82v1.2h.03c.34-.72,1.07-1.39,2.35-1.39,1.18,0,2,.46,2.4,1.42.56-.98,1.38-1.42,2.53-1.42,2.05,0,2.77,1.46,2.77,3.3v4.58h-1.92v-4.35c0-.96-.29-1.79-1.42-1.79-1.2,0-1.65.99-1.65,1.98v4.16h-1.92v-4.58c0-.94-.38-1.57-1.31-1.57-1.26,0-1.76.93-1.76,1.95v4.19h-1.92v-7.68Z\"/><path d=\"M27.74,53.52h13.85v7.2h.18c2.95-5.45,6.83-8.31,12.92-8.31,1.57,0,3.32.09,4.62.46v12.65c-1.94-.56-3.88-.93-5.91-.93-10.52,0-11.81,6.1-11.81,15.06v18.75h-13.85v-44.89Z\"/><path d=\"M135.44,68.02c-1.38-1.94-3.97-3.42-6.83-3.42-6.92,0-11.08,4.62-11.08,11.36s4.15,11.36,11.08,11.36c3.05,0,5.26-1.57,6.83-3.42l9.14,9.61c-4.34,4.43-10.71,6-15.97,6-13.85,0-24.92-9.24-24.92-23.56s11.07-23.55,24.92-23.55c5.26,0,11.63,1.57,15.97,6l-9.14,9.61Z\"/></g><image width=\"116\" height=\"114\" transform=\"translate(50.48 48.05) scale(.48)\" xlink:href=\"data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAHQAAABxCAMAAAAziXemAAAAGXRFWHRTb2Z0d2FyZQBBZG9iZSBJbWFnZVJlYWR5ccllPAAAAMBQTFRF966R+sexz83R/Pz98JVuVCwjra62smpNynVW0I1ttLnGr4dyjU437tLHBQIJjomSbmxz1Njg5uXrzrit+bqiNCcqU0pMckExjnRurZOIkZancFFImGZRvcPUjVhE9aN+7ZqGmqe3z66Y6+vxcIiZc3eDzYRfLxMTsXle2JqE8t/R2ePsu6OV8err5oVjpl1CXGd2VlZdFRIaNzU7x8DDg36G4N3iJB4lfWNc8vH2QERN3p51ZF5jo6GlTTw6AAAAaDaDGAAAAEB0Uk5T////////////////////////////////////////////////////////////////////////////////////AMJ7sUQAABXwSURBVHja1FuJeqJIuEUCsioqsgkiakQ0BmVRXMn7v9U9f6Hp9HTSPT0939x7y47pGJPDv59TRbi3/4XF/f8H9YKj9h+DbnzHcQJt9l+CBo7oJ5qiXLT/DtR3RNERwyTRkuRfAX16e+Oz7K3/k7doQHScEP69JMnmXwDtWVWXrf3py/ccHbZix0mSpP5zUDvv3ld+Lp++8m6QxHEcxBIcnDh/DHp9xwSqdTt8nrlwqzDBulwuk1jb/BnooP0OyJ6q6/7T0IbJZcINh8PWcMgp8Z9aWr8bucxz+nQ2Xr+7qgbTUYDZGrZa+Lj8olZ/CbonPIAtnW3oLOmL5ZV/fJNX2+32jZauRw/Q1lBR/sxSvgmoWG9TIU31JfvKvifxTVVLgm3fRnISxfGlxTBbfwh6u7JgSoJAWSKkW8JcWieWw7d2yfN8yatluy2vJrGrca0WdxGGivxHoEZBKFU6mXATjov1mCJcnZl/jZHKDw79PgGrUcRxq9WkNVz1uNYl+iPQRU3utVIgDrnAT1IJDq5svm0e3vY3vj9g63AYmBekLjfBR8S1JjP+D0DnNWtFohwkK24i+4GQ6gCtzNLsv/Xa/cPrgB5YswigVDOUS5zJ8/8ctNc0IytIHEngUgCnMyqb/WbWPxij/mD+On9lS4kmQ06AO1guHfifov4cdH9vuql+TIQJcolLLcqswrdvp0G7PwDm/ISPubLihhPgEmrncDj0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\"/></svg>"


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def safe_json_for_script(obj: Any) -> str:
    """Serialize obj to RFC 8259 JSON that is simultaneously HTML5 <script>-safe."""
    raw = json.dumps(obj, ensure_ascii=False, indent=2)
    return (
        raw.replace("</", "<\\/")
        .replace("<!--", "\\u003c!--")
        .replace("-->", "--\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _sanitize_inline_js(js_text: str) -> str:
    return RE_CLOSE_SCRIPT.sub(r"<\/\1", js_text)


def _read_utf8(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _extract_srcset_candidates(raw_srcset: str) -> list[str]:
    """Parse HTML srcset/imagesrcset candidate URLs per the HTML Living Standard (§4.8.4.3.6)."""
    s = raw_srcset
    n = len(s)
    pos = 0
    urls: list[str] = []

    while pos < n:
        # Skip leading ASCII whitespace and commas
        while pos < n and (s[pos] in _ASCII_WS or s[pos] == ","):
            pos += 1
        if pos >= n:
            break

        # Read candidate URL up to next ASCII whitespace or EOF
        url_start = pos
        while pos < n and s[pos] not in _ASCII_WS:
            pos += 1
        url = s[url_start:pos]

        # If URL ends with ',', strip trailing commas and immediately move to next candidate
        if url.endswith(","):
            url = url.rstrip(",")
            if url:
                urls.append(url)
            continue

        if url:
            urls.append(url)

        # Consume descriptor tokens (respecting parentheses) up to top-level ',' or EOF
        state = "in_descriptor"
        while pos < n:
            ch = s[pos]
            if state == "in_descriptor":
                if ch in _ASCII_WS:
                    state = "after_descriptor"
                elif ch == ",":
                    pos += 1
                    break
                elif ch == "(":
                    state = "in_parens"
            elif state == "in_parens":
                if ch == ")":
                    state = "in_descriptor"
            elif state == "after_descriptor":
                if ch not in _ASCII_WS:
                    state = "in_descriptor"
                    continue
            pos += 1

    return urls


# ---------------------------------------------------------------------------
# Pillar 1: W3C CSS Syntax Module Level 3 Tokenizer & Resource Validator
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _CSSToken:
    kind: str
    value: str


def _is_css_ident_start(ch: str) -> bool:
    return ("a" <= ch <= "z") or ("A" <= ch <= "Z") or ch == "_" or ord(ch) >= 0x80


def _is_css_ident(ch: str) -> bool:
    return _is_css_ident_start(ch) or ("0" <= ch <= "9") or ch == "-"


def _is_css_valid_escape(s: str, pos: int) -> bool:
    return pos < len(s) and s[pos] == "\\" and (pos + 1 >= len(s) or s[pos + 1] != "\n")


def _starts_css_ident_sequence(s: str, pos: int) -> bool:
    n = len(s)
    if pos >= n:
        return False
    ch = s[pos]
    if ch == "-":
        if pos + 1 >= n:
            return False
        nxt = s[pos + 1]
        return _is_css_ident_start(nxt) or nxt == "-" or _is_css_valid_escape(s, pos + 1)
    if _is_css_ident_start(ch):
        return True
    if ch == "\\":
        return _is_css_valid_escape(s, pos)
    return False


def _starts_css_number(s: str, pos: int) -> bool:
    n = len(s)
    if pos >= n:
        return False
    ch = s[pos]
    if ch in ("+", "-"):
        if pos + 1 >= n:
            return False
        nxt = s[pos + 1]
        if "0" <= nxt <= "9":
            return True
        return nxt == "." and pos + 2 < n and ("0" <= s[pos + 2] <= "9")
    if ch == ".":
        return pos + 1 < n and ("0" <= s[pos + 1] <= "9")
    return "0" <= ch <= "9"


def _consume_css_escape(s: str, pos: int) -> tuple[str, int]:
    """Consume a CSS Syntax L3 §4.3.7 escape starting at backslash index pos."""
    n = len(s)
    if pos + 1 >= n:
        return ("\ufffd", n)
    nxt = s[pos + 1]
    if nxt in _HEX_DIGITS:
        end = pos + 2
        limit = min(n, pos + 7)  # up to 6 hex digits
        while end < limit and s[end] in _HEX_DIGITS:
            end += 1
        code_val = int(s[pos + 1 : end], 16)
        if end < n and s[end] in _CSS_WS:
            end += 1
        if code_val == 0 or code_val > 0x10FFFF or (0xD800 <= code_val <= 0xDFFF):
            return ("\ufffd", end)
        return (chr(code_val), end)
    return (nxt, pos + 2)


def _consume_css_ident_sequence(s: str, pos: int) -> tuple[str, int]:
    """Consume a CSS Syntax L3 §4.3.11 ident sequence with full escape decoding."""
    n = len(s)
    out: list[str] = []
    while pos < n:
        ch = s[pos]
        if _is_css_ident(ch):
            out.append(ch)
            pos += 1
        elif _is_css_valid_escape(s, pos):
            decoded, pos = _consume_css_escape(s, pos)
            out.append(decoded)
        else:
            break
    return ("".join(out), pos)


def _consume_css_number_token(s: str, pos: int) -> tuple[_CSSToken, int]:
    """Consume a CSS Syntax L3 §4.3.3 numeric/dimension/percentage token."""
    n = len(s)
    start = pos
    if pos < n and s[pos] in ("+", "-"):
        pos += 1
    while pos < n and "0" <= s[pos] <= "9":
        pos += 1
    if pos + 1 < n and s[pos] == "." and "0" <= s[pos + 1] <= "9":
        pos += 2
        while pos < n and "0" <= s[pos] <= "9":
            pos += 1
    if pos < n and s[pos] in ("e", "E"):
        e_pos = pos + 1
        if e_pos < n and s[e_pos] in ("+", "-"):
            e_pos += 1
        if e_pos < n and "0" <= s[e_pos] <= "9":
            pos = e_pos + 1
            while pos < n and "0" <= s[pos] <= "9":
                pos += 1
    num_str = s[start:pos]
    if _starts_css_ident_sequence(s, pos):
        unit, pos = _consume_css_ident_sequence(s, pos)
        return (_CSSToken("dimension", num_str + unit), pos)
    if pos < n and s[pos] == "%":
        return (_CSSToken("percentage", num_str + "%"), pos + 1)
    return (_CSSToken("number", num_str), pos)


def _consume_css_string(s: str, pos: int, quote: str) -> tuple[_CSSToken, int]:
    """Consume a CSS Syntax L3 §4.3.5 string token starting right after opening quote."""
    n = len(s)
    out: list[str] = []
    while pos < n:
        ch = s[pos]
        if ch == quote:
            return (_CSSToken("string", "".join(out)), pos + 1)
        if ch == "\n":
            # §4.3.5: unescaped newline produces bad-string without consuming the newline
            return (_CSSToken("bad-string", "".join(out)), pos)
        if ch == "\\":
            if pos + 1 >= n:
                return (_CSSToken("string", "".join(out)), n)
            if s[pos + 1] == "\n":
                # Escaped newline line continuation
                pos += 2
                continue
            decoded, pos = _consume_css_escape(s, pos)
            out.append(decoded)
            continue
        out.append(ch)
        pos += 1
    return (_CSSToken("string", "".join(out)), n)


def _consume_css_bad_url_remnants(s: str, pos: int) -> int:
    """Consume CSS Syntax L3 §4.3.14 bad-url remnants to first unescaped ')' or EOF."""
    n = len(s)
    while pos < n:
        ch = s[pos]
        if ch == ")":
            return pos + 1
        if _is_css_valid_escape(s, pos):
            _, pos = _consume_css_escape(s, pos)
            continue
        pos += 1
    return n


def _consume_css_url_token(s: str, pos: int) -> tuple[_CSSToken, int]:
    """Consume a CSS Syntax L3 §4.3.6 unquoted <url-token> (where '/*' NEVER opens comments)."""
    n = len(s)
    out: list[str] = []
    while pos < n:
        ch = s[pos]
        if ch == ")":
            return (_CSSToken("url", "".join(out)), pos + 1)
        if ch in _CSS_WS:
            while pos < n and s[pos] in _CSS_WS:
                pos += 1
            if pos >= n:
                return (_CSSToken("url", "".join(out)), n)
            if s[pos] == ")":
                return (_CSSToken("url", "".join(out)), pos + 1)
            end = _consume_css_bad_url_remnants(s, pos)
            return (_CSSToken("bad-url", "".join(out)), end)
        code = ord(ch)
        if ch in ('"', "'", "(") or code <= 0x08 or code == 0x0B or (0x0E <= code <= 0x1F) or code == 0x7F:
            end = _consume_css_bad_url_remnants(s, pos + 1)
            return (_CSSToken("bad-url", "".join(out)), end)
        if ch == "\\":
            if _is_css_valid_escape(s, pos):
                decoded, pos = _consume_css_escape(s, pos)
                out.append(decoded)
                continue
            end = _consume_css_bad_url_remnants(s, pos + 1)
            return (_CSSToken("bad-url", "".join(out)), end)
        out.append(ch)
        pos += 1
    return (_CSSToken("url", "".join(out)), n)


def _tokenize_css(css_text: str) -> list[_CSSToken]:
    """Tokenize CSS per W3C CSS Syntax Module Level 3 (§3.3 preprocessing + §4.3)."""
    s = css_text.replace("\r\n", "\n").replace("\r", "\n").replace("\f", "\n").replace("\x00", "\ufffd")
    n = len(s)
    i = 0
    tokens: list[_CSSToken] = []

    while i < n:
        ch = s[i]
        # §4.3.2 Top-level comments ONLY
        if ch == "/" and i + 1 < n and s[i + 1] == "*":
            end = s.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        # Whitespace
        if ch in _CSS_WS:
            while i < n and s[i] in _CSS_WS:
                i += 1
            continue
        # Strings
        if ch in ('"', "'"):
            tok, i = _consume_css_string(s, i + 1, ch)
            tokens.append(tok)
            continue
        # CDO / CDC
        if ch == "<" and s.startswith("<!--", i):
            tokens.append(_CSSToken("cdo", "<!--"))
            i += 4
            continue
        if ch == "-" and s.startswith("-->", i):
            tokens.append(_CSSToken("cdc", "-->"))
            i += 3
            continue
        # Hash token
        if ch == "#":
            if i + 1 < n and (_is_css_ident(s[i + 1]) or _is_css_valid_escape(s, i + 1)):
                hval, i = _consume_css_ident_sequence(s, i + 1)
                tokens.append(_CSSToken("hash", hval))
            else:
                tokens.append(_CSSToken("delim", "#"))
                i += 1
            continue
        # At-keyword token
        if ch == "@":
            if _starts_css_ident_sequence(s, i + 1):
                at_name, i = _consume_css_ident_sequence(s, i + 1)
                tokens.append(_CSSToken("at-keyword", at_name.lower()))
            else:
                tokens.append(_CSSToken("delim", "@"))
                i += 1
            continue
        # Numbers / dimensions / percentages
        if _starts_css_number(s, i):
            tok, i = _consume_css_number_token(s, i)
            tokens.append(tok)
            continue
        # Ident-like tokens (ident, function, unquoted url-token / bad-url-token)
        if _starts_css_ident_sequence(s, i):
            name, i = _consume_css_ident_sequence(s, i)
            name_lower = name.lower()
            if i < n and s[i] == "(":
                i += 1
                if name_lower == "url":
                    ws_pos = i
                    while ws_pos < n and s[ws_pos] in _CSS_WS:
                        ws_pos += 1
                    if ws_pos < n and s[ws_pos] in ('"', "'"):
                        tokens.append(_CSSToken("function", "url"))
                        i = ws_pos
                    else:
                        tok, i = _consume_css_url_token(s, ws_pos)
                        tokens.append(tok)
                else:
                    tokens.append(_CSSToken("function", name_lower))
            else:
                tokens.append(_CSSToken("ident", name))
            continue
        # Structural punctuation
        if ch in "()[]{},;:":
            tokens.append(_CSSToken(ch, ch))
            i += 1
            continue
        tokens.append(_CSSToken("delim", ch))
        i += 1

    return tokens


def _is_safe_css_url(raw_target: str, *, allow_fragment: bool = True) -> bool:
    cleaned = raw_target.strip()
    if not cleaned:
        return True
    if cleaned.lower().startswith("data:"):
        return True
    return allow_fragment and cleaned.startswith("#")


def _validate_css_resources(css_text: str, context: str) -> list[str]:
    """Validate CSS token stream for zero external/relative resource loads."""
    errors: list[str] = []
    tokens = _tokenize_css(css_text)
    total = len(tokens)

    for idx, tok in enumerate(tokens):
        if tok.kind == "at-keyword" and tok.value in CSS_FORBIDDEN_AT_RULES:
            errors.append(f"Forbidden CSS @{tok.value} found in {context}")

        elif tok.kind == "url":
            if not _is_safe_css_url(tok.value, allow_fragment=True):
                errors.append(
                    f"Forbidden CSS url({tok.value!r}) in {context} (only inline data: or local #fragment allowed)"
                )

        elif tok.kind == "bad-url":
            errors.append(f"Malformed/forbidden CSS url(...) in {context}")

        elif tok.kind == "function" and tok.value in CSS_URL_FUNCTIONS:
            fn_name = tok.value
            depth = 1
            j = idx + 1
            while j < total and depth > 0:
                t2 = tokens[j]
                if t2.kind in ("(", "function"):
                    depth += 1
                elif t2.kind == ")":
                    depth -= 1
                    if depth == 0:
                        break
                elif depth == 1:
                    if t2.kind == "string":
                        if not _is_safe_css_url(t2.value, allow_fragment=True):
                            errors.append(
                                f"Forbidden CSS {fn_name}({t2.value!r}) in {context} "
                                f"(only inline data: or local #fragment allowed)"
                            )
                    elif t2.kind == "bad-string":
                        errors.append(f"Malformed string inside CSS {fn_name}(...) in {context}")
                j += 1

        elif tok.kind == "function" and tok.value in CSS_IMAGE_SET_FUNCTIONS:
            fn_name = tok.value
            depth = 1
            skip_type_depth: int | None = None
            j = idx + 1
            while j < total and depth > 0:
                t2 = tokens[j]
                if t2.kind == "function":
                    if depth == 1 and skip_type_depth is None and t2.value == "type":
                        skip_type_depth = depth
                    depth += 1
                elif t2.kind == "(":
                    depth += 1
                elif t2.kind == ")":
                    depth -= 1
                    if skip_type_depth is not None and depth == skip_type_depth:
                        skip_type_depth = None
                    if depth == 0:
                        break
                elif depth == 1 and skip_type_depth is None:
                    if t2.kind == "string":
                        if not _is_safe_css_url(t2.value, allow_fragment=False):
                            errors.append(
                                f"Forbidden external CSS {fn_name}({t2.value!r}) in {context} "
                                f"(only inline data: candidates allowed)"
                            )
                    elif t2.kind == "bad-string":
                        errors.append(f"Malformed string inside CSS {fn_name}(...) in {context}")
                j += 1

    return errors


# ---------------------------------------------------------------------------
# Pillar 3: WHATWG Encoding-Aware data: URI Decoder & Expat XML Validator
# ---------------------------------------------------------------------------


def _resolve_allowed_charset(label: str) -> str | None:
    """Resolve a charset label via WHATWG aliases + stdlib codecs allowlist; None if disallowed."""
    norm = label.strip().lower()
    if not norm:
        return None
    mapped = WHATWG_CHARSET_ALIASES.get(norm, norm)
    try:
        info = codecs.lookup(mapped)
    except LookupError:
        return None
    if not getattr(info, "_is_text_encoding", False):
        return None
    if info.name not in ALLOWED_DATA_URI_ENCODINGS:
        return None
    return info.name


def _validate_xml_resource_document(
    xml_text: str,
    context: str,
    _depth: int = 0,
) -> list[str]:
    """Validate an XML/SVG/XHTML document (e.g. active data: URI) using pure-stdlib Expat."""
    if not xml_text or not xml_text.strip():
        return []
    errors: list[str] = []
    style_stack: list[list[str] | None] = []
    context_prefix = f"{context}: "

    parser = expat.ParserCreate(namespace_separator=" ")
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)

    def on_xml_decl(_version: str | None, encoding: str | None, _standalone: int) -> None:
        if encoding and _resolve_allowed_charset(encoding) is None:
            errors.append(f"{context_prefix}Forbidden or unsupported XML declaration encoding {encoding!r}")

    def on_doctype_decl(
        _doctype_name: str,
        system_id: str | None,
        _public_id: str | None,
        _has_internal_subset: bool,
    ) -> None:
        if system_id:
            errors.append(f"{context_prefix}Forbidden external XML DOCTYPE systemId {system_id!r}")

    def on_entity_decl(*_args: Any) -> None:
        errors.append(f"{context_prefix}Forbidden XML <!ENTITY> declaration")

    def on_external_entity_ref(*_args: Any) -> int:
        errors.append(f"{context_prefix}Forbidden XML external entity reference")
        return 0

    def on_pi(target: str, _data: str) -> None:
        if target.strip().lower() == "xml-stylesheet":
            errors.append(f"{context_prefix}Forbidden <?xml-stylesheet?> processing instruction")

    def on_start_element(name: str, attrs: dict[str, str]) -> None:
        local_tag = name.rsplit(" ", 1)[-1].lower()
        attr_pairs: list[tuple[str, str]] = []
        for raw_k, raw_v in attrs.items():
            if " " in raw_k:
                ns_uri, local_attr = raw_k.rsplit(" ", 1)
                local_attr_l = local_attr.lower()
                if ns_uri == "http://www.w3.org/1999/xlink":
                    attr_name = f"xlink:{local_attr_l}"
                elif ns_uri == "http://www.w3.org/XML/1998/namespace":
                    attr_name = f"xml:{local_attr_l}"
                else:
                    attr_name = f"ns:{local_attr_l}"
            else:
                attr_name = raw_k.lower()
            attr_pairs.append((attr_name, raw_v))

        _check_tag_external_resources(
            local_tag,
            attr_pairs,
            errors,
            context_prefix=context_prefix,
            _depth=_depth,
        )
        style_stack.append([] if local_tag == "style" else None)

    def on_char_data(data: str) -> None:
        if style_stack and style_stack[-1] is not None:
            style_stack[-1].append(data)

    def on_end_element(_name: str) -> None:
        if style_stack:
            chunks = style_stack.pop()
            if chunks is not None:
                css_block = "".join(chunks)
                for css_err in _validate_css_resources(css_block, f"<style> inside {context}"):
                    errors.append(f"{context_prefix}{css_err}")

    parser.XmlDeclHandler = on_xml_decl
    parser.StartDoctypeDeclHandler = on_doctype_decl
    parser.EntityDeclHandler = on_entity_decl
    parser.ExternalEntityRefHandler = on_external_entity_ref
    parser.ProcessingInstructionHandler = on_pi
    parser.StartElementHandler = on_start_element
    parser.CharacterDataHandler = on_char_data
    parser.EndElementHandler = on_end_element

    try:
        parser.Parse(xml_text, True)
    except expat.ExpatError as exc:
        errors.append(f"{context_prefix}Malformed XML/SVG document: {exc}")
    finally:
        while style_stack:
            chunks = style_stack.pop()
            if chunks is not None:
                css_block = "".join(chunks)
                for css_err in _validate_css_resources(css_block, f"<style> inside {context}"):
                    errors.append(f"{context_prefix}{css_err}")

    return errors


def _validate_embedded_data_uri(
    tag: str,
    attr_name: str,
    data_uri: str,
    errors: list[str],
    context_prefix: str,
    _depth: int,
) -> None:
    """WHATWG Fetch/Encoding-aware validator for active-document data: URIs."""
    if _depth >= MAX_SRCDOC_DEPTH:
        errors.append(
            f'{context_prefix}Nested <{tag} {attr_name}="data:..."> exceeded maximum recursion depth ({MAX_SRCDOC_DEPTH})'
        )
        return

    # WHATWG URL §4.3: strip ASCII tabs and newlines across the URL
    cleaned_uri = data_uri.translate(_WHATWG_URL_STRIP)
    if cleaned_uri[:5].lower() != "data:":
        errors.append(f'{context_prefix}Malformed data: URI on <{tag} {attr_name}>')
        return

    header, sep, raw_payload = cleaned_uri[5:].partition(",")
    if not sep:
        errors.append(f'{context_prefix}Malformed data: URI missing comma on <{tag} {attr_name}>')
        return

    # WHATWG Fetch data: processor: ";base64" only takes effect when it is the LAST parameter
    raw_parts = header.split(";")
    is_base64 = len(raw_parts) >= 2 and raw_parts[-1].strip().lower() == "base64"
    if is_base64:
        raw_parts = raw_parts[:-1]

    if not raw_parts or not raw_parts[0].strip():
        media_type = "text/plain"
        param_parts = raw_parts[1:]
    elif "=" in raw_parts[0] and "/" not in raw_parts[0]:
        media_type = "text/plain"
        param_parts = raw_parts
    else:
        media_type = raw_parts[0].strip().lower()
        param_parts = raw_parts[1:]

    is_html = media_type == "text/html"
    is_xml = media_type in XML_ACTIVE_MIMES or media_type.endswith("+xml")
    if not is_html and not is_xml:
        if (
            media_type in INERT_DATA_URI_MIMES
            or media_type.startswith("audio/")
            or media_type.startswith("video/")
        ):
            return
        errors.append(
            f'{context_prefix}Forbidden or unsupported active data: MIME type {media_type!r} on <{tag} {attr_name}>'
        )
        return

    # Strictly validate all declared charset= parameters; reject disallowed or conflicting duplicates
    resolved_charsets: list[str] = []
    for part in param_parts:
        stripped_part = part.strip()
        if not stripped_part or "=" not in stripped_part:
            continue
        p_key, p_val = stripped_part.split("=", 1)
        if p_key.strip().lower() != "charset":
            continue
        c_val = p_val.strip()
        if len(c_val) >= 2 and c_val[0] == c_val[-1] and c_val[0] in ('"', "'"):
            c_val = c_val[1:-1].strip()
        resolved = _resolve_allowed_charset(c_val)
        if resolved is None:
            errors.append(
                f'{context_prefix}Forbidden or unsupported data: URI charset {c_val!r} on <{tag} {attr_name}>'
            )
            return
        resolved_charsets.append(resolved)

    if len(set(resolved_charsets)) > 1:
        errors.append(
            f'{context_prefix}Conflicting duplicate charset parameters on <{tag} {attr_name} data:>'
        )
        return
    declared_encoding = resolved_charsets[0] if resolved_charsets else "utf-8"

    # Strip #fragment and decode payload bytes (WHATWG forgiving-base64)
    payload_no_frag = raw_payload.split("#", 1)[0]
    try:
        if is_base64:
            unq_b64 = urllib.parse.unquote(payload_no_frag)
            compact_b64 = "".join(ch for ch in unq_b64 if ch not in _ASCII_WS)
            rem = len(compact_b64) % 4
            if rem == 1:
                raise ValueError("Invalid forgiving-base64 length")
            if rem in (2, 3):
                compact_b64 += "=" * (4 - rem)
            raw_bytes = base64.b64decode(compact_b64, validate=True)
        else:
            raw_bytes = urllib.parse.unquote_to_bytes(payload_no_frag)
    except (binascii.Error, ValueError) as exc:
        errors.append(f'{context_prefix}Malformed base64 data: URI on <{tag} {attr_name}>: {exc}')
        return

    # WHATWG Encoding Standard §6: BOM sniffing ALWAYS overrides declared charset=
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        decoded_doc = raw_bytes[3:].decode("utf-8", errors="replace")
    elif raw_bytes.startswith(b"\xfe\xff"):
        decoded_doc = raw_bytes[2:].decode("utf-16-be", errors="replace")
    elif raw_bytes.startswith(b"\xff\xfe"):
        decoded_doc = raw_bytes[2:].decode("utf-16-le", errors="replace")
    else:
        decoded_doc = raw_bytes.decode(declared_encoding, errors="replace")

    if decoded_doc.strip():
        if is_xml:
            sub_errors = _validate_xml_resource_document(
                decoded_doc,
                f"<{tag} {attr_name} data:>",
                _depth=_depth + 1,
            )
        else:
            sub_errors = validate_html_fragment_resources(
                decoded_doc,
                f"<{tag} {attr_name} data:>",
                _depth=_depth + 1,
            )
        for sub_err in sub_errors:
            errors.append(f"{context_prefix}{sub_err}")


# ---------------------------------------------------------------------------
# Pillar 4: Exhaustive W3C HTML5 + SVG2 + SMIL Element/Attribute Checks
# ---------------------------------------------------------------------------


def _check_tag_external_resources(
    tag: str,
    attr_pairs: list[tuple[str, str]],
    errors: list[str],
    context_prefix: str = "",
    _depth: int = 0,
) -> None:
    """Inspect every attribute occurrence on an HTML/SVG/XML start tag for forbidden external assets."""
    if tag == "script":
        for attr_name, raw_val in attr_pairs:
            if attr_name in ("src", "href") or attr_name.endswith(":href"):
                errors.append(f'{context_prefix}External <script {attr_name}="{raw_val}"> is forbidden')

    elif tag == "link":
        for attr_name, raw_val in attr_pairs:
            if attr_name == "href":
                errors.append(f'{context_prefix}External <link href="{raw_val}"> is forbidden')
            elif attr_name == "imagesrcset":
                errors.append(f'{context_prefix}External <link imagesrcset="{raw_val}"> is forbidden')

    elif tag == "base":
        for attr_name, raw_val in attr_pairs:
            if attr_name == "href":
                errors.append(f'{context_prefix}Forbidden <base href="{raw_val}"> element')

    elif tag == "applet":
        errors.append(f"{context_prefix}Forbidden <applet> element")

    elif tag == "object":
        for attr_name, raw_val in attr_pairs:
            if attr_name in ("codebase", "archive") and raw_val.strip():
                errors.append(f'{context_prefix}Forbidden <object {attr_name}="{raw_val.strip()}"> attribute')

    elif tag in ("a", "area"):
        for attr_name, raw_val in attr_pairs:
            if attr_name == "ping" and raw_val.strip():
                errors.append(f'{context_prefix}Forbidden <{tag} ping="{raw_val.strip()}"> auditing attribute')

    elif tag == "meta":
        has_content_type = False
        for attr_name, raw_val in attr_pairs:
            if attr_name == "http-equiv":
                eq_val = raw_val.strip().lower()
                if eq_val == "refresh":
                    errors.append(f'{context_prefix}Forbidden <meta http-equiv="refresh"> element')
                elif eq_val == "content-type":
                    has_content_type = True
            elif attr_name == "charset" and raw_val.strip():
                if _resolve_allowed_charset(raw_val) is None:
                    errors.append(f'{context_prefix}Forbidden or unsupported <meta charset="{raw_val.strip()}">')
        if has_content_type:
            for attr_name, raw_val in attr_pairs:
                if attr_name != "content":
                    continue
                for match in RE_META_CONTENT_CHARSET.finditer(raw_val):
                    rest = raw_val[match.end() :].lstrip()
                    if rest.startswith(('"', "'")):
                        q = rest[0]
                        end_q = rest.find(q, 1)
                        cv = rest[1:end_q].strip() if end_q != -1 else rest[1:].strip()
                    else:
                        cv = RE_META_CHARSET_DELIM.split(rest, maxsplit=1)[0].strip()
                    if _resolve_allowed_charset(cv) is None:
                        errors.append(
                            f'{context_prefix}Forbidden or unsupported <meta http-equiv="content-type"> charset {cv!r}'
                        )

    if tag == "iframe":
        for attr_name, raw_val in attr_pairs:
            if attr_name == "srcdoc":
                if _depth >= MAX_SRCDOC_DEPTH:
                    errors.append(
                        f"{context_prefix}Nested <iframe srcdoc> exceeded maximum recursion depth ({MAX_SRCDOC_DEPTH})"
                    )
                elif raw_val.strip():
                    sub_errors = validate_html_fragment_resources(
                        raw_val,
                        "<iframe srcdoc>",
                        _depth=_depth + 1,
                    )
                    for sub_err in sub_errors:
                        errors.append(f"{context_prefix}{sub_err}")

    if tag in MEDIA_ATTR_RULES:
        allowed_media_attrs = MEDIA_ATTR_RULES[tag]
        active_data_attrs = ACTIVE_DATA_URI_ATTRS.get(tag, ())
        for attr_name, raw_val in attr_pairs:
            if attr_name in allowed_media_attrs:
                val = raw_val.strip()
                if val:
                    if not val.lower().startswith("data:"):
                        errors.append(
                            f'{context_prefix}External resource on <{tag} {attr_name}="{val}"> is forbidden '
                            f"(only inline data: allowed)"
                        )
                    elif attr_name in active_data_attrs:
                        _validate_embedded_data_uri(tag, attr_name, val, errors, context_prefix, _depth)

    if tag in SRCSET_ATTR_RULES:
        allowed_srcset_attrs = SRCSET_ATTR_RULES[tag]
        for attr_name, raw_val in attr_pairs:
            if attr_name in allowed_srcset_attrs:
                candidates = _extract_srcset_candidates(raw_val)
                for cand in candidates:
                    if not cand.lower().startswith("data:"):
                        errors.append(
                            f'{context_prefix}External resource on <{tag} {attr_name}="{cand}"> is forbidden '
                            f"(only inline data: allowed)"
                        )

    if tag in SVG_HREF_TAGS:
        for attr_name, raw_val in attr_pairs:
            if attr_name == "href" or attr_name.endswith(":href"):
                val = raw_val.strip()
                if val and not (val.lower().startswith("data:") or val.startswith("#")):
                    errors.append(
                        f'{context_prefix}External SVG <{tag} {attr_name}="{val}"> is forbidden '
                        f"(only inline data: or local #fragment allowed)"
                    )

    if tag in SVG_SMIL_TAGS:
        target_attrs = [v.strip().lower() for k, v in attr_pairs if k == "attributename" and v.strip()]
        if target_attrs:
            anim_items: list[tuple[str, str]] = []
            for k, v in attr_pairs:
                if k in ("to", "from", "by"):
                    # Preserve single-value attributes unsplit (e.g. data:image/png;base64,...)
                    if v.strip():
                        anim_items.append((k, v))
                elif k == "values":
                    # W3C SMIL 3.0 §3.2.2 semicolon-delimited keyframe list
                    for seg in v.split(";"):
                        if seg.strip():
                            anim_items.append((k, seg))

            for target_attr in target_attrs:
                for attr_key, raw_item in anim_items:
                    item = raw_item.strip()
                    if not item:
                        continue
                    if target_attr in SMIL_HREF_TARGETS or target_attr.endswith(":href"):
                        if item.lower().startswith("data:"):
                            _validate_embedded_data_uri(
                                tag, f"smil:{target_attr}", item, errors, context_prefix, _depth
                            )
                        elif not item.startswith("#"):
                            errors.append(
                                f'{context_prefix}External SVG SMIL <{tag} attributeName="{target_attr}" '
                                f'{attr_key}="{item}"> is forbidden (only inline data: or local #fragment allowed)'
                            )
                    elif target_attr in SMIL_SRC_TARGETS:
                        if item.lower().startswith("data:"):
                            _validate_embedded_data_uri(
                                tag, f"smil:{target_attr}", item, errors, context_prefix, _depth
                            )
                        else:
                            errors.append(
                                f'{context_prefix}External SVG SMIL <{tag} attributeName="{target_attr}" '
                                f'{attr_key}="{item}"> is forbidden (only inline data: allowed)'
                            )
                    elif target_attr in SMIL_SRCSET_TARGETS:
                        for cand in _extract_srcset_candidates(item):
                            if not cand.lower().startswith("data:"):
                                errors.append(
                                    f'{context_prefix}External SVG SMIL <{tag} attributeName="{target_attr}" '
                                    f'{attr_key}="{cand}"> is forbidden (only inline data: allowed)'
                                )
                    elif target_attr == "srcdoc":
                        if _depth >= MAX_SRCDOC_DEPTH:
                            errors.append(
                                f"{context_prefix}Nested SMIL <{tag} srcdoc> exceeded maximum recursion depth ({MAX_SRCDOC_DEPTH})"
                            )
                        else:
                            for sub_err in validate_html_fragment_resources(
                                item, f"<{tag} smil:srcdoc>", _depth=_depth + 1
                            ):
                                errors.append(f"{context_prefix}{sub_err}")
                    elif target_attr in SMIL_CSS_URL_TARGETS:
                        for css_err in _validate_css_resources(
                            item, f"SVG SMIL <{tag} attributeName={target_attr!r} {attr_key}>"
                        ):
                            errors.append(f"{context_prefix}{css_err}")

    for attr_name, raw_val in attr_pairs:
        if attr_name == "xml:base" and raw_val.strip():
            errors.append(f'{context_prefix}Forbidden xml:base="{raw_val.strip()}" on <{tag}>')
        elif attr_name == "style" and raw_val:
            for css_err in _validate_css_resources(raw_val, f"inline style attribute on <{tag}>"):
                errors.append(f"{context_prefix}{css_err}")
        elif attr_name in SVG_URL_PRESENTATION_ATTRS and raw_val:
            for css_err in _validate_css_resources(
                raw_val, f"SVG presentation attribute {attr_name} on <{tag}>"
            ):
                errors.append(f"{context_prefix}{css_err}")


# ---------------------------------------------------------------------------
# Pillar 2: Shared WHATWG HTML5 Namespace / Foreign-Content Parser Base
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class _OpenElementFrame:
    ns: str  # "html" | "svg" | "math"
    tag: str
    is_html_ip: bool = False
    is_mathml_text_ip: bool = False
    style_chunks: list[str] | None = None
    noscript_chunks: list[str] | None = None


class _HTML5NamespaceHTMLParser(HTMLParser):
    """Shared HTML5 foreign-content, CDATA, RAWTEXT & <noscript>-aware parser base."""

    def __init__(self) -> None:
        self._ns_stack: list[_OpenElementFrame] = []
        super().__init__(convert_charrefs=True, scripting=True)
        self._sync_cdata_support()

    def reset(self) -> None:
        self._ns_stack = []
        super().reset()
        self._sync_cdata_support()

    @property
    def _in_template(self) -> bool:
        return any(f.ns == "html" and f.tag == "template" for f in self._ns_stack)

    def _sync_cdata_support(self) -> None:
        if hasattr(self, "_set_support_cdata"):
            self._set_support_cdata(bool(self._ns_stack) and self._ns_stack[-1].ns != "html")

    def _is_in_foreign_for_starttag(self, tag_lower: str) -> bool:
        if not self._ns_stack:
            return False
        top = self._ns_stack[-1]
        if top.ns == "html" or top.is_html_ip:
            return False
        if top.is_mathml_text_ip and tag_lower not in ("mglyph", "malignmark"):
            return False
        if top.ns == "math" and top.tag == "annotation-xml" and tag_lower == "svg":
            return False
        return True

    @staticmethod
    def _is_breakout_starttag(tag_lower: str, attr_pairs: list[tuple[str, str]]) -> bool:
        if tag_lower in FOREIGN_BREAKOUT_TAGS:
            return True
        if tag_lower == "font":
            return any(k in ("color", "face", "size") for k, _ in attr_pairs)
        return False

    @staticmethod
    def _is_scope_boundary(node: _OpenElementFrame) -> bool:
        if node.ns == "html":
            return node.tag in HTML_SCOPE_BOUNDARY_TAGS
        return node.is_html_ip or node.is_mathml_text_ip

    def _pop_frame(self) -> _OpenElementFrame:
        frame = self._ns_stack.pop()
        self._on_frame_popped(frame)
        if frame.style_chunks is not None:
            self._on_style_block("".join(frame.style_chunks))
        if frame.noscript_chunks is not None:
            self._on_noscript_block("".join(frame.noscript_chunks))
        self._sync_cdata_support()
        return frame

    def _breakout_foreign(self) -> None:
        while self._ns_stack:
            top = self._ns_stack[-1]
            if top.ns == "html" or top.is_html_ip or top.is_mathml_text_ip:
                break
            self._pop_frame()

    def _push_starttag(
        self,
        tag_lower: str,
        attr_pairs: list[tuple[str, str]],
        self_closing: bool,
    ) -> tuple[_OpenElementFrame, bool]:
        in_foreign = self._is_in_foreign_for_starttag(tag_lower)
        if in_foreign and self._is_breakout_starttag(tag_lower, attr_pairs):
            self._breakout_foreign()
            in_foreign = False

        if in_foreign:
            ns = self._ns_stack[-1].ns
        elif tag_lower == "svg":
            ns = "svg"
        elif tag_lower == "math":
            ns = "math"
        else:
            ns = "html"

        is_html_ip = False
        is_mathml_text_ip = False
        if ns == "svg" and tag_lower in SVG_HTML_INTEGRATION_POINTS:
            is_html_ip = True
        elif ns == "math":
            if tag_lower in MATHML_TEXT_INTEGRATION_POINTS:
                is_mathml_text_ip = True
            elif tag_lower == "annotation-xml":
                enc_val = ""
                for k, v in attr_pairs:
                    if k == "encoding":
                        enc_val = v.lower()
                        break
                if enc_val in ("text/html", "application/xhtml+xml"):
                    is_html_ip = True

        frame = _OpenElementFrame(
            ns=ns,
            tag=tag_lower,
            is_html_ip=is_html_ip,
            is_mathml_text_ip=is_mathml_text_ip,
            style_chunks=[] if tag_lower == "style" else None,
            noscript_chunks=[] if (ns == "html" and tag_lower == "noscript") else None,
        )
        should_push = not ((ns == "html" and tag_lower in HTML_VOID_ELEMENTS) or (self_closing and ns != "html"))
        if should_push:
            self._ns_stack.append(frame)
            self._sync_cdata_support()
        return frame, should_push

    def set_cdata_mode(self, elem: str, *, escapable: bool = False) -> None:
        # In HTML5 foreign content (<svg>/<math>), ALL elements remain in DATA mode
        if self._ns_stack and self._ns_stack[-1].ns != "html":
            return
        super().set_cdata_mode(elem, escapable=escapable)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_pairs: list[tuple[str, str]] = [(k.lower(), "" if v is None else v) for k, v in attrs]
        frame, _pushed = self._push_starttag(t, attr_pairs, self_closing=False)
        self._on_starttag(t, frame.ns, attr_pairs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_pairs: list[tuple[str, str]] = [(k.lower(), "" if v is None else v) for k, v in attrs]
        frame, pushed = self._push_starttag(t, attr_pairs, self_closing=True)
        self._on_starttag(t, frame.ns, attr_pairs)
        if pushed:
            # Non-void HTML elements ignore trailing '/>' and still enter RAWTEXT/RCDATA/PLAINTEXT
            if (
                t in self.CDATA_CONTENT_ELEMENTS
                or (self.scripting and t == "noscript")
                or t == "plaintext"
            ):
                self.set_cdata_mode(t, escapable=False)
            elif t in self.RCDATA_CONTENT_ELEMENTS:
                self.set_cdata_mode(t, escapable=True)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if not self._ns_stack:
            return

        # </template> closes the nearest open HTML <template> regardless of nested unclosed elements
        if t == "template":
            for idx in range(len(self._ns_stack) - 1, -1, -1):
                node = self._ns_stack[idx]
                if node.ns == "html" and node.tag == "template":
                    while len(self._ns_stack) > idx:
                        self._pop_frame()
                    return
            return

        top = self._ns_stack[-1]
        html_search_start: int | None = None

        if top.ns != "html" and not top.is_html_ip and not top.is_mathml_text_ip:
            # WHATWG §13.2.6.5 ("in foreign content")
            if t in ("br", "p"):
                self._breakout_foreign()
                return
            for idx in range(len(self._ns_stack) - 1, -1, -1):
                node = self._ns_stack[idx]
                if node.ns != "html":
                    if node.tag == t:
                        while len(self._ns_stack) > idx:
                            self._pop_frame()
                        return
                else:
                    html_search_start = idx
                    break
            if html_search_start is None:
                return
        else:
            if top.ns != "html" and top.tag == t:
                self._pop_frame()
                return
            html_search_start = len(self._ns_stack) - 1

        # HTML secondary/body end-tag resolution
        is_block_end = t in HTML_BLOCK_END_TAGS
        for idx in range(html_search_start, -1, -1):
            node = self._ns_stack[idx]
            if node.ns == "html" and node.tag == t:
                while len(self._ns_stack) > idx:
                    self._pop_frame()
                return
            if not is_block_end and node.ns != "html" and (node.is_html_ip or node.is_mathml_text_ip):
                if node.tag == t:
                    while len(self._ns_stack) > idx:
                        self._pop_frame()
                    return
                return
            if is_block_end:
                if self._is_scope_boundary(node):
                    return
            else:
                if node.ns != "html" or node.tag in HTML_SPECIAL_ELEMENTS:
                    return

    def handle_data(self, data: str) -> None:
        if not self._ns_stack:
            return
        top = self._ns_stack[-1]
        if top.style_chunks is not None:
            top.style_chunks.append(data)
        if top.noscript_chunks is not None:
            top.noscript_chunks.append(data)
        self._on_text_data(data, top)

    def unknown_decl(self, data: str) -> None:
        if self._support_cdata and data.startswith("CDATA[") and self._ns_stack:
            top = self._ns_stack[-1]
            if top.style_chunks is not None:
                top.style_chunks.append(data[6:])

    def handle_pi(self, data: str) -> None:
        stripped = data.lstrip()
        if not stripped:
            return
        head = stripped.split(None, 1)[0].rstrip("?").lower()
        if head == "xml-stylesheet":
            self._on_forbidden_pi(data)

    def close(self) -> None:
        super().close()
        while self._ns_stack:
            self._pop_frame()

    # Subclass hooks
    def _on_starttag(self, tag: str, ns: str, attr_pairs: list[tuple[str, str]]) -> None:
        pass

    def _on_text_data(self, data: str, top: _OpenElementFrame) -> None:
        pass

    def _on_frame_popped(self, frame: _OpenElementFrame) -> None:
        pass

    def _on_style_block(self, css_text: str) -> None:
        pass

    def _on_noscript_block(self, raw_html: str) -> None:
        pass

    def _on_forbidden_pi(self, data: str) -> None:
        pass


class _HTMLFragmentResourceValidator(_HTML5NamespaceHTMLParser):
    """HTML fragment parser checking external resources & CSS inside introHtml, srcdoc, noscript, data:."""

    def __init__(self, context: str, _depth: int = 0) -> None:
        self.context = context
        self._depth = _depth
        self.errors: list[str] = []
        super().__init__()

    def _on_starttag(self, tag: str, ns: str, attr_pairs: list[tuple[str, str]]) -> None:
        _check_tag_external_resources(
            tag,
            attr_pairs,
            self.errors,
            context_prefix=f"{self.context}: ",
            _depth=self._depth,
        )

    def _on_style_block(self, css_text: str) -> None:
        for css_err in _validate_css_resources(css_text, f"<style> inside {self.context}"):
            self.errors.append(f"{self.context}: {css_err}")

    def _on_noscript_block(self, raw_html: str) -> None:
        if not raw_html.strip():
            return
        if self._depth >= MAX_SRCDOC_DEPTH:
            self.errors.append(
                f"{self.context}: Nested <noscript> exceeded maximum recursion depth ({MAX_SRCDOC_DEPTH})"
            )
            return
        for sub_err in validate_html_fragment_resources(
            raw_html,
            f"<noscript> inside {self.context}",
            _depth=self._depth + 1,
        ):
            self.errors.append(f"{self.context}: {sub_err}")

    def _on_forbidden_pi(self, _data: str) -> None:
        self.errors.append(f"{self.context}: Forbidden <?xml-stylesheet?> processing instruction")


class _PreloadScannerResourceValidator(HTMLParser):
    """Pure-HTML speculative preload-scanner pass mirroring Chromium HTMLPreloadScanner."""

    def __init__(self, context_prefix: str = "", _depth: int = 0) -> None:
        self.context_prefix = context_prefix
        self._depth = _depth
        self.errors: list[str] = []
        super().__init__(convert_charrefs=True, scripting=True)

    def reset(self) -> None:
        super().reset()
        # Chromium HTMLPreloadScanner never enters foreign CDATA mode: <![CDATA[ ends at first '>'
        if hasattr(self, "_set_support_cdata"):
            self._set_support_cdata(False)

    def _inspect_tag(self, tag: str, attrs: list[tuple[str, str | None]]) -> str:
        t = tag.lower()
        attr_pairs: list[tuple[str, str]] = [(k.lower(), "" if v is None else v) for k, v in attrs]
        _check_tag_external_resources(
            t,
            attr_pairs,
            self.errors,
            context_prefix=self.context_prefix,
            _depth=self._depth,
        )
        return t

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._inspect_tag(tag, attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = self._inspect_tag(tag, attrs)
        # HTMLPreloadScanner ignores trailing '/>' on RAWTEXT/RCDATA/PLAINTEXT tags even inside <svg>/<math>
        if (
            t in self.CDATA_CONTENT_ELEMENTS
            or (self.scripting and t == "noscript")
            or t == "plaintext"
        ):
            self.set_cdata_mode(t, escapable=False)
        elif t in self.RCDATA_CONTENT_ELEMENTS:
            self.set_cdata_mode(t, escapable=True)


def _needs_preload_scanner_pass(html_text: str) -> bool:
    lowered = html_text.lower()
    return "<svg" in lowered or "<math" in lowered or "<![cdata[" in lowered


def _run_preload_scanner_pass(
    html_text: str,
    existing_errors: list[str],
    context_prefix: str = "",
    _depth: int = 0,
) -> None:
    if not _needs_preload_scanner_pass(html_text):
        return
    scanner = _PreloadScannerResourceValidator(context_prefix=context_prefix, _depth=_depth)
    try:
        scanner.feed(html_text)
        scanner.close()
    except Exception as exc:  # pragma: no cover - defensive fail-closed
        existing_errors.append(f"{context_prefix}Preload-scanner HTML parser error: {exc}")
        return
    seen = set(existing_errors)
    for err in scanner.errors:
        if err not in seen:
            seen.add(err)
            existing_errors.append(err)


def validate_html_fragment_resources(
    html_fragment: str,
    context: str,
    _depth: int = 0,
) -> list[str]:
    """Validate an HTML snippet (e.g. manifest introHtml or iframe srcdoc) for external resources."""
    if not html_fragment or not html_fragment.strip():
        return []
    parser = _HTMLFragmentResourceValidator(context, _depth=_depth)
    try:
        parser.feed(html_fragment)
        parser.close()
    except Exception as exc:  # pragma: no cover - defensive
        return [f"{context}: HTML parser error: {exc}"]
    errors = list(parser.errors)
    _run_preload_scanner_pass(
        html_fragment,
        errors,
        context_prefix=f"{context}: ",
        _depth=_depth,
    )
    return errors


def validate_manifest(
    manifest: Any,
    week_num: int,
    require_canonical_slug: bool = False,
) -> list[str]:
    """Validate a week manifest.json structure and return a list of error strings."""
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest.json root must be a JSON object"]

    week_val = manifest.get("week")
    if not _is_strict_int(week_val) or week_val != week_num:
        errors.append(f"manifest.week must be integer {week_num}, got {week_val!r}")

    slug = manifest.get("slug")
    if not isinstance(slug, str) or not RE_SLUG.match(slug):
        errors.append(f"manifest.slug must match ^[a-z0-9-]+$, got {slug!r}")
    elif require_canonical_slug and slug != CANONICAL_SLUGS.get(week_num):
        errors.append(
            f"manifest.slug for week {week_num} must be canonical "
            f"'{CANONICAL_SLUGS.get(week_num)}', got '{slug}'"
        )

    for key in ("title", "shortTitle", "themeRule"):
        val = manifest.get(key)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"manifest.{key} must be a non-empty string")

    levels = manifest.get("levels")
    if not isinstance(levels, dict):
        errors.append("manifest.levels must be an object with keys '1', '2', '3', '4'")
        return errors

    for lvl in (1, 2, 3, 4):
        lvl_key = str(lvl)
        if lvl_key not in levels or not isinstance(levels[lvl_key], dict):
            errors.append(f"manifest.levels['{lvl_key}'] is missing or not an object")
            continue

        lvl_cfg = levels[lvl_key]
        lvl_num = lvl_cfg.get("level")
        if not _is_strict_int(lvl_num) or lvl_num != lvl:
            errors.append(f"manifest.levels['{lvl_key}'].level must be integer {lvl}")

        for req_str in ("levelName", "taalniveau", "gameTitle", "subtitle"):
            s_val = lvl_cfg.get(req_str)
            if not isinstance(s_val, str) or not s_val.strip():
                errors.append(f"manifest.levels['{lvl_key}'].{req_str} must be a non-empty string")

        intro_html = lvl_cfg.get("introHtml")
        if not isinstance(intro_html, str):
            errors.append(f"manifest.levels['{lvl_key}'].introHtml must be a string")
        else:
            errors.extend(
                validate_html_fragment_resources(
                    intro_html,
                    f"manifest.levels['{lvl_key}'].introHtml",
                )
            )

        leerdoelen = lvl_cfg.get("leerdoelen")
        if (
            not isinstance(leerdoelen, list)
            or len(leerdoelen) == 0
            or not all(isinstance(item, str) and item.strip() for item in leerdoelen)
        ):
            errors.append(f"manifest.levels['{lvl_key}'].leerdoelen must be a non-empty list of strings")

        if not isinstance(lvl_cfg.get("frameworks"), dict):
            errors.append(f"manifest.levels['{lvl_key}'].frameworks must be an object")

        inc_ids = lvl_cfg.get("incidentIds")
        if not isinstance(inc_ids, list) or not all(isinstance(i, str) and i.strip() for i in inc_ids):
            errors.append(f"manifest.levels['{lvl_key}'].incidentIds must be a list of strings")

        pass_threshold = lvl_cfg.get("passThreshold", 80)
        if not _is_strict_int(pass_threshold) or pass_threshold < 80 or pass_threshold > 100:
            errors.append(
                f"manifest.levels['{lvl_key}'].passThreshold must be an integer 80..100, got {pass_threshold!r}"
            )

        if not isinstance(lvl_cfg.get("scaffolding"), dict):
            errors.append(f"manifest.levels['{lvl_key}'].scaffolding must be an object")

        if not isinstance(lvl_cfg.get("tasks"), list):
            errors.append(f"manifest.levels['{lvl_key}'].tasks must be a list")

    return errors


def _render_game_html(
    manifest: dict[str, Any],
    level_cfg: dict[str, Any],
    shared_assets: dict[str, str],
    week_style_css: str,
    week_engine_js: str,
) -> str:
    esc = html.escape
    week = int(manifest["week"])
    slug = str(manifest["slug"])
    week_title = str(manifest["title"])
    short_title = str(manifest["shortTitle"])
    theme_rule = str(manifest["themeRule"])

    level = int(level_cfg["level"])
    level_name = str(level_cfg["levelName"])
    taalniveau = str(level_cfg["taalniveau"])
    game_title = str(level_cfg["gameTitle"])
    subtitle = str(level_cfg["subtitle"])
    pass_threshold = int(level_cfg.get("passThreshold", 80))

    merged_config: dict[str, Any] = {
        "week": week,
        "slug": slug,
        "weekTitle": week_title,
        "shortTitle": short_title,
        "themeRule": theme_rule,
        "level": level,
        "levelName": level_name,
        "taalniveau": taalniveau,
        "gameTitle": game_title,
        "subtitle": subtitle,
        "introHtml": level_cfg["introHtml"],
        "leerdoelen": level_cfg["leerdoelen"],
        "frameworks": level_cfg["frameworks"],
        "incidentIds": level_cfg["incidentIds"],
        "passThreshold": pass_threshold,
        "scaffolding": level_cfg["scaffolding"],
        "tasks": level_cfg["tasks"],
    }

    config_json = safe_json_for_script(merged_config)
    tokens_css = shared_assets["tokens.css"].rstrip()
    base_css = shared_assets["base.css"].rstrip()
    week_css = week_style_css.rstrip()
    curriculum_js = _sanitize_inline_js(shared_assets["curriculum-data.js"]).rstrip()
    svg_scenes_js = _sanitize_inline_js(shared_assets["svg-scenes.js"]).rstrip()
    core_js = _sanitize_inline_js(shared_assets["core.js"]).rstrip()
    engine_js = _sanitize_inline_js(week_engine_js).rstrip()

    bootstrap_js = """(function () {
  function boot() {
    var core = window.ROCvACyber;
    var cfg = window.GAME_CONFIG || {};
    if (!core) return;
    core.EmbedMode.apply();
    core.SoundFX.init();
    if (typeof core.hydrateExplanationDrawer === 'function') {
      core.hydrateExplanationDrawer(cfg, window.ROCVA_CURRICULUM || null);
    }
    var hudHost = document.querySelector('[data-game-hud]');
    if (hudHost && core.HUD) {
      core.HUD.mount(hudHost, {
        level: cfg.level,
        week: cfg.week,
        totalTasks: Array.isArray(cfg.tasks) ? cfg.tasks.length : 0,
        passThreshold: cfg.passThreshold || 80,
        readAloud: Boolean(cfg.scaffolding && cfg.scaffolding.readAloud)
      });
    }
    if (typeof window.initWeekGame === 'function') {
      window.initWeekGame(cfg, core);
    }
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();"""

    return (
        f"<!DOCTYPE html>\n"
        f'<html lang="nl">\n'
        f"<head>\n"
        f'  <meta charset="UTF-8">\n'
        f'  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f"  <title>{esc(game_title)} — Week {week} ({esc(level_name)}) | ROCvA Cyber Awareness</title>\n"
        f'  <meta name="description" content="{esc(subtitle)} — ROC van Amsterdam (Alle mbo-colleges) Cyber Awareness praktijkgame voor {esc(level_name)}.">\n'
        f'  <style id="rocva-shared-styles">\n'
        f"{tokens_css}\n\n"
        f"{base_css}\n"
        f"  </style>\n"
        f'  <style id="rocva-week-styles">\n'
        f"{week_css}\n"
        f"  </style>\n"
        f"</head>\n"
        f'<body data-standalone-game="true" data-mbo-level="{level}" data-week="{week}">\n'
        f'  <a class="skip-link" href="#game-main">Ga direct naar de opdracht</a>\n\n'
        f'  <header class="game-header" data-hide-in-embed>\n'
        f'    <div class="game-header__inner">\n'
        f'      <div class="game-header__brand">\n'
        f"        {ROCVA_HEADER_CREST_SVG}\n"
        f'        <div class="brand-text">\n'
        f'          <span class="brand-org">ROC van Amsterdam</span>\n'
        f'          <span class="brand-series">Cyber Awareness MBO • {esc(short_title)}</span>\n'
        f"        </div>\n"
        f"      </div>\n"
        f'      <div class="game-header__meta">\n'
        f'        <span class="meta-pill meta-pill--level">{esc(level_name)}</span>\n'
        f'        <span class="meta-pill meta-pill--week">Week {week} van 5</span>\n'
        f'        <span class="meta-pill meta-pill--lang">Taalniveau {esc(taalniveau)}</span>\n'
        f"      </div>\n"
        f"    </div>\n"
        f"  </header>\n\n"
        f'  <main id="game-main" class="game-shell">\n'
        f'    <section class="game-hero" aria-label="Opdrachtoverzicht">\n'
        f'      <div class="game-hero__top">\n'
        f'        <span class="hero-rule-badge">Basisregel: {esc(theme_rule)}</span>\n'
        f'        <span class="hero-level-compact">MBO Niveau {level} • Week {week}</span>\n'
        f"      </div>\n"
        f"      <h1>{esc(game_title)}</h1>\n"
        f'      <p class="game-subtitle">{esc(subtitle)}</p>\n'
        f"    </section>\n\n"
        f'    <section class="explanation-section" aria-label="Uitleg en echte gebeurtenissen">\n'
        f'      <button type="button" class="explanation-toggle" data-explanation-toggle aria-expanded="false" aria-controls="explanation-drawer">\n'
        f'        <span class="explanation-toggle__label">Uitleg, leerdoelen &amp; echte gebeurtenissen</span>\n'
        f'        <span class="explanation-toggle__chevron" aria-hidden="true">▾</span>\n'
        f"      </button>\n"
        f'      <div id="explanation-drawer" class="explanation-drawer" data-explanation-drawer hidden></div>\n'
        f"    </section>\n\n"
        f'    <section id="game-hud" class="game-hud-host" data-game-hud aria-label="Voortgang, score en feedback"></section>\n\n'
        f'    <section id="game-root" class="game-stage" data-game-root data-game-level="{level}" data-game-week="{week}" aria-label="Interactieve praktijkgame"></section>\n\n'
        f'    <section id="certificate-panel" class="certificate-host" data-certificate-panel hidden aria-label="Certificaat en verificatiecode"></section>\n'
        f"  </main>\n\n"
        f'  <footer class="game-footer" data-hide-in-embed>\n'
        f"    <p>ROC van Amsterdam (Alle mbo-colleges) • Cyber Awareness MBO (Niveaus 1–4) • 100% offline &amp; Canvas-geschikt</p>\n"
        f"  </footer>\n\n"
        f'  <script id="rocva-game-config">window.GAME_CONFIG = {config_json};</script>\n'
        f'  <script id="rocva-curriculum-data">\n'
        f"{curriculum_js}\n"
        f"  </script>\n"
        f'  <script id="rocva-svg-scenes">\n'
        f"{svg_scenes_js}\n"
        f"  </script>\n"
        f'  <script id="rocva-core">\n'
        f"{core_js}\n"
        f"  </script>\n"
        f'  <script id="rocva-week-engine">\n'
        f"{engine_js}\n"
        f"  </script>\n"
        f'  <script id="rocva-bootstrap">\n'
        f"{bootstrap_js}\n"
        f"  </script>\n"
        f"</body>\n"
        f"</html>\n"
    )


def build_week(
    week_num: int,
    src_dir: Path | str = Path("src"),
    out_dir: Path | str = Path("games"),
    require_canonical_slug: bool = False,
) -> list[Path]:
    """Compile all 4 MBO levels for a single week into standalone HTML files."""
    if not _is_strict_int(week_num) or week_num < 1 or week_num > 5:
        raise ValueError(f"Week number must be 1..5, got {week_num!r}")

    src_path = Path(src_dir)
    out_path = Path(out_dir)
    shared_dir = src_path / "shared"
    week_dir = src_path / "weeks" / f"w{week_num}"

    if not week_dir.is_dir():
        raise FileNotFoundError(f"Week directory not found: {week_dir}")

    shared_assets: dict[str, str] = {}
    for fname in REQUIRED_SHARED_FILES:
        fpath = shared_dir / fname
        if not fpath.is_file():
            raise FileNotFoundError(f"Required shared asset not found: {fpath}")
        content = _read_utf8(fpath)
        if fname.endswith(".css") and RE_CLOSE_STYLE.search(content):
            raise ValueError(f"Forbidden '</style' sequence in shared CSS: {fpath}")
        shared_assets[fname] = content

    manifest_path = week_dir / "manifest.json"
    style_path = week_dir / "style.css"
    engine_path = week_dir / "engine.js"

    for req_file in (manifest_path, style_path, engine_path):
        if not req_file.is_file():
            raise FileNotFoundError(f"Required week file not found: {req_file}")

    manifest = json.loads(_read_utf8(manifest_path))
    manifest_errors = validate_manifest(manifest, week_num, require_canonical_slug=require_canonical_slug)
    if manifest_errors:
        raise ValueError(f"Invalid manifest {manifest_path}: " + "; ".join(manifest_errors))

    week_style_css = _read_utf8(style_path)
    if RE_CLOSE_STYLE.search(week_style_css):
        raise ValueError(f"Forbidden '</style' sequence in week CSS: {style_path}")

    week_engine_js = _read_utf8(engine_path)

    out_path.mkdir(parents=True, exist_ok=True)
    slug = str(manifest["slug"])
    emitted: list[Path] = []

    for lvl in (1, 2, 3, 4):
        level_cfg = manifest["levels"][str(lvl)]
        rendered = _render_game_html(manifest, level_cfg, shared_assets, week_style_css, week_engine_js)
        target = out_path / f"n{lvl}-w{week_num}-{slug}.html"
        target.write_text(rendered, encoding="utf-8", newline="\n")
        emitted.append(target)

    return emitted


class _StandaloneGameHTMLValidator(_HTML5NamespaceHTMLParser):
    """HTML5 namespace-aware DOM & inline-style/script inspector for zero-CDN verification."""

    def __init__(self) -> None:
        self.errors: list[str] = []
        self.html_lang: str | None = None
        self.has_charset_utf8 = False
        self.has_viewport = False
        self.has_description = False
        self.h1_count = 0
        self.has_header = False
        self.has_main = False
        self.found_dom_attrs: set[str] = set()
        self.game_root_level: str | None = None
        self.game_root_week: str | None = None

        self._title_chunks: list[str] = []
        self.style_blocks: list[str] = []

        self._in_config_script = False
        self._config_script_chunks: list[str] = []
        self.config_script_raw: str | None = None
        super().__init__()

    def _on_starttag(self, tag: str, ns: str, attr_pairs: list[tuple[str, str]]) -> None:
        first_attrs: dict[str, str] = {}
        in_template = self._in_template
        for kl, vl in attr_pairs:
            # HTML5 first-wins semantics for single-value structural attributes
            first_attrs.setdefault(kl, vl)
            if not in_template and kl in REQUIRED_DOM_ATTRS:
                self.found_dom_attrs.add(kl)

        if ns == "html" and not in_template:
            if tag == "html":
                if self.html_lang is None:
                    self.html_lang = first_attrs.get("lang")

            elif tag == "meta":
                charset = first_attrs.get("charset", "").strip().lower()
                if charset == "utf-8":
                    self.has_charset_utf8 = True
                meta_name = first_attrs.get("name", "").strip().lower()
                meta_content = first_attrs.get("content", "").strip()
                if meta_name == "viewport" and meta_content:
                    self.has_viewport = True
                elif meta_name == "description" and meta_content:
                    self.has_description = True

            elif tag == "h1":
                self.h1_count += 1

            elif tag == "header":
                self.has_header = True

            elif tag == "main":
                self.has_main = True

            elif tag == "script":
                if first_attrs.get("id") == "rocva-game-config":
                    self._in_config_script = True
                    self._config_script_chunks = []

            if "data-game-root" in first_attrs:
                if "data-game-level" in first_attrs:
                    self.game_root_level = first_attrs["data-game-level"].strip()
                if "data-game-week" in first_attrs:
                    self.game_root_week = first_attrs["data-game-week"].strip()

        # Enforce strict zero-CDN HTML/SVG/MathML/CSS resource rules across ALL namespaces & attributes
        _check_tag_external_resources(tag, attr_pairs, self.errors)

    def _on_text_data(self, data: str, top: _OpenElementFrame) -> None:
        if top.ns == "html" and not self._in_template:
            if top.tag == "title":
                self._title_chunks.append(data)
            elif top.tag == "script" and self._in_config_script:
                self._config_script_chunks.append(data)

    def _on_frame_popped(self, frame: _OpenElementFrame) -> None:
        if frame.ns == "html" and frame.tag == "script" and self._in_config_script:
            self.config_script_raw = "".join(self._config_script_chunks)
            self._in_config_script = False
            self._config_script_chunks = []

    def _on_style_block(self, css_text: str) -> None:
        self.style_blocks.append(css_text)

    def _on_noscript_block(self, raw_html: str) -> None:
        if not raw_html.strip():
            return
        self.errors.extend(validate_html_fragment_resources(raw_html, "<noscript>", _depth=1))

    def _on_forbidden_pi(self, _data: str) -> None:
        self.errors.append("Forbidden <?xml-stylesheet?> processing instruction")

    @property
    def title_text(self) -> str:
        return "".join(self._title_chunks).strip()


def validate_game_html(html_text: str, label: str = "") -> list[str]:
    """Validate a standalone compiled game HTML string and return violation messages."""
    prefix = f"[{label}] " if label else ""
    errors: list[str] = []

    if not RE_DOCTYPE.match(html_text):
        errors.append("Missing leading <!DOCTYPE html> declaration")

    parser = _StandaloneGameHTMLValidator()
    try:
        parser.feed(html_text)
        parser.close()
    except Exception as exc:  # pragma: no cover - defensive
        errors.append(f"HTML parser error: {exc}")
        return [prefix + e for e in errors]

    errors.extend(parser.errors)
    _run_preload_scanner_pass(html_text, errors)

    if (parser.html_lang or "").strip().lower() != "nl":
        errors.append(f'<html lang="nl"> is required, got {parser.html_lang!r}')

    if not parser.has_charset_utf8:
        errors.append('<meta charset="UTF-8"> is required')

    if not parser.has_viewport:
        errors.append('<meta name="viewport" ...> is required')

    if not parser.title_text:
        errors.append("Non-empty <title> element is required")

    if not parser.has_description:
        errors.append('Non-empty <meta name="description" ...> is required')

    if parser.h1_count != 1:
        errors.append(f"Exactly 1 <h1> element is required, found {parser.h1_count}")

    if not parser.has_header:
        errors.append("Semantic <header> landmark is required")

    if not parser.has_main:
        errors.append("Semantic <main> landmark is required")

    for req_attr in REQUIRED_DOM_ATTRS:
        if req_attr not in parser.found_dom_attrs:
            errors.append(f"Required public DOM attribute [{req_attr}] is missing")

    # Validate each <style> block independently so unclosed comments/strings cannot mask later blocks
    for idx, style_block in enumerate(parser.style_blocks, start=1):
        errors.extend(_validate_css_resources(style_block, f"<style> block #{idx}"))

    combined_css_lower = "\n".join(parser.style_blocks).lower()
    for token_hex in REQUIRED_ROCVA_TOKENS:
        if token_hex not in combined_css_lower:
            errors.append(f"Required ROCvA palette token {token_hex.upper()} missing from <style> blocks")

    if parser.config_script_raw is None:
        errors.append('Missing <script id="rocva-game-config"> element')
    else:
        raw_cfg = parser.config_script_raw.strip()
        if "</" in raw_cfg:
            errors.append("Unescaped '</' sequence inside rocva-game-config script")
        if "<!--" in raw_cfg:
            errors.append("Unescaped '<!--' sequence inside rocva-game-config script")
        if "\u2028" in raw_cfg or "\u2029" in raw_cfg:
            errors.append("Unescaped U+2028/U+2029 line separator inside rocva-game-config script")

        cfg_prefix = "window.GAME_CONFIG = "
        if not raw_cfg.startswith(cfg_prefix) or not raw_cfg.endswith(";"):
            errors.append('rocva-game-config must have format "window.GAME_CONFIG = {...};"')
        else:
            json_body = raw_cfg[len(cfg_prefix) : -1].strip()
            try:
                cfg = json.loads(json_body)
            except json.JSONDecodeError as exc:
                errors.append(f"Invalid window.GAME_CONFIG JSON: {exc}")
                cfg = None

            if isinstance(cfg, dict):
                lvl = cfg.get("level")
                wk = cfg.get("week")
                if not _is_strict_int(lvl) or lvl < 1 or lvl > 4:
                    errors.append(f"GAME_CONFIG.level must be int 1..4, got {lvl!r}")
                elif parser.game_root_level is not None and str(lvl) != parser.game_root_level:
                    errors.append(
                        f"GAME_CONFIG.level ({lvl}) does not match data-game-level ({parser.game_root_level})"
                    )

                if not _is_strict_int(wk) or wk < 1 or wk > 5:
                    errors.append(f"GAME_CONFIG.week must be int 1..5, got {wk!r}")
                elif parser.game_root_week is not None and str(wk) != parser.game_root_week:
                    errors.append(
                        f"GAME_CONFIG.week ({wk}) does not match data-game-week ({parser.game_root_week})"
                    )

                if not isinstance(cfg.get("slug"), str) or not cfg["slug"].strip():
                    errors.append("GAME_CONFIG.slug must be a non-empty string")
                if not isinstance(cfg.get("gameTitle"), str) or not cfg["gameTitle"].strip():
                    errors.append("GAME_CONFIG.gameTitle must be a non-empty string")

                pt = cfg.get("passThreshold")
                if not _is_strict_int(pt) or pt < 80 or pt > 100:
                    errors.append(f"GAME_CONFIG.passThreshold must be int 80..100, got {pt!r}")

                if not isinstance(cfg.get("tasks"), list):
                    errors.append("GAME_CONFIG.tasks must be a list")

                cfg_intro = cfg.get("introHtml", "")
                if isinstance(cfg_intro, str) and cfg_intro.strip():
                    errors.extend(
                        validate_html_fragment_resources(cfg_intro, "GAME_CONFIG.introHtml")
                    )
            elif cfg is not None:
                errors.append("window.GAME_CONFIG must deserialize to a JSON object")

    return [prefix + e for e in errors]


def validate_game_file(path: Path | str) -> list[str]:
    """Read a compiled HTML game strictly as UTF-8 and validate it."""
    p = Path(path)
    if not p.is_file():
        return [f"[{p.name}] File does not exist: {p}"]
    try:
        raw_bytes = p.read_bytes()
        text = raw_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        return [f"[{p.name}] Invalid UTF-8 encoding: {exc}"]
    return validate_game_html(text, label=p.name)


def _discover_present_weeks(src_dir: Path) -> list[int]:
    weeks_root = src_dir / "weeks"
    if not weeks_root.is_dir():
        return []
    found: list[int] = []
    for n in range(1, 6):
        if (weeks_root / f"w{n}").is_dir():
            found.append(n)
    return found


def _collect_existing_game_files(out_dir: Path, weeks_filter: list[int] | None) -> list[Path]:
    if not out_dir.is_dir():
        return []
    files = sorted(out_dir.glob("*.html"))
    if not weeks_filter:
        return files
    allowed = set(weeks_filter)
    filtered: list[Path] = []
    for f in files:
        m = RE_GAME_FILENAME.match(f.name)
        if m and int(m.group(2)) in allowed:
            filtered.append(f)
    return filtered


def _expected_canonical_files(out_dir: Path) -> list[Path]:
    expected: list[Path] = []
    for w in range(1, 6):
        slug = CANONICAL_SLUGS[w]
        for lvl in range(1, 5):
            expected.append(out_dir / f"n{lvl}-w{w}-{slug}.html")
    return expected


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compile and validate standalone zero-CDN ROCvA Cyber Awareness HTML games."
    )
    parser.add_argument(
        "--weeks",
        nargs="+",
        type=int,
        default=None,
        help="Week numbers (1..5) to build or validate.",
    )
    parser.add_argument(
        "--src-dir",
        type=Path,
        default=Path("src"),
        help="Root directory containing shared/ and weeks/ (default: src).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("games"),
        help="Output directory for compiled HTML games (default: games).",
    )
    parser.add_argument(
        "--require-all",
        action="store_true",
        help="Fail unless all 5 weeks exist with canonical slugs and all 20 games are produced/present.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate compiled HTML outputs after building (or existing outputs if no weeks exist).",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Validate existing HTML files in --out-dir without rebuilding or overwriting.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print detailed per-file build and check results.",
    )
    args = parser.parse_args(argv)

    if args.weeks is not None:
        invalid = [w for w in args.weeks if w < 1 or w > 5]
        if invalid:
            parser.error(f"Invalid week number(s): {invalid}. Allowed range is 1..5.")
        # Deduplicate while preserving order
        args.weeks = list(dict.fromkeys(args.weeks))
        if args.require_all and set(args.weeks) != {1, 2, 3, 4, 5}:
            parser.error("--require-all conflicts with a partial --weeks subset.")

    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    src_dir: Path = args.src_dir
    out_dir: Path = args.out_dir

    targets_to_check: list[Path] = []

    if args.check_only:
        if args.require_all:
            expected = _expected_canonical_files(out_dir)
            missing = [p for p in expected if not p.is_file()]
            if missing:
                print(
                    f"ERROR: --require-all failed; missing {len(missing)} of 20 canonical game files:",
                    file=sys.stderr,
                )
                for m in missing:
                    print(f"  - {m}", file=sys.stderr)
                return 1
            targets_to_check = expected
        else:
            targets_to_check = _collect_existing_game_files(out_dir, args.weeks)
            if not targets_to_check:
                print(f"ERROR: No compiled HTML game files found in {out_dir}", file=sys.stderr)
                return 1
    else:
        present_weeks = _discover_present_weeks(src_dir)

        if args.require_all:
            missing_weeks = [w for w in range(1, 6) if w not in present_weeks]
            if missing_weeks:
                print(
                    f"ERROR: --require-all failed; missing week source folder(s): "
                    f"{', '.join(f'w{w}' for w in missing_weeks)}",
                    file=sys.stderr,
                )
                return 1
            weeks_to_build = [1, 2, 3, 4, 5]
        elif args.weeks is not None:
            missing_req = [w for w in args.weeks if w not in present_weeks]
            if missing_req:
                print(
                    f"ERROR: Requested week source folder(s) not found under {src_dir / 'weeks'}: "
                    f"{', '.join(f'w{w}' for w in missing_req)}",
                    file=sys.stderr,
                )
                return 1
            weeks_to_build = args.weeks
        else:
            weeks_to_build = present_weeks

        if weeks_to_build:
            for wk in weeks_to_build:
                try:
                    built = build_week(
                        wk,
                        src_dir=src_dir,
                        out_dir=out_dir,
                        require_canonical_slug=args.require_all,
                    )
                except Exception as exc:
                    print(f"ERROR building week {wk}: {exc}", file=sys.stderr)
                    return 1
                targets_to_check.extend(built)
                if args.verbose:
                    for bpath in built:
                        print(f"BUILT {bpath} ({bpath.stat().st_size} bytes)")
        else:
            if args.check:
                targets_to_check = _collect_existing_game_files(out_dir, None)
                if not targets_to_check:
                    print(
                        f"ERROR: No week sources in {src_dir / 'weeks'} and no HTML games in {out_dir} to check.",
                        file=sys.stderr,
                    )
                    return 1
            else:
                print(f"No week modules found under {src_dir / 'weeks'}. Nothing built.")
                return 0

        if args.require_all and len(targets_to_check) != 20:
            print(f"ERROR: --require-all expected 20 games, built {len(targets_to_check)}", file=sys.stderr)
            return 1

    if args.check or args.check_only:
        all_errors: list[str] = []
        for fpath in targets_to_check:
            file_errors = validate_game_file(fpath)
            if file_errors:
                all_errors.extend(file_errors)
                if args.verbose:
                    print(f"FAIL  {fpath} ({len(file_errors)} error(s))")
            elif args.verbose:
                print(f"PASS  {fpath} ({fpath.stat().st_size} bytes)")

        if all_errors:
            print(f"VALIDATION FAILED ({len(all_errors)} violation(s)):", file=sys.stderr)
            for err in all_errors:
                print(f"  - {err}", file=sys.stderr)
            return 1

        print(f"OK: Validated {len(targets_to_check)} standalone HTML game file(s) with 0 violations.")
        return 0

    print(f"OK: Built {len(targets_to_check)} standalone HTML game file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
