# -*- coding: utf-8 -*-
"""居留三部曲（藍卡 → 永居 → 入籍）— 藍卡篇與入籍篇的資訊卡
================================================================
永居篇的資訊卡在 make_blue_card_pr_cards.py；三篇的時間軸卡在
make_blue_card_timeline_card.py。資料依政府公告（2026/11 查核）＋版主親身經驗。

用法：
  python3 scripts/cardgen/make_residence_series_cards.py <輸出資料夾>
"""
import os
import sys

from make_weekly_cards import make_card, check_glyphs

DATE_RANGE = '2026/11'

BLUECARD = [
 dict(theme='#2563EB', badges=[('2026 最新', True), ('申請條件', False)], illu='briefcase',
  title='德國藍卡申請條件：學歷、工作、薪資',
  subtitle='2026 年門檻 €50,700／€45,934.20，2027 年再調高',
  stats=[('€53,100', '2027 一般職業（1/1 起）'),
         ('€48,108.60', '2027 缺工職業與新鮮人')],
  bullets=[
   ('學歷要被認可', '先查德國學歷資料庫 anabin：學校、學位、科系都要對得上；對不上就向 ZAB 申請認證。'),
   ('工作要對口', '要有德國雇主至少 6 個月的具體工作合約，工作內容要符合你的學歷。'),
   ('較低門檻要勞動署同意', '缺工職業（IT、工程、醫師等）和畢業 3 年內的新鮮人可用較低門檻，但要聯邦勞動署同意。'),
  ],
  takeaway=('過來人建議', 'ZAB 認證最好跟簽約同時送；我 2/22 送件、3/5 拿到結果，約 2 週。'),
  file='BlueCard_圖卡1_申請條件.png'),
 dict(theme='#0D9488', badges=[('德國在台協會', True), ('文件清單', False)], illu='checklist',
  title='在台灣申請藍卡簽證要準備的文件',
  subtitle='依德國在台協會 2025/6 版清單：一套影本＋正本',
  stats=[('€75', '簽證費，以台幣繳'),
         ('約 1 週', '文件齊全的處理時間')],
  bullets=[
   ('身分', '護照（10 年內核發、至少 2 頁空白）與資料頁影本、線上申請表、2 張 3 個月內的證件照。'),
   ('工作', '德國雇主的工作合約或聘書（寫明年薪、職稱、工作內容），加上雇主填的雇用關係聲明。'),
   ('學歷與其他', '學歷證明＋anabin 查詢頁或 ZAB 認證、德或英文履歷、免責聲明；核發前會要入境日期與旅遊健保。'),
  ],
  takeaway=('過來人提醒', '我送件時 ZAB 結果還沒出來，被要求補件多來回一次；文件不是德、英文就要附翻譯。'),
  file='BlueCard_圖卡2_文件清單.png'),
]

NAT = [
 dict(theme='#C0392B', badges=[('2026 最新', True), ('入籍條件', False)], illu='reichstag',
  title='德國入籍條件：5 年、B1、入籍測驗',
  subtitle='2024 年起可保留原國籍；3 年快速入籍已在 2025 年撤回',
  stats=[('5 年', '在德國合法居留'),
         ('€255', '成人入籍規費')],
  bullets=[
   ('居留與身分', '在德國合法居住滿 5 年、持有長期居留權，身分與國籍要能證明。'),
   ('語言與知識', '德文 B1，加上入籍測驗 33 題答對 17 題；永居時考過的證書可以沿用。'),
   ('生計與承諾', '不靠社會救助養活自己與家人、沒有重大犯罪紀錄，並聲明效忠基本法的民主秩序。'),
  ],
  takeaway=('台灣國籍呢？', '台灣國籍要向內政部申請並經許可才會喪失；但具外國國籍者原則上不能擔任台灣公職。'),
  file='Einbuergerung_圖卡1_入籍條件.png'),
 dict(theme='#374151', badges=[('準備文件', True), ('清單', False)], illu='contract',
  title='入籍申請要準備的文件',
  subtitle='以我收到的入籍機關清單為例，各地略有不同',
  stats=[('3 個月', '最近的薪資單'),
         ('17 個月', '我等到補件通知')],
  bullets=[
   ('申請與身分', '申請表與各項聲明、護照與居留卡影本、證件照、簽名的履歷、擴充版戶籍證明。'),
   ('出生與家庭', '出生證明（台灣人多用英文戶籍謄本，通常要先驗證）；已婚還要結婚證書。'),
   ('語言與收入', 'B1 證書、入籍測驗證書、雇主在職與薪資證明、最近 3 個月薪資單、退休保險投保紀錄。'),
  ],
  takeaway=('過來人提醒', '補件通知的期限只有約 2 週，長時間出國前請人代收信；補件時薪資單要換最新的。'),
  file='Einbuergerung_圖卡2_文件清單.png'),
]

if __name__ == '__main__':
    OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(OUT, exist_ok=True)
    for label, cards in (('藍卡', BLUECARD), ('入籍', NAT)):
        for c in cards:
            check_glyphs(c)
            make_card(c, os.path.join(OUT, c['file']), label, DATE_RANGE)
            print('✓', c['file'])
