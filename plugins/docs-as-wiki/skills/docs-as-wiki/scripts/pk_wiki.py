#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""내부 문서 위키 — 마크다운 문서의 연결·분류에서 그래프를 그때그때 계산한다(색인 파일을 만들지 않는다)

  check                 오류: 분류 순환, 조상 중복 소속, 없는 분류·역할, 끊긴 연결, ID 중복, 게시 문서가 비공개 문서로 링크
                        경고: 고아 문서, 미분류 수, 큰 분류, 빈 분류, 이유 없는 의존
  affected [REV | --staged | --base 기준 --head 대상]
                        바뀐 파일·절에 의존하는 내부 문서와 기록 페이지를 간접까지 이유와 함께 (기본 HEAD와 작업 폴더 사이)
  find 말 [말...]       제목·ID·별칭·분류·본문에서 찾아 경로와 역할을 보인다(모든 말이 든 것만)
  show 문서             분류, 정방향 연결, 역참조. 문서 경로·ID·제목이나 증빙 파일 경로
  category [이름]       분류 나무, 또는 한 분류의 범위·하위 분류·소속 문서

이 파일은 프로젝트에서 고치지 않는다. 저장소 tools/ 에 pk_docs.py·records-check.py 와 함께 두고, 새 판은
python3 <스킬>/scripts/pk_docs.py sync --write 로 바꾼다. 파이썬 3.7 이상, 표준 라이브러리만 쓴다.
설정은 저장소 루트 .pk-docs.json 의 "wiki" 칸:
  "wiki": {"docs": ["docs/"], "exclude": ["docs/archive/"], "categories": "docs/categories.md", "split_hint": 40,
           "roles": ["계약"], "wikilinks": false,
           "data": [{"file": "data/events.json", "id": "id", "title": "title", "categories": "categories"}]}
  연결 목록을 이미 따로 관리하는 프로젝트는 옮기지 않고 읽는다(그 파일이 계속 정본이다. 이 도구는 고치지 않는다):
           "maps": ["notes/doc-map.json", {"file": "ledger/relations.json", "topics": "ledger/topics.json"}]
           "data": [{"file": "web/catalog.json", "list": "records", "id": "slug", "categories": "topics", "sources": "sources", "related": "related_records"}]
  history_roles 는 찾기·참고 목록에서 뒤로 보낼 역할(지난 기록). 보관 폴더(archive)의 문서는 적지 않아도 뒤로 간다.
  generated 는 본문에서 연결을 읽지 않을 생성 구간의 [시작 글, 끝 글] 목록, code_paths false 는 `경로` 표기를 연결로 읽지 않을 때.
  docs 만 꼭 있어야 한다("." 이면 저장소 전체). roles 는 기본 역할(결정·사양·절차·사건·조사·개요)에 보탤 것, wikilinks 는 [[ ]]를 이미 쓰는 프로젝트만 true.
"""
import csv, fnmatch, importlib.util, json, os, re, sys
from collections import Counter, deque
from urllib.parse import unquote

sys.dont_write_bytecode = True   # 프로젝트 tools/ 에 __pycache__ 를 남기지 않는다
HERE = os.path.dirname(os.path.abspath(__file__))
TOOL_VERSION = '3.0.0'   # docs-as-wiki 스킬 판. pk_docs.py sync 가 이 값으로 사본의 새·옛 판을 가른다
ROLES = ['결정', '사양', '절차', '사건', '조사', '개요']
KINDS = {'depends': '의존', 'depends_on': '의존', 'refers': '참고', 'references': '참고', 'conflicts': '어긋남'}   # 기존 연결 목록의 관계 이름
FIELDS = {'role', 'categories', 'asof', 'depends_on', 'status', 'milestone', 'id', 'aliases', 'publish', 'title'}
LISTS = {'categories', 'depends_on', 'aliases'}


def load_rc():
    p = os.path.join(HERE, 'records-check.py')
    if not os.path.isfile(p): raise SystemExit('✗ pk_wiki.py 와 같은 폴더에 records-check.py 가 있어야 한다 → python3 <스킬>/scripts/pk_docs.py sync --write')
    spec = importlib.util.spec_from_file_location('pk_records_check', p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    if not hasattr(m, 'Changes'): raise SystemExit('✗ records-check.py 가 옛 판이다 → python3 <스킬>/scripts/pk_docs.py sync --write')
    return m


rc = load_rc()
ROOT, nfc = rc.ROOT, rc.nfc


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8-sig', errors='replace') as f: return f.read()


def front(text):
    """머리의 --- 블록 → (값, 본문, 오류). '이름: 값', '[a, b]', '- 항목' 세 모양만 읽는다."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != '---': return {}, text, []
    end = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == '---'), None)
    if end is None: return {}, text, []   # 닫는 줄이 없으면 가로줄로 본다
    unq = lambda s: s[1:-1] if len(s) > 1 and s[0] == s[-1] and s[0] in '"\'' else s
    meta, errs, key = {}, [], None
    for n, l in enumerate(lines[1:end], 2):
        if not l.strip() or l.lstrip().startswith('#'): continue
        m = re.match(r'([A-Za-z_][\w-]*)\s*:(?:\s+(.*))?$', l)
        item = re.match(r'\s*-\s+(.+)$', l)
        if m:
            key, v = m.group(1), (m.group(2) or '').strip()
            if key in meta: errs.append(f'{n}행: {key} 가 두 번 있다')
            if v.startswith('['):
                if not v.endswith(']'): errs.append(f'{n}행: 목록은 한 줄에 [a, b] 로 닫는다')
                meta[key] = [unq(x.strip()) for x in v.strip('[]').split(',') if x.strip()]
            else: meta[key] = unq(v) if v else []
        elif item and key and isinstance(meta.get(key), list): meta[key].append(unq(item.group(1).strip()))
        else: errs.append(f'{n}행: 읽을 수 없는 모양 "{l.strip()[:30]}"')
    for k in list(meta):
        if k in LISTS and isinstance(meta[k], str): meta[k] = [meta[k]]
        elif k in FIELDS - LISTS and isinstance(meta[k], list):
            errs.append(f'{k} 의 값은 하나여야 한다'); meta[k] = ''
    return meta, '\n' * (end + 1) + '\n'.join(lines[end + 1:]), errs   # 줄 번호를 보존


def prose(body, inline=False):
    """코드 블록과 인라인 코드를 뺀 본문. inline 이면 인라인 코드는 남긴다"""
    out, fence = [], None
    for l in body.splitlines():
        m = re.match(r'\s*(```+|~~~+)', l)
        if m:
            if fence is None: fence = m.group(1)[:3]
            elif m.group(1).startswith(fence): fence = None
            out.append(''); continue
        out.append('' if fence else l if inline else re.sub(r'`[^`]*`', '', l))
    return '\n'.join(out)


def rel_target(base, url):
    """문서 base 안의 링크 → (저장소 경로, 절). 바깥 주소면 None"""
    url = url.strip().strip('<>')
    if re.match(r'[a-z][a-z0-9+.-]*:', url, re.I) or url.startswith('//'): return None
    path, _, frag = url.partition('#')
    path = unquote(path)
    if not path: p = base
    elif path.startswith('/'): p = os.path.normpath(path.lstrip('/'))
    else: p = os.path.normpath(os.path.join(os.path.dirname(base), path))
    p = nfc(p).replace(os.sep, '/')
    if path.endswith('/'): p += '/'
    return p, (rc.slugify(unquote(frag)) if frag and p.lower().endswith('.md') and not re.match(r'L\d+', frag) else None)


def title_of(text, meta):
    """제목: 머리말 title, 첫 # 제목, 아무 제목, 첫 줄 순서"""
    for m in (re.search(r'^#\s+(.+?)\s*#*\s*$', text, re.M), re.search(r'^#{2,6}\s+(.+?)\s*#*\s*$', text, re.M), re.search(r'^\s*(\S.*?)\s*$', text, re.M)):
        if meta.get('title'): return str(meta['title'])
        if m: return m.group(1)[:80]
    return ''


CODE = re.compile(r'(?<!`)`([^`\n]+)`(?!`)')
GEN = re.compile(r'^\s*(?:<!--\s*([\w-]+):start\b.*-->|\[([\w-]+)-start\]: # .*)\s*$', re.M)
LINK = re.compile(r'\[[^\]]*\]\((<[^>]+>|(?:[^()\s]|\([^()]*\))+)(?:\s+"[^"]*")?\)')


def read_categories(catfile):
    """분류표 → ({이름: (상위들, 범위)}, {이름: 대표 문서 경로}, 오류들). 열 이름으로 찾는다: 분류 | 상위 | 범위 | 대표 문서"""
    cats, rep, errs, head = {}, {}, [], None
    for n, l in enumerate(prose(read(catfile)).splitlines(), 1):
        if not l.strip().startswith('|'): head = None; continue
        row = [c.strip() for c in l.strip().strip('|').split('|')]
        if head is None: head = row if '분류' in row else []; continue
        if not head or all(re.fullmatch(r':?-+:?', c) for c in row): continue
        r = dict(zip(head, row)); name = nfc(r['분류'])
        if not name: continue
        if name in cats: errs.append(f'{catfile} {n}행: 분류 "{name}" 이 두 번 있다'); continue
        cats[name] = ([nfc(p.strip()) for p in r.get('상위', '').split(',') if p.strip(' -')], r.get('범위', ''))
        m = LINK.search(r.get('대표 문서', ''))
        t = rel_target(catfile, m.group(1)) if m else None
        if t: rep[name] = t[0]
    return cats, rep, errs


def category_errors(cats, catfile):
    """없는 상위, 순환, 상위끼리의 중복"""
    errs = [f'{catfile}: "{c}" 의 상위 "{p}" 가 분류표에 없다' for c, (ps, _) in cats.items() for p in ps if p not in cats]
    state = {}
    def walk(c, path):
        if state.get(c) == 2: return
        if state.get(c) == 1: errs.append('분류 순환: ' + ' → '.join(path[path.index(c):] + [c])); return
        state[c] = 1
        for p in cats.get(c, ([], ''))[0]: walk(p, path + [c])
        state[c] = 2
    for c in cats: walk(c, [])
    return errs


def ancestors(cats, c):
    seen, todo = set(), list(cats.get(c, ([], ''))[0])
    while todo:
        p = todo.pop()
        if p not in seen: seen.add(p); todo += cats.get(p, ([], ''))[0]
    return seen


class Node:
    def __init__(self, path, kind, title='', meta=None):
        self.path, self.kind, self.title, self.meta = path, kind, title or path, meta or {}
        self.joined = False      # 역할·분류를 적어 위키에 들어온 문서
        self.map = None          # 이 문서를 등록한 기존 연결 목록
        self.role, self.scope = self.meta.get('role'), ''
        self.file = path         # 실제 파일. 한 파일을 여러 항목이 쓰면 노드 경로는 파일#ID 다
        self.id, self.body, self.search, self.errs = path, '', '', []
        self.refs, self.deps = [], []   # [(경로, 절, 이유)]
        self.text = ''           # 연결을 찾을 본문(머리말·생성 구간·코드 블록을 뺀 것)
        self.cats = list(self.meta.get('categories') or [])


class Wiki:
    def __init__(self):
        try: cfg = json.loads(read('.pk-docs.json'))
        except OSError: cfg = {}
        except ValueError as e: raise SystemExit(f'✗ .pk-docs.json 형식 오류: {e}')
        w = cfg.get('wiki')
        if not w or not w.get('docs'): raise SystemExit('✗ .pk-docs.json 에 "wiki": {"docs": ["docs/"]} 칸이 없다 — references/wiki.md 의 도입 절차를 볼 것')
        self.cfg, self.errs, self.warns = w, [], []
        self.archive, self.history = list(cfg.get('archive') or []), set(w.get('history_roles') or [])
        self.roles = ROLES + list(w.get('roles') or [])
        self.split_hint = w.get('split_hint', 40)
        self.catfile = nfc(w.get('categories') or 'docs/categories.md')
        self.nodes, self.cats, self.catrep = {}, {}, {}
        self.anc, self.map_broken, self.own_pages = {}, set(), set()   # 앵커, 목록의 끊긴 관계, data 행의 페이지 파일
        self.setup = []      # 읽을 것을 못 찾은 설정 오류. 모든 명령이 먼저 알린다
        self.cat_ids = {}    # 기존 목록의 분류 ID → 이름
        self.maps = [dict(m) if isinstance(m, dict) else {'file': m} for m in w.get('maps') or []]
        self.load_categories()
        self.load_topics()
        self.load_docs(cfg)
        self.load_data()
        self.load_pages(cfg)
        self.load_maps()
        self.resolve()

    # ---- 읽기 ----
    def load_categories(self):
        if not os.path.isfile(os.path.join(ROOT, self.catfile)):
            if self.cfg.get('categories'): self.errs.append(f'분류표가 없다 — {self.catfile}')
            return
        self.cats, self.catrep, errs = read_categories(self.catfile)
        self.errs += errs + category_errors(self.cats, self.catfile)

    def load_topics(self):
        """기존 연결 목록의 분류를 읽는다. {ID: {name|label, desc|scope}} 모양"""
        for m in self.maps:
            f = nfc(m['file'])
            try:
                m['_d'] = json.loads(read(f))
                topics = json.loads(read(m['topics'])) if m.get('topics') else m['_d'].get('topics') or {}
                for k, v in topics.items():
                    name = nfc(str(v.get('name') or v.get('label') or k)); self.cat_ids[k] = name
                    self.cats.setdefault(name, ([], v.get('desc') or v.get('scope') or ''))
            except (OSError, ValueError, AttributeError, TypeError) as e:
                self.setup.append(f'연결 목록을 읽지 못했다 — {f}' + (f' · {m["topics"]}' if m.get('topics') else '') + f': {type(e).__name__} {e}'); m.setdefault('_d', {})

    def load_maps(self):
        """기존 연결 목록의 문서와 관계. 문서는 nodes|docs, 관계는 문서 안의 links 나 따로 둔 edges"""
        self.listed, strays = [], []
        for m in self.maps:
            f, d = nfc(m['file']), m['_d']
            if not d: continue
            rows = d.get('nodes') or d.get('docs') or [] if isinstance(d, dict) else []
            if not rows: self.setup.append(f'연결 목록에서 문서를 하나도 찾지 못했다 — {f} (nodes 나 docs 목록이 있어야 한다)'); continue
            ids, edges, seen, titles = {}, [], set(), []
            paths = Counter(nfc(str(r.get('path') or r.get('id') or '')) for r in rows)
            for r in rows:
                p = nfc(str(r.get('path') or r.get('id') or ''))
                if not p: self.errs.append(f'{f}: path 가 없는 항목 — {str(r)[:60]}'); continue
                if not self.exists(p): self.errs.append(f'{f}: 목록에 있는 파일이 없다 — {p}')
                key, md = str(r.get('id') or p), p.lower().endswith('.md')
                if key in ids or (p in seen and (md or not r.get('id'))): self.errs.append(f'{f}: 두 번 등록했다 — {key if key in ids else p}'); continue
                seen.add(p); real = p
                if paths[p] > 1 and not md: p = f'{p}#{key}'   # 한 파일을 쓰는 여러 화면은 따로 둔다
                n = self.nodes.get(p)
                if n is None: n = self.nodes[p] = self.doc_node(self.all.get(p, p), p) if md and (p in self.all or os.path.isfile(os.path.join(ROOT, p))) else Node(p, 'file')
                if n.joined: self.errs.append(f'{p}: 역할·분류가 문서 머리말과 {f} 두 곳에 있다 — 한 곳만 둔다')
                if md and m.get('titles', True) and r.get('title'):
                    now = next((l.strip() for l in n.body.splitlines() if l.strip()), '') if r.get('title_source') == 'first_line' else n.title
                    if now != str(r['title']): titles.append(p)
                first, n.map, n.file = n.map is None, f, real
                if first: n.role, n.scope = r.get('role'), r.get('scope') or ''; n.title = str(r.get('title') or n.title); n.id = str(r.get('id') or p)
                n.cats += [c for c in (self.cat_ids.get(x, x) for x in r.get('topics') or r.get('categories') or []) if c not in n.cats]
                ids[key] = p
                edges += [(p, l) for l in r.get('links') or []]
            edges += [(ids.get(str(e.get('from')), nfc(str(e.get('from')))), e) for e in d.get('edges') or []]
            out = [x['prefix'] if isinstance(x, dict) else x for x in d.get('exclude') or [] if not isinstance(x, dict) or x.get('prefix')]
            self.listed.append((f, m.get('partial'), out))
            note = (self.errs if m.get('strict') else self.warns).append   # strict 면 아래 경고도 오류
            if titles: note(f'{f}: 목록의 제목이 문서 제목과 다른 것 {len(titles)}개 — {", ".join(titles[:3])}')
            blank = [f'{a} → {e.get("to")}' for a, e in edges if not str(e.get('why') or e.get('reason') or '').strip()]
            if blank: note(f'{f}: 이유가 빈 관계 {len(blank)}개 — {blank[0]}')
            empty = [(k, [str(r.get('path') or r.get('id')) for r in rows if not any(r.get(x) for x in k.split('·'))]) for k in ('role', 'scope', 'topics·categories')]
            for k, xs in empty:
                if xs: note(f'{f}: {k.split("·")[0]} 가 빈 항목 {len(xs)}개 — {", ".join(xs[:3])}')
            reg = {nfc(str(r.get('path') or r.get('id') or '')) for r in rows}
            if not m.get('partial'): strays.append((note, reg))
            bad = {}
            known = set(d.get('roles') or [])
            odd = [f'{r.get("path")} "{r["role"]}"' for r in rows if known and r.get('role') and r['role'] not in known]
            if odd: self.errs.append(f'{f}: roles 에 정의하지 않은 역할 {len(odd)}개 — {", ".join(odd[:3])}')
            loose = sorted(x for x in self.all for g in m.get('inventory') or [] if x.count('/') == g.count('/') and fnmatch.fnmatchcase(x, nfc(g)) and x not in reg and x not in (f, nfc(m.get('topics') or ''))
                           and not any(x.startswith(nfc(o)) for o in out))
            if loose: self.errs.append(f'{f}: inventory 에 맞는데 목록에 없는 파일 {len(loose)}개 — {", ".join(loose[:5])}')
            for src, e in edges:
                to, kind = str(e.get('to') or ''), KINDS.get(e.get('kind') or e.get('type'))
                n = self.nodes.get(src)
                if n is None or not to or kind is None:
                    why = '등록하지 않은 문서에서 나감' if n is None else '대상이 없음' if not to else f'모르는 관계 "{e.get("kind") or e.get("type")}"'
                    bad.setdefault(why, []).append(f'{src} → {to}'); continue
                t = ids.get(to) or self.page_at(to) or nfc(to)
                why = e.get('why') or e.get('reason') or ''
                if e.get('when'): why += f' (볼 때: {e["when"]})'
                if kind == '어긋남': why = '아직 안 풀린 어긋남: ' + why
                path, a = (t, None) if t in self.nodes else rc.split_ref(t)
                if not self.exists(path): bad.setdefault('대상 파일이 없음', []).append(f'{src} → {path}'); self.map_broken.add((src, path))
                (n.deps if kind == '의존' else n.refs).append((path, a, why))
            for why, xs in bad.items(): self.errs.append(f'{f}: 읽지 못한 관계 {len(xs)}개({why}) — {xs[0]}')

        reg = set().union(*(x for _, x in strays), self.own_pages) if strays and len(strays) == len(self.listed) else None
        miss = [] if reg is None else sorted({f'{n.path} → {p}' for n in self.nodes.values() if n.kind == 'data' for p, _, _ in n.deps if p not in reg and p not in self.nodes and self.exists(p)})
        if miss: strays[0][0](f'웹 목록의 근거가 연결 목록에 없다 {len(miss)}개 — {", ".join(miss[:3])}')
        if self.listed and not any(x[1] for x in self.listed):   # 목록이 전체 문서를 담는다고 본다. 일부만이면 partial
            skip = list(self.cfg.get('exclude') or []) + [self.catfile]; pre = tuple(nfc(x) for _, _, xs in self.listed for x in xs)
            miss = [f for f in self.all if f.lower().endswith('.md') and self.under(f, self.cfg['docs']) and not self.under(f, skip) and not f.startswith(pre or ('\0',))
                    and not (f in self.nodes and (self.nodes[f].map or self.nodes[f].joined))]
            if miss: self.errs.append(f'연결 목록에 등록하지 않은 문서 {len(miss)}개 — {", ".join(miss[:5])}' + (f' 외 {len(miss) - 5}개' if len(miss) > 5 else '') + f' (목록: {", ".join(x[0] for x in self.listed)})')

    def file_text(self, p):
        """등록한 파일의 글. 글자 파일이 아니거나 너무 크면 None"""
        full = os.path.join(ROOT, self.all.get(p, p))
        try:
            if os.path.isdir(full) or os.path.getsize(full) > 20e6: return None
            with open(full, 'rb') as fh: b = fh.read()
            return None if b'\0' in b[:4096] else b.decode('utf-8-sig')
        except (OSError, UnicodeDecodeError): return None

    def page_at(self, url):
        """/records/<슬러그>/ → 그 페이지 노드의 경로"""
        m = re.fullmatch(re.escape(rc.PREFIX) + r'([^/]+)/', url) if url.startswith('/') else None
        return rc.page_path(m.group(1)) if m else None

    def ancestors(self, c): return ancestors(self.cats, c)

    def files(self):
        try: out = rc.git('ls-files', '-z', '-co', '--exclude-standard').split('\0')
        except SystemExit:   # Git 저장소가 아님
            out = [os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, '/') for d, _, fs in os.walk(ROOT) for f in fs]
        return sorted({f for f in out if f and os.path.isfile(os.path.join(ROOT, f))})

    def strip_generated(self, body, errs):
        """설정 generated 의 구간을 비운다. 줄 번호는 보존한다"""
        for s, e in self.cfg.get('generated') or []:
            at = body.find(s)
            while at >= 0:
                end = body.find(e, at + len(s))
                if end < 0: errs.append(f'생성 구간의 끝 표시가 없다 — {s}'); break
                end += len(e)
                body = body[:at] + '\n' * body.count('\n', at, end) + body[end:]
                at = body.find(s, at)
        return body

    def doc_node(self, raw, f, entry=False):
        meta, body, errs = front(read(raw))
        gen = []
        text = '' if self.under(f, self.cfg.get('exclude') or []) else self.strip_generated(body, gen)
        self.errs += [f'{f}: {x}' for x in gen]
        left = next((m for m in GEN.finditer(text) if re.search(re.escape(m.group(1) + ':end') if m.group(1) else re.escape(f'[{m.group(2)}-end]'), text[m.end():])), None)
        if left: self.unmarked.append((f, left.group(0).strip()))
        n = Node(f, 'entry' if entry else 'doc', title_of(prose(body), meta), meta)
        n.body, n.text, n.search = body, prose(text, True), text
        if not entry and ('role' in meta or any(c in self.cats for c in n.cats)):
            n.joined, n.errs = True, errs
            n.id = nfc(meta.get('id') or os.path.basename(f)[:-3])
        else: n.cats, n.role = [], None   # 다른 도구가 쓰는 머리말은 건드리지 않는다
        return n

    @staticmethod
    def under(f, xs):
        xs = [os.path.normpath(nfc(x)).replace(os.sep, '/') for x in xs]
        return any(x == '.' or f == x or f.startswith(x + '/') for x in xs)

    def load_docs(self, cfg):
        entry = {nfc(x) for x in cfg.get('always_read') or []}
        skip = list(self.cfg.get('exclude') or []) + list(cfg.get('archive') or [])
        self.all = {nfc(x): x for x in self.files()}   # NFC 이름 → 실제 이름
        self.unmarked = []   # 생성 구간처럼 보이는데 설정에 없는 것
        md = [(x, nfc(x)) for x in self.files() if x.lower().endswith('.md')]
        for d in self.cfg['docs']:
            if not any(self.under(f, [d]) for _, f in md):
                self.setup.append(f'docs 에 적은 "{d}" 에서 .md 문서를 하나도 찾지 못했다' + ('' if os.path.exists(os.path.join(ROOT, d)) else ' (없는 경로)'))
        for raw, f in md:
            if f == self.catfile: continue
            if f not in entry and (not self.under(f, self.cfg['docs']) or self.under(f, skip)): continue
            self.nodes[f] = self.doc_node(raw, f, f in entry)
        if md and not self.setup and not any(n.kind == 'doc' for n in self.nodes.values()) and not self.maps:
            self.setup.append('읽은 문서가 0개다 — docs 와 exclude·archive 를 볼 것')

    def load_data(self):
        """데이터의 행마다 노드 하나. 경로는 파일#ID"""
        for d in self.cfg.get('data') or []:
            f = nfc(d['file'])
            try:
                if f.lower().endswith('.csv'):
                    with open(os.path.join(ROOT, f), encoding='utf-8-sig', newline='') as fh: rows = list(csv.DictReader(fh))
                else:
                    rows = json.loads(read(f))
                    if isinstance(rows, dict): rows = rows[d['list']] if 'list' in d else [dict(v, **{d.get('id', 'id'): k}) for k, v in rows.items()]
                for r in rows:
                    key = str(r[d.get('id', 'id')])
                    cs = r.get(d.get('categories', 'categories')) or []
                    if isinstance(cs, str): cs = [c.strip() for c in re.split('[,;]', cs) if c.strip()]
                    cs = [self.cat_ids.get(c, c) for c in cs]
                    n = Node(f'{f}#{key}', 'data', str(r.get(d.get('title', 'title')) or key), {'categories': cs})
                    n.id, n.joined, n.body = key, True, json.dumps(r, ensure_ascii=False)
                    n.search = n.body
                    if d.get('page'): self.own_pages.add(nfc(d['page'].replace('{id}', key)))
                    for x in r.get(d['sources']) or [] if d.get('sources') else ():   # 이 행이 근거로 쓰는 파일
                        n.deps.append(rc.split_ref(x['path'] if isinstance(x, dict) else str(x)) + ('근거',))
                    for x in r.get(d['related']) or [] if d.get('related') else ():
                        to, why = (x.get(d.get('id', 'id')) or x.get('id'), x.get('reason') or x.get('why') or '') if isinstance(x, dict) else (x, '')
                        n.refs.append((f'{f}#{to}', None, why))
                    if n.path in self.nodes: self.errs.append(f'{f}: ID "{key}" 가 두 번 있다')
                    self.nodes[n.path] = n
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as e: self.errs.append(f'{f}: 데이터를 읽지 못함 — {type(e).__name__} {e}')

    def load_pages(self, cfg):
        self.pages = {}
        if not cfg.get('records'): return
        if not os.path.isdir(rc.REC): self.errs.append(f'기록 페이지 폴더가 없다 — {rc.RECORDS_DIR}'); return
        self.pages = dict(rc.pages())
        for slug, meta in self.pages.items():
            if not meta or '_error' in meta: continue   # 형식은 records-check.py check 가 본다
            n = Node(rc.page_path(slug), 'page', meta.get('title', slug))
            n.cats = [self.cat_ids[c] for c in meta.get('topics') or [] if c in self.cat_ids]
            n.id = rc.PREFIX + slug + '/'
            n.deps = [rc.split_ref(s) + ('근거',) for s in meta.get('sources', [])]
            for r in meta.get('related_records') or []:
                s, why = (r.get('slug') or '', r.get('reason', '')) if isinstance(r, dict) else (str(r), '')
                n.refs.append((rc.page_path(s.strip('/')), None, why))
            self.nodes[n.path] = n

    def resolve(self):
        self.names = {}   # ID·별칭·제목 → 경로들
        for n in self.nodes.values():
            for k in {n.id, n.title, *map(nfc, n.meta.get('aliases') or [])}: self.names.setdefault(k, []).append(n.path)
        for n in self.nodes.values():
            if n.kind not in ('doc', 'entry'): continue
            if self.cfg.get('code_paths', True):
                for m in CODE.finditer(n.text):
                    t = self.code_target(n.path, m.group(1))
                    if t and (t[0] != n.path): n.refs.append(t + ('코드 표기',))
            for m in LINK.finditer(CODE.sub('', n.text)):
                t = rel_target(n.path, m.group(1))
                if t and (t[0] != n.path or t[1]): n.refs.append(t + ('',))
            if self.cfg.get('wikilinks'):
                for m in re.finditer(r'\[\[([^\]|#]+)(?:#([^\]|]+))?(?:\|[^\]]*)?\]\]', CODE.sub('', n.text)):
                    hit = self.names.get(nfc(m.group(1).strip()))
                    n.refs.append((hit[0] if hit else f'[[{m.group(1)}]]', rc.slugify(m.group(2)) if m.group(2) else None, ''))
            if not n.joined: continue
            for d in n.meta.get('depends_on') or []:
                target, _, why = (x.strip() for x in d.partition('|'))
                t = rel_target(n.path, target)
                if t and not os.path.exists(os.path.join(ROOT, t[0])):   # 경로가 아니면 ID·데이터 행
                    name, _, frag = target.partition('#')
                    if nfc(name) in self.names: t = (self.names[nfc(name)][0], rc.slugify(frag) if frag else None)
                if t is None: n.errs.append(f'depends_on 은 저장소 안만 가리킨다 — {target}'); continue
                if t[0] == n.path: n.errs.append('자기 자신에 의존한다'); continue
                if not why: self.warns.append(f'{n.path}: depends_on "{target}" 에 이유가 없다 (경로 | 이유)')
                if t[1] is None and '#' in target and t[0] in {nfc(x['file']) for x in self.cfg.get('data') or []}:
                    t = (f'{t[0]}#{target.partition("#")[2]}', None)
                n.deps.append(t + (why,))
        self.back = {}   # 경로 → [(연결한 노드, 종류, 절, 이유)]
        for n in self.nodes.values():
            for kind, edges in (('의존', n.deps), ('참고', n.refs)):
                for p, a, why in edges:
                    item = (n.path, kind, a, why)
                    if p != n.path and item not in self.back.setdefault(p, []): self.back[p].append(item)

        self.dirs = [p for p in self.back if p.endswith('/')]

    def code_target(self, base, lit):
        """`경로` 표기 → (저장소 경로, 절). 실제 있는 파일·폴더와 정확히 같을 때만. 폴더는 / 가 든 것만(낱말과 섞이지 않게)"""
        lit = nfc(lit.strip())
        if not re.search(r'[./]', lit) or re.match(r'[a-z][a-z0-9+.-]*:', lit, re.I) or lit.startswith('/') or '\\' in lit: return None
        lit, a = rc.split_ref(re.sub(r':\d+(?:-\d+)?$', '', lit))
        for p in (os.path.join(os.path.dirname(base), lit), lit):
            p = os.path.normpath(p).replace(os.sep, '/')
            if p in self.all: return p, a if a is None or a in self.anchors(p) else None
            if '/' in lit and p not in ('.', '..') and not p.startswith('../') and os.path.isdir(os.path.join(ROOT, p)): return p + '/', None
        if '/' not in lit:   # 파일 이름만 적은 것은 저장소에 하나뿐일 때만
            if not hasattr(self, 'base'):
                self.base = {}
                for f in self.all: self.base.setdefault(f.split('/')[-1], []).append(f)
            same = self.base.get(lit) or []
            if len(same) == 1: return same[0], None
        return None

    # ---- 도움 ----
    def inbound(self, p, loose=False):
        """p 를 가리키는 연결. p 가 든 폴더를 링크·의존으로 가리킨 것도 포함한다.
        `폴더/` 표기는 위치 설명일 때가 많아, loose 일 때 바로 위 폴더만 넣는다"""
        up = [(d, x) for d in self.dirs if p != d and p.startswith(d) for x in self.back[d] if x[0] != p]
        n = self.nodes.get(p)
        own = self.back.get(p, []) + (self.back.get(n.file, []) if n is not None and n.file != p else [])
        return own + [x for d, x in up if x[3] != '코드 표기' or (loose and '/' not in p[len(d):].rstrip('/'))]

    def exists(self, p): return p in self.nodes or p in self.all or os.path.exists(os.path.join(ROOT, p))

    def anchors(self, p):
        """그 문서의 앵커들. 문서의 <a id>도 인정한다"""
        if p in self.anc: return self.anc[p]
        t = self.nodes[p].body if p in self.nodes else read(self.all.get(p, p))
        self.anc[p] = set(rc.sections(t)) | {rc.slugify(x) for x in re.findall(r'<a\s+(?:name|id)="([^"]+)"', t)}
        return self.anc[p]

    def mentions(self, p):
        """연결은 아니지만 본문(명령·코드 블록 포함)에 이 경로가 적힌 문서"""
        p = self.nodes[p].file if p in self.nodes else p
        at = re.compile(r'(?<![\w./-])(?:\./)?' + re.escape(p) + r'(?![\w-]|\.\w)')
        known = {x[0] for x in self.inbound(p, True)}
        return sorted(n.path for n in self.nodes.values() if n.kind in ('doc', 'entry') and n.path != p and n.path not in known and p in nfc(n.search) and at.search(nfc(n.search)))

    def old(self, p):
        """지난 기록인가 — 설정 history_roles 의 역할이거나 보관 폴더 안"""
        n = self.nodes.get(p)
        return (n is not None and n.role in self.history) or self.under(p, self.archive)

    def label(self, p):
        n = self.nodes.get(p)
        if n is None: return p
        tag = {'entry': '세션마다 읽는 문서', 'page': '기록 페이지', 'data': '데이터'}.get(n.kind) or n.role or '미분류'
        extra = f' · {n.meta["status"]}' if n.joined and n.meta.get('status') else ''
        return f'{p}  ({n.title} · {tag}{extra})'

    def members(self, c): return sorted((n for n in self.nodes.values() if c in n.cats), key=lambda n: n.path)

    def lookup(self, q):
        q = nfc(q); p = nfc(os.path.normpath(q)).replace(os.sep, '/')
        if q in self.nodes: return [q]
        if p in self.nodes: return [p]
        if q in self.names: return self.names[q]
        views = [n.path for n in self.nodes.values() if n.file == p and n.path != p]
        if views: return views
        return [p] if self.inbound(p) or os.path.exists(os.path.join(ROOT, p)) else []

    # ---- 검사 ----
    def check(self):
        errs, warns = self.setup + self.errs, list(self.warns)
        data_err = lambda p: '#' in p and p.split('#')[0] in {nfc(x['file']) for x in self.cfg.get('data') or []}
        for c, (ps, _) in self.cats.items():
            for p in ps:
                over = [q for q in ps if q != p and p in self.ancestors(q)]
                if over: errs.append(f'{self.catfile}: "{c}" 의 상위 "{p}" 는 "{over[0]}" 의 조상이라 중복이다')
        for c, p in self.catrep.items():
            if not self.exists(p): errs.append(f'{self.catfile}: "{c}" 의 대표 문서가 없다 — {p}')
        ids, legacy_broken = {}, 0
        for n in self.nodes.values():
            e = [f'{n.path}: {x}' for x in n.errs]
            if n.kind == 'doc' and n.joined:
                role = n.meta.get('role')
                if not role: e.append(f'{n.path}: role 이 없다')
                elif role not in self.roles: e.append(f'{n.path}: 모르는 역할 "{role}" (쓸 수 있는 것: {", ".join(self.roles)})')
                if not n.cats: e.append(f'{n.path}: categories 가 없다')
                if n.meta.get('asof') and not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])(T.+)?', n.meta['asof']): e.append(f'{n.path}: asof 는 YYYY-MM-DD — {n.meta["asof"]}')
                if n.meta.get('publish', 'false') not in ('true', 'false'): e.append(f'{n.path}: publish 는 true 또는 false')
                for k in {n.id, *map(nfc, n.meta.get('aliases') or [])}: ids.setdefault(k, []).append(n.path)
            if n.kind == 'data' and n.cats and not self.cats:
                e.append(f'{n.path.split("#")[0]}: data 행에 분류가 있는데 분류표({self.catfile})가 없다 — 분류표를 만들거나 이 data 설정의 categories 를 없는 칸 이름으로 둔다')
            for c in n.cats if self.cats or n.kind != 'data' else ():
                if c not in self.cats: e.append(f'{n.path}: 분류표에 없는 분류 "{c}"'); continue
                low = [o for o in n.cats if o != c and c in self.ancestors(o)]
                if low and self.catrep.get(c) != n.path: e.append(f'{n.path}: "{low[0]}" 에 속하므로 상위 "{c}" 를 뺀다(그 분류의 대표 문서만 예외)')
            broken = []
            for p, a, _ in ([] if n.kind == 'page' else n.deps + n.refs):
                if data_err(p):
                    if p not in self.nodes: broken.append(f'{n.path}: 없는 데이터 행 — {p}')
                elif (n.path, p) in self.map_broken: continue   # 목록 쪽 오류로 이미 알렸다
                elif not self.exists(p): broken.append(f'{n.path}: 끊긴 연결 — {p}')
                elif a and p.lower().endswith('.md') and a not in self.anchors(p): broken.append(f'{n.path}: 없는 절 — {p}#{a}')
                t = self.nodes.get(p)
                if n.joined and n.meta.get('publish') == 'true' and t is not None and t.kind in ('doc', 'entry') and t.meta.get('publish') != 'true' and (p, a, '') in n.refs:
                    e.append(f'{n.path}: 게시 문서가 비공개 문서로 링크한다 — {p}')
            if n.joined or n.kind in ('entry', 'file'): e += broken
            else: legacy_broken += len(broken)
            errs += list(dict.fromkeys(e))
        for k, ps in ids.items():
            if len(ps) > 1: errs.append(f'ID·별칭 "{k}" 가 겹친다: {", ".join(ps)}')
        docs = [n for n in self.nodes.values() if n.kind == 'doc']
        orphan = [n.path for n in docs if not n.cats and not self.inbound(n.path)]
        if orphan: warns.append(f'고아 문서 {len(orphan)}개(들어오는 연결도 분류도 없음): {", ".join(orphan[:5])}' + (f' 외 {len(orphan) - 5}개' if len(orphan) > 5 else ''))
        if self.unmarked: warns.append(f'자동 생성 구간으로 보이는 곳이 문서 {len(self.unmarked)}개에 있다: {self.unmarked[0][0]} "{self.unmarked[0][1]}" — 생성된 것이면 설정 generated 에 시작·끝 글을 적어 그 안의 연결을 뺀다')
        if legacy_broken: warns.append(f'역할·분류를 머리말에 적지 않은 문서의 끊긴 연결 {legacy_broken}개 → python3 tools/pk_docs.py links')
        kids = {p for ps, _ in self.cats.values() for p in ps}
        for c in self.cats:
            k = len(self.members(c))
            if self.split_hint and k > self.split_hint and c not in self.cat_ids.values(): warns.append(f'분류 "{c}" 에 직접 속한 것이 {k}개 — 서로 다른 대상(사람·물건·거래처 등)이 여럿 올 수 있는데 빠진 구분이 없는지 본다. 한 대상의 기록이 많은 것뿐이면 그대로 둔다')
            if not k and c not in kids and c not in self.cat_ids.values(): warns.append(f'빈 분류 "{c}"')
        return list(dict.fromkeys(errs)), warns

    def summary(self):
        docs = [n for n in self.nodes.values() if n.kind == 'doc']; j = sum(bool(n.joined or n.map) for n in docs)
        m = sum(bool(n.map) for n in self.nodes.values())
        return f'문서 {len(docs)}개(분류됨 {j}, 미분류 {len(docs) - j})' + (f' · 기존 연결 목록에서 읽은 것 {m}개' if m else '') + f' · 분류 {len(self.cats)}개' + \
               (f' · 데이터 행 {sum(n.kind == "data" for n in self.nodes.values())}개' if self.cfg.get('data') else '') + \
               (f' · 기록 페이지 {len(self.pages)}개' if self.pages else '')


# ---- 명령 ----

def cmd_check(w, args):
    errs, warns = w.check()
    for x in warns: print('△ ' + x)
    for x in errs: print('✗ ' + x)
    print(('✗ 오류 %d개 — ' % len(errs) if errs else '✓ 구조 오류 없음 — ') + w.summary())
    if not errs: print('  구조가 맞다는 뜻이며 내용이 맞다는 보증은 아니다')
    return 1 if errs else 0


def cmd_affected(w, args):
    ch = rc.parse_scope(args)
    own = {w.catfile, '.pk-docs.json', *(nfc(x) for m in w.maps for x in (m['file'], m.get('topics')) if x)}   # 연결을 적는 파일 자체
    print(f'[비교 범위] {ch.label}')
    if not ch.files: print('바뀐 파일 없음'); return 0
    hits = {}
    data = {nfc(x['file']) for x in w.cfg.get('data') or []}
    fof = lambda p: w.nodes[p].file if p in w.nodes else p
    used = {p.split('#')[0] if p.split('#')[0] in data else fof(p) for p in w.back}   # 누군가 연결한 경로
    for n in w.nodes.values():
        if n.kind == 'page': continue
        for p, a, why in n.deps:
            f = p.split('#')[0] if p.split('#')[0] in data else fof(p)
            for c in ([x for x in ch.files if x.startswith(f)] if f.endswith('/') else [f] if f in ch.files and ch.touches(f, a) else []):
                hits.setdefault(n.path, []).append(f'의존: {c}{"#" + a if a else ""}' + (f' — {why}' if why else ''))
    direct, _ = rc.page_hits(ch, list(w.pages.items()))
    for s, why in direct.items(): hits.setdefault(rc.page_path(s), []).extend(why)
    queue = deque(p for p in hits if fof(p) not in ch.files)   # 이미 고친 문서에서는 실제로 바뀐 절만 따라갔다
    while queue:
        p = queue.popleft()
        rev = w.inbound(p)
        for src, kind, a, why in rev:
            if kind != '의존' or src in hits: continue
            hits[src] = [f'간접: 위 후보 {p}{"#" + a if a else ""} 를 거침' + (f' — {why}' if why else '')]
            if fof(src) not in ch.files: queue.append(src)
    for slug in w.pages:   # 바뀐 줄에 페이지 주소가 적힌 경우
        at = re.compile(r'(?<![\w./-])' + re.escape(rc.PREFIX + slug) + '/')
        for f in sorted(ch.files):
            if w.under(f, [rc.RECORDS_DIR]) or not any(at.search(l) for l in ch.lines(f)): continue
            hits.setdefault(rc.page_path(slug), []).append(f'바뀐 줄에 이 페이지 주소가 있음: {f}')
    for p, why in hits.items():
        print(f'■ {w.label(p)}' + ('  [이번에 고침]' if fof(p) in ch.files else ''))
        for x in dict.fromkeys(why): print('   -', x)
    print(f'\n→ 위 {len(hits)}개를 열어 실제 영향을 판단할 것' if hits else '의존 관계로 걸리는 문서를 찾지 못했다 — 의존으로 적어 둔 것만 찾으므로, 영향이 없다는 뜻은 아니다')
    if not any(n.deps for n in w.nodes.values()): print('△ 이 저장소에는 의존 관계가 하나도 적혀 있지 않아 이 명령으로는 영향을 찾을 수 없다. 아래 참고 연결과 검색(find)으로 볼 것')
    def refs(f):   # 이유를 적은 연결, 본문 링크, `경로` 표기 순서
        rank = {}
        for s, k, _, why in w.inbound(f):
            if k == '참고' and s not in hits and s not in ch.files: rank[s] = min(rank.get(s, 9), {'': 1, '코드 표기': 2}.get(why, 0))
        return sorted(rank, key=lambda s: (rank[s], s))
    ref = [(f, refs(f)) for f in sorted(ch.files)]
    ref = [(f, s) for f, s in ref if s]
    if ref:
        print('\n○ 바뀐 파일을 참고로 링크한 문서(제목·범위가 여전히 맞는지):')
        for f, s in ref[:20]:   # 지금 쓰는 문서를 먼저. 지난 기록과 세션마다 읽는 문서는 개수만
            e = [x for x in s if x in w.nodes and w.nodes[x].kind == 'entry']; o = [x for x in s if x not in e and w.old(x)]
            now = [x for x in s if x not in e and x not in o]
            tail = [f'외 {len(now) - 10}개'] * (len(now) > 10) + [f'지난 기록 {len(o)}개'] * bool(o) + [f'세션마다 읽는 문서 {len(e)}개'] * bool(e)
            print(f'   - {f} ← ' + ' · '.join([', '.join(now[:10])] * bool(now) + tail))
        if len(ref) > 20: print(f'   … 외 {len(ref) - 20}개 파일')
        print('   (모두 보려면 show <파일>)')
    quiet = lambda f: f in own or (f in w.nodes and w.nodes[f].kind in ('entry', 'page'))
    un = sorted(f for f in ch.files if not quiet(f) and f not in used and not w.inbound(f))
    if un:
        print(f'\n○ 어느 문서도 연결하지 않은 변경 파일 {len(un)}개 — 후보가 없다고 영향이 없는 것은 아님. 대상명·값·조건으로 검색할 것:')
        for f in un[:20]:
            k = len(w.mentions(f)); print('   -', f + (f'  (본문에 이름이 나오는 문서 {k}개 → show)' if k else ''))
        if len(un) > 20: print(f'   … 외 {len(un) - 20}개')
    cats = sorted({c for f in ch.files if f in w.nodes for c in w.nodes[f].cats})
    if cats: print('\n○ 바뀐 문서의 분류(관계는 아니고 더 볼 곳): ' + ', '.join(f'{c}({len(w.members(c))})' for c in cats) + ' → category <분류>')
    return 0


def cmd_find(w, args):
    if not args: print('쓰는 법: find 말 [말...]'); return 2
    qs, out = [nfc(a).lower() for a in args], []
    views, unread, files = set(), [], []
    for n in w.nodes.values():
        if n.kind == 'file' and n.file not in views:   # 목록에 등록한 데이터·코드의 본문. 결과에는 경로만 나온다
            views.add(n.file); text = w.file_text(n.file)
            if text is None: unread.append(n.file)
            elif n.file == n.path: n.search = text
            elif all(q in nfc(text).lower() for q in qs): files.append((0, 0, 0, 0, n.file))
        top = ' '.join([n.title, n.id, *n.cats, n.scope, *(n.meta.get('aliases') or [])]).lower(); body = nfc(n.search).lower()
        if all(q in top or q in body or q in n.path.lower() for q in qs):
            (files if n.kind == 'file' else out).append((w.old(n.path), -sum(q in n.title.lower() for q in qs), -sum(q in top for q in qs), -sum(body.count(q) for q in qs), n.path))
    for *_, p in sorted(out)[:20]:
        print(w.label(p) + (f'  [{", ".join(w.nodes[p].cats)}]' if p in w.nodes and w.nodes[p].cats else ''))
    if len(out) > 20: print(f'… 외 {len(out) - 20}개 — 말을 더 넣어 좁힐 것')
    if not out: print('찾은 문서 없음')
    code = re.compile(r'\.(?:m?[jt]sx?|cjs|py|sh|ps1|cmd|html?|css|sql|go|rs|java|kt|swift|rb|php|c|h|cpp)$', re.I)
    files = list(dict.fromkeys(x[-1] for x in sorted(files, key=lambda x: (bool(code.search(x[-1].split('#')[0])), x))))   # 데이터 먼저, 코드는 뒤
    if files:   # 문서에 밀려 잘리지 않게 따로 보인다
        print(f'○ 목록에 등록한 데이터·코드 파일 {len(files)}개에도 있다:')
        for p in files[:10]: print('   - ' + w.label(p))
        if len(files) > 10: print(f'   … 외 {len(files) - 10}개')
    rest = sorted(f for f in w.all if f.lower().endswith('.md') and f not in w.nodes and f != w.catfile)   # 보관·제외·위키 밖
    more = [f for f in rest if all(q in f.lower() or q in nfc(read(w.all[f])).lower() for q in qs)]
    if more: print(f'○ 위에 넣지 않은 보관·제외·범위 밖 문서 {len(more)}개에도 있다(지난 내용일 수 있음): {", ".join(more[:5])}' + (f' 외 {len(more) - 5}개' if len(more) > 5 else ''))
    elif rest: print(f'(보관·제외·범위 밖 .md {len(rest)}개에는 없음)')
    if unread: print(f'○ 본문을 읽지 못한 등록 파일 {len(unread)}개(글자 파일이 아니거나 20MB 초과): {", ".join(unread[:5])}')
    return 0 if out or more or files else 1


def cmd_show(w, args):
    found = w.lookup(' '.join(args)) if args else []
    if not found: print('그런 문서가 없다 — find 로 찾을 것' if args else '쓰는 법: show 문서'); return 1
    if len(found) > 1: print('여럿이 맞는다:'); [print(' ', w.label(p)) for p in found]; return 1
    p = found[0]; n = w.nodes.get(p)
    print(w.label(p) if n else f'파일: {p}' + ('' if os.path.exists(os.path.join(ROOT, p)) else '  (없는 파일)'))
    if n and n.kind == 'doc':
        print('  ID', n.id, *([f'· 기준 {n.meta["asof"]}'] if n.meta.get('asof') else []), *(['· 게시'] if n.meta.get('publish') == 'true' else []))
    if n and n.scope: print('  범위:', n.scope)
    if n and n.cats: print('  분류:', ', '.join(n.cats))
    for name, edges in (('의존하는 것', n.deps), ('참고로 링크한 것', n.refs)) if n else ():
        if edges: print(f'  {name}:')
        for t, a, why in dict.fromkeys(edges): print(f'   → {w.label(t)}' + (f' #{a}' if a else '') + (f' — {why}' if why else ''))
    back = w.inbound(p, True)
    print('  역참조:' if back else '  역참조 없음')
    for s, kind, a, why in sorted(back, key=lambda x: (x[1] != '의존', x[0])):
        print(f'   ← [{kind}] {w.label(s)}' + (f' #{a}' if a else '') + (f' — {why}' if why else ''))
    say = w.mentions(p)
    if say: print(f'  본문 언급(연결은 아님) {len(say)}개: ' + ', '.join(say[:10]) + (f' 외 {len(say) - 10}개' if len(say) > 10 else ''))
    return 0


def cmd_category(w, args):
    kids = {}
    for c, (ps, _) in w.cats.items():
        for p in ps: kids.setdefault(p, []).append(c)
    if args:
        c = nfc(' '.join(args))
        if c not in w.cats: print(f'분류표에 없는 분류 "{c}"'); return 1
        ps, scope = w.cats[c]
        print(f'분류: {c}' + (f'  (상위: {", ".join(ps)})' if ps else '')); print('  범위:', scope or '(적지 않음)')
        if c in w.catrep: print('  대표 문서:', w.label(w.catrep[c]))
        if kids.get(c): print('  하위 분류:', ', '.join(f'{k}({len(w.members(k))})' for k in kids[c]))
        for n in w.members(c): print('  -', w.label(n.path) + (f' — {n.scope[:100]}' if n.scope else ''))
        return 0
    if not w.cats: print(f'분류표({w.catfile})가 비었다'); return 1
    seen = set()
    def tree(c, d, path):
        again = c in seen; seen.add(c)
        print('  ' * d + f'{c} ({len(w.members(c))})' + ('  ↑위에 나옴' if again and kids.get(c) else ''))
        if not again:
            for k in kids.get(c, []):
                if k not in path: tree(k, d + 1, path | {c})
    for c, (ps, _) in w.cats.items():
        if not ps: tree(c, 0, {c})
    un = [n for n in w.nodes.values() if n.kind == 'doc' and not n.cats]
    if un: print(f'(미분류 문서 {len(un)}개)')
    return 0


def main():
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding='utf-8', errors='replace')
        except AttributeError: pass
    a = sys.argv[1:]
    fn = {'check': cmd_check, 'affected': cmd_affected, 'find': cmd_find, 'show': cmd_show, 'category': cmd_category}.get(a[0] if a else '')
    if fn is None: print(__doc__); return 2
    w = Wiki()
    if fn is not cmd_check:
        for x in w.setup: print('✗ 설정: ' + x + ' — 아래 결과는 그만큼 빠져 있다')
    return fn(w, a[1:])


if __name__ == '__main__': sys.exit(main())
