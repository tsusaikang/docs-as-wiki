#!/usr/bin/env node
// 기록 페이지 휴대폰 폭 확인 — node <스킬>/scripts/records-mobile-check.js 또는 저장소에 복사한 경로 <주소> [<주소> ...]
// 폭 360·430(CSS px) × 브라우저 글자 100%·125% × 라이트·다크에서 계산된 글자 크기, 글자·배경 대비,
// 가로 넘침, 글자 잘림, 버튼 겹침을 값으로 검사한다. 출력이 없고 종료 코드 0이면 통과.
// Playwright가 없으면 아래 check()를 브라우저 devtools 기기 모드(360·430) 콘솔에 붙여 실행한다.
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
    const sc = scroller(e), inner = sc && sc !== e, r = e.getBoundingClientRect();   // 스스로 가로 스크롤되는 상자(.table-wrap, pre) 안은 넘침으로 보지 않음
    const hasText = /^(input|select|textarea)$/.test(tag) || [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (hasText) {
      const fs = parseFloat(cs.fontSize);
      const short = /^(time|small|sup|sub)$/.test(tag) || /\b(badge|meta|date|tag|chip)\b/.test(cls);
      const aux = /^(label|input|select|textarea|button|figcaption|code|kbd|pre)$/.test(tag) || /\b(note|hint|detail|caption|foot|aux)\b/.test(cls);
      const min = short ? 14 : aux ? 16 : 18;   // 분류 규칙은 프로젝트의 클래스 이름에 맞게 고친다
      if (fs < min) out.push(`글자 ${fs}px < ${min}px: ${name(e)} "${e.textContent.trim().slice(0, 24)}"`);
      const lt = lum(cs.color), lb = bgLum(e);
      if (lt !== null) { const ratio = (Math.max(lt, lb) + 0.05) / (Math.min(lt, lb) + 0.05);
        if (ratio < 4.5) out.push(`대비 ${ratio.toFixed(1)}:1 < 4.5:1: ${name(e)} "${e.textContent.trim().slice(0, 24)}"`); }
    }
    if (!inner && !over(e.parentElement) && r.right > W + 1) out.push(`가로 넘침 ${Math.round(r.right - W)}px: ${name(e)}`);  // 가장 바깥 요소만 보고
    if (/hidden|clip/.test(cs.overflowY) && e.scrollHeight > e.clientHeight + 1) out.push(`글자 잘림: ${name(e)}`);
  }
  if (document.documentElement.scrollWidth > W + 1) out.push(`페이지 가로 넘침: ${document.documentElement.scrollWidth}px > ${W}px`);
  const btns = [...document.querySelectorAll('a,button,[role=button],input[type=submit]')].filter(vis).map(b => [b, b.getBoundingClientRect()]);
  for (let i = 0; i < btns.length; i++) for (let j = i + 1; j < btns.length; j++) {
    const [a, ra] = btns[i], [b, rb] = btns[j];
    if (a.contains(b) || b.contains(a)) continue;
    if (ra.left < rb.right - 2 && rb.left < ra.right - 2 && ra.top < rb.bottom - 2 && rb.top < ra.bottom - 2)
      out.push(`버튼 겹침: "${a.textContent.trim().slice(0, 12)}" ↔ "${b.textContent.trim().slice(0, 12)}"`);
  }
  return out;
}

(async () => {
  const urls = process.argv.slice(2);
  if (!urls.length) { console.log('사용: node <스킬>/scripts/records-mobile-check.js 또는 저장소에 복사한 경로 <주소> [<주소> ...]'); process.exit(2); }
  const browser = await chromium.launch();
  let bad = 0;
  for (const url of urls) for (const width of [360, 430]) {
    const page = await browser.newPage({ viewport: { width, height: 800 } });
    await page.goto(url, { waitUntil: 'load' });
    for (const scheme of ['light', 'dark']) {
      await page.emulateMedia({ colorScheme: scheme });
      for (const zoom of ['100%', '125%']) {
        await page.evaluate(z => { document.documentElement.style.fontSize = z; }, zoom);
        for (const line of await page.evaluate(check)) { console.log(`${url} [${width}px ${scheme} 글자 ${zoom}] ${line}`); bad++; }
      }
    }
    await page.close();
  }
  await browser.close();
  console.log(bad ? `✗ ${bad}건` : '✓ 휴대폰 폭 확인 통과 (360·430px × 글자 100·125% × 라이트·다크)');
  process.exit(bad ? 1 : 0);
})();
