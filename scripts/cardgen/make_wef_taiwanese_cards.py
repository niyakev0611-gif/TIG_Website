# -*- coding: utf-8 -*-
"""未來就業報告 2027 延伸：在德台灣人求職數據圖卡（畫風A：報紙數據版）
================================================================
把 WEF 報告的產業與德國專頁數字，加上德國官方與產業公會的統計，
整理成 5 張跟在德台灣人求職最相關的數據卡。版型函式沿用
make_wef_jobs_charts.py（報紙數據版）。

數據出處（交稿前逐一核對過）：
  - WEF《Future of Jobs Report 2027》德國專頁（p.147）、產業專頁（p.249–303）
  - Bitkom《Der Arbeitsmarkt für IT-Fachkräfte》2026（2026/09/03 新聞稿）
  - 德國聯邦勞動署《Fachkräfteengpassanalyse 2025》（2026/09/02 新聞稿）
  - 聯邦議院新聞 hib 497/2026（2025 年藍卡核發數）
  - 聯邦議院質詢答覆 21/7546（缺工職業的外籍從業者比例）
  - 藍卡 2027 門檻：德國外交部〈Mindestgehalt – Arbeitsmigration 2027〉
  - 在德台灣人數：僑委會駐德國代表處僑務秘書地區僑情（2018 年底，引用聯邦統計局）

用法：python3 scripts/cardgen/make_wef_taiwanese_cards.py <輸出資料夾>
"""
import os
import sys

from make_wef_jobs_charts import (
    grouped_bars, diverging_pairs, big_numbers, TEAL, ORANGE, GREY, INK,
)

WEF = '資料：World Economic Forum《Future of Jobs Report 2027》'

CARDS = [
 dict(kind=grouped_bars, kicker='德國 IT 職場　數據圖表',
  title='德國 IT 職缺，三年少了將近一半',
  subtitle='企業找不到人的 IT 職缺數，以及企業說找不到人的原因',
  x0=330, x1=860, vmax=160, ticks=False, row_h=62, head_h=64, top=308,
  groups=[
   ('IT 職缺缺口', TEAL, [
     ('2023 年', 149, '14.9 萬個', GREY), ('2025 年', 109, '10.9 萬個', GREY),
     ('2026 年', 79, '7.9 萬個')], 160),
   ('企業找不到人的原因', ORANGE, [
     ('應徵者德語不足', 47, '47%'), ('專業能力不足', 43, '43%'),
     ('不熟最新技術', 33, '33%')], 60),
  ],
  notes=('另有 31% 的企業表示，IT 職缺幾乎收不到履歷。',
         '聯邦勞動署 2025 年缺工分析：軟體開發已不再列為缺工職業。'),
  source='資料：Bitkom《Arbeitsmarkt für IT-Fachkräfte》2026；德國聯邦勞動署',
  file='WEF2027_求職數據1_德國IT職缺.png'),
 dict(kind=diverging_pairs, kicker='資訊與科技服務業　數據圖表',
  title='資訊業：AI 人才在長，軟體開發停滯',
  subtitle='資訊與科技服務業雇主預估 2027–2032 年各職位的淨增減（%）',
  series=[(GREY, '各產業平均'), (TEAL, '資訊與科技服務業')],
  x0=360, x1=950, vmin=-40, vmax=50, step=10, row_h=88,
  rows=[('AI 與機器學習專家', 38, 45),
        ('資料分析與資料科學', 25, 26),
        ('資料工程師', 23, 23),
        ('業務與客戶經理', 14, 16),
        ('軟體與應用程式開發', 8, 0),
        ('行政助理', -22, -26)],
  notes=('報告的產業專頁是全球數據，沒有細分到德國。',),
  source=WEF,
  file='WEF2027_求職數據2_資訊業職位.png'),
 dict(kind=grouped_bars, kicker='產業展望　數據圖表',
  title='哪些產業還在擴編？',
  subtitle='預期 2032 年前人力會增加的雇主比例（全球各產業）',
  x0=360, x1=880, vmax=80, step=20, tick=lambda g: f'{g}%', row_h=44, top=296,
  groups=[
   ('', TEAL, [
     ('照護與社會服務', 66, '66%'), ('航太與國防', 64, '64%'),
     ('電子業', 55, '55%'), ('營建與工程', 55, '55%'),
     ('醫療保健', 54, '54%'), ('汽車業', 54, '54%'),
     ('資訊與科技服務', 51, '51%'), ('全部產業平均', 49, '49%', GREY),
     ('工業製造', 48, '48%'), ('化學業', 44, '44%'),
     ('銀行與資本市場', 37, '37%')]),
  ],
  notes=('汽車業同時有 28% 雇主把縮編列為主要策略：擴編和裁員會發生在不同職位。',),
  source=WEF,
  file='WEF2027_求職數據3_擴編產業.png'),
 dict(kind=diverging_pairs, kicker='德國專頁　數據圖表',
  title='德國雇主怎麼看移民與人才流動',
  subtitle='淨影響分數：認為對公司成長有利的雇主比例，減去認為不利的比例',
  series=[(GREY, '全球'), (TEAL, '德國')],
  x0=400, x1=960, vmin=-80, vmax=80, step=40, row_h=88,
  rows=[('跨國遠距與數位服務', 75, 74),
        ('勞動與青年人口成長', 55, 41),
        ('移民與人才流動增加', 24, 17),
        ('移民與人才流動減少', -33, -40),
        ('人口老化', -66, -53)],
  notes=('全球雇主估計，移民增加可淨增 800 萬個工作；移民減少是少數會讓工作淨減少的趨勢。',),
  source=WEF,
  file='WEF2027_求職數據4_德國看移民.png'),
 dict(kind=big_numbers, kicker='在德求職　關鍵數字',
  title='在德國找工作，先看這六個數字',
  subtitle='在德台灣人、藍卡與缺工職業的官方統計',
  cell_h=200, num_size=60, label_size=26,
  cells=[
   ('約 7–8 千人', '在德台灣人', ('2018 年底；僑委會引用德國聯邦統計局',), ORANGE),
   ('54,951', '2025 年核發的藍卡', ('2026 年 1–4 月再核發 13,606 張',), TEAL),
   ('€53,100', '2027 年藍卡年薪門檻', ('2027 年 1 月 1 日起；2026 年是 €50,700',), TEAL),
   ('€48,108.60', '缺工職業與新鮮人門檻', ('缺工職業、畢業 3 年內、IT 人才適用',), TEAL),
   ('157', '2025 年的缺工職業', ('2023 年有 183 個；照護與醫療缺最多',), ORANGE),
   ('14.6%', '缺工職業中的外籍從業者', ('2025 年 6 月，約 130 萬人',), ORANGE),
  ],
  notes=(),
  source='資料：僑務委員會、德國外交部、聯邦議院、德國聯邦勞動署',
  file='WEF2027_求職數據5_關鍵數字.png'),
]

if __name__ == '__main__':
    OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(OUT, exist_ok=True)
    for c in CARDS:
        c['kind'](c, OUT)
