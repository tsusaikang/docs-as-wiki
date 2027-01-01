# Changelog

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
