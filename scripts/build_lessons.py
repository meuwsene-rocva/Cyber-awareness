#!/usr/bin/env python3
"""
ROC van Amsterdam (Alle mbo-colleges) — Complete 5-Phase Standalone Lesson Builder.
Compiles src/shared/* + src/lessons/* + scoped narration-manifest.json into 20
100% self-contained zero-CDN standalone HTML lessons under:
  lessons/n{1..4}-w{1..5}-les.html
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import re
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import build_games  # noqa: E402
from scripts.generate_elevenlabs_audio import load_lesson_data_js  # noqa: E402

LEVEL_NAMES: dict[int, tuple[str, str, str]] = {
    1: ("Niveau 1 · Entree", "NLQF 1", "1F"),
    2: ("Niveau 2 · Basisberoeps", "NLQF 2", "2F"),
    3: ("Niveau 3 · Vakopleiding", "NLQF 3", "2F-BPV"),
    4: ("Niveau 4 · Middenkader", "NLQF 4", "3F"),
}

LEGACY_CAMPUS_RE = re.compile(r"west[\s_-]*" + r"poort", re.IGNORECASE)

REQUIRED_LESSON_ATTRS: tuple[str, ...] = (
    "data-lesson-root",
    "data-lesson-level",
    "data-lesson-week",
    "data-hide-in-embed",
)


def _scope_narration_manifest(full_manifest: dict[str, Any], level: int, week: int) -> dict[str, Any]:
    prefix = f"n{level}-w{week}-"
    clips_all = full_manifest.get("clips") or {}
    scoped_clips = {cid: cdata for cid, cdata in clips_all.items() if cid.startswith(prefix)}
    return {
        "schemaVersion": full_manifest.get("schemaVersion", "1.0.0"),
        "provider": full_manifest.get("provider", "elevenlabs"),
        "defaultModelId": full_manifest.get("defaultModelId", "eleven_multilingual_v2"),
        "defaultOutputFormat": full_manifest.get("defaultOutputFormat", "mp3_44100_128"),
        "voiceId": full_manifest.get("voiceId"),
        "voiceName": full_manifest.get("voiceName"),
        "clips": scoped_clips,
    }


def _render_lesson_html(
    level: int,
    week: int,
    week_data: dict[str, Any],
    level_data: dict[str, Any],
    scoped_manifest: dict[str, Any],
    shared_css: dict[str, str],
    lesson_css: str,
    shared_js: dict[str, str],
    lesson_js: dict[str, str],
    model3d_js: str,
) -> str:
    esc = html.escape
    slug = str(week_data.get("slug") or build_games.CANONICAL_SLUGS[week])
    week_title = str(week_data.get("title") or f"Week {week}")
    short_title = str(week_data.get("shortTitle") or f"Week {week}")
    theme_rule = str(week_data.get("themeRule") or "Eerst checken, dan klikken.")
    level_label, nlqf, taal = LEVEL_NAMES[level]
    total_min = int(level_data.get("totalMinutes") or 50)

    week_meta_slim = {
        "week": week,
        "slug": slug,
        "title": week_title,
        "shortTitle": short_title,
        "themeRule": theme_rule,
        "model3dId": week_data.get("model3dId") or f"w{week}",
        "model3dTitle": week_data.get("model3dTitle") or short_title,
        "videoTitle": week_data.get("videoTitle") or short_title,
        "videoScenes": week_data.get("videoScenes") or [],
    }

    lesson_config: dict[str, Any] = {
        "level": level,
        "week": week,
        "slug": slug,
        "gamePath": f"../games/n{level}-w{week}-{slug}.html",
        "portalPath": "../index.html",
        "docentPath": "../docent.html",
        "mediaPaths": {
            "mp4": f"../media/w{week}-uitleg.mp4",
            "webm": f"../media/w{week}-uitleg.webm",
            "vtt": f"../media/w{week}-uitleg.vtt",
        },
        "weekMeta": week_meta_slim,
        "levelData": level_data,
        "narrationManifest": scoped_manifest,
    }

    config_json = build_games.safe_json_for_script(lesson_config)

    # Sanitize inline CSS & JS
    css_tokens = shared_css["tokens.css"].rstrip()
    css_base = shared_css["base.css"].rstrip()
    css_shell = lesson_css.rstrip()

    js_curriculum = build_games._sanitize_inline_js(shared_js["curriculum-data.js"]).rstrip()
    js_svg = build_games._sanitize_inline_js(shared_js["svg-scenes.js"]).rstrip()
    js_core = build_games._sanitize_inline_js(shared_js["core.js"]).rstrip()
    js_narration = build_games._sanitize_inline_js(lesson_js["narration.js"]).rstrip()
    js_engine3d = build_games._sanitize_inline_js(lesson_js["engine3d.js"]).rstrip()
    js_model3d = build_games._sanitize_inline_js(model3d_js).rstrip()
    js_video = build_games._sanitize_inline_js(lesson_js["video-studio.js"]).rstrip()
    js_shell = build_games._sanitize_inline_js(lesson_js["lesson-shell.js"]).rstrip()

    page_title = f"Complete Les Week {week} ({level_label}): {short_title} — ROC van Amsterdam"
    meta_desc = (
        f"Complete 5-fasen MBO-les Cyber Awareness Week {week} ({level_label}) van het ROC van Amsterdam "
        f"(alle mbo-colleges) met interactief 3D-instructiemodel, uitlegvideo, echte praktijkcasus en praktijkgame."
    )

    h1_text = f"Week {week}: {short_title} — Complete Les ({level_label})"

    return (
        "<!DOCTYPE html>\n"
        '<html lang="nl">\n'
        "<head>\n"
        '  <meta charset="UTF-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f"  <title>{esc(page_title)}</title>\n"
        f'  <meta name="description" content="{esc(meta_desc)}">\n'
        '  <style id="rocva-tokens">\n'
        f"{css_tokens}\n"
        "  </style>\n"
        '  <style id="rocva-base">\n'
        f"{css_base}\n"
        "  </style>\n"
        '  <style id="rocva-lesson-shell-css">\n'
        f"{css_shell}\n"
        "  </style>\n"
        "</head>\n"
        f'<body data-lesson-page="true" data-mbo-level="{level}" data-lesson-week-body="{week}">\n'
        '  <a class="skip-link" href="#lesson-main">Direct naar de lesinhoud</a>\n'
        "\n"
        '  <header class="lesson-header no-print" data-hide-in-embed>\n'
        '    <div class="lesson-header__inner">\n'
        '      <div class="lesson-header__brand">\n'
        '        <span class="lesson-header__crest" aria-hidden="true">\n'
        f"          {build_games.ROCVA_HEADER_CREST_SVG}\n"
        "        </span>\n"
        '        <div class="lesson-header__brand-text">\n'
        '          <span class="lesson-header__org">ROC van Amsterdam</span>\n'
        f'          <span class="lesson-header__sub">Cyber Awareness MBO · Alle mbo-colleges · {esc(level_label)}</span>\n'
        "        </div>\n"
        "      </div>\n"
        '      <nav class="lesson-header__nav" aria-label="Lesnavigatie">\n'
        '        <a class="lesson-header__link" href="../index.html">Studentenportaal</a>\n'
        '        <a class="lesson-header__link" href="../docent.html">Docentenhub</a>\n'
        "      </nav>\n"
        "    </div>\n"
        "  </header>\n"
        "\n"
        '  <main id="lesson-main" class="lesson-shell">\n'
        '    <section class="lesson-hero no-print" aria-labelledby="lesson-h1">\n'
        '      <div class="lesson-hero__copy">\n'
        f'        <span class="lesson-hero__eyebrow">ROC van Amsterdam · Complete 5-Fasen Les · Week {week} van 5</span>\n'
        f'        <h1 id="lesson-h1">{esc(h1_text)}</h1>\n'
        f'        <p class="lesson-hero__rule">Basisregel: {esc(theme_rule)}</p>\n'
        '        <div class="lesson-hero__chips">\n'
        f'          <span class="lesson-chip lesson-chip--red">{esc(nlqf)} · {esc(taal)}</span>\n'
        f'          <span class="lesson-chip">~{total_min} min (5 fasen)</span>\n'
        '          <span class="lesson-chip lesson-chip--info">3D-Model + Uitlegvideo + Casus</span>\n'
        '          <span class="lesson-chip lesson-chip--success">100% Zero-CDN &amp; Offline</span>\n'
        "        </div>\n"
        "      </div>\n"
        '      <aside class="lesson-hero__aside" aria-label="Lesvoortgang">\n'
        '        <div class="lesson-progress-meta">\n'
        '          <span>Lesvoortgang</span>\n'
        '          <span data-lesson-progress-label>0 / 5 fasen klaar (0%)</span>\n'
        "        </div>\n"
        '        <div class="lesson-progress-track" aria-hidden="true">\n'
        '          <div class="lesson-progress-fill" data-lesson-progress-fill></div>\n'
        "        </div>\n"
        "      </aside>\n"
        "    </section>\n"
        "\n"
        f'    <div data-lesson-root="true" data-lesson-level="{level}" data-lesson-week="{week}"></div>\n'
        "  </main>\n"
        "\n"
        '  <footer class="lesson-footer no-print" data-hide-in-embed>\n'
        '    <div class="lesson-footer__inner">\n'
        '      <span><strong>ROC van Amsterdam (Alle mbo-colleges)</strong> · Cyber Awareness MBO · 100% Zero-CDN &amp; offline bruikbaar</span>\n'
        '      <a class="btn btn-secondary" href="../index.html">Terug naar 5-Weekse Route</a>\n'
        "    </div>\n"
        "  </footer>\n"
        "\n"
        '  <script id="rocva-lesson-config">\n'
        f"window.LESSON_CONFIG = {config_json};\n"
        "  </script>\n"
        '  <script id="rocva-curriculum-data">\n'
        f"{js_curriculum}\n"
        "  </script>\n"
        '  <script id="rocva-svg-scenes">\n'
        f"{js_svg}\n"
        "  </script>\n"
        '  <script id="rocva-core">\n'
        f"{js_core}\n"
        "  </script>\n"
        '  <script id="rocva-narration">\n'
        f"{js_narration}\n"
        "  </script>\n"
        '  <script id="rocva-engine3d">\n'
        f"{js_engine3d}\n"
        "  </script>\n"
        f'  <script id="rocva-model3d-w{week}">\n'
        f"{js_model3d}\n"
        "  </script>\n"
        '  <script id="rocva-video-studio">\n'
        f"{js_video}\n"
        "  </script>\n"
        '  <script id="rocva-lesson-shell-js">\n'
        f"{js_shell}\n"
        "  </script>\n"
        "</body>\n"
        "</html>\n"
    )


def validate_standalone_lesson_html(html_text: str, source_name: str = "") -> list[str]:
    prefix = f"{source_name}: " if source_name else ""
    errors: list[str] = []

    if LEGACY_CAMPUS_RE.search(html_text):
        errors.append("Forbidden legacy campus branding reference detected")

    parser = build_games._StandaloneGameHTMLValidator()
    try:
        parser.feed(html_text)
        parser.close()
    except Exception as exc:
        return [prefix + f"HTML parser error: {exc}"]

    errors.extend(parser.errors)
    build_games._run_preload_scanner_pass(html_text, errors)

    if (parser.html_lang or "").strip().lower() != "nl":
        errors.append(f'<html lang="nl"> required, got {parser.html_lang!r}')
    if not parser.has_charset_utf8:
        errors.append('<meta charset="UTF-8"> required')
    if not parser.has_viewport:
        errors.append('<meta name="viewport"> required')
    if not parser.title_text:
        errors.append("Non-empty <title> required")
    if not parser.has_description:
        errors.append('Non-empty <meta name="description"> required')
    if parser.h1_count != 1:
        errors.append(f"Exactly 1 <h1> required, found {parser.h1_count}")
    if not parser.has_header:
        errors.append("Semantic <header> landmark required")
    if not parser.has_main:
        errors.append("Semantic <main> landmark required")

    for attr in REQUIRED_LESSON_ATTRS:
        if attr not in html_text:
            errors.append(f"Missing required DOM attribute [{attr}]")

    if re.search(r"\stitle\s*=", re.sub(r"<script[\s\S]*?</script>", "", html_text, flags=re.IGNORECASE), re.IGNORECASE):
        errors.append("Forbidden hover-only title= attribute detected in static HTML")

    for idx, style_block in enumerate(parser.style_blocks, start=1):
        errors.extend(build_games._validate_css_resources(style_block, f"<style> block #{idx}"))

    combined_css_lower = "\n".join(parser.style_blocks).lower()
    for token_hex in build_games.REQUIRED_ROCVA_TOKENS:
        if token_hex not in combined_css_lower:
            errors.append(f"Required ROCvA palette token {token_hex.upper()} missing from <style>")

    m_cfg = re.search(
        r'<script\s+id="rocva-lesson-config">\s*window\.LESSON_CONFIG\s*=\s*([\s\S]*?);\s*</script>',
        html_text,
    )
    if not m_cfg:
        errors.append('Missing <script id="rocva-lesson-config"> window.LESSON_CONFIG = {...};')
    else:
        try:
            cfg = json.loads(m_cfg.group(1))
            if cfg.get("level") not in (1, 2, 3, 4):
                errors.append(f"Invalid LESSON_CONFIG.level: {cfg.get('level')!r}")
            if cfg.get("week") not in (1, 2, 3, 4, 5):
                errors.append(f"Invalid LESSON_CONFIG.week: {cfg.get('week')!r}")
            clips = (cfg.get("narrationManifest") or {}).get("clips") or {}
            if len(clips) != 10:
                errors.append(f"Expected 10 scoped narration clips, got {len(clips)}")
        except Exception as exc:
            errors.append(f"Invalid LESSON_CONFIG JSON: {exc}")

    return [prefix + e for e in errors]


def _parse_int_list(raw: list[str] | None, lo: int, hi: int) -> list[int]:
    if not raw:
        return list(range(lo, hi + 1))
    out: list[int] = []
    for tok in raw:
        for p in str(tok).split(","):
            p = p.strip()
            if not p:
                continue
            v = int(p)
            if v < lo or v > hi:
                raise ValueError(f"Expected value in {lo}..{hi}, got {v}")
            if v not in out:
                out.append(v)
    return sorted(out)


def build_lessons(
    out_dir: Path,
    weeks: list[int],
    levels: list[int],
    *,
    check: bool = False,
) -> list[Path]:
    lessons_data = load_lesson_data_js(REPO_ROOT / "src" / "lessons" / "lesson-data.js")
    full_manifest = json.loads((REPO_ROOT / "assets" / "audio" / "narration-manifest.json").read_text(encoding="utf-8"))

    shared_dir = REPO_ROOT / "src" / "shared"
    lessons_src = REPO_ROOT / "src" / "lessons"

    shared_css = {
        "tokens.css": (shared_dir / "tokens.css").read_text(encoding="utf-8"),
        "base.css": (shared_dir / "base.css").read_text(encoding="utf-8"),
    }
    lesson_css = (lessons_src / "lesson-shell.css").read_text(encoding="utf-8")

    shared_js = {
        "curriculum-data.js": (shared_dir / "curriculum-data.js").read_text(encoding="utf-8"),
        "svg-scenes.js": (shared_dir / "svg-scenes.js").read_text(encoding="utf-8"),
        "core.js": (shared_dir / "core.js").read_text(encoding="utf-8"),
    }
    lesson_js = {
        "narration.js": (lessons_src / "narration.js").read_text(encoding="utf-8"),
        "engine3d.js": (lessons_src / "engine3d.js").read_text(encoding="utf-8"),
        "video-studio.js": (lessons_src / "video-studio.js").read_text(encoding="utf-8"),
        "lesson-shell.js": (lessons_src / "lesson-shell.js").read_text(encoding="utf-8"),
    }
    models3d_js = {
        w: (lessons_src / f"models3d-w{w}.js").read_text(encoding="utf-8") for w in range(1, 6)
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    built: list[Path] = []
    all_errors: list[str] = []

    for lvl in levels:
        for wk in weeks:
            wk_data = lessons_data["weeks"][str(wk)]
            lvl_data = wk_data["levels"][str(lvl)]
            scoped_manifest = _scope_narration_manifest(full_manifest, lvl, wk)
            html_out = _render_lesson_html(
                lvl,
                wk,
                wk_data,
                lvl_data,
                scoped_manifest,
                shared_css,
                lesson_css,
                shared_js,
                lesson_js,
                models3d_js[wk],
            )
            dest = out_dir / f"n{lvl}-w{wk}-les.html"
            dest.write_text(html_out, encoding="utf-8")
            built.append(dest)
            if check:
                all_errors.extend(validate_standalone_lesson_html(html_out, dest.name))

    if all_errors:
        raise RuntimeError("\n".join(all_errors))
    return built


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile & validate 20 ROC van Amsterdam standalone 5-phase lessons.")
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "lessons")
    parser.add_argument("--weeks", nargs="+", default=None)
    parser.add_argument("--levels", nargs="+", default=None)
    parser.add_argument("--check", action="store_true", help="Validate compiled lessons after building.")
    parser.add_argument("--check-only", action="store_true", help="Validate existing lessons without rebuilding.")
    parser.add_argument("--require-all", action="store_true", help="Require all 20 canonical lessons to exist.")
    args = parser.parse_args(argv)

    weeks = _parse_int_list(args.weeks, 1, 5)
    levels = _parse_int_list(args.levels, 1, 4)

    if args.check_only:
        errors: list[str] = []
        checked = 0
        expected_pairs = [(l, w) for l in (range(1, 5) if args.require_all else levels) for w in (range(1, 6) if args.require_all else weeks)]
        for lvl, wk in expected_pairs:
            p = args.out_dir / f"n{lvl}-w{wk}-les.html"
            if not p.is_file():
                errors.append(f"Missing standalone lesson: {p}")
                continue
            checked += 1
            errors.extend(validate_standalone_lesson_html(p.read_text(encoding="utf-8"), p.name))
        if errors:
            for e in errors:
                print(f"FAIL: {e}", file=sys.stderr)
            return 1
        print(f"OK: Validated {checked} standalone HTML lesson file(s) with 0 violations.")
        return 0

    try:
        built = build_lessons(args.out_dir, weeks, levels, check=args.check or args.require_all)
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    if args.require_all and len(built) != 20:
        print(f"FAIL: Expected 20 lessons with --require-all, built {len(built)}", file=sys.stderr)
        return 1

    print(f"OK: Built & validated {len(built)} standalone HTML lesson file(s) in {args.out_dir} with 0 violations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
