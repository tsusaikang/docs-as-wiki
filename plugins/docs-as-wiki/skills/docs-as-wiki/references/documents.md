# Managing documents

Read this when you need to tell the roles of documents, organize or merge them, or organize history. For shared principles, when to apply, scope of approval, versions (A/B/C), finding the impact, repair and completion criteria follow the [main instructions](../SKILL.md). This file covers only the methods.

## Roles of documents and what to protect

Do not decide the purpose by file name alone. Tell it by the role the document declares, how the project instructions mention it, how other documents link to it, and its actual content. If roles are mixed in one file, tell them apart by section.

| Role | Typical file | Question it answers | Read every session? | How it is updated |
|---|---|---|---|---|
| Operating instructions | `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` | How do we work? | Yes | Corrected in place only when a rule changes, nothing appended. The rule block stays word for word |
| Current state (handover) | `STATUS.md`, `HANDOVER.md` | How far are we and what is next? | Yes | **Sections are rewritten** each time (no sections for dates or sessions) |
| Requirements, backlog | `REQUIREMENTS.md`, `TODO.md` | What is the spec of the remaining work? | Open items only | Items are added, finished ones keep only the result and a link |
| Archive | `*-ARCHIVE.md`, `docs/archive/` | What were the details of finished work? | Only when looking something up | Finished details are moved here |
| Log | `SESSION-LOG.md`, progress log | What was done when? | Only when looking something up | Do not start a new one (that goes in commit messages). Keep an existing one as an archive document |
| Waiting for confirmation | `QA-QUEUE.md` | What does a person have to confirm? | Unconfirmed only | Deleted once confirmed |
| Research, design, spec | `<topic>-research.md` | How was one topic judged? | Only when looking something up | Hardly changes once complete |
| Evidence, contracts, transcripts, generated output, product content | Originals, captures, invoices, site text, data payloads | – | – | **Do not edit or merge the content.** Only move the location, after judging and checking references |

There is no size limit. The size of documents read every session is set by the scope dealt with now and does not grow with history. `pk_docs.py` measures size and growth ([setting up and checking documents](doc-check.md)).

By default the cleanup covers duplicates, conflicts and unclear working criteria in the operating instructions, the current state, and checkpoint and handover documents. Read a requirements register to tell the source, but do not move, merge or delete its items on a broad cleanup request alone (only if the project has an archive rule or the user says so). If quoted evidence or original text is mixed into a status document, preserve the wording, speaker, date and source of that part.

### Where judgments differ (examples of applying A/B/C of the main instructions)

- **It was delivered ≠ it needs a version.** The test is "do we have to prove or compare the content of that time later?" A weekly operations report is A, a proposal that was signed off is B.
- **The dates differ ≠ it is an old version.** It is a replacement only when the subject and scope are the same and the content, commit messages or the user's words confirm that one corrects the other. Otherwise keep it as C and ask.
- **Several copies of type A**: decide on one source and confirm that the content of each of the others is somewhere in the source, a log or Git. Move lines found nowhere to a log or archive, and if everything is there, remove the copy with approval. Do not promote it to the archive folder (that is how B is handled).
- **One file is both A and B** (a draft became the approved text): set aside the version as approved as B, and keep updating the working file as A.

## Steps

### 1. Inventory

```bash
python3 <skill>/scripts/mdaudit.py inventory <folder>          # lines and bytes per md file, largest first
python3 <skill>/scripts/mdaudit.py sections <file.md> [--level 3]  # size per section
python3 <skill>/scripts/mdaudit.py items <file.md>             # number of open and finished backlog items
ls -R <folder> | grep -E '_(20[0-9]{6}|backup|bak|old|final|v[0-9]+)'   # candidates for dated or backup copies
git status --short; git log --oneline -15                      # state of the working tree, rhythm of updates
```

(Without the script, use `wc -l` and `grep -n '^## '`.) First see that no other session is touching the same folder and that files you never deleted do not show as deleted.

### 2. Diagnosis: six signs

| Sign | How to recognize it | Typical remedy |
|---|---|---|
| The status section became a diary | The "current state" section is piled up with blocks by date or session | Move into the section layout, and the original blocks to an archive document |
| Finished details remain | Far fewer open items than finished ones | Move finished details that open items do not refer to into the archive, leaving one line and a pointer |
| A rule written twice or contradicting | The same rule is in two documents and only one was revised | Decide on one source and turn the others into pointers |
| Used-up entries left in a growing list | More than half are struck through or marked done | Move the used-up ones to an archive or log |
| Outdated descriptions | Abolished workflows, old paths, tools with changed names | Correct to the present, but tell apart values kept on purpose as history (marked as not to be touched) |
| Copies everywhere | Several files with date, backup, final or v2 suffixes | Judge by A/B/C and handle |

Make one table of lines, signs, judgment (A/B/C) with reason and expected remedy per file, show it, and ask for the scope (everything / only large files / diagnosis only) and where to move things ("Scope of approval" in the main instructions).

### 3. Doing it

Order: large mechanical moves → rewriting → moving files and updating references → updating pointers. Do moves with a fixed rule in Python, and read and write by hand only rewriting that needs judgment.

- **Moving finished items (backlogs)**: grep the ID of a finished block in the full text of open items. If it is mentioned even once, keep it; otherwise move it. In the text leave one line, `first sentence (details → <archive>)`. Do not move items whose references could not be checked (including references from code, issues and outside documents).
- **Status section into the section layout (A)**: from all date and session blocks, rescue the current state (current milestone, work that can start and constraints on order, recent changes of direction), open items (including waiting for input), next starting point, decisions still in force and notes on working environments, and write them in the sections of the same file (`pk_docs.py status-template`). Old blocks go word for word to an archive document (latest on top). There is no target number of lines. Do not leave a dated copy before rewriting (commits do that).
- **Rule sections**: compare with the source and bring differing sentences in line with it, and replace duplicate sections with one line, "the source is X; here is only what X does not have", and what is left.
- **Moving and archiving versions**: for each move, grep the old path in the whole repository and correct links, tables of contents, script inputs, relative image paths and evidence of record pages (`record-meta`) together. Relative links inside the moved file also follow the new location. See whether the Git-ignored state also applies to the new path (`git check-ignore -v`) and that it does not end up in a public folder or build target.
- **Head of a new or moved file**, 3 or 4 lines: where and when it was split off, what the source is, where new content goes.
- **From light guidance down to the evidence**: starting guides, tables of contents and the document map show briefly the scope of each topic, for which questions or changes to look at it, and where the detailed source is. Do not copy detailed facts and history into guidance. If the guidance itself gets large, divide it by area of work so that one follows top guidance → topic and section → original evidence. Point links at the section or stable ID that really has the explanation where possible. Leave the official name, abbreviation and confirmed aliases that people would search for once, in a natural place in the source. Do not merge people or transactions as the same by guesswork, and leave clues that tell apart cases with similar names but different subjects or periods.
- **Splitting and moving sections**: do not cut by number of lines or a fixed length. Decide whether to keep separate or merge by "What should be a document and what should not" in [wiki](wiki.md). Keep with the moved section the subject, period, premises and sources needed to interpret it.
- Sources tied to a running path (data, settings and ID mappings that scripts read) and builds, caches and dependencies (`node_modules`, `.venv`, `dist`, lock files) are not part of the cleanup.

### 4. Verification

```bash
python3 <skill>/scripts/mdaudit.py verify --orig <files before> --new <folders and files after>   # no lost lines
grep -rn '<old path or old file name>' <folder>          # no references left for each moved file
git status --short; git diff --stat                  # type C content unchanged, no unintended change of tracked/ignored
```

- No lost lines: everything written before the cleanup must be somewhere after it. `verify` compares whole lines first, and a line that was divided sentence by sentence and cell by cell, and shows only the parts it found nowhere. Only lines changed on purpose (headings, rewritten sections) are exceptions, and they are listed in the report. `verify` also finds text saved by accident as `\uXXXX` escapes.
- Whether the earlier version you will report as kept under B really is at the archive path or commit hash.
- Read a rewritten document from start to end to see that the order and the pointers match the actual file names.
- If it is not a repository, make `_backup-YYYYMMDD/` for this one cleanup, and delete it with the user's confirmation after verification (do not promote it to a version).

### 5. Commit and preventing recurrence

Commit step by step (push too if the project rules go as far as push). To prevent recurrence, a session does not make up rules but uses "Putting in the devices" of [setting up and checking documents](doc-check.md): rule block, status document sections, `pk_docs.py` and the commit hook, baseline. Keep only the project's own criteria (for example, no dated copies for type A) separately in the instructions.

## Common traps

- A struck-through (~~) item is often "history of a decision that was reversed". Move it to a history file, but do not delete it.
- The list of sources is buried in the middle of a status section. Move it, but leave pointers in both the rule document and the status section.
- Do not mistake a sentence that keeps an old name on purpose (such as cleaning up an old registration) for an outdated description and change it.
- "Let's make a copy before editing": a dated copy of type A is the next thing to clean up. Commits keep the history.
- "It must be in Git, so it can be deleted": do not say it is preserved before checking with `git ls-files` and `check-ignore`.
- Wanting to reduce everything at once: there is no target ratio. Reduce only what grew in proportion to history and duplicates, and keep what is unclear. Leave in the report what needs a person's judgment.
- The purpose of an archive is to reduce the active context. Do not increase the total and the duplicates by copying everything. State that moved content is historical so that it does not read like an active document, and do not manage the current state in the archive.
