# -*- coding: utf-8 -*-
"""圖卡新畫風試作（style lab）— 同一份數據畫成三種風格，供用戶挑選
================================================================
A 報紙數據版：全版米白、襯線大標、細線、深青＋橙兩色
B 深色海報版：深藍全版、白字、薄荷綠＋珊瑚紅長條、白色品牌字
C 色塊拼貼版：上方主題色色塊放標題、下方膠囊長條＋排名圓點

數據沿用 make_wef_jobs_charts.CHARTS[0]（成長與衰退最快的職位）。
用法：python3 scripts/cardgen/style_lab_wef.py <輸出資料夾>
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from make_weekly_cards import (W, H, S, mixed_width, draw_mixed, draw_mixed_vcentered)
from make_wef_jobs_charts import CHARTS, SOURCE

SPEC = CHARTS[0]
GROUPS = [(head, [(n, v, l) for n, v, l in rows]) for head, _c, rows in SPEC['groups']]
NOTE = SPEC['notes'][0]
# 報告圖 2.1 的實際名次（衰退榜第 5–8、10 名未公布確切幅度，故跳過）
RANKS = [[1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 9, 11]]
SERIF_B = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
LOCKUP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brand_lockup.png')


def lockup(color=None):
    """品牌手寫 lockup；color 給定時把深色筆跡改色（保留綠色 🌱）"""
    im = Image.open(LOCKUP).convert('RGBA')
    if color:
        a = np.array(im).astype(int)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        dark = (np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b) < 60) & ((r+g+b)/3 < 140)
        rgb = tuple(int(color[i:i+2], 16) for i in (1, 3, 5))
        for k in range(3):
            a[..., k] = np.where(dark, rgb[k], a[..., k])
        im = Image.fromarray(a.astype('uint8'), 'RGBA')
    return im


def paste_lockup(img, right, top, width, color=None):
    im = lockup(color)
    w = width*S
    h = round(im.height*w/im.width)
    im = im.resize((w, h), Image.LANCZOS)
    img.paste(im, (right*S - w, top*S), im)


def new(bg):
    img = Image.new('RGB', (W*S, H*S), bg)
    return img, ImageDraw.Draw(img), (lambda *v: [x*S for x in v])


def save(img, out, name):
    img.resize((W, H), Image.LANCZOS).save(os.path.join(out, name), 'PNG')
    print('✓', name)


def rows_layout(top, row_h, head_h, gap=8):
    """回傳 [(kind, y, payload)]：kind='head' 或 'row'；以及結束 y"""
    out, y = [], top
    for gi, (head, rows) in enumerate(GROUPS):
        out.append(('head', y, (gi, head)))
        y += head_h
        for ri, r in enumerate(rows):
            out.append(('row', y, (gi, ri, r)))
            y += row_h
        y += gap
    return out, y - gap


# ── A 報紙數據版 ─────────────────────────────────────────────
def style_a(out):
    INK, MUTED, RULE = '#14161A', '#5B616B', '#D7D2C8'
    GROW, DECL = '#0B5D63', '#D4740E'
    img, d, R = new('#FBFAF7')
    draw_mixed(d, R(72, 64), '就業趨勢　數據圖表', 26*S, GROW, bold=True)
    paste_lockup(img, 1008, 50, 250)
    d.line(R(72, 112, 1008, 112), fill=INK, width=3*S)
    f = ImageFont.truetype(SERIF_B, 70*S, index=3)
    d.text(R(72, 132), '成長與衰退最快的職位', font=f, fill=INK)
    draw_mixed(d, R(72, 232), '雇主預估 2027–2032 年各職位人數增減幅度', 30*S, MUTED)
    X0, X1, VMAX = 400, 900, 50
    lay, end = rows_layout(306, 42, 52)
    for kind, y, p in lay:
        if kind == 'head':
            gi, head = p
            col = GROW if gi == 0 else DECL
            draw_mixed_vcentered(d, R(72, y+24), head, 28*S, col, bold=True)
            d.line(R(250, y+25, 1008, y+25), fill=RULE, width=2*S)
            continue
        gi, ri, (name, v, lab) = p
        col = GROW if gi == 0 else DECL
        mid = y + 19
        draw_mixed_vcentered(d, R(X0-20, mid), name, 27*S, INK, anchor='right')
        bx = X0 + (X1-X0)*abs(v)/VMAX
        d.rectangle(R(X0, mid-8, bx, mid+8), fill=col)
        draw_mixed_vcentered(d, R(bx+12, mid), lab, 26*S, INK, bold=True)
    d.line(R(72, 948, 1008, 948), fill=INK, width=2*S)
    draw_mixed(d, R(72, 962), NOTE, 21*S, MUTED)
    draw_mixed(d, R(72, 994), SOURCE.replace('數據來源：', '資料：'), 21*S, MUTED)
    draw_mixed(d, R(1008, 994), 'Das deutsche Wissen', 21*S, MUTED, anchor='right')
    save(img, out, '畫風A_報紙數據版.png')


# ── B 深色海報版 ─────────────────────────────────────────────
def style_b(out):
    BG, INK, MUTED, GRIDC = '#0E1A2B', '#FFFFFF', '#9FB0C7', '#22324A'
    GROW, DECL = '#5EEAD4', '#FB7185'
    img, d, R = new(BG)
    d.rounded_rectangle(R(64, 64, 278, 108), radius=22*S, outline=GROW, width=3*S)
    draw_mixed_vcentered(d, R(171, 86), '未來就業報告', 25*S, GROW, bold=True, anchor='center')
    paste_lockup(img, 1016, 56, 300, color='#FFFFFF')
    draw_mixed(d, R(64, 140), '成長與衰退最快的職位', 66*S, INK, bold=True)
    draw_mixed(d, R(64, 234), '雇主預估 2027–2032 年各職位人數增減幅度', 30*S, MUTED)
    X0, X1, VMAX = 390, 880, 50
    lay, end = rows_layout(300, 40, 50)
    for g in range(0, VMAX+1, 10):
        gx = X0 + (X1-X0)*g/VMAX
        d.line(R(gx, 350, gx, end+4), fill=GRIDC, width=2*S)
    for kind, y, p in lay:
        if kind == 'head':
            gi, head = p
            col = GROW if gi == 0 else DECL
            d.ellipse(R(64, y+16, 80, y+32), fill=col)
            draw_mixed_vcentered(d, R(94, y+24), head, 28*S, col, bold=True)
            continue
        gi, ri, (name, v, lab) = p
        col = GROW if gi == 0 else DECL
        mid = y + 20
        draw_mixed_vcentered(d, R(X0-20, mid), name, 27*S, INK, anchor='right')
        bx = X0 + (X1-X0)*abs(v)/VMAX
        d.rounded_rectangle(R(X0, mid-12, bx, mid+12), radius=12*S, fill=col)
        draw_mixed_vcentered(d, R(bx+14, mid), lab, 27*S, INK, bold=True)
    draw_mixed(d, R(64, 958), NOTE, 21*S, MUTED)
    draw_mixed(d, R(64, 992), SOURCE, 21*S, MUTED)
    draw_mixed(d, R(1016, 992), '德國知識小種子', 21*S, MUTED, anchor='right')
    save(img, out, '畫風B_深色海報版.png')


# ── C 色塊拼貼版 ─────────────────────────────────────────────
def style_c(out):
    BLUE, CREAM, INK, MUTED, TRACK = '#2563EB', '#F8F6F2', '#1F2937', '#6B7280', '#E9E5DD'
    GROW, DECL, GOLD = '#2563EB', '#D4740E', '#F0C24B'
    img, d, R = new(CREAM)
    d.rectangle(R(0, 0, W, 300), fill=BLUE)
    # 色塊下緣的小鋸齒（剪紙感）
    for i in range(0, W, 40):
        d.polygon(R(i, 300, i+20, 318, i+40, 300), fill=BLUE)
    d.rounded_rectangle(R(64, 60, 236, 104), radius=22*S, fill=GOLD)
    draw_mixed_vcentered(d, R(150, 82), '數據圖表', 25*S, INK, bold=True, anchor='center')
    paste_lockup(img, 1016, 52, 300, color='#FFFFFF')
    draw_mixed(d, R(64, 132), '成長與衰退最快的職位', 64*S, 'white', bold=True)
    draw_mixed(d, R(64, 222), '雇主預估 2027–2032 年各職位人數增減幅度', 30*S, '#DCE6FD')
    X0, X1, VMAX = 400, 960, 50
    lay, end = rows_layout(344, 38, 46, gap=10)
    for kind, y, p in lay:
        if kind == 'head':
            gi, head = p
            col = GROW if gi == 0 else DECL
            w = mixed_width(head, 26*S, bold=True)/S + 40
            d.rounded_rectangle(R(64, y+4, 64+w, y+40), radius=18*S, fill=col)
            draw_mixed_vcentered(d, R(84, y+22), head, 26*S, 'white', bold=True)
            continue
        gi, ri, (name, v, lab) = p
        col = GROW if gi == 0 else DECL
        mid = y + 19
        d.ellipse(R(70, mid-14, 98, mid+14), fill='white', outline=col, width=3*S)
        draw_mixed_vcentered(d, R(84, mid), str(RANKS[gi][ri]), 20*S, col, bold=True, anchor='center')
        draw_mixed_vcentered(d, R(116, mid), name, 27*S, INK)
        d.rounded_rectangle(R(X0, mid-14, X1, mid+14), radius=14*S, fill=TRACK)
        bx = X0 + (X1-X0)*abs(v)/VMAX
        d.rounded_rectangle(R(X0, mid-14, bx, mid+14), radius=14*S, fill=col)
        draw_mixed_vcentered(d, R(bx-12, mid), lab, 23*S, 'white', bold=True, anchor='right')
    draw_mixed(d, R(64, 962), NOTE, 21*S, MUTED)
    draw_mixed(d, R(64, 994), SOURCE, 21*S, MUTED)
    draw_mixed(d, R(1016, 994), 'Das deutsche Wissen', 21*S, MUTED, anchor='right')
    save(img, out, '畫風C_色塊拼貼版.png')


if __name__ == '__main__':
    OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(OUT, exist_ok=True)
    for f in (style_a, style_b, style_c):
        f(OUT)
