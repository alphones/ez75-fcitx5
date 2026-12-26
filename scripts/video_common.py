#!/usr/bin/env python3
"""Shared rendering, typography, keyboard, audio synthesis, and GStreamer encoding utilities
for 輕鬆輸入法2027 promotional and tutorial videos (1920x1080 @ 30fps, H.264 + AAC)."""

import array
import math
import os
import random
import subprocess
import tempfile
import wave
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Optional, Set, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W = 1920
H = 1080
FPS = 30
SAMPLE_RATE = 44100
FRAME_BYTES = W * H * 3

FONT_REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
CJK_INDEX = 3   # Noto Sans CJK TC
MONO_INDEX = 8  # Noto Sans Mono CJK TC

# ---------------------------------------------------------------------------
# Fonts (cached)
# ---------------------------------------------------------------------------
@lru_cache(maxsize=64)
def f_reg(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_REG, size, index=CJK_INDEX)


@lru_cache(maxsize=64)
def f_bold(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD, size, index=CJK_INDEX)


@lru_cache(maxsize=64)
def f_mono(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size, index=MONO_INDEX)


# ---------------------------------------------------------------------------
# Easing & colors
# ---------------------------------------------------------------------------
def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_back(t: float) -> float:
    t = clamp01(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def hex_rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hex_rgba(h: str, a: int) -> Tuple[int, int, int, int]:
    r, g, b = hex_rgb(h)
    return (r, g, b, max(0, min(255, int(a))))


def lerp_rgb(c1, c2, t: float) -> Tuple[int, int, int]:
    if isinstance(c1, str):
        c1 = hex_rgb(c1)
    if isinstance(c2, str):
        c2 = hex_rgb(c2)
    t = clamp01(t)
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def fade_alpha(local_t: float, duration: float, fade_in: float = 0.35, fade_out: float = 0.35) -> float:
    a = 1.0
    if fade_in > 0 and local_t < fade_in:
        a = min(a, clamp01(local_t / fade_in))
    if fade_out > 0 and local_t > duration - fade_out:
        a = min(a, clamp01((duration - local_t) / fade_out))
    return a


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------
def text_width(draw: ImageDraw.ImageDraw, text: str, font) -> float:
    return draw.textlength(text, font=font)


def text_center(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((cx - tw / 2.0 - bbox[0], cy - th / 2.0 - bbox[1]), text, font=font, fill=fill)


def draw_pill(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    text: str,
    font,
    fill,
    text_fill,
    pad_x: int = 20,
    pad_y: int = 10,
    outline=None,
    outline_width: int = 2,
    center: bool = False,
) -> Tuple[float, float, float, float]:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pw = tw + pad_x * 2
    ph = th + pad_y * 2
    x0 = x - pw / 2.0 if center else x
    y0 = y - ph / 2.0 if center else y
    box = (x0, y0, x0 + pw, y0 + ph)
    draw.rounded_rectangle(box, radius=ph / 2.0, fill=fill, outline=outline, width=outline_width if outline else 0)
    text_center(draw, (box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0, text, font, text_fill)
    return box


def draw_glass_pill(
    img: Image.Image,
    x: float,
    y: float,
    text: str,
    font,
    fill_rgba,
    text_fill,
    pad_x: int = 20,
    pad_y: int = 10,
    outline_rgba=None,
    outline_width: int = 2,
    center: bool = False,
) -> Tuple[float, float, float, float]:
    """Draw a genuinely translucent RGBA pill composited onto an RGB image."""
    tmp_d = ImageDraw.Draw(img)
    bbox = tmp_d.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pw = int(round(tw + pad_x * 2))
    ph = int(round(th + pad_y * 2))
    x0 = int(round(x - pw / 2.0 if center else x))
    y0 = int(round(y - ph / 2.0 if center else y))
    overlay = Image.new("RGBA", (pw + 4, ph + 4), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    if isinstance(text_fill, str):
        tf = (*hex_rgb(text_fill), 255)
    elif len(text_fill) == 3:
        tf = (*text_fill, 255)
    else:
        tf = text_fill
    od.rounded_rectangle(
        [0, 0, pw, ph],
        radius=ph / 2.0,
        fill=fill_rgba,
        outline=outline_rgba,
        width=outline_width if outline_rgba else 0,
    )
    text_center(od, pw / 2.0, ph / 2.0, text, font, tf)
    img.paste(overlay, (x0, y0), overlay)
    return (x0, y0, x0 + pw, y0 + ph)


def draw_card(
    draw: ImageDraw.ImageDraw,
    box,
    radius: int = 20,
    fill="#FFFFFF",
    outline="#CBD5E1",
    width: int = 2,
    shadow_color="#CBD5E1",
    shadow_offset: int = 6,
):
    x0, y0, x1, y1 = box
    if shadow_color and shadow_offset > 0:
        draw.rounded_rectangle(
            [x0 + shadow_offset // 2, y0 + shadow_offset, x1 + shadow_offset // 2, y1 + shadow_offset],
            radius=radius,
            fill=shadow_color,
        )
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def draw_glass_card(
    img: Image.Image,
    box,
    radius: int = 24,
    fill_rgba=(15, 23, 42, 195),
    outline_rgba=(148, 163, 184, 70),
    width: int = 2,
):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    if x1 <= x0 or y1 <= y0:
        return
    overlay = Image.new("RGBA", (x1 - x0 + 4, y1 - y0 + 4), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle(
        [0, 0, x1 - x0, y1 - y0],
        radius=radius,
        fill=fill_rgba,
        outline=outline_rgba,
        width=width,
    )
    img.paste(overlay, (x0, y0), overlay)


def draw_checkmark(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    r: float,
    bg_color="#16A34A",
    fg_color="#FFFFFF",
    line_width: int = 4,
):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg_color)
    pts = [
        (cx - r * 0.44, cy + r * 0.02),
        (cx - r * 0.12, cy + r * 0.34),
        (cx + r * 0.46, cy - r * 0.30),
    ]
    draw.line(pts, fill=fg_color, width=line_width, joint="curve")


def draw_check_inline(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    size: float = 22,
    checked: bool = True,
    bg="#2563EB",
    border="#94A3B8",
):
    box = [x, y, x + size, y + size]
    if checked:
        draw.rounded_rectangle(box, radius=5, fill=bg, outline=bg, width=2)
        pts = [
            (x + size * 0.22, y + size * 0.52),
            (x + size * 0.43, y + size * 0.74),
            (x + size * 0.78, y + size * 0.28),
        ]
        draw.line(pts, fill="#FFFFFF", width=max(2, int(size * 0.13)), joint="curve")
    else:
        draw.rounded_rectangle(box, radius=5, fill="#FFFFFF", outline=border, width=2)


def draw_number_badge(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, num: str, bg, fg="#FFFFFF", font=None):
    if font is None:
        font = f_bold(max(14, int(r * 1.15)))
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg)
    text_center(draw, cx, cy, num, font, fg)


def draw_arrow(draw: ImageDraw.ImageDraw, x0: float, y0: float, x1: float, y1: float, color, width: int = 5, head: float = 16):
    draw.line([(x0, y0), (x1, y1)], fill=color, width=width)
    angle = math.atan2(y1 - y0, x1 - x0)
    left = (x1 - head * math.cos(angle - 0.52), y1 - head * math.sin(angle - 0.52))
    right = (x1 - head * math.cos(angle + 0.52), y1 - head * math.sin(angle + 0.52))
    draw.polygon([(x1, y1), left, right], fill=color)


def draw_progress_bar(img: Image.Image, progress: float, bar_color="#38BDF8", track_color="#1E293B"):
    d = ImageDraw.Draw(img)
    p = clamp01(progress)
    y0 = H - 8
    d.rectangle([0, y0, W, H], fill=track_color)
    if p > 0:
        d.rectangle([0, y0, int(W * p), H], fill=bar_color)


def draw_subtitle(img: Image.Image, text: str, alpha: float = 1.0, dark: bool = True):
    if not text or alpha <= 0.01:
        return
    alpha = clamp01(alpha)
    font = f_bold(32)
    tmp_d = ImageDraw.Draw(img)
    bbox = tmp_d.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    pad_x, pad_y = 38, 16
    pw = min(1720, tw + pad_x * 2)
    ph = th + pad_y * 2
    x0 = int((W - pw) / 2.0)
    y0 = int(956 + (1.0 - ease_out_cubic(alpha)) * 12)
    overlay = Image.new("RGBA", (int(pw) + 4, int(ph) + 4), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    if dark:
        bg = (8, 15, 32, int(218 * alpha))
        bd = (56, 189, 248, int(115 * alpha))
        tf = (241, 245, 249, int(255 * alpha))
    else:
        bg = (15, 23, 42, int(228 * alpha))
        bd = (59, 130, 246, int(150 * alpha))
        tf = (255, 255, 255, int(255 * alpha))
    od.rounded_rectangle([0, 0, int(pw), int(ph)], radius=int(ph / 2), fill=bg, outline=bd, width=2)
    text_center(od, pw / 2.0, ph / 2.0, text, font, tf)
    img.paste(overlay, (x0, y0), overlay)


def draw_gradient_bar(img: Image.Image, box, color_left, color_right, radius: int = 4):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    bw, bh = max(1, x1 - x0), max(1, y1 - y0)
    grad = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    c1 = hex_rgb(color_left) if isinstance(color_left, str) else color_left
    c2 = hex_rgb(color_right) if isinstance(color_right, str) else color_right
    for x in range(bw):
        t = x / max(1, bw - 1)
        rgb = lerp_rgb(c1, c2, t)
        gd.line([(x, 0), (x, bh)], fill=(rgb[0], rgb[1], rgb[2], 255))
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=radius, fill=255)
    img.paste(grad, (x0, y0), mask)


# ---------------------------------------------------------------------------
# Pre-rendered backgrounds (fast per-frame copying)
# ---------------------------------------------------------------------------
def _make_radial_glow(size: int, color_rgb: Tuple[int, int, int], max_alpha: int) -> Image.Image:
    # Draw concentric soft circles at reduced resolution then blur/upscale
    s = 256
    g = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    cx = s / 2.0
    for i in range(28, 0, -1):
        frac = i / 28.0
        r = cx * frac
        a = int(max_alpha * ((1.0 - frac) ** 2.2))
        gd.ellipse([cx - r, cx - r, cx + r, cx + r], fill=(*color_rgb, a))
    g = g.filter(ImageFilter.GaussianBlur(10))
    return g.resize((size, size), Image.Resampling.BILINEAR)


@lru_cache(maxsize=1)
def make_dark_tech_bg() -> Image.Image:
    # Vertical gradient from #060A14 to #0E172B
    strip = Image.new("RGB", (1, H))
    top = hex_rgb("#060A14")
    mid = hex_rgb("#0B1224")
    bot = hex_rgb("#0F1A33")
    for y in range(H):
        t = y / (H - 1)
        if t < 0.55:
            c = lerp_rgb(top, mid, t / 0.55)
        else:
            c = lerp_rgb(mid, bot, (t - 0.55) / 0.45)
        strip.putpixel((0, y), c)
    img = strip.resize((W, H), Image.Resampling.NEAREST).convert("RGBA")

    # Soft cyan and indigo glow blobs
    glow_cyan = _make_radial_glow(980, hex_rgb("#06B6D4"), 78)
    glow_indigo = _make_radial_glow(1100, hex_rgb("#6366F1"), 82)
    glow_violet = _make_radial_glow(760, hex_rgb("#A855F7"), 46)
    img.alpha_composite(glow_indigo, (-220, -240))
    img.alpha_composite(glow_cyan, (1120, 340))
    img.alpha_composite(glow_violet, (640, -320))

    # Subtle dot matrix grid
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    dot_color = (148, 163, 184, 24)
    for gx in range(48, W, 64):
        for gy in range(48, H, 64):
            gd.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=dot_color)
    img.alpha_composite(grid)
    return img.convert("RGB")


@lru_cache(maxsize=1)
def make_light_guide_bg() -> Image.Image:
    strip = Image.new("RGB", (1, H))
    top = hex_rgb("#F8FAFC")
    bot = hex_rgb("#EEF2F8")
    for y in range(H):
        strip.putpixel((0, y), lerp_rgb(top, bot, y / (H - 1)))
    img = strip.resize((W, H), Image.Resampling.NEAREST).convert("RGBA")

    # Very subtle blue/teal corner ambient glow
    g_blue = _make_radial_glow(900, hex_rgb("#3B82F6"), 26)
    g_teal = _make_radial_glow(820, hex_rgb("#14B8A6"), 22)
    img.alpha_composite(g_blue, (-300, -260))
    img.alpha_composite(g_teal, (1320, 520))

    # Faint dot texture
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for gx in range(60, W, 80):
        for gy in range(120, H, 80):
            gd.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=(148, 163, 184, 34))
    img.alpha_composite(grid)
    return img.convert("RGB")


# ---------------------------------------------------------------------------
# Interactive Mini ANSI Keyboard with real EZ75 radicals
# ---------------------------------------------------------------------------
# Each entry: (key_id, label, radical, width_u, zone)
# zone in {"num", "alpha", "punct", "lookup", "mod", "space"}
EZ_KB_ROWS = [
    [
        ("`", "`", "ㄏ", 1.0, "punct"),
        ("1", "1", "│", 1.0, "num"),
        ("2", "2", "車", 1.0, "num"),
        ("3", "3", "糸", 1.0, "num"),
        ("4", "4", "言", 1.0, "num"),
        ("5", "5", "貝", 1.0, "num"),
        ("6", "6", "雨", 1.0, "num"),
        ("7", "7", "ㄇ", 1.0, "num"),
        ("8", "8", "八", 1.0, "num"),
        ("9", "9", "耳", 1.0, "num"),
        ("0", "0", "鳥", 1.0, "num"),
        ("-", "-", "ㄦ", 1.0, "punct"),
        ("=", "=", "母", 1.0, "punct"),
        ("BS", "Back", "", 1.8, "mod"),
    ],
    [
        ("TAB", "Tab", "", 1.4, "mod"),
        ("q", "Q", "手", 1.0, "alpha"),
        ("w", "W", "田", 1.0, "alpha"),
        ("e", "E", "水", 1.0, "alpha"),
        ("r", "R", "口", 1.0, "alpha"),
        ("t", "T", "廾", 1.0, "alpha"),
        ("y", "Y", "、", 1.0, "alpha"),
        ("u", "U", "山", 1.0, "alpha"),
        ("i", "I", "戈", 1.0, "alpha"),
        ("o", "O", "人", 1.0, "alpha"),
        ("p", "P", "心", 1.0, "alpha"),
        ("[", "[", "匚", 1.0, "punct"),
        ("]", "]", "】", 1.0, "punct"),
        ("\\", "\\", "詞音", 1.4, "lookup"),
    ],
    [
        ("CAPS", "Caps", "", 1.65, "mod"),
        ("a", "A", "日", 1.0, "alpha"),
        ("s", "S", "尸", 1.0, "alpha"),
        ("d", "D", "木", 1.0, "alpha"),
        ("f", "F", "火", 1.0, "alpha"),
        ("g", "G", "土", 1.0, "alpha"),
        ("h", "H", "竹", 1.0, "alpha"),
        ("j", "J", "十", 1.0, "alpha"),
        ("k", "K", "大", 1.0, "alpha"),
        ("l", "L", "中", 1.0, "alpha"),
        (";", ";", "寸", 1.0, "punct"),
        ("'", "'", "Ｌ", 1.0, "punct"),
        ("ENT", "Enter", "", 2.15, "mod"),
    ],
    [
        ("LSH", "Shift", "", 2.15, "mod"),
        ("z", "Z", "Ｚ", 1.0, "alpha"),
        ("x", "X", "又", 1.0, "alpha"),
        ("c", "C", "金", 1.0, "alpha"),
        ("v", "V", "女", 1.0, "alpha"),
        ("b", "B", "月", 1.0, "alpha"),
        ("n", "N", "弓", 1.0, "alpha"),
        ("m", "M", "一", 1.0, "alpha"),
        (",", ",", "／", 1.0, "punct"),
        (".", ".", "＼", 1.0, "punct"),
        ("/", "/", "ㄥ", 1.0, "punct"),
        ("RSH", "Shift", "", 2.65, "mod"),
    ],
    [
        ("CTRL", "Ctrl", "", 1.4, "mod"),
        ("SUP", "Super", "", 1.2, "mod"),
        ("ALT", "Alt", "", 1.2, "mod"),
        ("SPACE", "Space  選字 / 翻頁", "", 6.4, "space"),
        ("RALT", "Alt", "", 1.2, "mod"),
        ("LEFT", "←", "", 1.1, "mod"),
        ("RIGHT", "→", "", 1.1, "mod"),
        ("RCTL", "Ctrl", "", 1.2, "mod"),
    ],
]


def draw_mini_keyboard(
    img: Image.Image,
    x: float,
    y: float,
    scale: float = 1.0,
    active_keys: Optional[Set[str]] = None,
    zone_highlight: Optional[str] = None,
    dark: bool = False,
):
    if active_keys is None:
        active_keys = set()
    d = ImageDraw.Draw(img)
    u = 68.0 * scale
    kh = 60.0 * scale
    gap = 6.0 * scale
    pad = 16.0 * scale

    total_u = 14.8
    kb_w = total_u * u + 13 * gap + pad * 2
    kb_h = len(EZ_KB_ROWS) * kh + (len(EZ_KB_ROWS) - 1) * gap + pad * 2

    frame_fill = "#0F172A" if dark else "#E2E8F0"
    frame_bd = "#334155" if dark else "#94A3B8"
    if not dark:
        d.rounded_rectangle([x + 3, y + 6, x + kb_w + 3, y + kb_h + 6], radius=int(18 * scale), fill="#CBD5E1")
    d.rounded_rectangle([x, y, x + kb_w, y + kb_h], radius=int(18 * scale), fill=frame_fill, outline=frame_bd, width=2)

    fn_lbl = f_mono(max(10, int(13 * scale)), bold=True)
    fn_rad = f_bold(max(11, int(18 * scale)))
    fn_mod = f_bold(max(10, int(13 * scale)))

    zone_palettes_light = {
        "num": ("#EFF6FF", "#60A5FA", "#1D4ED8", "#0F172A"),
        "alpha": ("#FFFFFF", "#CBD5E1", "#475569", "#0F172A"),
        "punct": ("#FFFBEB", "#FBBF24", "#B45309", "#0F172A"),
        "lookup": ("#F5F3FF", "#A78BFA", "#6D28D9", "#4C1D95"),
        "mod": ("#F1F5F9", "#CBD5E1", "#64748B", "#475569"),
        "space": ("#F8FAFC", "#CBD5E1", "#64748B", "#475569"),
    }
    zone_palettes_dark = {
        "num": ("#172554", "#38BDF8", "#7DD3FC", "#E0F2FE"),
        "alpha": ("#1E293B", "#475569", "#94A3B8", "#F8FAFC"),
        "punct": ("#451A03", "#F59E0B", "#FCD34D", "#FEF3C7"),
        "lookup": ("#2E1065", "#A78BFA", "#DDD6FE", "#F5F3FF"),
        "mod": ("#0F172A", "#334155", "#64748B", "#94A3B8"),
        "space": ("#1E293B", "#475569", "#64748B", "#CBD5E1"),
    }
    pal = zone_palettes_dark if dark else zone_palettes_light

    cur_y = y + pad
    for row in EZ_KB_ROWS:
        cur_x = x + pad
        row_u = sum(k[3] for k in row)
        row_gaps = len(row) - 1
        # Fit row cleanly into exact frame inner width
        inner_w = kb_w - pad * 2
        row_scale = (inner_w - row_gaps * gap) / (row_u * u)

        for key_id, label, rad, wu, zone in row:
            kw = wu * u * row_scale
            is_active = key_id in active_keys or key_id.lower() in active_keys
            is_z_hl = zone_highlight is not None and zone == zone_highlight
            is_dim = zone_highlight is not None and zone != zone_highlight and not is_active

            fill, bd, lbl_col, rad_col = pal[zone]
            dy = 0.0
            if is_active:
                fill = "#0EA5E9" if dark else "#2563EB"
                bd = "#7DD3FC" if dark else "#1D4ED8"
                lbl_col = "#E0F2FE"
                rad_col = "#FFFFFF"
                dy = 3.0 * scale
            elif is_z_hl:
                if zone == "num":
                    fill, bd, lbl_col, rad_col = "#DBEAFE", "#2563EB", "#1E40AF", "#1E3A8A"
                elif zone == "alpha":
                    fill, bd, lbl_col, rad_col = "#CCFBF1", "#0D9488", "#0F766E", "#134E4A"
                elif zone == "punct":
                    fill, bd, lbl_col, rad_col = "#FEF3C7", "#D97706", "#B45309", "#78350F"
                elif zone == "lookup":
                    fill, bd, lbl_col, rad_col = "#EDE9FE", "#7C3AED", "#5B21B6", "#4C1D95"
            elif is_dim:
                fill = "#131C2E" if dark else "#F1F5F9"
                bd = "#1E293B" if dark else "#E2E8F0"
                lbl_col = "#475569" if dark else "#94A3B8"
                rad_col = "#475569" if dark else "#94A3B8"

            box = [cur_x, cur_y + dy, cur_x + kw, cur_y + kh + dy]
            if not is_active:
                # Tiny keycap depth lip
                lip = "#020617" if dark else "#CBD5E1"
                d.rounded_rectangle([box[0], box[1] + 2 * scale, box[2], box[3] + 2 * scale], radius=int(8 * scale), fill=lip)
            d.rounded_rectangle(
                box,
                radius=int(8 * scale),
                fill=fill,
                outline=bd,
                width=2 if (is_active or is_z_hl) else 1,
            )

            if rad:
                d.text((box[0] + 7 * scale, box[1] + 4 * scale), label, font=fn_lbl, fill=lbl_col)
                rfont = f_bold(max(10, int((15 if len(rad) > 1 else 20) * scale)))
                text_center(d, (box[0] + box[2]) / 2.0 + (4 * scale if len(rad) == 1 else 0), box[1] + kh * 0.62, rad, rfont, rad_col)
            else:
                text_center(d, (box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0, label, fn_mod, rad_col if zone == "space" else lbl_col)

            cur_x += kw + gap
        cur_y += kh + gap


# ---------------------------------------------------------------------------
# Pure-Python Audio Synthesizer (BGM + synced SFX, zero external deps)
# ---------------------------------------------------------------------------
class AudioSynth:
    def __init__(self, duration_sec: float, sample_rate: int = SAMPLE_RATE):
        self.duration_sec = duration_sec
        self.sr = sample_rate
        self.n = int(round(duration_sec * sample_rate))
        self.left = array.array("f", [0.0]) * self.n
        self.right = array.array("f", [0.0]) * self.n
        self.rng = random.Random(2027)

    def _add_stereo(self, idx: int, l_val: float, r_val: float):
        if 0 <= idx < self.n:
            self.left[idx] += l_val
            self.right[idx] += r_val

    def _add_pad_chord(self, t0: float, dur: float, freqs: Iterable[float], amp: float = 0.055):
        start = max(0, int(t0 * self.sr))
        end = min(self.n, int((t0 + dur) * self.sr))
        if end <= start:
            return
        total = end - start
        inv_sr = 1.0 / self.sr
        attack = int(min(0.45 * self.sr, total * 0.30))
        release = int(min(0.60 * self.sr, total * 0.35))
        freqs = list(freqs)
        scale = amp / max(1, len(freqs))
        for j, f in enumerate(freqs):
            w = 2.0 * math.pi * f * inv_sr
            pan = -0.35 + 0.7 * (j / max(1, len(freqs) - 1)) if len(freqs) > 1 else 0.0
            gl = math.sqrt(0.5 * (1.0 - pan)) * scale
            gr = math.sqrt(0.5 * (1.0 + pan)) * scale
            # Slight detune for warmth
            w2 = w * 1.0022
            for k in range(total):
                if k < attack:
                    env = k / max(1, attack)
                elif k > total - release:
                    env = (total - k) / max(1, release)
                else:
                    env = 1.0
                env = env * env * (3.0 - 2.0 * env)  # smoothstep
                s = 0.65 * math.sin(k * w) + 0.25 * math.sin(k * w2) + 0.10 * math.sin(2.0 * k * w)
                val = s * env
                idx = start + k
                self.left[idx] += val * gl
                self.right[idx] += val * gr

    def _add_pluck(self, t0: float, freq: float, dur: float = 0.65, amp: float = 0.06, pan: float = 0.0):
        start = max(0, int(t0 * self.sr))
        end = min(self.n, int((t0 + dur) * self.sr))
        if end <= start:
            return
        total = end - start
        inv_sr = 1.0 / self.sr
        w = 2.0 * math.pi * freq * inv_sr
        gl = math.sqrt(0.5 * (1.0 - pan)) * amp
        gr = math.sqrt(0.5 * (1.0 + pan)) * amp
        att = max(1, int(0.008 * self.sr))
        decay_rate = 5.5 / max(0.05, dur)
        for k in range(total):
            t = k * inv_sr
            env = (k / att) if k < att else math.exp(-decay_rate * (t - 0.008))
            s = 0.78 * math.sin(k * w) + 0.18 * math.sin(2.0 * k * w) + 0.04 * math.sin(3.0 * k * w)
            val = s * env
            idx = start + k
            self.left[idx] += val * gl
            self.right[idx] += val * gr

    def _add_soft_bass(self, t0: float, freq: float, dur: float, amp: float = 0.08):
        start = max(0, int(t0 * self.sr))
        end = min(self.n, int((t0 + dur) * self.sr))
        if end <= start:
            return
        total = end - start
        inv_sr = 1.0 / self.sr
        w = 2.0 * math.pi * freq * inv_sr
        att = max(1, int(0.015 * self.sr))
        for k in range(total):
            t = k * inv_sr
            env = (k / att) if k < att else math.exp(-3.2 * (t - 0.015))
            val = (0.88 * math.sin(k * w) + 0.12 * math.sin(2.0 * k * w)) * env * amp
            idx = start + k
            self.left[idx] += val
            self.right[idx] += val

    def _add_tick(self, t0: float, amp: float = 0.016, freq: float = 5200.0):
        start = max(0, int(t0 * self.sr))
        total = int(0.025 * self.sr)
        inv_sr = 1.0 / self.sr
        for k in range(total):
            idx = start + k
            if idx >= self.n:
                break
            t = k * inv_sr
            env = math.exp(-160.0 * t)
            noise = self.rng.uniform(-1.0, 1.0)
            val = (0.55 * noise + 0.45 * math.sin(2.0 * math.pi * freq * t)) * env * amp
            self.left[idx] += val * 0.85
            self.right[idx] += val

    def add_promo_bgm(self):
        """Uplifting 108 BPM ambient-tech chord progression (Am9 -> Fmaj7 -> Cmaj7 -> G6)."""
        beat = 60.0 / 108.0
        bar = beat * 4.0
        chords = [
            # (bass, pad_freqs, arp_freqs)
            (110.00, [220.00, 261.63, 329.63, 392.00, 493.88], [329.63, 392.00, 493.88, 523.25]),  # Am9
            (87.31,  [174.61, 220.00, 261.63, 329.63],         [261.63, 329.63, 440.00, 523.25]),  # Fmaj7
            (130.81, [261.63, 329.63, 392.00, 493.88],         [329.63, 392.00, 493.88, 659.25]),  # Cmaj7
            (98.00,  [196.00, 246.94, 293.66, 329.63],         [293.66, 329.63, 392.00, 493.88]),  # G6
        ]
        t = 0.0
        bar_idx = 0
        while t < self.duration_sec:
            bass, pad, arp = chords[bar_idx % len(chords)]
            self._add_pad_chord(t, bar + 0.15, pad, amp=0.14)
            # Rhythmic soft bass pulse on beats 0 and 2.5
            self._add_soft_bass(t, bass, beat * 1.8, amp=0.10)
            self._add_soft_bass(t + beat * 2.5, bass, beat * 1.3, amp=0.07)
            # Delicate 8th-note synth pluck arpeggio
            for step in range(8):
                st = t + step * (beat * 0.5)
                if st >= self.duration_sec:
                    break
                f = arp[step % len(arp)] * (2.0 if step in (5, 7) else 1.0)
                pan = -0.45 if step % 2 == 0 else 0.45
                self._add_pluck(st, f, dur=0.52, amp=0.036 if step % 2 == 0 else 0.024, pan=pan)
                if step % 2 == 1:
                    self._add_tick(st, amp=0.012, freq=6200.0)
            # Subtle kick-like soft thump on beats 0 and 2
            for b_off in (0.0, 2.0):
                bt = t + b_off * beat
                if bt < self.duration_sec:
                    self._add_soft_bass(bt, 62.0, 0.16, amp=0.085)
            t += bar
            bar_idx += 1

    def add_tutorial_bgm(self):
        """Gentle 92 BPM warm marimba / lo-fi instructional progression (C -> G -> Am -> F)."""
        beat = 60.0 / 92.0
        bar = beat * 4.0
        chords = [
            (130.81, [261.63, 329.63, 392.00], [523.25, 659.25, 783.99, 659.25]),  # C
            (98.00,  [196.00, 246.94, 293.66], [392.00, 493.88, 587.33, 493.88]),  # G
            (110.00, [220.00, 261.63, 329.63], [440.00, 523.25, 659.25, 523.25]),  # Am
            (87.31,  [174.61, 220.00, 261.63], [349.23, 440.00, 523.25, 440.00]),  # F
        ]
        t = 0.0
        bar_idx = 0
        while t < self.duration_sec:
            bass, pad, mel = chords[bar_idx % len(chords)]
            self._add_pad_chord(t, bar + 0.25, pad, amp=0.10)
            self._add_soft_bass(t, bass, bar * 0.65, amp=0.065)
            for b in range(4):
                mt = t + b * beat
                if mt >= self.duration_sec:
                    break
                pan = -0.28 if b % 2 == 0 else 0.28
                self._add_pluck(mt, mel[b], dur=0.72, amp=0.032, pan=pan)
                if b in (1, 3):
                    self._add_tick(mt, amp=0.007, freq=4200.0)
            t += bar
            bar_idx += 1

    # Synced SFX
    def add_keyclick(self, t0: float, amp: float = 0.11):
        start = max(0, int(t0 * self.sr))
        total = int(0.022 * self.sr)
        inv_sr = 1.0 / self.sr
        pitch = 1850.0 + self.rng.uniform(-160.0, 220.0)
        for k in range(total):
            idx = start + k
            if idx >= self.n:
                break
            t = k * inv_sr
            env = math.exp(-210.0 * t)
            click = math.sin(2.0 * math.pi * pitch * t) * 0.55 + self.rng.uniform(-1.0, 1.0) * 0.45
            body = math.sin(2.0 * math.pi * 240.0 * t) * math.exp(-150.0 * t) * 0.35
            val = (click * env + body) * amp
            self.left[idx] += val
            self.right[idx] += val

    def add_space_click(self, t0: float, amp: float = 0.13):
        start = max(0, int(t0 * self.sr))
        total = int(0.032 * self.sr)
        inv_sr = 1.0 / self.sr
        for k in range(total):
            idx = start + k
            if idx >= self.n:
                break
            t = k * inv_sr
            env = math.exp(-155.0 * t)
            thock = math.sin(2.0 * math.pi * 175.0 * t) * 0.65 + self.rng.uniform(-1.0, 1.0) * 0.35
            val = thock * env * amp
            self.left[idx] += val
            self.right[idx] += val

    def add_chime(self, t0: float, freq: float = 659.25, amp: float = 0.085):
        self._add_pluck(t0, freq, dur=0.55, amp=amp, pan=-0.12)
        self._add_pluck(t0 + 0.06, freq * 1.498, dur=0.65, amp=amp * 0.72, pan=0.14)

    def add_whoosh(self, t0: float, dur: float = 0.24, amp: float = 0.055):
        start = max(0, int(t0 * self.sr))
        total = int(dur * self.sr)
        lp = 0.0
        for k in range(total):
            idx = start + k
            if idx >= self.n:
                break
            u = k / max(1, total)
            env = math.sin(math.pi * u) ** 1.6
            # Low-passed noise sweep
            alpha = 0.04 + 0.22 * math.sin(math.pi * u)
            n = self.rng.uniform(-1.0, 1.0)
            lp = lp + alpha * (n - lp)
            val = lp * env * amp
            pan = -0.5 + u
            self.left[idx] += val * (1.0 - max(0.0, pan))
            self.right[idx] += val * (1.0 + min(0.0, pan))

    def write_wav(self, path: Path):
        fade_in_n = int(0.8 * self.sr)
        fade_out_n = int(1.8 * self.sr)
        out = array.array("h", [0]) * (self.n * 2)
        for i in range(self.n):
            env = 1.0
            if i < fade_in_n:
                env = i / max(1, fade_in_n)
            elif i >= self.n - fade_out_n:
                env = (self.n - 1 - i) / max(1, fade_out_n)
            l = math.tanh(self.left[i] * env * 1.25) * 0.84
            r = math.tanh(self.right[i] * env * 1.25) * 0.84
            out[2 * i] = int(max(-32767, min(32767, l * 32767.0)))
            out[2 * i + 1] = int(max(-32767, min(32767, r * 32767.0)))
        path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(self.sr)
            wf.writeframes(out.tobytes())


# ---------------------------------------------------------------------------
# Streaming GStreamer H.264 + AAC MP4 Encoder
# ---------------------------------------------------------------------------
class VideoEncoder:
    def __init__(self, out_mp4: Path, wav_path: Path, width: int = W, height: int = H, fps: int = FPS, bitrate_kbps: int = 5500):
        self.out_mp4 = Path(out_mp4)
        self.wav_path = Path(wav_path)
        self.width = width
        self.height = height
        self.fps = fps
        self.bitrate_kbps = bitrate_kbps
        self.proc: Optional[subprocess.Popen] = None
        self.log_file = None
        self.log_path: Optional[Path] = None

    def __enter__(self):
        self.out_mp4.parent.mkdir(parents=True, exist_ok=True)
        fd, lp = tempfile.mkstemp(prefix="gst_enc_", suffix=".log")
        os.close(fd)
        self.log_path = Path(lp)
        self.log_file = open(self.log_path, "wb")
        blocksize = self.width * self.height * 3
        cmd = [
            "gst-launch-1.0", "-e",
            "fdsrc", "fd=0", f"blocksize={blocksize}",
            "!", "rawvideoparse",
            f"width={self.width}", f"height={self.height}",
            f"framerate={self.fps}/1", "format=rgb",
            "!", "videoconvert",
            "!", "video/x-raw,format=I420",
            "!", "queue",
            "!", "x264enc", f"bitrate={self.bitrate_kbps}", "speed-preset=fast", "key-int-max=60",
            "!", "video/x-h264,profile=main",
            "!", "h264parse",
            "!", "queue",
            "!", "mux.",
            "filesrc", f"location={self.wav_path}",
            "!", "wavparse",
            "!", "audioconvert",
            "!", "audioresample",
            "!", "queue",
            "!", "avenc_aac", "bitrate=192000",
            "!", "aacparse",
            "!", "queue",
            "!", "mux.",
            "mp4mux", "name=mux", "faststart=true",
            "!", "filesink", f"location={self.out_mp4}",
        ]
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=self.log_file,
        )
        return self

    def write_frame(self, img: Image.Image):
        assert self.proc and self.proc.stdin
        rgb = img if img.mode == "RGB" else img.convert("RGB")
        self.proc.stdin.write(rgb.tobytes())

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.proc:
            if self.proc.stdin and not self.proc.stdin.closed:
                self.proc.stdin.close()
            rc = self.proc.wait()
            if self.log_file:
                self.log_file.close()
            if exc_type is None and rc != 0:
                err = self.log_path.read_text(errors="replace") if self.log_path else ""
                raise RuntimeError(f"GStreamer exited with code {rc}:\n{err}")
        if self.log_path and self.log_path.exists():
            self.log_path.unlink(missing_ok=True)
