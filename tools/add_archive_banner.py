#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
各ページの最上部に、非公式アーカイブの案内帯 (rmg-archive/banner.js) を読み込む 1 行を入れる。

- 挿入位置は <!-- St-HP-H --> の直前 (= 旧ホストが <body> 直後に広告を入れていた場所)。
- 挿入するのは ASCII のみの 1 行なので、ページの文字コードには影響しない。
- フレーム定義ページ (<frameset>) には入れない (script を入れるとフレームが壊れるため)。
- トップページ (index.html / index.htm) はこのスクリプトでは扱わない
  (【ご案内】枠があるので、data-banner="off" を付けた行を手で入れてある)。
- 何度実行しても二重には入らない。

使い方:
    python add_archive_banner.py <リポジトリのフォルダ>            # 確認のみ
    python add_archive_banner.py <リポジトリのフォルダ> --apply    # 書き換える
"""
import os
import re
import sys

MARK = b'<!-- St-HP-H -->'
EXTS = ('.html', '.htm', '.zhtml')
SKIP = {'index.html', 'index.htm'}          # ルート直下のみ
FRAMESET = re.compile(rb'<frameset', re.I)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    apply = '--apply' in sys.argv
    if len(args) != 1 or not os.path.isdir(args[0]):
        print(__doc__)
        sys.exit(1)
    root = os.path.abspath(args[0])

    done = skipped_frame = already = 0
    for d, dirs, files in os.walk(root):
        for x in ('.git', 'rmg-archive', 'tools'):
            if x in dirs:
                dirs.remove(x)
        rel = os.path.relpath(d, root)
        depth = 0 if rel == '.' else rel.count(os.sep) + 1
        for name in files:
            if not name.lower().endswith(EXTS):
                continue
            if depth == 0 and name in SKIP:
                continue
            path = os.path.join(d, name)
            with open(path, 'rb') as f:
                data = f.read()
            if MARK not in data:
                continue
            if b'rmg-archive/banner.js' in data:
                already += 1
                continue
            if FRAMESET.search(data):
                skipped_frame += 1
                continue
            tag = ('<script src="%srmg-archive/banner.js" charset="UTF-8"></script>'
                   % ('../' * depth)).encode('ascii')
            data = data.replace(MARK, tag + MARK, 1)
            done += 1
            if apply:
                with open(path, 'wb') as f:
                    f.write(data)

    print('%s: %d ファイル (フレーム定義のため除外 %d / 挿入済み %d)'
          % ('挿入しました' if apply else '挿入対象 (確認のみ・未変更)', done, skipped_frame, already))


if __name__ == '__main__':
    main()
