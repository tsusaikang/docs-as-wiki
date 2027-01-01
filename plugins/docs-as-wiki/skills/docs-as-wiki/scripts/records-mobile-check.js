#!/usr/bin/env node
// Checks record pages at phone width: node <skill>/scripts/records-mobile-check.js (or the copy in the repository) <address> [<address> ...]
// At widths 360 and 430 (CSS px) × browser text 100% and 125% × light and dark, checks the computed text sizes, text/background contrast,
// horizontal overflow, clipped text and overlapping buttons by value. No output lines and exit code 0 mean it passed.
// Without Playwright, paste check() below into the console of the browser's device mode (360 and 430).
const { chromium } = require('playwright');

function check() {
  const W = document.documentElement.clientWidth, out = [];
  const name = e => '<' + e.tagName.toLowerCase() + ((e.getAttribute('class') || '').trim() ? ' .' + e.getAttribute('class').trim().split(/\s+/)[0] : '') + '>';
  const lum = c => { const m = (c || '').match(/[\d.]+/g); if (!m) return null; const [r, g, b, a = 1] = m.map(Number); if (a === 0) return null;
    const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const bgLum = e => { for (let p = e; p; p = p.parentElement) { const l = lum(getComputedStyle(p).backgroundColor); if (l !== null) return l; }
    return matchMedia('(prefers-color-scheme: dark)').matches ? 0 : 1; };
  const vis = e => { const r = e.getBoundingClientRect(); return e.getClientRects().length > 0 && (r.width > 1 || r.height > 1); };
  const scroller = e => { for (let p = e; p && p !== document.body; p = p.parentElement) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll') return p; } return null; };
  const over = e => e && e !== document.body && e.getBoundingClientRect().right > W + 1;
  for (const e of [...document.querySelectorAll('body *')].filter(vis)) {
    const cs = getComputedStyle(e), tag = e.tagName.toLowerCase(), cls = (e.getAttribute('class') || '');
    const sc = scroller(e), inner = sc && sc !== e, r = e.getBoundingClientRect();   // inside a box that scrolls sideways by itself (.table-wrap, pre) nothing counts as overflow
    const hasText = /^(input|select|textarea)$/.test(tag) || [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (hasText) {
      const fs = parseFloat(cs.fontSize);
      const short = /^(time|small|sup|sub)$/.test(tag) || /\b(badge|meta|date|tag|chip)\b/.test(cls);
      const aux = /^(label|input|select|textarea|button|figcaption|code|kbd|pre)$/.test(tag) || /\b(note|hint|detail|caption|foot|aux)\b/.test(cls);
      const min = short ? 14 : aux ? 16 : 18;   // adjust these rules to the class names of the project
      if (fs < min) out.push(`text ${fs}px < ${min}px: ${name(e)} "${e.textContent.trim().slice(0, 24)}"`);
      const lt = lum(cs.color), lb = bgLum(e);
      if (lt !== null) { const ratio = (Math.max(lt, lb) + 0.05) / (Math.min(lt, lb) + 0.05);
        if (ratio < 4.5) out.push(`contrast ${ratio.toFixed(1)}:1 < 4.5:1: ${name(e)} "${e.textContent.trim().slice(0, 24)}"`); }
    }
    if (!inner && !over(e.parentElement) && r.right > W + 1) out.push(`horizontal overflow ${Math.round(r.right - W)}px: ${name(e)}`);  // reports only the outermost element
    if (/hidden|clip/.test(cs.overflowY) && e.scrollHeight > e.clientHeight + 1) out.push(`clipped text: ${name(e)}`);
  }
  if (document.documentElement.scrollWidth > W + 1) out.push(`page overflows horizontally: ${document.documentElement.scrollWidth}px > ${W}px`);
  const btns = [...document.querySelectorAll('a,button,[role=button],input[type=submit]')].filter(vis).map(b => [b, b.getBoundingClientRect()]);
  for (let i = 0; i < btns.length; i++) for (let j = i + 1; j < btns.length; j++) {
    const [a, ra] = btns[i], [b, rb] = btns[j];
    if (a.contains(b) || b.contains(a)) continue;
    if (ra.left < rb.right - 2 && rb.left < ra.right - 2 && ra.top < rb.bottom - 2 && rb.top < ra.bottom - 2)
      out.push(`overlapping buttons: "${a.textContent.trim().slice(0, 12)}" ↔ "${b.textContent.trim().slice(0, 12)}"`);
  }
  return out;
}

(async () => {
  const urls = process.argv.slice(2);
  if (!urls.length) { console.log('usage: node <skill>/scripts/records-mobile-check.js <address> [<address> ...]'); process.exit(2); }
  const browser = await chromium.launch();
  let bad = 0;
  for (const url of urls) for (const width of [360, 430]) {
    const page = await browser.newPage({ viewport: { width, height: 800 } });
    await page.goto(url, { waitUntil: 'load' });
    for (const scheme of ['light', 'dark']) {
      await page.emulateMedia({ colorScheme: scheme });
      for (const zoom of ['100%', '125%']) {
        await page.evaluate(z => { document.documentElement.style.fontSize = z; }, zoom);
        for (const line of await page.evaluate(check)) { console.log(`${url} [${width}px ${scheme} text ${zoom}] ${line}`); bad++; }
      }
    }
    await page.close();
  }
  await browser.close();
  console.log(bad ? `✗ ${bad} problem(s)` : '✓ phone width check passed (360 and 430 px × text 100 and 125% × light and dark)');
  process.exit(bad ? 1 : 0);
})();
