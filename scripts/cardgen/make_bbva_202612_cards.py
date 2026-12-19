# -*- coding: utf-8 -*-
"""BBVA 銀行推薦 — 2026/12 更新版圖卡產生器
================================================================
BBVA 自 2026/12/15 起調整新戶條件：利率與回饋從 3.75% 調高到 4.25%，
但優惠期從 6 個月縮短為 4 個月、4.25% 只算 €10 萬以內、每月回饋計算上限從 €400 降為 €353。
版型、配色、插畫沿用 make_bbva_cards.py（2026/11 版），11 月版圖卡保留不動。

條件查證（2026/12/15）：
  - 前 4 個月 4.25%（€10 萬以內；€10 萬–€50 萬 2.5%；逾 €50 萬不計息）：BBVA 官網 Gehaltskonto 頁、biallo 12/14、dealdoktor 12/15
  - 12/15 起首次開戶適用：biallo、dealdoktor（官網註腳仍寫 15.09.2026，疑未更新）
  - 優惠期後 2.50%，有薪轉／退休金或兩張卡每月合計刷滿 €1,500 為 3.00%：BBVA 官網 Gehaltskonto 頁
  - 回饋 4.25%、每月計算上限 €353、每月最高 €15、4 個月最高 €60，從首刷起算：BBVA 官網 Debitkarte 頁、biallo
  - 推薦：新戶 €40、註冊後 90 天內用 BBVA Debit 卡完成一筆消費、無最低金額：BBVA 官網推薦活動頁
  - 試算 €10,000：4 個月 4.25% ≈ €142；加上後 2 個月 2.50% ≈ €42，6 個月合計 ≈ €183（稅前、未計複利）

另產出一張 Revolut 比較卡 v2（銀行推薦文 Revolut 段落使用；原 v1 已用於 12 月 Revolut 貼文，不覆蓋）。

用法：
  python3 make_bbva_202612_cards.py <BBVA 輸出資料夾> [<Revolut 輸出資料夾>]
"""
import os
import sys

from make_weekly_cards import make_card, check_glyphs

LABEL = '銀行推薦'
DATE_RANGE = '2026/12 更新'

CARDS = [
 dict(
  theme='#2563EB', badges=[('銀行推薦', True), ('12 月更新', False)], illu='bankcard',
  title='BBVA 新戶條件：利息和回饋都調高到 4.25%',
  subtitle='免月費的德國帳戶，12/15 起開戶前 4 個月都是 4.25%',
  stats=[('4.25%', '前 4 個月活存利率'),
         ('€40', '用推薦碼開戶並首刷')],
  bullets=[
   ('三件事一個帳戶搞定', '帳戶與 Debit 卡永久免月費、不需薪轉；同一個帳戶就有活存利息和刷卡現金回饋。'),
   ('全線上開戶', '線上幾分鐘開好、虛擬卡馬上能用；Apple Pay、Google Pay 都能綁。'),
   ('適合誰？', '想把生活費放著就生利息、日常刷卡又想拿回饋的在德生活者。'),
  ],
  takeaway=('12 月新條件', '利率從 3.75% 調高到 4.25%，但優惠期從 6 個月縮短為 4 個月，高利只算 €10 萬以內。'),
  file='BBVA_202612_圖卡1_封面.png'),
 dict(
  theme='#0D9488', badges=[('利息', True), ('活存', False)], illu='interestrate',
  title='前 4 個月 4.25%，之後還有 2.50%',
  subtitle='利息每月入帳、隨時可動用，不是定存',
  stats=[('4.25%', '前 4 個月・€10 萬以內'),
         ('2.50–3.00%', '優惠期後變動利率')],
  bullets=[
   ('分段計息', '餘額 €10 萬以內 4.25%；€10 萬到 €50 萬的部分 2.5%；超過 €50 萬不計息。'),
   ('優惠期後', '基本 2.50%；有薪資或退休金入帳，或兩張卡每月合計刷滿 €1,500，升到 3.00%。'),
   ('變動利率', '長期利率每季檢視、可能調整，但保證不低於歐洲央行存款利率的 25%。'),
  ],
  takeaway=('試算', '存 €10,000 放滿前 4 個月，稅前約 €142 利息；連後 2 個月一起算，半年約 €183。'),
  file='BBVA_202612_圖卡2_活存利率.png'),
 dict(
  theme='#D4740E', badges=[('回饋', True), ('Cashback', False)], illu='dealtag',
  title='刷卡回饋 4.25%，4 個月最高 €60',
  subtitle='Debit 卡消費自動入帳，從第一筆刷卡起算 4 個月',
  stats=[('€353', '每月消費計算上限'),
         ('€15', '每月回饋上限')],
  bullets=[
   ('怎麼算', '每月前 €353 的刷卡消費回饋 4.25%，最多 €15；連續 4 個月刷滿就是 €60。'),
   ('自動入帳', '回饋直接進帳戶，不用貼發票、不用另外報名活動。'),
   ('這些不算', '提領現金、加密貨幣、博弈投注、催收款項、付給銀行與金融機構的費用不計回饋。'),
  ],
  takeaway=('用卡建議', '每月刷到 €353 就到頂，超過的部分不會多拿；固定開銷集中刷這張最划算。'),
  file='BBVA_202612_圖卡3_刷卡回饋.png'),
 dict(
  theme='#C0392B', badges=[('新戶', True), ('開戶禮', False)], illu='coins',
  title='用推薦碼開戶，首刷後入帳 €40',
  subtitle='推薦碼 1E4C0020FB1A6A｜開戶時填入',
  stats=[('€40', '新戶開戶獎勵'),
         ('90 天', '註冊後完成首刷的期限')],
  bullets=[
   ('第一步', '線上開戶時，在推薦碼欄位填入 1E4C0020FB1A6A。'),
   ('第二步', '註冊後 90 天內，用 BBVA Debit 卡（虛擬卡或實體卡都行）完成一筆消費，沒有最低金額。'),
   ('第三步', '條件達成後 €40 自動入帳，不用另外申請；同一筆首刷也會啟動 4 個月回饋。'),
  ],
  takeaway=('提醒', '限從未開過 BBVA 帳戶的新客戶；獎勵金額與條件以 BBVA 官網當期公告為準。'),
  file='BBVA_202612_圖卡4_開戶40歐.png'),
 dict(
  theme='#7C3AED', badges=[('開戶前', True), ('先看清楚', False)], illu='checklist',
  title='開戶前要知道的三件事',
  subtitle='純數位銀行，沒有實體分行',
  stats=[('€10 萬', '西班牙存款保險保障'),
         ('德／英', 'App 介面語言')],
  bullets=[
   ('存款保障看西班牙', 'BBVA 德國是西班牙 BBVA 的分行，存款由西班牙存款保險保障，每人 €10 萬。'),
   ('4.25% 只有 4 個月', '比舊條件少 2 個月；之後轉為 2.50% 起的變動利率，但多數免費活期帳戶根本不計息。'),
   ('全靠 App', '沒有分行窗口，客服透過 App 或電話；App 只有德文與英文。'),
  ],
  takeaway=('版主心得', '版主自己也在用；以上為個人使用心得與條款整理，非投資建議，條件以官網為準。'),
  file='BBVA_202612_圖卡5_開戶前須知.png'),
]

REVOLUT_CARD = dict(
  theme='#2563EB', badges=[('比較', True), ('Revolut vs BBVA', False)], illu='coins',
  title='跟 BBVA 比：一樣 4.25%、一樣約 4 個月',
  subtitle='存 €10,000 放 4 個月，稅前利息幾乎打平',
  stats=[('€140', 'Revolut 4.25%・約 4 個月'),
         ('€142', 'BBVA 4.25%・4 個月')],
  bullets=[
   ('Revolut', '4.25% 最多約 4 個月、€25,000 以內，每期要刷卡 3 筆；德國存款保險保障。'),
   ('BBVA', '4.25% 前 4 個月、€10 萬以內，不必刷卡；之後還有 2.50% 起的長期利率；西班牙存款保險保障。'),
   ('怎麼選', '天天用 Revolut 刷卡的人，條件幾乎不費力；只想放著生利息、金額較大的人，BBVA 比較省事。'),
  ],
  takeaway=('版主心得', '兩間版主都在用；以上為個人使用心得與條款整理，非投資建議，條件以官網為準。'),
  file='Revolut_202612_圖卡4_比較BBVA_v2.png')

if __name__ == '__main__':
    OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
    OUT_REV = sys.argv[2] if len(sys.argv) > 2 else OUT
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(OUT_REV, exist_ok=True)
    for c in CARDS:
        check_glyphs(c)
        make_card(c, os.path.join(OUT, c['file']), LABEL, DATE_RANGE)
    check_glyphs(REVOLUT_CARD)
    make_card(REVOLUT_CARD, os.path.join(OUT_REV, REVOLUT_CARD['file']), LABEL, DATE_RANGE)
