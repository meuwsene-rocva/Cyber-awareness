"""Thorough positive & negative self-test suite for the E2E harness (`helpers.py` & `run_e2e.py`).

Uses ONLY synthetic temporary fixtures (`tempfile.TemporaryDirectory`) with zero
dependency on repo application files and zero external network traffic.
Excluded from Tier 1-4 discovery counts by `run_e2e.py`.
"""

from __future__ import annotations

import io
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
import zipfile

from tests.e2e.helpers import (
    DOM_SELECTORS,
    EXPECTED_CURRICULUM_FACTS,
    GAME_PATHS,
    IMSCC_FILES,
    LESSON_PATHS,
    LEVELS,
    MEDIA_VIDEO_PATHS,
    NARRATION_MANIFEST_PATH,
    PASS_THRESHOLD,
    R4_MIN_TOTAL_TESTS,
    R4_TIER_THRESHOLDS,
    ROCVA_COLORS,
    STORAGE_KEY,
    SYNTHETIC_IMSCC_MUTATIONS,
    SYNTHETIC_R4_IMSCC_MUTATIONS,
    VALID_FEATURES,
    VERIFY_CODE_GOLDEN_VECTORS,
    VIEWPORT_DESKTOP,
    VIEWPORT_IPAD,
    VIEWPORT_IPAD_LANDSCAPE,
    WEEK_SLUGS,
    WEEKS,
    E2EBrowserSession,
    StaticSiteServer,
    assert_four_level_differentiation,
    assert_game_shell_contract,
    assert_has_rich_graphics,
    assert_html_document_contract,
    assert_min_touch_targets,
    assert_no_horizontal_overflow,
    assert_no_hover_only_clues,
    assert_practical_simulation_graphics,
    assert_rocva_palette_present,
    assert_zero_external_asset_refs_in_html,
    assert_zero_westpoort,
    check_canvas_html_allowlist,
    check_strict_r4_canvas_html,
    collect_level_fingerprint,
    compute_verify_checksum,
    create_synthetic_imscc,
    create_synthetic_r4_imscc,
    e2e_meta,
    evaluate_count_thresholds,
    exercise_game_interactions,
    expected_imscc_games,
    expected_imscc_lessons,
    expected_imscc_media,
    find_external_asset_refs_in_html,
    find_victim_blaming_phrases,
    find_westpoort_refs,
    generate_verify_code,
    get_project_root,
    inspect_imscc,
    inspect_mp4_faststart,
    is_allowed_offline_url,
    match_curriculum_items,
    normalize_student_name,
    open_explanation_drawer,
    open_page,
    probe_3d_stage,
    probe_certificate_contract,
    probe_video_playback,
    probe_video_studio,
    sel_hotspot,
    sel_launch,
    sel_launch_lesson,
    sel_lesson_launch_game,
    sel_lesson_progress,
    sel_level,
    sel_model3d_step,
    sel_phase_btn,
    sel_phase_panel,
    sel_tab,
    sel_week,
    stub_speech_synthesis_unavailable_script,
    stub_webgl_unavailable_script,
    verify_completion_code,
)
from tests.e2e import run_e2e

REPO_ROOT = Path(__file__).resolve().parents[2]
RUN_E2E_SCRIPT = Path(__file__).resolve().parent / "run_e2e.py"


def _build_synthetic_game_html(
    *,
    level: int = 1,
    week: int = 1,
    taalniveau: str = "1F / A2-B1",
    hints_enabled: bool = True,
    read_aloud: bool = True,
    max_hints: int = 99,
    stage_prose: str = "Lees het pakket sms bericht goed. Controleer eerst de link.",
    extra_explanation: str = "Uitleg over phishing en echte gebeurtenissen zoals Belastingdienst en Universiteit Maastricht.",
    tasks_json: str = '[{"id": "t1", "kind": "inspect"}]',
) -> str:
    return f"""<!DOCTYPE html>
<html lang="nl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="Synthetische praktijkgame N{level} W{week}">
  <title>Praktijkgame N{level} W{week}</title>
  <style>
    :root {{ --rocva-red: #ED1A3B; --rocva-dark: #1B1918; --rocva-bg: #F4F5F7; }}
    body {{ margin: 0; background: #F4F5F7; color: #1B1918; font-family: system-ui, sans-serif; }}
    header {{ background: #1B1918; color: #FFFFFF; border-bottom: 4px solid #ED1A3B; padding: 12px 16px; }}
    main {{ padding: 16px; max-width: 960px; margin: 0 auto; }}
    button {{ min-width: 48px; min-height: 48px; padding: 10px 14px; font-size: 16px; cursor: pointer; }}
    input {{ min-height: 44px; padding: 8px; font-size: 16px; }}
    [data-certificate-panel][hidden] {{ display: none; }}
    #drawer[hidden] {{ display: none; }}
  </style>
</head>
<body>
  <header>
    <h1>Week {week} Praktijkgame — Niveau {level}</h1>
  </header>
  <main data-game-root data-game-level="{level}" data-game-week="{week}">
    <section class="hud">
      <span data-hud-score>0%</span>
      <span data-hud-errors>0</span>
      <span data-hud-progress aria-valuenow="0" aria-valuemax="2">0 / 2</span>
      <button type="button" data-btn-reset>Opnieuw</button>
      <button type="button" data-btn-mute aria-pressed="false">Geluid</button>
      <button type="button" data-explanation-toggle aria-expanded="false" aria-controls="drawer">Uitleg</button>
      {"<button type='button' data-btn-hint>Hint</button><button type='button' data-btn-read-aloud>Lees voor</button>" if hints_enabled and read_aloud else ""}
    </section>
    <div data-feedback-banner aria-live="polite">Klaar om te starten.</div>
    <p>{stage_prose}</p>
    <svg xmlns="http://www.w3.org/2000/svg" width="260" height="140" viewBox="0 0 260 140">
      <rect x="4" y="4" width="252" height="132" rx="8" fill="#FFFFFF" stroke="#DCE2EA"/>
      <rect x="14" y="14" width="232" height="24" fill="#ED1A3B"/>
      <circle cx="36" cy="74" r="16" fill="#1B1918"/>
      <line x1="64" y1="68" x2="220" y2="68" stroke="#2B3440" stroke-width="3"/>
      <line x1="64" y1="86" x2="195" y2="86" stroke="#4A5A6B" stroke-width="3"/>
      <path d="M28 74 L34 80 L44 68" stroke="#FFFFFF" fill="none" stroke-width="2"/>
    </svg>
    <canvas id="sim-canvas" width="240" height="100"></canvas>
    <div class="controls">
      <button type="button" data-inspect="url" id="btn-inspect">Inspecteer link</button>
      <button type="button" data-action="report" id="btn-report">Meld phishing</button>
    </div>
    <section id="drawer" hidden>
      <p>{extra_explanation}</p>
    </section>
    <section data-certificate-panel hidden></section>
  </main>
  <script>
    window.GAME_CONFIG = {{
      level: {level},
      week: {week},
      taalniveau: "{taalniveau}",
      passThreshold: 80,
      scaffolding: {{ hintsEnabled: {"true" if hints_enabled else "false"}, readAloud: {"true" if read_aloud else "false"}, maxHints: {max_hints} }},
      frameworks: {{ mboRaad: "4.1/4.2" }},
      incidentIds: ["belastingdienst-phishing"],
      tasks: {tasks_json}
    }};

    function fnv1aCode(level, week, score, rawName) {{
      const norm = String(rawName || "").trim().toLowerCase().replace(/\\s+/g, " ");
      if (!norm) return "";
      const payload = `v1|N${{level}}|W${{week}}|${{score}}|${{norm}}|ROCVA_CYBER_MBO_2026`;
      const bytes = new TextEncoder().encode(payload);
      let h = 0x811c9dc5;
      for (const b of bytes) {{
        h ^= b;
        h = Math.imul(h, 0x01000193) >>> 0;
      }}
      const folded = ((h >>> 16) ^ (h & 0xffff)) & 0xffff;
      const hex = folded.toString(16).toUpperCase().padStart(4, "0");
      return `ROCVA-N${{level}}-W${{week}}-${{score}}-${{hex}}`;
    }}

    window.ROCvACyber = {{
      SafeStorage: {{
        _mem: {{}},
        get(k, fb) {{ try {{ return JSON.parse(localStorage.getItem(k)) ?? fb; }} catch (_) {{ return this._mem[k] ?? fb; }} }},
        set(k, v) {{ try {{ localStorage.setItem(k, JSON.stringify(v)); }} catch (_) {{ this._mem[k] = v; }} }},
        remove(k) {{ try {{ localStorage.removeItem(k); }} catch (_) {{ delete this._mem[k]; }} }},
        loadProgress() {{ return this.get("rocva_cyber_v1", {{}}); }},
        saveGameResult(r) {{ const p = this.loadProgress(); p[`n${{r.level}}-w${{r.week}}`] = r; this.set("rocva_cyber_v1", p); }},
      }},
      EmbedMode: {{ isEmbed() {{ return location.search.includes("embed=true") || window.self !== window.top; }}, apply() {{}} }},
      SoundFX: {{ init() {{}}, play() {{}}, isMuted() {{ return false; }}, setMuted() {{}}, toggleMute() {{}} }},
      VerifyCode: {{
        normalizeName: (n) => String(n || "").trim().toLowerCase().replace(/\\s+/g, " "),
        computeChecksum: (l, w, s, n) => fnv1aCode(l, w, s, n).split("-").pop(),
        generate: fnv1aCode,
        verify: (c, n) => ({{ valid: Boolean(c && n) }}),
      }},
      HUD: {{ mount() {{}}, setProgress() {{}}, setScore() {{}}, incrementErrors() {{}}, setFeedback() {{}}, onReset() {{}} }},
      Certificate: {{
        show(panelEl, opts) {{
          panelEl.innerHTML = "";
          panelEl.hidden = false;
          if (opts.score < (opts.passThreshold || 80)) {{
            const p = document.createElement("p");
            p.textContent = "Score onder 80%: probeer het opnieuw.";
            panelEl.appendChild(p);
            return;
          }}
          const input = document.createElement("input");
          input.type = "text";
          input.setAttribute("data-student-name-input", "");
          const btn = document.createElement("button");
          btn.type = "button";
          btn.setAttribute("data-generate-cert-btn", "");
          btn.textContent = "Genereer certificaat";
          const out = document.createElement("output");
          out.setAttribute("data-verify-code-output", "");
          const printBtn = document.createElement("button");
          printBtn.type = "button";
          printBtn.setAttribute("data-btn-print-cert", "");
          printBtn.textContent = "Printen";
          const dlBtn = document.createElement("button");
          dlBtn.type = "button";
          dlBtn.setAttribute("data-btn-download-cert", "");
          dlBtn.textContent = "Download SVG";
          const preview = document.createElement("div");
          btn.addEventListener("click", () => {{
            const name = input.value.trim();
            if (!name) {{
              out.textContent = "";
              return;
            }}
            const code = fnv1aCode(opts.level, opts.week, opts.score, name);
            out.textContent = code;
            preview.textContent = "";
            const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
            svg.setAttribute("width", "200");
            svg.setAttribute("height", "80");
            const txt = document.createElementNS("http://www.w3.org/2000/svg", "text");
            txt.setAttribute("x", "10");
            txt.setAttribute("y", "40");
            txt.textContent = name;
            svg.appendChild(txt);
            preview.appendChild(svg);
            window.ROCvACyber.SafeStorage.saveGameResult({{
              level: opts.level, week: opts.week, score: opts.score, passed: true, code, studentName: name
            }});
          }});
          panelEl.append(input, btn, out, printBtn, dlBtn, preview);
        }}
      }}
    }};

    const canvas = document.getElementById("sim-canvas");
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#1B1918";
    ctx.fillRect(0, 0, 240, 100);
    ctx.fillStyle = "#ED1A3B";
    ctx.fillRect(10, 20, 120, 24);
    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(10, 56, 180, 16);

    let done = 0;
    let errors = 0;
    const scoreEl = document.querySelector("[data-hud-score]");
    const errEl = document.querySelector("[data-hud-errors]");
    const progEl = document.querySelector("[data-hud-progress]");
    const fbEl = document.querySelector("[data-feedback-banner]");
    const drawer = document.getElementById("drawer");
    const expBtn = document.querySelector("[data-explanation-toggle]");

    document.getElementById("btn-inspect").addEventListener("click", () => {{
      done = Math.min(2, done + 1);
      scoreEl.textContent = `${{done * 50}}%`;
      progEl.textContent = `${{done}} / 2`;
      progEl.setAttribute("aria-valuenow", String(done));
      fbEl.textContent = "Goed gecontroleerd: domein is verdacht.";
    }});
    document.getElementById("btn-report").addEventListener("click", () => {{
      errors += 1;
      errEl.textContent = String(errors);
      fbEl.textContent = "Actie verwerkt.";
    }});
    expBtn.addEventListener("click", () => {{
      const open = drawer.hidden;
      drawer.hidden = !open;
      expBtn.setAttribute("aria-expanded", String(open));
    }});
    document.querySelector("[data-btn-reset]").addEventListener("click", () => {{
      done = 0;
      errors = 0;
      scoreEl.textContent = "0%";
      errEl.textContent = "0";
      progEl.textContent = "0 / 2";
      progEl.setAttribute("aria-valuenow", "0");
      fbEl.textContent = "Klaar om te starten.";
      const cp = document.querySelector("[data-certificate-panel]");
      cp.hidden = true;
      cp.innerHTML = "";
    }});
  </script>
</body>
</html>
"""


class TestHarnessUnitContracts(unittest.TestCase):
    """Pure Python unit probes for constants, VerifyCode, curriculum facts, allowlist, IMSCC & CLI."""

    def test_canonical_constants_selectors_and_root_override(self) -> None:
        self.assertEqual(LEVELS, (1, 2, 3, 4))
        self.assertEqual(WEEKS, (1, 2, 3, 4, 5))
        self.assertEqual(len(WEEK_SLUGS), 5)
        self.assertEqual(len(GAME_PATHS), 20)
        self.assertEqual(GAME_PATHS[(1, 1)], "games/n1-w1-phishing.html")
        self.assertEqual(GAME_PATHS[(4, 5)], "games/n4-w5-crisis-examen.html")
        self.assertEqual(len(IMSCC_FILES), 5)
        self.assertEqual(VIEWPORT_DESKTOP, {"width": 1366, "height": 768})
        self.assertEqual(VIEWPORT_IPAD, {"width": 768, "height": 1024})
        self.assertEqual(VIEWPORT_IPAD_LANDSCAPE, {"width": 1024, "height": 768})
        self.assertEqual(ROCVA_COLORS["red"], "#ED1A3B")
        self.assertEqual(ROCVA_COLORS["anthracite"], "#1B1918")
        self.assertEqual(ROCVA_COLORS["surface"], "#F4F5F7")
        self.assertEqual(STORAGE_KEY, "rocva_cyber_v1")
        self.assertEqual(PASS_THRESHOLD, 80)

        self.assertIs(DOM_SELECTORS["docent"], DOM_SELECTORS["teacher"])
        self.assertEqual(sel_level(3), '[data-level-select="3"]')
        self.assertEqual(sel_week(5), '[data-week-card="5"]')
        self.assertEqual(sel_tab("uitleg"), '[data-tab="uitleg"]')
        self.assertEqual(sel_launch(2, 4), '[data-launch-game="n2-w4"]')

        with self.assertRaises(ValueError):
            sel_level(5)
        with self.assertRaises(ValueError):
            sel_week(0)
        with self.assertRaises(ValueError):
            sel_tab("unknown")
        with self.assertRaises(ValueError):
            sel_launch(True, 1)  # type: ignore[arg-type]

        old_env = os.environ.get("CYBER_E2E_ROOT")
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                os.environ["CYBER_E2E_ROOT"] = tmpdir
                self.assertEqual(get_project_root(), Path(tmpdir).resolve())
            os.environ.pop("CYBER_E2E_ROOT", None)
            self.assertEqual(get_project_root(), REPO_ROOT)
        finally:
            if old_env is not None:
                os.environ["CYBER_E2E_ROOT"] = old_env
            else:
                os.environ.pop("CYBER_E2E_ROOT", None)

    def test_e2e_meta_decorator_validation(self) -> None:
        @e2e_meta(tier=1, area="A1", features=["F01", "F13"])
        def sample_kw() -> None:
            pass

        @e2e_meta(2, "A9", ("F15", "F16"))
        def sample_pos() -> None:
            pass

        self.assertEqual(sample_kw._e2e_tier, 1)
        self.assertEqual(sample_kw._e2e_area, "A1")
        self.assertEqual(sample_kw._e2e_features, ("F01", "F13"))
        self.assertEqual(sample_pos._e2e_tier, 2)
        self.assertEqual(sample_pos._e2e_area, "A9")

        for bad_kwargs in (
            {"tier": 0, "area": "A1", "features": ["F01"]},
            {"tier": 5, "area": "A1", "features": ["F01"]},
            {"tier": True, "area": "A1", "features": ["F01"]},
            {"tier": 1.0, "area": "A1", "features": ["F01"]},
            {"tier": 1, "area": "A0", "features": ["F01"]},
            {"tier": 1, "area": "A10", "features": ["F01"]},
            {"tier": 1, "area": "A1", "features": []},
            {"tier": 1, "area": "A1", "features": ["F99"]},
            {"tier": 1, "area": "A1", "features": ["F01\n"]},
        ):
            with self.assertRaises(ValueError):
                e2e_meta(**bad_kwargs)  # type: ignore[arg-type]

    def test_curriculum_facts_positive_and_negative(self) -> None:
        dutch_prose = (
            "Herkennen, Voorkomen en Handelen. "
            "1. Eerst checken, dan klikken. 2. Hang op, klik weg, bel je bank. "
            "3. Niet gebeld = geen geld. 4. Te mooi om waar te zijn, is het meestal ook. "
            "5. Deel nooit je bankgegevens, identiteitsbewijs, wachtwoorden of inlogcodes. "
            "6. Twijfel je? Doe het niet. "
            "Let op: door AI zijn phishingmails vaak foutloos zonder spelfouten! "
            "Meldpunten: 112, 088-786 73 72 fraudehelpdesk.nl, 0900-8844 politie.nl, "
            "eigen bank, check.veiliginternetten.nl, politie.nl/checkdeverkoper, "
            "stopheling.nl, checkjehack.nl, CMI 088-900 1000 rvig.nl/cmi, "
            "helpwanted.nl, meldknop.nl, 0900-0101 Slachtofferhulp, veiliginternetten.nl. "
            "Gemeente Hof van Twente gehackt via Welkom2020. Pathé verloor 19,2 miljoen door CEO-fraude."
        )
        matched_br, missing_br = match_curriculum_items(
            dutch_prose, EXPECTED_CURRICULUM_FACTS["basisregels"]
        )
        self.assertEqual(len(matched_br), 6)
        self.assertEqual(missing_br, [])

        matched_mp, missing_mp = match_curriculum_items(
            dutch_prose, EXPECTED_CURRICULUM_FACTS["meldpunten_13"]
        )
        self.assertEqual(len(matched_mp), 13)
        self.assertEqual(missing_mp, [])

        matched_inc, _ = match_curriculum_items(
            dutch_prose, EXPECTED_CURRICULUM_FACTS["verified_incidents"], require_fact=True
        )
        self.assertIn("hof_van_twente", matched_inc)
        self.assertIn("pathe", matched_inc)

        # Negative probe: missing meldpunten and wrong fact
        _, missing_bad = match_curriculum_items(
            "Hof van Twente had geen wachtwoordprobleem.",
            EXPECTED_CURRICULUM_FACTS["verified_incidents"],
            require_fact=True,
        )
        self.assertIn("hof_van_twente", missing_bad)

        # Regression #3: Victim-blaming negation guard (both helper AND raw regexes)
        raw_blaming_patterns = EXPECTED_CURRICULUM_FACTS["sextortion_safety"][
            "forbidden_victim_blaming"
        ]
        empathetic_samples = (
            "Het is niet jouw eigen schuld.",
            "Het is nooit je eigen fout.",
            "Het is nooit de schuld van het slachtoffer.",
            "Het is niet jouw eigen schuld en nooit je eigen fout. "
            "Het is nooit de schuld van het slachtoffer.",
            "Het is absoluut niet jouw eigen schuld.",
            "Dit is geen eigen schuld; praat erover met Helpwanted.nl.",
        )
        for sample in empathetic_samples:
            with self.subTest(empathetic=sample):
                self.assertEqual(
                    find_victim_blaming_phrases(sample),
                    [],
                    f"Empathetic prose false-flagged by find_victim_blaming_phrases: {sample!r}",
                )
                for pat in raw_blaming_patterns:
                    self.assertIsNone(
                        re.search(pat, sample, re.IGNORECASE),
                        f"Empathetic prose false-flagged by raw pattern {pat!r}: {sample!r}",
                    )

        blaming_samples = (
            "Het is je eigen schuld.",
            "Eigen schuld, dikke bult!",
            "Het is jouw eigen fout.",
            "Dat is de schuld van het slachtoffer.",
            "Betaal niet, het is je eigen schuld.",
            "Je hebt er zelf om gevraagd.",
            "Had je maar niet die foto moeten sturen.",
        )
        for sample in blaming_samples:
            with self.subTest(blaming=sample):
                self.assertTrue(
                    find_victim_blaming_phrases(sample),
                    f"Blaming phrase missed by find_victim_blaming_phrases: {sample!r}",
                )
                self.assertTrue(
                    any(re.search(pat, sample, re.IGNORECASE) for pat in raw_blaming_patterns),
                    f"Blaming phrase missed by raw patterns: {sample!r}",
                )

    def test_verify_code_golden_vectors_and_rejections(self) -> None:
        self.assertEqual(normalize_student_name("  Groß\tMüller  "), "groß müller")
        for vec in VERIFY_CODE_GOLDEN_VECTORS:
            with self.subTest(expected=vec["expected"]):
                code = generate_verify_code(
                    vec["level"], vec["week"], vec["score"], vec["name"]
                )
                self.assertEqual(code, vec["expected"])
                res = verify_completion_code(code, vec["name"])
                self.assertTrue(res["valid"])
                self.assertEqual(res["level"], vec["level"])
                self.assertEqual(res["week"], vec["week"])
                self.assertEqual(res["score"], vec["score"])
                # Lowercase input code must also verify cleanly
                res_lower = verify_completion_code(code.lower(), vec["name"])
                self.assertTrue(res_lower["valid"])

        # Leading-zero 4-hex check explicitly confirmed
        self.assertEqual(
            compute_verify_checksum(1, 3, 100, "Lotte Smit"), "0EF3"
        )

        # ValueError on out-of-range / invalid generation args
        for bad_args in (
            (1, 1, 79, "Sanne"),
            (1, 1, 101, "Sanne"),
            (0, 1, 80, "Sanne"),
            (5, 1, 80, "Sanne"),
            (1, 0, 80, "Sanne"),
            (1, 6, 80, "Sanne"),
            (True, 1, 80, "Sanne"),
            (1, 1, 80, "   "),
        ):
            with self.assertRaises(ValueError):
                generate_verify_code(*bad_args)  # type: ignore[arg-type]

        # Rejection probes in verify_completion_code
        self.assertFalse(verify_completion_code("", "Sanne de Vries")["valid"])
        self.assertFalse(verify_completion_code("ROCVA-N1-W1-80-87E7", "   ")["valid"])
        self.assertFalse(verify_completion_code("ROCVA-N1-W1-80-87E8", "Sanne de Vries")["valid"])
        self.assertFalse(verify_completion_code("ROCVA-N1-W1-80-87E7", "Andere Student")["valid"])
        self.assertFalse(verify_completion_code("ROCVA-N1-W1-79-87E7", "Sanne de Vries")["valid"])
        self.assertFalse(verify_completion_code("ROCVA-N1-W1-101-87E7", "Sanne de Vries")["valid"])
        self.assertFalse(verify_completion_code("ROCVA-N1-W1-080-87E7", "Sanne de Vries")["valid"])
        self.assertFalse(verify_completion_code("ROCVA-N5-W1-80-87E7", "Sanne de Vries")["valid"])
        self.assertFalse(verify_completion_code("ROCVA-N1-W6-80-87E7", "Sanne de Vries")["valid"])

        # Regression #6: Reject non-ASCII Unicode digits (Arabic-Indic / fullwidth)
        for bad_unicode_code in (
            "ROCVA-N\u0661-W\u0661-\u0668\u0660-87E7",
            "ROCVA-N\uff11-W\uff11-\uff18\uff10-87E7",
        ):
            res_u = verify_completion_code(bad_unicode_code, "Sanne de Vries")
            self.assertFalse(res_u["valid"])
            self.assertEqual(res_u["reason"], "invalid_format")

        # Regression #6: U+FEFF BOM whitespace parity with ECMAScript
        self.assertEqual(normalize_student_name("\ufeff"), "")
        self.assertEqual(normalize_student_name("\ufeffSanne de Vries"), "sanne de vries")
        self.assertEqual(normalize_student_name("Sanne\ufeffde Vries"), "sanne de vries")
        with self.assertRaises(ValueError):
            generate_verify_code(1, 1, 80, "\ufeff")
        self.assertFalse(verify_completion_code("ROCVA-N1-W1-80-87E7", "\ufeff")["valid"])
        self.assertEqual(
            generate_verify_code(1, 1, 80, "\ufeffSanne\ufeffde Vries"),
            "ROCVA-N1-W1-80-87E7",
        )
        self.assertTrue(
            verify_completion_code("\ufeffROCVA-N1-W1-80-87E7\ufeff", "\ufeffSanne de Vries")["valid"]
        )

    def test_static_site_server_concurrency_headers_and_teardown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
            (Path(tmp1) / "hello.html").write_text("<h1>Hallo N1</h1>", encoding="utf-8")
            (Path(tmp2) / "style.css").write_text("body { color: #1B1918; }", encoding="utf-8")

            with StaticSiteServer(tmp1) as srv1, StaticSiteServer(tmp2) as srv2:
                self.assertNotEqual(srv1.port, srv2.port)
                self.assertTrue(srv1.base_url.startswith("http://127.0.0.1:"))
                self.assertEqual(
                    srv1.url("hello.html", {"embed": "true"}),
                    f"{srv1.base_url}/hello.html?embed=true",
                )
                with urllib.request.urlopen(srv1.url("hello.html")) as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertIn("text/html", resp.headers["Content-Type"])
                    self.assertIn("utf-8", resp.headers["Content-Type"].lower())
                    self.assertIn("no-store", resp.headers["Cache-Control"])
                    self.assertIn("Hallo N1", resp.read().decode("utf-8"))

                with urllib.request.urlopen(srv2.url("style.css")) as resp2:
                    self.assertEqual(resp2.status, 200)
                    self.assertIn("text/css", resp2.headers["Content-Type"])

                with self.assertRaises(urllib.error.HTTPError) as ctx_err:
                    urllib.request.urlopen(srv1.url("does-not-exist.html"))
                self.assertEqual(ctx_err.exception.code, 404)
                closed_url = srv1.url("hello.html")

            # After exit, server socket is cleanly closed and stop() is idempotent
            srv1.stop()
            with self.assertRaises(urllib.error.URLError):
                urllib.request.urlopen(closed_url, timeout=1)

    def test_offline_url_classifier_and_zero_cdn_html_scanner_precision(self) -> None:
        self.assertTrue(is_allowed_offline_url("http://127.0.0.1:8000/index.html"))
        self.assertTrue(is_allowed_offline_url("http://localhost:9000/a.js"))
        self.assertTrue(is_allowed_offline_url("ws://127.0.0.1:8000/ws"))
        self.assertTrue(is_allowed_offline_url("data:image/svg+xml;base64,AAAA"))
        self.assertTrue(is_allowed_offline_url("blob:http://127.0.0.1:8000/123"))
        self.assertTrue(is_allowed_offline_url("about:blank"))
        self.assertFalse(is_allowed_offline_url("https://cdn.tailwindcss.com/"))
        self.assertFalse(is_allowed_offline_url("wss://echo.example.com/ws"))
        self.assertFalse(is_allowed_offline_url("file:///etc/passwd"))
        self.assertTrue(is_allowed_offline_url("file:///tmp/x.html", allow_file_scheme=True))

        clean_game = """<!DOCTYPE html>
        <html lang="nl"><head>
          <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg'/>">
          <style>body { background: #F4F5F7; fill: url(#grad1); }</style>
        </head><body>
          <img srcset="data:image/svg+xml;base64,AAAA 1x" src="data:image/svg+xml;base64,AAAA">
          <svg xmlns="http://www.w3.org/2000/svg"><rect width="10" height="10"/><use href="#local-icon"/></svg>
          <a href="https://check.veiliginternetten.nl">Check je linkje</a>
          <script>const demo = { phish: "http://nep-postnl.xyz/betaal" };</script>
        </body></html>"""
        assert_zero_external_asset_refs_in_html(clean_game, "clean_game.html")

        for label, bad_html in (
            ("cdn_script", '<script src="https://cdn.tailwindcss.com"></script>'),
            ("google_fonts", '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter">'),
            ("remote_img", '<img src="https://cdn.example.com/logo.png">'),
            ("protocol_rel", '<img src="//cdn.example.com/logo.png">'),
            ("css_import", '<style>@import url("https://cdn.example.com/a.css");</style>'),
            ("css_url", '<div style="background-image: url(https://cdn.example.com/bg.png)"></div>'),
            ("relative_script_standalone", '<script src="./portal.js"></script>'),
            # Regression #9: HTML5 duplicate attributes must NEVER mask first attribute
            ("dup_script_src", '<script src="https://cdn.tailwindcss.com" src=""></script>'),
            ("dup_link_href", '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree" href="">'),
            ("dup_img_src", '<img src="//evil.example/x.png" src="">'),
            # Regression #10: unclosed <style> at EOF, spaces in quoted url(), <base href>, standalone relative media/url
            ("unclosed_style_eof", '<style>@import url("https://cdn.example/a.css"); body { background: url(https://cdn.example/bg.png); }'),
            ("css_url_quoted_spaces_dbl", '<style>body { background: url("https://cdn.example/my image.png"); }</style>'),
            ("css_url_quoted_spaces_sgl", "<div style=\"background-image: url('https://fonts.googleapis.com/css?family=Open Sans')\"></div>"),
            ("base_href_external", '<head><base href="https://cdn.example/"></head>'),
            ("relative_img_standalone", '<img src="./local-photo.png">'),
            ("relative_css_url_standalone", '<style>@font-face { font-family: X; src: url("./font.woff2"); }</style>'),
            ("css_import_minified", '<style>@import"https://cdn.example.com/min.css";</style>'),
            ("css_import_comment_minified", '<style>@import/*c*/"https://cdn.example.com/min2.css";</style>'),
        ):
            with self.subTest(bad=label):
                with self.assertRaises(AssertionError):
                    assert_zero_external_asset_refs_in_html(bad_html, label)

        # Multi-file portal mode allows local relative script/css/img/url while still blocking remote CDNs & external <base>
        assert_zero_external_asset_refs_in_html(
            '<link rel="stylesheet" href="portal/portal.css">'
            '<script src="portal/portal.js"></script>'
            '<img src="./local-photo.png">'
            '<style>body { background: url("./bg.png"); }</style>',
            "index.html",
            allow_relative_local=True,
        )
        self.assertTrue(
            find_external_asset_refs_in_html(
                '<script src="https://unpkg.com/x.js"></script>',
                "index.html",
                allow_relative_local=True,
            )
        )
        self.assertTrue(
            find_external_asset_refs_in_html(
                '<head><base href="https://cdn.example/"></head>',
                "index.html",
                allow_relative_local=True,
            )
        )

    def test_canvas_html_allowlist_valid_and_disallowed(self) -> None:
        valid_wiki = """<html><head>
          <meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>
          <title>Les 1</title>
          <meta name="identifier" content="i00000000000000000000000000000021"/>
          <meta name="workflow_state" content="active"/>
        </head><body>
          <div style="background-color: #F4F5F7; border-left: 4px solid #ED1A3B; padding: 12px;">
            <p>Veilig <a href="$WIKI_REFERENCE$/pages/start">Start</a></p>
            <iframe src="https://meuwsene-rocva.github.io/Cyber-awareness/games/n1-w1-phishing.html?embed=true"
                    sandbox="allow-scripts allow-same-origin allow-forms allow-modals"
                    width="100%" height="760"></iframe>
          </div>
        </body></html>"""
        res_ok = check_canvas_html_allowlist(valid_wiki, "wiki_content/les1.html", is_wiki_page=True)
        self.assertTrue(res_ok.ok, f"Unexpected allowlist issues: {res_ok.issues}")
        self.assertEqual(res_ok.head_title, "Les 1")
        self.assertEqual(len(res_ok.iframe_srcs), 1)
        self.assertEqual(len(res_ok.tokenized_urls), 1)

        bad_cases: list[tuple[str, str, bool, str]] = [
            ("script_body", "<body><script>alert(1)</script></body>", False, "disallowed_html_tag"),
            ("style_head", "<head><style>body{}</style></head><body></body>", True, "disallowed_html_tag"),
            ("link_head", '<head><link rel="stylesheet" href="a.css"></head>', True, "disallowed_html_tag"),
            ("svg_body", "<body><svg></svg></body>", False, "disallowed_html_tag"),
            ("canvas_body", "<body><canvas></canvas></body>", False, "disallowed_html_tag"),
            ("button_body", "<body><button>Klik</button></body>", False, "disallowed_html_tag"),
            ("meta_in_body", '<body><meta name="x" content="y"/></body>', True, "disallowed_html_tag"),
            ("meta_refresh_head", '<head><meta http-equiv="refresh" content="0;url=https://x"/></head>', True, "disallowed_html_tag"),
            ("onclick_attr", '<body><p onclick="x()">hi</p></body>', False, "disallowed_html_attr"),
            ("data_kyle_menu", '<body><div data-kyle-menu="1">hi</div></body>', False, "disallowed_html_attr"),
            ("javascript_entity", '<body><a href="&#106;avascript:alert(1)">x</a></body>', False, "disallowed_url_scheme"),
            ("data_img", '<body><img src="data:image/png;base64,AAA"/></body>', False, "disallowed_data_uri"),
            ("css_box_shadow", '<body><div style="box-shadow: 0 2px 4px #000">x</div></body>', False, "disallowed_css_property"),
            ("css_vendor_transition", '<body><div style="-webkit-transition: all 1s">x</div></body>', False, "disallowed_css_property"),
            ("css_position_fixed", '<body><div style="position: fixed; top: 0">x</div></body>', False, "disallowed_css_position"),
            ("css_position_sticky", '<body><div style="position: -webkit-sticky">x</div></body>', False, "disallowed_css_position"),
            ("iframe_srcdoc", '<body><iframe src="https://ok.nl" srcdoc="<p>x</p>"></iframe></body>', False, "disallowed_html_attr"),
            ("iframe_empty_sandbox", '<body><iframe src="https://ok.nl" sandbox=""></iframe></body>', False, "disallowed_iframe_sandbox"),
            ("iframe_top_nav", '<body><iframe src="https://ok.nl" sandbox="allow-scripts allow-top-navigation"></iframe></body>', False, "disallowed_iframe_sandbox"),
            ("iframe_bogus_sandbox", '<body><iframe src="https://ok.nl" sandbox="allow-bogus"></iframe></body>', False, "disallowed_iframe_sandbox"),
            ("iframe_js_src", '<body><iframe src="javascript:alert(1)"></iframe></body>', False, "disallowed_url_scheme"),
            # Regression #9: HTML5 duplicate attrs, <head> attrs, <a href="data:">, srcset, CSS url newline & backslash escapes
            ("dup_iframe_sandbox", '<body><iframe src="https://ok.nl" sandbox="allow-top-navigation" sandbox="allow-scripts"></iframe></body>', False, "disallowed_iframe_sandbox"),
            ("dup_iframe_src", '<body><iframe src="ftp://evil.example/x" src="https://ok.nl"></iframe></body>', False, "invalid_iframe_src"),
            ("dup_meta_refresh", '<html><head><meta http-equiv="refresh" http-equiv="Content-Type" content="0;url=https://evil.example"/></head><body></body></html>', True, "disallowed_html_tag"),
            ("head_onload", '<html><head onload="alert(1)"><title>T</title></head><body><p>ok</p></body></html>', True, "disallowed_html_attr"),
            ("head_disallowed_style", '<html><head style="box-shadow: 0 2px 4px #000"><title>T</title></head><body><p>ok</p></body></html>', True, "disallowed_css_property"),
            ("head_data_kyle_menu", '<html><head data-kyle-menu="1"><title>T</title></head><body><p>ok</p></body></html>', True, "disallowed_html_attr"),
            ("anchor_data_uri", '<body><a href="data:text/html,<script>alert(1)</script>">klik</a></body>', False, "disallowed_data_uri"),
            ("img_srcset_data_uri", '<body><img srcset="data:image/svg+xml,PHN2Zz4= 1x"></body>', False, "disallowed_data_uri"),
            ("source_srcset_js_uri", '<body><source srcset="java\nscript:alert(1) 1x"></body>', False, "disallowed_url_scheme"),
            ("css_url_newline_js", "<body><div style=\"background: url('java\nscript:alert(1)')\">x</div></body>", False, "disallowed_css_property"),
            ("css_backslash_box_shadow", r'<body><div style="b\6fx-shadow: 0 2px 4px #000">x</div></body>', False, "disallowed_css_property"),
        ]
        for name, html, is_wiki, expected_code in bad_cases:
            with self.subTest(case=name):
                res = check_canvas_html_allowlist(html, name, is_wiki_page=is_wiki)
                self.assertFalse(res.ok, f"Expected allowlist violation for {name}")
                self.assertIn(expected_code, res.error_codes)

    def test_synthetic_imscc_valid_and_all_16_mutations(self) -> None:
        expected_codes: dict[str, set[str]] = {
            "missing_canvas_export": {"missing_canvas_export_resource", "missing_canvas_export_file"},
            "bad_xs_id": {"invalid_xs_id"},
            "disallowed_script_in_wiki": {"disallowed_html_tag"},
            "disallowed_css_in_wiki": {"disallowed_css_property", "disallowed_css_position"},
            "broken_filebase_link": {"broken_filebase_link"},
            "broken_wiki_reference": {"broken_wiki_reference"},
            "external_cdn_in_game": {"external_asset_in_game"},
            "subheader_with_ref": {"subheader_with_identifierref"},
            "bad_files_meta_prefix": {"invalid_files_meta_path"},
            "missing_assignment_settings": {"missing_assignment_settings"},
            "nested_manifest": {"nested_manifest", "missing_root_manifest"},
            "bad_iframe_sandbox": {"disallowed_iframe_sandbox"},
            "dangling_assignment_group_ref": {"broken_assignment_group_ref"},
            "disallowed_event_handler_in_wiki": {"disallowed_html_attr", "disallowed_url_scheme"},
            "malformed_xml": {"xml_parse_error"},
            "duplicate_xs_id": {"duplicate_xs_id"},
        }
        self.assertEqual(set(SYNTHETIC_IMSCC_MUTATIONS), set(expected_codes.keys()))
        self.assertEqual(len(SYNTHETIC_IMSCC_MUTATIONS), 16)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            valid_zip = create_synthetic_imscc(tmp / "valid.imscc")
            report = inspect_imscc(valid_zip)
            self.assertTrue(report.ok, f"Baseline synthetic IMSCC failed:\n{report.format_errors()}")
            self.assertTrue(report.has_canvas_export_flag)
            self.assertEqual(len(report.modules), 1)
            self.assertEqual(len(report.wiki_pages), 2)
            self.assertEqual(len(report.assignments), 1)
            self.assertEqual(report.bundled_games, ["web_resources/games/n1-w1-phishing.html"])
            self.assertGreaterEqual(len(report.filebase_links), 2)
            self.assertGreaterEqual(len(report.wiki_links), 2)

            # Verify expected_games inventory check catches missing & unexpected games
            inv_missing = inspect_imscc(valid_zip, expected_games=expected_imscc_games(1))
            self.assertFalse(inv_missing.ok)
            self.assertIn("missing_expected_game", inv_missing.error_codes)
            inv_extra = inspect_imscc(valid_zip, expected_games=set())
            self.assertFalse(inv_extra.ok)
            self.assertIn("unexpected_bundled_game", inv_extra.error_codes)

            # Verify all 16 mutations caught with exact error codes
            for mutation, req_codes in expected_codes.items():
                with self.subTest(mutation=mutation):
                    mut_zip = create_synthetic_imscc(tmp / f"mut_{mutation}.imscc", mutation=mutation)
                    mut_rep = inspect_imscc(mut_zip)
                    self.assertFalse(mut_rep.ok, f"Mutation {mutation!r} unexpectedly passed!")
                    for code in req_codes:
                        self.assertIn(
                            code,
                            mut_rep.error_codes,
                            f"Mutation {mutation!r} missing error code {code!r}; got {mut_rep.error_codes}",
                        )

            with self.assertRaises(ValueError):
                create_synthetic_imscc(tmp / "bad.imscc", mutation="not_a_real_mutation")

            corrupt_path = tmp / "corrupt.imscc"
            corrupt_path.write_bytes(b"NOT A ZIP FILE")
            corrupt_rep = inspect_imscc(corrupt_path)
            self.assertFalse(corrupt_rep.ok)
            self.assertIn("invalid_zip", corrupt_rep.error_codes)

            # Regression #8A: Stored ZIP CRC corruption must NOT crash inspect_imscc()
            stored_zip = tmp / "stored_crc_corrupt.imscc"
            with zipfile.ZipFile(valid_zip, "r") as zin, zipfile.ZipFile(
                stored_zip, "w", compression=zipfile.ZIP_STORED
            ) as zout:
                for info in zin.infolist():
                    zout.writestr(info.filename, zin.read(info.filename))
            stored_bytes = bytearray(stored_zip.read_bytes())
            needle = b"Cyber Awareness"
            pos = stored_bytes.find(needle)
            self.assertGreater(pos, 0)
            stored_bytes[pos] ^= 0xFF
            stored_zip.write_bytes(bytes(stored_bytes))
            stored_rep = inspect_imscc(stored_zip)
            self.assertFalse(stored_rep.ok)
            self.assertIn("corrupt_zip_crc", stored_rep.error_codes)

            # Regression #8B: Deflated ZIP stream corruption (zlib.error) must NOT crash inspect_imscc()
            deflated_zip = tmp / "deflated_corrupt.imscc"
            deflated_bytes = bytearray(valid_zip.read_bytes())
            # Corrupt compressed data stream of the first deflated member right after its local header
            with zipfile.ZipFile(valid_zip, "r") as zin:
                first_info = zin.infolist()[0]
                data_offset = first_info.header_offset + 30 + len(first_info.filename.encode("utf-8")) + len(first_info.extra)
            for off in range(data_offset, min(data_offset + 8, len(deflated_bytes))):
                deflated_bytes[off] ^= 0xFF
            deflated_zip.write_bytes(bytes(deflated_bytes))
            deflated_rep = inspect_imscc(deflated_zip)
            self.assertFalse(deflated_rep.ok)
            self.assertIn("corrupt_zip_crc", deflated_rep.error_codes)

            # Regression #8C: %2F-encoded slash after %24IMS-CC-FILEBASE%24
            enc_missing_zip = tmp / "encoded_slash_missing.imscc"
            with zipfile.ZipFile(valid_zip, "r") as zin, zipfile.ZipFile(
                enc_missing_zip, "w", compression=zipfile.ZIP_DEFLATED
            ) as zout:
                for info in zin.infolist():
                    raw = zin.read(info.filename)
                    if info.filename == "wiki_content/welkom-en-start.html":
                        raw = raw.replace(
                            b"</body>",
                            b'<p><a href="%24IMS-CC-FILEBASE%24%2Fgames%2Fmissing.html">broken</a></p></body>',
                        )
                    zout.writestr(info.filename, raw)
            enc_missing_rep = inspect_imscc(enc_missing_zip)
            self.assertFalse(enc_missing_rep.ok)
            self.assertIn("broken_filebase_link", enc_missing_rep.error_codes)

            enc_valid_zip = tmp / "encoded_slash_valid.imscc"
            with zipfile.ZipFile(valid_zip, "r") as zin, zipfile.ZipFile(
                enc_valid_zip, "w", compression=zipfile.ZIP_DEFLATED
            ) as zout:
                for info in zin.infolist():
                    raw = zin.read(info.filename)
                    if info.filename == "wiki_content/welkom-en-start.html":
                        raw = raw.replace(
                            b"</body>",
                            b'<p><a href="%24IMS-CC-FILEBASE%24%2Fgames%2Fn1-w1-phishing.html?canvas_download=1">ok</a></p></body>',
                        )
                    zout.writestr(info.filename, raw)
            enc_valid_rep = inspect_imscc(enc_valid_zip)
            self.assertTrue(
                enc_valid_rep.ok,
                f"Valid %2F-encoded FILEBASE link failed:\n{enc_valid_rep.format_errors()}",
            )

        self.assertEqual(len(expected_imscc_games(None)), 20)
        self.assertEqual(len(expected_imscc_games(4)), 5)
        for bad_level in (1.0, True, False, 0, 5, "1"):
            with self.subTest(bad_level=bad_level):
                with self.assertRaises(ValueError):
                    expected_imscc_games(bad_level)  # type: ignore[arg-type]

    def test_count_threshold_evaluator_and_cli_subprocesses(self) -> None:
        valid_records: list[tuple[int, str]] = []
        for t in (1, 2):
            for i in range(1, 10):
                for _ in range(5):
                    valid_records.append((t, f"A{i}"))
        for _ in range(12):
            valid_records.append((3, "A1"))
        for _ in range(8):
            valid_records.append((4, "A1"))

        ok_eval = evaluate_count_thresholds(valid_records)
        self.assertTrue(ok_eval["ok"], f"Expected valid count matrix to pass: {ok_eval}")
        self.assertEqual(ok_eval["total"], 110)

        # Dropping 1 test in Tier 1 A5 must fail
        drop_t1_a5 = list(valid_records)
        drop_t1_a5.remove((1, "A5"))
        drop_t1_a5.append((1, "A1"))  # total still 110, T1 still 45, but A5=4!
        bad_area = evaluate_count_thresholds(drop_t1_a5)
        self.assertFalse(bad_area["ok"])
        self.assertTrue(any("Tier 1 area A5" in f for f in bad_area["failures"]))

        # Dropping 1 test in Tier 3 must fail
        drop_t3 = list(valid_records)
        drop_t3.remove((3, "A1"))
        drop_t3.append((4, "A1"))
        self.assertFalse(evaluate_count_thresholds(drop_t3)["ok"])

        # Dropping 1 test in Tier 4 must fail
        drop_t4 = list(valid_records)
        drop_t4.remove((4, "A1"))
        drop_t4.append((3, "A1"))
        self.assertFalse(evaluate_count_thresholds(drop_t4)["ok"])

        # Untagged test must fail even when counts meet floors
        self.assertFalse(
            evaluate_count_thresholds(valid_records, untagged=["tests.e2e.fake.test_x"])["ok"]
        )

        # Regression #11: bool (True) and float (1.0) tiers must be rejected into untagged
        res_bool = evaluate_count_thresholds(valid_records + [(True, "A1")])  # type: ignore[list-item]
        self.assertFalse(res_bool["ok"])
        self.assertEqual(res_bool["total"], 110)
        self.assertEqual(len(res_bool["untagged"]), 1)

        res_float = evaluate_count_thresholds(valid_records + [(1.0, "A1")])  # type: ignore[list-item]
        self.assertFalse(res_float["ok"])
        self.assertEqual(res_float["total"], 110)
        self.assertEqual(len(res_float["untagged"]), 1)

        # Regression #7B: _run_suite MUST reject @unittest.expectedFailure
        class _ExpectedFailureProbe(unittest.TestCase):
            @unittest.expectedFailure
            def test_should_not_pass(self) -> None:
                self.assertEqual(1, 2)

        exp_suite = unittest.defaultTestLoader.loadTestsFromTestCase(_ExpectedFailureProbe)
        old_stdout, old_stderr = sys.stdout, sys.stderr
        buf_out, buf_err = io.StringIO(), io.StringIO()
        try:
            sys.stdout, sys.stderr = buf_out, buf_err
            ok_exp = run_e2e._run_suite(
                exp_suite, label="EXP-FAIL-PROBE", verbose=False, failfast=False
            )
        finally:
            sys.stdout, sys.stderr = old_stdout, old_stderr
        self.assertFalse(ok_exp, "_run_suite must reject @unittest.expectedFailure")
        self.assertIn("expectedFailure", buf_err.getvalue())

        # Regression R3: setUpClass SkipTest must fail AND clamp Passed at 0 (never -1)
        class _SetUpClassSkipProbe(unittest.TestCase):
            @classmethod
            def setUpClass(cls) -> None:
                raise unittest.SkipTest("simulated setup skip")

            def test_never_runs(self) -> None:
                self.assertTrue(True)

        skip_suite = unittest.defaultTestLoader.loadTestsFromTestCase(_SetUpClassSkipProbe)
        old_stdout, old_stderr = sys.stdout, sys.stderr
        buf_out, buf_err = io.StringIO(), io.StringIO()
        try:
            sys.stdout, sys.stderr = buf_out, buf_err
            ok_skip = run_e2e._run_suite(
                skip_suite, label="SETUP-SKIP-PROBE", verbose=False, failfast=False
            )
        finally:
            sys.stdout, sys.stderr = old_stdout, old_stderr
        self.assertFalse(ok_skip, "_run_suite must reject setUpClass SkipTest")
        self.assertIn("Passed: 0", buf_out.getvalue())
        self.assertNotIn("Passed: -", buf_out.getvalue())

        # Subprocess CLI checks (--list, --root, --scope, --self-test --scope empty match, missing-action exit 2)
        p_list = subprocess.run(
            [sys.executable, str(RUN_E2E_SCRIPT), "--list"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_list.returncode, 0, p_list.stderr)
        self.assertIn("Tier 1", p_list.stdout)

        # Regression #7A & R3: --self-test --scope matching 0 files (including "") MUST exit 1 cleanly
        for bad_scope in ("nonexistent_*.py", ""):
            p_empty_scope = subprocess.run(
                [sys.executable, str(RUN_E2E_SCRIPT), "--self-test", "--scope", bad_scope],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_empty_scope.returncode, 1)
            self.assertIn("matched 0 files", p_empty_scope.stderr)

        with tempfile.TemporaryDirectory() as tmpdir:
            p_root = subprocess.run(
                [sys.executable, str(RUN_E2E_SCRIPT), "--root", tmpdir, "--scope", "nomatch_*.py", "--list"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_root.returncode, 0, p_root.stderr)
            self.assertIn(str(Path(tmpdir).resolve()), p_root.stdout)

            p_empty_run = subprocess.run(
                [sys.executable, str(RUN_E2E_SCRIPT), "--root", tmpdir, "--scope", "nomatch_*.py", "--tier", "1"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_empty_run.returncode, 1)

        p_no_args = subprocess.run(
            [sys.executable, str(RUN_E2E_SCRIPT)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(p_no_args.returncode, 2)

    def test_static_site_server_http_range_206_and_media_mimes(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            payload = bytes((i * 37) % 256 for i in range(1024))
            (root / "clip.mp4").write_bytes(payload)
            (root / "clip.webm").write_bytes(payload[:256])
            (root / "subs.vtt").write_text(
                "WEBVTT\n\n00:00:00.000 --> 00:00:02.000\nEerst checken — één klik!\n",
                encoding="utf-8",
            )
            (root / "voice.mp3").write_bytes(payload[:128])
            (root / "manifest.json").write_text('{"ok": true}', encoding="utf-8")
            (root / "empty.mp4").write_bytes(b"")
            (root / "games").mkdir()
            (root / "games" / "g1.html").write_text("<h1>G1</h1>", encoding="utf-8")

            with StaticSiteServer(root) as srv:
                # Directory listing HTTP 200 preserved (Trap #3)
                with urllib.request.urlopen(srv.url("games/")) as dir_resp:
                    self.assertEqual(dir_resp.status, 200)
                    self.assertIn("g1.html", dir_resp.read().decode("utf-8"))

                # Media MIME types + Accept-Ranges: bytes + Cache-Control: no-store
                expected_mimes = {
                    "clip.mp4": "video/mp4",
                    "clip.webm": "video/webm",
                    "subs.vtt": "text/vtt; charset=utf-8",
                    "voice.mp3": "audio/mpeg",
                    "manifest.json": "application/json; charset=utf-8",
                }
                for fname, exp_ct in expected_mimes.items():
                    with urllib.request.urlopen(srv.url(fname)) as r:
                        self.assertEqual(r.status, 200)
                        self.assertEqual(r.headers["Content-Type"], exp_ct)
                        self.assertEqual(r.headers["Accept-Ranges"], "bytes")
                        self.assertIn("no-store", r.headers["Cache-Control"])

                srv.clear_request_log()
                self.assertEqual(srv.request_log, [])

                # Valid single ranges (start-end, mid, clamped end, open-ended, suffix, oversized suffix)
                range_cases = [
                    ("bytes=0-99", 0, 99, payload[0:100]),
                    ("bytes=100-199", 100, 199, payload[100:200]),
                    ("bytes=900-9999", 900, 1023, payload[900:1024]),
                    ("bytes=1000-", 1000, 1023, payload[1000:1024]),
                    ("bytes=-50", 974, 1023, payload[974:1024]),
                    ("bytes=-5000", 0, 1023, payload[0:1024]),
                ]
                for hdr, exp_s, exp_e, exp_body in range_cases:
                    with self.subTest(range_header=hdr):
                        req = urllib.request.Request(
                            srv.url("clip.mp4"), headers={"Range": hdr}
                        )
                        with urllib.request.urlopen(req) as resp:
                            self.assertEqual(resp.status, 206)
                            self.assertEqual(resp.headers["Accept-Ranges"], "bytes")
                            self.assertEqual(
                                resp.headers["Content-Range"],
                                f"bytes {exp_s}-{exp_e}/1024",
                            )
                            self.assertEqual(
                                int(resp.headers["Content-Length"]), len(exp_body)
                            )
                            self.assertEqual(resp.read(), exp_body)

                # HEAD parity with Range -> 206, zero body
                head_req = urllib.request.Request(
                    srv.url("clip.mp4"),
                    method="HEAD",
                    headers={"Range": "bytes=0-99"},
                )
                with urllib.request.urlopen(head_req) as hresp:
                    self.assertEqual(hresp.status, 206)
                    self.assertEqual(hresp.headers["Content-Range"], "bytes 0-99/1024")
                    self.assertEqual(hresp.headers["Content-Length"], "100")
                    self.assertEqual(hresp.read(), b"")

                # RFC 9110 §14.2 200 OK fallback on unknown unit & valid multi-range
                for fallback_hdr in ("items=0-5", "bytes=0-10, 20-30"):
                    with self.subTest(fallback=fallback_hdr):
                        req = urllib.request.Request(
                            srv.url("clip.mp4"), headers={"Range": fallback_hdr}
                        )
                        with urllib.request.urlopen(req) as fresp:
                            self.assertEqual(fresp.status, 200)
                            self.assertEqual(fresp.read(), payload)

                # 416 Range Not Satisfiable + Content-Range: bytes */<size> + Content-Length: 0
                for bad_hdr in (
                    "bytes=1024-1050",
                    "bytes=2000-",
                    "bytes=500-100",
                    "bytes=-0",
                    "bytes=abc-def",
                    "bytes=-",
                    "bytes=",
                ):
                    with self.subTest(bad_range=bad_hdr):
                        req = urllib.request.Request(
                            srv.url("clip.mp4"), headers={"Range": bad_hdr}
                        )
                        with self.assertRaises(urllib.error.HTTPError) as exc_ctx:
                            urllib.request.urlopen(req)
                        err = exc_ctx.exception
                        self.assertEqual(err.code, 416)
                        self.assertEqual(err.headers["Content-Range"], "bytes */1024")
                        self.assertEqual(err.headers["Content-Length"], "0")
                        err.close()

                # 0-byte file: GET without Range -> 200; GET with Range -> 416 bytes */0
                with urllib.request.urlopen(srv.url("empty.mp4")) as empty_ok:
                    self.assertEqual(empty_ok.status, 200)
                    self.assertEqual(empty_ok.headers["Content-Length"], "0")
                    self.assertEqual(empty_ok.read(), b"")
                req_empty_range = urllib.request.Request(
                    srv.url("empty.mp4"), headers={"Range": "bytes=0-0"}
                )
                with self.assertRaises(urllib.error.HTTPError) as empty_exc:
                    urllib.request.urlopen(req_empty_range)
                self.assertEqual(empty_exc.exception.code, 416)
                self.assertEqual(empty_exc.exception.headers["Content-Range"], "bytes */0")
                empty_exc.exception.close()

                # Verify request_log recorded 206, 200, and 416 entries cleanly
                statuses_logged = {e["status"] for e in srv.request_log}
                self.assertTrue({200, 206, 416}.issubset(statuses_logged))

        # RFC 9110 DIGIT strict ASCII compliance (reject non-ASCII Unicode digits)
        from tests.e2e.helpers import _parse_byte_range

        for uni_hdr in (
            "bytes=\u0660-\u0665",
            "bytes=\uff10-\uff15",
            "bytes=-\u0665",
            "bytes=\u0660-",
        ):
            with self.subTest(unicode_range=uni_hdr):
                self.assertEqual(_parse_byte_range(uni_hdr, 100), ("unsatisfiable", None))

    def test_r4_constants_meta_westpoort_and_imscc_lesson_media(self) -> None:
        # 1. Constants & selector builders
        self.assertEqual(len(LESSON_PATHS), 20)
        self.assertEqual(LESSON_PATHS[(1, 1)], "lessons/n1-w1-les.html")
        self.assertEqual(LESSON_PATHS[(4, 5)], "lessons/n4-w5-les.html")
        self.assertEqual(len(MEDIA_VIDEO_PATHS), 5)
        self.assertEqual(MEDIA_VIDEO_PATHS[3]["mp4"], "media/w3-uitleg.mp4")
        self.assertEqual(MEDIA_VIDEO_PATHS[3]["webm"], "media/w3-uitleg.webm")
        self.assertEqual(MEDIA_VIDEO_PATHS[3]["vtt"], "media/w3-uitleg.vtt")
        self.assertEqual(NARRATION_MANIFEST_PATH, "assets/audio/narration-manifest.json")
        self.assertEqual(len(VALID_FEATURES), 27)
        self.assertEqual(R4_MIN_TOTAL_TESTS, 28)
        self.assertEqual(R4_TIER_THRESHOLDS, {1: 10, 2: 10, 3: 4, 4: 4})
        self.assertIs(DOM_SELECTORS["docent"], DOM_SELECTORS["teacher"])
        self.assertIn("launch_lesson", DOM_SELECTORS["portal"])
        self.assertIn("embed_target", DOM_SELECTORS["docent"])
        self.assertIn("model3d_stage", DOM_SELECTORS["lesson"])
        self.assertIn("video_player", DOM_SELECTORS["lesson"])
        self.assertEqual(sel_launch_lesson(2, 3), '[data-launch-lesson="n2-w3"]')
        self.assertEqual(sel_lesson_progress(4), '[data-lesson-progress-badge="4"]')
        self.assertEqual(sel_lesson_launch_game(3, 5), '[data-lesson-launch-game="n3-w5"]')
        self.assertEqual(sel_phase_btn(2), '[data-phase-btn="2"]')
        self.assertEqual(sel_phase_panel(5), '[data-phase-panel="5"]')
        self.assertEqual(sel_model3d_step(4), '[data-model3d-step="4"]')
        self.assertEqual(sel_hotspot(1), '[data-hotspot-id="h1"]')

        for bad_call in (
            lambda: sel_launch_lesson(True, 1),  # type: ignore[arg-type]
            lambda: sel_launch_lesson(5, 1),
            lambda: sel_lesson_progress(0),
            lambda: sel_lesson_launch_game(1, 6),
            lambda: sel_phase_btn(0),
            lambda: sel_phase_panel(True),  # type: ignore[arg-type]
            lambda: sel_model3d_step(6),
            lambda: sel_hotspot(0),
        ):
            with self.assertRaises(ValueError):
                bad_call()

        # 2. @e2e_meta F19..F27 acceptance & F00/F28 rejection
        @e2e_meta(tier=1, area="A3", features=("F19", "F21", "F26", "F27"))
        def _r4_fn() -> None:
            pass

        self.assertEqual(_r4_fn._e2e_features, ("F19", "F21", "F26", "F27"))
        for bad_feat in ("F00", "F28", "F99", "F26\n"):
            with self.assertRaises(ValueError):
                e2e_meta(1, "A1", [bad_feat])

        # 3. Zero-Westpoort checks on text (including multiline split), directory (opaque-box pruned), corrupt .imscc, and valid .imscc
        assert_zero_westpoort("ROC van Amsterdam — Alle mbo-colleges", "clean_str")
        for bad_str in (
            "MBO College Westpoort",
            "rocva-west-poort",
            "WEST_POORT",
            "MBO College West\npoort",
            "West\r\npoort",
        ):
            self.assertTrue(find_westpoort_refs(bad_str, "bad"))
            with self.assertRaises(AssertionError):
                assert_zero_westpoort(bad_str, "bad")

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            (tmp / "index.html").write_text("<h1>ROC van Amsterdam</h1>", encoding="utf-8")
            # Excluded meta/source paths must NOT be scanned (opaque-box purity)
            (tmp / "PROJECT.md").write_text("Historical mention: Westpoort", encoding="utf-8")
            (tmp / "src").mkdir()
            (tmp / "src" / "internal.js").write_text("// Westpoort", encoding="utf-8")
            assert_zero_westpoort(tmp)

            # Injecting into public deliverable MUST fail
            (tmp / "lessons").mkdir()
            (tmp / "lessons" / "n1-w1-les.html").write_text("<p>Westpoort</p>", encoding="utf-8")
            with self.assertRaises(AssertionError):
                assert_zero_westpoort(tmp)
            (tmp / "lessons" / "n1-w1-les.html").unlink()

            # Corrupt .imscc containing raw WESTPOORT bytes MUST NOT silently pass
            corrupt_imscc = tmp / "corrupt_wp.imscc"
            corrupt_imscc.write_bytes(b"NOT_A_VALID_ZIP_WESTPOORT_PAYLOAD")
            self.assertTrue(find_westpoort_refs(corrupt_imscc, "corrupt_wp.imscc"))
            with self.assertRaises(AssertionError):
                assert_zero_westpoort(corrupt_imscc, "corrupt_wp.imscc")
            corrupt_imscc.unlink()

            # 4. MP4 faststart box parser (positive & negative)
            import struct as _struct

            good_mp4 = tmp / "fast.mp4"
            good_mp4.write_bytes(
                _struct.pack(">I4s4sI4s", 20, b"ftyp", b"isom", 0, b"isom")
                + _struct.pack(">I4s", 16, b"moov") + b"\x00" * 8
                + _struct.pack(">I4s", 16, b"mdat") + b"\x00" * 8
            )
            fs_ok = inspect_mp4_faststart(good_mp4)
            self.assertTrue(fs_ok["faststart"])
            self.assertLess(fs_ok["moov_offset"], fs_ok["mdat_offset"])

            slow_mp4 = tmp / "slow.mp4"
            slow_mp4.write_bytes(
                _struct.pack(">I4s4sI4s", 20, b"ftyp", b"isom", 0, b"isom")
                + _struct.pack(">I4s", 16, b"mdat") + b"\x00" * 8
                + _struct.pack(">I4s", 16, b"moov") + b"\x00" * 8
            )
            self.assertFalse(inspect_mp4_faststart(slow_mp4)["faststart"])

            # 5. Canvas allowlist media tags + strict Round 4 HTML check
            good_video_html = """<html><head><title>3D & Video</title></head><body>
              <video controls="controls" playsinline="playsinline" preload="metadata" width="854" height="480">
                <source src="$IMS-CC-FILEBASE$/media/w1-uitleg.mp4" type="video/mp4"/>
                <track kind="subtitles" srclang="nl" label="Nederlands" src="$IMS-CC-FILEBASE$/media/w1-uitleg.vtt" default="default"/>
              </video>
              <table><thead><tr><th scope="col">Fase</th></tr></thead><tbody><tr><td><strong>1</strong></td></tr></tbody></table>
              <iframe src="https://meuwsene-rocva.github.io/Cyber-awareness/lessons/n1-w1-les.html?embed=true" title="Les"></iframe>
            </body></html>"""
            v_ok = check_canvas_html_allowlist(good_video_html, "v.html", is_wiki_page=True)
            self.assertTrue(v_ok.ok, f"Valid media HTML failed: {v_ok.issues}")
            self.assertEqual(len(v_ok.video_tags), 1)
            self.assertEqual(len(v_ok.media_srcs), 1)
            self.assertEqual(len(v_ok.track_srcs), 1)
            vs_ok = check_strict_r4_canvas_html(good_video_html, "v.html", is_wiki_page=True)
            self.assertTrue(vs_ok.ok, f"Strict R4 HTML failed: {vs_ok.issues}")

            for label, bad_html, exp_code in (
                ("autoplay", '<body><video controls autoplay></video></body>', "disallowed_html_attr"),
                ("controlslist", '<body><video controls controlslist="nodownload"></video></body>', "disallowed_html_attr"),
                ("video_onplay", '<body><video controls onplay="alert(1)"></video></body>', "disallowed_html_attr"),
                ("source_ftp", '<body><video controls><source src="ftp://bad.example/x.mp4"></video></body>', "invalid_media_src"),
                ("source_srcset_ftp", '<body><video controls><source srcset="ftp://evil.example/x.mp4 1x"></video></body>', "invalid_media_src"),
                ("source_srcset_file", '<body><video controls><source srcset="file:///etc/passwd 2x"></video></body>', "invalid_media_src"),
                ("source_js", '<body><video controls><source src="javascript:alert(1)"></video></body>', "disallowed_url_scheme"),
                ("track_data", '<body><video controls><track src="data:text/vtt,WEBVTT"></video></body>', "disallowed_data_uri"),
            ):
                with self.subTest(media_bad=label):
                    r = check_canvas_html_allowlist(bad_html, label)
                    self.assertFalse(r.ok)
                    self.assertIn(exp_code, r.error_codes)

            for slabel, shtml, scode in (
                ("font_weight", '<body><p style="font-weight: 700;">vet</p></body>', "disallowed_strict_css_property"),
                ("anchor_rel", '<body><a href="https://rocva.nl" rel="noopener">x</a></body>', "disallowed_strict_html_attr"),
                ("iframe_sandbox", '<body><iframe src="https://rocva.nl" sandbox="allow-scripts"></iframe></body>', "disallowed_strict_iframe_sandbox"),
                ("th_no_scope", '<body><table><tr><th>Kop</th></tr></table></body>', "missing_th_scope"),
            ):
                with self.subTest(strict_bad=slabel):
                    sr = check_strict_r4_canvas_html(shtml, slabel)
                    self.assertFalse(sr.ok)
                    self.assertIn(scode, sr.error_codes)

            # 6. Round 4 synthetic IMSCC valid + Trap #1 iframe separation + all 6 R4 mutations
            base_zip = create_synthetic_imscc(tmp / "base.imscc")
            assert_zero_westpoort(base_zip)
            base_rep = inspect_imscc(base_zip)
            self.assertTrue(base_rep.ok)
            self.assertEqual(base_rep.bundled_lessons, [])
            self.assertEqual(base_rep.bundled_media, [])

            r4_zip = create_synthetic_r4_imscc(tmp / "r4_valid.imscc")
            assert_zero_westpoort(r4_zip)
            r4_rep = inspect_imscc(
                r4_zip,
                expected_games={"web_resources/games/n1-w1-phishing.html"},
                expected_lessons={"web_resources/lessons/n1-w1-les.html"},
                expected_media=expected_imscc_media([1]),
            )
            self.assertTrue(r4_rep.ok, f"Valid R4 IMSCC failed:\n{r4_rep.format_errors()}")
            # Trap #1 verification: iframe_srcs has ONLY assignment game iframe; wiki_iframe_srcs has lesson iframe
            self.assertEqual(len(r4_rep.iframe_srcs), 1)
            self.assertIn("/games/n1-w1-phishing.html", r4_rep.iframe_srcs[0][1])
            self.assertEqual(len(r4_rep.wiki_iframe_srcs), 1)
            self.assertIn("/lessons/n1-w1-les.html", r4_rep.wiki_iframe_srcs[0][1])
            self.assertEqual(len(r4_rep.all_iframe_srcs), 2)
            self.assertEqual(len(r4_rep.video_tags), 1)

            # Inventory mismatch checks
            miss_l = inspect_imscc(r4_zip, expected_lessons=expected_imscc_lessons(1))
            self.assertIn("missing_expected_lesson", miss_l.error_codes)
            extra_l = inspect_imscc(r4_zip, expected_lessons=set())
            self.assertIn("unexpected_bundled_lesson", extra_l.error_codes)
            miss_m = inspect_imscc(r4_zip, expected_media=expected_imscc_media())
            self.assertIn("missing_expected_media", miss_m.error_codes)

            r4_mut_codes = {
                "external_cdn_in_lesson": "external_asset_in_lesson",
                "lesson_as_attachment": "lesson_as_attachment",
                "broken_media_filebase_link": "broken_filebase_link",
                "disallowed_video_attr": "disallowed_html_attr",
                "invalid_vtt_header": "invalid_vtt_file",
            }
            self.assertEqual(
                set(SYNTHETIC_R4_IMSCC_MUTATIONS),
                set(r4_mut_codes.keys()) | {"westpoort_in_wiki"},
            )
            for mut, exp_code in r4_mut_codes.items():
                with self.subTest(r4_mutation=mut):
                    mzip = create_synthetic_r4_imscc(tmp / f"r4_{mut}.imscc", mutation=mut)
                    mrep = inspect_imscc(mzip)
                    self.assertFalse(mrep.ok, f"R4 mutation {mut!r} unexpectedly passed")
                    self.assertIn(exp_code, mrep.error_codes)

            wp_zip = create_synthetic_r4_imscc(tmp / "r4_wp.imscc", mutation="westpoort_in_wiki")
            # Trap #2: inspect_imscc does NOT auto-reject westpoort; assert_zero_westpoort DOES!
            self.assertTrue(inspect_imscc(wp_zip).ok)
            with self.assertRaises(AssertionError):
                assert_zero_westpoort(wp_zip)

        self.assertEqual(len(expected_imscc_lessons(None)), 20)
        self.assertEqual(len(expected_imscc_lessons(2)), 5)
        self.assertEqual(len(expected_imscc_media(None)), 15)
        self.assertEqual(len(expected_imscc_media([1, 2])), 6)
        with self.assertRaises(ValueError):
            expected_imscc_lessons(True)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            expected_imscc_media([0])


class TestHarnessPlaywrightBrowserProbes(unittest.TestCase):
    """Live headless Chromium positive & negative self-tests for every browser helper."""

    browser_session: E2EBrowserSession

    @classmethod
    def setUpClass(cls) -> None:
        cls.browser_session = E2EBrowserSession(headless=True).start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.browser_session.stop()

    def test_console_page_errors_and_dual_layer_offline_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "clean.html").write_text(
                """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Clean</title></head>
                <body>
                  <img src="data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='10' height='10'></svg>">
                  <script>
                    const b = new Blob(["ok"], {type: "text/plain"});
                    const u = URL.createObjectURL(b);
                    fetch(u).then(r => r.text()).then(t => { window.__blobOk = t; });
                  </script>
                </body></html>""",
                encoding="utf-8",
            )
            (root / "console_err.html").write_text(
                '<!DOCTYPE html><html><body><script>console.error("BOOM_CONSOLE");</script></body></html>',
                encoding="utf-8",
            )
            (root / "page_err.html").write_text(
                '<!DOCTYPE html><html><body><script>throw new Error("BOOM_PAGE");</script></body></html>',
                encoding="utf-8",
            )
            (root / "external_leak.html").write_text(
                """<!DOCTYPE html><html><body>
                  <img src="https://cdn.example.invalid/pixel.png">
                  <script>
                    fetch("https://api.example.invalid/data").catch(() => {});
                    try { new WebSocket("wss://ws.example.invalid/live"); } catch (_) {}
                  </script>
                </body></html>""",
                encoding="utf-8",
            )

            with StaticSiteServer(root) as srv:
                # 1. Clean page with data: and blob: URLs passes
                with open_page(self.browser_session, srv.url("clean.html")) as ps:
                    ps.page.wait_for_function("() => window.__blobOk === 'ok'")
                    ps.assert_no_runtime_errors()

                # 2. console.error caught & fails assertion
                with open_page(self.browser_session, srv.url("console_err.html")) as ps:
                    self.assertTrue(any("BOOM_CONSOLE" in e for e in ps.console_errors))
                    with self.assertRaises(AssertionError):
                        ps.assert_no_runtime_errors()

                # 3. Uncaught pageerror caught & fails assertion
                with open_page(self.browser_session, srv.url("page_err.html")) as ps:
                    self.assertTrue(any("BOOM_PAGE" in e for e in ps.page_errors))
                    with self.assertRaises(AssertionError):
                        ps.assert_no_runtime_errors()

                # 4. External HTTP img/fetch AND external WebSocket ALL blocked
                with open_page(self.browser_session, srv.url("external_leak.html")) as ps:
                    ps.page.wait_for_timeout(300)
                    joined = " ".join(ps.blocked_external_urls)
                    self.assertIn("cdn.example.invalid", joined)
                    self.assertIn("api.example.invalid", joined)
                    self.assertIn("ws.example.invalid", joined)
                    with self.assertRaises(AssertionError):
                        ps.assert_no_runtime_errors()

                # 5. Reused BrowserContext: sequential cleanup, concurrent per-page isolation,
                #    unblocked sibling non-hijacking, Web Worker blocking, and setup-error page cleanup
                shared_ctx = self.browser_session.new_context()
                try:
                    with open_page(shared_ctx, srv.url("external_leak.html")) as ps1:
                        ps1.page.wait_for_timeout(200)
                        self.assertGreaterEqual(len(ps1.blocked_external_urls), 2)
                    with open_page(shared_ctx, srv.url("clean.html")) as ps2:
                        ps2.page.wait_for_function("() => window.__blobOk === 'ok'")
                        ps2.assert_no_runtime_errors()

                    # Regression #5A: setup error on reused context MUST close created page (zero leaks)
                    pages_before = len(shared_ctx.pages)
                    with self.assertRaises(ValueError):
                        open_page(shared_ctx, srv.url("clean.html"), stub_storage_error="bogus_mode")
                    self.assertEqual(len(shared_ctx.pages), pages_before)

                    # Regression #5B: concurrent open pages attribute blocked URLs ONLY to firing page
                    with open_page(shared_ctx, srv.url("clean.html"), block_external=True) as conc1:
                        with open_page(shared_ctx, srv.url("clean.html"), block_external=True) as conc2:
                            conc1.page.evaluate(
                                '() => fetch("https://only-from-conc1.example.invalid/x").catch(() => {})'
                            )
                            conc1.page.wait_for_timeout(250)
                            self.assertTrue(
                                any("only-from-conc1.example.invalid" in u for u in conc1.blocked_external_urls),
                                f"Expected conc1 to capture its own leak; got conc1={conc1.blocked_external_urls}, conc2={conc2.blocked_external_urls}",
                            )
                            self.assertEqual(conc2.blocked_external_urls, [])

                    # Regression #5C: block_external=True page MUST NOT hijack concurrent block_external=False sibling
                    with open_page(shared_ctx, srv.url("clean.html"), block_external=True) as ps_a:
                        with open_page(shared_ctx, srv.url("clean.html"), block_external=False) as ps_b:
                            ps_b.page.route(
                                "https://sibling-unblocked.example.invalid/**",
                                lambda r: r.fulfill(status=200, body="UNBLOCKED_OK"),
                            )
                            body_b = ps_b.page.evaluate(
                                '() => fetch("https://sibling-unblocked.example.invalid/data").then(r => r.text())'
                            )
                            self.assertEqual(body_b, "UNBLOCKED_OK")
                            self.assertEqual(ps_a.blocked_external_urls, [])

                    # Regression #5D: Web Worker fetch in reused context is STILL blocked
                    (root / "worker_leak.html").write_text(
                        """<!DOCTYPE html><html><body><script>
                          const code = 'fetch("https://worker-leak.example.invalid/w").catch(() => postMessage("done"));';
                          const w = new Worker(URL.createObjectURL(new Blob([code], {type: "text/javascript"})));
                          w.onmessage = () => { window.__workerDone = true; };
                        </script></body></html>""",
                        encoding="utf-8",
                    )
                    with open_page(shared_ctx, srv.url("worker_leak.html"), block_external=True) as ps_w:
                        ps_w.page.wait_for_function("() => window.__workerDone === true", timeout=5000)
                        self.assertTrue(
                            any("worker-leak.example.invalid" in u for u in ps_w.blocked_external_urls),
                            f"Expected Web Worker external fetch to be blocked; got {ps_w.blocked_external_urls}",
                        )
                finally:
                    shared_ctx.close()

    def test_stub_storage_error_getter_and_methods_incl_iframe(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "child.html").write_text(
                """<!DOCTYPE html><html><body><script>
                  window.__probe = (() => {
                    let getterErr = null;
                    let setErr = null;
                    try {
                      const ls = window.localStorage;
                      try { ls.setItem("k", "v"); } catch (e) { setErr = e.name; }
                    } catch (e) {
                      getterErr = e.name;
                    }
                    return { getterErr, setErr };
                  })();
                </script></body></html>""",
                encoding="utf-8",
            )
            (root / "parent.html").write_text(
                """<!DOCTYPE html><html><body>
                  <iframe id="child" src="/child.html"></iframe>
                  <script>
                    window.__probe = (() => {
                      let getterErr = null;
                      const methodErrs = {};
                      try {
                        const ls = window.localStorage;
                        for (const m of ["getItem", "setItem", "removeItem", "clear"]) {
                          try { ls[m]("a", "b"); } catch (e) { methodErrs[m] = e.name; }
                        }
                      } catch (e) {
                        getterErr = e.name;
                      }
                      return { getterErr, methodErrs };
                    })();
                  </script>
                </body></html>""",
                encoding="utf-8",
            )

            with StaticSiteServer(root) as srv:
                # Mode 1: getter throws SecurityError in page AND child iframe
                with open_page(
                    self.browser_session, srv.url("parent.html"), stub_storage_error=True
                ) as ps:
                    parent_res = ps.page.evaluate("() => window.__probe")
                    child_frame = ps.page.frame(url=srv.url("child.html"))
                    self.assertIsNotNone(child_frame)
                    child_res = child_frame.evaluate("() => window.__probe")
                    self.assertEqual(parent_res["getterErr"], "SecurityError")
                    self.assertEqual(child_res["getterErr"], "SecurityError")
                    ps.assert_no_runtime_errors()

                # Mode 2: methods throw SecurityError while getter succeeds in page AND child iframe
                with open_page(
                    self.browser_session, srv.url("parent.html"), stub_storage_error="methods"
                ) as ps:
                    parent_res = ps.page.evaluate("() => window.__probe")
                    child_frame = ps.page.frame(url=srv.url("child.html"))
                    self.assertIsNotNone(child_frame)
                    child_res = child_frame.evaluate("() => window.__probe")
                    self.assertIsNone(parent_res["getterErr"])
                    self.assertEqual(
                        parent_res["methodErrs"],
                        {
                            "getItem": "SecurityError",
                            "setItem": "SecurityError",
                            "removeItem": "SecurityError",
                            "clear": "SecurityError",
                        },
                    )
                    self.assertIsNone(child_res["getterErr"])
                    self.assertEqual(child_res["setErr"], "SecurityError")
                    ps.assert_no_runtime_errors()

    def test_dom_a11y_visual_and_hover_helpers_pass_and_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "good.html").write_text(
                """<!DOCTYPE html>
                <html lang="nl">
                <head>
                  <meta charset="UTF-8">
                  <meta name="viewport" content="width=device-width, initial-scale=1.0">
                  <meta name="description" content="Goede toegankelijke pagina">
                  <title>Goede Pagina</title>
                  <style>
                    body { margin: 0; background: #F4F5F7; color: #1B1918; }
                    header { background: #1B1918; color: #FFFFFF; border-bottom: 4px solid #ED1A3B; padding: 12px; }
                    .btn { min-width: 48px; min-height: 48px; display: inline-flex; align-items: center; padding: 0 16px; }
                    .btn:hover { opacity: 0.9; }
                    .sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; }
                    label.chk { display: inline-flex; align-items: center; min-height: 48px; min-width: 120px; }
                    .tip-box { display: none; }
                    .tip-wrap:hover .tip-box, .tip-wrap:focus-within .tip-box { display: block; }
                  </style>
                </head>
                <body>
                  <a class="sr-only" href="#main">Ga naar inhoud</a>
                  <header><h1>Cyber Awareness</h1></header>
                  <main id="main">
                    <p>Meer informatie op <a href="#info">deze uitleg</a>.</p>
                    <button class="btn" type="button">Actie</button>
                    <button style="display:none; width:10px; height:10px;" type="button">Verborgen</button>
                    <label class="chk"><input type="checkbox"> Akkoord</label>
                    <div class="tip-wrap" tabindex="0">Info <span class="tip-box">Toegankelijke tip</span></div>
                    <svg xmlns="http://www.w3.org/2000/svg" width="220" height="120" viewBox="0 0 220 120">
                      <rect x="2" y="2" width="216" height="116" fill="#FFFFFF" stroke="#DCE2EA"/>
                      <rect x="10" y="10" width="200" height="24" fill="#ED1A3B"/>
                      <circle cx="40" cy="70" r="18" fill="#1B1918"/>
                      <line x1="70" y1="70" x2="190" y2="70" stroke="#2B3440" stroke-width="4"/>
                      <path d="M30 70 L38 78 L50 64" stroke="#FFFFFF" fill="none" stroke-width="3"/>
                      <polygon points="180,55 200,70 180,85" fill="#ED1A3B"/>
                    </svg>
                  </main>
                </body></html>""",
                encoding="utf-8",
            )
            (root / "bad_doc.html").write_text(
                '<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><title></title></head>'
                "<body><h1>One</h1><h1>Two</h1></body></html>",
                encoding="utf-8",
            )
            (root / "bad_layout.html").write_text(
                """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <meta name="description" content="Bad"><title>Bad</title>
                <style>body { background: #10002B; color: #E0AAFF; } .wide { width: 2200px; height: 20px; } .tiny { width: 24px; height: 24px; padding: 0; }</style>
                </head><body><header><h1>Bad</h1></header><main>
                  <div class="wide">overflow</div>
                  <button class="tiny" type="button">x</button>
                  <svg width="100" height="100"></svg>
                </main></body></html>""",
                encoding="utf-8",
            )
            (root / "bad_mcq.html").write_text(
                """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>MCQ</title></head>
                <body><main data-game-root>
                  <canvas id="blank" width="220" height="100"></canvas>
                  <input type="radio" name="q" value="a"> A
                  <input type="radio" name="q" value="b"> B
                </main></body></html>""",
                encoding="utf-8",
            )
            (root / "bad_hover.html").write_text(
                """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Hover</title>
                <style>.secret { display: none; } .card:hover .secret { display: block; }</style>
                </head><body><main>
                  <div class="card">Hover <span class="secret">Geheim domein</span></div>
                  <span title="https://phishing-bank.example/inlog">Klik hier</span>
                </main></body></html>""",
                encoding="utf-8",
            )

            with StaticSiteServer(root) as srv:
                # Positive checks on desktop & iPad
                with open_page(self.browser_session, srv.url("good.html"), viewport=VIEWPORT_DESKTOP) as ps:
                    assert_html_document_contract(ps.page)
                    assert_no_horizontal_overflow(ps.page)
                    assert_min_touch_targets(ps.page)
                    assert_rocva_palette_present(ps.page)
                    assert_has_rich_graphics(ps.page)
                    assert_no_hover_only_clues(ps.page)
                    ps.assert_no_runtime_errors()

                with open_page(
                    self.browser_session, srv.url("good.html"), viewport=VIEWPORT_IPAD, has_touch=True
                ) as ps:
                    assert_no_horizontal_overflow(ps.page)
                    assert_min_touch_targets(ps.page)

                # Negative checks
                with open_page(self.browser_session, srv.url("bad_doc.html")) as ps:
                    with self.assertRaises(AssertionError):
                        assert_html_document_contract(ps.page)

                with open_page(self.browser_session, srv.url("bad_layout.html")) as ps:
                    with self.assertRaises(AssertionError):
                        assert_no_horizontal_overflow(ps.page)
                    with self.assertRaises(AssertionError):
                        assert_min_touch_targets(ps.page)
                    with self.assertRaises(AssertionError):
                        assert_rocva_palette_present(ps.page)
                    with self.assertRaises(AssertionError):
                        assert_has_rich_graphics(ps.page)

                with open_page(self.browser_session, srv.url("bad_mcq.html")) as ps:
                    with self.assertRaises(AssertionError):
                        assert_practical_simulation_graphics(ps.page, week=2, level=1)

                with open_page(self.browser_session, srv.url("bad_hover.html")) as ps:
                    with self.assertRaises(AssertionError):
                        assert_no_hover_only_clues(ps.page)

                # Regression #2, #4, #11 & R3: Hover precision (scoped DOM & decorative empty pseudo), rich graphics, clip-path sr-only
                (root / "good_hover_and_sr.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Hover &amp; SR</title>
                    <style>
                      .week-card .arrow { opacity: 0.7; }
                      .week-card:hover .arrow { opacity: 1; }
                      .week-card .icon { opacity: 0.7; }
                      .week-card:hover .icon { opacity: 1; }
                      .week-card span { opacity: 0.75; }
                      .week-card:hover span { opacity: 1; }
                      .btn .lbl { opacity: 1; }
                      .btn:hover .lbl { opacity: 0.85; }
                      .nav-link { position: relative; min-width: 48px; min-height: 48px; display: inline-flex; align-items: center; }
                      .nav-link::after { content: ""; position: absolute; bottom: 0; left: 0; width: 100%; height: 2px; background: #ED1A3B; opacity: 0; }
                      .nav-link:hover::after { opacity: 1; }
                      .nav-link:focus-visible { outline: 2px solid #ED1A3B; }
                      .acc-tip:hover::after, .acc-tip:focus::after { content: attr(data-tooltip); display: block; }
                      .sr-clip-path { position: absolute; clip-path: inset(50%); white-space: nowrap; }
                      .sr-clip-rect { position: absolute; clip: rect(0px, 0px, 0px, 0px); }
                      .btn { min-width: 48px; min-height: 48px; }
                    </style></head><body><main>
                      <a class="sr-clip-path" href="#main">Ga naar inhoud (clip-path)</a>
                      <a class="sr-clip-rect" href="#main">Ga naar inhoud (clip)</a>
                      <iframe src="about:blank" title="Praktijkgame Week 1: Phishing" width="400" height="200"></iframe>
                      <a class="nav-link" href="#week1">Week 1</a>
                      <div class="week-card"><span class="arrow">→</span><span class="icon">★</span><span>Start</span></div>
                      <div data-certificate-panel><span class="icon" style="display:none">✓</span></div>
                      <span hidden>Verborgen melding</span>
                      <button class="btn" type="button"><span class="lbl">Start</span></button>
                      <span class="acc-tip" tabindex="0" data-tooltip="Toegankelijke tip">Info</span>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                (root / "bad_hover_opacity.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Hover Opacity</title>
                    <style>.secret { opacity: 0; } .card:hover .secret { opacity: 1; }</style>
                    </head><body><main>
                      <div class="card">Hover <span class="secret">Geheim domein</span></div>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                (root / "bad_hover_pseudo_after.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Pseudo After</title>
                    <style>[data-tooltip]:hover::after { content: attr(data-tooltip); display: block; opacity: 1; }</style>
                    </head><body><main>
                      <span data-tooltip="https://evil.nl/login">Hover me</span>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                (root / "bad_hover_pseudo_before.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Pseudo Before</title>
                    <style>.tip::before { content: "https://evil.nl"; opacity: 0; visibility: hidden; }
                           .tip:hover::before { opacity: 1; visibility: visible; }</style>
                    </head><body><main>
                      <span class="tip">Hover me</span>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                (root / "bad_hover_pseudo_single_colon.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Pseudo Single Colon</title>
                    <style>.tip:hover:after { content: attr(data-tooltip); display: block; }</style>
                    </head><body><main>
                      <span class="tip" data-tooltip="https://evil.nl">Hover me</span>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                (root / "bad_hover_pseudo_opacity_only.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Pseudo Opacity</title>
                    <style>.tip::before { opacity: 0; } .tip:hover::before { opacity: 1; }</style>
                    </head><body><main>
                      <span class="tip">Hover me</span>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                (root / "bad_hover_inline_secret.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Inline Hidden Target</title>
                    <style>.card:hover .inline-secret { display: block !important; }</style>
                    </head><body><main>
                      <div class="card">Hover <span class="inline-secret" style="display:none">https://evil.nl</span></div>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                (root / "bad_hover_pseudo_empty_to_attr.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Pseudo Empty To Attr</title>
                    <style>
                      .nav-link::after { content: ""; opacity: 0; }
                      .nav-link:hover::after { content: attr(data-tip); opacity: 1; }
                    </style>
                    </head><body><main>
                      <a class="nav-link" href="#x" data-tip="https://evil.nl">Week 1</a>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                (root / "bad_gfx_opacity_canvas.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Op0 Canvas</title></head>
                    <body><main><canvas id="c" style="opacity:0" width="300" height="150"></canvas>
                    <script>
                      const ctx = document.getElementById("c").getContext("2d");
                      ctx.fillStyle = "#1B1918"; ctx.fillRect(0, 0, 300, 150);
                      ctx.fillStyle = "#ED1A3B"; ctx.fillRect(10, 10, 100, 40);
                      ctx.fillStyle = "#FFFFFF"; ctx.fillRect(10, 60, 100, 40);
                    </script></main></body></html>""",
                    encoding="utf-8",
                )
                (root / "bad_gfx_opacity_svg.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Op0 SVG</title></head>
                    <body><main>
                      <svg style="opacity:0" width="300" height="200">
                        <rect x="0" y="0" width="300" height="200" fill="#FFF"/>
                        <rect x="10" y="10" width="80" height="40" fill="#ED1A3B"/>
                        <circle cx="150" cy="100" r="30" fill="#1B1918"/>
                        <line x1="10" y1="180" x2="290" y2="180" stroke="#1B1918" stroke-width="4"/>
                        <path d="M10 90 L50 120 L90 90" stroke="#ED1A3B" fill="none"/>
                        <polygon points="200,40 240,80 200,120" fill="#ED1A3B"/>
                      </svg>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                (root / "bad_gfx_ancestor_opacity_svg.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Anc Op0 SVG</title></head>
                    <body><main><div style="opacity:0">
                      <svg width="300" height="200">
                        <rect x="0" y="0" width="300" height="200" fill="#FFF"/>
                        <rect x="10" y="10" width="80" height="40" fill="#ED1A3B"/>
                        <circle cx="150" cy="100" r="30" fill="#1B1918"/>
                        <line x1="10" y1="180" x2="290" y2="180" stroke="#1B1918" stroke-width="4"/>
                        <path d="M10 90 L50 120 L90 90" stroke="#ED1A3B" fill="none"/>
                        <polygon points="200,40 240,80 200,120" fill="#ED1A3B"/>
                      </svg>
                    </div></main></body></html>""",
                    encoding="utf-8",
                )
                (root / "bad_gfx_zero_size_svg.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Zero SVG</title></head>
                    <body><main>
                      <svg width="300" height="200">
                        <path d=""/><path d=""/><path d=""/>
                        <rect width="0" height="0"/><rect width="0" height="0"/>
                        <text></text><text></text><text></text>
                      </svg>
                    </main></body></html>""",
                    encoding="utf-8",
                )

                with open_page(self.browser_session, srv.url("good_hover_and_sr.html")) as ps:
                    assert_no_hover_only_clues(ps.page)
                    assert_min_touch_targets(ps.page)

                for bad_hover_file in (
                    "bad_hover_opacity.html",
                    "bad_hover_pseudo_after.html",
                    "bad_hover_pseudo_before.html",
                    "bad_hover_pseudo_single_colon.html",
                    "bad_hover_pseudo_opacity_only.html",
                    "bad_hover_inline_secret.html",
                    "bad_hover_pseudo_empty_to_attr.html",
                ):
                    with self.subTest(bad_hover=bad_hover_file):
                        with open_page(self.browser_session, srv.url(bad_hover_file)) as ps:
                            with self.assertRaises(AssertionError):
                                assert_no_hover_only_clues(ps.page)

                for bad_gfx_file in (
                    "bad_gfx_opacity_canvas.html",
                    "bad_gfx_opacity_svg.html",
                    "bad_gfx_ancestor_opacity_svg.html",
                    "bad_gfx_zero_size_svg.html",
                ):
                    with self.subTest(bad_gfx=bad_gfx_file):
                        with open_page(self.browser_session, srv.url(bad_gfx_file)) as ps:
                            with self.assertRaises(AssertionError):
                                assert_has_rich_graphics(ps.page)

    def test_game_interaction_certificate_and_four_level_differentiation_probes(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            levels_data = {
                1: (
                    "1F / A2-B1",
                    True,
                    True,
                    99,
                    "Kijk naar het pakket sms bericht. Check eerst de link. Klik niet zomaar.",
                    "Uitleg: Eerst checken, dan klikken. Belastingdienst sms fraude.",
                    '[{"id":"n1-sms","channel":"sms"}]',
                ),
                2: (
                    "2F / MBO Raad A",
                    True,
                    False,
                    3,
                    "Controleer de QR code op de poster en bekijk het afzenderadres in je zakelijke inbox.",
                    "Uitleg quishing en smishing op stage. Controleer altijd het echte domein.",
                    '[{"id":"n2-qr","channel":"qr"},{"id":"n2-mail","channel":"email"}]',
                ),
                3: (
                    "2F-BPV / MBO Raad B",
                    True,
                    False,
                    1,
                    "Deze AI gegenereerde e-mail bevat geen enkele spelfout en misbruikt social engineering aan de balie.",
                    "Uitleg AI phishing zonder spelfouten en manipulatie op de werkvloer.",
                    '[{"id":"n3-ai","channel":"ai-mail"},{"id":"n3-desk","channel":"physical"}]',
                ),
                4: (
                    "3F / MBO Raad B-C",
                    False,
                    False,
                    0,
                    "Analyseer SMTP headers inclusief SPF, DKIM, DMARC en Return-Path voor CEO-fraude zoals bij Pathé en Bol.com.",
                    "Coach je collega op verificatieprotocollen en financiële autorisatie bij CEO-fraude.",
                    '[{"id":"n4-smtp","channel":"headers"},{"id":"n4-ceo","channel":"ceo-fraude"}]',
                ),
            }
            for lvl, cfg in levels_data.items():
                (root / f"n{lvl}_diff.html").write_text(
                    _build_synthetic_game_html(
                        level=lvl,
                        week=1,
                        taalniveau=cfg[0],
                        hints_enabled=cfg[1],
                        read_aloud=cfg[2],
                        max_hints=cfg[3],
                        stage_prose=cfg[4],
                        extra_explanation=cfg[5],
                        tasks_json=cfg[6],
                    ),
                    encoding="utf-8",
                )
                # Cloned fixture differing ONLY in level number (must FAIL differentiation!)
                (root / f"n{lvl}_clone.html").write_text(
                    _build_synthetic_game_html(level=lvl, week=1),
                    encoding="utf-8",
                )

            with StaticSiteServer(root) as srv:
                # 1. Full game shell, practical graphics, live interaction, reset & 79%/80% certificate
                with open_page(self.browser_session, srv.url("n1_diff.html")) as ps:
                    assert_game_shell_contract(ps.page, expected_level=1, expected_week=1)
                    assert_practical_simulation_graphics(ps.page, week=1, level=1)
                    summary = exercise_game_interactions(ps.page, week=1, min_mutations=1, test_reset=True)
                    self.assertGreaterEqual(summary["mutations"], 1)
                    self.assertIn("Belastingdienst", summary["explanation_text"])

                    # Boundary 79% MUST remain locked (form_visible & cert_controls_visible False)
                    res_79 = probe_certificate_contract(
                        ps.page, level=1, week=1, score=79, student_name="Sanne de Vries"
                    )
                    self.assertFalse(res_79["unlocked"])
                    self.assertFalse(res_79["form_visible"])
                    self.assertFalse(res_79["cert_controls_visible"])
                    self.assertEqual(res_79["code"], "")

                    # Boundary 80% with whitespace-only name MUST stay locked even though form is visible
                    res_80_empty = probe_certificate_contract(
                        ps.page, level=1, week=1, score=80, student_name="   "
                    )
                    self.assertTrue(res_80_empty["form_visible"])
                    self.assertEqual(res_80_empty["code"], "")
                    self.assertFalse(res_80_empty["unlocked"])

                    # Boundary 80% MUST unlock and match Python FNV-1a reference
                    res_80 = probe_certificate_contract(
                        ps.page, level=1, week=1, score=80, student_name="Sanne de Vries"
                    )
                    self.assertTrue(res_80["unlocked"])
                    self.assertTrue(res_80["form_visible"])
                    self.assertTrue(res_80["cert_controls_visible"])
                    self.assertEqual(res_80["code"], "ROCVA-N1-W1-80-87E7")
                    self.assertTrue(res_80["has_svg_preview"])
                    self.assertTrue(res_80["print_visible"])
                    self.assertTrue(res_80["download_visible"])
                    self.assertFalse(res_80["has_script_injection"])
                    ps.assert_no_runtime_errors()

                # Regression #1: Buggy 75%-threshold game at score=79 MUST surface unlocked=True, form_visible=True & code
                buggy75_html = _build_synthetic_game_html(level=1, week=1).replace(
                    "if (opts.score < (opts.passThreshold || 80)) {",
                    "if (opts.score < 75) {",
                )
                (root / "buggy75.html").write_text(buggy75_html, encoding="utf-8")
                with open_page(self.browser_session, srv.url("buggy75.html")) as ps:
                    res_buggy = probe_certificate_contract(
                        ps.page, level=1, week=1, score=79, student_name="Sanne de Vries"
                    )
                    self.assertTrue(res_buggy["unlocked"])
                    self.assertTrue(res_buggy["form_visible"])
                    self.assertTrue(res_buggy["cert_controls_visible"])
                    self.assertTrue(
                        res_buggy["code"].startswith("ROCVA-N1-W1-79-"),
                        f"Expected buggy 75% fixture to emit 79% code; got {res_buggy['code']!r}",
                    )

                # Regression #5E: open_explanation_drawer() idempotent on <details><summary> AND special-char aria-controls ID
                (root / "details_drawer.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Details Drawer</title></head>
                    <body><main>
                      <details id="exp-details">
                        <summary data-explanation-toggle>Uitleg &amp; echte gebeurtenissen</summary>
                        <p>Uitgebreide uitleg over phishing, de Belastingdienst en Universiteit Maastricht voor studenten.</p>
                      </details>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                (root / "special_id_drawer.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Special ID</title></head>
                    <body><main>
                      <button type="button" data-explanation-toggle aria-expanded="false" aria-controls="drawer:v1.0">Uitleg</button>
                      <section id="drawer:v1.0" hidden>
                        <p>Uitleg via speciaal ID met dubbele punt en punt: Belastingdienst en Pathé CEO-fraude.</p>
                      </section>
                      <script>
                        const b = document.querySelector("[data-explanation-toggle]");
                        const d = document.getElementById("drawer:v1.0");
                        b.addEventListener("click", () => {
                          const open = d.hidden;
                          d.hidden = !open;
                          b.setAttribute("aria-expanded", String(open));
                        });
                      </script>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                with open_page(self.browser_session, srv.url("details_drawer.html")) as ps:
                    t1 = open_explanation_drawer(ps.page)
                    t2 = open_explanation_drawer(ps.page)
                    self.assertIn("Belastingdienst", t1)
                    self.assertIn("Belastingdienst", t2)
                with open_page(self.browser_session, srv.url("special_id_drawer.html")) as ps:
                    ts1 = open_explanation_drawer(ps.page)
                    ts2 = open_explanation_drawer(ps.page)
                    self.assertIn("Pathé", ts1)
                    self.assertIn("Pathé", ts2)

                # Regression R3: <button data-explanation-toggle aria-expanded="false"> inside an unrelated <details open>
                (root / "btn_in_open_details.html").write_text(
                    """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Button In Open Details</title></head>
                    <body><main>
                      <details open>
                        <summary>Hoofdstuk</summary>
                        <button type="button" data-explanation-toggle aria-expanded="false" aria-controls="exp-hof">Uitleg</button>
                        <section id="exp-hof" hidden>
                          <p>Praktische uitleg over Hof van Twente en sterke wachtwoorden voor alle mbo-studenten.</p>
                        </section>
                      </details>
                      <script>
                        const b = document.querySelector("[data-explanation-toggle]");
                        const d = document.getElementById("exp-hof");
                        b.addEventListener("click", () => {
                          const open = d.hidden;
                          d.hidden = !open;
                          b.setAttribute("aria-expanded", String(open));
                        });
                      </script>
                    </main></body></html>""",
                    encoding="utf-8",
                )
                with open_page(self.browser_session, srv.url("btn_in_open_details.html")) as ps:
                    tb1 = open_explanation_drawer(ps.page)
                    tb2 = open_explanation_drawer(ps.page)
                    self.assertIn("Hof van Twente", tb1)
                    self.assertIn("Hof van Twente", tb2)

                # 2. Genuinely differentiated N1..N4 PASSES assert_four_level_differentiation
                fps_good: dict[int, dict] = {}
                for lvl in LEVELS:
                    with open_page(self.browser_session, srv.url(f"n{lvl}_diff.html")) as ps:
                        fps_good[lvl] = collect_level_fingerprint(ps.page, lvl, 1)
                diff_report = assert_four_level_differentiation(1, fps_good)
                self.assertLess(diff_report["n1_n4_jaccard"], 0.75)

                # 3. Cloned N1..N4 FAILS assert_four_level_differentiation
                fps_clone: dict[int, dict] = {}
                for lvl in LEVELS:
                    with open_page(self.browser_session, srv.url(f"n{lvl}_clone.html")) as ps:
                        fps_clone[lvl] = collect_level_fingerprint(ps.page, lvl, 1)
                with self.assertRaises(AssertionError):
                    assert_four_level_differentiation(1, fps_clone)

    def test_probe_3d_stage_and_video_studio_pass_and_fail(self) -> None:
        good_3d_html = """<!DOCTYPE html>
        <html lang="nl"><head><meta charset="UTF-8"><title>3D Stage SelfTest</title>
        <style>
          body { margin: 0; background: #F4F5F7; color: #1B1918; font-family: system-ui, sans-serif; }
          [data-model3d-stage] { position: relative; width: 640px; min-height: 360px; margin: 16px; border: 1px solid #DCE2EA; background: #FFFFFF; }
          [data-model3d-canvas] { display: block; width: 640px; height: 360px; }
          [data-model3d-hotspots] { position: absolute; left: 0; top: 0; width: 640px; height: 360px; pointer-events: none; }
          [data-hotspot-id] { position: absolute; width: 46px; height: 46px; pointer-events: auto; background: #C8102E; color: #FFF; border: 0; border-radius: 50%; }
          button { min-width: 46px; min-height: 46px; }
        </style></head><body><main>
          <section data-model3d-stage data-model3d-renderer="webgl" data-model3d-yaw="0" data-model3d-pitch="0.2" data-model3d-zoom="1.0" data-model3d-active-step="1" tabindex="0">
            <canvas data-model3d-canvas width="640" height="360" tabindex="0"></canvas>
            <div data-model3d-hotspots>
              <button type="button" data-hotspot-id="h1" style="left:20px;top:20px;">1</button>
              <button type="button" data-hotspot-id="h2" style="left:140px;top:60px;">2</button>
              <button type="button" data-hotspot-id="h3" style="left:260px;top:120px;">3</button>
              <button type="button" data-hotspot-id="h4" style="left:380px;top:80px;">4</button>
              <button type="button" data-hotspot-id="h5" style="left:500px;top:200px;">5</button>
            </div>
            <button type="button" data-model3d-zoom="in">Zoom +</button>
            <div data-model3d-callout>Stap 1: Controleer de afzender.</div>
          </section>
          <div>
            <button type="button" data-model3d-step="1">Stap 1</button>
            <button type="button" data-model3d-step="2">Stap 2</button>
            <button type="button" data-model3d-step="3">Stap 3</button>
            <button type="button" data-model3d-step="4">Stap 4</button>
            <button type="button" data-model3d-step="5">Stap 5</button>
          </div>
          <script>
            const stage = document.querySelector('[data-model3d-stage]');
            const canvas = document.querySelector('[data-model3d-canvas]');
            const callout = document.querySelector('[data-model3d-callout]');
            const steps = [
              'Stap 1: Controleer de afzender.',
              'Stap 2: Inspecteer de link zonder te klikken.',
              'Stap 3: Let op kunstmatige spoed.',
              'Stap 4: Verifieer via officieel kanaal.',
              'Stap 5: Meld bij Fraudehelpdesk.',
            ];
            let yaw = 0, pitch = 0.2, zoom = 1.0, active = 1;
            const force2d = location.search.includes('renderer=2d');
            const gl = force2d ? null : (canvas.getContext('webgl', { preserveDrawingBuffer: true }) || canvas.getContext('experimental-webgl', { preserveDrawingBuffer: true }));
            const ctx2d = gl ? null : canvas.getContext('2d');
            stage.setAttribute('data-model3d-renderer', gl ? 'webgl' : 'canvas2d');

            function render() {
              stage.setAttribute('data-model3d-yaw', yaw.toFixed(3));
              stage.setAttribute('data-model3d-pitch', pitch.toFixed(3));
              stage.setAttribute('data-model3d-zoom', zoom.toFixed(3));
              stage.setAttribute('data-model3d-active-step', String(active));
              callout.textContent = steps[active - 1];
              if (gl) {
                gl.viewport(0, 0, canvas.width, canvas.height);
                gl.enable(gl.SCISSOR_TEST);
                gl.scissor(0, 0, canvas.width, canvas.height);
                gl.clearColor(0.96, 0.96, 0.97, 1.0);
                gl.clear(gl.COLOR_BUFFER_BIT);
                const sx = Math.max(0, Math.min(480, Math.round(180 + yaw * 80 + active * 25)));
                const sy = Math.max(0, Math.min(220, Math.round(90 + pitch * 50)));
                gl.scissor(sx, sy, 140, 120);
                gl.clearColor(0.93, 0.10, 0.23, 1.0);
                gl.clear(gl.COLOR_BUFFER_BIT);
                gl.scissor((sx + 70) % 500, (sy + 40) % 240, 100, 90);
                gl.clearColor(0.11, 0.10, 0.09, 1.0);
                gl.clear(gl.COLOR_BUFFER_BIT);
                gl.disable(gl.SCISSOR_TEST);
              } else if (ctx2d) {
                ctx2d.fillStyle = '#F4F5F7';
                ctx2d.fillRect(0, 0, canvas.width, canvas.height);
                const x = Math.max(10, Math.min(480, 180 + yaw * 80 + active * 25));
                const y = Math.max(10, Math.min(220, 90 + pitch * 50));
                ctx2d.fillStyle = '#ED1A3B';
                ctx2d.fillRect(x, y, 140 * zoom, 120 * zoom);
                ctx2d.fillStyle = '#1B1918';
                ctx2d.fillRect((x + 80) % 520, (y + 40) % 240, 90, 80);
              }
            }
            let dragging = false, lx = 0, ly = 0;
            canvas.addEventListener('mousedown', (e) => { dragging = true; lx = e.clientX; ly = e.clientY; });
            window.addEventListener('mousemove', (e) => {
              if (!dragging) return;
              yaw += (e.clientX - lx) * 0.01;
              pitch += (e.clientY - ly) * 0.01;
              lx = e.clientX; ly = e.clientY;
              render();
            });
            window.addEventListener('mouseup', () => { dragging = false; });
            document.querySelector('[data-model3d-zoom]').addEventListener('click', () => { zoom += 0.2; render(); });
            document.querySelectorAll('[data-hotspot-id]').forEach((b, i) => b.addEventListener('click', () => { active = i + 1; yaw += 0.3; render(); }));
            document.querySelectorAll('[data-model3d-step]').forEach((b, i) => b.addEventListener('click', () => { active = i + 1; yaw += 0.25; render(); }));
            stage.addEventListener('keydown', (e) => {
              if (e.key === 'ArrowRight') { yaw += 0.2; render(); }
              else if (e.key === 'ArrowLeft') { yaw -= 0.2; render(); }
              else if (e.key === '+') { zoom += 0.15; render(); }
              else if (e.key === 'r' || e.key === 'R') { yaw = 0; pitch = 0.2; zoom = 1.0; render(); }
              else if (['1','2','3','4','5'].includes(e.key)) { active = Number(e.key); render(); }
            });
            render();
          </script>
        </main></body></html>"""

        bad_3d_html = """<!DOCTYPE html>
        <html lang="nl"><head><meta charset="UTF-8"><title>Blank 3D</title></head><body><main>
          <section data-model3d-stage data-model3d-renderer="webgl" data-model3d-yaw="0" data-model3d-pitch="0" data-model3d-zoom="1" data-model3d-active-step="1" style="position:relative;width:400px;height:200px;">
            <canvas data-model3d-canvas width="400" height="200"></canvas>
            <div data-model3d-hotspots>
              <button type="button" data-hotspot-id="h1" style="position:absolute;left:900px;top:0;width:16px;height:16px;">1</button>
            </div>
            <div data-model3d-callout>Statisch</div>
          </section>
          <script>document.querySelector('canvas').getContext('2d');</script>
        </main></body></html>"""

        good_studio_html = """<!DOCTYPE html>
        <html lang="nl"><head><meta charset="UTF-8"><title>Video Studio SelfTest</title>
        <style>
          body { margin: 0; background: #F4F5F7; color: #1B1918; font-family: system-ui, sans-serif; }
          [data-video-canvas] { display: block; width: 640px; height: 360px; }
          button, select { min-width: 46px; min-height: 46px; }
        </style></head><body><main>
          <section data-video-player>
            <canvas data-video-canvas width="640" height="360"></canvas>
            <div data-video-captions>Scène 1: Herken de valse afzender.</div>
            <span data-voice-source-badge data-voice-source="captions-only">Ondertiteling actief</span>
            <div>
              <button type="button" data-video-play aria-pressed="false">Afspelen</button>
              <button type="button" data-video-prev>Vorige</button>
              <button type="button" data-video-next>Volgende</button>
              <input type="range" data-video-scrubber min="0" max="100" value="0">
              <select data-video-speed><option value="1">1x</option><option value="1.25">1.25x</option></select>
              <button type="button" data-video-captions-toggle>Ondertiteling</button>
              <button type="button" data-video-transcript-toggle aria-expanded="false">Transcript</button>
            </div>
            <div id="tr" hidden>Volledige uitgeschreven Nederlandse tekst over phishing.</div>
          </section>
          <script>
            const c = document.querySelector('[data-video-canvas]');
            const ctx = c.getContext('2d');
            const cap = document.querySelector('[data-video-captions]');
            const playBtn = document.querySelector('[data-video-play]');
            const scrub = document.querySelector('[data-video-scrubber]');
            const tr = document.getElementById('tr');
            const scenes = [
              { bg: '#F4F5F7', fg: '#ED1A3B', accent: '#1B1918', text: 'Scène 1: Herken de valse afzender.' },
              { bg: '#FFFFFF', fg: '#1D4ED8', accent: '#ED1A3B', text: 'Scène 2: Controleer het domein.' },
              { bg: '#FEF1F3', fg: '#0D8A52', accent: '#1B1918', text: 'Scène 3: Bel via het bekende nummer.' },
              { bg: '#F4F5F7', fg: '#B45309', accent: '#1B1918', text: 'Scène 4: Meld fraude direct.' },
            ];
            let idx = 0, playing = false, tick = 0, timer = null;
            function draw() {
              const s = scenes[idx];
              ctx.fillStyle = s.bg; ctx.fillRect(0, 0, c.width, c.height);
              ctx.fillStyle = s.fg; ctx.fillRect(40 + (tick * 12) % 300, 60, 220, 140);
              ctx.fillStyle = s.accent; ctx.fillRect(320, 180, 180, 100);
              cap.textContent = s.text;
            }
            playBtn.addEventListener('click', () => {
              playing = !playing;
              playBtn.setAttribute('aria-pressed', String(playing));
              playBtn.textContent = playing ? 'Pauzeer' : 'Afspelen';
              if (playing) {
                timer = setInterval(() => { tick += 1; scrub.value = String((tick * 5) % 100); draw(); }, 60);
              } else if (timer) { clearInterval(timer); timer = null; }
            });
            document.querySelector('[data-video-next]').addEventListener('click', () => { idx = (idx + 1) % scenes.length; draw(); });
            document.querySelector('[data-video-prev]').addEventListener('click', () => { idx = (idx + scenes.length - 1) % scenes.length; draw(); });
            scrub.addEventListener('input', () => { tick = Number(scrub.value); draw(); });
            document.querySelector('[data-video-captions-toggle]').addEventListener('click', () => { cap.hidden = !cap.hidden; });
            document.querySelector('[data-video-transcript-toggle]').addEventListener('click', (e) => {
              tr.hidden = !tr.hidden;
              e.currentTarget.setAttribute('aria-expanded', String(!tr.hidden));
            });
            draw();
          </script>
        </main></body></html>"""

        bad_studio_html = """<!DOCTYPE html>
        <html lang="nl"><head><meta charset="UTF-8"><title>Blank Studio</title></head><body><main>
          <section data-video-player>
            <canvas data-video-canvas width="320" height="180"></canvas>
            <div data-video-captions>Statisch</div>
            <span data-voice-source-badge data-voice-source="captions-only">Tekst</span>
            <button type="button" data-video-next>Volgende</button>
          </section>
          <p>Verboden merknaam: Westpoort</p>
        </main></body></html>"""

        preserve_false_raf_html = good_3d_html.replace(
            "preserveDrawingBuffer: true", "preserveDrawingBuffer: false"
        ).replace(
            "            render();\n          </script>",
            "            function _rafLoop() { render(); requestAnimationFrame(_rafLoop); }\n            _rafLoop();\n          </script>",
        )

        hidden_hotspot_3d_html = good_3d_html.replace(
            '<button type="button" data-hotspot-id="h5" style="left:500px;top:200px;">5</button>',
            '<button type="button" data-hotspot-id="h5" style="display:none;left:999px;top:999px;width:10px;height:10px;">5</button>',
        )

        missing_tabindex_3d_html = good_3d_html.replace(' tabindex="0"', "")

        range_zoom_center_hs_3d_html = (
            good_3d_html.replace(
                '<button type="button" data-hotspot-id="h3" style="left:260px;top:120px;">3</button>',
                '<button type="button" data-hotspot-id="h3" style="left:297px;top:157px;">3</button>',
            )
            .replace(
                '<button type="button" data-model3d-zoom="in">Zoom +</button>',
                '<input type="range" data-model3d-zoom min="0.5" max="2.0" step="0.1" value="1.0">',
            )
            .replace(
                "document.querySelector('[data-model3d-zoom]').addEventListener('click', () => { zoom += 0.2; render(); });",
                "const zr = document.querySelector('input[data-model3d-zoom]'); zr.addEventListener('input', () => { zoom = parseFloat(zr.value); render(); });",
            )
        )

        button_speed_studio_html = (
            good_studio_html.replace(
                '<select data-video-speed><option value="1">1x</option><option value="1.25">1.25x</option></select>',
                '<button type="button" data-video-speed>1x</button>',
            )
            .replace(
                "document.querySelector('[data-video-captions-toggle]').addEventListener('click', () => { cap.hidden = !cap.hidden; });",
                "document.querySelector('[data-video-captions-toggle]').addEventListener('click', () => { cap.style.opacity = cap.style.opacity === '0' ? '1' : '0'; });\n"
                "            const spdBtn = document.querySelector('[data-video-speed]');\n"
                "            const rates = ['1x', '1.25x', '1.5x']; let rIdx = 0;\n"
                "            spdBtn.addEventListener('click', () => { rIdx = (rIdx + 1) % rates.length; spdBtn.textContent = rates[rIdx]; });",
            )
        )

        inert_studio_html = """<!DOCTYPE html>
        <html lang="nl"><head><meta charset="UTF-8"><title>Inert Studio</title></head><body><main>
          <section data-video-player>
            <canvas data-video-canvas width="320" height="180"></canvas>
            <div data-video-captions>Statisch</div>
            <span data-voice-source-badge data-voice-source="captions-only">Tekst</span>
            <input type="range" data-video-scrubber min="0" max="100" value="0">
            <button type="button" data-video-speed>1x</button>
          </section>
        </main></body></html>"""

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "good_3d.html").write_text(good_3d_html, encoding="utf-8")
            (root / "bad_3d.html").write_text(bad_3d_html, encoding="utf-8")
            (root / "preserve_false_raf_3d.html").write_text(preserve_false_raf_html, encoding="utf-8")
            (root / "hidden_hotspot_3d.html").write_text(hidden_hotspot_3d_html, encoding="utf-8")
            (root / "missing_tabindex_3d.html").write_text(missing_tabindex_3d_html, encoding="utf-8")
            (root / "range_zoom_center_hs_3d.html").write_text(range_zoom_center_hs_3d_html, encoding="utf-8")
            (root / "good_studio.html").write_text(good_studio_html, encoding="utf-8")
            (root / "button_speed_studio.html").write_text(button_speed_studio_html, encoding="utf-8")
            (root / "inert_studio.html").write_text(inert_studio_html, encoding="utf-8")
            (root / "bad_studio.html").write_text(bad_studio_html, encoding="utf-8")

            with StaticSiteServer(root) as srv:
                # 1. Positive WebGL1 3D probe + assert_has_rich_graphics WebGL readback
                with open_page(self.browser_session, srv.url("good_3d.html")) as ps:
                    assert_has_rich_graphics(ps.page)
                    assert_zero_westpoort(ps.page, "good_3d.html")
                    p3d = probe_3d_stage(ps.page)
                    self.assertTrue(p3d["found"])
                    self.assertEqual(p3d["renderer"], "webgl")
                    self.assertTrue(p3d["context_matches_renderer"])
                    self.assertIs(p3d["preserve_drawing_buffer"], True)
                    self.assertIn("webgl_readPixels", p3d["readback_method"])
                    self.assertGreater(p3d["non_transparent_pixels"], 0)
                    self.assertGreaterEqual(p3d["distinct_colors"], 3)
                    self.assertEqual(p3d["hotspot_count"], 5)
                    self.assertEqual(p3d["visible_hotspot_count"], 5)
                    self.assertTrue(p3d["hotspots_are_buttons"])
                    self.assertTrue(p3d["hotspots_min_44px"])
                    self.assertTrue(p3d["hotspots_in_bounds"])
                    self.assertTrue(p3d["drag_changed_camera"])
                    self.assertTrue(p3d["drag_changed_pixels"])
                    self.assertTrue(p3d["zoom_changed"])
                    self.assertTrue(p3d["keyboard_changed_state"])
                    self.assertTrue(p3d["keyboard_step_3_active"])
                    self.assertTrue(p3d["reset_restored_camera"])
                    self.assertTrue(p3d["hotspot_click_changed_step"])
                    self.assertTrue(p3d["step_click_changed_callout"])
                    self.assertTrue(p3d["step_click_changed_pixels"])
                    ps.assert_no_runtime_errors()

                # 2. Positive Canvas2D fallback via WebGL-disable stub & speech-disable stub
                self.assertIn("HTMLCanvasElement", stub_webgl_unavailable_script())
                self.assertIn("speechSynthesis", stub_speech_synthesis_unavailable_script())
                with open_page(
                    self.browser_session,
                    srv.url("good_3d.html"),
                    stub_webgl_unavailable=True,
                    stub_no_speech=True,
                ) as ps:
                    env_check = ps.page.evaluate(
                        """() => {
                            const c = document.createElement('canvas');
                            return {
                                webgl: c.getContext('webgl'),
                                has2d: Boolean(c.getContext('2d')),
                                hasSpeechInWin: ('speechSynthesis' in window),
                                speechType: typeof window.speechSynthesis,
                            };
                        }"""
                    )
                    self.assertIsNone(env_check["webgl"])
                    self.assertTrue(env_check["has2d"])
                    self.assertFalse(env_check["hasSpeechInWin"])
                    self.assertEqual(env_check["speechType"], "undefined")

                    p2d = probe_3d_stage(ps.page)
                    self.assertEqual(p2d["renderer"], "canvas2d")
                    self.assertTrue(p2d["context_matches_renderer"])
                    self.assertIsNone(p2d["preserve_drawing_buffer"])
                    self.assertEqual(p2d["visible_hotspot_count"], 5)
                    self.assertIn("canvas2d_getImageData", p2d["readback_method"])
                    self.assertGreaterEqual(p2d["distinct_colors"], 3)
                    self.assertTrue(p2d["drag_changed_camera"])
                    self.assertTrue(p2d["drag_changed_pixels"])
                    ps.assert_no_runtime_errors()

                # 3. Negative blank/mismatched/tiny-hotspot 3D stage
                with open_page(self.browser_session, srv.url("bad_3d.html")) as ps:
                    bad3d = probe_3d_stage(ps.page)
                    self.assertFalse(bad3d["context_matches_renderer"])
                    self.assertIs(bad3d["preserve_drawing_buffer"], False)
                    self.assertEqual(bad3d["distinct_colors"], 0)
                    self.assertFalse(bad3d["hotspots_min_44px"])
                    self.assertFalse(bad3d["hotspots_in_bounds"])
                    self.assertFalse(bad3d["drag_changed_camera"])
                    self.assertFalse(bad3d["drag_changed_pixels"])

                # 3B. Negative WebGL preserveDrawingBuffer:false + continuous rAF loop caught
                with open_page(self.browser_session, srv.url("preserve_false_raf_3d.html")) as ps:
                    pfalse = probe_3d_stage(
                        ps.page, test_drag=False, test_keyboard=False, test_hotspots=False, test_steps=False, test_zoom=False
                    )
                    self.assertEqual(pfalse["renderer"], "webgl")
                    self.assertIs(pfalse["preserve_drawing_buffer"], False)
                    self.assertFalse(pfalse["context_matches_renderer"])

                # 3C. Negative hidden 5th hotspot caught (visible_hotspot_count==4 -> min44 & in_bounds False)
                with open_page(self.browser_session, srv.url("hidden_hotspot_3d.html")) as ps:
                    phid = probe_3d_stage(
                        ps.page, test_drag=False, test_keyboard=False, test_hotspots=False, test_steps=False, test_zoom=False
                    )
                    self.assertEqual(phid["hotspot_count"], 5)
                    self.assertEqual(phid["visible_hotspot_count"], 4)
                    self.assertFalse(phid["hotspots_min_44px"])
                    self.assertFalse(phid["hotspots_in_bounds"])

                # 3D. Negative unfocusable stage without tabindex: ZERO DOM mutation & keyboard fails
                with open_page(self.browser_session, srv.url("missing_tabindex_3d.html")) as ps:
                    ptab = probe_3d_stage(
                        ps.page, test_drag=False, test_keyboard=True, test_hotspots=False, test_steps=False, test_zoom=True
                    )
                    dom_tab = ps.page.evaluate(
                        """() => ({
                            stage: document.querySelector('[data-model3d-stage]').hasAttribute('tabindex'),
                            canvas: document.querySelector('[data-model3d-canvas]').hasAttribute('tabindex'),
                        })"""
                    )
                    self.assertFalse(dom_tab["stage"], "probe_3d_stage must NEVER mutate stage tabindex")
                    self.assertFalse(dom_tab["canvas"], "probe_3d_stage must NEVER mutate canvas tabindex")
                    self.assertFalse(ptab["keyboard_changed_state"])
                    self.assertFalse(ptab["keyboard_step_3_active"])

                # 3E. Positive <input type=range data-model3d-zoom> (separate from stageEl attr) + center-hotspot drag avoidance
                with open_page(self.browser_session, srv.url("range_zoom_center_hs_3d.html")) as ps:
                    prng = probe_3d_stage(
                        ps.page, test_drag=True, test_keyboard=False, test_hotspots=False, test_steps=False, test_zoom=True
                    )
                    self.assertTrue(prng["zoom_changed"], "<input type=range data-model3d-zoom> must work")
                    self.assertTrue(prng["drag_changed_camera"], "Smart drag must avoid center hotspot")
                    self.assertTrue(prng["drag_changed_pixels"])
                    ps.assert_no_runtime_errors()

                # 4. Positive Video Studio probe (<select> speed + cycle <button> speed + opacity caption toggle)
                with open_page(self.browser_session, srv.url("good_studio.html")) as ps:
                    vs = probe_video_studio(ps.page)
                    self.assertTrue(vs["found"])
                    self.assertTrue(vs["is_16_9"])
                    self.assertGreaterEqual(vs["distinct_colors"], 3)
                    self.assertEqual(vs["voice_source"], "captions-only")
                    self.assertTrue(vs["play_toggled"])
                    self.assertTrue(vs["play_changed_pixels"])
                    self.assertTrue(vs["scene_next_changed_pixels"])
                    self.assertTrue(vs["scene_next_changed_captions"])
                    self.assertTrue(vs["scene_prev_worked"])
                    self.assertTrue(vs["scrubber_changed"])
                    self.assertTrue(vs["speed_changed"])
                    self.assertTrue(vs["captions_toggled"])
                    self.assertTrue(vs["transcript_toggled"])
                    ps.assert_no_runtime_errors()

                with open_page(self.browser_session, srv.url("button_speed_studio.html")) as ps:
                    vs_btn = probe_video_studio(ps.page)
                    self.assertTrue(vs_btn["speed_changed"], "<button data-video-speed> cycle button must pass")
                    self.assertTrue(vs_btn["captions_toggled"], "opacity:0 caption toggle must be detected")
                    self.assertTrue(vs_btn["scrubber_changed"])
                    ps.assert_no_runtime_errors()

                # 5. Negative blank / inert Video Studio + live Westpoort page detection
                with open_page(self.browser_session, srv.url("inert_studio.html")) as ps:
                    ivs = probe_video_studio(ps.page)
                    self.assertFalse(ivs["scrubber_changed"], "Dead inert scrubber must return scrubber_changed=False")
                    self.assertFalse(ivs["speed_changed"], "Dead inert speed button must return speed_changed=False")

                with open_page(self.browser_session, srv.url("bad_studio.html")) as ps:
                    bvs = probe_video_studio(ps.page)
                    self.assertEqual(bvs["distinct_colors"], 0)
                    self.assertFalse(bvs["scene_next_changed_pixels"])
                    with self.assertRaises(AssertionError):
                        assert_zero_westpoort(ps.page, "bad_studio.html")

    def test_probe_video_playback_real_media_and_broken_video(self) -> None:
        # Lazy imports strictly inside method body (zero top-level PyAV/PIL import; zero numpy)
        import av
        from PIL import Image, ImageDraw
        import time

        def _make_mp4(dest: Path, *, num_frames: int, fps: int = 10, with_aac: bool = False) -> None:
            container = av.open(str(dest), mode="w", options={"movflags": "faststart"})
            try:
                vstream = container.add_stream("libx264", rate=fps)
                vstream.width = 160
                vstream.height = 90
                vstream.pix_fmt = "yuv420p"
                astream = None
                if with_aac:
                    astream = container.add_stream("aac", rate=44100)
                    astream.layout = "mono"
                # Deliberately non-interleaved (all video frames then all AAC audio frames)
                for frame_idx in range(num_frames):
                    img = Image.new("RGB", (160, 90), (244, 245, 247))
                    draw = ImageDraw.Draw(img)
                    draw.rectangle([0, 0, 160, 20], fill=(27, 25, 24))
                    x0 = 10 + (frame_idx * 7) % 100
                    draw.rectangle([x0, 28, x0 + 48, 72], fill=(237, 26, 59))
                    frame = av.VideoFrame.from_image(img)
                    frame.pts = frame_idx
                    for packet in vstream.encode(frame):
                        container.mux(packet)
                for packet in vstream.encode():
                    container.mux(packet)
                if astream is not None:
                    samples = 1024
                    zero_buf = bytes(samples * 4)
                    n_audio_frames = max(1, int((num_frames / fps) * 44100 / samples))
                    for j in range(n_audio_frames):
                        af = av.AudioFrame(format="fltp", layout="mono", samples=samples)
                        af.sample_rate = 44100
                        af.planes[0].update(zero_buf)
                        af.pts = j * samples
                        for packet in astream.encode(af):
                            container.mux(packet)
                    for packet in astream.encode():
                        container.mux(packet)
            finally:
                container.close()

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            mp4_path = root / "sample.mp4"
            short_mp4_path = root / "short.mp4"
            _make_mp4(mp4_path, num_frames=20, fps=10, with_aac=True)
            _make_mp4(short_mp4_path, num_frames=3, fps=10, with_aac=False)

            self.assertTrue(inspect_mp4_faststart(mp4_path)["faststart"])
            self.assertTrue(inspect_mp4_faststart(short_mp4_path)["faststart"])
            (root / "sample.vtt").write_text(
                "WEBVTT\n\n"
                "00:00:00.000 --> 00:00:00.750\nEerst checken, dan klikken.\n\n"
                "00:00:00.750 --> 00:00:02.000\nControleer altijd de afzender.\n",
                encoding="utf-8",
            )
            (root / "corrupt.mp4").write_bytes(b"NOT A REAL MP4 VIDEO STREAM")
            (root / "good_video.html").write_text(
                """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Video OK</title></head>
                <body><main>
                  <video id="v" controls playsinline preload="metadata" width="320" height="180">
                    <source src="/sample.mp4" type="video/mp4">
                    <track kind="subtitles" srclang="nl" label="Nederlands" src="/sample.vtt" default>
                  </video>
                </main></body></html>""",
                encoding="utf-8",
            )
            (root / "short_video.html").write_text(
                """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Short Video</title></head>
                <body><main>
                  <video id="v" controls playsinline preload="metadata" width="320" height="180">
                    <source src="/short.mp4" type="video/mp4">
                  </video>
                </main></body></html>""",
                encoding="utf-8",
            )
            (root / "empty_video.html").write_text(
                """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Empty Video</title></head>
                <body><main><video id="v" controls playsinline width="320" height="180"></video></main></body></html>""",
                encoding="utf-8",
            )
            (root / "bad_video.html").write_text(
                """<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Video Bad</title></head>
                <body><main>
                  <video id="v" controls playsinline preload="metadata" width="320" height="180">
                    <source src="/corrupt.mp4" type="video/mp4">
                  </video>
                </main></body></html>""",
                encoding="utf-8",
            )

            with StaticSiteServer(root) as srv:
                # 1. Positive non-interleaved PyAV H.264+AAC +faststart MP4+VTT playback with 206 seeking
                with open_page(self.browser_session, srv.url("good_video.html")) as ps:
                    pv = probe_video_playback(ps.page, "#v", server=srv)
                    self.assertTrue(pv["found"])
                    self.assertIsNone(pv["media_error_code"])
                    self.assertGreaterEqual(pv["ready_state"], 2)
                    self.assertGreaterEqual(pv["duration"], 1.5)
                    self.assertEqual(pv["video_width"], 160)
                    self.assertEqual(pv["video_height"], 90)
                    self.assertTrue(pv["frame_non_blank"])
                    self.assertGreaterEqual(pv["frame_distinct_colors"], 2)
                    self.assertTrue(pv["played"])
                    self.assertTrue(pv["seeked"])
                    self.assertTrue(pv["seeked_frame_non_blank"])
                    self.assertGreaterEqual(pv["cue_count"], 1)
                    self.assertTrue(pv["server_206_observed"])
                    self.assertIn(206, pv["http_statuses"])
                    ps.assert_no_runtime_errors()

                # 2. Negative empty <video> immediately after prior MP4 request (NO clear_request_log): must NOT leak stale 206!
                with open_page(self.browser_session, srv.url("empty_video.html")) as ps:
                    pe = probe_video_playback(ps.page, "#v", timeout_ms=4000, server=srv)
                    self.assertTrue(pe["found"])
                    self.assertEqual(pe["current_src"], "")
                    self.assertFalse(pe["played"])
                    self.assertFalse(pe["frame_non_blank"])
                    self.assertFalse(
                        pe["server_206_observed"],
                        f"Stale 206 leaked from server.request_log onto empty <video>: {pe}",
                    )
                    self.assertNotIn(206, pe["http_statuses"])

                # 3. Positive short 0.30s PyAV MP4 probed with default play_ms=450 -> played=True & seeked=True
                with open_page(self.browser_session, srv.url("short_video.html")) as ps:
                    pshort = probe_video_playback(ps.page, "#v", play_ms=450, server=srv)
                    self.assertTrue(pshort["found"])
                    self.assertIsNone(pshort["media_error_code"])
                    self.assertTrue(pshort["played"], f"Short 0.30s video must report played=True: {pshort}")
                    self.assertTrue(pshort["frame_non_blank"])
                    self.assertTrue(pshort["seeked"])
                    ps.assert_no_runtime_errors()

                # 4. Negative corrupt <video><source> fails cleanly & rapidly without waiting full timeout_ms
                with open_page(self.browser_session, srv.url("bad_video.html")) as ps:
                    t0 = time.monotonic()
                    pb = probe_video_playback(ps.page, "#v", timeout_ms=6000, server=srv)
                    elapsed = time.monotonic() - t0
                    self.assertTrue(pb["found"])
                    self.assertFalse(pb["played"])
                    self.assertFalse(pb["frame_non_blank"])
                    self.assertTrue(
                        pb["media_error_code"] is not None or pb["ready_state"] < 2,
                        f"Expected corrupt video to fail decode: {pb}",
                    )
                    self.assertLess(
                        elapsed,
                        4.0,
                        f"Corrupt <source> hung until timeout_ms instead of fast detection ({elapsed:.2f}s)",
                    )


if __name__ == "__main__":
    unittest.main()
