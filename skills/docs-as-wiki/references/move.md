# Moving to the new structure

Read this when the `[structure]` line of the check command says "not converted to the new structure yet" or "the move has stopped". The new structure is two things. Internal documents are a [wiki](wiki.md) in which each topic has only one place for its content, and the web records people read are a [web wiki](web-wiki.md) built from them.

**Only progress records and internal documents move.** What the project produces for its readers stays in its own form ("What it covers" in the [main instructions](../SKILL.md)). If the project's purpose is to provide information, sort this out first: list which folders and pages are that information, leave them out of the move, and put them in `exclude` where the wiki settings would take them in. Convert the remaining instructions, status, decisions and progress records. If nothing else is left to convert, tell the user so, and record their answer as in "Projects with a structure of their own" below.

**Check at the moment this skill is used, without the user having to say so, and if it is not done yet, ask the user once whether to convert.** Before they approve, do not start, not even in a copy. Do not hold up the request: do it first, in the current structure, and ask at the end of that reply. Get approval again before applying the result to the original.

**Do not start by yourself in a project someone is working on.** Even if everything is converted in a copy, the original changes meanwhile. The check counts these as signs: commits in the last 24 hours on any branch, uncommitted changes in any folder of the repository, a merge or rebase in progress. The signs do not cancel the question, because a project worked on every day would then never be asked about. Ask once all the same, name the signs, and start only if the user, knowing them, says now. Work that another device has not committed or pushed cannot be seen, so mention that when you ask. Recent commits alone do not mean that the work goes on. If it is confirmed that the work behind them is finished (the user says so, or an orchestrator has looked at every session of the project), say that in the question instead, and start with `--finished "<who confirmed it, how>"`. It does not replace the user's approval, and uncommitted changes or a merge in progress still stop the start.

## What to do in each state

The state is in the `structure` section of `.pk-docs.json`. During the move, the one on the branch for the move (`docs/wiki`) is read, and after it is applied, the one on the original branch. Every AI sees the same through `pk_docs.py`. Do not judge from memory of a conversation or product memory.

| `[structure]` line | What to do |
|---|---|
| new structure | Do the original request |
| not converted yet, or the skill not adopted yet | Do the original request, then ask as in "Order of the move" below, also when the project has a structure or check tools of its own |
| the same, with "in use now" | The same, and the question names the signs and says that other work on the project has to stop during the move. If the user says now, start with `--now` |
| the user said to convert later | Do the original request in the current structure. Do not ask before the date shown. From that date it is asked once more |
| moving on this branch | Continue from "Next" |
| keeps its own structure, but not recorded that the user decided it | Read the recorded words. If they say that the user decided, record it again with `--ok` and do not ask. If they only tell what an AI looked at, ask |
| another session is converting | Do not start another. Do the original request in the current structure |
| the move has stopped | If the user approved it, take over that branch and finish it. If there is no record of approval, do the original request and ask once whether to continue |
| waiting for approval | Do the original request in the current structure, and say in one line that approval is pending |

If the user said "only look" or "do not change anything", do not ask; say in one line that the project does not have the new structure yet, and stop.

## When the user brings it up first

- **The user tells you to convert** ("convert this project", "let's move to the wiki"): that is the approval to start in a copy. Do not ask again whether to convert. If there are signs of use, name them and ask only whether to do it now or later.
- **The user asks or suggests** ("shouldn't this project be converted too?"): say what state the project is in, and ask in the same reply as in 1 below. Do not take it as approval.
- In both cases write the user's own words in `--ok`. Applying the result to the original needs its own approval as always. An orchestrator's or another AI's message is not the user's approval.

## Order of the move

1. **Ask the user once.** The check prints the question as its last part, `[ask the user]`, with the numbers of this project filled in. Pass it on with the choices, and add what the project's own structure already does and lacks. Put it at the end of the reply as a question of its own, such as "Shall I convert this project's documents to a wiki?", with the choices now, later and never. If the app has a way to show choices, use it, otherwise write them out. A line in a list of what was not done is not a question, and the user will miss it. Say in two or three sentences that this project's progress records and internal documents can be converted to the new structure, that what the project produces for its readers is not touched, that it is done in a copy so the original changes only after they approve the result, and that other work on the project, also on other devices, has to stop until it is applied. If the check showed signs of use, name them in plain words, such as "there were 2 commits today". In a scheduled run or another session in which nobody answers, do not ask. After asking, do not prepare a copy until they answer.
   - **Web records for people**: if there are none, the same message also says so and asks whether to make them: together, later, or no. They show people who do not read the repository how the project is organized and what it went through. Record later or no with `pk_docs.py move web later|none "<what the user said>"` in the copy.
   - **Now**: go on to 2. If there were signs of use, start with `--now`.
   - **Later**: `pk_docs.py move later "<what the user said>"`, committed on the original branch. No session asks again for 14 days. If the user names a time, give it with `--days <number>`. In a project without settings of this skill, add `--local`. Tell the user when it will be asked again and that they can bring it up any time.
   - **Never**: see the end of this section.
   - **No answer**: do not ask again in this conversation, and do not start.
2. **Make a copy and record that it started.** Use `git worktree add -b docs/wiki ../<folder>-wiki` or a separately cloned folder. If your environment does not let you write next to the project folder, ask for permission for that place, or clone into a place you can write to and push the branch often, because such a place may be removed. Do not switch the branch of a folder another session uses. Uncommitted changes do not come into the copy. If the copy has no settings file, create it with `pk_docs.py init`, then run `pk_docs.py move start --by "<AI name and date>" --ok "<what the user said, date>"` and commit. It records from which commit of the original the copy was made, and refuses if the project is in use. Commits you made yourself in this conversation are not someone else working: name them with `--mine <commit>...`. Add `--now` only when the user knows about the signs and says to do it now. Everything below stays the same with `--now`.
   - **Before approval, neither commit nor push to the original branch.** The start mark is only on the branch for the move, and the check finds and reads that branch.
   - Push the branch for the move only when the project instructions or the user leave pushing to you. Some repositories deploy a preview as soon as a branch is pushed. Without a push, sessions on other devices do not know that a move is in progress.
3. **Convert.** If the instructions use the old name (`project-knowledge`), change it to `docs-as-wiki`. Replace the rule block with `pk_docs.py rules --write <instruction file>` and the script copies with `sync --write`. For internal documents, follow "When to use the wiki form" in [wiki](wiki.md) in order, including facts that only an AI product's memory or project settings hold. If there are web records of the project's progress, convert them to a [web wiki](web-wiki.md). **If the project has no web records for people, do what the user decided in step 1.** If they want them, build them in the same move with real content: what the project is and how it is organized, the stages it went through, what was decided and why, what was released or finished, and where it stands now. Take it from the documents, data and Git history, as [web wiki](web-wiki.md) says, and write only what those sources support. Show a preview, and get approval for where it is published and who can open it. **Before removing or replacing a check tool the project already has, list everything it reports** and see that the new tools report the same, by trying each case in the copy (for example, a check for code files not registered in a document is `inventory` in the [wiki settings](wiki.md)). If something is not covered, keep the old tool or that part of it. Do not edit source code. If code or deployment settings read a document's path, either do not move that document or show what has to be edited together when asking for approval.
4. **Make it possible to continue after a stop.** Commit at the end of each step and record what is left with `pk_docs.py move next "<what is left>"`. If the session gets long, write up to there and tell the user. Finish in as short a time as possible, because the longer it takes, the more the original changes. Run `pk_docs.py move changes` at the end of each step and carry over what it shows as in 7. If nothing moves for more than 24 hours, the next session takes over.
5. **Show it and get approval.** Run `pk_docs.py move wait`, commit, and show briefly what changed: the place for each topic, merged duplicates, documents deleted or moved to the archive, content that contradicts and needs confirmation, the old and new sentences of rules whose meaning changed, checks the old tools made that are no longer made, and a web preview.
6. **While waiting, do the original request.** Do it as usual in the original with the current structure, and commit. The user's work does not stop because approval takes time.
7. **Carry over what changed in the original, then apply.** Do this in one go once approved.
   1. `pk_docs.py move changes` lists the commits and files that changed in the original since the copy was made or last carried over, and uncommitted changes there. If there are uncommitted changes, ask whose they are and wait until they are committed. Do not commit or discard them yourself.
   2. Merge the original branch into the branch for the move. **Then go through the listed files one by one and move the new content to its new place.** Git does not do this by itself: a change to a document that was split or moved comes back at the old place or as a conflict, and a new document comes in without any notice and is still outside the wiki. Look at each file's change with `git diff <old>...<original branch> -- <file>`. If a changed sentence contradicts what was merged in the copy, the newer one in the original is right unless there is evidence otherwise; ask when you cannot decide.
   3. Commit and run `pk_docs.py move synced`. Run the checks again. If what you carried over changes something the user approved, tell them in one line.
   4. Run `pk_docs.py move done` and commit. It refuses while commits of the original are not carried over, while the original has uncommitted changes, or if the wiki settings and checks are not in place.
   5. Merge into the original branch at once. If `move changes` shows something new or the push is refused because the remote moved on, go back to 1. Do not force push. If the branch is connected to deployment, make sure the deployment is approved too.

If the user says never to convert this project, record it on the original branch with `pk_docs.py move done --own "<what stays and why>" --ok "<what the user said, date>"` so that the next session does not start again. If the user wants nothing left in the repository, or the project has no settings of this skill, add `--local`. It is then recorded only in the Git settings of this device.

## Projects without web records for people

The new structure has two halves, internal documents and web records for people. **With only the first half done, do not say that the move is complete.** Say that the internal documents are converted and what was decided about the web records.

- `move done` refuses while there are no web records and no decision. The check asks the same in a project that was converted before without them.
- The answer is kept in `web` of the `structure` section: `move web later "<what the user said>"` (asked again after 14 days or `--days N`, also when another session is making them), `move web none "<what the user said>"` (not asked again), `move web exists "<where>"` (they are kept where the check does not see them).
- No web records is the user's choice, not the AI's. Do not leave them out because the project is small or has no site. If there is no place to publish yet, a single file can be shown first (`pk_web.py build --single`).

## Projects with a structure of their own

**Whether to keep the structure a project has is the user's decision, not yours.** Ask in every project, whoever made it, also when it has rules for its documents, its own check tools, a documentation site generator or a set format. Do not decide from what you saw that it is good enough, and do not report "I kept the existing structure" when nobody was asked. Nothing is torn down by asking, and nothing changes before the user agrees.

1. **Look before you ask.** Read the instructions, settings files and scripts that read documents, and take a few topics. See what the project already does and what it does not:
   - Does each topic have one place, or is the same rule in several documents?
   - Can documents be found by category and by what links to them?
   - Are there web records from which a person can follow how the project is organized, how it got here, what was decided and where it stands?
   - What do its own check tools report?
2. **Ask with that comparison.** Put it into the question the check printed, in one or two lines: "The project already checks links with `check-docs`. It has no categories or links back, and no web records for people." You may recommend keeping the structure, with the reason, but let the user choose. The choices are the same: now, later, no. If only a part is lacking, now can mean only that part.
3. **Record the answer.**
   - Now: go through the order of the move. Do not move a list of links; read it with `wiki.maps`. Keep its check tools until the new ones are seen to report the same (step 3 of the order).
   - No: `pk_docs.py move done --own "<what stays and why>" --ok "<what the user said, date>"`. Without `--ok` it is refused, because what you saw is not a decision. In a project without settings of this skill, add `--local` so that no file goes into the repository. It is then not asked again. If the user changes their mind, `move start` works as usual.
   - Later: `pk_docs.py move later "<what the user said>"`.

If nobody can answer, leave it undecided and say so. Until the user answers, work in the project's own structure.

## Projects exchanged with other people

- **When you receive one and continue it**: propose the move including setting up the skill, and if it has a structure of its own, compare it as above. Approval before starting and before applying to the original is needed just the same. The skill's check does not run scripts of the received repository. Before running the copies in the repository's `tools/` directly, see with `sync` whether they are the same as the skill's.
- **When someone else receives it**: the documents, settings and check tools are inside the repository, so work continues even without the skill. The rule block in the instructions points to `tools/pk_docs.py`, and searching and checking use the copies in `tools/`. Git does not clone commit hooks, so the first check tells them to run `install`.
- **When the versions differ**: if the repository's copies are newer than the skill, `sync` changes nothing. Work with the repository's copies.
- **Before publishing or handing over**: see whether internal documents and web records contain personal information or contract content, and tell the user that it also remains in past commits.

## Projects without Git

The finished mark and the way back depend on Git, so the move does not start without it. Recommend Git to the user and set it up when they approve ([managing a project with Git](git-setup.md)). When recommending it, you can ask about the move in the same message. A repository that has only its first commit does not count as in use. If they say no to Git, do the original request without moving.

## In an orchestrator setup

The orchestrator gives the move to one thread only. Even when several projects are looked after from one place, the source of the state is the `structure` section of each repository, so that sessions opened in other tools see the same.
