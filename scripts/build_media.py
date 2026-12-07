#!/usr/bin/env python3
"""
ROC van Amsterdam (Alle mbo-colleges) — Deterministic Micro-Video & VTT Builder.
Generates 15 playable, compact ROC van Amsterdam motion-graphics media assets:
  media/w{1..5}-uitleg.mp4   (H.264 + AAC, +faststart)
  media/w{1..5}-uitleg.webm  (VP9/VP8 + Opus, EBML)
  media/w{1..5}-uitleg.vtt   (Dutch WebVTT subtitles)

Supports optional --mux-audio <dir> to mux generated ElevenLabs MP3 voiceovers
(assets/audio/n2/w<W>/n2-w<W>-video-s{1..4}.mp3) when present.
"""

from __future__ import annotations

import argparse
import math
import re
import struct
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

from array import array
import av
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.generate_elevenlabs_audio import load_lesson_data_js  # noqa: E402

WIDTH = 854
HEIGHT = 480
FPS = 15
SAMPLE_RATE = 44100
DEFAULT_SCENE_SEC = 4.0
MAX_TOTAL_BYTES = 6 * 1024 * 1024

FONT_BOLD_PATH = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
FONT_REG_PATH = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
FONT_MONO_PATH = Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf")

# ROC van Amsterdam Brand Palette (RGB)
C_RED = (237, 26, 59)
C_RED_DARK = (200, 16, 46)
C_RED_SOFT = (254, 241, 243)
C_ANTH = (27, 25, 24)
C_INK = (43, 52, 64)
C_SLATE = (74, 90, 107)
C_BG = (244, 245, 247)
C_WHITE = (255, 255, 255)
C_BORDER = (220, 226, 234)
C_SUCCESS = (21, 128, 61)
C_SUCCESS_BG = (220, 252, 231)
C_WARN = (180, 83, 9)
C_WARN_BG = (254, 243, 199)
C_DANGER = (185, 28, 28)
C_DANGER_BG = (254, 226, 226)
C_INFO = (29, 78, 216)
C_INFO_BG = (219, 234, 254)
C_MUTED_DARK = (201, 209, 218)

WEEK_ACCENTS = {
    1: (C_DANGER, C_DANGER_BG, "PHISHING • SMISHING • QUISHING"),
    2: (C_INFO, C_INFO_BG, "WACHTWOORDEN • 2FA • KOPIEID"),
    3: (C_WARN, C_WARN_BG, "ONLINE FRAUDE • GELDEZELS • AI-DEEPFAKES"),
    4: (C_RED_DARK, C_RED_SOFT, "RANSOMWARE • UPDATES • 3-2-1 BACK-UP"),
    5: (C_SUCCESS, C_SUCCESS_BG, "8-STAPPENPLAN • 13 MELDPUNTEN • WELZIJN"),
}


def _load_font(path: Path, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        if path.is_file():
            return ImageFont.truetype(str(path), size=size)
    except Exception:
        pass
    return ImageFont.load_default()


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: Any, max_w: int, max_lines: int = 4) -> list[str]:
    words = re.sub(r"\s+", " ", str(text or "")).strip().split(" ")
    lines: list[str] = []
    cur = ""
    for w in words:
        if not w:
            continue
        cand = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), cand, font=font)
        if bbox[2] - bbox[0] > max_w and cur:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines:
                break
        else:
            cur = cand
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines


def _format_vtt_ts(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs = ms_total // 3_600_000
    mins = (ms_total % 3_600_000) // 60_000
    secs = (ms_total % 60_000) // 1000
    ms = ms_total % 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d}.{ms:03d}"


def _draw_week_graphic(
    draw: ImageDraw.ImageDraw,
    week: int,
    scene_idx: int,
    t_norm: float,
    fonts: dict[str, Any],
) -> None:
    vx, vy, vw, vh = 32, 92, 468, 316
    draw.rounded_rectangle([vx, vy, vx + vw, vy + vh], radius=12, fill=C_WHITE, outline=C_BORDER, width=2)
    accent, accent_bg, tag = WEEK_ACCENTS[week]

    draw.rounded_rectangle([vx + 16, vy + 16, vx + vw - 16, vy + 52], radius=8, fill=accent_bg, outline=accent, width=2)
    draw.text((vx + 28, vy + 26), tag, fill=accent, font=fonts["sm_b"])

    # Week-specific motion graphics
    if week == 1:
        draw.rounded_rectangle([vx + 24, vy + 70, vx + vw - 24, vy + 216], radius=10, fill=C_BG, outline=C_ANTH, width=2)
        draw.rounded_rectangle([vx + 24, vy + 70, vx + vw - 24, vy + 98], radius=8, fill=C_ANTH)
        draw.text((vx + 36, vy + 77), f"INBOX / QR INSPECTOR — SCÈNE {scene_idx + 1}", fill=C_WHITE, font=fonts["xs_b"])
        draw.rounded_rectangle([vx + 38, vy + 112, vx + vw - 38, vy + 148], radius=6, fill=C_DANGER_BG, outline=C_DANGER, width=2)
        draw.text((vx + 48, vy + 122), "Van: service@pakket-spoed.xyz", fill=C_DANGER, font=fonts["mono"])
        draw.rounded_rectangle([vx + 38, vy + 160, vx + vw - 38, vy + 196], radius=6, fill=C_WHITE, outline=C_BORDER, width=1)
        draw.text((vx + 48, vy + 170), "Check domein & open zelf officiele app", fill=C_INK, font=fonts["sm"])
        # Moving scan indicator
        sx = int(vx + 50 + t_norm * (vw - 110))
        draw.ellipse([sx - 18, vy + 110, sx + 18, vy + 146], outline=C_RED, width=4)
    elif week == 2:
        draw.text((vx + 24, vy + 68), "WACHTWOORD-KRACHT, 2FA & KOPIEID", fill=C_ANTH, font=fonts["sm_b"])
        bar1 = int(60 + t_norm * 320)
        draw.rounded_rectangle([vx + 24, vy + 96, vx + vw - 24, vy + 140], radius=8, fill=C_DANGER_BG, outline=C_DANGER, width=2)
        draw.rounded_rectangle([vx + 30, vy + 116, vx + 30 + bar1, vy + 132], radius=4, fill=C_DANGER)
        draw.text((vx + 32, vy + 99), "Zwak wachtwoord -> direct gekraakt", fill=C_DANGER, font=fonts["xs_b"])
        draw.rounded_rectangle([vx + 24, vy + 152, vx + vw - 24, vy + 216], radius=8, fill=C_ANTH, outline=C_RED, width=2)
        code = 100000 + int(t_norm * 899999) % 899999
        draw.text((vx + 36, vy + 160), "2FA AUTHENTICATOR + KOPIEID BSN-STREEP", fill=C_MUTED_DARK, font=fonts["xs_b"])
        draw.text((vx + 36, vy + 180), f"{str(code)[:3]} {str(code)[3:]}   |   BSN AFGESCHERMD", fill=(110, 231, 183), font=fonts["md_b"])
    elif week == 3:
        draw.rounded_rectangle([vx + 24, vy + 70, vx + vw - 24, vy + 182], radius=10, fill=C_ANTH, outline=C_RED, width=2)
        draw.text((vx + 36, vy + 80), "AI-STEMKLOON & GELDEZEL-DETECTIE", fill=(252, 165, 165), font=fonts["xs_b"])
        for bi in range(20):
            bh = int(12 + abs(math.sin(t_norm * 10.0 + bi * 0.6)) * 52)
            bx = vx + 38 + bi * 20
            col = C_RED if bi % 3 == 0 else (110, 231, 183)
            draw.rectangle([bx, vy + 138 - bh // 2, bx + 11, vy + 138 + bh // 2], fill=col)
        draw.rounded_rectangle([vx + 24, vy + 194, vx + vw - 24, vy + 234], radius=8, fill=C_WARN_BG, outline=C_WARN, width=2)
        draw.text((vx + 36, vy + 206), "Hang op, bel zelf terug & leen NOOIT je bankpas uit", fill=C_ANTH, font=fonts["sm_b"])
    elif week == 4:
        # 3 network nodes + air gap
        n1 = (vx + 86, vy + 148)
        n2 = (vx + 234, vy + 148)
        n3 = (vx + 382, vy + 148)
        draw.line([n1[0] + 40, n1[1], n2[0] - 40, n2[1]], fill=C_DANGER, width=6)
        px = int(n1[0] + 44 + t_norm * 60)
        draw.ellipse([px - 7, n1[1] - 7, px + 7, n1[1] + 7], fill=C_RED)
        # Green air-gap line
        for gy in range(vy + 82, vy + 214, 14):
            draw.line([vx + 308, gy, vx + 308, gy + 8], fill=C_SUCCESS, width=4)
        for (cx, cy), label, bg, fg in [
            (n1, "BESMET\nLOSKOPPEL", C_DANGER_BG, C_DANGER),
            (n2, "PUBLICROAM\n& VPN", C_WARN_BG, C_ANTH),
            (n3, "3-2-1\nOFFLINE", C_SUCCESS_BG, C_SUCCESS),
        ]:
            draw.rounded_rectangle([cx - 48, cy - 38, cx + 48, cy + 38], radius=10, fill=bg, outline=fg, width=2)
            draw.multiline_text((cx - 38, cy - 20), label, fill=fg, font=fonts["xs_b"])
    else:
        # Week 5: 8-step stairs + non-shaming care banner
        lit_step = int(t_norm * 8) % 8
        for st in range(8):
            bx = vx + 26 + st * 52
            sh = 28 + st * 11
            by = vy + 186 - sh
            fill_s = C_RED if st == lit_step else C_INFO_BG
            txt_s = C_WHITE if st == lit_step else C_ANTH
            draw.rounded_rectangle([bx, by, bx + 44, vy + 186], radius=6, fill=fill_s, outline=C_INFO, width=2)
            draw.text((bx + 16, by + 6), str(st + 1), fill=txt_s, font=fonts["sm_b"])
        draw.rounded_rectangle([vx + 24, vy + 198, vx + vw - 24, vy + 242], radius=8, fill=C_INFO_BG, outline=C_INFO, width=2)
        draw.text((vx + 36, vy + 210), "Sextortion? Het is nooit jouw schuld • Helpwanted", fill=C_INFO, font=fonts["sm_b"])

    # Bottom status bar inside graphic panel
    bar_w = max(24, int((vw - 36) * max(0.0, min(1.0, t_norm))))
    draw.rounded_rectangle([vx + 18, vy + vh - 36, vx + vw - 18, vy + vh - 16], radius=6, fill=C_BG, outline=C_BORDER, width=1)
    draw.rounded_rectangle([vx + 18, vy + vh - 36, vx + 18 + bar_w, vy + vh - 16], radius=6, fill=C_RED)


def _render_frame(
    week: int,
    week_data: dict[str, Any],
    scene: dict[str, Any],
    scene_idx: int,
    scene_count: int,
    t_scene_norm: float,
    t_total_norm: float,
    cur_sec: float,
    total_sec: float,
    fonts: dict[str, Any],
) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), C_BG)
    draw = ImageDraw.Draw(img)

    # Top ROC van Amsterdam institutional banner
    draw.rectangle([0, 0, WIDTH, 72], fill=C_ANTH)
    draw.rectangle([0, 0, WIDTH, 6], fill=C_RED)
    # Official split brand badge
    draw.rectangle([20, 16, 102, 58], fill=C_WHITE, outline=C_BORDER, width=1)
    draw.rectangle([102, 16, 184, 58], fill=C_RED)
    draw.text((28, 22), "roc van", fill=C_RED_DARK, font=fonts["xs_b"])
    draw.text((25, 37), "amsterdam", fill=C_RED_DARK, font=fonts["xs_b"])
    draw.text((112, 22), "podium", fill=C_WHITE, font=fonts["xs_b"])
    draw.text((112, 37), "voor talent", fill=C_WHITE, font=fonts["xs_b"])

    vtitle = str(week_data.get("videoTitle") or f"Week {week} Uitlegvideo")
    draw.text((200, 18), f"Week {week}: {vtitle[:44]}", fill=C_WHITE, font=fonts["md_b"])
    draw.text((200, 44), f"ROC van Amsterdam · Alle mbo-colleges | Scène {scene_idx + 1} van {scene_count}", fill=C_MUTED_DARK, font=fonts["xs"])

    # Left animated graphic
    _draw_week_graphic(draw, week, scene_idx, t_scene_norm, fonts)

    # Right editorial card
    rx, ry, rw, rh = 516, 92, 306, 316
    draw.rounded_rectangle([rx, ry, rx + rw, ry + rh], radius=12, fill=C_WHITE, outline=C_BORDER, width=2)
    draw.rounded_rectangle([rx, ry, rx + rw, ry + 10], radius=6, fill=C_RED)

    draw.rounded_rectangle([rx + 18, ry + 22, rx + 150, ry + 48], radius=12, fill=C_RED_SOFT, outline=C_RED_DARK, width=1)
    draw.text((rx + 30, ry + 28), f"SCÈNE {scene_idx + 1} VAN {scene_count}", fill=C_RED_DARK, font=fonts["xs_b"])

    y_cur = ry + 62
    for line in _wrap_text(draw, str(scene.get("title") or ""), fonts["md_b"], rw - 36, max_lines=3):
        draw.text((rx + 18, y_cur), line, fill=C_ANTH, font=fonts["md_b"])
        y_cur += 24
    y_cur += 8
    for line in _wrap_text(draw, str(scene.get("keyPoint") or ""), fonts["sm"], rw - 36, max_lines=5):
        draw.text((rx + 18, y_cur), line, fill=C_INK, font=fonts["sm"])
        y_cur += 20

    # Basisregel box
    theme_rule = str(week_data.get("themeRule") or "Eerst checken, dan klikken.")
    draw.rounded_rectangle([rx + 18, ry + rh - 72, rx + rw - 18, ry + rh - 16], radius=8, fill=C_ANTH)
    draw.text((rx + 30, ry + rh - 64), "BASISREGEL", fill=(255, 107, 129), font=fonts["xs_b"])
    ry_b = ry + rh - 46
    for line in _wrap_text(draw, theme_rule, fonts["xs_b"], rw - 60, max_lines=2):
        draw.text((rx + 30, ry_b), line, fill=C_WHITE, font=fonts["xs_b"])
        ry_b += 15

    # Bottom timeline
    draw.rectangle([0, HEIGHT - 54, WIDTH, HEIGHT], fill=C_ANTH)
    draw.rounded_rectangle([32, HEIGHT - 34, WIDTH - 140, HEIGHT - 20], radius=7, fill=(58, 54, 51))
    prog_w = max(12, int((WIDTH - 172) * max(0.0, min(1.0, t_total_norm))))
    draw.rounded_rectangle([32, HEIGHT - 34, 32 + prog_w, HEIGHT - 20], radius=7, fill=C_RED)
    draw.text((WIDTH - 122, HEIGHT - 36), f"{int(cur_sec):02d}s / {int(total_sec):02d}s", fill=C_WHITE, font=fonts["mono"])

    return img


def _load_or_synth_audio(
    week: int,
    scene_count: int,
    scene_durations: list[float],
    mux_audio_dir: Path | None,
) -> tuple[bytes, list[float]]:
    """Return interleaved s16 stereo PCM bytes at SAMPLE_RATE and effective scene durations."""
    if mux_audio_dir is not None and mux_audio_dir.is_dir():
        mp3_chunks: list[bytes] = []
        actual_durs: list[float] = []
        found_all = True
        for idx in range(1, scene_count + 1):
            candidates = [
                mux_audio_dir / "n2" / f"w{week}" / f"n2-w{week}-video-s{idx}.mp3",
                mux_audio_dir / f"n2-w{week}-video-s{idx}.mp3",
            ]
            mp3_path = next((p for p in candidates if p.is_file() and p.stat().st_size > 256), None)
            if mp3_path is None:
                found_all = False
                break
            seg_buf = bytearray()
            seg_samples = 0
            with av.open(str(mp3_path)) as a_in:
                resampler = av.AudioResampler(format="s16", layout="stereo", rate=SAMPLE_RATE)
                for frame in a_in.decode(audio=0):
                    for rf in resampler.resample(frame):
                        seg_buf.extend(bytes(rf.planes[0])[: rf.samples * 4])
                        seg_samples += rf.samples
                for rf in resampler.resample(None):
                    seg_buf.extend(bytes(rf.planes[0])[: rf.samples * 4])
                    seg_samples += rf.samples
            if seg_samples == 0:
                found_all = False
                break
            mp3_chunks.append(bytes(seg_buf))
            actual_durs.append(max(2.0, seg_samples / float(SAMPLE_RATE)))
        if found_all and mp3_chunks:
            return b"".join(mp3_chunks), actual_durs

    # Deterministic gentle educational chime track (zero external assets, real non-empty audio stream)
    total_sec = sum(scene_durations)
    total_samples = int(round(total_sec * SAMPLE_RATE))
    stereo = array("h", [0]) * (total_samples * 2)
    freqs = [440.0, 523.25, 587.33, 659.25]
    cursor = 0.0
    two_pi = 2.0 * math.pi
    for idx, dur in enumerate(scene_durations):
        start_i = int(round(cursor * SAMPLE_RATE))
        chime_len = min(int(0.35 * SAMPLE_RATE), total_samples - start_i)
        freq = freqs[idx % len(freqs)]
        for k in range(chime_len):
            lt = k / float(SAMPLE_RATE)
            env = math.exp(-lt * 8.0) * (1.0 if lt >= 0.02 else lt / 0.02)
            val = int(round(32767.0 * 0.08 * env * math.sin(two_pi * freq * lt)))
            pos = (start_i + k) * 2
            cur_v = stereo[pos] + val
            if cur_v > 32767:
                cur_v = 32767
            elif cur_v < -32768:
                cur_v = -32768
            stereo[pos] = cur_v
            stereo[pos + 1] = cur_v
        cursor += dur
    if sys.byteorder != "little":
        stereo.byteswap()
    return stereo.tobytes(), scene_durations


def _write_vtt(vtt_path: Path, scenes: list[dict[str, Any]], narr_items: list[dict[str, Any]], scene_durations: list[float]) -> None:
    lines = ["WEBVTT", ""]
    cursor = 0.0
    for idx, dur in enumerate(scene_durations):
        sc = scenes[idx] if idx < len(scenes) else {}
        nr = narr_items[idx] if idx < len(narr_items) else {}
        raw_caps = nr.get("captions") if isinstance(nr.get("captions"), list) and nr.get("captions") else None
        if raw_caps:
            raw_total = max(0.5, float(raw_caps[-1].get("end", dur) or dur))
            scale = dur / raw_total
            prev_end = cursor
            for c_idx, cap in enumerate(raw_caps):
                st = max(prev_end, cursor + float(cap.get("start", 0.0)) * scale)
                en = cursor + float(cap.get("end", raw_total)) * scale
                if c_idx == len(raw_caps) - 1:
                    en = cursor + dur
                if en <= st + 0.05:
                    en = st + 0.2
                prev_end = en
                body = re.sub(r"\s+", " ", str(cap.get("text") or sc.get("keyPoint") or sc.get("title") or "")).strip()
                if not body:
                    body = f"Scène {idx + 1}"
                lines.append(f"{_format_vtt_ts(st)} --> {_format_vtt_ts(en)}")
                lines.append(body)
                lines.append("")
        else:
            st = cursor
            en = cursor + dur
            body = re.sub(r"\s+", " ", str(sc.get("keyPoint") or sc.get("title") or f"Scène {idx + 1}")).strip()
            lines.append(f"{_format_vtt_ts(st)} --> {_format_vtt_ts(en)}")
            lines.append(body)
            lines.append("")
        cursor += dur
    vtt_path.write_text("\n".join(lines), encoding="utf-8")


def _iter_s16_audio_frames(audio_pcm_s16: bytes, chunk_samples: int = 1024):
    bytes_per_sample = 4  # stereo s16 (2 channels * 2 bytes)
    total_samples = len(audio_pcm_s16) // bytes_per_sample
    for off in range(0, total_samples, chunk_samples):
        n_samp = min(chunk_samples, total_samples - off)
        af = av.AudioFrame(format="s16", layout="stereo", samples=n_samp)
        af.sample_rate = SAMPLE_RATE
        af.pts = off
        af.time_base = Fraction(1, SAMPLE_RATE)
        af.planes[0].update(audio_pcm_s16[off * bytes_per_sample : (off + n_samp) * bytes_per_sample])
        yield af


def _encode_video_pair(
    mp4_path: Path,
    webm_path: Path,
    frames_img: list[Image.Image],
    audio_pcm_s16: bytes,
) -> None:
    def _encode_interleaved_audio(
        out_container: Any,
        v_stream: Any,
        a_stream: Any,
        target_fmt: str,
        target_rate: int,
        frame_size: int,
    ) -> None:
        resampler = av.AudioResampler(format=target_fmt, layout="stereo", rate=target_rate)
        fifo = av.AudioFifo()
        for af in _iter_s16_audio_frames(audio_pcm_s16, 1024):
            for rf in resampler.resample(af):
                fifo.write(rf)
        for rf in resampler.resample(None):
            fifo.write(rf)

        a_frames: list[av.AudioFrame] = []
        pts_a = 0
        while fifo.samples >= frame_size:
            chunk = fifo.read(frame_size)
            if chunk is not None:
                chunk.pts = pts_a
                chunk.time_base = Fraction(1, target_rate)
                pts_a += chunk.samples
                a_frames.append(chunk)
        rem = fifo.read(partial=True)
        if rem is not None and rem.samples > 0:
            rem.pts = pts_a
            rem.time_base = Fraction(1, target_rate)
            a_frames.append(rem)

        v_idx = 0
        a_idx = 0
        n_v = len(frames_img)
        n_a = len(a_frames)
        while v_idx < n_v or a_idx < n_a:
            v_t = (v_idx / float(FPS)) if v_idx < n_v else float("inf")
            a_t = (a_frames[a_idx].pts / float(target_rate)) if a_idx < n_a else float("inf")
            if v_t <= a_t:
                vf = av.VideoFrame.from_image(frames_img[v_idx])
                vf.pts = v_idx
                vf.time_base = Fraction(1, FPS)
                for pkt in v_stream.encode(vf):
                    out_container.mux(pkt)
                v_idx += 1
            else:
                for pkt in a_stream.encode(a_frames[a_idx]):
                    out_container.mux(pkt)
                a_idx += 1

        for pkt in v_stream.encode():
            out_container.mux(pkt)
        for pkt in a_stream.encode():
            out_container.mux(pkt)

    # 1. Encode MP4 (H.264 + AAC +faststart, interleaved)
    with av.open(str(mp4_path), mode="w", options={"movflags": "faststart"}) as out_mp4:
        v_stream = out_mp4.add_stream("libx264", rate=FPS)
        v_stream.width = WIDTH
        v_stream.height = HEIGHT
        v_stream.pix_fmt = "yuv420p"
        v_stream.options = {"crf": "28", "preset": "fast", "tune": "stillimage"}

        a_stream = out_mp4.add_stream("aac", rate=SAMPLE_RATE)
        a_stream.layout = "stereo"
        a_stream.bit_rate = 64000

        _encode_interleaved_audio(out_mp4, v_stream, a_stream, "fltp", SAMPLE_RATE, 1024)

    # 2. Encode WebM (VP9 or VP8 + Opus, strictly interleaved with 960-sample Opus frames)
    with av.open(str(webm_path), mode="w", format="webm") as out_webm:
        try:
            v_stream = out_webm.add_stream("libvpx-vp9", rate=FPS)
            v_stream.options = {"crf": "36", "b": "0", "deadline": "good", "cpu-used": "6", "row-mt": "1"}
        except Exception:
            v_stream = out_webm.add_stream("libvpx", rate=FPS)
            v_stream.bit_rate = 250000
        v_stream.width = WIDTH
        v_stream.height = HEIGHT
        v_stream.pix_fmt = "yuv420p"

        opus_rate = 48000
        a_stream = out_webm.add_stream("libopus", rate=opus_rate)
        a_stream.layout = "stereo"
        a_stream.bit_rate = 48000

        _encode_interleaved_audio(out_webm, v_stream, a_stream, "s16", opus_rate, 960)


def build_week_media(
    week: int,
    lessons_data: dict[str, Any],
    out_dir: Path,
    mux_audio_dir: Path | None = None,
) -> tuple[Path, Path, Path]:
    wk_data = lessons_data["weeks"][str(week)]
    scenes = list(wk_data.get("videoScenes") or [])
    lvl2 = wk_data["levels"]["2"]
    narr_items = list(lvl2.get("videoNarration") or [])
    scene_count = max(len(scenes), 4)
    base_durs = [DEFAULT_SCENE_SEC] * scene_count

    audio_pcm_s16, scene_durs = _load_or_synth_audio(week, scene_count, base_durs, mux_audio_dir)
    total_sec = sum(scene_durs)

    fonts = {
        "xs": _load_font(FONT_REG_PATH, 12),
        "xs_b": _load_font(FONT_BOLD_PATH, 12),
        "sm": _load_font(FONT_REG_PATH, 14),
        "sm_b": _load_font(FONT_BOLD_PATH, 14),
        "md_b": _load_font(FONT_BOLD_PATH, 19),
        "mono": _load_font(FONT_MONO_PATH, 14),
    }

    frames_img: list[Image.Image] = []
    total_frames = max(1, int(round(total_sec * FPS)))
    cum_starts: list[float] = []
    acc = 0.0
    for d in scene_durs:
        cum_starts.append(acc)
        acc += d

    for fi in range(total_frames):
        cur_sec = fi / float(FPS)
        sc_idx = 0
        for si in range(scene_count):
            if cur_sec >= cum_starts[si]:
                sc_idx = si
        sc_dur = max(0.1, scene_durs[sc_idx])
        t_sc = max(0.0, min(1.0, (cur_sec - cum_starts[sc_idx]) / sc_dur))
        t_tot = max(0.0, min(1.0, cur_sec / max(0.1, total_sec)))
        img = _render_frame(
            week, wk_data, scenes[sc_idx], sc_idx, scene_count, t_sc, t_tot, cur_sec, total_sec, fonts
        )
        frames_img.append(img)

    out_dir.mkdir(parents=True, exist_ok=True)
    mp4_path = out_dir / f"w{week}-uitleg.mp4"
    webm_path = out_dir / f"w{week}-uitleg.webm"
    vtt_path = out_dir / f"w{week}-uitleg.vtt"

    _encode_video_pair(mp4_path, webm_path, frames_img, audio_pcm_s16)
    _write_vtt(vtt_path, scenes, narr_items, scene_durs)
    return mp4_path, webm_path, vtt_path


def _check_mp4_faststart(path: Path) -> tuple[bool, str]:
    data = path.read_bytes()
    n = len(data)
    if n <= 1024:
        return False, f"{path.name}: file too small ({n} bytes)"
    off = 0
    moov_off: int | None = None
    mdat_off: int | None = None
    has_ftyp = False
    while off + 8 <= n:
        size32, btype = struct.unpack(">I4s", data[off : off + 8])
        tname = btype.decode("latin-1")
        if size32 == 1:
            if off + 16 > n:
                break
            size = struct.unpack(">Q", data[off + 8 : off + 16])[0]
        elif size32 == 0:
            size = n - off
        else:
            size = size32
        if size < 8 or off + size > n:
            break
        if tname == "ftyp":
            has_ftyp = True
        elif tname == "moov" and moov_off is None:
            moov_off = off
        elif tname == "mdat" and mdat_off is None:
            mdat_off = off
        off += size
    if not (has_ftyp and moov_off is not None and mdat_off is not None and moov_off < mdat_off):
        return False, f"{path.name}: missing +faststart (ftyp={has_ftyp}, moov={moov_off}, mdat={mdat_off})"
    return True, "OK"


def _parse_vtt_ts(ts: str) -> float:
    parts = ts.strip().split(":")
    if len(parts) == 3:
        h, m, s = int(parts[0]), int(parts[1]), float(parts[2])
        return h * 3600 + m * 60 + s
    if len(parts) == 2:
        m, s = int(parts[0]), float(parts[1])
        return m * 60 + s
    raise ValueError(f"Bad VTT timestamp: {ts!r}")


def validate_media_dir(out_dir: Path, weeks: list[int]) -> list[str]:
    errors: list[str] = []
    total_bytes = 0
    for w in weeks:
        mp4 = out_dir / f"w{w}-uitleg.mp4"
        webm = out_dir / f"w{w}-uitleg.webm"
        vtt = out_dir / f"w{w}-uitleg.vtt"
        for p in (mp4, webm, vtt):
            if not p.is_file():
                errors.append(f"Missing media file: {p}")
                continue
            sz = p.stat().st_size
            total_bytes += sz
            if sz == 0:
                errors.append(f"Empty media file: {p}")
        if mp4.is_file():
            ok, msg = _check_mp4_faststart(mp4)
            if not ok:
                errors.append(msg)
            else:
                try:
                    with av.open(str(mp4)) as c:
                        if not c.streams.video:
                            errors.append(f"{mp4.name}: no video stream")
                except Exception as exc:
                    errors.append(f"{mp4.name}: PyAV decode failed: {exc}")
        if webm.is_file():
            head = webm.read_bytes()[:4]
            if head != b"\x1a\x45\xdf\xa3":
                errors.append(f"{webm.name}: invalid EBML magic {head!r}")
            else:
                try:
                    with av.open(str(webm)) as c:
                        if not c.streams.video:
                            errors.append(f"{webm.name}: no video stream")
                except Exception as exc:
                    errors.append(f"{webm.name}: PyAV decode failed: {exc}")
        if vtt.is_file():
            txt = vtt.read_text(encoding="utf-8")
            if not txt.startswith("WEBVTT"):
                errors.append(f"{vtt.name}: missing WEBVTT header")
            if re.search(r"west[\s_-]*" + r"poort", txt, re.IGNORECASE):
                errors.append(f"{vtt.name}: forbidden legacy campus reference")
            prev_start = -1.0
            cue_count = 0
            for m in re.finditer(r"(?m)^(\d{2}:\d{2}:\d{2}\.\d{3})\s+-->\s+(\d{2}:\d{2}:\d{2}\.\d{3})$", txt):
                st = _parse_vtt_ts(m.group(1))
                en = _parse_vtt_ts(m.group(2))
                if en <= st or st < prev_start:
                    errors.append(f"{vtt.name}: non-monotonic cue {m.group(0)}")
                prev_start = st
                cue_count += 1
            if cue_count < 1:
                errors.append(f"{vtt.name}: no subtitle cues found")
    if total_bytes > MAX_TOTAL_BYTES:
        errors.append(f"Total media size {total_bytes} exceeds limit {MAX_TOTAL_BYTES}")
    return errors


def _parse_weeks_arg(raw_weeks: list[str] | None) -> list[int]:
    if not raw_weeks:
        return [1, 2, 3, 4, 5]
    out: list[int] = []
    for tok in raw_weeks:
        for part in str(tok).split(","):
            part = part.strip()
            if not part:
                continue
            w = int(part)
            if w < 1 or w > 5:
                raise ValueError(f"Week must be 1..5, got {w}")
            if w not in out:
                out.append(w)
    return sorted(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build & validate ROC van Amsterdam micro-videos (.mp4/.webm/.vtt).")
    parser.add_argument("--weeks", nargs="+", default=None, help="Week numbers (1..5), default all 5.")
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "media", help="Output directory (default: media/).")
    parser.add_argument("--mux-audio", type=Path, default=None, help="Optional ElevenLabs audio directory to mux.")
    parser.add_argument("--check", action="store_true", help="Validate existing media files without rebuilding.")
    args = parser.parse_args(argv)

    weeks = _parse_weeks_arg(args.weeks)
    if args.check:
        errs = validate_media_dir(args.out_dir, weeks)
        if errs:
            for e in errs:
                print(f"FAIL: {e}", file=sys.stderr)
            return 1
        total_kb = sum(
            (args.out_dir / f"w{w}-uitleg.{ext}").stat().st_size
            for w in weeks
            for ext in ("mp4", "webm", "vtt")
        ) / 1024.0
        print(f"OK: Validated {len(weeks) * 3} media file(s) in {args.out_dir} ({total_kb:.1f} KiB total, 0 errors).")
        return 0

    lessons_data = load_lesson_data_js(REPO_ROOT / "src/lessons/lesson-data.js")
    for w in weeks:
        mp4, webm, vtt = build_week_media(w, lessons_data, args.out_dir, args.mux_audio)
        print(
            f"BUILT W{w}: {mp4.name} ({mp4.stat().st_size / 1024:.1f} KiB), "
            f"{webm.name} ({webm.stat().st_size / 1024:.1f} KiB), "
            f"{vtt.name} ({vtt.stat().st_size} B)"
        )

    errs = validate_media_dir(args.out_dir, weeks)
    if errs:
        for e in errs:
            print(f"FAIL: {e}", file=sys.stderr)
        return 1
    total_kb = sum(
        (args.out_dir / f"w{w}-uitleg.{ext}").stat().st_size
        for w in weeks
        for ext in ("mp4", "webm", "vtt")
    ) / 1024.0
    print(f"OK: Built & validated {len(weeks) * 3} media file(s) ({total_kb:.1f} KiB total, <= 6144 KiB).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
