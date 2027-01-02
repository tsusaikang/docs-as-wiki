# Setting up and checking documents

Read this when asked "Use the docs-as-wiki skill in this project" (setting up) or "Check the documents with docs-as-wiki" (checking). For shared principles, scope of approval, versions and completion criteria follow the [main instructions](../SKILL.md), and for telling the roles of documents and moving content follow [managing documents](documents.md). This file covers only how to keep documents that are read every session from growing with history.

**Contents**: The design · How to proceed · Preparation (A to D) · 1. Diagnosis · Who can see the project · 2. Correcting the current files · 3. Putting in the devices · Report at the end

## The design

Divide documents into two kinds.

- **Group 1, read and written every session**: instructions, current state, open items.
- **Group 2, looked up only when needed**: past events, finished requirements, detailed procedures for particular tasks, archives.

The size of group 1 is set by the scope the project deals with now and does not grow with the length of its history. Growing because the scope widened is normal. What grew because history piled up moves to group 2. Set no character limit and no mechanical limit such as "the latest few". Keep a short index in group 2 from which one can find what is where. If group 2 is so large that an index is not enough, it can be turned into a [wiki of internal documents](wiki.md), where the category table and lookup commands take the place of the index (only when wanted).

Three things hold this design in the project. Sessions do not make up their own.

| Device | Content | How to create it |
|---|---|---|
| Rule block | "Rules for writing documents (docs-as-wiki rules v2.2)", put word for word into the instruction file (the script sets the version) | `python3 tools/pk_docs.py rules --write <instruction file>` |
| Status document sections | Current state / Open items / Next starting point / Decisions still in force / Where to look | `python3 tools/pk_docs.py status-template` |
| Check script and hook | `tools/pk_docs.py` with `tools/pk_lang.py`, settings `.pk-docs.json`, pre-commit hook | Copy both from the skill's `scripts/`, then `init`, `install` |

## How to proceed

- Do not let the check and the cleanup themselves use a lot. Measure sizes, move sections and check for lost lines with scripts, and sort long documents by headings and search. Use subagents and independent review only where really needed, and then name the files and sections to read.
- If it is unclear whether to keep or move something, keep it. Err on the side of reducing less. There is no target ratio.
- If an instruction file has a section for a particular AI only, do not move or edit sections that are not for the AI working now.
- Keep notes on the working environment of other AIs and devices (how to use Git or tools in that environment and so on) even if the current AI does not use them. If they are inside past records, take them out into a small separate document and point to it from "Where to look" in the status document.
- If who must do what, or when, changes in a rule the user set (sentences written with "must" or "do not", sentences written on the user's instruction), gather the old and new sentences side by side, show them and get an answer before putting them in. This includes dropping a "must" or narrowing who it covers while shortening or merging (moving the wording unchanged to another document does not count). Before committing, compare the rule sentences before and after the cleanup with a script to see that nothing is missing, and do not change such a sentence before getting an answer. Carry out the rest of the cleanup without asking.

## Preparation (projects with Git, when there is something to clean up)

Start the cleanup when nothing is left unpushed and all branches have the same content. Only then can the result be carried to every branch as it is. If that is not the case, do not stop; work through A and B with the user. The request to check the documents is the approval for handling A and B and for bringing the branches together this one time.

**A. Clear unapplied changes**
1. Find uncommitted edits and deletions, untracked new files, stashes, commits not pushed to the remote, and branches that exist only locally. The check brings in new remote commits. Changes that exist only on another device cannot be seen here, so ask the user once whether there is such a device.
2. Show what you found in one table, in groups (path, number, size, what it appears to be), and propose how to handle each. Files that stay in use: put them in the right place and commit. Temporary files, check output and copies identical to what is committed: delete. Files that matter only on that device (device settings, caches, dependencies, build results that can be made again, secrets): `.gitignore`.
3. Handle them as agreed. Delete only what the user agreed to. Commit on the branch where the change was, and push.

**B. Bring all branches to the same content**
1. Merge every working branch into the default branch, then merge the default branch into the others so that they have the same content for the moment, and push. Preserve history and do not force push. If they are already the same, do nothing.
2. Resolve a conflict when it is clear which side to keep, and ask, showing both sides, only where a judgment is needed.
3. List branches that have not been touched for long or look as if they should not be merged, and ask whether to merge them and whether to leave them out of this result too. Delete branches only when asked.
4. Pushing to a branch connected to deployment may be a deployment, so say so first.
5. Working branches another AI made for this cleanup are not included.

**C. Work on a working branch**
1. Create a branch from the default branch with the name of the AI doing the work (for example `docs-check-codex`, `docs-check-claude`). If the name exists, stop and ask. Write the starting commit in the report.
2. Tell the user with emphasis: until the result is applied, it is best not to work on the default branch or other branches where possible. If they change meanwhile, merging gets complicated and moved records may come back.
3. When the work is done, push only the working branch and do not apply it to other branches.

**D. Applying the result (after the user says to apply it)**
1. Merge the working branch into the default branch. If two AIs did the work, only the one the user chose.
2. Merge the default branch into the others. Merge, without overwriting, branches that got commits meanwhile too. After merging, measure the size of group 1 again with `pk_docs.py` to see that moved records did not come back.
3. Push, confirm that every branch has the result, and report.

If there is nothing to clean up (the diagnosis found no problem) or the project already has a v2 rule block, proceed without A to D. If only the rule block is an old version, do just steps 1 and 2 of "3. Putting in the devices".

## 1. Diagnosis

1. Find every document that is read automatically or by custom when a session starts: instruction files (AGENTS.md, CLAUDE.md, GEMINI.md and files they load with `@`), status and handover documents (all of them if there is one per task or branch), requirements and backlog, progress log.
2. Run `pk_docs.py` directly from the skill path to see sizes and warnings, and if there is Git history, compare the early days with now (`git show <commit>:<file> | wc -m`).
3. Check: are dated events or session records piled up in the instructions / is the status document used like a diary / is the same content in two or more places / does a record file pile up for each edit / are values that Git or scripts know copied by hand / are review and checking equally heavy whatever the size of the change / is what was checked locally checked again after deployment / does the AI read or look at screens for checks a script could do?
4. If there are notes that are read only inside a particular AI product (project memory, the product's project instructions or files), see whether facts, decisions, statuses or rules exist only there. If so, include in the cleanup plan moving them to source documents and leaving only the location there. In an orchestrator setup, go by section 1 of [using the skill in an orchestrator setup](orchestrator.md). Also see whether the instruction files lead to the source from each AI ("Connecting to the project's instructions" in the [main instructions](../SKILL.md)).
5. See whether it was cleaned up before: rules against growth that a session wrote in its own words, a size check script of the project's own, an old rule block. Check with the skill's `scripts/pk_docs.py`, not the project's `tools/pk_docs.py`, and look at the versions of the repository copies (`pk_docs.py`, `pk_lang.py`, `records-check.py`, `pk_wiki.py`, `pk_web.py`) with `python3 <skill>/scripts/pk_docs.py sync`.
6. Report in one table and three or four lines, and move on. If there is no problem, say so and edit nothing (if only the devices are missing, put in only the devices). That a project has document tools of its own is not "no problem": go through the warnings all the same, and ask what the check prints under `[ask the user]`.

## Who can see the project

The check looks at two things each time, because both go wrong without anyone noticing.

| | What is right | What the check does |
|---|---|---|
| The repository | The whole project folder is in a GitHub repository that is **private**, and what is committed is pushed | Asks GitHub, without signing in, whether the repository can be seen. Lists commits not pushed, files not committed, files left out by `.gitignore`, and folders that are repositories of their own |
| The web records | Where they are opened is the user's decision: only on this device, or on the web. **On the web, a login stands in front of all of it** | Opens the home page, an inner page and the data files without signing in, and compares what comes back with the built pages |

1. **Repository.** If there is no remote, ask whether to create a private one ([managing a project with Git](git-setup.md)). If it is public, ask whether that is meant. Some are public on purpose. Changing it is the user's decision, and what was public may already have been copied, so if there were secrets in it, say that they have to be replaced. Look at the list of left-out files: secrets and what can be made again belong there, but tell the user about documents or data they would miss.
2. **Web records.** If the instructions or documents already say where they are opened, record that with `access web` instead of asking. Record the address people really open. After recording a login, run the check again so that it is tried.
3. **A `?` is not a pass.** When the check cannot tell, open the address in a browser window where nobody is signed in (if you have no browser, ask the user to look), or look at the setting of the login service (Cloudflare Access and the like). Look at the default address of the hosting service and at previews too, because they often stay open when only the main address is locked. If you could not do that, say that it is not confirmed and what the user can look at.
4. Where you work, the network can sign in by itself (some cloud environments) or refuse an address by itself (a sandbox). Then neither "open" nor "closed" is certain. Check from another place before you say either.

The decisions are kept in the `access` section of `.pk-docs.json` with the user's words: `pk_docs.py access repo public|none|later "..."`, `pk_docs.py access web local|login|public|later "..." --url <address>`.

## 2. Correcting the current files

1. Keep only rules and the document map in the instruction file. Replace the current state with a link to the status document, and move long procedures used only for particular tasks to topic documents without changing the wording, leaving only when to read them.
2. When deleting, even when you delete something because you believe it is already in another document, confirm line by line where that content really is (`mdaudit.py verify`). Do not delete content you cannot find; move it to the right document.
3. Move the status document into the section layout. From all the dated sections, rescue the current state, open items, next starting point, decisions still in force and notes on working environments into the sections, and move the dated sections word for word to an archive document (latest on top). If criteria for this project that the user gave (criteria for writing text or code, things decided against, decisions on terms and notation, things the user said not to do) exist only in past records, raise them to the rules in the instructions or to a criteria document before moving.
4. In requirements and backlog, keep the full text only of open items, and for finished ones only the result and a link ("Moving finished items" in documents.md).
5. Correct links that point to moved sections and sentences such as "follow the section ... above". Find broken links and missing anchors with `pk_docs.py links`. Do not leave those that were broken before this cleanup either: if the target moved, correct it; if it is a file only on this device and not in Git, list it and ask; if it is nowhere, remove the link but leave in words what it pointed to. Do not change anything but links in archive documents, evidence and generated output, and if there are many, report the number per file and ask how far to go.

## 3. Putting in the devices

1. Copy the skill's `scripts/pk_docs.py` and `scripts/pk_lang.py` to the repository's `tools/`. If they are already there, replace them with the new version by `python3 <skill>/scripts/pk_docs.py sync --write` (it also brings `tools/records-check.py` for web records in line, and moves the constants of an old copy to the `records` section of `.pk-docs.json`). If it says a copy was not replaced because it was edited beyond the template, show what was edited and ask.
2. Put in the rule block with `python3 tools/pk_docs.py rules --write <instruction file>`. Delete similar rule sentences that sessions wrote earlier where they overlap with the block, and keep criteria of the project that are not in the block. Delete sentences an old skill put in such as "do not widen a read-only request into writing work", because they contradict rule 8 of the block (record confirmed facts). If it was written on the user's instruction, or if a sentence the user set would become weaker, ask as "How to proceed" says.
3. Create the settings and take the baseline with `python3 tools/pk_docs.py init --read <group 1 files...> --status <status documents...> --archive <archive folder/...>`. It records the language of the project's documents as `lang`; if it guessed wrong, add `--lang en|ko|ja|zh`. After the cleanup commit, take the baseline again with `baseline`.
4. Put in the hook with `python3 tools/pk_docs.py install`. If there is already a pre-commit hook, leave it alone and ask the user whether to add the printed line to that hook.
5. If the project has its own size check script, do not delete it. Report what `pk_docs.py` does in its place and leave it to the user.
6. See that `python3 tools/pk_docs.py` ends without warnings, and commit.

## Report at the end

- **The question under `[ask the user]`, if the check printed one.** It comes last in the reply, with its three choices. Do not answer it for the user by reporting that the existing structure was kept.
- Who can see the project, in two lines: the repository (private or public, what is not pushed) and the web records (this device, behind a login, or public, and whether it was really tried). What was not confirmed is said to be not confirmed.
- Warnings that are left, and for each what the user has to decide. With warnings neither fixed nor explained, do not say that the check is finished.
- Starting commit, working branch and its last commit, whether it was pushed. That it has not been applied to other branches yet.
- What was handled in the preparation: committed, deleted, put in ignore rules, branches merged.
- Characters before and after the cleanup (groups 1 and 2 separately), from the output of `pk_docs.py`.
- What was moved, deleted (with where that content remains) and rescued, one line each. Number of broken links before and after, and the list of files to ask about.
- What was kept because it was unclear.
- Result of comparing rule sentences: a table of old and new sentences whose meaning, strength or scope changed, and whether an answer was given (if none, say none).
- Project criteria raised to rules (from where to where), and what is left because it needs the user's decision.
