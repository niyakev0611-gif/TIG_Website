#!/usr/bin/env python3
"""
make_webp.py — 替網站文章用到的 PNG／JPG 產生同名 .webp，給 build.js 包成 <picture> 使用。

為什麼：週報一頁兩百多張 1080×1080 PNG 圖卡（約 70 MB），WebP 品質 85 約可省 75% 流量，
肉眼看不出差異。原始 PNG 一律保留不動——FB／IG／Threads 排程吃的是 PNG 公開網址，
不支援 WebP 的舊瀏覽器也會自動退回 PNG。

用法（repo 根目錄）：
    python3 scripts/make_webp.py           # 只轉新增或有更動的圖
    python3 scripts/make_webp.py --force   # 全部重轉

只處理 js/data.js 內文 <img> 實際引用到的圖，不會轉沒用到的素材。
轉出來的 WebP 若沒有比原檔小（少數小截圖會這樣），就不保留，build.js 會照用原圖。
每週新增圖卡後，跑完本腳本再跑 `node scripts/build.js`。
"""
import argparse
import os
import re
import sys
import urllib.parse

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
QUALITY = 85


def referenced_images():
    with open(os.path.join(ROOT, 'js', 'data.js'), encoding='utf8') as f:
        src = f.read()
    refs = set()
    for m in re.findall(r'<img\b[^>]*?\bsrc="/?(assets/images/[^"]+\.(?:png|jpe?g))"', src, re.I):
        refs.add(urllib.parse.unquote(m))
    return sorted(refs)


def convert(rel, force):
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        return 'missing'
    out = os.path.splitext(path)[0] + '.webp'
    if not force and os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(path):
        return 'skip'
    with Image.open(path) as im:
        has_alpha = im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info)
        im = im.convert('RGBA' if has_alpha else 'RGB')
        im.save(out, 'WEBP', quality=QUALITY, method=6)
    if os.path.getsize(out) >= os.path.getsize(path):
        os.remove(out)
        return 'not-smaller'
    return 'converted'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--force', action='store_true', help='忽略時間戳記，全部重轉')
    args = ap.parse_args()

    stats = {}
    before = after = 0
    for rel in referenced_images():
        result = convert(rel, args.force)
        stats[result] = stats.get(result, 0) + 1
        if result == 'missing':
            print(f'⚠️  找不到圖檔：{rel}', file=sys.stderr)
        webp = os.path.splitext(os.path.join(ROOT, rel))[0] + '.webp'
        if os.path.exists(webp):
            before += os.path.getsize(os.path.join(ROOT, rel))
            after += os.path.getsize(webp)

    print('結果：' + '、'.join(f'{k} {v}' for k, v in sorted(stats.items())))
    if before:
        print(f'有 WebP 版本的圖：原始 {before / 1048576:.1f} MB → WebP {after / 1048576:.1f} MB'
              f'（省 {100 - after * 100 / before:.0f}%）')


if __name__ == '__main__':
    main()
