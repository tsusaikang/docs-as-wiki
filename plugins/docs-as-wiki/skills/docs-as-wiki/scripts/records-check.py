#!/usr/bin/env python3
"""기록 페이지 점검 — affected [REV | --staged | --base 기준 --head 대상] | check | list
  affected [REV]  REV(기본 HEAD)와 작업 폴더 사이 변경 중 페이지 근거에 걸리는 것 → '확인할 페이지'. 커밋 직후면 REV=HEAD~1
                  --staged 는 이번 커밋 대상만, --base/--head 는 두 커밋 사이만 본다
                  (이름 변경은 옛·새 경로 모두 비교, 근거로 등록되지 않은 변경 파일은 따로 표시,
                  다른 기록 페이지를 근거로 둔 페이지는 간접 후보로 끝까지 따라감)
  check           record-meta 형식, 근거 경로 존재, 목록(RECORDS_DIR/index.html)·문서 지도와 실제 페이지가 서로 빠짐없는지,
                  글자 크기 규칙 정적 검사(px 글자 크기, 유저 확대 금지 설정, viewport 메타),
                  대화 의존 표현·'위 표' 같은 지시어 후보(경고만)
  list            페이지 목록(종류·기준일·근거)

이 파일은 프로젝트에서 고치지 않는다. 새 판은 docs-as-wiki 스킬의 scripts/records-check.py 로 통째로 바꾼다
(python3 <스킬>/scripts/pk_docs.py sync --write). 프로젝트 설정은 저장소 루트의 .pk-docs.json 의 "records" 칸:
  "records": {"dir": "site/records", "url_prefix": "/records/", "doc_map": "AGENTS.md", "css": ["site/records/records.css"]}
  하위 경로  dir 'site/records', url_prefix '/records/'  → 목록 /records/, 상세 /records/<슬러그>/
  루트 직결  dir 'site',         url_prefix '/'          → 목록 /,         상세 /<슬러그>/
  근거(sources)는 파일, 폴더(끝에 /), 마크다운의 한 절("docs/회계.md#부가세")을 적을 수 있다. 절이면 그 절이 바뀔 때만 후보가 된다
  같은 설정 파일에 "wiki" 칸이 있으면(pk_wiki.py 사용) 문서 지도에 페이지를 하나하나 적었는지는 검사하지 않는다
  "dep_extra": [정규식...]  대화 의존 표현 후보를 프로젝트에 맞게 보탤 때(선택)
칸이 없으면 위 하위 경로 값을 쓰고 그렇다고 알린다.
"""
import json, os, re, subprocess, sys, unicodedata
from html.parser import HTMLParser

TOOL_VERSION = '3.0.0'   # docs-as-wiki 스킬 판. pk_docs.py sync 가 이 값으로 사본의 새·옛 판을 가른다
CONFIG = '.pk-docs.json'
DEFAULTS = {'dir': 'site/records',            # 저장소 루트 기준 기록 페이지 폴더(안의 index.html = 목록). 루트 직결이면 사이트 폴더(예: 'site')
            'url_prefix': '/records/',        # 목록 주소. 상세는 url_prefix + '<슬러그>/'. 전용 도메인 루트 직결이면 '/'
            'doc_map': None,                  # 기록 페이지 목록을 적어 두는 저장소 문서. 없으면 아래 GUIDES 중 있는 것을 모두 본다
            'css': ['site/records/records.css']}  # 공용 CSS — 글자 크기 규칙 정적 검사 대상

GUIDES = ('AGENTS.md', 'CLAUDE.md', 'GEMINI.md')   # AI마다 저절로 읽는 지침 파일. 어느 AI로 쓰는 프로젝트든 같게 본다


def find_root():
    here = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))   # 저장소의 tools/ 에 복사된 경우
    if os.path.exists(os.path.join(here, CONFIG)) or os.path.exists(os.path.join(here, '.git')): return here
    try:   # 스킬 경로에서 바로 돌린 경우 — 지금 폴더의 저장소
        return subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, OSError): return os.getcwd()


ROOT = find_root()
try: _all = json.load(open(os.path.join(ROOT, CONFIG), encoding='utf-8'))
except (OSError, ValueError): _all = {}
_cfg, WIKI = _all.get('records'), bool(_all.get('wiki'))
SETTINGS = dict(DEFAULTS, **(_cfg or {}))
RECORDS_DIR, URL_PREFIX, DOC_MAP = SETTINGS['dir'], SETTINGS['url_prefix'], SETTINGS['doc_map']
CSS_FILES = SETTINGS['css'] if isinstance(SETTINGS['css'], list) else [SETTINGS['css']]
REC = os.path.join(ROOT, RECORDS_DIR)
PREFIX = '/' + URL_PREFIX.strip('/') + '/' if URL_PREFIX.strip('/') else '/'   # URL_PREFIX의 앞뒤 슬래시 정규화
nfc = lambda s: unicodedata.normalize('NFC', s)   # macOS 한글 파일명(NFD) 대비
DEP = re.compile('|'.join([r'앞선 (?:대화|비교|질문|답)|이전 대화|지난 대화|앞서 (?:말|이야기|나눈|물|언급|본|들)|'
                            r'사용자가 (?:들은|물은|말한|질문)|질문하신|말씀하신|들으신|아까|방금']
                           + list(SETTINGS.get('dep_extra') or [])))   # 대화 의존 표현 후보 — 프로젝트 것은 설정 "dep_extra"(정규식 목록)에 보탠다


class MetaParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.inside = False; self.buf = []
    def handle_starttag(self, tag, attrs):
        if tag == 'script' and dict(attrs).get('id') == 'record-meta': self.inside = True
    def handle_endtag(self, tag):
        if tag == 'script': self.inside = False
    def handle_data(self, data):
        if self.inside: self.buf.append(data)


def wiki_made():
    """목록 자리에 웹 위키(pk_web.py)가 있으면 (위키가 만든 폴더 이름들, 위키 목록에 실린 주소들). 없으면 None"""
    try: m = json.load(open(os.path.join(REC, 'manifest.json'), encoding='utf-8'))
    except (OSError, ValueError): return None
    if not isinstance(m, dict) or m.get('tool') not in ('docs-as-wiki web wiki', 'project-knowledge web wiki'): return None
    return {nfc(f).split('/')[0] for f in m.get('files') or [] if '/' in f}, {nfc(d['url']) for d in m.get('docs') or []}


def pages():
    out, made = [], (wiki_made() or [()])[0]
    for slug in sorted(os.listdir(REC)):
        if slug.startswith(('.', '_')) or nfc(slug) in made: continue   # .well-known 같은 숨김·내부 폴더
        f = os.path.join(REC, slug, 'index.html')
        if not os.path.isfile(f): continue
        p = MetaParser(); p.feed(open(f, encoding='utf-8').read())
        raw = ''.join(p.buf).strip()
        try: meta = json.loads(raw) if raw else None
        except json.JSONDecodeError as e: meta = {'_error': str(e)}
        out.append((slug, meta))
    return out


def linked_slugs(html):
    """목록 HTML의 링크 중 상세 페이지를 가리키는 슬러그. 절대(PREFIX + 슬러그/)와 상대(슬러그/, ./슬러그/) 모두.
    /style.css, /, //cdn…, https://…, #앵커, 두 단계 이상 경로는 슬러그로 보지 않는다."""
    out = set()
    for h in re.findall(r'href\s*=\s*["\']([^"\']*)["\']', html):
        h = re.split(r'[?#]', h, maxsplit=1)[0]
        if h.startswith(PREFIX) and not h.startswith('//'): rest = h[len(PREFIX):]
        elif h and not h.startswith('/') and ':' not in h: rest = h[2:] if h.startswith('./') else h
        else: continue
        m = re.fullmatch(r'([^/]+)/(?:index\.html)?', rest)
        if m and m.group(1) not in ('.', '..'): out.add(m.group(1))
    return out


def git(*args):
    p = subprocess.run(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode: raise SystemExit(f'✗ git {" ".join(args[:3])} 실패 — 영향을 판단하지 못했다: {p.stderr.decode("utf-8", "replace").strip()}')
    return p.stdout.decode('utf-8', 'replace')


# ---- 마크다운의 절 --------------------------------------------------------

def slugify(h):
    h = re.sub(r'[`*_~\[\]()<>]', '', h.strip().lower())
    return re.sub(r'[^\w\- ]', '', h).replace(' ', '-')


def sections(text):
    """{앵커: (첫 줄, 끝 줄)} — 제목 줄부터 같거나 높은 단계의 다음 제목 앞까지. 하위 절을 포함한다. 코드 블록 안은 제목으로 보지 않는다."""
    lines, heads, fence = text.splitlines(), [], None
    for i, l in enumerate(lines, 1):
        m = re.match(r'\s*(```+|~~~+)', l)
        if m:
            if fence is None: fence = m.group(1)[:3]
            elif m.group(1).startswith(fence): fence = None
            continue
        m = None if fence else re.match(r'(#{1,6})\s+(.+?)\s*#*\s*$', l)
        if m: heads.append((i, len(m.group(1)), m.group(2)))
    out, n = {}, {}
    for k, (i, lv, t) in enumerate(heads):
        s = slugify(t); c = n.get(s, 0); n[s] = c + 1
        end = next((j - 1 for j, lv2, _ in heads[k + 1:] if lv2 <= lv), len(lines))
        out[s if c == 0 else f'{s}-{c}'] = (i, end)
    return out


def split_ref(ref):
    """'docs/a.md#절' → ('docs/a.md', '절'). 마크다운이 아니면 # 도 파일 이름으로 본다."""
    m = re.match(r'(.+\.md)#(.+)$', nfc(ref), re.I)
    return (m.group(1), slugify(m.group(2))) if m else (nfc(ref), None)


# ---- 변경 --------------------------------------------------------------

class Changes:
    """비교 범위 하나의 변경. mode: working(rev와 작업 폴더) | staged(HEAD와 인덱스) | range(base와 head)"""
    def __init__(self, mode='working', rev='HEAD', head=None):
        self.old_rev = 'HEAD' if mode == 'staged' else rev
        self.new_rev = {'working': None, 'staged': '', 'range': head}[mode]
        self.spec = {'working': [rev], 'staged': ['--cached'], 'range': [rev, head]}[mode]
        self.label = {'working': f'{rev}와 작업 폴더 사이', 'staged': '이번 커밋 대상(staged)', 'range': f'{rev}와 {head} 사이'}[mode]
        raw = {x for x in git('diff', '--name-only', '--no-renames', '-z', *self.spec).split('\0') if x}
        self.untracked = set()
        if mode == 'working':
            self.untracked = {x for x in git('ls-files', '-z', '--others', '--exclude-standard').split('\0') if x}
        self.paths = {nfc(x): x for x in raw | self.untracked}   # NFC 이름 → git이 아는 이름
        self.files = set(self.paths)
        self._hunks = {}

    def _show(self, rev, path):
        if rev is None:
            try: return open(os.path.join(ROOT, path), encoding='utf-8', errors='replace').read()
            except OSError: return None
        p = subprocess.run(['git', 'show', f'{rev}:{path}'], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return p.stdout.decode('utf-8', 'replace') if p.returncode == 0 else None

    def texts(self, f):
        raw = self.paths[f]
        return (None if raw in self.untracked else self._show(self.old_rev, raw)), self._show(self.new_rev, raw)

    def hunks(self, f):
        """(지운 줄 {번호: 글}, 더한 줄 {번호: 글})"""
        if f in self._hunks: return self._hunks[f]
        raw, old, new = self.paths[f], {}, {}
        if raw in self.untracked:
            new = dict(enumerate((self._show(None, raw) or '').splitlines(), 1))
        else:
            o = n = 0; inside = False
            for l in git('diff', '-U0', '--no-renames', '--no-ext-diff', '--no-color', *self.spec, '--', raw).split('\n'):
                m = re.match(r'@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@', l)
                if m: o, n, inside = int(m.group(1)), int(m.group(2)), True
                elif inside and l[:1] == '-': old[o] = l[1:]; o += 1
                elif inside and l[:1] == '+': new[n] = l[1:]; n += 1
        self._hunks[f] = (old, new)
        return old, new

    def lines(self, f):
        old, new = self.hunks(f); return list(old.values()) + list(new.values())

    def touches(self, f, anchor):
        """f의 그 절이 바뀌었는가. 절이 한쪽에라도 없거나 파일이 새로 생김·삭제면 바뀐 것으로 본다."""
        if anchor is None: return True
        texts = self.texts(f)
        for text, hunk in zip(texts, self.hunks(f)):
            if text is None: return True
            r = sections(text).get(anchor)
            if r is None: return True
            if any(r[0] <= i <= r[1] for i in hunk): return True
        return False


def hit(src, ch):
    """근거 표기 하나에 걸리는 변경 파일"""
    path, anchor = split_ref(src)
    if path.endswith('/'): return sorted(f for f in ch.files if f.startswith(path))
    return [path] if path in ch.files and ch.touches(path, anchor) else []


def parse_scope(args):
    """affected 의 비교 범위 인자 → Changes"""
    if args[:1] == ['--working']: args = args[1:]
    if args == ['--staged']: return Changes('staged')
    if args[:1] in (['--base'], ['--head']):
        o = dict(zip(args[::2], args[1::2]))
        if set(o) - {'--base', '--head'} or len(args) % 2 or '--base' not in o:
            raise SystemExit('✗ 쓰는 법: affected --base <기준> [--head <대상>]')
        return Changes('range', o['--base'], o.get('--head', 'HEAD'))
    if len(args) > 1 or (args and args[0].startswith('-')):
        raise SystemExit('✗ 쓰는 법: affected [REV | --staged | --base <기준> --head <대상>]')
    return Changes('working', *(args or ['HEAD']))


def page_path(slug): return nfc(os.path.relpath(os.path.join(REC, slug, 'index.html'), ROOT)).replace(os.sep, '/')


def page_hits(ch, pgs):
    """직접 걸린 페이지 {슬러그: [이유]} 와 근거로 등록된 변경 파일"""
    out, registered = {}, set()
    for slug, meta in pgs:
        if not meta or '_error' in meta: continue
        why = []
        for s in meta.get('sources', []):
            path, anchor = split_ref(s)
            if path in ch.files: registered.add(path)   # 다른 절만 바뀌었어도 등록된 파일이다
            for f in hit(s, ch):
                registered.add(f)
                why.append(f'근거 {"절" if anchor else "파일"} 변경: {s if anchor else f}')
        for wf, kws in (meta.get('watch') or {}).items():
            if nfc(wf) not in ch.files: continue
            registered.add(nfc(wf))
            lines = ch.lines(nfc(wf))
            found = sorted({k for k in kws for l in lines if k in l})
            if found: why.append(f'{wf}에서 감시 키워드가 든 줄 변경: {", ".join(found)}')
        if why: out[slug] = why
    return out, registered


def cmd_affected(*args):
    ch = parse_scope(list(args))
    if not ch.files: print('바뀐 파일 없음'); return 0
    pgs = pages(); metas = dict(pgs)
    hits, registered = page_hits(ch, pgs)
    queue = [s for s in hits if page_path(s) not in ch.files]   # 이미 고친 페이지는 위에서 파일 변경으로 잡혔다
    while queue:   # 후보가 된 페이지를 근거로 둔 페이지(간접)
        src = queue.pop(0); p = page_path(src)
        for slug, meta in pgs:
            if slug in hits or not meta or '_error' in meta: continue
            if any(p.startswith(t) if t.endswith('/') else p == t for t in (split_ref(s)[0] for s in meta.get('sources', []))):
                hits[slug] = [f'간접: 위 후보 {PREFIX}{src}/ 를 근거로 둠']
                queue.append(slug)
    for slug, why in hits.items():
        meta = metas[slug]
        kind = '현황' if meta.get('kind') == 'live' else '스냅샷'
        print(f'■ {PREFIX}{slug}/  ({meta.get("title", slug)} · {kind} · 기준 {meta.get("asof", "?")})')
        for w in why: print('   -', w)
    if not hits: print('확인할 기록 페이지 없음')
    else: print(f'\n→ 위 {len(hits)}개 페이지를 열어 영향이 있는지 보고, 있으면 고친 뒤 record-meta의 updated를 바꿀 것.'
                '\n  스냅샷은 결론이 바뀌거나 대기 항목이 끝났을 때만 고친다.')
    rec_rel = nfc(os.path.relpath(REC, ROOT)).replace(os.sep, '/') + '/'
    unreg = sorted(f for f in ch.files if f not in registered and not f.startswith(rec_rel))
    if unreg:
        print(f'\n○ 어느 페이지의 근거로도 등록되지 않은 변경 파일 {len(unreg)}개 — 페이지 후보가 없다고 영향이 없는 것은 아님. '
              '대상명·값·조건으로 관련 페이지·요약을 검색해 의미 검토:')
        for f in unreg[:20]: print('   -', f)
        if len(unreg) > 20: print(f'   … 외 {len(unreg) - 20}개')
    return 0


def source_error(ref):
    """근거 표기가 실제로 있는지. 문제가 없으면 None"""
    path, anchor = split_ref(ref)
    full = os.path.join(ROOT, path)
    if not os.path.exists(full): return f'근거 경로 없음 — {ref}'
    if anchor is not None and anchor not in sections(open(full, encoding='utf-8', errors='replace').read()): return f'근거 절 없음 — {ref}'


def doc_map_text():
    """문서 지도의 이름과 글. 지침 파일이 '@AGENTS.md'처럼 다른 문서를 불러오면 그 문서까지 본다(두 단계)."""
    names = [DOC_MAP] if DOC_MAP else [g for g in GUIDES if os.path.isfile(os.path.join(ROOT, g))]
    seen, texts, todo = set(), [], [(n, 0) for n in names]
    while todo:
        n, depth = todo.pop(0)
        if n in seen or not os.path.isfile(os.path.join(ROOT, n)): continue
        seen.add(n)
        t = open(os.path.join(ROOT, n), encoding='utf-8').read(); texts.append(t)
        if depth < 2: todo += [(os.path.normpath(os.path.join(os.path.dirname(n), m)), depth + 1) for m in re.findall(r'^@(\S+\.md)\s*$', t, re.M)]
    return ' · '.join(names) or '지침 파일(AGENTS.md·CLAUDE.md)', '\n'.join(texts)


def cmd_check():
    errs, warns, slugs = [], [], set()
    idx = open(os.path.join(REC, 'index.html'), encoding='utf-8').read()
    mapname, docmap = doc_map_text()
    home = wiki_made()          # 목록 자리가 웹 위키면 위키가 목록이자 문서 지도다
    if not WIKI and not home and not docmap: errs.append(f'문서 지도를 찾지 못함 — {mapname}')
    linked = {u[len(PREFIX):].strip('/') for u in home[1] if u.startswith(PREFIX)} - home[0] if home else linked_slugs(idx)
    for slug, meta in pages():
        slugs.add(slug)
        if meta is None: errs.append(f'{slug}: record-meta 없음'); continue
        if '_error' in meta: errs.append(f'{slug}: record-meta JSON 오류 — {meta["_error"]}'); continue
        for k in ('title', 'kind', 'asof', 'updated', 'sources'):
            if k not in meta: errs.append(f'{slug}: record-meta에 {k} 없음')
        if meta.get('kind') not in ('snapshot', 'live'): errs.append(f'{slug}: kind는 snapshot 또는 live')
        for s in meta.get('sources', []) + list((meta.get('watch') or {}).keys()):
            e = source_error(s)
            if e: errs.append(f'{slug}: {e}')
        for r in meta.get('related_records') or []:
            t = (r.get('slug') if isinstance(r, dict) else str(r)) or ''
            if not os.path.isfile(os.path.join(REC, t.strip('/'), 'index.html')): errs.append(f'{slug}: related_records가 없는 페이지를 가리킴 — {t or r}')
        if slug not in linked: errs.append(f'{slug}: 목록({PREFIX})에 링크 없음' + (' — .pk-docs.json 의 web.records 를 켜고 pk_web.py build' if home else ''))
        if not WIKI and not home and f'{slug}/' not in docmap: errs.append(f'{slug}: {mapname} 문서 목록에 없음')
    for s in sorted(linked - slugs):
        errs.append(f'목록({PREFIX})이 없는 페이지를 가리킴: {PREFIX}{s}/')
    for d, dirs, fs in os.walk(REC):   # 상세 페이지는 한 단계 아래만 읽는다
        dirs[:] = [x for x in dirs if not x.startswith(('.', '_')) and x != 'node_modules']
        rel = os.path.relpath(d, REC)
        if os.sep in rel and 'index.html' in fs and 'id="record-meta"' in open(os.path.join(d, 'index.html'), encoding='utf-8', errors='replace').read():
            warns.append(f'{rel.replace(os.sep, "/")}/: 두 단계 이상 아래의 기록 페이지는 점검하지 않는다 — {RECORDS_DIR} 바로 아래로 옮길 것')
    # 글자 크기·확대 규칙 — 정적 검사. 실제 표시는 tools/records-mobile-check.js 로 확인
    files = [os.path.join(ROOT, c) for c in CSS_FILES] + [os.path.join(REC, 'index.html')] \
          + [os.path.join(REC, s, 'index.html') for s in sorted(slugs)]
    for f in files:
        rel = os.path.relpath(f, ROOT)
        if not os.path.isfile(f): errs.append(f'{rel}: 파일 없음'); continue
        t = open(f, encoding='utf-8').read()
        if re.search(r'user-scalable\s*=\s*no|maximum-scale\s*=', t): errs.append(f'{rel}: 유저 확대를 막는 viewport 설정')
        for m in re.finditer(r'font-size\s*:\s*(\d+(?:\.\d+)?)px', t): errs.append(f'{rel}: font-size {m.group(1)}px — rem/em으로')
        if not f.endswith('.html'): continue
        if 'name="viewport"' not in t: errs.append(f'{rel}: viewport 메타 없음')
        # 처음 읽는 사람 기준 — 대화 의존 표현·지시어 후보. 경고만 내고 판단은 사람이 한다(4절 검토)
        body = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', t, flags=re.S)
        for m in DEP.finditer(body): warns.append(f'{rel}: 대화 의존 표현? "{m.group()}" — 독립된 설명으로 다시 쓸 것')
        for m in re.finditer(r'(위|앞|아래)의? ?(표|그림)', body):
            before, kind = m.group(1) != '아래', m.group(2)
            tag = '<table' if kind == '표' else ('<img', '<svg', '<figure')
            seg = body[:m.start()] if before else body[m.end():]
            if not any(x in seg for x in ([tag] if isinstance(tag, str) else tag)):
                warns.append(f'{rel}: "{m.group()}"가 가리키는 {kind}가 {"앞" if before else "뒤"}에 없음')
    if warns: print('\n'.join('△ ' + w for w in warns))
    if errs: print('\n'.join('✗ ' + e for e in errs)); return 1
    print(f'✓ 기록 페이지 {len(slugs)}개 — 표시·근거·목록·문서 목록·글자 크기 규칙 모두 맞음' + (f' (경고 {len(warns)}건은 확인할 것)' if warns else '')); return 0


def cmd_list():
    for slug, meta in pages():
        m = meta or {}
        print(f'{PREFIX}{slug}/  {m.get("title", "?")}  [{m.get("kind", "?")}, 기준 {m.get("asof", "?")}, 갱신 {m.get("updated", "?")}]')
        for s in m.get('sources', []): print('   근거', s)
        for wf, kws in (m.get('watch') or {}).items(): print('   감시', wf, '←', ', '.join(kws))
    return 0


if __name__ == '__main__':
    a = sys.argv[1:] or ['affected']
    try: sys.stdout.reconfigure(encoding='utf-8', errors='replace')   # Windows 콘솔
    except AttributeError: pass
    if a[0] in ('affected', 'check', 'list') and not os.path.isfile(os.path.join(REC, 'index.html')):
        print(f'✗ {RECORDS_DIR}/index.html 이 없어 점검하지 못했다(영향 없음이 아니다) — .pk-docs.json 의 records.dir 를 확인할 것. '
              '정적 HTML이 없는 Worker형 사이트는 아직 점검하지 못한다', file=sys.stderr); sys.exit(1)
    if _cfg is None and a[0] in ('affected', 'check', 'list'):
        print(f'△ {CONFIG}에 "records" 설정이 없어 기본값(폴더 {RECORDS_DIR}, 주소 {PREFIX}) 사용 — 다르면 설정을 넣을 것', file=sys.stderr)
    sys.exit({'affected': lambda: cmd_affected(*a[1:]),
              'check': cmd_check, 'list': cmd_list}.get(a[0], lambda: print(__doc__) or 2)())
