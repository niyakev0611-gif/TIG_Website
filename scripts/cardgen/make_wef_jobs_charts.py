# -*- coding: utf-8 -*-
"""世界經濟論壇《未來就業報告 2027》— 自繪長條圖圖卡
================================================================
社群貼文不放報告原圖截圖（WEF 授權限非商業、平台條款要求再授權），
改用報告公開的數字自己重畫。版面沿用 make_weekly_cards 的外框、badge、
手寫品牌 lockup 與頁尾；圖表配色沿用 make_chart_card 驗過的
橙 #D4740E × 藍 #2563EB 組合（色盲可分）。

  1. 成長與衰退最快的職位（圖 2.1，只取報告內文有寫明數字者）
  2. 德國 vs 全球：雇主對貿易壁壘的淨影響分數（德國專頁）
  3. 雇主評估求職者的方式，2023 vs 2027（圖 5.8）
  4. 技能需求淨增幅度（圖 3.6）

用法：python3 scripts/cardgen/make_wef_jobs_charts.py <輸出資料夾>
"""
import os
import sys

from PIL import Image, ImageDraw

from make_weekly_cards import (
    W, H, S, BG, CARD, BORDER, TITLE_C, SUB_C, BODY_C, FOOT_C,
    SERIES_OLD, SERIES_NEW, GRID_C,
    mixed_width, draw_mixed, draw_mixed_vcentered, paste_wordmark, tint,
)

LABEL = '就業趨勢'
DATE_RANGE = '2026/12'
SOURCE = '數據來源：World Economic Forum《Future of Jobs Report 2027》'


def frame(spec):
    """外框、badge、品牌 lockup、標題、副標——與 make_card 完全相同的幾何"""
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
        bw = mixed_width(label, 30*S, bold=True)/S + 52
        if filled:
            d.rounded_rectangle(R(bx, 100, bx+bw, 146), radius=23*S, fill=theme)
            draw_mixed_vcentered(d, R(bx+26, 123), label, 30*S, 'white', bold=True)
        else:
            d.rounded_rectangle(R(bx, 100, bx+bw, 146), radius=23*S, outline=theme, width=3*S)
            draw_mixed_vcentered(d, R(bx+26, 123), label, 30*S, theme, bold=True)
        bx += bw + 18
    paste_wordmark(img)

    tsize = 62
    while mixed_width(spec['title'], tsize*S, bold=True) > 884*S and tsize > 46:
        tsize -= 2
    draw_mixed(d, R(100, 186 + (62-tsize)//2), spec['title'], tsize*S, TITLE_C, bold=True)
    if mixed_width(spec['title'], tsize*S, bold=True) > 884*S:
        print(f"  ⚠️ title clipped: {spec['file']}")
    ssize = 34
    while mixed_width(spec['subtitle'], ssize*S) > 884*S and ssize > 26:
        ssize -= 1
    draw_mixed(d, R(100, 266 + (34-ssize)//2), spec['subtitle'], ssize*S, SUB_C)
    return img, d, R


def finish(img, d, R, spec, bottom, out):
    """註腳＋資料來源＋頁尾；檢查是否溢出卡片下緣"""
    y = bottom
    for line in spec.get('notes', ()) + (SOURCE,):
        draw_mixed(d, R(100, y), line, 22*S, SUB_C)
        y += 30
    if y > 996:
        print(f"  ⚠️ overflow: 註腳結束 {y} 超出卡片下緣  ({spec['file']})")
    draw_mixed(d, R(64, 1018), '德國知識小種子', 30*S, SUB_C)
    draw_mixed(d, R(316, 1018), f'{LABEL} · {DATE_RANGE}', 30*S, FOOT_C)
    draw_mixed(d, R(1016, 1018), 'Das deutsche Wissen', 30*S, SUB_C, anchor='right')
    path = os.path.join(out, spec['file'])
    img.resize((W, H), Image.LANCZOS).save(path, 'PNG')
    print('✓', spec['file'])


def legend(d, R, items, y=338):
    lx = 100
    for col, name in items:
        d.rounded_rectangle(R(lx, y-9, lx+26, y+9), radius=4*S, fill=col)
        draw_mixed_vcentered(d, R(lx+36, y), name, 26*S, BODY_C, bold=True)
        lx += 36 + mixed_width(name, 26*S, bold=True)/S + 34


def grid(d, R, x0, x1, vmax, step, top, bot, fmt):
    for g in range(0, vmax+1, step):
        gx = x0 + (x1-x0)*g/vmax
        d.line(R(gx, top, gx, bot), fill=GRID_C, width=2*S)
        draw_mixed_vcentered(d, R(gx, bot + 22), fmt(g), 21*S, FOOT_C, anchor='center')


# ── 1. 分組單列長條（成長／衰退兩段，同一刻度）──────────────
def grouped_bars(spec, out):
    img, d, R = frame(spec)
    X0, X1, VMAX = spec['x0'], 880, spec['vmax']
    ROW_H, BAR_H, HEAD_H = spec.get('row_h', 40), 24, 46
    y = 322
    rows_drawn = []
    for head, col, rows in spec['groups']:
        draw_mixed_vcentered(d, R(100, y + HEAD_H/2), head, 29*S, col, bold=True)
        y += HEAD_H
        for name, v, lab in rows:
            rows_drawn.append((y, name, v, lab, col))
            y += ROW_H
        y += 6
    top, bot = 322 + HEAD_H - 6, y - 6
    grid(d, R, X0, X1, VMAX, spec['step'], top, bot, spec['tick'])
    for ry, name, v, lab, col in rows_drawn:
        mid = ry + ROW_H/2
        draw_mixed_vcentered(d, R(X0 - 18, mid), name, 26*S, TITLE_C, anchor='right')
        bx1 = X0 + (X1-X0)*abs(v)/VMAX
        d.rounded_rectangle(R(X0, mid - BAR_H/2, bx1, mid + BAR_H/2), radius=4*S, fill=col)
        draw_mixed_vcentered(d, R(bx1 + 12, mid), lab, 25*S, BODY_C, bold=True)
    finish(img, d, R, spec, bot + 52, out)


# ── 2. 成對長條（兩組數列逐項比較）──────────────────────────
def paired_bars(spec, out):
    img, d, R = frame(spec)
    (c_a, name_a), (c_b, name_b) = spec['series']
    legend(d, R, [(c_a, name_a), (c_b, name_b)])
    X0, X1, VMAX = spec['x0'], spec.get('x1', 800), spec['vmax']
    TOP, ROW_H, BAR_H, GAP = 376, spec.get('row_h', 74), 22, 6
    PAIR = BAR_H*2 + GAP
    rows = spec['rows']

    def pt(i):
        return TOP + i*ROW_H + (ROW_H - PAIR)/2
    bot = pt(len(rows)-1) + PAIR + 8
    grid(d, R, X0, X1, VMAX, spec['step'], TOP, bot, spec['tick'])
    for i, (name, va, vb, delta) in enumerate(rows):
        p = pt(i)
        mid = p + PAIR/2
        draw_mixed_vcentered(d, R(X0 - 18, mid), name, 26*S, TITLE_C, bold=True, anchor='right')
        for k, (v, col) in enumerate(((va, c_a), (vb, c_b))):
            by = p + k*(BAR_H + GAP)
            if v is None:
                draw_mixed_vcentered(d, R(X0 + 8, by + BAR_H/2), '—（未列入）', 21*S, FOOT_C)
                continue
            bx1 = max(X0 + (X1-X0)*abs(v)/VMAX, X0 + 6)
            d.rounded_rectangle(R(X0, by, bx1, by + BAR_H), radius=4*S, fill=col)
            draw_mixed_vcentered(d, R(bx1 + 10, by + BAR_H/2), spec['fmt'](v), 23*S, BODY_C, bold=True)
        draw_mixed_vcentered(d, R(990, mid), delta, 26*S, spec.get('delta_c', BODY_C), bold=True, anchor='right')
    if spec.get('delta_head'):
        draw_mixed_vcentered(d, R(990, 338), spec['delta_head'], 22*S, SUB_C, anchor='right')
    finish(img, d, R, spec, bot + 52, out)


pct = lambda g: f'{g}%'
CHARTS = [
 dict(kind=grouped_bars,
  theme='#2563EB', badges=[('數據圖表', True), ('2027–2032', False)],
  title='成長與衰退最快的職位',
  subtitle='雇主預估五年內各職位人數的增減幅度（以目前人數計）',
  x0=360, vmax=50, step=10, tick=pct, row_h=36,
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
  theme='#C0392B', badges=[('數據圖表', True), ('德國專頁', False)],
  title='德國企業比全球更擔心貿易壁壘',
  subtitle='淨影響分數：看壞的雇主比例減去看好的比例，負得越多越悲觀',
  series=[(SERIES_OLD, '全球'), (SERIES_NEW, '德國')],
  x0=390, x1=820, vmax=100, step=20, row_h=96,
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
  theme='#7C3AED', badges=[('數據圖表', True), ('招募趨勢', False)],
  title='雇主怎麼評估求職者：學歷大幅退位',
  subtitle='認為該方式是前三有效評估方式的雇主比例',
  series=[(SERIES_OLD, '2023 年版'), (SERIES_NEW, '2027 年版')],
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
  theme='#7C3AED', badges=[('數據圖表', True), ('技能', False)],
  title='哪些技能越來越重要？',
  subtitle='預期需求上升的雇主比例，減去預期下降的比例（淨增）',
  x0=400, vmax=80, step=20, tick=pct, row_h=44,
  groups=[
   ('淨增最多', '#7C3AED', [
     ('AI 素養', 77, '+77'), ('AI、自動化與資料應用', 75, '+75'),
     ('資安與網路', 63, '+63'), ('科技素養', 58, '+58'),
     ('韌性與彈性', 57, '+57'), ('創意思考', 55, '+55'),
     ('分析思考', 53, '+53')]),
   ('排在後段', '#A78BFA', [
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
