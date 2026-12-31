# -*- coding: utf-8 -*-
"""週報圖卡產生器 — 德國知識小種子 Das deutsche Wissen
================================================================
版型：1080x1080、#F8F6F2 背景、白卡、頂部色條、badge、兩格 stats、
右上 Seedling Flat 精緻插畫、圓點 bullets、底部觀察框。2x 超取樣抗鋸齒。
字體：Noto Sans CJK TC（中文）＋ Noto Sans（拉丁/數字）。

設計哲學：scripts/cardgen/design_philosophy_seedling_flat.md
（品牌深藍描邊 #1F2937 是唯一輪廓線；每卡限「主題色＋金＋白」三色系；
　單一焦點細節；奇數韻律元素；分層表達深度、無漸層無透視。）

⚠️ 插畫安全區（嚴禁蓋到或貼近文字，適度留白——用戶 2026/07 W29 要求）：
  - 插畫僅允許出現在右上區塊：x ∈ [762, 922]、y ∈ [ILLU_TOP, ILLU_BOTTOM]
  - 與副標底緣（≈308）垂直間距 ≥ 18px、與 bullets 起點（456）間距 ≥ 8px
  - 新增插畫元件時務必檢查所有元素（含彩紙、陰影）不超出安全區

每週使用：複製本檔尾端 CARDS 範本區塊改內容，或
  from make_weekly_cards import make_card, ILLUS 自行組卡。
  python3 make_weekly_cards.py <輸出資料夾>
"""
import math
from PIL import Image, ImageDraw, ImageFont

S = 2  # supersample
W = H = 1080

# ── 插畫安全區 ──────────────────────────────────────────────
ILLU_CX, ILLU_CY = 842, 386   # 插畫中心
ILLU_TOP, ILLU_BOTTOM = 326, 448  # 垂直邊界（1x 座標）

CJK_R = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
CJK_B = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
LAT_R = '/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf'
LAT_B = '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'

# macOS fallback（本機字型由 Homebrew 裝在 ~/Library/Fonts，OTF 無 ttc index）
import os as _os
if not _os.path.exists(CJK_R):
    _MAC = _os.path.expanduser('~/Library/Fonts')
    CJK_R = f'{_MAC}/NotoSansCJKtc-Regular.otf'
    CJK_B = f'{_MAC}/NotoSansCJKtc-Bold.otf'
    LAT_R = f'{_MAC}/NotoSans-Regular.ttf'
    LAT_B = f'{_MAC}/NotoSans-Bold.ttf'

_font_cache = {}
def F(path, size, index=None):
    key = (path, size, index)
    if key not in _font_cache:
        if index is not None:
            _font_cache[key] = ImageFont.truetype(path, size, index=index)
        else:
            _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]

def cjk(size, bold=False):
    path = CJK_B if bold else CJK_R
    return F(path, size, index=3 if path.endswith('.ttc') else None)

def lat(size, bold=False):
    return F(LAT_B if bold else LAT_R, size)

def is_cjk_char(ch):
    o = ord(ch)
    return (0x2E80 <= o <= 0x9FFF or 0xF900 <= o <= 0xFAFF or
            0xFF00 <= o <= 0xFFEF or 0x3000 <= o <= 0x303F or
            o in (0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026, 0x2192, 0xB7))

def segments(text):
    runs = []
    for ch in text:
        c = is_cjk_char(ch)
        if runs and runs[-1][0] == c:
            runs[-1][1] += ch
        else:
            runs.append([c, ch])
    return runs

def mixed_width(text, size, bold=False):
    w = 0
    for c, s in segments(text):
        f = cjk(size, bold) if c else lat(size, bold)
        w += f.getlength(s)
    return w

def draw_mixed(d, xy, text, size, fill, bold=False, anchor='left'):
    """逐段切換 CJK / Latin 字體，共用 CJK baseline。anchor: left/center/right"""
    x, y = xy
    total = mixed_width(text, size, bold)
    if anchor == 'center':
        x -= total / 2
    elif anchor == 'right':
        x -= total
    ascent = cjk(size, bold).getmetrics()[0]
    base = y + ascent
    for c, s in segments(text):
        f = cjk(size, bold) if c else lat(size, bold)
        d.text((x, base), s, font=f, fill=fill, anchor='ls')
        x += f.getlength(s)
    return total

def wrap_mixed(text, size, max_w, bold=False):
    """混排斷行：CJK 逐字可斷、拉丁字詞不拆、中式禁則。"""
    units, cur = [], ''
    for ch in text:
        if is_cjk_char(ch):
            if cur:
                units.append(cur); cur = ''
            units.append(ch)
        else:
            if ch == ' ':
                units.append(cur + ch); cur = ''
            else:
                cur += ch
    if cur:
        units.append(cur)
    OPEN, CLOSE = '（「『【〈', '）」』】〉，。、；：！？—'
    merged = []
    for u in units:
        if merged and merged[-1] and merged[-1][-1] in OPEN:
            merged[-1] += u
        elif u and u[0] in CLOSE and merged:
            merged[-1] += u
        else:
            merged.append(u)
    lines, line = [], ''
    for u in merged:
        cand = line + u
        if line and mixed_width(cand.rstrip(), size, bold) > max_w:
            lines.append(line.rstrip())
            line = u.lstrip()
        else:
            line = cand
    if line.strip():
        lines.append(line.rstrip())
    return lines

def mixed_vbbox(text, size, bold=False):
    """整段文字相對 baseline 的視覺上下緣（逐段取各字體實際 bbox）"""
    top, bot = 1e9, -1e9
    for c, s in segments(text):
        f = cjk(size, bold) if c else lat(size, bold)
        asc = f.getmetrics()[0]
        bb = f.getbbox(s)
        if bb[3] > bb[1]:
            top = min(top, bb[1] - asc)
            bot = max(bot, bb[3] - asc)
    if top > bot:
        return 0, 0
    return top, bot

def draw_mixed_vcentered(d, xy, text, size, fill, bold=False, anchor='left'):
    """以字面實際 bbox 對 y_mid 垂直置中——badge 等「框內文字」一律用這個，
    別用 draw_mixed 手動加 offset（CJK baseline 偏低，肉眼會覺得字沉底）。"""
    x, y_mid = xy
    top, bot = mixed_vbbox(text, size, bold)
    base = y_mid - (top + bot) / 2
    return draw_mixed(d, (x, base - cjk(size, bold).getmetrics()[0]),
                      text, size, fill, bold, anchor)

def tint(hexcolor, alpha):
    hexcolor = hexcolor.lstrip('#')
    r, g, b = (int(hexcolor[i:i+2], 16) for i in (0, 2, 4))
    return (round(255*(1-alpha)+r*alpha), round(255*(1-alpha)+g*alpha), round(255*(1-alpha)+b*alpha))

def shade(hexcolor, f):
    hexcolor = hexcolor.lstrip('#')
    r, g, b = (int(hexcolor[i:i+2], 16) for i in (0, 2, 4))
    return (round(r*f), round(g*f), round(b*f))

def star_pts(cx, cy, r_out, r_in, n=5, rot=-90):
    pts = []
    for i in range(n*2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i*180/n)
        pts += [cx + r*math.cos(a), cy + r*math.sin(a)]
    return pts

# ── 品牌 lockup（右上角：手寫字＋小6圈底線＋🌱）─────────────
# 用戶 2026/07 以 Claude Design 定稿：assets/images/Social Media/brand_手寫風.png，
# 經 prep_brand_lockup.py 去背輸出 brand_lockup.png（本資料夾）。
# 之後所有圖卡右上角一律貼這個 lockup，勿用 Noto 印刷體；原稿更新後
# 重跑 prep_brand_lockup.py ＋ 重產圖卡即可。
_WORDMARK = None
def paste_wordmark(img, right=980, top=102, width=365):
    """右緣對齊 right、頂緣 top、寬 width（皆 1x 座標）"""
    global _WORDMARK
    if _WORDMARK is None:
        _WORDMARK = Image.open(_os.path.join(
            _os.path.dirname(_os.path.abspath(__file__)), 'brand_lockup.png')).convert('RGBA')
    w = width * S
    h = round(_WORDMARK.height * w / _WORDMARK.width)
    wm = _WORDMARK.resize((w, h), Image.LANCZOS)
    img.paste(wm, (right * S - w, top * S), wm)

# ── 色彩常數 ────────────────────────────────────────────────
BG      = '#F8F6F2'
CARD    = '#FFFFFF'
BORDER  = '#E8E4DE'
TITLE_C = '#1F2937'
SUB_C   = '#6B7280'
BODY_C  = '#374151'
STATBG  = '#EFECE5'
FOOT_C  = '#8A8F98'
OUTLINE = '#1F2937'          # 插畫唯一輪廓色（品牌筆跡）
GOLD, GOLD_D, GOLD_HI = '#F0C24B', '#D9A72E', '#FBE7AD'

# ════════════════════════════════════════════════════════════
# Seedling Flat 插畫元件庫
# 每個函式簽名：illu_xxx(d, R, S, cx, cy, theme)
# cx, cy 一律傳 ILLU_CX, ILLU_CY；所有元素須落在安全區內。
# ════════════════════════════════════════════════════════════

def _dots(d, R, cx, cy, spots):
    """韻律元素：奇數顆、大小遞減的圓點"""
    for (dx, dy, r, col) in spots:
        d.ellipse(R(cx+dx-r, cy+dy-r, cx+dx+r, cy+dy+r), fill=col)

def illu_podium(d, R, S, cx, cy, theme):
    """麥克風講台（記者會／演說／官方聲明）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-62, -34, 4, theme), (-44, -52, 3, GOLD),
                         (42, -52, 4, tint(theme, 0.5)), (64, -28, 3, GOLD),
                         (70, 8, 3, theme)))
    d.ellipse(R(cx-40, cy+50, cx+46, cy+62), fill=tint(theme, 0.18))
    # 講台：檯面＋兩層檯身＋面板
    d.rounded_rectangle(R(cx-52, cy+12, cx+52, cy+58), radius=9*S, fill=tint(theme, 0.25), outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-58, cy+2, cx+58, cy+16), radius=7*S, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-36, cy+28, cx+36, cy+38), radius=5*S, fill=tint(theme, 0.5))
    # 麥克風
    d.line(R(cx, cy-10, cx, cy+2), fill=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-12, cy-52, cx+12, cy-10), radius=12*S, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-7, cy-46, cx-2, cy-22), radius=3*S, fill=tint(theme, 0.45))
    # 聲波（焦點細節）
    for dx in (-1, 1):
        d.arc(R(cx+dx*30-13, cy-44, cx+dx*30+13, cy-18),
              start=-65 if dx > 0 else 115, end=65 if dx > 0 else 245, fill=theme, width=ow)

def illu_flags(d, R, S, cx, cy, theme):
    """德法雙旗（雙邊外交／峰會）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -6, 3, theme), (0, -56, 3, GOLD), (70, -6, 3, theme)))
    d.ellipse(R(cx-48, cy+48, cx+48, cy+60), fill=tint(theme, 0.18))
    for px, flag_x1, flag_x2, cols, vert in (
            (-14, -66, -14, ('#374151', '#C0392B', '#E8B70A'), False),
            (14, 14, 66, ('#2563EB', '#FFFFFF', '#C0392B'), True)):
        x1, x2, y1, y2 = cx+flag_x1, cx+flag_x2, cy-50, cy-14
        if vert:
            w3 = (x2-x1)/3
            for i, c in enumerate(cols):
                d.rectangle(R(x1+i*w3, y1, x1+(i+1)*w3, y2), fill=c)
        else:
            h3 = (y2-y1)/3
            for i, c in enumerate(cols):
                d.rectangle(R(x1, y1+i*h3, x2, y1+(i+1)*h3), fill=c)
        d.rectangle(R(x1, y1, x2, y2), outline=OUTLINE, width=ow)
        d.line(R(cx+px, y1, cx+px, cy+50), fill=OUTLINE, width=ow)
        d.ellipse(R(cx+px-5, cy-58, cx+px+5, cy-48), fill=GOLD, outline=OUTLINE, width=3*S)
        d.ellipse(R(cx+px-8, cy+46, cx+px+8, cy+56), fill=OUTLINE)
    # 焦點細節：兩旗之間的金星
    d.polygon(R(*star_pts(cx, cy+14, 10, 4)), fill=GOLD, outline=OUTLINE)

def illu_coins(d, R, S, cx, cy, theme):
    """金幣＋上升箭頭（預算／財政／物價）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-66, -42, 3, theme), (36, -50, 3, GOLD), (68, 12, 3, GOLD_D)))
    d.ellipse(R(cx-52, cy+46, cx+42, cy+60), fill=tint(theme, 0.18))
    # 硬幣堆（交錯色）
    for i, yy in enumerate((34, 12, -10)):
        d.rounded_rectangle(R(cx-62, cy+yy-11, cx-2, cy+yy+13), radius=12*S,
                            fill=GOLD if i % 2 else GOLD_D, outline=OUTLINE, width=ow)
    # 立起的 € 硬幣（焦點細節：內圈＋高光）
    ex, ey, er = cx-32, cy-32, 22
    d.ellipse(R(ex-er, ey-er, ex+er, ey+er), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(ex-er+7, ey-er+7, ex+er-7, ey+er-7), outline=GOLD_D, width=3*S)
    d.arc(R(ex-er+4, ey-er+4, ex+er-4, ey+er-4), start=195, end=250, fill=GOLD_HI, width=4*S)
    draw_mixed(d, R(ex, ey-16), '€', 26*S, OUTLINE, bold=True, anchor='center')
    # 上升箭頭
    d.line(R(cx+8, cy+34, cx+54, cy-20), fill=theme, width=ow+2*S)
    d.polygon(R(cx+38, cy-26, cx+62, cy-32, cx+54, cy-6), fill=theme)

def illu_idcard(d, R, S, cx, cy, theme):
    """居留卡＋晶片＋指紋（居留／簽證／入籍）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-64, -54, 3, GOLD), (0, -58, 3, tint(theme, 0.5)), (64, -54, 3, GOLD)))
    d.ellipse(R(cx-56, cy+48, cx+56, cy+60), fill=tint(theme, 0.18))
    # 卡片本體＋色帶
    d.rounded_rectangle(R(cx-70, cy-44, cx+70, cy+44), radius=12*S, fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-70, cy-44, cx+70, cy-22), radius=12*S, fill=theme)
    d.rectangle(R(cx-70, cy-34, cx+70, cy-22), fill=theme)
    d.rounded_rectangle(R(cx-70, cy-44, cx+70, cy+44), radius=12*S, outline=OUTLINE, width=ow)
    d.ellipse(R(cx+52, cy-37, cx+60, cy-29), fill='white')
    # 大頭照
    d.rounded_rectangle(R(cx-54, cy-10, cx-18, cy+30), radius=6*S, fill=tint(theme, 0.25), outline=OUTLINE, width=3*S)
    d.ellipse(R(cx-43, cy-2, cx-29, cy+12), fill=tint(theme, 0.7))
    d.arc(R(cx-47, cy+10, cx-25, cy+32), start=180, end=360, fill=tint(theme, 0.7), width=6*S)
    # 晶片（eAT 的靈魂）
    d.rounded_rectangle(R(cx-6, cy-12, cx+14, cy+2), radius=3*S, fill=GOLD, outline=OUTLINE, width=3*S)
    d.line(R(cx+4, cy-12, cx+4, cy+2), fill=OUTLINE, width=2*S)
    # 資料線
    for yy, x2 in ((14, 30), (26, 18)):
        d.line(R(cx-6, cy+yy, cx+x2, cy+yy), fill='#9CA3AF', width=4*S)
    # 焦點細節：指紋
    fx, fy = cx+46, cy+18
    for r in (17, 10, 4):
        d.arc(R(fx-r, fy-r, fx+r, fy+r), start=-60, end=200, fill=theme, width=4*S)

def illu_camera(d, R, S, cx, cy, theme):
    """監視器＋人臉辨識框（監控／內政／治安）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-66, 14, 3, GOLD), (56, -44, 3, tint(theme, 0.5)), (68, 0, 3, theme)))
    # 掃描光束（畫在最底層）
    d.polygon(R(cx+14, cy-10, cx+38, cy+34, cx-16, cy+34), fill=tint(theme, 0.12))
    # 壁掛座＋支架
    d.rounded_rectangle(R(cx-66, cy-56, cx-52, cy-42), radius=4*S, fill=theme, outline=OUTLINE, width=3*S)
    d.line(R(cx-58, cy-48, cx-30, cy-30), fill=OUTLINE, width=ow)
    # 機身＋高光＋鏡頭
    d.rounded_rectangle(R(cx-50, cy-36, cx+22, cy-2), radius=9*S, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-42, cy-30, cx-22, cy-23), radius=3*S, fill=tint(theme, 0.45))
    d.ellipse(R(cx+2, cy-30, cx+24, cy-8), fill='white', outline=OUTLINE, width=ow)
    d.ellipse(R(cx+9, cy-23, cx+17, cy-15), fill=OUTLINE)
    d.ellipse(R(cx+3.5, cy-25, cx+7.5, cy-21), fill=GOLD)
    # 焦點細節：人臉＋偵測框
    fx, fy, r = cx+8, cy+30, 17
    d.ellipse(R(fx-r, fy-r, fx+r, fy+r), fill=tint(theme, 0.2), outline=OUTLINE, width=3*S)
    d.ellipse(R(fx-8, fy-5, fx-3, fy), fill=OUTLINE)
    d.ellipse(R(fx+3, fy-5, fx+8, fy), fill=OUTLINE)
    d.arc(R(fx-7, fy+3, fx+7, fy+13), start=20, end=160, fill=OUTLINE, width=3*S)
    b, l = 28, 11
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, y0 = fx+sx*b, fy+sy*b
            d.line(R(x0, y0, x0-sx*l, y0), fill=theme, width=ow)
            d.line(R(x0, y0, x0, y0-sy*l), fill=theme, width=ow)

def illu_trophy(d, R, S, cx, cy, theme):
    """獎盃＋足球（賽事／冠軍）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-60, -46, 5, theme), (-30, -58, 4, GOLD),
                         (22, -56, 5, tint(theme, 0.5)), (60, -40, 4, GOLD_D),
                         (70, -2, 3, theme)))
    d.ellipse(R(cx-42, cy+46, cx+58, cy+60), fill=tint(theme, 0.18))
    # 把手（先畫，盃身壓住內端）
    d.arc(R(cx-58, cy-46, cx-24, cy-10), start=80, end=280, fill=OUTLINE, width=ow)
    d.arc(R(cx+24, cy-46, cx+58, cy-10), start=-100, end=100, fill=OUTLINE, width=ow)
    # 盃身：直壁＋碗形底
    d.rectangle(R(cx-34, cy-50, cx+34, cy-18), fill=GOLD)
    d.pieslice(R(cx-34, cy-42, cx+34, cy+6), start=0, end=180, fill=GOLD)
    d.arc(R(cx-34, cy-42, cx+34, cy+6), start=0, end=180, fill=OUTLINE, width=ow)
    d.line(R(cx-34, cy-50, cx-34, cy-18), fill=OUTLINE, width=ow)
    d.line(R(cx+34, cy-50, cx+34, cy-18), fill=OUTLINE, width=ow)
    # 刻面高光
    d.rounded_rectangle(R(cx-25, cy-42, cx-15, cy-4), radius=5*S, fill=GOLD_HI)
    # 盃口飾帶
    d.rounded_rectangle(R(cx-40, cy-58, cx+40, cy-44), radius=7*S, fill=GOLD_D, outline=OUTLINE, width=ow)
    # 焦點細節：主題色星形
    d.polygon(R(*star_pts(cx+2, cy-22, 12, 5)), fill=theme, outline=OUTLINE)
    # 盃腳＋雙層底座
    d.polygon(R(cx-8, cy+4, cx+8, cy+4, cx+13, cy+20, cx-13, cy+20), fill=GOLD_D, outline=OUTLINE)
    d.rounded_rectangle(R(cx-26, cy+20, cx+26, cy+33), radius=5*S, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-33, cy+31, cx+33, cy+44), radius=5*S, fill=shade(theme, 0.72), outline=OUTLINE, width=ow)
    # 足球（前景、分層表達深度）
    bx, by, r = cx+50, cy+24, 22
    d.ellipse(R(bx-r, by-r, bx+r, by+r), fill='white', outline=OUTLINE, width=ow)
    pent = []
    for i in range(5):
        a = math.radians(-90 + i*72)
        pent += [bx + 8*math.cos(a), by + 8*math.sin(a)]
        d.line(R(bx + 8*math.cos(a), by + 8*math.sin(a),
                 bx + 19*math.cos(a), by + 19*math.sin(a)), fill=OUTLINE, width=3*S)
    d.polygon(R(*pent), fill=OUTLINE)

def illu_bankcard(d, R, S, cx, cy, theme):
    """銀行卡＋感應波＋歐元金幣（刷卡／現金回饋／支付）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-64, -48, 3, GOLD), (52, -54, 3, tint(theme, 0.5)), (72, -12, 3, theme)))
    d.ellipse(R(cx-56, cy+42, cx+50, cy+56), fill=tint(theme, 0.18))
    # 卡片本體＋頂部高光條
    d.rounded_rectangle(R(cx-66, cy-40, cx+42, cy+30), radius=10*S, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-58, cy-32, cx-18, cy-25), radius=3*S, fill=tint(theme, 0.45))
    # 晶片
    d.rounded_rectangle(R(cx-56, cy-12, cx-36, cy+2), radius=3*S, fill=GOLD, outline=OUTLINE, width=3*S)
    d.line(R(cx-46, cy-12, cx-46, cy+2), fill=OUTLINE, width=2*S)
    # 感應波（卡右上）
    for r in (8, 15):
        d.arc(R(cx+16-r, cy-18-r, cx+16+r, cy-18+r), start=-40, end=40, fill='white', width=4*S)
    # 卡號線
    d.line(R(cx-56, cy+14, cx-8, cy+14), fill=tint(theme, 0.55), width=5*S)
    # 焦點細節：€ 金幣（回饋入帳）
    ex, ey, er = cx+42, cy+20, 24
    d.ellipse(R(ex-er, ey-er, ex+er, ey+er), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(ex-er+7, ey-er+7, ex+er-7, ey+er-7), outline=GOLD_D, width=3*S)
    d.arc(R(ex-er+4, ey-er+4, ex+er-4, ey+er-4), start=195, end=250, fill=GOLD_HI, width=4*S)
    draw_mixed(d, R(ex, ey-17), '€', 28*S, OUTLINE, bold=True, anchor='center')

def illu_checklist(d, R, S, cx, cy, theme):
    """資格清單板（條件檢查／申請資格）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-66, -40, 3, GOLD), (58, -50, 3, tint(theme, 0.5)), (72, 2, 3, theme)))
    d.ellipse(R(cx-54, cy+44, cx+50, cy+58), fill=tint(theme, 0.18))
    # 板身＋夾子
    d.rounded_rectangle(R(cx-54, cy-44, cx+40, cy+44), radius=8*S, fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-22, cy-52, cx+8, cy-38), radius=5*S, fill=theme, outline=OUTLINE, width=3*S)
    d.ellipse(R(cx-11, cy-49, cx-3, cy-41), fill='white', outline=OUTLINE, width=2*S)
    # 三列：兩勾一叉
    for dy, ok in ((-24, True), (0, True), (24, False)):
        bx1, by1 = cx-44, cy+dy-7
        d.rounded_rectangle(R(bx1, by1, bx1+14, by1+14), radius=3*S,
                            fill=theme if ok else 'white', outline=OUTLINE, width=3*S)
        if ok:
            d.line(R(bx1+3, by1+7, bx1+6, by1+11), fill='white', width=3*S)
            d.line(R(bx1+6, by1+11, bx1+11, by1+3), fill='white', width=3*S)
        else:
            d.line(R(bx1+4, by1+4, bx1+10, by1+10), fill=OUTLINE, width=3*S)
            d.line(R(bx1+10, by1+4, bx1+4, by1+10), fill=OUTLINE, width=3*S)
        d.line(R(bx1+22, by1+7, cx+28, by1+7), fill=tint(theme, 0.5), width=4*S)
    # 焦點細節：金色核可徽章
    bx, by, br = cx+42, cy+28, 20
    d.ellipse(R(bx-br, by-br, bx+br, by+br), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(bx-8, by+1, bx-2, by+8), fill=OUTLINE, width=4*S)
    d.line(R(bx-2, by+8, bx+9, by-6), fill=OUTLINE, width=4*S)

def illu_noalcohol(d, R, S, cx, cy, theme):
    """酒瓶＋禁止環（禁酒令／站內管制）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-66, -30, 4, GOLD), (58, -46, 3, tint(theme, 0.5)),
                         (68, 20, 3, theme)))
    d.ellipse(R(cx-40, cy+46, cx+40, cy+58), fill=tint(theme, 0.18))
    # 酒瓶：瓶身＋瓶頸＋瓶蓋＋金色酒標
    d.rounded_rectangle(R(cx-19, cy-4, cx+19, cy+40), radius=8*S, fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.rectangle(R(cx-7, cy-28, cx+7, cy-2), fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-9, cy-38, cx+9, cy-27), radius=3*S, fill=GOLD, outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-15, cy+8, cx+15, cy+26), radius=4*S, fill=GOLD, outline=OUTLINE, width=3*S)
    # 禁止環＋斜槓（焦點細節）
    r = 50
    d.ellipse(R(cx-r, cy-r+2, cx+r, cy+r+2), outline=theme, width=ow+3*S)
    d.line(R(cx-36, cy+38, cx+36, cy-34), fill=theme, width=ow+3*S)

def illu_carehand(d, R, S, cx, cy, theme):
    """雙手托愛心＋白十字（照護／護理保險）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-64, -42, 4, GOLD), (0, -56, 3, tint(theme, 0.5)),
                         (58, -46, 4, theme), (70, -6, 3, GOLD)))
    d.ellipse(R(cx-50, cy+48, cx+50, cy+60), fill=tint(theme, 0.18))
    # 托手（下方碗形雙手）
    d.pieslice(R(cx-52, cy+4, cx+52, cy+60), start=0, end=180, fill=tint(theme, 0.28), outline=OUTLINE, width=ow)
    for dx in (-26, 0, 26):
        d.line(R(cx+dx, cy+32, cx+dx, cy+48), fill=OUTLINE, width=3*S)
    # 愛心（金色，雙圓弧＋三角身）
    hy = cy - 6
    d.pieslice(R(cx-28, hy-24, cx, hy+4), start=180, end=360, fill=GOLD)
    d.pieslice(R(cx, hy-24, cx+28, hy+4), start=180, end=360, fill=GOLD)
    d.polygon(R(cx-27, hy-10, cx+27, hy-10, cx, hy+26), fill=GOLD)
    d.arc(R(cx-28, hy-24, cx, hy+4), start=180, end=360, fill=OUTLINE, width=ow)
    d.arc(R(cx, hy-24, cx+28, hy+4), start=180, end=360, fill=OUTLINE, width=ow)
    d.line(R(cx-27, hy-10, cx, hy+26), fill=OUTLINE, width=ow)
    d.line(R(cx+27, hy-10, cx, hy+26), fill=OUTLINE, width=ow)
    # 白十字（焦點細節）
    d.line(R(cx, hy-5, cx, hy+13), fill='white', width=5*S)
    d.line(R(cx-9, hy+4, cx+9, hy+4), fill='white', width=5*S)

def illu_contract(d, R, S, cx, cy, theme):
    """協約文件＋簽名＋金印（團體協約／官方方案）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-66, -44, 3, GOLD), (54, -52, 3, tint(theme, 0.5)),
                         (70, 2, 3, theme)))
    d.ellipse(R(cx-48, cy+46, cx+52, cy+58), fill=tint(theme, 0.18))
    # 紙張本體（右上折角）
    x1, y1, x2, y2 = cx-46, cy-46, cx+40, cy+46
    fold = 16
    d.polygon(R(x1, y1, x2-fold, y1, x2, y1+fold, x2, y2, x1, y2), fill='white', outline=OUTLINE, width=ow)
    d.line(R(x2-fold, y1, x2-fold, y1+fold), fill=OUTLINE, width=3*S)
    d.line(R(x2-fold, y1+fold, x2, y1+fold), fill=OUTLINE, width=3*S)
    # 標題色塊＋內文線
    d.rounded_rectangle(R(x1+13, y1+13, x1+50, y1+21), radius=3*S, fill=theme)
    for i, yy in enumerate((y1+34, y1+46)):
        d.line(R(x1+13, yy, x2-16, yy), fill='#9CA3AF', width=4*S)
    d.line(R(x1+13, y1+58, cx+6, y1+58), fill='#9CA3AF', width=4*S)
    # 簽名 swoosh（焦點細節）
    d.line(R(x1+13, y2-22, x1+28, y2-30), fill=theme, width=4*S)
    d.arc(R(x1+24, y2-36, x1+46, y2-16), start=110, end=360, fill=theme, width=4*S)
    # 金印（右下）
    sx, sy, sr = x2-4, y2-6, 15
    d.ellipse(R(sx-sr, sy-sr, sx+sr, sy+sr), fill=GOLD, outline=OUTLINE, width=ow)
    d.polygon(R(*star_pts(sx, sy, 8, 3.4)), fill=theme, outline=OUTLINE)

def illu_reichstag(d, R, S, cx, cy, theme):
    """國會大廈（國會／內閣人事／立法）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-66, -36, 3, GOLD), (58, -48, 3, tint(theme, 0.5)),
                         (72, -8, 3, theme)))
    d.ellipse(R(cx-58, cy+46, cx+58, cy+58), fill=tint(theme, 0.18))
    # 基座台階
    d.rounded_rectangle(R(cx-66, cy+36, cx+66, cy+48), radius=4*S,
                        fill=tint(theme, 0.25), outline=OUTLINE, width=3*S)
    # 柱廊：5 根柱（奇數韻律）
    for dx in (-48, -24, 0, 24, 48):
        d.rectangle(R(cx+dx-6, cy+2, cx+dx+6, cy+36), fill='white', outline=OUTLINE, width=3*S)
    # 簷部橫樑＋金星
    d.rounded_rectangle(R(cx-62, cy-14, cx+62, cy+4), radius=4*S, fill=theme, outline=OUTLINE, width=ow)
    d.polygon(R(*star_pts(cx, cy-5, 7, 3)), fill=GOLD, outline=OUTLINE)
    # 玻璃圓頂（焦點細節）＋肋線＋橫箍
    d.pieslice(R(cx-30, cy-44, cx+30, cy+16), start=180, end=360,
               fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    for dx, top in ((-15, -38), (0, -42), (15, -38)):
        d.line(R(cx+dx, cy-16, cx+dx, cy+top+2), fill=OUTLINE, width=3*S)
    d.arc(R(cx-30, cy-44, cx+30, cy+16), start=200, end=340, fill=OUTLINE, width=3*S)
    # 頂端金球
    d.line(R(cx, cy-52, cx, cy-44), fill=OUTLINE, width=3*S)
    d.ellipse(R(cx-5, cy-58, cx+5, cy-48), fill=GOLD, outline=OUTLINE, width=3*S)

def illu_candle(d, R, S, cx, cy, theme):
    """悼念蠟燭＋愛心（追悼／重大社會事件）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-64, -40, 3, GOLD), (52, -52, 3, tint(theme, 0.5)),
                         (70, -10, 3, theme)))
    d.ellipse(R(cx-52, cy+46, cx+54, cy+58), fill=tint(theme, 0.18))
    # 小蠟燭（後層）
    d.rounded_rectangle(R(cx-58, cy+10, cx-30, cy+44), radius=5*S, fill='white')
    d.rectangle(R(cx-58, cy+24, cx-30, cy+32), fill=tint(theme, 0.30))
    d.rounded_rectangle(R(cx-58, cy+10, cx-30, cy+44), radius=5*S, outline=OUTLINE, width=ow)
    d.line(R(cx-44, cy+2, cx-44, cy+10), fill=OUTLINE, width=3*S)
    d.ellipse(R(cx-49, cy-12, cx-39, cy+2), fill=GOLD, outline=OUTLINE, width=3*S)
    # 主蠟燭
    d.rounded_rectangle(R(cx-14, cy-14, cx+18, cy+44), radius=6*S, fill='white')
    d.rectangle(R(cx-14, cy+4, cx+18, cy+14), fill=tint(theme, 0.30))
    d.rounded_rectangle(R(cx-14, cy-14, cx+18, cy+44), radius=6*S, outline=OUTLINE, width=ow)
    d.line(R(cx+2, cy-22, cx+2, cy-14), fill=OUTLINE, width=3*S)
    # 火焰（焦點細節：金色外焰＋亮色內焰）＋光暈弧
    d.ellipse(R(cx-7, cy-46, cx+11, cy-20), fill=GOLD, outline=OUTLINE, width=3*S)
    d.ellipse(R(cx-2, cy-38, cx+6, cy-26), fill=GOLD_HI)
    d.arc(R(cx-17, cy-54, cx+21, cy-16), start=210, end=330, fill=GOLD_D, width=3*S)
    # 主題色愛心（右側前景）
    hx, hy = cx+48, cy+24
    d.pieslice(R(hx-16, hy-14, hx, hy+2), start=180, end=360, fill=theme)
    d.pieslice(R(hx, hy-14, hx+16, hy+2), start=180, end=360, fill=theme)
    d.polygon(R(hx-15, hy-6, hx+15, hy-6, hx, hy+14), fill=theme)
    d.arc(R(hx-16, hy-14, hx, hy+2), start=180, end=360, fill=OUTLINE, width=3*S)
    d.arc(R(hx, hy-14, hx+16, hy+2), start=180, end=360, fill=OUTLINE, width=3*S)
    d.line(R(hx-15, hy-6, hx, hy+14), fill=OUTLINE, width=3*S)
    d.line(R(hx+15, hy-6, hx, hy+14), fill=OUTLINE, width=3*S)

def illu_briefcase(d, R, S, cx, cy, theme):
    """公事包＋放大鏡（就業／勞動市場／求職）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-64, -44, 3, GOLD), (54, -52, 3, tint(theme, 0.5)),
                         (72, -14, 3, theme)))
    d.ellipse(R(cx-54, cy+42, cx+52, cy+56), fill=tint(theme, 0.18))
    # 提把（先畫，包身壓住下端）
    d.rounded_rectangle(R(cx-28, cy-38, cx+12, cy-10), radius=10*S, outline=OUTLINE, width=ow)
    # 包身＋頂部高光條
    d.rounded_rectangle(R(cx-62, cy-18, cx+46, cy+40), radius=10*S, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-54, cy-11, cx-20, cy-4), radius=3*S, fill=tint(theme, 0.45))
    # 中線與金釦
    d.line(R(cx-62, cy+10, cx+46, cy+10), fill=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-16, cy+2, cx, cy+18), radius=3*S, fill=GOLD, outline=OUTLINE, width=3*S)
    # 焦點細節：放大鏡（求職搜尋）
    gx, gy, gr = cx+52, cy+12, 20
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill='white', outline=OUTLINE, width=ow)
    d.ellipse(R(gx-gr+6, gy-gr+6, gx+gr-6, gy+gr-6), fill=tint(theme, 0.15))
    d.arc(R(gx-gr+4, gy-gr+4, gx+gr-4, gy+gr-4), start=195, end=250, fill='white', width=4*S)
    d.line(R(gx+13, gy+13, gx+26, gy+26), fill=OUTLINE, width=ow+2*S)

def illu_drone(d, R, S, cx, cy, theme):
    """四旋翼無人機＋掛載包裹（無人機事件／空域安全）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -46, 3, GOLD), (60, -50, 3, tint(theme, 0.5)),
                         (72, 6, 3, theme)))
    d.ellipse(R(cx-46, cy+46, cx+46, cy+58), fill=tint(theme, 0.18))
    # 機臂（先畫，機身壓住中央接點）
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        d.line(R(cx, cy-6, cx+sx*46, cy-6+sy*20), fill=OUTLINE, width=ow+2*S)
    # 四具旋翼：淺色槳盤＋深色軸心
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        rx, ry = cx+sx*46, cy-6+sy*20
        d.ellipse(R(rx-17, ry-6, rx+17, ry+6), fill=tint(theme, 0.30), outline=OUTLINE, width=3*S)
        d.ellipse(R(rx-4, ry-4, rx+4, ry+4), fill=OUTLINE)
    # 機身＋頂部高光條
    d.rounded_rectangle(R(cx-24, cy-18, cx+24, cy+8), radius=8*S, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-17, cy-12, cx+1, cy-6), radius=3*S, fill=tint(theme, 0.45))
    # 鏡頭
    d.ellipse(R(cx+4, cy-8, cx+18, cy+2), fill='white', outline=OUTLINE, width=3*S)
    # 焦點細節：掛載的金色包裹（可疑裝置）
    d.line(R(cx-10, cy+8, cx-10, cy+16), fill=OUTLINE, width=3*S)
    d.line(R(cx+10, cy+8, cx+10, cy+16), fill=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-18, cy+16, cx+18, cy+40), radius=5*S, fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(cx, cy+16, cx, cy+40), fill=GOLD_D, width=3*S)
    d.line(R(cx-18, cy+27, cx+18, cy+27), fill=GOLD_D, width=3*S)

def illu_lowwater(d, R, S, cx, cy, theme):
    """水位標尺＋擱淺貨船（河川低水位／內河航運）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -44, 3, GOLD), (44, -50, 3, tint(theme, 0.5)),
                         (72, -18, 3, theme)))
    # 乾涸河床（底層淺色）
    d.rounded_rectangle(R(cx-72, cy+16, cx+72, cy+48), radius=8*S, fill=tint(theme, 0.14))
    # 低水位水體（僅剩薄薄一層）
    d.rounded_rectangle(R(cx-72, cy+32, cx+72, cy+48), radius=8*S,
                        fill=tint(theme, 0.42), outline=OUTLINE, width=3*S)
    # 貨船：船身＋駕駛艙＋金色貨櫃
    d.polygon(R(cx-58, cy+2, cx+30, cy+2, cx+18, cy+32, cx-46, cy+32), fill=theme)
    d.line(R(cx-58, cy+2, cx+30, cy+2), fill=OUTLINE, width=ow)
    d.line(R(cx+30, cy+2, cx+18, cy+32), fill=OUTLINE, width=ow)
    d.line(R(cx+18, cy+32, cx-46, cy+32), fill=OUTLINE, width=ow)
    d.line(R(cx-46, cy+32, cx-58, cy+2), fill=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-56, cy-18, cx-32, cy+2), radius=4*S, fill='white', outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-20, cy-14, cx+12, cy+2), radius=4*S, fill=GOLD, outline=OUTLINE, width=3*S)
    # 焦點細節：水位標尺（刻度＋指向低水位的金色三角）
    px1, px2 = cx+44, cy
    d.rounded_rectangle(R(px1, cy-46, px1+16, cy+44), radius=4*S, fill='white', outline=OUTLINE, width=ow)
    for dy in (-34, -22, -10, 2, 14, 26):
        d.line(R(px1+3, cy+dy, px1+10, cy+dy), fill=OUTLINE, width=2*S)
    d.polygon(R(px1+30, cy+22, px1+30, cy+38, px1+18, cy+30), fill=GOLD, outline=OUTLINE, width=3*S)

def illu_ballotbox(d, R, S, cx, cy, theme):
    """投票箱＋選票（選舉／民調）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-68, -34, 3, GOLD), (58, -46, 3, tint(theme, 0.5)),
                         (72, 4, 3, theme)))
    d.ellipse(R(cx-54, cy+46, cx+54, cy+58), fill=tint(theme, 0.18))
    # 選票（後層，正要投入）
    d.rounded_rectangle(R(cx-20, cy-52, cx+22, cy-2), radius=5*S, fill='white', outline=OUTLINE, width=ow)
    d.line(R(cx-11, cy-42, cx+13, cy-42), fill=tint(theme, 0.5), width=4*S)
    d.line(R(cx-11, cy-22, cx+13, cy-22), fill=tint(theme, 0.5), width=4*S)
    # 焦點細節：選票上的金色勾選格
    d.rounded_rectangle(R(cx-14, cy-36, cx-2, cy-24), radius=3*S, fill=GOLD, outline=OUTLINE, width=3*S)
    d.line(R(cx-11, cy-30, cx-8, cy-26), fill=OUTLINE, width=3*S)
    d.line(R(cx-8, cy-26, cx-4, cy-34), fill=OUTLINE, width=3*S)
    # 箱體＋頂蓋＋投票口
    d.rounded_rectangle(R(cx-52, cy-4, cx+52, cy+44), radius=8*S, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-58, cy-16, cx+58, cy+4), radius=6*S, fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-22, cy-10, cx+22, cy-2), radius=3*S, fill=OUTLINE)
    d.rounded_rectangle(R(cx-44, cy+12, cx-14, cy+19), radius=3*S, fill=tint(theme, 0.45))

def illu_fakevideo(d, R, S, cx, cy, theme):
    """播放畫面＋警告標誌（假訊息／深偽影片）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -44, 3, GOLD), (52, -50, 3, tint(theme, 0.5)),
                         (74, -14, 3, theme)))
    d.ellipse(R(cx-52, cy+48, cx+40, cy+58), fill=tint(theme, 0.18))
    # 螢幕支架
    d.polygon(R(cx-16, cy+18, cx+2, cy+18, cx+8, cy+42, cx-22, cy+42), fill=tint(theme, 0.30),
              outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-34, cy+40, cx+20, cy+48), radius=4*S, fill=theme, outline=OUTLINE, width=3*S)
    # 螢幕外框＋畫面
    d.rounded_rectangle(R(cx-66, cy-42, cx+52, cy+22), radius=9*S, fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-57, cy-33, cx+43, cy+13), radius=4*S, fill=tint(theme, 0.22))
    d.arc(R(cx-62, cy-38, cx-30, cy-6), start=180, end=270, fill='white', width=4*S)
    # 播放鍵
    d.polygon(R(cx-16, cy-22, cx+4, cy-10, cx-16, cy+2), fill=theme, outline=OUTLINE, width=3*S)
    # 焦點細節：金色警告三角＋驚嘆號（右下前景）
    tx, ty = cx+42, cy+16
    d.polygon(R(tx, ty-26, tx+26, ty+18, tx-26, ty+18), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(tx, ty-12, tx, ty+4), fill=OUTLINE, width=4*S)
    d.ellipse(R(tx-3, ty+9, tx+3, ty+15), fill=OUTLINE)

def illu_factory(d, R, S, cx, cy, theme):
    """工廠＋上升折線（工業生產／訂單回升）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -40, 3, GOLD), (30, -52, 3, tint(theme, 0.5)),
                         (70, -44, 3, theme)))
    d.ellipse(R(cx-58, cy+44, cx+50, cy+56), fill=tint(theme, 0.18))
    # 煙囪（後層）
    d.rounded_rectangle(R(cx-56, cy-30, cx-38, cy+6), radius=3*S, fill=tint(theme, 0.30),
                        outline=OUTLINE, width=ow)
    # 廠房本體＋鋸齒屋頂
    d.rounded_rectangle(R(cx-64, cy+2, cx+16, cy+42), radius=6*S, fill=theme, outline=OUTLINE, width=ow)
    for i in range(3):
        x0 = cx-58 + i*24
        d.polygon(R(x0, cy+2, x0+11, cy-12, x0+22, cy+2), fill=tint(theme, 0.30),
                  outline=OUTLINE, width=3*S)
    # 廠房窗與門
    for i in range(3):
        wx = cx-54 + i*24
        d.rounded_rectangle(R(wx, cy+12, wx+14, cy+24), radius=2*S, fill='white', outline=OUTLINE, width=2*S)
    d.rounded_rectangle(R(cx-12, cy+28, cx+8, cy+42), radius=2*S, fill=tint(theme, 0.45))
    # 焦點細節：金色上升折線＋箭頭（訂單回升）
    d.line(R(cx+8, cy+4, cx+34, cy-20), fill=GOLD, width=ow+2*S)
    d.line(R(cx+34, cy-20, cx+52, cy-6), fill=GOLD, width=ow+2*S)
    d.line(R(cx+52, cy-6, cx+70, cy-40), fill=GOLD, width=ow+2*S)
    d.polygon(R(cx+70, cy-46, cx+78, cy-24, cx+58, cy-30), fill=GOLD, outline=OUTLINE, width=3*S)

def illu_heatwave(d, R, S, cx, cy, theme):
    """烈日＋溫度計（熱浪／高溫對經濟與健康的衝擊）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -42, 3, GOLD), (4, -50, 3, tint(theme, 0.5)),
                         (72, 26, 3, theme)))
    d.ellipse(R(cx-52, cy+46, cx+52, cy+58), fill=tint(theme, 0.18))
    # 烈日：光芒（先畫）＋日盤
    sx, sy = cx+42, cy-24
    for k in range(8):
        a = math.radians(k*45)
        d.line(R(sx+22*math.cos(a), sy+22*math.sin(a),
                 sx+30*math.cos(a), sy+30*math.sin(a)), fill=GOLD_D, width=4*S)
    d.ellipse(R(sx-20, sy-20, sx+20, sy+20), fill=GOLD, outline=OUTLINE, width=ow)
    d.arc(R(sx-14, sy-14, sx+14, sy+14), start=195, end=250, fill=GOLD_HI, width=4*S)
    # 熱氣波紋（日與溫度計之間）
    for dy in (12, 26):
        d.arc(R(cx+8, cy+dy-8, cx+30, cy+dy+8), start=180, end=360, fill=tint(theme, 0.45), width=3*S)
        d.arc(R(cx+30, cy+dy-8, cx+52, cy+dy+8), start=0, end=180, fill=tint(theme, 0.45), width=3*S)
    # 溫度計：管身＋水銀柱＋球部（焦點細節）
    tx = cx-40
    d.rounded_rectangle(R(tx-11, cy-46, tx+11, cy+18), radius=11*S, fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(tx-4, cy-34, tx+4, cy+18), radius=4*S, fill=theme)
    for dy in (-30, -18, -6):
        d.line(R(tx+4, cy+dy, tx+9, cy+dy), fill=OUTLINE, width=2*S)
    d.ellipse(R(tx-18, cy+14, tx+18, cy+50), fill=theme, outline=OUTLINE, width=ow)
    d.arc(R(tx-12, cy+20, tx+2, cy+34), start=140, end=220, fill='white', width=3*S)

def illu_ailabel(d, R, S, cx, cy, theme):
    """影像框＋AI 標籤徽章（AI 生成內容標示義務）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -40, 3, GOLD), (44, -50, 3, tint(theme, 0.5)),
                         (74, -12, 3, theme)))
    d.ellipse(R(cx-54, cy+46, cx+46, cy+58), fill=tint(theme, 0.18))
    # 影像框＋畫面內容（山景＋小太陽，代表 AI 生成圖像）
    d.rounded_rectangle(R(cx-64, cy-44, cx+36, cy+28), radius=9*S, fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-55, cy-35, cx+27, cy+19), radius=4*S, fill=tint(theme, 0.22))
    d.ellipse(R(cx-45, cy-27, cx-31, cy-13), fill=GOLD, outline=OUTLINE, width=3*S)
    d.polygon(R(cx-52, cy+19, cx-24, cy-10, cx+4, cy+19), fill=theme, outline=OUTLINE, width=3*S)
    d.polygon(R(cx-10, cy+19, cx+10, cy-2, cx+27, cy+19), fill=tint(theme, 0.55), outline=OUTLINE, width=3*S)
    # 焦點細節：金色 AI 標籤徽章（右下前景）
    d.rounded_rectangle(R(cx+8, cy+14, cx+70, cy+48), radius=9*S, fill=GOLD, outline=OUTLINE, width=ow)
    draw_mixed_vcentered(d, R(cx+39, cy+31), 'AI', 26*S, OUTLINE, bold=True, anchor='center')

def illu_piggybank(d, R, S, cx, cy, theme):
    """小豬撲滿＋投入的金幣（兒童儲蓄／長期資本累積）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-68, -40, 3, GOLD), (54, -50, 3, tint(theme, 0.5)),
                         (72, 4, 3, theme)))
    d.ellipse(R(cx-46, cy+46, cx+46, cy+58), fill=tint(theme, 0.18))
    # 金幣（先畫，落在投幣口上方）
    d.ellipse(R(cx-16, cy-40, cx+10, cy-14), fill=GOLD, outline=OUTLINE, width=ow)
    draw_mixed_vcentered(d, R(cx-3, cy-27), '€', 20*S, OUTLINE, bold=True, anchor='center')
    # 豬腳（先畫，藏在豬身之後）
    for lx in (-34, 8):
        d.rounded_rectangle(R(cx+lx, cy+30, cx+lx+16, cy+50), radius=4*S,
                            fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 耳朵
    d.polygon(R(cx-18, cy-6, cx-2, cy-6, cx-10, cy-26), fill=theme, outline=OUTLINE, width=3*S)
    # 豬身＋鼻子
    d.ellipse(R(cx-46, cy-8, cx+38, cy+44), fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.ellipse(R(cx+28, cy+6, cx+52, cy+28), fill=theme, outline=OUTLINE, width=ow)
    for nx in (36, 44):
        d.ellipse(R(cx+nx, cy+14, cx+nx+4, cy+20), fill=OUTLINE)
    d.ellipse(R(cx+12, cy+2, cx+20, cy+10), fill=OUTLINE)
    # 投幣口（焦點細節）
    d.rounded_rectangle(R(cx-20, cy-4, cx+6, cy+2), radius=3*S, fill=OUTLINE)

def illu_shieldeye(d, R, S, cx, cy, theme):
    """盾牌＋監看之眼（情報機關／國安權限）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-66, -44, 3, GOLD), (52, -50, 3, tint(theme, 0.5)),
                         (70, 6, 3, theme)))
    d.ellipse(R(cx-38, cy+48, cx+38, cy+58), fill=tint(theme, 0.18))
    # 盾牌本體
    d.polygon(R(cx-40, cy-42, cx, cy-52, cx+40, cy-42, cx+40, cy+6, cx, cy+50, cx-40, cy+6),
              fill=tint(theme, 0.28), outline=OUTLINE, width=ow)
    # 金色橫飾帶
    d.rounded_rectangle(R(cx-26, cy-36, cx+26, cy-28), radius=4*S, fill=GOLD, outline=OUTLINE, width=2*S)
    # 監看之眼（焦點細節）
    d.ellipse(R(cx-26, cy-16, cx+26, cy+16), fill='white', outline=OUTLINE, width=ow)
    d.ellipse(R(cx-11, cy-11, cx+11, cy+11), fill=theme, outline=OUTLINE, width=3*S)
    d.ellipse(R(cx-4, cy-4, cx+4, cy+4), fill=OUTLINE)
    d.ellipse(R(cx-8, cy-9, cx-3, cy-4), fill='white')

def illu_agelimit(d, R, S, cx, cy, theme):
    """啤酒杯＋年齡下限徽章（青少年保護／飲酒年齡）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-68, -38, 3, GOLD), (46, -50, 3, tint(theme, 0.5)),
                         (72, -8, 3, theme)))
    d.ellipse(R(cx-44, cy+46, cx+34, cy+58), fill=tint(theme, 0.18))
    # 提把
    d.rounded_rectangle(R(cx+2, cy-12, cx+26, cy+22), radius=12*S, outline=OUTLINE, width=ow)
    # 杯身＋酒液
    d.rounded_rectangle(R(cx-36, cy-28, cx+6, cy+42), radius=7*S, fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-29, cy-6, cx-1, cy+35), radius=4*S, fill=GOLD)
    # 泡沫
    d.rounded_rectangle(R(cx-34, cy-42, cx+4, cy-18), radius=11*S, fill='white', outline=OUTLINE, width=ow)
    # 年齡徽章（焦點細節）
    d.rounded_rectangle(R(cx+14, cy+14, cx+72, cy+48), radius=9*S, fill=theme, outline=OUTLINE, width=ow)
    draw_mixed_vcentered(d, R(cx+43, cy+31), '16', 26*S, 'white', bold=True, anchor='center')

def illu_heathealth(d, R, S, cx, cy, theme):
    """生命徵象監測＋烈日（高溫致死／健康衝擊）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -40, 3, GOLD), (-16, -50, 3, tint(theme, 0.5)),
                         (72, 22, 3, theme)))
    d.ellipse(R(cx-48, cy+48, cx+40, cy+58), fill=tint(theme, 0.18))
    # 烈日（先畫，從螢幕右上探出）
    sx, sy = cx+44, cy-36
    for k in range(8):
        a = math.radians(k*45)
        d.line(R(sx+15*math.cos(a), sy+15*math.sin(a),
                 sx+21*math.cos(a), sy+21*math.sin(a)), fill=GOLD_D, width=4*S)
    d.ellipse(R(sx-14, sy-14, sx+14, sy+14), fill=GOLD, outline=OUTLINE, width=ow)
    # 監測器：支架＋機身＋螢幕
    d.rounded_rectangle(R(cx-13, cy+26, cx+1, cy+42), radius=3*S, fill=tint(theme, 0.30), outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-30, cy+38, cx+18, cy+50), radius=5*S, fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-56, cy-32, cx+38, cy+30), radius=9*S, fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-47, cy-23, cx+29, cy+21), radius=4*S, fill=tint(theme, 0.22))
    # 心電圖折線（焦點細節）
    base = cy + 2
    pts = [(-42, 0), (-30, 0), (-23, -17), (-15, 15), (-7, 0), (24, 0)]
    d.line(R(*[v for (dx, dy) in pts for v in (cx+dx, base+dy)]), fill=theme, width=4*S, joint='curve')

def illu_harvest(d, R, S, cx, cy, theme):
    """麥穗＋乾裂土地（乾旱／收成減產）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -34, 3, GOLD), (6, -50, 3, tint(theme, 0.5)),
                         (70, -14, 3, theme)))
    d.ellipse(R(cx-52, cy+48, cx+52, cy+58), fill=tint(theme, 0.18))
    # 麥穗三株（中間較高）
    for dx, top in ((-34, cy-12), (0, cy-34), (34, cy-12)):
        d.line(R(cx+dx, cy+26, cx+dx, top+8), fill=theme, width=4*S)
        for k in range(4):
            gy = top + k*11
            d.ellipse(R(cx+dx-13, gy, cx+dx-2, gy+10), fill=GOLD, outline=OUTLINE, width=2*S)
            d.ellipse(R(cx+dx+2, gy, cx+dx+13, gy+10), fill=GOLD, outline=OUTLINE, width=2*S)
        d.ellipse(R(cx+dx-5, top-10, cx+dx+5, top+2), fill=GOLD, outline=OUTLINE, width=2*S)
    # 乾裂土地（焦點細節）
    d.rounded_rectangle(R(cx-58, cy+26, cx+58, cy+48), radius=6*S,
                        fill=tint(theme, 0.28), outline=OUTLINE, width=ow)
    for gx, gy in ((-30, 30), (4, 34), (36, 30)):
        d.line(R(cx+gx, cy+gy, cx+gx-5, cy+gy+13), fill=OUTLINE, width=3*S)

def illu_fuelpump(d, R, S, cx, cy, theme):
    """加油機＋加油槍＋上升箭頭（油價／燃油成本）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -46, 3, GOLD), (-40, -56, 3, tint(theme, 0.5)),
                         (72, 30, 3, theme)))
    d.ellipse(R(cx-64, cy+50, cx+8, cy+60), fill=tint(theme, 0.18))
    # 加油機本體：機箱＋頂蓋
    d.rounded_rectangle(R(cx-60, cy-46, cx+2, cy+50), radius=10*S, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-60, cy-46, cx+2, cy-28), radius=10*S, fill=shade(theme, 0.72))
    d.rectangle(R(cx-60, cy-36, cx+2, cy-28), fill=shade(theme, 0.72))
    d.rounded_rectangle(R(cx-60, cy-46, cx+2, cy+50), radius=10*S, outline=OUTLINE, width=ow)
    # 價格螢幕（焦點細節：跳動中的數字）
    d.rounded_rectangle(R(cx-51, cy-20, cx-7, cy+12), radius=5*S, fill='white', outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-45, cy-13, cx-13, cy-6), radius=3*S, fill=GOLD)
    d.rounded_rectangle(R(cx-45, cy-1, cx-25, cy+6), radius=3*S, fill=tint(theme, 0.45))
    # 操作面板
    d.rounded_rectangle(R(cx-51, cy+24, cx-19, cy+31), radius=3*S, fill=tint(theme, 0.45))
    # 軟管＋加油槍（金色，第二焦點）
    d.arc(R(cx-16, cy+6, cx+24, cy+46), start=270, end=360, fill=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx+16, cy+26, cx+58, cy+42), radius=6*S, fill=GOLD, outline=OUTLINE, width=ow)
    d.polygon(R(cx+52, cy+28, cx+70, cy+18, cx+74, cy+25, cx+56, cy+35), fill=GOLD_D, outline=OUTLINE)
    d.rounded_rectangle(R(cx+22, cy+40, cx+34, cy+48), radius=3*S, fill=GOLD_D, outline=OUTLINE, width=3*S)
    # 上升箭頭（漲價）
    d.line(R(cx+18, cy-4, cx+58, cy-44), fill=theme, width=ow+2*S)
    d.polygon(R(cx+40, cy-48, cx+64, cy-52, cx+58, cy-28), fill=theme)

def illu_crane(d, R, S, cx, cy, theme):
    """塔式起重機＋新屋（住宅興建／建照核發）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -28, 3, GOLD), (14, -56, 3, tint(theme, 0.5)),
                         (74, -22, 3, theme)))
    d.ellipse(R(cx-56, cy+48, cx+56, cy+58), fill=tint(theme, 0.18))
    # 塔式起重機（後層）：塔柱＋桁架斜撐
    d.rounded_rectangle(R(cx-58, cy-44, cx-40, cy+46), radius=3*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    for k in range(3):
        yy = cy - 32 + k*26
        d.line(R(cx-58, yy, cx-40, yy+14), fill=OUTLINE, width=2*S)
    # 水平吊臂＋吊索
    d.rounded_rectangle(R(cx-64, cy-58, cx+32, cy-44), radius=4*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.line(R(cx+16, cy-44, cx+16, cy-38), fill=OUTLINE, width=3*S)
    # 焦點細節：吊掛中的金色構件（懸在屋脊上方，留出空隙）
    d.rounded_rectangle(R(cx+4, cy-38, cx+28, cy-22), radius=3*S, fill=GOLD,
                        outline=OUTLINE, width=3*S)
    # 新屋：屋頂＋屋身＋門窗
    d.polygon(R(cx-26, cy+6, cx+18, cy-14, cx+62, cy+6), fill=tint(theme, 0.45),
              outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-20, cy+6, cx+56, cy+48), radius=6*S, fill=theme,
                        outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-10, cy+16, cx+8, cy+34), radius=3*S, fill='white',
                        outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx+24, cy+22, cx+46, cy+48), radius=3*S, fill='white',
                        outline=OUTLINE, width=3*S)

def illu_mergebenefits(d, R, S, cx, cy, theme):
    """三張表單匯流成一張（社會給付整併）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-74, -50, 3, GOLD), (-2, -56, 3, tint(theme, 0.5)),
                         (74, -38, 3, theme)))
    d.ellipse(R(cx-56, cy+48, cx+56, cy+58), fill=tint(theme, 0.18))
    # 左側三張分立的小表單（現制三項給付）
    for k in range(3):
        y1 = cy - 44 + k*32
        d.rounded_rectangle(R(cx-72, y1, cx-32, y1+24), radius=4*S, fill='white',
                            outline=OUTLINE, width=3*S)
        d.line(R(cx-65, y1+9, cx-45, y1+9), fill=tint(theme, 0.55), width=3*S)
        d.line(R(cx-65, y1+17, cx-52, y1+17), fill=tint(theme, 0.55), width=3*S)
    # 焦點細節：金色匯流箭頭
    d.line(R(cx-26, cy+4, cx-8, cy+4), fill=GOLD, width=ow+2*S)
    d.polygon(R(cx+8, cy+4, cx-8, cy-5, cx-8, cy+13), fill=GOLD, outline=OUTLINE, width=2*S)
    # 右側整併後的單一給付卡
    d.rounded_rectangle(R(cx+16, cy-38, cx+70, cy+40), radius=7*S, fill=theme,
                        outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx+26, cy-28, cx+54, cy-20), radius=3*S, fill=tint(theme, 0.45))
    for yy in (cy-8, cy+2):
        d.line(R(cx+26, yy, cx+60, yy), fill=tint(theme, 0.45), width=3*S)
    d.ellipse(R(cx+32, cy+12, cx+60, cy+40), fill=GOLD, outline=OUTLINE, width=ow)
    draw_mixed_vcentered(d, R(cx+46, cy+26), '€', 22*S, OUTLINE, bold=True, anchor='center')

def illu_heatlaw(d, R, S, cx, cy, theme):
    """法典＋烈日（高溫防護入憲／氣候調適立法）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -32, 3, GOLD), (-26, -54, 3, tint(theme, 0.5)),
                         (74, 26, 3, theme)))
    d.ellipse(R(cx-54, cy+48, cx+54, cy+58), fill=tint(theme, 0.18))
    # 烈日（後層，自法典右上探出）
    sx, sy = cx+44, cy-30
    for k in range(8):
        a = math.radians(k*45)
        d.line(R(sx+16*math.cos(a), sy+16*math.sin(a),
                 sx+23*math.cos(a), sy+23*math.sin(a)), fill=GOLD_D, width=4*S)
    d.ellipse(R(sx-15, sy-15, sx+15, sy+15), fill=GOLD, outline=OUTLINE, width=ow)
    d.arc(R(sx-10, sy-10, sx+10, sy+10), start=195, end=250, fill=GOLD_HI, width=3*S)
    # 法典：書口（後層）＋封面（前層）
    d.rounded_rectangle(R(cx-50, cy-6, cx+44, cy+46), radius=6*S, fill='white',
                        outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-58, cy-14, cx+36, cy+40), radius=6*S, fill=theme,
                        outline=OUTLINE, width=ow)
    d.line(R(cx-46, cy-14, cx-46, cy+40), fill=OUTLINE, width=3*S)
    # 焦點細節：封面上的金色 § 徽章
    d.rounded_rectangle(R(cx-28, cy, cx+6, cy+32), radius=6*S, fill=GOLD,
                        outline=OUTLINE, width=3*S)
    draw_mixed_vcentered(d, R(cx-11, cy+16), '§', 26*S, OUTLINE, bold=True, anchor='center')

def illu_gavel(d, R, S, cx, cy, theme):
    """法槌＋音板＋可疑包裹（司法判決／破壞行動偵辦）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -40, 3, GOLD), (6, -56, 3, tint(theme, 0.5)),
                         (74, -30, 3, theme)))
    d.ellipse(R(cx-58, cy+48, cx+58, cy+58), fill=tint(theme, 0.18))
    # 槌柄（後層，斜向右上）
    d.polygon(R(cx-17, cy-3, cx+39, cy-39, cx+33, cy-49, cx-23, cy-13),
              fill=tint(theme, 0.45), outline=OUTLINE, width=ow)
    # 槌頭
    d.rounded_rectangle(R(cx-64, cy-32, cx-16, cy+4), radius=8*S, fill=theme,
                        outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-57, cy-25, cx-45, cy-17), radius=3*S, fill=tint(theme, 0.45))
    d.line(R(cx-40, cy-32, cx-40, cy+4), fill=OUTLINE, width=3*S)
    # 音板
    d.rounded_rectangle(R(cx-64, cy+18, cx-8, cy+34), radius=5*S, fill=GOLD,
                        outline=OUTLINE, width=ow)
    # 焦點細節：可疑包裹（膠帶＋金色定位訊號點）
    d.rounded_rectangle(R(cx+16, cy+8, cx+66, cy+50), radius=6*S, fill='white',
                        outline=OUTLINE, width=ow)
    d.line(R(cx+38, cy+8, cx+38, cy+50), fill=tint(theme, 0.55), width=4*S)
    d.line(R(cx+16, cy+24, cx+66, cy+24), fill=tint(theme, 0.55), width=4*S)
    d.ellipse(R(cx+48, cy+30, cx+62, cy+44), fill=GOLD, outline=OUTLINE, width=3*S)

def illu_tornado(d, R, S, cx, cy, theme):
    """雲底垂下的彎曲漏斗＋捲飛的碎片（龍捲風／強風暴）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, 6, 3, GOLD), (-56, 32, 3, tint(theme, 0.5)),
                         (72, -44, 3, theme)))
    d.ellipse(R(cx-42, cy+48, cx+54, cy+58), fill=tint(theme, 0.18))
    # 雲層：寬扁且統一淡色，才不會與漏斗讀成同一塊
    cloud = tint(theme, 0.42)
    for box in ((cx-58, cy-48, cx-20, cy-26), (cx-30, cy-56, cx+16, cy-24),
                (cx+8, cy-46, cx+50, cy-26)):
        d.ellipse(R(*box), fill=cloud, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-56, cy-36, cx+48, cy-27), radius=5*S, fill=cloud)
    d.line(R(cx-52, cy-26, cx+44, cy-26), fill=OUTLINE, width=ow)

    # 漏斗：沿曲線收窄（直錐會讀成甜筒，必須帶彎）
    def axis(t):
        return 18*t*t, 28 - 23*t, -24 + 74*t   # 中心偏移、半寬、y
    left, right = [], []
    for k in range(7):
        ox, hw, yy = axis(k/6)
        left.append((ox-hw, yy))
        right.append((ox+hw, yy))
    funnel = left + right[::-1]
    d.polygon(R(*[v for (dx, dy) in funnel for v in (cx+dx, cy+dy)]),
              fill=theme, outline=OUTLINE, width=ow)
    # 旋轉紋（同色系亮線，跟著漏斗一起偏）
    swirl = tint(theme, 0.55)
    for t, h in ((0.25, 7), (0.5, 6), (0.75, 5)):
        ox, hw, yy = axis(t)
        d.arc(R(cx+ox-hw+4, cy+yy-h, cx+ox+hw-4, cy+yy+h),
              start=200, end=340, fill=swirl, width=3*S)
    # 焦點細節：被捲飛的屋頂碎片
    d.polygon(R(cx+28, cy+10, cx+60, cy+0, cx+64, cy+12, cx+32, cy+22),
              fill=GOLD, outline=OUTLINE, width=3*S)
    d.polygon(R(cx-58, cy+18, cx-32, cy+28, cx-36, cy+38, cx-62, cy+28),
              fill=GOLD_D, outline=OUTLINE, width=3*S)

def illu_wildfire(d, R, S, cx, cy, theme):
    """針葉林＋火焰＋焦土（森林大火）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -44, 3, GOLD), (-2, -56, 3, tint(theme, 0.5)),
                         (72, -30, 3, theme)))
    d.ellipse(R(cx-58, cy+48, cx+58, cy+58), fill=tint(theme, 0.18))
    # 後層針葉樹（剪影，襯在火焰之後）
    for tx, top in ((cx-48, cy-38), (cx+46, cy-28)):
        d.rectangle(R(tx-5, cy+16, tx+5, cy+38), fill=shade(theme, 0.55), outline=OUTLINE, width=3*S)
        for hw, ty in ((22, top+28), (17, top+13), (12, top)):
            d.polygon(R(tx-hw, ty+24, tx+hw, ty+24, tx, ty),
                      fill=tint(theme, 0.35), outline=OUTLINE, width=3*S)
    # 焦土
    d.rounded_rectangle(R(cx-58, cy+36, cx+58, cy+48), radius=6*S,
                        fill=shade(theme, 0.5), outline=OUTLINE, width=ow)
    # 焦點細節：前景火焰（尖頂、波浪腰、收窄的底）
    outer = [(0, -46), (10, -26), (20, -32), (24, -12), (30, 6), (26, 24),
             (12, 38), (-12, 38), (-26, 24), (-30, 6), (-24, -12), (-20, -32), (-10, -26)]
    d.polygon(R(*[v for (dx, dy) in outer for v in (cx+dx, cy+dy)]),
              fill=theme, outline=OUTLINE, width=ow)
    inner = [(0, -14), (9, 4), (13, 16), (8, 32), (-8, 32), (-13, 16), (-9, 4)]
    d.polygon(R(*[v for (dx, dy) in inner for v in (cx+dx, cy+dy)]),
              fill=GOLD, outline=OUTLINE, width=3*S)

def illu_solarpanel(d, R, S, cx, cy, theme):
    """太陽能板＋烈日（光電擴建）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -38, 3, GOLD), (-46, -52, 3, tint(theme, 0.5)),
                         (70, 34, 3, theme)))
    d.ellipse(R(cx-58, cy+46, cx+52, cy+56), fill=tint(theme, 0.18))
    # 烈日（先畫，讓面板疊在前方分層）
    sx, sy = cx+44, cy-30
    for k in range(8):
        a = math.radians(k*45)
        d.line(R(sx+20*math.cos(a), sy+20*math.sin(a),
                 sx+28*math.cos(a), sy+28*math.sin(a)), fill=GOLD_D, width=4*S)
    d.ellipse(R(sx-18, sy-18, sx+18, sy+18), fill=GOLD, outline=OUTLINE, width=ow)
    d.arc(R(sx-12, sy-12, sx+12, sy+12), start=195, end=250, fill=GOLD_HI, width=4*S)
    # 支架與底座
    d.line(R(cx-4, cy+18, cx-4, cy+44), fill=OUTLINE, width=ow+S)
    d.line(R(cx-26, cy+44, cx+18, cy+44), fill=OUTLINE, width=ow)
    # 面板本體
    d.polygon(R(cx-56, cy+22, cx-24, cy-20, cx+52, cy-20, cx+20, cy+22),
              fill=theme, outline=OUTLINE, width=ow)
    # 電池格線
    for k in (1, 2, 3):
        t = k/4
        d.line(R(cx-56+76*t, cy+22, cx-24+76*t, cy-20), fill=tint(theme, 0.5), width=3*S)
    for k in (1, 2):
        t = k/3
        d.line(R(cx-56+32*t, cy+22-42*t, cx+20+32*t, cy+22-42*t), fill=tint(theme, 0.5), width=3*S)
    d.polygon(R(cx-56, cy+22, cx-24, cy-20, cx+52, cy-20, cx+20, cy+22),
              outline=OUTLINE, width=ow)

def illu_evcharge(d, R, S, cx, cy, theme):
    """電動車＋充電樁＋€ 金幣（電動車碳權／THG 配額變現）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-68, -44, 3, GOLD), (-30, -54, 3, tint(theme, 0.5)),
                         (64, -46, 3, GOLD_D)))
    d.ellipse(R(cx-70, cy+46, cx+40, cy+58), fill=tint(theme, 0.18))
    # 充電樁（先畫，讓車身疊在前方分層）
    d.rounded_rectangle(R(cx+38, cy-26, cx+66, cy+40), radius=8*S,
                        fill=GOLD, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx+45, cy-18, cx+59, cy-4), radius=3*S,
                        fill='white', outline=OUTLINE, width=3*S)
    # 充電線（樁 → 車身充電孔）
    d.arc(R(cx+2, cy-4, cx+52, cy+34), start=270, end=30, fill=OUTLINE, width=4*S)
    # 車身
    d.polygon(R(cx-50, cy-6, cx-36, cy-34, cx+2, cy-34, cx+16, cy-6),
              fill='white', outline=OUTLINE, width=ow)
    d.polygon(R(cx-38, cy-10, cx-30, cy-27, cx-4, cy-27, cx-4, cy-10),
              fill=tint(theme, 0.3))
    d.rounded_rectangle(R(cx-72, cy-8, cx+24, cy+26), radius=13*S,
                        fill=theme, outline=OUTLINE, width=ow)
    # 焦點細節：車門上的閃電
    d.polygon(R(cx-30, cy-2, cx-16, cy-2, cx-22, cy+8, cx-10, cy+8,
                cx-28, cy+22, cx-24, cy+10, cx-34, cy+10),
              fill=GOLD, outline=OUTLINE, width=2*S)
    # 車輪
    for wx in (cx-48, cx+2):
        d.ellipse(R(wx-13, cy+18, wx+13, cy+44), fill=OUTLINE)
        d.ellipse(R(wx-5, cy+26, wx+5, cy+36), fill='white')
    # € 金幣（賣配額換到的錢）
    ex, ey, er = cx-64, cy-30, 18
    d.ellipse(R(ex-er, ey-er, ex+er, ey+er), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(ex-er+6, ey-er+6, ex+er-6, ey+er-6), outline=GOLD_D, width=3*S)
    draw_mixed(d, R(ex, ey-13), '\u20ac', 22*S, OUTLINE, bold=True, anchor='center')

def illu_carplant(d, R, S, cx, cy, theme):
    """汽車廠＋下降箭頭（車廠減產／關廠與人力縮編）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -36, 3, GOLD), (-6, -52, 3, tint(theme, 0.5)),
                         (70, -44, 3, theme)))
    d.ellipse(R(cx-58, cy+46, cx+56, cy+58), fill=tint(theme, 0.18))
    # 後層：鋸齒屋頂廠房
    d.rounded_rectangle(R(cx-66, cy-26, cx+18, cy+18), radius=6*S,
                        fill=tint(theme, 0.22), outline=OUTLINE, width=ow)
    for i in range(3):
        x0 = cx-62 + i*26
        d.polygon(R(x0, cy-26, x0+12, cy-40, x0+24, cy-26),
                  fill=tint(theme, 0.38), outline=OUTLINE, width=3*S)
    for i in range(3):
        wx = cx-58 + i*26
        d.rounded_rectangle(R(wx, cy-18, wx+16, cy-4), radius=2*S,
                            fill='white', outline=OUTLINE, width=2*S)
    # 前景：車體側影（單一焦點）
    d.polygon(R(cx-38, cy+20, cx-24, cy+2, cx+2, cy+2, cx+12, cy+20),
              fill=tint(theme, 0.45), outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-56, cy+18, cx+22, cy+42), radius=10*S,
                        fill=theme, outline=OUTLINE, width=ow)
    for wxc in (cx-38, cx+6):
        d.ellipse(R(wxc-11, cy+32, wxc+11, cy+54), fill='white', outline=OUTLINE, width=ow)
        d.ellipse(R(wxc-4, cy+39, wxc+4, cy+47), fill=OUTLINE)
    # 焦點細節：金色下降箭頭（產量與人力雙雙下修）
    d.line(R(cx+42, cy-28, cx+62, cy+12), fill=GOLD, width=ow+2*S)
    d.polygon(R(cx+64, cy+26, cx+48, cy+8, cx+74, cy+2), fill=GOLD, outline=OUTLINE, width=3*S)

def illu_databreach(d, R, S, cx, cy, theme):
    """伺服器機櫃＋斷開的掛鎖（系統遭入侵／資料外流）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -40, 3, theme), (44, -52, 3, GOLD),
                         (74, 14, 3, tint(theme, 0.5))))
    d.ellipse(R(cx-52, cy+46, cx+40, cy+58), fill=tint(theme, 0.18))
    # 伺服器機櫃：外框＋三層機架
    d.rounded_rectangle(R(cx-58, cy-42, cx+18, cy+48), radius=9*S,
                        fill='white', outline=OUTLINE, width=ow)
    for i in range(3):
        y0 = cy-32 + i*26
        d.rounded_rectangle(R(cx-48, y0, cx+8, y0+18), radius=4*S,
                            fill=tint(theme, 0.30), outline=OUTLINE, width=3*S)
        d.line(R(cx-40, y0+9, cx-20, y0+9), fill=OUTLINE, width=3*S)
        d.ellipse(R(cx-2, y0+6, cx+4, y0+12), fill=GOLD if i == 1 else theme)
    # 焦點細節：斷開的掛鎖（前景右側）
    lx, ly = cx+48, cy-12
    d.arc(R(lx-16, ly-30, lx+10, ly-4), start=185, end=350, fill=OUTLINE, width=ow)
    d.rounded_rectangle(R(lx-22, ly-8, lx+22, ly+22), radius=7*S,
                        fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(lx, ly+1, lx, ly+13), fill=OUTLINE, width=4*S)
    # 外流的資料點（由機櫃流向右下）
    for (dx, dy, r) in ((30, 30, 5), (48, 40, 4), (64, 48, 3)):
        d.ellipse(R(cx+dx-r, cy+dy-r, cx+dx+r, cy+dy+r), fill=theme)

def illu_taxrelief(d, R, S, cx, cy, theme):
    """報稅單＋向下的金色箭頭（所得稅減稅／稅負調降）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-16, -56, 3, tint(theme, 0.5)),
                         (72, -44, 3, theme)))
    d.ellipse(R(cx-52, cy+46, cx+52, cy+58), fill=tint(theme, 0.18))
    # 後層：另一份表單（分層表達厚度）
    d.rounded_rectangle(R(cx-38, cy-40, cx+42, cy+40), radius=7*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 前層：報稅單本體
    d.rounded_rectangle(R(cx-52, cy-32, cx+28, cy+48), radius=7*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-42, cy-22, cx-4, cy-14), radius=3*S, fill=tint(theme, 0.45))
    for yy in (cy-2, cy+8, cy+18):
        d.line(R(cx-42, yy, cx+16, yy), fill=tint(theme, 0.45), width=3*S)
    d.line(R(cx-42, cy+30, cx-8, cy+30), fill=tint(theme, 0.45), width=3*S)
    # 焦點細節：金色 € 圓章＋向下箭頭（稅負下降）
    ax, ay = cx+44, cy+4
    d.line(R(ax, ay-34, ax, ay+8), fill=GOLD_D, width=ow+S)
    d.polygon(R(ax, ay+24, ax-14, ay+4, ax+14, ay+4), fill=GOLD, outline=OUTLINE, width=3*S)
    d.ellipse(R(ax-18, ay-56, ax+18, ay-20), fill=GOLD, outline=OUTLINE, width=ow)
    draw_mixed_vcentered(d, R(ax, ay-38), '€', 24*S, OUTLINE, bold=True, anchor='center')

def illu_rentburden(d, R, S, cx, cy, theme):
    """小房子被高過屋頂的金幣柱壓住（房租吃掉收入／租金負擔）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -46, 3, theme), (10, -56, 3, GOLD),
                         (74, -50, 3, tint(theme, 0.5))))
    d.ellipse(R(cx-56, cy+46, cx+56, cy+58), fill=tint(theme, 0.18))
    # 左側：住宅（屋頂＋屋身＋門窗）
    d.polygon(R(cx-62, cy+2, cx-24, cy-22, cx+14, cy+2), fill=tint(theme, 0.45),
              outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-56, cy+2, cx+8, cy+48), radius=6*S, fill=theme,
                        outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-46, cy+12, cx-28, cy+30), radius=3*S, fill='white',
                        outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-14, cy+20, cx+2, cy+48), radius=3*S, fill='white',
                        outline=OUTLINE, width=3*S)
    # 右側：高過屋脊的金幣柱（負擔壓過居住）
    for k in range(5):
        y0 = cy + 40 - k*15
        d.rounded_rectangle(R(cx+24, y0-13, cx+72, y0), radius=6*S,
                            fill=GOLD if k % 2 == 0 else GOLD_D, outline=OUTLINE, width=3*S)
    # 焦點細節：柱頂的 € 硬幣
    d.ellipse(R(cx+30, cy-56, cx+66, cy-20), fill=GOLD, outline=OUTLINE, width=ow)
    draw_mixed_vcentered(d, R(cx+48, cy-38), '€', 24*S, OUTLINE, bold=True, anchor='center')

def illu_pylon(d, R, S, cx, cy, theme):
    """高壓電塔＋警示三角（電網破壞／供電中斷風險）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -46, 3, GOLD), (-30, -56, 3, tint(theme, 0.5)),
                         (76, 34, 3, theme)))
    d.ellipse(R(cx-54, cy+48, cx+54, cy+58), fill=tint(theme, 0.18))
    # 電塔：兩支外張塔腳（底寬頂窄）＋三層橫桁架
    d.line(R(cx-46, cy+48, cx-12, cy-44), fill=OUTLINE, width=ow)
    d.line(R(cx+22, cy+48, cx-12, cy-44), fill=OUTLINE, width=ow)
    d.line(R(cx-12, cy-44, cx-12, cy+48), fill=tint(theme, 0.30), width=3*S)
    for yy, l, r in ((cy+36, -42, 18), (cy+10, -33, 9), (cy-16, -24, 0)):
        d.line(R(cx+l, yy, cx+r, yy), fill=OUTLINE, width=4*S)
    # 塔身斜撐（同色系淺階，分層表達深度）
    for (y0, y1, l0, r0, l1, r1) in ((cy+10, cy+36, -33, 9, -42, 18),
                                     (cy-16, cy+10, -24, 0, -33, 9)):
        d.line(R(cx+l0, y0, cx+r1, y1), fill=tint(theme, 0.55), width=3*S)
        d.line(R(cx+r0, y0, cx+l1, y1), fill=tint(theme, 0.55), width=3*S)
    # 塔頂橫擔＋兩側絕緣礙子（焦點之外的對稱細節）
    d.line(R(cx-40, cy-44, cx+16, cy-44), fill=OUTLINE, width=ow)
    for dx in (-36, 12):
        d.ellipse(R(cx+dx-5, cy-40, cx+dx+5, cy-30), fill=theme, outline=OUTLINE, width=2*S)
    # 焦點細節：金色警示三角（掛在塔身右側）
    tx, ty = cx+50, cy-2
    d.polygon(R(tx, ty-26, tx-24, ty+16, tx+24, ty+16), fill=GOLD,
              outline=OUTLINE, width=ow)
    d.line(R(tx, ty-10, tx, ty+3), fill=OUTLINE, width=4*S)
    d.ellipse(R(tx-3, ty+8, tx+3, ty+14), fill=OUTLINE)

def illu_diploma(d, R, S, cx, cy, theme):
    """證書＋金色印章與勾號（外國專業資格承認）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -48, 3, theme), (-8, -56, 3, GOLD),
                         (74, -40, 3, tint(theme, 0.5))))
    d.ellipse(R(cx-54, cy+46, cx+54, cy+58), fill=tint(theme, 0.18))
    # 後層：待審的第二份證書
    d.rounded_rectangle(R(cx-30, cy-42, cx+52, cy+30), radius=7*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 前層：證書本體
    d.rounded_rectangle(R(cx-56, cy-32, cx+30, cy+42), radius=7*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.line(R(cx-44, cy-16, cx+18, cy-16), fill=tint(theme, 0.55), width=4*S)
    d.line(R(cx-44, cy-4, cx+4, cy-4), fill=tint(theme, 0.45), width=3*S)
    d.line(R(cx-44, cy+6, cx+12, cy+6), fill=tint(theme, 0.45), width=3*S)
    # 證書上的核可勾號
    d.line(R(cx-40, cy+24, cx-30, cy+34), fill=theme, width=5*S)
    d.line(R(cx-30, cy+34, cx-10, cy+12), fill=theme, width=5*S)
    # 焦點細節：金色鋼印＋緞帶（右下角壓在證書上）
    sx, sy = cx+40, cy+16
    d.polygon(R(sx-16, sy+10, sx-16, sy+42, sx-4, sy+32, sx+8, sy+42, sx+8, sy+10),
              fill=theme, outline=OUTLINE, width=3*S)
    d.ellipse(R(sx-22, sy-18, sx+18, sy+22), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(sx-13, sy-9, sx+9, sy+13), fill=GOLD_D)

def illu_timeline(d, R, S, cx, cy, theme):
    """時間軸＋兩個里程碑（今昔對照／歷史回望）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (0, -56, 3, tint(theme, 0.5)),
                         (74, -40, 3, theme)))
    d.ellipse(R(cx-56, cy+48, cx+56, cy+58), fill=tint(theme, 0.18))
    # 時間軸與兩端刻度
    d.line(R(cx-64, cy+34, cx+64, cy+34), fill=OUTLINE, width=ow)
    for dx in (-64, 64):
        d.line(R(cx+dx, cy+26, cx+dx, cy+42), fill=OUTLINE, width=4*S)
    # 左：較矮的舊里程碑（金）
    d.rounded_rectangle(R(cx-52, cy-6, cx-16, cy+34), radius=6*S, fill=GOLD,
                        outline=OUTLINE, width=ow)
    d.line(R(cx-44, cy+8, cx-24, cy+8), fill=GOLD_D, width=3*S)
    d.line(R(cx-44, cy+18, cx-30, cy+18), fill=GOLD_D, width=3*S)
    # 右：較高的今里程碑（主題色）
    d.rounded_rectangle(R(cx+16, cy-30, cx+52, cy+34), radius=6*S, fill=theme,
                        outline=OUTLINE, width=ow)
    d.line(R(cx+24, cy-16, cx+44, cy-16), fill=tint(theme, 0.45), width=3*S)
    d.line(R(cx+24, cy-6, cx+38, cy-6), fill=tint(theme, 0.45), width=3*S)
    # 焦點細節：柱頂的標記圓
    d.ellipse(R(cx+22, cy-52, cx+46, cy-28), fill='white', outline=OUTLINE, width=ow)
    d.ellipse(R(cx+29, cy-45, cx+39, cy-35), fill=theme)

def illu_schoolbook(d, R, S, cx, cy, theme):
    """攤開的書＋下滑箭頭（學力調查／教育成績下降）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -22, 3, tint(theme, 0.5)), (66, -54, 3, GOLD),
                         (76, -14, 3, theme)))
    d.ellipse(R(cx-60, cy+48, cx+60, cy+58), fill=tint(theme, 0.18))
    # 後層：書封（主題色，兩側各露出一線）
    d.rounded_rectangle(R(cx-70, cy+4, cx+70, cy+46), radius=8*S,
                        fill=theme, outline=OUTLINE, width=ow)
    # 前層：左右兩頁（中央微微隆起）
    d.polygon(R(cx-64, cy+6, cx-3, cy-10, cx-3, cy+30, cx-64, cy+38),
              fill='white', outline=OUTLINE, width=ow)
    d.polygon(R(cx+64, cy+6, cx+3, cy-10, cx+3, cy+30, cx+64, cy+38),
              fill='white', outline=OUTLINE, width=ow)
    # 左頁：文字線
    d.line(R(cx-54, cy+12, cx-14, cy+3), fill=tint(theme, 0.5), width=4*S)
    d.line(R(cx-54, cy+22, cx-24, cy+16), fill=tint(theme, 0.42), width=3*S)
    # 右頁：三段遞減的長條，坐在同一條基線上（成績逐次走低）
    d.line(R(cx+12, cy+25, cx+63, cy+25), fill=tint(theme, 0.45), width=3*S)
    for i, (dx, h) in enumerate(((14, 20), (32, 14), (50, 8))):
        d.rounded_rectangle(R(cx+dx, cy+24-h, cx+dx+11, cy+24), radius=2*S,
                            fill=GOLD if i == 0 else tint(theme, 0.55))
    # 書脊
    d.line(R(cx, cy-10, cx, cy+30), fill=OUTLINE, width=4*S)
    # 焦點細節：書頁上方的下滑箭頭（頭部與桿身同軸，避免脫節）
    ax0, ay0, ax1, ay1 = cx-44, cy-52, cx+24, cy-22
    ux, uy = ax1-ax0, ay1-ay0
    n = math.hypot(ux, uy)
    ux, uy = ux/n, uy/n
    px, py = -uy, ux
    hl, hw = 20, 10          # 箭頭長、半寬
    bx, by = ax1-ux*hl, ay1-uy*hl
    d.line(R(ax0, ay0, bx+ux*3, by+uy*3), fill=theme, width=ow+2*S)
    d.polygon(R(ax1, ay1, bx+px*hw, by+py*hw, bx-px*hw, by-py*hw), fill=theme)

def illu_transitticket(d, R, S, cx, cy, theme):
    """手機車票＋QR＋€ 金幣與上升箭頭（月票漲價／大眾運輸票價）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -46, 3, GOLD), (-14, -56, 3, tint(theme, 0.5)),
                         (74, 34, 3, theme)))
    d.ellipse(R(cx-52, cy+48, cx+30, cy+58), fill=tint(theme, 0.18))
    # 手機機身
    d.rounded_rectangle(R(cx-56, cy-50, cx+14, cy+46), radius=11*S,
                        fill='white', outline=OUTLINE, width=ow)
    # 螢幕：上方主題色票頭＋票面
    d.rounded_rectangle(R(cx-47, cy-40, cx+5, cy+30), radius=5*S, fill=tint(theme, 0.20))
    d.rounded_rectangle(R(cx-47, cy-40, cx+5, cy-20), radius=5*S, fill=theme)
    d.rectangle(R(cx-47, cy-26, cx+5, cy-20), fill=theme)
    d.line(R(cx-39, cy-31, cx-11, cy-31), fill='white', width=4*S)
    # QR 碼（3×3 韻律方塊）
    for i in range(3):
        for j in range(3):
            if (i + j) % 3 == 1:
                continue
            qx, qy = cx-38 + j*15, cy-12 + i*15
            d.rounded_rectangle(R(qx, qy, qx+10, qy+10), radius=2*S, fill=theme)
    # 底部 Home 指示條
    d.rounded_rectangle(R(cx-32, cy+36, cx-10, cy+40), radius=2*S, fill=tint(theme, 0.45))
    # 上升箭頭（票價往上）
    d.line(R(cx+26, cy+22, cx+58, cy-24), fill=theme, width=ow)
    d.polygon(R(cx+64, cy-34, cx+42, cy-24, cx+60, cy-8), fill=theme)
    # 焦點細節：€ 金幣壓在機身右下
    ex, ey, er = cx+34, cy+26, 23
    d.ellipse(R(ex-er, ey-er, ex+er, ey+er), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(ex-er+7, ey-er+7, ex+er-7, ey+er-7), outline=GOLD_D, width=3*S)
    d.arc(R(ex-er+4, ey-er+4, ex+er-4, ey+er-4), start=195, end=250, fill=GOLD_HI, width=4*S)
    draw_mixed(d, R(ex, ey-17), '€', 28*S, OUTLINE, bold=True, anchor='center')

def illu_interestrate(d, R, S, cx, cy, theme):
    """遞升階梯＋金色百分比徽章（升息／利率調高）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-74, -30, 3, tint(theme, 0.5)), (-30, -50, 3, GOLD),
                         (76, 30, 3, theme)))
    d.ellipse(R(cx-62, cy+48, cx+62, cy+58), fill=tint(theme, 0.18))
    # 三階遞升（奇數韻律，愈右愈高）
    for i, (dx, h) in enumerate(((-66, 22), (-22, 40), (22, 58))):
        d.rounded_rectangle(R(cx+dx, cy+44-h, cx+dx+40, cy+44), radius=6*S,
                            fill=tint(theme, 0.30 + i*0.28), outline=OUTLINE, width=ow)
    # 階梯基線
    d.line(R(cx-70, cy+46, cx+66, cy+46), fill=OUTLINE, width=4*S)
    # 焦點細節：最高階上方的金色 % 徽章
    ex, ey, er = cx+42, cy-30, 24
    d.ellipse(R(ex-er, ey-er, ex+er, ey+er), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(ex-er+7, ey-er+7, ex+er-7, ey+er-7), outline=GOLD_D, width=3*S)
    d.arc(R(ex-er+4, ey-er+4, ex+er-4, ey+er-4), start=195, end=250, fill=GOLD_HI, width=4*S)
    draw_mixed(d, R(ex, ey-16), '%', 26*S, OUTLINE, bold=True, anchor='center')

def illu_flagsuae(d, R, S, cx, cy, theme):
    """德國與阿聯雙旗（雙邊國事訪問／投資協議）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -6, 3, theme), (0, -56, 3, GOLD), (70, -6, 3, theme)))
    d.ellipse(R(cx-48, cy+48, cx+48, cy+60), fill=tint(theme, 0.18))
    for px, fx1, fx2, uae in ((-14, -66, -14, False), (14, 14, 66, True)):
        x1, x2, y1, y2 = cx+fx1, cx+fx2, cy-50, cy-14
        if uae:
            # 阿聯：左側紅色直條，右側綠／白／黑三橫條
            bar = (x2-x1)/4
            d.rectangle(R(x1, y1, x1+bar, y2), fill='#C0392B')
            h3 = (y2-y1)/3
            for i, c in enumerate(('#2E8B57', '#FFFFFF', '#374151')):
                d.rectangle(R(x1+bar, y1+i*h3, x2, y1+(i+1)*h3), fill=c)
        else:
            # 德國：黑／紅／金三橫條
            h3 = (y2-y1)/3
            for i, c in enumerate(('#374151', '#C0392B', '#E8B70A')):
                d.rectangle(R(x1, y1+i*h3, x2, y1+(i+1)*h3), fill=c)
        d.rectangle(R(x1, y1, x2, y2), outline=OUTLINE, width=ow)
        d.line(R(cx+px, y1, cx+px, cy+50), fill=OUTLINE, width=ow)
        d.ellipse(R(cx+px-5, cy-58, cx+px+5, cy-48), fill=GOLD, outline=OUTLINE, width=3*S)
        d.ellipse(R(cx+px-8, cy+46, cx+px+8, cy+56), fill=OUTLINE)
    # 焦點細節：兩旗之間的金星
    d.polygon(R(*star_pts(cx, cy+14, 10, 4)), fill=GOLD, outline=OUTLINE)

def illu_train(d, R, S, cx, cy, theme):
    """城際列車正面車頭＋鐵軌（長途鐵路／車票折扣）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-74, -34, 4, GOLD), (-4, -58, 3, tint(theme, 0.5)),
                         (74, -30, 3, theme)))
    # 鐵軌：枕木（奇數三根）＋軌條
    for tx in (-46, 0, 46):
        d.line(R(cx+tx, cy+44, cx+tx, cy+54), fill=tint(theme, 0.45), width=5*S)
    d.line(R(cx-70, cy+44, cx+70, cy+44), fill=OUTLINE, width=4*S)
    # 排障器（襯在車身之下）
    d.rounded_rectangle(R(cx-42, cy+30, cx+42, cy+42), radius=5*S,
                        fill=shade(theme, 0.55), outline=OUTLINE, width=3*S)
    # 車頭本體（上窄下寬的圓角梯形）
    body = [(-38, -48), (38, -48), (48, 30), (-48, 30)]
    d.polygon(R(*[v for (dx, dy) in body for v in (cx+dx, cy+dy)]),
              fill='white', outline=OUTLINE, width=ow)
    # 車頂路線顯示帶
    d.rounded_rectangle(R(cx-24, cy-42, cx+24, cy-32), radius=4*S, fill=theme)
    # 擋風玻璃
    glass = [(-30, -26), (30, -26), (34, -2), (-34, -2)]
    d.polygon(R(*[v for (dx, dy) in glass for v in (cx+dx, cy+dy)]),
              fill=theme, outline=OUTLINE, width=3*S)
    # 焦點細節：玻璃左上的白色高光
    d.line(R(cx-24, cy-8, cx-14, cy-22), fill='white', width=4*S)
    # 主題色腰線
    d.rounded_rectangle(R(cx-42, cy+2, cx+42, cy+12), radius=4*S, fill=theme)
    # 車頭燈一對（金圓）
    for lx in (-28, 28):
        d.ellipse(R(cx+lx-9, cy+15, cx+lx+9, cy+33), fill=GOLD, outline=OUTLINE, width=3*S)

def illu_dealtag(d, R, S, cx, cy, theme):
    """折扣吊牌＋熱度火焰徽章（優惠情報／省錢社群）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -40, 3, theme), (-40, -52, 3, GOLD),
                         (72, 26, 3, tint(theme, 0.5))))
    d.ellipse(R(cx-48, cy+46, cx+32, cy+56), fill=tint(theme, 0.18))
    # 吊牌本體（左上斜切角）
    tag = [(-50, -6), (-20, -36), (34, -36), (34, 44), (-50, 44)]
    d.polygon(R(*[v for (dx, dy) in tag for v in (cx+dx, cy+dy)]),
              fill=theme, outline=OUTLINE, width=ow)
    # 掛孔（白）
    d.ellipse(R(cx-38, cy-28, cx-22, cy-12), fill='white', outline=OUTLINE, width=3*S)
    # 折扣百分比
    draw_mixed_vcentered(d, R(cx-8, cy+10), '%', 48*S, 'white', bold=True, anchor='center')
    # 焦點細節：熱度火焰（金色，壓在吊牌右上角）
    bx, by = cx+48, cy-24
    flame = [(0, -26), (7, -12), (14, -18), (16, 0), (12, 14), (0, 22),
             (-12, 14), (-16, 0), (-14, -18), (-7, -12)]
    d.polygon(R(*[v for (dx, dy) in flame for v in (bx+dx, by+dy)]),
              fill=GOLD, outline=OUTLINE, width=ow)
    inner = [(0, -6), (7, 8), (0, 16), (-7, 8)]
    d.polygon(R(*[v for (dx, dy) in inner for v in (bx+dx, by+dy)]),
              fill=theme, outline=OUTLINE, width=3*S)

def illu_gastank(d, R, S, cx, cy, theme):
    """儲氣槽＋液位與壓力錶（天然氣庫存／供暖季準備）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -46, 3, GOLD), (-34, -56, 3, tint(theme, 0.5)),
                         (74, 30, 3, theme)))
    d.ellipse(R(cx-58, cy+48, cx+18, cy+58), fill=tint(theme, 0.18))
    # 支腳（後層）
    for dx in (-44, 6):
        d.line(R(cx+dx, cy+38, cx+dx, cy+50), fill=OUTLINE, width=ow)
    # 槽體：白底＋上蓋
    d.rounded_rectangle(R(cx-52, cy-42, cx+14, cy+44), radius=12*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-44, cy-52, cx+6, cy-38), radius=7*S,
                        fill=tint(theme, 0.45), outline=OUTLINE, width=3*S)
    # 液面：只裝到約五成五
    lvl = cy + 4
    d.rounded_rectangle(R(cx-46, lvl, cx+8, cy+38), radius=8*S, fill=theme)
    d.line(R(cx-46, lvl, cx+8, lvl), fill=shade(theme, 0.72), width=4*S)
    # 法定目標線（金色虛線，明顯高於液面）
    for k in range(4):
        x0 = cx - 46 + k*15
        d.line(R(x0, cy-22, x0+9, cy-22), fill=GOLD_D, width=4*S)
    # 焦點細節：壓力錶（指針偏低）
    gx, gy, gr = cx+46, cy-16, 24
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(gx-14, gy-14, gx+14, gy+14), fill='white', outline=OUTLINE, width=2*S)
    d.line(R(gx, gy, gx-11, gy+7), fill=OUTLINE, width=4*S)
    d.ellipse(R(gx-4, gy-4, gx+4, gy+4), fill=OUTLINE)


def illu_overduebill(d, R, S, cx, cy, theme):
    """逾期帳單＋拔掉的插頭（水電瓦斯欠費／斷電）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -40, 3, theme), (-22, -56, 3, GOLD),
                         (26, -52, 3, tint(theme, 0.5))))
    d.ellipse(R(cx-56, cy+48, cx+24, cy+58), fill=tint(theme, 0.18))
    # 後層：另一張帳單（分層表達厚度）
    d.rounded_rectangle(R(cx-38, cy-44, cx+26, cy+30), radius=7*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 前層：帳單本體
    d.rounded_rectangle(R(cx-56, cy-34, cx+8, cy+46), radius=7*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-46, cy-24, cx-12, cy-16), radius=3*S, fill=tint(theme, 0.45))
    for yy in (cy-4, cy+6, cy+16):
        d.line(R(cx-46, yy, cx-2, yy), fill=tint(theme, 0.45), width=3*S)
    # 焦點細節：金色逾期圓章
    sx, sy, sr = cx+22, cy+28, 22
    d.ellipse(R(sx-sr, sy-sr, sx+sr, sy+sr), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(sx, sy-11, sx, sy+3), fill=OUTLINE, width=5*S)
    d.ellipse(R(sx-3, sy+8, sx+3, sy+14), fill=OUTLINE)
    # 拔掉的插頭（右上獨立一角，插銷朝左＝剛被拔下來）
    for dy in (-40, -30):
        d.line(R(cx+30, cy+dy, cx+44, cy+dy), fill=OUTLINE, width=4*S)
    d.rounded_rectangle(R(cx+44, cy-48, cx+70, cy-22), radius=6*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.arc(R(cx+46, cy-24, cx+78, cy+8), start=180, end=270, fill=OUTLINE, width=ow)


def illu_gamepadhook(d, R, S, cx, cy, theme):
    """遊戲手把＋垂下的魚鉤（線上誘騙／招募未成年人）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -32, 3, theme), (62, -46, 3, tint(theme, 0.5)),
                         (74, 16, 3, GOLD)))
    d.ellipse(R(cx-58, cy+48, cx+58, cy+58), fill=tint(theme, 0.18))
    # 手把：兩側握把＋中央機身
    for dx in (-44, 44):
        d.ellipse(R(cx+dx-24, cy+2, cx+dx+24, cy+46), fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-46, cy+4, cx+46, cy+36), radius=10*S,
                        fill=theme, outline=OUTLINE, width=ow)
    # 十字鍵
    d.rounded_rectangle(R(cx-50, cy+16, cx-22, cy+26), radius=3*S, fill='white')
    d.rounded_rectangle(R(cx-41, cy+7, cx-31, cy+35), radius=3*S, fill='white')
    # 按鍵
    d.ellipse(R(cx+24, cy+10, cx+38, cy+24), fill='white')
    d.ellipse(R(cx+38, cy+22, cx+52, cy+36), fill='white')
    # 焦點細節：從上方垂下的金色魚鉤（懸在手把上方，不相接）
    d.line(R(cx+26, cy-58, cx+26, cy-18), fill=OUTLINE, width=3*S)
    d.arc(R(cx-14, cy-38, cx+26, cy+2), start=0, end=195, fill=GOLD_D, width=ow+S)
    d.line(R(cx-13, cy-23, cx-2, cy-35), fill=GOLD_D, width=ow)


def illu_anklemonitor(d, R, S, cx, cy, theme):
    """電子腳鐐：腳踝環＋發訊盒＋訊號波（危險分子監控／保安處分）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -32, 3, GOLD), (-8, -52, 3, tint(theme, 0.5)),
                         (46, -46, 3, theme)))
    d.ellipse(R(cx-54, cy+48, cx-4, cy+58), fill=tint(theme, 0.18))
    # 腳踝（簡化為一根直立的肢體，環從中穿過）
    d.rounded_rectangle(R(cx-46, cy-52, cx-12, cy+46), radius=16*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-38, cy-42, cx-28, cy-6), radius=5*S, fill=tint(theme, 0.5))
    # 腳鐐環（前層，橫跨肢體；環扣在右側）
    d.rounded_rectangle(R(cx-56, cy-12, cx-2, cy+16), radius=11*S,
                        fill=theme, outline=OUTLINE, width=ow)
    for dx in (-40, -30, -20):
        d.line(R(cx+dx, cy-12, cx+dx, cy+16), fill=shade(theme, 0.72), width=3*S)
    # 焦點細節：環上的金色發訊盒＋號誌燈
    d.rounded_rectangle(R(cx-8, cy-20, cx+24, cy+24), radius=9*S,
                        fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(cx+1, cy-5, cx+15, cy+9), fill='white', outline=OUTLINE, width=3*S)
    d.line(R(cx-1, cy+15, cx+17, cy+15), fill=GOLD_D, width=4*S)
    # 訊號波（奇數三道）
    for k, r in enumerate((15, 26, 37)):
        d.arc(R(cx+24-r, cy+2-r, cx+24+r, cy+2+r), start=-56, end=56,
              fill=theme if k % 2 == 0 else GOLD_D, width=4*S)



def illu_fueldiscount(d, R, S, cx, cy, theme):
    """價格牌向下箭頭＋金色加油槍（燃油稅調降／油價回落）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -44, 3, GOLD), (-38, -54, 3, tint(theme, 0.5)),
                         (70, 28, 3, theme)))
    d.ellipse(R(cx-56, cy+46, cx+30, cy+58), fill=tint(theme, 0.18))
    # 價格牌：主題色牌身＋白色內板
    d.rounded_rectangle(R(cx-58, cy-42, cx+26, cy+44), radius=10*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-47, cy-31, cx+15, cy+33), radius=6*S,
                        fill='white', outline=OUTLINE, width=3*S)
    # 焦點細節：白板內的向下箭頭（降價）
    ax = cx - 16
    d.line(R(ax, cy-22, ax, cy+8), fill=theme, width=ow+2*S)
    d.polygon(R(ax-15, cy+4, ax+15, cy+4, ax, cy+26), fill=theme,
              outline=OUTLINE, width=2*S)
    # 金色 € 幣（壓在牌右上角）
    ex, ey, er = cx+30, cy-34, 18
    d.ellipse(R(ex-er, ey-er, ex+er, ey+er), fill=GOLD, outline=OUTLINE, width=ow)
    draw_mixed(d, R(ex, ey-13), '€', 22*S, OUTLINE, bold=True, anchor='center')
    # 加油槍（金色）：軟管＋槍身＋粗噴嘴＋扳機
    d.arc(R(cx+4, cy+18, cx+40, cy+54), start=270, end=360, fill=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx+20, cy+4, cx+62, cy+24), radius=8*S,
                        fill=GOLD, outline=OUTLINE, width=ow)
    d.polygon(R(cx+56, cy+6, cx+78, cy-4, cx+78, cy+8, cx+58, cy+18),
              fill=GOLD_D, outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx+26, cy+22, cx+42, cy+32), radius=4*S,
                        fill=GOLD_D, outline=OUTLINE, width=3*S)

def illu_protestsign(d, R, S, cx, cy, theme):
    """舉起的抗議標語牌＋金色擴音器（勞工行動日／罷工）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -40, 3, theme), (-6, -54, 3, GOLD),
                         (72, -20, 3, tint(theme, 0.5))))
    d.ellipse(R(cx-58, cy+46, cx+34, cy+58), fill=tint(theme, 0.18))
    # 舉牌的桿（後層）
    d.line(R(cx-22, cy+48, cx-10, cy-14), fill=OUTLINE, width=6*S)
    # 標語牌：略微傾斜
    sign = [(-60, -44), (30, -36), (26, 16), (-64, 8)]
    d.polygon(R(*[v for (dx, dy) in sign for v in (cx+dx, cy+dy)]),
              fill=theme, outline=OUTLINE, width=ow)
    # 牌面白色字行（三行，奇數韻律）
    for k, (x1, x2) in enumerate(((-48, 14), (-48, 2), (-48, 18))):
        yy = cy - 26 + k*14
        d.line(R(cx+x1, yy, cx+x2, yy+1), fill='white', width=5*S)
    # 焦點細節：金色擴音器＋兩道音波
    mx, my = cx+48, cy+26
    d.polygon(R(mx-16, my-6, mx+4, my-22, mx+4, my+14, mx-16, my+6),
              fill=GOLD, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(mx-28, my-4, mx-14, my+8), radius=3*S,
                        fill=GOLD_D, outline=OUTLINE, width=3*S)
    for r in (12, 20):
        d.arc(R(mx+10-r, my-4-r, mx+10+r, my-4+r), start=300, end=60,
              fill=theme, width=4*S)

def illu_benefitcut(d, R, S, cx, cy, theme):
    """住宅＋被砍半的金幣柱，虛線標出原本高度（補助縮水／給付調降）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-30, -54, 3, tint(theme, 0.5)),
                         (74, 26, 3, theme)))
    d.ellipse(R(cx-58, cy+48, cx+50, cy+58), fill=tint(theme, 0.18))
    # 左側住宅：屋頂＋屋身＋門窗
    d.polygon(R(cx-66, cy-2, cx-32, cy-26, cx+2, cy-2), fill=tint(theme, 0.45),
              outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-60, cy-2, cx-4, cy+46), radius=6*S, fill=theme,
                        outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-50, cy+8, cx-34, cy+24), radius=3*S, fill='white',
                        outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-24, cy+18, cx-10, cy+46), radius=3*S, fill='white',
                        outline=OUTLINE, width=3*S)
    # 原本高度：金色虛線（對比基準）
    for k in range(4):
        x0 = cx + 18 + k*13
        d.line(R(x0, cy-34, x0+8, cy-34), fill=GOLD_D, width=4*S)
    # 焦點細節：向下箭頭（砍半）
    ax = cx + 40
    d.line(R(ax, cy-24, ax, cy-8), fill=theme, width=ow+2*S)
    d.polygon(R(ax-13, cy-10, ax+13, cy-10, ax, cy+6), fill=theme,
              outline=OUTLINE, width=2*S)
    # 右側：只剩兩枚的金幣柱
    for k in range(2):
        y0 = cy + 46 - k*15
        d.rounded_rectangle(R(cx+16, y0-13, cx+64, y0), radius=6*S,
                            fill=GOLD if k % 2 == 0 else GOLD_D,
                            outline=OUTLINE, width=3*S)

def illu_pricebars(d, R, S, cx, cy, theme):
    """遞增長條＋閃電徽章（物價／能源推升通膨）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -44, 3, theme), (-44, -54, 3, GOLD),
                         (70, 30, 3, tint(theme, 0.5))))
    d.ellipse(R(cx-66, cy+42, cx+40, cy+54), fill=tint(theme, 0.18))
    # 三根遞增長條（同色系分層表達深度）
    for (x1, top, col) in ((-62, 12, tint(theme, 0.45)),
                           (-30, -12, tint(theme, 0.72)),
                           (2, -36, theme)):
        d.rounded_rectangle(R(cx+x1, cy+top, cx+x1+26, cy+46), radius=5*S,
                            fill=col, outline=OUTLINE, width=ow)
    # 最高那根的白色高光
    d.line(R(cx+9, cy-26, cx+9, cy-8), fill='white', width=4*S)
    # 焦點細節：金色閃電徽章（能源）
    bx, by, br = cx+50, cy-28, 22
    d.ellipse(R(bx-br, by-br, bx+br, by+br), fill=GOLD, outline=OUTLINE, width=ow)
    bolt = [(3, -15), (-9, 2), (-1, 2), (-4, 15), (9, -3), (1, -3)]
    d.polygon(R(*[v for (dx, dy) in bolt for v in (bx+dx, by+dy)]),
              fill=theme, outline=OUTLINE, width=3*S)

def illu_powerbill(d, R, S, cx, cy, theme):
    """電費帳單＋插頭＋上升箭頭（電網費／能源帳單調漲）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -40, 3, GOLD), (-40, -56, 3, tint(theme, 0.5)),
                         (72, 40, 3, theme)))
    d.ellipse(R(cx-56, cy+46, cx+50, cy+58), fill=tint(theme, 0.18))
    # 後層：帳單紙（右上折角）
    d.polygon(R(cx-54, cy-46, cx+6, cy-46, cx+22, cy-30, cx+22, cy+46, cx-54, cy+46),
              fill='white', outline=OUTLINE, width=ow)
    d.polygon(R(cx+6, cy-46, cx+6, cy-30, cx+22, cy-30), fill=tint(theme, 0.30),
              outline=OUTLINE, width=3*S)
    # 帳單內容：三條明細線（同色系分層）＋金額列
    for i, w in enumerate((44, 34, 40)):
        yy = cy-28 + i*14
        d.line(R(cx-44, yy, cx-44+w, yy), fill=tint(theme, 0.45), width=4*S)
    d.rounded_rectangle(R(cx-44, cy+16, cx+12, cy+34), radius=4*S,
                        fill=theme, outline=OUTLINE, width=3*S)
    # 前景：插頭（帳單左下方伸出）
    d.line(R(cx-54, cy+30, cx-70, cy+30), fill=OUTLINE, width=4*S)
    # 焦點細節：金色圓徽章＋上升箭頭（費率上調）
    bx, by, br = cx+46, cy-14, 24
    d.ellipse(R(bx-br, by-br, bx+br, by+br), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(bx, by+12, bx, by-8), fill=OUTLINE, width=5*S)
    d.polygon(R(bx-10, by-4, bx, by-16, bx+10, by-4), fill=OUTLINE)

def illu_secretfile(d, R, S, cx, cy, theme):
    """機密卷宗＋封條＋放大鏡（間諜案／情報外洩調查）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (60, -52, 3, tint(theme, 0.5)),
                         (-70, 36, 3, theme)))
    d.ellipse(R(cx-58, cy+46, cx+54, cy+58), fill=tint(theme, 0.18))
    # 後層：卷宗夾（含頁籤）
    d.rounded_rectangle(R(cx-58, cy-38, cx-24, cy-24), radius=4*S,
                        fill=tint(theme, 0.45), outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-60, cy-30, cx+28, cy+46), radius=6*S,
                        fill=tint(theme, 0.28), outline=OUTLINE, width=ow)
    # 卷宗前片＋斜向封條
    d.rounded_rectangle(R(cx-60, cy-18, cx+28, cy+46), radius=6*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.polygon(R(cx-52, cy+30, cx+10, cy-10, cx+18, cy+2, cx-44, cy+42),
              fill='white', outline=OUTLINE, width=3*S)
    # 焦點細節：金框放大鏡
    mx, my, mr = cx+40, cy-14, 20
    d.line(R(mx+14, my+14, mx+30, my+32), fill=OUTLINE, width=ow+3*S)
    d.ellipse(R(mx-mr, my-mr, mx+mr, my+mr), fill='white', outline=GOLD, width=7*S)
    d.ellipse(R(mx-mr-3, my-mr-3, mx+mr+3, my+mr+3), outline=OUTLINE, width=3*S)
    d.arc(R(mx-11, my-11, mx+5, my+5), 180, 270, fill=tint(theme, 0.55), width=3*S)

def illu_presidentbell(d, R, S, cx, cy, theme):
    """議長搖鈴＋議事槌座（議會議長／議事主持）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -42, 3, GOLD), (66, -48, 3, tint(theme, 0.5)),
                         (72, 30, 3, theme)))
    d.ellipse(R(cx-60, cy+46, cx+60, cy+58), fill=tint(theme, 0.18))
    # 後層：講台桌面（兩層分層）
    d.rounded_rectangle(R(cx-64, cy+28, cx+64, cy+48), radius=6*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-50, cy+18, cx+50, cy+30), radius=4*S,
                        fill=theme, outline=OUTLINE, width=4*S)
    # 鈴身（金色焦點）
    d.chord(R(cx-34, cy-40, cx+34, cy+34), 180, 360, fill=GOLD, outline=OUTLINE, width=ow)
    d.polygon(R(cx-34, cy-3, cx+34, cy-3, cx+40, cy+18, cx-40, cy+18),
              fill=GOLD, outline=OUTLINE, width=ow)
    # 鈴口飾帶＋高光
    d.rounded_rectangle(R(cx-42, cy+10, cx+42, cy+20), radius=4*S,
                        fill='white', outline=OUTLINE, width=3*S)
    d.arc(R(cx-22, cy-30, cx+6, cy-2), 200, 260, fill='white', width=4*S)
    # 握柄（木柄，主題色）
    d.rounded_rectangle(R(cx-7, cy-56, cx+7, cy-38), radius=5*S,
                        fill=theme, outline=OUTLINE, width=4*S)


def illu_healthcard(d, R, S, cx, cy, theme):
    """健保卡＋持平天平（法定健保附加保費／保費預估）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-30, -56, 3, tint(theme, 0.5)),
                         (74, 30, 3, theme)))
    d.ellipse(R(cx-62, cy+48, cx+30, cy+58), fill=tint(theme, 0.18))
    # 後層：第二張卡（分層表達厚度）
    d.rounded_rectangle(R(cx-50, cy-30, cx+22, cy+24), radius=8*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 前層：健保卡本體
    d.rounded_rectangle(R(cx-62, cy-14, cx+18, cy+44), radius=8*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-52, cy-2, cx-30, cy+14), radius=3*S,
                        fill=GOLD, outline=OUTLINE, width=3*S)
    for yy in (cy+24, cy+33):
        d.line(R(cx-52, yy, cx+4, yy), fill='white', width=3*S)
    # 白色十字（醫療）
    d.rectangle(R(cx-6, cy-6, cx+2, cy+14), fill='white')
    d.rectangle(R(cx-12, cy, cx+8, cy+8), fill='white')
    # 焦點細節：金色持平天平（保費預估不變）
    px, py = cx+46, cy-34
    d.line(R(px, py-14, px, py+40), fill=OUTLINE, width=ow)
    d.line(R(px-20, py, px+20, py), fill=OUTLINE, width=ow)
    for dx in (-20, 20):
        d.line(R(px+dx, py, px+dx, py+14), fill=OUTLINE, width=3*S)
        d.chord(R(px+dx-12, py+4, px+dx+12, py+24), 0, 180, fill=GOLD, outline=OUTLINE, width=4*S)
    d.ellipse(R(px-6, py-20, px+6, py-8), fill=GOLD, outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(px-18, py+38, px+18, py+48), radius=4*S,
                        fill=tint(theme, 0.45), outline=OUTLINE, width=4*S)


def illu_sodacan(d, R, S, cx, cy, theme):
    """汽水罐＋方糖＋稅額標籤（含糖飲料稅）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -40, 3, theme), (-36, -56, 3, GOLD),
                         (74, 40, 3, tint(theme, 0.5))))
    d.ellipse(R(cx-58, cy+48, cx+50, cy+58), fill=tint(theme, 0.18))
    # 罐身
    d.rounded_rectangle(R(cx-46, cy-38, cx+4, cy+50), radius=12*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-40, cy-48, cx-2, cy-34), radius=6*S,
                        fill='white', outline=OUTLINE, width=4*S)
    d.line(R(cx-26, cy-44, cx-14, cy-44), fill=OUTLINE, width=3*S)
    # 罐身白色腰帶＋高光
    d.rectangle(R(cx-43, cy-2, cx+1, cy+14), fill='white')
    d.rounded_rectangle(R(cx-38, cy-30, cx-32, cy-10), radius=3*S, fill=tint(theme, 0.5))
    # 方糖兩顆（白色，前景）
    for (x0, y0) in ((cx+10, cy+24), (cx+38, cy+30)):
        d.rounded_rectangle(R(x0, y0, x0+22, y0+20), radius=4*S,
                            fill='white', outline=OUTLINE, width=4*S)
        d.line(R(x0+5, y0+6, x0+9, y0+6), fill=tint(theme, 0.45), width=3*S)
    # 焦點細節：金色稅額吊牌
    tx, ty = cx+34, cy-30
    d.line(R(cx+4, cy-26, tx-14, ty-2), fill=OUTLINE, width=3*S)
    d.polygon(R(tx-16, ty-14, tx+30, ty-14, tx+30, ty+14, tx-16, ty+14, tx-26, ty),
              fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(tx-18, ty-4, tx-10, ty+4), fill='white', outline=OUTLINE, width=2*S)
    d.line(R(tx-2, ty-5, tx+22, ty-5), fill=OUTLINE, width=3*S)
    d.line(R(tx-2, ty+5, tx+16, ty+5), fill=OUTLINE, width=3*S)


def illu_pipeline(d, R, S, cx, cy, theme):
    """海底管線斷裂＋氣泡（管線破壞／北溪案）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -46, 3, GOLD), (60, -54, 3, tint(theme, 0.5)),
                         (74, 40, 3, theme)))
    # 海床
    d.rounded_rectangle(R(cx-78, cy+38, cx+78, cy+58), radius=9*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 左右兩段管線（中間斷開）
    d.rounded_rectangle(R(cx-78, cy+6, cx-12, cy+34), radius=10*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx+14, cy+6, cx+78, cy+34), radius=10*S,
                        fill=theme, outline=OUTLINE, width=ow)
    for x0 in (cx-50, cx+42):
        d.line(R(x0, cy+6, x0, cy+34), fill=shade(theme, 0.72), width=4*S)
    for x0 in (cx-70, cx+24):
        d.rounded_rectangle(R(x0, cy+12, x0+18, cy+17), radius=2*S, fill=tint(theme, 0.5))
    # 焦點細節：斷口的金色爆裂星
    d.polygon(R(*star_pts(cx+1, cy+20, 24, 11, n=7)), fill=GOLD, outline=OUTLINE, width=4*S)
    # 焦點細節：從斷口冒出的氣泡（奇數三顆，金白交錯）
    for (dx, dy, r, col) in ((-6, -14, 8, 'white'), (6, -34, 7, 'white'), (-4, -51, 6, 'white')):
        d.ellipse(R(cx+dx-r, cy+dy-r, cx+dx+r, cy+dy+r), fill=col, outline=OUTLINE, width=3*S)


def illu_medhelmet(d, R, S, cx, cy, theme):
    """鋼盔＋醫療十字＋放大鏡（軍中調查／衛勤部隊）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -38, 3, GOLD), (-40, -56, 3, tint(theme, 0.5)),
                         (74, -20, 3, theme)))
    d.ellipse(R(cx-66, cy+48, cx+30, cy+58), fill=tint(theme, 0.18))
    # 鋼盔：圓頂＋帽緣
    d.chord(R(cx-62, cy-46, cx+26, cy+42), 180, 360, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-70, cy-4, cx+34, cy+10), radius=7*S,
                        fill=shade(theme, 0.85), outline=OUTLINE, width=ow)
    # 白底紅十字標章
    d.ellipse(R(cx-34, cy-38, cx-2, cy-6), fill='white', outline=OUTLINE, width=3*S)
    d.rectangle(R(cx-21, cy-32, cx-15, cy-12), fill='#C0392B')
    d.rectangle(R(cx-28, cy-25, cx-8, cy-19), fill='#C0392B')
    # 焦點細節：金框放大鏡（調查中）
    mx, my, mr = cx+46, cy+12, 20
    d.line(R(mx+12, my+14, mx+28, my+32), fill=OUTLINE, width=8*S)
    d.ellipse(R(mx-mr, my-mr, mx+mr, my+mr), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(mx-12, my-12, mx+12, my+12), fill='white', outline=OUTLINE, width=3*S)
    d.arc(R(mx-8, my-8, mx+6, my+6), 190, 260, fill=tint(theme, 0.5), width=3*S)

def illu_heatingbill(d, R, S, cx, cy, theme):
    """暖氣片＋瓦斯火焰＋上升箭頭（瓦斯費／暖氣成本調漲）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -42, 3, GOLD), (-34, -56, 3, tint(theme, 0.5)),
                         (74, 40, 3, theme)))
    d.ellipse(R(cx-62, cy+48, cx+30, cy+58), fill=tint(theme, 0.18))
    # 支腳（後層）
    for dx in (-50, 2):
        d.line(R(cx+dx, cy+40, cx+dx, cy+52), fill=OUTLINE, width=ow)
    # 暖氣片：白色外框＋四片主題色鰭片
    d.rounded_rectangle(R(cx-62, cy-34, cx+14, cy+44), radius=10*S,
                        fill='white', outline=OUTLINE, width=ow)
    for k in range(4):
        x0 = cx - 54 + k*17
        d.rounded_rectangle(R(x0, cy-24, x0+11, cy+34), radius=5*S,
                            fill=theme if k % 2 == 0 else tint(theme, 0.45))
    # 調節閥
    d.rounded_rectangle(R(cx+14, cy+20, cx+26, cy+30), radius=3*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=3*S)
    # 前景：瓦斯火焰（主題色外焰＋金色內焰）
    fx, fy = cx+48, cy+28
    d.polygon(R(fx, fy-30, fx+16, fy-6, fx+14, fy+10, fx, fy+18, fx-14, fy+10, fx-16, fy-6),
              fill=theme, outline=OUTLINE, width=4*S)
    d.polygon(R(fx, fy-12, fx+8, fy+2, fx+6, fy+10, fx, fy+13, fx-6, fy+10, fx-8, fy+2),
              fill=GOLD)
    # 焦點細節：金色圓徽章＋上升箭頭（明年費率調漲）
    bx, by, br = cx+48, cy-30, 22
    d.ellipse(R(bx-br, by-br, bx+br, by+br), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(bx, by+11, bx, by-7), fill=OUTLINE, width=5*S)
    d.polygon(R(bx-9, by-3, bx, by-14, bx+9, by-3), fill=OUTLINE)


def illu_apartmentkeys(d, R, S, cx, cy, theme):
    """公寓大樓＋金鑰匙（住宅收歸公有／租屋政策）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (28, -54, 3, tint(theme, 0.5)),
                         (74, 40, 3, theme)))
    d.ellipse(R(cx-64, cy+48, cx+40, cy+58), fill=tint(theme, 0.18))
    # 後層：矮樓
    d.rounded_rectangle(R(cx-14, cy-18, cx+26, cy+50), radius=5*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 前層：主樓
    d.rounded_rectangle(R(cx-64, cy-46, cx-6, cy+50), radius=5*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-68, cy-54, cx-2, cy-42), radius=4*S,
                        fill=shade(theme, 0.80), outline=OUTLINE, width=4*S)
    # 窗格（3 欄 × 4 列，白色）＋大門
    for row in range(4):
        for col in range(3):
            x0 = cx - 56 + col*16
            y0 = cy - 34 + row*16
            d.rounded_rectangle(R(x0, y0, x0+10, y0+10), radius=2*S, fill='white')
    d.rounded_rectangle(R(cx-42, cy+32, cx-28, cy+50), radius=3*S,
                        fill=GOLD, outline=OUTLINE, width=3*S)
    for y0 in (cy-6, cy+12):
        d.rounded_rectangle(R(cx-6, y0, cx+18, y0+8), radius=2*S, fill='white')
    # 焦點細節：金鑰匙（環＋桿＋齒）
    kx, ky = cx+52, cy-24
    d.line(R(kx, ky+16, kx, ky+64), fill=OUTLINE, width=9*S)
    d.line(R(kx, ky+16, kx, ky+64), fill=GOLD, width=4*S)
    for yy in (ky+50, ky+60):
        d.rounded_rectangle(R(kx, yy-4, kx+12, yy+4), radius=2*S,
                            fill=GOLD, outline=OUTLINE, width=3*S)
    d.ellipse(R(kx-18, ky-18, kx+18, ky+18), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(kx-7, ky-7, kx+7, ky+7), fill='white', outline=OUTLINE, width=3*S)


def illu_paycheckfreeze(d, R, S, cx, cy, theme):
    """薪資單＋雪花徽章（凍薪／零調薪）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -40, 3, theme), (-36, -56, 3, GOLD),
                         (74, 40, 3, tint(theme, 0.5))))
    d.ellipse(R(cx-60, cy+48, cx+44, cy+58), fill=tint(theme, 0.18))
    # 後層：第二張薪資單
    d.rounded_rectangle(R(cx-46, cy-50, cx+18, cy+34), radius=6*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 前層：薪資單本體
    d.rounded_rectangle(R(cx-60, cy-36, cx+6, cy+48), radius=6*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-60, cy-36, cx+6, cy-20), radius=6*S,
                        fill=theme, outline=OUTLINE, width=ow)
    for i, w in enumerate((42, 30, 38)):
        yy = cy-6 + i*12
        d.line(R(cx-50, yy, cx-50+w, yy), fill=tint(theme, 0.45), width=4*S)
    # 金額列：持平的橫線（沒有上升）
    d.rounded_rectangle(R(cx-50, cy+30, cx-4, cy+40), radius=3*S,
                        fill=tint(theme, 0.60), outline=OUTLINE, width=3*S)
    # 焦點細節：金色圓徽章＋六芒雪花
    bx, by, br = cx+44, cy-8, 28
    d.ellipse(R(bx-br, by-br, bx+br, by+br), fill=GOLD, outline=OUTLINE, width=ow)
    for ang in (90, 30, -30):
        a = math.radians(ang)
        dx, dy = 17*math.cos(a), 17*math.sin(a)
        d.line(R(bx-dx, by-dy, bx+dx, by+dy), fill=OUTLINE, width=4*S)
    for ang in range(0, 360, 60):
        a = math.radians(ang + 90)
        px, py = bx + 11*math.cos(a), by + 11*math.sin(a)
        d.ellipse(R(px-3, py-3, px+3, py+3), fill='white', outline=OUTLINE, width=2*S)
    d.ellipse(R(bx-4, by-4, bx+4, by+4), fill='white', outline=OUTLINE, width=2*S)


def illu_hourglass(d, R, S, cx, cy, theme):
    """沙漏＋愛心徽章（退休年資／育兒照護期間採計）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -40, 3, GOLD), (-46, -56, 3, tint(theme, 0.5)),
                         (74, 40, 3, theme)))
    d.ellipse(R(cx-58, cy+48, cx+34, cy+58), fill=tint(theme, 0.18))
    # 玻璃（白）：上下兩個三角瓶身
    d.polygon(R(cx-42, cy-40, cx+14, cy-40, cx-10, cy+2, cx-18, cy+2),
              fill='white', outline=OUTLINE, width=ow)
    d.polygon(R(cx-18, cy+2, cx-10, cy+2, cx+14, cy+44, cx-42, cy+44),
              fill='white', outline=OUTLINE, width=ow)
    # 金沙：上方剩一點、下方堆積＋中間沙流
    d.polygon(R(cx-26, cy-14, cx-2, cy-14, cx-12, cy-2, cx-16, cy-2), fill=GOLD)
    d.polygon(R(cx-14, cy+22, cx+6, cy+40, cx-34, cy+40), fill=GOLD)
    d.line(R(cx-14, cy+2, cx-14, cy+24), fill=GOLD_D, width=3*S)
    # 上下木座（主題色）
    for y0 in (cy-52, cy+42):
        d.rounded_rectangle(R(cx-54, y0, cx+26, y0+12), radius=5*S,
                            fill=theme, outline=OUTLINE, width=ow)
    # 焦點細節：白底愛心徽章（育兒與照護）
    hx, hy, hr = cx+52, cy-4, 24
    d.ellipse(R(hx-hr, hy-hr, hx+hr, hy+hr), fill='white', outline=OUTLINE, width=ow)
    d.ellipse(R(hx-13, hy-11, hx+1, hy+3), fill=theme)
    d.ellipse(R(hx-1, hy-11, hx+13, hy+3), fill=theme)
    d.polygon(R(hx-13, hy-3, hx+13, hy-3, hx, hy+13), fill=theme)


def illu_taxcalendar(d, R, S, cx, cy, theme):
    """日曆頁＋菸盒完稅標籤（稅法生效日出錯／菸稅）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (70, -50, 3, tint(theme, 0.5)),
                         (-70, 40, 3, theme)))
    d.ellipse(R(cx-62, cy+48, cx+56, cy+58), fill=tint(theme, 0.18))
    # 後層：日曆
    d.rounded_rectangle(R(cx-64, cy-40, cx+14, cy+46), radius=8*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-64, cy-40, cx+14, cy-20), radius=8*S,
                        fill=theme, outline=OUTLINE, width=ow)
    for x0 in (cx-44, cx-6):
        d.rounded_rectangle(R(x0-3, cy-50, x0+3, cy-32), radius=3*S, fill=OUTLINE)
    # 日期格（3×3），其中一格以金色標出提前的生效日
    for row in range(3):
        for col in range(3):
            x0 = cx - 54 + col*22
            y0 = cy - 12 + row*18
            hi = (row, col) == (1, 1)
            d.rounded_rectangle(R(x0, y0, x0+14, y0+11), radius=2*S,
                                fill=GOLD if hi else tint(theme, 0.30),
                                outline=OUTLINE if hi else None, width=2*S)
    # 前景：菸盒＋金色完稅標籤（焦點細節）
    px0, py0 = cx+18, cy-16
    d.rounded_rectangle(R(px0, py0, px0+44, py0+62), radius=5*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(px0, py0, px0+44, py0+16), radius=5*S,
                        fill='white', outline=OUTLINE, width=4*S)
    d.rounded_rectangle(R(px0+10, py0-6, px0+34, py0+24), radius=3*S,
                        fill=GOLD, outline=OUTLINE, width=3*S)
    d.line(R(px0+16, py0+4, px0+28, py0+4), fill=OUTLINE, width=2*S)
    d.line(R(px0+16, py0+12, px0+28, py0+12), fill=OUTLINE, width=2*S)
    d.rounded_rectangle(R(px0+8, py0+34, px0+36, py0+44), radius=3*S, fill=tint(theme, 0.5))


def illu_investchip(d, R, S, cx, cy, theme):
    """AI 晶片＋金幣堆＋上升箭頭（投資承諾／產業 AI）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -46, 3, GOLD), (40, -56, 3, tint(theme, 0.5)),
                         (-72, 40, 3, theme)))
    d.ellipse(R(cx-62, cy+48, cx+62, cy+58), fill=tint(theme, 0.18))
    # 晶片針腳（後層）
    for k in range(4):
        x = cx - 50 + k*14
        d.line(R(x, cy-46, x, cy+26), fill=OUTLINE, width=3*S)
        y = cy - 32 + k*14
        d.line(R(cx-68, y, cx+8, y), fill=OUTLINE, width=3*S)
    # 晶片本體
    d.rounded_rectangle(R(cx-60, cy-38, cx-2, cy+20), radius=8*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-46, cy-24, cx-16, cy+6), radius=4*S,
                        fill='white', outline=OUTLINE, width=3*S)
    d.ellipse(R(cx-36, cy-14, cx-26, cy-4), fill=GOLD)
    # 前景：金幣堆（三枚）
    for i in range(3):
        y0 = cy + 34 - i*12
        d.ellipse(R(cx+10, y0, cx+58, y0+16), fill=GOLD, outline=OUTLINE, width=4*S)
    d.ellipse(R(cx+20, cy+12, cx+48, cy+20), fill=GOLD_HI)
    # 焦點細節：主題色上升箭頭
    d.line(R(cx+34, cy+4, cx+34, cy-34), fill=OUTLINE, width=9*S)
    d.line(R(cx+34, cy+4, cx+34, cy-34), fill=theme, width=4*S)
    d.polygon(R(cx+18, cy-28, cx+34, cy-50, cx+50, cy-28), fill=theme, outline=OUTLINE, width=4*S)


def illu_spinoff(d, R, S, cx, cy, theme):
    """母公司大樓＋分出的四格子公司方塊＋箭頭（企業分拆／改組為子公司）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-74, -46, 3, GOLD), (8, -54, 3, tint(theme, 0.5)),
                         (76, 44, 3, theme)))
    d.ellipse(R(cx-66, cy+46, cx+70, cy+58), fill=tint(theme, 0.18))
    # 母公司：大樓本體＋屋簷
    d.rounded_rectangle(R(cx-68, cy-36, cx-14, cy+50), radius=6*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-72, cy-46, cx-10, cy-32), radius=4*S,
                        fill=theme, outline=OUTLINE, width=4*S)
    for row in range(3):
        for col in range(2):
            x0 = cx - 58 + col*22
            y0 = cy - 22 + row*18
            d.rounded_rectangle(R(x0, y0, x0+12, y0+10), radius=2*S, fill='white')
    d.rounded_rectangle(R(cx-48, cy+34, cx-34, cy+50), radius=3*S,
                        fill='white', outline=OUTLINE, width=3*S)
    # 箭頭：母公司 → 子公司
    d.line(R(cx-6, cy+4, cx+12, cy+4), fill=OUTLINE, width=9*S)
    d.line(R(cx-6, cy+4, cx+12, cy+4), fill=theme, width=4*S)
    d.polygon(R(cx+10, cy-6, cx+22, cy+4, cx+10, cy+14),
              fill=theme, outline=OUTLINE, width=3*S)
    # 四家子公司（2×2），焦點細節：最大那格為金色（Mobility）
    tiles = ((cx+28, cy-34, cx+58, cy+2, GOLD),
             (cx+62, cy-22, cx+78, cy+2, 'white'),
             (cx+28, cy+8, cx+48, cy+30, theme),
             (cx+52, cy+8, cx+78, cy+30, tint(theme, 0.45)))
    for x0, y0, x1, y1, fc in tiles:
        d.rounded_rectangle(R(x0, y0, x1, y1), radius=4*S,
                            fill=fc, outline=OUTLINE, width=4*S)
    # 金格上的小齒輪（汽車零組件）
    gx, gy = cx+43, cy-16
    for ang in range(0, 360, 60):
        a = math.radians(ang)
        d.line(R(gx, gy, gx + 10*math.cos(a), gy + 10*math.sin(a)), fill=OUTLINE, width=4*S)
    d.ellipse(R(gx-7, gy-7, gx+7, gy+7), fill='white', outline=OUTLINE, width=3*S)
    d.ellipse(R(gx-2, gy-2, gx+2, gy+2), fill=OUTLINE)


def illu_clockback(d, R, S, cx, cy, theme):
    """雙鈴鬧鐘＋金色逆時針箭頭（時鐘撥回／夏令冬令時間切換）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-74, -40, 3, GOLD), (60, -52, 3, tint(theme, 0.5)),
                         (-70, 44, 3, theme)))
    ccx, ccy, r = cx-12, cy+2, 42
    d.ellipse(R(ccx-46, cy+48, ccx+46, cy+58), fill=tint(theme, 0.18))
    # 鈴鐺與腳
    for bx in (ccx-30, ccx+30):
        d.ellipse(R(bx-11, ccy-r-10, bx+11, ccy-r+12), fill=theme, outline=OUTLINE, width=4*S)
    d.line(R(ccx-26, ccy+r-6, ccx-34, ccy+r+8), fill=OUTLINE, width=6*S)
    d.line(R(ccx+26, ccy+r-6, ccx+34, ccy+r+8), fill=OUTLINE, width=6*S)
    # 鐘體＋錶面
    d.ellipse(R(ccx-r, ccy-r, ccx+r, ccy+r), fill=theme, outline=OUTLINE, width=ow)
    d.ellipse(R(ccx-r+9, ccy-r+9, ccx+r-9, ccy+r-9), fill='white', outline=OUTLINE, width=3*S)
    for ang in range(0, 360, 90):
        a = math.radians(ang)
        d.ellipse(R(ccx+26*math.cos(a)-2.5, ccy+26*math.sin(a)-2.5,
                    ccx+26*math.cos(a)+2.5, ccy+26*math.sin(a)+2.5), fill=tint(theme, 0.6))
    # 指針：分針指 12、時針指 2
    d.line(R(ccx, ccy, ccx, ccy-24), fill=OUTLINE, width=4*S)
    a = math.radians(-30)
    d.line(R(ccx, ccy, ccx+16*math.cos(a), ccy+16*math.sin(a)), fill=OUTLINE, width=5*S)
    d.ellipse(R(ccx-4, ccy-4, ccx+4, ccy+4), fill=GOLD, outline=OUTLINE, width=2*S)
    # 焦點細節：金色逆時針弧形箭頭（撥回一小時）
    ar = 60
    d.arc(R(ccx-ar, ccy-ar, ccx+ar, ccy+ar), start=335, end=50, fill=OUTLINE, width=10*S)
    d.arc(R(ccx-ar, ccy-ar, ccx+ar, ccy+ar), start=337, end=48, fill=GOLD, width=5*S)
    th = math.radians(335)
    px, py = ccx + ar*math.cos(th), ccy + ar*math.sin(th)
    tx, ty = math.sin(th), -math.cos(th)
    nx, ny = math.cos(th), math.sin(th)
    d.polygon(R(px+16*tx, py+16*ty, px+10*nx, py+10*ny, px-10*nx, py-10*ny),
              fill=GOLD, outline=OUTLINE, width=3*S)


def illu_parcelfee(d, R, S, cx, cy, theme):
    """紙箱包裹＋金色價格吊牌（進口包裹手續費／新收費上路）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-20, -56, 3, tint(theme, 0.5)),
                         (72, 34, 3, theme)))
    d.ellipse(R(cx-64, cy+46, cx+30, cy+58), fill=tint(theme, 0.18))
    # 箱體：正面＋頂蓋（分層表達深度、無透視）
    d.polygon(R(cx-58, cy-14, cx-40, cy-32, cx+24, cy-32, cx+6, cy-14),
              fill=tint(theme, 0.45), outline=OUTLINE, width=ow)
    d.polygon(R(cx+6, cy-14, cx+24, cy-32, cx+24, cy+30, cx+6, cy+48),
              fill=shade(theme, 0.82), outline=OUTLINE, width=ow)
    d.rectangle(R(cx-58, cy-14, cx+6, cy+48), fill=theme, outline=OUTLINE, width=ow)
    # 封箱膠帶（白）
    d.polygon(R(cx-34, cy-14, cx-20, cy-32, cx-10, cy-32, cx-24, cy-14),
              fill='white', outline=OUTLINE, width=3*S)
    d.rectangle(R(cx-34, cy-14, cx-24, cy+48), fill='white', outline=OUTLINE, width=3*S)
    # 箱面白色標籤
    d.rounded_rectangle(R(cx-16, cy+20, cx-2, cy+36), radius=2*S, fill='white',
                        outline=OUTLINE, width=3*S)
    # 焦點細節：吊在箱角的金色價格吊牌（€）
    d.line(R(cx+24, cy-30, cx+42, cy-18), fill=OUTLINE, width=3*S)
    tag = [(36, -22), (70, -2), (56, 22), (22, 2)]
    d.polygon(R(*[v for (dx, dy) in tag for v in (cx+dx, cy+dy)]),
              fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(cx+33, cy-15, cx+41, cy-7), fill='white', outline=OUTLINE, width=2*S)
    # 吊牌上的 € 符號（幾何繪製）
    ex, ey = cx+50, cy+5
    d.arc(R(ex-9, ey-9, ex+9, ey+9), start=45, end=315, fill=OUTLINE, width=4*S)
    d.line(R(ex-12, ey-3, ex+3, ey-3), fill=OUTLINE, width=3*S)
    d.line(R(ex-12, ey+3, ex+3, ey+3), fill=OUTLINE, width=3*S)

def illu_flagsjapan(d, R, S, cx, cy, theme):
    """德國與日本雙旗（總理訪日／德日聯合聲明）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -6, 3, theme), (0, -56, 3, GOLD), (70, -6, 3, theme)))
    d.ellipse(R(cx-48, cy+48, cx+48, cy+60), fill=tint(theme, 0.18))
    for px, fx1, fx2, jp in ((-14, -66, -14, False), (14, 14, 66, True)):
        x1, x2, y1, y2 = cx+fx1, cx+fx2, cy-50, cy-14
        if jp:
            # 日本：白底紅日
            d.rectangle(R(x1, y1, x2, y2), fill='#FFFFFF')
            mx, my, r = (x1+x2)/2, (y1+y2)/2, 10
            d.ellipse(R(mx-r, my-r, mx+r, my+r), fill='#C0392B')
        else:
            h3 = (y2-y1)/3
            for i, c in enumerate(('#374151', '#C0392B', '#E8B70A')):
                d.rectangle(R(x1, y1+i*h3, x2, y1+(i+1)*h3), fill=c)
        d.rectangle(R(x1, y1, x2, y2), outline=OUTLINE, width=ow)
        d.line(R(cx+px, y1, cx+px, cy+50), fill=OUTLINE, width=ow)
        d.ellipse(R(cx+px-5, cy-58, cx+px+5, cy-48), fill=GOLD, outline=OUTLINE, width=3*S)
        d.ellipse(R(cx+px-8, cy+46, cx+px+8, cy+56), fill=OUTLINE)
    # 焦點細節：兩旗之間的金星
    d.polygon(R(*star_pts(cx, cy+14, 10, 4)), fill=GOLD, outline=OUTLINE)

def illu_nuclearbarrel(d, R, S, cx, cy, theme):
    """地層剖面＋深埋的金色核廢料桶（最終處置場選址）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -50, 3, GOLD), (14, -55, 3, tint(theme, 0.5)),
                         (72, -50, 3, theme)))
    # 三層地層（由淺到深，同色系分層）
    x1, x2 = cx-70, cx+70
    layers = ((-40, -18, tint(theme, 0.25)), (-18, 14, tint(theme, 0.5)),
              (14, 52, theme))
    for k, (t, b, col) in enumerate(layers):
        d.rounded_rectangle(R(x1, cy+t, x2, cy+b), radius=10*S, fill=col,
                            corners=(k == 0, k == 0, k == 2, k == 2))
    d.rounded_rectangle(R(x1, cy-40, x2, cy+52), radius=10*S, outline=OUTLINE, width=ow)
    for (t, _, _) in layers[1:]:
        d.line(R(x1+3, cy+t, x2-3, cy+t), fill=OUTLINE, width=3*S)
    # 豎井（白）
    d.rectangle(R(cx-5, cy-40, cx+5, cy+4), fill='white', outline=OUTLINE, width=3*S)
    # 焦點細節：深層的金色桶＋輻射標誌
    bx, by = cx, cy+26
    d.rounded_rectangle(R(bx-27, by-22, bx+27, by+22), radius=6*S, fill=GOLD,
                        outline=OUTLINE, width=ow)
    d.ellipse(R(bx-17, by-17, bx+17, by+17), fill=GOLD_HI, outline=OUTLINE, width=3*S)
    for a0 in (-90, 30, 150):
        d.pieslice(R(bx-14, by-14, bx+14, by+14), start=a0-30, end=a0+30, fill=OUTLINE)
    d.ellipse(R(bx-4, by-4, bx+4, by+4), fill=GOLD_HI, outline=OUTLINE, width=2*S)

def illu_barometer(d, R, S, cx, cy, theme):
    """半圓景氣儀表＋指針上揚＋金色上升箭頭（景氣指標／信心回升）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-40, -56, 3, tint(theme, 0.5)),
                         (72, 40, 3, theme)))
    d.ellipse(R(cx-62, cy+42, cx+50, cy+54), fill=tint(theme, 0.18))
    gx, gy, r = cx-6, cy+30, 54
    # 錶盤（半圓）：三段刻度色帶
    d.pieslice(R(gx-r, gy-r, gx+r, gy+r), start=180, end=360, fill='white',
               outline=OUTLINE, width=ow)
    for (a0, a1, col) in ((180, 240, tint(theme, 0.3)), (240, 300, tint(theme, 0.6)),
                          (300, 360, theme)):
        d.arc(R(gx-r+8, gy-r+8, gx+r-8, gy+r-8), start=a0, end=a1, fill=col, width=10*S)
    d.line(R(gx-r, gy, gx+r, gy), fill=OUTLINE, width=ow)
    # 指針：指向右上（約 315°）
    a = math.radians(-40)
    d.line(R(gx, gy, gx+38*math.cos(a), gy+38*math.sin(a)), fill=OUTLINE, width=5*S)
    d.ellipse(R(gx-7, gy-7, gx+7, gy+7), fill=GOLD, outline=OUTLINE, width=3*S)
    # 焦點細節：金色上升箭頭
    ax, ay = cx+56, cy-14
    d.line(R(ax, ay+30, ax, ay-6), fill=OUTLINE, width=10*S)
    d.line(R(ax, ay+28, ax, ay-4), fill=GOLD, width=5*S)
    d.polygon(R(ax-12, ay-2, ax+12, ay-2, ax, ay-22), fill=GOLD, outline=OUTLINE, width=3*S)

def illu_airplane(d, R, S, cx, cy, theme):
    """側面客機＋金色時鐘（班機延誤／航空乘客權利 EU261）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-24, -54, 3, tint(theme, 0.5)),
                         (72, 30, 3, theme)))
    d.ellipse(R(cx-60, cy+46, cx+36, cy+56), fill=tint(theme, 0.18))
    # 垂直尾翼（先畫，讓機身壓在上面）
    d.polygon(R(cx-64, cy-12, cx-72, cy-46, cx-56, cy-46, cx-38, cy-12),
              fill=theme, outline=OUTLINE, width=ow)
    # 水平尾翼
    d.polygon(R(cx-60, cy, cx-74, cy+14, cx-62, cy+14, cx-46, cy),
              fill=shade(theme, 0.8), outline=OUTLINE, width=4*S)
    # 機身（白色，右側圓鼻）
    d.rounded_rectangle(R(cx-70, cy-16, cx+54, cy+12), radius=14*S,
                        fill='white', outline=OUTLINE, width=ow)
    # 主題色腰線
    d.line(R(cx-58, cy+3, cx+40, cy+3), fill=theme, width=5*S)
    # 客艙窗：五扇（奇數韻律）
    for i in range(5):
        wx = cx-40 + i*13
        d.rounded_rectangle(R(wx, cy-9, wx+7, cy-3), radius=2*S, fill=tint(theme, 0.55))
    # 駕駛艙窗
    d.polygon(R(cx+36, cy-10, cx+46, cy-10, cx+50, cy-4, cx+36, cy-4), fill=theme)
    # 主翼（近側，壓在機身上）
    d.polygon(R(cx-12, cy+4, cx-38, cy+40, cx-22, cy+40, cx+14, cy+4),
              fill=theme, outline=OUTLINE, width=ow)
    # 焦點細節：金色時鐘，時針指 3（三小時門檻）
    kx, ky, kr = cx+50, cy-32, 21
    d.ellipse(R(kx-kr, ky-kr, kx+kr, ky+kr), fill=GOLD, outline=OUTLINE, width=ow)
    d.arc(R(kx-kr+4, ky-kr+4, kx+kr-4, ky+kr-4), start=195, end=250, fill=GOLD_HI, width=3*S)
    d.line(R(kx, ky, kx, ky-13), fill=OUTLINE, width=4*S)
    d.line(R(kx, ky, kx+11, ky), fill=OUTLINE, width=4*S)
    d.ellipse(R(kx-3, ky-3, kx+3, ky+3), fill=OUTLINE)

def illu_boardingpass(d, R, S, cx, cy, theme):
    """登機證＋金色歐盟星環徽章（適用範圍／歐盟規範）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -48, 3, GOLD), (60, -52, 3, tint(theme, 0.5)),
                         (-74, 40, 3, theme)))
    d.ellipse(R(cx-62, cy+44, cx+40, cy+54), fill=tint(theme, 0.18))
    # 票身＋票頭
    d.rounded_rectangle(R(cx-70, cy-38, cx+36, cy+36), radius=9*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-68, cy-36, cx+34, cy-16), radius=7*S, fill=theme)
    d.rectangle(R(cx-68, cy-24, cx+34, cy-16), fill=theme)
    d.line(R(cx-70, cy-16, cx+36, cy-16), fill=OUTLINE, width=3*S)
    # 票頭上的小飛機
    d.polygon(R(cx-58, cy-26, cx-38, cy-26, cx-34, cy-23, cx-38, cy-20, cx-58, cy-20),
              fill='white')
    d.polygon(R(cx-50, cy-23, cx-44, cy-33, cx-40, cy-33, cx-42, cy-23), fill='white')
    # 票面資訊列＋撕線
    for dy, w in ((-4, 52), (8, 38), (20, 46)):
        d.line(R(cx-58, cy+dy, cx-58+w, cy+dy), fill=tint(theme, 0.45), width=4*S)
    for yy in range(-10, 32, 9):
        d.line(R(cx+8, cy+yy, cx+8, cy+yy+4), fill=tint(theme, 0.6), width=3*S)
    # 焦點細節：歐盟星環徽章
    bx, by, br = cx+46, cy+20, 26
    d.ellipse(R(bx-br, by-br, bx+br, by+br), fill=theme, outline=OUTLINE, width=ow)
    for k in range(12):
        a = math.radians(k*30)
        sx, sy = bx + 14*math.cos(a), by + 14*math.sin(a)
        d.ellipse(R(sx-2.6, sy-2.6, sx+2.6, sy+2.6), fill=GOLD)

def illu_onlineregister(d, R, S, cx, cy, theme):
    """筆電螢幕上的房子＋金色勾選章（線上住址登記／數位行政）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -40, 3, GOLD), (-66, 30, 3, tint(theme, 0.5)),
                         (70, 40, 3, theme)))
    d.ellipse(R(cx-66, cy+40, cx+42, cy+52), fill=tint(theme, 0.18))
    # 筆電：螢幕（主題色外框＋白色畫面）＋底座
    d.rounded_rectangle(R(cx-58, cy-44, cx+30, cy+18), radius=6*S, fill=theme,
                        outline=OUTLINE, width=ow)
    d.rectangle(R(cx-48, cy-34, cx+20, cy+8), fill='white', outline=OUTLINE, width=3*S)
    d.polygon(R(cx-68, cy+18, cx+40, cy+18, cx+46, cy+32, cx-74, cy+32),
              fill=tint(theme, 0.45), outline=OUTLINE, width=ow)
    d.line(R(cx-20, cy+25, cx-8, cy+25), fill=OUTLINE, width=3*S)
    # 畫面中的小房子
    hx, hy = cx-14, cy-6
    d.polygon(R(hx-18, hy-4, hx, hy-22, hx+18, hy-4), fill=tint(theme, 0.6),
              outline=OUTLINE, width=3*S)
    d.rectangle(R(hx-13, hy-4, hx+13, hy+12), fill=tint(theme, 0.25), outline=OUTLINE, width=3*S)
    d.rectangle(R(hx-4, hy+2, hx+4, hy+12), fill=theme, outline=OUTLINE, width=2*S)
    # 焦點細節：金色勾選章
    bx, by, r = cx+44, cy-30, 17
    d.ellipse(R(bx-r, by-r, bx+r, by+r), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(bx-8, by+1, bx-2, by+7, bx+9, by-6), fill=OUTLINE, width=4*S, joint='curve')

def illu_bearing(d, R, S, cx, cy, theme):
    """滾珠軸承＋金色下降箭頭（汽車供應商／零組件產業縮編）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -46, 3, GOLD), (-74, 40, 3, tint(theme, 0.5)),
                         (74, -48, 3, theme)))
    bx, by = cx-14, cy-4
    d.ellipse(R(bx-50, by+46, bx+44, by+56), fill=tint(theme, 0.18))
    # 外環
    d.ellipse(R(bx-46, by-46, bx+46, by+46), fill=theme, outline=OUTLINE, width=ow)
    d.ellipse(R(bx-35, by-35, bx+35, by+35), fill=tint(theme, 0.25), outline=OUTLINE, width=3*S)
    # 滾珠（奇數 7 顆、白色）
    for i in range(7):
        a = math.radians(-90 + i*360/7)
        px, py = bx + 28*math.cos(a), by + 28*math.sin(a)
        d.ellipse(R(px-7, py-7, px+7, py+7), fill='white', outline=OUTLINE, width=3*S)
    # 內環
    d.ellipse(R(bx-19, by-19, bx+19, by+19), fill=tint(theme, 0.55), outline=OUTLINE, width=ow)
    d.ellipse(R(bx-8, by-8, bx+8, by+8), fill='white', outline=OUTLINE, width=3*S)
    # 焦點細節：金色下降箭頭
    ax = cx+58
    d.polygon(R(ax-7, cy-40, ax+7, cy-40, ax+7, cy+14, ax+16, cy+14, ax, cy+36,
                ax-16, cy+14, ax-7, cy+14), fill=GOLD, outline=OUTLINE, width=4*S)

def illu_steeringwheel(d, R, S, cx, cy, theme):
    """方向盤＋金幣下降箭頭（駕照費用／駕訓改革）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-74, -44, 3, GOLD), (-72, 42, 3, tint(theme, 0.5)),
                         (40, -54, 3, theme)))
    wx, wy = cx-16, cy-4
    d.ellipse(R(wx-50, wy+46, wx+44, wy+56), fill=tint(theme, 0.18))
    # 方向盤外圈（主題色厚環）
    d.ellipse(R(wx-46, wy-46, wx+46, wy+46), fill=theme, outline=OUTLINE, width=ow)
    d.ellipse(R(wx-33, wy-33, wx+33, wy+33), fill='white', outline=OUTLINE, width=ow)
    # 三支輻條
    for (ex, ey) in ((-33, 6), (33, 6), (0, 33)):
        d.line(R(wx, wy+4, wx+ex, wy+ey), fill=OUTLINE, width=11*S)
        d.line(R(wx, wy+4, wx+ex, wy+ey), fill=tint(theme, 0.55), width=5*S)
    d.ellipse(R(wx-13, wy-9, wx+13, wy+17), fill=shade(theme, 0.85), outline=OUTLINE, width=ow)
    # 焦點細節：金幣＋向下小箭頭（費用下降）
    gx, gy, r = cx+52, cy+24, 17
    d.ellipse(R(gx-r, gy-r, gx+r, gy+r), fill=GOLD, outline=OUTLINE, width=ow)
    d.arc(R(gx-8, gy-8, gx+8, gy+8), start=45, end=315, fill=OUTLINE, width=3*S)
    d.line(R(gx-11, gy-2, gx+2, gy-2), fill=OUTLINE, width=2*S)
    d.line(R(gx-11, gy+3, gx+2, gy+3), fill=OUTLINE, width=2*S)
    d.polygon(R(gx-6, cy-46, gx+6, cy-46, gx+6, cy-24, gx+13, cy-24, gx, cy-11,
                gx-13, cy-24, gx-6, cy-24), fill=tint(theme, 0.55), outline=OUTLINE, width=3*S)

def illu_surveyshield(d, R, S, cx, cy, theme):
    """問卷夾板＋金色警示盾牌（暗數調查／組織內部不當行為）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-74, -42, 3, GOLD), (-72, 40, 3, tint(theme, 0.5)),
                         (70, -50, 3, theme)))
    d.ellipse(R(cx-62, cy+46, cx+30, cy+56), fill=tint(theme, 0.18))
    # 夾板本體（主題色）＋白色問卷紙
    d.rounded_rectangle(R(cx-60, cy-42, cx+14, cy+48), radius=8*S, fill=theme,
                        outline=OUTLINE, width=ow)
    d.rectangle(R(cx-50, cy-30, cx+4, cy+40), fill='white', outline=OUTLINE, width=3*S)
    # 夾子
    d.rounded_rectangle(R(cx-36, cy-50, cx-10, cy-36), radius=4*S,
                        fill=tint(theme, 0.55), outline=OUTLINE, width=4*S)
    # 三列勾選框（第一列已勾）
    for i, yy in enumerate((cy-18, cy+2, cy+22)):
        d.rectangle(R(cx-44, yy-6, cx-32, yy+6), fill='white', outline=OUTLINE, width=3*S)
        d.line(R(cx-26, yy, cx-4, yy), fill=tint(theme, 0.45), width=4*S)
        if i == 0:
            d.line(R(cx-42, yy, cx-38, yy+4, cx-33, yy-5), fill=theme, width=3*S, joint='curve')
    # 焦點細節：金色盾牌＋驚嘆號
    sx, sy = cx+42, cy+6
    d.polygon(R(sx-24, sy-26, sx+24, sy-26, sx+24, sy+2, sx, sy+30, sx-24, sy+2),
              fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(sx, sy-16, sx, sy+4), fill=OUTLINE, width=5*S)
    d.ellipse(R(sx-3, sy+10, sx+3, sy+16), fill=OUTLINE)

def illu_fingerscan(d, R, S, cx, cy, theme):
    """EES 自助機＋指紋徽章（生物辨識登記／邊境查驗）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -46, 3, GOLD), (40, -54, 3, tint(theme, 0.5)),
                         (-74, 34, 3, theme)))
    d.ellipse(R(cx-62, cy+46, cx+36, cy+56), fill=tint(theme, 0.18))
    # 機身（主題色）
    d.rounded_rectangle(R(cx-62, cy-48, cx+26, cy+46), radius=12*S,
                        fill=theme, outline=OUTLINE, width=ow)
    # 螢幕：護照頁＋大頭照
    d.rounded_rectangle(R(cx-50, cy-38, cx+14, cy-4), radius=6*S,
                        fill='white', outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-42, cy-31, cx-24, cy-11), radius=3*S, fill=tint(theme, 0.3))
    d.ellipse(R(cx-37, cy-28, cx-29, cy-20), fill=theme)
    for dy, w in ((-27, 26), (-19, 18)):
        d.line(R(cx-16, cy+dy, cx-16+w, cy+dy), fill='#9CA3AF', width=4*S)
    # 指紋玻璃板＋金色掃描線
    d.rounded_rectangle(R(cx-44, cy+6, cx+8, cy+34), radius=6*S,
                        fill=tint(theme, 0.25), outline=OUTLINE, width=3*S)
    d.line(R(cx-40, cy+20, cx+4, cy+20), fill=GOLD, width=4*S)
    # 焦點細節：白底指紋徽章
    fx, fy, fr = cx+50, cy+8, 26
    d.ellipse(R(fx-fr, fy-fr, fx+fr, fy+fr), fill='white', outline=OUTLINE, width=ow)
    for ry, a0, a1 in ((17, 125, 415), (12, 105, 395), (7, 140, 430)):
        rx = ry*0.72
        d.arc(R(fx-rx, fy-ry, fx+rx, fy+ry), start=a0, end=a1, fill=theme, width=7)
    d.line(R(fx, fy-2, fx, fy+3), fill=theme, width=7)

def illu_webpermit(d, R, S, cx, cy, theme):
    """網頁申請表＋金色沙漏徽章（線上旅行許可／制度延期）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-74, -50, 3, GOLD), (30, -56, 3, tint(theme, 0.5)),
                         (-76, 36, 3, theme)))
    d.ellipse(R(cx-64, cy+46, cx+36, cy+56), fill=tint(theme, 0.18))
    # 瀏覽器視窗＋標題列
    d.rounded_rectangle(R(cx-68, cy-46, cx+32, cy+42), radius=9*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-66, cy-44, cx+30, cy-26), radius=7*S, fill=theme)
    d.rectangle(R(cx-66, cy-33, cx+30, cy-26), fill=theme)
    d.line(R(cx-68, cy-26, cx+32, cy-26), fill=OUTLINE, width=3*S)
    for k in range(3):
        x = cx-56 + k*10
        d.ellipse(R(x-3, cy-38, x+3, cy-32), fill='white')
    # 表單欄位（淡色）＋未啟用的送出鈕
    for dy, w in ((-14, 70), (0, 56), (14, 64)):
        d.rounded_rectangle(R(cx-56, cy+dy-4, cx-56+w, cy+dy+4), radius=3*S,
                            fill=tint(theme, 0.25))
    d.rounded_rectangle(R(cx-56, cy+24, cx-18, cy+34), radius=4*S, fill=tint(theme, 0.5))
    # 焦點細節：白底金色沙漏徽章（尚未開放）
    hx, hy, hr = cx+50, cy+18, 26
    d.ellipse(R(hx-hr, hy-hr, hx+hr, hy+hr), fill='white', outline=OUTLINE, width=ow)
    d.polygon(R(hx-11, hy-13, hx+11, hy-13, hx, hy), fill=GOLD, outline=OUTLINE, width=2*S)
    d.polygon(R(hx, hy, hx+11, hy+13, hx-11, hy+13), fill=GOLD, outline=OUTLINE, width=2*S)
    for y0 in (hy-16, hy+13):
        d.line(R(hx-13, y0+1.5, hx+13, y0+1.5), fill=theme, width=4*S)

def illu_egate(d, R, S, cx, cy, theme):
    """自動通關閘門＋電子護照（EasyPASS／自動查驗通關）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -50, 3, GOLD), (8, -56, 3, tint(theme, 0.5)),
                         (74, -40, 3, theme)))
    d.ellipse(R(cx-72, cy+46, cx+30, cy+56), fill=tint(theme, 0.18))
    # 地面金色箭頭（通行方向）
    d.polygon(R(cx-50, cy+38, cx+2, cy+38, cx+2, cy+32, cx+14, cy+42,
                cx+2, cy+52, cx+2, cy+46, cx-50, cy+46), fill=GOLD)
    # 頂部燈箱
    d.rounded_rectangle(R(cx-70, cy-48, cx+28, cy-32), radius=6*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.line(R(cx-58, cy-40, cx-34, cy-40), fill=tint(theme, 0.6), width=4*S)
    d.ellipse(R(cx+8, cy-45, cx+18, cy-35), fill=theme)
    # 兩側立柱＋半開玻璃門
    for x0 in (cx-66, cx+4):
        d.rounded_rectangle(R(x0, cy-28, x0+20, cy+34), radius=5*S,
                            fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-42, cy-12, cx-28, cy+24), radius=4*S,
                        fill=tint(theme, 0.2), outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-14, cy-12, cx+0, cy+24), radius=4*S,
                        fill=tint(theme, 0.2), outline=OUTLINE, width=3*S)
    # 左柱上的護照讀取器
    d.rounded_rectangle(R(cx-63, cy-18, cx-49, cy-6), radius=2*S, fill=GOLD)
    # 焦點細節：電子護照（金色國徽圓＋晶片標）
    px0, py0, px1, py1 = cx+36, cy-22, cx+76, cy+30
    d.rounded_rectangle(R(px0, py0, px1, py1), radius=6*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.ellipse(R(px0+11, py0+10, px1-11, py0+28), fill=GOLD)
    d.rounded_rectangle(R(px0+12, py1-16, px1-12, py1-8), radius=2*S, outline=GOLD, width=3*S)
    d.line(R(px0+20, py1-12, px1-20, py1-12), fill=GOLD, width=2*S)

def illu_powertaxcut(d, R, S, cx, cy, theme):
    """燈泡＋插頭線＋金色下降箭頭徽章（電力稅調降／電費減輕）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -40, 3, GOLD), (-44, -56, 3, tint(theme, 0.5)),
                         (70, 42, 3, theme)))
    d.ellipse(R(cx-54, cy+46, cx+50, cy+58), fill=tint(theme, 0.18))
    # 後層：燈泡玻璃（淡色）＋內層光暈
    bx, by = cx-14, cy-8
    d.ellipse(R(bx-36, by-44, bx+36, by+28), fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.ellipse(R(bx-20, by-28, bx+20, by+12), fill='white')
    # 燈絲（主題色）
    d.line(R(bx-8, by+20, bx-8, by+2), fill=theme, width=4*S)
    d.line(R(bx+8, by+20, bx+8, by+2), fill=theme, width=4*S)
    d.arc(R(bx-8, by-12, bx+8, by+4), 180, 360, fill=theme, width=4*S)
    d.arc(R(bx-8, by-12, bx+8, by+4), 0, 180, fill=theme, width=4*S)
    # 燈座（兩段分層）
    d.rounded_rectangle(R(bx-18, by+26, bx+18, by+40), radius=3*S,
                        fill=theme, outline=OUTLINE, width=4*S)
    d.rounded_rectangle(R(bx-12, by+40, bx+12, by+50), radius=3*S,
                        fill=tint(theme, 0.55), outline=OUTLINE, width=4*S)
    # 焦點細節：金色圓徽章＋下降箭頭（稅率調降）
    gx, gy, gr = cx+46, cy-16, 24
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(gx, gy-12, gx, gy+8), fill=OUTLINE, width=5*S)
    d.polygon(R(gx-10, gy+4, gx, gy+16, gx+10, gy+4), fill=OUTLINE)

def illu_fixedterm(d, R, S, cx, cy, theme):
    """勞動契約＋金色桌曆（定期契約期限延長）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (64, -52, 3, tint(theme, 0.5)),
                         (-70, 38, 3, theme)))
    d.ellipse(R(cx-60, cy+46, cx+58, cy+58), fill=tint(theme, 0.18))
    # 後層：契約紙
    d.rounded_rectangle(R(cx-62, cy-46, cx+4, cy+46), radius=5*S,
                        fill='white', outline=OUTLINE, width=ow)
    for i, w in enumerate((44, 36, 46, 30)):
        yy = cy-30 + i*13
        d.line(R(cx-52, yy, cx-52+w, yy), fill=tint(theme, 0.45), width=4*S)
    # 簽名線＋簽名
    d.line(R(cx-52, cy+32, cx-10, cy+32), fill=OUTLINE, width=3*S)
    d.line(R(cx-50, cy+26, cx-42, cy+18, cx-36, cy+26, cx-28, cy+18), fill=theme, width=3*S)
    # 前景：桌曆（主題色頂條＋白頁＋格子，焦點為金色格）
    kx0, ky0, kx1, ky1 = cx-6, cy-22, cx+62, cy+44
    d.rounded_rectangle(R(kx0, ky0, kx1, ky1), radius=6*S, fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(kx0, ky0, kx1, ky0+18), radius=6*S, fill=theme, outline=OUTLINE, width=ow,
                        corners=(True, True, False, False))
    for rx in (kx0+18, kx1-18):
        d.line(R(rx, ky0-8, rx, ky0+6), fill=OUTLINE, width=4*S)
    # 2×2 格：四格＝四年，全部填色；最後一格金色
    cells = [(0, 0), (1, 0), (0, 1), (1, 1)]
    for i, (c, r) in enumerate(cells):
        x0 = kx0+10 + c*26; y0 = ky0+26 + r*20
        fill = GOLD if i == 3 else tint(theme, 0.40)
        d.rounded_rectangle(R(x0, y0, x0+20, y0+14), radius=3*S, fill=fill, outline=OUTLINE, width=3*S)

def illu_strikeday(d, R, S, cx, cy, theme):
    """停工的廠房＋金色 24 小時時鐘（全天警告罷工）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-30, -56, 3, tint(theme, 0.5)),
                         (72, 40, 3, theme)))
    d.ellipse(R(cx-62, cy+46, cx+58, cy+58), fill=tint(theme, 0.18))
    # 後層：鋸齒屋頂廠房
    d.polygon(R(cx-64, cy+46, cx-64, cy-6, cx-44, cy-22, cx-44, cy-6, cx-24, cy-22,
                cx-24, cy-6, cx-4, cy-22, cx-4, cy+46),
              fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 煙囪（不冒煙＝停工）
    d.rectangle(R(cx-60, cy-40, cx-50, cy-12), fill=theme, outline=OUTLINE, width=4*S)
    # 拉下的鐵捲門
    d.rectangle(R(cx-50, cy+10, cx-18, cy+46), fill=theme, outline=OUTLINE, width=4*S)
    for yy in (cy+20, cy+30, cy+38):
        d.line(R(cx-48, yy, cx-20, yy), fill=tint(theme, 0.55), width=3*S)
    # 焦點細節：金框時鐘，指針轉滿一圈的弧
    kx, ky, kr = cx+34, cy+2, 32
    d.ellipse(R(kx-kr, ky-kr, kx+kr, ky+kr), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(kx-22, ky-22, kx+22, ky+22), fill='white', outline=OUTLINE, width=3*S)
    d.arc(R(kx-16, ky-16, kx+16, ky+16), -90, 250, fill=theme, width=4*S)
    d.line(R(kx, ky, kx, ky-14), fill=OUTLINE, width=4*S)
    d.line(R(kx, ky, kx+9, ky+5), fill=OUTLINE, width=4*S)
    d.ellipse(R(kx-3, ky-3, kx+3, ky+3), fill=OUTLINE)

def illu_pensionrise(d, R, S, cx, cy, theme):
    """年金資訊信封＋上升長條＋金幣（年金調漲預測）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -42, 3, GOLD), (60, -54, 3, tint(theme, 0.5)),
                         (-70, 38, 3, theme)))
    d.ellipse(R(cx-60, cy+46, cx+60, cy+58), fill=tint(theme, 0.18))
    # 後層：三根上升長條（同色系分層）
    for i, h in enumerate((30, 50, 74)):
        x0 = cx+4 + i*20
        d.rounded_rectangle(R(x0, cy+46-h, x0+16, cy+46), radius=3*S,
                            fill=tint(theme, 0.30 + i*0.25) if i < 2 else theme,
                            outline=OUTLINE, width=4*S)
    # 前景：信封
    ex0, ey0, ex1, ey1 = cx-64, cy-6, cx+8, cy+46
    d.rectangle(R(ex0, ey0, ex1, ey1), fill='white', outline=OUTLINE, width=ow)
    d.line(R(ex0, ey0, (ex0+ex1)//2, ey0+26, ex1, ey0), fill=OUTLINE, width=4*S)
    d.line(R(ex0, ey1, ex0+24, ey0+24), fill=tint(theme, 0.5), width=3*S)
    d.line(R(ex1, ey1, ex1-24, ey0+24), fill=tint(theme, 0.5), width=3*S)
    # 焦點細節：金幣
    gx, gy, gr = cx-30, cy-30, 20
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(gx-11, gy-11, gx+11, gy+11), outline=GOLD_D, width=3*S)

def illu_platformclock(d, R, S, cx, cy, theme):
    """月台時鐘＋鐵軌（鐵路準點率／路網績效）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -42, 3, GOLD), (66, -50, 3, tint(theme, 0.5)),
                         (72, 34, 3, theme)))
    # 鐵軌（透視不用，改水平分層）
    d.rounded_rectangle(R(cx-68, cy+38, cx+68, cy+50), radius=4*S,
                        fill=tint(theme, 0.25), outline=OUTLINE, width=4*S)
    for xx in range(cx-56, cx+60, 22):
        d.line(R(xx, cy+40, xx, cy+48), fill=OUTLINE, width=3*S)
    # 側面車廂（主題色，後層）
    d.rounded_rectangle(R(cx-6, cy-6, cx+68, cy+36), radius=10*S,
                        fill=theme, outline=OUTLINE, width=ow)
    for wx in (cx+6, cx+30):
        d.rounded_rectangle(R(wx, cy+2, wx+18, cy+16), radius=3*S,
                            fill='white', outline=OUTLINE, width=3*S)
    d.line(R(cx-2, cy+24, cx+64, cy+24), fill=tint(theme, 0.55), width=3*S)
    # 前景：月台鐘柱＋金框鐘面（焦點）
    d.rectangle(R(cx-42, cy+2, cx-34, cy+38), fill=tint(theme, 0.45), outline=OUTLINE, width=4*S)
    kx, ky, kr = cx-38, cy-22, 28
    d.ellipse(R(kx-kr, ky-kr, kx+kr, ky+kr), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(kx-19, ky-19, kx+19, ky+19), fill='white', outline=OUTLINE, width=3*S)
    d.line(R(kx, ky, kx, ky-13), fill=OUTLINE, width=4*S)
    d.line(R(kx, ky, kx+10, ky+4), fill=OUTLINE, width=4*S)
    d.ellipse(R(kx-3, ky-3, kx+3, ky+3), fill=theme)

def illu_bnplcheck(d, R, S, cx, cy, theme):
    """購物袋＋分期付款四格條＋金色放大鏡（先買後付／信用審查）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (60, -54, 3, tint(theme, 0.5)),
                         (-70, 36, 3, theme)))
    d.ellipse(R(cx-62, cy+46, cx+58, cy+58), fill=tint(theme, 0.18))
    # 後層：購物袋（主題色）＋提把
    bx0, by0, bx1, by1 = cx-60, cy-24, cx+6, cy+46
    d.arc(R(bx0+14, by0-26, bx1-14, by0+16), 180, 360, fill=OUTLINE, width=ow)
    d.rounded_rectangle(R(bx0, by0, bx1, by1), radius=6*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.line(R(bx0+8, by0+12, bx1-8, by0+12), fill=tint(theme, 0.55), width=3*S)
    # 中層：分期條（四格＝四期，前兩期已付）
    px0, py0 = cx-50, cy+16
    d.rounded_rectangle(R(px0-6, py0-6, px0+82, py0+20), radius=6*S,
                        fill='white', outline=OUTLINE, width=4*S)
    for i in range(4):
        x0 = px0 + i*20
        fill = tint(theme, 0.55) if i < 2 else 'white'
        d.rounded_rectangle(R(x0, py0, x0+14, py0+14), radius=3*S,
                            fill=fill, outline=OUTLINE, width=3*S)
    # 焦點細節：金框放大鏡（審查信用）
    mx, my, mr = cx+38, cy-22, 24
    d.line(R(mx+16, my+16, mx+34, my+36), fill=OUTLINE, width=8*S)
    d.ellipse(R(mx-mr, my-mr, mx+mr, my+mr), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(mx-15, my-15, mx+15, my+15), fill='white', outline=OUTLINE, width=3*S)
    d.line(R(mx-8, my, mx-2, my+7, mx+9, my-7), fill=theme, width=4*S)

def illu_bargaining(d, R, S, cx, cy, theme):
    """談判桌＋雙方對話框＋金色百分比徽章（勞資協商）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -46, 3, GOLD), (2, -56, 3, tint(theme, 0.5)),
                         (72, 40, 3, theme)))
    d.ellipse(R(cx-62, cy+46, cx+62, cy+58), fill=tint(theme, 0.18))
    # 桌子（主題色桌面＋兩支腳）
    for dx in (-44, 40):
        d.rectangle(R(cx+dx, cy+20, cx+dx+6, cy+48), fill=tint(theme, 0.45), outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-62, cy+10, cx+62, cy+24), radius=4*S,
                        fill=theme, outline=OUTLINE, width=ow)
    # 左側對話框（工會，主題色淡）
    d.rounded_rectangle(R(cx-66, cy-44, cx-14, cy-8), radius=8*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.polygon(R(cx-50, cy-9, cx-40, cy-9, cx-52, cy+2), fill=OUTLINE)
    for yy, w in ((cy-32, 32), (cy-22, 22)):
        d.line(R(cx-56, yy, cx-56+w, yy), fill=OUTLINE, width=3*S)
    # 右側對話框（資方，白）
    d.rounded_rectangle(R(cx+14, cy-34, cx+66, cy+2), radius=8*S,
                        fill='white', outline=OUTLINE, width=ow)
    for yy, w in ((cy-22, 30), (cy-12, 20)):
        d.line(R(cx+24, yy, cx+24+w, yy), fill=tint(theme, 0.55), width=3*S)
    # 焦點細節：金色 % 徽章（調薪幅度）
    gx, gy, gr = cx, cy-36, 18
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(gx-9, gy-9, gx-3, gy-3), fill=OUTLINE)
    d.ellipse(R(gx+3, gy+3, gx+9, gy+9), fill=OUTLINE)
    d.line(R(gx+8, gy-9, gx-8, gy+9), fill=OUTLINE, width=3*S)

def illu_helpline(d, R, S, cx, cy, theme):
    """盾牌＋手機＋金色愛心徽章（家暴防治／求助專線）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -40, 3, GOLD), (64, -54, 3, tint(theme, 0.5)),
                         (72, 38, 3, theme)))
    d.ellipse(R(cx-58, cy+46, cx+58, cy+58), fill=tint(theme, 0.18))
    # 後層：盾牌（主題色淡）
    d.polygon(R(cx-62, cy-40, cx-14, cy-52, cx+34, cy-40, cx+34, cy-2,
                cx-14, cy+46, cx-62, cy-2),
              fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    d.polygon(R(cx-48, cy-31, cx-14, cy-40, cx+20, cy-31, cx+20, cy-6,
                cx-14, cy+28, cx-48, cy-6), fill=tint(theme, 0.55))
    # 前景：手機（主題色機身＋白螢幕）
    px0, py0, px1, py1 = cx+6, cy-22, cx+50, cy+48
    d.rounded_rectangle(R(px0, py0, px1, py1), radius=8*S, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(px0+6, py0+10, px1-6, py1-14), radius=3*S, fill='white')
    d.ellipse(R((px0+px1)//2-4, py1-10, (px0+px1)//2+4, py1-2), fill=tint(theme, 0.55))
    for i, w in enumerate((22, 16, 20)):
        yy = py0+22 + i*10
        d.line(R(px0+11, yy, px0+11+w, yy), fill=tint(theme, 0.45), width=3*S)
    # 焦點細節：金色愛心徽章
    hx, hy = cx+52, cy-30
    d.ellipse(R(hx-20, hy-20, hx+20, hy+20), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(hx-11, hy-9, hx+1, hy+3), fill=OUTLINE)
    d.ellipse(R(hx-1, hy-9, hx+11, hy+3), fill=OUTLINE)
    d.polygon(R(hx-11, hy-2, hx+11, hy-2, hx, hy+11), fill=OUTLINE)

def illu_draftletter(d, R, S, cx, cy, theme):
    """兵役問卷＋鋼盔＋金色勾選徽章（兵役登記／徵兵制度）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (62, -54, 3, tint(theme, 0.5)),
                         (-70, 36, 3, theme)))
    d.ellipse(R(cx-60, cy+46, cx+60, cy+58), fill=tint(theme, 0.18))
    # 後層：問卷紙＋三個勾選框
    d.rounded_rectangle(R(cx-62, cy-48, cx+4, cy+40), radius=5*S,
                        fill='white', outline=OUTLINE, width=ow)
    for i in range(3):
        yy = cy-34 + i*20
        d.rounded_rectangle(R(cx-52, yy, cx-40, yy+12), radius=2*S,
                            fill=tint(theme, 0.40) if i < 2 else 'white',
                            outline=OUTLINE, width=3*S)
        d.line(R(cx-34, yy+6, cx-34+(26 if i != 1 else 18), yy+6),
               fill=tint(theme, 0.45), width=4*S)
    # 前景：鋼盔（主題色盔體＋分層帽沿）
    hx, hy = cx+22, cy+18
    # 下巴帶（最後層，從帽沿兩側垂下）
    d.arc(R(hx-24, hy-12, hx+24, hy+24), 25, 155, fill=OUTLINE, width=4*S)
    # 盔體：較高的圓頂，前後低垂
    d.chord(R(hx-40, hy-42, hx+40, hy+38), 180, 360, fill=theme, outline=OUTLINE, width=ow)
    d.arc(R(hx-26, hy-30, hx+26, hy+26), 205, 255, fill=tint(theme, 0.55), width=4*S)
    # 帽沿：窄邊，兩端略下垂
    d.polygon(R(hx-48, hy+8, hx-40, hy-2, hx+40, hy-2, hx+48, hy+8),
              fill=tint(theme, 0.45), outline=OUTLINE, width=ow)
    # 側邊鉚釘
    d.ellipse(R(hx+20, hy-14, hx+28, hy-6), fill='white', outline=OUTLINE, width=2*S)
    # 焦點細節：金色勾選徽章
    gx, gy, gr = cx+48, cy-34, 20
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(gx-9, gy, gx-2, gy+8, gx+10, gy-7), fill=OUTLINE, width=5*S)

def illu_fuelcap(d, R, S, cx, cy, theme):
    """加油站價格看板＋金色封頂橫桿＋油滴（油價上限）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, 30, 3, GOLD), (70, -52, 3, tint(theme, 0.5)),
                         (-70, -14, 3, theme)))
    d.ellipse(R(cx-46, cy+48, cx+46, cy+58), fill=tint(theme, 0.18))
    # 立柱
    d.rectangle(R(cx-14, cy+14, cx-2, cy+52), fill=tint(theme, 0.45), outline=OUTLINE, width=3*S)
    # 價格看板（主題色框＋白面板＋兩列價格）
    d.rounded_rectangle(R(cx-56, cy-30, cx+40, cy+20), radius=8*S, fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-48, cy-22, cx+32, cy+12), radius=4*S, fill='white')
    for i, (w, col) in enumerate(((34, GOLD), (26, tint(theme, 0.55)))):
        yy = cy-16 + i*15
        d.rounded_rectangle(R(cx-42, yy, cx-30, yy+9), radius=2*S, fill=tint(theme, 0.40))
        d.rounded_rectangle(R(cx-24, yy, cx-24+w, yy+9), radius=2*S, fill=col)
    # 焦點細節：金色封頂橫桿（上限）＋兩支吊扣
    for xx in (cx-40, cx+24):
        d.line(R(xx, cy-42, xx, cy-30), fill=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-64, cy-54, cx+48, cy-40), radius=6*S, fill=GOLD, outline=OUTLINE, width=ow)
    # 油滴（白底、主題色內滴）
    d.polygon(R(cx+60, cy-8, cx+48, cy+16, cx+72, cy+16), fill='white')
    d.ellipse(R(cx+47, cy+6, cx+73, cy+32), fill='white', outline=OUTLINE, width=ow)
    d.polygon(R(cx+60, cy-10, cx+47, cy+16, cx+73, cy+16), fill='white')
    d.line(R(cx+60, cy-10, cx+47, cy+16), fill=OUTLINE, width=ow)
    d.line(R(cx+60, cy-10, cx+73, cy+16), fill=OUTLINE, width=ow)
    d.ellipse(R(cx+54, cy+12, cx+66, cy+24), fill=theme)

def illu_seedpot(d, R, S, cx, cy, theme):
    """花盆＋金幣土壤＋發芽新苗＋金色加號徽章（個人養老帳戶／長期投資）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -40, 3, GOLD), (-62, 20, 3, tint(theme, 0.5)),
                         (72, 36, 3, theme)))
    d.ellipse(R(cx-48, cy+48, cx+44, cy+58), fill=tint(theme, 0.18))
    # 新苗：莖＋兩片葉（主題色＋淡色分層）
    d.line(R(cx-2, cy+8, cx-2, cy-34), fill=OUTLINE, width=ow)
    d.chord(R(cx-46, cy-40, cx-2, cy-10), 0, 360, fill=tint(theme, 0.45), outline=OUTLINE, width=ow)
    d.chord(R(cx-2, cy-56, cx+40, cy-26), 0, 360, fill=theme, outline=OUTLINE, width=ow)
    d.line(R(cx-38, cy-25, cx-6, cy-25), fill=OUTLINE, width=3*S)
    d.line(R(cx+2, cy-41, cx+32, cy-41), fill=OUTLINE, width=3*S)
    # 盆內金幣（三枚側面）
    for i, dx in enumerate((-22, -2, 18)):
        d.ellipse(R(cx+dx-12, cy-2+(i % 2)*3, cx+dx+12, cy+12+(i % 2)*3),
                  fill=GOLD, outline=OUTLINE, width=3*S)
    # 花盆（主題色盆身＋淡色盆緣）
    d.polygon(R(cx-38, cy+16, cx+34, cy+16, cx+26, cy+52, cx-30, cy+52),
              fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-46, cy+6, cx+42, cy+20), radius=4*S,
                        fill=tint(theme, 0.45), outline=OUTLINE, width=ow)
    # 焦點細節：金色加號徽章（國家補助）
    gx, gy, gr = cx+52, cy-6, 19
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(gx-9, gy, gx+9, gy), fill=OUTLINE, width=5*S)
    d.line(R(gx, gy-9, gx, gy+9), fill=OUTLINE, width=5*S)

def illu_tariffdeal(d, R, S, cx, cy, theme):
    """齒輪＋已簽署協約＋金色封印（勞資協約達成／金屬業）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((70, -50, 3, GOLD), (-72, 40, 3, tint(theme, 0.5)),
                         (72, 22, 3, theme)))
    d.ellipse(R(cx-52, cy+48, cx+56, cy+58), fill=tint(theme, 0.18))
    # 後層：齒輪（主題色淡）
    gx, gy, r_out, r_in = cx-38, cy-22, 30, 23
    pts = []
    for k in range(8):
        a0 = math.radians(k*45 - 11)
        a1 = math.radians(k*45 + 11)
        for a, rr in ((a0-math.radians(6), r_in), (a0, r_out), (a1, r_out), (a1+math.radians(6), r_in)):
            pts += [gx + rr*math.cos(a), gy + rr*math.sin(a)]
    d.polygon(R(*pts), fill=tint(theme, 0.45), outline=OUTLINE, width=ow)
    d.ellipse(R(gx-9, gy-9, gx+9, gy+9), fill='white', outline=OUTLINE, width=3*S)
    # 前景：協約文件（白紙＋條文線＋簽名）
    d.rounded_rectangle(R(cx-24, cy-44, cx+42, cy+50), radius=5*S, fill='white', outline=OUTLINE, width=ow)
    d.rectangle(R(cx-21, cy-41, cx+39, cy-30), fill=theme)
    for i, w in enumerate((44, 36, 40)):
        yy = cy-20 + i*11
        d.line(R(cx-14, yy, cx-14+w, yy), fill=tint(theme, 0.45), width=3*S)
    d.line(R(cx-14, cy+26, cx-6, cy+18, cx+2, cy+28, cx+12, cy+18), fill=OUTLINE, width=3*S)
    # 焦點細節：金色封印＋緞帶
    sx, sy = cx+40, cy+30
    d.polygon(R(sx-12, sy+8, sx-18, sy+28, sx-8, sy+22, sx-2, sy+30, sx+2, sy+10), fill=theme, outline=OUTLINE)
    d.polygon(R(sx+12, sy+8, sx+18, sy+28, sx+8, sy+22, sx+2, sy+30, sx-2, sy+10), fill=shade(theme, 0.75), outline=OUTLINE)
    d.ellipse(R(sx-18, sy-18, sx+18, sy+18), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(sx-9, sy-9, sx+9, sy+9), outline=GOLD_D, width=3*S)

def illu_cartdown(d, R, S, cx, cy, theme):
    """購物車＋商品＋金色下降箭頭徽章（通膨回落／物價）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -46, 3, GOLD), (-74, 10, 3, tint(theme, 0.5)),
                         (72, 40, 3, theme)))
    d.ellipse(R(cx-56, cy+48, cx+44, cy+58), fill=tint(theme, 0.18))
    # 商品（車內，分層）
    d.rounded_rectangle(R(cx-40, cy-28, cx-14, cy+2), radius=3*S, fill=tint(theme, 0.40), outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-12, cy-40, cx+10, cy+2), radius=3*S, fill='white', outline=OUTLINE, width=3*S)
    d.line(R(cx-6, cy-28, cx+4, cy-28), fill=tint(theme, 0.55), width=3*S)
    d.ellipse(R(cx+10, cy-20, cx+32, cy+2), fill=GOLD, outline=OUTLINE, width=3*S)
    # 車把＋車籃
    d.line(R(cx-70, cy-36, cx-56, cy-36, cx-48, cy-8), fill=OUTLINE, width=ow)
    d.polygon(R(cx-52, cy-8, cx+44, cy-8, cx+34, cy+28, cx-40, cy+28), fill=theme, outline=OUTLINE, width=ow)
    for xx in (cx-22, cx+2, cx+24):
        d.line(R(xx, cy-4, xx-2, cy+24), fill=tint(theme, 0.55), width=3*S)
    d.line(R(cx-40, cy+28, cx-34, cy+38, cx+30, cy+38), fill=OUTLINE, width=ow)
    # 輪子
    for wx in (cx-28, cx+22):
        d.ellipse(R(wx-8, cy+38, wx+8, cy+54), fill='white', outline=OUTLINE, width=ow)
    # 焦點細節：金色下降箭頭徽章
    gx, gy, gr = cx+54, cy-34, 20
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(gx, gy-10, gx, gy+6), fill=OUTLINE, width=5*S)
    d.polygon(R(gx-9, gy+2, gx+9, gy+2, gx, gy+12), fill=OUTLINE)

def illu_simplehouse(d, R, S, cx, cy, theme):
    """簡約新建住宅＋捲尺＋金色 E 徽章（建築類型 E／簡化建築標準）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -30, 3, GOLD), (70, 40, 3, tint(theme, 0.5)),
                         (-70, 40, 3, theme)))
    d.ellipse(R(cx-56, cy+48, cx+52, cy+58), fill=tint(theme, 0.18))
    # 房屋：白牆＋主題色屋頂
    d.rectangle(R(cx-46, cy-12, cx+28, cy+52), fill='white', outline=OUTLINE, width=ow)
    d.polygon(R(cx-58, cy-10, cx-9, cy-52, cx+40, cy-10), fill=theme, outline=OUTLINE, width=ow)
    # 門與窗
    d.rectangle(R(cx-18, cy+18, cx, cy+52), fill=tint(theme, 0.45), outline=OUTLINE, width=3*S)
    for wx in (cx-38, cx+8):
        d.rectangle(R(wx, cy+2, wx+14, cy+14), fill=tint(theme, 0.30), outline=OUTLINE, width=3*S)
    # 捲尺（主題色殼＋金色尺帶）
    tx, ty = cx+50, cy+34
    d.rounded_rectangle(R(cx+22, ty+6, cx+66, ty+14), radius=2*S, fill=GOLD, outline=OUTLINE, width=2*S)
    d.ellipse(R(tx-6, ty-10, tx+22, ty+18), fill=theme, outline=OUTLINE, width=ow)
    d.ellipse(R(tx+3, ty-1, tx+13, ty+9), fill='white')
    # 焦點細節：金色 E 徽章
    gx, gy, gr = cx+48, cy-32, 20
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(gx-6, gy-10, gx-6, gy+10), fill=OUTLINE, width=5*S)
    for yy, w in ((gy-10, 14), (gy, 11), (gy+10, 14)):
        d.line(R(gx-6, yy, gx-6+w, yy), fill=OUTLINE, width=5*S)

def illu_statehouse(d, R, S, cx, cy, theme):
    """邦議會建築（三角山牆柱廊、無圓頂）＋金色鑰匙徽章（邦政權更迭／組閣執政）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-70, -34, 3, GOLD), (-72, 22, 3, tint(theme, 0.5)),
                         (70, 40, 3, theme)))
    d.ellipse(R(cx-62, cy+48, cx+58, cy+58), fill=tint(theme, 0.18))
    # 基座台階（兩層）
    d.rounded_rectangle(R(cx-62, cy+40, cx+58, cy+50), radius=3*S,
                        fill=tint(theme, 0.25), outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-54, cy+30, cx+50, cy+40), radius=3*S,
                        fill='white', outline=OUTLINE, width=3*S)
    # 柱廊：5 根白柱
    for dx in (-40, -20, 0, 20, 40):
        d.rectangle(R(cx-2+dx-6, cy-4, cx-2+dx+6, cy+30), fill='white', outline=OUTLINE, width=3*S)
    # 簷部
    d.rounded_rectangle(R(cx-56, cy-16, cx+52, cy-2), radius=3*S, fill=theme, outline=OUTLINE, width=ow)
    # 三角山牆（淡主題色）＋中央圓窗
    d.polygon(R(cx-60, cy-16, cx-2, cy-48, cx+56, cy-16), fill=tint(theme, 0.45), outline=OUTLINE, width=ow)
    d.ellipse(R(cx-9, cy-35, cx+5, cy-21), fill='white', outline=OUTLINE, width=3*S)
    # 屋頂小旗
    d.line(R(cx-2, cy-48, cx-2, cy-57), fill=OUTLINE, width=3*S)
    d.polygon(R(cx-2, cy-57, cx+14, cy-54, cx-2, cy-51), fill=theme, outline=OUTLINE)
    # 焦點細節：金色鑰匙徽章（執政權）
    gx, gy, gr = cx+56, cy-30, 19
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(gx-11, gy-6, gx-1, gy+4), outline=OUTLINE, width=3*S)
    d.line(R(gx-1, gy-1, gx+11, gy-1), fill=OUTLINE, width=3*S)
    d.line(R(gx+7, gy-1, gx+7, gy+5), fill=OUTLINE, width=3*S)
    d.line(R(gx+11, gy-1, gx+11, gy+6), fill=OUTLINE, width=3*S)

def illu_workbadge(d, R, S, cx, cy, theme):
    """員工識別證＋掛繩＋金色減號徽章（裁員／職位縮減）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -40, 3, GOLD), (-70, 34, 3, tint(theme, 0.5)),
                         (72, -46, 3, theme)))
    d.ellipse(R(cx-54, cy+48, cx+52, cy+58), fill=tint(theme, 0.18))
    # 後層：另一張識別證（分層表達深度）
    d.rounded_rectangle(R(cx-18, cy-22, cx+40, cy+52), radius=7*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 掛繩
    d.line(R(cx-40, cy-56, cx-22, cy-30), fill=theme, width=6*S)
    d.line(R(cx+10, cy-56, cx-8, cy-30), fill=theme, width=6*S)
    # 前景識別證
    d.rounded_rectangle(R(cx-46, cy-32, cx+16, cy+48), radius=7*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-43, cy-29, cx+13, cy-16), radius=4*S, fill=theme)
    d.rounded_rectangle(R(cx-22, cy-36, cx-8, cy-26), radius=3*S, fill='white', outline=OUTLINE, width=3*S)
    # 人像
    d.ellipse(R(cx-25, cy-10, cx-5, cy+10), fill=tint(theme, 0.45), outline=OUTLINE, width=3*S)
    d.pieslice(R(cx-33, cy+10, cx+3, cy+42), start=180, end=360,
               fill=tint(theme, 0.45), outline=OUTLINE, width=3*S)
    d.line(R(cx-34, cy+34, cx+4, cy+34), fill=tint(theme, 0.55), width=3*S)
    # 焦點細節：金色減號徽章
    gx, gy, gr = cx+52, cy+12, 20
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(gx-10, gy, gx+10, gy), fill=OUTLINE, width=6*S)

def illu_approvalstamp(d, R, S, cx, cy, theme):
    """申請文件＋審查時鐘＋金色核准勾徽章（期限內未決視同核准／行政程序）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-72, 30, 3, tint(theme, 0.5)),
                         (70, 50, 3, theme)))
    d.ellipse(R(cx-56, cy+48, cx+58, cy+58), fill=tint(theme, 0.18))
    # 申請文件
    d.rounded_rectangle(R(cx-54, cy-46, cx+10, cy+50), radius=6*S, fill='white', outline=OUTLINE, width=ow)
    d.rectangle(R(cx-51, cy-43, cx+7, cy-32), fill=theme)
    for i, w in enumerate((44, 34, 40, 26)):
        yy = cy-20 + i*12
        d.line(R(cx-44, yy, cx-44+w, yy), fill=tint(theme, 0.45), width=3*S)
    # 審查時鐘（主題色外圈＋白色錶面）
    kx, ky, kr = cx+28, cy+20, 28
    d.ellipse(R(kx-kr, ky-kr, kx+kr, ky+kr), fill=theme, outline=OUTLINE, width=ow)
    d.ellipse(R(kx-20, ky-20, kx+20, ky+20), fill='white', outline=OUTLINE, width=3*S)
    d.line(R(kx, ky, kx, ky-13), fill=OUTLINE, width=4*S)
    d.line(R(kx, ky, kx+10, ky+5), fill=OUTLINE, width=4*S)
    d.ellipse(R(kx-3, ky-3, kx+3, ky+3), fill=OUTLINE)
    # 焦點細節：金色核准勾徽章
    gx, gy, gr = cx+50, cy-32, 20
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(gx-10, gy+1, gx-3, gy+8, gx+10, gy-7), fill=OUTLINE, width=5*S, joint='curve')

def illu_newyearcal(d, R, S, cx, cy, theme):
    """月曆頁「1」＋金色上升箭頭幣章（一月起新制／新年調整）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -42, 3, GOLD), (-72, 34, 3, tint(theme, 0.5)),
                         (72, -48, 3, theme)))
    d.ellipse(R(cx-56, cy+48, cx+58, cy+58), fill=tint(theme, 0.18))
    # 後層：上一頁月曆（分層表達深度）
    d.rounded_rectangle(R(cx-40, cy-40, cx+30, cy+46), radius=8*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 前景月曆
    d.rounded_rectangle(R(cx-54, cy-32, cx+16, cy+52), radius=8*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-51, cy-29, cx+13, cy-10), radius=5*S, fill=theme)
    # 掛環
    for x in (cx-36, cx-2):
        d.rounded_rectangle(R(x-4, cy-42, x+4, cy-22), radius=3*S, fill='white', outline=OUTLINE, width=3*S)
    # 大大的「1」
    d.line(R(cx-19, cy+40, cx-19, cy+2), fill=OUTLINE, width=9*S)
    d.line(R(cx-19, cy+2, cx-30, cy+11), fill=OUTLINE, width=8*S)
    d.line(R(cx-31, cy+42, cx-7, cy+42), fill=OUTLINE, width=7*S)
    # 焦點細節：金色幣章＋上升箭頭
    gx, gy, gr = cx+40, cy+8, 24
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(gx-16, gy-16, gx+16, gy+16), outline=GOLD_D, width=3*S)
    d.line(R(gx, gy+11, gx, gy-9), fill=OUTLINE, width=5*S)
    d.polygon(R(gx-9, gy-4, gx, gy-14, gx+9, gy-4), fill=OUTLINE)

def illu_banknotebird(d, R, S, cx, cy, theme):
    """歐元鈔票＋飛鳥剪影＋金色星環（新版歐元鈔票設計）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-74, 36, 3, tint(theme, 0.5)),
                         (72, 48, 3, theme)))
    d.ellipse(R(cx-60, cy+44, cx+60, cy+54), fill=tint(theme, 0.18))
    # 後層鈔票（微微錯位）
    d.rounded_rectangle(R(cx-50, cy-30, cx+64, cy+34), radius=7*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 前景鈔票
    d.rounded_rectangle(R(cx-64, cy-20, cx+50, cy+44), radius=7*S,
                        fill='white', outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-58, cy-14, cx+44, cy+38), radius=5*S,
                        outline=tint(theme, 0.45), width=3*S)
    # 河流波紋
    d.arc(R(cx-56, cy+28, cx-26, cy+40), start=200, end=340, fill=tint(theme, 0.55), width=4*S)
    d.arc(R(cx+10, cy+28, cx+40, cy+40), start=200, end=340, fill=tint(theme, 0.55), width=4*S)
    # 停棲的翠鳥（主題色身體＋白腹＋金喙）
    bx, by = cx-8, cy+8
    d.line(R(bx-30, by+20, bx+26, by+20), fill=OUTLINE, width=4*S)          # 樹枝
    d.polygon(R(bx+8, by+6, bx+26, by+22, bx+14, by+24), fill=theme, outline=OUTLINE, width=3*S)  # 尾
    d.ellipse(R(bx-18, by-10, bx+16, by+20), fill=theme, outline=OUTLINE, width=4*S)          # 身體
    d.chord(R(bx-14, by-2, bx+8, by+20), start=20, end=200, fill='white')                     # 白腹
    d.ellipse(R(bx-26, by-26, bx-2, by-2), fill=theme, outline=OUTLINE, width=4*S)            # 頭
    d.polygon(R(bx-24, by-16, bx-46, by-12, bx-24, by-8), fill=GOLD, outline=OUTLINE, width=3*S)  # 喙
    d.ellipse(R(bx-19, by-19, bx-13, by-13), fill='white')
    d.ellipse(R(bx-17, by-17, bx-14, by-14), fill=OUTLINE)
    d.arc(R(bx-6, by-6, bx+18, by+14), start=200, end=330, fill=OUTLINE, width=3*S)           # 翅線
    # 焦點細節：金色星環徽章
    gx, gy, gr = cx+44, cy-30, 22
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    import math
    for k in range(5):
        a = -math.pi/2 + k*2*math.pi/5
        sx, sy = gx + 11*math.cos(a), gy + 11*math.sin(a)
        d.ellipse(R(sx-3, sy-3, sx+3, sy+3), fill=OUTLINE)

def illu_facemask(d, R, S, cx, cy, theme):
    """FFP2 口罩＋法槌＋金色歐元幣章（口罩採購訴訟／判決）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-74, 30, 3, tint(theme, 0.5)),
                         (72, 50, 3, theme)))
    d.ellipse(R(cx-58, cy+46, cx+60, cy+56), fill=tint(theme, 0.18))
    # 耳帶
    d.arc(R(cx-70, cy-26, cx-30, cy+22), start=90, end=270, fill=OUTLINE, width=4*S)
    d.arc(R(cx+10, cy-26, cx+50, cy+22), start=270, end=90, fill=OUTLINE, width=4*S)
    # FFP2 口罩（摺紋鳥嘴型）
    d.polygon(R(cx-52, cy-14, cx-10, cy-30, cx+32, cy-14, cx+26, cy+20,
                cx-10, cy+34, cx-46, cy+20), fill='white', outline=OUTLINE, width=ow)
    d.line(R(cx-50, cy+2, cx+30, cy+2), fill=tint(theme, 0.55), width=3*S)
    d.line(R(cx-10, cy-30, cx-10, cy+34), fill=tint(theme, 0.55), width=3*S)
    # 呼吸閥（主題色）
    d.ellipse(R(cx+4, cy+6, cx+20, cy+22), fill=theme, outline=OUTLINE, width=3*S)
    # 小法槌（右下，主題色）
    d.polygon(R(cx+30, cy+44, cx+60, cy+18, cx+55, cy+13, cx+25, cy+39),
              fill=tint(theme, 0.45), outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx+48, cy+2, cx+72, cy+20), radius=4*S, fill=theme,
                        outline=OUTLINE, width=4*S)
    # 焦點細節：金色歐元幣章
    gx, gy, gr = cx+48, cy-34, 20
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.arc(R(gx-9, gy-11, gx+11, gy+11), start=50, end=310, fill=OUTLINE, width=4*S)
    d.line(R(gx-12, gy-3, gx+3, gy-3), fill=OUTLINE, width=3*S)
    d.line(R(gx-12, gy+4, gx+3, gy+4), fill=OUTLINE, width=3*S)

def illu_overtimeclock(d, R, S, cx, cy, theme):
    """時鐘＋金色加時扇形＋薪資單（工時延長、薪資不變）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-74, 34, 3, tint(theme, 0.5)),
                         (72, 50, 3, theme)))
    d.ellipse(R(cx-58, cy+46, cx+60, cy+56), fill=tint(theme, 0.18))
    # 後層：薪資單（金額不變）
    d.rounded_rectangle(R(cx+6, cy-40, cx+64, cy+40), radius=6*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    for i, w in enumerate((36, 28, 36)):
        yy = cy-24 + i*12
        d.line(R(cx+30, yy, cx+30+w*0.8, yy), fill='white', width=3*S)
    d.rounded_rectangle(R(cx+28, cy+16, cx+58, cy+30), radius=3*S, fill='white', outline=OUTLINE, width=3*S)
    # 前景時鐘
    kx, ky, kr = cx-18, cy+4, 42
    d.ellipse(R(kx-kr, ky-kr, kx+kr, ky+kr), fill=theme, outline=OUTLINE, width=ow)
    d.ellipse(R(kx-32, ky-32, kx+32, ky+32), fill='white', outline=OUTLINE, width=3*S)
    # 焦點細節：金色加時扇形（多出來的工時）
    d.pieslice(R(kx-32, ky-32, kx+32, ky+32), start=-90, end=-30, fill=GOLD, outline=OUTLINE, width=3*S)
    for a in range(0, 360, 90):
        import math
        r1, r2 = 26, 31
        x1, y1 = kx + r1*math.cos(math.radians(a)), ky + r1*math.sin(math.radians(a))
        x2, y2 = kx + r2*math.cos(math.radians(a)), ky + r2*math.sin(math.radians(a))
        d.line(R(x1, y1, x2, y2), fill=OUTLINE, width=3*S)
    d.line(R(kx, ky, kx, ky-22), fill=OUTLINE, width=5*S)
    d.line(R(kx, ky, kx+14, ky+8), fill=OUTLINE, width=5*S)
    d.ellipse(R(kx-4, ky-4, kx+4, ky+4), fill=OUTLINE)
    # 金色「+」徽章
    gx, gy, gr = cx+20, cy-38, 16
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(gx-8, gy, gx+8, gy), fill=OUTLINE, width=5*S)
    d.line(R(gx, gy-8, gx, gy+8), fill=OUTLINE, width=5*S)

def illu_fuelrise(d, R, S, cx, cy, theme):
    """加油機＋金色上升箭頭幣章（燃油減稅到期／油價回升）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-74, 30, 3, tint(theme, 0.5)),
                         (72, 50, 3, theme)))
    d.ellipse(R(cx-60, cy+46, cx+40, cy+56), fill=tint(theme, 0.18))
    # 加油機本體（主題色）＋底座
    d.rounded_rectangle(R(cx-54, cy-40, cx+6, cy+48), radius=8*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-62, cy+40, cx+14, cy+52), radius=4*S,
                        fill=tint(theme, 0.45), outline=OUTLINE, width=4*S)
    # 白色價格螢幕＋兩列數字條
    d.rounded_rectangle(R(cx-46, cy-32, cx-2, cy-4), radius=4*S, fill='white',
                        outline=OUTLINE, width=3*S)
    d.rounded_rectangle(R(cx-40, cy-26, cx-12, cy-20), radius=2*S, fill=tint(theme, 0.55))
    d.rounded_rectangle(R(cx-40, cy-15, cx-20, cy-9), radius=2*S, fill=tint(theme, 0.35))
    # 機身面板線
    d.rounded_rectangle(R(cx-42, cy+6, cx-6, cy+30), radius=4*S, fill=tint(theme, 0.30),
                        outline=OUTLINE, width=3*S)
    # 油管＋油槍
    d.arc(R(cx-8, cy-24, cx+30, cy+30), start=270, end=60, fill=OUTLINE, width=4*S)
    d.rounded_rectangle(R(cx+14, cy-30, cx+30, cy-16), radius=3*S, fill='white',
                        outline=OUTLINE, width=4*S)
    d.line(R(cx+6, cy-24, cx+14, cy-24), fill=OUTLINE, width=4*S)
    # 焦點細節：金色幣章＋上升箭頭
    gx, gy, gr = cx+48, cy+12, 24
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.ellipse(R(gx-16, gy-16, gx+16, gy+16), outline=GOLD_D, width=3*S)
    d.line(R(gx, gy+11, gx, gy-8), fill=OUTLINE, width=5*S)
    d.polygon(R(gx-9, gy-3, gx, gy-14, gx+9, gy-3), fill=OUTLINE)

def illu_healthcardup(d, R, S, cx, cy, theme):
    """健保卡＋金色百分比徽章與上升箭頭（附加保費調升）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -44, 3, GOLD), (-30, -56, 3, tint(theme, 0.5)),
                         (74, 46, 3, theme)))
    d.ellipse(R(cx-62, cy+48, cx+30, cy+58), fill=tint(theme, 0.18))
    # 後層卡
    d.rounded_rectangle(R(cx-50, cy-30, cx+22, cy+24), radius=8*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 前層健保卡
    d.rounded_rectangle(R(cx-62, cy-14, cx+18, cy+44), radius=8*S,
                        fill=theme, outline=OUTLINE, width=ow)
    d.rounded_rectangle(R(cx-52, cy-2, cx-30, cy+14), radius=3*S,
                        fill=GOLD, outline=OUTLINE, width=3*S)
    for yy in (cy+24, cy+33):
        d.line(R(cx-52, yy, cx+4, yy), fill='white', width=3*S)
    d.rectangle(R(cx-6, cy-6, cx+2, cy+14), fill='white')
    d.rectangle(R(cx-12, cy, cx+8, cy+8), fill='white')
    # 焦點細節：金色「%」徽章
    gx, gy, gr = cx+46, cy-26, 24
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(gx-10, gy+11, gx+10, gy-11), fill=OUTLINE, width=4*S)
    d.ellipse(R(gx-12, gy-12, gx-4, gy-4), outline=OUTLINE, width=3*S)
    d.ellipse(R(gx+4, gy+4, gx+12, gy+12), outline=OUTLINE, width=3*S)
    # 上升箭頭（主題色）
    ax = cx+46
    d.polygon(R(ax-6, cy+44, ax+6, cy+44, ax+6, cy+20, ax+14, cy+20, ax, cy+4,
                ax-14, cy+20, ax-6, cy+20), fill=tint(theme, 0.55), outline=OUTLINE, width=4*S)

def illu_stampletter(d, R, S, cx, cy, theme):
    """信封＋郵票＋金色加價幣章（郵資調漲）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -46, 3, GOLD), (-74, 34, 3, tint(theme, 0.5)),
                         (72, 50, 3, theme)))
    d.ellipse(R(cx-60, cy+42, cx+50, cy+52), fill=tint(theme, 0.18))
    # 後層信封（錯位）
    d.rounded_rectangle(R(cx-46, cy-34, cx+50, cy+26), radius=6*S,
                        fill=tint(theme, 0.30), outline=OUTLINE, width=ow)
    # 前景信封
    x1, y1, x2, y2 = cx-62, cy-20, cx+36, cy+42
    d.rounded_rectangle(R(x1, y1, x2, y2), radius=6*S, fill='white', outline=OUTLINE, width=ow)
    d.line(R(x1+4, y1+4, (x1+x2)/2, y1+32), fill=OUTLINE, width=4*S)
    d.line(R(x2-4, y1+4, (x1+x2)/2, y1+32), fill=OUTLINE, width=4*S)
    d.line(R(x1+10, y2-10, x1+40, y2-10), fill=tint(theme, 0.55), width=3*S)
    # 郵票（主題色、鋸齒邊以白點表現）
    sx1, sy1, sx2, sy2 = cx+6, cy-2, cx+30, cy+28
    d.rectangle(R(sx1, sy1, sx2, sy2), fill=theme, outline=OUTLINE, width=3*S)
    d.rectangle(R(sx1+5, sy1+5, sx2-5, sy2-5), outline='white', width=2*S)
    # 焦點細節：金色「+」幣章（加價）
    gx, gy, gr = cx+52, cy-30, 22
    d.ellipse(R(gx-gr, gy-gr, gx+gr, gy+gr), fill=GOLD, outline=OUTLINE, width=ow)
    d.line(R(gx-9, gy, gx+9, gy), fill=OUTLINE, width=5*S)
    d.line(R(gx, gy-9, gx, gy+9), fill=OUTLINE, width=5*S)

def illu_airportjustice(d, R, S, cx, cy, theme):
    """正義天平＋俯視客機（機場庇護程序／法院審查）"""
    ow = 5*S
    _dots(d, R, cx, cy, ((-72, -46, 3, GOLD), (-74, 30, 3, tint(theme, 0.5)),
                         (10, -54, 3, theme)))
    d.ellipse(R(cx-62, cy+46, cx+62, cy+56), fill=tint(theme, 0.18))
    # 俯視客機（機頭朝上）：後掠主翼與尾翼為主題色，機身白色
    fx = cx+51
    d.polygon(R(fx, cy-14, fx+24, cy+8, fx+24, cy+16, fx, cy+6,
                fx-24, cy+16, fx-24, cy+8), fill=theme, outline=OUTLINE, width=4*S)
    d.polygon(R(fx, cy+24, fx+13, cy+34, fx+13, cy+40, fx, cy+35,
                fx-13, cy+40, fx-13, cy+34), fill=theme, outline=OUTLINE, width=4*S)
    d.rounded_rectangle(R(fx-7, cy-42, fx+7, cy+40), radius=7*S,
                        fill='white', outline=OUTLINE, width=4*S)
    d.ellipse(R(fx-3, cy-32, fx+3, cy-26), fill=tint(theme, 0.55))
    # 天平：底座、立柱、橫樑
    px, py = cx-30, cy-28
    d.rounded_rectangle(R(px-24, cy+40, px+24, cy+52), radius=4*S,
                        fill=tint(theme, 0.45), outline=OUTLINE, width=4*S)
    d.line(R(px, py, px, cy+42), fill=OUTLINE, width=ow)
    d.line(R(px-32, py+6, px+32, py+6), fill=OUTLINE, width=ow)
    for dx in (-32, 32):
        d.line(R(px+dx, py+6, px+dx-12, py+34), fill=OUTLINE, width=3*S)
        d.line(R(px+dx, py+6, px+dx+12, py+34), fill=OUTLINE, width=3*S)
        d.chord(R(px+dx-16, py+24, px+dx+16, py+44), 0, 180, fill='white', outline=OUTLINE, width=4*S)
    # 焦點細節：頂端金色圓扣
    d.ellipse(R(px-9, py-14, px+9, py+4), fill=GOLD, outline=OUTLINE, width=4*S)

ILLUS = dict(podium=illu_podium, flags=illu_flags, coins=illu_coins,
             idcard=illu_idcard, camera=illu_camera, trophy=illu_trophy,
             bankcard=illu_bankcard, checklist=illu_checklist,
             noalcohol=illu_noalcohol, carehand=illu_carehand, contract=illu_contract,
             reichstag=illu_reichstag, candle=illu_candle, briefcase=illu_briefcase,
             drone=illu_drone, lowwater=illu_lowwater, ballotbox=illu_ballotbox,
             fakevideo=illu_fakevideo, factory=illu_factory,
             heatwave=illu_heatwave, ailabel=illu_ailabel,
             piggybank=illu_piggybank, shieldeye=illu_shieldeye,
             agelimit=illu_agelimit, heathealth=illu_heathealth,
             harvest=illu_harvest, fuelpump=illu_fuelpump,
             crane=illu_crane, mergebenefits=illu_mergebenefits,
             heatlaw=illu_heatlaw, gavel=illu_gavel,
             fueldiscount=illu_fueldiscount, protestsign=illu_protestsign,
             benefitcut=illu_benefitcut,
             tornado=illu_tornado, wildfire=illu_wildfire,
             solarpanel=illu_solarpanel, evcharge=illu_evcharge,
             carplant=illu_carplant, databreach=illu_databreach,
             taxrelief=illu_taxrelief, rentburden=illu_rentburden,
             pylon=illu_pylon, diploma=illu_diploma,
             timeline=illu_timeline, schoolbook=illu_schoolbook,
             transitticket=illu_transitticket, interestrate=illu_interestrate,
             flagsuae=illu_flagsuae, train=illu_train,
             dealtag=illu_dealtag,
             gastank=illu_gastank, overduebill=illu_overduebill,
             gamepadhook=illu_gamepadhook, anklemonitor=illu_anklemonitor,
             pricebars=illu_pricebars,
             powerbill=illu_powerbill, secretfile=illu_secretfile,
             presidentbell=illu_presidentbell,
             healthcard=illu_healthcard, sodacan=illu_sodacan,
             pipeline=illu_pipeline, medhelmet=illu_medhelmet,
             heatingbill=illu_heatingbill, apartmentkeys=illu_apartmentkeys,
             paycheckfreeze=illu_paycheckfreeze, hourglass=illu_hourglass,
             taxcalendar=illu_taxcalendar, investchip=illu_investchip,
             spinoff=illu_spinoff, clockback=illu_clockback,
             parcelfee=illu_parcelfee, flagsjapan=illu_flagsjapan,
             nuclearbarrel=illu_nuclearbarrel, barometer=illu_barometer,
             airplane=illu_airplane, boardingpass=illu_boardingpass,
             onlineregister=illu_onlineregister, bearing=illu_bearing,
             steeringwheel=illu_steeringwheel, surveyshield=illu_surveyshield,
             fingerscan=illu_fingerscan, egate=illu_egate,
             webpermit=illu_webpermit,
             powertaxcut=illu_powertaxcut, fixedterm=illu_fixedterm,
             strikeday=illu_strikeday, pensionrise=illu_pensionrise,
             platformclock=illu_platformclock,
             bnplcheck=illu_bnplcheck, bargaining=illu_bargaining,
             helpline=illu_helpline, draftletter=illu_draftletter,
             fuelcap=illu_fuelcap, seedpot=illu_seedpot,
             tariffdeal=illu_tariffdeal, cartdown=illu_cartdown,
             simplehouse=illu_simplehouse,
             statehouse=illu_statehouse, workbadge=illu_workbadge,
             approvalstamp=illu_approvalstamp,
             newyearcal=illu_newyearcal, banknotebird=illu_banknotebird,
             facemask=illu_facemask, overtimeclock=illu_overtimeclock,
             fuelrise=illu_fuelrise, healthcardup=illu_healthcardup,
             stampletter=illu_stampletter, airportjustice=illu_airportjustice)

# ── 版型 ────────────────────────────────────────────────────

def draw_foot_date(d, R, week_label, date_label):
    """註腳週次＋日期。跨年週（如 2026/12/28-2027/01/03）在 30px 會撞到右側品牌字，
    自動縮字級並對齊基線；縮到底仍過寬就出聲警告。"""
    foot = f'{week_label} · {date_label}'
    room = 1016 - mixed_width('Das deutsche Wissen', 30*S)/S - 24 - 316
    fsize = 30
    while mixed_width(foot, fsize*S)/S > room and fsize > 22:
        fsize -= 1
    draw_mixed(d, R(316, 1018 + (30-fsize)*0.8), foot, fsize*S, FOOT_C)
    if mixed_width(foot, fsize*S)/S > room:
        print(f'  ⚠️ footer overlap: 註腳日期縮到 {fsize}px 仍撞到品牌字  ({foot})')

def make_card(spec, path, week_label='W?', date_label=''):
    theme = spec['theme']
    img = Image.new('RGB', (W*S, H*S), BG)
    d = ImageDraw.Draw(img)
    def R(*v):
        return [x*S for x in v]

    d.rectangle(R(0, 0, W, 40), fill=theme)
    d.rectangle(R(0, H-12, W, H), fill=theme)
    d.rounded_rectangle(R(36, 60, W-36, 1002), radius=28*S, fill=CARD,
                        outline=BORDER, width=2*S)

    # 插畫淡色圓底（墊在文字層之下、限安全區）
    d.ellipse(R(ILLU_CX-62, ILLU_CY-60, ILLU_CX+62, ILLU_CY+62), fill=tint(theme, 0.10))

    # badges
    bx = 100
    for label, filled in spec['badges']:
        tw = mixed_width(label, 30*S, bold=True)
        bw = tw/S + 52
        y1, y2 = 100, 146
        if filled:
            d.rounded_rectangle(R(bx, y1, bx+bw, y2), radius=23*S, fill=theme)
            draw_mixed_vcentered(d, R(bx+26, (y1+y2)/2), label, 30*S, 'white', bold=True)
        else:
            d.rounded_rectangle(R(bx, y1, bx+bw, y2), radius=23*S, outline=theme, width=3*S)
            draw_mixed_vcentered(d, R(bx+26, (y1+y2)/2), label, 30*S, theme, bold=True)
        bx += bw + 18

    paste_wordmark(img)

    tsize = 62
    while mixed_width(spec['title'], tsize*S, bold=True) > 884*S and tsize > 46:
        tsize -= 2
    draw_mixed(d, R(100, 186 + (62-tsize)//2), spec['title'], tsize*S, TITLE_C, bold=True)
    # 自動縮放有下限，縮到底仍過寬就會被卡片右緣裁掉——必須出聲警告
    if mixed_width(spec['title'], tsize*S, bold=True) > 884*S:
        print(f'  ⚠️ title clipped: 縮到 {tsize}px 仍超出 884px，請改短標題  ({path})')
    # 副標同樣做自動縮放，避免長邦名（含德文全名）撐出卡片右緣
    ssize = 36
    while mixed_width(spec['subtitle'], ssize*S) > 884*S and ssize > 27:
        ssize -= 1
    draw_mixed(d, R(100, 266 + (36-ssize)//2), spec['subtitle'], ssize*S, SUB_C)
    if mixed_width(spec['subtitle'], ssize*S) > 884*S:
        print(f'  ⚠️ subtitle clipped: 縮到 {ssize}px 仍超出 884px，請改短副標  ({path})')

    # stats 兩格（第三格空間留給插畫）
    for (x1, x2), (num, label) in zip([(100, 380), (400, 680)], spec['stats'][:2]):
        d.rounded_rectangle(R(x1, 316, x2, 436), radius=14*S, fill=STATBG)
        cxx = (x1+x2)/2
        nsize = 48
        while mixed_width(num, nsize*S, bold=True) > (x2-x1-28)*S and nsize > 30:
            nsize -= 2
        draw_mixed(d, R(cxx, 336 + (48-nsize)//2), num, nsize*S, theme, bold=True, anchor='center')
        lsize = 24
        while mixed_width(label, lsize*S) > (x2-x1-20)*S and lsize > 19:
            lsize -= 1
        draw_mixed(d, R(cxx, 394), label, lsize*S, SUB_C, anchor='center')

    # 插畫圖形
    ILLUS[spec['illu']](d, R, S, ILLU_CX, ILLU_CY, theme)

    # bullets
    y = 456
    for header, body in spec['bullets']:
        d.ellipse(R(104, y+12, 122, 30+y), fill=theme)
        draw_mixed(d, R(136, y), header, 33*S, TITLE_C, bold=True)
        y += 42
        for line in wrap_mixed(body, 30*S, 846*S):
            draw_mixed(d, R(136, y), line, 30*S, BODY_C)
            y += 38
        y += 6

    # 底部觀察框
    label, text = spec['takeaway']
    lines = wrap_mixed(text, 30*S, 826*S)
    box_h = 16 + 40 + len(lines)*38 + 14
    y1 = 988 - box_h
    d.rounded_rectangle(R(90, y1, 990, 988), radius=12*S, fill=tint(theme, 0.10))
    d.rounded_rectangle(R(90, y1, 98+8, 988), radius=4*S, fill=theme)
    draw_mixed(d, R(128, y1+16), label, 31*S, theme, bold=True)
    ty = y1 + 58
    for line in lines:
        draw_mixed(d, R(128, ty), line, 30*S, BODY_C)
        ty += 38
    if y > y1 - 6:
        print(f'  ⚠️ overflow: bullets end {y} > takeaway top {y1}  ({path})')

    draw_mixed(d, R(64, 1018), '德國知識小種子', 30*S, SUB_C)
    draw_foot_date(d, R, week_label, date_label)
    draw_mixed(d, R(1016, 1018), 'Das deutsche Wissen', 30*S, SUB_C, anchor='right')

    img = img.resize((W, H), Image.LANCZOS)
    img.save(path, 'PNG')
    print('✅', path)

# ── 純圖表版型（成對長條圖，兩屆選舉比較）──────────────────
# 配色以 dataviz 六項檢查驗過：橙 #D4740E（舊）× 藍 #2563EB（新）
# 於淺色底通過亮度帶、彩度、色盲分離（protan ΔE 32.0）、一般視覺與對比度。
SERIES_OLD, SERIES_NEW = '#D4740E', '#2563EB'
GRID_C = '#E3DFD8'

# ── 對照表版型（多方案／多情境逐項比較）──────────────────
# 一到兩張表格＋底部結論列。儲存格可寫 (文字, True) 讓它以主題色粗體強調。
# 欄寬用比例（widths，總和 1.0）；儲存格過長會自動縮字級，縮到底仍超出就出聲警告。

def make_table_card(spec, path, week_label='W?', date_label=''):
    """對照表：表頭列＋資料列，適合「A 方案 vs B 方案」的逐項比較"""
    theme = spec['theme']
    img = Image.new('RGB', (W*S, H*S), BG)
    d = ImageDraw.Draw(img)
    def R(*v):
        return [x*S for x in v]

    d.rectangle(R(0, 0, W, 40), fill=theme)
    d.rectangle(R(0, H-12, W, H), fill=theme)
    d.rounded_rectangle(R(36, 60, W-36, 1002), radius=28*S, fill=CARD,
                        outline=BORDER, width=2*S)

    bx = 100
    for label, filled in spec['badges']:
        tw = mixed_width(label, 30*S, bold=True)
        bw = tw/S + 52
        if filled:
            d.rounded_rectangle(R(bx, 100, bx+bw, 146), radius=23*S, fill=theme)
            draw_mixed_vcentered(d, R(bx+26, 123), label, 30*S, 'white', bold=True)
        else:
            d.rounded_rectangle(R(bx, 100, bx+bw, 146), radius=23*S, outline=theme, width=3*S)
            draw_mixed_vcentered(d, R(bx+26, 123), label, 30*S, theme, bold=True)
        bx += bw + 18
    paste_wordmark(img)

    tsize = 58
    while mixed_width(spec['title'], tsize*S, bold=True) > 884*S and tsize > 42:
        tsize -= 2
    draw_mixed(d, R(100, 178 + (58-tsize)//2), spec['title'], tsize*S, TITLE_C, bold=True)
    ssize = 32
    while mixed_width(spec['subtitle'], ssize*S) > 884*S and ssize > 24:
        ssize -= 1
    draw_mixed(d, R(100, 266), spec['subtitle'], ssize*S, SUB_C)  # 與標題留 ≥1.3 倍字級的行距

    X1, X2 = 100, 980
    y = 324
    for t in spec['tables']:
        draw_mixed(d, R(X1, y), t['caption'], 31*S, theme, bold=True)
        y += 38
        widths = [w*(X2-X1) for w in t['widths']]
        head_h, row_h = 40, 38
        n_rows = len(t['rows'])
        # 外框（僅四角圓，避免與內部分隔線打架）
        d.rounded_rectangle(R(X1, y, X2, y+head_h+n_rows*row_h), radius=10*S,
                            fill='white', outline=BORDER, width=2*S)
        # 表頭底色
        d.rounded_rectangle(R(X1, y, X2, y+head_h), radius=10*S, fill=tint(theme, 0.16),
                            corners=(True, True, False, False))
        cx = X1
        for w, label in zip(widths, t['cols']):
            fs = 25
            while mixed_width(label, fs*S, bold=True) > (w-18)*S and fs > 19:
                fs -= 1
            draw_mixed_vcentered(d, R(cx+w/2, y+head_h/2), label, fs*S, theme,
                                 bold=True, anchor='center')
            cx += w
        # 資料列
        ry = y + head_h
        for i, row in enumerate(t['rows']):
            if i % 2 == 1:
                d.rectangle(R(X1+2, ry, X2-2, ry+row_h), fill='#FAF9F6')
            cx = X1
            for j, (w, cell) in enumerate(zip(widths, row)):
                text, emph = cell if isinstance(cell, tuple) else (cell, False)
                fs = 25
                while mixed_width(text, fs*S, bold=emph) > (w-18)*S and fs > 18:
                    fs -= 1
                if mixed_width(text, fs*S, bold=emph) > (w-18)*S:
                    print(f'  ⚠️ 儲存格過寬: 「{text}」縮到 {fs}px 仍超出欄寬  ({path})')
                col = theme if emph else (TITLE_C if j == 0 else BODY_C)
                draw_mixed_vcentered(d, R(cx+w/2, ry+row_h/2), text, fs*S, col,
                                     bold=(emph or j == 0), anchor='center')
                cx += w
            if i < n_rows - 1:
                d.line(R(X1+8, ry+row_h, X2-8, ry+row_h), fill=BORDER, width=2*S)
            ry += row_h
        # 直向欄線
        cx = X1
        for w in widths[:-1]:
            cx += w
            d.line(R(cx, y+4, cx, ry-4), fill=BORDER, width=2*S)
        y = ry + 20

    # 底部結論列
    label, text = spec['note']
    lines = wrap_mixed(text, 29*S, 806*S)
    box_h = 16 + 38 + len(lines)*36 + 14
    y1 = 988 - box_h
    if y > y1 - 6:
        print(f'  ⚠️ overflow: 表格底 {y} > 結論列頂 {y1}  ({path})')
    d.rounded_rectangle(R(90, y1, 990, 988), radius=12*S, fill=tint(theme, 0.10))
    d.rounded_rectangle(R(90, y1, 98+8, 988), radius=4*S, fill=theme)
    draw_mixed(d, R(128, y1+14), label, 30*S, theme, bold=True)
    ty = y1 + 54
    for line in lines:
        draw_mixed(d, R(128, ty), line, 29*S, BODY_C)
        ty += 36

    draw_mixed(d, R(64, 1018), '德國知識小種子', 30*S, SUB_C)
    draw_foot_date(d, R, week_label, date_label)
    draw_mixed(d, R(1016, 1018), 'Das deutsche Wissen', 30*S, SUB_C, anchor='right')

    img = img.resize((W, H), Image.LANCZOS)
    img.save(path, 'PNG')
    print('✅', path)

def make_chart_card(spec, path, week_label='W?', date_label=''):
    """成對水平長條圖：同一組類別的兩期數值比較（無 bullets／stats／觀察框）"""
    theme = spec['theme']
    img = Image.new('RGB', (W*S, H*S), BG)
    d = ImageDraw.Draw(img)
    def R(*v):
        return [x*S for x in v]

    d.rectangle(R(0, 0, W, 40), fill=theme)
    d.rectangle(R(0, H-12, W, H), fill=theme)
    d.rounded_rectangle(R(36, 60, W-36, 1002), radius=28*S, fill=CARD,
                        outline=BORDER, width=2*S)

    bx = 100
    for label, filled in spec['badges']:
        tw = mixed_width(label, 30*S, bold=True)
        bw = tw/S + 52
        y1, y2 = 100, 146
        if filled:
            d.rounded_rectangle(R(bx, y1, bx+bw, y2), radius=23*S, fill=theme)
            draw_mixed_vcentered(d, R(bx+26, (y1+y2)/2), label, 30*S, 'white', bold=True)
        else:
            d.rounded_rectangle(R(bx, y1, bx+bw, y2), radius=23*S, outline=theme, width=3*S)
            draw_mixed_vcentered(d, R(bx+26, (y1+y2)/2), label, 30*S, theme, bold=True)
        bx += bw + 18

    paste_wordmark(img)

    tsize = 62
    while mixed_width(spec['title'], tsize*S, bold=True) > 884*S and tsize > 46:
        tsize -= 2
    draw_mixed(d, R(100, 186 + (62-tsize)//2), spec['title'], tsize*S, TITLE_C, bold=True)
    if mixed_width(spec['title'], tsize*S, bold=True) > 884*S:
        print(f'  ⚠️ title clipped: 縮到 {tsize}px 仍超出 884px，請改短標題  ({path})')
    ssize = 36
    while mixed_width(spec['subtitle'], ssize*S) > 884*S and ssize > 27:
        ssize -= 1
    draw_mixed(d, R(100, 266 + (36-ssize)//2), spec['subtitle'], ssize*S, SUB_C)
    if mixed_width(spec['subtitle'], ssize*S) > 884*S:
        print(f'  ⚠️ subtitle clipped: 縮到 {ssize}px 仍超出 884px，請改短副標  ({path})')

    # 圖例（兩組數列一律附圖例，識別不靠顏色單一管道）
    lx, ly_mid = 100, 348
    for col, name in ((SERIES_OLD, spec['label_old']), (SERIES_NEW, spec['label_new'])):
        d.rounded_rectangle(R(lx, ly_mid-9, lx+26, ly_mid+9), radius=4*S, fill=col)
        draw_mixed_vcentered(d, R(lx+36, ly_mid), name, 27*S, BODY_C, bold=True)
        lx += 36 + mixed_width(name, 27*S, bold=True)/S + 34

    # 繪圖區幾何：全部由這幾個常數推導，勿在下方手動加 offset
    X0, X1 = 258, 780          # 長條起點與滿刻度（右側留給變化欄）
    VMAX = spec.get('vmax', 46)
    rows = spec['rows']
    TOP, ROW_H = 376, 68       # 第一列上緣、列高
    BAR_H, BAR_GAP = 22, 6     # 長條厚度、同列兩條之間的底色間隙
    PAIR_H = BAR_H*2 + BAR_GAP
    def vx(v):
        return X0 + (X1 - X0) * v / VMAX
    def pair_top(i):           # 一列內的兩條長條，在列高中垂直置中
        return TOP + i*ROW_H + (ROW_H - PAIR_H) / 2

    plot_bot = pair_top(len(rows)-1) + PAIR_H

    # recessive 格線（畫在長條之下）＋底部刻度
    for g in range(0, int(VMAX)+1, 10):
        gx = vx(g)
        d.line(R(gx, TOP + 2, gx, plot_bot + 10), fill=GRID_C, width=2*S)
        draw_mixed_vcentered(d, R(gx, plot_bot + 38), f'{g}%', 22*S, FOOT_C, anchor='center')

    for i, (name, v_old, v_new, delta) in enumerate(rows):
        pt = pair_top(i)
        mid = pt + PAIR_H / 2
        # 類別名與變化量都對齊「兩條長條的共同中線」
        draw_mixed_vcentered(d, R(100, mid), name, 30*S, TITLE_C, bold=True)
        for k, (v, col) in enumerate(((v_old, SERIES_OLD), (v_new, SERIES_NEW))):
            by = pt + k*(BAR_H + BAR_GAP)
            if v is None:                       # 該屆尚未成立 → 不畫長條，只標記
                draw_mixed_vcentered(d, R(X0 + 6, by + BAR_H/2), '—', 26*S, FOOT_C)
                continue
            bx1 = max(vx(v), X0 + 8)
            d.rounded_rectangle(R(X0, by, bx1, by + BAR_H), radius=4*S, fill=col)
            # 數值標籤對齊「該條長條自己的中線」
            draw_mixed_vcentered(d, R(bx1 + 14, by + BAR_H/2), f'{v:.1f}%', 26*S, BODY_C, bold=True)
        draw_mixed_vcentered(d, R(990, mid), delta, 29*S, BODY_C, bold=True, anchor='right')

    # 圖表註腳
    ny = plot_bot + 70
    for line in spec.get('notes', ()):
        draw_mixed(d, R(100, ny), line, 24*S, SUB_C)
        ny += 32

    draw_mixed(d, R(64, 1018), '德國知識小種子', 30*S, SUB_C)
    draw_foot_date(d, R, week_label, date_label)
    draw_mixed(d, R(1016, 1018), 'Das deutsche Wissen', 30*S, SUB_C, anchor='right')

    if ny > 996:
        print(f'  ⚠️ overflow: 註腳結束 {ny} 已超出卡片下緣  ({path})')

    img = img.resize((W, H), Image.LANCZOS)
    img.save(path, 'PNG')
    print('✅', path)

# ════════════════════════════════════════════════════════════
# 每週卡片內容（範本：W29）——之後每週改這一段即可
# ════════════════════════════════════════════════════════════
WEEK = 'W53'
DATE_RANGE = '2026/12/28-2027/01/03'

CARDS = [
 dict(
  theme='#D4740E', badges=[('荷包', True), ('1/1 生效', False)], illu='fuelrise',
  title='燃油減稅到期，油價上限 1/6 才生效',
  subtitle='1/1–1/5 減稅與上限都沒有，跨年後油價恐先上揚',
  stats=[('16.7 ct', '每公升減稅額（含加值稅）'),
         ('1/6 中午', '首批法定最高價生效')],
  bullets=[
   ('減稅到期', '能源稅每公升減免 14.04 ct、含加值稅約 16.7 ct，12/31 到期；「中午 12 點才能漲價」的規定同時結束。'),
   ('上限怎麼算', '聯邦卡特爾署每個工作日以批發價＋固定毛利（E10 12.2 ct、E5 15.3 ct、柴油 16.1 ct）＋加值稅算出最高價。'),
   ('年底行情', 'ADAC：柴油全國均價每公升 €2.075；自由加油站協會預估跨年後每公升再貴 7–10 ct。'),
  ],
  takeaway=('因應建議', '非必要可延到 1/6 中午後再加油；上限是「最高價」不是固定價，各站仍可賣得更便宜，比價 App 照樣有用。'),
  file='W53_圖卡1_燃油減稅到期油價上限一月六日.png'),
 dict(
  theme='#2563EB', badges=[('健保', True), ('1/1 生效', False)], illu='healthcardup',
  title='健保附加保費：AOK PLUS 漲到 3.38%',
  subtitle='TK 維持 2.69%；保費調漲的健保公司，會員 1/31 前可特別解約',
  stats=[('3.38%', 'AOK PLUS 費率（原 3.10%）'),
         ('2.9%', '聯邦衛生部公布的平均值')],
  bullets=[
   ('調漲', 'AOK PLUS（薩克森邦 Sachsen、圖林根邦 Thüringen）12/18 決議調升 0.28 個百分點，約 350 萬人受影響。'),
   ('不變', 'TK 12/18 決議維持 2.69%，低於平均；據比價網站整理，DAK 3.20%、Barmer 3.29% 也維持不變。'),
   ('特別解約權', '1 月起調漲的健保公司，會員可在 1/31 前解約換保，但仍須等兩個月的預告期。'),
  ],
  takeaway=('數據解讀', '月薪 €4,000 時，費率多 0.28 個百分點，受僱者每月約多付 €5.60；健保公司不一定寄通知，自己查最準。'),
  file='W53_圖卡2_健保附加保費AOKPLUS調升.png'),
 dict(
  theme='#C0392B', badges=[('荷包', True), ('1/1 生效', False)], illu='stampletter',
  title='郵資 1 月起調漲：標準信從 €0.95 變 €1.15',
  subtitle='聯邦網路局 12/18 暫時核准，最終決定預計 2027 年春天',
  stats=[('€1.15', '標準信（現行 €0.95）'),
         ('+21%', '標準信漲幅')],
  bullets=[
   ('明信片', '明信片同樣漲到 €1.15；緊湊信（Kompaktbrief）從 €1.10 調到 €1.25。'),
   ('寄國外', '寄往國外的標準信改為 €1.45。'),
   ('原因', '德國郵政（Deutsche Post）稱信件量持續下滑，人事、能源與基礎設施成本上升。'),
  ],
  takeaway=('因應建議', '舊郵票繼續有效，€0.95 的舊票再補一張 20 分郵票即可；大型信件的新價各家報導不一，寄前以德國郵政官網為準。'),
  file='W53_圖卡3_郵資標準信一點一五.png'),
 dict(
  theme='#0D9488', badges=[('汽車產業', True), ('供應商', False)], illu='bearing',
  title='汽車供應商年底連環破產',
  subtitle='STP、Quarder 各約 350 人受影響；EY：汽車業一年少 36,100 個職位',
  stats=[('36,100', '汽車業一年減少的職位'),
         ('-17.2%', '2019 年以來就業縮減')],
  bullets=[
   ('STP', '北萊茵-西發利亞邦（Nordrhein-Westfalen）Plettenberg 的鍛造廠申請破產；公司稱大客戶把訂單移往國外。'),
   ('Quarder', '同邦 Espelkamp 的 Erwin Quarder 以自主管理（Eigenverwaltung）重整，車廠延後或取消新車專案。'),
   ('Marquardt', '巴登-符騰堡邦（Baden-Württemberg）的電子零件廠宣布，總部約 1,600 個職位中數百個將在 2030 年前移出。'),
  ],
  takeaway=('觀察重點', '破產不等於關廠，員工最多可領三個月破產給付（Insolvenzgeld）；福斯勞資 1/7 第三輪協商。'),
  file='W53_圖卡4_汽車供應商連環破產.png'),
 dict(
  theme='#7C3AED', badges=[('司法', True), ('庇護新制', False)], illu='airportjustice',
  title='憲法法院：機場庇護程序不能只做草率審查',
  subtitle='兩名索馬利亞女性在法蘭克福機場申請庇護，憲法訴願成功',
  stats=[('2 件', '憲法訴願勝訴（12/21 裁定）'),
         ('6/12', '歐盟共同庇護新制上路')],
  bullets=[
   ('案情', '兩人 2026 年 6、7 月自中國搭機抵達法蘭克福機場、停留在過境區，聯邦移民與難民署（BAMF）以「顯無理由」駁回。'),
   ('裁定', '法蘭克福行政法院駁回暫時權利保護聲請；憲法法院認定只做概括審查，侵害有效權利保護的基本權。'),
   ('基準', '程序即使依歐盟法進行，德國《基本法》的基本權仍須遵守，歐盟法不能是唯一標準。'),
  ],
  takeaway=('政策觀察', '裁定沒有全面否定邊境程序，也不決定個案能否獲得庇護；但法院審理機場案件時，須實質檢視事實與法律。'),
  file='W53_圖卡5_憲法法院機場庇護程序.png'),
]

# 備用卡：不屬於本週正式圖卡，只用 --backup 產出（版主決定是否換入正式週報）
BACKUP_CARDS = []

# ── 邦名德文全名檢查 ────────────────────────────────────────
# CLAUDE.md 鐵則：提到聯邦邦一律寫「◯◯邦」並附德文全名，不可只給簡寫或只有中文。
# 目測會漏（W36 第 6 張就漏了），故在產圖時自動掃描每張卡的全部文字。
STATES = {
    '梅克倫堡-佛波門': 'Mecklenburg-Vorpommern',
    '北萊茵-西發利亞': 'Nordrhein-Westfalen',
    '什勒斯維希-霍爾斯坦': 'Schleswig-Holstein',
    '下薩克森': 'Niedersachsen',
    '巴登-符騰堡': 'Baden-Württemberg',
    '萊茵蘭-普法茲': 'Rheinland-Pfalz',
    '薩克森-安哈特': 'Sachsen-Anhalt',
    '圖林根': 'Thüringen',
    '巴伐利亞': 'Bayern',
    '黑森': 'Hessen',
    '薩爾蘭': 'Saarland',
    '布蘭登堡': 'Brandenburg',
    '不來梅': 'Bremen',
    '漢堡': 'Hamburg',
    '柏林': 'Berlin',
    '薩克森': 'Sachsen',          # 需排在「下薩克森」「薩克森-安哈特」之後比對
}

def check_states(spec):
    """卡片提到某邦卻沒附德文全名時出聲警告"""
    blob = ' '.join([spec['title'], spec['subtitle'],
                     ' '.join(l for b in spec['badges'] for l in (b[0],)),
                     ' '.join(h + b for h, b in spec.get('bullets', ())),
                     ' '.join(spec.get('takeaway', ())),
                     ' '.join(str(v) for r in spec.get('rows', ()) for v in r[:1]),
                     ' '.join(spec.get('notes', ()))])
    seen = ''
    for zh, de in STATES.items():
        # 先扣掉已比對過的長邦名，避免「薩克森」誤命中「下薩克森」「薩克森-安哈特」
        probe = blob
        for longer in seen.split('|'):
            if longer:
                probe = probe.replace(longer, '')
        if (zh + '邦') in probe and de not in blob:
            print(f"  ⚠️ 邦名缺德文: 提到「{zh}邦」但全卡未出現 {de}  ({spec['file']})")
        seen += '|' + zh


_notdef_cache = {}
def _notdef(font):
    """該字型的 .notdef（豆腐框）像素樣本"""
    key = id(font)
    if key not in _notdef_cache:
        _notdef_cache[key] = bytes(font.getmask('\uffff'))
    return _notdef_cache[key]

def check_glyphs(spec):
    """掃描卡片所有文字，揪出會渲染成 .notdef 豆腐框的缺字

    踩過的雷：U+2212 MINUS SIGN「−」在本機 Noto Sans 沒有字符，
    但 getmask() 仍回傳豆腐框的尺寸，光看寬度看不出問題，圖上才會露餡。
    這裡以「已知一定缺字」的字元取得豆腐框尺寸當基準來比對。
    """
    texts = [spec['title'], spec['subtitle']]
    texts += [b[0] for b in spec['badges']]
    texts += [h for h, _ in spec.get('bullets', ())] + [b for _, b in spec.get('bullets', ())]
    texts += list(spec.get('takeaway', ())) + list(spec.get('notes', ()))
    texts += [str(v) for r in spec.get('rows', ()) for v in r]
    texts += [spec.get('label_old', ''), spec.get('label_new', '')]
    texts += [n for n, _ in spec.get('stats', ())] + [l for _, l in spec.get('stats', ())]

    bad = set()
    for t in texts:
        for ch in set(t):
            if ch.isspace():
                continue
            f = cjk(40, True) if is_cjk_char(ch) else lat(40, True)
            # 只比尺寸會誤判：CJK 字符本身就是全形方塊，與豆腐框同尺寸。
            # 必須比對實際像素。
            if bytes(f.getmask(ch)) == _notdef(f):
                bad.add(ch)
    for ch in sorted(bad):
        print(f"  ⚠️ 缺字: 「{ch}」(U+{ord(ch):04X}) 在字型中不存在，會印成豆腐框  ({spec['file']})")

if __name__ == '__main__':
    import os, sys
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    OUT = args[0] if args else '.'
    os.makedirs(OUT, exist_ok=True)
    cards = BACKUP_CARDS if '--backup' in sys.argv else CARDS
    for c in cards:
        check_states(c)
        check_glyphs(c)
        render = make_chart_card if c.get('kind') == 'chart' else make_card
        render(c, os.path.join(OUT, c['file']), WEEK, DATE_RANGE)
