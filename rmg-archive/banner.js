/*
 * Read Me! GIRLS! 非公式アーカイブ: 各ページ最上部の案内帯
 * 原本には無い、アーカイブ側で追加したスクリプトです。
 * 説明: rmg-archive/index.html
 */
(function () {
  var me = document.currentScript;
  if (!me || document.getElementById('rmg-archive-banner')) return;

  // フレームの中では、メニュー用の細いフレームには出さない
  if (window.top !== window.self) {
    var w = window.innerWidth || 0, h = window.innerHeight || 0;
    if (w < 400 || h < 200) return;
  }

  var about = new URL('index.html', me.src).href;

  var bar = document.createElement('div');
  bar.id = 'rmg-archive-banner';
  bar.style.cssText =
    'all:initial;display:block;box-sizing:border-box;width:100%;' +
    'padding:4px 8px;background:#ffffcc;border-bottom:1px solid #cccc00;' +
    'color:#333333;font:12px/1.5 sans-serif;text-align:left;';
  bar.appendChild(document.createTextNode(
    'このページは『Read Me! GIRLS!』（スカポン太氏）の非公式アーカイブです。原本と異なる点があります。 '));

  var a = document.createElement('a');
  a.href = about;
  a.target = '_top';
  a.style.cssText = 'color:#0000cc;text-decoration:underline;font:inherit;';
  a.appendChild(document.createTextNode('このアーカイブについて'));
  bar.appendChild(a);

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
