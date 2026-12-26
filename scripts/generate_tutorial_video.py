#!/usr/bin/env python3
"""Generate instructional tutorial video for 輕鬆輸入法2027 (1920x1080, 30fps, ~96s, clean light style)."""

import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw

from video_common import (
    FPS, H, W, AudioSynth, VideoEncoder, clamp01, draw_arrow, draw_card,
    draw_check_inline, draw_checkmark, draw_gradient_bar, draw_mini_keyboard,
    draw_number_badge, draw_pill, draw_progress_bar, draw_subtitle,
    ease_in_out_cubic, ease_out_back, ease_out_cubic, f_bold, f_mono, f_reg,
    fade_alpha, hex_rgb, hex_rgba, lerp, lerp_rgb, make_light_guide_bg,
    text_center, text_width,
)

ROOT = Path(__file__).resolve().parent.parent
OUT_MP4 = ROOT / "videos" / "ez75-2027-tutorial.mp4"
DURATION = 96.0
TOTAL_FRAMES = int(round(DURATION * FPS))

# Palette
NAVY = "#0F172A"
TEXT = "#0F172A"
MUTED = "#475569"
SUBTLE = "#64748B"
BLUE = "#2563EB"
BLUE_BG = "#EFF6FF"
BLUE_BD = "#93C5FD"
TEAL = "#0D9488"
TEAL_BG = "#F0FDFA"
TEAL_BD = "#5EEAD4"
AMBER = "#B45309"
AMBER_BG = "#FFFBEB"
AMBER_BD = "#FCD34D"
PURPLE = "#7C3AED"
PURPLE_BG = "#F5F3FF"
PURPLE_BD = "#C4B5FD"
GREEN = "#15803D"
GREEN_BG = "#F0FDF4"
GREEN_BD = "#86EFAC"

# Chapters
S0 = (0.0, 7.0)     # Intro roadmap
S1 = (7.0, 22.0)    # Chapter 1: Install & Shift switching
S2 = (22.0, 40.0)   # Chapter 2: Keyboard zones & coding rules
S3 = (40.0, 58.0)   # Chapter 3: Selection, paging & commit-on-next-code
S4 = (58.0, 75.0)   # Chapter 4: Zhuyin lookup, temp English & smart learning
S5 = (75.0, 90.0)   # Chapter 5: 10-option settings tour
S6 = (90.0, 96.0)   # Outro cheat sheet


def draw_chapter_header(img: Image.Image, chapter_num: int, title: str, subtitle: str):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 94], fill=NAVY)
    d.rectangle([0, 94, W, 100], fill=BLUE)
    bw = text_width(d, f"第 {chapter_num} 章 / 共 5 章", f_bold(20)) + 40
    draw_pill(d, 56, 26, f"第 {chapter_num} 章 / 共 5 章", f_bold(20), BLUE, "#FFFFFF", pad_x=20, pad_y=9)
    d.text((56 + bw + 22, 18), title, font=f_bold(34), fill="#FFFFFF")
    d.text((56 + bw + 22, 60), subtitle, font=f_reg(19), fill="#CBD5E1")
    # Chapter progress dots on right
    for i in range(1, 6):
        cx = W - 220 + (i - 1) * 38
        cy = 47
        if i == chapter_num:
            d.rounded_rectangle([cx - 14, cy - 8, cx + 14, cy + 8], radius=8, fill="#38BDF8")
        elif i < chapter_num:
            d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill="#60A5FA")
        else:
            d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill="#334155")


def render_intro(img: Image.Image, t: float):
    lt = t - S0[0]
    dur = S0[1] - S0[0]
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=BLUE)

    draw_pill(d, W / 2, 162, "完整使用與設定教學", f_bold(24), BLUE_BG, BLUE, pad_x=28, pad_y=11, outline=BLUE_BD, outline_width=2, center=True)
    p = ease_out_cubic(lt / 0.65)
    text_center(d, W / 2, 268 + (1 - p) * 20, "輕鬆輸入法 2027", f_bold(92), NAVY)
    text_center(d, W / 2, 356 + (1 - p) * 16, "從安裝切換、取碼規則到智慧功能，一次快速掌握", f_reg(34), MUTED)

    chapters = [
        ("1", "安裝與切換", "一鍵部署與左 Shift 設定", BLUE),
        ("2", "鍵盤與取碼", "四區字根與單字詞組規則", TEAL),
        ("3", "選字與頂字", "方向鍵、翻頁與自動上屏", "#0284C7"),
        ("4", "進階功能", "詞音反查、英文與學詞", PURPLE),
        ("5", "設定面板", "10 項功能與精簡提示", AMBER),
    ]
    cw, ch, gap = 316, 268, 28
    sx = (W - (cw * 5 + gap * 4)) / 2
    sy = 468
    for i, (num, title, desc, col) in enumerate(chapters):
        pc = ease_out_back(clamp01((lt - 0.55 - i * 0.16) / 0.55))
        if pc <= 0.02:
            continue
        x0 = sx + i * (cw + gap)
        y0 = sy + (1 - clamp01(pc)) * 28
        draw_card(d, [x0, y0, x0 + cw, y0 + ch], radius=22, fill="#FFFFFF", outline="#CBD5E1", width=2, shadow_color="#DBE3EE", shadow_offset=8)
        d.rounded_rectangle([x0, y0, x0 + cw, y0 + 10], radius=5, fill=col)
        draw_number_badge(d, x0 + cw / 2, y0 + 78, 34, num, col, "#FFFFFF", f_bold(32))
        text_center(d, x0 + cw / 2, y0 + 154, title, f_bold(30), TEXT)
        text_center(d, x0 + cw / 2, y0 + 206, desc, f_reg(20), MUTED)

    draw_subtitle(img, "快速上手教學：從安裝設定、取碼規則到智慧功能一次掌握", fade_alpha(lt, dur, 0.5, 0.4), dark=False)


def render_ch1(img: Image.Image, t: float):
    lt = t - S1[0]
    dur = S1[1] - S1[0]
    draw_chapter_header(img, 1, "安裝部署與 Fcitx 5 正確切換設定", "一鍵腳本部署並調整輸入法順序，確保左 Shift 順暢切換中／英")
    d = ImageDraw.Draw(img)

    # Left card: Terminal deploy.sh
    draw_card(d, [76, 152, 932, 868], radius=22, fill="#FFFFFF", outline="#CBD5E1", width=2, shadow_color="#DBE3EE", shadow_offset=7)
    d.text((116, 186), "步驟 1：執行一鍵安裝腳本", font=f_bold(30), fill=TEXT)
    d.text((116, 232), "於專案目錄執行 deploy.sh，會自動部署並重載 Fcitx 5", font=f_reg(22), fill=MUTED)

    # Dark terminal widget
    d.rounded_rectangle([116, 286, 892, 542], radius=16, fill="#0F172A", outline="#334155", width=2)
    for i, c in enumerate(("#EF4444", "#F59E0B", "#22C55E")):
        d.ellipse([142 + i * 24, 308, 156 + i * 24, 322], fill=c)
    cmd = "sudo ./deploy.sh"
    n_cmd = int(clamp01((lt - 0.5) / 1.4) * len(cmd))
    d.text((144, 354), "$ " + cmd[:n_cmd], font=f_mono(30, True), fill="#7DD3FC")
    if lt >= 2.2:
        d.text((144, 412), "[1/3] 安裝 ez75table.so 與 .conf 設定檔", font=f_reg(22), fill="#CBD5E1")
    if lt >= 3.2:
        d.text((144, 448), "[2/3] 部署主字典與注音反查字典", font=f_reg(22), fill="#CBD5E1")
    if lt >= 4.2:
        d.text((144, 484), "[3/3] 重新載入 Fcitx 5 完成！", font=f_bold(22), fill="#4ADE80")

    checks = [
        (2.4, "ez75table.so（232 KB 最佳化模組）已安裝"),
        (3.4, "主字典 4.6 MB + 注音反查字典 546 KB 已就位"),
        (4.4, "保留個人學習紀錄 ez75-learning.tsv"),
    ]
    for idx, (at_t, txt) in enumerate(checks):
        cy = 604 + idx * 72
        if lt >= at_t:
            draw_checkmark(d, 146, cy + 16, 18, "#16A34A", "#FFFFFF", 3)
            d.text((182, cy), txt, font=f_bold(24), fill=TEXT)
        else:
            d.ellipse([128, cy - 2, 164, cy + 34], outline="#CBD5E1", width=2)
            d.text((182, cy), txt, font=f_reg(24), fill="#94A3B8")

    # Right card: fcitx5-configtool group order
    draw_card(d, [976, 152, 1844, 868], radius=22, fill="#FFFFFF", outline="#CBD5E1", width=2, shadow_color="#DBE3EE", shadow_offset=7)
    d.text((1016, 186), "步驟 2：檢查「群組 1」輸入法順序", font=f_bold(30), fill=TEXT)
    d.text((1016, 232), "開啟 fcitx5-configtool，順序正確才能用左 Shift 互切", font=f_reg(22), fill=MUTED)

    # Order box
    d.rounded_rectangle([1016, 286, 1804, 594], radius=16, fill="#F8FAFC", outline=BLUE_BD, width=2)
    draw_pill(d, 1044, 310, "正確順序（推薦）", f_bold(20), GREEN_BG, GREEN, pad_x=16, pad_y=6, outline=GREEN_BD, outline_width=1)

    p_order = ease_out_cubic((lt - 5.2) / 0.6)
    # Item 1
    d.rounded_rectangle([1044, 366, 1776, 456], radius=14, fill="#FFFFFF", outline=BLUE, width=2 if p_order > 0.2 else 1)
    draw_number_badge(d, 1090, 411, 22, "1", BLUE, "#FFFFFF")
    d.text((1130, 386), "鍵盤 - 英語（美國）", font=f_bold(28), fill=TEXT)
    d.text((1130, 422), "英文預設狀態（en）", font=f_reg(18), fill=MUTED)
    draw_pill(d, 1690, 411, "第 1 位", f_bold(20), BLUE_BG, BLUE, pad_x=16, pad_y=7, center=True)

    # Item 2
    d.rounded_rectangle([1044, 476, 1776, 566], radius=14, fill=TEAL_BG, outline=TEAL, width=2 if p_order > 0.2 else 1)
    draw_number_badge(d, 1090, 521, 22, "2", TEAL, "#FFFFFF")
    d.text((1130, 496), "輕鬆輸入法 2027", font=f_bold(28), fill=TEXT)
    d.text((1130, 532), "按左 Shift 即時切換中／英", font=f_reg(18), fill=TEAL)
    draw_pill(d, 1690, 521, "第 2 位", f_bold(20), "#CCFBF1", "#0F766E", pad_x=16, pad_y=7, center=True)

    # Shift key tip
    d.rounded_rectangle([1016, 622, 1804, 710], radius=14, fill=AMBER_BG, outline=AMBER_BD, width=2)
    draw_pill(d, 1044, 646, "左 Shift", f_mono(22, True), "#FEF3C7", AMBER, pad_x=18, pad_y=8, outline="#F59E0B", outline_width=2)
    d.text((1194, 650), "在 en 與「輕鬆」間切換（新視窗先按 Ctrl+Space 喚出）", font=f_reg(21), fill="#78350F")

    # Font size tip
    d.rounded_rectangle([1016, 736, 1804, 834], radius=14, fill=BLUE_BG, outline=BLUE_BD, width=2)
    d.text((1044, 754), "放大候選字體小技巧", font=f_bold(22), fill=BLUE)
    d.text((1044, 790), "附加元件 → 經典使用者介面 → 字型改為 Noto Sans CJK TC 14–16", font=f_reg(20), fill=MUTED)

    draw_subtitle(img, "重點：英語鍵盤排第 1、輕鬆輸入法排第 2，左 Shift 即可順暢切換中英", fade_alpha(lt, dur, 0.4, 0.4), dark=False)


def render_ch2(img: Image.Image, t: float):
    lt = t - S2[0]
    dur = S2[1] - S2[0]
    draw_chapter_header(img, 2, "鍵盤字根分區與取碼規則", "認識四大按鍵分區，三條規則掌握單字與詞組編碼")
    d = ImageDraw.Draw(img)

    if lt < 8.6:
        # Part A: Interactive 4-zone keyboard highlight
        zones = [
            ("num", "數字列（1–0）", "│ 車 糸 言 貝 雨 ㄇ 八 耳 鳥", BLUE, BLUE_BG, BLUE_BD),
            ("alpha", "字母區（A–Z）", "26 個常用基本字根（如 a日、b月、o人）", TEAL, TEAL_BG, TEAL_BD),
            ("punct", "標點字根區", "如 'Ｌ、,／、.＼、/ㄥ、;寸、[匚、`ㄏ", AMBER, AMBER_BG, AMBER_BD),
            ("lookup", "\\ 詞音反查鍵", "輸入 \\ + 注音，反查冷僻單字或詞組", PURPLE, PURPLE_BG, PURPLE_BD),
        ]
        z_idx = min(3, int(lt / 2.15))
        active_zone = zones[z_idx][0]

        # Legend pills on top
        lw = 420
        gap = 20
        lx0 = (W - (lw * 4 + gap * 3)) / 2
        for i, (zk, zt, zd, zcol, zbg, zbd) in enumerate(zones):
            bx = lx0 + i * (lw + gap)
            is_cur = (i == z_idx)
            d.rounded_rectangle(
                [bx, 134, bx + lw, 236],
                radius=16,
                fill=zbg if is_cur else "#FFFFFF",
                outline=zcol if is_cur else "#CBD5E1",
                width=3 if is_cur else 1,
            )
            d.text((bx + 20, 148), zt, font=f_bold(24), fill=zcol if is_cur else MUTED)
            d.text((bx + 20, 188), zd, font=f_reg(18), fill=TEXT if is_cur else SUBTLE)

        # Large crisp keyboard
        draw_mini_keyboard(img, 146, 278, scale=1.56, zone_highlight=active_zone, dark=False)
        draw_subtitle(img, f"字根分區：{zones[z_idx][1]} — {zones[z_idx][2]}", 1.0, dark=False)
    else:
        # Part B: 3 side-by-side coding rule cards
        p_t = lt - 8.6
        rules = [
            ("規則 1", "單字取碼", "最多取 2 碼", "電", [("6", "雨"), ("'", "Ｌ")], "6'", BLUE, BLUE_BG, BLUE_BD),
            ("規則 2", "二字詞", "取兩字全碼組合", "電腦", [("6'", "電"), ("bw", "腦")], "6'bw", TEAL, TEAL_BG, TEAL_BD),
            ("規則 3", "三～四字詞", "取各字第 1 碼", "人工智慧", [("o", "人"), ("m", "工"), (",", "智"), ("j", "慧")], "om,j", PURPLE, PURPLE_BG, PURPLE_BD),
        ]
        cw, ch, gap = 556, 650, 44
        sx = (W - (cw * 3 + gap * 2)) / 2
        sy = 186
        for i, (tag, title, sub, word, parts, final, col, bg, bd) in enumerate(rules):
            pc = ease_out_cubic((p_t - i * 0.4) / 0.55)
            if pc <= 0.01:
                continue
            x0 = sx + i * (cw + gap)
            y0 = sy + (1 - pc) * 28
            draw_card(d, [x0, y0, x0 + cw, y0 + ch], radius=24, fill="#FFFFFF", outline=bd, width=2, shadow_color="#DBE3EE", shadow_offset=8)
            d.rounded_rectangle([x0, y0, x0 + cw, y0 + 12], radius=6, fill=col)
            draw_pill(d, x0 + 36, y0 + 38, tag, f_bold(22), bg, col, pad_x=20, pad_y=8, outline=bd, outline_width=1)
            d.text((x0 + 36, y0 + 102), title, font=f_bold(42), fill=TEXT)
            d.text((x0 + 36, y0 + 162), sub, font=f_reg(26), fill=MUTED)

            # Giant example word box
            d.rounded_rectangle([x0 + 36, y0 + 224, x0 + cw - 36, y0 + 356], radius=18, fill=bg, outline=bd, width=2)
            text_center(d, x0 + cw / 2, y0 + 290, word, f_bold(76), NAVY)

            # Decomposition pills
            n = len(parts)
            pw = 104 if n == 4 else 148
            pg = 12 if n == 4 else 24
            px = x0 + cw / 2 - (n * pw + (n - 1) * pg) / 2
            for j, (k, r) in enumerate(parts):
                bx = px + j * (pw + pg)
                d.rounded_rectangle([bx, y0 + 392, bx + pw, y0 + 492], radius=14, fill="#F8FAFC", outline="#94A3B8", width=2)
                text_center(d, bx + pw / 2, y0 + 422, k, f_mono(30, True), col)
                text_center(d, bx + pw / 2, y0 + 464, r, f_bold(26), TEXT)
                if j < n - 1:
                    text_center(d, bx + pw + pg / 2, y0 + 442, "+", f_bold(26), SUBTLE)

            # Final code badge
            draw_pill(d, x0 + cw / 2, y0 + 572, f"輸入編碼：{final}", f_mono(30, True), col, "#FFFFFF", pad_x=34, pad_y=14, center=True)

        draw_subtitle(img, "單字最多兩碼、二字詞取全碼、三四字詞取每字首碼，直覺好記", fade_alpha(lt, dur, 0.2, 0.4), dark=False)


def render_ch3(img: Image.Image, t: float):
    lt = t - S3[0]
    dur = S3[1] - S3[0]
    draw_chapter_header(img, 3, "實戰打字：選字、翻頁與自動頂字上屏", "用方向鍵／Tab／PageUp／PageDown 操作，續打字根自動送出高亮字")
    d = ImageDraw.Draw(img)

    # Top simulation card
    draw_card(d, [112, 132, 1808, 496], radius=22, fill="#FFFFFF", outline="#CBD5E1", width=2, shadow_color="#DBE3EE", shadow_offset=7)
    d.rounded_rectangle([112, 132, 1808, 184], radius=16, fill="#F1F5F9")
    d.rectangle([112, 166, 1808, 184], fill="#F1F5F9")
    d.text((146, 146), "文字編輯器實作演示", font=f_bold(22), fill=MUTED)

    # Timeline inside Chapter 3 (18s):
    # 0.8: 'm' (一) -> 1.6: 'y' (、) -> 2.8: Space (shows candidates)
    # 5.2: RIGHT (hl=1 不) -> 6.8: RIGHT (hl=2 玉) -> 8.6: LEFT (hl=1 不) -> 10.2: LEFT (hl=0 下)
    # 12.6: '6' (auto-commits 下, starts 雨!) -> 13.8: "'" (雨Ｌ)
    active_keys = set()
    committed = "測試："
    preedit = ""
    show_cand = False
    hl = 0
    step_badge = "待機"
    step_col = SUBTLE
    callout = "觀察下方鍵盤按鍵與編輯區變化"

    if lt < 0.8:
        pass
    elif lt < 1.6:
        preedit = "一"
        step_badge = "組字中：m"
        step_col = BLUE
        callout = "按下 m（字根：一）"
        if lt < 1.15: active_keys.add("m")
    elif lt < 2.8:
        preedit = "一、"
        step_badge = "組字中：my"
        step_col = BLUE
        callout = "按下 y（字根：、）→ 準備按 Space 選字"
        if lt < 1.95: active_keys.add("y")
    elif lt < 5.2:
        preedit = "一、"
        show_cand = True
        hl = 0
        step_badge = "選字中（SHOWING）"
        step_col = TEAL
        callout = "按下 Space 顯示純淨候選列（無多餘字根干擾）"
        if lt < 3.25: active_keys.add("SPACE")
    elif lt < 6.8:
        preedit = "一、"
        show_cand = True
        hl = 1
        step_badge = "移動候選：→ / Tab"
        step_col = TEAL
        callout = "按右方向鍵或 Tab 往後選字（→ 不）"
        if lt < 5.65: active_keys.add("RIGHT")
    elif lt < 8.6:
        preedit = "一、"
        show_cand = True
        hl = 2
        step_badge = "移動候選：→ / Tab"
        step_col = TEAL
        callout = "再按右方向鍵（→ 玉）；PageUp/Down/Space 可翻頁"
        if lt < 7.25: active_keys.add("RIGHT")
    elif lt < 10.2:
        preedit = "一、"
        show_cand = True
        hl = 1
        step_badge = "退回候選：← / Shift+Tab"
        step_col = TEAL
        callout = "按左方向鍵或 Shift+Tab 往回選字"
        if lt < 9.05: active_keys.add("LEFT")
    elif lt < 12.6:
        preedit = "一、"
        show_cand = True
        hl = 0
        step_badge = "準備頂字上屏！"
        step_col = PURPLE
        callout = "直接按下一字的字根 6（雨），免先按 Enter！"
        if lt < 10.65: active_keys.add("LEFT")
    elif lt < 13.8:
        committed = "測試：下"
        preedit = "雨"
        step_badge = "已頂字上屏：下！"
        step_col = GREEN
        callout = "「下」自動送出上屏，同時開始組新字「雨（6）」！"
        if lt < 13.05: active_keys.add("6")
    else:
        committed = "測試：下"
        preedit = "雨Ｌ"
        step_badge = "續組新字：6'（電）"
        step_col = GREEN
        callout = "連續打字流暢不停頓，效率大幅提升！"
        if lt < 14.25: active_keys.add("'")

    draw_pill(d, 1774 - text_width(d, step_badge, f_bold(20)) - 36, 140, step_badge, f_bold(20), step_col, "#FFFFFF", pad_x=18, pad_y=6)

    # Editor line
    ex, ey = 164, 224
    d.text((ex, ey), committed, font=f_bold(64), fill=TEXT)
    cw = d.textlength(committed, font=f_bold(64))
    px = ex + cw
    if preedit:
        pw = d.textlength(preedit, font=f_bold(64))
        d.text((px, ey), preedit, font=f_bold(64), fill=BLUE)
        d.line([(px, ey + 80), (px + pw, ey + 80)], fill=BLUE, width=5)
        px += pw + 8
    if int(t * 2.5) % 2 == 0:
        d.rectangle([px, ey + 8, px + 5, ey + 74], fill=BLUE)

    # Candidate popup (clean!)
    if show_cand:
        cands = ["下", "不", "玉", "玲", "示", "票"]
        cx, cy = 164, 326
        iw = 132
        tw = len(cands) * (iw + 8) + 20
        d.rounded_rectangle([cx, cy, cx + tw, cy + 78], radius=14, fill="#FFFFFF", outline=BLUE, width=3)
        ix = cx + 14
        for i, w in enumerate(cands):
            if i == hl:
                d.rounded_rectangle([ix, cy + 10, ix + iw, cy + 68], radius=9, fill=BLUE)
                text_center(d, ix + iw / 2, cy + 39, f"{i+1}. {w}", f_bold(34), "#FFFFFF")
            else:
                text_center(d, ix + iw / 2, cy + 39, f"{i+1}. {w}", f_bold(34), TEXT)
            ix += iw + 8
        draw_pill(d, cx + tw + 24, cy + 16, "PageUp / PageDown / Space 翻頁", f_reg(20), BLUE_BG, BLUE, pad_x=18, pad_y=10, outline=BLUE_BD, outline_width=1)

    # Callout strip inside editor card
    d.rounded_rectangle([164, 424, 1756, 474], radius=12, fill="#F8FAFC", outline="#E2E8F0", width=1)
    d.text((190, 435), callout, font=f_bold(22), fill=TEXT)

    # Interactive mini keyboard at bottom
    draw_mini_keyboard(img, 360, 520, scale=1.14, active_keys=active_keys, dark=False)
    draw_subtitle(img, "選字時直接續打下一個字根，高亮候選字就會自動頂字上屏", fade_alpha(lt, dur, 0.4, 0.4), dark=False)


def render_ch4(img: Image.Image, t: float):
    lt = t - S4[0]
    dur = S4[1] - S4[0]
    draw_chapter_header(img, 4, "進階功能：詞音反查、臨時英文與智慧學詞", "善用三大現代化輔助功能，日常輸入更輕鬆")
    d = ImageDraw.Draw(img)

    # Active tab highlight (3 segments: 0-6, 6-11.5, 11.5-17)
    seg = 0 if lt < 6.0 else (1 if lt < 11.5 else 2)
    tabs = [
        ("1", "\\ 詞音反查", PURPLE, PURPLE_BG, PURPLE_BD),
        ("2", "大寫臨時英文混打", TEAL, TEAL_BG, TEAL_BD),
        ("3", "智慧調頻與自動學新詞", BLUE, BLUE_BG, BLUE_BD),
    ]
    tw = 560
    gap = 34
    tx0 = (W - (tw * 3 + gap * 2)) / 2
    for i, (num, title, col, bg, bd) in enumerate(tabs):
        x0 = tx0 + i * (tw + gap)
        active = (i == seg)
        d.rounded_rectangle([x0, 136, x0 + tw, 212], radius=16, fill=col if active else "#FFFFFF", outline=col if active else "#CBD5E1", width=2)
        draw_number_badge(d, x0 + 44, 174, 20, num, "#FFFFFF" if active else col, col if active else "#FFFFFF")
        d.text((x0 + 82, 155), title, font=f_bold(28), fill="#FFFFFF" if active else MUTED)

    # Main content card
    draw_card(d, [112, 246, 1808, 868], radius=24, fill="#FFFFFF", outline="#CBD5E1", width=2, shadow_color="#DBE3EE", shadow_offset=8)

    if seg == 0:
        # \ Zhuyin reverse lookup
        st = lt
        d.text((168, 290), "遇到忘記字根的冷僻字？直接按 \\ 加上大千式注音即可反查！", font=f_bold(32), fill=TEXT)
        d.text((168, 342), "支援有聲調、無聲調、簡碼三種輸入方式，覆蓋 99.9% 輕鬆字庫單字。", font=f_reg(24), fill=MUTED)

        seq = [("\\", ""), ("2", "ㄉ"), ("u", "ㄧ"), ("0", "ㄢ"), ("4", "ˋ")]
        keys, bopo = "", ""
        for i, (k, b) in enumerate(seq):
            if st >= 0.6 + i * 0.48:
                keys += k
                bopo += b

        d.rounded_rectangle([168, 418, 1752, 536], radius=18, fill=PURPLE_BG, outline=PURPLE_BD, width=2)
        d.text((208, 448), f"詞音：{bopo}" if keys else "詞音：", font=f_bold(52), fill=PURPLE)
        if keys:
            draw_pill(d, 1708 - text_width(d, keys, f_mono(30, True)) - 44, 450, keys, f_mono(30, True), PURPLE, "#FFFFFF", pad_x=22, pad_y=10)

        if st >= 3.2:
            cands = ["電", "店", "殿", "甸", "奠", "墊"]
            cx, cy = 168, 578
            d.rounded_rectangle([cx, cy, cx + 1040, cy + 94], radius=16, fill="#FFFFFF", outline=PURPLE, width=3)
            for i, w in enumerate(cands):
                ix = cx + 20 + i * 168
                if i == 0:
                    d.rounded_rectangle([ix, cy + 14, ix + 154, cy + 80], radius=10, fill=PURPLE)
                    text_center(d, ix + 77, cy + 47, f"{i+1}. {w}", f_bold(38), "#FFFFFF")
                else:
                    text_center(d, ix + 77, cy + 47, f"{i+1}. {w}", f_bold(38), TEXT)
            d.rounded_rectangle([1238, 578, 1752, 672], radius=16, fill=PURPLE_BG, outline=PURPLE_BD, width=2)
            text_center(d, 1495, 608, "開啟反查提示時（選用）", f_reg(19), PURPLE)
            text_center(d, 1495, 644, "底部精簡顯示：雨Ｌ 6'", f_bold(26), "#4C1D95")

        modes = [
            ("有聲調（最精準）", "\\2u04 → 電、店、殿"),
            ("無聲調", "\\2u0 → 電、點、典、店"),
            ("首尾簡碼", "\\20 → 快速篩選"),
        ]
        for i, (mtitle, mdesc) in enumerate(modes):
            mx = 168 + i * 538
            d.rounded_rectangle([mx, 722, mx + 506, 822], radius=16, fill="#F8FAFC", outline="#CBD5E1", width=2)
            d.text((mx + 26, 738), mtitle, font=f_bold(22), fill=PURPLE)
            d.text((mx + 26, 774), mdesc, font=f_mono(22), fill=TEXT)

    elif seg == 1:
        st = lt - 6.0
        d.text((168, 290), "不用切換中英文，大寫字母 A–Z 直接啟動臨時英文！", font=f_bold(32), fill=TEXT)
        d.text((168, 342), "最適合輸入 GitHub、VSCode、TypeScript、API 等專有名詞。", font=f_reg(24), fill=MUTED)

        word = "VSCode"
        n = int(clamp01((st - 0.6) / 2.2) * len(word))
        shown = word[:n]
        committed = st >= 3.8

        d.rounded_rectangle([168, 424, 1752, 558], radius=18, fill=TEAL_BG, outline=TEAL_BD, width=2)
        pre = "打開編輯器 "
        d.text((210, 458), pre, font=f_bold(54), fill=TEXT)
        pw = d.textlength(pre, font=f_bold(54))
        if shown:
            d.text((210 + pw, 458), shown, font=f_bold(54), fill=TEXT if committed else TEAL)
            if not committed:
                sw = d.textlength(shown, font=f_bold(54))
                d.line([(210 + pw, 526), (210 + pw + sw, 526)], fill=TEAL, width=5)

        if not committed and shown:
            d.rounded_rectangle([168, 594, 980, 668], radius=14, fill="#CCFBF1", outline=TEAL, width=2)
            text_center(d, 574, 631, "英文模式（Enter 送出原詞 / Space 加空白 / Esc 取消）", f_bold(24), "#0F766E")
        elif committed:
            d.rounded_rectangle([168, 594, 980, 668], radius=14, fill=GREEN_BG, outline=GREEN, width=2)
            draw_checkmark(d, 224, 631, 18, "#16A34A", "#FFFFFF", 3)
            d.text((258, 614), "VSCode 已上屏，自動回到中文輸入狀態！", font=f_bold(25), fill=GREEN)

        # Flow cards
        steps = [("1. 按大寫鍵", "進入英文緩衝"), ("2. 續打英數符號", "大小寫皆支援"), ("3. Enter / Space", "送出並回中文")]
        for i, (sh, sd) in enumerate(steps):
            sx = 168 + i * 538
            d.rounded_rectangle([sx, 716, sx + 506, 822], radius=16, fill="#F8FAFC", outline=TEAL_BD, width=2)
            d.text((sx + 28, 734), sh, font=f_bold(24), fill=TEAL)
            d.text((sx + 28, 774), sd, font=f_reg(22), fill=MUTED)

    else:
        st = lt - 11.5
        d.text((168, 290), "越打越懂你：MRU + Bigram + 2–4 字自動學新詞", font=f_bold(32), fill=TEXT)
        d.text((168, 342), "系統自動記錄選字習慣於 ~/.local/share/fcitx5/table/ez75-learning.tsv", font=f_reg(22), fill=MUTED)

        # Left sub-card: Bigram
        d.rounded_rectangle([168, 408, 932, 820], radius=18, fill=BLUE_BG, outline=BLUE_BD, width=2)
        d.text((204, 438), "Bigram 上下文關聯排序", font=f_bold(28), fill=BLUE)
        d.text((204, 480), "當你先打出「人工」，下次重碼候選自動置頂：", font=f_reg(22), fill=MUTED)
        swap = ease_in_out_cubic((st - 1.1) / 0.8)
        for w, s0, s1 in [("智慧", 1, 0), ("智能", 0, 1)]:
            sl = lerp(s0, s1, swap)
            ry = 544 + sl * 92
            top = (w == "智慧" and swap > 0.45)
            d.rounded_rectangle([204, ry, 896, ry + 76], radius=14, fill="#FFFFFF", outline=BLUE if top else "#CBD5E1", width=3 if top else 1)
            draw_number_badge(d, 250, ry + 38, 20, str(int(round(sl)) + 1), BLUE if top else "#94A3B8")
            d.text((290, ry + 18), f"人工 → {w}", font=f_bold(30), fill=TEXT)
            if top:
                draw_pill(d, 774, ry + 38, "自動第 1", f_bold(20), BLUE, "#FFFFFF", pad_x=16, pad_y=7, center=True)

        d.text((204, 756), "按下空白、標點或換視窗即自動清空上下文避免誤導", font=f_reg(19), fill=SUBTLE)

        # Right sub-card: Auto phrase
        d.rounded_rectangle([988, 408, 1752, 820], radius=18, fill=GREEN_BG, outline=GREEN_BD, width=2)
        d.text((1024, 438), "自動學習連續輸入的 2–4 字新詞", font=f_bold(28), fill=GREEN)
        d.text((1024, 480), "達門檻（預設 2 次）即自動依輕鬆規則產碼入庫", font=f_reg(22), fill=MUTED)

        tsv_lines = [
            ("U", "編碼   詞條   次數   序號", "單詞學詞 (Unigram)"),
            ("B", "前詞   後詞   次數   序號", "上下文搭配 (Bigram)"),
            ("P", "編碼   新詞", "自動學會的 2–4 字新詞"),
        ]
        for i, (tag, cols, note) in enumerate(tsv_lines):
            ry = 542 + i * 86
            d.rounded_rectangle([1024, ry, 1716, ry + 70], radius=12, fill="#FFFFFF", outline=GREEN_BD, width=2)
            draw_pill(d, 1044, ry + 16, tag, f_mono(22, True), GREEN, "#FFFFFF", pad_x=14, pad_y=6)
            d.text((1114, ry + 12), cols, font=f_mono(19), fill=TEXT)
            d.text((1114, ry + 40), note, font=f_reg(17), fill=SUBTLE)

    draw_subtitle(img, "忘記字根打 \\ 注音、打英文直接按大寫，系統還會自動記憶你的常用詞", fade_alpha(lt, dur, 0.4, 0.4), dark=False)


def render_ch5(img: Image.Image, t: float):
    lt = t - S5[0]
    dur = S5[1] - S5[0]
    draw_chapter_header(img, 5, "10 項設定面板導覽（fcitx5-configtool）", "依個人打字習慣自由微調選字、智慧排序與字根提示")
    d = ImageDraw.Draw(img)

    # Spotlight group cycle: 0 (0-5s), 1 (5-10s), 2 (10-15s)
    grp = 0 if lt < 5.0 else (1 if lt < 10.0 else 2)

    # Left mockup dialog: 輕鬆輸入法2027 — Fcitx 設定
    draw_card(d, [88, 134, 1188, 886], radius=20, fill="#F8FAFC", outline="#94A3B8", width=2, shadow_color="#DBE3EE", shadow_offset=8)
    # Titlebar
    d.rounded_rectangle([88, 134, 1188, 192], radius=18, fill="#1E293B")
    d.rectangle([88, 172, 1188, 192], fill="#1E293B")
    text_center(d, 638, 163, "輕鬆輸入法 2027  —  Fcitx 設定", f_bold(24), "#FFFFFF")

    options = [
        # (group, kind, label, val)
        (0, "num",   "1. 每頁候選字數", "10  (範圍 3–10)"),
        (0, "check", "2. 選字時續打字根自動頂字上屏", True),
        (1, "drop",  "3. 動態學詞排序模式", "MRU  /  Frequency  /  Off"),
        (0, "check", "4. 輸入字根時即時顯示候選預覽", False),
        (0, "check", "5. 無符合字詞時顯示提示", True),
        (1, "check", "6. 啟用上下文關聯排序（Bigram）", True),
        (1, "check", "7. 自動學習連續輸入的新詞（2–4字）", True),
        (1, "num",   "8. 自動學新詞觸發次數門檻", "2  (範圍 2–5)"),
        (2, "check", "9. 大寫字母啟動臨時英文混打模式", True),
        (2, "drop",  "10. 字根反查提示模式", "Off（預設）"),
    ]
    grp_colors = [BLUE, TEAL, PURPLE]

    ry = 212
    rh = 62
    for g, kind, label, val in options:
        is_hl = (g == grp)
        col = grp_colors[g]
        fill = "#FFFFFF" if is_hl else "#F1F5F9"
        bd = col if is_hl else "#E2E8F0"
        d.rounded_rectangle([118, ry, 1158, ry + rh - 8], radius=10, fill=fill, outline=bd, width=3 if is_hl else 1)
        d.text((146, ry + 13), label, font=f_bold(22) if is_hl else f_reg(22), fill=TEXT if is_hl else SUBTLE)
        if kind == "check":
            draw_check_inline(d, 1094, ry + 14, size=26, checked=bool(val), bg=col if is_hl else "#94A3B8")
        else:
            d.rounded_rectangle([728, ry + 8, 1134, ry + rh - 16], radius=8, fill="#FFFFFF", outline=col if is_hl else "#CBD5E1", width=2)
            text_center(d, 931, ry + (rh - 8) / 2, str(val), f_bold(19) if is_hl else f_reg(19), col if is_hl else MUTED)
        ry += rh

    # Right explanation panel
    info = [
        ("選字與流暢度設定", BLUE, BLUE_BG, BLUE_BD, [
            ("每頁候選字數", "預設 10；搭配直排與大字體可設 5–7"),
            ("自動頂字上屏", "開啟後續打新字根免按 Enter，速度倍增"),
            ("即時候選預覽", "盲打習慣建議維持關閉，免視覺干擾"),
            ("無符合字詞提示", "查無編碼時於下方貼心提示"),
        ]),
        ("智慧學詞與固定順序", TEAL, TEAL_BG, TEAL_BD, [
            ("MRU（預設）", "最近剛選過的字自動浮上第 1 位"),
            ("Frequency", "依累計選字次數排名，穩定不易跳動"),
            ("Off（固定順序）", "關閉動態排序與 Bigram，嚴格照主字典"),
            ("自動學新詞門檻", "調高為 3–4 可減少偶然連打誤學"),
        ]),
        ("混打與精簡版面", PURPLE, PURPLE_BG, PURPLE_BD, [
            ("臨時英文混打", "大寫 A–Z 直接打英文，可隨時開關"),
            ("預設 Off（推薦）", "候選視窗最乾淨，無字根提示干擾"),
            ("ReverseLookup", "僅 \\ 詞音反查時於底部顯示雨Ｌ 6'"),
            ("Always", "所有選字時皆於底部精簡顯示拆碼"),
        ]),
    ]
    ititle, icol, ibg, ibd, bullets = info[grp]
    draw_card(d, [1228, 134, 1836, 886], radius=22, fill="#FFFFFF", outline=ibd, width=3, shadow_color="#DBE3EE", shadow_offset=8)
    d.rounded_rectangle([1228, 134, 1836, 148], radius=7, fill=icol)
    draw_pill(d, 1264, 174, f"重點群組 {grp + 1} / 3", f_bold(20), ibg, icol, pad_x=18, pad_y=7, outline=ibd, outline_width=1)
    d.text((1264, 228), ititle, font=f_bold(34), fill=TEXT)

    for i, (bh, bd_txt) in enumerate(bullets):
        by = 304 + i * 126
        d.rounded_rectangle([1264, by, 1800, by + 104], radius=16, fill=ibg, outline=ibd, width=2)
        d.ellipse([1290, by + 26, 1304, by + 40], fill=icol)
        d.text((1318, by + 18), bh, font=f_bold(24), fill=TEXT)
        d.text((1318, by + 58), bd_txt, font=f_reg(20), fill=MUTED)

    d.text((1264, 826), "設定檔：~/.config/fcitx5/conf/ez75table.conf", font=f_mono(17), fill=SUBTLE)
    draw_subtitle(img, "開啟 fcitx5-configtool 即可依個人習慣微調 10 項設定", fade_alpha(lt, dur, 0.4, 0.4), dark=False)


def render_outro(img: Image.Image, t: float):
    lt = t - S6[0]
    dur = S6[1] - S6[0]
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=BLUE)

    text_center(d, W / 2, 186, "日常快捷鍵速查與總結", f_bold(62), NAVY)
    text_center(d, W / 2, 256, "記住這四個動作，馬上順暢使用輕鬆輸入法 2027", f_reg(30), MUTED)

    shortcuts = [
        ("左 Shift", "中／英快速切換", BLUE, BLUE_BG, BLUE_BD),
        ("Space", "顯示候選／翻頁", TEAL, TEAL_BG, TEAL_BD),
        ("\\ + 注音", "單字詞音反查", PURPLE, PURPLE_BG, PURPLE_BD),
        ("大寫 A–Z", "臨時英文混打", AMBER, AMBER_BG, AMBER_BD),
    ]
    cw, ch, gap = 376, 236, 36
    sx = (W - (cw * 4 + gap * 3)) / 2
    for i, (key, desc, col, bg, bd) in enumerate(shortcuts):
        p = ease_out_back(clamp01((lt - i * 0.15) / 0.5))
        x0 = sx + i * (cw + gap)
        y0 = 336 + (1 - clamp01(p)) * 22
        draw_card(d, [x0, y0, x0 + cw, y0 + ch], radius=22, fill="#FFFFFF", outline=bd, width=2, shadow_color="#DBE3EE", shadow_offset=8)
        draw_pill(d, x0 + cw / 2, y0 + 88, key, f_mono(30, True), bg, col, pad_x=28, pad_y=14, outline=col, outline_width=2, center=True)
        text_center(d, x0 + cw / 2, y0 + 178, desc, f_bold(28), TEXT)

    # Bottom doc & repo card
    draw_card(d, [W / 2 - 540, 646, W / 2 + 540, 822], radius=22, fill="#FFFFFF", outline="#CBD5E1", width=2, shadow_color="#DBE3EE", shadow_offset=8)
    text_center(d, W / 2, 704, "完整圖文版用戶指南：docs/USER_GUIDE.md", f_bold(30), NAVY)
    text_center(d, W / 2, 764, "專案倉庫：github.com/alphones/ez75-fcitx5", f_mono(26, True), BLUE)

    draw_subtitle(img, "祝你打字輕鬆愉快！完整圖文指南請參閱 docs/USER_GUIDE.md", fade_alpha(lt, dur, 0.4, 0.8), dark=False)


SCENES = [
    (S0, render_intro),
    (S1, render_ch1),
    (S2, render_ch2),
    (S3, render_ch3),
    (S4, render_ch4),
    (S5, render_ch5),
    (S6, render_outro),
]


def build_audio(wav_path: Path):
    synth = AudioSynth(DURATION)
    synth.add_tutorial_bgm()
    # Gentle whoosh on chapter transitions
    for (start, _), _ in SCENES[1:]:
        synth.add_whoosh(start - 0.14, dur=0.28, amp=0.05)
    # Chapter 1 terminal typing
    for i in range(len("sudo ./deploy.sh")):
        synth.add_keyclick(S1[0] + 0.5 + i * 0.088, amp=0.075)
    for dt in (2.4, 3.4, 4.4):
        synth.add_chime(S1[0] + dt, freq=659.25, amp=0.045)
    # Chapter 3 typing demo
    for dt in (0.8, 1.6, 5.2, 6.8, 8.6, 10.2, 12.6, 13.8):
        synth.add_keyclick(S3[0] + dt, amp=0.10)
    synth.add_space_click(S3[0] + 2.8, amp=0.12)
    synth.add_chime(S3[0] + 12.65, freq=587.33, amp=0.055)
    # Chapter 4 reverse lookup & temp English
    for i in range(5):
        synth.add_keyclick(S4[0] + 0.6 + i * 0.48, amp=0.09)
    synth.add_chime(S4[0] + 3.2, freq=659.25, amp=0.05)
    for i in range(6):
        synth.add_keyclick(S4[0] + 6.6 + i * 0.36, amp=0.085)
    synth.add_chime(S4[0] + 9.8, freq=783.99, amp=0.05)
    synth.add_chime(S6[0] + 0.3, freq=523.25, amp=0.06)
    synth.write_wav(wav_path)


def render_frame_at(bg: Image.Image, t: float) -> Image.Image:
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
            draw_progress_bar(img, t / DURATION, bar_color=BLUE, track_color="#CBD5E1")
            return img
    return bg.copy()


def main():
    t0 = time.time()
    bg = make_light_guide_bg()
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = Path(tf.name)
    try:
        print(f"[Tutorial] Synthesizing {DURATION:.1f}s stereo BGM + SFX...")
        build_audio(wav_path)
        print(f"[Tutorial] Audio ready in {time.time() - t0:.1f}s. Rendering {TOTAL_FRAMES} frames -> {OUT_MP4}")
        with VideoEncoder(OUT_MP4, wav_path, width=W, height=H, fps=FPS, bitrate_kbps=5000) as enc:
            for fi in range(TOTAL_FRAMES):
                t = fi / FPS
                frame = render_frame_at(bg, t)
                enc.write_frame(frame)
                if (fi + 1) % 360 == 0 or fi + 1 == TOTAL_FRAMES:
                    print(f"  frame {fi + 1}/{TOTAL_FRAMES} ({t:.1f}s) elapsed {time.time() - t0:.1f}s")
    finally:
        wav_path.unlink(missing_ok=True)
    print(f"[Tutorial] Done! {OUT_MP4} ({OUT_MP4.stat().st_size:,} bytes) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
