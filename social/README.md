# social/ — 社群貼文文字稿與排程檔（找檔案先看這裡）

**一個主題一個資料夾，不分年份。** 每篇貼文固定兩個檔：

- `{名稱}_社群貼文.txt` — 人看的：FB 條列版＋IG 精簡版＋Threads 版，開頭註明用哪些圖卡、建議排程時間
- `{名稱}_posts.json` — 機器用的：`node scripts/social-post.mjs` 自動排程發文吃這個檔

## 資料夾分類

| 資料夾 | 內容 | 對應圖卡位置 |
|---|---|---|
| `weekly/` | 德國週報（W27、W28、W29…） | `assets/images/2026/weekly/` |
| `tax/` | 報稅系列（期限提醒 Steuerfrist、申報義務 Steuerpflicht…） | `assets/images/2026/tax/` |
| `bbva/` | BBVA 銀行推薦／開箱／信用卡 | `assets/images/bbva/` |
| `worldcup/` | 世足特別版 | `assets/images/2026/weekly/`（世足卡混在週報卡中） |
| `visa/` | Visa Bonus 回饋活動（海外刷卡 2%、秋季網購檔） | `assets/images/2026/visa/` |
| `fuel/` | 油價專題（Spritpreise 成因分析、12 點規則） | `assets/images/2026/fuel/` |
| `thg/` | 電動車碳權 THG-Quote（配額變現、資格、選商） | `assets/images/2026/thg/` |
| `bahncard/` | BahnCard 25 九月促銷（回本試算、mydealz 平台介紹） | `assets/images/2026/bahncard/` |
| `payback/` | PAYBACK American Express 卡（推薦加碼、集點與條件） | `assets/images/2026/payback/` |
| `eu261/` | EU261 歐盟航空乘客權利（延誤補償、適用範圍、申請管道、2027 新制） | `assets/images/2026/eu261/` |
| `ees/` | 入境歐洲新制（EES 指紋登記、EasyPASS 自動通關、ETIAS 延期） | `assets/images/2026/ees/` |
| `residence/` | 居留三部曲（藍卡申請、藍卡換永居、入籍）親身經驗 | `assets/images/2026/residence/` |
| `jobs/` | 就業趨勢（世界經濟論壇未來就業報告 2027：成長與衰退職缺、德國專頁、汽車業、招募方式） | `assets/images/2026/wef/` |

新主題 → 開新資料夾（小寫英文短名），並在上表加一列。

## 為什麼圖卡不搬過來？

`assets/images/**` 的路徑就是網站的公開網址（文章頁 `<img>`、sitemap、
已發布的社群貼文都指向它），搬動會讓網站圖片 404，所以圖卡留在原位、
年份層也保留。要找某篇貼文的圖卡：開該貼文的 `_社群貼文.txt`，
**第一段就列了圖卡完整路徑**；或按上表直接進對應資料夾。

## 排程指令備忘

```bash
node scripts/social-post.mjs --week 29 --dry-run          # 週報：預覽
node scripts/social-post.mjs --week 29                    # 週報：正式排程
node scripts/social-post.mjs --file social/tax/Steuerpflicht_posts.json --dry-run   # 單篇主題
node scripts/social-post.mjs --list                       # 看目前排程
```

IG／Threads launchd 的執行紀錄在 `social/ig-post.log`、`social/threads-post.log`；
Threads token 自動續期紀錄在 `social/threads-refresh.log`（皆 gitignored）。
其餘檔案（txt、json、本 README）**都要 commit 進 repo**，pull 之後才能直接開檔複製。
