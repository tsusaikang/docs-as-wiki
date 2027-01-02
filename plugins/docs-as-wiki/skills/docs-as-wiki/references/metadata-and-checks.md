# Links, metadata and checks

Read this when finding the affected range (first section), when setting up for the first time, when repairing accumulated problems, or when changing the link and check features. For completion criteria follow the [main instructions](../SKILL.md). Below are a reusable contract and the default template. Use the wiki, index, metadata, language and build method that already exist first, and fill in only what is missing with small tools. No particular JSON structure, new framework or database is forced.

**Contents**: Principles for links, backlinks and categories · Implementing shared links · Page metadata (`record-meta`) · `affected` · `check` · Using the scripts · Tests needed when building or repairing · Connecting to the project · Keeping the folder and GitHub in step

## Principles for links, backlinks and categories

- A direct link shows why it is linked, when to look at it together and where to read. Tell apart a real **dependency** of display, calculation or judgment, a simple **reference**, and an unsolved **conflict**. Paths in code notation and stable IDs are clues to links too, but do not settle a relation by matching text alone.
- Compute backlinks from forward links where possible (do not copy a hand-written list on both sides). Follow dependencies to indirect consumers (home summaries, lists, other pages) and handle cycles and duplicates.
- Define the meaning and scope of categories and allow several per item. Let people look at material of the same category by title, role and scope first and then move to the text. Do not settle a dependency or the same event just because the category is the same.
- Do not trust only the existing network. Compare the actual list of material with the registered scope, and also search for effects outside it by subject names, existing values and conditions (amounts, numbers, proper names and so on). Do not end the check because there are 0 candidates.
- Finding a relation does not turn it into a new duty, something to do at once or a settled plan of the user. Use the existing map, categories, search and metadata, and fill in only missing lookup features to fit the size.

## Implementing shared links

- Do not collect only web metadata and leave internal documents out. Make the path or stable ID, title, scope, role, categories and evidence location of internal items available for lookup, and give relations a from, to, kind and reason. Use existing links in the text and the document map first.
- Compute backlinks from forward relations and handle cycles and duplicates in following dependencies. Pass only permitted fields to the web.
- Update only the marked part of generated maps, category lists and link blocks, and do not multiply relations by reading generated links again. Link originals that must be protected through outside metadata.

## Page metadata (`record-meta`)

Put a machine-readable mark in the page's `<head>`. **A project that is already running keeps its own key names.** Do not rewrite existing pages in bulk to change the schema. Default for a new setup (the format the template `scripts/records-check.py` reads):

```html
<script type="application/json" id="record-meta">
{"title": "Costs of founding the company", "kind": "snapshot", "asof": "2026-10-20", "updated": "2026-10-21",
 "sources": ["docs/accounting.md", "data/ledger.csv", "evidence/2026/10/"],
 "watch": {"STATUS.md": ["435,600", "cash receipt", "approval number"]}}
</script>
```

- `kind`: `snapshot` or `live` (current status). Show it on screen as snapshot or current status, in the project's language.
- `asof`: the as-of date of the content. `updated`: the date the content was really updated. Do not overwrite it with the rebuild time. If a time is needed, use ISO 8601 with time zone throughout the project.
- `sources`: evidence files and folders from the repository root (folders end in `/`). If the evidence is only one section of a large Markdown document, write down to the heading anchor, like `docs/accounting.md#vat`. It becomes a candidate only when that section changes. Include extractors and aggregation rule files that affect the result. Keep it in line with the evidence paths on screen.
- `watch`: do not put a large status document that changes almost every time (such as STATUS.md) as a whole file in `sources`. Hang it on specific keywords related to the page (amounts, numbers, proper names). Avoid common words, and choose words that stay in the line even when the value changes. An empty array is an error.
- Add when needed (without managing the same thing twice with existing keys): `description`, `keywords` (for finding in the list; a different use from `watch` keywords), `topics` (several categories for browsing by meaning; reuse existing `categories` or tags), `related_records` (`[{"slug", "reason"}]`; backlinks are computed from here), `version` and `published_at` (versioned pages), `source_revision` (to point to deleted past evidence by commit).
- With static HTML the list can be built by reading the JSON directly, and with a build the build tool puts the same JSON in the final HTML. Escape user content when putting it in JSON or HTML.

## `affected`: finding candidates for impact

Compares the list of changes with relations and metadata without calling outside services, and prints each candidate's title, kind, as-of date and why it was found. It does not print whole originals or secrets. Template: `python3 <repository>/tools/records-check.py affected [REV]` (default `HEAD` = changes in the working tree, right after a commit `HEAD~1`).

Always state the comparison range. `records-check.py` and `pk_wiki.py` take the same arguments:

| Example | Changes included |
|---|---|
| `affected --staged` | Between HEAD and the index (this commit) |
| `affected` (default, same as `--working`) | Changes in the index and working tree, plus new untracked files |
| `affected --base <base> --head <target>` | Between two commits (work already committed, checking several commits) |

Rules for finding:

1. Watching files: a candidate if the changed path is the same as an evidence file. Folders are compared at path boundaries (`docs/cost/` is not confused with `docs/cost-old/`). macOS file names (NFD) are normalized to NFC before comparing.
2. Watching keywords: a candidate if a keyword is in a line really added to or deleted from that file. Context lines and the `+++`/`---` headers are not read as content. Compared as literal substrings.
3. Both the lines before deletion and the lines after addition are looked at. For a rename, both the old and the new path. Deleting or moving the evidence file itself makes a candidate regardless of keywords. For a new untracked file, all lines count as added.
4. Remove duplicate candidates and print the reasons. Do not silently skip a Git failure or a format error and turn it into "no impact".
5. Look as far as direct links, backlinks and indirect consumers (lists, home summaries, other pages), in both directions, document → web and web → evidence. `records-check.py` follows as far as pages that use a page as evidence, `pk_wiki.py` as far as dependencies of internal documents. The scripts do not know consumers that are not written as links, so look for them yourself. Distinguish the same category as candidates whose title and scope to read first, and report unregistered changed paths separately.

The machine only picks what to check. Judge the actual impact by opening the page and the evidence, and the agent adds the search outside the registered scope by subject names, existing values and conditions. In a repair, do not limit yourself to Git changes; investigate starting from the actual list of material. Without Git, use explicitly stated changed paths and earlier and current material, and state the range checked.

## `check`: structure check

- Do not take the targets only from one hand-made list. Compare the actual pages found (`<dir>/*/index.html`) **in both directions** with the links of the list (`<dir>/index.html`) and the repository's document map. Links in the list are accepted both as absolute addresses (`<url_prefix><slug>/`) and relative ones (`<slug>/`), and at a site root (`url_prefix` `/`) links to `/style.css`, `/`, outside addresses and asset files are not counted as pages (the list and `meta.json` are not counted as records).
- Check required fields, types, date formats, `kind` values, duplicate URLs and that evidence paths exist (no paths outside the repository, deleted evidence only with `source_revision`).
- Static text size check: px `font-size`, `user-scalable=no` and `maximum-scale`, missing viewport meta. Wording that depends on a conversation and pointers such as "the table above" only give warnings (judged in the first-time reader review).
- On the document side: within the range needed, check for missing registrations including new folders, root documents, renames and deletions, titles, roles and categories that do not match, missing relation targets, and broken links and anchors. See whether generated backlinks and category lists match the source.
- `records-check.py` checks only pages directly under `<dir>`. It cannot check Worker sites without static HTML and reports an error. Do not report the result as "no problem" then.
- Check a built site by its final output. If there is no output, build it or report it as unverified.
- On an error, exit abnormally and print the location and cause. Do not solve it by automatic deletion or by reconstructing evidence documents.

The structure check does not guarantee that meanings agree. Judge isolated topics, old completion states, conditions and next actions, differences between the title and the scope of the text, and presenting an earlier version as the current one by reading the evidence and the screen.

## Using the scripts

- Language: every script prints in the language of the project (`lang` in `.pk-docs.json`: `en`, `ko`, `ja`, `zh`; without it, the language of the instruction files). `pk_lang.py` holds the texts and must be in the same folder as the others. Detailed messages not yet translated into Japanese and Chinese come out in English.
- `scripts/records-check.py`: copy it unedited to `tools/records-check.py` in the repository. Keep the project's values in the `records` section of `.pk-docs.json` at the repository root (the same settings file as `pk_docs.py`; if there is none, create a file with only this section):

  ```json
  "records": {"dir": "site/records", "url_prefix": "/records/", "doc_map": "AGENTS.md", "css": ["site/records/records.css"]}
  ```

  Change the kind of address ("Choosing the address" in [web records](web-records.md)) only through this section: sub-path `dir` `site/records`, `url_prefix` `/records/`; site root `dir` `site`, `url_prefix` `/` (the script adjusts leading and trailing slashes). To add wording that depends on a conversation, `dep_extra` (list of regexes). Without the section it runs with the sub-path defaults and says so. It uses only the standard library. `doc_map` is the document with the list of pages. Without it, every existing file among `AGENTS.md`, `CLAUDE.md` and `GEMINI.md` is looked at (including content loaded with `@AGENTS.md`). If there is a `wiki` section, it does not check whether each page is listed. Commands: `affected [REV]`, `check`, `list`. After creating it, use `check` and something like `affected HEAD~3` to see that it really finds pages.
- `scripts/pk_web.py`: builds the web wiki for people ([web wiki](web-wiki.md)) and tells with `build --check` whether the output is older than the source. If there is a `web` section, the check of `pk_docs.py` calls it too.
- `scripts/pk_wiki.py`: lookup and checks for the wiki of internal documents ([wiki](wiki.md)). Keep it in `tools/` with `records-check.py`, `pk_docs.py` and `pk_lang.py`. Its settings are in the `wiki` section of the same file, and only `docs` is required:

  ```json
  "wiki": {"docs": ["docs/"], "exclude": [], "categories": "docs/categories.md", "split_hint": 40, "roles": [],
           "data": [{"file": "data/events.json", "id": "id", "title": "title", "categories": "categories"}]}
  ```

  `"."` in `docs` is the whole repository. A path that does not exist or has no document at all is an error. If rows of `data` have categories, there must be a category table too. For `maps`, which reads an existing list of links, `sources` and `related` of a web list, and generated blocks (`generated`), see the last section of [wiki](wiki.md). To not read `` `path` `` notation as links, `"code_paths": false`.

  | Command | What it does |
  |---|---|
  | `check` | Errors (exit code 1): category cycles, membership in an ancestor as well, missing categories or roles, broken links and missing sections, duplicate IDs, a published document linking to a private one, `docs` with no document read, a link list that could not be read, documents missing from or registered twice in that list. Warnings: orphan documents, titles that differ from the list, relations with an empty reason, broken links in documents without front matter, generated blocks not in the settings, large categories, empty categories, dependencies without a reason |
  | `affected [REV]` | Documents and record pages that depend on changed files and sections, including indirect ones. Also record pages whose address is written in a changed line. Separately, documents that link as a reference, and changed files and documents no one links to. If nothing is found it says so (that does not mean there is no impact) |
  | `find <words...>` | Documents with all the words in title, ID, aliases, categories, text or path. For archived and excluded documents, only the paths, separately |
  | `show <document>` | Categories, dependencies, references, backlinks. For a file path, where that file is used. Documents that only mention the path in commands or code blocks are listed separately as mentions |
  | `category [name]` | The category tree, or the scope, subcategories and members of one category |

  Relations are read from the documents in the current working folder. Changes in data are seen per file (it does not tell which row changed). Only documents with a role or a category from the category table count as wiki documents, and documents with the front matter of other tools stay uncategorized.
- Replacing with a new version: `python3 <skill>/scripts/pk_docs.py sync` compares the version (`TOOL_VERSION`) of the repository copies with the skill, and replaces them with `--write`. For an old copy whose settings were constants in the file, it moves the constants to the `records` section and replaces it only if everything but the constants matches a known template. It does not replace a copy edited beyond the template but says so; see whether the edits can be moved to settings and ask the user. Keep features only the project needs in a separate script instead of editing the copy.
- `scripts/records-mobile-check.js`: needs Playwright (Chromium). Copy it to the repository or run it directly from the skill path. Adjust the rules for sorting text sizes (class names) to the project.
- `scripts/mdaudit.py`: document inventory, section sizes, item counts and lost-line check. Run it directly from the skill path.

## Tests needed when building or repairing

Check only meaningful behavior in a temporary fixture repository. Do not change real work documents as a test.

- Whether a changed evidence file and an added or deleted keyword line become candidates, and unrelated lines do not.
- Whether staged changes, commit ranges, new files, renames and deletions are not missed.
- Whether `check` fails when one page or one entry of the list or document map is removed, and catches broken JSON and missing evidence.
- If you changed the kind of address or the template, whether `affected`, `check` and `list` give the same result with both the sub-path (`/records/`) and site root (`/`) settings, and links to `/style.css`, `/` and asset files are not counted as pages at the site root.
- Whether new documents outside known folders and unregistered pages are found by comparing with the full list.
- Whether a correction in a document finds web records and indirect summary consumers, and a web record leads to its evidence documents.
- Whether editing one section brings up only documents that depend on that section, and `pk_wiki.py check` fails when a category cycle, an ancestor duplicate, a broken link and a duplicate ID are put in one at a time. Whether it does not end normally when nothing was read, such as a `docs` path that does not exist.
- Whether rebuilding backlinks and generated maps does not multiply relations, and cycles are followed finitely.
- Whether originals and snapshots of the time are preserved after a repair, and repeating the same repair does not add copies or duplicate sections.

## Connecting to the project

Leave the paths built, the registered and excluded scope, commands and comparison modes in one place in the project instructions, following "Connecting to the project's instructions" in the main instructions. Keep only about the built commit hash and build time in `meta.json` for confirming a deployment (no secrets or allow lists). `updated` of each page and the build time of the deployment have different roles.

## Keeping the folder and GitHub in step

The project folder on the user's computer is the original, and the GitHub repository is its replica. That says what belongs together, not which is updated first: pushing first and then bringing the commits into the folder is just as right. Since the work can happen in different places, what every AI has in common is the state to reach. How to reach it depends on the environment.

| When | State to reach |
|---|---|
| **Start**, before any other work | This folder holds everything that is on GitHub |
| **End** | Everything committed is on GitHub, and the user's project folder holds it too. If you cannot reach that folder from where you work, do not call the work complete: say in one line that it still has to go into the folder. The next AI that opens it brings it in at its start |

Always:
- If both sides changed, combine them. Do not overwrite either side, and do not force push. A replica can hold work the original does not have yet.
- Do not commit, discard or move aside uncommitted changes that are not yours. Tell the user.
- The project's instructions come first. If a push is a deployment or the instructions restrict it, follow them. If a server runs from the folder, bring commits in and restart at the time they say.
- If the other side cannot be reached (no connection, the computer is off), say why and go on with the request. If it is unclear which content is right when combining, or uncommitted changes of someone else touch the files you need to edit, ask first.

**At the start the check does it.** `pk_docs.py` looks at the remote and brings in new commits, so the user does not run `git pull`. It does so only when there are no unsaved changes and it can simply move forward. It does not merge or overwrite. **At the end**, commit, push and run it again: it should say `same as the remote`. The commit hook does not look at the remote.

| What it says | What to do |
|---|---|
| New commits were brought in | Read again the documents listed after "read again" |
| Not brought in because of uncommitted changes | See whose changes they are. If they are yours to continue, commit and then combine. If they are someone else's, leave them and try `git merge --ff-only`. Do not revert or delete them |
| Diverged | Look at the commits on both sides and combine them the way the project instructions say. If pushing is a deployment, or commits that exist only on this device hold unapproved content, do not push but say so. If the answer to a conflict is not clear, ask |
| The project is set to only look | Bring them in when and how the project instructions say |
| The folder is on no branch | Bring in what is missing, and commit on a branch |
| `[branches]` | Commits on a branch nobody merged are easily missed. If one is about the same work, tell the user before starting. Do not merge or delete it on your own |
| The remote could not be checked, or `.git` cannot be written | Find your environment below |

`"pull"` in `.pk-docs.json`: `"look"` only says what is new and brings nothing in, for a folder a running server uses. `false` does not look at all. To skip it once, `check --no-pull`.

### In each environment

Find yours by what you can do here, not by which product you are. One product can run in several of these.

| Environment | What is different | What to do |
|---|---|---|
| On the user's computer, no restrictions | Nothing | The check and `git push` work as they are |
| On the user's computer, commands in a sandbox (the default in Codex and, where supported, Antigravity) | The network is blocked, and `.git` or folders outside the project may be read-only. The check, commits and pushes fail | Ask for permission to run **the same command** outside the sandbox, once for the check and once for commit and push. If nobody can approve, as in a scheduled run, say what could not be done |
| A separate worktree the app made for this conversation | Often on no branch, without the files Git ignores, and removed later | Bring in what is missing, commit on a branch and push it. The work is not in the user's project folder until it is merged there. Say so, or use the app's way of handing it over |
| A cloud container with its own clone | It disappears, and it cannot see the user's folder | Push everything before the end. Say that the project folder has not received it yet |
| A cloud session connected to a folder on the user's computer | The folder's shell may have no sign-in to GitHub, and deleting may be blocked | If there is a skill or tool made for pushing from that folder, use it. Otherwise get permission to delete, carry the commits between the folder and a clone that reaches GitHub with `git bundle`, in a place Git ignores, and bring them in with `git fetch <bundle> <branch>:refs/remotes/<remote>/<branch>` and `git merge --ff-only`. Delete the bundle afterwards |
