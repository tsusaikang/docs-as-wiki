# Moving to the new structure

Read this when the `[structure]` line of the check command says "not converted to the new structure yet" or "the move has stopped". The new structure is two things. Internal documents are a [wiki](wiki.md) in which each topic has only one place for its content, and the web records people read are a [web wiki](web-wiki.md) built from them.

**Only progress records and internal documents move.** What the project produces for its readers stays in its own form ("What it covers" in the [main instructions](../SKILL.md)). If the project's purpose is to provide information, sort this out first: list which folders and pages are that information, leave them out of the move, and put them in `exclude` where the wiki settings would take them in. Convert the remaining instructions, status, decisions and progress records. If nothing else is left to convert, record it with `move done --own "<what was left alone>"`.

**Check at the moment this skill is used, without the user having to say so, and if it is not done yet, convert before this request.** After installing the skill, users normally ask for something other than the move first. So do not ask whether to convert. Get approval before applying the result to the original.

## What to do in each state

The state is in the `structure` section of `.pk-docs.json`. During the move, the one on the branch for the move (`docs/wiki`) is read, and after it is applied, the one on the original branch. Every AI sees the same through `pk_docs.py`. Do not judge from memory of a conversation or product memory.

| `[structure]` line | What to do |
|---|---|
| new structure | Do the original request |
| not converted yet, or the skill not adopted yet | See whether the project has a structure of its own, and if not, do "Order of the move" below first |
| moving on this branch | Continue from "Next" |
| another session is converting | Do not start another. Do the original request in the current structure |
| the move has stopped | Take over that branch and finish it first |
| waiting for approval | Do the original request in the current structure, and say in one line that approval is pending |

Three exceptions come first: questions that only need an answer without editing documents, requests that say "only look" or "do not change anything", and work the user said is urgent. After handling them, start the move. If the user said to only look, say in one line that the project does not have the new structure yet, and stop.

## Order of the move

1. **Tell the user in one or two sentences.** That this project's documents will be converted to the new structure first and the requested work comes after that, that what the project produces for its readers is not touched, that it is done in a copy so the original changes only after approval, and that they can say stop if they do not want it. Start without waiting for an answer.
2. **Make a copy and record that it started.** Use `git worktree add -b docs/wiki ../<folder>-wiki` or a separately cloned folder. Do not switch the branch of a folder another session uses. Uncommitted changes do not come into the copy, so see whose they are and combine them before applying. If the copy has no settings file, create it with `pk_docs.py init`, then run `pk_docs.py move start --by "<AI name and date>"` and commit.
   - **Before approval, neither commit nor push to the original branch.** The start mark is only on the branch for the move, and the check finds and reads that branch.
   - Push the branch for the move only when the project instructions or the user leave pushing to you. Some repositories deploy a preview as soon as a branch is pushed. Without a push, sessions on other devices do not know that a move is in progress.
3. **Convert.** If the instructions use the old name (`project-knowledge`), change it to `docs-as-wiki`. Replace the rule block with `pk_docs.py rules --write <instruction file>` and the script copies with `sync --write`. For internal documents, follow "When to use the wiki form" in [wiki](wiki.md) in order. If there are web records of the project's progress, convert them to a [web wiki](web-wiki.md). Do not build a new site in a project without web records. Do not edit source code. If code or deployment settings read a document's path, either do not move that document or show what has to be edited together when asking for approval.
4. **Make it possible to continue after a stop.** Commit at the end of each step and record what is left with `pk_docs.py move next "<what is left>"`. If the session gets long, write up to there and tell the user. If nothing moves for more than 24 hours, the next session takes over.
5. **Show it and get approval.** Run `pk_docs.py move wait`, commit, and show briefly what changed: the place for each topic, merged duplicates, documents deleted or moved to the archive, content that contradicts and needs confirmation, the old and new sentences of rules whose meaning changed, and a web preview.
6. **While waiting, do the original request.** Do it as usual in the original with the current structure, and commit. The user's work does not stop because approval takes time.
7. **Apply it once approved.** Merge changes made in the original meanwhile into the branch for the move, and move that content to its new place too. Run the checks again, run `pk_docs.py move done`, and merge into the original branch. `done` refuses if the wiki settings and checks are not in place. If the branch is connected to deployment, make sure the deployment is approved too.

If the user says not to convert, record it on the original branch with `pk_docs.py move done --own "<the user's decision and date>"` so that the next session does not start again. If the user wants nothing left in the repository, or the project has no settings of this skill, add `--local`. It is then recorded only in the Git settings of this device.

## Projects with a structure of their own

Whoever made the project, the default is to convert. Do not put it off just because it is someone else's repository or several people use it. Only **a document structure someone designed on purpose** is not torn down. Before starting, look at the instructions, README, settings files and scripts that read documents, and decide.

| Counts as a designed structure (if even one is clear) | Not a designed structure |
|---|---|
| There are rules for which content goes in which document, and the actual documents follow them | Instruction files, README, handovers and to-do documents piled up as they came |
| There are tools that read or check the documents (documentation site generator, own checks, deployment checks, ledger of relations) | Only instructions and empty folders that a tool created at the start |
| It follows the form set by a document management skill or tool someone else made | Documents managed under the old name of this skill (`project-knowledge`) |
| Each document has a set format and number, and they refer to each other (decision records, specifications, own wiki) | A row of documents named after dates or tasks |

This skill's rule block and status document sections do not count as a designed structure. They are what moves to the new structure.

If it is hard to tell, take it as a designed structure, do not convert, and say in one line what you saw. For a designed structure, do the following.

1. **Leave it as it is.** Do the original request the project's way, and tell the user in one line what structure it is and that you therefore did not convert.
2. **If the project has used this skill, also look for what is lacking.** Pick a few topics and see whether each has one source and whether the same rule is repeated in several documents, and if there are web records, whether they have categories, search and backlinks. Convert only the lacking parts in the order of the move. Do not move a list of links; read it with `wiki.maps`.
3. Record it with **`pk_docs.py move done --own "<what you checked>"`** so that the next session does not ask again. In a project without settings of this skill, add `--local` so that no file goes into the repository.

## Projects exchanged with other people

- **When you receive one and continue it**: decide by the criteria above, and if it is not a designed structure, convert it including setting up the skill. Approval before applying to the original is needed just the same. The skill's check does not run scripts of the received repository. Before running the copies in the repository's `tools/` directly, see with `sync` whether they are the same as the skill's.
- **When someone else receives it**: the documents, settings and check tools are inside the repository, so work continues even without the skill. The rule block in the instructions points to `tools/pk_docs.py`, and searching and checking use the copies in `tools/`. Git does not clone commit hooks, so the first check tells them to run `install`.
- **When the versions differ**: if the repository's copies are newer than the skill, `sync` changes nothing. Work with the repository's copies.
- **Before publishing or handing over**: see whether internal documents and web records contain personal information or contract content, and tell the user that it also remains in past commits.

## Projects without Git

The finished mark and the way back depend on Git, so the check command does not run. Do not start the move. Ask the user once whether to start managing the project with Git, and do the original request.

## In an orchestrator setup

The orchestrator gives the move to one thread only. Even when several projects are looked after from one place, the source of the state is the `structure` section of each repository, so that sessions opened in other tools see the same.
