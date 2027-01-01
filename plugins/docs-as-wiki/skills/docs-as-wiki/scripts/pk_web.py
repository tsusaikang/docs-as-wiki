#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사람이 보는 웹 위키 — 문서·문서의 한 절·데이터의 행에서 정적 페이지를 만든다

  build                 결과 폴더에 웹 위키를 만든다(없어진 문서의 페이지는 지운다)
  build --check         만들지 않고, 결과물이 지금 내용과 같은지만 본다(다르면 종료 코드 1)
  build --take-index    손으로 만든 기록 목록(records 의 index.html)을 위키 첫 화면으로 바꾼다. 처음 한 번만 쓴다
  build --preview 폴더  서버 없이 파일을 눌러 볼 수 있는 미리보기를 다른 폴더에 만든다
  build --single 파일   위키 전체를 HTML 파일 하나로 만든다(휴대폰으로 보내 보거나 미리 보여 줄 때)
  summaries             사람이 읽을 요약이 없거나 원문이 바뀐 문서를 보인다. --ok ID… 는 요약을 지금 원문과 맞춰 본 뒤에 쓴다
  list                  웹 문서마다 주소와 정본(고칠 곳)을 보인다

내부 문서의 모양은 바꾸지 않아도 된다. 웹에 낼 것만 설정에 적거나 머리말에 publish: true 를 적는다. 적지 않은 문서는 나가지 않는다.
이 파일은 프로젝트에서 고치지 않는다. 저장소 tools/ 에 records-check.py·pk_wiki.py 와 함께 두고, 새 판은
python3 <스킬>/scripts/pk_docs.py sync --write 로 바꾼다. 파이썬 3.7 이상, 표준 라이브러리만 쓴다.
설정은 저장소 루트 .pk-docs.json 의 "web" 칸(자세한 것은 references/web-wiki.md):
  "web": {"out": "site/wiki", "url_prefix": "/wiki/", "title": "우리 기록", "intro": "한두 문장", "categories": "docs/web-categories.md",
          "docs": ["docs/"],
          "pages": [{"from": "docs/manual.md#보일러", "id": "boiler", "title": "보일러 관리", "categories": ["집 관리"], "summary": "한 줄"}],
          "sections": [{"from": "docs/decisions.md", "match": "^D-(?P<n>\\\\d+) (?P<title>.+)", "id": "d-{n}", "title": "{title}"}],
          "data": [{"file": "data/visits.json", "list": "visits", "id": "id", "title": "{date} {place}", "date": "date",
                    "categories": ["{person} 진료"], "facts": {"병원": "place"}, "body": "note", "files": "files", "publish": "web"}],
          "files": {"dir": "site/files", "url_prefix": "/files/"}, "records": true, "redirects": "site/_redirects"}
"""
import base64, csv, hashlib, html, importlib.util, json, mimetypes, os, re, shutil, subprocess, sys
from urllib.parse import quote

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOOL_VERSION = '3.0.0'   # docs-as-wiki 스킬 판. pk_docs.py sync 가 이 값으로 사본의 새·옛 판을 가른다


def load_wiki():
    p = os.path.join(HERE, 'pk_wiki.py')
    if not os.path.isfile(p): raise SystemExit('✗ pk_web.py 와 같은 폴더에 pk_wiki.py 가 있어야 한다 → python3 <스킬>/scripts/pk_docs.py sync --write')
    spec = importlib.util.spec_from_file_location('pk_wiki_mod', p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    if not hasattr(m, 'read_categories'): raise SystemExit('✗ pk_wiki.py 가 옛 판이다 → python3 <스킬>/scripts/pk_docs.py sync --write')
    return m


pw = load_wiki()
rc, ROOT, nfc, read = pw.rc, pw.ROOT, pw.nfc, pw.read
esc = lambda s: html.escape(str(s), quote=True)
ID = re.compile(r'\w[\w.-]*')   # 한글·한자도 된다
RESERVED = {'category', 'file', 'all', 'special', 'index.html', 'manifest.json', 'wiki.css', 'wiki.js', 'search.js'}
HIDDEN = '내부 문서'
SECRETS = [(r'(?<!\d)\d{6}-[1-4]\d{6}(?!\d)', '주민등록번호'), (r'(?<!\d)01[016789][- .]?\d{3,4}[- .]?\d{4}(?!\d)', '휴대폰 번호'),
           (r'(?<!\d)\d{4}-\d{4}-\d{4}-\d{4}(?!\d)', '카드 번호'), (r'\b(?:sk-[\w-]{20,}|ghp_\w{20,}|AKIA[0-9A-Z]{16}|AIza[\w-]{30,})', 'API 키')]
IMAGES = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.avif')


# ---- 마크다운 → HTML -------------------------------------------------------

class Markdown:
    """흔히 쓰는 마크다운만 바꾼다. HTML은 몇 가지 태그만 통과시키고 나머지는 글자로 보인다. 주석은 내보내지 않는다.
    link(주소, 글) 과 image(주소, 글) 이 HTML 을 돌려준다."""
    TAGS = re.compile(r'&lt;(/?(?:br|sub|sup|kbd|details|summary|mark)|br ?/|details open)&gt;', re.I)
    ITEM = re.compile(r'( *)([-*+]|\d{1,9}[.)])( +)(.*)$')

    def __init__(self, link, image, code, names=None, hide=None):
        self.link, self.image, self.code, self.toc, self.ids = link, image, code, [], {}
        self.hide = hide            # 글자로 적힌 비공개 문서 경로를 가리는 함수
        self.names = names          # 본문에 글자로 적힌 문서 이름(예: R-12)을 찾는 (정규식, {이름: 주소})

    def convert(self, text):
        text = self.no_comments(text.expandtabs(4))
        lv = [len(m.group(1)) for m in re.finditer(r'^(#{1,6})\s', pw.prose(text), re.M)]
        self.shift = 2 - min(lv) if lv else 0
        return self.blocks(text.split('\n'))

    @staticmethod
    def no_comments(text):
        out, fence, hide = [], None, False
        for l in text.split('\n'):
            m = re.match(r'\s*(```+|~~~+)', l)
            if m and not hide:
                if fence is None: fence = m.group(1)[:3]
                elif m.group(1).startswith(fence): fence = None
            elif not fence:
                if hide:
                    if '-->' not in l: continue
                    l, hide = l.split('-->', 1)[1], False
                l = re.sub(r'<!--.*?-->', '', l)
                if '<!--' in l: l, hide = l.split('<!--', 1)[0], True
                if re.match(r'\[[\w-]+\]: #', l): continue   # 주석으로 쓰는 링크 정의
            out.append(l)
        return '\n'.join(out)

    def inline(self, s):
        keep = []
        def hold(h): keep.append(h); return f'\0{len(keep) - 1}\0'
        s = s.replace('\0', '')
        s = re.sub(r'(`+)(.+?)(?<!`)\1(?!`)', lambda m: hold(self.code(m.group(2).strip())), s)
        s = re.sub(r'\\([\\`*_{}\[\]()#+\-.!|<>~])', lambda m: hold(esc(m.group(1))), s)
        url = r'\((<[^>]+>|(?:[^()\s]|\([^()]*\))+)(?:\s+"[^"]*")?\)'
        s = re.sub(r'!\[([^\]]*)\]' + url, lambda m: hold(self.image(m.group(2).strip('<>'), m.group(1))), s)
        s = re.sub(r'\[((?:[^\[\]]|\[[^\]]*\])*)\]' + url, lambda m: hold(self.link(m.group(2).strip('<>'), m.group(1), self.marks(m.group(1)))), s)
        s = re.sub(r'<(https?://[^>\s]+)>', lambda m: hold(self.link(m.group(1), m.group(1), esc(m.group(1)))), s)
        def bare(m):
            u = bare_url(m.group(0))
            return hold(self.link(u, u, esc(u))) + m.group(0)[len(u):] if u else m.group(0)
        s = re.sub(r'https?://[^\s<>\0]+', bare, s)
        if self.hide: s = self.hide(s)
        if self.names:              # 문서마다 처음 나온 곳만 연결한다
            def name(m):
                u = self.names[1].pop(m.group(0), None)
                return hold(self.link(u, m.group(0), esc(m.group(0)))) if u else m.group(0)
            s = self.names[0].sub(name, s)
        s = self.marks(s)
        for _ in range(4):
            if '\0' not in s: break
            s = re.sub('\0(\\d+)\0', lambda m: keep[int(m.group(1))], s)
        return s

    def marks(self, s):
        s = self.TAGS.sub(r'<\1>', html.escape(s, quote=False))
        s = re.sub(r'\*\*(?=\S)(.+?)(?<=\S)\*\*', r'<strong>\1</strong>', s, flags=re.S)
        s = re.sub(r'(?<![\w_])__(?=\S)(.+?)(?<=\S)__(?![\w_])', r'<strong>\1</strong>', s, flags=re.S)
        s = re.sub(r'(?<![\w*])\*(?=[^\s*])(.+?)(?<=[^\s*])\*(?!\*)', r'<em>\1</em>', s, flags=re.S)
        s = re.sub(r'(?<![\w_])_(?=[^\s_])(.+?)(?<=[^\s_])_(?![\w_])', r'<em>\1</em>', s, flags=re.S)
        return re.sub(r'~~(?=\S)(.+?)(?<=\S)~~', r'<del>\1</del>', s, flags=re.S)

    def heading(self, n, text):
        names, self.names = self.names, None
        shown = self.inline(text); self.names = names
        t = re.sub(r'<[^>]+>', '', shown)
        s = rc.slugify(text); c = self.ids.get(s, 0); self.ids[s] = c + 1
        a = s if not c else f'{s}-{c}'
        n = max(2, min(6, n + self.shift))
        self.toc.append((n, a, t))
        return f'<h{n} id="{esc(a)}">{shown}</h{n}>'

    @staticmethod
    def cells(l):
        l = l.strip()
        l = l[1:] if l.startswith('|') else l
        l = l[:-1] if l.endswith('|') and not l.endswith('\\|') else l
        out, cur, tick = [], '', False
        for i, ch in enumerate(l):
            if ch == '`': tick = not tick
            if ch == '|' and not tick and (i == 0 or l[i - 1] != '\\'): out.append(cur.strip()); cur = ''
            else: cur += ch
        return [c.replace('\\|', '|') for c in out + [cur.strip()]]

    def blocks(self, L, tight=False):
        out, i, para = [], 0, []
        def flush():
            if para:
                t = '\n'.join(para)
                t = re.sub(r'(?: {2,}|\\)\n', '\0BR\0', t) if '\n' in t else t
                h = '<br>'.join(self.inline(x) for x in t.split('\0BR\0'))
                out.append(h if tight else h if re.fullmatch(r'(?:\s*</?(?:details|summary)[^>]*>[^<]*)+', h) else f'<p>{h}</p>'); para.clear()
        while i < len(L):
            l = L[i]
            m = re.match(r'( *)(```+|~~~+)\s*([\w+-]*)', l)
            if m:
                flush(); j = i + 1
                while j < len(L) and not re.match(r'\s*' + re.escape(m.group(2)[:3]), L[j]): j += 1
                ind = len(m.group(1))
                out.append('<pre tabindex="0"><code>' + esc('\n'.join(x[min(ind, len(x) - len(x.lstrip())):] for x in L[i + 1:j])) + '</code></pre>')
                i = j + 1; continue
            if not l.strip(): flush(); i += 1; continue
            m = re.match(r' {0,3}(#{1,6})\s+(.+?)\s*#*\s*$', l)
            if m: flush(); out.append(self.heading(len(m.group(1)), m.group(2))); i += 1; continue
            if re.match(r' {0,3}([-*_])(?:\s*\1){2,}\s*$', l): flush(); out.append('<hr>'); i += 1; continue
            if '|' in l and i + 1 < len(L) and '-' in L[i + 1] and '|' in L[i + 1] and re.fullmatch(r'[\s|:-]+', L[i + 1]):
                flush(); head, al = self.cells(l), self.cells(L[i + 1]); j = i + 2
                st = [' class="c"' if a.startswith(':') and a.endswith(':') else ' class="r"' if a.endswith(':') else '' for a in al] + [''] * 50
                rows = []
                while j < len(L) and L[j].strip() and '|' in L[j]: rows.append((self.cells(L[j]) + [''] * len(head))[:len(head)]); j += 1
                out.append('<div class="table-wrap" tabindex="0"><table><thead><tr>' + ''.join(f'<th{st[k]}>{self.inline(c)}</th>' for k, c in enumerate(head)) + '</tr></thead><tbody>'
                           + ''.join('<tr>' + ''.join(f'<td{st[k]}>{self.inline(c)}</td>' for k, c in enumerate(r)) + '</tr>' for r in rows) + '</tbody></table></div>')
                i = j; continue
            if re.match(r' {0,3}>', l):
                flush(); j = i
                while j < len(L) and L[j].strip() and (re.match(r' {0,3}>', L[j]) or j > i): j += 1
                out.append('<blockquote>' + self.blocks([re.sub(r'^ {0,3}> ?', '', x) for x in L[i:j]]) + '</blockquote>'); i = j; continue
            m = self.ITEM.match(l)
            if m and not (para and m.group(2)[0].isdigit() and not m.group(2).startswith('1')):
                flush(); i, h = self.listing(L, i); out.append(h); continue
            para.append(l.strip() if not l.endswith('  ') else l.strip() + '  '); i += 1
        flush()
        return '\n'.join(out)

    def listing(self, L, i):
        m = self.ITEM.match(L[i]); base, num = len(m.group(1)), m.group(2)[0].isdigit()
        items, loose, start = [], False, m.group(2)[:-1]
        while i < len(L):
            m = self.ITEM.match(L[i])
            if not m or len(m.group(1)) > base + 1 or len(m.group(1)) < base or m.group(2)[0].isdigit() != num: break
            w = len(m.group(1)) + len(m.group(2)) + min(len(m.group(3)), 4)
            body, i = [m.group(4)], i + 1
            while i < len(L):
                l = L[i]; ind = len(l) - len(l.lstrip())
                if not l.strip():
                    nx = next((x for x in L[i + 1:] if x.strip()), None)
                    if nx is None or len(nx) - len(nx.lstrip()) < min(w, base + 2): break
                    body.append(''); loose = True
                elif ind >= min(w, base + 2): body.append(l[min(ind, w):])
                elif self.ITEM.match(l) or re.match(r'\s*(#{1,6}\s|```|~~~|>|\|)', l): break
                else: body.append(l.strip())
                i += 1
            items.append(body)
            k = i
            while k < len(L) and not L[k].strip(): k += 1
            n = self.ITEM.match(L[k]) if k < len(L) else None
            if n and k > i and base <= len(n.group(1)) <= base + 1 and n.group(2)[0].isdigit() == num: i = k
        h = []
        for b in items:
            t = re.match(r'\[([ xX])\]\s+(.*)', b[0])
            mark = ''
            if t: b[0] = t.group(2); mark = '<span class="check" aria-label="%s"></span>' % ('끝남' if t.group(1) != ' ' else '남음')
            h.append(f'<li{" class=task" if t else ""}{" data-done" if t and t.group(1) != " " else ""}>{mark}{self.blocks(b, tight=not loose)}</li>')
        tag = 'ol' if num else 'ul'
        return i, f'<{tag}{f" start={start}" if num and start != "1" else ""}>' + ''.join(h) + f'</{tag}>'


def plain(h): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'</?(?:a|strong|em|del|code|mark|sub|sup|kbd|span|b|i)\b[^>]*>', '', h)))).strip()


# ---- 위키 ------------------------------------------------------------------

class Doc:
    def __init__(self, id, src, title, base, text='', anchor=None, **k):
        self.id, self.src, self.title, self.base, self.text, self.anchor = str(id), src, title, base, text, anchor
        self.cats, self.summary, self.date = k.get('cats') or [], k.get('summary') or '', k.get('date') or ''
        self.status, self.milestone, self.aliases = k.get('status') or '', k.get('milestone') or '', k.get('aliases') or []
        self.facts, self.related, self.attach = k.get('facts') or [], k.get('related') or [], k.get('attach') or []
        self.url = k.get('url')          # 이미 있는 기록 페이지면 그 주소
        self.mention = k.get('mention') or ''      # 본문에서 이 문서를 부르는 말
        self.keywords, self.date_label = k.get('keywords') or '', k.get('date_label') or '기준'
        self.fold = k.get('fold')        # 요약이 있으면 원문을 접어 둔다
        self.links, self.files, self.back, self.html, self.toc = [], [], [], '', []


def fill(tpl, row):
    """'{칸} 글' 은 칸을 채우고('{칸:,}' 은 세 자리마다 쉼표), 중괄호가 없으면 칸 이름으로 본다"""
    def get(k):
        v = row
        for p in k.split('.'): v = v.get(p) if isinstance(v, dict) else None
        return '' if v is None else v
    def put(m):
        k, _, comma = m.group(1).strip().partition(':')
        v = get(k)
        return f'{int(v):,}' if comma == ',' and re.fullmatch(r'-?\d+', str(v)) else str(v)
    return re.sub(r'\{([^{}]+)\}', put, tpl).strip() if '{' in tpl else get(tpl)


def fact(x, row):
    """칸 하나, '{칸} 글', 또는 목록을 이어 붙이는 {"of": "parts", "each": "{name}({role})"}"""
    if isinstance(x, dict): return ', '.join(str(fill(x.get('each') or '{}', i)) if isinstance(i, dict) else str(i) for i in fill(x['of'], row) or [])
    return fill(x, row)


def no_marks(s): return re.sub(r'[`]|\*\*|~~', '', s).strip()


def digest(d):
    """요약이 바탕으로 삼은 원문의 지문. 줄바꿈·빈칸만 달라진 것은 같은 글로 본다"""
    return hashlib.sha256(re.sub(r'\s+', ' ', f'{d.title} {d.status} {d.text} {d.facts or ""}').strip().encode('utf-8')).hexdigest()[:12]


def bare_url(s):
    """글에 그냥 적힌 주소의 끝. 짝이 없는 닫는 괄호 앞에서 끝나고, 끝의 문장 부호는 뺀다: (https://a.b/c)는 → https://a.b/c"""
    pair, up = {')': '(', ']': '['}, []
    for i, c in enumerate(s):
        if c in '([': up.append(c)
        elif c in pair:
            if not up or up.pop() != pair[c]: s = s[:i]; break
    s = re.sub(r'[.,;:!?\'"(\[]+$', '', s)
    return s if re.match(r'https?://[^/]', s) else ''


def first(s): return re.split(r'(?<=[.!?])\s', s.strip(), maxsplit=1)[0]


def many(v):
    if isinstance(v, str): return [x.strip() for x in re.split('[,;]', v) if x.strip()]
    return list(v or [])


class Site:
    def __init__(self, preview=False):
        try: cfg = json.loads(read('.pk-docs.json'))
        except OSError: cfg = {}
        except ValueError as e: raise SystemExit(f'✗ .pk-docs.json 형식 오류: {e}')
        w = cfg.get('web')
        if not w: raise SystemExit('✗ .pk-docs.json 에 "web" 칸이 없다 — references/web-wiki.md 의 도입 절차를 볼 것')
        self.cfg, self.all, self.preview = w, cfg, preview
        if ('out' in w) != ('url_prefix' in w): raise SystemExit('✗ web 의 out 과 url_prefix 는 짝이다. 둘 다 적거나, 기록 페이지 자리(records 칸)에 만들려면 둘 다 뺀다')
        self.out = nfc(w.get('out') or rc.RECORDS_DIR).strip('/')
        p = str(w.get('url_prefix', rc.PREFIX)).strip('/')
        self.at_records = self.out == nfc(rc.RECORDS_DIR).strip('/')      # 기록 목록 자리가 곧 위키 첫 화면
        self.prefix = f'/{p}/' if p else '/'
        self.title = w.get('title') or '기록'
        self.errs, self.notes = [], []
        self.docs, self.by_path, self.by_id, self.masked = [], {}, {}, 0
        self.catfile = nfc(w.get('categories') or (cfg.get('wiki') or {}).get('categories') or 'docs/categories.md')
        self.cats, self.catrep = {}, {}
        if os.path.isfile(os.path.join(ROOT, self.catfile)):
            self.cats, self.catrep, e = pw.read_categories(self.catfile)
            self.errs += e + pw.category_errors(self.cats, self.catfile)
        elif w.get('categories'): self.errs.append(f'분류표가 없다 — {self.catfile}')
        f = w.get('files') or {}
        self.fdir, self.furl = nfc(f.get('dir') or '').strip('/'), '/' + str(f.get('url_prefix') or '/files/').strip('/') + '/'
        self.fnames = {nfc(k): v for k, v in (f.get('titles') or {}).items()}
        self.files = {}      # 저장소 경로 → 쓰는 문서들
        self.scan_private()
        self.skipped = set()
        self.load_docs(); self.load_pages(); self.load_sections(); self.load_data(); self.load_records()
        for x in many(self.cfg.get('skip')):
            if str(x) not in self.skipped: self.notes.append(f'web.skip 의 "{x}" 로 시작하는 문단이 웹에 내는 문서에 없다')
        self.load_summaries()
        self.index()
        self.render()

    # ---- 읽기 ----
    def scan_private(self):
        self.md = {}
        for d, ds, fs in os.walk(ROOT):
            ds[:] = [x for x in ds if not x.startswith('.') and x not in ('node_modules', 'dist')]
            for f in fs:
                if f.lower().endswith('.md'): self.md[nfc(os.path.relpath(os.path.join(d, f), ROOT)).replace(os.sep, '/')] = ''

    def add(self, d):
        if not d.url and (not ID.fullmatch(d.id) or d.id in RESERVED):
            self.errs.append(f'{d.src}: ID "{d.id}" 는 주소로 쓸 수 없다(글자·숫자·-·_·. 만, 예약어 {", ".join(sorted(x for x in RESERVED if "." not in x))} 제외)'); return
        o = self.by_id.get(d.id)
        if o: self.errs.append(f'ID "{d.id}" 가 두 번 있다 — {o.src}, {d.src}'); return
        self.by_id[d.id] = d; self.docs.append(d)

    @staticmethod
    def strip_title(text):
        """첫 제목은 페이지 제목으로 쓰므로 본문에서 뺀다"""
        L = text.split('\n')
        k = next((i for i, l in enumerate(L) if l.strip()), None)
        return '\n'.join(L[k + 1:]) if k is not None and re.match(r'#{1,6}\s', L[k]) else text

    def clean(self, text):
        for s, e in (self.all.get('wiki') or {}).get('generated') or []: text = re.sub(re.escape(s) + r'.*?' + re.escape(e), '', text, flags=re.S)
        skip = [str(x) for x in many(self.cfg.get('skip'))]
        if not skip: return text
        out, code, drop = [], '', False
        for l in text.split('\n'):            # 그 말로 시작하는 문단·인용문을 빈 줄까지 뺀다
            f = re.match(r'\s*(`{3,}|~{3,})', l)
            if f and not drop: code = '' if code and f.group(1).startswith(code) else code or f.group(1)
            if not l.strip(): drop = False
            elif not code and not drop:
                x = next((x for x in skip if re.sub(r'^[\s>*_]+', '', l).startswith(x)), None)
                if x: drop = True; self.skipped.add(x)
            if not drop: out.append(l)
        return '\n'.join(out)

    def load_docs(self):
        """머리말에 publish: true 를 적은 문서"""
        for base in self.cfg.get('docs') or (self.all.get('wiki') or {}).get('docs') or []:
            base = nfc(base).strip('/')
            for f in sorted(self.md):
                if f in self.by_path or not (base in ('.', '') or f == base or f.startswith(base + '/')): continue
                meta, body, errs = pw.front(read(f))
                if meta.get('publish') != 'true': continue
                self.errs += [f'{f}: {e}' for e in errs]
                g = lambda k: '' if isinstance(meta.get(k), list) else meta.get(k) or ''
                d = Doc(g('id') or os.path.splitext(os.path.basename(f))[0], f, pw.title_of(body, meta), f, self.strip_title(self.clean(body)), cats=meta.get('categories'),
                        summary=g('summary'), date=g('asof') or g('date'), status=g('status'), milestone=g('milestone'), aliases=meta.get('aliases'), related=many(meta.get('related')))
                self.by_path[f] = d; self.add(d)

    def load_pages(self):
        """설정에 적은 문서나 문서의 한 절. 내부 문서는 고치지 않는다"""
        for n, p in enumerate(self.cfg.get('pages') or [], 1):
            path, sec = rc.split_ref(str(p.get('from') or ''))
            if not os.path.isfile(os.path.join(ROOT, path)): self.errs.append(f'web.pages {n}번: 파일이 없다 — {path or "(from 없음)"}'); continue
            if path in self.by_path and not sec: self.errs.append(f'{path}: 머리말 publish 와 web.pages 에 함께 있다. 한 곳에만 적는다'); continue
            meta, body, _ = pw.front(read(path))
            if sec:
                r = rc.sections(body).get(sec)
                if not r: self.errs.append(f'web.pages {n}번: {path} 에 "{sec}" 절이 없다'); continue
                body = '\n'.join(body.splitlines()[r[0] - 1:r[1]])
            k = f'{path}#{sec}' if sec else path
            d = Doc(p.get('id') or (sec or os.path.splitext(os.path.basename(path))[0]), k, p.get('title') or pw.title_of(body, {} if sec else meta), path,
                    self.strip_title(self.clean(body)), sec, cats=many(p.get('categories')), summary=p.get('summary'), date=p.get('date'), status=p.get('status'),
                    milestone=p.get('milestone'), aliases=p.get('aliases'), related=many(p.get('related')), attach=many(p.get('files')), keywords=p.get('keywords'), date_label=p.get('date_label'), fold=p.get('fold'))
            self.by_path[k] = d; self.add(d)

    def load_sections(self):
        """한 문서에 같은 모양의 절이 이어질 때, 제목이 규칙에 맞는 절마다 문서 하나(결정 대장, 요구 대장)"""
        for n, s in enumerate(self.cfg.get('sections') or [], 1):
            path = nfc(s.get('from') or '')
            if not os.path.isfile(os.path.join(ROOT, path)): self.errs.append(f'web.sections {n}번: 파일이 없다 — {path or "(from 없음)"}'); continue
            try: pat = re.compile(s['match'])
            except (KeyError, re.error) as e: self.errs.append(f'web.sections {n}번: match 정규식 오류 — {e}'); continue
            body = pw.front(read(path))[1]; L = body.splitlines(); found = 0
            for a, (i, end) in rc.sections(body).items():
                h = re.match(r'(#{1,6})\s+(.+?)\s*#*\s*$', L[i - 1])
                m = pat.search(h.group(2)) if len(h.group(1)) == s.get('level', 2) else None
                if not m: continue
                found += 1
                row = {k: v or '' for k, v in m.groupdict().items()}
                g = lambda k: str(fill(s[k], row)) if s.get(k) else ''
                i_d, c = g('id'), s.get('categories')
                c = c.get(i_d, c.get('*')) if isinstance(c, dict) else c
                d = Doc(i_d, f'{path}#{a}', no_marks(g('title') or h.group(2)), path, self.strip_title(self.clean('\n'.join(L[i - 1:end]))), a,
                        cats=[str(fill(x, row)) if '{' in x else x for x in many(c)], date=g('date'), date_label=s.get('date_label'), status=g('status'),
                        summary=g('summary'), mention=g('mention'), fold=s.get('fold'))
                self.by_path[d.src] = d; self.add(d)
            if not found: self.errs.append(f'web.sections {n}번: {path} 에 match 에 맞는 {s.get("level", 2)}단계 제목이 없다')

    def load_data(self):
        """데이터의 행마다 문서 하나. 설정에 적은 칸만 나간다"""
        for s in self.cfg.get('data') or []:
            f = nfc(s.get('file') or '')
            try:
                if f.lower().endswith('.csv'):
                    with open(os.path.join(ROOT, f), encoding='utf-8-sig', newline='') as fh: rows = list(csv.DictReader(fh))
                else:
                    rows = json.loads(read(f))
                    if isinstance(rows, dict): rows = rows[s['list']] if 'list' in s else [dict(v, **{s.get('id', 'id'): k}) for k, v in rows.items()]
                for r in rows:
                    if s.get('publish') and str(fill(s['publish'], r)).strip().lower() not in ('true', '1', 'y', 'yes', '예', '게시'): continue
                    g = lambda k: str(fill(s[k], r)) if s.get(k) else ''
                    key = str(fill(s.get('id', 'id'), r))
                    c = s.get('categories')
                    cats = many(fill(c, r)) if isinstance(c, str) else [str(fill(x, r)) if '{' in x else x for x in c or []]
                    facts = [(k, v) for k, v in ((k, fact(x, r)) for k, x in (s.get('facts') or {}).items()) if v not in ('', None, [])]
                    d = Doc(key, f'{f}#{key}', g('title') or key, f, g('body'), mention=g('mention'), cats=cats, summary=g('summary'), date=g('date'), status=g('status'), milestone=g('milestone'),
                            facts=facts, date_label=s.get('date_label'), related=many(fill(s['related'], r)) if s.get('related') else [], attach=many(fill(s['files'], r)) if s.get('files') else [],
                            aliases=many(fill(s['aliases'], r)) if s.get('aliases') else [])
                    self.by_path[d.src] = d; self.add(d)
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as e: self.errs.append(f'{f}: 데이터를 읽지 못함 — {type(e).__name__} {e}')

    def load_records(self):
        """이미 있는 기록 페이지. 옮기지 않고 목록·분류·검색에 함께 싣는다"""
        r = self.cfg.get('records')
        if not r:
            n = len(rc.pages()) if self.at_records and os.path.isdir(rc.REC) else 0
            if n: self.errs.append(f'{rc.RECORDS_DIR} 에 기록 페이지 {n}개가 있는데 위키 목록에 싣지 않게 돼 있다 — web 에 "records": true 를 적는다')
            return
        if not os.path.isdir(rc.REC): self.errs.append(f'기록 페이지 폴더가 없다 — {rc.RECORDS_DIR}'); return
        given = r.get('categories') or {} if isinstance(r, dict) else {}
        for slug, meta in rc.pages():
            if not meta or '_error' in meta or meta.get('wiki') is False: continue
            h = read(rc.page_path(slug))
            m = re.search(r'<title>(.*?)</title>', h, re.S)
            t = meta.get('title') or (html.unescape(m.group(1)).strip() if m else slug)
            d = Doc('records-' + slug, rc.page_path(slug), t, rc.page_path(slug), cats=many(given.get(slug) or [c for c in many(meta.get('topics')) if c in self.cats]),
                    summary=meta.get('summary') or '', date=meta.get('asof') or meta.get('updated') or '', url=rc.PREFIX + slug + '/')
            b = re.search(r'<body.*?</body>', re.sub(r'<(script|style)\b.*?</\1>', '', h, flags=re.S), re.S)
            d.body_text = plain(b.group(0)) if b else ''
            self.by_path[d.src] = d; self.add(d)

    def load_summaries(self):
        """사람이 읽을 요약. 문서 ID로 적어 두어 정본의 자리가 바뀌어도 그대로 쓴다"""
        self.sumfile, self.sums, self.stale = nfc(self.cfg.get('summaries') or ''), {}, []
        for d in self.docs: d.digest = digest(d)
        if not self.sumfile: return
        try:
            self.sums = json.loads(read(self.sumfile))
            for i, v in self.sums.items():
                d = self.by_id.get(i)
                if not d: self.notes.append(f'{self.sumfile}: ID "{i}" 인 문서가 없다 — ID가 바뀌었으면 옮기고, 없어진 문서면 지운다'); continue
                d.summary = str(v['text'])
                if v.get('of') != d.digest: self.stale.append(i)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e: self.errs.append(f'{self.sumfile}: 요약을 읽지 못함 — {type(e).__name__} {e}'); return
        if self.stale: self.notes.append(f'요약을 쓴 뒤 원문이 바뀐 문서 {len(self.stale)}개: {", ".join(self.stale[:8])} — 요약이 아직 맞는지 보고 고친 뒤 `pk_web.py summaries --ok ID`')

    # ---- 주소 ----
    def index(self):
        self.catid, seen = {}, {}
        for c in self.cats:
            s = re.sub(r'-+', '-', rc.slugify(c)).strip('-') or 'c'
            if s in seen: self.errs.append(f'분류 "{seen[s]}" 와 "{c}" 의 주소가 같다. 이름을 다르게 한다')
            seen[s] = c; self.catid[c] = s
        for d in self.docs:
            d.cats = list(dict.fromkeys(nfc(c) for c in d.cats if c))
            for c in d.cats:
                if c not in self.cats: self.errs.append(f'{d.src}: 분류 "{c}" 가 분류표에 없다 — {self.catfile} 에 행을 더하거나 이름을 고친다')
            d.cats = [c for c in d.cats if c in self.cats]
            up = {a for c in d.cats for a in pw.ancestors(self.cats, c)}
            for c in [c for c in d.cats if c in up]: self.errs.append(f'{d.src}: 분류 "{c}" 는 함께 적은 하위 분류에 이미 들어 있다. 상위는 뺀다')
        self.kids = {c: [k for k, (ps, _) in self.cats.items() if c in ps] for c in self.cats}
        self.under = {}
        for c in self.cats: self.under[c] = {c} | {k for k in self.cats if c in pw.ancestors(self.cats, k)}
        self.published = {d.src for d in self.docs} | {d.base for d in self.docs if not d.anchor and d.base.endswith('.md')}
        self.private = [p for p in self.md if p not in self.published]
        self.ptitle = {}
        for p in self.private:
            try: self.ptitle[p] = pw.title_of(pw.front(read(p))[1], {})
            except OSError: pass
        same = {}
        for d in self.docs: same.setdefault(d.title, []).append(d)
        for t, ds in same.items():
            if len(ds) > 1: self.notes.append(f'제목이 같은 문서 {len(ds)}개 "{t}" — 목록에서 가려지지 않는다: {", ".join(d.id for d in ds[:5])}')

    def doc_url(self, d): return d.url or f'{self.prefix}{d.id}/'
    def cat_url(self, c): return f'{self.prefix}category/{self.catid[c]}/'
    def file_id(self, p): return re.sub(r'[^0-9A-Za-z가-힣._-]+', '-', p[len(self.fdir) + 1:])
    def file_url(self, p): return f'{self.prefix}file/{self.file_id(p)}/'
    def raw_url(self, p): return self.furl + p[len(self.fdir) + 1:]

    def rel(self, here, to):
        """페이지 here 에서 to 로 가는 상대 주소. 하위 경로와 루트 직결, 미리보기에서 모두 통한다"""
        to, _, frag = to.partition('#')
        path = os.path.relpath(to.strip('/') or '.', here.strip('/') or '.').replace(os.sep, '/')
        folder = to.endswith('/')
        path = quote(path, safe='/._-~') + ('/' if folder else '')
        if folder and self.preview: path += 'index.html'
        return esc(path + ('#' + quote(frag) if frag else ''))

    def find(self, base, url):
        """문서 안의 링크 → ('doc', 문서, 앵커) | ('file', 경로) | ('private', 경로) | None(바깥 주소)"""
        if url.startswith('wiki:'):
            d = self.by_id.get(nfc(url[5:].partition('#')[0]))
            return ('doc', d, url.partition('#')[2]) if d else ('missing', url)
        t = pw.rel_target(base, url)
        if t is None: return None
        p, a = t
        if p == base and base not in self.by_path and a is None: return ('missing', url)
        for d in self.docs:
            if d.anchor and d.base == p and a and (a == d.anchor or a in self.anchors(d)): return ('doc', d, '' if a == d.anchor else a)
        if p in self.by_path: return ('doc', self.by_path[p], a or '')
        s = '/' + p if url.startswith('/') else None
        if s:
            if s.startswith(self.prefix):
                d = self.by_id.get(s[len(self.prefix):].strip('/'))
                if d: return ('doc', d, '')
            for d in self.docs:
                if d.url and d.url.strip('/') == s.strip('/'): return ('doc', d, '')
            if self.fdir and s.startswith(self.furl): p = self.fdir + '/' + s[len(self.furl):]
        if self.fdir and p.startswith(self.fdir + '/') and os.path.isfile(os.path.join(ROOT, p)): return ('file', p)
        return ('private', p) if os.path.exists(os.path.join(ROOT, p)) else ('missing', p)

    def anchors(self, d):
        if not hasattr(d, '_a'): d._a = set(rc.sections(d.text))
        return d._a

    # ---- 본문 ----
    def render(self):
        names = {d.mention: 'wiki:' + d.id for d in self.docs if d.mention}
        pat = re.compile(r'(?<![\w-])(?:' + '|'.join(map(re.escape, sorted(names, key=len, reverse=True))) + r')(?![\w-])') if names else None
        for d in self.docs:
            if d.url: d.text_plain = self.hide(d.body_text); continue
            here = self.doc_url(d)
            def link(url, raw, shown, d=d, here=here):
                t = self.find(d.base, url)
                if t is None:
                    if not re.match(r'(https?:|mailto:|tel:)', url, re.I): return shown
                    return f'<a class="ext" href="{esc(url)}" rel="noopener noreferrer">{shown}</a>'
                if t[0] == 'doc':
                    if t[1] is not d: d.links.append(t[1].id)
                    return f'<a href="{self.rel(here, self.doc_url(t[1]))}{"#" + quote(t[2]) if t[2] else ""}">{shown}</a>'
                if t[0] == 'file': self.use(d, t[1]); return f'<a href="{self.rel(here, self.file_url(t[1]))}">{shown}</a>'
                if t[0] == 'missing': self.errs.append(f'{d.src}: 링크 대상이 없다 — {url}')
                self.masked += 1
                return HIDDEN if self.names_private(raw, t[1]) else shown
            def image(url, alt, d=d, here=here):
                t = self.find(d.base, url)
                if t is None: self.errs.append(f'{d.src}: 바깥 그림은 쓰지 않는다. 파일로 받아 둔다 — {url[:60]}'); return esc(alt)
                if t[0] != 'file': self.errs.append(f'{d.src}: 그림이 공개 파일 폴더({self.fdir or "web.files 미설정"})에 없다 — {url}'); return esc(alt)
                self.use(d, t[1])
                cap = f'<figcaption>{esc(alt)}</figcaption>' if alt else ''
                return f'<figure><a href="{self.rel(here, self.file_url(t[1]))}"><img src="{self.rel(here, self.raw_url(t[1]))}" alt="{esc(alt)}" loading="lazy"></a>{cap}</figure>'
            def code(s, d=d):
                if self.names_private(s, None): self.masked += 1; return HIDDEN
                return f'<code>{esc(self.hide(s))}</code>'
            md = Markdown(link, image, code, (pat, {k: u for k, u in names.items() if k != d.mention}) if pat else None, self.hide)
            d.html = re.sub(r'<p>(<figure>.*?</figure>)</p>', r'\1', md.convert(d.text), flags=re.S)
            d.toc = md.toc
            d.title, d.summary = self.hide(d.title), self.hide(str(d.summary))
            d.facts = [(k, ', '.join(map(str, v)) if isinstance(v, list) else v) for k, v in d.facts]
            d.facts = [(k, md.inline(str(v))) for k, v in d.facts]
            d.text_plain = ' '.join([plain(d.html), *(f'{k} {plain(v)}' for k, v in d.facts)])
            for x in d.attach:
                p = nfc(x['path'] if isinstance(x, dict) else str(x))
                p = p if os.path.isfile(os.path.join(ROOT, p)) else self.fdir + '/' + p
                if self.fdir and p.startswith(self.fdir + '/') and os.path.isfile(os.path.join(ROOT, p)): self.use(d, p)
                else: self.notes.append(f'{d.src}: 공개 파일 폴더 밖이라 싣지 않은 첨부 — {x}')
            for x in d.related:
                if str(x) in self.by_id: d.links.append(str(x))
                else: self.errs.append(f'{d.src}: 관련 문서 "{x}" 가 웹 위키에 없다')
        seen = {}
        for p in self.files:
            i = self.file_id(p)
            if i in seen: self.errs.append(f'파일 주소가 겹친다 — {seen[i]}, {p}')
            seen[i] = p
        for d in self.docs:
            d.links = list(dict.fromkeys(d.links))
            for x in d.links: self.by_id[x].back.append(d)

    def hide(self, s):
        """문장이나 명령에 섞인 비공개 문서 경로를 가린다. 줄 번호도 함께 뺀다"""
        if '.md' not in s.lower(): return s
        if not hasattr(self, '_hide'):
            names = {p for p in self.private} | {p.rsplit('/', 1)[-1] for p in self.private}
            self._hide = re.compile(r'(?<![\w./-])(?:\./)?(?:' + '|'.join(map(re.escape, sorted(names, key=len, reverse=True))) + r')(?::\d+(?:-\d+)?)?(?![\w])') if names else None
        if not self._hide: return s
        s, n = self._hide.subn(HIDDEN, s); self.masked += n
        return s

    def names_private(self, s, path):
        s = nfc(s.strip().strip('`'))
        q = s.partition('#')[0]
        if q in self.md and q not in self.by_path: return True
        if '/' not in q and q.lower().endswith('.md') and any(p.rsplit('/', 1)[-1] == q for p in self.private): return True
        return bool(path) and (s in (path, path.rsplit('/', 1)[-1]) or s == self.ptitle.get(path.partition('#')[0]))

    def use(self, d, p):
        if p not in d.files: d.files.append(p)
        u = self.files.setdefault(p, [])
        if d not in u: u.append(d)

    # ---- 화면 ----
    def trail(self, here, c):
        """분류까지의 길: 상위 › 상위 › 분류 (상위가 여럿이면 첫 번째)"""
        path, seen = [c], {c}
        while self.cats[path[0]][0] and self.cats[path[0]][0][0] in self.cats and self.cats[path[0]][0][0] not in seen:
            path.insert(0, self.cats[path[0]][0][0]); seen.add(path[0])
        return ' <span class="sep" aria-hidden="true">›</span> '.join(f'<a href="{self.rel(here, self.cat_url(x))}">{esc(x)}</a>' for x in path)

    def catbox(self, here, cats):
        if not cats: return ''
        return '<nav class="catbox" aria-label="분류"><span class="lbl hint">분류</span><ul>' + ''.join(f'<li>{self.trail(here, c)}</li>' for c in cats) + '</ul></nav>'

    def rows(self, here, docs, cats=False):
        h = []
        for d in docs:
            meta = [f'<time class="date">{esc(d.date)}</time>'] if d.date else []
            if d.status: meta.append(f'<span class="badge">{esc(d.status)}</span>')
            if cats and d.cats: meta.append(f'<span class="meta">{esc(", ".join(d.cats))}</span>')
            if d.url: meta.append('<span class="meta">기존 기록 페이지</span>')
            s = f'<p class="hint">{esc(first(d.summary))}</p>' if d.summary else ''
            h.append(f'<li><a class="t" href="{self.rel(here, self.doc_url(d))}">{esc(d.title)}</a>{s}{"<p class=m>" + "".join(meta) + "</p>" if meta else ""}</li>')
        return f'<ul class="rows">{"".join(h)}</ul>'

    def newest(self, docs): return sorted(sorted(docs, key=lambda d: d.title), key=lambda d: d.date or '', reverse=True)
    def members(self, c): return self.newest([d for d in self.docs if c in d.cats])
    def count(self, c): return sum(1 for d in self.docs if self.under[c] & set(d.cats))

    def filelist(self, here, ps):
        return '<ul class="files">' + ''.join(f'<li><a href="{self.rel(here, self.file_url(p))}">{esc(self.fname(p))}</a> <span class="meta">{esc(os.path.splitext(p)[1].lstrip(".").upper())}</span></li>' for p in ps) + '</ul>'

    def fname(self, p): return self.fnames.get(p) or self.fnames.get(p[len(self.fdir) + 1:]) or p.rsplit('/', 1)[-1]

    def cards(self, here, cs):
        h = []
        for c in cs:
            n, ks = self.count(c), self.kids[c]
            sub = '<p class="sub">' + ''.join(f'<a href="{self.rel(here, self.cat_url(k))}">{esc(k)}</a>' for k in ks) + '</p>' if ks else ''
            h.append(f'<section class="card"><h3><a href="{self.rel(here, self.cat_url(c))}">{esc(c)}</a> <span class="meta">{n if n else "아직 없음"}</span></h3>'
                     + (f'<p class="hint">{esc(self.cats[c][1])}</p>' if self.cats[c][1] else '') + sub + '</section>')
        return f'<div class="cards">{"".join(h)}</div>'

    def side(self, here, on=()):
        """왼쪽 분류 나무. 지금 보는 가지만 펼친다"""
        opened = {a for c in on for a in pw.ancestors(self.cats, c)} | set(on)
        def tree(cs, seen):
            return '<ul>' + ''.join(f'<li><a href="{self.rel(here, self.cat_url(c))}"{" aria-current=true" if c in on else ""}>{esc(c)}</a>'
                                    + (tree(self.kids[c], seen | {c}) if c in opened and self.kids[c] and c not in seen else '') + '</li>' for c in cs) + '</ul>'
        tops = [c for c, (ps, _) in self.cats.items() if not ps]
        return f'<aside class="side"><nav aria-label="분류 나무"><p class="lbl hint">분류</p>{tree(tops, set())}</nav></aside>' if tops else ''

    def page(self, here, kind, title, body, on=(), desc=''):
        u = lambda s: self.rel(here, self.prefix + s)
        css = ''.join(f'<link rel="stylesheet" href="{esc(c)}">' for c in many(self.cfg.get('css')))
        menu = ''.join(f'<a href="{u(s)}">{t}</a>' for s, t in ([('category/', '분류')] if self.cats else []) + [('all/', '모든 문서'), ('special/', '모아 보기')])
        home = here == self.prefix
        t = esc(self.title) if home else f'{esc(title)} · {esc(self.title)}'
        badge = f'<p class="kind meta">{kind}</p>' if kind else ''
        side = '' if home else self.side(here, on)
        return f'''<!DOCTYPE html>
<html lang="{esc(self.cfg.get('lang') or 'ko')}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
{'' if self.cfg.get('public') else '<meta name="robots" content="noindex, nofollow">' + chr(10)}{f'<meta name="description" content="{esc(desc)}">' + chr(10) if desc else ''}<link rel="stylesheet" href="{u('wiki.css')}">{css}
<script>try{{const t=localStorage.getItem('wiki-theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
</head>
<body>
<a class="skip" href="#main">본문으로</a>
<header class="top"><div class="in">
<a class="home" href="{u('')}">{esc(self.title)}</a>
<form role="search" action="{u('all/')}"><input id="q" type="search" placeholder="제목·내용 찾기" aria-label="위키에서 찾기" autocomplete="off"></form>
<nav aria-label="메뉴">{menu}<button id="theme" type="button" aria-label="밝기 바꾸기">밝기</button></nav>
</div></header>
<div id="results" class="results" hidden aria-live="polite"></div>
<div class="layout{'' if side else ' one'}">{side}
<main id="main">{badge}<h1>{esc(title)}</h1>
{body}
</main></div>
<script src="{u('search.js')}" defer></script>
<script src="{u('wiki.js')}" data-root="{'' if home else u('').replace('index.html', '')}"{' data-index' if self.preview else ''} defer></script>
</body>
</html>
'''

    def doc_page(self, d):
        here = self.doc_url(d)
        b = [self.catbox(here, d.cats)]
        m = [f'<span class="meta">{esc(d.date_label)} <time class="date">{esc(d.date)}</time></span>'] if d.date else []
        if d.status: m.append(f'<span class="badge">{esc(d.status)}</span>')
        if d.milestone: m.append(f'<span class="meta">일정 {esc(d.milestone)}</span>')
        if m: b.append('<p class="m">' + ''.join(m) + '</p>')
        if d.summary: b.append(f'<p class="lead">{esc(d.summary)}</p>')
        if d.facts: b.append('<dl class="facts">' + ''.join(f'<div><dt class="meta">{esc(k)}</dt><dd>{v}</dd></div>' for k, v in d.facts) + '</dl>')
        k, h2 = len(b), [(a, t) for n, a, t in d.toc if n == 2]
        if len(h2) >= 3: b.append('<nav class="toc" aria-label="목차"><p class="lbl hint">목차</p><ol>' + ''.join(f'<li><a href="#{esc(quote(a))}">{esc(html.unescape(t))}</a></li>' for a, t in h2) + '</ol></nav>')
        b.append(f'<div class="body">{d.html}</div>')
        if d.fold and d.summary and d.html: b[k:] = ['<details class="src"><summary>원래 기록 보기</summary>' + ''.join(b[k:]) + '</details>']
        if d.files: b.append('<section class="tail"><h2>파일</h2>' + self.filelist(here, d.files) + '</section>')
        rel = [self.by_id[x] for x in d.links if x in map(str, d.related)]
        if rel: b.append('<section class="tail"><h2>관련 문서</h2>' + self.rows(here, rel) + '</section>')
        if d.back: b.append('<section class="tail"><h2>여기를 가리키는 문서</h2>' + self.rows(here, self.newest(d.back)) + '</section>')
        return self.page(here, '', d.title, '\n'.join(x for x in b if x), d.cats, first(d.summary))

    def cat_page(self, c):
        here = self.cat_url(c)
        ps, scope = self.cats[c]
        b = [self.catbox(here, [p for p in ps if p in self.cats])]
        if scope: b.append(f'<p class="lead">{esc(scope)}</p>')
        rep = self.by_path.get(self.catrep.get(c))
        if rep: b.append(f'<p>먼저 볼 문서: <a href="{self.rel(here, self.doc_url(rep))}">{esc(rep.title)}</a></p>')
        mem = self.members(c)
        if self.kids[c]: b.append('<section><h2>하위 분류</h2>' + self.cards(here, self.kids[c]) + '</section>')
        if mem: b.append(f'<section><h2>문서 <span class="meta">{len(mem)}</span></h2>' + self.rows(here, mem) + '</section>')
        elif self.kids[c]:
            r = self.newest([d for d in self.docs if self.under[c] & set(d.cats)])[:10]
            if r: b.append('<section><h2>최근 문서</h2>' + self.rows(here, r, True) + '</section>')
        else: b.append('<p class="note">아직 이 분류에 문서가 없다.</p>')
        fs = sorted({p for d in mem for p in d.files})
        if fs: b.append('<section><h2>파일</h2>' + self.filelist(here, fs) + '</section>')
        return self.page(here, '분류', c, '\n'.join(x for x in b if x), [c], scope)

    def file_page(self, p):
        here, raw = self.file_url(p), self.rel(self.file_url(p), self.raw_url(p))
        b = [f'<figure><a href="{raw}"><img src="{raw}" alt="{esc(self.fname(p))}"></a></figure>'] if p.lower().endswith(IMAGES) else []
        b.append(f'<p><a class="btn" href="{raw}">파일 열기</a></p><section><h2>이 파일을 쓰는 문서</h2>{self.rows(here, self.newest(self.files[p]), True)}</section>')
        return self.page(here, '파일', self.fname(p), '\n'.join(b), sorted({c for d in self.files[p] for c in d.cats}))

    def specials(self):
        """모아 보기: (주소, 제목, 설명, 본문)"""
        P, out = self.prefix + 'special/', []
        st = {}
        for d in self.newest([d for d in self.docs if d.status]): st.setdefault(d.status, []).append(d)
        if st:
            h = P + 'status/'
            out.append((h, '상태별 문서', '진행 중인 일과 끝난 일', ''.join(f'<section><h2>{esc(s)} <span class="meta">{len(ds)}</span></h2>{self.rows(h, ds, True)}</section>' for s, ds in st.items())))
        ms = sorted((d for d in self.docs if d.milestone), key=lambda d: (d.milestone, d.title))
        if ms:
            h = P + 'milestones/'
            out.append((h, '일정', '문서에 적힌 날짜를 이른 순서로', '<ol class="when">' + ''.join(f'<li data-day="{esc(d.milestone[:10])}"><span class="date">{esc(d.milestone)}</span> <a href="{self.rel(h, self.doc_url(d))}">{esc(d.title)}</a></li>' for d in ms) + '</ol>'))
        if self.files:
            h = P + 'files/'
            out.append((h, '모든 파일', '문서에서 쓰는 파일과 쓰는 곳', self.filelist(h, sorted(self.files, key=self.fname))))
        no = self.newest([d for d in self.docs if not d.cats]) if self.cats else []
        if no:
            h = P + 'uncategorized/'
            out.append((h, '분류 없는 문서', '아직 분류를 정하지 않은 문서', self.rows(h, no)))
        rows = tuple(nfc(s.get('file') or '') + '#' for s in self.cfg.get('data') or [])
        lone = self.newest([d for d in self.docs if not d.back and not d.links and not d.url and not (rows and d.src.startswith(rows))])   # 데이터의 행은 서로 안 가리켜도 된다
        if lone:
            h = P + 'unlinked/'
            out.append((h, '연결 없는 문서', '다른 문서와 서로 가리키지 않는 문서', self.rows(h, lone, True)))
        return out

    def home(self):
        here, b = self.prefix, []
        if self.cfg.get('intro'): b.append(f'<p class="lead">{esc(self.cfg["intro"])}</p>')
        tops = [c for c, (ps, _) in self.cats.items() if not ps]
        if tops: b.append('<section><h2>분류</h2>' + self.cards(here, tops) + '</section>')
        b.append('<section><h2>최근 문서</h2>' + self.rows(here, self.newest(self.docs)[:10], True)
                 + f'<p><a href="{self.rel(here, self.prefix + "all/")}">모든 문서 {len(self.docs)}개 보기</a></p></section>')
        return self.page(here, '', self.title, '\n'.join(b), desc=self.cfg.get('intro') or '')

    def outputs(self):
        """{결과 폴더 안 경로: 글}"""
        o, P = {}, self.prefix
        def put(url, text): o[url[len(P):] + 'index.html'] = text
        put(P, self.home())
        for d in self.docs:
            if not d.url: put(self.doc_url(d), self.doc_page(d))
        for c in self.cats: put(self.cat_url(c), self.cat_page(c))
        if self.cats:
            tops = [c for c, (ps, _) in self.cats.items() if not ps]
            h = P + 'category/'
            put(h, self.page(h, '', '모든 분류', self.cards(h, tops)))
        for p in self.files: put(self.file_url(p), self.file_page(p))
        h, years = P + 'all/', {}
        for d in self.newest(self.docs): years.setdefault(d.date[:4] + '년' if re.match(r'\d{4}', d.date) else '날짜 없음', []).append(d)
        put(h, self.page(h, '', '모든 문서', ''.join(f'<section><h2>{esc(y)} <span class="meta">{len(ds)}</span></h2>{self.rows(h, ds, True)}</section>' for y, ds in years.items())))
        sp, h = self.specials(), P + 'special/'
        for u, t, desc, b in sp: put(u, self.page(u, '모아 보기', t, f'<p class="lead">{esc(desc)}</p>{b}'))
        put(h, self.page(h, '', '모아 보기', '<ul class="rows">' + ''.join(f'<li><a class="t" href="{self.rel(h, u)}">{esc(t)}</a><p class="hint">{esc(x)}</p></li>' for u, t, x, _ in sp) + '</ul>'))
        self.moved = []
        for d in self.docs:
            for a in d.aliases:
                a = str(a)
                src = a if a.startswith('/') else P + a.strip('/') + '/'
                self.moved.append((src, self.doc_url(d)))
                f = src[len(P):].strip('/') if src.startswith(P) else ''
                if f and ID.fullmatch(f) and f not in RESERVED and f not in self.by_id:
                    to = self.rel(src, self.doc_url(d))
                    o[f + '/index.html'] = f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={to}"><title>옮긴 문서</title></head><body><p>주소가 바뀌었다: <a href="{to}">{esc(d.title)}</a></p></body></html>\n'
                elif f in self.by_id: self.errs.append(f'{d.src}: 옛 주소 "{a}" 를 다른 문서가 쓰고 있다')
        R = lambda u: re.sub('^' + re.escape(P), '', u) if u.startswith(P) else None
        def item(k, t, u, s='', x='', g=''): return {'k': k, 't': t, 'u': R(u) if R(u) is not None else self.raw_rel(u), 's': s, 'x': x, 'g': g}
        idx = [item('분류', c, self.cat_url(c), self.cats[c][1], '', '') for c in self.cats]
        idx += [item('문서', d.title, self.doc_url(d), first(d.summary), ' '.join([d.summary, d.text_plain, d.keywords, *map(str, d.aliases)]), ', '.join(d.cats)) for d in self.newest(self.docs)]
        idx += [item('파일', self.fname(p), self.file_url(p), '', p.rsplit('/', 1)[-1], '') for p in sorted(self.files)]
        idx += [item('모아 보기', t, u, x) for u, t, x, _ in sp]
        o['search.js'] = 'window.WIKI_INDEX=[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', ' ').replace('\u2029', ' ') for x in idx) + '\n];\n'
        o['wiki.css'], o['wiki.js'] = CSS, JS
        o['manifest.json'] = json.dumps({'tool': 'docs-as-wiki web wiki', 'title': self.title, 'url_prefix': P,
            'docs': [{'id': d.id, 'url': self.doc_url(d), 'title': d.title, 'date': d.date, 'categories': d.cats, 'links': d.links, 'files': [self.raw_url(p) for p in d.files]} for d in sorted(self.docs, key=lambda d: d.id)],
            'categories': [{'name': c, 'url': self.cat_url(c), 'parents': self.cats[c][0]} for c in self.cats],
            'files': sorted([*o, 'manifest.json'])}, ensure_ascii=False, indent=1) + '\n'
        o = {nfc(k): v for k, v in o.items()}
        self.guard(o)
        return o

    def raw_rel(self, u): return os.path.relpath(u.strip('/'), self.prefix.strip('/') or '.').replace(os.sep, '/') + '/'

    def guard(self, o):
        """나가면 안 되는 것이 결과물에 있는지 본다. 하나라도 있으면 만들지 않는다"""
        own = {'wiki.css', 'wiki.js'}
        text = {k: html.unescape(v) for k, v in o.items() if k not in own}
        srcs = [nfc(s.get('file') or '') for s in self.cfg.get('data') or []]
        for p in self.private + srcs:
            if '/' not in p and p in ('README.md',): continue
            k = next((k for k, v in text.items() if p and re.search(r'(?<![\w가-힣./-])' + re.escape(p) + r'(?![\w가-힣])', v)), None)
            if k: self.errs.append(f'비공개 파일 경로가 결과물에 있다 — {p} ({k}). 코드 블록이나 문장에서 경로를 뺀다')
        known = {d.title for d in self.docs} | set(self.cats)
        for p, t in self.ptitle.items():
            if len(t) < 6 or t in known: continue
            k = next((k for k, v in text.items() if t in v), None)
            if k: self.notes.append(f'비공개 문서의 제목과 같은 글이 결과물에 있다 — "{t}" ({k}). 내보내도 되는 말인지 본다')
        ok = set(map(str, self.cfg.get('allow') or []))
        for k, v in text.items():
            if k == 'search.js' or k == 'manifest.json': continue   # 본문과 같은 글이라 한 번만 알린다
            for pat, name in SECRETS:
                for m in re.finditer(pat, v):
                    if m.group(0) not in ok: self.errs.append(f'{name}로 보이는 값이 있다 — {k} ({m.group(0)[:4]}…). 정본에서 빼거나, 내보내도 되는 값이면 web.allow 에 적는다')


CSS = '''/* 웹 위키 공용 모양 — pk_web.py 가 만든다. 바꿀 것은 설정 web.css 로 따로 붙인다 */
:root{color-scheme:light dark;
--bg:light-dark(#ffffff,#14171a);--ink:light-dark(#1a1d21,#e8eaec);--soft:light-dark(#555d66,#a9b1b9);
--line:light-dark(#dde1e5,#333a41);--fill:light-dark(#f4f6f7,#1d2226);--link:light-dark(#0a5c8f,#85c5ee);
--head:light-dark(#173f4f,#0d2731);--on:#ffffff;--mark:light-dark(#fff0b8,#57470f)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:1rem;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:1.125rem/1.7 "Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",sans-serif;word-break:keep-all;overflow-wrap:anywhere}
a{color:var(--link);text-underline-offset:.2em;text-decoration-thickness:1px}a:hover{text-decoration-thickness:2px}
:focus-visible{outline:3px solid var(--link);outline-offset:2px;border-radius:2px}
.skip{position:absolute;left:-99rem}.skip:focus{left:1rem;top:1rem;background:var(--bg);padding:.5rem 1rem;z-index:9}
.top{background:var(--head);color:var(--on)}
.top .in{max-width:76rem;margin:auto;padding:.75rem 1rem;display:grid;gap:.5rem 1.25rem;grid-template-columns:1fr auto;align-items:center}
.top a{color:var(--on);text-decoration:none}.top a:hover{text-decoration:underline}
.top .home{font-weight:700;font-size:1.25rem;padding:.25rem 0}
.top form{grid-column:1/-1;margin:0}
.top input{width:100%;min-height:2.75rem;padding:.4rem .9rem;font:inherit;border:0;border-radius:.4rem;background:var(--bg);color:var(--ink)}
.top input::placeholder{color:var(--soft)}
.top :focus-visible{outline-color:var(--on)}
.top nav{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:0 1.25rem;align-items:center}
.top nav a,.top button{min-height:2.75rem;display:inline-flex;align-items:center}
.top button{font:inherit;color:var(--on);background:none;border:0;padding:0;cursor:pointer;margin-left:auto}
.layout{max-width:76rem;margin:auto;padding:1.25rem 1rem 5rem}
.side{display:none}
main{max-width:50rem}.one main{max-width:none}
h1{font-size:1.75rem;line-height:1.3;margin:.25rem 0 1rem;letter-spacing:-.01em;text-wrap:balance}
h2{font-size:1.375rem;line-height:1.4;margin:2.5rem 0 .75rem;padding-bottom:.3rem;border-bottom:1px solid var(--line)}
h3{font-size:1.1875rem;line-height:1.45;margin:1.75rem 0 .5rem}h4,h5,h6{font-size:1.125rem;margin:1.5rem 0 .5rem}
p,ul,ol,dl,figure,blockquote,pre,.table-wrap{margin:0 0 1.1rem}
ul,ol{padding-left:1.4rem}li{margin:.2rem 0}li>ul,li>ol{margin:.2rem 0}
.meta,.date,.badge{font-size:.875rem;color:var(--soft);font-weight:400}
.hint,.note,.lbl,figcaption{font-size:1rem;color:var(--soft)}
.lbl{margin:0;font-weight:600}
.kind{margin:0}.lead{font-size:1.1875rem}
.m{display:flex;flex-wrap:wrap;gap:.2rem .9rem;align-items:center;margin:.2rem 0 1rem}
.badge{border:1px solid var(--line);border-radius:1rem;padding:0 .6rem;color:var(--ink)}
.catbox{background:var(--fill);padding:.6rem .9rem;border-radius:.4rem;display:flex;gap:.25rem .9rem;margin:0 0 1rem;align-items:baseline}
.catbox ul{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:0 1.5rem}.catbox li{margin:0}.catbox .lbl{flex:none}.sep{color:var(--soft)}
.src{border-top:1px solid var(--line);padding-top:.75rem}.src>summary{cursor:pointer;padding:.5rem 0;font-weight:600}
.toc{border:1px solid var(--line);border-radius:.4rem;padding:.75rem 1rem;margin:0 0 1.5rem;width:fit-content;max-width:100%}.toc ol{margin:.25rem 0 0}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,11rem),1fr));gap:.9rem 1.5rem;border-block:1px solid var(--line);padding:1rem 0}
.facts dd{margin:0;font-weight:600}.facts dt{line-height:1.5}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,17rem),1fr));gap:1rem;margin:0 0 1.5rem}
.card{border:1px solid var(--line);border-radius:.5rem;padding:1rem 1.1rem}.card h3{margin:0 0 .25rem}.card .hint{margin:0 0 .5rem;line-height:1.55}
.card .sub{margin:0;display:flex;flex-wrap:wrap;gap:0 1rem}
.card .sub a{padding:.25rem 0}
.rows{list-style:none;padding:0}.rows li{margin:0;padding:.8rem 0;border-bottom:1px solid var(--line)}
.rows .t{font-weight:600}.rows p{margin:.1rem 0 0}.rows .m{gap:.1rem .9rem}
.files{list-style:none;padding:0}.files li{padding:.35rem 0}
.when{list-style:none;padding:0}.when li{display:grid;gap:0 1rem;padding:.7rem 0;border-bottom:1px solid var(--line);margin:0}
.btn{display:inline-flex;align-items:center;min-height:2.75rem;padding:0 1.1rem;border-radius:.4rem;background:var(--head);color:var(--on);text-decoration:none}
.tail h2{font-size:1.1875rem}
.table-wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;line-height:1.5}
th,td{border-bottom:1px solid var(--line);padding:.55rem .75rem .55rem 0;text-align:left;vertical-align:top;min-width:5.5rem}th{font-weight:600;background:none}
.r{text-align:right;font-variant-numeric:tabular-nums}.c{text-align:center}
blockquote{border-left:3px solid var(--line);padding-left:1rem;color:var(--soft)}blockquote>:last-child{margin-bottom:0}
code,pre{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"D2Coding",monospace;font-size:1rem}
code{background:var(--fill);padding:.1em .3em;border-radius:.2rem}pre{background:var(--fill);padding:1rem;border-radius:.4rem;overflow-x:auto;word-break:normal;overflow-wrap:normal}pre code{padding:0;background:none}
img{max-width:100%;height:auto;border-radius:.3rem;display:block}hr{border:0;border-top:1px solid var(--line);margin:2rem 0}
.task{list-style:none;margin-left:-1.4rem;padding-left:1.7rem;position:relative}.check{position:absolute;left:0;top:.45em;width:1em;height:1em;border:2px solid var(--soft);border-radius:.2rem}[data-done]>.check{background:var(--link);border-color:var(--link)}
.results{max-width:76rem;margin:auto;padding:1rem}.results h2{margin:1rem 0 0;font-size:1.1875rem}mark{background:var(--mark);color:inherit}
.results:not([hidden])~.layout{display:none}
@media(min-width:60rem){
.top .in{grid-template-columns:auto minmax(12rem,30rem) 1fr}.top form,.top nav{grid-column:auto}.top nav{justify-content:flex-end}.top button{margin-left:0}
.layout{display:grid;grid-template-columns:14rem minmax(0,1fr);gap:3rem;padding-top:2rem}.layout.one{display:block}
.side{display:block;font-size:1.125rem}.side nav{position:sticky;top:1rem}.side ul{list-style:none;padding:0;margin:.3rem 0}.side ul ul{padding-left:1rem;border-left:1px solid var(--line);margin-left:.2rem}
.side a{text-decoration:none;color:var(--ink);display:block;padding:.15rem 0}.side a:hover{text-decoration:underline}.side [aria-current]{font-weight:700;color:var(--link)}
.when li{grid-template-columns:12rem 1fr}h1{font-size:2.125rem}}
@media print{.top,.side,.results,.skip{display:none}.layout{display:block}}
'''

JS = '''// 웹 위키 찾기와 밝기 바꾸기 — pk_web.py 가 만든다
{
const me = document.currentScript, root = me.dataset.root || '', index = 'index' in me.dataset;
const q = document.getElementById('q'), box = document.getElementById('results'), html = document.documentElement;
const low = s => s.normalize('NFC').toLowerCase();
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; };
function marked(e, text, words) {           // 찾은 말을 표시한다. 글자로만 넣는다
  const t = low(text); let i = 0;
  while (i < text.length) {
    let at = -1, n = 0;
    for (const w of words) { const k = t.indexOf(w, i); if (k >= 0 && (at < 0 || k < at)) { at = k; n = w.length; } }
    if (at < 0) break;
    e.append(text.slice(i, at)); e.append(el('mark', text.slice(at, at + n))); i = at + n;
  }
  e.append(text.slice(i)); return e;
}
function search() {
  const words = low(q.value).split(/\\s+/).filter(Boolean);
  box.hidden = !words.length; box.replaceChildren();
  if (!words.length) return;
  const whole = words.join(' '), hits = [];
  for (const x of window.WIKI_INDEX || []) {
    x.l ||= [low(x.t), low(x.s + ' ' + x.g), low(x.x)];
    const [t, s, b] = x.l;
    if (!words.every(w => t.includes(w) || s.includes(w) || b.includes(w))) continue;
    hits.push([t === whole ? 0 : t.startsWith(whole) ? 1 : words.every(w => t.includes(w)) ? 2 : words.every(w => t.includes(w) || s.includes(w)) ? 3 : 4, x]);
  }
  hits.sort((a, b) => a[0] - b[0]);
  const say = el('p', hits.length ? `“${q.value.trim()}” 찾은 것 ${hits.length}개` : `“${q.value.trim()}”에 맞는 것이 없다. 낱말을 줄여 본다.`, 'note');
  box.append(say);
  for (const kind of ['분류', '문서', '파일', '모아 보기']) {
    const hs = hits.filter(h => h[1].k === kind); if (!hs.length) continue;
    const ul = el('ul', '', 'rows');
    const more = from => { for (const [, x] of hs.slice(from, from + 50)) {
      const li = el('li'), a = marked(el('a', '', 't'), x.t, words); a.href = root + encodeURI(x.u) + (index && (!x.u || x.u.endsWith('/')) ? 'index.html' : ''); li.append(a);
      let s = x.s; const at = Math.min(...words.map(w => x.l[2].indexOf(w)).filter(k => k >= 0));
      if (!words.every(w => x.l[0].includes(w) || x.l[1].includes(w)) && at < 1e9) s = (at > 30 ? '…' : '') + x.x.slice(Math.max(0, at - 30), at + 90) + '…';
      if (s) li.append(marked(el('p', '', 'hint'), s, words));
      if (x.g) li.append(el('p', x.g, 'meta'));
      ul.append(li); }
      if (hs.length > from + 50) { const b = el('button', '더 보기', 'btn'); b.type = 'button'; b.onclick = () => { b.remove(); more(from + 50); }; ul.after(b); } };
    box.append(el('h2', `${kind} ${hs.length}`), ul); more(0);
  }
}
q.addEventListener('input', search);
q.form.addEventListener('submit', e => { e.preventDefault(); search(); box.querySelector('a')?.focus(); });
addEventListener('keydown', e => {
  if (e.key === 'Escape' && q.value) { q.value = ''; search(); q.focus(); }
  if (e.key === '/' && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); q.focus(); }
});
document.getElementById('theme').addEventListener('click', () => {
  const dark = html.dataset.theme ? html.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  html.dataset.theme = dark ? 'light' : 'dark';
  try { localStorage.setItem('wiki-theme', html.dataset.theme); } catch (e) {}
});
if (q.value) search();
}
'''


# ---- 명령 ------------------------------------------------------------------

def report(site):
    for n in site.notes: print('△', n)
    if site.masked: print(f'○ 비공개 문서로 가는 링크·경로 {site.masked}곳은 링크 없이 내보낸다')
    for e in dict.fromkeys(site.errs): print('✗', e)
    return bool(site.errs)


def same(path, text):
    try:
        with open(path, encoding='utf-8', newline='') as f: return f.read() == text
    except (OSError, UnicodeDecodeError): return False


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f: f.write(text)


def redirects(site):
    """_redirects 안의 표시된 구간만 바꾼 글. 쓰지 않으면 None"""
    rel = site.cfg.get('redirects')
    if not rel: return None, None
    path, S, E = os.path.join(ROOT, rel), '# pk-web:start', '# pk-web:end'
    try: cur = read(rel)
    except OSError: cur = ''
    lines = [f'{quote(a, safe="/._-~")} {quote(b, safe="/._-~")} 308' for a, b in sorted(site.moved)]
    block = '\n'.join([S, *lines, E]) if lines else ''
    if S in cur and E in cur: new = cur[:cur.index(S)] + block + cur[cur.index(E) + len(E):]
    else: new = (cur.rstrip('\n') + '\n' if cur.strip() else '') + (block + '\n' if block else '')
    return path, new if block or S in cur else cur


def old_index(site):
    """손으로 만든 기록 목록을 위키 첫 화면으로 바꿔도 되는지. 안 되는 까닭을 돌려준다"""
    p = f'{site.out}/index.html'
    have = {d.url for d in site.docs if d.url}
    lost = sorted(s for s in rc.linked_slugs(read(p)) if f'{rc.PREFIX}{s}/' not in have and s not in site.by_id)
    if lost: return f'옛 목록에 있는 기록이 위키에 없다 — {", ".join(lost[:8])}'
    r = subprocess.run(['git', 'cat-file', '-e', f'HEAD:./{p}'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
    if r or subprocess.run(['git', 'diff', '--quiet', 'HEAD', '--', p], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        return '옛 목록이 Git에 커밋돼 있지 않다. 먼저 커밋한다'
    return ''


def cmd_build(check=False, take=False):
    site = Site(); o = site.outputs()
    if report(site): print('✗ 오류를 고치기 전에는 만들지 않는다'); return 1
    base = os.path.join(ROOT, site.out)
    try: old = set(json.loads(read(site.out + '/manifest.json'))['files'])
    except (OSError, ValueError, KeyError, TypeError): old = set()
    old = {f for f in old if isinstance(f, str) and not os.path.isabs(f) and '..' not in f.split('/')}
    change = [f for f in sorted(o) if not same(os.path.join(base, f), o[f])]
    gone = sorted(f for f in old - set(o) if os.path.isfile(os.path.join(base, f)))
    rpath, rtext = redirects(site)
    rnew = rpath is not None and rtext != (open(rpath, encoding='utf-8').read() if os.path.isfile(rpath) else '')
    if check:
        for f in change[:10]: print('✗ 다름', f)
        for f in gone[:10]: print('✗ 없어진 문서의 페이지', f)
        if change or gone or rnew: print(f'✗ 웹 위키가 낡았다({len(change) + len(gone) + rnew}개 파일) → python3 tools/pk_web.py build'); return 1
        print(f'✓ 웹 위키가 지금 내용과 같다 — 문서 {len(site.docs)}개, 분류 {len(site.cats)}개, 파일 {len(site.files)}개'); return 0
    clash = [f for f in change if f not in old and os.path.exists(os.path.join(base, f))]
    if 'index.html' in clash and site.at_records:
        if not take: print(f'✗ {site.out}/index.html 은 지금 쓰는 기록 목록이다. 이 자리를 위키 첫 화면으로 바꾸려면 python3 tools/pk_web.py build --take-index'); return 1
        why = old_index(site)
        if why: print('✗ 목록을 바꾸지 않았다: ' + why); return 1
        clash.remove('index.html')
    if clash: print(f'✗ {site.out} 에 이 도구가 만들지 않은 파일이 있어 덮어쓰지 않는다 — {", ".join(clash[:5])}. out 을 다른 폴더로 정하거나 그 파일을 옮긴다'); return 1
    for f in change: write(os.path.join(base, f), o[f])
    for f in gone:
        os.remove(os.path.join(base, f))
        d = os.path.dirname(os.path.join(base, f))
        while d != base and not os.listdir(d): os.rmdir(d); d = os.path.dirname(d)
    if rnew: write(rpath, rtext)
    print(f'✓ 웹 위키 — 문서 {len(site.docs)}개, 분류 {len(site.cats)}개, 파일 {len(site.files)}개 · {site.out}/ 에서 바뀐 파일 {len(change)}개, 지운 파일 {len(gone)}개')
    return 0


def cmd_preview(folder):
    site = Site(preview=True); o = site.outputs()
    if report(site): print('✗ 오류를 고치기 전에는 만들지 않는다'); return 1
    dst = os.path.abspath(folder)
    mark = os.path.join(dst, '.pk-web-preview')
    if os.path.isdir(dst) and os.listdir(dst):
        if not os.path.isfile(mark): print(f'✗ {folder} 가 비어 있지 않다. 새 폴더를 적는다'); return 1
        shutil.rmtree(dst)
    write(mark, '')
    at = lambda url, *r: os.path.join(dst, *url.strip('/').split('/'), *r) if url.strip('/') else os.path.join(dst, *r)
    if site.cfg.get('records'): shutil.copytree(rc.REC, at(rc.PREFIX), ignore=shutil.ignore_patterns('.*'), dirs_exist_ok=True) if sys.version_info >= (3, 8) else None
    for p in site.files:
        f = at(site.raw_url(p)); os.makedirs(os.path.dirname(f), exist_ok=True); shutil.copyfile(os.path.join(ROOT, p), f)
    for f, t in o.items(): write(at(site.prefix, *f.split('/')), t)
    if site.prefix != '/':
        u = quote(site.prefix.strip('/')) + '/index.html'
        write(os.path.join(dst, 'index.html'), f'<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url={u}"><a href="{u}">웹 위키 열기</a>\n')
    print(f'✓ 미리보기 — {os.path.join(folder, "index.html")} 를 브라우저로 연다(게시용이 아니다)')
    return 0


ROUTER = """
{
const P = window.WIKI_PAGES, box = document.getElementById('results'), at = {}; let now = '';
Object.keys(P).forEach((k, i) => { at[i] = k; P[k].n = i; });
function reveal(a) { if (!a) return; const d = a.closest('details'); if (d) d.open = true; a.scrollIntoView(); }
function show(path, frag, push) {
  const p = P[path]; if (!p) return false;
  now = path; box.hidden = true; document.getElementById('q').value = '';
  const t = document.createElement('template'); t.innerHTML = p.h; document.querySelector('.layout').replaceWith(t.content);
  document.title = p.t; if (push) try { history.pushState(null, '', '#p' + p.n); } catch (e) {}
  const a = frag && document.getElementById(frag); a ? reveal(a) : scrollTo(0, 0); return true;
}
document.addEventListener('click', e => {
  const a = e.target.closest('a[href]'); if (!a || e.ctrlKey || e.metaKey) return;
  const h = a.getAttribute('href'); if (/^(https?|data|mailto|tel):/.test(h)) return;
  e.preventDefault();
  if (h[0] === '#') { reveal(document.getElementById(decodeURIComponent(h.slice(1)))); return; }
  const u = new URL(h, 'http://x/' + (a.closest('.top,.results') ? '' : now)), k = decodeURIComponent(u.pathname.slice(1)).normalize('NFC');
  if (!show(k, decodeURIComponent(u.hash.slice(1)), true)) { let n = document.getElementById('missing'); n ||= Object.assign(document.createElement('p'), {id: 'missing', className: 'note'}); n.textContent = '이 미리보기 파일에는 들어 있지 않은 페이지다.'; (a.closest('p,li') || a).after(n); }
});
const go = () => show(at[(location.hash.match(/^#p(\\d+)$/) || [])[1]] || 'index.html', '', false);
addEventListener('popstate', go); if (/^#p\\d+$/.test(location.hash)) go();
}
"""


def cmd_single(path):
    """위키 전체를 파일 하나로. 그림은 안에 넣고, 기존 기록 페이지와 그 밖의 파일은 넣지 않는다"""
    site = Site(preview=True); o = site.outputs()
    if report(site): print('✗ 오류를 고치기 전에는 만들지 않는다'); return 1
    safe = lambda x: json.dumps(x, ensure_ascii=False).replace('<', '\\u003c').replace('\u2028', ' ').replace('\u2029', ' ')
    data = {}
    for p in site.files:
        if p.lower().endswith(IMAGES):
            with open(os.path.join(ROOT, p), 'rb') as f: data[site.raw_url(p)] = f'data:{mimetypes.guess_type(p)[0]};base64,' + base64.b64encode(f.read()).decode()
    pages = {}
    for k, v in o.items():
        m = re.search(r'<div class="layout.*?</main></div>', v, re.S) if k.endswith('.html') else None
        if not m: continue
        h, here = m.group(0), site.prefix + k[:-len('index.html')]
        for u, d in data.items(): h = h.replace(f'"{site.rel(here, u)}"', f'"{d}"')
        pages[k] = {'t': html.unescape(re.search(r'<title>(.*?)</title>', v, re.S).group(1)), 'h': h}
    h = re.sub(r'<link rel="stylesheet" href="wiki.css">', lambda m: '<style>' + CSS + '</style>', o['index.html'])
    h = re.sub(r'<script src="search.js".*?</body>', lambda m: '<script>' + o['search.js'] + '</script>\n<script data-index>' + JS + '</script>\n<script>window.WIKI_PAGES=' + safe(pages) + ';</script>\n<script>' + ROUTER + '</script>\n</body>', h, flags=re.S)
    write(os.path.abspath(path), h)
    print(f'✓ 파일 하나로 만든 위키 — {path} ({len(h.encode()) // 1024:,}KB, 페이지 {len(pages)}개)')
    return 0


def cmd_list():
    site = Site()
    for d in sorted(site.docs, key=lambda d: site.doc_url(d)): print(f'{site.doc_url(d)}  {d.title}\n    고칠 곳: {d.src}' + (f' · 분류 {", ".join(d.cats)}' if d.cats else ''))
    return 1 if report(site) else 0


def cmd_summaries(ids=None):
    """요약이 없거나 낡은 문서. --ok 는 요약을 지금 원문과 맞춰 본 뒤에만 쓴다"""
    site = Site()
    if not site.sumfile: print('✗ 설정 web.summaries 에 요약 파일(JSON) 위치를 적는다'); return 1
    if ids is not None:
        bad = [i for i in ids if i not in site.sums or i not in site.by_id]
        if bad: print(f'✗ 요약이나 문서가 없는 ID — {", ".join(bad)}'); return 1
        for i in ids: site.sums[i]['of'] = site.by_id[i].digest
        write(os.path.join(ROOT, site.sumfile), json.dumps(site.sums, ensure_ascii=False, indent=1) + '\n'); print(f'✓ 지금 원문과 맞춘 것으로 적었다 — {len(ids)}개'); return 0
    for i in site.stale: print(f'△ 원문이 바뀜  {i}  {site.by_id[i].title} — {site.by_id[i].src}')
    none = [d for d in site.docs if d.fold and not d.summary]
    for d in none: print(f'△ 요약 없음  {d.id}  {d.title} — {d.src}')
    print(f'요약 {len(site.sums)}개 · 원문이 바뀐 것 {len(site.stale)}개 · 접어 둘 문서인데 요약이 없는 것 {len(none)}개')
    return 1 if report(site) else 0


def main(a):
    if a[:1] == ['build'] and a[1:] == []: return cmd_build()
    if a == ['build', '--take-index']: return cmd_build(take=True)
    if a == ['build', '--check']: return cmd_build(True)
    if len(a) == 3 and a[:2] == ['build', '--preview']: return cmd_preview(a[2])
    if len(a) == 3 and a[:2] == ['build', '--single']: return cmd_single(a[2])
    if a == ['list']: return cmd_list()
    if a == ['summaries']: return cmd_summaries()
    if a[:2] == ['summaries', '--ok'] and a[2:]: return cmd_summaries(a[2:])
    print(__doc__); return 0 if a in ([], ['-h'], ['--help']) else 2


if __name__ == '__main__':
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, 'reconfigure'): s.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main(sys.argv[1:]))
