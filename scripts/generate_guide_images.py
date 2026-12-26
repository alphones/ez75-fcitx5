#!/usr/bin/env python3
"""Generate crisp, modern Traditional Chinese user guide illustrations for 輕鬆輸入法2027."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "images"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONT_REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
CJK_INDEX = 3   # Noto Sans CJK TC
MONO_INDEX = 8  # Noto Sans Mono CJK TC


def f_reg(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_REG, size, index=CJK_INDEX)


def f_bold(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD, size, index=CJK_INDEX)


def f_mono(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size, index=MONO_INDEX)


# Palette (modern clean light theme)
BG = "#F8FAFC"
CARD = "#FFFFFF"
BORDER = "#CBD5E1"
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

RED = "#DC2626"
RED_BG = "#FEF2F2"
RED_BD = "#FCA5A5"

GREEN = "#15803D"
GREEN_BG = "#F0FDF4"
GREEN_BD = "#86EFAC"

SLATE_BG = "#F1F5F9"
SLATE_BD = "#94A3B8"


def draw_header(draw: ImageDraw.ImageDraw, width: int, title: str, subtitle: str, badge: str):
    draw.rectangle([0, 0, width, 108], fill="#0F172A")
    # Accent bar
    draw.rectangle([0, 104, width, 110], fill=BLUE)
    # Badge pill
    bf = f_bold(18)
    bw = draw.textlength(badge, font=bf) + 28
    draw.rounded_rectangle([48, 22, 48 + bw, 54], radius=16, fill=BLUE)
    draw.text((62, 26), badge, font=bf, fill="#FFFFFF")
    # Title & subtitle
    draw.text((48 + bw + 18, 19), title, font=f_bold(34), fill="#FFFFFF")
    draw.text((48, 66), subtitle, font=f_reg(20), fill="#CBD5E1")


def draw_shadow_card(draw: ImageDraw.ImageDraw, box, radius=14, fill=CARD, outline=BORDER, width=2):
    x0, y0, x1, y1 = box
    draw.rounded_rectangle([x0 + 2, y0 + 4, x1 + 2, y1 + 4], radius=radius, fill="#E2E8F0")
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def text_center(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((cx - tw / 2 - bbox[0], cy - th / 2 - bbox[1]), text, font=font, fill=fill)


# ---------------------------------------------------------------------------
# 1. Keyboard Layout (keyboard-layout.png)
# ---------------------------------------------------------------------------
def gen_keyboard_layout():
    W, H = 1640, 780
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    draw_header(
        d, W,
        "輕鬆輸入法2027 鍵盤字根總覽圖",
        "完整對應 src/ezradical.cpp 字根表（ANSI 標準美式鍵盤配置）｜中文模式下直接按大寫 A–Z 可啟動臨時英文混打",
        "圖解 1"
    )

    # Keyboard outer frame
    draw_shadow_card(d, [40, 140, W - 40, 650], radius=18, fill="#E2E8F0", outline="#94A3B8", width=2)

    u = 98   # 1u key width
    kh = 104 # key height
    gap = 8
    start_x = 62
    start_y = 168

    def key_style(kind: str):
        if kind == "num":
            return BLUE_BG, BLUE_BD, BLUE, TEXT
        if kind == "alpha":
            return CARD, BORDER, "#334155", TEXT
        if kind == "punct":
            return AMBER_BG, AMBER_BD, AMBER, TEXT
        if kind == "bs":
            return PURPLE_BG, PURPLE_BD, PURPLE, PURPLE
        return SLATE_BG, SLATE_BD, MUTED, MUTED

    # Rows: (key_label, shifted_label, main_radical, shift_radical, width_u, kind)
    rows = [
        [
            ("`", "~", "ㄏ", "～", 1.0, "punct"),
            ("1", "!", "│", "！", 1.0, "num"),
            ("2", "@", "車", "＠", 1.0, "num"),
            ("3", "#", "糸", "＃", 1.0, "num"),
            ("4", "$", "言", "＄", 1.0, "num"),
            ("5", "%", "貝", "％", 1.0, "num"),
            ("6", "^", "雨", "︿", 1.0, "num"),
            ("7", "&", "ㄇ", "＆", 1.0, "num"),
            ("8", "*", "八", "＊", 1.0, "num"),
            ("9", "(", "耳", "（", 1.0, "num"),
            ("0", ")", "鳥", "）", 1.0, "num"),
            ("-", "_", "ㄦ", "＿", 1.0, "punct"),
            ("=", "+", "母", "＋", 1.0, "punct"),
            ("Back", "", "退格", "", 1.56, "mod"),
        ],
        [
            ("Tab", "", "換候選", "", 1.4, "mod"),
            ("Q", "", "手", "", 1.0, "alpha"),
            ("W", "", "田", "", 1.0, "alpha"),
            ("E", "", "水", "", 1.0, "alpha"),
            ("R", "", "口", "", 1.0, "alpha"),
            ("T", "", "廾", "", 1.0, "alpha"),
            ("Y", "", "、", "", 1.0, "alpha"),
            ("U", "", "山", "", 1.0, "alpha"),
            ("I", "", "戈", "", 1.0, "alpha"),
            ("O", "", "人", "", 1.0, "alpha"),
            ("P", "", "心", "", 1.0, "alpha"),
            ("[", "{", "匚", "【", 1.0, "punct"),
            ("]", "}", "】", "】", 1.0, "punct"),
            ("\\", "|", "的", "詞音", 1.16, "bs"),
        ],
        [
            ("Caps", "", "大寫英", "", 1.72, "mod"),
            ("A", "", "日", "", 1.0, "alpha"),
            ("S", "", "尸", "", 1.0, "alpha"),
            ("D", "", "木", "", 1.0, "alpha"),
            ("F", "", "火", "", 1.0, "alpha"),
            ("G", "", "土", "", 1.0, "alpha"),
            ("H", "", "竹", "", 1.0, "alpha"),
            ("J", "", "十", "", 1.0, "alpha"),
            ("K", "", "大", "", 1.0, "alpha"),
            ("L", "", "中", "", 1.0, "alpha"),
            (";", ":", "寸", "：", 1.0, "punct"),
            ("'", '"', "Ｌ", "”", 1.0, "punct"),
            ("Enter", "", "確認", "", 1.84, "mod"),
        ],
        [
            ("Shift", "", "中英切", "", 2.15, "mod"),
            ("Z", "", "Ｚ", "", 1.0, "alpha"),
            ("X", "", "又", "", 1.0, "alpha"),
            ("C", "", "金", "", 1.0, "alpha"),
            ("V", "", "女", "", 1.0, "alpha"),
            ("B", "", "月", "", 1.0, "alpha"),
            ("N", "", "弓", "", 1.0, "alpha"),
            ("M", "", "一", "", 1.0, "alpha"),
            (",", "<", "／", "＜", 1.0, "punct"),
            (".", ">", "＼", "＞", 1.0, "punct"),
            ("/", "?", "ㄥ", "？", 1.0, "punct"),
            ("Shift", "", "選大寫", "", 2.41, "mod"),
        ],
    ]

    fk_main = f_mono(22, bold=True)
    fk_shift = f_mono(15, bold=False)
    fr_big = f_bold(34)
    fr_small = f_bold(19)
    f_mod = f_bold(17)
    f_mod_sub = f_reg(15)

    y = start_y
    for row in rows:
        x = start_x
        for key, skey, rad, srad, wu, kind in row:
            kw = int(round(wu * u + (wu - 1) * gap))
            # Cap exact right edge cleanly
            fill, bd, kc, rc = key_style(kind)
            # subtle keycap shadow
            d.rounded_rectangle([x, y + 3, x + kw, y + kh + 3], radius=10, fill="#CBD5E1")
            d.rounded_rectangle([x, y, x + kw, y + kh], radius=10, fill=fill, outline=bd, width=2)
            if kind == "mod":
                text_center(d, x + kw / 2, y + 38, key, f_mod, kc)
                text_center(d, x + kw / 2, y + 70, rad, f_mod_sub, SUBTLE)
            else:
                # primary key top-left
                d.text((x + 11, y + 7), key, font=fk_main, fill=kc)
                # shifted key top-right
                if skey:
                    sw = d.textlength(skey, font=fk_shift)
                    d.text((x + kw - sw - 10, y + 10), skey, font=fk_shift, fill=SUBTLE)
                # main radical center-bottom
                if srad:
                    text_center(d, x + kw * 0.40, y + 66, rad, fr_big, rc)
                    text_center(d, x + kw * 0.78, y + 70, srad, fr_small, SUBTLE if kind != "bs" else PURPLE)
                else:
                    text_center(d, x + kw / 2, y + 66, rad, fr_big, rc)
            x += kw + gap
        y += kh + 14

    # Legend bar
    draw_shadow_card(d, [40, 676, W - 40, 748], radius=14, fill=CARD, outline=BORDER, width=2)
    items = [
        (BLUE_BG, BLUE_BD, "數字部首鍵 (1–0)"),
        (CARD, BORDER, "英文字母字根鍵 (A–Z)"),
        (AMBER_BG, AMBER_BD, "符號／標點字根鍵 (` - = ; ' [ ] , . / 及 ~)"),
        (PURPLE_BG, PURPLE_BD, "\\ 單鍵「的」／詞音反查前導鍵"),
        (SLATE_BG, SLATE_BD, "控制與導航鍵"),
    ]
    lx = 68
    fl = f_reg(20)
    for fill, bd, label in items:
        d.rounded_rectangle([lx, 697, lx + 28, 725], radius=6, fill=fill, outline=bd, width=2)
        d.text((lx + 38, 697), label, font=fl, fill=TEXT)
        lx += int(d.textlength(label, font=fl)) + 68

    img.save(OUT_DIR / "keyboard-layout.png", "PNG")


# ---------------------------------------------------------------------------
# 2. Coding Rules & Four Modes (coding-rules.png)
# ---------------------------------------------------------------------------
def gen_coding_rules():
    W, H = 1640, 910
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    draw_header(
        d, W,
        "輕鬆取碼規則與輸入模式速查",
        "單字與 2 / 3 / 4+ 字詞的拆碼邏輯一目了然｜組字後按 Space 展開候選，或開啟「即時顯示候選預覽」",
        "圖解 2"
    )

    cards = [
        {
            "title": "1. 單字拆碼（1–2 碼）",
            "accent": BLUE, "bg": BLUE_BG, "bd": BLUE_BD,
            "rule": "取字形首尾或部首字根（常用字有 1 碼簡碼）",
            "examples": [
                ("o / d", "人 / 木（1 碼常用字）"),
                ("e/", "水＋ㄥ → 法"),
                ("6'", "雨＋Ｌ → 電"),
                ("2m", "車＋一 → 輕"),
            ],
        },
        {
            "title": "2. 二字詞（全碼串接）",
            "accent": TEAL, "bg": TEAL_BG, "bd": TEAL_BD,
            "rule": "第一字全碼 ＋ 第二字全碼（總長 ≤ 6 碼）",
            "examples": [
                ("hj6'", "筆(hj) ＋ 電(6') → 筆電"),
                ("atey", "開(at) ＋ 源(ey) → 開源"),
                ("6/yb", "雲(6/) ＋ 端(yb) → 雲端"),
                ("m57v", "資(m5) ＋ 安(7v) → 資安"),
            ],
        },
        {
            "title": "3. 三字詞（各取首碼）",
            "accent": PURPLE, "bg": PURPLE_BG, "bd": PURPLE_BD,
            "rule": "三字各取第一碼：A首 ＋ B首 ＋ C首",
            "examples": [
                ("ehe", "演(e8) ＋ 算(ht) ＋ 法(e/) → 演算法"),
                ("y1y", "新(y) ＋ 北(1') ＋ 市(y) → 新北市"),
                ("dd[", "板(d) ＋ 橋(d) ＋ 區([) → 板橋區"),
                ("6,2", "電(6') ＋ 動(,) ＋ 車(2) → 電動車"),
            ],
        },
        {
            "title": "4. 四字以上詞（前四字首碼）",
            "accent": "#0284C7", "bg": "#F0F9FF", "bd": "#7DD3FC",
            "rule": "取前四字的第一碼：A首 ＋ B首 ＋ C首 ＋ D首",
            "examples": [
                ("om,j", "人(o)工(mm)智(,a)慧(jp) → 人工智慧"),
                ("k44d", "大語言模型（前四字首碼）"),
                ("2m2o", "輕鬆輸入法（前四字首碼）"),
                ("dr,n", "機器學習（前四字首碼）"),
            ],
        },
        {
            "title": "5. 常用標點與符號速打",
            "accent": AMBER, "bg": AMBER_BG, "bd": AMBER_BD,
            "rule": "不需切全形，直接按對應符號鍵＋空白／Enter",
            "examples": [
                (",  .  y", "，   。   、"),
                ("~  ...", "～（全形波浪）   …（刪節號）"),
                ("--  ..", "—（破折號）   ‧ / ·（間隔號）"),
                ("[   ]", "「   」（搭配 ]] 可出 』）"),
            ],
        },
        {
            "title": "6. 詞音反查 ＆ 臨時英文混打",
            "accent": GREEN, "bg": GREEN_BG, "bd": GREEN_BD,
            "rule": "忘記字根或想穿插英文專有名詞，皆不需切換輸入法",
            "examples": [
                ("\\11x", "巴比倫  [單字旁會顯示字根碼]"),
                ("\\", "單鍵按 Space 直接輸出「的」"),
                ("GitHub", "中文模式直打大寫 A–Z 進入英文緩衝"),
                ("Enter / Space", "送出英文（或空白）並自動回中文"),
            ],
        },
    ]

    cols, rows_n = 3, 2
    margin_x, margin_y = 40, 144
    gap_x, gap_y = 26, 26
    cw = (W - 2 * margin_x - (cols - 1) * gap_x) // cols
    ch = (H - margin_y - 40 - (rows_n - 1) * gap_y) // rows_n

    ft = f_bold(24)
    fr = f_reg(18)
    fk = f_mono(19, bold=True)
    fv = f_reg(19)

    for idx, c in enumerate(cards):
        r, col = divmod(idx, cols)
        x0 = margin_x + col * (cw + gap_x)
        y0 = margin_y + r * (ch + gap_y)
        x1, y1 = x0 + cw, y0 + ch
        draw_shadow_card(d, [x0, y0, x1, y1], radius=16, fill=CARD, outline=BORDER, width=2)
        # Card top band
        d.rounded_rectangle([x0, y0, x1, y0 + 56], radius=16, fill=c["bg"], outline=c["bd"], width=2)
        d.rectangle([x0 + 2, y0 + 36, x1 - 2, y0 + 56], fill=c["bg"])
        d.line([x0 + 2, y0 + 56, x1 - 2, y0 + 56], fill=c["bd"], width=2)
        d.text((x0 + 20, y0 + 13), c["title"], font=ft, fill=c["accent"])

        d.text((x0 + 20, y0 + 70), c["rule"], font=fr, fill=MUTED)

        ey = y0 + 116
        for key, desc in c["examples"]:
            kw = max(92, int(d.textlength(key, font=fk)) + 22)
            d.rounded_rectangle([x0 + 20, ey, x0 + 20 + kw, ey + 39], radius=8, fill=SLATE_BG, outline=BORDER, width=1)
            text_center(d, x0 + 20 + kw / 2, ey + 19, key, fk, c["accent"])
            d.text((x0 + 32 + kw, ey + 6), desc, font=fv, fill=TEXT)
            ey += 55

    img.save(OUT_DIR / "coding-rules.png", "PNG")


# ---------------------------------------------------------------------------
# 3. Settings Panel Guide (settings-guide.png)
# ---------------------------------------------------------------------------
def gen_settings_guide():
    W, H = 1640, 1060
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    draw_header(
        d, W,
        "輕鬆輸入法2027 設定面板完整圖解（共 10 項）",
        "開啟方式：fcitx5-configtool → 點選「輕鬆輸入法2027」右側設定圖示｜設定檔：~/.config/fcitx5/conf/ez75table.conf",
        "圖解 3"
    )

    # Left panel: UI mockup
    lx0, ly0, lx1, ly1 = 40, 144, 728, 1020
    draw_shadow_card(d, [lx0, ly0, lx1, ly1], radius=14, fill="#F3F4F6", outline="#94A3B8", width=2)
    # Window title bar
    d.rounded_rectangle([lx0, ly0, lx1, ly0 + 50], radius=14, fill="#1E293B")
    d.rectangle([lx0, ly0 + 30, lx1, ly0 + 50], fill="#1E293B")
    text_center(d, (lx0 + lx1) / 2, ly0 + 25, "輕鬆輸入法2027 — Fcitx 設定", f_bold(22), "#FFFFFF")
    # Close dot
    d.ellipse([lx1 - 36, ly0 + 14, lx1 - 14, ly0 + 36], fill="#38BDF8")
    text_center(d, lx1 - 25, ly0 + 25, "×", f_bold(18), "#0F172A")

    options = [
        ("①", "每頁候選字數：", "spin", "10", "單頁顯示 3–10 個候選與選字鍵；預設 10"),
        ("②", "選字時續打字根自動頂字上屏", "check", True, "選字狀態續打字根 → 送出反白候選並起新碼"),
        ("③", "動態學詞排序模式：", "combo", "MRU", "MRU(最近優先) / Frequency(詞頻) / Off(關閉)"),
        ("④", "輸入字根時即時顯示候選預覽", "check", False, "免按 Space 即時顯示候選；盲打族建議關閉"),
        ("⑤", "無符合字詞時顯示提示", "check", True, "查無字詞按 Space 時在下方提示「無符合字詞」"),
        ("⑥", "啟用上下文關聯排序（Bigram）", "check", True, "依上一個詞智慧重排重碼候選（如「人工」後優先「智慧」）"),
        ("⑦", "自動學習連續輸入的新詞（2–4字）", "check", True, "連打相同 2–4 字專有名詞達門檻自動造詞入庫"),
        ("⑧", "自動學新詞觸發次數門檻：", "spin", "2", "設定 2–5 次；調高至 3–4 可減少偶發誤學"),
        ("⑨", "大寫字母啟動臨時英文混打模式", "check", True, "中文直打 GitHub / VSCode，Enter/Space 送出回中文"),
        ("⑩", "選字時顯示字根反查提示", "check", True, "選字時下方顯示拆碼，\\ 詞音單字旁加註 [字根碼]"),
    ]

    fo = f_reg(20)
    fbadge = f_bold(18)
    fval = f_mono(19, bold=True)

    oy = ly0 + 82
    row_h = 70
    for num, label, kind, val, _ in options:
        # Number circle on mockup left
        d.ellipse([lx0 + 18, oy + 7, lx0 + 48, oy + 37], fill=BLUE)
        text_center(d, lx0 + 33, oy + 22, num, fbadge, "#FFFFFF")

        if kind == "check":
            bx0, by0 = lx0 + 62, oy + 9
            d.rounded_rectangle([bx0, by0, bx0 + 26, by0 + 26], radius=5,
                                fill=BLUE if val else "#FFFFFF",
                                outline=BLUE if val else "#64748B", width=2)
            if val:
                d.line([bx0 + 6, by0 + 13, bx0 + 11, by0 + 19, bx0 + 20, by0 + 7],
                       fill="#FFFFFF", width=3)
            d.text((bx0 + 38, oy + 6), label, font=fo, fill=TEXT)
        elif kind == "spin":
            d.text((lx0 + 62, oy + 6), label, font=fo, fill=TEXT)
            sx0, sx1 = lx0 + 356, lx1 - 28
            d.rounded_rectangle([sx0, oy + 3, sx1, oy + 41], radius=6, fill="#FFFFFF", outline="#94A3B8", width=2)
            d.text((sx0 + 14, oy + 7), str(val), font=fval, fill=TEXT)
            # Up/down arrows box
            d.line([sx1 - 30, oy + 5, sx1 - 30, oy + 39], fill="#CBD5E1", width=1)
            d.polygon([(sx1 - 15, oy + 12), (sx1 - 22, oy + 20), (sx1 - 8, oy + 20)], fill="#475569")
            d.polygon([(sx1 - 15, oy + 32), (sx1 - 22, oy + 24), (sx1 - 8, oy + 24)], fill="#475569")
        elif kind == "combo":
            d.text((lx0 + 62, oy + 6), label, font=fo, fill=TEXT)
            sx0, sx1 = lx0 + 356, lx1 - 28
            d.rounded_rectangle([sx0, oy + 3, sx1, oy + 41], radius=6, fill="#FFFFFF", outline="#94A3B8", width=2)
            d.text((sx0 + 14, oy + 7), str(val), font=fval, fill=TEXT)
            d.polygon([(sx1 - 16, oy + 27), (sx1 - 24, oy + 17), (sx1 - 8, oy + 17)], fill="#475569")

        oy += row_h

    # Mockup bottom buttons
    by = ly1 - 62
    d.rounded_rectangle([lx0 + 24, by, lx0 + 210, by + 40], radius=8, fill="#FFFFFF", outline="#94A3B8", width=1)
    text_center(d, lx0 + 117, by + 20, "還原成預設值(D)", f_reg(18), TEXT)
    d.rounded_rectangle([lx1 - 248, by, lx1 - 134, by + 40], radius=8, fill="#FFFFFF", outline="#94A3B8", width=1)
    text_center(d, lx1 - 191, by + 20, "取消(C)", f_reg(18), TEXT)
    d.rounded_rectangle([lx1 - 122, by, lx1 - 24, by + 40], radius=8, fill=BLUE, outline=BLUE, width=1)
    text_center(d, lx1 - 73, by + 20, "確定(O)", f_bold(18), "#FFFFFF")

    # Right panel: callout explanations + recommended profiles
    rx0, rx1 = 762, W - 40
    draw_shadow_card(d, [rx0, ly0, rx1, 862], radius=14, fill=CARD, outline=BORDER, width=2)
    d.text((rx0 + 24, ly0 + 18), "各選項功能與建議說明", font=f_bold(24), fill=TEXT)
    d.line([rx0 + 20, ly0 + 58, rx1 - 20, ly0 + 58], fill="#E2E8F0", width=2)

    fdesc = f_reg(19)
    fhead = f_bold(19)
    ry = ly0 + 74
    for num, label, _, _, desc in options:
        d.ellipse([rx0 + 22, ry + 4, rx0 + 52, ry + 34], fill=BLUE_BG, outline=BLUE_BD, width=2)
        text_center(d, rx0 + 37, ry + 19, num, fbadge, BLUE)
        short_label = label.rstrip("：")
        d.text((rx0 + 64, ry + 2), short_label, font=fhead, fill=TEXT)
        d.text((rx0 + 64, ry + 28), desc, font=fdesc, fill=MUTED)
        ry += 63

    # Recommended profiles card
    draw_shadow_card(d, [rx0, 882, rx1, 1020], radius=14, fill=TEAL_BG, outline=TEAL_BD, width=2)
    d.text((rx0 + 24, 896), "三種推薦設定組合", font=f_bold(21), fill=TEAL)
    profiles = [
        ("經典盲打派：", "④ 關閉即時預覽 ｜ ③ Off 或 MRU ｜ ② 視習慣"),
        ("現代智慧派（預設）：", "②⑤⑥⑦⑨⑩ 全開 ｜ ③ MRU ｜ ⑧ 2–3 次"),
        ("極速預覽派：", "④ 開啟即時預覽 ｜ ① 設 5–7 ｜ ③ Frequency"),
    ]
    py = 930
    for name, cfg in profiles:
        d.text((rx0 + 24, py), f"• {name}", font=f_bold(18), fill=TEXT)
        d.text((rx0 + 242, py), cfg, font=f_reg(18), fill=MUTED)
        py += 28

    img.save(OUT_DIR / "settings-guide.png", "PNG")


# ---------------------------------------------------------------------------
# 4. Fcitx 5 Setup Guide (fcitx5-setup.png)
# ---------------------------------------------------------------------------
def gen_fcitx5_setup():
    W, H = 1640, 760
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    draw_header(
        d, W,
        "Fcitx 5 必做設定圖解：輸入法順序、左 Shift 與放大字體",
        "避開兩個最常見的新手陷阱：輸入法順序放反導致左 Shift 反向、預設候選字級太小（Sans 10）",
        "圖解 4"
    )

    # Left card: IM ordering & Left Shift
    lx0, ly0, lx1, ly1 = 40, 144, 806, 720
    draw_shadow_card(d, [lx0, ly0, lx1, ly1], radius=16, fill=CARD, outline=BORDER, width=2)
    d.text((lx0 + 28, ly0 + 22), "① 輸入法順序與左 Shift 切換", font=f_bold(25), fill=TEXT)
    d.text((lx0 + 28, ly0 + 60), "fcitx5 將第 1 位視為「關閉／英文」，第 2 位起才是「啟用中」", font=f_reg(19), fill=MUTED)

    # Correct order box
    draw_shadow_card(d, [lx0 + 28, ly0 + 106, lx0 + 372, ly0 + 300], radius=12, fill=GREEN_BG, outline=GREEN_BD, width=2)
    d.ellipse([lx0 + 48, ly0 + 123, lx0 + 74, ly0 + 149], fill=GREEN)
    d.line([lx0 + 54, ly0 + 136, lx0 + 59, ly0 + 142, lx0 + 68, ly0 + 130], fill="#FFFFFF", width=3)
    d.text((lx0 + 82, ly0 + 121), "正確順序（群組 1）", font=f_bold(21), fill=GREEN)
    d.rounded_rectangle([lx0 + 48, ly0 + 164, lx0 + 352, ly0 + 216], radius=8, fill=CARD, outline=GREEN_BD, width=2)
    d.text((lx0 + 64, ly0 + 176), "1. 鍵盤 - 英語（美國）", font=f_bold(20), fill=TEXT)
    d.rounded_rectangle([lx0 + 48, ly0 + 228, lx0 + 352, ly0 + 280], radius=8, fill=BLUE_BG, outline=BLUE_BD, width=2)
    d.text((lx0 + 64, ly0 + 240), "2. 輕鬆輸入法2027", font=f_bold(20), fill=BLUE)

    # Wrong order box
    draw_shadow_card(d, [lx0 + 394, ly0 + 106, lx1 - 28, ly0 + 300], radius=12, fill=RED_BG, outline=RED_BD, width=2)
    d.ellipse([lx0 + 414, ly0 + 123, lx0 + 440, ly0 + 149], fill=RED)
    d.line([lx0 + 421, ly0 + 130, lx0 + 433, ly0 + 142], fill="#FFFFFF", width=3)
    d.line([lx0 + 433, ly0 + 130, lx0 + 421, ly0 + 142], fill="#FFFFFF", width=3)
    d.text((lx0 + 448, ly0 + 121), "錯誤順序（會反向）", font=f_bold(21), fill=RED)
    d.rounded_rectangle([lx0 + 414, ly0 + 164, lx1 - 48, ly0 + 216], radius=8, fill=CARD, outline=RED_BD, width=2)
    d.text((lx0 + 430, ly0 + 176), "1. 輕鬆輸入法2027", font=f_bold(20), fill=RED)
    d.rounded_rectangle([lx0 + 414, ly0 + 228, lx1 - 48, ly0 + 280], radius=8, fill=CARD, outline=BORDER, width=2)
    d.text((lx0 + 430, ly0 + 240), "2. 鍵盤 - 英語（美國）", font=f_reg(20), fill=MUTED)

    # Shift explanation
    d.rounded_rectangle([lx0 + 28, ly0 + 318, lx1 - 28, ly1 - 24], radius=12, fill=BLUE_BG, outline=BLUE_BD, width=2)
    d.text((lx0 + 48, ly0 + 332), "左 Shift（Shift_L）切換行為說明", font=f_bold(21), fill=BLUE)
    notes = [
        "• 預設狀態（Shift_L 在 AltTriggerKeys）：",
        "   新視窗先按 Ctrl+Space 叫出輕鬆輸入法，之後按左 Shift",
        "   即可在同一視窗內順暢來回切換「中／英」。",
        "• 若想「隨時直接按左 Shift」就從英文叫出輕鬆：",
        "   全域選項 → 觸發輸入法（TriggerKeys）→ 新增 Shift_L。",
        "• 找不到輕鬆輸入法？按 Super+Space 切回「群組 1」。",
    ]
    ny = ly0 + 370
    for line in notes:
        d.text((lx0 + 48, ny), line, font=f_reg(18), fill=TEXT)
        ny += 27

    # Right card: Font size & UI
    rx0, ry0, rx1, ry1 = 834, 144, W - 40, 720
    draw_shadow_card(d, [rx0, ry0, rx1, ry1], radius=16, fill=CARD, outline=BORDER, width=2)
    d.text((rx0 + 28, ry0 + 22), "② 放大候選字體與直排顯示", font=f_bold(25), fill=TEXT)
    d.text((rx0 + 28, ry0 + 60), "透過「經典使用者介面（Classic UI）」調整字級與排列方向", font=f_reg(19), fill=MUTED)

    steps = [
        ("1", "開啟 Fcitx 5 設定", "執行 fcitx5-configtool，切到「附加元件」分頁"),
        ("2", "找到「經典使用者介面」", "點擊右側設定圖示（Classic User Interface）"),
        ("3", "調整「字型（Font）」", "將預設 Sans 10 改為 Noto Sans CJK TC 14–16"),
        ("4", "選用：直排候選清單", "勾選「垂直候選清單」更易閱讀長詞與字根提示"),
    ]
    sy = ry0 + 106
    for sn, stitle, sdesc in steps:
        d.ellipse([rx0 + 28, sy + 4, rx0 + 64, sy + 40], fill=TEAL)
        text_center(d, rx0 + 46, sy + 22, sn, f_bold(20), "#FFFFFF")
        d.text((rx0 + 78, sy + 1), stitle, font=f_bold(20), fill=TEXT)
        d.text((rx0 + 78, sy + 29), sdesc, font=f_reg(18), fill=MUTED)
        sy += 70

    # Config snippet preview
    d.rounded_rectangle([rx0 + 28, ry0 + 394, rx1 - 28, ry0 + 500], radius=10, fill="#0F172A")
    d.text((rx0 + 46, ry0 + 404), "# ~/.config/fcitx5/conf/classicui.conf", font=f_mono(16), fill="#94A3B8")
    d.text((rx0 + 46, ry0 + 432), 'Font="Noto Sans CJK TC 16"', font=f_mono(18, bold=True), fill="#38BDF8")
    d.text((rx0 + 46, ry0 + 460), "Vertical Candidate List=True", font=f_mono(18), fill="#E2E8F0")

    # Size visual comparison
    d.text((rx0 + 28, ry0 + 516), "效果預覽：", font=f_bold(18), fill=MUTED)
    d.rounded_rectangle([rx0 + 128, ry0 + 512, rx0 + 318, ry0 + 550], radius=6, fill=SLATE_BG, outline=BORDER, width=1)
    text_center(d, rx0 + 223, ry0 + 531, "1. 下  2. 示  3. 不", f_reg(14), TEXT)
    d.text((rx0 + 332, ry0 + 518), "→", font=f_bold(22), fill=BLUE)
    d.rounded_rectangle([rx0 + 368, ry0 + 506, rx1 - 28, ry0 + 556], radius=6, fill=BLUE_BG, outline=BLUE_BD, width=2)
    text_center(d, (rx0 + 368 + rx1 - 28) / 2, ry0 + 531, "1. 下   2. 示   3. 不", f_bold(24), BLUE)

    img.save(OUT_DIR / "fcitx5-setup.png", "PNG")


if __name__ == "__main__":
    gen_keyboard_layout()
    gen_coding_rules()
    gen_settings_guide()
    gen_fcitx5_setup()
    print(f"Generated 4 images in {OUT_DIR}")
