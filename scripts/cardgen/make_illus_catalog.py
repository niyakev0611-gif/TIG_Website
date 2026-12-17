# -*- coding: utf-8 -*-
"""插畫元件總覽圖產生器
================================================================
把 make_weekly_cards.ILLUS 裡的所有 Seedling Flat 插畫元件排成一張總覽圖，
每格標上元件名稱，方便挑選既有元件、避免重畫。

新增元件後重跑即可：
  python3 scripts/cardgen/make_illus_catalog.py
輸出：scripts/cardgen/illus_catalog.png
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

import make_weekly_cards as m

COLS = 8
CELL_W, CELL_H = 200, 200       # 以 1080 版面座標計
THEMES = ['#2563EB', '#2E8B57', '#D4740E', '#7C3AED', '#0D9488', '#C0392B']
S = m.S
FONT = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf', 15 * S)
TITLE = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 28 * S, index=3)


def main():
    names = sorted(m.ILLUS)
    rows = math.ceil(len(names) / COLS)
    W, H = COLS * CELL_W, rows * CELL_H + 80
    img = Image.new('RGB', (W * S, H * S), m.BG)
    d = ImageDraw.Draw(img)
    d.text((24 * S, 22 * S), f'Seedling Flat 插畫元件總覽（{len(names)} 個）', font=TITLE, fill=m.TITLE_C)
    for i, name in enumerate(names):
        col, row = i % COLS, i // COLS
        ox, oy = col * CELL_W, 80 + row * CELL_H
        # 讓元件以為自己畫在卡片右上安全區中心：先畫在暫存畫布再貼過來
        tmp = Image.new('RGB', (1080 * S, 1080 * S), m.CARD)
        td = ImageDraw.Draw(tmp)
        R = lambda *v: [x * S for x in v]
        theme = THEMES[i % len(THEMES)]
        m.ILLUS[name](td, R, S, m.ILLU_CX, m.ILLU_CY, theme)
        box = [(m.ILLU_CX - 90) * S, (m.ILLU_CY - 70) * S, (m.ILLU_CX + 90) * S, (m.ILLU_CY + 70) * S]
        crop = tmp.crop(box)
        d.rounded_rectangle([(ox + 8) * S, (oy + 6) * S, (ox + CELL_W - 8) * S, (oy + CELL_H - 6) * S],
                            radius=14 * S, fill=m.CARD, outline=m.BORDER, width=2 * S)
        img.paste(crop, ((ox + 10) * S, (oy + 14) * S))
        tw = d.textlength(name, font=FONT)
        d.text(((ox + CELL_W / 2) * S - tw / 2, (oy + 162) * S), name, font=FONT, fill=m.BODY_C)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'illus_catalog.png')
    img.resize((W, H), Image.LANCZOS).save(out)
    print('✅', out, len(names), '個元件')


if __name__ == '__main__':
    main()
