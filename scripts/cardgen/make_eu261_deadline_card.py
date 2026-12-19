# -*- coding: utf-8 -*-
"""EU261 年底時效提醒卡（2026/12）
================================================================
2023 年延誤的航班，德國 3 年時效在 2026/12/31 到期——單張提醒卡，
與 make_eu261_cards.py 同系列、同版型（make_card）。

用法：
  python3 scripts/cardgen/make_eu261_deadline_card.py <輸出資料夾>
"""
import os
import sys

from make_weekly_cards import make_card, check_glyphs

LABEL = 'EU261'
DATE_RANGE = '2026/12'

CARDS = [
 dict(
  theme='#D4740E', badges=[('時效提醒', True), ('EU261', False)], illu='airplane',
  title='2023 年延誤的班機，12/31 前最後申請',
  subtitle='德國的 3 年時效從航班當年年底起算，過了就不能再請求',
  stats=[('12/31', '2023 年航班的最後期限'),
         ('€250–600', '依飛行距離，每位乘客')],
  bullets=[
   ('先翻旅行紀錄', '2023 年抵達晚了 3 小時以上、起飛前不到 14 天才被取消，或機位超賣被拒絕登機，卻從沒申請過的航班，都還來得及。'),
   ('寫信不會停止計時', '只寄信給航空公司、對方沒回，時效照樣在 12/31 到期；向聯邦航空局（LBA）投訴也一樣。'),
   ('來不及就送調解', '向調解機構 söp 線上申請，可以讓時效暫停計算，對乘客免費；調解不成仍可走法院。'),
  ],
  takeaway=('行事曆提醒', '2024 年的航班到 2027 年 12 月 31 日；2027/10/23 以後的新航班，改成起飛後 9 個月內申請。'),
  file='EU261_圖卡6_二〇二三航班年底到期.png'),
]

if __name__ == '__main__':
    OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(OUT, exist_ok=True)
    for c in CARDS:
        check_glyphs(c)
        make_card(c, os.path.join(OUT, c['file']), LABEL, DATE_RANGE)
        print('✓', c['file'])
