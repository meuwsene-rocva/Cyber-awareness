#!/usr/bin/env python3
"""
Milestone M6 Unit & Mutation Test Suite (Features F15 & F16).

Pure Python 3.12 stdlib unittest suite.
STRICTLY READ-ONLY on committed canvas-export/*.imscc and games/*.html:
all rebuilds, custom --base-url tests, and negative mutations run inside
isolated tempfile.TemporaryDirectory() sandboxes.
"""

from __future__ import annotations

import hashlib
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import warnings
import xml.etree.ElementTree as ET
import zipfile


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
CANVAS_EXPORT_DIR = REPO_ROOT / "canvas-export"
GAMES_DIR = REPO_ROOT / "games"
BUILD_SCRIPT = SCRIPTS_DIR / "build_imscc.py"
VALIDATE_SCRIPT = SCRIPTS_DIR / "validate_imscc.py"
BUILD_GAMES_SCRIPT = SCRIPTS_DIR / "build_games.py"

CANONICAL_ARCHIVES: tuple[str, ...] = (
    "cyber-awareness-mbo-alle-niveaus.imscc",
    "cyber-awareness-mbo-niveau-1.imscc",
    "cyber-awareness-mbo-niveau-2.imscc",
    "cyber-awareness-mbo-niveau-3.imscc",
    "cyber-awareness-mbo-niveau-4.imscc",
)

STRICT_122_CANVAS_CSS: frozenset[str] = frozenset(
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
        "user-select", "vertical-align", "visibility", "white-space", "width", "z-index", "zoom",
    }
)


def _load_module(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _snapshot_files(paths: list[Path]) -> dict[Path, tuple[int, str]]:
    return {p: (p.stat().st_mtime_ns, _sha256_file(p)) for p in paths}


def _run_py_isolated(
    script: Path,
    *args: str,
    cwd: Path = REPO_ROOT,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(script), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )


def _mutate_zip_clone(
    src_zip: Path,
    dst_zip: Path,
    *,
    replace: dict[str, bytes] | None = None,
    add: list[tuple[str, bytes]] | None = None,
    remove: set[str] | None = None,
    rename_prefix: str = "",
) -> Path:
    """Create a mutated copy of src_zip at dst_zip with surgical changes."""
    replace = replace or {}
    add = add or []
    remove = remove or set()
    with zipfile.ZipFile(src_zip, "r") as zin, zipfile.ZipFile(
        dst_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as zout:
        for info in zin.infolist():
            name = info.filename
            if name in remove:
                continue
            data = replace.get(name, zin.read(name))
            out_name = f"{rename_prefix}{name}" if rename_prefix else name
            zi = zipfile.ZipInfo(filename=out_name, date_time=(2026, 12, 1, 12, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
        for extra_name, extra_bytes in add:
            zi = zipfile.ZipInfo(filename=extra_name, date_time=(2026, 12, 1, 12, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, extra_bytes)
    return dst_zip


# ---------------------------------------------------------------------------
# 1. Read-Only Verification of Committed Canvas Exports
# ---------------------------------------------------------------------------


class TestCommittedCanvasExportsReadOnly(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.val_mod = _load_module("validate_imscc", VALIDATE_SCRIPT)
        cls.bg_mod = _load_module("build_games", BUILD_GAMES_SCRIPT)
        cls.committed_imscc = [CANVAS_EXPORT_DIR / name for name in CANONICAL_ARCHIVES]
        cls.committed_games = sorted(GAMES_DIR.glob("n*-w*-*.html"))
        cls.pre_snapshot = _snapshot_files(cls.committed_imscc + cls.committed_games)

    @classmethod
    def tearDownClass(cls) -> None:
        post_snapshot = _snapshot_files(cls.committed_imscc + cls.committed_games)
        assert post_snapshot == cls.pre_snapshot, "Committed canvas-export/ or games/ were modified by tests!"

    def test_all_five_canonical_archives_and_readme_exist(self) -> None:
        actual_imscc = sorted(p.name for p in CANVAS_EXPORT_DIR.glob("*.imscc"))
        self.assertEqual(actual_imscc, sorted(CANONICAL_ARCHIVES))
        readme = CANVAS_EXPORT_DIR / "README-CANVAS.md"
        self.assertTrue(readme.is_file(), "canvas-export/README-CANVAS.md must exist")
        self.assertGreater(readme.stat().st_size, 2000)

    def test_unzip_t_passes_on_all_five_archives(self) -> None:
        for arch in self.committed_imscc:
            res = subprocess.run(
                ["unzip", "-t", str(arch)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"unzip -t failed on {arch.name}: {res.stdout}\n{res.stderr}")
            self.assertIn("No errors detected", res.stdout)

    def test_validate_imscc_cli_isolated_mode_from_repo_and_external_cwd(self) -> None:
        res_root = _run_py_isolated(VALIDATE_SCRIPT, "canvas-export/", "--verbose", cwd=REPO_ROOT)
        self.assertEqual(res_root.returncode, 0, res_root.stderr)
        self.assertIn("PASSED: Validated 5 .imscc archive(s) with 0 issues.", res_root.stdout)

        # Invoke on a single archive from a completely unrelated working directory
        with tempfile.TemporaryDirectory() as ext_cwd:
            target = CANVAS_EXPORT_DIR / "cyber-awareness-mbo-niveau-1.imscc"
            res_ext = _run_py_isolated(VALIDATE_SCRIPT, str(target), "--json", cwd=Path(ext_cwd))
            self.assertEqual(res_ext.returncode, 0, res_ext.stderr)
            parsed = json.loads(res_ext.stdout)
            self.assertTrue(parsed["ok"])
            self.assertEqual(len(parsed["archives"]), 1)
            self.assertEqual(parsed["archives"][0]["issue_count"], 0)

    def test_programmatic_validate_imscc_all_five_clean_and_expected_counts(self) -> None:
        expected = {
            "cyber-awareness-mbo-alle-niveaus.imscc": dict(
                bundled_games=20,
                bundled_lessons=20,
                bundled_media=15,
                assignments=20,
                wiki_pages=45,
                assignment_groups=4,
                modules=6,
            ),
            "cyber-awareness-mbo-niveau-1.imscc": dict(
                bundled_games=5,
                bundled_lessons=5,
                bundled_media=15,
                assignments=5,
                wiki_pages=15,
                assignment_groups=1,
                modules=6,
            ),
            "cyber-awareness-mbo-niveau-2.imscc": dict(
                bundled_games=5,
                bundled_lessons=5,
                bundled_media=15,
                assignments=5,
                wiki_pages=15,
                assignment_groups=1,
                modules=6,
            ),
            "cyber-awareness-mbo-niveau-3.imscc": dict(
                bundled_games=5,
                bundled_lessons=5,
                bundled_media=15,
                assignments=5,
                wiki_pages=15,
                assignment_groups=1,
                modules=6,
            ),
            "cyber-awareness-mbo-niveau-4.imscc": dict(
                bundled_games=5,
                bundled_lessons=5,
                bundled_media=15,
                assignments=5,
                wiki_pages=15,
                assignment_groups=1,
                modules=6,
            ),
        }
        for name, exp_stats in expected.items():
            arch = CANVAS_EXPORT_DIR / name
            rep = self.val_mod.validate_imscc(arch)
            self.assertTrue(rep.ok, f"{name} failed validation: {rep.issues}")
            for stat_k, stat_v in exp_stats.items():
                self.assertEqual(rep.stats.get(stat_k), stat_v, f"{name} stat {stat_k}")

            # Verify per-level archives bundle exclusively that level's 5 games & 5 lessons (+ all 15 shared media)
            if "niveau-" in name:
                lvl_num = name.rsplit("niveau-", 1)[1].split(".", 1)[0]
                with zipfile.ZipFile(arch, "r") as zf:
                    bundled = [m for m in zf.namelist() if m.startswith("web_resources/games/")]
                    self.assertEqual(len(bundled), 5)
                    for b in bundled:
                        self.assertTrue(
                            Path(b).name.startswith(f"n{lvl_num}-w"),
                            f"{name} bundled wrong level game: {b}",
                        )
                    bundled_lessons = [m for m in zf.namelist() if m.startswith("web_resources/lessons/")]
                    self.assertEqual(len(bundled_lessons), 5)
                    for bl in bundled_lessons:
                        self.assertTrue(
                            Path(bl).name.startswith(f"n{lvl_num}-w"),
                            f"{name} bundled wrong level lesson: {bl}",
                        )

    def test_bundled_games_byte_identical_to_games_dir_and_pass_build_games(self) -> None:
        disk_hashes = {p.name: _sha256_file(p) for p in self.committed_games}
        self.assertEqual(len(disk_hashes), 20)
        validated_by_bg: set[str] = set()

        for arch in self.committed_imscc:
            with zipfile.ZipFile(arch, "r") as zf:
                for member in sorted(zf.namelist()):
                    if not (member.startswith("web_resources/games/") and member.endswith(".html")):
                        continue
                    fname = Path(member).name
                    self.assertIn(fname, disk_hashes)
                    raw = zf.read(member)
                    self.assertEqual(
                        _sha256_bytes(raw),
                        disk_hashes[fname],
                        f"Bundled {member} in {arch.name} differs from games/{fname}",
                    )
                    if fname not in validated_by_bg:
                        errs = self.bg_mod.validate_game_html(raw.decode("utf-8"), label=fname)
                        self.assertEqual(errs, [], f"build_games.validate_game_html failed on {fname}: {errs}")
                        validated_by_bg.add(fname)
        self.assertEqual(len(validated_by_bg), 20)

    def test_pedagogical_content_strict_sanitize_and_dual_delivery_contracts(self) -> None:
        class ProducerStrictInspector(HTMLParser):
            def __init__(self) -> None:
                super().__init__(convert_charrefs=True)
                self.violations: list[str] = []
                self.iframes: list[dict[str, str]] = []

            def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
                t = tag.lower()
                ad: dict[str, str] = {}
                for k, v in attrs:
                    kl = k.lower()
                    vs = "" if v is None else v
                    ad[kl] = vs
                    if t == "a" and kl == "rel":
                        self.violations.append("rel attribute emitted on <a>")
                    if t == "iframe" and kl == "sandbox":
                        self.violations.append("sandbox attribute emitted on <iframe>")
                    if kl == "style":
                        for decl in vs.split(";"):
                            decl = decl.strip()
                            if not decl:
                                continue
                            prop = decl.split(":", 1)[0].strip().lower()
                            if prop not in STRICT_122_CANVAS_CSS:
                                self.violations.append(f"CSS prop {prop!r} outside strict 122 set on <{t}>")
                if t == "iframe":
                    self.iframes.append(ad)

        master = CANVAS_EXPORT_DIR / "cyber-awareness-mbo-alle-niveaus.imscc"
        with zipfile.ZipFile(master, "r") as zf:
            all_wiki_text = []
            for name in sorted(zf.namelist()):
                if name.startswith("wiki_content/") and name.endswith(".html"):
                    txt = zf.read(name).decode("utf-8")
                    all_wiki_text.append(txt)
                    insp = ProducerStrictInspector()
                    insp.feed(txt)
                    insp.close()
                    self.assertEqual(insp.violations, [], f"{name}: {insp.violations}")
                elif name.startswith("g") and name.endswith(".html"):
                    txt = zf.read(name).decode("utf-8")
                    insp = ProducerStrictInspector()
                    insp.feed(txt)
                    insp.close()
                    self.assertEqual(insp.violations, [], f"{name}: {insp.violations}")
                    self.assertEqual(len(insp.iframes), 1, f"{name} must embed 1 iframe")
                    self.assertEqual(insp.iframes[0].get("height"), "860")
                    self.assertIn("?embed=true", insp.iframes[0].get("src", ""))
                    self.assertIn("$IMS-CC-FILEBASE$/games/", txt)
                    self.assertIn("canvas_download=1", txt)
                    self.assertIn("ROCVA-N", txt)
                elif name.startswith("g") and name.endswith("/assignment_settings.xml"):
                    root = ET.fromstring(zf.read(name))
                    ns = {"c": "http://canvas.instructure.com/xsd/cccv1p0"}
                    self.assertEqual(root.findtext("c:workflow_state", namespaces=ns), "published")
                    self.assertEqual(root.findtext("c:grading_type", namespaces=ns), "points")
                    self.assertEqual(root.findtext("c:points_possible", namespaces=ns), "100")
                    self.assertEqual(
                        root.findtext("c:submission_types", namespaces=ns),
                        "online_text_entry,online_upload",
                    )

            combined = "\n".join(all_wiki_text)
            for required_token in (
                "#ED1A3B",
                "#1B1918",
                "#F4F5F7",
                "#C8102E",
                "Herkennen",
                "Voorkomen",
                "Handelen",
                "Eerst checken, dan klikken.",
                "spelfouten",
                "DTC Phishing Bingo",
                "Fraudehelpdesk",
                "088-786 73 72",
                "0900-8844",
                "088-900 1000",
                "Helpwanted.nl",
                "Meldknop.nl",
                "0900-0101",
                "Het is niet jouw schuld.",
                "KopieID",
                "Publicroam",
                "No More Ransom",
                "ChangeYourGame",
                "AFM-registers",
                "Autoriteit Persoonsgegevens",
                "Welkom2020",
                "Universiteit Maastricht",
                "Arup",
                "TU/e",
                "MBO Raad",
                "DigComp 3.0",
                "K0022",
                "K0023",
                "2027",
                "docent.html",
            ):
                self.assertIn(required_token, combined, f"Missing curriculum/brand token {required_token!r}")

    def test_niveau_1_readability_max_12_words_per_sentence(self) -> None:
        class N1BlockExtractor(HTMLParser):
            def __init__(self) -> None:
                super().__init__(convert_charrefs=True)
                self.in_body = False
                self.in_details = 0
                self.blocks: list[str] = []
                self.cur: list[str] = []

            def flush(self) -> None:
                s = " ".join("".join(self.cur).split())
                if s:
                    self.blocks.append(s)
                self.cur = []

            def handle_starttag(self, tag: str, _attrs: list[tuple[str, str | None]]) -> None:
                t = tag.lower()
                if t == "body":
                    self.in_body = True
                elif t == "details":
                    self.in_details += 1
                elif t in ("p", "li", "td", "th", "h2", "h3", "h4", "br", "div"):
                    self.flush()

            def handle_startendtag(self, tag: str, _attrs: list[tuple[str, str | None]]) -> None:
                if tag.lower() == "br":
                    self.flush()

            def handle_endtag(self, tag: str) -> None:
                t = tag.lower()
                if t == "body":
                    self.flush()
                    self.in_body = False
                elif t == "details":
                    self.in_details = max(0, self.in_details - 1)
                elif t in ("p", "li", "td", "th", "h2", "h3", "h4", "div"):
                    self.flush()

            def handle_data(self, data: str) -> None:
                if self.in_body and self.in_details == 0:
                    self.cur.append(data)

        def check_html(member_name: str, html_text: str, violations: list[str]) -> None:
            ext = N1BlockExtractor()
            ext.feed(html_text)
            ext.close()
            for blk in ext.blocks:
                for sent in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý0-9])", blk):
                    cleaned = re.sub(r"https?://\S+", "", sent)
                    cleaned = re.sub(r"ROCVA-[A-Z0-9<>-]+", "code", cleaned)
                    cleaned = re.sub(r"\b\d{3,4}[-\s]\d{3,4}(?:\s\d{2,4})?\b", "nummer", cleaned)
                    words = re.findall(r"[A-Za-zÀ-ÿ0-9]+(?:['’`-][A-Za-zÀ-ÿ0-9]+)*", cleaned)
                    if len(words) > 12:
                        violations.append(f"[{len(words)}w] {member_name}: {sent}")

        violations: list[str] = []
        n1_pkg = CANVAS_EXPORT_DIR / "cyber-awareness-mbo-niveau-1.imscc"
        with zipfile.ZipFile(n1_pkg, "r") as zf:
            for name in sorted(zf.namelist()):
                if name == "wiki_content/docentenhandleiding.html":
                    continue
                if name.startswith("wiki_content/") or (name.startswith("g") and name.endswith(".html")):
                    check_html(f"niveau-1:{name}", zf.read(name).decode("utf-8"), violations)

        master_pkg = CANVAS_EXPORT_DIR / "cyber-awareness-mbo-alle-niveaus.imscc"
        with zipfile.ZipFile(master_pkg, "r") as zf:
            for name in sorted(zf.namelist()):
                if name.startswith("wiki_content/n1-week-") or (
                    name.startswith("g") and "/n1-w" in name and name.endswith(".html")
                ):
                    check_html(f"master:{name}", zf.read(name).decode("utf-8"), violations)

        self.assertEqual(violations, [], "N1 student prose exceeded 12 words/sentence:\n" + "\n".join(violations))

    def test_n1_override_key_parity_and_no_jargon_in_n1_stats(self) -> None:
        build_mod = _load_module("build_imscc", BUILD_SCRIPT)
        curriculum = build_mod.load_curriculum_data(REPO_ROOT / "src" / "shared" / "curriculum-data.js")

        expected_maps = [
            ("N1_PILLAR_SUMMARIES", build_mod.N1_PILLAR_SUMMARIES, {p["id"] for p in curriculum["meta"]["pillars"]}),
            ("N1_MELD_SITUATIES", build_mod.N1_MELD_SITUATIES, {m["id"] for m in curriculum["meldpunten"]}),
            ("N1_TOOL_SITUATIES", build_mod.N1_TOOL_SITUATIES, {t["id"] for t in curriculum["supportingTools"]}),
            ("N1_STAT_SHORT", build_mod.N1_STAT_SHORT, {s["id"] for s in curriculum["stats"]}),
        ]
        for map_name, mapping, expected_ids in expected_maps:
            actual_ids = set(mapping.keys())
            missing = sorted(expected_ids - actual_ids)
            dead = sorted(actual_ids - expected_ids)
            self.assertEqual(missing, [], f"{map_name} missing curriculum keys: {missing}")
            self.assertEqual(dead, [], f"{map_name} has dead keys not in curriculum-data.js: {dead}")

        n1_pkg = CANVAS_EXPORT_DIR / "cyber-awareness-mbo-niveau-1.imscc"
        with zipfile.ZipFile(n1_pkg, "r") as zf:
            n1_eg = zf.read("wiki_content/echte-gebeurtenissen.html").decode("utf-8")
        for forbidden_jargon in ("43% / 92% / 30%", "BYOD-beleid", "computervredebreuk"):
            self.assertNotIn(
                forbidden_jargon,
                n1_eg,
                f"N1 echte-gebeurtenissen.html must not contain opaque/jargon text {forbidden_jargon!r}",
            )
        for required_1f_phrase in ("€25,8 miljoen", "nep-bankmedewerkers", "eigen apparaten", "92% werkt digitaal"):
            self.assertIn(required_1f_phrase, n1_eg)

    def test_heading_hierarchy_th_scope_col_and_week5_titles_across_all_archives(self) -> None:
        class OutlineAndTableInspector(HTMLParser):
            def __init__(self) -> None:
                super().__init__(convert_charrefs=True)
                self.headings: list[tuple[str, str]] = []
                self._cur_h: str | None = None
                self._h_buf: list[str] = []
                self.th_total = 0
                self.th_missing_scope = 0

            def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
                t = tag.lower()
                ad = {k.lower(): ("" if v is None else v) for k, v in attrs}
                if t in ("h1", "h2", "h3", "h4"):
                    self._cur_h = t
                    self._h_buf = []
                elif t == "th":
                    self.th_total += 1
                    if ad.get("scope") != "col":
                        self.th_missing_scope += 1

            def handle_endtag(self, tag: str) -> None:
                if self._cur_h and tag.lower() == self._cur_h:
                    self.headings.append((self._cur_h, " ".join("".join(self._h_buf).split())))
                    self._cur_h = None

            def handle_data(self, data: str) -> None:
                if self._cur_h:
                    self._h_buf.append(data)

        dup_suffix_re = re.compile(r"\(Niveau \d\).*\(MBO Niveau \d\)")
        ns = {"c": "http://canvas.instructure.com/xsd/cccv1p0"}

        for arch in self.committed_imscc:
            with zipfile.ZipFile(arch, "r") as zf:
                th_count = 0
                for member in sorted(zf.namelist()):
                    if member.startswith("web_resources/"):
                        continue
                    if member.endswith(".html"):
                        html_txt = zf.read(member).decode("utf-8")
                        insp = OutlineAndTableInspector()
                        insp.feed(html_txt)
                        insp.close()
                        th_count += insp.th_total
                        self.assertEqual(
                            insp.th_missing_scope,
                            0,
                            f"{arch.name}::{member} has <th> without scope='col'",
                        )
                        if member == "wiki_content/echte-gebeurtenissen.html":
                            h2_titles = [txt for tag, txt in insp.headings if tag == "h2"]
                            if "niveau-1" in arch.name:
                                self.assertIn("Belangrijke cijfers", h2_titles)
                                self.assertIn("Verhalen voor Niveau 1", h2_titles)
                            else:
                                self.assertIn("8 Kerncijfers (Nederland & EU)", h2_titles)
                                self.assertIn("Alle 21 Geverifieerde Incidenten (2011–2026)", h2_titles)
                                idx_inc_h2 = next(
                                    i for i, (tg, tx) in enumerate(insp.headings)
                                    if tg == "h2" and tx == "Alle 21 Geverifieerde Incidenten (2011–2026)"
                                )
                                first_h3_idx = next(
                                    i for i, (tg, _) in enumerate(insp.headings) if tg == "h3"
                                )
                                self.assertGreater(
                                    first_h3_idx,
                                    idx_inc_h2,
                                    f"{arch.name}::{member} nests incident <h3> cards before their own <h2>",
                                )
                        if member.startswith("g"):
                            self.assertIsNone(
                                dup_suffix_re.search(html_txt),
                                f"{arch.name}::{member} contains duplicated '(Niveau L) (MBO Niveau L)' suffix",
                            )
                    elif member.endswith("/assignment_settings.xml"):
                        root = ET.fromstring(zf.read(member))
                        title = root.findtext("c:title", namespaces=ns) or ""
                        self.assertIsNone(
                            dup_suffix_re.search(title),
                            f"{arch.name}::{member} has duplicated level suffix in title: {title!r}",
                        )
                    elif member in ("course_settings/module_meta.xml", "imsmanifest.xml"):
                        raw_xml = zf.read(member).decode("utf-8")
                        self.assertIsNone(
                            dup_suffix_re.search(raw_xml),
                            f"{arch.name}::{member} contains duplicated '(Niveau L) (MBO Niveau L)' suffix",
                        )
                self.assertGreater(th_count, 0, f"{arch.name} expected table headers")

    def test_readme_canvas_completeness(self) -> None:
        text = (CANVAS_EXPORT_DIR / "README-CANVAS.md").read_text(encoding="utf-8")
        for archive_name in CANONICAL_ARCHIVES:
            self.assertIn(archive_name, text)
        for required_phrase in (
            "Common Cartridge 1.x",
            "Dual-Delivery",
            "SpeedGrader",
            "ROCVA-N<1-4>-W<1-5>-<SCORE>-<4HEX>",
            "docent.html",
            "--base-url",
            "scripts/build_imscc.py",
            "scripts/validate_imscc.py",
            "unzip -t",
            "test_m6_",
            "MBO Raad",
            "DigComp 3.0",
            "K0022",
            "K0023",
            "AVG",
        ):
            self.assertIn(required_phrase, text, f"README-CANVAS.md missing {required_phrase!r}")


# ---------------------------------------------------------------------------
# 2. Builder Pure-Python Parser, Byte-Determinism & --base-url Customization
# ---------------------------------------------------------------------------


class TestBuildImsccDeterminismAndCustomization(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.build_mod = _load_module("build_imscc", BUILD_SCRIPT)
        cls.val_mod = _load_module("validate_imscc", VALIDATE_SCRIPT)

    def test_pure_python_js_parser_loads_complete_curriculum(self) -> None:
        data = self.build_mod.load_curriculum_data(REPO_ROOT / "src" / "shared" / "curriculum-data.js")
        self.assertEqual(len(data["levels"]), 4)
        self.assertEqual(len(data["weeks"]), 5)
        self.assertEqual(len(data["basisregels"]), 6)
        self.assertEqual(len(data["redFlags"]), 9)
        self.assertEqual(len(data["dtcPhishingBingo"]), 12)
        self.assertEqual(len(data["incidentSteps"]), 8)
        self.assertEqual(len(data["meldpunten"]), 13)
        self.assertEqual(len(data["supportingTools"]), 6)
        self.assertEqual(len(data["incidents"]), 21)
        self.assertEqual(len(data["stats"]), 8)
        self.assertEqual(len(data["games"]), 20)

    def test_deterministic_rebuild_bit_identical_to_committed_archives(self) -> None:
        with tempfile.TemporaryDirectory() as td1, tempfile.TemporaryDirectory() as td2:
            r1 = _run_py_isolated(BUILD_SCRIPT, "--out-dir", td1)
            r2 = _run_py_isolated(BUILD_SCRIPT, "--out-dir", td2)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertEqual(r2.returncode, 0, r2.stderr)

            # build_imscc.py must emit ONLY the 5 canonical .imscc files (never README-CANVAS.md)
            self.assertEqual(sorted(p.name for p in Path(td1).iterdir()), sorted(CANONICAL_ARCHIVES))
            self.assertEqual(sorted(p.name for p in Path(td2).iterdir()), sorted(CANONICAL_ARCHIVES))

            for name in CANONICAL_ARCHIVES:
                h_committed = _sha256_file(CANVAS_EXPORT_DIR / name)
                h_run1 = _sha256_file(Path(td1) / name)
                h_run2 = _sha256_file(Path(td2) / name)
                self.assertEqual(h_run1, h_run2, f"Non-deterministic rebuild for {name}")
                self.assertEqual(h_run1, h_committed, f"Committed {name} out of sync with build_imscc.py")

    def test_custom_base_url_flag_rewrites_embeds_and_normalizes_trailing_slash(self) -> None:
        custom = "https://cyber.rocva.nl/module/"
        expected_prefix = "https://cyber.rocva.nl/module/games/"
        with tempfile.TemporaryDirectory() as tmpdir:
            res = _run_py_isolated(BUILD_SCRIPT, "--base-url", custom, "--out-dir", tmpdir)
            self.assertEqual(res.returncode, 0, res.stderr)
            vres = _run_py_isolated(VALIDATE_SCRIPT, tmpdir, "--verbose")
            self.assertEqual(vres.returncode, 0, vres.stderr)

            master = Path(tmpdir) / "cyber-awareness-mbo-alle-niveaus.imscc"
            with zipfile.ZipFile(master, "r") as zf:
                asg_htmls = [n for n in zf.namelist() if n.startswith("g") and n.endswith(".html")]
                self.assertEqual(len(asg_htmls), 20)
                for ah in asg_htmls:
                    txt = zf.read(ah).decode("utf-8")
                    self.assertIn(expected_prefix, txt)
                    self.assertNotIn("//games/", txt)
                    self.assertNotIn("meuwsene-rocva.github.io", txt)
                    self.assertIn("$IMS-CC-FILEBASE$/games/", txt)
                docent_html = zf.read("wiki_content/docentenhandleiding.html").decode("utf-8")
                self.assertIn("https://cyber.rocva.nl/module/docent.html", docent_html)

    def test_invalid_base_url_rejected_by_builder(self) -> None:
        bad_urls = [
            "http://insecure.example.com/cyber",
            "javascript:alert(1)",
            "file:///etc/passwd",
            "https://bad host.example/path",
            'https://example.com/"onclick=alert(1)',
            "https://",
            "https://elo.rocva.nl:abc/cyber",
            "https://elo.rocva.nl:99999/cyber",
            "https://elo.rocva.nl:0/cyber",
            "https://user:pass@elo.rocva.nl/cyber",
            "https://user@elo.rocva.nl/cyber",
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            for bad in bad_urls:
                res = _run_py_isolated(BUILD_SCRIPT, "--base-url", bad, "--out-dir", tmpdir)
                self.assertNotEqual(res.returncode, 0, f"Builder should reject invalid --base-url {bad!r}")
                self.assertIn("ERROR:", res.stderr)
                self.assertNotIn("Traceback", res.stderr)


# ---------------------------------------------------------------------------
# 3. Validator CLI Crash-Proofing & Edge Cases
# ---------------------------------------------------------------------------


class TestValidatorCliEdgeCases(unittest.TestCase):
    def test_cli_missing_path_exits_nonzero_without_traceback(self) -> None:
        res = _run_py_isolated(VALIDATE_SCRIPT, "/tmp/definitely_nonexistent_rocva_m6_file.imscc")
        self.assertEqual(res.returncode, 1)
        self.assertNotIn("Traceback", res.stderr)
        self.assertIn("does not exist", res.stderr)

    def test_cli_empty_directory_exits_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as empty_dir:
            res = _run_py_isolated(VALIDATE_SCRIPT, empty_dir)
            self.assertEqual(res.returncode, 1)
            self.assertNotIn("Traceback", res.stderr)
            self.assertIn("No .imscc files found", res.stderr)

    def test_cli_corrupt_empty_nonzip_and_truncated_files_crash_proof(self) -> None:
        src_bytes = (CANVAS_EXPORT_DIR / "cyber-awareness-mbo-niveau-1.imscc").read_bytes()
        with tempfile.TemporaryDirectory() as td:
            cases = {
                "zero.imscc": b"",
                "plain.imscc": b"This is not a zip file at all.\n",
                "garbage.imscc": bytes(range(256)) * 4,
                "truncated.imscc": src_bytes[: len(src_bytes) // 3],
            }
            for fname, payload in cases.items():
                p = Path(td) / fname
                p.write_bytes(payload)
                res = _run_py_isolated(VALIDATE_SCRIPT, str(p))
                self.assertEqual(res.returncode, 1, f"{fname} must fail validation")
                self.assertNotIn("Traceback", res.stderr, f"Traceback leaked on {fname}: {res.stderr}")

    def test_cli_mixed_valid_and_invalid_targets_exits_nonzero(self) -> None:
        valid = CANVAS_EXPORT_DIR / "cyber-awareness-mbo-niveau-1.imscc"
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "corrupt.imscc"
            bad.write_bytes(b"not a zip")
            res = _run_py_isolated(VALIDATE_SCRIPT, str(valid), str(bad))
            self.assertEqual(res.returncode, 1)
            self.assertIn("OK:", res.stdout)
            self.assertIn("FAIL:", res.stderr)
            self.assertNotIn("Traceback", res.stderr)


# ---------------------------------------------------------------------------
# 4. Surgical Single-Defect Negative Mutations (Phases 1–7, >=28 Vectors)
# ---------------------------------------------------------------------------


class TestSingleDefectNegativeMutations(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.val_mod = _load_module("validate_imscc", VALIDATE_SCRIPT)
        cls.base_archive = CANVAS_EXPORT_DIR / "cyber-awareness-mbo-niveau-1.imscc"
        with zipfile.ZipFile(cls.base_archive, "r") as zf:
            cls.sample_asg_html = next(
                n for n in sorted(zf.namelist()) if n.startswith("g") and n.endswith(".html")
            )
            cls.sample_asg_settings = next(
                n for n in sorted(zf.namelist()) if n.startswith("g") and n.endswith("/assignment_settings.xml")
            )
            cls.sample_game = next(
                n for n in sorted(zf.namelist()) if n.startswith("web_resources/games/") and n.endswith(".html")
            )

    def _assert_rejected(self, path: Path, expected_codes: set[str], label: str) -> None:
        rep = self.val_mod.validate_imscc(path)
        self.assertFalse(rep.ok, f"Mutation {label} unexpectedly PASSED programmatic validation!")
        found_codes = {i.code for i in rep.issues}
        self.assertTrue(
            found_codes & expected_codes,
            f"Mutation {label} expected one of {expected_codes}, got {found_codes} ({rep.issues})",
        )
        cli = _run_py_isolated(VALIDATE_SCRIPT, str(path))
        self.assertEqual(cli.returncode, 1, f"Mutation {label} unexpectedly exited {cli.returncode} via CLI")
        self.assertNotIn("Traceback", cli.stderr)

    # --- Phase 1: ZIP Container & Path Hygiene ---

    def test_phase1_corrupt_crc_and_corrupt_deflate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            # 1a. Flip CRC-32 byte in local header AND central directory for canvas_export.txt
            p_crc = Path(td) / "bad_crc.imscc"
            raw = bytearray(self.base_archive.read_bytes())
            marker = b"course_settings/canvas_export.txt"
            idx_local = raw.find(marker)
            self.assertGreater(idx_local, 30)
            # In ZIP local file header, CRC-32 is at offset (fname_offset - 16)
            raw[idx_local - 16] ^= 0xFF
            idx_cd = raw.find(marker, idx_local + len(marker))
            self.assertGreater(idx_cd, idx_local)
            # In Central Directory header, CRC-32 is at offset (fname_offset - 30)
            raw[idx_cd - 30] ^= 0xFF
            p_crc.write_bytes(bytes(raw))
            self._assert_rejected(
                p_crc, {"corrupt_zip_crc", "corrupt_zip_member", "corrupt_zip_stream"}, "corrupt_crc"
            )

            # 1b. Corrupt compressed deflate bytes of a game file
            p_def = Path(td) / "bad_deflate.imscc"
            raw2 = bytearray(self.base_archive.read_bytes())
            gmarker = self.sample_game.encode("utf-8")
            g_idx = raw2.find(gmarker)
            self.assertGreater(g_idx, 0)
            payload_pos = g_idx + len(gmarker) + 120
            for offset in range(16):
                raw2[payload_pos + offset] ^= 0xAA
            p_def.write_bytes(bytes(raw2))
            self._assert_rejected(
                p_def, {"corrupt_zip_crc", "corrupt_zip_member", "corrupt_zip_stream", "invalid_zip"}, "corrupt_deflate"
            )

    def test_phase1_unsafe_paths_duplicate_member_and_nested_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            for label, bad_path in (
                ("traversal", "../evil.txt"),
                ("absolute", "/etc/passwd"),
                ("backslash", "web_resources\\evil.txt"),
            ):
                p = _mutate_zip_clone(self.base_archive, Path(td) / f"{label}.imscc", add=[(bad_path, b"x")])
                self._assert_rejected(p, {"unsafe_zip_path"}, f"unsafe_path_{label}")

            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                p_dup = _mutate_zip_clone(
                    self.base_archive,
                    Path(td) / "dup.imscc",
                    add=[("course_settings/canvas_export.txt", b"duplicate")],
                )
            self._assert_rejected(p_dup, {"duplicate_zip_member"}, "duplicate_zip_member")

            p_nested = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "nested.imscc",
                rename_prefix="wrapper/",
            )
            self._assert_rejected(p_nested, {"missing_root_manifest"}, "nested_manifest")

    # --- Phase 2: imsmanifest.xml Schema, :canvas_cartridge & xs:ID ---

    def test_phase2_malformed_xml_dtd_and_invalid_utf8_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p_badxml = _mutate_zip_clone(
                self.base_archive, Path(td) / "badxml.imscc", replace={"imsmanifest.xml": b"<manifest><unclosed>"}
            )
            self._assert_rejected(p_badxml, {"malformed_xml"}, "malformed_manifest")

            dtd_xml = b'<?xml version="1.0"?><!DOCTYPE manifest [<!ENTITY x "boom">]><manifest/>'
            p_dtd = _mutate_zip_clone(
                self.base_archive, Path(td) / "dtd.imscc", replace={"imsmanifest.xml": dtd_xml}
            )
            self._assert_rejected(p_dtd, {"forbidden_xml_dtd"}, "dtd_entity_manifest")

            p_utf8 = _mutate_zip_clone(
                self.base_archive, Path(td) / "badutf8.imscc", replace={"imsmanifest.xml": b"\xff\xfe\x80\x81"}
            )
            self._assert_rejected(p_utf8, {"invalid_utf8"}, "invalid_utf8_manifest")

    def test_phase2_missing_canvas_export_and_bad_schema_version(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_manifest = zf.read("imsmanifest.xml").decode("utf-8")

        with tempfile.TemporaryDirectory() as td:
            p_no_txt = _mutate_zip_clone(
                self.base_archive, Path(td) / "no_txt.imscc", remove={"course_settings/canvas_export.txt"}
            )
            self._assert_rejected(p_no_txt, {"missing_canvas_export_txt"}, "missing_physical_canvas_export_txt")

            no_res_href = orig_manifest.replace(
                'href="course_settings/canvas_export.txt"', 'href="course_settings/other.txt"', 1
            )
            p_no_res = _mutate_zip_clone(
                self.base_archive, Path(td) / "no_res.imscc", replace={"imsmanifest.xml": no_res_href.encode("utf-8")}
            )
            self._assert_rejected(p_no_res, {"missing_canvas_export_resource"}, "missing_canvas_export_resource")

            bad_ver = orig_manifest.replace("<schemaversion>1.1.0</schemaversion>", "<schemaversion>2.0.0</schemaversion>")
            p_ver = _mutate_zip_clone(
                self.base_archive, Path(td) / "bad_ver.imscc", replace={"imsmanifest.xml": bad_ver.encode("utf-8")}
            )
            self._assert_rejected(p_ver, {"invalid_metadata_schemaversion"}, "bad_schemaversion")

            bad_sch = orig_manifest.replace(
                "<schema>IMS Common Cartridge</schema>", "<schema>SCORM 2004</schema>"
            )
            p_sch = _mutate_zip_clone(
                self.base_archive, Path(td) / "bad_sch.imscc", replace={"imsmanifest.xml": bad_sch.encode("utf-8")}
            )
            self._assert_rejected(p_sch, {"invalid_metadata_schema"}, "bad_schema")

    def test_phase2_invalid_and_duplicate_xs_ids(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_manifest = zf.read("imsmanifest.xml").decode("utf-8")
            orig_mm = zf.read("course_settings/module_meta.xml").decode("utf-8")

        with tempfile.TemporaryDirectory() as td:
            digit_id = re.sub(
                r'(<manifest\b[^>]*\bidentifier=")i[0-9a-f]+(")',
                r"\g<1>12345_bad\2",
                orig_manifest,
                count=1,
            )
            self.assertNotEqual(digit_id, orig_manifest)
            p_digit = _mutate_zip_clone(
                self.base_archive, Path(td) / "digit_id.imscc", replace={"imsmanifest.xml": digit_id.encode("utf-8")}
            )
            self._assert_rejected(p_digit, {"invalid_xs_id"}, "digit_leading_xs_id")

            # Duplicate xs:ID in imsmanifest.xml (set manifest identifier equal to "org_1")
            dup_man = re.sub(
                r'(<manifest\b[^>]*\bidentifier=")i[0-9a-f]+(")',
                r"\g<1>org_1\2",
                orig_manifest,
                count=1,
            )
            self.assertNotEqual(dup_man, orig_manifest)
            p_dup_man = _mutate_zip_clone(
                self.base_archive, Path(td) / "dup_man.imscc", replace={"imsmanifest.xml": dup_man.encode("utf-8")}
            )
            self._assert_rejected(p_dup_man, {"duplicate_xs_id"}, "duplicate_manifest_xs_id")

            # Duplicate xs:ID in module_meta.xml (make second module ID equal to first)
            mod_ids = re.findall(r'<module identifier="(i[0-9a-f]+)"', orig_mm)
            self.assertGreaterEqual(len(mod_ids), 2)
            dup_mm = orig_mm.replace(mod_ids[1], mod_ids[0], 1)
            self.assertNotEqual(dup_mm, orig_mm)
            p_dup_mm = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "dup_mm.imscc",
                replace={"course_settings/module_meta.xml": dup_mm.encode("utf-8")},
            )
            self._assert_rejected(p_dup_mm, {"duplicate_xs_id"}, "duplicate_module_meta_xs_id")

    # --- Phase 3: course_settings/*.xml Schema, Enums & Path Rules ---

    def test_phase3_missing_settings_invalid_enum_and_wrong_namespace(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_cs = zf.read("course_settings/course_settings.xml").decode("utf-8")

        with tempfile.TemporaryDirectory() as td:
            p_nomm = _mutate_zip_clone(
                self.base_archive, Path(td) / "nomm.imscc", remove={"course_settings/module_meta.xml"}
            )
            self._assert_rejected(p_nomm, {"missing_course_settings_file"}, "missing_module_meta")

            p_noctx = _mutate_zip_clone(
                self.base_archive, Path(td) / "noctx.imscc", remove={"course_settings/context.xml"}
            )
            self._assert_rejected(p_noctx, {"missing_course_settings_file"}, "missing_context_xml")

            bad_dv = orig_cs.replace("<default_view>wiki</default_view>", "<default_view>invalid_view</default_view>")
            p_dv = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "bad_dv.imscc",
                replace={"course_settings/course_settings.xml": bad_dv.encode("utf-8")},
            )
            self._assert_rejected(p_dv, {"invalid_enum_value"}, "invalid_default_view")

            bad_ns = orig_cs.replace(
                "http://canvas.instructure.com/xsd/cccv1p0", "http://example.com/wrong_ns", 1
            )
            p_ns = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "bad_ns.imscc",
                replace={"course_settings/course_settings.xml": bad_ns.encode("utf-8")},
            )
            self._assert_rejected(p_ns, {"invalid_cccv1p0_root"}, "wrong_cccv1p0_namespace")

    def test_phase3_subheader_identifierref_and_files_meta_prefix(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_mm = zf.read("course_settings/module_meta.xml").decode("utf-8")
            orig_man = zf.read("imsmanifest.xml").decode("utf-8")
            orig_fm = zf.read("course_settings/files_meta.xml").decode("utf-8")

        with tempfile.TemporaryDirectory() as td:
            # SubHeader with <identifierref> in module_meta.xml
            bad_sh_mm = orig_mm.replace(
                "<content_type>ContextModuleSubHeader</content_type>",
                "<content_type>ContextModuleSubHeader</content_type><identifierref>i_bad_ref</identifierref>",
                1,
            )
            p_sh_mm = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "sh_mm.imscc",
                replace={"course_settings/module_meta.xml": bad_sh_mm.encode("utf-8")},
            )
            self._assert_rejected(p_sh_mm, {"subheader_has_identifierref"}, "subheader_mm_identifierref")

            # SubHeader with identifierref="..." in imsmanifest.xml
            sh_match = re.search(
                r'<item identifier="(i[0-9a-f]+)">\s*<content_type>ContextModuleSubHeader</content_type>',
                orig_mm,
            )
            self.assertIsNotNone(sh_match)
            sh_id = sh_match.group(1)
            wiki_res_match = re.search(r'<resource identifier="(i[0-9a-f]+)" type="webcontent" href="wiki_content/', orig_man)
            self.assertIsNotNone(wiki_res_match)
            bad_sh_man = orig_man.replace(
                f'<item identifier="{sh_id}">',
                f'<item identifier="{sh_id}" identifierref="{wiki_res_match.group(1)}">',
                1,
            )
            p_sh_man = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "sh_man.imscc",
                replace={"imsmanifest.xml": bad_sh_man.encode("utf-8")},
            )
            self._assert_rejected(p_sh_man, {"subheader_org_has_identifierref"}, "subheader_org_identifierref")

            # files_meta.xml <folder path="web_resources/games"> (lowercase AND uppercase/mixed-case)
            for label, bad_folder in (
                ("files_meta_web_resources_prefix", "web_resources/games"),
                ("files_meta_web_resources_prefix_upper", "WEB_RESOURCES/games"),
                ("files_meta_web_resources_prefix_mixed", "Web_Resources/games"),
            ):
                bad_fm = orig_fm.replace('<folder path="games">', f'<folder path="{bad_folder}">', 1)
                p_fm = _mutate_zip_clone(
                    self.base_archive,
                    Path(td) / f"{label}.imscc",
                    replace={"course_settings/files_meta.xml": bad_fm.encode("utf-8")},
                )
                self._assert_rejected(p_fm, {"files_meta_web_resources_prefix"}, label)

            bad_fm_fpath = orig_fm.replace(
                '<file identifier="',
                '<file path="WEB_RESOURCES/games/n1-w1-phishing.html" identifier="',
                1,
            )
            p_fmp = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "bad_fm_fpath_upper.imscc",
                replace={"course_settings/files_meta.xml": bad_fm_fpath.encode("utf-8")},
            )
            self._assert_rejected(p_fmp, {"files_meta_web_resources_prefix"}, "files_meta_fpath_upper")

            bad_fm_dname = orig_fm.replace(
                "<display_name>n1-w1-phishing.html</display_name>",
                "<display_name>WEB_RESOURCES/games/n1-w1-phishing.html</display_name>",
                1,
            )
            p_fmd = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "bad_fm_dname_upper.imscc",
                replace={"course_settings/files_meta.xml": bad_fm_dname.encode("utf-8")},
            )
            self._assert_rejected(p_fmd, {"files_meta_web_resources_prefix"}, "files_meta_dname_upper")

    # --- Phase 4: Referential Integrity ---

    def test_phase4_dangling_module_ref_and_html_attachment_ban(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_mm = zf.read("course_settings/module_meta.xml").decode("utf-8")
            orig_man = zf.read("imsmanifest.xml").decode("utf-8")

        with tempfile.TemporaryDirectory() as td:
            bad_ref = re.sub(r"<identifierref>i[0-9a-f]+</identifierref>", "<identifierref>i_missing_target</identifierref>", orig_mm, count=1)
            p_dangling = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "dangling_mod.imscc",
                replace={"course_settings/module_meta.xml": bad_ref.encode("utf-8")},
            )
            self._assert_rejected(p_dangling, {"dangling_module_ref"}, "dangling_module_ref")

            # Add web_resources/games/*.html as module Attachment (Canvas freezes JS!)
            game_res_match = re.search(
                r'<resource identifier="(i[0-9a-f]+)" type="webcontent" href="web_resources/games/', orig_man
            )
            self.assertIsNotNone(game_res_match)
            game_rid = game_res_match.group(1)
            att_item = (
                f'<item identifier="i_bad_html_att"><content_type>Attachment</content_type>'
                f'<workflow_state>active</workflow_state><title>Bad HTML Preview</title>'
                f'<identifierref>{game_rid}</identifierref><position>99</position><indent>1</indent></item>'
            )
            bad_att_mm = orig_mm.replace("</items>", f"{att_item}</items>", 1)
            p_att = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "bad_html_att.imscc",
                replace={"course_settings/module_meta.xml": bad_att_mm.encode("utf-8")},
            )
            self._assert_rejected(p_att, {"web_resources_html_attachment"}, "web_resources_html_attachment")

    def test_phase4_assignment_group_workflow_pairing_wiki_meta_and_orphan(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_asg = zf.read(self.sample_asg_settings).decode("utf-8")
            orig_man = zf.read("imsmanifest.xml").decode("utf-8")
            orig_wiki = zf.read("wiki_content/welkom-en-start.html").decode("utf-8")

        with tempfile.TemporaryDirectory() as td:
            # Dangling assignment_group_identifierref
            bad_grp = re.sub(
                r"<assignment_group_identifierref>[^<]+</assignment_group_identifierref>",
                "<assignment_group_identifierref>i_missing_group</assignment_group_identifierref>",
                orig_asg,
            )
            p_grp = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "bad_grp.imscc",
                replace={self.sample_asg_settings: bad_grp.encode("utf-8")},
            )
            self._assert_rejected(p_grp, {"dangling_assignment_group_ref"}, "dangling_assignment_group_ref")

            # Invalid assignment workflow_state="active" (must be published|unpublished!)
            bad_awf = orig_asg.replace("<workflow_state>published</workflow_state>", "<workflow_state>active</workflow_state>")
            p_awf = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "bad_awf.imscc",
                replace={self.sample_asg_settings: bad_awf.encode("utf-8")},
            )
            self._assert_rejected(p_awf, {"invalid_assignment_workflow_state"}, "assignment_workflow_state_active")

            # Invalid Canvas grading_type="complete_incomplete" (Canvas requires pass_fail, not complete_incomplete)
            bad_gt = orig_asg.replace(
                "<grading_type>points</grading_type>",
                "<grading_type>complete_incomplete</grading_type>",
            )
            p_gt = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "bad_gt.imscc",
                replace={self.sample_asg_settings: bad_gt.encode("utf-8")},
            )
            self._assert_rejected(p_gt, {"invalid_enum_value"}, "assignment_grading_type_complete_incomplete")

            # Assignment missing assignment_settings.xml in manifest
            no_asg_set = orig_man.replace(f'<file href="{self.sample_asg_settings}" />', "").replace(
                f'<file href="{self.sample_asg_settings}"/>', ""
            )
            p_no_set = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "no_asg_set.imscc",
                replace={"imsmanifest.xml": no_asg_set.encode("utf-8")},
                remove={self.sample_asg_settings},
            )
            self._assert_rejected(p_no_set, {"incomplete_assignment_resource"}, "assignment_missing_settings")

            # Assignment missing .html in manifest
            no_asg_html = orig_man.replace(f' href="{self.sample_asg_html}"', "", 1).replace(
                f'<file href="{self.sample_asg_html}" />', ""
            ).replace(f'<file href="{self.sample_asg_html}"/>', "")
            p_no_html = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "no_asg_html.imscc",
                replace={"imsmanifest.xml": no_asg_html.encode("utf-8")},
                remove={self.sample_asg_html},
            )
            self._assert_rejected(p_no_html, {"incomplete_assignment_resource"}, "assignment_missing_html")

            # Wiki <meta name="identifier"> mismatch
            bad_wmeta = re.sub(
                r'<meta name="identifier" content="[^"]+"/>',
                '<meta name="identifier" content="i_wrong_wiki_id"/>',
                orig_wiki,
            )
            p_wmeta = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "bad_wmeta.imscc",
                replace={"wiki_content/welkom-en-start.html": bad_wmeta.encode("utf-8")},
            )
            self._assert_rejected(p_wmeta, {"wiki_meta_id_mismatch"}, "wiki_meta_id_mismatch")

            # Orphan unreferenced ZIP file
            p_orphan = _mutate_zip_clone(
                self.base_archive, Path(td) / "orphan.imscc", add=[("wiki_content/orphan.html", b"<html><body>x</body></html>")]
            )
            self._assert_rejected(p_orphan, {"unreferenced_zip_member"}, "orphan_zip_member")

    # --- Phase 5: Canvas Link Token Resolution ---

    def test_phase5_broken_filebase_wiki_and_object_tokens(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_wiki = zf.read("wiki_content/welkom-en-start.html").decode("utf-8")

        cases = [
            (
                "broken_filebase_raw",
                '<a href="$IMS-CC-FILEBASE$/games/nonexistent.html">dl</a>',
                {"broken_filebase_link"},
            ),
            (
                "broken_filebase_encoded",
                '<a href="%24IMS-CC-FILEBASE%24%2Fgames%2Fnonexistent.html">dl</a>',
                {"broken_filebase_link"},
            ),
            (
                "broken_wiki_ref",
                '<a href="$WIKI_REFERENCE$/pages/does-not-exist">page</a>',
                {"broken_wiki_link"},
            ),
            (
                "broken_object_ref",
                '<a href="$CANVAS_OBJECT_REFERENCE$/assignments/g_nonexistent_id">asg</a>',
                {"broken_object_link"},
            ),
        ]
        with tempfile.TemporaryDirectory() as td:
            for label, snippet, expected_codes in cases:
                mutated = orig_wiki.replace("</body>", f"<p>{snippet}</p></body>")
                p = _mutate_zip_clone(
                    self.base_archive,
                    Path(td) / f"{label}.imscc",
                    replace={"wiki_content/welkom-en-start.html": mutated.encode("utf-8")},
                )
                self._assert_rejected(p, expected_codes, label)

    # --- Phase 6: Canvas HTML/CSS Allowlist & Dual-Delivery ---

    def test_phase6_disallowed_html_tags(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_wiki = zf.read("wiki_content/welkom-en-start.html").decode("utf-8")

        tag_injections = [
            ("script", "<script>alert(1)</script>", {"disallowed_tag"}),
            ("style", "<style>body{color:red}</style>", {"disallowed_tag"}),
            ("link", '<link rel="stylesheet" href="https://example.com/a.css"/>', {"disallowed_tag"}),
            ("svg", '<svg width="10" height="10"></svg>', {"disallowed_tag"}),
            ("canvas", "<canvas></canvas>", {"disallowed_tag"}),
            ("form", "<form><input type='text'/></form>", {"disallowed_tag"}),
            ("button", "<button>Click</button>", {"disallowed_tag"}),
            ("object", '<object data="https://example.com/a.swf"></object>', {"disallowed_tag"}),
            ("embed", '<embed src="https://example.com/a.swf"/>', {"disallowed_tag"}),
        ]
        with tempfile.TemporaryDirectory() as td:
            for label, snippet, expected in tag_injections:
                mutated = orig_wiki.replace("</body>", f"{snippet}</body>")
                p = _mutate_zip_clone(
                    self.base_archive,
                    Path(td) / f"tag_{label}.imscc",
                    replace={"wiki_content/welkom-en-start.html": mutated.encode("utf-8")},
                )
                self._assert_rejected(p, expected, f"tag_{label}")

            # <meta http-equiv="refresh"> inside <head>
            mut_refresh = orig_wiki.replace(
                "</head>", '<meta http-equiv="refresh" content="0;url=https://evil.example"/>\n</head>'
            )
            p_ref = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "meta_refresh.imscc",
                replace={"wiki_content/welkom-en-start.html": mut_refresh.encode("utf-8")},
            )
            self._assert_rejected(p_ref, {"disallowed_meta_refresh"}, "meta_refresh")

    def test_phase6_disallowed_attrs_protocols_and_duplicate_attr_bypass(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_wiki = zf.read("wiki_content/welkom-en-start.html").decode("utf-8")

        cases = [
            ("onclick", '<p onclick="alert(1)">hi</p>', {"disallowed_event_handler"}),
            ("data_kyle_menu", '<div data-kyle-menu="1">x</div>', {"disallowed_canvas_data_attr"}),
            ("javascript_href", '<a href="javascript:alert(1)">x</a>', {"disallowed_url_scheme"}),
            ("vbscript_href", '<a href="vbscript:msgbox(1)">x</a>', {"disallowed_url_scheme"}),
            ("data_href", '<a href="data:text/html,<script>alert(1)</script>">x</a>', {"disallowed_url_scheme"}),
            ("a_rel_noopener", '<a href="https://veiliginternetten.nl/" rel="noopener">x</a>', {"disallowed_attribute"}),
            ("div_id_body", '<div id="body">x</div>', {"disallowed_id_attribute"}),
            ("div_id_length", '<div id="length">x</div>', {"disallowed_id_attribute"}),
            ("div_id_window", '<div id="WINDOW">x</div>', {"disallowed_id_attribute"}),
            ("div_id_document", '<div id="document">x</div>', {"disallowed_id_attribute"}),
            (
                "dup_attr_href_bypass",
                '<a href="https://veiliginternetten.nl/" href="javascript:alert(1)">bypass</a>',
                {"disallowed_url_scheme"},
            ),
            (
                "dup_attr_style_bypass",
                '<div style="color: #1B1918;" style="box-shadow: 0 2px 8px #000;">bypass</div>',
                {"disallowed_css_property"},
            ),
        ]
        with tempfile.TemporaryDirectory() as td:
            for label, snippet, expected in cases:
                mutated = orig_wiki.replace("</body>", f"{snippet}</body>")
                p = _mutate_zip_clone(
                    self.base_archive,
                    Path(td) / f"attr_{label}.imscc",
                    replace={"wiki_content/welkom-en-start.html": mutated.encode("utf-8")},
                )
                self._assert_rejected(p, expected, f"attr_{label}")

            # <body> URL & ID bypass checks
            for label, body_open, expected in (
                ("body_data_url_js", '<body data-url="javascript:alert(1)">', {"disallowed_url_scheme"}),
                ("body_id_whitespace", '<body id="bad id">', {"invalid_id_attribute"}),
                ("body_id_clobber", '<body id="body">', {"disallowed_id_attribute"}),
            ):
                mut_body = orig_wiki.replace("<body>", body_open, 1)
                pb = _mutate_zip_clone(
                    self.base_archive,
                    Path(td) / f"{label}.imscc",
                    replace={"wiki_content/welkom-en-start.html": mut_body.encode("utf-8")},
                )
                self._assert_rejected(pb, expected, label)

    def test_phase6_disallowed_inline_css_and_obfuscations(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_wiki = zf.read("wiki_content/welkom-en-start.html").decode("utf-8")

        css_cases = [
            ("box_shadow", "box-shadow: 0 4px 12px rgba(0,0,0,0.2);", {"disallowed_css_property"}),
            ("font_weight", "font-weight: bold;", {"disallowed_css_property"}),
            ("box_sizing", "box-sizing: border-box;", {"disallowed_css_property"}),
            ("bottom", "bottom: 0;", {"disallowed_css_property"}),
            ("letter_spacing", "letter-spacing: 0.05em;", {"disallowed_css_property"}),
            ("text_transform", "text-transform: uppercase;", {"disallowed_css_property"}),
            ("word_break", "word-break: break-word;", {"disallowed_css_property"}),
            ("overflow_wrap", "overflow-wrap: anywhere;", {"disallowed_css_property"}),
            ("border_tl_radius", "border-top-left-radius: 6px;", {"disallowed_css_property"}),
            ("transform", "transform: rotate(5deg);", {"disallowed_css_property"}),
            ("transition", "transition: all 0.2s;", {"disallowed_css_property"}),
            ("animation", "animation: spin 1s linear;", {"disallowed_css_property"}),
            ("opacity", "opacity: 0.5;", {"disallowed_css_property"}),
            ("filter", "filter: blur(2px);", {"disallowed_css_property"}),
            ("pos_fixed", "position: fixed; top: 0;", {"disallowed_css_position"}),
            ("pos_sticky", "position: sticky; top: 0;", {"disallowed_css_position"}),
            ("escaped_url", r"background-image: \75rl('https://evil.example/x.png');", {"disallowed_css_url"}),
            ("control_char_url", "background-image: u\x00rl('https://evil.example/x.png');", {"disallowed_css_url", "disallowed_css_control_char"}),
        ]
        with tempfile.TemporaryDirectory() as td:
            for label, css_val, expected in css_cases:
                mutated = orig_wiki.replace("</body>", f'<div style="{css_val}">x</div></body>')
                p = _mutate_zip_clone(
                    self.base_archive,
                    Path(td) / f"css_{label}.imscc",
                    replace={"wiki_content/welkom-en-start.html": mutated.encode("utf-8")},
                )
                self._assert_rejected(p, expected, f"css_{label}")

    def test_phase6_unsafe_iframe_dual_delivery_and_missing_wiki_meta(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_asg = zf.read(self.sample_asg_html).decode("utf-8")
            orig_wiki = zf.read("wiki_content/welkom-en-start.html").decode("utf-8")

        with tempfile.TemporaryDirectory() as td:
            # http:// iframe src
            http_asg = orig_asg.replace('src="https://', 'src="http://', 1)
            p_http = _mutate_zip_clone(
                self.base_archive, Path(td) / "iframe_http.imscc", replace={self.sample_asg_html: http_asg.encode("utf-8")}
            )
            self._assert_rejected(p_http, {"unsafe_iframe_src"}, "iframe_http")

            # invalid non-numeric port & userinfo credentials in iframe src
            bad_port_asg = re.sub(
                r'src="https://[^"]+"',
                'src="https://elo.rocva.nl:abc/games/n1-w1-phishing.html?embed=true"',
                orig_asg,
                count=1,
            )
            p_bport = _mutate_zip_clone(
                self.base_archive, Path(td) / "iframe_bad_port.imscc", replace={self.sample_asg_html: bad_port_asg.encode("utf-8")}
            )
            self._assert_rejected(p_bport, {"unsafe_iframe_src"}, "iframe_bad_port")

            userinfo_asg = re.sub(
                r'src="https://[^"]+"',
                'src="https://user:pass@elo.rocva.nl/games/n1-w1-phishing.html?embed=true"',
                orig_asg,
                count=1,
            )
            p_uinfo = _mutate_zip_clone(
                self.base_archive, Path(td) / "iframe_userinfo.imscc", replace={self.sample_asg_html: userinfo_asg.encode("utf-8")}
            )
            self._assert_rejected(p_uinfo, {"unsafe_iframe_src"}, "iframe_userinfo")

            # iframe srcdoc
            srcdoc_asg = orig_asg.replace("<iframe ", '<iframe srcdoc="<p>hi</p>" ', 1)
            p_srcdoc = _mutate_zip_clone(
                self.base_archive, Path(td) / "iframe_srcdoc.imscc", replace={self.sample_asg_html: srcdoc_asg.encode("utf-8")}
            )
            self._assert_rejected(p_srcdoc, {"disallowed_iframe_srcdoc"}, "iframe_srcdoc")

            # unsafe sandbox allow-top-navigation
            sb_asg = orig_asg.replace("<iframe ", '<iframe sandbox="allow-scripts allow-top-navigation" ', 1)
            p_sb = _mutate_zip_clone(
                self.base_archive, Path(td) / "iframe_sb.imscc", replace={self.sample_asg_html: sb_asg.encode("utf-8")}
            )
            self._assert_rejected(p_sb, {"unsafe_iframe_sandbox"}, "iframe_unsafe_sandbox")

            # empty sandbox=""
            sb_empty = orig_asg.replace("<iframe ", '<iframe sandbox="" ', 1)
            p_sbe = _mutate_zip_clone(
                self.base_archive, Path(td) / "iframe_sbe.imscc", replace={self.sample_asg_html: sb_empty.encode("utf-8")}
            )
            self._assert_rejected(p_sbe, {"unsafe_iframe_sandbox"}, "iframe_empty_sandbox")

            # missing iframe in assignment
            no_iframe = re.sub(r"<iframe.*?</iframe>", "", orig_asg, flags=re.DOTALL)
            p_noif = _mutate_zip_clone(
                self.base_archive, Path(td) / "no_iframe.imscc", replace={self.sample_asg_html: no_iframe.encode("utf-8")}
            )
            self._assert_rejected(p_noif, {"missing_assignment_iframe"}, "missing_assignment_iframe")

            # assignment iframe missing ?embed=true
            no_embed = orig_asg.replace("?embed=true", "", 1)
            p_noemb = _mutate_zip_clone(
                self.base_archive, Path(td) / "no_embed.imscc", replace={self.sample_asg_html: no_embed.encode("utf-8")}
            )
            self._assert_rejected(p_noemb, {"missing_assignment_iframe_embed_param"}, "iframe_missing_embed_param")

            # assignment iframe missing or empty title attribute
            no_title_if = re.sub(r'\s+title="[^"]+"', "", orig_asg, count=1)
            p_notitle = _mutate_zip_clone(
                self.base_archive, Path(td) / "no_iframe_title.imscc", replace={self.sample_asg_html: no_title_if.encode("utf-8")}
            )
            self._assert_rejected(p_notitle, {"missing_assignment_iframe_title"}, "iframe_missing_title")

            empty_title_if = re.sub(r'\s+title="[^"]+"', ' title="   "', orig_asg, count=1)
            p_etitle = _mutate_zip_clone(
                self.base_archive, Path(td) / "empty_iframe_title.imscc", replace={self.sample_asg_html: empty_title_if.encode("utf-8")}
            )
            self._assert_rejected(p_etitle, {"missing_assignment_iframe_title"}, "iframe_empty_title")

            # missing offline $IMS-CC-FILEBASE$ link in assignment
            no_off = re.sub(r'<a href="\$IMS-CC-FILEBASE\$[^"]*".*?</a>', "", orig_asg, flags=re.DOTALL)
            p_nooff = _mutate_zip_clone(
                self.base_archive, Path(td) / "no_offline.imscc", replace={self.sample_asg_html: no_off.encode("utf-8")}
            )
            self._assert_rejected(p_nooff, {"missing_assignment_offline_link"}, "missing_assignment_offline_link")

            # offline $IMS-CC-FILEBASE$ link missing canvas_download=1 / canvas_qs_download_frd=1
            for label, repl in (
                ("dl_no_query", ""),
                ("dl_only_download", "?canvas_download=1"),
                ("dl_only_frd", "?canvas_qs_download_frd=1"),
            ):
                bad_dl = orig_asg.replace("?canvas_download=1&amp;canvas_qs_download_frd=1", repl, 1)
                p_dl = _mutate_zip_clone(
                    self.base_archive, Path(td) / f"{label}.imscc", replace={self.sample_asg_html: bad_dl.encode("utf-8")}
                )
                self._assert_rejected(p_dl, {"missing_assignment_download_params"}, label)

            # Bare assignment HTML fragment without <html><head><title><body> envelope
            body_inner = re.search(r"<body>(.*)</body>", orig_asg, flags=re.DOTALL)
            self.assertIsNotNone(body_inner)
            p_bare = _mutate_zip_clone(
                self.base_archive,
                Path(td) / "asg_bare_fragment.imscc",
                replace={self.sample_asg_html: body_inner.group(1).encode("utf-8")},
            )
            self._assert_rejected(p_bare, {"missing_html_envelope"}, "assignment_bare_fragment")

            # missing required wiki <head> meta tags
            for label, target_meta, expected_code in (
                ("no_editing_roles", '<meta name="editing_roles" content="teachers"/>', "missing_wiki_meta_editing_roles"),
                ("no_workflow_state", '<meta name="workflow_state" content="active"/>', "missing_wiki_meta_workflow_state"),
                ("no_utf8_meta", '<meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>', "missing_wiki_utf8_meta"),
            ):
                mut_w = orig_wiki.replace(target_meta, "")
                pw = _mutate_zip_clone(
                    self.base_archive,
                    Path(td) / f"{label}.imscc",
                    replace={"wiki_content/welkom-en-start.html": mut_w.encode("utf-8")},
                )
                self._assert_rejected(pw, {expected_code}, label)

    # --- Phase 7: External CDN Leaks in Bundled Games ---

    def test_phase7_external_cdn_leaks_in_bundled_game(self) -> None:
        with zipfile.ZipFile(self.base_archive, "r") as zf:
            orig_game = zf.read(self.sample_game).decode("utf-8")

        leaks = [
            ("ext_script", '<script src="https://cdn.example.com/lib.js"></script>'),
            ("ext_link", '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter"/>'),
            ("ext_import", '<style>@import url("https://cdn.example.com/app.css");</style>'),
            ("ext_img", '<img src="https://cdn.example.com/logo.png" alt="x"/>'),
            ("ext_escaped_css", r"""<div style="background:u\72l('https://cdn.example.com/bg.png')">x</div>"""),
        ]
        with tempfile.TemporaryDirectory() as td:
            for label, snippet in leaks:
                mut_game = orig_game.replace("</body>", f"{snippet}</body>")
                p = _mutate_zip_clone(
                    self.base_archive,
                    Path(td) / f"cdn_{label}.imscc",
                    replace={self.sample_game: mut_game.encode("utf-8")},
                )
                self._assert_rejected(p, {"external_game_resource"}, f"cdn_{label}")


# ---------------------------------------------------------------------------
# 5. Zero-False-Positive Tests (Canvas HTML/CSS & Standalone Zero-CDN Games)
# ---------------------------------------------------------------------------


class TestValidatorZeroFalsePositives(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.val_mod = _load_module("validate_imscc", VALIDATE_SCRIPT)

    def test_validator_css_allowlist_matches_exact_122_canvas_properties(self) -> None:
        self.assertEqual(len(self.val_mod.CANVAS_VALIDATOR_ALLOWED_CSS_PROPERTIES), 122)
        self.assertEqual(self.val_mod.CANVAS_VALIDATOR_ALLOWED_CSS_PROPERTIES, STRICT_122_CANVAS_CSS)
        self.assertEqual(self.val_mod.CANVAS_TAG_ATTRS["a"], frozenset({"href", "target", "name"}))
        self.assertEqual(
            self.val_mod.ALLOWED_GRADING_TYPES,
            frozenset({"points", "percent", "letter_grade", "gpa_scale", "pass_fail", "not_graded"}),
        )

    def test_allowed_canvas_html_and_css_constructs_pass(self) -> None:
        sample = (
            "<html><head>"
            '<meta http-equiv="Content-Type" content="text/html; charset=utf-8"/>'
            "<title>Veilige Canvas Pagina</title>"
            '<meta name="identifier" content="i_safe_page_1"/>'
            '<meta name="editing_roles" content="teachers"/>'
            '<meta name="workflow_state" content="active"/>'
            '<meta name="front_page" content="false"/>'
            "</head><body>"
            '<div style="position: relative; color: #1B1918; padding: 12px;" data-safe-box="ok" aria-label="Inhoud">'
            "<p><strong>Vetgedrukte tekst via strong</strong></p>"
            '<details open="open"><summary>Meer lezen</summary><p>Veilig uitgelegd.</p></details>'
            '<table><thead><tr><th scope="col">Meldpunt</th></tr></thead>'
            '<tbody><tr><td><a href="https://www.fraudehelpdesk.nl/" target="_blank">Fraudehelpdesk</a> '
            '<a href="tel:0887867372">088-786 73 72</a> <a href="mailto:docent@rocva.nl">Mail</a></td></tr></tbody></table>'
            '<iframe src="https://meuwsene-rocva.github.io/Cyber-awareness/games/n1-w1-phishing.html?embed=true" '
            'title="Game" width="100%" height="800" sandbox="allow-scripts allow-same-origin"></iframe>'
            "</div></body></html>"
        )
        issues = self.val_mod.validate_canvas_html(
            sample, "safe.html", is_wiki_page=True, require_document_envelope=True
        )
        self.assertEqual(issues, [], f"False positive(s) on valid Canvas HTML: {issues}")

        # Programmatic fragment mode stays fragment-friendly
        frag_issues = self.val_mod.validate_canvas_html(
            '<p style="color: #1B1918;"><strong>Korte tekst</strong></p>',
            "frag.html",
            is_wiki_page=False,
            allow_document_head=False,
        )
        self.assertEqual(frag_issues, [], f"False positive on valid Canvas HTML fragment: {frag_issues}")

    def test_allowed_standalone_game_constructs_and_synthetic_imscc_pass(self) -> None:
        # Standalone zero-CDN game WITHOUT M1's internal rocva-game-config shell
        synthetic_game = (
            '<!DOCTYPE html><html lang="nl"><head><meta charset="UTF-8"><title>Synthetic Game</title>'
            "<style>body { color: #1B1918; background: #F4F5F7; }</style></head><body>"
            "<h1>Synthetic Zero-CDN Game</h1>"
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20"><circle cx="10" cy="10" r="8" fill="#ED1A3B"/></svg>'
            '<img src="data:image/png;base64,iVBORw0KGgo=" alt="inline"/>'
            '<form><input type="text" name="student"/><button type="submit">Check</button></form>'
            '<a href="https://www.fraudehelpdesk.nl/">Fraudehelpdesk</a>'
            '<script>const examplePhish = "https://neplink-voorbeeld.invalid/login";</script>'
            "</body></html>"
        )
        game_issues = self.val_mod.validate_standalone_game_html(synthetic_game, "synthetic.html")
        self.assertEqual(game_issues, [], f"False positive(s) on valid standalone game HTML: {game_issues}")

        # Valid synthetic .imscc with 0-byte canvas_export.txt, default_view="modules",
        # minimal zero-CDN game without M1 shell, scope="col" on <th>, and <details open>
        base = CANVAS_EXPORT_DIR / "cyber-awareness-mbo-niveau-1.imscc"
        with zipfile.ZipFile(base, "r") as zf:
            game_member = next(n for n in sorted(zf.namelist()) if n.startswith("web_resources/games/"))
            orig_cs = zf.read("course_settings/course_settings.xml").decode("utf-8")
            orig_wiki = zf.read("wiki_content/welkom-en-start.html").decode("utf-8")

        mod_cs = orig_cs.replace("<default_view>wiki</default_view>", "<default_view>modules</default_view>")
        mod_wiki = orig_wiki.replace(
            "</body>",
            "<details open><summary><strong>Extra uitleg</strong></summary>"
            '<table><thead><tr><th scope="col">Kolom</th></tr></thead>'
            "<tbody><tr><td>Waarde</td></tr></tbody></table></details></body>",
        )
        with tempfile.TemporaryDirectory() as td:
            p = _mutate_zip_clone(
                base,
                Path(td) / "synthetic_valid_zfp.imscc",
                replace={
                    "course_settings/canvas_export.txt": b"",
                    "course_settings/course_settings.xml": mod_cs.encode("utf-8"),
                    "wiki_content/welkom-en-start.html": mod_wiki.encode("utf-8"),
                    game_member: synthetic_game.encode("utf-8"),
                },
            )
            rep = self.val_mod.validate_imscc(p)
            self.assertTrue(rep.ok, f"False positive on valid synthetic .imscc (0-byte canvas_export.txt): {rep.issues}")
            cli = _run_py_isolated(VALIDATE_SCRIPT, str(p), "--verbose")
            self.assertEqual(cli.returncode, 0, f"CLI false positive on valid synthetic .imscc: {cli.stderr}")
            self.assertIn("PASSED:", cli.stdout)


if __name__ == "__main__":
    unittest.main()
