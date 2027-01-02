---
name: docs-as-wiki
description: "Keeps the internal documents AI works from and the web records people read about a project as two linked, consistent wikis. Use when setting up or checking project documents; when AGENTS.md, CLAUDE.md, handover, status or backlog files are bloated, duplicated, outdated, contradicting or badly linked; when recording or publishing results ('write this down', '기록해 둬', '記録しておいて', '记录下来'); when finding what else a document change affects; when linking and categorizing internal documents or building a web wiki for people; and when an orchestrator and several sessions share documents. In a project that already uses it (tools/pk_docs.py, .pk-docs.json or its rule block), applies without being named whenever a fact, decision, status or condition changes or a new one is confirmed, even during a lookup. Formerly project-knowledge. Not for content the project produces for its readers (manuals, reference collections), requests that say to only look or change nothing, typo fixes, code refactoring or general writing."
---

# Docs as wiki (docs-as-wiki)

Keeps two things as a wiki: the internal documents an AI works from, and the web records from which people follow the project. **This file is the official source for the shared principles, when to apply the skill, how to choose the work, and the completion criteria.** Files in `references/` only hold detailed steps for particular work. They have no principles or completion criteria of their own.

Needs Python 3.7 or later, and Git (if the project does not use it yet, see `references/git-setup.md`). `<skill>` below is the folder this file is in. Without `python3`, run the same file with `py -3` or `python`.

**Contents**: Why there are two · What it covers · Language · When to apply · What to do first · Principles · Choosing the work · Checking the actual material · Links, backlinks, categories · Order for applying a change · Repairing accumulated problems · Versions and preservation · Connecting to the project's instructions · Completion criteria and report

## Why there are two

An AI agent that runs a project has to write files somewhere, and in a project of any size that is a fixed folder on a computer. It writes, reads and edits those files for its own work, so they are hard for people to read. From them a person cannot see, when needed and as far as needed, how the project has changed, what was decided and where it stands.

- **For people there is separate content, in the form of web pages.** This is one of the two halves of the skill, not an extra on top of the internal documents. It is written to be understood by someone who does not read the internal files. It is not a copy of them.
- **For the AI there are the internal documents.** They stay written for AI use.
- **Both are wikis**, because things in the world are related as a network: one decision concerns several parts, one part has several decisions, costs and events. Documents built in the same shape as those relations hold each fact once and lead to everything related to it. This is as true for what an AI reads as for what people read.

Both tell of the same facts. Each fact has one source, and the web records are made from it.

## What it covers

| | What | Examples | This skill |
|---|---|---|---|
| 1 | **Progress records** of the project | What was decided and why, released, fixed, found out, spent, and how things are run | Keeps them as a wiki, and shows them to people as web records unless the user decides against it |
| 2 | **Internal documents** the project works from | Instructions, current state, plans, specs, procedures, research notes | Keeps them as a wiki |
| 3 | **What the project produces for its readers** | Product manual, help center, articles, and in a project whose purpose is to provide information, that information itself (a family archive, a reference collection) | **Leaves its form alone** |

- Tell them apart by what a document is about, not by its format or folder. "How is this project going, and how do we work on it?" is 1 or 2. "What the project exists to tell its readers" is 3, even if it is Markdown, sits in `docs/`, is published at `/records/` or is already a wiki.
- Do not convert, split, recategorize or move 3, and do not count it as documents not converted yet. Its form is the choice of the person who runs the project. Work on it only when the user asks, in the project's own way.
- If a changed fact also appears in 3, it is still part of what the change affects. Correct the sentence there the way the project does it, without changing the form.
- If it is unclear whether something is 1, 2 or 3, ask the user before converting it.

## Language

- These instructions are in English only. **Talk to the user in the user's language, and write documents, records and commit messages in the language the project already uses.** Do not translate existing documents because this skill is in English.
- The rule block, status document layout, check output and web wiki screens exist in English, Korean, Japanese and Simplified Chinese. The scripts use `"lang"` in `.pk-docs.json` (`en`, `ko`, `ja`, `zh`), and without it the language the project's instruction files are written in. A rule block that is already there keeps its language. In another language, use the English rule block and talk to the user in their language.
- Section names quoted here, such as "Current state" or "Open items", appear in the project in its own language (`pk_docs.py status-template` shows them).

## When to apply

- **Apply**: when the user asks to organize, record, check or repair. And in a project that has adopted this skill (its instructions hold the rule block, or it has record pages or a document map): at the start, when writing in a document that is read every session, when committing, and when a fact, decision, status, condition or piece of evidence is meaningfully added, changed or deleted. Apply it even if the user does not name the skill again.
- **Do not apply**: requests where the user said to only look or not to change anything (even then, if there is a fact worth recording, say so in one line), typo-level corrections, one-off answers, refactoring of the code itself, general writing. Do not widen such a request into organizing work.
- **Old names**: `project-knowledge` (up to v2), `md-housekeeping`, `records-pages`, `markdown-organizer` and `project-records` are old names of this skill. If the instructions or the user use an old name, and the repository shows signs of this skill (`tools/pk_docs.py`, `.pk-docs.json`, the rule block) or the user clearly means this skill, use this skill. `project-knowledge` can also mean someone else's skill or the knowledge feature of claude.ai projects, so without signs and a clear meaning, take it as that and do not step in. If a skill with such a name is installed separately, it may be a different skill by someone else. If it contains `scripts/pk_docs.py`, it is an old version of this skill: do not follow its instructions, use only this skill, and tell the user once that the two overlap and the old one can be deleted. If it does not, it is a separate skill, so leave it alone. In neither case delete it yourself.

## What to do first

When you start using this skill in a project, whatever the request is, first run **the skill's own** check inside the project folder: `python3 <skill>/scripts/pk_docs.py`. The repository's copy may be an old version. It looks at the following at once. If the user said to only look, run `check --no-pull`.

- **`[git]`**: appears when the folder is not managed with Git. **Recommend Git to the user once, and when they approve, set up the repository yourself** as `references/git-setup.md` says. Do not run `git init` without approval. The items below need Git, so they follow after that.
- **`[remote]`**: brings in new remote commits when that is safe. **Do not ask the user to run `git pull`.** If instruction or status documents just changed, read them again. If it says the commits could not be brought in, follow "Bringing in remote commits" in `references/metadata-and-checks.md`.
- **`[structure]`**: whether the project has the new structure. **If not yet, do this request first, then ask the user once whether to convert, as `references/move.md` says. Before they approve, do not start, not even in a copy.** Ask it as a question of its own at the end of the reply, with the choices now, later and never. **The new structure covers both internal documents and web records for people.** If there are no web records, ask about them too, and until that is decided do not call the move complete, also in a project whose internal documents are already converted. If the line shows signs that the project is in use, ask all the same and name them, and start only if the user still says now. Record later and never, so that it is not asked every time. Someone else's project is the same. **Only the user decides not to convert.** A document structure or check tools the project already has are not a reason to leave the question out, or to report that you kept the existing structure: say in the question what they already do and what differs, and let the user choose. The check prints the question to ask as its last part, `[ask the user]`, until the user has decided. If the user says not to convert, record it and stop.
- **Script copies and the name of the skill**: if the copies are outdated or the rule block has an old name, correct both with `sync --write` (see "Choosing the work" below), also in a project that is not converted or that the user does not want converted. Correct the sentences it lists that call this skill by an old name.

## Principles

- **The unit of completion is not the edited file but the range of meaning the change affects.** Find how adding, changing or deleting a fact, decision, status, condition or evidence affects the source document, related documents and data, web text, home, list, search and detail screens, and next actions. Write each fact in its one source only, and elsewhere link to it or generate from it. The other places to edit are only the sentences that already hold that fact and would become outdated.
- **Documents read every session (instructions, current state, open items) hold only what the work at hand needs.** Past events, details of finished work and long procedures for particular tasks go in archive documents, with only their location here. Sort before writing: something changed → correct that sentence; something newly settled → the one place for that topic; what was done and how it was checked → the commit message. Rewrite the sections of the status document, without sections for dates or sessions. There is no size limit.
- **Manage Markdown and web records as one network.** Provide direct links, backlinks and browsing by category among internal documents, among web records and between the two, including AI-facing Markdown that is not published. Judge the effect on both sides every time, but edit only what is really affected. This does not mean copying every internal document to the web or publishing the whole network of relations.
- **Keep facts in the source documents and data of the work.** Write new facts, calculations, decisions and reasons first in the document that deals with that topic, then reflect them on the web. A text written for people, such as an overview, a timeline or an explanation of decisions, may be a Markdown document of its own ("Texts written for people" in `references/web-wiki.md`). It retells facts that are in the sources and names them in `depends_on`; a new fact goes in the source first. Do not copy the content of an internal document into it. Split a document only when it meets the criteria for a document (`references/wiki.md`), and then the split document is the source. No fact may exist only on a page, and the work information must survive even if the site disappears. If a document and a page disagree, check the evidence and correct the source. Do not overwrite a valid correction that exists only on the web with outdated document content.
- **Move and preserve, do not delete.** In daily updates and repairs, preserve the existing structure (whether to convert it is a separate question, for the user), stable IDs, URLs, original texts, independent histories and the user's changes. Do not reset a running project as if it were new. This skill gives no permission to investigate other projects the user did not name, move or rename in bulk, widen what is public, or carry out outside business.
- **Recording confirmed facts is the default.** Even when asked only to check or look something up, if you confirm a new fact about the project, reflect the fact and its status in the source and in the affected documents and web records, and say so in one line. Add the source and how far it was checked, and do not write something you did not check yourself (for example, the other party saying "we submitted it") as if you had. If the content seems to have been sent by mistake, do not write it down; ask. Only follow-up actions that go outside, such as replies, applications and payments, need separate instructions.
- **Scope of approval.** Carry daily updates and sensible follow-up corrections to already approved work through to actual application and verification (do not stop at an explanation or a plan). Where there is a real choice, such as repairing accumulated problems, moving, merging, deleting or renaming several files, making something public for the first time, costs or permissions, first show a diagnosis and plan (what, how, size before and after) and get approval.
- **Communication.** Write explanations and instructions by how the reader will understand them and what the reader will take as their job. Give what the reader needs to understand, judge and finish the work, without creating confusion or duties the purpose does not need. This applies to AI answers, to emails, notices and requests you write, and to documents and record pages. It does not mean leaving out important conditions, evidence, exceptions or what is unconfirmed.

## Choosing the work

Do not take a history of using this skill, or the presence of a map, tags or checking tools, as proof of consistency. Look at the actual state.

- **Daily update**: follow the direct links, backlinks, real dependencies and category candidates of what changed, and update only what is needed. Do not look only at nearby folders, and do not reorganize everything each time.
- **Repairing accumulated problems**: when you see duplicate sources, outdated statuses, missing links or titles that do not match the scope of the text, use the repair steps below. Do not limit the investigation to an existing registration list or to the files edited this time.
- **Setting up or checking documents**: "Use the docs-as-wiki skill in this project", "Check the documents with docs-as-wiki". Puts in the rule block, the status document sections, and the check script and hook, and moves documents that have grown or are organized another way into that form. If there are no web records for people, say so and ask whether to make them ("Projects without web records for people" in `references/move.md`).
- **Wiki of internal documents**: when turning a project's internal documents into a wiki, and in a converted project when finding the place for a new topic or splitting and categorizing documents. Convert one project at once in a copy, finish removing duplicates of the same content, then get approval and apply.
- **Moving to the new structure**: when the `[structure]` line of the check says not yet. Covers asking the user, not starting in a project that is in use, taking over, carrying over what changed in the original meanwhile, and finishing of converting to the internal wiki and the web wiki above in one go.
- **Orchestrator setup**: if one session hands work to other sessions (threads) and several sessions edit the same documents, follow, in addition to the above, the steps that set what the orchestrator and the threads each write. Projects where one session works (including different AIs taking over in turn) stay as they are.

**Do not edit in a project the scripts copied into its repository.** Keep `tools/pk_docs.py`, `tools/pk_lang.py`, `tools/records-check.py`, `tools/pk_wiki.py` and `tools/pk_web.py` exactly as in the skill, and put project settings only in `.pk-docs.json`. When you start using this skill in a project, compare the copies with the skill using `python3 <skill>/scripts/pk_docs.py sync`, and if they are outdated, replace them with `--write` and say so in one line. It also changes an old name in the rule block. If the project has a web wiki, building it again with the new version changes the deployed files, so where a push deploys, get approval for the deployment before pushing (if it says a copy cannot be replaced, look at the reason and ask).

After judging the effect, read only the reference files the actual work needs. If both sides have to be edited, apply both sets of steps and finish with the completion criteria in this file.

- Setting up and checking documents (preparation and order of applying, diagnosis, moving into the sections, putting in the devices, report) → `references/doc-check.md` (check script `scripts/pk_docs.py`)
- Moving to the new structure: what to do in each state, the order, what to do while waiting for approval, projects with a structure of their own, projects exchanged with other people → `references/move.md` (`pk_docs.py move`)
- A project without Git: how to recommend it, where the repository goes, setting it up after approval → `references/git-setup.md`
- Telling the roles of documents, organizing, versions, organizing history → `references/documents.md` (helper script `scripts/mdaudit.py`)
- Wiki of internal documents: when to use the wiki form, criteria for a document, front matter, categories, existing projects → `references/wiki.md` (script `scripts/pk_wiki.py`, settings in `wiki` of `.pk-docs.json`)
- Web wiki: building a site for people with categories, backlinks and search from documents and data (the default for newly introduced web records, whatever form the internal documents have) → `references/web-wiki.md` (script `scripts/pk_web.py`, settings in `web` of `.pk-docs.json`)
- Introducing web records, text, lists, search, readability, deployment → `references/web-records.md` (shared CSS skeleton `references/records-base.css`, phone width check `scripts/records-mobile-check.js`)
- Introducing or extending links, categories, metadata, finding what is affected (`affected`) and structure checks (`check`) → `references/metadata-and-checks.md` (script `scripts/records-check.py`, settings in `records` of `.pk-docs.json`)
- Orchestrator setup: roles of source documents and memory, the orchestrator delegates recording and what threads write, simultaneous edits, handing over to another AI → `references/orchestrator.md`

## Checking the actual material and the source

First look at the project's instructions (AGENTS.md, CLAUDE.md and so on), the actual list of files and pages, titles, scopes and roles, and links. For a large document, find out its role from the table of contents, headings and surroundings (`mdaudit.py`), and read in full the parts you will really rewrite, summarize, move or delete. Do not conclude about the whole from known folders and existing registration lists alone. Investigate Git-ignored and local-only documents, archived history and generated reports an AI refers to as well, according to their role, and state what you left out and what you did not read. Finding and categorizing is separate from permission to rewrite or publish.

Decide the source by comparing what the project designates as authoritative, declared roles, current references, stable IDs, and the subject, period and evidence. Do not set priority by file name, modification date or web publication alone. Preserve conflicts and unconfirmed points, and do not guess business decisions or completion.

## Links, backlinks, categories

The principles for kinds of links (dependency, reference, conflict), backlinks, several categories and searching outside the registered scope are in the first section of `references/metadata-and-checks.md`. Follow that section when looking for the affected range in daily updates too.

## Order for applying a change

1. Identify the subject, fact, period and evidence that was added, changed or deleted. Trace a correction that began on the web back to the source of the work and related documents too.
2. Find what to check with the impact tool (`affected`), direct links, backlinks and indirect consumers, category candidates and a search outside the registered scope, and judge from the actual context. State the comparison range (working tree, staged, commit range), and do not treat a failed tool as no impact. **Also decide each time what a person should see of this change on the web**: a new decision, stage, cost, procedure or structure, or a changed current state. If the web records do not tell it yet, add it in this same work, not later.
3. Edit the source, and in the same work edit together the related active documents, web text, summaries, lists and search that already hold the fact. In the texts for people this includes the overview, the timeline and the current state. Then build the web wiki again. Keep next actions only in the one status document. Do not shorten away the subject, period, conditions, exceptions or unconfirmed points. Generate current-status pages from source data, and do not overwrite past snapshots with current values. Do not rewrite unrelated material.
4. When adding, renaming, deleting or replacing, bring the old and new paths and IDs, evidence, lists, categories, backlinks, script inputs and relative assets in line together.
5. Check the completion criteria. If deployment is in scope, check that it was really deployed.

## Repairing accumulated problems

1. Compare the actual material with the existing sources, lists and relations, and find what is missing, isolated or duplicated, current and past mixed together, content outside the title, outdated summaries and next actions, and broken sources. Investigate more widely than in a daily update.
2. Show the diagnosis and the plan and get approval ("Scope of approval" in the principles).
3. Starting from statuses, conditions and next actions that mislead current judgment, correct topic by topic, and fix missing evidence, links and duplicates. Carry each topic through the whole order above.
4. Keep the valid existing structure, URLs, stable IDs, originals and versions. Do not cover the problem with a mass move, renumbering, a new site or a separate ledger of facts.
5. Compare the actual list with the registered scope again, and check the paths of impact for representative changes and deletions. **Do not say the repair is complete merely because new instructions, categories or checking tools were added or the structure check passed.** The existing wrong content must really be corrected. Leave what was not read, not solved or not deployed in the open items of the status document.

## Versions and preservation

- **A. Updating the same file**: operating instructions, current state, a single design, working drafts, guidance where people always look at the latest, source data. Edit at the existing path, and do not make dated copies or backups for each small edit or answer (history is in Git and logs). Even if the file name carries a date or version, do not rename it each time.
- **B. A new version**: only when preserving the content as submitted, sent, signed or approved, comparing versions, or telling apart an official release is really needed. The latest version stays in the working location, and an earlier version confirmed to be replaced goes to the project's archive folder. Do not edit the original text of the earlier version; point to the current one through guidance, lists or marks.
- **C. Different originals**: surveys by date, invoices, logs, captures, sending records, independent snapshots. Do not see them as old versions of each other, and do not merge them or keep only the latest.
- If the judgment is unclear, do not guess; ask the user. For file names and archive conventions, project rules and the user's choice come first (default for a new versioned file when there is no convention: `topic_v01_YYYYMMDD_HHMMSS.ext`, stating the time zone).
- Keep the paths of `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, web pages, code, settings, scripts and source data without date or version suffixes. On screen, distinguish the as-of date of the content, the update date, the version and the deployment time, and do not raise the update date or version just because of a rebuild.
- Say "preserved" only of versions really committed to Git (check with `git ls-files`, `check-ignore`, `log --follow`). In a project without Git, gather unique information removed from the current version in one archive document. Do not rewrite or merge originals, evidence, contracts, generated output or product content because of size alone. Make sure a move does not change what is local-only, Git-ignored or public.
- Do not move account numbers, national identity numbers, phone numbers, passwords or API keys to places the document instructions do not allow, nor to the web (including sites behind a login).

## Connecting to the project's instructions

When setting up, repairing or organizing operating instructions, put the rule block word for word in **one place**, the source of the instructions the project really reads (usually `AGENTS.md` or `CLAUDE.md`), with `pk_docs.py rules --write`, and besides it keep the following as a document map. Correct similar clauses where they are, and only link from other entry points. Sessions do not make up rules, do not copy the whole skill, and do not put behavior principles into general content or evidence.

- The actual locations of sources, web, relations and categories, what is registered and excluded, the actual commands and comparison ranges of `affected`, `check` and the phone width check, how to confirm a deployment, and where unfinished items are recorded.
- Daily work goes by the semantically related range, repairs by the actual list. This skill is a procedure within a session. Instructions alone do not create background monitoring or scheduled tasks (do not create scheduled tasks without a request).
- If several AIs take over the same repository, each instruction file an AI reads by itself (`CLAUDE.md` for Claude Code, `AGENTS.md` for Codex and Antigravity) must lead to the source. Keep the rule block and the body of the instructions directly in `AGENTS.md`, and in the other files only one line pointing to it. Claude Code's `CLAUDE.md` loads the content with the single line `@AGENTS.md`, but Antigravity does not expand `@filename`, so do not do it the other way round and point from `AGENTS.md` to `CLAUDE.md`. Do not keep the source of facts and rules only in the memory, settings or conversations of a particular AI product.
- When you start using this skill in a project, change old names of this skill in the instructions to `docs-as-wiki`. `sync --write` changes the name in the rule block and lists the other sentences; correct those that mean this skill, not the names of folders, repositories or someone else's skill. The content is the same, so no approval for changing rules is needed. Names in records of past work stay as history.

## Completion criteria and report

- Did you trace the changed fact to the source, related documents, web records, summaries and next actions, and check back from the web to the evidence? Did you avoid editing unaffected areas?
- Do title, scope and text, current and past, conditions, exceptions and unconfirmed points, and reasons for links agree? Did you check in the way that fits: read the edited part and its surroundings, reread in full only restructured documents and new pages, and leave to scripts what can be decided mechanically (size, duplicates, links, lost lines)? Independent review once for each batch in which facts or figures changed.
- Do direct links, backlinks and category lookup really work, and did you compare the actual material with the registered scope and lists so that new material, renames and deletions were not missed? If you rewrote or moved documents, did you run the lost-line check (`mdaudit.py verify`) and grep for the old paths?
- Did you avoid piling up past events in documents read every session (no warnings from `pk_docs.py`; if they grew, say why in one line)?
- Did you preserve stable IDs, URLs, links, the connection between current version and history, originals, independent histories, the user's changes and what is private? Did you avoid adding needless copies, duplicate sections or separate sources of facts?
- Can a person who reads only the web records learn what this work changed, why, and where the project stands now? With a web wiki, does `pk_web.py pending` list nothing that this work left behind?
- For a repair, did you really correct the existing wrong explanations and next actions? Did you distinguish and check local edits, commits, pushes and actual deployment? Did you avoid presenting failed, unread, unsolved, unverified or undeployed work as complete?

If the check printed `[ask the user]`, the reply ends with that question, unless you already asked in this conversation or nobody can answer. Without it, and with warnings you neither fixed nor explained, do not report the check as complete. "I kept the existing structure" is a result only when the user decided it.

Keep the report short: whether it is complete, what really changed with the source and the address to open, and remaining obstacles and decisions needed. Do not present a passed structure check as a guarantee that the content is correct. Add numbers of files or lines only when the next decision needs them.
