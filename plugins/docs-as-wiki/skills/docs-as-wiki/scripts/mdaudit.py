#!/usr/bin/env python3
"""docs-as-wiki 보조 스크립트(문서 인벤토리·절 크기·항목 수·줄 손실 검사).

  mdaudit.py inventory <폴더> [--exclude 패턴 ...]
      폴더 아래 *.md 를 줄·바이트 순으로 표시(.git, node_modules, bin, obj 기본 제외).
  mdaudit.py sections <파일.md> [--level 2]
      해당 레벨 헤딩별 문자 수·줄 수. 어느 절이 비대한지 한눈에.
  mdaudit.py items <파일.md> [--live 정규식] [--done 정규식]
      최상위 불릿('- ' 시작) 블록을 살아있는/완료 로 분류해 개수 보고.
      기본: live = r"^- \\[(미반영|보류|확인|TODO|OPEN)",  done = r"^- ※ .*완료|^- \\[(완료|DONE)"
  mdaudit.py verify --orig <파일...> --new <파일 또는 폴더...>
      정리 전 파일들의 비어 있지 않은 모든 줄이 정리 후 파일 집합 어딘가에 있는지(줄 손실 검사),
      한글 \\uXXXX 이스케이프 여부를 검사.
"""
import argparse, re, sys
from pathlib import Path

SKIP = {".git", "node_modules", "bin", "obj", ".venv", "__pycache__"}


def md_files(root: Path):
    for p in sorted(root.rglob("*.md")):
        if any(part in SKIP for part in p.parts):
            continue
        yield p


def cmd_inventory(a):
    root = Path(a.folder)
    rows = []
    for p in md_files(root):
        if any(re.search(x, str(p)) for x in a.exclude):
            continue
        t = p.read_text(encoding="utf-8", errors="replace")
        rows.append((t.count("\n") + 1, len(t.encode("utf-8")), p.relative_to(root)))
    rows.sort(reverse=True)
    tot_l = sum(r[0] for r in rows); tot_b = sum(r[1] for r in rows)
    print(f"{'lines':>7} {'bytes':>9}  file")
    for l, b, p in rows:
        print(f"{l:>7} {b:>9}  {p}")
    print(f"{tot_l:>7} {tot_b:>9}  total ({len(rows)} files)")


def cmd_sections(a):
    lines = Path(a.file).read_text(encoding="utf-8", errors="replace").split("\n")
    pat = re.compile(r"^#{1,%d} " % a.level)
    cur, n_chars, n_lines = "(머리말)", 0, 0
    rows = []
    for l in lines:
        if pat.match(l):
            rows.append((n_chars, n_lines, cur)); cur, n_chars, n_lines = l, 0, 0
        n_chars += len(l); n_lines += 1
    rows.append((n_chars, n_lines, cur))
    print(f"{'chars':>7} {'lines':>6}  heading")
    for c, n, h in rows:
        print(f"{c:>7} {n:>6}  {h[:100]}")


def blocks(lines):
    out, cur = [], None
    for i, l in enumerate(lines):
        if l.startswith("- "):
            if cur is not None: out.append((cur, i))
            cur = i
        elif l.startswith("  ") or l == "":
            continue
        else:
            if cur is not None: out.append((cur, i)); cur = None
    if cur is not None: out.append((cur, len(lines)))
    return out


def cmd_items(a):
    lines = Path(a.file).read_text(encoding="utf-8", errors="replace").split("\n")
    live = re.compile(a.live); done = re.compile(a.done)
    nl = nd = no = 0; live_lines = done_lines = 0
    for s, e in blocks(lines):
        head = lines[s]
        if live.search(head): nl += 1; live_lines += e - s
        elif done.search(head): nd += 1; done_lines += e - s
        else: no += 1
    print(f"살아있는 항목 {nl}개 ({live_lines}줄) / 완료 항목 {nd}개 ({done_lines}줄) / 기타 불릿 {no}개")
    if nd and nl:
        print(f"완료:살아있는 = {nd/nl:.1f}:1 — 3:1을 넘으면 완료 상세 이관을 검토")


def cmd_verify(a):
    new_lines = set()
    new_files = []
    for x in a.new:
        p = Path(x)
        files = list(md_files(p)) if p.is_dir() else [p]
        for f in files:
            new_files.append(f)
            new_lines |= set(f.read_text(encoding="utf-8", errors="replace").split("\n"))
    bad = 0
    for x in a.orig:
        orig = Path(x).read_text(encoding="utf-8", errors="replace").split("\n")
        miss = [l for l in orig if l.strip() and l not in new_lines]
        print(f"[{x}] 원본 {len(orig)}줄 중 정리 후 어디에도 없는 줄: {len(miss)}")
        for l in miss[: a.show]:
            print("   ", l[:120])
        bad += len(miss)
    esc = re.compile(r"\\u(A[C-F]|[BCD][0-9A-F])[0-9A-F]{2}")
    for f in new_files:
        n = len(esc.findall(f.read_text(encoding="utf-8", errors="replace")))
        if n: print(f"⚠ 한글 이스케이프 {n}건: {f}"); bad += n
    print("결과:", "OK(손실 0·이스케이프 0)" if bad == 0 else f"확인 필요 {bad}건 — 의도한 변경(헤딩·재작성 절)인지 하나씩 대조")
    sys.exit(0 if bad == 0 else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("inventory"); p.add_argument("folder"); p.add_argument("--exclude", nargs="*", default=[]); p.set_defaults(f=cmd_inventory)
    p = sp.add_parser("sections"); p.add_argument("file"); p.add_argument("--level", type=int, default=2); p.set_defaults(f=cmd_sections)
    p = sp.add_parser("items"); p.add_argument("file")
    p.add_argument("--live", default=r"^- \[(미반영|보류|확인|TODO|OPEN)")
    p.add_argument("--done", default=r"^- ※ .*완료|^- \[(완료|DONE)|^- ~~"); p.set_defaults(f=cmd_items)
    p = sp.add_parser("verify"); p.add_argument("--orig", nargs="+", required=True); p.add_argument("--new", nargs="+", required=True)
    p.add_argument("--show", type=int, default=15); p.set_defaults(f=cmd_verify)
    a = ap.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
