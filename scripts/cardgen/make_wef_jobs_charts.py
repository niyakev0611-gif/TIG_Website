# -*- coding: utf-8 -*-
"""世界經濟論壇《未來就業報告 2027》— 自繪數據圖表（畫風A：報紙數據版）
================================================================
社群貼文不放報告原圖截圖（WEF 授權限非商業、平台條款要求再授權），
改用報告公開的數字自己重畫。用戶 2026/12/18 從三種試作畫風中選定
「報紙數據版」（試作見 style_lab_wef.py）：
  - 全版米白 #FBFAF7、不加卡片外框；上方粗黑線、下方細黑線收邊
  - 標題用 Noto Serif CJK TC Bold；內文、數字仍用 Noto Sans
  - 只用兩色：重點深青 #0B5D63、對照橙 #D4740E；比較用的次要數列用暖灰 #B9B3A8
  - 長條為細直角條；右上保留品牌手寫 lockup

  1. 成長與衰退最快的職位（圖 2.1，只取報告內文有寫明數字者）
  2. 德國 vs 全球：雇主對貿易壁壘的淨影響分數（德國專頁）
  3. 雇主評估求職者的方式，2023 vs 2027（圖 5.8）
  4. 技能需求淨增幅度（圖 3.6）

用法：python3 scripts/cardgen/make_wef_jobs_charts.py <輸出資料夾>
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

from make_weekly_cards import W, H, S, mixed_width, draw_mixed, draw_mixed_vcentered, wrap_mixed

PAPER, INK, MUTED, RULE = '#FBFAF7', '#14161A', '#5B616B', '#D7D2C8'
TEAL, ORANGE, GREY = '#0B5D63', '#D4740E', '#B9B3A8'
SERIES_NEW, SERIES_OLD = TEAL, ORANGE   # 與舊版欄位名稱相容
SERIF_B = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
if not os.path.exists(SERIF_B):   # macOS：Homebrew 字型
    SERIF_B = os.path.expanduser('~/Library/Fonts/NotoSerifCJKtc-Bold.otf')
LOCKUP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brand_lockup.png')
SOURCE = '資料：World Economic Forum《Future of Jobs Report 2027》'


def serif(size):
    try:
        return ImageFont.truetype(SERIF_B, size, index=3)
    except OSError:
        return ImageFont.truetype(SERIF_B, size)


def frame(spec):
    img = Image.new('RGB', (W*S, H*S), PAPER)
    d = ImageDraw.Draw(img)

    def R(*v):
        return [x*S for x in v]

    draw_mixed(d, R(72, 64), spec['kicker'], 26*S, TEAL, bold=True)
    lk = Image.open(LOCKUP).convert('RGBA')
    w = 250*S
    lk = lk.resize((w, round(lk.height*w/lk.width)), Image.LANCZOS)
    img.paste(lk, (1008*S - w, 50*S), lk)
    d.line(R(72, 112, 1008, 112), fill=INK, width=3*S)
    size = 70
    while d.textlength(spec['title'], font=serif(size*S)) > 936*S and size > 50:
        size -= 2
    d.text(R(72, 132 + (70-size)//2), spec['title'], font=serif(size*S), fill=INK)
    ssize = 30
    while mixed_width(spec['subtitle'], ssize*S) > 936*S and ssize > 24:
        ssize -= 1
    draw_mixed(d, R(72, 232), spec['subtitle'], ssize*S, MUTED)
    return img, d, R


def footer_top(spec):
    n = len(spec.get('notes', ())) + 1
    return 1010 - 32*n - 16


def finish(img, d, R, spec, chart_bottom, out):
    ft = footer_top(spec)
    if chart_bottom > ft - 10:
        print(f"  ⚠️ overflow: 圖表結束 {chart_bottom} 壓到頁尾 {ft}  ({spec['file']})")
    d.line(R(72, ft, 1008, ft), fill=INK, width=2*S)
    y = ft + 14
    for line in spec.get('notes', ()):
        draw_mixed(d, R(72, y), line, 21*S, MUTED)
        y += 32
    src = spec.get('source', SOURCE)
    draw_mixed(d, R(72, y), src, 21*S, MUTED)
    if mixed_width(src, 21*S)/S < 680:          # 來源太長時省略頁尾德文品牌（右上已有 lockup）
        draw_mixed(d, R(1008, y), 'Das deutsche Wissen', 21*S, MUTED, anchor='right')
    if mixed_width(src, 21*S)/S > 936:
        print(f"  ⚠️ 來源行過長：{spec['file']}")
    img.resize((W, H), Image.LANCZOS).save(os.path.join(out, spec['file']), 'PNG')
    print('✓', spec['file'])


def grid(d, R, x0, x1, vmax, step, top, bot, fmt):
    for g in range(0, vmax+1, step):
        gx = x0 + (x1-x0)*g/vmax
        d.line(R(gx, top, gx, bot), fill=RULE, width=1*S)
        draw_mixed_vcentered(d, R(gx, bot + 20), fmt(g), 20*S, MUTED, anchor='center')


# ── 分組單列長條（各組一色，同一刻度）────────────────────────
def grouped_bars(spec, out):
    """分組長條。group = (標題, 顏色, 項目[, 該組 vmax])；項目 = (名稱, 值, 標籤[, 顏色])。
    spec['ticks']=False 時不畫刻度（各組單位不同時用）。"""
    img, d, R = frame(spec)
    X0, X1, VMAX = spec['x0'], spec.get('x1', 900), spec['vmax']
    ROW_H, HEAD_H = spec.get('row_h', 40), spec.get('head_h', 50)
    y, rows = spec.get('top', 300), []
    for g in spec['groups']:
        head, col, items = g[:3]
        gmax = g[3] if len(g) > 3 else VMAX
        if head:
            draw_mixed_vcentered(d, R(72, y + 24), head, 28*S, '#8A8378' if col == GREY else col, bold=True)
            hw = mixed_width(head, 28*S, bold=True)/S
            d.line(R(72 + hw + 20, y + 25, 1008, y + 25), fill=RULE, width=2*S)
            y += HEAD_H
        for item in items:
            c = item[3] if len(item) > 3 else col
            rows.append((y, c, gmax) + tuple(item[:3]))
            y += ROW_H
        y += 8
    bot = y - 8
    if spec.get('ticks', True):
        grid(d, R, X0, X1, VMAX, spec['step'], spec.get('top', 300) + HEAD_H, bot, spec['tick'])
        bot += 40
    for ry, col, gmax, name, v, lab in rows:
        mid = ry + ROW_H/2
        draw_mixed_vcentered(d, R(X0 - 20, mid), name, 27*S, INK, anchor='right')
        bx = X0 + (X1-X0)*abs(v)/gmax
        d.rectangle(R(X0, mid - 8, bx, mid + 8), fill=col)
        draw_mixed_vcentered(d, R(bx + 12, mid), lab, 26*S, MUTED if col == GREY else INK, bold=True)
    finish(img, d, R, spec, bot, out)


# ── 雙向成對長條（有正有負，零軸在中間）──────────────────────
def diverging_pairs(spec, out):
    img, d, R = frame(spec)
    (c_a, name_a), (c_b, name_b) = spec['series']
    lx, ly = 72, 312
    for col, name in ((c_a, name_a), (c_b, name_b)):
        d.rectangle(R(lx, ly - 7, lx + 30, ly + 7), fill=col)
        draw_mixed_vcentered(d, R(lx + 40, ly), name, 25*S, INK, bold=True)
        lx += 40 + mixed_width(name, 25*S, bold=True)/S + 36
    X0, X1, VMIN, VMAX = spec['x0'], spec.get('x1', 960), spec['vmin'], spec['vmax']
    TOP, ROW_H, BAR_H, GAP = 348, spec.get('row_h', 84), 16, 6
    PAIR = BAR_H*2 + GAP

    def xv(v):
        return X0 + (X1 - X0)*(v - VMIN)/(VMAX - VMIN)
    rows = spec['rows']
    bot = TOP + len(rows)*ROW_H
    for g in range(VMIN, VMAX + 1, spec['step']):
        d.line(R(xv(g), TOP, xv(g), bot), fill=INK if g == 0 else RULE, width=(2 if g == 0 else 1)*S)
        draw_mixed_vcentered(d, R(xv(g), bot + 20), f'{g:+d}' if g else '0', 20*S, MUTED, anchor='center')
    for i, (name, va, vb) in enumerate(rows):
        top = TOP + i*ROW_H
        if i:
            d.line(R(72, top, 1008, top), fill=RULE, width=1*S)
        p = top + (ROW_H - PAIR)/2
        draw_mixed_vcentered(d, R(X0 - 20, p + PAIR/2), name, 25*S, INK, bold=True, anchor='right')
        for k, (v, col) in enumerate(((va, c_a), (vb, c_b))):
            by = p + k*(BAR_H + GAP)
            x0, x1 = sorted((xv(0), xv(v)))
            d.rectangle(R(x0, by, max(x1, x0 + 3), by + BAR_H), fill=col)
            lab = f'{v:+d}' if v else '0'
            tc = MUTED if col == GREY else INK
            if v >= 0:
                draw_mixed_vcentered(d, R(x1 + 8, by + BAR_H/2), lab, 21*S, tc, bold=True)
            else:
                draw_mixed_vcentered(d, R(x0 - 8, by + BAR_H/2), lab, 21*S, tc, bold=True, anchor='right')
    finish(img, d, R, spec, bot + 40, out)


# ── 資訊卡（報紙數據版）：兩個大數字＋三段重點＋觀察框 ──────────
def info_card(spec, out):
    """spec: kicker, title, subtitle, accent, stats=[(數字, 說明)]×2,
    bullets=[(小標, 內文)], takeaway=(標籤, 內文), source, file
    各區塊間距依剩餘空間平均分配，避免上擠下空。"""
    img, d, R = frame(spec)
    acc = spec.get('accent', TEAL)
    BF, BL = 26, 38                      # 內文字級、行高
    bl = [wrap_mixed(body, BF*S, 908*S) for _, body in spec['bullets']]
    lab, txt = spec['takeaway']
    tl = wrap_mixed(txt, 25*S, 900*S)
    th = 52 + 36*len(tl)
    content = 140 + sum(44 + BL*len(x) for x in bl) + th
    avail = footer_top(spec) - 30 - 300
    gap = max(18, (avail - content) / (len(bl) + 1))
    y = 300
    for i, (num, lab2) in enumerate(spec['stats']):
        cx = 72 + i*480
        d.line(R(cx, y, cx + 444, y), fill=acc, width=4*S)
        size = 68
        while mixed_width(num, size*S, bold=True) > 440*S:
            size -= 4
        draw_mixed(d, R(cx, y + 14), num, size*S, acc, bold=True)
        draw_mixed(d, R(cx, y + 108), lab2, 24*S, MUTED)
    y += 140 + gap
    for (head, _), lines in zip(spec['bullets'], bl):
        d.rectangle(R(72, y + 9, 84, y + 21), fill=acc)
        draw_mixed(d, R(100, y), head, 28*S, INK, bold=True)
        y += 44
        for line in lines:
            draw_mixed(d, R(100, y), line, BF*S, INK)
            y += BL
        y += gap
    d.rectangle(R(72, y, 78, y + th), fill=acc)
    draw_mixed(d, R(100, y + 8), lab, 25*S, acc, bold=True)
    for k, line in enumerate(tl):
        draw_mixed(d, R(100, y + 48 + 36*k), line, 25*S, INK)
    finish(img, d, R, spec, y + th + 10, out)


# ── 新聞卡（報紙數據版）：一個主數字＋一組長條＋一段觀察 ────────
def news_card(spec, out):
    """與數據圖表同一套視覺語言：主數字（hero）→ 小長條圖 → 觀察段落。
    spec: kicker, title, subtitle, accent,
          hero=(數字, 說明, 補充), chart_head, rows=[(名稱, 值, 標籤[, 顏色])], vmax,
          takeaway=(標籤, 內文), source, file
    長條顏色：未指定時正值深青、負值橙色。"""
    img, d, R = frame(spec)
    acc = spec.get('accent', TEAL)
    rows = spec['rows']
    ROW_H = spec.get('row_h', 46)
    lab, txt = spec['takeaway']
    tl = wrap_mixed(txt, 25*S, 936*S)
    content = 150 + 54 + ROW_H*len(rows) + 40 + 40 + 36*len(tl)
    avail = footer_top(spec) - 24 - 300
    gap = max(20, (avail - content) / 3)
    # 主數字
    y = 300
    d.line(R(72, y, 1008, y), fill=acc, width=4*S)
    num, cap, sub = spec['hero']
    nsize = 112
    while mixed_width(num, nsize*S, bold=True) > 600*S:
        nsize -= 6
    draw_mixed(d, R(72, y + 12), num, nsize*S, acc, bold=True)
    cx = 72 + mixed_width(num, nsize*S, bold=True)/S + 40
    draw_mixed(d, R(cx, y + 40), cap, 29*S, INK, bold=True)
    draw_mixed(d, R(cx, y + 84), sub, 24*S, MUTED)
    if cx + mixed_width(cap, 29*S, bold=True)/S > 1008 or cx + mixed_width(sub, 24*S)/S > 1008:
        print(f"  ⚠️ 主數字說明過長：{spec['file']}")
    y += 150 + gap
    # 小長條圖
    head = spec['chart_head']
    draw_mixed_vcentered(d, R(72, y + 20), head, 26*S, acc, bold=True)
    hw = mixed_width(head, 26*S, bold=True)/S
    d.line(R(72 + hw + 20, y + 21, 1008, y + 21), fill=RULE, width=2*S)
    y += 54
    X0, X1, VMAX = spec.get('x0', 380), spec.get('x1', 860), spec['vmax']
    for r in rows:
        name, v, vlab = r[:3]
        col = r[3] if len(r) > 3 else (TEAL if v >= 0 else ORANGE)
        mid = y + ROW_H/2
        draw_mixed_vcentered(d, R(X0 - 20, mid), name, 26*S, INK, anchor='right')
        bx = X0 + (X1 - X0)*abs(v)/VMAX
        d.rectangle(R(X0, mid - 8, max(bx, X0 + 3), mid + 8), fill=col)
        draw_mixed_vcentered(d, R(max(bx, X0 + 3) + 12, mid), vlab, 25*S,
                             MUTED if col == GREY else INK, bold=True)
        y += ROW_H
    y += gap
    # 觀察
    d.line(R(72, y, 1008, y), fill=RULE, width=2*S)
    y += 18
    draw_mixed(d, R(72, y), lab, 25*S, acc, bold=True)
    y += 40
    for line in tl:
        draw_mixed(d, R(72, y), line, 25*S, INK)
        y += 36
    finish(img, d, R, spec, y, out)


# ── 關鍵數字（2×2 大數字）──────────────────────────────────
def big_numbers(spec, out):
    """大數字格：每格 (數字, 標題, 說明行們, 顏色)，兩欄排列，列高可用 cell_h 調整"""
    img, d, R = frame(spec)
    cells = spec['cells']
    top, ch = 316, spec.get('cell_h', 290)
    nsize, lsize = spec.get('num_size', 86), spec.get('label_size', 28)
    for i, (num, label, sub, col) in enumerate(cells):
        cx = 72 + (i % 2)*480
        cy = top + (i // 2)*ch
        d.line(R(cx, cy, cx + 444, cy), fill=col, width=4*S)
        size = nsize
        while mixed_width(num, size*S, bold=True) > 440*S:
            size -= 4
        draw_mixed(d, R(cx, cy + 16), num, size*S, col, bold=True)
        ly = cy + 16 + round(nsize*1.45)
        draw_mixed(d, R(cx, ly), label, lsize*S, INK, bold=True)
        yy = ly + lsize + 16
        for line in sub:
            if mixed_width(line, 21*S)/S > 444:
                print(f"  ⚠️ 說明行過長：{line}")
            draw_mixed(d, R(cx, yy), line, 21*S, MUTED)
            yy += 30
    rows = (len(cells) + 1)//2
    finish(img, d, R, spec, top + rows*ch - 20, out)


# ── 成對長條（次要數列暖灰、重點數列深青）─────────────────────
def paired_bars(spec, out):
    img, d, R = frame(spec)
    (c_a, name_a), (c_b, name_b) = spec['series']
    lx, ly = 72, 312
    for col, name in ((c_a, name_a), (c_b, name_b)):
        d.rectangle(R(lx, ly - 7, lx + 30, ly + 7), fill=col)
        draw_mixed_vcentered(d, R(lx + 40, ly), name, 25*S, INK, bold=True)
        lx += 40 + mixed_width(name, 25*S, bold=True)/S + 36
    if spec.get('delta_head'):
        draw_mixed_vcentered(d, R(1008, ly), spec['delta_head'], 22*S, MUTED, anchor='right')
    X0, X1, VMAX = spec['x0'], spec.get('x1', 820), spec['vmax']
    TOP, ROW_H, BAR_H, GAP = 348, spec.get('row_h', 74), 16, 6
    PAIR = BAR_H*2 + GAP
    rows = spec['rows']

    def pt(i):
        return TOP + i*ROW_H + (ROW_H - PAIR)/2
    bot = pt(len(rows) - 1) + PAIR + 8
    grid(d, R, X0, X1, VMAX, spec['step'], TOP, bot, spec['tick'])
    for i, (name, va, vb, delta) in enumerate(rows):
        p = pt(i)
        mid = p + PAIR/2
        if i:
            d.line(R(72, TOP + i*ROW_H, 1008, TOP + i*ROW_H), fill=RULE, width=1*S)
        draw_mixed_vcentered(d, R(X0 - 20, mid), name, 26*S, INK, bold=True, anchor='right')
        for k, (v, col) in enumerate(((va, c_a), (vb, c_b))):
            by = p + k*(BAR_H + GAP)
            if v is None:
                draw_mixed_vcentered(d, R(X0 + 6, by + BAR_H/2), '（未列入）', 20*S, MUTED)
                continue
            bx = max(X0 + (X1-X0)*abs(v)/VMAX, X0 + 4)
            d.rectangle(R(X0, by, bx, by + BAR_H), fill=col)
            draw_mixed_vcentered(d, R(bx + 10, by + BAR_H/2), spec['fmt'](v), 22*S,
                                 INK if col != GREY else MUTED, bold=True)
        draw_mixed_vcentered(d, R(1008, mid), delta, 26*S, TEAL, bold=True, anchor='right')
    finish(img, d, R, spec, bot + 40, out)


pct = lambda g: f'{g}%'
CHARTS = [
 dict(kind=grouped_bars,
  kicker='就業趨勢　數據圖表',
  title='成長與衰退最快的職位',
  subtitle='雇主預估五年內各職位人數的增減幅度（以目前人數計）',
  x0=360, vmax=50, step=10, tick=pct, row_h=39,
  groups=[
   ('成長最快', SERIES_NEW, [
     ('資安管理專家', 44, '+44%'), ('流程自動化專家', 43, '+43%'),
     ('AI 與機器學習專家', 38, '+38%'), ('物聯網專家', 35, '+35%'),
     ('資料倉儲專家', 35, '+35%'), ('資訊安全分析師', 34, '+34%')]),
   ('衰退最快', SERIES_OLD, [
     ('郵務人員', -30, '-30%'), ('資料輸入員', -26, '-26%'),
     ('倉儲紀錄員', -25, '-25%'), ('網頁開發', -22, '-22%'),
     ('軟體測試', -16, '-16%'), ('收銀員', -16, '-16%')]),
  ],
  notes=('行政助理、會計記帳也在衰退前 15 名，報告未公布確切幅度，故未列入。',),
  file='WEF2027_圖表1_成長衰退職位.png'),
 dict(kind=paired_bars,
  kicker='德國專頁　數據圖表',
  title='德國企業比全球更擔心貿易壁壘',
  subtitle='淨影響分數：看壞的雇主比例減去看好的比例，負得越多越悲觀',
  series=[(GREY, '全球'), (TEAL, '德國')],
  x0=390, x1=820, vmax=100, step=20, row_h=104,
  tick=lambda g: '0' if g == 0 else f'-{g}', fmt=lambda v: f'-{abs(v)}',
  delta_head='德國比全球',
  rows=[('關稅與進口壁壘', -74, -96, '悲觀 +22'),
        ('出口管制', -64, -83, '悲觀 +19'),
        ('限制外資與技術流動', -55, -71, '悲觀 +16'),
        ('人口老化', -66, -53, '樂觀 +13'),
        ('產業政策與政府干預', -1, -50, '悲觀 +49')],
  notes=('這五項之中，只有人口老化是德國雇主比全球平均樂觀。',),
  file='WEF2027_圖表2_德國貿易壁壘.png'),
 dict(kind=paired_bars,
  kicker='招募趨勢　數據圖表',
  title='雇主怎麼評估求職者：學歷大幅退位',
  subtitle='認為該方式是前三有效評估方式的雇主比例',
  series=[(GREY, '2023 年版'), (TEAL, '2027 年版')],
  x0=330, x1=850, vmax=80, step=20, row_h=72,
  tick=pct, fmt=lambda v: f'{v}%', delta_head='變化',
  rows=[('工作經驗', 71, 64, '-7'),
        ('公司內部技能測驗', 47, 52, '+5'),
        ('專業證照', None, 42, '新增'),
        ('心理測驗', 27, 25, '-2'),
        ('大學學歷', 45, 23, '-22'),
        ('學徒制', 20, 20, '持平'),
        ('線上課程', 20, 14, '-6')],
  notes=('專業證照是 2027 年版新增的選項；變化單位為百分點。',),
  file='WEF2027_圖表3_招募評估方式.png'),
 dict(kind=grouped_bars,
  kicker='技能需求　數據圖表',
  title='哪些技能越來越重要？',
  subtitle='預期需求上升的雇主比例，減去預期下降的比例（淨增）',
  x0=400, vmax=80, step=20, tick=pct, row_h=44,
  groups=[
   ('淨增最多', TEAL, [
     ('AI 素養', 77, '+77'), ('AI、自動化與資料應用', 75, '+75'),
     ('資安與網路', 63, '+63'), ('科技素養', 58, '+58'),
     ('韌性與彈性', 57, '+57'), ('創意思考', 55, '+55'),
     ('分析思考', 53, '+53')]),
   ('排在後段', GREY, [
     ('程式設計', 12, '+12'), ('多語能力', 11, '+11')]),
  ],
  notes=('程式設計與多語能力仍在增加，但已不是雇主的投資重點；24% 雇主預期程式設計需求下降。',),
  file='WEF2027_圖表4_技能需求.png'),
]


if __name__ == '__main__':
    OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(OUT, exist_ok=True)
    for c in CHARTS:
        c['kind'](c, OUT)
