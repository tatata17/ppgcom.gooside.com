/*
 * Read Me! GIRLS! 非公式アーカイブ: 各ページ最上部の案内帯 + スマホ向け表示
 * 原本には無い、アーカイブ側で追加したスクリプトです。
 * 説明: rmg-archive/index.html
 *
 * - PC では案内帯を 1 行出すだけで、原本の表示には手を加えない。
 * - 画面の狭い端末 (スマホ) では、画面幅に収まるよう表示を調整する
 *   (rmg-archive/mobile.css)。調整していることを案内帯に明記し、
 *   原本どおりの表示に切り替えられるようにする。
 * - <script ... data-banner="off"> のページ (トップページ) は、PC では帯を出さない。
 */
(function () {
  var me = document.currentScript;
  if (!me || document.getElementById('rmg-archive-banner')) return;

  var framed = window.top !== window.self;
  var KEY = 'rmgArchiveView';

  function getPref() {
    try { return window.localStorage.getItem(KEY); } catch (e) { return null; }
  }
  function setPref(v) {
    try {
      if (v) window.localStorage.setItem(KEY, v);
      else window.localStorage.removeItem(KEY);
    } catch (e) { /* 保存できなくても表示は続ける */ }
  }

  // スマホ判定: 端末の画面幅で見る (viewport 指定前の innerWidth は当てにならない)
  var small = !framed && window.screen && Math.min(screen.width, screen.height) <= 600 && screen.width <= 600;
  var mobile = small && getPref() !== 'original';

  if (mobile) {
    var head = document.head || document.getElementsByTagName('head')[0] || document.documentElement;
    var vp = document.createElement('meta');
    vp.name = 'viewport';
    vp.content = 'width=device-width, initial-scale=1';
    head.appendChild(vp);
    var css = document.createElement('link');
    css.rel = 'stylesheet';
    css.href = new URL('mobile.css', me.src).href;
    head.appendChild(css);
    document.documentElement.className += ' rmg-mobile';

    // 表の中の画像は CSS の「最大 100%」だけだと、隣の文章に押されて極端に小さくなることがある。
    // 元の幅と、同じ行に並ぶ画像の数から「これ以上は縮めない幅」を決める。
    // それでページが画面からはみ出す場合は、控えめな値でやり直し、だめなら何もしない。
    var imgWidth = function (img) {
      return parseInt(img.getAttribute('width'), 10) || img.naturalWidth || 0;
    };
    var applyMin = function (ratio) {
      var vw = document.documentElement.clientWidth || window.innerWidth || 360;
      var imgs = document.querySelectorAll('td img, th img');
      for (var i = 0; i < imgs.length; i++) {
        var img = imgs[i];
        img.style.minWidth = '';
        var w = imgWidth(img);
        if (w < 60) continue;                       // アイコン類はそのまま
        var row = img.closest('tr');
        if (!row) continue;
        var n = 0;
        var inRow = row.querySelectorAll('img');
        for (var k = 0; k < inRow.length; k++) {
          if (imgWidth(inRow[k]) >= 60 && inRow[k].closest('tr') === row) n++;
        }
        var room = Math.floor(vw * ratio);
        if (n > 1) room = Math.min(room, Math.floor((vw - 24) / n) - 10);
        var min = Math.min(w, room);
        if (min >= 40) img.style.minWidth = min + 'px';
      }
    };
    var overflows = function () {
      var d = document.documentElement;
      return d.scrollWidth > d.clientWidth + 1;
    };
    var keepImages = function () {
      if (!document.body) return;
      applyMin(0);                                  // いったん解除して、元からはみ出すページかを見る
      if (overflows()) return;
      var steps = [0.24, 0.16];
      for (var s = 0; s < steps.length; s++) {
        applyMin(steps[s]);
        if (!overflows()) return;
      }
      applyMin(0);
    };
    document.addEventListener('DOMContentLoaded', keepImages);
    window.addEventListener('load', keepImages);
  }

  // フレームの中では、メニュー用の細いフレームには帯を出さない
  if (framed) {
    var w = window.innerWidth || 0, h = window.innerHeight || 0;
    if (w < 400 || h < 200) return;
  }
  // トップページは【ご案内】枠があるので、PC では帯を出さない
  if (me.getAttribute('data-banner') === 'off' && !small) return;

  var about = new URL('index.html', me.src).href;

  var bar = document.createElement('div');
  bar.id = 'rmg-archive-banner';
  bar.style.cssText =
    'all:initial;display:block;box-sizing:border-box;width:100%;' +
    'padding:4px 8px;background:#ffffcc;border-bottom:1px solid #cccc00;' +
    'color:#333333;font:12px/1.5 sans-serif;text-align:left;';

  function link(text, href, onclick) {
    var a = document.createElement('a');
    a.href = href;
    a.target = '_top';
    a.style.cssText = 'color:#0000cc;text-decoration:underline;font:inherit;white-space:nowrap;';
    a.appendChild(document.createTextNode(text));
    if (onclick) a.onclick = onclick;
    return a;
  }
  function text(s) { bar.appendChild(document.createTextNode(s)); }

  // トップページは【ご案内】枠に同じ説明があるので、帯は表示切り替えの件だけにする
  var brief = me.getAttribute('data-banner') === 'off';
  var lead = brief ? '' : 'このページは『Read Me! GIRLS!』（スカポン太氏）の非公式アーカイブです。';

  if (mobile) {
    text(lead + 'スマホ向けに表示を調整しており、原本のレイアウトとは異なります。 ');
    bar.appendChild(link('原本の表示にする', '#', function () {
      setPref('original'); location.reload(); return false;
    }));
    if (!brief) text(' ／ ');
  } else if (small) {
    text(lead + '原本どおりの表示にしています。 ');
    bar.appendChild(link('スマホ向け表示にする', '#', function () {
      setPref(null); location.reload(); return false;
    }));
    if (!brief) text(' ／ ');
  } else {
    text('このページは『Read Me! GIRLS!』（スカポン太氏）の非公式アーカイブです。原本と異なる点があります。 ');
  }
  if (!brief || !small) bar.appendChild(link('このアーカイブについて', about));

  function place() {
    if (document.body && document.body.contains(me)) {
      me.parentNode.insertBefore(bar, me);
    } else if (document.body) {
      document.body.insertBefore(bar, document.body.firstChild);
    }
  }
  if (document.body && document.body.contains(me)) {
    place();
  } else {
    document.addEventListener('DOMContentLoaded', place);
  }
})();
