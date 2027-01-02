#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docs-as-wiki document check (pk_docs.py), rules v2.2

Copied into each project repository as tools/pk_docs.py. Do not edit it in a project
(a newer version replaces the whole file from scripts/pk_docs.py of the docs-as-wiki skill).
Python 3.6 or later, standard library only. macOS, Windows, Linux. Keep pk_lang.py in the same folder.

  python3 tools/pk_docs.py            at the start and before a commit: size, growth and warnings of the documents read every session
                                      First looks at the remote and brings in new commits only when that is safe (replaces git pull).
                                      With unsaved changes or diverged branches it brings in nothing and says so. check --no-pull skips it,
                                      "pull": "look" in .pk-docs.json only says what is new, "pull": false does not look
  python3 tools/pk_docs.py hook       called by the commit hook: growth, dated headings and duplicates in this commit (staged)
  python3 tools/pk_docs.py install    installs the commit hook in this repository on this device (never overwrites an existing hook)
  python3 tools/pk_docs.py init --read FILE... --status FILE... --archive FOLDER/... [--lang en|ko|ja|zh]
                                      creates the settings (.pk-docs.json) and takes the current commit as the baseline
  python3 tools/pk_docs.py move [start --by WHO --ok "WHAT THE USER SAID" [--now] [--mine COMMIT...] [--finished "WHO, HOW"] [--from BRANCH] | next "TO DO"
                                      | changes | synced | wait | done [--own "REASON" [--local]] | later ["WHAT THE USER SAID"] [--days N] [--local]
                                      | web exists|later|none "WHERE, OR WHAT THE USER SAID" [--days N]]
                                      shows or records the state of the move to the new structure (internal documents and web records as a wiki).
                                      The state is in the structure section of .pk-docs.json, so every AI sees the same. Steps: references/move.md of the skill
  python3 tools/pk_docs.py access repo public|none|later "WHAT THE USER SAID"
  python3 tools/pk_docs.py access web local|login|public|later "WHAT THE USER SAID" [--url ADDRESS]
                                      records who may see the repository and the web records. The check looks whether the repository on GitHub is private,
                                      what is not pushed, and whether the web records really stay closed to someone who is not signed in
  python3 tools/pk_docs.py baseline   takes the current commit as the new baseline
  python3 tools/pk_docs.py rules [--write FILE]
                                      prints the fixed rule block or puts it into a file (replaces it if present, otherwise appends it)
  python3 tools/pk_docs.py status-template   prints the empty layout of a status document
  python3 tools/pk_docs.py links [PATH...]   finds broken relative links and missing anchors
                                      ("links": {"exclude": ["public/", "docs/*.ja.md"]} in .pk-docs.json leaves files out, for files that are published at another path)
  python3 <skill>/scripts/pk_docs.py sync [--write]
                                      run from the skill path: compares the copies in the repository's tools/ (pk_docs.py, records-check.py, pk_wiki.py, pk_web.py,
                                      pk_lang.py) with the skill version and replaces them with --write (constants of an old records-check.py
                                      move to the records section of .pk-docs.json. A copy edited beyond the template is reported and left alone).
                                      When .pk-docs.json has a wiki section, missing scripts that the wiki needs are added

Output language: "lang" in .pk-docs.json (en, ko, ja, zh). Without it, the language of the project's instruction files is used.
Warnings only point out what to judge. There is no limit, and a commit is never blocked.
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from datetime import date

sys.dont_write_bytecode = True   # leave no __pycache__ in a project's tools/
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
try:
    import pk_lang
    from pk_lang import T, BLOCK_RE, RULES, STATUS, HEADS
except ImportError:
    raise SystemExit("✗ pk_lang.py must be in the same folder as pk_docs.py → python3 <skill>/scripts/pk_docs.py sync --write")

VERSION = "2.2"           # version of the rule block
TOOL_VERSION = "3.7.0"    # version of the scripts (docs-as-wiki skill version). sync uses it to tell newer and older copies apart
TOOLS = ("pk_docs.py", "pk_lang.py", "records-check.py", "pk_wiki.py", "pk_web.py")   # scripts copied into the repository's tools/. Do not edit them in a project
RECORDS_REL = "tools/records-check.py"
WIKI_REL = "tools/pk_wiki.py"
WEB_REL = "tools/pk_web.py"
LANG_REL = "tools/pk_lang.py"
GUIDES = ("CLAUDE.md", "AGENTS.md", "GEMINI.md")   # instruction files each AI reads by itself (Claude Code, Codex and Antigravity, Gemini)
# the old records-check.py templates whose settings were constants in the file (first 16 digits of the sha256 of the text without the constant lines). A match can be moved safely
LEGACY_RECORDS = {"5fa816464cd5ac01": "v0.1~v2.2", "d4a9adc87e3319d8": "v2.3.0"}
CONFIG = ".pk-docs.json"
GEN = 1                   # generation of the structure a project should have. 1 = a wiki of internal documents with one home per topic, and a web wiki
SKILL_URL = "https://github.com/tsusaikang/docs-as-wiki"            # public address to get the skill from. Empty: no advice to install it
BRANCH = "docs/wiki"      # branch for the move. If the name is used for something else, add a suffix such as docs/wiki-2
ACTIVE_HOURS = 24         # a project with changes this recent is taken to be in use, and a move starts in it only when the user, told of it, says so
LATER_DAYS = 14           # when the user says "later" without naming a time, the question comes back after this many days
STALE_HOURS = 24          # when the move has been idle this long, the next session takes it over
HOOK_MARK = "docs-as-wiki pk_docs hook"
SCRIPT_REL = "tools/pk_docs.py"


MONTHS = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
DATE_PAT = (
    r"(?:\d{4}\s*[-./년年]\s*\d{1,2}\s*[-./월月]\s*\d{1,2}"  # 2026-11-27, 2026.11.27, 2026년 11월 27일, 2026年11月27日
    r"|\d{1,2}\s*[월月]\s*\d{1,2}\s*[일日]"                     # 11월 27일, 11月27日
    r"|\d{2}\d{2}\d{2}(?:[_-]\d{4})?(?!\d)"             # 261127, 261127_1044
    r"|" + MONTHS + r"\s+\d{1,2}(?:st|nd|rd|th)?(?![\w.])|\d{1,2}(?:st|nd|rd|th)?\s+" + MONTHS + r"(?!\w)"   # November 27, 27 Nov
    r"|\d{1,2}/\d{1,2}(?!\d))"                           # 11/27
)
DATE_HEAD_RE = re.compile(
    r"^#{2,6}\s+(?:[\[(]?\s*)?(?:\d+[.)]\s+)?[\[(]?\s*" + DATE_PAT
)
SESSION_HEAD_RE = re.compile(r"^#{2,6}\s+.*(?:세션\s*#?\d+|\d+\s*(?:번째|차)\s*세션|session\s*#?\d+|(?:セッション|会话)\s*#?\d+|第?\s*\d+\s*(?:回目?|次)の?\s*(?:セッション|会话))", re.I)


# ---------------------------------------------------------------- shared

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
    if not shutil.which("git"):
        return None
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


STATUS_NAME_RE = re.compile(r"(state|status|handover|handoff|인수인계|상태|引き?継ぎ?|状態|状态|交接)", re.I)


def detect_status(root, read_files):
    """Candidate status and handover documents linked from the instruction files (for diagnosis without settings)."""
    found = []
    for rel in read_files:
        text = read_work(root, rel) or ""
        for m in re.finditer(r"\]\(([^)\s#]+\.md)(?:#[^)]*)?\)", text):
            tgt = os.path.normpath(os.path.join(os.path.dirname(rel), m.group(1))).replace(os.sep, "/")
            if STATUS_NAME_RE.search(os.path.basename(tgt)) and not re.search(r"archive|history|log|이력|보관|일지|履歴|日誌|归档|历史|日志", tgt, re.I) \
                    and os.path.isfile(os.path.join(root, tgt)) and tgt not in found and tgt not in read_files:
                found.append(tgt)
    return found


def imports_of(text):
    """'@path' import lines in an instruction file such as CLAUDE.md."""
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
    """State of the rule block: (version, same as the official text) or None."""
    m = BLOCK_RE.search(text)
    if not m:
        return None
    ver = m.group(1)
    if ver != VERSION:
        return (ver, False)
    return (ver, m.group(0).rstrip("\n").replace("project-knowledge 규칙", "docs-as-wiki 규칙") in [r.rstrip("\n") for r in RULES.values()])   # the same block when only the name is old


OLD_NAME_RE = re.compile(r"(?<![A-Za-z0-9_/.-])(project-knowledge|md-housekeeping|records-pages|markdown-organizer|project-records)(?![A-Za-z0-9_/-]|\.[A-Za-z])")


def old_names(root):
    """The old name of this skill in the instructions: ([files whose rule block has only an old name], [(file, line number, line)] of sentences about the skill).
    A folder, repository or address with that name, and a line that also gives the present name, do not count"""
    blocks, lines = [], []
    for f in detect_read(root):
        t = read_work(root, f) or ""
        m = BLOCK_RE.search(t)
        if m and "project-knowledge" in m.group(0) and (rule_state(t) or (0, False))[1]:
            blocks.append(f)
        t = BLOCK_RE.sub(lambda m: "\n" * m.group(0).count("\n"), t)
        lines += [(f, i, l.strip()) for i, l in enumerate(t.split("\n"), 1)
                  if OLD_NAME_RE.search(l) and re.search(r"스킬|skill|スキル|技能", l, re.I) and "docs-as-wiki" not in l]
    return blocks, lines


OLD_READONLY_RE = re.compile(r"읽기\s*전용.{0,40}(확대|넓히|넓혀|쓰기\s*(작업|절차)|실행하지)")


def conflicting_lines(text):
    """Finds old sentences such as "a read-only request is not widened to writing" outside the rule block."""
    outside = BLOCK_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    return [(i, l) for i, l in enumerate(outside.split("\n"), 1) if OLD_READONLY_RE.search(l)]


def missing_status_heads(text):
    heads = set(h.strip() for h in re.findall(r"^#{2,3}\s+(.+?)\s*$", text, re.M))
    # sections in any supported language count. What is missing is reported in the language the document comes closest to
    order = [T.code] + [c for c in HEADS if c != T.code]
    return min(([h for h in HEADS[c] if h not in heads] for c in order), key=len)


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


# ---------------------------------------------------------------- check at the start

def run_quiet(args, root, env, limit):
    """(exit code, error text). Has a time limit so that it never hangs on a password prompt or a dead network"""
    with tempfile.TemporaryFile() as f:
        p = subprocess.Popen(["git"] + args, cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=f)
        try:
            code = p.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            return 1, T("no answer within %d seconds") % limit
        f.seek(0)
        return code, f.read().decode("utf-8", "replace")


def can_lock(gitdir):
    """Can a lock file be created and deleted in .git? If not, bringing in commits stops halfway (sandbox, connected folder without deletion)"""
    p = os.path.join(gitdir, "pk-docs-probe")
    try:
        with open(p, "w"):
            pass
        os.remove(p)
        return True
    except OSError:
        return False


NO_REACH = "Do not ask the user to pull. If a sandbox blocks the network or .git, ask for permission to run this same command outside it. If there is no sign-in to GitHub here, use the way this environment has for that (a push skill, another session). Only when that fails too, tell the user in one line that the folder may not be up to date, and go on"
NO_LOCK = "in this environment .git cannot be written to or deleted from, so new remote commits were not brought in (it is unknown whether this folder is up to date)"


def net_env(one):
    """Environment for git commands that use the network: never waits for a password"""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", LC_ALL="C")
    ssh = env.get("GIT_SSH_COMMAND") or one(["config", "core.sshCommand"]) or ("" if env.get("GIT_SSH") else "ssh")
    if ssh.split(" ")[0] == "ssh":
        env["GIT_SSH_COMMAND"] = ssh + " -o BatchMode=yes -o ConnectTimeout=10"
    return env


def unreached(err):
    last = re.sub(r"//[^/@\s]+@", "//", (err.strip().splitlines() or [T("unknown reason")])[0])
    return T("the remote could not be checked (it is unknown whether this folder is up to date): ") + short(last, 90)


def main_ref(one, remote):
    """The default branch of the remote, as refs/remotes/<remote>/<branch>"""
    head = one(["symbolic-ref", "-q", "refs/remotes/%s/HEAD" % remote])
    return next((r for r in [head] + ["refs/remotes/%s/%s" % (remote, n) for n in ("main", "master")] if r and one(["rev-parse", "-q", "--verify", r])), None)


def look_detached(root, one):
    """A folder that is on no branch, such as a worktree an AI app made. Looks at the remote and says how far behind it is, without moving anything"""
    names = one(["remote"]).split()
    remote = "origin" if "origin" in names else names[0]
    if not all(can_lock(os.path.join(root, one(["rev-parse", x]))) for x in ("--git-dir", "--git-common-dir")):
        return None, [(T(NO_LOCK), T(NO_REACH))], []
    code, err = run_quiet(["fetch", "-q", "--no-recurse-submodules", remote, "+refs/heads/*:refs/remotes/%s/*" % remote], root, net_env(one), 60)
    if code:
        return None, [(unreached(err), T(NO_REACH))], []
    up = main_ref(one, remote)
    if not up:
        return None, [], []
    name = up[len("refs/remotes/"):]
    ahead, behind = (int(x) for x in one(["rev-list", "--left-right", "--count", "HEAD...%s" % up]).split())
    if behind:
        return None, [(T("this folder is on no branch (a separate working copy, for example) and lacks %d commit(s) of %s") % (behind, name),
                       T("Before starting, bring them in: git merge %s (without uncommitted changes). Commit on a branch, so that the work is not lost when this copy is removed") % name)], []
    return T("on no branch, and has everything in %s. Commit on a branch, so that the work is not lost when this copy is removed") % name, [], []


def open_branches(root, cfg):
    """Branches on the remotes changed in the last 30 days whose commits are not in this folder's present state. Uses what the fetch brought, so only names that are still there are shown"""
    one = lambda a: (git(a, root, check=False) or b"").decode("utf-8", "replace").strip()
    if cfg.get("pull") is False or os.environ.get("CI") or not has_head(root) or one(["rev-parse", "--is-shallow-repository"]) == "true":
        return []
    env, out = net_env(one), []
    here = one(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"]) if one(["symbolic-ref", "-q", "HEAD"]) else ""
    for r in one(["remote"]).split()[:3]:
        try:
            p = subprocess.run(["git", "ls-remote", "--heads", r], cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30)
        except subprocess.TimeoutExpired:
            continue
        heads = [l.split("\trefs/heads/", 1) for l in p.stdout.decode("utf-8", "replace").splitlines() if "\trefs/heads/" in l]
        heads = [(h, b) for h, b in heads if "%s/%s" % (r, b) != (here or (main_ref(one, r) or "")[len("refs/remotes/"):]) and not b.startswith(BRANCH)]
        if any(git(["cat-file", "-e", h], root, check=False) is None for h, b in heads):
            if run_quiet(["fetch", "-q", "--no-recurse-submodules", r, "+refs/heads/*:refs/remotes/%s/*" % r], root, env, 60)[0]:
                continue
        for h, b in heads:
            n = one(["rev-list", "--count", h, "--not", "HEAD"])
            when = one(["log", "-1", "--format=%ct", h])
            if n.isdigit() and int(n) and when.isdigit() and time.time() - int(when) < 30 * 86400:
                out.append((int(when), "%s/%s" % (r, b), int(n)))
    return [(b, n, time.strftime("%Y-%m-%d", time.localtime(w))) for w, b, n in sorted(out, reverse=True)]


def pull_safely(root):
    """Brings in new remote commits only when safe. Returns (one-line summary, warnings, changed files)."""
    one = lambda a: (git(a, root, check=False) or b"").decode("utf-8", "replace").strip()
    try:
        cfg = load_config(root) or {}
    except ValueError:
        cfg = {}
    branch = one(["symbolic-ref", "--short", "-q", "HEAD"])
    if os.environ.get("CI") or not has_head(root) or not one(["remote"]):
        return None, [], []
    if cfg.get("pull") is False:
        return T("not looked at (\"pull\": false in .pk-docs.json), so it is unknown whether this folder is up to date"), [], []
    if not branch:
        return look_detached(root, one)
    remote, ref = one(["config", "branch.%s.remote" % branch]), one(["config", "branch.%s.merge" % branch])
    known = bool(remote and ref)
    if not known:
        names = one(["remote"]).split()
        if not names:
            return None, [], []
        if len(names) > 1:
            return None, [(T("branch %s follows no particular remote, so new commits could not be looked for") % branch,
                           T("There are several remotes. Find out which one applies and run git branch --set-upstream-to=<remote>/%s") % branch)], []
        remote, ref = names[0], "refs/heads/" + branch
    if remote == "." or not ref.startswith("refs/heads/"):
        return None, [], []
    fail = T(NO_REACH)
    gitdir = one(["rev-parse", "--absolute-git-dir"])
    if not can_lock(gitdir):
        return None, [(T(NO_LOCK), fail)], []
    env = net_env(one)
    up = "refs/remotes/%s/%s" % (remote, ref[len("refs/heads/"):])
    code, err = run_quiet(["fetch", "-q", "--no-recurse-submodules", remote, "+%s:%s" % (ref, up)], root, env, 60)
    if code:
        if "couldn't find remote ref" in err:
            return T("branch not on the remote yet (%s)") % branch, [], []
        return None, [(unreached(err), fail)], []
    ahead, behind = (int(x) for x in one(["rev-list", "--left-right", "--count", "HEAD...%s" % up]).split())
    name = up[len("refs/remotes/"):]
    if not behind:
        return T("same as the remote") if not ahead else T("%d commit(s) not pushed to the remote") % ahead, [], []
    if ahead:
        return None, [(T("diverged from %s: %d only on the remote, %d only here. Nothing was brought in") % (name, behind, ahead),
                       T("Look at the commits on both sides and combine them the way the project instructions say (if they say nothing, git merge %s). Resolve conflicts by content and ask the user when you cannot decide. Do not force push") % name)], []
    if cfg.get("pull") == "look":
        return None, [(T("%s has %d new commit(s). They were not brought in, because this project is set to only look (\"pull\": \"look\")") % (name, behind),
                       T("Bring them in before starting, at the time and in the way the project instructions say (for example around a running server). If they say nothing, ask the user. git merge --ff-only %s") % name)], []
    dirty = one(["status", "--porcelain", "--untracked-files=no"]).splitlines()
    busy = [x for x in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply") if os.path.exists(os.path.join(gitdir, x))]
    if dirty or busy:
        what = T("a merge or rebase in progress") if busy else T("%d uncommitted change(s)") % len(dirty)
        return None, [(T("the remote has %d new commit(s), but there is %s, so they were not brought in") % (behind, what),
                       T("Find out whose changes these are. If they are yours to continue, commit and then combine. If they are someone else's, leave them and try git merge --ff-only %s (Git stops by itself when files overlap). Do not delete or revert them") % name)], []
    old = one(["rev-parse", "HEAD"])
    code, err = run_quiet(["merge", "--ff-only", "-q", up], root, env, 300)
    if code:
        return None, [(T("could not bring in %d new remote commit(s): %s") % (behind, short((err.strip().splitlines() or [""])[0], 90)), T("Look at the state with git status, fix the cause and run again"))], []
    return T("brought in %d new remote commit(s)") % behind, [], nfc(one(["diff", "--name-only", old, "HEAD"])).splitlines()


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def day_after(days, start=None):
    return time.strftime("%Y-%m-%d", time.localtime((start or time.time()) + days * 86400))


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
    """Are there signs that this skill is in use: the settings file, copies of the scripts, or the rule block or skill name (old name included) in the instructions?"""
    return cfg is not None or any(os.path.isfile(os.path.join(root, "tools", n)) for n in TOOLS) or \
        any(SKILL_RE.search(read_work(root, f) or "") for f in detect_read(root))


def sibling(root, rel):
    """Script the check will run. From the skill, the skill's own is used (a check never runs code of a repository just because it was received)."""
    here = os.path.dirname(os.path.abspath(__file__))
    p = os.path.join(here, os.path.basename(rel))
    return p if os.path.isfile(p) else os.path.join(root, rel)


def wiki_branch(root, net):
    """State recorded on the branch of the move (docs/wiki, docs/wiki-...). Nothing is written to the original branch before approval, so it is looked up here."""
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
        if s.get("state") and s["state"] != "later":
            found.append((int(when), ref, s))
    return max(found, key=lambda x: x[0]) if found else None


def places(root, docs_only=False):
    """Uncommitted changes in every folder of this repository except the copies for the move: [(folder, number, in the middle of a merge)].
    Untracked files count when they are .md, or (docs_only=False) when they were touched recently. A local folder this one was cloned from counts too"""
    one = lambda a, d=root: (git(a, d, check=False) or b"").decode("utf-8", "replace").strip()
    dirs = []
    for block in one(["worktree", "list", "--porcelain"]).split("\n\n"):
        m = re.match(r"worktree (.+)", block)
        if m and "\nbare" not in block and not re.search(r"^branch refs/heads/%s" % BRANCH, block, re.M):
            dirs.append(m.group(1))
    for name in one(["remote"]).split():
        url = one(["config", "--get", "remote.%s.url" % name])
        if os.path.isdir(url) and one(["rev-parse", "--is-inside-work-tree"], url) == "true" and not one(["symbolic-ref", "--short", "-q", "HEAD"], url).startswith(BRANCH):
            dirs.append(url)
    out = []
    for d in dirs:
        if not os.path.isdir(d):
            continue
        n, gitdir = 0, one(["rev-parse", "--absolute-git-dir"], d)
        for l in (git(["status", "--porcelain", "-z", "--untracked-files=all", "--no-renames"], d, check=False) or b"").decode("utf-8", "replace").split("\0"):
            f = os.path.join(d, l[3:])
            if l and (l[:2] != "??" or f.endswith(".md") or (not docs_only and os.path.exists(f) and time.time() - os.path.getmtime(f) < ACTIVE_HOURS * 3600)):
                n += 1
        busy = any(os.path.exists(os.path.join(gitdir, x)) for x in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply"))
        if n or busy:
            out.append((d, n, busy))
    return out


def in_use(root, mine=(), finished=False):
    """Signs that someone is working on this project now. finished: the work behind the recent commits is confirmed to be over, so only what is unfinished counts. Work not committed or pushed on another device cannot be seen"""
    one = lambda a: (git(a, root, check=False) or b"").decode("utf-8", "replace").strip()
    signs = []
    if not finished and one(["rev-list", "--count", "--all", "--max-count=2"]) != "1":   # only the commit that set the repository up is not work in progress
        log = one(["log", "--since=%d.hours" % ACTIVE_HOURS, "--format=%H", "--exclude=refs/stash", "--exclude=refs/heads/%s*" % BRANCH, "--exclude=refs/remotes/*/%s*" % BRANCH, "--all"]).split()
        log = [h for h in log if not any(h.startswith(m) for m in mine)]
        if log:
            signs.append(T("%d commit(s) in the last %d hours, newest %s") % (len(log), ACTIVE_HOURS, log[0][:8]))
    for d, n, busy in places(root):
        signs.append(T("%s: %s") % (os.path.basename(d.rstrip("/")) or d, T("a merge or rebase in progress") if busy else T("uncommitted changes: %d") % n))
    return signs


def original(root, s, given=None):
    """The branch being converted and its tips (here and on the remotes): (name, [refs])"""
    one = lambda a: (git(a, root, check=False) or b"").decode("utf-8", "replace").strip()
    name = given or s.get("from")
    if not name:
        m = re.search(r"^branch refs/heads/(.+)$", one(["worktree", "list", "--porcelain"]).split("\n\n")[0], re.M)   # the main folder
        name = m.group(1) if m and not m.group(1).startswith(BRANCH) else ""
    for r in one(["remote"]).split():
        name = name or one(["symbolic-ref", "--short", "-q", "refs/remotes/%s/HEAD" % r])[len(r) + 1:]
    name = name or next((b for b in ("main", "master") if one(["for-each-ref", "refs/heads/" + b, "refs/remotes/*/" + b])), "")
    return name, one(["for-each-ref", "--format=%(refname)", "refs/heads/" + name, "refs/remotes/*/" + name]).splitlines() if name else []


def fetch_all(root, cfg):
    """Looks at every branch on the remotes. Returns False if a remote could not be reached"""
    if (cfg or {}).get("pull") is False or os.environ.get("CI"):
        return True
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", LC_ALL="C")
    return all(not run_quiet(["fetch", "-q", "--no-recurse-submodules", r, "+refs/heads/*:refs/remotes/%s/*" % r], root, env, 60)[0]
               for r in (git(["remote"], root, check=False) or b"").decode().split())


def changed_since(root, s, tips):
    """(commits of the original not merged here, commits not confirmed as moved, {file: kind of change}). `base` is the commit of this branch up to which the original was carried over"""
    one = lambda a: (git(a, root, check=False) or b"").decode("utf-8", "replace").strip()
    base = s.get("base") if s.get("base") and git(["cat-file", "-e", s["base"] + "^{commit}"], root, check=False) is not None else "HEAD"
    files = {}
    for t in tips:
        for l in one(["diff", "--name-status", "--no-renames", "%s...%s" % (base, t)]).splitlines():
            k, f = l.split("\t", 1)
            files[nfc(f)] = k
    return [one(["log", "--format=%h %ad %s", "--date=short"] + tips + ["--not", x]).splitlines() if tips else [] for x in ("HEAD", base)] + [files]


def behind(root, s):
    new = changed_since(root, s, original(root, s)[1])[1]
    return [T("The original has %d commit(s) not carried over yet → move changes") % len(new)] if new else []


def web_open(root, cfg):
    """Web records for people: None when they exist or the user does not want them, ("later", line) when they are put off, ("ask", line) when nobody has decided"""
    cfg = cfg or {}
    rec = cfg.get("records") or {}
    w = (cfg.get("structure") or {}).get("web") or {}
    if cfg.get("web") or w.get("state") in ("exists", "none") or (rec and os.path.isfile(os.path.join(root, rec.get("dir", "site/records"), "index.html"))):
        return None
    if w.get("state") == "later" and (w.get("until") or "") > now_iso()[:10]:
        return "later", T("the web records for people are still to come (%s, ask again on %s). Say that only the internal documents are converted") % (w.get("said") or "?", w.get("until"))
    return "ask", T("the project has no web records for people yet, and the user has not decided on them → do the original request first, then ask the user once whether to make them, with the choices make / later / no. Until then say that only the internal documents are converted. Make: references/web-wiki.md. Later: move web later \"<what the user said>\" [--days N]. No: move web none \"<what the user said>\". They are kept somewhere this check does not see: move web exists \"<where>\"")


def move_state(root, cfg, net=True):
    """(state, lines of explanation). State: web (internal documents done, web records not decided), done, none, active (not converted and in use: ask with the signs), later (the user said later, and it is not time yet), here (moving on this branch), busy (another session is doing it), stale (stopped), waiting (waiting for approval)"""
    one = lambda a: (git(a, root, check=False) or b"").decode("utf-8", "replace").strip()
    s = (cfg or {}).get("structure") or {}
    head = one(["symbolic-ref", "--short", "-q", "HEAD"])
    if s.get("gen", 0) >= GEN and s.get("state") == "done":
        if s.get("own") and not s.get("ok"):
            return "own", [T("it is recorded that this project keeps its own structure, but not that the user decided it: \"%s\" → if those words say that the user decided, do not ask; record it again with move done --own \"<the same>\" --ok \"<what the user said>\". If they only tell what an AI looked at, the user has not decided yet") % s["own"]]
        web = None if s.get("own") and ((s.get("web") or {}).get("state") != "later") else web_open(root, cfg)
        line = T("new structure (%s%s)") % ((s.get("at") or "?")[:10], T(", own structure") if s.get("own") else "")
        return "web" if web and web[0] == "ask" else "done", [line] + ([web[1]] if web else [])
    if one(["config", "--get", "pk-docs.own"]) and not one(["config", "--get", "pk-docs.own-ok"]):
        return "own", [T("it is recorded that this project keeps its own structure, but not that the user decided it: \"%s\" → if those words say that the user decided, do not ask; record it again with move done --own \"<the same>\" --ok \"<what the user said>\". If they only tell what an AI looked at, the user has not decided yet") % one(["config", "--get", "pk-docs.own"])]
    if one(["config", "--get", "pk-docs.own"]):
        return "done", [T("project that is not to be converted (recorded on this device only): ") + one(["config", "--get", "pk-docs.own"])]
    if s.get("state") in ("working", "waiting") and s.get("branch") == head:
        return "here", [T("moving on this branch") + (T(" · waiting for approval") if s["state"] == "waiting" else ""), T("Next: ") + (s.get("next") or T("in the order of references/move.md"))] + behind(root, s)
    found = wiki_branch(root, net)
    until = one(["config", "--get", "pk-docs.later"])
    if s.get("state") == "later" and (not found or iso_time(s.get("at")) >= found[0]):
        until = max(until, s.get("until") or day_after(LATER_DAYS, iso_time(s.get("at"))))
    if until > now_iso()[:10]:
        return "later", [T("the user said to convert later → do not ask before %s. Work in the current structure. If the user brings it up, start then") % until]
    wait = [T("in use now: %s. Ask all the same, and say in the question what these signs are and that other work on the project has to stop during the move. If the user says now: move start --now"),
            T("Ask as a question of its own at the end of the reply, with the choices now / later / never. Later: move later [--days N]. Never: move done --own \"<what stays and why>\" --ok \"<what the user said, date>\". In a scheduled run nobody answers, so do not ask there")]
    if not found:
        signs = in_use(root)
        both = [T("There are no web records for people yet. Put that in the same question: make them too / later / no, and record the answer with move web")] if (web_open(root, cfg) or ("",))[0] == "ask" else []
        first = (T("not converted to the new structure yet") if adopted(root, cfg) else T("this project has not adopted the skill yet"))
        return "active" if signs else "none", [first + T(" → do the original request first, then ask the user once whether to convert. Before they approve, do not start, not even in a copy. Steps: references/move.md of the docs-as-wiki skill"),
                        ] + ([wait[0] % ", ".join(signs[:3])] if signs else []) + [wait[1]] + both + [
                        T("Convert only progress records and internal documents, not what the project produces for its readers. If the project has a document structure or check tools of its own, ask all the same and say in the question what they already do (\"Projects with a structure of their own\" in those steps)"),
                        T("If you do not have the skill: ") + (T("it is available at %s. Tell the user and install it after they approve. If it is not installed, ") % SKILL_URL if SKILL_URL else "") + T("do not change the structure and work in the current one with the instructions and the check command in tools/ alone")]
    last, ref, s = found
    br = s.get("branch") or ref
    if s["state"] != "working":
        return "waiting", [T("the move is finished and waits for the user's approval or for merging (branch %s) → do the original request in the current structure and say in one line at the end that approval is pending") % br]
    hours = (time.time() - max(last, iso_time(s.get("at")))) / 3600.0
    who = T("%s, branch %s, last activity %d hour(s) ago") % (s.get("by") or "?", br, hours)
    if hours < STALE_HOURS:
        return "busy", [T("another session is converting (%s) → do not start another move. Do the original request in the current structure") % who]
    signs = [] if s.get("now") else in_use(root)
    if signs:
        return "active", [T("the move has stopped (%s)") % who + T(" → do the original request first, then ask the user once whether to continue it"), wait[0] % ", ".join(signs[:3]), wait[1]]
    return "stale", [T("the move has stopped (%s)") % who + (T(" → the user approved this move. Take it over in a copy of that branch and finish it: move start --by <me>") if s.get("ok") else T(" → do the original request first, then ask the user once whether to continue it")), T("Next: ") + (s.get("next") or T("look at the last commit of the branch"))] + ([] if s.get("ok") else wait[1:])


DOC_WORDS = {"doc", "docs", "document", "documents", "record", "records", "link", "links", "note", "notes", "wiki", "markdown", "md", "requirement", "requirements", "handover", "history", "knowledge"}
DOC_SITES = {"mkdocs.yml", "mkdocs.yaml", "book.toml", "docusaurus.config.js", "docusaurus.config.ts", ".vitepress", ".markdownlint.json", ".markdownlint.yaml", ".markdownlint.yml", ".markdownlint.jsonc", "antora.yml"}


def own_tools(root, files):
    """Document tools the project has besides the copies of this skill, guessed from names only. Nothing is run"""
    out = []
    for f in files:
        parts = f.split("/")
        base, ext = os.path.splitext(parts[-1])
        words = set(re.split(r"[^a-z]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", base).lower()))
        if f.startswith("tools/") and parts[-1] in TOOLS:
            continue
        site = [x for x in parts if x in DOC_SITES]
        if site:
            out.append("/".join(parts[:parts.index(site[0]) + 1]))
        elif ext in (".py", ".js", ".mjs", ".cjs", ".ts", ".sh", ".rb", ".ps1") and words & DOC_WORDS and set(parts[:-1]) & {"tools", "scripts", "script", "bin"}:
            out.append(f)
    return list(dict.fromkeys(out))


def question(root, cfg, state):
    """The question only the user can answer, ready to be passed on. Empty when it is decided, or not the time to ask"""
    if state not in ("none", "active", "stale", "web", "own"):
        return []
    s = (cfg or {}).get("structure") or {}
    if state == "stale" and (wiki_branch(root, False) or (0, "", {}))[2].get("ok"):
        return []
    files = [nfc(x) for x in (git(["ls-files", "-z"], root, check=False) or b"").decode("utf-8", "replace").split("\0") if x]
    md = [f for f in files if f.lower().endswith(".md")]
    sorted_md = [f for f in md if re.match(r"---\n(?:(?!---).*\n)*?categories:", read_work(root, f) or "")]
    tools = own_tools(root, files)
    web = (web_open(root, cfg) or ("",))[0] == "ask"
    signs = in_use(root)
    lines = [T("[ask the user] Nobody has decided this yet. Only the user decides it. A document structure or check tools that the project already has are no reason to decide it for them: do not report that you kept the existing structure. Finish the original request, then end the reply with the question below, in the user's language and with the three choices. If you already asked in this conversation, do not ask again. Until it is asked, do not say that the check is finished. In a run where nobody can answer, such as a scheduled one, do not ask; say that it is undecided"), "", "  " + (T("The internal documents are a wiki already. Shall I also make web records for people to read: how the project is organized, how it got here, what was decided and where it stands?") if state == "web" else T("Shall I convert this project's progress records and internal documents to a wiki%s?") % (T(", and make web records for people to read") if web else ""))]
    now = T("Now: %d Markdown file(s), %d of them with categories. %s. %s") % (len(md), len(sorted_md), T("Document tools of its own: %s") % ", ".join(tools[:4]) if tools else T("No document tools of its own were found"), T("No web records for people were found") if web else T("There are web records for people, or a decision on them"))
    body = [now] if state == "web" else [now, T("What changes: each topic gets one place, documents are found by category and by what links to them, and people follow the progress, decisions and current state on web pages"), T("What stays: checks the project's own tools make are kept or taken over one by one, and what the project produces for its readers is not touched"), T("How: in a copy. The original changes only after you see the result and approve. Other work on the project has to stop meanwhile")] + ([T("In use now: %s") % ", ".join(signs[:3])] if signs else [])
    return lines + ["  - " + b for b in body] + ["  " + T("Choices: now / later (asked again in %d days) / no") % LATER_DAYS, ""] + ([] if state == "web" else ["  → " + T("Before asking, look at the project's own structure and add one or two lines to \"Now\": what it already does of this (one place per topic, categories, links back, web records) and what it does not. If you recommend keeping it, say so and why, but let the user choose")]) + ["  → " + T("Record the answer. Now: move start --by <me> --ok \"<what the user said>\" in a copy. Later: move later \"<what the user said>\" [--days N]. No: move done --own \"<what stays and why>\" --ok \"<what the user said, date>\". Without settings of this skill add --local to the last two. Web records only: move web later|none \"<what the user said>\"")]


def cmd_move(root, args):
    cfg = load_config(root)
    if args.action == "done" and args.own and not args.ok:
        print(T("✗ Not recorded: only the user decides that a project is not converted. Ask first, also when it has a structure or tools of its own, then: move done --own \"<what stays and why>\" --ok \"<what the user said, date>\""))
        return 1
    if args.local and (args.action == "later" or args.action == "done" and args.own):
        git(["config", "pk-docs.own", args.own] if args.action == "done" else ["config", "pk-docs.later", day_after(args.days)], root)
        if args.action == "done":
            git(["config", "pk-docs.own-ok", args.ok], root)
        print(T("✓ Recorded only in the Git settings of this device. The files of the repository are unchanged"))
        return 0
    if cfg is None and args.action:
        print(T("✗ %s does not exist. First set the project up in the copy for the move as references/doc-check.md says (init)") % CONFIG)
        return 1
    state, lines = move_state(root, cfg)
    s = dict((cfg or {}).get("structure") or {})
    head = (git(["symbolic-ref", "--short", "-q", "HEAD"], root, check=False) or b"").decode("utf-8").strip()
    act = args.action
    if not act:
        print(T("[structure] ") + "\n  ".join(lines))
        print_question(root, cfg, state)
        return 0
    web = s.get("web")   # the decision on web records stays through every step
    if act == "web":
        if args.text not in ("exists", "later", "none") or not args.said:
            print(T("✗ Write which and why: move web exists|later|none \"<where, or what the user said>\""))
            return 1
        web = {"state": args.text, "said": args.said, "at": now_iso()}
        if args.text == "later":
            web["until"] = day_after(args.days)
        todo = T("Commit it")
    elif act == "start":
        if not args.by or not head.startswith(BRANCH):
            print(T("✗ Not started: run it with --by in a copy on the branch for the move (%s) (current branch: %s). Example:\n  git worktree add -b %s ../<folder>-wiki\n  in that folder: move start --by 'Codex 7/3'") % (BRANCH, head or T("none"), BRANCH))
            return 1
        reached = fetch_all(root, cfg)
        state, lines = move_state(root, cfg)
        if state in ("busy", "waiting", "done", "web") and not (s.get("own") and args.ok):
            print(T("✗ Not started: ") + lines[0])
            return 1
        ok = args.ok or s.get("ok")
        if not ok:
            print(T("✗ Not started: the user's approval is needed first. After they approve: move start --by <me> --ok \"<what the user said, date>\""))
            return 1
        now = args.now or bool(s.get("now"))
        signs = [] if now else in_use(root, args.mine or (), bool(args.finished))
        if signs:
            print(T("✗ Not started: the project is in use (%s). Whatever is converted in the copy, the original changes meanwhile. Start when the work has stopped. Only if the user, knowing this, says to do it now, add --now. If the commits are only those you made in this conversation, name them with --mine <commit>... If the work that made the commits is confirmed to be finished, say who confirmed it and how: --finished \"<who, how>\"") % ", ".join(signs))
            return 1
        if not reached:
            print(T("! The remote could not be reached, so it is unknown whether someone is working there"))
        name, tips = original(root, s, args.orig)
        if not tips:
            print(T("✗ Not started: the original branch was not found. Name it with --from <branch>"))
            return 1
        base = s.get("base") or git(["rev-parse", "HEAD"], root).decode().strip()
        s = {"gen": GEN, "state": "working", "branch": head, "from": name, "base": base, "by": args.by, "ok": ok, "at": now_iso(), "next": s.get("next") or ""}
        if now:
            s["now"] = True
        if args.finished:
            s["finished"] = args.finished
        for k in ("pk-docs.own", "pk-docs.own-ok"):   # the user changed their mind
            git(["config", "--unset", k], root, check=False)
        todo = T("Commit on this branch. Commit nothing to the original branch before the user approves. Push this branch only when the project instructions or the user leave pushing to you")
    elif act == "next":
        if state != "here" or not args.text:
            print(T("✗ During a move, record what is left to do: move next \"TO DO\""))
            return 1
        s.update(next=args.text, at=now_iso())
        todo = T("Commit on this branch")
    elif act == "wait":
        if state != "here":
            print(T("✗ No move is in progress"))
            return 1
        s.update(state="waiting", at=now_iso())
        todo = T("Commit on this branch, show the result to the user and get approval")
    elif act == "later":
        if state in ("busy", "waiting", "done", "web", "here"):
            print("✗ " + lines[0])
            return 1
        s = {"state": "later", "at": now_iso(), "until": day_after(args.days)}
        if args.text:
            s["why"] = args.text
        todo = T("Commit it on the original branch, so that other AIs and devices do not ask again either")
    elif act in ("changes", "synced"):
        reached = fetch_all(root, cfg)
        name, tips = original(root, s, args.orig)
        unmerged, new, files = changed_since(root, s, tips)
        dirty = places(root, True)
        if not reached:
            print(T("! The remote could not be reached. Look for new commits there by another route before applying"))
        for d, n, busy in dirty:
            print(T("! %s has %d uncommitted change(s)%s. They are not in the copy. Find out whose they are, and do not apply until they are committed") % (d, n, T(" and a merge or rebase in progress") if busy else ""))
        if act == "changes":
            print(T("Changes in the original (%s) not carried over yet: %d commit(s), %d file(s)") % (name or "?", len(new), len(files)))
            print("".join("  %s\n" % l for l in new[:30]) + "".join("    %s %s%s\n" % (k, f, "" if os.path.exists(os.path.join(root, f)) else T("   (not at this path in the copy)")) for f, k in sorted(files.items())), end="")
            if new:
                print(T("  → %smove the content of each changed document to its new place, also where Git reported no conflict. Commit, then record it: move synced") % (T("git merge %s, then ") % " ".join(t.split("/", 2)[2] for t in tips) if unmerged else ""))
            return 0
        if state != "here":
            print(T("✗ No move is in progress"))
            return 1
        if unmerged:
            print(T("✗ %d commit(s) of the original are not merged into this branch yet. See: move changes") % len(unmerged))
            return 1
        s.update(base=git(["rev-parse", "HEAD"], root).decode().strip(), at=now_iso())
        todo = T("Commit on this branch")
    else:
        bad = []
        if not args.own:
            if not fetch_all(root, cfg):
                print(T("! The remote could not be reached. Look for new commits there by another route before applying"))
            new = changed_since(root, s, original(root, s, args.orig)[1])[1]
            if new:
                bad.append(T("The original has %d commit(s) not carried over yet → move changes") % len(new))
            bad += [T("%s has %d uncommitted change(s). Ask whose they are and carry them over after they are committed") % (d, n) for d, n, _ in places(root, True)]
            if s.get("state") not in ("working", "waiting"):
                bad.append(T("There is no record that a move was started. If the project already has a structure of its own, ask the user, then add --own \"<what stays and why>\" --ok \"<what the user said, date>\""))
            if not cfg.get("wiki"):
                bad.append(T("There are no settings for the wiki of internal documents (wiki section)"))
            elif os.path.isfile(os.path.join(root, WIKI_REL)):
                p = subprocess.Popen([sys.executable, "-B", os.path.join(root, WIKI_REL), "check"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                out = p.communicate()[0].decode("utf-8", "replace")
                if p.returncode:
                    bad.append(T("pk_wiki.py check does not pass: ") + short(([l for l in out.splitlines() if "✗" in l] or [out.strip()])[0], 90))
            else:
                bad.append(T("%s is missing (sync --write)") % WIKI_REL)
            rec = cfg.get("records") or {}
            if rec and os.path.isfile(os.path.join(root, rec.get("dir", "site/records"), "index.html")) and not cfg.get("web"):
                bad.append(T("the web records are not a wiki yet (no web section)"))
            if (web_open(root, cfg) or ("",))[0] == "ask":
                bad.append(T("The project has no web records for people, and the user's decision is not recorded → ask (make / later / no), then build them or record it: move web later|none \"<what the user said>\""))
        if bad:
            print(T("✗ Not recorded as finished\n  ") + "\n  ".join(bad))
            return 1
        s = {"gen": GEN, "state": "done", "at": now_iso()}
        if args.own:
            s.update(own=args.own, ok=args.ok)
        todo = T("Commit, and if the user has approved, merge into the original branch. If the original changed again meanwhile (move changes, or the push was refused), carry that over first. It is finished only once merged") if not args.own else T("Commit it")
    if web:
        s["web"] = web
    cfg["structure"] = s
    save_config(root, cfg)
    print(T("✓ recorded in %s: %s\n  → %s") % (CONFIG, "web " + web["state"] if act == "web" else s["state"], todo))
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
        warns.append((T("there is no settings file %s") % CONFIG,
                      T("python3 %s init --read <documents read every session...> --status <status documents...> --archive <archive folder/>") % SCRIPT_REL))
    else:
        files = list(cfg.get("always_read", []))
        status_docs = list(cfg.get("status_docs", []))
        archive = list(cfg.get("archive", []))
        base = cfg.get("baseline") or None
        for extra in detect_read(root):
            if extra not in files:
                warns.append((T("%s is read every session but is not in the check list") % extra,
                              T("Add it to always_read in %s") % CONFIG))
    head_ok = has_head(root)
    rows = []
    total = total_head = total_base = 0
    rules_found = None
    for rel in files:
        t = read_work(root, rel)
        if t is None:
            warns.append((T("%s does not exist") % rel, T("If the file was renamed, correct %s") % CONFIG))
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
            note = T("rules v%s block %s") % (rs[0], (T("present (old name project-knowledge)") if "project-knowledge 규칙 v" in t else T("present")) if rs[1] else (T("(old version)") if rs[0] != VERSION else T("differs from the official text")))
        rows.append((n, rel, note))
        for i, line in conflicting_lines(t):
            warns.append((T("%s line %d: old sentence that contradicts rule 8 (record confirmed facts) \"%s\"") % (rel, i, short(line, 40)),
                          T("Remove it. If it was written on the user's instruction, ask the user")))
        dh = date_heads(t)
        if dh:
            listed = ", ".join(T("line %d \"%s\"") % (i, short(l)) for i, l in dh[:3])
            more = T(" and %d more") % (len(dh) - 3) if len(dh) > 3 else ""
            warns.append((T("%s: %d heading(s) with a date or session (%s%s)") % (rel, len(dh), listed, more),
                          T("Move the content into the sections (Current state / Open items / Next starting point / Decisions still in force) and the original text to the archive")))
        if rel in status_docs:
            miss = missing_status_heads(t)
            if miss:
                warns.append((T("%s: missing sections of a status document: %s") % (rel, ", ".join(miss)),
                              T("Correct it to the layout of python3 %s status-template") % SCRIPT_REL))
    if rules_found is None:
        warns.append((T("no document read every session has the rule block"),
                      T("python3 %s rules --write <instruction file>") % SCRIPT_REL))
    elif rules_found[0] != VERSION:
        warns.append((T("the rule block is an old version (v%s)") % rules_found[0],
                      T("Replace %s with the newer scripts/pk_docs.py of the docs-as-wiki skill, then run python3 %s rules --write <instruction file>") % (SCRIPT_REL, SCRIPT_REL)))
    elif not rules_found[1]:
        warns.append((T("the text of the rule block differs from the official text (someone edited it)"),
                      T("Restore it with python3 %s rules --write <instruction file>. If there is a reason to change it, ask the user") % SCRIPT_REL))
    blocks, lines = old_names(root)
    if blocks:
        warns.append((T("the rule block has the old name of the skill (%s)") % ", ".join(blocks), T("sync --write of the docs-as-wiki skill corrects it together with the script copies. Without the skill: python3 %s rules --write <instruction file>") % SCRIPT_REL))
    if lines:
        warns.append((T("the instructions call the skill by its old name: %s") % ", ".join("%s:%d" % x[:2] for x in lines[:5]), T("If the sentence means this skill, change the name to docs-as-wiki. Leave the names of folders, repositories and past records")))
    for w in tool_copy_warnings(root):
        warns.append(w)
    wiki = wiki_line(root, cfg, warns)
    web = web_line(root, cfg, warns)
    hs, hp = hook_state(root)
    if hs == "none":
        warns.append((T("there is no commit hook on this device"), "python3 %s install" % SCRIPT_REL))
    elif hs == "other":
        warns.append((T("there is a separate pre-commit hook, so the check is not connected"),
                      T("Ask the user whether to add the line shown by python3 %s install to that hook") % SCRIPT_REL))

    look = not getattr(args, "no_pull", False) and not os.environ.get("CI")
    seen, asks = access_state(root, cfg, warns) if look else ([], [])

    others = open_branches(root, cfg or {}) if look and not any(todo == T(NO_REACH) for _, todo in warns) else []

    label = T("documents read every session") if cfg is not None else T("candidates for documents read every session (no settings; guessed from the instructions and the status documents they link to)")
    if pulled:
        print(T("[remote] ") + pulled)
        again = [f for f in fresh if f in files or os.path.basename(f) in GUIDES]
        if again:
            print(T("  → read again the documents that just changed: ") + ", ".join(again))
    if others:
        print(T("[branches] on the remote with commits that are not here: ") + ", ".join(T("%s (%d, last %s)") % o for o in others[:5]) + (T(" and %d more") % (len(others) - 5) if len(others) > 5 else ""))
        print(T("  → if one of them is about the same work, tell the user before starting. Do not merge or delete them on your own"))
    print(T("[structure] ") + ("! " if moved in ("none", "stale", "active", "web", "own") else "") + "\n  ".join(move_lines))
    print(T("[docs check] %s: %d, %s characters") % (label, len(rows), fmt(total)))
    for n, rel, note in sorted(rows, key=lambda r: -r[0]):
        print("  %9s  %s%s" % (fmt(n), rel, ("   " + note) if note else ""))
    parts = []
    if base and base.get("commit"):
        parts.append(T("since the baseline (%s) %s") % (base.get("date") or base["commit"][:7], sgn(total - total_base)))
    if head_ok:
        parts.append(T("since the last commit %s") % sgn(total - total_head))
    if parts:
        print("  " + " · ".join(parts))
    if archive:
        print(T("  Archive: ") + ", ".join(archive))
    if wiki:
        print(T("  Wiki: %s  (search: python3 %s find <word>)") % (wiki, WIKI_REL))
    if web:
        print(T("  Web wiki: %s  (find the source: python3 %s list)") % (web, WEB_REL))
    for x in seen:
        print(x)
    if warns:
        for w, todo in warns:
            print("! " + w)
            print("  → " + todo)
        print(T("  With warnings left the check is not finished. Fix them, or tell the user what each one needs from them"))
    else:
        print(T("  No warnings"))
    if look:   # --no-pull: the user said to only look
        print_asks(asks)
        print_question(root, cfg, moved)
    return 0


# ---------------------------------------------------------------- who can see the repository and the web records

CACHES = re.compile(r"(^|/)(node_modules|\.?venv|env|__pycache__|\.DS_Store|Thumbs\.db|desktop\.ini|\.(pytest|mypy|ruff)_cache|\.cache|\.next|\.wrangler|\.turbo|\.parcel-cache|dist|build|coverage|\.idea|\.vscode|\.claude|\.codex|\.agents?|\.gemini|\.antigravity)/?$|\.(pyc|log|tmp|swp)$")
DEPLOYS = ("wrangler.toml", "wrangler.json", "wrangler.jsonc", "vercel.json", "netlify.toml", "firebase.json", "CNAME", "_redirects", "_headers")
LOGIN_URL = re.compile(r"cloudflareaccess\.com|accounts\.google\.|(^|[/._-])(login|log-in|signin|sign-in|sso|oauth2?|auth)([/._-]|$)", re.I)


def github_repo(root):
    """(remote name, "owner/name" or None when it is not on GitHub), or None without a remote. The address itself is not printed, it may hold a token"""
    names = (git(["remote"], root, check=False) or b"").decode("utf-8", "replace").split()
    if not names:
        return None
    name = "origin" if "origin" in names else names[0]
    url = (git(["remote", "get-url", name], root, check=False) or b"").decode("utf-8", "replace").strip()
    m = re.search(r"(?:github\.com(?::\d+)?[:/]|(?:127\.0\.0\.1|localhost):\d+/git/)([^/:\s]+)/([^/\s]+?)(?:\.git)?/?$", url)
    return name, ("%s/%s" % m.groups() if m else None)


def fetch(url, limit=400000):
    """Opens an address as someone who is not signed in: (status, final address, text). Status 0: could not be opened"""
    import urllib.error
    import urllib.request

    class Stop(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if LOGIN_URL.search(newurl.split("?")[0]):   # sent on to a login page, which need not be opened
                return None
            return urllib.request.HTTPRedirectHandler.redirect_request(self, req, fp, code, msg, headers, newurl)
    try:
        r = urllib.request.build_opener(Stop).open(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (docs check)"}), timeout=6)
        return r.getcode(), r.geturl(), r.read(limit).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.geturl() or url, ""
    except Exception as e:
        return 0, url, type(e).__name__


def visibility(name):
    """public, private or unknown, as GitHub shows it to someone who is not signed in"""
    code, _, text = fetch((os.environ.get("PK_GITHUB_API") or "https://api.github.com") + "/repos/" + name)
    if code == 404:
        return "private"
    if code == 200:
        try:
            return "private" if json.loads(text)["private"] else "public"
        except Exception:
            pass
    return "unknown"


def web_folder(root, cfg):
    """The folder the web records are built in, "" when they are kept somewhere else, None when there are none"""
    for k in ("web", "records"):
        s = (cfg or {}).get(k)
        if isinstance(s, dict):
            d = s.get("out") if k == "web" else s.get("dir", "site/records")
            d = d or "site/records"
            if os.path.isfile(os.path.join(root, d, "index.html")):
                return d
    w = ((cfg or {}).get("structure") or {}).get("web") or {}
    return "" if (cfg or {}).get("web") or w.get("state") == "exists" else None


def pieces(text):
    """A few longer stretches of text from a local page or data file, to recognize it on the web"""
    body = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", text) if "<" in text[:200] else text
    found = [re.sub(r"\s+", " ", x).strip() for x in re.split(r"<[^>]*>|\n", body)]
    return sorted((x[:80] for x in found if len(x) >= 12), key=len, reverse=True)[:5]


def web_targets(root, folder, url):
    """Address and recognizable text of the home page, one inner page and the data files. A login on the home page alone does not protect the rest"""
    base = url if url.endswith("/") else url + "/"
    out = [(url, pieces(read_work(root, folder + "/index.html") or "") if folder else [])]
    if folder:
        inner = ""
        for d, dirs, names in os.walk(os.path.join(root, folder)):
            dirs.sort()
            if "index.html" in names and os.path.relpath(d, os.path.join(root, folder)) != ".":
                inner = os.path.relpath(d, os.path.join(root, folder)).replace(os.sep, "/") + "/"
                break
        for rel, f in ((inner, inner + "index.html"), ("search.js", "search.js"), ("manifest.json", "manifest.json")):
            t = read_work(root, folder + "/" + f) if rel else None
            if t:
                from urllib.parse import quote
                out.append((base + quote(rel), pieces(t)))
    return out


def judge_open(known, got):
    """open: what the page holds can be read without signing in. locked: a login stands in front. gone: not there. unknown: cannot be told"""
    code, final, text = got
    flat = re.sub(r"\s+", " ", text)
    if code == 200 and any(k in flat for k in known):
        return "open"
    if code == 401 or 300 <= code < 400 or (code == 200 and (re.search(r"type=[\"']?password", text, re.I) or LOGIN_URL.search(final.split("?")[0]))):
        return "locked"
    if code == 403:   # in a cloud session the network of the session itself may answer 403
        return "unknown" if os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") else "locked"
    return "gone" if code == 404 else "unknown"


def access_state(root, cfg, warns):
    """Lines and questions on the two things people lose sight of: is the whole folder in a private repository, and is the web version behind a login"""
    import threading
    acc = (cfg or {}).get("access") or {}
    waits = lambda a: a.get("state") == "later" and (a.get("until") or "") > now_iso()[:10]
    repo, webd = acc.get("repo") or {}, acc.get("web") or {}
    hub = github_repo(root)
    folder = web_folder(root, cfg)
    url = webd.get("url") or ""
    jobs, res = {}, {}
    if hub and hub[1]:
        jobs["repo"] = lambda: visibility(hub[1])
    targets = []
    if folder is not None and webd.get("state") == "login" and re.match(r"https?://", url) and not re.match(r"https?://claude\.(ai|site)/", url):
        targets = web_targets(root, folder, url)
        for i, t in enumerate(targets):
            jobs[i] = lambda t=t: judge_open(t[1], fetch(t[0]))
    ts = [threading.Thread(target=lambda k=k, f=f: res.__setitem__(k, f()), daemon=True) for k, f in jobs.items()]
    for t in ts:
        t.start()
    for t in ts:
        t.join(20)
    lines, asks = [], []
    # the repository
    if hub is None:
        lines.append(T("[repository] ") + (T("only on this device (the user's decision: %s)") % repo.get("said") if repo.get("state") == "none" else "! " + T("no remote: the project is only on this device")))
        if repo.get("state") != "none" and not waits(repo):
            asks.append((T("This project folder is not on GitHub yet. Shall I create a private repository, put the whole folder there, and keep it up to date from now on? (now / later / no)"),
                         T("Now: references/git-setup.md of the skill, \"A copy somewhere else\". Later or no: access repo later|none \"<what the user said>\"")))
    else:
        vis = res.get("repo", "unknown")
        if not hub[1]:
            what = T("? the remote is not on GitHub, so look yourself whether it is private, and say so if you could not")
        elif vis == "public":
            what = (T("%s is public (the user's decision: %s)") % (hub[1], repo.get("said"))) if repo.get("state") == "public" else "! " + T("%s is PUBLIC: anyone can read the whole folder and its history") % hub[1]
            if repo.get("state") != "public" and not waits(repo):
                asks.append((T("The GitHub repository %s is public, so anyone can read it. Is it meant to be public, or shall it be made private?") % hub[1],
                             T("Do not change it yourself without the answer. Meant to be public: access repo public \"<what the user said>\"")))
        elif vis == "private":
            what = T("✓ %s is private") % hub[1]
        else:
            what = T("? could not see whether %s is private. Look with gh api repos/%s or on GitHub, and do not say it is private before that") % (hub[1], hub[1])
        lines.append(T("[repository] ") + what)
        one = lambda *a: (git(list(a), root, check=False) or b"").decode("utf-8", "replace")
        ahead = one("log", "HEAD", "--branches", "--not", "--remotes", "--format=%ct").split()
        dirty = len([x for x in one("status", "--porcelain").splitlines() if x.strip()])
        if ahead:
            lines.append("  " + T("not pushed yet: %d commit(s)") % len(ahead))
            if time.time() - min(map(int, ahead)) > ACTIVE_HOURS * 3600:
                warns.append((T("%d commit(s) are only on this device, the oldest for more than a day") % len(ahead), T("See git log HEAD --branches --not --remotes. Push as the project's rules say. Without a rule, ask the user")))
        if dirty:
            lines.append("  " + T("not committed yet, so not on the remote either: %d file(s)") % dirty)
        if not ahead and not dirty:
            lines.append("  " + T("everything committed is on the remote"))
        skipped = [x[3:].strip('"') for x in one("-c", "core.quotepath=off", "status", "--porcelain", "--ignored").splitlines() if x.startswith("!! ")]
        skipped = [x for x in skipped if not CACHES.search(x)]
        if skipped:
            lines.append("  " + T("left out by .gitignore, so not on the remote: %s%s → passwords, keys and what can be made again belong here. Tell the user if something they need is among them") % (", ".join(skipped[:6]), T(" and %d more") % (len(skipped) - 6) if len(skipped) > 6 else ""))
        mods = [x.split("\t", 1)[1] for x in one("ls-files", "-s").splitlines() if x.startswith("160000 ")]
        if mods and not os.path.isfile(os.path.join(root, ".gitmodules")):
            warns.append((T("folders that are repositories of their own, so their content is not on the remote: %s") % ", ".join(mods[:4]), T("Ask the user whether they should be part of this project")))
    # the web records
    if folder is None:
        return lines, asks
    st = webd.get("state")
    head = T("[web access] ")
    if st == "local":
        lines.append(head + T("only on this device (the user's decision: %s)") % webd.get("said"))
    elif st == "public":
        lines.append(head + T("public at %s (the user's decision: %s)") % (url, webd.get("said")))
    elif st == "login":
        got = [(targets[i][0], res.get(i, "unknown")) for i in range(len(targets))]
        opened = [u for u, r in got if r == "open"]
        if opened:
            lines.append(head + "! " + T("decided: only after signing in. But these opened WITHOUT signing in: %s") % ", ".join(opened))
            if os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy"):
                lines.append("  " + T("In a cloud session the network may sign in by itself. Open the address in a private browser window or on another device before you report it"))
            asks.append((T("The web records were decided to be seen only after signing in, but %s opens without it. Shall I put the login in front of all of it, or is it meant to be public?") % opened[0],
                         T("Login: \"Protection and deployment\" in references/web-records.md of the skill, then run the check again. Meant to be public: access web public \"<what the user said>\" --url %s") % url))
        elif got and got[0][1] == "locked" and all(r in ("locked", "gone") for _, r in got):
            lines.append(head + T("✓ without signing in, %s does not open (%d address(es) tried, data files included)") % (url, len(got)))
        elif re.match(r"https?://claude\.(ai|site)/", url):
            lines.append(head + T("? %s is a page on claude.ai. Whether it is shared cannot be seen from outside: look at its sharing setting, and say so if you could not") % url)
        else:
            lines.append(head + T("? could not confirm that %s is behind a login (%s). Open it in a private browser window where nobody is signed in, and do not say it is protected before that") % (url or "?", ", ".join(r for _, r in got) or T("no address recorded")))
    else:
        files = (git(["ls-files"], root, check=False) or b"").decode("utf-8", "replace").splitlines()
        hints = [f for f in files if f.rsplit("/", 1)[-1] in DEPLOYS and not f.startswith(("examples/", "node_modules/"))]
        hints += [f for f in files if f.startswith(".github/workflows/") and re.search(r"deploy-pages|gh-pages|wrangler|vercel|netlify", read_work(root, f) or "")]
        lines.append(head + "! " + T("it is not recorded where the web records can be opened and by whom%s") % (T(" (settings for deploying: %s)") % ", ".join(hints[:4]) if hints else ""))
        if not waits(webd):
            asks.append((T("Where should the web records for people be opened: only on this device, or also on the web, where only people who sign in can see them?"),
                         T("If the project's documents already say it, do not ask; record it. This device: access web local \"<what the user said>\". Web with a login: access web login \"<what the user said>\" --url <address>, then run the check again. For anyone: access web public \"<what the user said>\" --url <address>. Later: access web later \"<what the user said>\"")))
    return lines, asks


def cmd_access(root, args):
    cfg = load_config(root)
    if cfg is None:
        print(T("✗ there is no settings file %s. Run init first") % CONFIG)
        return 1
    if args.state not in {"repo": ("public", "none", "later"), "web": ("local", "login", "public", "later")}[args.what] or not (args.said or "").strip():
        print(T("✗ Not recorded: access repo public|none|later \"<what the user said>\" or access web local|login|public|later \"<what the user said>\" [--url ADDRESS]. Only the user decides who may see the project"))
        return 1
    if args.what == "web" and args.state in ("login", "public") and not re.match(r"https?://[^\s?#@]+$", args.url or ""):
        print(T("✗ Not recorded: give the address people open with --url https://..."))
        return 1
    d = {"state": args.state, "said": args.said, "at": now_iso()}
    if args.url:
        d["url"] = args.url
    if args.state == "later":
        d["until"] = day_after(args.days)
    cfg.setdefault("access", {})[args.what] = d
    save_config(root, cfg)
    print(T("✓ Recorded in %s. Commit it together with the work") % CONFIG)
    return 0


def print_asks(asks):
    if asks:
        print("\n" + T("[ask the user: who can see it] Ask this too at the end of the reply, in the user's language. Do not ask again what you already asked in this conversation. Change nothing about who can see the project before the answer"))
        for q, todo in asks:
            print("\n  " + q + "\n  → " + todo)


def print_question(root, cfg, state):
    """Printed last, because what is read last is what is acted on"""
    q = question(root, cfg, state)
    if q:
        print("\n" + "\n".join(q))


# ---------------------------------------------------------------- hook (this commit)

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
    """Lines found only in the new version (with line numbers). A simple multiset comparison."""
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
        print(T("[docs check] skipped, %s does not exist → python3 %s init") % (CONFIG, SCRIPT_REL))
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
            warns.append((T("new heading(s) with a date or session in %s: %s") % (rel, ", ".join(T("line %d \"%s\"") % (i, short(l)) for i, l in new_heads[:3])),
                          T("What was done goes in the commit message, a changed state goes into the existing section")))
        if rel in status_docs:
            miss = missing_status_heads(n)
            if miss and (o is None or len(missing_status_heads(o)) < len(miss)):
                warns.append((T("status section(s) gone from %s: %s") % (rel, ", ".join(miss)), T("Restore the section name(s)")))
        ro = rule_state(o or "")
        rn = rule_state(n)
        if ro and (rn is None):
            warns.append((T("the rule block is gone from %s") % rel, "python3 %s rules --write %s" % (SCRIPT_REL, rel)))
        elif rn and not rn[1] and rn[0] == VERSION:
            warns.append((T("the text of the rule block in %s was edited") % rel,
                          T("The rule block is not to be edited. If there is a reason to change it, show the user the old and new sentences and ask")))

    # the same sentence newly written in two places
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
    # a line newly added to a document read every session that another such document already has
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
        where = ", ".join("%s%s" % (r, (T(" line %d") % i) if i else "") for r, i in locs[:3])
        more = T(" and %d more place(s)") % (len(dup) - 1) if len(dup) > 1 else ""
        warns.append((T("same sentence in two documents: %s \"%s\"%s") % (where, short(k, 30), more),
                      T("Keep it in one place and link to it from the other")))

    if changed and not os.environ.get("CI") and move_state(root, cfg, net=False)[0] in ("none", "active", "web", "own"):
        warns.append((T("whether to convert the documents, or to make web records for people, has not been decided by the user"), T("If it was not asked in this conversation yet, run the check and ask with the question it prints")))
    if cfg.get("web") and changed:
        late = web_pending(root, [k for k, v in changed.items() if v[1]])
        if late:
            warns.append((T("the web records for people have not caught up with this commit: %s") % (" / ".join(short(re.sub(r"\s+", " ", l), 90) for l in late[:3]) + (T(" and %d more place(s)") % (len(late) - 3) if len(late) > 3 else "")), PENDING_TODO))

    dsum = sum(d for _, d in deltas)
    detail = " (" + ", ".join("%s %s" % (r, sgn(d)) for r, d in sorted(deltas, key=lambda x: -abs(x[1]))[:3]) + ")" if deltas else ""
    head = T("[docs check] this commit: documents read every session %s characters%s · total %s") % (sgn(dsum), detail, fmt(total))
    if not warns:
        print(head + T(" · no warnings"))
    else:
        print(head)
        for w, todo in warns:
            print("! " + w)
            print("  → " + todo)
    if dsum > 0:
        print(T("  If it grew because the scope widened, tell the user in one line. If it is a pile-up of past events, move them to the archive"))
    return 0


# ---------------------------------------------------------------- installation and settings

HOOK_BODY = T("#!/bin/sh\n# %s: never blocks a commit. Delete this file to remove it.\nroot=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0\nf=\"$root/%s\"\n[ -f \"$f\" ] || exit 0\nfor py in python3 \"py -3\" python; do\n  if $py -c \"import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)\" >/dev/null 2>&1; then\n    $py \"$f\" hook || echo \"[docs check] error in the check script; the commit went through as is\"\n    exit 0\n  fi\ndone\necho \"[docs check] skipped, Python 3 was not found; the commit went through as is\"\nexit 0\n") % (HOOK_MARK, SCRIPT_REL)

HOOK_LINE = 'python3 "$(git rev-parse --show-toplevel)/%s" hook || true' % SCRIPT_REL


def cmd_install(root, args):
    state, path = hook_state(root)
    if state == "other":
        print(T("[docs check] there is already a pre-commit hook, so it was left alone: %s") % path)
        print(T("  To connect the check, put this line before the last exit of that hook (ask the user first):"))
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
    print(T("[docs check] commit hook %s: %s") % (T("updated") if state == "ours" else T("installed"), path))
    return 0


def cmd_init(root, args):
    if load_config(root) is not None and not args.force:
        print(T("[docs check] %s already exists. Use --force to overwrite it") % CONFIG)
        return 1
    read = args.read or detect_read(root)
    for s in args.status or []:
        if s not in read:
            read.append(s)
    old = load_config(root) or {}
    cfg = {
        "rules_version": VERSION,
        "lang": pk_lang.normal(args.lang) or T.code,
        "always_read": read,
        "status_docs": args.status or [],
        "archive": args.archive or [],
        "baseline": baseline_value(root),
    }
    T.code = cfg["lang"]
    for k, v in old.items():
        cfg.setdefault(k, v)   # sections init does not create, such as records and wiki, survive --force
    save_config(root, cfg)
    print(T("[docs check] created %s. Documents read every session: %s") % (CONFIG, ", ".join(read) or T("(none)")))
    return 0


def baseline_value(root):
    if not has_head(root):
        return None
    h = git(["rev-parse", "--short", "HEAD"], root).decode().strip()
    return {"commit": h, "date": date.today().isoformat()}


def cmd_baseline(root, args):
    cfg = load_config(root)
    if cfg is None:
        print(T("[docs check] %s does not exist → init") % CONFIG)
        return 1
    cfg["baseline"] = baseline_value(root)
    save_config(root, cfg)
    print(T("[docs check] baseline: %s") % (cfg["baseline"] or T("(no commit)")))
    return 0


def cmd_rules(root, args):
    if not args.write:
        sys.stdout.write(RULES[pk_lang.normal(args.lang) or T.code])
        return 0
    p = os.path.join(root or ".", args.write)
    text = read_work(root or ".", args.write) or ""
    there = BLOCK_RE.search(text)
    set_lang = (load_config(root) or {}).get("lang") if root else None
    # a block that is already there keeps its language, unless the settings or --lang name another
    lang = pk_lang.normal(args.lang) or pk_lang.normal(set_lang) or (pk_lang.block_lang(there.group(0)) if there else T.code)
    rules = RULES[lang]
    if there:
        new = BLOCK_RE.sub(lambda m: rules, text, count=1)
        how = T("replaced")
    else:
        new = text.rstrip("\n") + ("\n\n" if text.strip() else "") + rules
        how = T("added at the end")
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)
    print(T("[docs check] %s: rules v%s block %s") % (args.write, VERSION, how))
    return 0


def cmd_status_template(root, args):
    sys.stdout.write(STATUS[pk_lang.normal(args.lang) or T.code])
    return 0


# ---------------------------------------------------------------- links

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
    else:
        from fnmatch import fnmatch
        out = [nfc(p) for p in ((load_config(root) or {}).get("links") or {}).get("exclude") or []]
        kept = [t for t in targets if not any(t.startswith(p) if p.endswith("/") else fnmatch(t, p) for p in out)]
        if len(kept) < len(targets):
            print(T("[link check] %d file(s) left out by links.exclude") % (len(targets) - len(kept)))
        targets = kept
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
                    bad.append((rel, i, url, T("missing file")))
                    continue
                if tgt not in tracked and tgt.rstrip("/") not in tracked_dirs:
                    bad.append((rel, i, url, T("only on this device, not in Git")))
                    continue
                if frag and not re.match(r"^L\d+(-L\d+)?$", frag) and tgt.lower().endswith(".md") and os.path.isfile(full):
                    if tgt not in cache:
                        cache[tgt] = anchors_of(read_work(root, tgt) or "")
                    if unquote(frag).lower() not in cache[tgt]:
                        bad.append((rel, i, url, T("missing anchor")))
    if not bad:
        print(T("[link check] %d md file(s), no broken links") % len(targets))
        return 0
    from collections import Counter
    kinds = Counter(w for _, _, _, w in bad)
    print(T("[link check] %d md file(s), %d broken link(s) (%s)") % (len(targets), len(bad),
          ", ".join("%s %d" % (k, n) for k, n in kinds.most_common())))
    if args.all:
        for rel, i, url, why in bad:
            print("  %s:%d  %s  (%s)" % (rel, i, url, why))
    else:
        per = Counter(rel for rel, _, _, _ in bad)
        for rel, n in per.most_common(10):
            print("  %5d  %s" % (n, rel))
        if len(per) > 10:
            print(T("  … %d more file(s). To see them line by line: links --all [path]") % (len(per) - 10))
    return 1


# ---------------------------------------------------------------- copies of the scripts

def ver_tuple(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return ()


def tool_version(text):
    m = re.search(r'^TOOL_VERSION\s*=\s*["\']([\d.]+)["\']', text or "", re.M)
    return m.group(1) if m else None


def tool_copy_warnings(root):
    """Warns when another script copy in the repository has a different version from this pk_docs.py or is of the old kind."""
    res = []
    here = os.path.normcase(os.path.realpath(os.path.dirname(os.path.abspath(__file__))))
    inside = here == os.path.normcase(os.path.realpath(os.path.join(root, "tools")))
    for rel in (RECORDS_REL, WIKI_REL, WEB_REL, LANG_REL) + (() if inside else (SCRIPT_REL,)):
        t = read_work(root, rel)
        if t is None:
            continue
        v = tool_version(t)
        if v is None and rel == RECORDS_REL:
            res.append((T("%s is of the old kind (settings as constants in the file)") % rel,
                        T("python3 <skill>/scripts/pk_docs.py sync --write moves the settings to %s and replaces it with the new version") % CONFIG))
        elif ver_tuple(v) > ver_tuple(TOOL_VERSION) and not inside:
            res.append((T("%s in the repository (v%s) is newer than this skill (v%s)") % (rel, v, TOOL_VERSION),
                        T("Leave the repository's copies alone and check with python3 %s. The user can update the skill when convenient") % SCRIPT_REL))
        elif v != TOOL_VERSION:
            res.append((T("%s (%s) and %s (v%s) have different versions") % (rel, "v" + v if v else T("no version mark"), SCRIPT_REL if inside else T("skill"), TOOL_VERSION),
                        T("python3 <skill>/scripts/pk_docs.py sync --write brings them all to the skill version")))
    return res


def wiki_line(root, cfg, warns):
    """One summary line for a project that uses the wiki. Adds a warning when there are structure errors."""
    if not (cfg or {}).get("wiki"):
        return None
    if not os.path.isfile(os.path.join(root, WIKI_REL)):   # must also work for someone who only received the repository
        warns.append((T("%s has a wiki section but %s is missing") % (CONFIG, WIKI_REL), T("python3 <skill>/scripts/pk_docs.py sync --write")))
        return None
    p = subprocess.Popen([sys.executable, "-B", sibling(root, WIKI_REL), "check"], cwd=root,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, err = p.communicate()
    lines = out.decode("utf-8", "replace").splitlines()
    n = len([l for l in lines if l.startswith("✗")])
    last = [l for l in lines if re.match(r"[✗✓] .*\d", l)][-1:]   # the summary comes last
    if p.returncode or not last:
        warns.append((T("the wiki has structure errors") + (T("(%d)") % (n - 1) if last else ": " + short(err.decode("utf-8", "replace").strip(), 80)),
                      "python3 %s check" % WIKI_REL))
    return re.split(r" — |: ", last[-1], maxsplit=1)[-1] if last else None


def web_pending(root, paths=()):
    """What the web records have not caught up with (lines of pk_web.py pending). None when it could not be looked at"""
    if not os.path.isfile(os.path.join(root, WEB_REL)):
        return None
    p = subprocess.Popen([sys.executable, "-B", sibling(root, WEB_REL), "pending"] + list(paths), cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, _ = p.communicate()
    if p.returncode:
        return None
    return [l.lstrip(u"\u25b3 ").strip() for l in out.decode("utf-8", "replace").splitlines() if l.startswith(u"\u25b3")]


PENDING_TODO = T("Put it on the web, work it into a text for people, or write it in web.internal when people have no use for it. A text or summary whose source changed: correct it, then pk_web.py summaries --ok. All of them: python3 %s pending") % WEB_REL


def web_line(root, cfg, warns):
    """One summary line for a project that uses the web wiki. Adds a warning when the result is out of date or has errors."""
    if not (cfg or {}).get("web"):
        return None
    if not os.path.isfile(os.path.join(root, WEB_REL)):
        warns.append((T("%s has a web section but %s is missing") % (CONFIG, WEB_REL), T("python3 <skill>/scripts/pk_docs.py sync --write")))
        return None
    p = subprocess.Popen([sys.executable, "-B", sibling(root, WEB_REL), "build", "--check"], cwd=root,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, err = p.communicate()
    late = web_pending(root)
    if late:
        warns.append((T("the web records for people have not caught up with the internal documents in %d place(s): %s") % (len(late), " / ".join(short(re.sub(r"\s+", " ", l), 90) for l in late[:3]) + (" …" if len(late) > 3 else "")), PENDING_TODO))
    lines = out.decode("utf-8", "replace").strip().splitlines() or [err.decode("utf-8", "replace").strip()]
    if p.returncode:
        first = [l for l in lines if l.startswith("✗")] or lines
        warns.append((T("Web wiki: ") + short((first[-1] if re.search(r"pk_web\.py build$", first[-1]) else first[0]).lstrip("✗ "), 100), "python3 %s build" % WEB_REL))
        return None
    return re.split(r" — |: ", lines[-1], maxsplit=1)[-1]


def legacy_records_settings(text):
    """Reads the constants of an old records-check.py. Returns (version, settings) only when everything but the constants matches a known template."""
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
        print(T("[docs check] run sync with pk_docs.py from the skill path, not with the repository's copy:"))
        print(T("  python3 <skill>/scripts/pk_docs.py sync [--write]"))
        return 1
    changed, todo, blocked, before_inventory = [], [], [], False
    cfg = load_config(root)
    newer = [(n, v) for n in TOOLS for v in [tool_version(read_work(root, "tools/" + n) or "")] if v and ver_tuple(v) > ver_tuple(TOOL_VERSION)]
    if newer:   # if even one is newer, leave the rest alone too. Mixed with old versions the tools would not fit together
        print(T("  ! the repository's copies are newer than the skill (%s, skill v%s). Nothing was changed") % (", ".join("%s v%s" % x for x in newer), TOOL_VERSION))
        print(T("  → work with the repository's copies. Update the skill and run this again"))
        return 1
    for name in TOOLS:
        rel = "tools/" + name
        src = os.path.join(here, name)
        cur = read_work(root, rel)
        need = (cfg or {}).get("web") or ((cfg or {}).get("wiki") and name != "pk_web.py") or \
            (name == "pk_lang.py" and any(os.path.isfile(os.path.join(root, "tools", n)) for n in TOOLS))
        if not os.path.isfile(src) or (cur is None and not need):
            continue   # tools the repository does not have are not added (setting up the project does that). The internal wiki needs all but pk_web.py, the web wiki all of them, and every tool needs pk_lang.py
        with io.open(src, "rb") as f:
            new = norm_text(f.read())
        if cur is None:
            todo.append(T("%s: missing → v%s") % (rel, TOOL_VERSION))
            if args.write:
                if not os.path.isdir(os.path.join(root, "tools")):
                    os.makedirs(os.path.join(root, "tools"))
                with io.open(os.path.join(root, rel), "w", encoding="utf-8", newline="\n") as f:
                    f.write(new)
                changed.append(rel)
            continue
        if cur == new:
            print(T("  ✓ %s  v%s up to date") % (rel, TOOL_VERSION))
            continue
        v = tool_version(cur)
        before_inventory = before_inventory or (name == "pk_wiki.py" and ver_tuple(v or "0") < (3, 3, 0))
        move = None
        if name == "records-check.py" and v is None:
            known, settings = legacy_records_settings(cur)
            if not settings:
                blocked.append(T("%s is an old copy edited beyond the template. It was left alone: look at the edits and ask the user (if only the settings differ, move them to the records section of %s and run sync --write)") % (rel, CONFIG))
                continue
            if cfg is not None and cfg.get("records") and cfg["records"] != settings:
                blocked.append(T("the constants in %s and the records section of %s differ. See which is right, make them one and run sync --write") % (rel, CONFIG))
                continue
            move = settings
            todo.append(T("%s: constants of the old template (%s) → records section of %s %s") % (rel, known, CONFIG, json.dumps(settings, ensure_ascii=False)))
        todo.append("%s: %s → v%s" % (rel, "v" + v if v else T("old copy without a version mark"), TOOL_VERSION))
        if args.write:
            if move is not None:
                cfg = cfg if cfg is not None else {}
                cfg["records"] = move
                save_config(root, cfg)
            with io.open(os.path.join(root, rel), "w", encoding="utf-8", newline="\n") as f:
                f.write(new)
            changed.append(rel)
    names, lines = old_names(root)
    for f in names:
        todo.append(T("%s: old name in the rule block → docs-as-wiki") % f)
        if args.write:
            t = read_work(root, f)
            with io.open(os.path.join(root, f), "w", encoding="utf-8", newline="\n") as h:
                h.write(BLOCK_RE.sub(lambda m: m.group(0).replace("project-knowledge", "docs-as-wiki"), t, count=1))
            changed.append(f)
    for t in todo:
        print("  %s %s" % ("→" if args.write else "○", t))
    for b in blocked:
        print("  ! " + b)
    for f, i, l in lines:
        print(T("  ! %s line %d calls the skill by its old name: \"%s\" → if it means this skill, change the name to docs-as-wiki") % (f, i, short(l, 60)))
    if before_inventory and (cfg or {}).get("wiki") and "inventory" not in cfg["wiki"]:
        print(T("  ! This version can report files that no document mentions (inventory). If the move to the wiki removed a check like that, or a table of files it read, look in the Git history and turn it on: \"Setting up in an existing project\" in references/wiki.md"))
    if "tools/pk_web.py" in changed and (cfg or {}).get("web"):
        print(T("  ! Building the web wiki again with the new version changes the files that are deployed. Where a push deploys, get the user's approval for the deployment before pushing"))
    if todo and not args.write:
        print(T("[docs check] there is something to replace → same command with --write"))
    elif changed:
        print(T("[docs check] replaced %d file(s). Run check and commit them together") % len(changed))
    elif not blocked:
        print(T("[docs check] all script copies in the repository match the skill version (v%s)") % TOOL_VERSION)
    if not os.environ.get("CI"):
        cfg = load_config(root)
        print_question(root, cfg, move_state(root, cfg, net=False)[0])
    return 1 if blocked else 0


# ---------------------------------------------------------------- start

def no_git(cmd):
    """The folder is not a Git repository. Recommend it once, unless the user already said no ("git": false)."""
    declined = (load_config(os.getcwd()) or {}).get("git") is False
    if cmd != "check":
        print(T("[docs check] must be run inside a Git repository"))
    if declined:
        print(T("[git] the user chose not to use Git in this folder. Do not recommend it again. The check and the move to the new structure do not run without Git"))
        return 0 if cmd == "check" else 1
    d = os.getcwd()
    while not os.path.exists(os.path.join(d, ".git")) and os.path.dirname(d) != d:
        d = os.path.dirname(d)
    if shutil.which("git") and os.path.exists(os.path.join(d, ".git")):   # for example another owner (safe.directory)
        p = subprocess.Popen(["git", "rev-parse", "--show-toplevel"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        why = (p.communicate()[1].decode("utf-8", "replace").strip().splitlines() or ["?"])[0]
        print(T("[git] ! there is a .git here but Git could not read it: %s. Do not run git init. Find the cause first") % short(why, 160))
        return 1
    print(T("[git] ! this folder is not managed with Git → recommend it to the user once, and when they approve, set up the repository. Steps: references/git-setup.md of the docs-as-wiki skill"))
    print("  " + T("Do not run git init before approval. If this is a temporary folder the app gave, recommend choosing a folder on the computer first. If the user says no, write \"git\": false in .pk-docs.json"))
    if not shutil.which("git"):
        print("  " + T("Git is not installed on this device. Installing it is part of what to ask about"))
    return 1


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
    p.add_argument("--lang", choices=pk_lang.LANGS)
    sp.add_parser("baseline")
    p = sp.add_parser("move")
    p.add_argument("action", nargs="?", choices=["start", "next", "changes", "synced", "wait", "done", "later", "web"])
    p.add_argument("text", nargs="?")
    p.add_argument("said", nargs="?", help="with web: where the web records are, or what the user said")
    p.add_argument("--by")
    p.add_argument("--ok", help="what the user said when approving the move")
    p.add_argument("--now", action="store_true", help="the user knows the project is in use and said to do it now")
    p.add_argument("--days", type=int, default=LATER_DAYS, help="with later: ask again after this many days")
    p.add_argument("--mine", nargs="*", help="commits this session made itself, not counted as someone working")
    p.add_argument("--finished", help="who confirmed, and how, that the work behind the recent commits is finished. Uncommitted changes and merges in progress still stop the start")
    p.add_argument("--from", dest="orig", help="the original branch, when it cannot be found by itself")
    p.add_argument("--own")
    p.add_argument("--local", action="store_true")
    p = sp.add_parser("access")
    p.add_argument("what", choices=["repo", "web"])
    p.add_argument("state", choices=["public", "none", "later", "local", "login"])
    p.add_argument("said", nargs="?")
    p.add_argument("--url")
    p.add_argument("--days", type=int, default=LATER_DAYS)
    p = sp.add_parser("rules")
    p.add_argument("--write")
    p.add_argument("--lang", choices=pk_lang.LANGS)
    p = sp.add_parser("status-template")
    p.add_argument("--lang", choices=pk_lang.LANGS)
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
        return 0 if cmd == "hook" else no_git(cmd)
    fn = {"check": cmd_check, "hook": cmd_hook, "install": cmd_install, "init": cmd_init,
          "baseline": cmd_baseline, "rules": cmd_rules, "status-template": cmd_status_template,
          "links": cmd_links, "move": cmd_move, "access": cmd_access, "sync": cmd_sync}[cmd]
    if cmd == "hook":
        try:
            return fn(root, args) or 0
        except Exception as e:  # the hook never blocks a commit, whatever happens
            print(T("[docs check] error during the check (%s); the commit went through as is") % e)
            return 0
    return fn(root, args)


if __name__ == "__main__":
    sys.exit(main())
