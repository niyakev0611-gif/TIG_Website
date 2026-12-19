# -*- coding: utf-8 -*-
"""藍卡換永居（Niederlassungserlaubnis）— 版主親身經驗圖卡（城市不具名）
================================================================
產出 4 張 Seedling Flat 資訊卡：
  1. 被要求考試：只有 B1 不夠，還要「Leben in Deutschland」或入籍測驗
  2. 2026 最新規定：年限、DTZ 變嚴、藍卡薪資門檻
  3. 文件清單：版主實際被要的東西＋補件經驗
  4. 完整時間軸另見 make_blue_card_timeline_card.py（藍卡→永居→入籍）

用法：
  python3 scripts/cardgen/make_blue_card_pr_cards.py <輸出資料夾>
"""
import os
import sys

from make_weekly_cards import make_card, check_glyphs

LABEL = '居留'
DATE_RANGE = '2026/11'

CARDS = [
 dict(theme='#D4740E', badges=[('被要求考試', True), ('只有 B1 不夠', False)], illu='diploma',
  title='只有 B1 不夠，還要考德國社會常識',
  subtitle='2020/3 起，藍卡換永居也要證明了解德國法律與社會制度',
  stats=[('17／33', '入籍測驗及格門檻'),
         ('€25', '入籍測驗報名費')],
  bullets=[
   ('兩種證書擇一', '「Leben in Deutschland」測驗或入籍測驗（Einbürgerungstest）都能用，兩者題庫相同。'),
   ('申請免考沒成功', '我以在德國唸過書、德文程度高為由申請免考，外事局仍回覆：B1 只能證明語言能力。'),
   ('報名到拿證書約一個月', '1/19 寄報名表給當地市民大學（VHS），2/13 考試，2/26 證書就寄給外事局。'),
  ],
  takeaway=('避坑建議', '送件前就把測驗考好：題庫公開、可以線上練習，比事後補件省下好幾個月。'),
  file='BlueCardPR_圖卡1_社會常識測驗.png'),
 dict(theme='#7C3AED', badges=[('2026 最新', True), ('規定更新', False)], illu='idcard',
  title='2026 年申請永居，這些規定變了',
  subtitle='A1 路線縮短、移民德語測驗變嚴、藍卡薪資門檻再調高',
  stats=[('21／27 個月', 'B1／A1 申請年限'),
         ('€50,700', '2026 藍卡年薪門檻')],
  bullets=[
   ('A1 路線縮短', '2024/3/1 起，A1 德文從 33 個月縮短為 27 個月；B1 德文維持 21 個月。'),
   ('移民德語測驗變嚴', '2026/11/1 起，DTZ 要拿 B1，各部分都有最低門檻，不能再靠單科高分拉過關。'),
   ('藍卡門檻再調高', '2026 年一般職業 €50,700、缺工職業 €45,934.20；2027/1/1 起 €53,100、€48,108.60。'),
  ],
  takeaway=('因應建議', '11/1 前拿到的 B1 證書不必重考；藍卡續發時，指紋與照片最長可沿用 7 年。'),
  file='BlueCardPR_圖卡2_2026新規定.png'),
 dict(theme='#2563EB', badges=[('準備文件', True), ('清單', False)], illu='checklist',
  title='藍卡換永居要準備的文件',
  subtitle='以我申請的外事局為例，各地要求略有不同，送件前先問清楚',
  stats=[('21 個月', '有 B1 德文最快可申請'),
         ('3 個月', '最新的薪資單')],
  bullets=[
   ('身分與居留', '申請表、護照、目前的藍卡；領卡時要帶舊居留卡和舊護照，有 Fiktionsbescheinigung 也要帶。'),
   ('工作與收入', '雇主在職證明、最近 3 個月薪資單；審得久會被要求補最新的，用 email 寄就可以。'),
   ('保險與語言', '退休保險繳費紀錄、B1 證書，加上 Leben in Deutschland 或入籍測驗證書。'),
  ],
  takeaway=('送件提醒', '住房證明（租約或房屋所有權狀）也要備好；文件齊全，外事局才會約你按指紋。'),
  file='BlueCardPR_圖卡3_文件清單.png'),
]

if __name__ == '__main__':
    OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(OUT, exist_ok=True)
    for c in CARDS:
        check_glyphs(c)
        make_card(c, os.path.join(OUT, c['file']), LABEL, DATE_RANGE)
        print('✓', c['file'])
