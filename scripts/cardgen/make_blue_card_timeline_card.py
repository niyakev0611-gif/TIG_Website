# -*- coding: utf-8 -*-
"""精確日期時間軸圖卡（蛇形三排軌道）— 藍卡篇／永居篇／6 年全程
================================================================
版型：1080x1080、與週報卡同底色／白卡／品牌 lockup／footer。
三排軌道以 U 型轉彎相接，標籤上下交錯；轉彎處的標籤一律放外側。
結尾可放「下一步」預告膠囊（teaser），把輪播串成一條故事線。

⚠️ Pillow 的粗弧線是從 bbox 往內長：bbox 要往外擴半個線寬，
   弧線中心才會和直線軌道對齊（2026/11/26 用戶指出右側弧線沒接好）。

用法：
  python3 scripts/cardgen/make_blue_card_timeline_card.py <輸出資料夾>
"""
import os
import sys

from PIL import Image, ImageDraw
from make_weekly_cards import (S, W, H, BG, CARD, BORDER, TITLE_C, SUB_C, FOOT_C,
                               OUTLINE, GOLD, GOLD_D, tint, draw_mixed, mixed_width,
                               paste_wordmark, draw_mixed_vcentered, star_pts)

BLUE, TEAL, GREEN, RED, ORANGE = '#2563EB', '#0D9488', '#2E8B57', '#C0392B', '#D4740E'
DASH = '#CFC9BF'

ROWS = [432, 652, 872]
X_L, X_R = 160, 905           # 左右轉彎圓心 x
RAD = (ROWS[1] - ROWS[0]) / 2  # 110
NX0, NX1 = 190, 880           # 手動版節點 x 範圍
LX0, LX1 = 205, 870           # 分層版節點 x 範圍（左側讓開彎道）
OFF = 26
LW = 236
RW = 8                         # 軌道線寬


def R(*v):
    return [x*S for x in v]


def dashed_line(d, x0, x1, y, color, dash=14, gap=10):
    step = dash + gap
    lo, hi = sorted((x0, x1))
    x = lo
    while x < hi:
        d.line(R(x, y, min(x+dash, hi), y), fill=color, width=RW*S)
        x += step


def arc(d, side, row, color, dashed=False):
    """side='R'：從 row 右端轉到 row+1；side='L'：左端。bbox 外擴半個線寬讓中心對齊。"""
    y0, y1 = ROWS[row], ROWS[row+1]
    cx = X_R if side == 'R' else X_L
    h = RW / 2
    box = R(cx-RAD-h, y0-h, cx+RAD+h, y1+h)
    a0, a1 = (-90, 90) if side == 'R' else (90, 270)
    if not dashed:
        d.arc(box, a0, a1, fill=color, width=RW*S)
    else:
        steps = 9
        for k in range(steps):
            s = a0 + k*(a1-a0)/steps
            d.arc(box, s, s + (a1-a0)/steps*0.55, fill=color, width=RW*S)


def layout(nodes, per_row):
    """分層排版：第 0 排標籤全放軌道上方，第 1、2 排全放下方，
    每排標籤不會和別排交錯（2026/11/26 用戶回饋交錯版讀起來亂）。
    每排最多 4 個節點，否則相鄰標籤會互撞。"""
    out, k = [], 0
    for r, n in enumerate(per_row):
        assert n <= 4, f'第 {r} 排 {n} 個節點太多，分層版每排最多 4 個'
        xs = [LX0 + i*(LX1-LX0)/(n-1) for i in range(n)] if n > 1 else [LX0]
        if r % 2 == 1:
            xs = xs[::-1]
        for i in range(n):
            nd = dict(nodes[k]); k += 1
            nd.setdefault('row', r); nd.setdefault('x', xs[i])
            nd.setdefault('side', 'up' if r == 0 else 'down')
            out.append(nd)
    return out


def render(spec, path):
    img = Image.new('RGB', (W*S, H*S), BG)
    d = ImageDraw.Draw(img)

    # 頂部色條（各階段色）
    bars = spec['bar']
    seg = W / len(bars)
    for i, c in enumerate(bars):
        d.rectangle(R(i*seg, 0, (i+1)*seg, 40), fill=c)
    d.rectangle(R(0, H-12, W, H), fill=TITLE_C)
    d.rounded_rectangle(R(36, 60, W-36, 1002), radius=28*S, fill=CARD, outline=BORDER, width=2*S)

    # badges＝圖例
    bx = 100
    for i, (label, c) in enumerate(spec['badges']):
        tw = mixed_width(label, 30*S, bold=True)
        bw = tw/S + 52
        d.rounded_rectangle(R(bx, 100, bx+bw, 146), radius=23*S, fill=c)
        draw_mixed_vcentered(d, R(bx+26, 123), label, 30*S, 'white', bold=True)
        bx += bw
        if i < len(spec['badges']) - 1:
            ax = bx + 12
            d.line(R(ax, 123, ax+22, 123), fill=SUB_C, width=3*S)
            d.polygon(R(ax+22, 116, ax+32, 123, ax+22, 130), fill=SUB_C)
            bx += 46
    if bx > 600:
        print(f'  ⚠️ badges 太寬（到 x={bx:.0f}），會碰到右上 lockup')
    paste_wordmark(img)

    tsize = 62
    while mixed_width(spec['title'], tsize*S, bold=True) > 884*S and tsize > 46:
        tsize -= 2
    draw_mixed(d, R(100, 186 + (62-tsize)//2), spec['title'], tsize*S, TITLE_C, bold=True)
    ssize = 34
    while mixed_width(spec['subtitle'], ssize*S) > 884*S:
        ssize -= 1
    draw_mixed(d, R(100, 266 + (34-ssize)//2), spec['subtitle'], ssize*S, SUB_C)

    nodes = spec['nodes'] if spec.get('manual') else layout(spec['nodes'], spec['per_row'])

    # ── 軌道 ────────────────────────────────────────
    first = nodes[0]
    x_start = 150 if first['row'] % 2 == 0 else 920
    d.line(R(x_start, ROWS[0], first['x'], ROWS[0]), fill=first['phase'], width=RW*S)
    d.ellipse(R(x_start-RW/2, ROWS[0]-RW/2, x_start+RW/2, ROWS[0]+RW/2), fill=first['phase'])
    arcs = spec.get('arcs', {})
    def solid(x0, x1, y, c):
        d.line(R(x0, y, x1, y), fill=c, width=RW*S)

    for a, b in zip(nodes, nodes[1:]):
        ca, cb = a['phase'], b['phase']
        if b.get('kind') == 'teaser':
            dashed_line(d, a['x'], b['x'], ROWS[a['row']], cb)
            continue
        if a['row'] == b['row']:
            y = ROWS[a['row']]
            if ca == cb:
                solid(a['x'], b['x'], y, ca)
            else:
                mid = (a['x'] + b['x']) / 2
                solid(a['x'], mid, y, ca)
                solid(mid, b['x'], y, cb)
        else:
            side = 'R' if a['row'] % 2 == 0 else 'L'
            ex = X_R if side == 'R' else X_L
            solid(a['x'], ex, ROWS[a['row']], ca)
            st = arcs.get(a['row'], {})
            arc(d, side, a['row'], st.get('color', cb), st.get('dashed', False))
            if st.get('label'):
                lx = (X_R + RAD - 30) if side == 'R' else (X_L - RAD + 30)
                draw_mixed(d, R(lx, (ROWS[a['row']]+ROWS[b['row']])/2 - 14), st['label'], 21*S, FOOT_C,
                           bold=True, anchor='right' if side == 'R' else 'left')
            solid(ex, b['x'], ROWS[b['row']], cb)

    # ── 節點與標籤 ──────────────────────────────────
    for nd in nodes:
        x, y, kind, c = nd['x'], ROWS[nd['row']], nd.get('kind', 'dot'), nd['phase']
        if kind == 'teaser':
            label = nd['pill']
            tw = mixed_width(label, 24*S, bold=True) / S
            pw, ph = tw + 44, 54
            x = min(x, 1010 - pw/2)            # 膠囊不得超出卡片右緣
            d.rounded_rectangle(R(x-pw/2, y-ph/2, x+pw/2, y+ph/2), radius=27*S, fill=c,
                                outline=OUTLINE, width=3*S)
            draw_mixed_vcentered(d, R(x, y), label, 24*S, 'white', bold=True, anchor='center')
            lines = [(nd['head'], 21, TITLE_C, True, 27), (nd['note'], 18, SUB_C, False, 22)]
            total = sum(l[4] for l in lines)
            ty = y - ph/2 - 14 - total if nd['side'] == 'up' else y + ph/2 + 12
            for txt, size, col, bold, h in lines:
                draw_mixed(d, R(x, ty), txt, size*S, col, bold=bold, anchor='center')
                ty += h
            continue

        date_col = ORANGE if kind == 'warn' else c
        block = [(nd['date'], 23, date_col, True, 28), (nd['head'], 22, TITLE_C, True, 28),
                 (nd['note'], 18, SUB_C, False, 22)]
        total = sum(b[4] for b in block)
        off = OFF + 20 if kind == 'final' else OFF
        ty = y - off - total if nd['side'] == 'up' else y + off
        for txt, size, col, bold, h in block:
            w = mixed_width(txt, size*S, bold) / S
            if w > LW:
                print(f'  ⚠️ 標籤過寬 {w:.0f}px：{txt}')
            draw_mixed(d, R(x, ty), txt, size*S, col, bold=bold, anchor='center')
            ty += h

        if kind == 'dot':
            r = 12
            d.ellipse(R(x-r, y-r, x+r, y+r), fill='white', outline=c, width=5*S)
        elif kind == 'major':
            r = 19
            d.ellipse(R(x-r-5, y-r-5, x+r+5, y+r+5), fill=tint(c, 0.18))
            d.ellipse(R(x-r, y-r, x+r, y+r), fill=c, outline=OUTLINE, width=3*S)
            d.line(R(x-8, y+1, x-2, y+7), fill='white', width=4*S)
            d.line(R(x-2, y+7, x+9, y-6), fill='white', width=4*S)
        elif kind == 'warn':
            r = 17
            d.ellipse(R(x-r, y-r, x+r, y+r), fill=ORANGE, outline=OUTLINE, width=3*S)
            d.line(R(x, y-9, x, y+3), fill='white', width=4*S)
            d.ellipse(R(x-2.5, y+6, x+2.5, y+11), fill='white')
        elif kind == 'final':
            d.ellipse(R(x-34, y-34, x+34, y+34), fill=tint(GOLD, 0.35))
            pts = star_pts(x*S, y*S, 30*S, 13*S)
            d.polygon(pts, fill=GOLD, outline=OUTLINE)
            d.line(pts + pts[:2], fill=OUTLINE, width=4*S, joint='curve')
            d.ellipse(R(x-5, y-5, x+5, y+5), fill=GOLD_D)
            for dx, dy, rr, col in ((-44, -26, 4, RED), (46, -22, 4, GOLD_D), (40, 30, 3, RED)):
                d.ellipse(R(x+dx-rr, y+dy-rr, x+dx+rr, y+dy+rr), fill=col)

    draw_mixed(d, R(64, 1018), '德國知識小種子', 30*S, SUB_C)
    draw_mixed(d, R(316, 1018), spec.get('label', '居留') + ' · 2026/11', 30*S, FOOT_C)
    draw_mixed(d, R(1016, 1018), 'Das deutsche Wissen', 30*S, SUB_C, anchor='right')

    img = img.resize((W, H), Image.LANCZOS)
    img.save(path, 'PNG')
    print('✅', path)


def N(date, head, note, phase, kind='dot', **kw):
    return dict(date=date, head=head, note=note, phase=phase, kind=kind, **kw)


# ── 圖卡 4：藍卡篇（2019）────────────────────────────
BLUECARD = dict(
    label='藍卡',
    bar=[BLUE, TEAL],
    badges=[('台灣送簽證', BLUE), ('德國換居留卡', TEAL)],
    title='藍卡申請：從簽約到拿卡約 4 個月',
    subtitle='2019 年在台灣送簽證、入境後換發居留卡，每個日期一次看',
    per_row=[4, 4, 4],
    nodes=[
        N('2019/02/22', '簽約、申請 ZAB',   '同一天開始跑學歷認證', BLUE),
        N('2019/02/25', '德國在台協會送件', '簽證費 NT$2,600',    BLUE),
        N('2019/02/26', '收到補件通知',   '要補 ZAB 學歷認證',    BLUE, 'warn'),
        N('2019/03/05', 'ZAB 認證出爐',   '等同學士，規費 €200', BLUE),
        N('2019/03/07', '補交 ZAB 結果',  '補給德國在台協會',     BLUE),
        N('2019/03/12', '補入境日期、健保', '先附申根旅遊保險',   BLUE),
        N('2019/03/19', '藍卡簽證核發',   '送件後約 3 週',        BLUE, 'major'),
        N('2019/03/25', '入境德國',       '拿 D 簽入境',          TEAL),
        N('2019/04/15', '戶籍登記',       'Anmeldung',            TEAL),
        N('2019/05/17', '外事局申請居留卡', '現場付現 €100',     TEAL),
        N('2019/06/13', '拿到藍卡居留卡', '電子居留卡 eAT',       TEAL, 'major'),
        dict(kind='teaser', phase=GREEN, pill='下一步：申請永居 →',
             head='B1 德文最快 21 個月', note='下一篇：永居申請'),
    ],
    file='BlueCard_圖卡3_藍卡時間線.png')

# ── 圖卡 5：永居篇（2020–2021）────────────────────────
PR = dict(
    bar=[GREEN, ORANGE, TEAL],
    badges=[('送件', GREEN), ('補考', ORANGE), ('核發', TEAL)],
    title='永居申請：拿到申請表到領卡 11 個月',
    subtitle='巴登-符騰堡邦親身經驗（申請時正逢疫情，時間僅供參考）',
    per_row=[4, 4, 4],
    nodes=[
        N('2020/05/19', '要到永居申請表', '先打電話給外事局',     GREEN),
        N('2020/08',    '文件寄出',       'B1、薪資單、退休保險', GREEN),
        N('2020/10/27', '被告知 B1 不夠', '還缺社會常識證明',     ORANGE, 'warn'),
        N('2021/01/13', '寫信追問進度',   '之後一直沒下文',       ORANGE),
        N('2021/01/18', '免考申請被拒',   '不交證書就要撤件',     ORANGE, 'warn'),
        N('2021/01/19', '報名入籍測驗',   '市民大學，email 報名', ORANGE),
        N('2021/02/13', '考入籍測驗',     '33 題答對 30 題',      ORANGE),
        N('2021/02/26', '寄出測驗證書',   '考完約 2 週拿到',      ORANGE),
        N('2021/03/02', '外事局核准',     '卡片上的核發日',       TEAL),
        N('2021/03/18', '按指紋、付規費', '€113 現金',           TEAL),
        N('2021/04 底', '領到永居卡',     '4/26 接到通知可領',    TEAL, 'major'),
        dict(kind='teaser', phase=RED, pill='下一步：入籍 →',
             head='測驗證書可以再用一次', note='下一篇：入籍申請'),
    ],
    file='BlueCardPR_圖卡4_永居時間線.png')

# ── 圖卡 6：6 年全程（手動版面，已定稿）──────────────
FULL = dict(
    manual=True,
    bar=[BLUE, GREEN, RED],
    badges=[('藍卡', BLUE), ('永居', GREEN), ('入籍', RED)],
    title='從藍卡到入籍：我的 6 年時間線',
    subtitle='巴登-符騰堡邦親身經驗（申請時正逢疫情，時間僅供參考）',
    arcs={1: dict(color=DASH, dashed=True, label='2 年後')},
    nodes=[
        N('2019/03/19', '拿到藍卡簽證',   '德國在台協會核發',   BLUE,  row=0, x=190, side='up'),
        N('2019/05/17', '換發藍卡居留卡', '外事局現場付 €100', BLUE,  'major', row=0, x=362, side='down'),
        N('2020/05/19', '要到永居申請表', '先打電話給外事局',   GREEN, row=0, x=535, side='up'),
        N('2020/08',    '文件寄出',       'B1、薪資單、退休保險', GREEN, row=0, x=707, side='down'),
        N('2020/10/27', '被告知 B1 不夠', '還缺社會常識證明',   GREEN, 'warn', row=0, x=880, side='up'),
        N('2021/02/13', '考入籍測驗',     '33 題答對 30 題',    GREEN, row=1, x=880, side='up'),
        N('2021/03/02', '外事局核准',     '補寄最新薪資單',     GREEN, row=1, x=650, side='down'),
        N('2021/03/18', '按指紋、付規費', '€113 現金',         GREEN, row=1, x=420, side='up'),
        N('2021/04 底', '領到永居卡',     '拿到申請表後約 11 個月', GREEN, 'major', row=1, x=190, side='up'),
        N('2023/09/21', '送出入籍申請',   '測驗證書再用一次',   RED,   row=2, x=190, side='down'),
        N('2025/02',    '補件、繳 €255', '足足等了 17 個月',   RED,   row=2, x=420, side='up'),
        N('2025/07/03', '忠誠面談',       'Loyalitätsgespräch', RED,   row=2, x=650, side='down'),
        N('2025/08/19', '宣誓、領入籍證書', '保留台灣國籍',     RED,   'final', row=2, x=880, side='up'),
    ],
    file='Residence_6年全程時間軸.png')


# ── 入籍篇（2023–2026）────────────────────────────
CHAR = '#374151'
DGOLD = '#B07D12'   # 金色文字要夠深才看得清楚
NAT = dict(
    label='入籍',
    bar=[CHAR, RED, DGOLD],
    badges=[('送件', CHAR), ('面談', RED), ('入籍', DGOLD)],
    title='入籍申請：送件到拿證書 23 個月',
    subtitle='巴登-符騰堡邦親身經驗（等待時間依各地而異，僅供參考）',
    per_row=[4, 4, 4],
    nodes=[
        N('2023/08/30', '寫信索取申請表', '機關先問國籍與居留', CHAR),
        N('2023/09/21', '送出入籍申請',   '電子檔 email＋紙本郵寄', CHAR),
        N('2024/06/27', '詢問進度',       '回覆：還在排隊',       CHAR),
        N('2025/02',    '補件繳費通知',   '期限約 2 週，我錯過了', RED, 'warn'),
        N('2025/03/14', '補件、繳 €255',  '逾期附加費後來取消',   RED),
        N('2025/06/04', '收到面談邀請',   '先簽一份聲明',         RED),
        N('2025/07/03', '忠誠面談',       'Loyalitätsgespräch',   RED),
        N('2025/08/19', '宣誓、領入籍證書', '保留台灣國籍',       RED, 'major'),
        N('2025/09/01', '拿到德國身分證', '8/21 申請，11 天拿到',  DGOLD),
        N('2025/09/11', '拿到德國護照',   '同天申請，3 週拿到',   DGOLD),
        N('2026/03/08', '人生第一次投票', '巴登-符騰堡邦議會選舉', DGOLD),
        N('2026/11/18', '入籍典禮',       '地方政府舉辦的晚宴',   DGOLD, 'final'),
    ],
    file='Einbuergerung_圖卡3_入籍時間線.png')


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    for spec in (BLUECARD, PR, FULL, NAT):
        render(spec, os.path.join(out, spec['file']))
