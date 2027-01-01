#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docs-as-wiki 문서 점검 (pk_docs.py) — 규칙 v2.1

각 프로젝트 저장소의 tools/pk_docs.py 로 복사해 쓴다. 프로젝트에서 고치지 않는다
(새 판은 docs-as-wiki 스킬의 scripts/pk_docs.py 에서 통째로 바꾼다).
파이썬 3.6 이상 표준 라이브러리만 쓴다. 맥·Windows·리눅스.

  python3 tools/pk_docs.py            시작할 때·커밋 전: 세션마다 읽는 문서의 크기·증감·경고
                                      먼저 원격을 확인해, 안전할 때만 새 커밋을 받아 온다(git pull 을 대신한다). 저장 안 된
                                      변경이 있거나 갈라졌으면 받지 않고 알린다. 받지 않으려면 check --no-pull,
                                      늘 끄려면 .pk-docs.json 에 "pull": false
  python3 tools/pk_docs.py hook       커밋 훅이 부른다: 이번 커밋(staged)의 증감·날짜 제목·중복
  python3 tools/pk_docs.py install    이 저장소·이 기기에 커밋 훅을 넣는다(있는 훅은 덮어쓰지 않음)
  python3 tools/pk_docs.py init --read 파일... --status 파일... --archive 폴더/...
                                      설정(.pk-docs.json)을 만들고 기준 시점을 지금 커밋으로 잡는다
  python3 tools/pk_docs.py move [start --branch 이름 --by 누구 | next "할 일" | wait | done [--own "까닭"]]
                                      새 구조(내부 문서·웹 기록 위키)로 바꾸는 일의 상태를 보거나 적는다. 상태는 .pk-docs.json 의
                                      structure 칸에 있어 어느 AI든 같은 것을 본다. 절차는 스킬의 references/move.md
  python3 tools/pk_docs.py baseline   기준 시점을 지금 커밋으로 다시 잡는다
  python3 tools/pk_docs.py rules [--write 파일]
                                      정해진 규칙 블록을 출력하거나 파일에 넣는다(있으면 교체, 없으면 끝에 추가)
  python3 tools/pk_docs.py status-template   상태 문서의 빈 칸 모양을 출력한다
  python3 tools/pk_docs.py links [경로...]    끊긴 상대 링크·없는 앵커를 찾는다
  python3 <스킬>/scripts/pk_docs.py sync [--write]
                                      스킬 경로에서 돌린다: 저장소 tools/ 의 사본(pk_docs.py, records-check.py, pk_wiki.py)을
                                      스킬 판과 비교하고, --write 면 새 판으로 바꾼다(옛 records-check.py 의 상수는
                                      .pk-docs.json 의 records 칸으로 옮긴다. 템플릿 밖 수정이 있으면 바꾸지 않고 알린다).
                                      .pk-docs.json 에 wiki 칸이 있으면 위키에 필요한 스크립트가 없을 때 새로 넣는다

경고는 판단할 거리를 알려 줄 뿐이다. 한도는 두지 않으며 커밋을 막지 않는다.
"""
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from datetime import date

VERSION = "2.1"           # 규칙 블록 판
TOOL_VERSION = "3.0.0"    # 스크립트 판(docs-as-wiki 스킬 판). sync 가 사본의 새·옛 판을 가른다
TOOLS = ("pk_docs.py", "records-check.py", "pk_wiki.py", "pk_web.py")   # 저장소 tools/ 에 복사해 쓰는 스크립트. 프로젝트에서 고치지 않는다
RECORDS_REL = "tools/records-check.py"
WIKI_REL = "tools/pk_wiki.py"
WEB_REL = "tools/pk_web.py"
GUIDES = ("CLAUDE.md", "AGENTS.md", "GEMINI.md")   # AI마다 저절로 읽는 지침 파일(Claude Code, Codex·Antigravity, Gemini 계열)
# 설정을 파일 안 상수로 고치던 옛 records-check.py 템플릿(상수 줄을 뺀 본문의 sha256 앞 16자리). 이와 같으면 안전하게 옮긴다
LEGACY_RECORDS = {"5fa816464cd5ac01": "v0.1~v2.2", "d4a9adc87e3319d8": "v2.3.0"}
CONFIG = ".pk-docs.json"
GEN = 1                   # 프로젝트가 맞춰야 할 구조의 세대. 1 = 주제마다 자리 하나인 내부 문서 위키와 웹 위키
SKILL_URL = "https://github.com/tsusaikang/docs-as-wiki"            # 스킬을 받는 공개 주소. 정해지면 채운다. 비어 있으면 받으라고 안내하지 않는다
BRANCH = "docs/wiki"      # 전환 브랜치. 이미 다른 일에 쓰는 이름이면 docs/wiki-2 처럼 뒤에 붙인다
STALE_HOURS = 24          # 전환이 이만큼 멈춰 있으면 다음 세션이 이어받는다
HOOK_MARK = "docs-as-wiki pk_docs hook"
SCRIPT_REL = "tools/pk_docs.py"

RULES = """<!-- docs-as-wiki 규칙 v2.1 시작: 이 블록은 고쳐 쓰지 않는다. 바꿀 때는 새 판으로 통째로 바꾼다 -->
## 문서 쓰기 규칙 (docs-as-wiki 규칙 v2.1)
세션마다 읽는 문서(이 지침, 지금 상태, 열린 항목)에는 지금 하는 일에 필요한 것만 둔다.
지난 경과, 끝난 일의 상세, 특정 작업의 긴 절차는 보관 문서에 두고 여기에는 위치만 적는다.
점검 명령: `python3 tools/pk_docs.py` (python3가 없으면 `py -3` 또는 `python`으로 같은 파일을 돌린다)
1. 시작할 때 점검 명령을 돌려 읽을 문서와 크기, 보관 위치를 본다. 경고가 있으면 일을 시작하기 전에 그 부분부터 고친다.
2. 세션마다 읽는 문서에 적기 전에 그 내용이 무엇인지 가른다.
   - 이미 적힌 내용이 바뀐 것 → 그 문장을 고친다. 옛 내용을 두고 덧붙이지 않는다.
   - 새로 정해진 것(결정, 기준, 열린 항목) → 그 주제의 자리 한 곳에 적고, 다른 문서에는 링크만 둔다.
   - 한 일의 경과, 확인 과정, 끝난 항목의 상세 → 여기에 적지 않는다. 커밋 메시지에 적고,
     나중에 찾아볼 내용만 보관 문서에 적는다.
3. 상태 문서에 날짜나 세션 이름의 절을 만들지 않는다. 「지금 상태 / 열린 항목 / 다음 시작점 /
   계속 유효한 결정」 칸을 고쳐 쓰고, 끝난 항목은 지운다. 인수인계를 쓴다는 것은 이 칸을 고친다는 뜻이다.
4. Git이나 스크립트가 아는 값(해시, 건수, 커밋 목록)은 옮겨 적지 않는다.
5. 확인은 종류에 맞게 한다. 스크립트로 판정되는 것은 스크립트로 하고, 배포 뒤에는 배포된 곳에서만
   알 수 있는 것만 본다. 독립 검토는 사실·수치가 바뀐 묶음에 한 번 한다.
6. 사용자가 정한 규칙에서 누가·언제·무엇을 반드시 해야 하는지가 달라지는 수정은, 고치기 전에
   옛 문장과 새 문장을 나란히 보여 주고 승인을 받는다.
7. 커밋 전에 점검 명령을 다시 돌린다(커밋 훅이 설치돼 있으면 커밋할 때 저절로 돈다). 늘었으면 경과가
   쌓인 것은 옮기고, 범위가 넓어져 늘어난 것은 사용자에게 한 줄로 알린다.
8. 확인·조회만 부탁받았더라도 프로젝트와 관련된 새 사실(받은 회신, 확인한 결과, 바뀐 상태)을 확인했으면
   정본과 영향을 받는 문서·웹 기록에 적고 한 줄로 알린다. 출처와 확인 범위를 붙이고, 직접 확인하지 않은 것을
   확인한 것처럼 쓰지 않는다. 답장·신청·결제처럼 바깥으로 나가는 후속 행동만 따로 지시를 받는다.
   「조회만」「고치지 마」라고 했거나 잘못 온 내용으로 보이면 적지 않는다.
<!-- docs-as-wiki 규칙 v2.1 끝 -->
"""

STATUS_TEMPLATE = """# <주제> 지금 상태
<!-- docs-as-wiki 상태 문서: 날짜나 세션 이름의 절을 만들지 않는다. 아래 칸을 고쳐 쓴다. 경과는 커밋 메시지로 -->

## 지금 상태
어디까지 왔는지, 진행 중인 일과 막힌 것. 지금 일을 이어가는 데 필요한 지난 사정도 여기에 현재형으로.

## 열린 항목
- 남은 일, 답·확인 대기. 끝나면 지운다. 상세가 길면 주제 문서로 링크.

## 다음 시작점
다음 세션이 처음 할 일과 먼저 읽을 곳.

## 계속 유효한 결정
- 결정과 이유 한 줄, 근거 링크. 바뀌면 그 줄을 고친다.

## 찾아볼 곳
- 보관 문서와 다른 AI·다른 기기의 작업 환경 메모가 어디 있는지 한 줄씩.
"""

STATUS_HEADINGS = ["지금 상태", "열린 항목", "다음 시작점", "계속 유효한 결정"]

BLOCK_RE = re.compile(
    r"<!-- (?:docs-as-wiki|project-knowledge) 규칙 v([0-9.]+) 시작.*?-->.*?<!-- (?:docs-as-wiki|project-knowledge) 규칙 v\1 끝 -->\n?",   # project-knowledge 는 이 스킬의 옛 이름
    re.S,
)
DATE_PAT = (
    r"(?:\d{4}\s*[-./년]\s*\d{1,2}\s*[-./월]\s*\d{1,2}"  # 2026-11-27, 2026.11.27, 2026년 11월 27
    r"|\d{1,2}\s*월\s*\d{1,2}\s*일"                     # 11월 27일
    r"|\d{2}\d{2}\d{2}(?:[_-]\d{4})?(?!\d)"             # 261127, 261127_1044
    r"|\d{1,2}/\d{1,2}(?!\d))"                           # 11/27
)
DATE_HEAD_RE = re.compile(
    r"^#{2,6}\s+(?:[\[(]?\s*)?(?:\d+[.)]\s+)?[\[(]?\s*" + DATE_PAT
)
SESSION_HEAD_RE = re.compile(r"^#{2,6}\s+.*(?:세션\s*#?\d+|\d+\s*(?:번째|차)\s*세션|session\s*#?\d+)", re.I)


# ---------------------------------------------------------------- 공통

def setup_stdout():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def git(args, root=None, check=True):
    p = subprocess.Popen(["git", "-c", "core.quotepath=false"] + args, cwd=root,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, err = p.communicate()
    if check and p.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), err.decode("utf-8", "replace").strip()))
    return out if p.returncode == 0 else None


def repo_root():
    out = git(["rev-parse", "--show-toplevel"], check=False)
    if out is None:
        return None
    return out.decode("utf-8").strip()


def norm_text(b):
    if b is None:
        return None
    if isinstance(b, bytes):
        b = b.decode("utf-8", "replace")
    if b.startswith("﻿"):
        b = b[1:]
    return b.replace("\r\n", "\n").replace("\r", "\n")


def nfc(s):
    return unicodedata.normalize("NFC", s)


def read_work(root, rel):
    p = os.path.join(root, rel)
    if not os.path.isfile(p):
        return None
    with io.open(p, "rb") as f:
        return norm_text(f.read())


def read_rev(root, rev, rel):
    out = git(["show", "%s:%s" % (rev, rel)], root, check=False)
    return norm_text(out)


def has_head(root):
    return git(["rev-parse", "--verify", "-q", "HEAD"], root, check=False) is not None


def load_config(root):
    p = os.path.join(root, CONFIG)
    if not os.path.isfile(p):
        return None
    with io.open(p, encoding="utf-8") as f:
        return json.load(f)


def save_config(root, cfg):
    with io.open(os.path.join(root, CONFIG), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")


def detect_read(root):
    found = [n for n in GUIDES if os.path.isfile(os.path.join(root, n))]
    for n in list(found):
        for imp in imports_of(read_work(root, n) or ""):
            if imp not in found and os.path.isfile(os.path.join(root, imp)):
                found.append(imp)
    return found


STATUS_NAME_RE = re.compile(r"(state|status|handover|handoff|인수인계|상태)", re.I)


def detect_status(root, read_files):
    """지침 파일이 링크하는 상태·인수인계 문서 후보(설정이 없을 때 진단용)."""
    found = []
    for rel in read_files:
        text = read_work(root, rel) or ""
        for m in re.finditer(r"\]\(([^)\s#]+\.md)(?:#[^)]*)?\)", text):
            tgt = os.path.normpath(os.path.join(os.path.dirname(rel), m.group(1))).replace(os.sep, "/")
            if STATUS_NAME_RE.search(os.path.basename(tgt)) and not re.search(r"archive|history|log|이력|보관|일지", tgt, re.I) \
                    and os.path.isfile(os.path.join(root, tgt)) and tgt not in found and tgt not in read_files:
                found.append(tgt)
    return found


def imports_of(text):
    """CLAUDE.md 같은 지침 파일의 '@경로' 불러오기 줄."""
    res = []
    for line in text.split("\n"):
        m = re.match(r"^@([^\s]+\.md)\s*$", line.strip())
        if m:
            res.append(m.group(1).lstrip("./"))
    return res


def fmt(n):
    return "{:,}".format(n)


def sgn(n):
    return ("+" if n > 0 else "") + fmt(n)


def date_heads(text):
    res = []
    in_code = False
    for i, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if DATE_HEAD_RE.match(line) or SESSION_HEAD_RE.match(line):
            res.append((i, line.strip()))
    return res


def rule_state(text):
    """규칙 블록 상태: (판, 정본과 같은지) 또는 None."""
    m = BLOCK_RE.search(text)
    if not m:
        return None
    ver = m.group(1)
    if ver != VERSION:
        return (ver, False)
    return (ver, m.group(0).rstrip("\n").replace("project-knowledge 규칙", "docs-as-wiki 규칙") == RULES.rstrip("\n"))   # 이름만 옛것이면 같은 블록이다


OLD_READONLY_RE = re.compile(r"읽기\s*전용.{0,40}(확대|넓히|넓혀|쓰기\s*(작업|절차)|실행하지)")


def conflicting_lines(text):
    """규칙 블록 밖에서 '읽기 전용 요청은 쓰기로 넓히지 않는다'류 옛 문장을 찾는다."""
    outside = BLOCK_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    return [(i, l) for i, l in enumerate(outside.split("\n"), 1) if OLD_READONLY_RE.search(l)]


def missing_status_heads(text):
    heads = set(h.strip() for h in re.findall(r"^#{2,3}\s+(.+?)\s*$", text, re.M))
    return [h for h in STATUS_HEADINGS if h not in heads]


def hooks_dir(root):
    out = git(["rev-parse", "--git-path", "hooks"], root)
    d = out.decode("utf-8").strip()
    return d if os.path.isabs(d) else os.path.join(root, d)


def hook_state(root):
    p = os.path.join(hooks_dir(root), "pre-commit")
    if not os.path.isfile(p):
        return "none", p
    with io.open(p, encoding="utf-8", errors="replace") as f:
        body = f.read()
    if HOOK_MARK in body or "pk_docs.py" in body:
        return "ours", p
    return "other", p


def short(s, n=40):
    s = s.strip()
    return s if len(s) <= n else s[: n - 1] + "…"


# ---------------------------------------------------------------- 시작 점검

def run_quiet(args, root, env, limit):
    """(종료 코드, 오류 글). 암호를 묻는 창이나 끊긴 네트워크에서 멈춰 있지 않게 시간을 둔다"""
    with tempfile.TemporaryFile() as f:
        p = subprocess.Popen(["git"] + args, cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=f)
        try:
            code = p.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            return 1, "%d초 안에 답이 없음" % limit
        f.seek(0)
        return code, f.read().decode("utf-8", "replace")


def can_lock(gitdir):
    """.git 에 잠금 파일을 만들고 지울 수 있는지. 못 하면 받다가 중간에 멈춘다(샌드박스, 지우기가 막힌 연결 폴더)"""
    p = os.path.join(gitdir, "pk-docs-probe")
    try:
        with open(p, "w"):
            pass
        os.remove(p)
        return True
    except OSError:
        return False


def pull_safely(root):
    """원격의 새 커밋을 안전할 때만 받아 온다. (요약 한 줄, 경고 목록, 바뀐 파일)을 돌려준다."""
    one = lambda a: (git(a, root, check=False) or b"").decode("utf-8", "replace").strip()
    try:
        cfg = load_config(root) or {}
    except ValueError:
        cfg = {}
    branch = one(["symbolic-ref", "--short", "-q", "HEAD"])
    if cfg.get("pull") is False or os.environ.get("CI") or not branch or not has_head(root):
        return None, [], []
    remote, ref = one(["config", "branch.%s.remote" % branch]), one(["config", "branch.%s.merge" % branch])
    known = bool(remote and ref)
    if not known:
        names = one(["remote"]).split()
        if not names:
            return None, [], []
        if len(names) > 1:
            return None, [("브랜치 %s 가 어느 원격을 따르는지 정해지지 않아 새 커밋이 있는지 보지 못했다" % branch,
                           "원격이 여럿이다. 어느 것인지 확인해 git branch --set-upstream-to=<원격>/%s" % branch)], []
        remote, ref = names[0], "refs/heads/" + branch
    if remote == "." or not ref.startswith("refs/heads/"):
        return None, [], []
    fail = "사용자에게 pull 을 부탁하지 않는다. 명령 실행 허용을 받을 수 있으면 받아 다시 돌리고, 안 되면 GitHub에 닿는 다른 길로 받은 뒤에도 안 될 때만 한 줄로 알린다"
    gitdir = one(["rev-parse", "--absolute-git-dir"])
    if not can_lock(gitdir):
        return None, [("이 환경에서는 .git 에 쓰거나 지울 수 없어 원격의 새 커밋을 받지 못했다(이 폴더가 최신인지 모른다)", fail)], []
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", LC_ALL="C")
    ssh = env.get("GIT_SSH_COMMAND") or one(["config", "core.sshCommand"]) or ("" if env.get("GIT_SSH") else "ssh")
    if ssh.split(" ")[0] == "ssh":
        env["GIT_SSH_COMMAND"] = ssh + " -o BatchMode=yes -o ConnectTimeout=10"
    up = "refs/remotes/%s/%s" % (remote, ref[len("refs/heads/"):])
    code, err = run_quiet(["fetch", "-q", "--no-recurse-submodules", remote, "+%s:%s" % (ref, up)], root, env, 60)
    if code:
        if "couldn't find remote ref" in err:
            return "원격에 아직 없는 브랜치(%s)" % branch, [], []
        last = re.sub(r"//[^/@\s]+@", "//", (err.strip().splitlines() or ["까닭 모름"])[0])
        return None, [("원격을 확인하지 못했다(이 폴더가 최신인지 모른다): " + short(last, 90), fail)], []
    ahead, behind = (int(x) for x in one(["rev-list", "--left-right", "--count", "HEAD...%s" % up]).split())
    name = up[len("refs/remotes/"):]
    if not behind:
        return "원격과 같음" if not ahead else "원격에 올리지 않은 커밋 %d개" % ahead, [], []
    if ahead:
        return None, [("%s 와 갈라졌다: 원격에만 %d개, 여기에만 %d개. 받지 않았다" % (name, behind, ahead),
                       "양쪽 커밋을 보고, 프로젝트 지침의 방법(없으면 git merge %s)으로 합친다. 충돌이 나면 내용을 보고 풀고, 판단이 안 서면 사용자에게 묻는다. force push 하지 않는다" % name)], []
    dirty = one(["status", "--porcelain", "--untracked-files=no"]).splitlines()
    busy = [x for x in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply") if os.path.exists(os.path.join(gitdir, x))]
    if dirty or busy:
        what = "진행 중인 병합·리베이스가" if busy else "커밋하지 않은 변경 %d개가" % len(dirty)
        return None, [("원격에 새 커밋 %d개가 있는데 %s 있어 받지 않았다" % (behind, what),
                       "누가 고치던 것인지 확인한다. 이어서 할 일이면 커밋한 뒤 합치고, 남의 것이면 그대로 두고 git merge --ff-only %s 를 해 본다(겹치는 파일이 있으면 Git이 스스로 멈춘다). 지우거나 되돌리지 않는다" % name)], []
    old = one(["rev-parse", "HEAD"])
    code, err = run_quiet(["merge", "--ff-only", "-q", up], root, env, 300)
    if code:
        return None, [("원격의 새 커밋 %d개를 받지 못했다: %s" % (behind, short((err.strip().splitlines() or [""])[0], 90)), "git status 로 상태를 보고 까닭을 푼 뒤 다시 돌린다")], []
    return "원격의 새 커밋 %d개를 받았다" % behind, [], nfc(one(["diff", "--name-only", old, "HEAD"])).splitlines()


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def iso_time(s):
    try:
        t = time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")
        off = int(s[19:22]) * 3600 + int(s[19] + s[22:24]) * 60
        import calendar
        return calendar.timegm(t) - off
    except (TypeError, ValueError, IndexError):
        return 0


SKILL_RE = re.compile(r"docs-as-wiki|project-knowledge|md-housekeeping|records-pages|markdown-organizer|project-records")


def adopted(root, cfg):
    """이 스킬을 도입한 흔적이 있는가: 설정 파일, 저장소의 스크립트 사본, 지침의 규칙 블록이나 스킬 이름(옛 이름 포함)."""
    return cfg is not None or any(os.path.isfile(os.path.join(root, "tools", n)) for n in TOOLS) or \
        any(SKILL_RE.search(read_work(root, f) or "") for f in detect_read(root))


def sibling(root, rel):
    """점검이 돌릴 스크립트. 스킬에서 돌면 스킬의 것을 쓴다(받아 온 저장소의 코드를 점검만으로 실행하지 않는다)."""
    here = os.path.dirname(os.path.abspath(__file__))
    p = os.path.join(here, os.path.basename(rel))
    return p if os.path.isfile(p) else os.path.join(root, rel)


def wiki_branch(root, net):
    """전환 브랜치(docs/wiki, docs/wiki-…)에 적힌 상태. 원래 브랜치에는 승인 전에 아무것도 적지 않으므로 여기서 찾는다."""
    one = lambda a: (git(a, root, check=False) or b"").decode("utf-8", "replace").strip()
    if net:
        for r in one(["remote"]).split()[:3]:
            run_quiet(["fetch", "-q", "--no-recurse-submodules", r, "+refs/heads/%s*:refs/remotes/%s/%s*" % (BRANCH, r, BRANCH)], root,
                      dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never"), 30)
    found = []
    for l in one(["for-each-ref", "--format=%(committerdate:unix) %(refname)", "refs/heads/%s*" % BRANCH, "refs/remotes/*/%s*" % BRANCH]).splitlines():
        when, ref = l.split(" ", 1)
        try:
            s = json.loads(read_rev(root, ref, CONFIG) or "{}").get("structure") or {}
        except ValueError:
            continue
        if s.get("state"):
            found.append((int(when), ref, s))
    return max(found, key=lambda x: x[0]) if found else None


def move_state(root, cfg, net=True):
    """(상태, 설명 줄들). 상태: done, none, here(이 브랜치에서 전환 중), busy(다른 세션이 하는 중), stale(멈춤), waiting(승인 대기)"""
    one = lambda a: (git(a, root, check=False) or b"").decode("utf-8", "replace").strip()
    s = (cfg or {}).get("structure") or {}
    head = one(["symbolic-ref", "--short", "-q", "HEAD"])
    if s.get("gen", 0) >= GEN and s.get("state") == "done":
        return "done", ["새 구조 (%s%s)" % ((s.get("at") or "?")[:10], ", 자체 구조" if s.get("own") else "")]
    if one(["config", "--get", "pk-docs.own"]):
        return "done", ["바꾸지 않기로 한 프로젝트(이 기기에만 적힘): " + one(["config", "--get", "pk-docs.own"])]
    if s.get("state") in ("working", "waiting") and s.get("branch") == head:
        return "here", ["이 브랜치에서 전환 중" + (" · 승인 대기" if s["state"] == "waiting" else ""), "다음 할 일: " + (s.get("next") or "references/move.md 의 순서대로")]
    found = wiki_branch(root, net)
    if not found:
        return "none", [("아직 새 구조로 바뀌지 않았다" if adopted(root, cfg) else "이 스킬을 아직 도입하지 않은 프로젝트다") + " → 이번 요청보다 먼저 바꾼다. 절차: docs-as-wiki 스킬의 references/move.md",
                        "누가 일부러 설계한 문서 구조가 있으면 바꾸지 않고 그 절차의 '따로 설계한 구조가 있는 프로젝트'를 따른다. 답만 하면 되는 질문과 「고치지 마」라는 요청은 먼저 처리한다",
                        "스킬이 없으면: " + ("%s 에서 받을 수 있다. 사용자에게 알리고 승인받아 설치한다. 설치하지 않으면 " % SKILL_URL if SKILL_URL else "") + "구조를 바꾸지 말고 지침과 tools/ 의 점검 명령만으로 지금 구조대로 일한다"]
    last, ref, s = found
    br = s.get("branch") or ref
    if s["state"] != "working":
        return "waiting", ["전환을 마치고 사용자 승인이나 반영을 기다린다(브랜치 %s) → 원래 요청은 지금 구조에서 그대로 하고, 끝에 승인이 남았다고 한 줄로 알린다" % br]
    hours = (time.time() - max(last, iso_time(s.get("at")))) / 3600.0
    who = "%s, 브랜치 %s, 마지막 움직임 %d시간 전" % (s.get("by") or "?", br, hours)
    if hours < STALE_HOURS:
        return "busy", ["다른 세션이 전환하는 중(%s) → 전환을 또 시작하지 않는다. 원래 요청은 지금 구조에서 그대로 한다" % who]
    return "stale", ["전환이 멈춰 있다(%s) → 이번 요청보다 먼저 그 브랜치의 복사본에서 이어받아 끝낸다: move start --by <나>" % who, "다음 할 일: " + (s.get("next") or "브랜치의 마지막 커밋을 본다")]


def cmd_move(root, args):
    cfg = load_config(root)
    if args.local and args.action == "done" and args.own:
        git(["config", "pk-docs.own", args.own], root)
        print("✓ 이 기기의 Git 설정에만 적었다. 저장소의 파일은 그대로다")
        return 0
    if cfg is None and args.action:
        print("✗ %s 이 없다. 전환 브랜치의 복사본에서 먼저 references/doc-check.md 대로 도입한다(init)" % CONFIG)
        return 1
    state, lines = move_state(root, cfg)
    s = dict((cfg or {}).get("structure") or {})
    head = (git(["symbolic-ref", "--short", "-q", "HEAD"], root, check=False) or b"").decode("utf-8").strip()
    act = args.action
    if not act:
        print("[구조] " + "\n  ".join(lines))
        return 0
    if act == "start":
        if not args.by or not head.startswith(BRANCH):
            print("✗ 시작하지 않는다: 전환 브랜치(%s)의 복사본에서 --by 를 적어 돌린다(지금 브랜치: %s). 예:\n  git worktree add -b %s ../<폴더>-wiki\n  그 폴더에서 move start --by 'Codex 7/3'" % (BRANCH, head or "없음", BRANCH))
            return 1
        if state in ("busy", "waiting", "done"):
            print("✗ 시작하지 않는다: " + lines[0])
            return 1
        s = {"gen": GEN, "state": "working", "branch": head, "by": args.by, "at": now_iso(), "next": s.get("next") or ""}
        todo = "이 브랜치에 커밋한다. 사용자가 승인하기 전에는 원래 브랜치에 아무것도 커밋하지 않는다. 이 브랜치의 push 는 프로젝트 지침이나 사용자가 push 를 맡긴 경우에만 한다"
    elif act == "next":
        if state != "here" or not args.text:
            print("✗ 전환 중일 때 남은 할 일을 적는다: move next \"할 일\"")
            return 1
        s.update(next=args.text, at=now_iso())
        todo = "이 브랜치에 커밋한다"
    elif act == "wait":
        if state != "here":
            print("✗ 전환 중이 아니다")
            return 1
        s.update(state="waiting", at=now_iso())
        todo = "이 브랜치에 커밋하고, 결과를 사용자에게 보여 승인받는다"
    else:
        bad = []
        if not args.own:
            if s.get("state") not in ("working", "waiting"):
                bad.append("전환을 시작한 기록이 없다. 이미 자체 구조를 갖춘 프로젝트면 --own \"확인한 것\" 을 적는다")
            if not cfg.get("wiki"):
                bad.append("내부 문서 위키 설정(wiki 칸)이 없다")
            elif os.path.isfile(os.path.join(root, WIKI_REL)):
                p = subprocess.Popen([sys.executable, "-B", os.path.join(root, WIKI_REL), "check"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                out = p.communicate()[0].decode("utf-8", "replace")
                if p.returncode:
                    bad.append("pk_wiki.py check 가 통과하지 않는다: " + short(([l for l in out.splitlines() if "✗" in l] or [out.strip()])[0], 90))
            else:
                bad.append("%s 가 없다(sync --write)" % WIKI_REL)
            rec = cfg.get("records") or {}
            if rec and os.path.isfile(os.path.join(root, rec.get("dir", "site/records"), "index.html")) and not cfg.get("web"):
                bad.append("웹 기록이 아직 위키가 아니다(web 칸 없음)")
        if bad:
            print("✗ 끝난 것으로 적지 않는다\n  " + "\n  ".join(bad))
            return 1
        s = {"gen": GEN, "state": "done", "at": now_iso()}
        if args.own:
            s["own"] = args.own
        todo = "사용자가 승인했으면 원래 브랜치에 합친다. 합쳐져야 끝난다" if not args.own else "커밋한다"
    cfg["structure"] = s
    save_config(root, cfg)
    print("✓ %s 에 적었다: %s\n  → %s" % (CONFIG, s["state"], todo))
    return 0


def cmd_check(root, args):
    pulled, warns, fresh = (None, [], []) if getattr(args, "no_pull", False) else pull_safely(root)
    cfg = load_config(root)
    moved, move_lines = move_state(root, cfg, net=not getattr(args, "no_pull", False) and (cfg or {}).get("pull") is not False and not os.environ.get("CI"))
    if cfg is None:
        files = detect_read(root)
        status_docs = detect_status(root, files)
        files = files + status_docs
        archive = []
        base = None
        warns.append(("설정 파일 %s 이 없다" % CONFIG,
                      "python3 %s init --read <세션마다 읽는 문서...> --status <상태 문서...> --archive <보관 폴더/>" % SCRIPT_REL))
    else:
        files = list(cfg.get("always_read", []))
        status_docs = list(cfg.get("status_docs", []))
        archive = list(cfg.get("archive", []))
        base = cfg.get("baseline") or None
        for extra in detect_read(root):
            if extra not in files:
                warns.append(("%s 는 세션마다 읽히는데 점검 목록에 없다" % extra,
                              "%s 의 always_read 에 넣는다" % CONFIG))
    head_ok = has_head(root)
    rows = []
    total = total_head = total_base = 0
    rules_found = None
    for rel in files:
        t = read_work(root, rel)
        if t is None:
            warns.append(("%s 가 없다" % rel, "파일 이름이 바뀌었으면 %s 를 고친다" % CONFIG))
            continue
        n = len(t)
        total += n
        if head_ok:
            h = read_rev(root, "HEAD", rel)
            total_head += len(h) if h is not None else 0
        if base and base.get("commit"):
            b = read_rev(root, base["commit"], rel)
            total_base += len(b) if b is not None else 0
        note = ""
        rs = rule_state(t)
        if rs:
            rules_found = rs
            note = "규칙 v%s 블록 %s" % (rs[0], ("있음(옛 이름 project-knowledge)" if "project-knowledge 규칙 v" in t else "있음") if rs[1] else ("(옛 판)" if rs[0] != VERSION else "이 정본과 다름"))
        rows.append((n, rel, note))
        for i, line in conflicting_lines(t):
            warns.append(('%s %d행: 규칙 8번(확인한 사실은 기록)과 어긋나는 옛 문장 "%s"' % (rel, i, short(line, 40)),
                          "지운다. 사용자 지시로 적힌 문장이면 사용자에게 묻는다"))
        dh = date_heads(t)
        if dh:
            listed = ", ".join('%d행 "%s"' % (i, short(l)) for i, l in dh[:3])
            more = " 외 %d개" % (len(dh) - 3) if len(dh) > 3 else ""
            warns.append(("%s: 날짜·세션 제목 %d개 (%s%s)" % (rel, len(dh), listed, more),
                          "칸(지금 상태/열린 항목/다음 시작점/계속 유효한 결정)으로 옮기고 원문은 보관 위치로"))
        if rel in status_docs:
            miss = missing_status_heads(t)
            if miss:
                warns.append(("%s: 상태 문서 칸이 없다: %s" % (rel, ", ".join(miss)),
                              "python3 %s status-template 의 모양으로 고친다" % SCRIPT_REL))
    if rules_found is None:
        warns.append(("세션마다 읽는 문서에 규칙 블록이 없다",
                      "python3 %s rules --write <지침 파일>" % SCRIPT_REL))
    elif rules_found[0] != VERSION:
        warns.append(("규칙 블록이 옛 판(v%s)이다" % rules_found[0],
                      "%s 를 docs-as-wiki 스킬의 scripts/pk_docs.py 새 판으로 바꾼 뒤 python3 %s rules --write <지침 파일>" % (SCRIPT_REL, SCRIPT_REL)))
    elif not rules_found[1]:
        warns.append(("규칙 블록 글자가 정본과 다르다(누가 고쳐 썼다)",
                      "python3 %s rules --write <지침 파일> 로 되돌린다. 바꿀 까닭이 있으면 사용자에게 묻는다" % SCRIPT_REL))
    for w in tool_copy_warnings(root):
        warns.append(w)
    wiki = wiki_line(root, cfg, warns)
    web = web_line(root, cfg, warns)
    hs, hp = hook_state(root)
    if hs == "none":
        warns.append(("이 기기에 커밋 훅이 없다", "python3 %s install" % SCRIPT_REL))
    elif hs == "other":
        warns.append(("pre-commit 훅이 따로 있어 점검이 연결돼 있지 않다",
                      "python3 %s install 이 알려 주는 한 줄을 그 훅에 넣을지 사용자에게 묻는다" % SCRIPT_REL))

    label = "세션마다 읽는 문서" if cfg is not None else "세션마다 읽는 문서 후보(설정이 없어 지침과 지침이 링크한 상태 문서로 추정)"
    if pulled:
        print("[원격] " + pulled)
        again = [f for f in fresh if f in files or os.path.basename(f) in GUIDES]
        if again:
            print("  → 방금 바뀐 문서를 다시 읽는다: " + ", ".join(again))
    print("[구조] " + ("! " if moved in ("none", "stale") else "") + "\n  ".join(move_lines))
    print("[문서 점검] %s %d개, %s자" % (label, len(rows), fmt(total)))
    for n, rel, note in sorted(rows, key=lambda r: -r[0]):
        print("  %9s  %s%s" % (fmt(n), rel, ("   " + note) if note else ""))
    parts = []
    if base and base.get("commit"):
        parts.append("기준(%s) 대비 %s" % (base.get("date") or base["commit"][:7], sgn(total - total_base)))
    if head_ok:
        parts.append("직전 커밋 대비 %s" % sgn(total - total_head))
    if parts:
        print("  " + " · ".join(parts))
    if archive:
        print("  보관 위치: " + ", ".join(archive))
    if wiki:
        print("  위키: %s  (찾기: python3 %s find <말>)" % (wiki, WIKI_REL))
    if web:
        print("  웹 위키: %s  (정본 찾기: python3 %s list)" % (web, WEB_REL))
    if warns:
        for w, todo in warns:
            print("! " + w)
            print("  → " + todo)
    else:
        print("  경고 없음")
    return 0


# ---------------------------------------------------------------- 훅(이번 커밋)

def staged_files(root):
    out = git(["diff", "--cached", "--name-status", "-z", "-M"], root)
    items = out.decode("utf-8", "replace").split("\0")
    res = []
    i = 0
    while i < len(items) and items[i]:
        st = items[i]
        if st[0] in "RC":
            res.append((st[0], items[i + 1], items[i + 2]))
            i += 3
        else:
            res.append((st[0], items[i + 1], items[i + 1]))
            i += 2
    return res


def norm_line(l):
    l = l.strip()
    l = re.sub(r"^(?:[-*+>]\s+|\d+[.)]\s+|#{1,6}\s+|\|)+", "", l)
    l = re.sub(r"[\s|*`_]+", " ", l).strip()
    return l


def added_lines(old, new):
    """새 판에만 있는 줄(행 번호와 함께). 간단한 다중집합 비교."""
    from collections import Counter
    oc = Counter((old or "").split("\n"))
    res = []
    for i, l in enumerate(new.split("\n"), 1):
        if oc[l] > 0:
            oc[l] -= 1
        else:
            res.append((i, l))
    return res


def cmd_hook(root, args):
    cfg = load_config(root)
    if cfg is None:
        print("[문서 점검] %s 이 없어 건너뜀 → python3 %s init" % (CONFIG, SCRIPT_REL))
        return 0
    files = list(cfg.get("always_read", []))
    status_docs = set(cfg.get("status_docs", []))
    head_ok = has_head(root)
    staged = staged_files(root)
    changed = {}
    for st, old, new in staged:
        if st == "D":
            changed[old] = (old, None)
        else:
            changed[nfc(new)] = (old, new)
    warns = []
    deltas = []
    total = 0
    staged_text = {}
    for rel in files:
        t = norm_text(git(["show", ":%s" % rel], root, check=False))
        staged_text[rel] = t
        total += len(t) if t is not None else 0
    for rel in files:
        if rel not in changed:
            continue
        oldp, newp = changed[rel]
        o = read_rev(root, "HEAD", oldp) if head_ok else None
        n = staged_text.get(rel)
        d = (len(n) if n else 0) - (len(o) if o else 0)
        if d:
            deltas.append((rel, d))
        if n is None:
            continue
        old_heads = set(l for _, l in date_heads(o or ""))
        new_heads = [(i, l) for i, l in date_heads(n) if l not in old_heads]
        if new_heads:
            warns.append(("%s에 날짜·세션 제목이 새로 생김: %s" % (rel, ", ".join('%d행 "%s"' % (i, short(l)) for i, l in new_heads[:3])),
                          "경과는 커밋 메시지에, 바뀐 상태는 칸을 고쳐 쓴다"))
        if rel in status_docs:
            miss = missing_status_heads(n)
            if miss and (o is None or len(missing_status_heads(o)) < len(miss)):
                warns.append(("%s에서 상태 칸이 빠짐: %s" % (rel, ", ".join(miss)), "칸 이름을 되살린다"))
        ro = rule_state(o or "")
        rn = rule_state(n)
        if ro and (rn is None):
            warns.append(("%s에서 규칙 블록이 사라짐" % rel, "python3 %s rules --write %s" % (SCRIPT_REL, rel)))
        elif rn and not rn[1] and rn[0] == VERSION:
            warns.append(("%s의 규칙 블록 글자를 고쳤다" % rel,
                          "규칙 블록은 고쳐 쓰지 않는다. 바꿀 까닭이 있으면 사용자에게 옛·새 문장을 보여 주고 묻는다"))

    # 같은 문장을 두 곳에 새로 쓴 것
    md_changed = [k for k, v in changed.items() if v[1] and k.lower().endswith(".md")]
    seen = {}
    for rel in md_changed:
        oldp, newp = changed[rel]
        n = staged_text.get(rel)
        if n is None:
            n = norm_text(git(["show", ":%s" % newp], root, check=False)) or ""
        o = read_rev(root, "HEAD", oldp) if head_ok else ""
        for i, l in added_lines(o, n):
            k = norm_line(l)
            if len(k) < 25:
                continue
            seen.setdefault(k, []).append((rel, i))
    dup = []
    for k, locs in seen.items():
        rels = sorted(set(r for r, _ in locs))
        if len(rels) >= 2 and any(r in files for r in rels):
            dup.append((k, locs))
    # 세션마다 읽는 문서에 새로 넣은 줄이 다른 세션마다 읽는 문서에 이미 있는 것
    for rel in files:
        if rel not in changed or staged_text.get(rel) is None:
            continue
        others = set()
        for r2 in files:
            if r2 != rel and staged_text.get(r2):
                others |= set(norm_line(x) for x in staged_text[r2].split("\n"))
        o = read_rev(root, "HEAD", changed[rel][0]) if head_ok else ""
        for i, l in added_lines(o, staged_text[rel]):
            k = norm_line(l)
            if len(k) >= 25 and k in others and k not in [d[0] for d in dup]:
                other = [r2 for r2 in files if r2 != rel and staged_text.get(r2) and k in set(norm_line(x) for x in staged_text[r2].split("\n"))]
                dup.append((k, [(rel, i)] + [(r, 0) for r in other]))
    if dup:
        k, locs = dup[0]
        where = ", ".join("%s%s" % (r, (" %d행" % i) if i else "") for r, i in locs[:3])
        more = " 외 %d건" % (len(dup) - 1) if len(dup) > 1 else ""
        warns.append(('같은 문장을 두 문서에 씀: %s "%s"%s' % (where, short(k, 30), more),
                      "한 곳에만 두고 다른 곳은 링크로"))

    dsum = sum(d for _, d in deltas)
    detail = " (" + ", ".join("%s %s" % (r, sgn(d)) for r, d in sorted(deltas, key=lambda x: -abs(x[1]))[:3]) + ")" if deltas else ""
    head = "[문서 점검] 이번 커밋: 세션마다 읽는 문서 %s자%s · 합계 %s자" % (sgn(dsum), detail, fmt(total))
    if not warns:
        print(head + " · 경고 없음")
    else:
        print(head)
        for w, todo in warns:
            print("! " + w)
            print("  → " + todo)
    if dsum > 0:
        print("  늘어난 것이 범위가 넓어진 탓이면 사용자에게 한 줄로 알리고, 경과가 쌓인 것이면 보관 위치로 옮긴다")
    return 0


# ---------------------------------------------------------------- 설치·설정

HOOK_BODY = """#!/bin/sh
# %s — 커밋을 막지 않는다. 지우려면 이 파일을 지운다.
root=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0
f="$root/%s"
[ -f "$f" ] || exit 0
for py in python3 "py -3" python; do
  if $py -c "import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)" >/dev/null 2>&1; then
    $py "$f" hook || echo "[문서 점검] 점검 스크립트 오류 — 커밋은 그대로 진행됨"
    exit 0
  fi
done
echo "[문서 점검] 파이썬 3을 찾지 못해 건너뜀 — 커밋은 그대로 진행됨"
exit 0
""" % (HOOK_MARK, SCRIPT_REL)

HOOK_LINE = 'python3 "$(git rev-parse --show-toplevel)/%s" hook || true' % SCRIPT_REL


def cmd_install(root, args):
    state, path = hook_state(root)
    if state == "other":
        print("[문서 점검] pre-commit 훅이 이미 있어 건드리지 않았다: %s" % path)
        print("  점검을 연결하려면 그 훅의 마지막 exit 앞에 이 한 줄을 넣는다(사용자에게 먼저 묻는다):")
        print("  " + HOOK_LINE)
        return 2
    d = os.path.dirname(path)
    if not os.path.isdir(d):
        os.makedirs(d)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(HOOK_BODY)
    try:
        os.chmod(path, 0o755)
    except Exception:
        pass
    print("[문서 점검] 커밋 훅을 %s: %s" % ("새로 고쳤다" if state == "ours" else "넣었다", path))
    return 0


def cmd_init(root, args):
    if load_config(root) is not None and not args.force:
        print("[문서 점검] %s 이 이미 있다. 덮어쓰려면 --force" % CONFIG)
        return 1
    read = args.read or detect_read(root)
    for s in args.status or []:
        if s not in read:
            read.append(s)
    old = load_config(root) or {}
    cfg = {
        "rules_version": VERSION,
        "always_read": read,
        "status_docs": args.status or [],
        "archive": args.archive or [],
        "baseline": baseline_value(root),
    }
    for k, v in old.items():
        cfg.setdefault(k, v)   # records, wiki 처럼 init 이 만들지 않는 칸은 --force 로도 지우지 않는다
    save_config(root, cfg)
    print("[문서 점검] %s 을 만들었다. 세션마다 읽는 문서: %s" % (CONFIG, ", ".join(read) or "(없음)"))
    return 0


def baseline_value(root):
    if not has_head(root):
        return None
    h = git(["rev-parse", "--short", "HEAD"], root).decode().strip()
    return {"commit": h, "date": date.today().isoformat()}


def cmd_baseline(root, args):
    cfg = load_config(root)
    if cfg is None:
        print("[문서 점검] %s 이 없다 → init" % CONFIG)
        return 1
    cfg["baseline"] = baseline_value(root)
    save_config(root, cfg)
    print("[문서 점검] 기준 시점: %s" % (cfg["baseline"] or "(커밋 없음)"))
    return 0


def cmd_rules(root, args):
    if not args.write:
        sys.stdout.write(RULES)
        return 0
    p = os.path.join(root or ".", args.write)
    text = read_work(root or ".", args.write) or ""
    if BLOCK_RE.search(text):
        new = BLOCK_RE.sub(lambda m: RULES, text, count=1)
        how = "교체"
    else:
        new = text.rstrip("\n") + ("\n\n" if text.strip() else "") + RULES
        how = "끝에 추가"
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)
    print("[문서 점검] %s: 규칙 v%s 블록 %s" % (args.write, VERSION, how))
    return 0


def cmd_status_template(root, args):
    sys.stdout.write(STATUS_TEMPLATE)
    return 0


# ---------------------------------------------------------------- 링크

def slug(h):
    h = re.sub(r"[`*_~\[\]()<>]", "", h.strip().lower())
    h = re.sub(r"[^\w\- ]", "", h, flags=re.U)
    return h.replace(" ", "-")


def anchors_of(text):
    res = set()
    counts = {}
    for m in re.finditer(r"^#{1,6}\s+(.+?)\s*#*\s*$", text, re.M):
        s = slug(m.group(1))
        c = counts.get(s, 0)
        res.add(s if c == 0 else "%s-%d" % (s, c))
        counts[s] = c + 1
    for m in re.finditer(r'<a\s+(?:name|id)="([^"]+)"', text):
        res.add(m.group(1))
    return res


def cmd_links(root, args):
    try:
        from urllib.parse import unquote
    except ImportError:
        from urllib import unquote
    allf = [nfc(x) for x in git(["ls-files", "-z"], root).decode("utf-8", "replace").split("\0") if x]
    tracked = set(allf)
    tracked_dirs = set()
    for f in allf:
        d = os.path.dirname(f)
        while d and d not in tracked_dirs:
            tracked_dirs.add(d)
            d = os.path.dirname(d)
    targets = [f for f in allf if f.lower().endswith(".md")]
    if args.paths:
        pre = tuple(nfc(p.rstrip("/")) for p in args.paths)
        targets = [t for t in targets if t == pre or t.startswith(pre)]
    bad = []
    cache = {}
    for rel in targets:
        text = read_work(root, rel)
        if text is None:
            continue
        in_code = False
        for i, line in enumerate(text.split("\n"), 1):
            if line.lstrip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for m in re.finditer(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", line):
                url = m.group(1).strip("<>")
                if re.match(r"^[a-z][a-z0-9+.-]*:", url, re.I) or url.startswith("//"):
                    continue
                path, _, frag = url.partition("#")
                path = unquote(path)
                if path:
                    if path.startswith("/"):
                        tgt = path.lstrip("/")
                    else:
                        tgt = os.path.normpath(os.path.join(os.path.dirname(rel), path)).replace(os.sep, "/")
                else:
                    tgt = rel
                tgt = nfc(tgt)
                full = os.path.join(root, tgt)
                if not os.path.exists(full):
                    bad.append((rel, i, url, "없는 파일"))
                    continue
                if tgt not in tracked and tgt.rstrip("/") not in tracked_dirs:
                    bad.append((rel, i, url, "이 기기에만 있고 Git에 없음"))
                    continue
                if frag and not re.match(r"^L\d+(-L\d+)?$", frag) and tgt.lower().endswith(".md") and os.path.isfile(full):
                    if tgt not in cache:
                        cache[tgt] = anchors_of(read_work(root, tgt) or "")
                    if unquote(frag).lower() not in cache[tgt]:
                        bad.append((rel, i, url, "없는 앵커"))
    if not bad:
        print("[링크 점검] md %d개, 끊긴 링크 없음" % len(targets))
        return 0
    from collections import Counter
    kinds = Counter(w for _, _, _, w in bad)
    print("[링크 점검] md %d개, 끊긴 링크 %d개 (%s)" % (len(targets), len(bad),
          ", ".join("%s %d" % (k, n) for k, n in kinds.most_common())))
    if args.all:
        for rel, i, url, why in bad:
            print("  %s:%d  %s  (%s)" % (rel, i, url, why))
    else:
        per = Counter(rel for rel, _, _, _ in bad)
        for rel, n in per.most_common(10):
            print("  %5d  %s" % (n, rel))
        if len(per) > 10:
            print("  … 파일 %d개 더. 한 줄씩 보려면 links --all [경로]" % (len(per) - 10))
    return 1


# ---------------------------------------------------------------- 스크립트 사본

def ver_tuple(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return ()


def tool_version(text):
    m = re.search(r'^TOOL_VERSION\s*=\s*["\']([\d.]+)["\']', text or "", re.M)
    return m.group(1) if m else None


def tool_copy_warnings(root):
    """저장소에 있는 다른 스크립트 사본이 이 pk_docs.py 와 판이 다르거나 옛 방식이면 경고."""
    res = []
    here = os.path.normcase(os.path.realpath(os.path.dirname(os.path.abspath(__file__))))
    inside = here == os.path.normcase(os.path.realpath(os.path.join(root, "tools")))
    for rel in (RECORDS_REL, WIKI_REL, WEB_REL) + (() if inside else (SCRIPT_REL,)):
        t = read_work(root, rel)
        if t is None:
            continue
        v = tool_version(t)
        if v is None and rel == RECORDS_REL:
            res.append(("%s 가 옛 방식(설정을 파일 안 상수로 고침)이다" % rel,
                        "python3 <스킬>/scripts/pk_docs.py sync --write 로 설정을 %s 로 옮기고 새 판으로 바꾼다" % CONFIG))
        elif ver_tuple(v) > ver_tuple(TOOL_VERSION) and not inside:
            res.append(("저장소의 %s(v%s)가 이 스킬(v%s)보다 새 판이다" % (rel, v, TOOL_VERSION),
                        "저장소의 사본은 그대로 두고 점검도 python3 %s 로 한다. 스킬은 사용자가 편할 때 새 판으로 올린다" % SCRIPT_REL))
        elif v != TOOL_VERSION:
            res.append(("%s(%s)와 %s(v%s)의 판이 다르다" % (rel, "v" + v if v else "판 표시 없음", SCRIPT_REL if inside else "스킬", TOOL_VERSION),
                        "python3 <스킬>/scripts/pk_docs.py sync --write 로 모두 스킬 판에 맞춘다"))
    return res


def wiki_line(root, cfg, warns):
    """위키를 쓰는 프로젝트면 요약 한 줄. 구조 오류가 있으면 경고를 보탠다."""
    if not (cfg or {}).get("wiki"):
        return None
    if not os.path.isfile(os.path.join(root, WIKI_REL)):   # 저장소만 받은 사람도 쓸 수 있어야 한다
        warns.append(("%s 에 wiki 칸이 있는데 %s 가 없다" % (CONFIG, WIKI_REL), "python3 <스킬>/scripts/pk_docs.py sync --write"))
        return None
    p = subprocess.Popen([sys.executable, "-B", sibling(root, WIKI_REL), "check"], cwd=root,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, err = p.communicate()
    lines = out.decode("utf-8", "replace").splitlines()
    n = len([l for l in lines if l.startswith("✗")])
    last = [l for l in lines if " — 문서 " in l]
    if p.returncode or not last:
        warns.append(("위키 구조 오류가 있다" + ("(%d건)" % (n - 1) if last else ": " + short(err.decode("utf-8", "replace").strip(), 80)),
                      "python3 %s check" % WIKI_REL))
    return last[-1].split(" — ", 1)[1] if last else None


def web_line(root, cfg, warns):
    """웹 위키를 쓰는 프로젝트면 요약 한 줄. 결과물이 낡았거나 오류가 있으면 경고를 보탠다."""
    if not (cfg or {}).get("web"):
        return None
    if not os.path.isfile(os.path.join(root, WEB_REL)):
        warns.append(("%s 에 web 칸이 있는데 %s 가 없다" % (CONFIG, WEB_REL), "python3 <스킬>/scripts/pk_docs.py sync --write"))
        return None
    p = subprocess.Popen([sys.executable, "-B", sibling(root, WEB_REL), "build", "--check"], cwd=root,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, err = p.communicate()
    lines = out.decode("utf-8", "replace").strip().splitlines() or [err.decode("utf-8", "replace").strip()]
    if p.returncode:
        first = [l for l in lines if l.startswith("✗")] or lines
        warns.append(("웹 위키: " + short((first[-1] if "낡았다" in first[-1] else first[0]).lstrip("✗ "), 100), "python3 %s build" % WEB_REL))
        return None
    return lines[-1].split(" — ", 1)[-1]


def legacy_records_settings(text):
    """옛 records-check.py 의 상수를 읽는다. 알려진 템플릿과 상수 말고 다른 곳이 같을 때만 (판, 설정)을 돌려준다."""
    import ast
    import hashlib
    lines = norm_text(text).split("\n")
    body = "\n".join(l for l in lines if not re.match(r"(RECORDS_DIR|URL_PREFIX|DOC_MAP|CSS_FILES|ROOT)\s*=", l)).strip()
    known = LEGACY_RECORDS.get(hashlib.sha256(body.encode("utf-8")).hexdigest()[:16])
    if not known:
        return None, None
    s = {}
    for l in lines:
        m = re.match(r"(RECORDS_DIR|URL_PREFIX|DOC_MAP|CSS_FILES)\s*=\s*(.+?)\s*(#.*)?$", l)
        if m:
            try:
                s[m.group(1)] = ast.literal_eval(m.group(2))
            except (ValueError, SyntaxError):
                return None, None
    out = {"dir": s.get("RECORDS_DIR", "site/records"), "url_prefix": s.get("URL_PREFIX", "/records/"),
           "doc_map": s.get("DOC_MAP", "CLAUDE.md"), "css": s.get("CSS_FILES", ["site/records/records.css"])}
    return known, out


def cmd_sync(root, args):
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.normcase(os.path.abspath(os.path.join(root, "tools"))) == os.path.normcase(here):
        print("[문서 점검] sync 는 저장소의 사본이 아니라 스킬 경로의 pk_docs.py 로 돌린다:")
        print("  python3 <스킬>/scripts/pk_docs.py sync [--write]")
        return 1
    changed, todo, blocked = [], [], []
    cfg = load_config(root)
    newer = [(n, v) for n in TOOLS for v in [tool_version(read_work(root, "tools/" + n) or "")] if v and ver_tuple(v) > ver_tuple(TOOL_VERSION)]
    if newer:   # 하나라도 새 판이면 나머지도 건드리지 않는다. 옛 판과 섞이면 도구끼리 어긋난다
        print("  ! 저장소의 사본이 스킬보다 새 판이다(%s, 스킬 v%s). 아무것도 바꾸지 않았다" % (", ".join("%s v%s" % x for x in newer), TOOL_VERSION))
        print("  → 저장소의 사본으로 일한다. 스킬을 새 판으로 올린 뒤 다시 돌린다")
        return 1
    for name in TOOLS:
        rel = "tools/" + name
        src = os.path.join(here, name)
        cur = read_work(root, rel)
        need = (cfg or {}).get("web") or ((cfg or {}).get("wiki") and name != "pk_web.py")
        if not os.path.isfile(src) or (cur is None and not need):
            continue   # 저장소에 없는 도구는 새로 넣지 않는다(도입 절차에서 넣는다). 내부 위키는 셋, 웹 위키는 넷이 다 있어야 한다
        with io.open(src, "rb") as f:
            new = norm_text(f.read())
        if cur is None:
            todo.append("%s: 없음 → v%s" % (rel, TOOL_VERSION))
            if args.write:
                if not os.path.isdir(os.path.join(root, "tools")):
                    os.makedirs(os.path.join(root, "tools"))
                with io.open(os.path.join(root, rel), "w", encoding="utf-8", newline="\n") as f:
                    f.write(new)
                changed.append(rel)
            continue
        if cur == new:
            print("  ✓ %s  v%s 최신" % (rel, TOOL_VERSION))
            continue
        v = tool_version(cur)
        move = None
        if name == "records-check.py" and v is None:
            known, settings = legacy_records_settings(cur)
            if not settings:
                blocked.append("%s 는 템플릿 밖에서 고친 곳이 있는 옛 사본이다. 바꾸지 않았다 — 고친 내용을 보고 사용자에게 묻는다"
                               "(설정만 다르면 %s 의 records 칸으로 옮기고 sync --write)" % (rel, CONFIG))
                continue
            if cfg is not None and cfg.get("records") and cfg["records"] != settings:
                blocked.append("%s 의 상수와 %s 의 records 칸이 다르다. 어느 쪽이 맞는지 보고 하나로 맞춘 뒤 sync --write" % (rel, CONFIG))
                continue
            move = settings
            todo.append("%s: 옛 템플릿(%s)의 상수 → %s records 칸 %s" % (rel, known, CONFIG, json.dumps(settings, ensure_ascii=False)))
        todo.append("%s: %s → v%s" % (rel, "v" + v if v else "판 표시 없는 옛 사본", TOOL_VERSION))
        if args.write:
            if move is not None:
                cfg = cfg if cfg is not None else {}
                cfg["records"] = move
                save_config(root, cfg)
            with io.open(os.path.join(root, rel), "w", encoding="utf-8", newline="\n") as f:
                f.write(new)
            changed.append(rel)
    for t in todo:
        print("  %s %s" % ("→" if args.write else "○", t))
    for b in blocked:
        print("  ! " + b)
    if todo and not args.write:
        print("[문서 점검] 바꿀 사본이 있다 → 같은 명령에 --write")
    elif changed:
        print("[문서 점검] 사본 %d개를 바꿨다. check 를 돌려 보고 함께 커밋한다" % len(changed))
    elif not blocked:
        print("[문서 점검] 저장소의 스크립트 사본이 모두 스킬 판(v%s)과 같다" % TOOL_VERSION)
    return 1 if blocked else 0


# ---------------------------------------------------------------- 시작

def main(argv=None):
    import argparse
    setup_stdout()
    try:
        import signal
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd")
    p = sp.add_parser("check")
    p.add_argument("--no-pull", action="store_true")
    sp.add_parser("hook")
    sp.add_parser("install")
    p = sp.add_parser("init")
    p.add_argument("--read", nargs="*")
    p.add_argument("--status", nargs="*")
    p.add_argument("--archive", nargs="*")
    p.add_argument("--force", action="store_true")
    sp.add_parser("baseline")
    p = sp.add_parser("move")
    p.add_argument("action", nargs="?", choices=["start", "next", "wait", "done"])
    p.add_argument("text", nargs="?")
    p.add_argument("--by")
    p.add_argument("--own")
    p.add_argument("--local", action="store_true")
    p = sp.add_parser("rules")
    p.add_argument("--write")
    sp.add_parser("status-template")
    p = sp.add_parser("links")
    p.add_argument("paths", nargs="*")
    p.add_argument("--all", action="store_true")
    p = sp.add_parser("sync")
    p.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    cmd = args.cmd or "check"
    if cmd in ("rules", "status-template") and not getattr(args, "write", None):
        return {"rules": cmd_rules, "status-template": cmd_status_template}[cmd](None, args)
    root = repo_root()
    if root is None:
        print("[문서 점검] Git 저장소 안에서 돌려야 한다")
        return 0 if cmd == "hook" else 1
    fn = {"check": cmd_check, "hook": cmd_hook, "install": cmd_install, "init": cmd_init,
          "baseline": cmd_baseline, "rules": cmd_rules, "status-template": cmd_status_template,
          "links": cmd_links, "move": cmd_move, "sync": cmd_sync}[cmd]
    if cmd == "hook":
        try:
            return fn(root, args) or 0
        except Exception as e:  # 훅은 어떤 경우에도 커밋을 막지 않는다
            print("[문서 점검] 점검 중 오류(%s) — 커밋은 그대로 진행됨" % e)
            return 0
    return fn(root, args)


if __name__ == "__main__":
    sys.exit(main())
