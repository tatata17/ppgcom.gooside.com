#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
アーカイブ内の外部リンクが、現在もつながるかを調べて CSV にまとめる。

- ページは一切書き換えない (調べて一覧を作るだけ)。
- Python 標準ライブラリだけで動く (追加インストール不要)。
- 同じサイトへは 1 件ずつ、間隔を空けてアクセスする。

使い方:
    python check_external_links.py <リポジトリのフォルダ>
    python check_external_links.py <リポジトリのフォルダ> --out result.csv
    python check_external_links.py <リポジトリのフォルダ> --limit 50     # お試し (先頭 50 件だけ)

出力 (既定: external_links.csv、Excel でそのまま開ける):
    判定 / URL / HTTPステータス / 転送先 / エラー内容 / 参照ページ数 / 参照ページの例 / Wayback Machine で探すURL

判定の意味:
    OK          そのまま開けた
    転送        開けたが別の URL に転送された (移転、またはトップページへの転送 = 実質リンク切れの場合あり)
    リンク切れ  404 など、ページが無いという応答
    拒否        403 など。機械的なアクセスを断っているだけで、ブラウザでは開ける場合がある
    接続不可    サーバーが無い、応答が無い (閉鎖の可能性が高い)
"""
import csv
import os
import re
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

EXTS = ('.html', '.htm')
SKIP_DIRS = ('.git', 'rmg-archive', 'tools')
LINK = re.compile(r'<a\b[^>]*?\bhref\s*=\s*["\']?(https?://[^"\'\s>]+)', re.I)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) RMG-archive-link-check'
TIMEOUT = 20
WORKERS = 12
HOST_INTERVAL = 1.0      # 同じサイトへのアクセス間隔 (秒)


def read_text(path):
    with open(path, 'rb') as f:
        data = f.read()
    for enc in ('utf-8', 'cp932'):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass
    return data.decode('utf-8', 'replace')


def collect(root):
    """URL -> そのリンクを含むページの一覧"""
    found = defaultdict(list)
    for d, dirs, files in os.walk(root):
        for x in SKIP_DIRS:
            if x in dirs:
                dirs.remove(x)
        for name in files:
            if not name.lower().endswith(EXTS):
                continue
            path = os.path.join(d, name)
            rel = os.path.relpath(path, root).replace(os.sep, '/')
            for url in set(LINK.findall(read_text(path))):
                url = url.replace('&amp;', '&')
                found[url].append(rel)
    return found


_host_locks = defaultdict(threading.Lock)
_host_last = {}
_guard = threading.Lock()


def _wait_turn(host):
    with _guard:
        lock = _host_locks[host]
    lock.acquire()
    wait = HOST_INTERVAL - (time.time() - _host_last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    return lock


def _safe_url(url):
    # 日本語などを含む URL をそのまま送れる形にする
    parts = urllib.parse.urlsplit(url)
    host = parts.netloc.encode('idna').decode('ascii') if not parts.netloc.isascii() else parts.netloc
    return urllib.parse.urlunsplit((
        parts.scheme, host,
        urllib.parse.quote(parts.path, safe="/%:@!$&'()*+,;=~-._"),
        urllib.parse.quote(parts.query, safe="=&%:@!$'()*+,;/?~-._"),
        ''))


def check(url):
    """戻り値: (判定, ステータス, 転送先, エラー内容)"""
    try:
        target = _safe_url(url)
        host = urllib.parse.urlsplit(target).netloc.lower()
    except Exception as e:
        return ('接続不可', '', '', 'URL が不正: %s' % e)

    lock = _wait_turn(host)
    try:
        ctx = ssl.create_default_context()
        last = None
        for method in ('HEAD', 'GET'):
            req = urllib.request.Request(target, method=method, headers={
                'User-Agent': UA, 'Accept': '*/*', 'Accept-Language': 'ja,en;q=0.8'})
            try:
                with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as res:
                    final = res.geturl()
                    moved = final.rstrip('/') != target.rstrip('/')
                    return ('転送' if moved else 'OK', res.status, final if moved else '', '')
            except urllib.error.HTTPError as e:
                last = e
                if method == 'HEAD':
                    continue                # HEAD を受け付けないサイトがあるので GET でやり直す
                if e.code in (404, 410):
                    return ('リンク切れ', e.code, '', '')
                if e.code in (401, 403, 405, 429, 999):
                    return ('拒否', e.code, '', '')
                return ('リンク切れ', e.code, '', '')
            except Exception as e:
                last = e
                if method == 'HEAD':
                    continue
                reason = getattr(e, 'reason', e)
                return ('接続不可', '', '', str(reason)[:120])
        return ('接続不可', '', '', str(last)[:120])
    finally:
        _host_last[host] = time.time()
        lock.release()


def main():
    argv = sys.argv[1:]
    out = 'external_links.csv'
    limit = None
    args = []
    i = 0
    while i < len(argv):
        if argv[i] == '--out' and i + 1 < len(argv):
            out = argv[i + 1]; i += 2
        elif argv[i] == '--limit' and i + 1 < len(argv):
            limit = int(argv[i + 1]); i += 2
        else:
            args.append(argv[i]); i += 1
    if len(args) != 1 or not os.path.isdir(args[0]):
        print(__doc__)
        sys.exit(1)

    found = collect(args[0])
    urls = sorted(found)
    if limit:
        urls = urls[:limit]
    print('外部リンク %d 件を調べます (同じサイトへは %.0f 秒間隔)。' % (len(urls), HOST_INTERVAL))

    results = {}
    done = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(check, u): u for u in urls}
        for fut in as_completed(futures):
            u = futures[fut]
            try:
                results[u] = fut.result()
            except Exception as e:
                results[u] = ('接続不可', '', '', str(e)[:120])
            done += 1
            if done % 50 == 0 or done == len(urls):
                print('  %d / %d' % (done, len(urls)))

    order = {'接続不可': 0, 'リンク切れ': 1, '転送': 2, '拒否': 3, 'OK': 4}
    rows = sorted(urls, key=lambda u: (order.get(results[u][0], 9), u))
    with open(out, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['判定', 'URL', 'HTTPステータス', '転送先', 'エラー内容',
                    '参照ページ数', '参照ページの例', 'Wayback Machine で探すURL'])
        for u in rows:
            verdict, status, final, err = results[u]
            pages = sorted(found[u])
            wayback = '' if verdict == 'OK' else 'https://web.archive.org/web/2012*/' + u
            w.writerow([verdict, u, status, final, err, len(pages), pages[0], wayback])

    count = defaultdict(int)
    for u in urls:
        count[results[u][0]] += 1
    print('結果: ' + ' / '.join('%s %d' % (k, count[k]) for k in sorted(count, key=lambda k: order.get(k, 9))))
    print('保存しました: %s' % os.path.abspath(out))


if __name__ == '__main__':
    main()
