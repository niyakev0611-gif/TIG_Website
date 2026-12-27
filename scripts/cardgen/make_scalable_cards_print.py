# -*- coding: utf-8 -*-
"""Scalable Capital 開戶獎金 €50＋新戶活存 6% — 2026/12「財經雜誌」風格圖卡（1080×1350）
================================================================
版型由用戶 2026/12/16 定案（只用在 Scalable，週報與其他主題不套用）：
  - 宋體（Noto Serif CJK TC）標題與大數字＋黑體內文 33px Medium
  - 報頭雙線、細線分欄、01／02／03 編號，靠左不對稱；不用圓角框、膠囊、裝飾大圓
  - 每張底部有資料來源與頁碼；文字色依 WCAG 2.1 AA 自動加深
品牌元素不變：主題色、手寫 lockup、Seedling Flat 插畫、金額與譯名規範。

條件查證（2026/12/27）：
  - 推薦獎金（terms-202612-referral-bonus-DE.pdf，活動期間 2026/12/18–2027/3/31）
      新客戶與推薦人各 €50；從邀請連結開戶，6 個月內在同一產品（Broker／Wealth／
      Altersvorsorgedepot 擇一）投入合計 ≥ €500，留存期 6 個月自開戶起算，期滿後入帳。
      條款只列這三種產品，活存帳戶不在其中。每人限領一次。
  - 新年利率（de.scalable.capital/tagesgeld）：2026/12/15 起的新客戶，2027/1/1–3/1，
      年利率 6%、上限 €10,000；其餘 2.85%（2026/12/31 前 2.60%），浮動、每月付息。
      €10,000 × 6% × 60/365 = €98.63；€5,000 = €49.32。
  - 存款保障（同上頁）：分散到最多五家銀行（5 × €100,000）是 PRIME+ 才有；
      沒有 PRIME+ 時也可能放在貨幣市場基金，不屬於存款保障範圍。
  - 券商費用（diefinanzarena.de 2026/12、Finanztip）：FREE 免月費、EIX 每筆 €0.99；
      PRIME+ 每月 €4.99、EIX 單筆 €250 以上免手續費；定期定額兩方案皆免手續費、€1 起。

用法：python3 make_scalable_cards_print.py <輸出資料夾>
（Mac 本機重產需另外安裝 ~/Library/Fonts/NotoSerifCJKtc-Bold.otf 與 NotoSansCJKtc-Medium.otf）
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

import make_weekly_cards as M
from make_weekly_cards import (draw_mixed, draw_mixed_vcentered, mixed_width,
                               wrap_mixed, ILLUS, is_cjk_char, _notdef)

S = M.S
W, H = 1080, 1350
PAPER = '#F5F1E8'
INK = '#1F2937'
BODY = '#374151'
SUB = '#5F6573'           # 紙色底上 5.2:1
HAIR = '#CFC8BA'
L, RM = 72, 1008          # 左右版心
BODY_PX, BODY_LEAD = 33, 48


def _font(linux, mac):
    return linux if os.path.exists(linux) else os.path.expanduser(f'~/Library/Fonts/{mac}')


_SERIF = _font('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', 'NotoSerifCJKtc-Bold.otf')
_MEDIUM = _font('/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc', 'NotoSansCJKtc-Medium.otf')
_cache = {}


def _load(path, size):
    key = (path, int(size))
    if key not in _cache:
        _cache[key] = ImageFont.truetype(path, int(size), index=3 if path.endswith('.ttc') else 0)
    return _cache[key]


def serif(size):
    return _load(_SERIF, size)


class medium_body:
    """內文期間把共用斷行／繪字函式的 Regular 換成 Medium，離開後還原。"""
    def __enter__(self):
        self.old = (M.cjk, M.lat)
        M.cjk = M.lat = lambda size, bold=False: _load(_MEDIUM, size)

    def __exit__(self, *a):
        M.cjk, M.lat = self.old


def _lum(h):
    h = h.lstrip('#')
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    c = [x/12.92 if x <= 0.03928 else ((x+0.055)/1.055)**2.4 for x in c]
    return 0.2126*c[0] + 0.7152*c[1] + 0.0722*c[2]


def contrast(a, b):
    la, lb = sorted([_lum(a), _lum(b)], reverse=True)
    return (la+0.05) / (lb+0.05)


def ink_of(theme, target):
    """主題色在紙色底上達不到 target 對比時，等比加深到剛好過關（WCAG 2.1 AA）。
    小字（標籤、01–03）用 4.5、大數字用 3.3；底部色條維持原本品牌色。"""
    h = theme.lstrip('#')
    rgb = [int(h[i:i+2], 16) for i in (0, 2, 4)]
    f = 1.0
    while True:
        col = '#' + ''.join(f'{round(v*f):02X}' for v in rgb)
        if contrast(col, PAPER) >= target or f <= 0.3:
            return col
        f -= 0.01


def R(*v):
    return [x*S for x in v]


def sw(text, size):
    return serif(size*S).getlength(text) / S


def stext(d, x, baseline, text, size, fill, anchor='ls'):
    d.text((x*S, baseline*S), text, font=serif(size*S), fill=fill, anchor=anchor)


def fit_serif(text, size, max_w, floor=120):
    while sw(text, size) > max_w and size > floor:
        size -= 2
    return size


def illus(d, key, cx, cy, k, theme):
    s_eff = int(S*k)
    ILLUS[key](d, lambda *v: [x*s_eff for x in v], s_eff, cx*S/s_eff, cy*S/s_eff, theme)


def masthead(img, d, c):
    w = draw_mixed_vcentered(d, R(L, 100), c['section'], 30*S, ink_of(c['theme'], 4.5), bold=True) / S
    draw_mixed_vcentered(d, R(L+w+14, 100), '／ ' + c['tag'], 30*S, SUB)
    M.paste_wordmark(img, right=RM+4, top=58, width=290)
    d.rectangle(R(L, 148, RM, 151), fill=INK)
    d.rectangle(R(L, 157, RM, 158), fill=INK)


def colophon(d, c, page):
    d.rectangle(R(L, 1210, RM, 1211), fill=HAIR)
    fs = 26
    line2 = c.get('note') or '德國知識小種子・銀行推薦・2026/12/27 查核'
    for t in (c['source'], line2):
        while mixed_width(t, fs*S) > (RM-L-110)*S and fs > 23:
            fs -= 1
        if mixed_width(t, fs*S) > (RM-L-90)*S:
            print(f'  ⚠️ 頁尾過長：{t}')
    draw_mixed(d, R(L, 1226), c['source'], fs*S, SUB)
    draw_mixed(d, R(L, 1266), line2, fs*S, SUB)
    draw_mixed(d, R(RM, 1244), f'{page} / {len(CARDS)}', 30*S, INK, bold=True, anchor='right')
    d.rectangle(R(0, H-14, W, H), fill=c['theme'])


def cover(c, path, page):
    th = c['theme']
    img = Image.new('RGB', (W*S, H*S), PAPER)
    d = ImageDraw.Draw(img)
    masthead(img, d, c)
    draw_mixed(d, R(L, 196), c['kicker'], 38*S, INK, bold=True)
    stext(d, L-8, 600, c['number'], fit_serif(c['number'], 400, 610), ink_of(th, 3.3))
    illus(d, c['illu'], 858, 478, 2.0, th)
    draw_mixed(d, R(L, 640), c['number_label'], 34*S, SUB)
    y = 778
    for ln in c['headline']:
        stext(d, L, y, ln, 60, INK)
        y += 84
    # 數據列：上方粗線、欄間細線，不用框
    top = 960
    d.rectangle(R(L, top, RM, top+3), fill=INK)
    cw = (RM-L) / 3
    for i, (num, lab) in enumerate(c['facts']):
        x = L + i*cw + (0 if i == 0 else 28)
        if i:
            d.rectangle(R(L+i*cw, top+28, L+i*cw+1, top+190), fill=HAIR)
        draw_mixed(d, R(x, top+30), lab, 28*S, SUB)
        stext(d, x, top+154, num, fit_serif(num, 66, cw-44, floor=40), ink_of(th, 3.3))
    colophon(d, c, page)
    img.resize((W, H), Image.LANCZOS).save(path, 'PNG')
    print('✅', path)


def inner(c, path, page):
    th = c['theme']
    img = Image.new('RGB', (W*S, H*S), PAPER)
    d = ImageDraw.Draw(img)
    masthead(img, d, c)
    draw_mixed(d, R(L, 194), c['kicker'], 34*S, INK, bold=True)
    stext(d, L-6, 436, c['number'], fit_serif(c['number'], 220, 590), ink_of(th, 3.3))
    illus(d, c['illu'], 866, 356, 1.7, th)
    draw_mixed(d, R(L, 466), c['number_label'], 31*S, SUB)
    y = 596
    for ln in c['headline']:
        stext(d, L, y, ln, min(52, fit_serif(ln, 52, RM-L, floor=40)), INK)
        y += 68
    y -= 34
    d.rectangle(R(L, y, RM, y+1), fill=HAIR)
    y += 26
    for i, (header, body) in enumerate(c['bullets'], 1):
        stext(d, L, y+40, f'{i:02d}', 40, ink_of(th, 4.5))
        draw_mixed(d, R(L+82, y), header, 36*S, INK, bold=True)
        y += 54
        with medium_body():
            for ln in wrap_mixed(body, BODY_PX*S, (RM-L-82)*S):
                draw_mixed(d, R(L+82, y), ln, BODY_PX*S, BODY)
                y += BODY_LEAD
        y += 20
    if y - 20 > 1194:
        print(f'  ⚠️ 爆版：條列結束於 {y-20} > 1194  ({path})')
    colophon(d, c, page)
    img.resize((W, H), Image.LANCZOS).save(path, 'PNG')
    print('✅', path)


def check(c):
    """缺字檢查（豆腐框）"""
    sans = [c['section'], c['tag'], c['kicker'], c['number_label'], c['source'], c.get('note', '')]
    sans += [t for b in c.get('bullets', ()) for t in b] + [lab for _, lab in c.get('facts', ())]
    ser = [c['number']] + c['headline'] + [n for n, _ in c.get('facts', ())]
    for texts, pick in ((sans, lambda ch: M.cjk(40, True) if is_cjk_char(ch) else M.lat(40, True)),
                        (ser, lambda ch: serif(40))):
        for ch in sorted(set(''.join(texts))):
            if not ch.isspace() and bytes(pick(ch).getmask(ch)) == _notdef(pick(ch)):
                print(f"  ⚠️ 缺字「{ch}」U+{ord(ch):04X}  ({c['file']})")


NOTE = '條款整理，非投資建議；投資有風險，條件以官網為準。'

CARDS = [
 dict(kind='cover', theme='#2E8B57', illu='bankcard', section='銀行推薦', tag='新戶限定',
      kicker='Scalable Capital　券商兼銀行',
      number='€50', number_label='開戶獎金，2027/3/31 前從推薦連結開戶',
      headline=['投入 €500、滿半年入帳', '另有新戶活存 6%'],
      facts=[('€500', '6 個月內投入'), ('€50', '你我各得'), ('約 €99', '€10,000 兩個月利息')],
      source='資料來源：Scalable Capital 官方條款', note=NOTE,
      file='Scalable_202612_圖卡1_開戶獎金50歐.png'),
 dict(kind='inner', theme='#D4740E', illu='checklist', section='開戶獎金', tag='怎麼拿',
      kicker='€50 開戶獎金的門檻',
      number='€500', number_label='開戶後 6 個月內，在同一個產品投入的合計金額',
      headline=['投滿 €500，先留著不賣'],
      bullets=[
       ('誰能拿', '從沒當過 Scalable 客戶的人，2026/12/18 到 2027/3/31 從推薦連結開戶。'),
       ('怎麼算', '單筆買進、定期定額都算。券商、Wealth、退休投資帳戶擇一達成；只開活存帳戶不算。'),
       ('何時入帳', '€500 先留著不賣，開戶滿 6 個月後入帳，屆時仍須是客戶。每人限領一次。'),
      ],
      source='資料來源：Scalable Capital 推薦獎金條款（2026/12）', note=NOTE,
      file='Scalable_202612_圖卡2_獎金條件.png'),
 dict(kind='inner', theme='#7C3AED', illu='interestrate', section='新戶活存', tag='只有兩個月',
      kicker='活存 6% 實際能拿多少',
      number='€99', number_label='存 €10,000、年利率 6%、兩個月的稅前利息',
      headline=['6% 是年利率，只算兩個月'],
      bullets=[
       ('適用期間', '2026/12/15 起新開戶，2027/1/1 到 3/1 計息，只算 €10,000 以內。'),
       ('超過與之後', '超過 €10,000 的部分和 3/1 之後，照一般利率 2.85%，老客戶也一樣；利率會浮動。'),
       ('會自動預扣稅', '記得在 App 設定 Freistellungsauftrag（免稅額度申請），單身每年 €1,000 以內免稅。'),
      ],
      source='資料來源：Scalable Capital 活存頁面（2026/12）', note=NOTE,
      file='Scalable_202612_圖卡3_活存利息.png'),
 dict(kind='inner', theme='#2563EB', illu='coins', section='券商費用', tag='FREE 和 PRIME+',
      kicker='ETF 定期定額免手續費',
      number='€0.99', number_label='FREE 方案在 EIX 交易所每筆下單',
      headline=['只做定期定額，FREE 就夠用'],
      bullets=[
       ('FREE 方案', '免月費。定期定額 €1 起、免手續費；合作 ETF 單筆 €250 以上買進也免。'),
       ('PRIME+ 方案', '月費 €4.99，在 EIX 單筆 €250 以上免手續費，適合每個月主動交易好幾筆的人。'),
       ('存款保障', '法定保障每家銀行 €100,000。PRIME+ 才會分散到最多五家銀行，合計 €500,000。'),
      ],
      source='資料來源：Scalable Capital、Finanzarena、Finanztip', note=NOTE,
      file='Scalable_202612_圖卡4_券商費用.png'),
]

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    for i, c in enumerate(CARDS, 1):
        check(c)
        (cover if c['kind'] == 'cover' else inner)(c, os.path.join(out, c['file']), i)
