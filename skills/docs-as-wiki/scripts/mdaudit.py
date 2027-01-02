#!/usr/bin/env python3
"""docs-as-wiki helper (document inventory, section sizes, item counts, lost-line check).

  mdaudit.py inventory <folder> [--exclude PATTERN ...]
      Shows *.md under the folder by lines and bytes (.git, node_modules, bin and obj are excluded by default).
  mdaudit.py sections <file.md> [--level 2]
      Characters and lines per heading of that level, to see at a glance which section is bloated.
  mdaudit.py items <file.md> [--live REGEX] [--done REGEX]
      Sorts top-level bullets (starting with '- ') into open and finished ones and reports the counts.
      The defaults cover common English, Korean, Japanese and Chinese markers such as [TODO], [미반영], [未対応], [待办] and [DONE], [완료], [完了], [完成].
  mdaudit.py verify --orig <files...> --new <files or folders...>
      Checks that every non-empty line of the files before cleanup exists somewhere in the files after it (lost-line check).
      A line that was divided is compared sentence by sentence and cell by cell, and only the parts found nowhere are shown,
      and looks for \\uXXXX escapes of Hangul, kana and Han characters.
"""
import argparse, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pk_lang import T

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
    cur, n_chars, n_lines = T("(before the first heading)"), 0, 0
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
    print(T("open items {0} ({1} lines) / finished items {2} ({3} lines) / other bullets {4}", nl, live_lines, nd, done_lines, no))
    if nd and nl:
        print(T("finished:open = {0}:1. Above 3:1, consider moving the details of finished items out", format(nd/nl, ".1f")))


def plain(s):
    """Text without list marks, heading marks, emphasis and link targets, so that only the wording is compared"""
    s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"^\s*(?:#{1,6}\s+|[-*+]\s+|\d+[.)]\s+|>\s*)+", "", s)
    return re.sub(r"\s+", " ", re.sub(r"\*\*|__|`", "", s)).strip()


def parts(line):
    """Sentences and table cells of one line"""
    cells = line.strip().strip("|").split("|") if line.lstrip().startswith("|") else [line]
    out = [plain(x).rstrip(".。") for c in cells for x in re.split(r"(?<=[.!?])\s+|(?<=[。！？])", plain(c))]
    return [x for x in out if re.search(r"\w", x)]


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
    whole = "\n".join(plain(l) for l in new_lines)
    pieces = {p for l in new_lines for p in parts(l)}
    found = lambda p: p in pieces or (len(p) >= 12 and p in whole)   # a short part must stand on its own, or it would match anything
    for x in a.orig:
        orig = Path(x).read_text(encoding="utf-8", errors="replace").split("\n")
        gone = [l for l in orig if l.strip() and l not in new_lines]
        miss = [(l, [p for p in parts(l) if not found(p)]) for l in gone]
        miss = [(l, ps) for l, ps in miss if ps or not parts(l)]
        print(T("[{0}] of {1} original lines, lines with something that is nowhere after the cleanup: {2}", x, len(orig), len(miss)))
        if len(gone) > len(miss):
            print(T("  {0} line(s) were divided or moved into other lines, and every part was found", len(gone) - len(miss)))
        for l, ps in miss[: a.show]:
            for p in ps or [l]:
                print("   ", p[:160])
        if len(miss) > a.show:
            print(T("    … and {0} more line(s). To see them: --show {1}", len(miss) - a.show, len(miss)))
        bad += len(miss)
    esc = re.compile(r"\\u(?:(?:A[C-F]|[5-9BCD][0-9A-F]|4[EF])[0-9A-F]{2}|30[4-9A-F][0-9A-F])")
    for f in new_files:
        n = len(esc.findall(f.read_text(encoding="utf-8", errors="replace")))
        if n: print(T("⚠ {0} escaped character(s): {1}", n, f)); bad += n
    print(T("Result:"), T("OK (no lost lines, no escapes)") if bad == 0 else T("{0} to look at: compare one by one whether each change was intended (headings, rewritten sections)", bad))
    sys.exit(0 if bad == 0 else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("inventory"); p.add_argument("folder"); p.add_argument("--exclude", nargs="*", default=[]); p.set_defaults(f=cmd_inventory)
    p = sp.add_parser("sections"); p.add_argument("file"); p.add_argument("--level", type=int, default=2); p.set_defaults(f=cmd_sections)
    p = sp.add_parser("items"); p.add_argument("file")
    p.add_argument("--live", default=r"^- \[(미반영|보류|확인|TODO|OPEN|未対応|保留|要確認|待办|待确认)")
    p.add_argument("--done", default=r"^- ※ .*완료|^- \[(완료|DONE|完了|完成)|^- ~~"); p.set_defaults(f=cmd_items)
    p = sp.add_parser("verify"); p.add_argument("--orig", nargs="+", required=True); p.add_argument("--new", nargs="+", required=True)
    p.add_argument("--show", type=int, default=15); p.set_defaults(f=cmd_verify)
    a = ap.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
