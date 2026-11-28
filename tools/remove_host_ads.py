#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GOOSIDE/FC2 が自動挿入した広告ブロックを取り除くスクリプト。

対象: <!-- St-HP-H --> ... <!-- En-HP-H -->  (ページ冒頭の広告)
      <!-- St-HP-F --> ... <!-- En-HP-F -->  (ページ末尾: サービス終了ポップアップ、
                                              FC2カウンター、[PR]リンク)

- 目印のコメント自体は残し、中身だけを空にする (どこに何があったかの記録として)。
- バイト単位で処理するので、文字コード (UTF-8 / Shift_JIS 混在) や改行コードは変えない。
- 目印の外側 (原作者が書いた部分) には一切触れない。

使い方:
    python remove_host_ads.py <リポジトリのフォルダ>            # 確認のみ (何も書き換えない)
    python remove_host_ads.py <リポジトリのフォルダ> --apply    # 実際に書き換える
"""
import os
import re
import sys

BLOCKS = [
    re.compile(rb'(<!-- St-HP-H -->).*?(<!-- En-HP-H -->)', re.S),
    re.compile(rb'(<!-- St-HP-F -->).*?(<!-- En-HP-F -->)', re.S),
]
EXTS = ('.html', '.htm', '.zhtml')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    apply = '--apply' in sys.argv
    if len(args) != 1 or not os.path.isdir(args[0]):
        print(__doc__)
        sys.exit(1)
    root = args[0]

    changed = 0
    blocks = 0
    saved = 0
    for d, dirs, files in os.walk(root):
        if '.git' in dirs:
            dirs.remove('.git')
        for name in files:
            if not name.lower().endswith(EXTS):
                continue
            path = os.path.join(d, name)
            with open(path, 'rb') as f:
                old = f.read()
            new = old
            n_total = 0
            for rx in BLOCKS:
                new, n = rx.subn(rb'\1\2', new)
                n_total += n
            if new != old:
                changed += 1
                blocks += n_total
                saved += len(old) - len(new)
                if apply:
                    with open(path, 'wb') as f:
                        f.write(new)

    mode = '書き換えました' if apply else '書き換え対象 (確認のみ・未変更)'
    print('%s: %d ファイル / %d ブロック / %.1f KB 削減' % (mode, changed, blocks, saved / 1024))
    if not apply:
        print('実際に書き換えるには --apply を付けて実行してください。')


if __name__ == '__main__':
    main()
