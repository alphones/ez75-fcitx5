#!/usr/bin/env python3
"""Generate promotional video for 輕鬆輸入法2027 (1920x1080, 30fps, ~48s, dark modern tech style)."""

import math
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw

from video_common import (
    FPS, H, W, AudioSynth, VideoEncoder, clamp01, draw_arrow, draw_card, draw_checkmark,
    draw_glass_card, draw_glass_pill, draw_gradient_bar, draw_number_badge, draw_pill,
    draw_progress_bar, draw_subtitle, ease_in_out_cubic, ease_out_back,
    ease_out_cubic, f_bold, f_mono, f_reg, fade_alpha, hex_rgb, hex_rgba,
    lerp, lerp_rgb, make_dark_tech_bg, text_center, text_width,
)

ROOT = Path(__file__).resolve().parent.parent
OUT_MP4 = ROOT / "videos" / "ez75-2027-promo.mp4"
DURATION = 48.0
TOTAL_FRAMES = int(round(DURATION * FPS))

# Scene boundaries (seconds)
S1 = (0.0, 6.5)    # Hero reveal
S2 = (6.5, 15.5)   # Live typing HUD + Bigram intelligence
S3 = (15.5, 23.5)  # Zhuyin reverse lookup + Temp English
S4 = (23.5, 31.5)  # Auto-phrase learning + modern Taiwan vocab
S5 = (31.5, 40.5)  # Performance & footprint dashboard
S6 = (40.5, 48.0)  # Outro CTA

# Precomputed drifting background radicals for Scene 1 & Scene 6
FLOAT_RADICALS = [
    (160, 190, "雨", 0.35, 120, "#38BDF8"),
    (360, 740, "日", 0.25, 140, "#818CF8"),
    (1740, 210, "月", 0.30, 130, "#A855F7"),
    (1610, 760, "田", 0.28, 115, "#22D3EE"),
    (820, 140, "人", 0.22, 92, "#60A5FA"),
    (1240, 820, "心", 0.24, 96, "#34D399"),
    (250, 470, "一", 0.20, 105, "#818CF8"),
    (1520, 480, "十", 0.26, 108, "#38BDF8"),
]


def draw_floating_radicals(img: Image.Image, t: float, strength: float = 1.0):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for bx, by, ch, spd, sz, col in FLOAT_RADICALS:
        dy = math.sin(t * spd * 2.2 + bx * 0.01) * 18.0
        dx = math.cos(t * spd * 1.4 + by * 0.01) * 10.0
        a = int((22 + 12 * math.sin(t * 1.2 + bx)) * strength)
        text_center(ld, bx + dx, by + dy, ch, f_bold(sz), hex_rgba(col, a))
    img.paste(layer, (0, 0), layer)


def draw_section_label(img: Image.Image, badge: str, title: str, t_local: float, accent="#38BDF8"):
    p = ease_out_cubic(t_local / 0.55)
    dy = (1.0 - p) * 18.0
    draw_glass_pill(
        img, 96, 68 + dy, badge, f_bold(22),
        fill_rgba=hex_rgba(accent, 44),
        text_fill=accent,
        pad_x=22, pad_y=8,
        outline_rgba=hex_rgba(accent, 165),
        outline_width=2,
    )
    d = ImageDraw.Draw(img)
    d.text((96, 126 + dy), title, font=f_bold(52), fill="#F8FAFC")


def render_scene1(img: Image.Image, t: float):
    lt = t - S1[0]
    dur = S1[1] - S1[0]
    draw_floating_radicals(img, t, strength=1.2)
    d = ImageDraw.Draw(img)

    # Top glowing pill badge
    p_badge = ease_out_cubic(lt / 0.6)
    draw_glass_pill(
        img, W / 2, 268 + (1 - p_badge) * 20,
        "LINUX FCITX 5  -  全新進化版本",
        f_bold(24),
        fill_rgba=hex_rgba("#0EA5E9", 48),
        text_fill="#7DD3FC",
        pad_x=30, pad_y=12,
        outline_rgba=hex_rgba("#38BDF8", 210),
        outline_width=2,
        center=True,
    )
    d = ImageDraw.Draw(img)

    # Main title
    p_title = ease_out_back(clamp01((lt - 0.18) / 0.75))
    ty = 408 + (1 - clamp01((lt - 0.18) / 0.65)) * 34
    text_center(d, W / 2, ty, "輕鬆輸入法 2027", f_bold(126), "#FFFFFF")

    # Subtitle line
    p_sub = ease_out_cubic((lt - 0.55) / 0.65)
    bar_w = int(680 * ease_out_cubic((lt - 0.45) / 0.75))
    if bar_w > 4:
        draw_gradient_bar(img, [W / 2 - bar_w / 2, 502, W / 2 + bar_w / 2, 512], "#06B6D4", "#8B5CF6", radius=5)

    d = ImageDraw.Draw(img)
    if p_sub > 0.01:
        sub_col = lerp_rgb("#0F172A", "#CBD5E1", p_sub)
        text_center(d, W / 2, 578 + (1 - p_sub) * 14, "經典輕鬆輸入法，為現代 Linux 桌面重新鍛造", f_reg(40), sub_col)

    # 3 feature chips
    chips = [
        ("265,811 筆精煉詞庫", "#38BDF8"),
        ("MRU + Bigram 智慧排序", "#A78BFA"),
        ("232 KB 極速引擎", "#34D399"),
    ]
    chip_w = 340
    gap = 28
    sx = W / 2 - (chip_w * 3 + gap * 2) / 2
    for i, (label, col) in enumerate(chips):
        pc = ease_out_cubic((lt - 0.95 - i * 0.18) / 0.55)
        if pc > 0.02:
            cx0 = sx + i * (chip_w + gap)
            cy0 = 678 + (1 - pc) * 20
            draw_glass_card(img, [cx0, cy0, cx0 + chip_w, cy0 + 68], radius=34, fill_rgba=(15, 23, 42, int(205 * pc)), outline_rgba=hex_rgba(col, int(185 * pc)), width=2)
            dc = ImageDraw.Draw(img)
            text_center(dc, cx0 + chip_w / 2, cy0 + 34, label, f_bold(24), "#F1F5F9")

    draw_subtitle(img, "經典輕鬆輸入法全面升級：更聰明、更輕巧、更順手", fade_alpha(lt, dur, 0.7, 0.4), dark=True)


def render_scene2(img: Image.Image, t: float):
    lt = t - S2[0]
    dur = S2[1] - S2[0]
    draw_section_label(img, "智慧排序引擎", "打字更懂你的語境，常用詞自動浮上第 1 位", lt, "#38BDF8")

    # Left dark editor window
    ed_box = [96, 224, 1188, 868]
    draw_glass_card(img, ed_box, radius=24, fill_rgba=(11, 18, 36, 230), outline_rgba=(56, 189, 248, 95), width=2)
    d = ImageDraw.Draw(img)
    # macOS-like window dots
    for idx, col in enumerate(("#EF4444", "#F59E0B", "#22C55E")):
        d.ellipse([130 + idx * 28, 254, 146 + idx * 28, 270], fill=col)
    d.text((228, 248), " ez75 - 輕鬆輸入法 2027 實機輸入演示", font=f_reg(22), fill="#94A3B8")
    d.line([(96, 294), (1188, 294)], fill="#1E293B", width=2)

    # Timeline of typing actions inside Scene 2 (local seconds)
    # 0.5: '6' -> 0.85: "'" -> 1.35: Space (shows 1.電 2.雹) -> 2.15: commit 電
    # 2.7: '6' -> 2.95: "'" -> 3.2: 'b' -> 3.45: 'w' -> 3.9: Space -> 4.55: commit 電腦
    # 5.1: 'o' -> 5.32: 'm' -> 5.54: ',' -> 5.76: 'j' -> 6.2: Space -> 7.0: commit 人工智慧
    committed = ""
    preedit = ""
    code_hint = ""
    cands = []
    hl = 0
    show_cand = False
    badge_note = ""

    if lt < 0.5:
        pass
    elif lt < 0.85:
        preedit, code_hint = "雨", "6"
    elif lt < 1.35:
        preedit, code_hint = "雨Ｌ", "6'"
    elif lt < 2.15:
        preedit, code_hint = "雨Ｌ", "6'"
        cands = ["電", "雹"]
        show_cand = True
    elif lt < 2.7:
        committed = "電  "
        badge_note = "已上屏：電（6'）"
    elif lt < 2.95:
        committed = "電  "
        preedit, code_hint = "雨", "6"
    elif lt < 3.2:
        committed = "電  "
        preedit, code_hint = "雨Ｌ", "6'"
    elif lt < 3.45:
        committed = "電  "
        preedit, code_hint = "雨Ｌ月", "6'b"
    elif lt < 3.9:
        committed = "電  "
        preedit, code_hint = "雨Ｌ月田", "6'bw"
    elif lt < 4.55:
        committed = "電  "
        preedit, code_hint = "雨Ｌ月田", "6'bw"
        cands = ["電腦"]
        show_cand = True
    elif lt < 5.1:
        committed = "電  電腦  "
        badge_note = "已上屏：電腦（6'bw）"
    elif lt < 5.32:
        committed = "電  電腦  "
        preedit, code_hint = "人", "o"
    elif lt < 5.54:
        committed = "電  電腦  "
        preedit, code_hint = "人一", "om"
    elif lt < 5.76:
        committed = "電  電腦  "
        preedit, code_hint = "人一／", "om,"
    elif lt < 6.2:
        committed = "電  電腦  "
        preedit, code_hint = "人一／十", "om,j"
    elif lt < 7.0:
        committed = "電  電腦  "
        preedit, code_hint = "人一／十", "om,j"
        cands = ["人工智慧"]
        show_cand = True
    else:
        committed = "電  電腦  人工智慧"
        badge_note = "原裝字頻回歸 × Bigram 上下文命中"

    # Editor text line
    ex, ey = 148, 376
    d.text((ex, ey - 46), "輸入緩衝區", font=f_reg(22), fill="#64748B")
    cw = d.textlength(committed, font=f_bold(62))
    d.text((ex, ey), committed, font=f_bold(62), fill="#F8FAFC")
    px = ex + cw + (8 if committed else 0)
    if preedit:
        pw = d.textlength(preedit, font=f_bold(62))
        d.text((px, ey), preedit, font=f_bold(62), fill="#38BDF8")
        d.line([(px, ey + 78), (px + pw, ey + 78)], fill="#38BDF8", width=4)
        px += pw + 8
    # Blinking caret
    if int(t * 2.5) % 2 == 0:
        d.rectangle([px, ey + 6, px + 5, ey + 72], fill="#38BDF8")

    # Keystroke pill
    if code_hint:
        draw_pill(d, 148, 496, f"目前鍵碼：{code_hint}", f_mono(24, True), "#1E293B", "#7DD3FC", pad_x=22, pad_y=10, outline="#38BDF8", outline_width=2)
    elif badge_note:
        draw_pill(d, 148, 496, badge_note, f_bold(24), "#064E3B", "#6EE7B7", pad_x=22, pad_y=10, outline="#10B981", outline_width=2)

    # Candidate popup (clean, no radical clutter!)
    if show_cand and cands:
        cy = 576
        cx = 148
        # Compute box width
        items = [f"{i+1}. {w}" for i, w in enumerate(cands)]
        widths = [text_width(d, s, f_bold(36)) + 38 for s in items]
        total_w = sum(widths) + 28
        d.rounded_rectangle([cx, cy, cx + total_w, cy + 78], radius=14, fill="#0F172A", outline="#38BDF8", width=3)
        ix = cx + 14
        for i, (s, iw) in enumerate(zip(items, widths)):
            if i == hl:
                d.rounded_rectangle([ix, cy + 10, ix + iw, cy + 68], radius=9, fill="#0284C7")
                text_center(d, ix + iw / 2, cy + 39, s, f_bold(36), "#FFFFFF")
            else:
                text_center(d, ix + iw / 2, cy + 39, s, f_bold(36), "#CBD5E1")
            ix += iw

    # Clean bottom legend inside editor
    d.line([(136, 728), (1148, 728)], fill="#1E293B", width=2)
    legends = [
        ("原裝輕鬆字頻", "#38BDF8", "20,990 組字根恢復原裝順序"),
        ("候選自動去重", "#34D399", "排除 user/main 重複字"),
        ("預設無雜訊版面", "#A78BFA", "字根提示預設關閉更清爽"),
    ]
    for i, (hd, col, desc) in enumerate(legends):
        lx = 148 + i * 336
        d.ellipse([lx, 766, lx + 14, 780], fill=col)
        d.text((lx + 24, 756), hd, font=f_bold(24), fill="#F1F5F9")
        d.text((lx + 24, 794), desc, font=f_reg(20), fill="#94A3B8")

    # Right side panel: Bigram Context Ranking live animation
    rp = [1228, 224, 1824, 868]
    draw_glass_card(img, rp, radius=24, fill_rgba=(15, 23, 42, 225), outline_rgba=(167, 139, 250, 110), width=2)
    d = ImageDraw.Draw(img)
    draw_glass_pill(img, 1264, 260, "BIGRAM 上下文排序", f_bold(20), hex_rgba("#8B5CF6", 55), "#DDD6FE", pad_x=18, pad_y=7, outline_rgba=hex_rgba("#A78BFA", 190), outline_width=1)
    d = ImageDraw.Draw(img)
    d.text((1264, 318), "前詞：人工", font=f_bold(36), fill="#FFFFFF")

    # Animate rank swap after t_local == 4.6
    swap_p = ease_in_out_cubic((lt - 4.6) / 0.85)
    rows = [
        ("智慧", "上下文命中 (Bigram)", 1, 0, "#10B981"),
        ("智能", "原裝詞頻順序", 0, 1, "#64748B"),
        ("工具", "原裝詞頻順序", 2, 2, "#64748B"),
        ("工作", "個人學詞 (MRU)", 3, 3, "#38BDF8"),
    ]
    base_y = 408
    row_h = 84
    row_gap = 18
    for word, desc, start_slot, end_slot, col in rows:
        slot = lerp(start_slot, end_slot, swap_p)
        ry = base_y + slot * (row_h + row_gap)
        is_top = (word == "智慧" and swap_p > 0.45)
        fill = (6, 78, 59, 230) if is_top else (30, 41, 59, 200)
        bd = "#34D399" if is_top else "#334155"
        draw_glass_card(img, [1264, ry, 1788, ry + row_h], radius=16, fill_rgba=fill, outline_rgba=hex_rgba(bd, 210), width=2 if is_top else 1)
        dr = ImageDraw.Draw(img)
        rank_num = str(int(round(slot)) + 1)
        draw_number_badge(dr, 1308, ry + row_h / 2, 22, rank_num, "#10B981" if is_top else "#475569")
        dr.text((1350, ry + 14), word, font=f_bold(34), fill="#F8FAFC")
        dr.text((1350, ry + 52), desc, font=f_reg(18), fill="#A7F3D0" if is_top else "#94A3B8")
        if is_top:
            draw_pill(dr, 1692, ry + row_h / 2, "自動置頂", f_bold(18), "#059669", "#FFFFFF", pad_x=14, pad_y=6, center=True)

    draw_subtitle(img, "原裝字頻回歸 × MRU 動態調頻 × Bigram 上下文智慧排序", fade_alpha(lt, dur, 0.4, 0.4), dark=True)


def render_scene3(img: Image.Image, t: float):
    lt = t - S3[0]
    dur = S3[1] - S3[0]
    draw_section_label(img, "雙引擎混打", "詞音反查 × 大寫臨時英文，思緒不斷線", lt, "#A78BFA")

    # Left card: \ Zhuyin reverse lookup
    lc = [96, 224, 940, 868]
    draw_glass_card(img, lc, radius=24, fill_rgba=(15, 23, 42, 230), outline_rgba=(167, 139, 250, 120), width=2)
    d = ImageDraw.Draw(img)
    draw_glass_pill(img, 134, 260, "\\ 單字詞音反查", f_bold(22), hex_rgba("#7C3AED", 65), "#DDD6FE", pad_x=20, pad_y=8, outline_rgba=hex_rgba("#A78BFA", 195), outline_width=1)
    d = ImageDraw.Draw(img)
    d.text((134, 322), "忘記怎麼拆？直接打注音", font=f_bold(38), fill="#FFFFFF")
    d.text((134, 378), "內建 ez75-zhuyin.dict（37,419 筆 / 覆蓋 99.9% 單字）", font=f_reg(22), fill="#94A3B8")

    # Typing animation for \2u04
    seq = [("\\", "\\"), ("2", "ㄉ"), ("u", "ㄧ"), ("0", "ㄢ"), ("4", "ˋ")]
    typed_keys = ""
    typed_bopo = ""
    for i, (k, b) in enumerate(seq):
        if lt >= 0.7 + i * 0.42:
            typed_keys += k
            if k != "\\":
                typed_bopo += b

    # Input box
    d.rounded_rectangle([134, 438, 902, 536], radius=16, fill="#0B1224", outline="#A78BFA", width=2)
    pre_text = f"詞音：{typed_bopo}" if typed_keys else "等待輸入 \\ 注音..."
    d.text((168, 464), pre_text, font=f_bold(42), fill="#E9D5FF" if typed_keys else "#475569")
    if typed_keys:
        draw_pill(d, 796, 487, typed_keys, f_mono(24, True), "#2E1065", "#DDD6FE", pad_x=18, pad_y=8, center=True)

    # Show candidates after lt >= 3.1
    if lt >= 3.1:
        p = ease_out_cubic((lt - 3.1) / 0.45)
        dy = (1 - p) * 14
        cands = ["電", "店", "殿", "甸", "奠", "墊"]
        d.rounded_rectangle([134, 574 + dy, 902, 696 + dy], radius=16, fill="#0F172A", outline="#8B5CF6", width=2)
        cx = 154
        for i, w in enumerate(cands):
            s = f"{i+1}.{w}"
            iw = 114
            if i == 0:
                d.rounded_rectangle([cx, 588 + dy, cx + iw, 646 + dy], radius=10, fill="#7C3AED")
                text_center(d, cx + iw / 2, 617 + dy, s, f_bold(32), "#FFFFFF")
            else:
                text_center(d, cx + iw / 2, 617 + dy, s, f_bold(32), "#CBD5E1")
            cx += iw + 8
        # Compact bottom hint when ReverseLookup mode is enabled
        d.text((158, 656 + dy), "精簡底部提示（選用開啟）：雨Ｌ 6'", font=f_reg(20), fill="#C4B5FD")

    # 3 input mode pills
    for i, lbl in enumerate(("有聲調 \\2u04", "無聲調 \\2u0", "簡碼 \\20")):
        draw_pill(d, 134 + i * 218, 766, lbl, f_mono(22, True), "#1E1B4B", "#C4B5FD", pad_x=18, pad_y=10, outline="#6D28D9", outline_width=1)

    # Right card: Temp English Mode
    rc = [980, 224, 1824, 868]
    draw_glass_card(img, rc, radius=24, fill_rgba=(15, 23, 42, 230), outline_rgba=(52, 211, 153, 120), width=2)
    d = ImageDraw.Draw(img)
    draw_glass_pill(img, 1018, 260, "臨時英文混打模式", f_bold(22), hex_rgba("#059669", 65), "#A7F3D0", pad_x=20, pad_y=8, outline_rgba=hex_rgba("#34D399", 195), outline_width=1)
    d = ImageDraw.Draw(img)
    d.text((1018, 322), "免切中英，大寫直接輸入", font=f_bold(38), fill="#FFFFFF")
    d.text((1018, 378), "中文待機直接按大寫 A–Z，Enter / Space 立即送出", font=f_reg(22), fill="#94A3B8")

    eng_word = "GitHub"
    n_chars = int(clamp01((lt - 1.2) / 2.2) * len(eng_word))
    if lt >= 3.8:
        n_chars = len(eng_word)
    shown = eng_word[:n_chars]
    committed_eng = lt >= 4.4

    d.rounded_rectangle([1018, 438, 1786, 536], radius=16, fill="#0B1224", outline="#34D399", width=2)
    base_txt = "今天推上 "
    d.text((1052, 464), base_txt, font=f_bold(42), fill="#F8FAFC")
    bw = d.textlength(base_txt, font=f_bold(42))
    if shown:
        col = "#F8FAFC" if committed_eng else "#34D399"
        d.text((1052 + bw, 464), shown, font=f_bold(42), fill=col)
        if not committed_eng:
            sw = d.textlength(shown, font=f_bold(42))
            d.line([(1052 + bw, 520), (1052 + bw + sw, 520)], fill="#34D399", width=4)

    if not committed_eng and shown:
        d.rounded_rectangle([1018, 574, 1786, 650], radius=14, fill="#064E3B", outline="#10B981", width=2)
        text_center(d, 1402, 612, "英文模式（Enter / Space 送出，Esc 取消）", f_bold(24), "#D1FAE5")
    elif committed_eng:
        d.rounded_rectangle([1018, 574, 1786, 650], radius=14, fill="#064E3B", outline="#34D399", width=2)
        draw_checkmark(d, 1218, 612, 18, "#10B981", "#FFFFFF", 3)
        d.text((1250, 594), "已送出 GitHub，自動返回中文輸入！", font=f_bold(24), fill="#ECFDF5")

    for i, lbl in enumerate(("GitHub", "VSCode", "TypeScript", "API")):
        draw_pill(d, 1018 + i * 168, 766, lbl, f_mono(22, True), "#064E3B", "#6EE7B7", pad_x=18, pad_y=10, outline="#10B981", outline_width=1)

    draw_subtitle(img, "不會拆的字用 \\ 注音反查，大寫字母直接混打 GitHub、VSCode", fade_alpha(lt, dur, 0.4, 0.4), dark=True)


def render_scene4(img: Image.Image, t: float):
    lt = t - S4[0]
    dur = S4[1] - S4[0]
    draw_section_label(img, "越打越順手", "自動學新詞 × 台灣現代詞彙全面更新", lt, "#22D3EE")

    # 3-step pipeline cards
    steps = [
        ("1", "連續輸入 2–4 字詞", "中文模式下依序打出常用人名或術語", "#38BDF8"),
        ("2", "達門檻自動產碼", "依輕鬆規則自動組出專屬詞碼", "#A78BFA"),
        ("3", "寫入本機詞庫", "存至 ez75-learning.tsv，重啟仍保留", "#34D399"),
    ]
    cw, ch, gap = 524, 240, 78
    sx = 96
    sy = 248
    for i, (num, title, desc, col) in enumerate(steps):
        p = ease_out_cubic((lt - i * 0.35) / 0.55)
        if p <= 0.01:
            continue
        x0 = sx + i * (cw + gap)
        y0 = sy + (1 - p) * 26
        draw_glass_card(img, [x0, y0, x0 + cw, y0 + ch], radius=24, fill_rgba=(15, 23, 42, int(225 * p)), outline_rgba=hex_rgba(col, int(180 * p)), width=2)
        d = ImageDraw.Draw(img)
        draw_number_badge(d, x0 + 54, y0 + 56, 26, num, col, "#0F172A")
        d.text((x0 + 96, y0 + 34), title, font=f_bold(32), fill="#F8FAFC")
        d.text((x0 + 34, y0 + 114), desc, font=f_reg(24), fill="#CBD5E1")
        # Mini badge at bottom
        if i == 0:
            draw_pill(d, x0 + 34, y0 + 172, "例：生 + 成 + 式 + AI（重複 2 次）", f_mono(19), "#1E293B", "#7DD3FC", pad_x=14, pad_y=7)
        elif i == 1:
            draw_pill(d, x0 + 34, y0 + 172, "自動產生詞碼  •  立即可整詞打出", f_reg(19, ), "#2E1065", "#DDD6FE", pad_x=14, pad_y=7)
        else:
            draw_pill(d, x0 + 34, y0 + 172, "批次原子寫入  •  零掉詞風險", f_reg(19), "#064E3B", "#A7F3D0", pad_x=14, pad_y=7)

        if i < 2:
            pa = ease_out_cubic((lt - 0.35 - i * 0.35) / 0.35)
            if pa > 0.05:
                ax0 = x0 + cw + 14
                ax1 = ax0 + gap - 28
                draw_arrow(d, ax0, y0 + ch / 2, lerp(ax0, ax1, pa), y0 + ch / 2, "#38BDF8", width=6, head=18)

    # Bottom modern Taiwan vocab showcase card
    draw_glass_card(img, [96, 540, 1824, 878], radius=24, fill_rgba=(11, 18, 36, 220), outline_rgba=(34, 211, 238, 95), width=2)
    d = ImageDraw.Draw(img)
    d.text((138, 574), "內建台灣現代詞彙補充表（ez75-modern-extra.txt）", font=f_bold(32), fill="#F8FAFC")
    d.text((138, 622), "已清除 1,817 筆舊電腦術語、PUA 亂碼與改制前舊縣市，補齊 153 個全新現代詞彙", font=f_reg(24), fill="#94A3B8")

    words = [
        ("生成式AI", "#38BDF8"), ("ChatGPT", "#818CF8"), ("台積電", "#34D399"),
        ("半導體", "#22D3EE"), ("高鐵", "#FBBF24"), ("捷運", "#38BDF8"),
        ("板橋區", "#A78BFA"), ("行動支付", "#34D399"), ("輕鬆輸入法2027", "#F472B6"),
        ("雲端運算", "#60A5FA"), ("數位轉型", "#2DD4BF"), ("晶片製程", "#C084FC"),
    ]
    cols = 4
    box_w = 382
    box_h = 54
    gx = 24
    gy = 18
    for idx, (w, col) in enumerate(words):
        pw = ease_out_back(clamp01((lt - 1.5 - idx * 0.10) / 0.45))
        if pw <= 0.02:
            continue
        r = idx // cols
        c = idx % cols
        wx = 138 + c * (box_w + gx)
        wy = 678 + r * (box_h + gy) + (1 - clamp01(pw)) * 10
        d.rounded_rectangle([wx, wy, wx + box_w, wy + box_h], radius=27, fill="#1E293B", outline=col, width=2)
        text_center(d, wx + box_w / 2, wy + box_h / 2, w, f_bold(24), "#F8FAFC")

    draw_subtitle(img, "內建台灣現代詞彙、清除過時舊詞，連打自動學習你的專屬新詞", fade_alpha(lt, dur, 0.4, 0.4), dark=True)


def render_scene5(img: Image.Image, t: float):
    lt = t - S5[0]
    dur = S5[1] - S5[0]
    draw_section_label(img, "極致效能最佳化", "體積減半、極速啟動的原生 C++17 引擎", lt, "#34D399")

    p_cnt = ease_out_cubic((lt - 0.35) / 1.4)
    dict_mb = lerp(11.0, 4.6, p_cnt)
    so_kb = int(round(lerp(949, 232, p_cnt)))

    cards = [
        ("主字典體積", f"{dict_mb:.1f} MB", "原 11.0 MB  |  265,811 筆", "-58%", 0.42, "#38BDF8", "動態以詞定字取代 48.8 萬筆靜態展開"),
        ("引擎模組 (.so)", f"{so_kb} KB", "原 949 KB  |  C++17 Release", "-76%", 0.24, "#34D399", "隱藏非必要符號 + strip 深度精簡"),
        ("注音反查字典", "546 KB", "啟動時 0 載入負擔", "按需載入", 0.35, "#A78BFA", "首次輸入 \\ 詞音才延遲讀取（99.9% 覆蓋）"),
    ]
    cw, ch, gap = 548, 430, 42
    sx = 96
    sy = 250
    for i, (label, big, sub, badge, ratio, col, note) in enumerate(cards):
        p = ease_out_cubic((lt - i * 0.2) / 0.55)
        x0 = sx + i * (cw + gap)
        y0 = sy + (1 - p) * 28
        draw_glass_card(img, [x0, y0, x0 + cw, y0 + ch], radius=26, fill_rgba=(15, 23, 42, 230), outline_rgba=hex_rgba(col, 165), width=2)
        d = ImageDraw.Draw(img)
        d.text((x0 + 38, y0 + 36), label, font=f_bold(28), fill="#CBD5E1")
        draw_glass_pill(img, x0 + cw - 38 - text_width(d, badge, f_bold(22)) - 36, y0 + 32, badge, f_bold(22), hex_rgba(col, 52), col, pad_x=18, pad_y=8, outline_rgba=hex_rgba(col, 210), outline_width=1)
        d = ImageDraw.Draw(img)

        text_center(d, x0 + cw / 2, y0 + 178, big, f_bold(92), "#FFFFFF")
        text_center(d, x0 + cw / 2, y0 + 258, sub, f_reg(22), "#94A3B8")

        # Animated bar comparing before/after
        bx0, bx1 = x0 + 44, x0 + cw - 44
        by0, by1 = y0 + 306, y0 + 328
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=11, fill="#1E293B")
        bw = int((bx1 - bx0) * lerp(1.0, ratio, p_cnt))
        if bw > 20:
            draw_gradient_bar(img, [bx0, by0, bx0 + bw, by1], col, "#6366F1" if i == 0 else col, radius=11)
        d = ImageDraw.Draw(img)
        text_center(d, x0 + cw / 2, y0 + 378, note, f_reg(21), "#CBD5E1")

    # Bottom technical highlights
    feats = [
        ("兩層零配置學詞雜湊", "查詢排序零額外堆積配置", "#38BDF8"),
        ("單次合併 UI 重繪", "候選列與提示同步更新不閃爍", "#34D399"),
        ("CTest 單元測試驗證", "學詞與字根核心模組全數通過", "#A78BFA"),
    ]
    fw = 548
    for i, (ft, fd, col) in enumerate(feats):
        x0 = 96 + i * (fw + 42)
        y0 = 724
        draw_glass_card(img, [x0, y0, x0 + fw, y0 + 132], radius=20, fill_rgba=(11, 18, 36, 220), outline_rgba=hex_rgba(col, 110), width=2)
        d = ImageDraw.Draw(img)
        draw_checkmark(d, x0 + 52, y0 + 66, 22, col, "#0F172A", 4)
        d.text((x0 + 96, y0 + 30), ft, font=f_bold(26), fill="#F8FAFC")
        d.text((x0 + 96, y0 + 74), fd, font=f_reg(21), fill="#94A3B8")

    draw_subtitle(img, "體積減半、極速啟動，C++17 原生 Fcitx 5 高效能引擎", fade_alpha(lt, dur, 0.4, 0.4), dark=True)


def render_scene6(img: Image.Image, t: float):
    lt = t - S6[0]
    dur = S6[1] - S6[0]
    draw_floating_radicals(img, t, strength=0.95)
    d = ImageDraw.Draw(img)

    p = ease_out_cubic(lt / 0.65)
    text_center(d, W / 2, 268 + (1 - p) * 20, "輕鬆輸入法 2027", f_bold(112), "#FFFFFF")
    draw_gradient_bar(img, [W / 2 - 280, 356, W / 2 + 280, 365], "#06B6D4", "#8B5CF6", radius=5)

    # Feature pills
    pills = [("開源免費", "#38BDF8"), ("10 項圖形設定", "#A78BFA"), ("附圖文教學指南", "#34D399")]
    pw_total = 3 * 280 + 2 * 26
    sx = W / 2 - pw_total / 2
    for i, (lbl, col) in enumerate(pills):
        px = sx + i * 306
        draw_glass_pill(img, px + 140, 444, lbl, f_bold(26), hex_rgba(col, 44), col, pad_x=34, pad_y=12, outline_rgba=hex_rgba(col, 220), outline_width=2, center=True)
    d = ImageDraw.Draw(img)

    # Install command card
    draw_glass_card(img, [W / 2 - 420, 536, W / 2 + 420, 682], radius=24, fill_rgba=(11, 18, 36, 235), outline_rgba=(56, 189, 248, 160), width=2)
    d = ImageDraw.Draw(img)
    text_center(d, W / 2, 578, "一鍵編譯部署至 Fcitx 5", f_reg(24), "#94A3B8")
    text_center(d, W / 2, 634, "$ sudo ./deploy.sh", f_mono(40, True), "#7DD3FC")

    # Repo URL pill
    draw_pill(d, W / 2, 768, "github.com/alphones/ez75-fcitx5", f_mono(28, True), "#1E293B", "#F8FAFC", pad_x=36, pad_y=14, outline="#64748B", outline_width=2, center=True)

    draw_subtitle(img, "立即體驗更輕快、更智慧的輕鬆輸入法 2027", fade_alpha(lt, dur, 0.4, 0.8), dark=True)


SCENES = [
    (S1, render_scene1),
    (S2, render_scene2),
    (S3, render_scene3),
    (S4, render_scene4),
    (S5, render_scene5),
    (S6, render_scene6),
]


def build_audio(wav_path: Path):
    synth = AudioSynth(DURATION)
    synth.add_promo_bgm()
    # Scene transitions
    for (start, _), _ in SCENES[1:]:
        synth.add_whoosh(start - 0.14, dur=0.28, amp=0.065)
    # Scene 2 typing SFX (offset +6.5s)
    for dt in (0.5, 0.85, 2.7, 2.95, 3.2, 3.45, 5.1, 5.32, 5.54, 5.76):
        synth.add_keyclick(S2[0] + dt)
    for dt in (1.35, 3.9, 6.2):
        synth.add_space_click(S2[0] + dt)
    for dt in (2.15, 4.55, 7.0):
        synth.add_chime(S2[0] + dt, freq=659.25, amp=0.055)
    # Scene 3 typing SFX
    for i in range(5):
        synth.add_keyclick(S3[0] + 0.7 + i * 0.42)
    synth.add_chime(S3[0] + 3.1, freq=587.33, amp=0.05)
    for i in range(6):
        synth.add_keyclick(S3[0] + 1.2 + i * 0.36, amp=0.085)
    synth.add_chime(S3[0] + 4.4, freq=783.99, amp=0.055)
    # Scene 5 count-up finish chime & outro chime
    synth.add_chime(S5[0] + 1.75, freq=523.25, amp=0.06)
    synth.add_chime(S6[0] + 0.35, freq=659.25, amp=0.07)
    synth.write_wav(wav_path)


def render_frame_at(bg: Image.Image, t: float) -> Image.Image:
    # Identify current scene & handle 0.35s crossfade transitions
    fade_d = 0.35
    for idx, ((s0, s1), fn) in enumerate(SCENES):
        if s0 <= t < s1 or (idx == len(SCENES) - 1 and t >= s0):
            img = bg.copy()
            fn(img, t)
            if idx < len(SCENES) - 1 and t > s1 - fade_d:
                alpha = ease_in_out_cubic((t - (s1 - fade_d)) / fade_d)
                img2 = bg.copy()
                SCENES[idx + 1][1](img2, t)
                img = Image.blend(img, img2, alpha)
            draw_progress_bar(img, t / DURATION, bar_color="#38BDF8", track_color="#0F172A")
            return img
    return bg.copy()


def main():
    t0 = time.time()
    bg = make_dark_tech_bg()
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = Path(tf.name)
    try:
        print(f"[Promo] Synthesizing {DURATION:.1f}s stereo BGM + SFX...")
        build_audio(wav_path)
        print(f"[Promo] Audio ready in {time.time() - t0:.1f}s. Rendering {TOTAL_FRAMES} frames -> {OUT_MP4}")
        with VideoEncoder(OUT_MP4, wav_path, width=W, height=H, fps=FPS, bitrate_kbps=5500) as enc:
            for fi in range(TOTAL_FRAMES):
                t = fi / FPS
                frame = render_frame_at(bg, t)
                enc.write_frame(frame)
                if (fi + 1) % 300 == 0 or fi + 1 == TOTAL_FRAMES:
                    print(f"  frame {fi + 1}/{TOTAL_FRAMES} ({t:.1f}s) elapsed {time.time() - t0:.1f}s")
    finally:
        wav_path.unlink(missing_ok=True)
    print(f"[Promo] Done! {OUT_MP4} ({OUT_MP4.stat().st_size:,} bytes) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
