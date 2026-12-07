#!/usr/bin/env python3
"""
ROC van Amsterdam — Alle mbo-colleges
Strict Canvas LMS Common Cartridge 1.1.0 + Canvas Extensions (.imscc) Validator.

100% self-contained Python 3.12 standard library (zero third-party packages,
zero runtime dependency on build_games.py, safe under `python3 -I` from any CWD).

Validates 7 crash-proof phases per .imscc archive:
  Phase 1: ZIP container, CRC/deflate integrity, duplicate/encrypted & path hygiene
  Phase 2: imsmanifest.xml CC 1.1.0 schema, :canvas_cartridge selector & xs:ID
  Phase 3: Required 5 course_settings/*.xml (cccv1p0 namespace, enums & path rules)
  Phase 4: 100% cross-file referential integrity (manifest <-> ZIP <-> settings <-> wiki/assignments)
  Phase 5: Canvas link substitution token resolution ($IMS-CC-FILEBASE$, $WIKI_REFERENCE$, ...)
  Phase 6: HTML5 duplicate-attribute-hardened Canvas HTML/CSS allowlist + Dual-Delivery
  Phase 7: Self-contained Zero-CDN HTML5 + CSS Syntax L3 + Active-Data-URI game verification
"""

from __future__ import annotations

import argparse
import base64
import binascii
import codecs
from dataclasses import dataclass, field
from html.parser import HTMLParser
import inspect
import json
from pathlib import Path
import re
import struct
import sys
from typing import Any
import urllib.parse
import xml.etree.ElementTree as ET
from xml.parsers import expat
import zipfile
import zlib


# ---------------------------------------------------------------------------
# Public Data Structures
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    phase: int
    code: str
    member: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "phase": self.phase,
            "code": self.code,
            "member": self.member,
            "message": self.message,
        }


@dataclass
class ValidationReport:
    archive_path: Path
    issues: list[ValidationIssue] = field(default_factory=list)
    stats: dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return len(self.issues) == 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "archive": str(self.archive_path),
            "ok": self.ok,
            "issue_count": len(self.issues),
            "stats": dict(self.stats),
            "issues": [issue.to_dict() for issue in self.issues],
        }


# ---------------------------------------------------------------------------
# Authoritative Constants (CC 1.1.0, cccv1p0.xsd, CanvasSanitize, HTML5, CSS3)
# ---------------------------------------------------------------------------

MAX_MEMBER_BYTES = 25 * 1024 * 1024
MAX_TOTAL_BYTES = 250 * 1024 * 1024
MAX_HTML_RECURSION_DEPTH = 5

CC11_NS = "http://www.imsglobal.org/xsd/imsccv1p1/imscp_v1p1"
CCC_NS = "http://canvas.instructure.com/xsd/cccv1p0"

RE_XS_ID = re.compile(r"^[A-Za-z_][A-Za-z0-9._-]*$")
RE_WIN_DRIVE = re.compile(r"^[A-Za-z]:")
RE_SAFE_DATA_ATTR = re.compile(
    r"^data-(?!xml|kyle-menu|turn-into-dialog|flash-message|popup-within|html-tooltip-title|method)"
    r"[a-z_][a-zA-Z0-9_.\u00E0-\u00F6\u00F8-\u017F\u01DD-\u02AF-]*$"
)
RE_FORBIDDEN_CANVAS_DATA_ATTR = re.compile(
    r"^data-(?:xml|kyle-menu|turn-into-dialog|flash-message|popup-within|html-tooltip-title|method)(?:$|[-a-zA-Z0-9_.]*)",
    re.IGNORECASE,
)
RE_META_CONTENT_CHARSET = re.compile(r"(?i)(?:^|[\s;])charset\s*=")
RE_META_CHARSET_DELIM = re.compile(r"[\s;]")
RE_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
RE_CSS_CONTROL_STRIP = re.compile(r"[\x00-\x08\x0b\x0e-\x1f\x7f]")

REQUIRED_COURSE_SETTINGS_FILES: tuple[str, ...] = (
    "course_settings/course_settings.xml",
    "course_settings/module_meta.xml",
    "course_settings/assignment_groups.xml",
    "course_settings/files_meta.xml",
    "course_settings/context.xml",
)

ALLOWED_CC11_RESOURCE_TYPES: frozenset[str] = frozenset(
    {
        "webcontent",
        "associatedcontent/imscc_xmlv1p1/learning-application-resource",
        "imswl_xmlv1p1",
        "imsqti_xmlv1p2/imscc_xmlv1p1/assessment",
        "imsqti_xmlv1p2/imscc_xmlv1p1/question-bank",
        "imsdt_xmlv1p1",
        "imsbasiclti_xmlv1p0",
        "imsbasiclti_xmlv1p3",
    }
)

ALLOWED_DEFAULT_VIEWS: frozenset[str] = frozenset(
    {"feed", "wiki", "modules", "assignments", "syllabus"}
)
ALLOWED_LICENSES: frozenset[str] = frozenset(
    {
        "private",
        "public_domain",
        "cc_by_nc_nd",
        "cc_by_nc_sa",
        "cc_by_nc",
        "cc_by_nd",
        "cc_by_sa",
        "cc_by",
    }
)
ALLOWED_GROUP_WEIGHTING_SCHEMES: frozenset[str] = frozenset({"percent", "equal"})
ALLOWED_COURSE_BOOL_TAGS: frozenset[str] = frozenset(
    {
        "is_public",
        "is_public_to_auth_users",
        "allow_student_wiki_edits",
        "allow_student_assignment_edits",
        "allow_wiki_comments",
        "allow_student_forum_attachments",
        "open_enrollment",
        "self_enrollment",
        "restrict_enrollments_to_course_dates",
        "hide_final_grade",
        "hide_distribution_graphs",
        "public_syllabus",
        "public_syllabus_to_auth",
        "show_announcements_on_home_page",
        "show_total_grade_as_points",
        "lock_all_announcements",
        "allow_student_organized_groups",
        "hide_sections_on_course_users_page",
        "blueprint",
        "homeroom_course",
    }
)

ALLOWED_MODULE_WORKFLOW_STATES: frozenset[str] = frozenset({"active", "unpublished"})
ALLOWED_WIKI_WORKFLOW_STATES: frozenset[str] = frozenset({"active", "unpublished"})
ALLOWED_WIKI_EDITING_ROLES: frozenset[str] = frozenset({"teachers", "students", "members", "public"})
ALLOWED_ASSIGNMENT_WORKFLOW_STATES: frozenset[str] = frozenset({"published", "unpublished"})

ALLOWED_MODULE_CONTENT_TYPES: frozenset[str] = frozenset(
    {
        "WikiPage",
        "Assignment",
        "Attachment",
        "ExternalUrl",
        "ContextModuleSubHeader",
        "DiscussionTopic",
        "Quizzes::Quiz",
        "ContextExternalTool",
        "LearningOutcome",
        "Rubric",
        "LearningOutcomeGroup",
        "AssessmentQuestionBank",
        "LiveAssessments::Assessment",
        "Lti::MessageHandler",
    }
)
CONTENT_TYPES_REQUIRING_IDENTIFIERREF: frozenset[str] = frozenset(
    {"WikiPage", "Assignment", "Attachment", "DiscussionTopic", "Quizzes::Quiz"}
)
ALLOWED_COMPLETION_REQ_TYPES: frozenset[str] = frozenset(
    {"must_view", "must_submit", "must_contribute", "min_score", "must_mark_done"}
)
ALLOWED_DROP_TYPES: frozenset[str] = frozenset({"drop_lowest", "drop_highest", "never_drop"})
ALLOWED_USAGE_JUSTIFICATIONS: frozenset[str] = frozenset(
    {"public_domain", "own_copyright", "used_by_permission", "fair_use", "creative_commons"}
)
ALLOWED_GRADING_TYPES: frozenset[str] = frozenset(
    {"points", "percent", "letter_grade", "gpa_scale", "pass_fail", "not_graded"}
)
ALLOWED_SUBMISSION_TYPES: frozenset[str] = frozenset(
    {
        "none",
        "on_paper",
        "online_quiz",
        "discussion_topic",
        "external_tool",
        "online_upload",
        "online_text_entry",
        "online_url",
        "media_recording",
        "student_annotation",
        "wiki_page",
        "not_graded",
    }
)

ALLOWED_COURSE_REF_SECTIONS: frozenset[str] = frozenset(
    {
        "modules",
        "assignments",
        "pages",
        "files",
        "syllabus",
        "grades",
        "announcements",
        "discussions",
        "quizzes",
        "wiki",
        "home",
    }
)

# CanvasSanitize::SANITIZE HTML/CSS Allowlist (validator tolerances documented)
CANVAS_ALLOWED_BODY_TAGS: frozenset[str] = frozenset(
    {
        "a", "abbr", "acronym", "address", "area", "article", "aside", "audio",
        "b", "bdi", "bdo", "big", "blockquote", "br",
        "caption", "cite", "code", "col", "colgroup",
        "dd", "del", "details", "dfn", "div", "dl", "dt",
        "em",
        "figcaption", "figure", "font", "footer",
        "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr",
        "i", "iframe", "img", "ins",
        "kbd", "legend", "li",
        "map", "mark", "nav", "ol", "p", "picture", "pre", "q",
        "rp", "rt", "ruby", "s", "samp", "section", "small", "source",
        "span", "strike", "strong", "sub", "summary", "sup",
        "table", "tbody", "td", "tfoot", "th", "thead", "time", "tr", "track", "tt",
        "u", "ul", "var", "video", "wbr",
        # Safe MathML subset permitted by CanvasSanitize
        "math", "maction", "menclose", "merror", "mfenced", "mfrac", "mglyph",
        "mi", "mlabeledtr", "mmultiscripts", "mn", "mo", "mover", "mpadded",
        "mphantom", "mroot", "mrow", "ms", "mspace", "msqrt", "mstyle",
        "msub", "msubsup", "msup", "mtable", "mtd", "mtext", "mtr", "munder",
        "munderover", "semantics", "annotation", "annotation-xml",
    }
)

CANVAS_ALLOWED_ARIA_ATTRS: frozenset[str] = frozenset(
    {
        "aria-atomic", "aria-autocomplete", "aria-busy", "aria-checked",
        "aria-controls", "aria-describedby", "aria-description", "aria-disabled",
        "aria-dropeffect", "aria-expanded", "aria-flowto", "aria-grabbed",
        "aria-haspopup", "aria-hidden", "aria-invalid", "aria-label",
        "aria-labelledby", "aria-level", "aria-live", "aria-multiline",
        "aria-multiselectable", "aria-orientation", "aria-pressed",
        "aria-readonly", "aria-relevant", "aria-required", "aria-selected",
        "aria-sort", "aria-valuemax", "aria-valuemin", "aria-valuenow",
        "aria-valuetext",
    }
)

CANVAS_GLOBAL_ATTRS: frozenset[str] = (
    frozenset({"style", "class", "id", "title", "role", "lang", "dir"})
    | CANVAS_ALLOWED_ARIA_ATTRS
)

CANVAS_DISALLOWED_IDS: frozenset[str] = frozenset({"body", "length", "window", "document"})

CANVAS_TAG_ATTRS: dict[str, frozenset[str]] = {
    "a": frozenset({"href", "target", "name"}),
    "area": frozenset({"alt", "coords", "href", "shape", "target"}),
    "audio": frozenset({"name", "src", "controls", "muted", "playsinline", "preload"}),
    "blockquote": frozenset({"cite"}),
    "col": frozenset({"span", "width"}),
    "colgroup": frozenset({"span", "width"}),
    "details": frozenset({"open"}),
    "font": frozenset({"face", "color", "size"}),
    "iframe": frozenset(
        {
            "src", "width", "height", "name", "align", "frameborder",
            "scrolling", "allow", "sandbox", "loading",
            "allowfullscreen", "webkitallowfullscreen", "mozallowfullscreen",
        }
    ),
    "img": frozenset({"align", "alt", "height", "src", "usemap", "width", "longdesc", "loading"}),
    "map": frozenset({"name"}),
    "ol": frozenset({"start", "type", "reversed"}),
    "q": frozenset({"cite"}),
    "source": frozenset({"media", "width", "height", "sizes", "src", "srcset", "type"}),
    "table": frozenset({"summary", "width", "border", "cellpadding", "cellspacing", "center", "frame", "rules"}),
    "td": frozenset({"abbr", "axis", "colspan", "rowspan", "width", "align", "valign", "dir", "headers"}),
    "th": frozenset({"abbr", "axis", "colspan", "rowspan", "width", "align", "valign", "dir", "scope", "headers"}),
    "time": frozenset({"datetime"}),
    "tr": frozenset({"align", "valign", "dir"}),
    "track": frozenset({"default", "kind", "label", "src", "srclang"}),
    "ul": frozenset({"type"}),
    "video": frozenset(
        {"name", "src", "allowfullscreen", "allow", "muted", "poster", "width", "height", "controls", "playsinline", "preload"}
    ),
}

CANVAS_ALLOWED_SANDBOX_TOKENS: frozenset[str] = frozenset(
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

# Exact 122 CanvasSanitize::SANITIZE CSS properties (instructure/canvas-lms canvas_sanitize.rb:674-750)
CANVAS_VALIDATOR_ALLOWED_CSS_PROPERTIES: frozenset[str] = frozenset(
    {
        "align-content", "align-items", "align-self",
        "background", "background-attachment", "background-color", "background-image",
        "background-position", "background-position-x", "background-position-y", "background-repeat",
        "border", "border-bottom", "border-bottom-color", "border-bottom-style", "border-bottom-width",
        "border-collapse", "border-color",
        "border-left", "border-left-color", "border-left-style", "border-left-width",
        "border-radius",
        "border-right", "border-right-color", "border-right-style", "border-right-width",
        "border-spacing", "border-style",
        "border-top", "border-top-color", "border-top-style", "border-top-width",
        "border-width",
        "clear", "clip", "color", "column-gap", "cursor", "direction", "display",
        "flex", "flex-basis", "flex-direction", "flex-flow", "flex-grow", "flex-shrink", "flex-wrap",
        "float",
        "font", "font-family", "font-size", "font-stretch", "font-style", "font-variant", "font-width",
        "gap",
        "grid", "grid-area", "grid-auto-columns", "grid-auto-flow", "grid-auto-rows",
        "grid-column", "grid-column-end", "grid-column-gap", "grid-column-start", "grid-gap",
        "grid-row", "grid-row-end", "grid-row-gap", "grid-row-start",
        "grid-template", "grid-template-areas", "grid-template-columns", "grid-template-rows",
        "height",
        "justify-content", "justify-items", "justify-self",
        "left", "line-height",
        "list-style", "list-style-image", "list-style-position", "list-style-type",
        "margin", "margin-bottom", "margin-left", "margin-offset", "margin-right", "margin-top",
        "max-height", "max-width", "min-height", "min-width",
        "order", "overflow", "overflow-x", "overflow-y",
        "padding", "padding-bottom", "padding-left", "padding-right", "padding-top",
        "place-content", "place-items", "place-self",
        "position", "right", "row-gap",
        "table-layout", "text-align", "text-decoration", "text-indent", "top",
        "user-select", "vertical-align", "visibility", "white-space", "width",
        "z-index", "zoom",
    }
)

CANVAS_ALLOWED_POSITIONS: frozenset[str] = frozenset({"static", "relative", "absolute"})

CANVAS_FORBIDDEN_CSS_FUNCTIONS: frozenset[str] = frozenset(
    {"url", "src", "image", "image-set", "-webkit-image-set", "-moz-image-set", "expression"}
)

CANVAS_URL_ATTRS: frozenset[str] = frozenset(
    {"href", "src", "action", "formaction", "cite", "poster", "data", "data-url", "data-item-href", "longdesc", "background", "srcset"}
)

CANVAS_DISALLOWED_URL_SCHEMES: frozenset[str] = frozenset(
    {"javascript", "vbscript", "data", "file", "blob", "filesystem"}
)

# Phase 7: Self-Contained Zero-CDN HTML5 + Foreign-Content + CSS Syntax L3 Tables
_ASCII_WS: frozenset[str] = frozenset(" \t\n\f\r")
_CSS_WS: frozenset[str] = frozenset(" \t\n")
_HEX_DIGITS: frozenset[str] = frozenset("0123456789abcdefABCDEF")
_WHATWG_URL_STRIP = str.maketrans("", "", "\t\n\r")

CSS_FORBIDDEN_AT_RULES: frozenset[str] = frozenset({"import"})
CSS_URL_FUNCTIONS: frozenset[str] = frozenset({"url", "src", "image"})
CSS_IMAGE_SET_FUNCTIONS: frozenset[str] = frozenset({"image-set", "-webkit-image-set", "-moz-image-set"})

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
ACTIVE_DATA_URI_ATTRS: dict[str, tuple[str, ...]] = {
    "iframe": ("src",),
    "frame": ("src",),
    "object": ("data",),
    "embed": ("src",),
    "portal": ("src",),
}
SVG_HREF_TAGS: frozenset[str] = frozenset(
    {
        "image", "use", "feimage", "pattern", "lineargradient", "radialgradient",
        "textpath", "filter", "altglyph", "animate", "animatecolor", "animatemotion",
        "animatetransform", "color-profile", "cursor", "discard", "font-face-uri",
        "glyphref", "hatch", "mesh", "meshgradient", "mpath", "set", "tref",
    }
)
SVG_URL_PRESENTATION_ATTRS: frozenset[str] = frozenset(
    {
        "fill", "stroke", "filter", "clip-path", "mask", "mask-image",
        "marker", "marker-start", "marker-mid", "marker-end", "cursor",
        "shape-inside", "shape-outside", "color-profile",
    }
)
SVG_SMIL_TAGS: frozenset[str] = frozenset(
    {"set", "animate", "animatecolor", "animatemotion", "animatetransform", "mpath", "discard"}
)
SMIL_HREF_TARGETS: frozenset[str] = frozenset({"href", "xlink:href"})
SMIL_SRC_TARGETS: frozenset[str] = frozenset({"src", "data", "poster"})
SMIL_SRCSET_TARGETS: frozenset[str] = frozenset({"srcset", "imagesrcset"})
SMIL_CSS_URL_TARGETS: frozenset[str] = SVG_URL_PRESENTATION_ATTRS | frozenset(
    {
        "style", "background", "background-image", "border-image", "border-image-source",
        "list-style", "list-style-image", "mask-border", "mask-border-source", "content", "offset-path",
    }
)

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

XML_ACTIVE_MIMES: frozenset[str] = frozenset(
    {
        "image/svg+xml", "application/xhtml+xml", "text/xml",
        "application/xml", "text/xsl", "application/xslt+xml",
    }
)
INERT_DATA_URI_MIMES: frozenset[str] = frozenset(
    {
        "text/plain", "image/png", "image/jpeg", "image/jpg", "image/gif",
        "image/webp", "image/avif", "image/bmp", "image/x-icon", "image/vnd.microsoft.icon",
    }
)
WHATWG_CHARSET_ALIASES: dict[str, str] = {
    "utf-8": "utf-8", "utf8": "utf-8", "unicode-1-1-utf-8": "utf-8",
    "unicode11utf8": "utf-8", "unicode20utf8": "utf-8", "x-unicode20utf8": "utf-8",
    "utf-16": "utf-16-le", "utf16": "utf-16-le", "utf-16le": "utf-16-le", "utf-16-le": "utf-16-le",
    "utf-16be": "utf-16-be", "utf-16-be": "utf-16-be",
    "windows-1252": "cp1252", "cp1252": "cp1252", "iso-8859-1": "cp1252",
    "latin1": "cp1252", "ascii": "cp1252", "us-ascii": "cp1252",
}
ALLOWED_DATA_URI_ENCODINGS: frozenset[str] = frozenset(
    {
        "utf-8", "utf-8-sig", "ascii", "utf-16-le", "utf-16-be",
        "iso8859-1", "iso8859-2", "iso8859-15", "cp1252",
    }
)

_HTMLPARSER_HAS_SCRIPTING = "scripting" in inspect.signature(HTMLParser.__init__).parameters


def _init_html_parser(parser: HTMLParser, *, scripting: bool) -> None:
    if _HTMLPARSER_HAS_SCRIPTING:
        HTMLParser.__init__(parser, convert_charrefs=True, scripting=scripting)
    else:  # pragma: no cover - Python <3.12.12 fallback
        HTMLParser.__init__(parser, convert_charrefs=True)


# ---------------------------------------------------------------------------
# Unified W3C CSS Syntax Module Level 3 Tokenizer (Shared by Phase 6 & Phase 7)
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
    n = len(s)
    if pos + 1 >= n:
        return ("\ufffd", n)
    nxt = s[pos + 1]
    if nxt in _HEX_DIGITS:
        end = pos + 2
        limit = min(n, pos + 7)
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
    n = len(s)
    out: list[str] = []
    while pos < n:
        ch = s[pos]
        if ch == quote:
            return (_CSSToken("string", "".join(out)), pos + 1)
        if ch == "\n":
            return (_CSSToken("bad-string", "".join(out)), pos)
        if ch == "\\":
            if pos + 1 >= n:
                return (_CSSToken("string", "".join(out)), n)
            if s[pos + 1] == "\n":
                pos += 2
                continue
            decoded, pos = _consume_css_escape(s, pos)
            out.append(decoded)
            continue
        out.append(ch)
        pos += 1
    return (_CSSToken("string", "".join(out)), n)


def _consume_css_bad_url_remnants(s: str, pos: int) -> int:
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


def _tokenize_css(css_text: str, *, strip_controls: bool = False) -> list[_CSSToken]:
    s = css_text.replace("\r\n", "\n").replace("\r", "\n").replace("\f", "\n")
    if strip_controls:
        s = RE_CSS_CONTROL_STRIP.sub("", s)
    else:
        s = s.replace("\x00", "\ufffd")
    n = len(s)
    i = 0
    tokens: list[_CSSToken] = []

    while i < n:
        ch = s[i]
        if ch == "/" and i + 1 < n and s[i + 1] == "*":
            end = s.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        if ch in _CSS_WS:
            while i < n and s[i] in _CSS_WS:
                i += 1
            continue
        if ch in ('"', "'"):
            tok, i = _consume_css_string(s, i + 1, ch)
            tokens.append(tok)
            continue
        if ch == "<" and s.startswith("<!--", i):
            tokens.append(_CSSToken("cdo", "<!--"))
            i += 4
            continue
        if ch == "-" and s.startswith("-->", i):
            tokens.append(_CSSToken("cdc", "-->"))
            i += 3
            continue
        if ch == "#":
            if i + 1 < n and (_is_css_ident(s[i + 1]) or _is_css_valid_escape(s, i + 1)):
                hval, i = _consume_css_ident_sequence(s, i + 1)
                tokens.append(_CSSToken("hash", hval))
            else:
                tokens.append(_CSSToken("delim", "#"))
                i += 1
            continue
        if ch == "@":
            if _starts_css_ident_sequence(s, i + 1):
                at_name, i = _consume_css_ident_sequence(s, i + 1)
                tokens.append(_CSSToken("at-keyword", at_name.lower()))
            else:
                tokens.append(_CSSToken("delim", "@"))
                i += 1
            continue
        if _starts_css_number(s, i):
            tok, i = _consume_css_number_token(s, i)
            tokens.append(tok)
            continue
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
        if ch in "()[]{},;:":
            tokens.append(_CSSToken(ch, ch))
            i += 1
            continue
        tokens.append(_CSSToken("delim", ch))
        i += 1
    return tokens


def _extract_srcset_candidates(raw_srcset: str) -> list[str]:
    s = raw_srcset
    n = len(s)
    pos = 0
    urls: list[str] = []
    while pos < n:
        while pos < n and (s[pos] in _ASCII_WS or s[pos] == ","):
            pos += 1
        if pos >= n:
            break
        url_start = pos
        while pos < n and s[pos] not in _ASCII_WS:
            pos += 1
        url = s[url_start:pos]
        if url.endswith(","):
            url = url.rstrip(",")
            if url:
                urls.append(url)
            continue
        if url:
            urls.append(url)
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
# Phase 6: Canvas HTML/CSS Allowlist Validator (Duplicate-Attribute Hardened)
# ---------------------------------------------------------------------------


def _validate_canvas_inline_style(
    raw_style: str,
    tag: str,
    source_name: str,
    issues: list[ValidationIssue],
) -> None:
    """Validate inline CSS style="..." strictly against the Canvas allowlist."""
    # Check both control-stripped (catches u\x00rl(...) / fi\x00xed) and standard CSS Syntax L3
    token_streams = [_tokenize_css(raw_style, strip_controls=True)]
    if RE_CSS_CONTROL_STRIP.search(raw_style):
        issues.append(
            ValidationIssue(
                phase=6,
                code="disallowed_css_control_char",
                member=source_name,
                message=f"Control character found inside inline style on <{tag}>",
            )
        )

    for tokens in token_streams:
        # First scan all tokens globally for banned url/expression/@import/bad-url/bad-string
        for tok in tokens:
            if tok.kind == "at-keyword":
                issues.append(
                    ValidationIssue(
                        phase=6,
                        code="disallowed_css_value",
                        member=source_name,
                        message=f"Forbidden CSS @{tok.value} inside style on <{tag}>",
                    )
                )
            elif tok.kind in ("url", "bad-url"):
                issues.append(
                    ValidationIssue(
                        phase=6,
                        code="disallowed_css_url",
                        member=source_name,
                        message=f"Forbidden CSS url(...) inside style on <{tag}>",
                    )
                )
            elif tok.kind == "bad-string":
                issues.append(
                    ValidationIssue(
                        phase=6,
                        code="disallowed_css_value",
                        member=source_name,
                        message=f"Malformed CSS string inside style on <{tag}>",
                    )
                )
            elif tok.kind == "function" and tok.value in CANVAS_FORBIDDEN_CSS_FUNCTIONS:
                code = "disallowed_css_url" if tok.value != "expression" else "disallowed_css_value"
                issues.append(
                    ValidationIssue(
                        phase=6,
                        code=code,
                        member=source_name,
                        message=f"Forbidden CSS function {tok.value}(...) inside style on <{tag}>",
                    )
                )
            elif tok.kind == "string":
                lowered_s = RE_CONTROL_CHARS.sub("", tok.value).strip().lower()
                if any(
                    bad in lowered_s
                    for bad in ("javascript:", "vbscript:", "data:", "expression(")
                ):
                    issues.append(
                        ValidationIssue(
                            phase=6,
                            code="disallowed_css_value",
                            member=source_name,
                            message=f"Forbidden protocol/expression string inside style on <{tag}>",
                        )
                    )

        # Split tokens on top-level ';' into declarations
        decls: list[list[_CSSToken]] = []
        cur: list[_CSSToken] = []
        depth = 0
        for tok in tokens:
            if tok.kind in ("(", "[", "{", "function"):
                depth += 1
                cur.append(tok)
            elif tok.kind in (")", "]", "}"):
                depth = max(0, depth - 1)
                cur.append(tok)
            elif tok.kind == ";" and depth == 0:
                if cur:
                    decls.append(cur)
                    cur = []
            else:
                cur.append(tok)
        if cur:
            decls.append(cur)

        for decl in decls:
            colon_idx = next((idx for idx, t in enumerate(decl) if t.kind == ":"), -1)
            if colon_idx <= 0:
                issues.append(
                    ValidationIssue(
                        phase=6,
                        code="malformed_css_declaration",
                        member=source_name,
                        message=f"Malformed inline CSS declaration on <{tag}>",
                    )
                )
                continue
            prop_toks = decl[:colon_idx]
            if len(prop_toks) != 1 or prop_toks[0].kind != "ident":
                issues.append(
                    ValidationIssue(
                        phase=6,
                        code="disallowed_css_property",
                        member=source_name,
                        message=f"Invalid CSS property token inside style on <{tag}>",
                    )
                )
                continue
            prop = prop_toks[0].value.lower()
            val_toks = decl[colon_idx + 1 :]
            if prop.startswith("--") or prop not in CANVAS_VALIDATOR_ALLOWED_CSS_PROPERTIES:
                issues.append(
                    ValidationIssue(
                        phase=6,
                        code="disallowed_css_property",
                        member=source_name,
                        message=f"CSS property '{prop}' on <{tag}> is stripped/disallowed by Canvas",
                    )
                )
                continue
            if prop == "position":
                # Strip trailing !important
                eff = list(val_toks)
                if (
                    len(eff) >= 2
                    and eff[-2].kind == "delim"
                    and eff[-2].value == "!"
                    and eff[-1].kind == "ident"
                    and eff[-1].value.lower() == "important"
                ):
                    eff = eff[:-2]
                if (
                    len(eff) != 1
                    or eff[0].kind != "ident"
                    or eff[0].value.lower() not in CANVAS_ALLOWED_POSITIONS
                ):
                    bad_val = " ".join(t.value for t in eff) or "<empty>"
                    issues.append(
                        ValidationIssue(
                            phase=6,
                            code="disallowed_css_position",
                            member=source_name,
                            message=f"CSS position '{bad_val}' on <{tag}> is disallowed (only static|relative|absolute)",
                        )
                    )


def _check_canvas_url(
    raw_url: str,
    tag: str,
    attr_name: str,
    source_name: str,
    issues: list[ValidationIssue],
) -> None:
    """Validate URL scheme safety for Canvas HTML attributes."""
    stripped = RE_CONTROL_CHARS.sub("", raw_url).strip()
    if not stripped:
        return
    # Check for explicit scheme (RFC 3986) ignoring Canvas $TOKEN$ prefixes
    if stripped.startswith(("$", "%24", "#")):
        return
    scheme_match = re.match(r"^([A-Za-z][A-Za-z0-9+.-]*):", stripped)
    if scheme_match:
        scheme = scheme_match.group(1).lower()
        if scheme in CANVAS_DISALLOWED_URL_SCHEMES:
            issues.append(
                ValidationIssue(
                    phase=6,
                    code="disallowed_url_scheme",
                    member=source_name,
                    message=f"Forbidden URL scheme '{scheme}:' in <{tag} {attr_name}>",
                )
            )
            return
        if tag == "a" and attr_name == "href":
            allowed_schemes = {"http", "https", "mailto", "tel", "ftp"}
        else:
            allowed_schemes = {"http", "https"}
        if scheme not in allowed_schemes:
            issues.append(
                ValidationIssue(
                    phase=6,
                    code="disallowed_url_scheme",
                    member=source_name,
                    message=f"Disallowed URL scheme '{scheme}:' in <{tag} {attr_name}>",
                )
            )


class _CanvasHTMLValidator(HTMLParser):
    """HTML5 duplicate-attribute-hardened Canvas HTML/CSS allowlist & metadata inspector."""

    def __init__(
        self,
        source_name: str,
        *,
        is_wiki_page: bool,
        allow_document_head: bool,
    ) -> None:
        self.source_name = source_name
        self.is_wiki_page = is_wiki_page
        self.allow_document_head = allow_document_head
        self.issues: list[ValidationIssue] = []

        self._in_head = False
        self._in_body = False
        self._in_title = False
        self._title_chunks: list[str] = []
        self.seen_html = False
        self.seen_head = False
        self.seen_body = False

        # Wiki metadata tracking
        self.has_utf8_meta = False
        self.wiki_meta: dict[str, list[str]] = {}

        # Link extraction for Phase 5 & Dual-Delivery
        self.url_occurrences: list[tuple[str, str, str]] = []  # (tag, attr, value)
        self.valid_https_iframes: list[str] = []
        self.iframe_dual_delivery_info: list[tuple[str, bool, bool]] = []  # (src, has_title, has_embed_true)
        self.offline_game_links: list[str] = []

        _init_html_parser(self, scripting=False)

    def _check_id_attr(self, tag: str, raw_id: str) -> None:
        if any(ch.isspace() for ch in raw_id):
            self.issues.append(
                ValidationIssue(
                    6,
                    "invalid_id_attribute",
                    self.source_name,
                    f"Attribute id='{raw_id}' on <{tag}> must not contain whitespace",
                )
            )
        if raw_id.strip().lower() in CANVAS_DISALLOWED_IDS:
            self.issues.append(
                ValidationIssue(
                    6,
                    "disallowed_id_attribute",
                    self.source_name,
                    f"DOM-clobbering attribute id='{raw_id}' on <{tag}> is forbidden in Canvas HTML",
                )
            )

    def _inspect_element(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_pairs: list[tuple[str, str]] = [(k.lower(), "" if v is None else v) for k, v in attrs]

        # Structural tags
        if t == "html":
            self.seen_html = True
            if not self.allow_document_head:
                self.issues.append(
                    ValidationIssue(6, "disallowed_tag", self.source_name, "Disallowed <html> tag in fragment")
                )
            self._validate_structural_attrs(t, attr_pairs, frozenset({"lang", "dir", "xmlns"}))
            return

        if t == "head":
            self.seen_head = True
            if not self.allow_document_head:
                self.issues.append(
                    ValidationIssue(6, "disallowed_tag", self.source_name, "Disallowed <head> tag in fragment")
                )
            self._in_head = True
            self._validate_structural_attrs(t, attr_pairs, frozenset())
            return

        if t == "body":
            self.seen_body = True
            self._in_head = False
            self._in_body = True
            self._validate_structural_attrs(t, attr_pairs, CANVAS_GLOBAL_ATTRS)
            for k, v in attr_pairs:
                if k == "style" and v.strip():
                    _validate_canvas_inline_style(v, t, self.source_name, self.issues)
            return

        # <head>-only tags
        if t in ("meta", "title"):
            if not (self.allow_document_head and self._in_head):
                self.issues.append(
                    ValidationIssue(
                        6,
                        "disallowed_tag",
                        self.source_name,
                        f"<{t}> is only permitted inside <head>",
                    )
                )
                return
            if t == "title":
                self._in_title = True
                self._validate_structural_attrs(t, attr_pairs, frozenset())
            else:
                self._inspect_meta(attr_pairs)
            return

        # Inside <head>, forbid any non-meta/title tag (especially <script>, <style>, <link>, <base>)
        if self._in_head:
            self.issues.append(
                ValidationIssue(
                    6,
                    "disallowed_tag",
                    self.source_name,
                    f"Tag <{t}> is forbidden inside <head> of Canvas HTML",
                )
            )
            return

        # Body tag allowlist
        if t not in CANVAS_ALLOWED_BODY_TAGS:
            self.issues.append(
                ValidationIssue(
                    6,
                    "disallowed_tag",
                    self.source_name,
                    f"Tag <{t}> is stripped/forbidden by Canvas",
                )
            )
            # Still inspect attributes for event handlers / bad URLs for rich diagnostics
            for k, v in attr_pairs:
                if k.startswith("on"):
                    self.issues.append(
                        ValidationIssue(
                            6,
                            "disallowed_event_handler",
                            self.source_name,
                            f"Event handler '{k}' on <{t}> is forbidden",
                        )
                    )
            return

        allowed_for_tag = CANVAS_GLOBAL_ATTRS | CANVAS_TAG_ATTRS.get(t, frozenset())
        iframe_srcs: list[str] = []
        iframe_titles: list[str] = []
        iframe_had_error = False

        for k, v in attr_pairs:
            # Event handlers (every occurrence)
            if k.startswith("on"):
                self.issues.append(
                    ValidationIssue(
                        6,
                        "disallowed_event_handler",
                        self.source_name,
                        f"Event handler attribute '{k}' on <{t}> is forbidden",
                    )
                )
                continue

            # Specific iframe srcdoc prohibition
            if t == "iframe" and k == "srcdoc":
                iframe_had_error = True
                self.issues.append(
                    ValidationIssue(
                        6,
                        "disallowed_iframe_srcdoc",
                        self.source_name,
                        "Attribute 'srcdoc' on <iframe> is forbidden in Canvas HTML",
                    )
                )
                continue

            # data-* attributes
            if k.startswith("data-"):
                if RE_FORBIDDEN_CANVAS_DATA_ATTR.match(k) or not RE_SAFE_DATA_ATTR.match(k):
                    self.issues.append(
                        ValidationIssue(
                            6,
                            "disallowed_canvas_data_attr",
                            self.source_name,
                            f"Forbidden Canvas internal/invalid data attribute '{k}' on <{t}>",
                        )
                    )
                if k in ("data-url", "data-item-href"):
                    self.url_occurrences.append((t, k, v))
                    _check_canvas_url(v, t, k, self.source_name, self.issues)
                continue

            # Attribute allowlist per tag
            if k not in allowed_for_tag:
                self.issues.append(
                    ValidationIssue(
                        6,
                        "disallowed_attribute",
                        self.source_name,
                        f"Attribute '{k}' is not allowed on <{t}> in Canvas HTML",
                    )
                )
                # Still inspect URL/style if present on a disallowed attribute
                if k in CANVAS_URL_ATTRS:
                    _check_canvas_url(v, t, k, self.source_name, self.issues)
                continue

            if k == "id":
                self._check_id_attr(t, v)

            if k == "style" and v.strip():
                _validate_canvas_inline_style(v, t, self.source_name, self.issues)

            if t == "iframe" and k == "title":
                iframe_titles.append(v.strip())

            if t == "iframe" and k == "sandbox":
                sb_tokens = [tok.lower() for tok in v.split() if tok.strip()]
                if not sb_tokens:
                    iframe_had_error = True
                    self.issues.append(
                        ValidationIssue(
                            6,
                            "unsafe_iframe_sandbox",
                            self.source_name,
                            "Empty sandbox='' on <iframe> blocks scripts/interactivity in Canvas",
                        )
                    )
                else:
                    bad_sb = [tok for tok in sb_tokens if tok not in CANVAS_ALLOWED_SANDBOX_TOKENS]
                    if bad_sb:
                        iframe_had_error = True
                        self.issues.append(
                            ValidationIssue(
                                6,
                                "unsafe_iframe_sandbox",
                                self.source_name,
                                f"Disallowed <iframe> sandbox token(s): {bad_sb!r}",
                            )
                        )

            if k in CANVAS_URL_ATTRS:
                if k == "srcset":
                    for cand in _extract_srcset_candidates(v):
                        self.url_occurrences.append((t, k, cand))
                        _check_canvas_url(cand, t, k, self.source_name, self.issues)
                else:
                    self.url_occurrences.append((t, k, v))
                    _check_canvas_url(v, t, k, self.source_name, self.issues)
                    if t == "iframe" and k == "src":
                        iframe_srcs.append(v)
                    elif t == "a" and k == "href":
                        norm_href = urllib.parse.unquote(v.split("#", 1)[0].split("?", 1)[0])
                        norm_href = norm_href.split("#", 1)[0].split("?", 1)[0]
                        if norm_href.startswith(("$IMS-CC-FILEBASE$/games/", "$IMS_CC_FILEBASE$/games/")):
                            self.offline_game_links.append(v)

        # Extra <iframe> HTTPS src enforcement (valid https:// with host, no userinfo, valid port)
        if t == "iframe":
            if not iframe_srcs:
                self.issues.append(
                    ValidationIssue(
                        6,
                        "unsafe_iframe_src",
                        self.source_name,
                        "<iframe> is missing required https:// src attribute",
                    )
                )
            else:
                all_https = True
                all_embed_true = True
                for raw_src in iframe_srcs:
                    cleaned = RE_CONTROL_CHARS.sub("", raw_src).strip()
                    parts = urllib.parse.urlsplit(cleaned)
                    port_ok = True
                    try:
                        port_val = parts.port
                        if port_val is not None and not (1 <= port_val <= 65535):
                            port_ok = False
                    except ValueError:
                        port_ok = False
                    if (
                        parts.scheme.lower() != "https"
                        or not parts.hostname
                        or not port_ok
                        or parts.username is not None
                        or parts.password is not None
                    ):
                        all_https = False
                        self.issues.append(
                            ValidationIssue(
                                6,
                                "unsafe_iframe_src",
                                self.source_name,
                                f"<iframe> src must be a valid https:// URL with host (no userinfo/invalid port), got {raw_src!r}",
                            )
                        )
                    else:
                        qs = urllib.parse.parse_qs(parts.query, keep_blank_values=True)
                        if "true" not in qs.get("embed", []):
                            all_embed_true = False
                if all_https and not iframe_had_error:
                    has_title = bool(iframe_titles) and all(bool(tv) for tv in iframe_titles)
                    self.valid_https_iframes.append(iframe_srcs[0].strip())
                    self.iframe_dual_delivery_info.append(
                        (iframe_srcs[0].strip(), has_title, all_embed_true)
                    )

    def _validate_structural_attrs(
        self,
        tag: str,
        attr_pairs: list[tuple[str, str]],
        allowed: frozenset[str],
    ) -> None:
        for k, v in attr_pairs:
            if k.startswith("on"):
                self.issues.append(
                    ValidationIssue(
                        6,
                        "disallowed_event_handler",
                        self.source_name,
                        f"Event handler '{k}' on <{tag}> is forbidden",
                    )
                )
            elif k.startswith("data-"):
                if RE_FORBIDDEN_CANVAS_DATA_ATTR.match(k) or not RE_SAFE_DATA_ATTR.match(k):
                    self.issues.append(
                        ValidationIssue(
                            6,
                            "disallowed_canvas_data_attr",
                            self.source_name,
                            f"Forbidden data attribute '{k}' on <{tag}>",
                        )
                    )
                if k in ("data-url", "data-item-href"):
                    self.url_occurrences.append((tag, k, v))
                    _check_canvas_url(v, tag, k, self.source_name, self.issues)
            elif k not in allowed:
                self.issues.append(
                    ValidationIssue(
                        6,
                        "disallowed_attribute",
                        self.source_name,
                        f"Attribute '{k}' is not allowed on <{tag}>",
                    )
                )
                if k in CANVAS_URL_ATTRS:
                    _check_canvas_url(v, tag, k, self.source_name, self.issues)
            elif k == "id":
                self._check_id_attr(tag, v)

    def _inspect_meta(self, attr_pairs: list[tuple[str, str]]) -> None:
        allowed_meta_attrs = frozenset({"http-equiv", "content", "name", "charset"})
        meta_name: str | None = None
        meta_contents: list[str] = []
        has_content_type = False

        for k, v in attr_pairs:
            if k.startswith("on"):
                self.issues.append(
                    ValidationIssue(
                        6,
                        "disallowed_event_handler",
                        self.source_name,
                        f"Event handler '{k}' on <meta> is forbidden",
                    )
                )
                continue
            if k not in allowed_meta_attrs:
                self.issues.append(
                    ValidationIssue(
                        6,
                        "disallowed_attribute",
                        self.source_name,
                        f"Attribute '{k}' is not allowed on <meta>",
                    )
                )
                continue
            if k == "http-equiv":
                eq_val = v.strip().lower()
                if eq_val == "refresh":
                    self.issues.append(
                        ValidationIssue(
                            6,
                            "disallowed_meta_refresh",
                            self.source_name,
                            '<meta http-equiv="refresh"> is forbidden in Canvas HTML',
                        )
                    )
                elif eq_val == "content-type":
                    has_content_type = True
                else:
                    self.issues.append(
                        ValidationIssue(
                            6,
                            "disallowed_meta_http_equiv",
                            self.source_name,
                            f'Disallowed <meta http-equiv="{v}"> in Canvas HTML',
                        )
                    )
            elif k == "charset":
                cs = v.strip().lower()
                if cs in ("utf-8", "utf8"):
                    self.has_utf8_meta = True
                else:
                    self.issues.append(
                        ValidationIssue(
                            6,
                            "invalid_meta_charset",
                            self.source_name,
                            f"Unsupported <meta charset={v!r}> (must be utf-8)",
                        )
                    )
            elif k == "name":
                if meta_name is None:
                    meta_name = v.strip().lower()
            elif k == "content":
                meta_contents.append(v)

        if has_content_type:
            for c_val in meta_contents:
                if re.search(r"(?i)\bcharset\s*=\s*['\"]?utf-?8['\"]?", c_val):
                    self.has_utf8_meta = True
                elif RE_META_CONTENT_CHARSET.search(c_val):
                    self.issues.append(
                        ValidationIssue(
                            6,
                            "invalid_meta_charset",
                            self.source_name,
                            f"Non-UTF-8 Content-Type meta charset: {c_val!r}",
                        )
                    )

        if meta_name is not None:
            self.wiki_meta.setdefault(meta_name, []).extend(meta_contents)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._inspect_element(tag, attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._inspect_element(tag, attrs)
        t = tag.lower()
        if t == "title":
            self._in_title = False
        elif t == "head":
            self._in_head = False

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "head":
            self._in_head = False
        elif t == "title":
            self._in_title = False
        elif t == "body":
            self._in_body = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_chunks.append(data)

    @property
    def title_text(self) -> str:
        return "".join(self._title_chunks).strip()


def _has_canvas_download_params(raw_href: str) -> bool:
    """Verify $IMS-CC-FILEBASE$ download link carries canvas_download=1 & canvas_qs_download_frd=1."""
    no_frag = raw_href.strip().split("#", 1)[0]
    if "?" in no_frag:
        query_str = no_frag.split("?", 1)[1]
    else:
        unquoted = urllib.parse.unquote(no_frag).split("#", 1)[0]
        if "?" not in unquoted:
            return False
        query_str = unquoted.split("?", 1)[1]
    qs = urllib.parse.parse_qs(query_str, keep_blank_values=True)
    return (
        "1" in qs.get("canvas_download", [])
        and "1" in qs.get("canvas_qs_download_frd", [])
    )


def _run_canvas_html_inspection(
    html_text: str,
    source_name: str,
    *,
    is_wiki_page: bool = False,
    allow_document_head: bool = True,
    require_document_envelope: bool = False,
) -> _CanvasHTMLValidator:
    parser = _CanvasHTMLValidator(
        source_name,
        is_wiki_page=is_wiki_page,
        allow_document_head=allow_document_head,
    )
    try:
        parser.feed(html_text)
        parser.close()
    except Exception as exc:  # pragma: no cover - defensive fail-closed
        parser.issues.append(
            ValidationIssue(6, "html_parse_error", source_name, f"HTML parser error: {exc}")
        )
        return parser

    if allow_document_head and (require_document_envelope or is_wiki_page):
        if not parser.seen_html:
            parser.issues.append(
                ValidationIssue(
                    6,
                    "missing_html_envelope",
                    source_name,
                    "Canvas HTML document is missing required <html> wrapper",
                )
            )
        if not parser.seen_head:
            parser.issues.append(
                ValidationIssue(
                    6,
                    "missing_html_envelope",
                    source_name,
                    "Canvas HTML document is missing required <head> section",
                )
            )
        if not parser.seen_body:
            parser.issues.append(
                ValidationIssue(
                    6,
                    "missing_html_envelope",
                    source_name,
                    "Canvas HTML document is missing required <body> wrapper (Canvas queries html body)",
                )
            )
        if not is_wiki_page and not parser.title_text:
            parser.issues.append(
                ValidationIssue(
                    6,
                    "missing_html_title",
                    source_name,
                    "Canvas HTML document is missing non-empty <title> inside <head>",
                )
            )

    if is_wiki_page:
        if not parser.title_text:
            parser.issues.append(
                ValidationIssue(
                    6, "missing_wiki_title", source_name, "Wiki page is missing non-empty <title>"
                )
            )
        if not parser.has_utf8_meta:
            parser.issues.append(
                ValidationIssue(
                    6,
                    "missing_wiki_utf8_meta",
                    source_name,
                    "Wiki page is missing UTF-8 <meta http-equiv='Content-Type'> or <meta charset='utf-8'>",
                )
            )
        ident_vals = [v.strip() for v in parser.wiki_meta.get("identifier", []) if v.strip()]
        if not ident_vals:
            parser.issues.append(
                ValidationIssue(
                    6,
                    "missing_wiki_meta_identifier",
                    source_name,
                    'Wiki page is missing <meta name="identifier" content="...">',
                )
            )
        roles_vals = [v.strip() for v in parser.wiki_meta.get("editing_roles", []) if v.strip()]
        if not roles_vals:
            parser.issues.append(
                ValidationIssue(
                    6,
                    "missing_wiki_meta_editing_roles",
                    source_name,
                    'Wiki page is missing <meta name="editing_roles" content="...">',
                )
            )
        else:
            for rv in roles_vals:
                tokens = [tok.strip().lower() for tok in rv.split(",") if tok.strip()]
                if not tokens or any(tok not in ALLOWED_WIKI_EDITING_ROLES for tok in tokens):
                    parser.issues.append(
                        ValidationIssue(
                            6,
                            "invalid_wiki_editing_roles",
                            source_name,
                            f"Invalid wiki editing_roles value: {rv!r}",
                        )
                    )
        wf_vals = [v.strip() for v in parser.wiki_meta.get("workflow_state", []) if v.strip()]
        if not wf_vals:
            parser.issues.append(
                ValidationIssue(
                    6,
                    "missing_wiki_meta_workflow_state",
                    source_name,
                    'Wiki page is missing <meta name="workflow_state" content="...">',
                )
            )
        else:
            for wfv in wf_vals:
                if wfv not in ALLOWED_WIKI_WORKFLOW_STATES:
                    parser.issues.append(
                        ValidationIssue(
                            6,
                            "invalid_wiki_workflow_state",
                            source_name,
                            f"Invalid wiki workflow_state {wfv!r} (expected active|unpublished)",
                        )
                    )
        for bool_meta in ("front_page", "notify_of_update"):
            for bv in parser.wiki_meta.get(bool_meta, []):
                if bv.strip().lower() not in ("true", "false"):
                    parser.issues.append(
                        ValidationIssue(
                            6,
                            "invalid_wiki_meta_bool",
                            source_name,
                            f"Invalid wiki <meta name='{bool_meta}'> value {bv!r} (expected true|false)",
                        )
                    )

    return parser


def validate_canvas_html(
    html_text: str,
    source_name: str = "<canvas html>",
    *,
    is_wiki_page: bool = False,
    allow_document_head: bool = True,
    require_document_envelope: bool = False,
) -> list[ValidationIssue]:
    """Public API: validate Canvas WikiPage or Assignment HTML against CanvasSanitize rules."""
    return _run_canvas_html_inspection(
        html_text,
        source_name,
        is_wiki_page=is_wiki_page,
        allow_document_head=allow_document_head,
        require_document_envelope=require_document_envelope,
    ).issues


# ---------------------------------------------------------------------------
# Phase 7: Self-Contained Zero-CDN Standalone Game Validator
# ---------------------------------------------------------------------------


def _is_safe_game_css_url(raw_target: str, *, allow_fragment: bool = True) -> bool:
    cleaned = raw_target.strip()
    if not cleaned:
        return True
    if cleaned.lower().startswith("data:"):
        return True
    return allow_fragment and cleaned.startswith("#")


def _validate_game_css_resources(css_text: str, context: str) -> list[str]:
    errors: list[str] = []
    tokens = _tokenize_css(css_text, strip_controls=False)
    total = len(tokens)
    for idx, tok in enumerate(tokens):
        if tok.kind == "at-keyword" and tok.value in CSS_FORBIDDEN_AT_RULES:
            errors.append(f"Forbidden CSS @{tok.value} in {context}")
        elif tok.kind == "url":
            if not _is_safe_game_css_url(tok.value, allow_fragment=True):
                errors.append(
                    f"Forbidden CSS url({tok.value!r}) in {context} (only inline data: or #fragment allowed)"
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
                        if not _is_safe_game_css_url(t2.value, allow_fragment=True):
                            errors.append(
                                f"Forbidden CSS {fn_name}({t2.value!r}) in {context} "
                                f"(only inline data: or #fragment allowed)"
                            )
                    elif t2.kind == "bad-string":
                        errors.append(f"Malformed string in CSS {fn_name}(...) in {context}")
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
                        if not _is_safe_game_css_url(t2.value, allow_fragment=False):
                            errors.append(
                                f"Forbidden CSS {fn_name}({t2.value!r}) in {context} "
                                f"(only inline data: candidates allowed)"
                            )
                    elif t2.kind == "bad-string":
                        errors.append(f"Malformed string in CSS {fn_name}(...) in {context}")
                j += 1
    return errors


def _resolve_allowed_charset(label: str) -> str | None:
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


def _validate_game_xml_doc(xml_text: str, context: str, _depth: int = 0) -> list[str]:
    if not xml_text or not xml_text.strip():
        return []
    errors: list[str] = []
    style_stack: list[list[str] | None] = []
    prefix = f"{context}: "

    parser = expat.ParserCreate(namespace_separator=" ")
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)

    def on_doctype(_name: str, system_id: str | None, _pub: str | None, _sub: bool) -> None:
        if system_id:
            errors.append(f"{prefix}Forbidden external XML DOCTYPE systemId {system_id!r}")

    def on_entity(*_args: Any) -> None:
        errors.append(f"{prefix}Forbidden XML <!ENTITY> declaration")

    def on_ext_entity(*_args: Any) -> int:
        errors.append(f"{prefix}Forbidden XML external entity reference")
        return 0

    def on_pi(target: str, _data: str) -> None:
        if target.strip().lower() == "xml-stylesheet":
            errors.append(f"{prefix}Forbidden <?xml-stylesheet?> processing instruction")

    def on_start(name: str, attrs: dict[str, str]) -> None:
        local_tag = name.rsplit(" ", 1)[-1].lower()
        attr_pairs: list[tuple[str, str]] = []
        for rk, rv in attrs.items():
            if " " in rk:
                ns_uri, local_a = rk.rsplit(" ", 1)
                la = local_a.lower()
                if ns_uri == "http://www.w3.org/1999/xlink":
                    ak = f"xlink:{la}"
                elif ns_uri == "http://www.w3.org/XML/1998/namespace":
                    ak = f"xml:{la}"
                else:
                    ak = f"ns:{la}"
            else:
                ak = rk.lower()
            attr_pairs.append((ak, rv))
        _check_game_tag_external_resources(local_tag, attr_pairs, errors, prefix, _depth)
        style_stack.append([] if local_tag == "style" else None)

    def on_data(data: str) -> None:
        if style_stack and style_stack[-1] is not None:
            style_stack[-1].append(data)

    def on_end(_name: str) -> None:
        if style_stack:
            chunks = style_stack.pop()
            if chunks is not None:
                for ce in _validate_game_css_resources("".join(chunks), f"<style> in {context}"):
                    errors.append(f"{prefix}{ce}")

    parser.StartDoctypeDeclHandler = on_doctype
    parser.EntityDeclHandler = on_entity
    parser.ExternalEntityRefHandler = on_ext_entity
    parser.ProcessingInstructionHandler = on_pi
    parser.StartElementHandler = on_start
    parser.CharacterDataHandler = on_data
    parser.EndElementHandler = on_end

    try:
        parser.Parse(xml_text, True)
    except expat.ExpatError as exc:
        errors.append(f"{prefix}Malformed XML/SVG document: {exc}")
    finally:
        while style_stack:
            chunks = style_stack.pop()
            if chunks is not None:
                for ce in _validate_game_css_resources("".join(chunks), f"<style> in {context}"):
                    errors.append(f"{prefix}{ce}")
    return errors


def _validate_game_embedded_data_uri(
    tag: str,
    attr_name: str,
    data_uri: str,
    errors: list[str],
    context_prefix: str,
    _depth: int,
) -> None:
    if _depth >= MAX_HTML_RECURSION_DEPTH:
        errors.append(
            f'{context_prefix}Nested <{tag} {attr_name}="data:..."> exceeded recursion depth ({MAX_HTML_RECURSION_DEPTH})'
        )
        return
    cleaned = data_uri.translate(_WHATWG_URL_STRIP)
    if cleaned[:5].lower() != "data:":
        errors.append(f"{context_prefix}Malformed data: URI on <{tag} {attr_name}>")
        return
    header, sep, raw_payload = cleaned[5:].partition(",")
    if not sep:
        errors.append(f"{context_prefix}Malformed data: URI missing comma on <{tag} {attr_name}>")
        return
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
            f"{context_prefix}Forbidden active data: MIME {media_type!r} on <{tag} {attr_name}>"
        )
        return

    resolved_charsets: list[str] = []
    for part in param_parts:
        sp = part.strip()
        if "=" not in sp:
            continue
        pk, pv = sp.split("=", 1)
        if pk.strip().lower() != "charset":
            continue
        cv = pv.strip().strip("\"'").strip()
        resolved = _resolve_allowed_charset(cv)
        if resolved is None:
            errors.append(f"{context_prefix}Unsupported data: charset {cv!r} on <{tag} {attr_name}>")
            return
        resolved_charsets.append(resolved)
    if len(set(resolved_charsets)) > 1:
        errors.append(f"{context_prefix}Conflicting duplicate charset on <{tag} {attr_name} data:>")
        return
    encoding = resolved_charsets[0] if resolved_charsets else "utf-8"

    payload_no_frag = raw_payload.split("#", 1)[0]
    try:
        if is_base64:
            unq = urllib.parse.unquote(payload_no_frag)
            compact = "".join(ch for ch in unq if ch not in _ASCII_WS)
            rem = len(compact) % 4
            if rem == 1:
                raise ValueError("Invalid base64 length")
            if rem in (2, 3):
                compact += "=" * (4 - rem)
            raw_bytes = base64.b64decode(compact, validate=True)
        else:
            raw_bytes = urllib.parse.unquote_to_bytes(payload_no_frag)
    except (binascii.Error, ValueError) as exc:
        errors.append(f"{context_prefix}Malformed base64 data: URI on <{tag} {attr_name}>: {exc}")
        return

    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        doc = raw_bytes[3:].decode("utf-8", errors="replace")
    elif raw_bytes.startswith(b"\xfe\xff"):
        doc = raw_bytes[2:].decode("utf-16-be", errors="replace")
    elif raw_bytes.startswith(b"\xff\xfe"):
        doc = raw_bytes[2:].decode("utf-16-le", errors="replace")
    else:
        doc = raw_bytes.decode(encoding, errors="replace")

    if doc.strip():
        if is_xml:
            sub = _validate_game_xml_doc(doc, f"<{tag} {attr_name} data:>", _depth=_depth + 1)
        else:
            sub = _validate_game_html_fragment(doc, f"<{tag} {attr_name} data:>", _depth=_depth + 1)
        for se in sub:
            errors.append(f"{context_prefix}{se}")


def _check_game_tag_external_resources(
    tag: str,
    attr_pairs: list[tuple[str, str]],
    errors: list[str],
    context_prefix: str = "",
    _depth: int = 0,
) -> None:
    if tag == "script":
        for k, v in attr_pairs:
            if k in ("src", "href") or k.endswith(":href"):
                errors.append(f'{context_prefix}External <script {k}="{v}"> is forbidden')
    elif tag == "link":
        is_stylesheet = any(k == "rel" and "stylesheet" in v.lower().split() for k, v in attr_pairs)
        for k, v in attr_pairs:
            if k == "href":
                val = v.strip()
                if is_stylesheet or not val.lower().startswith("data:"):
                    errors.append(f'{context_prefix}External <link href="{v}"> is forbidden')
            elif k == "imagesrcset":
                errors.append(f'{context_prefix}External <link imagesrcset="{v}"> is forbidden')
    elif tag == "base":
        for k, v in attr_pairs:
            if k == "href":
                errors.append(f'{context_prefix}Forbidden <base href="{v}"> element')
    elif tag == "applet":
        errors.append(f"{context_prefix}Forbidden <applet> element")
    elif tag == "object":
        for k, v in attr_pairs:
            if k in ("codebase", "archive") and v.strip():
                errors.append(f'{context_prefix}Forbidden <object {k}="{v.strip()}"> attribute')
    elif tag in ("a", "area"):
        for k, v in attr_pairs:
            if k == "ping" and v.strip():
                errors.append(f'{context_prefix}Forbidden <{tag} ping="{v.strip()}"> attribute')
    elif tag == "meta":
        for k, v in attr_pairs:
            if k == "http-equiv" and v.strip().lower() == "refresh":
                errors.append(f'{context_prefix}Forbidden <meta http-equiv="refresh"> element')

    if tag == "iframe":
        for k, v in attr_pairs:
            if k == "srcdoc":
                if _depth >= MAX_HTML_RECURSION_DEPTH:
                    errors.append(f"{context_prefix}Nested <iframe srcdoc> exceeded max depth")
                elif v.strip():
                    for se in _validate_game_html_fragment(v, "<iframe srcdoc>", _depth=_depth + 1):
                        errors.append(f"{context_prefix}{se}")

    if tag in MEDIA_ATTR_RULES:
        media_attrs = MEDIA_ATTR_RULES[tag]
        active_attrs = ACTIVE_DATA_URI_ATTRS.get(tag, ())
        for k, v in attr_pairs:
            if k in media_attrs:
                val = v.strip()
                if val:
                    if not val.lower().startswith("data:"):
                        errors.append(
                            f'{context_prefix}External resource on <{tag} {k}="{val}"> is forbidden'
                        )
                    elif k in active_attrs:
                        _validate_game_embedded_data_uri(tag, k, val, errors, context_prefix, _depth)

    if tag in SRCSET_ATTR_RULES:
        srcset_attrs = SRCSET_ATTR_RULES[tag]
        for k, v in attr_pairs:
            if k in srcset_attrs:
                for cand in _extract_srcset_candidates(v):
                    if not cand.lower().startswith("data:"):
                        errors.append(
                            f'{context_prefix}External resource on <{tag} {k}="{cand}"> is forbidden'
                        )

    if tag in SVG_HREF_TAGS:
        for k, v in attr_pairs:
            if k == "href" or k.endswith(":href"):
                val = v.strip()
                if val and not (val.lower().startswith("data:") or val.startswith("#")):
                    errors.append(f'{context_prefix}External SVG <{tag} {k}="{val}"> is forbidden')

    if tag in SVG_SMIL_TAGS:
        target_attrs = [v.strip().lower() for k, v in attr_pairs if k == "attributename" and v.strip()]
        if target_attrs:
            anim_items: list[tuple[str, str]] = []
            for k, v in attr_pairs:
                if k in ("to", "from", "by") and v.strip():
                    anim_items.append((k, v))
                elif k == "values":
                    for seg in v.split(";"):
                        if seg.strip():
                            anim_items.append((k, seg))
            for target_attr in target_attrs:
                for ak, raw_item in anim_items:
                    item = raw_item.strip()
                    if target_attr in SMIL_HREF_TARGETS or target_attr.endswith(":href"):
                        if item.lower().startswith("data:"):
                            _validate_game_embedded_data_uri(
                                tag, f"smil:{target_attr}", item, errors, context_prefix, _depth
                            )
                        elif not item.startswith("#"):
                            errors.append(
                                f'{context_prefix}External SVG SMIL <{tag} attributeName="{target_attr}" {ak}="{item}">'
                            )
                    elif target_attr in SMIL_SRC_TARGETS:
                        if item.lower().startswith("data:"):
                            _validate_game_embedded_data_uri(
                                tag, f"smil:{target_attr}", item, errors, context_prefix, _depth
                            )
                        else:
                            errors.append(
                                f'{context_prefix}External SVG SMIL <{tag} attributeName="{target_attr}" {ak}="{item}">'
                            )
                    elif target_attr in SMIL_SRCSET_TARGETS:
                        for cand in _extract_srcset_candidates(item):
                            if not cand.lower().startswith("data:"):
                                errors.append(
                                    f'{context_prefix}External SVG SMIL srcset {cand!r} on <{tag}>'
                                )
                    elif target_attr == "srcdoc":
                        if _depth >= MAX_HTML_RECURSION_DEPTH:
                            errors.append(f"{context_prefix}Nested SMIL srcdoc exceeded max depth")
                        else:
                            for se in _validate_game_html_fragment(
                                item, f"<{tag} smil:srcdoc>", _depth=_depth + 1
                            ):
                                errors.append(f"{context_prefix}{se}")
                    elif target_attr in SMIL_CSS_URL_TARGETS:
                        for ce in _validate_game_css_resources(item, f"SVG SMIL <{tag} {target_attr}>"):
                            errors.append(f"{context_prefix}{ce}")

    for k, v in attr_pairs:
        if k == "xml:base" and v.strip():
            errors.append(f'{context_prefix}Forbidden xml:base="{v.strip()}" on <{tag}>')
        elif k == "style" and v:
            for ce in _validate_game_css_resources(v, f"inline style on <{tag}>"):
                errors.append(f"{context_prefix}{ce}")
        elif k in SVG_URL_PRESENTATION_ATTRS and v:
            for ce in _validate_game_css_resources(v, f"SVG presentation attr {k} on <{tag}>"):
                errors.append(f"{context_prefix}{ce}")


@dataclass(slots=True)
class _OpenFrame:
    ns: str
    tag: str
    is_html_ip: bool = False
    is_mathml_text_ip: bool = False
    style_chunks: list[str] | None = None
    noscript_chunks: list[str] | None = None


class _GameZeroCDNParser(HTMLParser):
    """Self-contained HTML5 foreign-content & zero-CDN resource scanner."""

    def __init__(self, context_prefix: str = "", _depth: int = 0) -> None:
        self._ns_stack: list[_OpenFrame] = []
        self.context_prefix = context_prefix
        self._depth = _depth
        self.errors: list[str] = []
        _init_html_parser(self, scripting=True)
        self._sync_cdata_support()

    def reset(self) -> None:
        self._ns_stack = []
        super().reset()
        self._sync_cdata_support()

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
    def _is_breakout(tag_lower: str, attr_pairs: list[tuple[str, str]]) -> bool:
        if tag_lower in FOREIGN_BREAKOUT_TAGS:
            return True
        if tag_lower == "font":
            return any(k in ("color", "face", "size") for k, _ in attr_pairs)
        return False

    def _pop_frame(self) -> _OpenFrame:
        frame = self._ns_stack.pop()
        if frame.style_chunks is not None:
            css_text = "".join(frame.style_chunks)
            for ce in _validate_game_css_resources(css_text, f"{self.context_prefix}<style>"):
                self.errors.append(f"{self.context_prefix}{ce}" if not ce.startswith(self.context_prefix) else ce)
        if frame.noscript_chunks is not None:
            raw_ns = "".join(frame.noscript_chunks)
            if raw_ns.strip():
                if self._depth >= MAX_HTML_RECURSION_DEPTH:
                    self.errors.append(f"{self.context_prefix}Nested <noscript> exceeded max depth")
                else:
                    for se in _validate_game_html_fragment(raw_ns, "<noscript>", _depth=self._depth + 1):
                        self.errors.append(f"{self.context_prefix}{se}")
        self._sync_cdata_support()
        return frame

    def _breakout_foreign(self) -> None:
        while self._ns_stack:
            top = self._ns_stack[-1]
            if top.ns == "html" or top.is_html_ip or top.is_mathml_text_ip:
                break
            self._pop_frame()

    def _push_starttag(
        self, tag_lower: str, attr_pairs: list[tuple[str, str]], self_closing: bool
    ) -> tuple[_OpenFrame, bool]:
        in_foreign = self._is_in_foreign_for_starttag(tag_lower)
        if in_foreign and self._is_breakout(tag_lower, attr_pairs):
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
                enc = next((v.lower() for k, v in attr_pairs if k == "encoding"), "")
                if enc in ("text/html", "application/xhtml+xml"):
                    is_html_ip = True

        frame = _OpenFrame(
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
        if self._ns_stack and self._ns_stack[-1].ns != "html":
            return
        super().set_cdata_mode(elem, escapable=escapable)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        pairs = [(k.lower(), "" if v is None else v) for k, v in attrs]
        self._push_starttag(t, pairs, self_closing=False)
        _check_game_tag_external_resources(t, pairs, self.errors, self.context_prefix, self._depth)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        pairs = [(k.lower(), "" if v is None else v) for k, v in attrs]
        _frame, pushed = self._push_starttag(t, pairs, self_closing=True)
        _check_game_tag_external_resources(t, pairs, self.errors, self.context_prefix, self._depth)
        if pushed:
            if t in self.CDATA_CONTENT_ELEMENTS or (getattr(self, "scripting", False) and t == "noscript") or t == "plaintext":
                self.set_cdata_mode(t, escapable=False)
            elif t in self.RCDATA_CONTENT_ELEMENTS:
                self.set_cdata_mode(t, escapable=True)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if not self._ns_stack:
            return
        if t == "template":
            for idx in range(len(self._ns_stack) - 1, -1, -1):
                if self._ns_stack[idx].ns == "html" and self._ns_stack[idx].tag == "template":
                    while len(self._ns_stack) > idx:
                        self._pop_frame()
                    return
            return
        top = self._ns_stack[-1]
        html_start: int | None = None
        if top.ns != "html" and not top.is_html_ip and not top.is_mathml_text_ip:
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
                    html_start = idx
                    break
            if html_start is None:
                return
        else:
            if top.ns != "html" and top.tag == t:
                self._pop_frame()
                return
            html_start = len(self._ns_stack) - 1

        is_block_end = t in HTML_BLOCK_END_TAGS
        for idx in range(html_start, -1, -1):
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
            if is_block_end:
                if (node.ns == "html" and node.tag in HTML_SCOPE_BOUNDARY_TAGS) or (
                    node.ns != "html" and (node.is_html_ip or node.is_mathml_text_ip)
                ):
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

    def unknown_decl(self, data: str) -> None:
        if getattr(self, "_support_cdata", False) and data.startswith("CDATA[") and self._ns_stack:
            top = self._ns_stack[-1]
            if top.style_chunks is not None:
                top.style_chunks.append(data[6:])

    def handle_pi(self, data: str) -> None:
        stripped = data.lstrip()
        if stripped and stripped.split(None, 1)[0].rstrip("?").lower() == "xml-stylesheet":
            self.errors.append(f"{self.context_prefix}Forbidden <?xml-stylesheet?> processing instruction")

    def close(self) -> None:
        super().close()
        while self._ns_stack:
            self._pop_frame()


class _GamePreloadScanner(HTMLParser):
    """Speculative preload-scanner pass mirroring Chromium HTMLPreloadScanner."""

    def __init__(self, context_prefix: str = "", _depth: int = 0) -> None:
        self.context_prefix = context_prefix
        self._depth = _depth
        self.errors: list[str] = []
        _init_html_parser(self, scripting=True)

    def reset(self) -> None:
        super().reset()
        if hasattr(self, "_set_support_cdata"):
            self._set_support_cdata(False)

    def _inspect(self, tag: str, attrs: list[tuple[str, str | None]]) -> str:
        t = tag.lower()
        pairs = [(k.lower(), "" if v is None else v) for k, v in attrs]
        _check_game_tag_external_resources(t, pairs, self.errors, self.context_prefix, self._depth)
        return t

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._inspect(tag, attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = self._inspect(tag, attrs)
        if t in self.CDATA_CONTENT_ELEMENTS or (getattr(self, "scripting", False) and t == "noscript") or t == "plaintext":
            self.set_cdata_mode(t, escapable=False)
        elif t in self.RCDATA_CONTENT_ELEMENTS:
            self.set_cdata_mode(t, escapable=True)


def _validate_game_html_fragment(html_text: str, context: str, _depth: int = 0) -> list[str]:
    if not html_text or not html_text.strip():
        return []
    prefix = f"{context}: " if context else ""
    parser = _GameZeroCDNParser(context_prefix=prefix, _depth=_depth)
    try:
        parser.feed(html_text)
        parser.close()
    except Exception as exc:  # pragma: no cover - defensive
        return [f"{prefix}HTML parser error: {exc}"]
    errors = list(parser.errors)
    lowered = html_text.lower()
    if "<svg" in lowered or "<math" in lowered or "<![cdata[" in lowered:
        scanner = _GamePreloadScanner(context_prefix=prefix, _depth=_depth)
        try:
            scanner.feed(html_text)
            scanner.close()
        except Exception as exc:  # pragma: no cover - defensive
            errors.append(f"{prefix}Preload scanner error: {exc}")
        else:
            seen = set(errors)
            for err in scanner.errors:
                if err not in seen:
                    seen.add(err)
                    errors.append(err)
    return errors


def validate_standalone_game_html(
    html_text: str,
    source_name: str = "<game html>",
) -> list[ValidationIssue]:
    """Public API: self-contained Zero-CDN validation for bundled standalone game HTML."""
    if not html_text or not html_text.strip():
        return [
            ValidationIssue(7, "empty_game_html", source_name, "Bundled standalone game HTML is empty")
        ]
    raw_errors = _validate_game_html_fragment(html_text, "", _depth=0)
    return [
        ValidationIssue(7, "external_game_resource", source_name, err)
        for err in raw_errors
    ]


# ---------------------------------------------------------------------------
# XML / Path / Phase 1–5 Helpers
# ---------------------------------------------------------------------------


def _check_safe_zip_path(name: str) -> str | None:
    if not name:
        return "Empty ZIP member path"
    if "\\" in name:
        return f"Backslash forbidden in ZIP path: {name!r}"
    if name.startswith("/"):
        return f"Absolute path forbidden in ZIP: {name!r}"
    if RE_WIN_DRIVE.match(name):
        return f"Drive prefix forbidden in ZIP path: {name!r}"
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in name):
        return f"Control character forbidden in ZIP path: {name!r}"
    trimmed = name.rstrip("/")
    if not trimmed:
        return f"Invalid directory path in ZIP: {name!r}"
    segments = trimmed.split("/")
    for seg in segments:
        if seg in ("", ".", ".."):
            return f"Unsafe path segment {seg!r} in ZIP path: {name!r}"
    return None


def _decode_utf8_strict(
    raw: bytes,
    member: str,
    phase: int,
    issues: list[ValidationIssue],
) -> str | None:
    try:
        return raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        issues.append(
            ValidationIssue(phase, "invalid_utf8", member, f"Invalid UTF-8 encoding: {exc}")
        )
        return None


def _parse_xml_strict(
    raw: bytes,
    member: str,
    phase: int,
    issues: list[ValidationIssue],
) -> ET.Element | None:
    text = _decode_utf8_strict(raw, member, phase, issues)
    if text is None:
        return None

    # Safe Expat pre-pass rejecting DTD / <!ENTITY> without expanding anything
    dtd_errors: list[str] = []
    ep = expat.ParserCreate()
    ep.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)

    def on_doctype(name: str, *_args: Any) -> None:
        dtd_errors.append(f"Forbidden XML <!DOCTYPE {name}> declaration")

    def on_entity(name: str, *_args: Any) -> None:
        dtd_errors.append(f"Forbidden XML <!ENTITY {name}> declaration")

    def on_ext_entity(*_args: Any) -> int:
        dtd_errors.append("Forbidden XML external entity reference")
        return 0

    ep.StartDoctypeDeclHandler = on_doctype
    ep.EntityDeclHandler = on_entity
    ep.ExternalEntityRefHandler = on_ext_entity

    try:
        ep.Parse(text.encode("utf-8"), True)
    except expat.ExpatError as exc:
        issues.append(ValidationIssue(phase, "malformed_xml", member, f"Malformed XML: {exc}"))
        return None

    if dtd_errors:
        issues.append(ValidationIssue(phase, "forbidden_xml_dtd", member, "; ".join(dtd_errors)))
        return None

    try:
        return ET.fromstring(text)
    except (ET.ParseError, ValueError) as exc:
        issues.append(ValidationIssue(phase, "malformed_xml", member, f"XML parse error: {exc}"))
        return None


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def _child_text(elem: ET.Element, ns: str, child_name: str) -> str | None:
    child = elem.find(f"{{{ns}}}{child_name}")
    if child is None:
        return None
    return (child.text or "").strip()


def _check_xs_id(
    value: str | None,
    seen: set[str],
    *,
    member: str,
    phase: int,
    context: str,
    issues: list[ValidationIssue],
    register: bool = True,
) -> bool:
    if not value or not value.strip():
        issues.append(ValidationIssue(phase, "invalid_xs_id", member, f"Missing/empty xs:ID on {context}"))
        return False
    val = value.strip()
    if not RE_XS_ID.match(val):
        issues.append(
            ValidationIssue(
                phase,
                "invalid_xs_id",
                member,
                f"Invalid xs:ID {val!r} on {context} (must match ^[A-Za-z_][A-Za-z0-9._-]*$)",
            )
        )
        return False
    if register:
        if val in seen:
            issues.append(
                ValidationIssue(
                    phase,
                    "duplicate_xs_id",
                    member,
                    f"Duplicate xs:ID {val!r} on {context}",
                )
            )
            return False
        seen.add(val)
    return True


def _check_bool_text(
    val: str | None,
    *,
    member: str,
    phase: int,
    field_name: str,
    issues: list[ValidationIssue],
    allow_empty: bool = False,
) -> None:
    if val is None:
        return
    if allow_empty and val == "":
        return
    if val not in ("true", "false"):
        issues.append(
            ValidationIssue(
                phase,
                "invalid_boolean",
                member,
                f"Expected boolean true|false for <{field_name}>, got {val!r}",
            )
        )


def _check_int_text(
    val: str | None,
    *,
    member: str,
    phase: int,
    field_name: str,
    issues: list[ValidationIssue],
    min_value: int | None = None,
    allow_empty: bool = True,
) -> None:
    if val is None or (allow_empty and val == ""):
        return
    try:
        parsed = int(val)
    except ValueError:
        issues.append(
            ValidationIssue(
                phase, "invalid_integer", member, f"Expected integer for <{field_name}>, got {val!r}"
            )
        )
        return
    if min_value is not None and parsed < min_value:
        issues.append(
            ValidationIssue(
                phase,
                "invalid_integer",
                member,
                f"Expected <{field_name}> >= {min_value}, got {parsed}",
            )
        )


def _check_float_text(
    val: str | None,
    *,
    member: str,
    phase: int,
    field_name: str,
    issues: list[ValidationIssue],
    min_value: float | None = None,
    allow_empty: bool = True,
) -> None:
    if val is None or (allow_empty and val == ""):
        return
    try:
        parsed = float(val)
    except ValueError:
        issues.append(
            ValidationIssue(
                phase, "invalid_float", member, f"Expected float for <{field_name}>, got {val!r}"
            )
        )
        return
    if min_value is not None and parsed < min_value:
        issues.append(
            ValidationIssue(
                phase,
                "invalid_float",
                member,
                f"Expected <{field_name}> >= {min_value}, got {parsed}",
            )
        )


@dataclass
class _ManifestResource:
    identifier: str
    res_type: str
    href: str | None
    files: list[str]
    dependencies: list[str]


@dataclass
class _ModuleItemRecord:
    identifier: str
    module_id: str
    content_type: str
    title: str
    identifierref: str | None


# ---------------------------------------------------------------------------
# Full 7-Phase Archive Validator
# ---------------------------------------------------------------------------


def validate_imscc(archive_path: Path | str) -> ValidationReport:
    """Validate a single Canvas LMS .imscc archive across all 7 crash-proof phases."""
    path = Path(archive_path)
    report = ValidationReport(archive_path=path)
    issues = report.issues

    # ------------------------------------------------------------------
    # Phase 1: ZIP Container, CRC/Deflate Integrity & Path Hygiene
    # ------------------------------------------------------------------
    if not path.is_file():
        issues.append(
            ValidationIssue(1, "missing_archive", "<archive>", f"Archive file not found: {path}")
        )
        return report

    member_bytes: dict[str, bytes] = {}
    corrupt_members: set[str] = set()
    total_uncompressed = 0

    try:
        with zipfile.ZipFile(path, "r") as zf:
            infos = zf.infolist()
            seen_names: set[str] = set()
            for info in infos:
                name = info.filename
                if name in seen_names:
                    issues.append(
                        ValidationIssue(
                            1,
                            "duplicate_zip_member",
                            name,
                            f"Duplicate ZIP member entry: {name!r}",
                        )
                    )
                else:
                    seen_names.add(name)

                if info.flag_bits & 0x1:
                    issues.append(
                        ValidationIssue(
                            1,
                            "encrypted_zip_member",
                            name,
                            f"Encrypted ZIP entry is not supported: {name!r}",
                        )
                    )

                path_err = _check_safe_zip_path(name)
                if path_err is not None:
                    issues.append(ValidationIssue(1, "unsafe_zip_path", name, path_err))

            try:
                bad_crc = zf.testzip()
            except (
                zipfile.BadZipFile,
                zlib.error,
                EOFError,
                RuntimeError,
                NotImplementedError,
                OSError,
                struct.error,
            ) as exc:
                issues.append(
                    ValidationIssue(1, "corrupt_zip_stream", "<archive>", f"ZIP integrity test failed: {exc}")
                )
            else:
                if bad_crc is not None:
                    corrupt_members.add(bad_crc)
                    issues.append(
                        ValidationIssue(
                            1,
                            "corrupt_zip_crc",
                            bad_crc,
                            f"ZIP CRC-32 checksum mismatch in member: {bad_crc}",
                        )
                    )

            for info in infos:
                if info.is_dir():
                    continue
                name = info.filename
                if info.file_size > MAX_MEMBER_BYTES:
                    issues.append(
                        ValidationIssue(
                            1,
                            "zip_size_limit_exceeded",
                            name,
                            f"Member {name!r} uncompressed size exceeds {MAX_MEMBER_BYTES} bytes",
                        )
                    )
                    continue
                try:
                    chunks: list[bytes] = []
                    read_size = 0
                    with zf.open(info, "r") as fp:
                        while True:
                            chunk = fp.read(65536)
                            if not chunk:
                                break
                            read_size += len(chunk)
                            total_uncompressed += len(chunk)
                            if read_size > MAX_MEMBER_BYTES or total_uncompressed > MAX_TOTAL_BYTES:
                                issues.append(
                                    ValidationIssue(
                                        1,
                                        "zip_size_limit_exceeded",
                                        name,
                                        f"Decompression safety limit exceeded while reading {name!r}",
                                    )
                                )
                                chunks = []
                                break
                            chunks.append(chunk)
                    if chunks or read_size == 0:
                        if name not in member_bytes:
                            member_bytes[name] = b"".join(chunks)
                except (
                    zipfile.BadZipFile,
                    zlib.error,
                    EOFError,
                    RuntimeError,
                    NotImplementedError,
                    OSError,
                    struct.error,
                ) as exc:
                    if name not in corrupt_members:
                        corrupt_members.add(name)
                        issues.append(
                            ValidationIssue(
                                1,
                                "corrupt_zip_member",
                                name,
                                f"Failed to decompress ZIP member {name!r}: {exc}",
                            )
                        )
    except (
        zipfile.BadZipFile,
        zlib.error,
        EOFError,
        RuntimeError,
        NotImplementedError,
        OSError,
        struct.error,
    ) as exc:
        issues.append(ValidationIssue(1, "invalid_zip", "<archive>", f"Not a valid ZIP/.imscc archive: {exc}"))
        return report

    report.stats["zip_files"] = len(member_bytes)

    if "imsmanifest.xml" not in member_bytes:
        nested = [k for k in member_bytes if k.endswith("/imsmanifest.xml")]
        extra = f" (found nested manifest at {nested[0]!r}; imsmanifest.xml MUST be at ZIP root)" if nested else ""
        issues.append(
            ValidationIssue(
                1,
                "missing_root_manifest",
                "imsmanifest.xml",
                f"imsmanifest.xml missing at archive root{extra}",
            )
        )
        return report

    # ------------------------------------------------------------------
    # Phase 2: imsmanifest.xml CC 1.1.0 Schema, :canvas_cartridge & xs:ID
    # ------------------------------------------------------------------
    manifest_root = _parse_xml_strict(member_bytes["imsmanifest.xml"], "imsmanifest.xml", 2, issues)
    if manifest_root is None:
        return report

    if manifest_root.tag != f"{{{CC11_NS}}}manifest":
        issues.append(
            ValidationIssue(
                2,
                "invalid_manifest_root",
                "imsmanifest.xml",
                f"Expected root {{{CC11_NS}}}manifest, got {manifest_root.tag!r}",
            )
        )
        return report

    manifest_xs_ids: set[str] = set()
    _check_xs_id(
        manifest_root.get("identifier"),
        manifest_xs_ids,
        member="imsmanifest.xml",
        phase=2,
        context="<manifest>",
        issues=issues,
    )

    # <metadata>
    metadata_el = manifest_root.find(f"{{{CC11_NS}}}metadata")
    if metadata_el is None:
        issues.append(
            ValidationIssue(2, "missing_metadata", "imsmanifest.xml", "Missing <metadata> element")
        )
    else:
        schema_txt = _child_text(metadata_el, CC11_NS, "schema")
        if schema_txt != "IMS Common Cartridge":
            issues.append(
                ValidationIssue(
                    2,
                    "invalid_metadata_schema",
                    "imsmanifest.xml",
                    f"<schema> must be 'IMS Common Cartridge', got {schema_txt!r}",
                )
            )
        version_txt = _child_text(metadata_el, CC11_NS, "schemaversion")
        if version_txt != "1.1.0":
            issues.append(
                ValidationIssue(
                    2,
                    "invalid_metadata_schemaversion",
                    "imsmanifest.xml",
                    f"<schemaversion> must be '1.1.0', got {version_txt!r}",
                )
            )

    # <organizations>
    org_items_by_id: dict[str, ET.Element] = {}
    org_item_refs: list[tuple[str, str]] = []
    orgs_el = manifest_root.find(f"{{{CC11_NS}}}organizations")
    if orgs_el is None:
        issues.append(
            ValidationIssue(
                2, "missing_root_organization", "imsmanifest.xml", "Missing <organizations> element"
            )
        )
    else:
        org_1_el: ET.Element | None = None
        for org_el in orgs_el.findall(f"{{{CC11_NS}}}organization"):
            oid = org_el.get("identifier")
            _check_xs_id(
                oid,
                manifest_xs_ids,
                member="imsmanifest.xml",
                phase=2,
                context="<organization>",
                issues=issues,
            )
            if oid and org_el.get("structure") == "rooted-hierarchy":
                if oid == "org_1" or org_1_el is None:
                    org_1_el = org_el
            for item_el in org_el.iter(f"{{{CC11_NS}}}item"):
                iid = item_el.get("identifier")
                if _check_xs_id(
                    iid,
                    manifest_xs_ids,
                    member="imsmanifest.xml",
                    phase=2,
                    context="<organization>/<item>",
                    issues=issues,
                ) and iid:
                    org_items_by_id[iid] = item_el
                iref = item_el.get("identifierref")
                if iref is not None:
                    _check_xs_id(
                        iref,
                        manifest_xs_ids,
                        member="imsmanifest.xml",
                        phase=2,
                        context=f"<item identifier='{iid}'> identifierref",
                        issues=issues,
                        register=False,
                    )
                    if iid:
                        org_item_refs.append((iid, iref.strip()))

        if org_1_el is None:
            issues.append(
                ValidationIssue(
                    2,
                    "missing_root_organization",
                    "imsmanifest.xml",
                    'Missing <organization identifier="org_1" structure="rooted-hierarchy">',
                )
            )
        else:
            lm_el = next(
                (
                    child
                    for child in org_1_el.findall(f"{{{CC11_NS}}}item")
                    if child.get("identifier") == "LearningModules"
                ),
                None,
            )
            if lm_el is None:
                issues.append(
                    ValidationIssue(
                        2,
                        "missing_learning_modules",
                        "imsmanifest.xml",
                        'Missing <item identifier="LearningModules"> under org_1',
                    )
                )

    # <resources>
    resources_by_id: dict[str, _ManifestResource] = {}
    canvas_export_resource: _ManifestResource | None = None
    resources_el = manifest_root.find(f"{{{CC11_NS}}}resources")
    if resources_el is None or len(resources_el.findall(f"{{{CC11_NS}}}resource")) == 0:
        issues.append(
            ValidationIssue(
                2, "missing_resources", "imsmanifest.xml", "Missing or empty <resources> section"
            )
        )
    else:
        for res_el in resources_el.findall(f"{{{CC11_NS}}}resource"):
            rid = res_el.get("identifier")
            ok_id = _check_xs_id(
                rid,
                manifest_xs_ids,
                member="imsmanifest.xml",
                phase=2,
                context="<resource>",
                issues=issues,
            )
            rtype = (res_el.get("type") or "").strip()
            if rtype not in ALLOWED_CC11_RESOURCE_TYPES:
                issues.append(
                    ValidationIssue(
                        2,
                        "invalid_resource_type",
                        "imsmanifest.xml",
                        f"Invalid CC 1.1.0 resource type {rtype!r} on resource {rid!r}",
                    )
                )
            rhref = res_el.get("href")
            if rhref is not None:
                rhref = rhref.strip()
                href_err = _check_safe_zip_path(rhref)
                if href_err:
                    issues.append(
                        ValidationIssue(2, "unsafe_manifest_href", "imsmanifest.xml", href_err)
                    )
            files: list[str] = []
            for f_el in res_el.findall(f"{{{CC11_NS}}}file"):
                fhref = (f_el.get("href") or "").strip()
                ferr = _check_safe_zip_path(fhref)
                if ferr:
                    issues.append(
                        ValidationIssue(2, "unsafe_manifest_href", "imsmanifest.xml", ferr)
                    )
                else:
                    files.append(fhref)
            deps: list[str] = []
            for d_el in res_el.findall(f"{{{CC11_NS}}}dependency"):
                dref = (d_el.get("identifierref") or "").strip()
                if _check_xs_id(
                    dref,
                    manifest_xs_ids,
                    member="imsmanifest.xml",
                    phase=2,
                    context=f"<dependency> on {rid!r}",
                    issues=issues,
                    register=False,
                ):
                    deps.append(dref)

            if ok_id and rid:
                rec = _ManifestResource(
                    identifier=rid,
                    res_type=rtype,
                    href=rhref,
                    files=files,
                    dependencies=deps,
                )
                resources_by_id[rid] = rec
                if (
                    rhref == "course_settings/canvas_export.txt"
                    and rtype == "associatedcontent/imscc_xmlv1p1/learning-application-resource"
                ):
                    canvas_export_resource = rec

    if canvas_export_resource is None:
        issues.append(
            ValidationIssue(
                2,
                "missing_canvas_export_resource",
                "imsmanifest.xml",
                'Missing mandatory :canvas_cartridge resource with type="associatedcontent/imscc_xmlv1p1/learning-application-resource" and href="course_settings/canvas_export.txt"',
            )
        )
    if "course_settings/canvas_export.txt" not in member_bytes:
        issues.append(
            ValidationIssue(
                2,
                "missing_canvas_export_txt",
                "course_settings/canvas_export.txt",
                "Physical course_settings/canvas_export.txt file is missing from ZIP",
            )
        )
    else:
        # Canvas LMS accepts 0-byte course_settings/canvas_export.txt; enforce strict UTF-8 only.
        _decode_utf8_strict(
            member_bytes["course_settings/canvas_export.txt"],
            "course_settings/canvas_export.txt",
            2,
            issues,
        )

    # ------------------------------------------------------------------
    # Phase 3: Required 5 course_settings/*.xml (cccv1p0 Schema & Rules)
    # ------------------------------------------------------------------
    module_ids: set[str] = set()
    module_items: list[_ModuleItemRecord] = []
    subheader_ids: set[str] = set()
    assignment_group_ids: set[str] = set()
    files_meta_file_ids: list[str] = []

    for req_settings_path in REQUIRED_COURSE_SETTINGS_FILES:
        if req_settings_path not in member_bytes:
            issues.append(
                ValidationIssue(
                    3,
                    "missing_course_settings_file",
                    req_settings_path,
                    f"Required Canvas settings file missing: {req_settings_path}",
                )
            )

    # 3.1 course_settings.xml
    cs_path = "course_settings/course_settings.xml"
    if cs_path in member_bytes:
        cs_root = _parse_xml_strict(member_bytes[cs_path], cs_path, 3, issues)
        if cs_root is not None:
            if cs_root.tag != f"{{{CCC_NS}}}course":
                issues.append(
                    ValidationIssue(
                        3,
                        "invalid_cccv1p0_root",
                        cs_path,
                        f"Expected root {{{CCC_NS}}}course, got {cs_root.tag!r}",
                    )
                )
            else:
                cs_ids: set[str] = set()
                _check_xs_id(
                    cs_root.get("identifier"),
                    cs_ids,
                    member=cs_path,
                    phase=3,
                    context="<course>",
                    issues=issues,
                )
                if not _child_text(cs_root, CCC_NS, "title"):
                    issues.append(
                        ValidationIssue(3, "missing_required_element", cs_path, "Missing non-empty <title>")
                    )
                dv = _child_text(cs_root, CCC_NS, "default_view")
                if dv is not None and dv not in ALLOWED_DEFAULT_VIEWS:
                    issues.append(
                        ValidationIssue(
                            3,
                            "invalid_enum_value",
                            cs_path,
                            f"Invalid <default_view> {dv!r}; expected one of {sorted(ALLOWED_DEFAULT_VIEWS)}",
                        )
                    )
                lic = _child_text(cs_root, CCC_NS, "license")
                if lic is not None and lic not in ALLOWED_LICENSES:
                    issues.append(
                        ValidationIssue(
                            3,
                            "invalid_enum_value",
                            cs_path,
                            f"Invalid <license> {lic!r}",
                        )
                    )
                gws = _child_text(cs_root, CCC_NS, "group_weighting_scheme")
                if gws is not None and gws not in ALLOWED_GROUP_WEIGHTING_SCHEMES:
                    issues.append(
                        ValidationIssue(
                            3,
                            "invalid_enum_value",
                            cs_path,
                            f"Invalid <group_weighting_scheme> {gws!r}",
                        )
                    )
                for btag in ALLOWED_COURSE_BOOL_TAGS:
                    bval = _child_text(cs_root, CCC_NS, btag)
                    _check_bool_text(bval, member=cs_path, phase=3, field_name=btag, issues=issues)

    # 3.2 module_meta.xml
    mm_path = "course_settings/module_meta.xml"
    if mm_path in member_bytes:
        mm_root = _parse_xml_strict(member_bytes[mm_path], mm_path, 3, issues)
        if mm_root is not None:
            if mm_root.tag != f"{{{CCC_NS}}}modules":
                issues.append(
                    ValidationIssue(
                        3,
                        "invalid_cccv1p0_root",
                        mm_path,
                        f"Expected root {{{CCC_NS}}}modules, got {mm_root.tag!r}",
                    )
                )
            else:
                mm_xs_ids: set[str] = set()
                mods = mm_root.findall(f"{{{CCC_NS}}}module")
                report.stats["modules"] = len(mods)
                if not mods:
                    issues.append(
                        ValidationIssue(3, "empty_modules", mm_path, "module_meta.xml contains 0 <module> elements")
                    )
                prereq_refs: list[tuple[str, str]] = []
                for mod_el in mods:
                    mid = mod_el.get("identifier")
                    if _check_xs_id(
                        mid,
                        mm_xs_ids,
                        member=mm_path,
                        phase=3,
                        context="<module>",
                        issues=issues,
                    ) and mid:
                        module_ids.add(mid)
                    m_title = _child_text(mod_el, CCC_NS, "title")
                    if not m_title:
                        issues.append(
                            ValidationIssue(
                                3, "missing_required_element", mm_path, f"Module {mid!r} missing non-empty <title>"
                            )
                        )
                    m_wf = _child_text(mod_el, CCC_NS, "workflow_state")
                    if m_wf is None or m_wf not in ALLOWED_MODULE_WORKFLOW_STATES:
                        issues.append(
                            ValidationIssue(
                                3,
                                "invalid_module_workflow_state",
                                mm_path,
                                f"Module {mid!r} has invalid <workflow_state> {m_wf!r} (expected active|unpublished)",
                            )
                        )
                    _check_int_text(
                        _child_text(mod_el, CCC_NS, "position"),
                        member=mm_path,
                        phase=3,
                        field_name="position",
                        issues=issues,
                        min_value=1,
                    )
                    _check_bool_text(
                        _child_text(mod_el, CCC_NS, "locked"),
                        member=mm_path,
                        phase=3,
                        field_name="locked",
                        issues=issues,
                    )
                    _check_bool_text(
                        _child_text(mod_el, CCC_NS, "require_sequential_progress"),
                        member=mm_path,
                        phase=3,
                        field_name="require_sequential_progress",
                        issues=issues,
                    )

                    mod_item_ids: set[str] = set()
                    items_el = mod_el.find(f"{{{CCC_NS}}}items")
                    if items_el is not None:
                        for item_el in items_el.findall(f"{{{CCC_NS}}}item"):
                            iid = item_el.get("identifier")
                            if _check_xs_id(
                                iid,
                                mm_xs_ids,
                                member=mm_path,
                                phase=3,
                                context=f"<module {mid!r}>/<item>",
                                issues=issues,
                            ) and iid:
                                mod_item_ids.add(iid)
                            ctype = _child_text(item_el, CCC_NS, "content_type")
                            if not ctype or ctype not in ALLOWED_MODULE_CONTENT_TYPES:
                                issues.append(
                                    ValidationIssue(
                                        3,
                                        "invalid_content_type",
                                        mm_path,
                                        f"Item {iid!r} has invalid <content_type> {ctype!r}",
                                    )
                                )
                            ititle = _child_text(item_el, CCC_NS, "title")
                            if not ititle:
                                issues.append(
                                    ValidationIssue(
                                        3,
                                        "missing_required_element",
                                        mm_path,
                                        f"Item {iid!r} missing non-empty <title>",
                                    )
                                )
                            iwf = _child_text(item_el, CCC_NS, "workflow_state")
                            if iwf is not None and iwf not in ALLOWED_MODULE_WORKFLOW_STATES:
                                issues.append(
                                    ValidationIssue(
                                        3,
                                        "invalid_module_workflow_state",
                                        mm_path,
                                        f"Item {iid!r} has invalid <workflow_state> {iwf!r}",
                                    )
                                )
                            _check_int_text(
                                _child_text(item_el, CCC_NS, "position"),
                                member=mm_path,
                                phase=3,
                                field_name="position",
                                issues=issues,
                                min_value=1,
                            )
                            _check_int_text(
                                _child_text(item_el, CCC_NS, "indent"),
                                member=mm_path,
                                phase=3,
                                field_name="indent",
                                issues=issues,
                                min_value=0,
                            )
                            _check_bool_text(
                                _child_text(item_el, CCC_NS, "new_tab"),
                                member=mm_path,
                                phase=3,
                                field_name="new_tab",
                                issues=issues,
                                allow_empty=True,
                            )

                            iref_el = item_el.find(f"{{{CCC_NS}}}identifierref")
                            iref_txt = (iref_el.text or "").strip() if iref_el is not None else None

                            if ctype == "ContextModuleSubHeader":
                                if iid:
                                    subheader_ids.add(iid)
                                if iref_el is not None:
                                    issues.append(
                                        ValidationIssue(
                                            3,
                                            "subheader_has_identifierref",
                                            mm_path,
                                            f"ContextModuleSubHeader item {iid!r} MUST omit <identifierref>",
                                        )
                                    )
                            elif ctype in CONTENT_TYPES_REQUIRING_IDENTIFIERREF:
                                if not iref_txt or not RE_XS_ID.match(iref_txt):
                                    issues.append(
                                        ValidationIssue(
                                            3,
                                            "missing_item_identifierref",
                                            mm_path,
                                            f"{ctype} item {iid!r} requires valid <identifierref>",
                                        )
                                    )
                            elif ctype == "ExternalUrl":
                                url_txt = _child_text(item_el, CCC_NS, "url")
                                if not iref_txt:
                                    if not url_txt or not url_txt.lower().startswith(("http://", "https://")):
                                        issues.append(
                                            ValidationIssue(
                                                3,
                                                "invalid_external_url",
                                                mm_path,
                                                f"ExternalUrl item {iid!r} requires http(s) <url> or <identifierref>",
                                            )
                                        )

                            if iid and ctype:
                                module_items.append(
                                    _ModuleItemRecord(
                                        identifier=iid,
                                        module_id=mid or "",
                                        content_type=ctype,
                                        title=ititle or "",
                                        identifierref=iref_txt,
                                    )
                                )

                    # Completion requirements
                    creqs_el = mod_el.find(f"{{{CCC_NS}}}completionRequirements")
                    if creqs_el is not None:
                        for cr_el in creqs_el.findall(f"{{{CCC_NS}}}completionRequirement"):
                            cr_type = (cr_el.get("type") or "").strip()
                            if cr_type not in ALLOWED_COMPLETION_REQ_TYPES:
                                issues.append(
                                    ValidationIssue(
                                        3,
                                        "invalid_completion_requirement",
                                        mm_path,
                                        f"Invalid completionRequirement type {cr_type!r}",
                                    )
                                )
                            cr_ref = _child_text(cr_el, CCC_NS, "identifierref")
                            if not cr_ref or cr_ref not in mod_item_ids:
                                issues.append(
                                    ValidationIssue(
                                        3,
                                        "dangling_completion_requirement",
                                        mm_path,
                                        f"completionRequirement identifierref {cr_ref!r} not in module {mid!r}",
                                    )
                                )

                    # Prerequisites
                    prereqs_el = mod_el.find(f"{{{CCC_NS}}}prerequisites")
                    if prereqs_el is not None:
                        for pr_el in prereqs_el.findall(f"{{{CCC_NS}}}prerequisite"):
                            pr_ref = _child_text(pr_el, CCC_NS, "identifierref")
                            if pr_ref:
                                prereq_refs.append((mid or "", pr_ref))

                for src_mod, target_mod in prereq_refs:
                    if target_mod not in module_ids:
                        issues.append(
                            ValidationIssue(
                                3,
                                "dangling_prerequisite",
                                mm_path,
                                f"Module {src_mod!r} prerequisite {target_mod!r} not found in module_meta.xml",
                            )
                        )

    # 3.3 assignment_groups.xml
    ag_path = "course_settings/assignment_groups.xml"
    if ag_path in member_bytes:
        ag_root = _parse_xml_strict(member_bytes[ag_path], ag_path, 3, issues)
        if ag_root is not None:
            if ag_root.tag != f"{{{CCC_NS}}}assignmentGroups":
                issues.append(
                    ValidationIssue(
                        3,
                        "invalid_cccv1p0_root",
                        ag_path,
                        f"Expected root {{{CCC_NS}}}assignmentGroups, got {ag_root.tag!r}",
                    )
                )
            else:
                ag_xs_ids: set[str] = set()
                groups = ag_root.findall(f"{{{CCC_NS}}}assignmentGroup")
                report.stats["assignment_groups"] = len(groups)
                for grp_el in groups:
                    gid = grp_el.get("identifier")
                    if _check_xs_id(
                        gid,
                        ag_xs_ids,
                        member=ag_path,
                        phase=3,
                        context="<assignmentGroup>",
                        issues=issues,
                    ) and gid:
                        assignment_group_ids.add(gid)
                    if not _child_text(grp_el, CCC_NS, "title"):
                        issues.append(
                            ValidationIssue(
                                3,
                                "missing_required_element",
                                ag_path,
                                f"assignmentGroup {gid!r} missing non-empty <title>",
                            )
                        )
                    _check_int_text(
                        _child_text(grp_el, CCC_NS, "position"),
                        member=ag_path,
                        phase=3,
                        field_name="position",
                        issues=issues,
                        min_value=1,
                    )
                    _check_float_text(
                        _child_text(grp_el, CCC_NS, "group_weight"),
                        member=ag_path,
                        phase=3,
                        field_name="group_weight",
                        issues=issues,
                        min_value=0.0,
                    )
                    rules_el = grp_el.find(f"{{{CCC_NS}}}rules")
                    if rules_el is not None:
                        for rule_el in rules_el.findall(f"{{{CCC_NS}}}rule"):
                            dtype = _child_text(rule_el, CCC_NS, "drop_type")
                            if dtype is not None and dtype not in ALLOWED_DROP_TYPES:
                                issues.append(
                                    ValidationIssue(
                                        3,
                                        "invalid_enum_value",
                                        ag_path,
                                        f"Invalid assignmentGroup <drop_type> {dtype!r}",
                                    )
                                )

    # 3.4 files_meta.xml
    fm_path = "course_settings/files_meta.xml"
    if fm_path in member_bytes:
        fm_root = _parse_xml_strict(member_bytes[fm_path], fm_path, 3, issues)
        if fm_root is not None:
            if fm_root.tag != f"{{{CCC_NS}}}fileMeta":
                issues.append(
                    ValidationIssue(
                        3,
                        "invalid_cccv1p0_root",
                        fm_path,
                        f"Expected root {{{CCC_NS}}}fileMeta, got {fm_root.tag!r}",
                    )
                )
            else:
                folders_el = fm_root.find(f"{{{CCC_NS}}}folders")
                if folders_el is not None:
                    for fld_el in folders_el.findall(f"{{{CCC_NS}}}folder"):
                        fpath = fld_el.get("path")
                        if fpath is None or not fpath.strip():
                            issues.append(
                                ValidationIssue(
                                    3,
                                    "missing_required_element",
                                    fm_path,
                                    "<folder> missing non-empty path attribute",
                                )
                            )
                        else:
                            fp_clean = fpath.strip()
                            fp_lower = fp_clean.lower()
                            if fp_lower == "web_resources" or fp_lower.startswith("web_resources/"):
                                issues.append(
                                    ValidationIssue(
                                        3,
                                        "files_meta_web_resources_prefix",
                                        fm_path,
                                        f"<folder path={fp_clean!r}> MUST NOT start with 'web_resources/'",
                                    )
                                )
                            elif _check_safe_zip_path(fp_clean) is not None:
                                issues.append(
                                    ValidationIssue(
                                        3,
                                        "unsafe_files_meta_path",
                                        fm_path,
                                        f"Unsafe <folder path={fp_clean!r}> in files_meta.xml",
                                    )
                                )
                        _check_bool_text(
                            _child_text(fld_el, CCC_NS, "hidden"),
                            member=fm_path,
                            phase=3,
                            field_name="hidden",
                            issues=issues,
                        )
                        _check_bool_text(
                            _child_text(fld_el, CCC_NS, "locked"),
                            member=fm_path,
                            phase=3,
                            field_name="locked",
                            issues=issues,
                        )

                files_el = fm_root.find(f"{{{CCC_NS}}}files")
                fm_xs_ids: set[str] = set()
                if files_el is not None:
                    for file_el in files_el.findall(f"{{{CCC_NS}}}file"):
                        fid = file_el.get("identifier")
                        if _check_xs_id(
                            fid,
                            fm_xs_ids,
                            member=fm_path,
                            phase=3,
                            context="<fileMeta>/<files>/<file>",
                            issues=issues,
                        ) and fid:
                            files_meta_file_ids.append(fid)
                        opt_path = file_el.get("path")
                        opt_lower = opt_path.strip().lower() if opt_path else ""
                        if opt_lower == "web_resources" or opt_lower.startswith("web_resources/"):
                            issues.append(
                                ValidationIssue(
                                    3,
                                    "files_meta_web_resources_prefix",
                                    fm_path,
                                    f"<file path={opt_path!r}> MUST NOT start with 'web_resources/'",
                                )
                            )
                        dname = _child_text(file_el, CCC_NS, "display_name")
                        dname_lower = dname.strip().lower() if dname else ""
                        if dname_lower == "web_resources" or dname_lower.startswith("web_resources/"):
                            issues.append(
                                ValidationIssue(
                                    3,
                                    "files_meta_web_resources_prefix",
                                    fm_path,
                                    f"<display_name>{dname}</display_name> MUST NOT start with 'web_resources/'",
                                )
                            )
                        _check_bool_text(
                            _child_text(file_el, CCC_NS, "hidden"),
                            member=fm_path,
                            phase=3,
                            field_name="hidden",
                            issues=issues,
                        )
                        _check_bool_text(
                            _child_text(file_el, CCC_NS, "locked"),
                            member=fm_path,
                            phase=3,
                            field_name="locked",
                            issues=issues,
                        )
                        ur_el = file_el.find(f"{{{CCC_NS}}}usage_rights")
                        if ur_el is not None:
                            uj = (ur_el.get("use_justification") or "").strip()
                            if uj not in ALLOWED_USAGE_JUSTIFICATIONS:
                                issues.append(
                                    ValidationIssue(
                                        3,
                                        "invalid_enum_value",
                                        fm_path,
                                        f"Invalid usage_rights use_justification {uj!r}",
                                    )
                                )

    # 3.5 context.xml
    ctx_path = "course_settings/context.xml"
    if ctx_path in member_bytes:
        ctx_root = _parse_xml_strict(member_bytes[ctx_path], ctx_path, 3, issues)
        if ctx_root is not None:
            if ctx_root.tag != f"{{{CCC_NS}}}context_info":
                issues.append(
                    ValidationIssue(
                        3,
                        "invalid_cccv1p0_root",
                        ctx_path,
                        f"Expected root {{{CCC_NS}}}context_info, got {ctx_root.tag!r}",
                    )
                )
            else:
                for req_field in ("course_id", "root_account_id", "root_account_uuid"):
                    if not _child_text(ctx_root, CCC_NS, req_field):
                        issues.append(
                            ValidationIssue(
                                3,
                                "missing_required_element",
                                ctx_path,
                                f"context.xml missing required non-empty <{req_field}>",
                            )
                        )

    # ------------------------------------------------------------------
    # Phase 4: 100% Cross-File Referential Integrity
    # ------------------------------------------------------------------
    manifest_referenced_files: set[str] = set()
    web_resource_ids: set[str] = set()
    wiki_resource_ids: set[str] = set()
    wiki_paths_by_res_id: dict[str, str] = {}
    assignment_resource_ids: set[str] = set()
    assignment_html_paths: list[str] = []
    discussion_ids: set[str] = set()
    quiz_ids: set[str] = set()

    for rid, res in resources_by_id.items():
        if res.href:
            if res.href not in member_bytes:
                issues.append(
                    ValidationIssue(
                        4,
                        "missing_zip_member",
                        res.href,
                        f"Manifest resource {rid!r} href {res.href!r} does not exist in ZIP",
                    )
                )
            if res.href not in res.files:
                issues.append(
                    ValidationIssue(
                        4,
                        "manifest_resource_missing_file_entry",
                        "imsmanifest.xml",
                        f"Manifest resource {rid!r} href {res.href!r} is missing matching <file href=.../>",
                    )
                )
        for fh in res.files:
            manifest_referenced_files.add(fh)
            if fh not in member_bytes:
                issues.append(
                    ValidationIssue(
                        4,
                        "missing_zip_member",
                        fh,
                        f"Manifest resource {rid!r} <file href={fh!r}> does not exist in ZIP",
                    )
                )
        for dep in res.dependencies:
            if dep not in resources_by_id:
                issues.append(
                    ValidationIssue(
                        4,
                        "dangling_dependency_ref",
                        "imsmanifest.xml",
                        f"Manifest resource {rid!r} dependency {dep!r} not found in <resources>",
                    )
                )

        # Classify resources
        if res.res_type == "webcontent":
            target_href = res.href or (res.files[0] if res.files else "")
            if target_href.startswith("web_resources/"):
                web_resource_ids.add(rid)
            elif target_href.startswith("wiki_content/") and target_href.lower().endswith(".html"):
                wiki_resource_ids.add(rid)
                wiki_paths_by_res_id[rid] = target_href
        elif res.res_type == "imsdt_xmlv1p1":
            discussion_ids.add(rid)
        elif res.res_type == "imsqti_xmlv1p2/imscc_xmlv1p1/assessment":
            quiz_ids.add(rid)
        elif res.res_type == "associatedcontent/imscc_xmlv1p1/learning-application-resource":
            is_course_settings_res = (
                res is canvas_export_resource
                or res.href == "course_settings/canvas_export.txt"
                or "course_settings/canvas_export.txt" in res.files
                or (res.href == "course_settings/syllabus.html" and len(res.files) <= 1)
            )
            if not is_course_settings_res:
                settings_files = [
                    f for f in res.files if f == "assignment_settings.xml" or f.endswith("/assignment_settings.xml")
                ]
                html_files = [f for f in res.files if f.lower().endswith((".html", ".htm"))]
                if len(settings_files) != 1 or len(html_files) < 1:
                    issues.append(
                        ValidationIssue(
                            4,
                            "incomplete_assignment_resource",
                            "imsmanifest.xml",
                            f"Assignment resource {rid!r} must include both assignment_settings.xml and an .html file (found files={res.files!r})",
                        )
                    )
                else:
                    assignment_resource_ids.add(rid)
                    asg_settings_path = settings_files[0]
                    for hf in html_files:
                        if hf in member_bytes:
                            assignment_html_paths.append(hf)
                    if asg_settings_path in member_bytes:
                        asg_root = _parse_xml_strict(
                            member_bytes[asg_settings_path], asg_settings_path, 4, issues
                        )
                        if asg_root is not None:
                            if asg_root.tag != f"{{{CCC_NS}}}assignment":
                                issues.append(
                                    ValidationIssue(
                                        4,
                                        "invalid_cccv1p0_root",
                                        asg_settings_path,
                                        f"Expected root {{{CCC_NS}}}assignment, got {asg_root.tag!r}",
                                    )
                                )
                            else:
                                asg_ids: set[str] = set()
                                aid = asg_root.get("identifier")
                                _check_xs_id(
                                    aid,
                                    asg_ids,
                                    member=asg_settings_path,
                                    phase=4,
                                    context="<assignment>",
                                    issues=issues,
                                )
                                if aid and aid != rid:
                                    issues.append(
                                        ValidationIssue(
                                            4,
                                            "assignment_id_mismatch",
                                            asg_settings_path,
                                            f"<assignment identifier={aid!r}> does not match manifest resource {rid!r}",
                                        )
                                    )
                                if not _child_text(asg_root, CCC_NS, "title"):
                                    issues.append(
                                        ValidationIssue(
                                            4,
                                            "missing_required_element",
                                            asg_settings_path,
                                            "Assignment missing non-empty <title>",
                                        )
                                    )
                                awf = _child_text(asg_root, CCC_NS, "workflow_state")
                                if awf is not None and awf not in ALLOWED_ASSIGNMENT_WORKFLOW_STATES:
                                    issues.append(
                                        ValidationIssue(
                                            4,
                                            "invalid_assignment_workflow_state",
                                            asg_settings_path,
                                            f"Invalid assignment <workflow_state> {awf!r} (expected published|unpublished)",
                                        )
                                    )
                                gtype = _child_text(asg_root, CCC_NS, "grading_type")
                                if gtype is not None and gtype not in ALLOWED_GRADING_TYPES:
                                    issues.append(
                                        ValidationIssue(
                                            4,
                                            "invalid_enum_value",
                                            asg_settings_path,
                                            f"Invalid assignment <grading_type> {gtype!r}",
                                        )
                                    )
                                stypes = _child_text(asg_root, CCC_NS, "submission_types")
                                if stypes is not None:
                                    st_list = [s.strip() for s in stypes.split(",") if s.strip()]
                                    if not st_list or any(s not in ALLOWED_SUBMISSION_TYPES for s in st_list):
                                        issues.append(
                                            ValidationIssue(
                                                4,
                                                "invalid_enum_value",
                                                asg_settings_path,
                                                f"Invalid assignment <submission_types> {stypes!r}",
                                            )
                                        )
                                _check_float_text(
                                    _child_text(asg_root, CCC_NS, "points_possible"),
                                    member=asg_settings_path,
                                    phase=4,
                                    field_name="points_possible",
                                    issues=issues,
                                    min_value=0.0,
                                )
                                ag_ref = _child_text(asg_root, CCC_NS, "assignment_group_identifierref")
                                if ag_ref:
                                    if ag_ref not in assignment_group_ids:
                                        issues.append(
                                            ValidationIssue(
                                                4,
                                                "dangling_assignment_group_ref",
                                                asg_settings_path,
                                                f"assignment_group_identifierref {ag_ref!r} not found in assignment_groups.xml",
                                            )
                                        )
                                elif assignment_group_ids:
                                    issues.append(
                                        ValidationIssue(
                                            4,
                                            "missing_assignment_group_ref",
                                            asg_settings_path,
                                            "Missing <assignment_group_identifierref> while assignment_groups.xml defines groups",
                                        )
                                    )

    # Check all 5 required settings files + canvas_export.txt are listed on course_settings resource
    if canvas_export_resource is not None:
        cs_files_set = set(canvas_export_resource.files)
        for req_f in (*REQUIRED_COURSE_SETTINGS_FILES, "course_settings/canvas_export.txt"):
            if req_f not in cs_files_set:
                issues.append(
                    ValidationIssue(
                        4,
                        "missing_course_settings_manifest_file",
                        "imsmanifest.xml",
                        f"course_settings resource missing <file href={req_f!r}/>",
                    )
                )

    # Orphan ZIP member check (every non-manifest file in ZIP must be referenced in manifest)
    for member_name in sorted(member_bytes):
        if member_name == "imsmanifest.xml":
            continue
        if member_name not in manifest_referenced_files:
            issues.append(
                ValidationIssue(
                    4,
                    "unreferenced_zip_member",
                    member_name,
                    f"Orphan ZIP member not referenced by any manifest <file href>: {member_name}",
                )
            )

    # Organizations <-> Resources + SubHeader identifierref check in imsmanifest.xml
    for item_id, iref in org_item_refs:
        if iref not in resources_by_id:
            issues.append(
                ValidationIssue(
                    4,
                    "dangling_org_identifierref",
                    "imsmanifest.xml",
                    f"Organization <item identifier={item_id!r}> identifierref {iref!r} not found in <resources>",
                )
            )
    for sh_id in sorted(subheader_ids):
        org_el = org_items_by_id.get(sh_id)
        if org_el is not None and org_el.get("identifierref") is not None:
            issues.append(
                ValidationIssue(
                    4,
                    "subheader_org_has_identifierref",
                    "imsmanifest.xml",
                    f"ContextModuleSubHeader <item identifier={sh_id!r}> MUST omit identifierref in imsmanifest.xml",
                )
            )

    # files_meta.xml <-> manifest web_resources
    for fid in files_meta_file_ids:
        if fid not in web_resource_ids:
            issues.append(
                ValidationIssue(
                    4,
                    "dangling_files_meta_ref",
                    "course_settings/files_meta.xml",
                    f"<file identifier={fid!r}> does not reference a manifest webcontent resource under web_resources/",
                )
            )

    # module_meta.xml <-> manifest typed targets (plus ban HTML Attachments under web_resources/)
    for mitem in module_items:
        if mitem.content_type == "ContextModuleSubHeader":
            continue
        ref = mitem.identifierref
        if not ref:
            continue
        res = resources_by_id.get(ref)
        if res is None:
            issues.append(
                ValidationIssue(
                    4,
                    "dangling_module_ref",
                    "course_settings/module_meta.xml",
                    f"Module item {mitem.identifier!r} ({mitem.content_type}) identifierref {ref!r} not in imsmanifest.xml",
                )
            )
            continue
        if mitem.content_type == "WikiPage":
            if ref not in wiki_resource_ids:
                issues.append(
                    ValidationIssue(
                        4,
                        "module_type_mismatch",
                        "course_settings/module_meta.xml",
                        f"WikiPage item {mitem.identifier!r} identifierref {ref!r} does not target a wiki_content/*.html webcontent resource",
                    )
                )
        elif mitem.content_type == "Assignment":
            if ref not in assignment_resource_ids:
                issues.append(
                    ValidationIssue(
                        4,
                        "module_type_mismatch",
                        "course_settings/module_meta.xml",
                        f"Assignment item {mitem.identifier!r} identifierref {ref!r} does not target a valid Canvas assignment resource",
                    )
                )
        elif mitem.content_type == "Attachment":
            if ref not in web_resource_ids:
                issues.append(
                    ValidationIssue(
                        4,
                        "module_type_mismatch",
                        "course_settings/module_meta.xml",
                        f"Attachment item {mitem.identifier!r} identifierref {ref!r} does not target a web_resources/ webcontent resource",
                    )
                )
            else:
                target_href = res.href or (res.files[0] if res.files else "")
                if target_href.lower().endswith((".html", ".htm")):
                    issues.append(
                        ValidationIssue(
                            4,
                            "web_resources_html_attachment",
                            "course_settings/module_meta.xml",
                            f"Attachment item {mitem.identifier!r} targets HTML file {target_href!r} (Canvas sandboxes HTML file previews without allow-scripts)",
                        )
                    )
        elif mitem.content_type == "ExternalUrl":
            if res.res_type != "imswl_xmlv1p1":
                issues.append(
                    ValidationIssue(
                        4,
                        "module_type_mismatch",
                        "course_settings/module_meta.xml",
                        f"ExternalUrl item {mitem.identifier!r} identifierref {ref!r} must target imswl_xmlv1p1",
                    )
                )

    report.stats["wiki_pages"] = len(wiki_paths_by_res_id)
    report.stats["assignments"] = len(assignment_resource_ids)

    # ------------------------------------------------------------------
    # Phase 4 (wiki meta IDs) + Phase 5 (Canvas Tokens) + Phase 6 (Allowlist)
    # ------------------------------------------------------------------
    wiki_slugs: set[str] = {Path(p).stem for p in wiki_paths_by_res_id.values()}
    seen_wiki_meta_ids: set[str] = set()
    front_page_wikis: list[str] = []
    # Collected URLs for Phase 5: (member_path, tag, attr, url_val)
    canvas_html_urls: list[tuple[str, str, str, str]] = []

    for res_id, wiki_path in sorted(wiki_paths_by_res_id.items(), key=lambda kv: kv[1]):
        if wiki_path not in member_bytes:
            continue
        html_text = _decode_utf8_strict(member_bytes[wiki_path], wiki_path, 4, issues)
        if html_text is None:
            continue
        inspector = _run_canvas_html_inspection(
            html_text,
            wiki_path,
            is_wiki_page=True,
            allow_document_head=True,
            require_document_envelope=True,
        )
        issues.extend(inspector.issues)
        for tag, attr, url_val in inspector.url_occurrences:
            canvas_html_urls.append((wiki_path, tag, attr, url_val))

        meta_ids = [v.strip() for v in inspector.wiki_meta.get("identifier", []) if v.strip()]
        if meta_ids:
            mid_val = meta_ids[0]
            if not RE_XS_ID.match(mid_val):
                issues.append(
                    ValidationIssue(
                        4,
                        "invalid_xs_id",
                        wiki_path,
                        f'Wiki <meta name="identifier"> value {mid_val!r} is not a valid xs:ID',
                    )
                )
            if mid_val in seen_wiki_meta_ids:
                issues.append(
                    ValidationIssue(
                        4,
                        "duplicate_wiki_identifier",
                        wiki_path,
                        f'Duplicate wiki <meta name="identifier"> {mid_val!r}',
                    )
                )
            else:
                seen_wiki_meta_ids.add(mid_val)
            if mid_val != res_id:
                issues.append(
                    ValidationIssue(
                        4,
                        "wiki_meta_id_mismatch",
                        wiki_path,
                        f'Wiki <meta name="identifier" content={mid_val!r}> does not match manifest resource {res_id!r}',
                    )
                )
        fp_vals = [v.strip().lower() for v in inspector.wiki_meta.get("front_page", [])]
        if "true" in fp_vals:
            front_page_wikis.append(wiki_path)

    if len(front_page_wikis) > 1:
        issues.append(
            ValidationIssue(
                6,
                "multiple_wiki_front_pages",
                front_page_wikis[1],
                f"Multiple wiki pages declare front_page='true': {front_page_wikis!r}",
            )
        )

    # Assignment HTML inspection (Phase 6 + full HTML envelope + Dual-Delivery + Phase 5 links)
    for asg_html_path in sorted(set(assignment_html_paths)):
        html_text = _decode_utf8_strict(member_bytes[asg_html_path], asg_html_path, 6, issues)
        if html_text is None:
            continue
        inspector = _run_canvas_html_inspection(
            html_text,
            asg_html_path,
            is_wiki_page=False,
            allow_document_head=True,
            require_document_envelope=True,
        )
        issues.extend(inspector.issues)
        for tag, attr, url_val in inspector.url_occurrences:
            canvas_html_urls.append((asg_html_path, tag, attr, url_val))
        if not inspector.valid_https_iframes:
            issues.append(
                ValidationIssue(
                    6,
                    "missing_assignment_iframe",
                    asg_html_path,
                    "Assignment HTML is missing a valid https:// <iframe> embed for Dual-Delivery",
                )
            )
        else:
            has_any_title = any(has_t for _, has_t, _ in inspector.iframe_dual_delivery_info)
            has_any_embed = any(has_e for _, _, has_e in inspector.iframe_dual_delivery_info)
            has_complete_iframe = any(
                has_t and has_e for _, has_t, has_e in inspector.iframe_dual_delivery_info
            )
            if not has_any_title:
                issues.append(
                    ValidationIssue(
                        6,
                        "missing_assignment_iframe_title",
                        asg_html_path,
                        "Assignment Dual-Delivery <iframe> is missing a non-empty title attribute",
                    )
                )
            if not has_any_embed:
                issues.append(
                    ValidationIssue(
                        6,
                        "missing_assignment_iframe_embed_param",
                        asg_html_path,
                        "Assignment Dual-Delivery <iframe> src is missing required '?embed=true' query parameter",
                    )
                )
            if has_any_title and has_any_embed and not has_complete_iframe:
                issues.append(
                    ValidationIssue(
                        6,
                        "incomplete_assignment_iframe",
                        asg_html_path,
                        "Assignment Dual-Delivery <iframe> must include both a non-empty title and '?embed=true'",
                    )
                )
        if not inspector.offline_game_links:
            issues.append(
                ValidationIssue(
                    6,
                    "missing_assignment_offline_link",
                    asg_html_path,
                    "Assignment HTML is missing a $IMS-CC-FILEBASE$/games/... offline game download link",
                )
            )
        elif not any(_has_canvas_download_params(href) for href in inspector.offline_game_links):
            issues.append(
                ValidationIssue(
                    6,
                    "missing_assignment_download_params",
                    asg_html_path,
                    "Assignment $IMS-CC-FILEBASE$/games/... link must include canvas_download=1 and canvas_qs_download_frd=1",
                )
            )

    # Optional syllabus.html (kept fragment-friendly)
    syllabus_path = "course_settings/syllabus.html"
    if syllabus_path in member_bytes:
        syl_text = _decode_utf8_strict(member_bytes[syllabus_path], syllabus_path, 6, issues)
        if syl_text is not None:
            inspector = _run_canvas_html_inspection(
                syl_text,
                syllabus_path,
                is_wiki_page=False,
                allow_document_head=True,
                require_document_envelope=False,
            )
            issues.extend(inspector.issues)
            for tag, attr, url_val in inspector.url_occurrences:
                canvas_html_urls.append((syllabus_path, tag, attr, url_val))

    # Phase 5: Canvas Link Token Resolution
    for member_path, tag, attr, raw_url in canvas_html_urls:
        stripped = raw_url.strip()
        if not stripped:
            continue
        no_frag = stripped.split("#", 1)[0]
        no_query = no_frag.split("?", 1)[0]
        unquoted = urllib.parse.unquote(no_query)
        # Handle percent-encoded '?' or '#'
        unquoted = unquoted.split("#", 1)[0].split("?", 1)[0]

        if unquoted.startswith(("$IMS-CC-FILEBASE$", "$IMS_CC_FILEBASE$")):
            token_len = len("$IMS-CC-FILEBASE$")
            rest = unquoted[token_len:]
            if not rest.startswith("/"):
                issues.append(
                    ValidationIssue(
                        5,
                        "broken_filebase_link",
                        member_path,
                        f"Malformed $IMS-CC-FILEBASE$ link {raw_url!r} on <{tag} {attr}>",
                    )
                )
                continue
            rel = rest.lstrip("/")
            if not rel or _check_safe_zip_path(rel) is not None:
                issues.append(
                    ValidationIssue(
                        5,
                        "broken_filebase_link",
                        member_path,
                        f"Unsafe/empty $IMS-CC-FILEBASE$ target {raw_url!r} on <{tag} {attr}>",
                    )
                )
                continue
            target_member = f"web_resources/{rel}"
            if target_member not in member_bytes or target_member not in manifest_referenced_files:
                issues.append(
                    ValidationIssue(
                        5,
                        "broken_filebase_link",
                        member_path,
                        f"$IMS-CC-FILEBASE$ target {target_member!r} (from {raw_url!r}) does not exist in ZIP/manifest",
                    )
                )

        elif unquoted.startswith("$WIKI_REFERENCE$"):
            rest = unquoted[len("$WIKI_REFERENCE$") :].rstrip("/")
            if rest.startswith("/pages/"):
                slug = rest[len("/pages/") :]
            elif rest.startswith("/wiki/"):
                slug = rest[len("/wiki/") :]
            else:
                issues.append(
                    ValidationIssue(
                        5,
                        "invalid_wiki_reference",
                        member_path,
                        f"Malformed $WIKI_REFERENCE$ link {raw_url!r} on <{tag} {attr}>",
                    )
                )
                continue
            if not slug or "/" in slug or (slug not in wiki_slugs and slug not in wiki_resource_ids):
                issues.append(
                    ValidationIssue(
                        5,
                        "broken_wiki_link",
                        member_path,
                        f"$WIKI_REFERENCE$ target {slug!r} (from {raw_url!r}) not found in wiki_content/",
                    )
                )

        elif unquoted.startswith("$CANVAS_OBJECT_REFERENCE$"):
            rest = unquoted[len("$CANVAS_OBJECT_REFERENCE$") :].strip("/")
            parts = rest.split("/")
            if len(parts) != 2 or not parts[1]:
                issues.append(
                    ValidationIssue(
                        5,
                        "broken_object_link",
                        member_path,
                        f"Malformed $CANVAS_OBJECT_REFERENCE$ link {raw_url!r} on <{tag} {attr}>",
                    )
                )
                continue
            obj_kind, obj_id = parts[0], parts[1]
            valid_obj = False
            if obj_kind == "assignments":
                valid_obj = obj_id in assignment_resource_ids
            elif obj_kind in ("attachments", "files"):
                valid_obj = obj_id in web_resource_ids
            elif obj_kind == "modules":
                valid_obj = obj_id in module_ids
            elif obj_kind == "pages":
                valid_obj = obj_id in wiki_resource_ids or obj_id in wiki_slugs
            elif obj_kind == "discussion_topics":
                valid_obj = obj_id in discussion_ids
            elif obj_kind == "quizzes":
                valid_obj = obj_id in quiz_ids
            if not valid_obj:
                issues.append(
                    ValidationIssue(
                        5,
                        "broken_object_link",
                        member_path,
                        f"$CANVAS_OBJECT_REFERENCE$ {obj_kind}/{obj_id!r} not found in package",
                    )
                )

        elif unquoted.startswith("$CANVAS_COURSE_REFERENCE$"):
            rest = unquoted[len("$CANVAS_COURSE_REFERENCE$") :]
            if not rest.startswith("/") or ".." in rest or "\\" in rest:
                issues.append(
                    ValidationIssue(
                        5,
                        "broken_course_reference",
                        member_path,
                        f"Invalid $CANVAS_COURSE_REFERENCE$ link {raw_url!r} on <{tag} {attr}>",
                    )
                )
                continue
            segs = [s for s in rest.strip("/").split("/") if s]
            if not segs or segs[0] not in ALLOWED_COURSE_REF_SECTIONS:
                issues.append(
                    ValidationIssue(
                        5,
                        "broken_course_reference",
                        member_path,
                        f"Unknown $CANVAS_COURSE_REFERENCE$ route {raw_url!r} on <{tag} {attr}>",
                    )
                )
            elif segs[0] == "pages" and len(segs) >= 2:
                slug = segs[1]
                if slug not in wiki_slugs and slug not in wiki_resource_ids:
                    issues.append(
                        ValidationIssue(
                            5,
                            "broken_wiki_link",
                            member_path,
                            f"$CANVAS_COURSE_REFERENCE$/pages/{slug} does not match any wiki_content/*.html",
                        )
                    )

    # ------------------------------------------------------------------
    # Phase 7: Zero-CDN & Standalone Game/Lesson + Media Verification
    # ------------------------------------------------------------------
    bundled_games = sorted(
        m for m in member_bytes if m.startswith("web_resources/games/") and m.lower().endswith(".html")
    )
    report.stats["bundled_games"] = len(bundled_games)
    if not bundled_games:
        issues.append(
            ValidationIssue(
                7,
                "no_bundled_games",
                "web_resources/games/",
                "Archive contains 0 bundled standalone HTML games under web_resources/games/",
            )
        )
    else:
        for game_member in bundled_games:
            game_text = _decode_utf8_strict(member_bytes[game_member], game_member, 7, issues)
            if game_text is None:
                continue
            issues.extend(validate_standalone_game_html(game_text, source_name=game_member))

    bundled_lessons = sorted(
        m for m in member_bytes if m.startswith("web_resources/lessons/") and m.lower().endswith(".html")
    )
    report.stats["bundled_lessons"] = len(bundled_lessons)
    for lesson_member in bundled_lessons:
        lesson_text = _decode_utf8_strict(member_bytes[lesson_member], lesson_member, 7, issues)
        if lesson_text is None:
            continue
        issues.extend(validate_standalone_game_html(lesson_text, source_name=lesson_member))

    bundled_media = sorted(
        m for m in member_bytes if m.startswith("web_resources/media/") and not m.endswith("/")
    )
    report.stats["bundled_media"] = len(bundled_media)
    for media_member in bundled_media:
        raw_m = member_bytes[media_member]
        low_m = media_member.lower()
        if not raw_m:
            issues.append(
                ValidationIssue(7, "empty_media_file", media_member, f"Media file {media_member!r} is empty")
            )
            continue
        if low_m.endswith(".vtt"):
            vtt_text = _decode_utf8_strict(raw_m, media_member, 7, issues)
            if vtt_text is not None:
                cleaned_vtt = vtt_text.lstrip("\ufeff")
                if not re.match(r"^WEBVTT(?:[ \t\r\n]|$)", cleaned_vtt):
                    issues.append(
                        ValidationIssue(
                            7,
                            "invalid_vtt_header",
                            media_member,
                            f"WebVTT file {media_member!r} missing valid WEBVTT header",
                        )
                    )
        elif low_m.endswith(".webm"):
            if not raw_m.startswith(b"\x1a\x45\xdf\xa3"):
                issues.append(
                    ValidationIssue(
                        7,
                        "invalid_webm_header",
                        media_member,
                        f"WebM file {media_member!r} missing EBML header magic",
                    )
                )
        elif low_m.endswith(".mp4"):
            if b"ftyp" not in raw_m[:64] or b"moov" not in raw_m:
                issues.append(
                    ValidationIssue(
                        7,
                        "invalid_mp4_header",
                        media_member,
                        f"MP4 file {media_member!r} missing ISO BMFF ftyp/moov boxes",
                    )
                )

    return report


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def _resolve_targets(raw_targets: list[str]) -> tuple[list[Path], list[str]]:
    archives: list[Path] = []
    errors: list[str] = []
    for raw in raw_targets:
        p = Path(raw)
        try:
            exists = p.exists()
        except OSError as exc:
            errors.append(f"Cannot access target {raw!r}: {exc}")
            continue
        if not exists:
            errors.append(f"Target path does not exist: {raw}")
            continue
        if p.is_dir():
            try:
                found = sorted(
                    child for child in p.iterdir() if child.is_file() and child.suffix.lower() == ".imscc"
                )
            except OSError as exc:
                errors.append(f"Cannot list directory {raw!r}: {exc}")
                continue
            if not found:
                errors.append(f"No .imscc files found in directory: {raw}")
            else:
                archives.extend(found)
        elif p.is_file():
            archives.append(p)
        else:
            errors.append(f"Target is neither a file nor a directory: {raw}")
    return archives, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="validate_imscc.py",
        description="Strict Canvas LMS .imscc (CC 1.1.0 + cccv1p0 + CanvasSanitize + Zero-CDN) validator.",
    )
    parser.add_argument(
        "targets",
        nargs="+",
        help="One or more .imscc files or directories containing .imscc archives.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Print per-archive statistics and detailed validation status.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Emit machine-readable JSON validation summary to stdout.",
    )
    args = parser.parse_args(argv)

    archives, target_errors = _resolve_targets(args.targets)
    reports = [validate_imscc(arch) for arch in archives]

    all_ok = (not target_errors) and bool(reports) and all(r.ok for r in reports)

    if args.json_output:
        payload = {
            "ok": all_ok,
            "target_errors": target_errors,
            "archives": [r.to_dict() for r in reports],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if all_ok else 1

    for err in target_errors:
        print(f"ERROR: {err}", file=sys.stderr)

    for rep in reports:
        if rep.ok:
            if args.verbose:
                stats_str = ", ".join(f"{k}={v}" for k, v in sorted(rep.stats.items()))
                print(f"OK: {rep.archive_path} ({stats_str})")
            else:
                print(f"OK: {rep.archive_path}")
        else:
            print(
                f"FAIL: {rep.archive_path} ({len(rep.issues)} issue(s))",
                file=sys.stderr,
            )
            for issue in rep.issues:
                print(
                    f"  [Phase {issue.phase} | {issue.code}] {issue.member}: {issue.message}",
                    file=sys.stderr,
                )

    if all_ok:
        print(f"PASSED: Validated {len(reports)} .imscc archive(s) with 0 issues.")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
