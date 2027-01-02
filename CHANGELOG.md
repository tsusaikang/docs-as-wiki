# Changelog

## 3.7.0 (2027-01-02)

- The instructions no longer take one AI's environment for granted. They say what state to reach (the project folder and GitHub in step) and, separately, how to get there on your computer, in a sandbox, in a worktree the app made, and in the cloud.
- Bringing the folder and GitHub in step now comes before any other work, and pushing and checking again is the last step. Your project folder is the original and GitHub is its replica; either may be updated first. Work done somewhere else is reported as not in your folder yet. Where a push is a deployment or your instructions restrict it, those come first. This is in the new rule block v2.2 (items 1 and 9).
- The check now also speaks up when the folder is on no branch, as in a worktree an AI app made. It used to say nothing about the remote there, and commits made there were not counted as not pushed.
- It names recent branches on the remote whose commits are not in your folder, so that work nobody merged is not missed. It does not merge them.
- `"pull": "look"` in `.pk-docs.json` says what is new without bringing it in, for a folder a running server uses. With `"pull": false` the check says that it did not look.

## 3.6.0 (2027-01-02)

- The check now says who can see your project. It looks whether the GitHub repository is private, and lists commits not pushed, files not committed, and files `.gitignore` leaves out, so you can tell whether the whole folder is really there. Without a remote, the AI asks once whether to create a private repository.
- If your web records are on the web behind a login, the check opens them without signing in, including an inner page and the search data, and tells you if anything opens. If it cannot tell, it says so instead of reporting them as protected.
- The AI asks where the web records should be opened (only on this device, or on the web behind a login) when that is not recorded, and asks about a public repository only until you say it is meant to be public. The answers are kept in `access` of `.pk-docs.json` (`pk_docs.py access`).
- Nothing is made public or private without your answer. To ask GitHub whether the repository can be seen, the check sends its name to GitHub. `check --no-pull` skips all of this.

## 3.5.0 (2027-01-02)

- Whether to convert is now always your decision. In earlier versions the AI was told to leave a document structure alone if it looked designed, for example because the project had its own check tools, so it often reported that it kept the existing structure without asking you. It now asks in those projects too, and tells you what the existing structure already does and what it lacks.
- The check prints the question itself, as its last part: the number of documents, the project's own document tools, whether there are web records for people, what would change, what would stay, and the choices now, later and no.
- Keeping a project's own structure can be recorded only together with what you said (`move done --own "..." --ok "..."`). Projects where an earlier version recorded it without your decision are asked once.
- If you change your mind later, a conversion can be started in a project that was recorded as keeping its own structure.
- A check with warnings left is no longer reported as finished without saying what each one needs.

## 3.4.0 (2027-01-02)

- The instructions and the README now state why there are two halves: internal documents for the AI, and web records from which people can follow the project. Web records are no longer described as an optional extra, and the AI checks that they answer what a person would ask: how the project is organized, how it got here, what was decided and why, and where it stands.
- Web records keep up with the internal documents while you work. `pk_web.py pending`, the document check and the commit hook name internal documents that nobody decided to show or keep internal (`web.internal`, `publish: false`), and texts whose source changed. The AI updates the overview, timeline and current state in the same work as the change.
- Overviews, timelines and explanations of decisions can be texts written for people, separate from the internal documents. They name their sources in `depends_on`, and you are told when a source changes after they were last compared.
- Web wiki settings: `order` for documents of the same date, `ids` for plain addresses of sections, and file names in `allow` that may be shown.
- A conversion no longer ends with the internal documents alone. If the project has no web records for people, the AI asks whether to make them (together, later or no), and does not call the conversion complete until you decide. Projects converted with an earlier version without web records are asked once as well.
- During a conversion, the AI also reads what only one AI product can see, such as project memory, and moves the project's facts, decisions and procedures from there into the documents, so that every AI can read them.
- If you bring up the conversion yourself, telling the AI to convert counts as approval to start in a copy. A question such as "shouldn't we convert this?" is answered first, and the AI asks. Applying the result still needs your approval.
- Recent commits no longer count as a busy project once it is confirmed that the work behind them is finished (`move start --finished "<who, how>"`). Uncommitted changes and merges in progress still stop the start.
- The lost-line check (`mdaudit.py verify`) compares a line that was divided into several documents sentence by sentence, and shows only the parts it found nowhere.
- `"links": {"exclude": [...]}` in `.pk-docs.json` leaves files out of the broken link check, for files that are published at another path.
- Cutting the output of the scripts short, as in `pk_wiki.py show <page> | head`, no longer prints a Python error.

## 3.3.0 (2027-01-01)

- New optional check: list file patterns in `wiki.inventory` of `.pk-docs.json`, such as `"src/**/*.js"`, and `pk_wiki.py check` reports as an error every matching file that no document in use links to or names. A pattern that starts with `!` leaves files out. Without the setting nothing changes.
- During a conversion, the AI compares what the project's existing check tools report with what the new ones report, case by case. An old tool is kept when the new ones do not cover it, and anything no longer checked is shown to you before you approve.
- When a project converted with an earlier version gets the new scripts, the AI is told to look for a check of this kind that the conversion removed, and to turn the new one on if there was one.

## 3.2.1 (2027-01-01)

- When an updated skill is used in a project, it now also corrects an old name of the skill in the project's rule block, together with the script copies. Other sentences in the instruction files that use the old name are listed for the AI to correct. Folder and repository names are not changed.
- This also applies to projects that have not been converted to the new structure.
- If pushing deploys your web wiki, the AI asks before it pushes pages rebuilt with the new version.
- The AI now asks about converting the document structure even while the project looks busy, because a project worked on every day was never asked about. It names what it found, and starts only if you say now.
- The question has three answers: now, later and never. After later it asks again in 14 days, or when you said. In 3.2.0, `Not now` meant it never asked again.
- Runs in which nobody can answer, such as scheduled ones, do not ask.

## 3.2.0 (2027-01-01)

- In a folder that is not under Git, the AI recommends Git once and sets it up only after you approve: `.gitignore`, a check for secrets, the repository and the first commit. Set `"git": false` in `.pk-docs.json` to decline.
- The AI no longer converts the document structure before your request. It does the request first, then asks once. Nothing starts, not even in a copy, before you agree.
- No conversion is offered or started while the project looks busy: commits in the last 24 hours, uncommitted changes, or a merge or rebase in progress.
- If the original changes during a conversion, those changes are listed and must be carried over before it can finish.

## 3.1.0 (2027-01-01)

- The skill's instructions are now in English. Rule block, status template, check results and web wiki screens are available in English, Korean, Japanese and Simplified Chinese.
- The language follows the project's instruction file. `"lang"` in `.pk-docs.json` overrides it. Existing Korean projects stay in Korean.
- The scope is stated clearly: a project's progress records and its internal documents, not the content the project produces for its readers.
- Known limit: in Japanese and Chinese projects, detailed error messages appear in English.
- README in four languages, and privacy, security and contribution notes.

## 3.0.0 (2027-01-01)

First public release. The skill was developed privately under another name before this.

- Internal documents as a wiki: one page per topic, lookup of what depends on a page, structure checks.
- Web wiki of the project's records for people, with categories, search and backlinks.
- Conversion of existing projects in a separate worktree, applied only after approval.
- Check script and commit hook that report growth, duplicates, dated sections and broken links.
