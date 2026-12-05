# -*- coding: utf-8 -*-
"""Revolut 新戶活存 4.25% — 2026/12 圖卡產生器
================================================================
條件查證（2026/12/05，以 Chrome 開啟官方原文逐條閱讀）：
  - 活動條款 https://www.revolut.com/de-DE/legal/IAS-Promotion-2026/
      4,25 % p.a.、不分方案、最多 4 個 30 天週期、週期須在開戶後 120 天內開始、
      ≤ 25.000 €、第 1 期無條件、之後每期 3 筆「echte Kartentransaktionen」每筆 ≥ 5 €、
      2026/8/18 起、須從未在 Revolut 集團開過個人帳戶、KYC 後 30 天內開活存
  - 開戶前資訊（Stand 04/08/2026）
      https://www.revolut.com/de-DE/legal/pre-contractual-information-instant-access-savings-account/
      Standard/Plus ≤ 5.000 € 2,25 %、以上 1,25 %；Premium ≤ 10.000 € 2,25 %、以上 1,50 %；
      Ultra ≤ 100.000 € 2,50 %；每日計息每日撥入；德國分行預扣稅；
      資金存於 Deutsche Bank AG 信託集合帳戶，德國存款保險每人 100.000 €
  - 方案比較 https://www.revolut.com/de-DE/our-pricing-plans/
  （Metal 優惠後利率兩頁不一致：2,25 % vs 2,50 %，故圖卡不列 Metal）

用法：
  python3 make_revolut_cards.py <輸出資料夾>
"""
import os
import sys

from make_weekly_cards import make_card, check_glyphs

LABEL = '銀行推薦'
DATE_RANGE = '2026/12 更新'

CARDS = [
 dict(
  theme='#2E8B57', badges=[('銀行推薦', True), ('新戶限定', False)], illu='interestrate',
  title='Revolut 新戶活存 4.25%，最多約 4 個月',
  subtitle='只限從沒開過 Revolut 的人，€25,000 以內適用',
  stats=[('4.25%', '新戶活存優惠利率'),
         ('€25,000', '優惠利率的額度上限')],
  bullets=[
   ('誰能拿', '在德國稅務居住、年滿 18 歲，而且從未在 Revolut 集團開過個人帳戶；已經有帳戶的人不適用。'),
   ('不分方案', '免費的 Standard 也適用；完成身分驗證後 30 天內，要開好第一個活存帳戶。'),
   ('利息每天入帳', '每天計息、每天撥入，錢隨時可以轉回主帳戶，不是定存。'),
  ],
  takeaway=('適合誰', '剛來德國、還沒開 Revolut 的人；已經是 Revolut 用戶的讀者，這檔優惠拿不到。'),
  file='Revolut_202612_圖卡1_新戶活存.png'),
 dict(
  theme='#D4740E', badges=[('條件', True), ('刷卡門檻', False)], illu='hourglass',
  title='想拿滿 4 個月：每 30 天刷卡 3 筆',
  subtitle='每筆至少 €5，用 Revolut 卡做一般購物才算',
  stats=[('4 期', '每期 30 天，最多 4 期'),
         ('3 筆', '每期刷卡門檻・每筆至少 €5')],
  bullets=[
   ('第 1 期不用條件', '開第一個活存帳戶就自動開始，這 30 天什麼都不用做。'),
   ('之後每期刷 3 筆', '當期內刷滿 3 筆才能續下一期；沒刷滿就退回方案利率，之後補滿 3 筆可以重新啟動。'),
   ('120 天內要開始', '每一期都必須在開戶後 120 天內開始，最多 4 期。'),
  ],
  takeaway=('這些不算', '領現金、轉帳、換匯、儲值、禮物卡、加密貨幣、繳稅罰款、水電瓦斯都不計；超市、餐廳、網購才算。'),
  file='Revolut_202612_圖卡2_刷卡條件.png'),
 dict(
  theme='#7C3AED', badges=[('優惠後', True), ('存款保障', False)], illu='piggybank',
  title='優惠結束後：免費方案 2.25%',
  subtitle='Standard 方案 €5,000 以內 2.25%，超過的部分 1.25%',
  stats=[('2.25%', 'Standard・€5,000 以內'),
         ('€100,000', '德國存款保險每人保障')],
  bullets=[
   ('付費方案較高', 'Premium 為 €10,000 以內 2.25%、超過 1.50%；Ultra 為 €100,000 以內 2.50%。利率浮動，可能隨歐洲央行調整。'),
   ('錢放在德意志銀行', '活存資金存在 Revolut 於德意志銀行開立的信託集合帳戶，受德國存款保險保障。'),
   ('會直接預扣稅', '德國分行會預扣資本利得稅；記得在 App 裡設定免稅額度申請（Freistellungsauftrag）。'),
  ],
  takeaway=('觀察重點', '優惠期過後利率就不算高；4 個月後若有大筆存款，值得再比較其他活存帳戶。'),
  file='Revolut_202612_圖卡3_優惠後利率.png'),
 dict(
  theme='#2563EB', badges=[('比較', True), ('Revolut vs BBVA', False)], illu='coins',
  title='跟 BBVA 比：利率較高，但期間短、額度小',
  subtitle='存 €10,000 放 4 個月，稅前利息約差 €17',
  stats=[('€140', 'Revolut 4.25%・4 個月'),
         ('€123', 'BBVA 3.75%・同樣 4 個月')],
  bullets=[
   ('Revolut', '4.25% 最多約 4 個月、€25,000 以內，每期要刷卡 3 筆；德國存款保險保障。'),
   ('BBVA', '3.75% 前 6 個月、€200,000 以內，不必刷卡；之後還有 2.50% 起的長期利率；西班牙存款保險保障。'),
   ('怎麼選', '天天用 Revolut 刷卡的人，條件幾乎不費力；只想放著生利息、金額較大的人，BBVA 比較省事。'),
  ],
  takeaway=('版主心得', '兩間版主都在用；以上為個人使用心得與條款整理，非投資建議，條件以官網為準。'),
  file='Revolut_202612_圖卡4_比較BBVA.png'),
]

if __name__ == '__main__':
    OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(OUT, exist_ok=True)
    for c in CARDS:
        check_glyphs(c)
        make_card(c, os.path.join(OUT, c['file']), LABEL, DATE_RANGE)
