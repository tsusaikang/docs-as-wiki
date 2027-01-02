# Web wiki

Read this when making the web records people read, the records of how the project is going, into a wiki. A site that is itself what the project produces for its readers is not a target, even if it looks like one ("What it covers" in the [main instructions](../SKILL.md)). For where to publish, login protection, writing the text and deployment follow [web records](web-records.md). This file covers only how to make the wiki.

The web wiki is a static site with one page per document, categories, documents that point to each other, where each file is used, and search. `scripts/pk_web.py` builds it from the sources. No HTML is edited by hand, so when new content is written in its one source and the site is built again, lists, categories, backlinks and search change with it.

**The web wiki does not depend on the shape of the internal documents.** It can be built before they are organized into a [wiki](wiki.md). That is about the order of work. A project needs both halves, and having one does not replace the other ("Why there are two" in the main instructions).

**When it is good enough**: a person who has never opened the repository can answer these from the site alone. What is this project and what is it made of? What stages did it go through? What was decided, and why? Where does it stand now, and what is left? Check by reading the site as that person, not by whether each internal document has a page. Internal documents put on the web with a summary on top usually fail this, because they are written for the AI.

**Contents**: The source of one web document · Texts written for people · What goes out and what does not · Summaries for readers · Categories · Setting up · When a hand-made list already exists · Keeping up with the internal documents · When editing

## The source of one web document

| Source | When | Where to write it |
|---|---|---|
| One row of data (JSON, CSV) | Records of the same shape keep piling up (issues, releases, contracts, client requests) | `data` in the settings |
| One section of a document | Only that section of an internal document with several topics goes on the web | `"from": "docs/manual.md#section title"` of `pages` in the settings |
| Consecutive sections of a document | Sections of the same shape pile up in one file, like a decision log or a requirements log | `sections` in the settings. One document per section whose heading matches the rule |
| A whole document | The document is one topic as a whole | `pages` in the settings, or `publish: true` in its front matter |
| An existing record page | Hand-made `/records/` pages. They appear in lists, categories and search without being moved | `records` in the settings |

The unit of a document is one thing a person would look up and read at once (one event, one decision, one object).

## Texts written for people

Where internal documents do not read well for people, write the text for people separately and publish that, instead of the internal document. An overview of the project, the stages it went through, decisions with their reasons and the current state usually need this.

- Put them in one folder, for example `docs/people/`, as ordinary documents of the wiki, and publish them with `pages`, `sections` or `publish: true`. Several decisions or stages can be in one file and go out as one web document each (`sections`).
- **They hold no fact of their own.** Write a new fact in its source first, then retell it here in plain words. Name the sources in the front matter:

  ```yaml
  depends_on:
    - ../payments.md#decisions | the decisions on payment are retold here
  ```
- After comparing a text with its sources, record it with `pk_web.py summaries --ok <path of the text>` (needs `web.summaries`). When a source changes later, `build`, the `pk_docs.py` check and the commit hook name the text. Correct it and record it again. Point to a section rather than a whole document where you can, so that unrelated edits do not raise it.
- Write for someone who was not there: what was the problem, what was chosen, why, what it changed. Leave out file names, script names and the course of checks unless the reader needs them.
- Do not write one for every internal document. Tables, costs and procedures that already read well go out as they are, and long originals can keep a summary on top ("Summaries for readers").

## What goes out and what does not

- What is not written down does not go out. For `data` only the fields in the settings go out, and with `"publish": "field name"` only rows where that field is true.
- Of a link to a document that does not go out, only the text stays. If the text is that document's title or path, it becomes "internal document", and so do paths written in sentences or commands (a path inside a code block is not changed; the build stops). HTML comments are left out.
- If the result holds paths of private documents or data files, or something shaped like a national identity number, mobile phone number, card number or API key, nothing is built. If the value may be published, confirm with the user and write it in `allow`. Text identical to the title of a private document is only pointed out, so look at it yourself.
- To show a file name that readers know, such as `AGENTS.md`, write it in `allow` too. Write the full path to show a path.
- This check finds only things with a fixed shape. Before publishing, read and check yourself for things mixed into text, such as names, account numbers and passwords.
- Only files inside `files.dir` (a folder that is already published) are linked. Evidence in internal folders is not copied by itself.
- Login protection is the default. The mark that blocks search engines is included by default, and is removed with `"public": true` only when it was decided that anyone may see the site.

## Summaries for readers

Working notes or decision logs an AI wrote are hard for people to read as they are. For such documents put a summary at the top and fold the original.

- With the setting `"summaries": "docs/web-summaries.json"`, write `{"document ID": {"text": "summary"}}`. Write `"fold": true` in the `sections` or `pages` entry whose original is to be folded. Do not fold documents whose original reads well at once, such as tables or guides.
- A summary is two or three sentences. Write **what was decided or changed** in the first sentence (lists show only this one), then **why**. If it is not decided yet, write what it is waiting for. Do not write function or file names, the course of checks, or commits.
- Write only facts that are in the original. The original is the source. If the original gives no reason, leave it out instead of inventing one.
- After writing, record with `pk_web.py summaries --ok <ID...>` that it matches the current original. If the original changes later, `build` and `summaries` say so. Use `--ok` only after looking at the summary again and correcting it if needed. Summaries are tied to document IDs, so they stay valid when the original's file or section moves.

## Categories

The category table is one Markdown table with the columns `Category | Parent | Scope | Lead document` (column names in Korean, Japanese and Chinese work too, see "Categories" in [wiki](wiki.md)). The criteria for levels are the same as there. **Decide not by the number of documents now but by whether several different subjects can appear in that place.** If issues arise separately in several areas of the product, keep "Issues › Payment issues" even if there is only one issue. Even if one area has 200 issues, do not divide for that reason alone. Even with several subjects, do not divide if records usually concern several subjects together.

- Make the categories of data from fields, like `"categories": ["{area} issues"]`. When a new area appears, the build says the category table has no such row, so add one row with its scope.
- A document can be in several categories. If it is in a subcategory, do not write its parent.
- Even if there is already a category table for internal documents, keep a separate one in `web.categories` if the readers are different.
- The category name is the address. Renaming it changes the address, so settle it with the user at the start.

## Setting up

1. Find in the current material what should go on the web and its source, starting from the questions in "Choosing what to record" in [web records](web-records.md). Include an overview of how the project is organized and a timeline of the stages it went through, as far as the sources support them. Do not replace an existing web wiki or the project's own generator. If replacing it is better, first show the reason and whether addresses stay the same.
2. Build a preview with a draft of the categories and the first few documents and show it to the user. Do not put it on the live site yet.
   `python3 tools/pk_web.py build --preview <new folder>` → open `index.html` in that folder. No server is needed. To send it to a phone, build everything as one file with `build --single <file.html>` (existing record pages and files that are not images are left out).
3. Once the user has settled the categories, what is published and the address, build with `build`, check the phone width (`records-mobile-check.js`) and links, and deploy.
4. In the document map of the instructions write only one line with the location of the web wiki and `python3 tools/pk_web.py list`. Do not list the documents one by one.

Copy the script to the repository's `tools/` together with `pk_docs.py`, `pk_lang.py`, `records-check.py` and `pk_wiki.py`. Write the `web` section in the settings and run `pk_docs.py sync --write`, and what is missing is added.

```json
"web": {
  "title": "Booking site: project records", "intro": "One or two sentences for the home page",
  "categories": "docs/web-categories.md",
  "docs": ["docs/"],
  "pages": [{"from": "docs/operations.md#checking-the-daily-backup", "id": "backup", "categories": ["Procedures"], "summary": "One-line summary", "date": "2026-11-15"}],
  "data": [{"file": "data/issues.json", "list": "issues", "id": "id", "title": "{area}: {title}", "date": "date", "date_label": "Found",
            "categories": ["{area} issues"], "facts": {"Where": "where", "Bookings affected": "{count:,}"}, "body": "note",
            "files": "files", "related": "related", "status": "status", "milestone": "next", "publish": "web"}],
  "files": {"dir": "site/files", "url_prefix": "/files/", "titles": {"load.svg": "Load time of the booking page"}},
  "records": {"categories": {"hosting-choice": ["Contracts and costs"]}},
  "redirects": "site/_redirects"
}
```

- **The home page of the wiki is the place of the record list.** Without `out` and `url_prefix` it is built in the place given in the `records` section. Opening `/records/` shows the wiki at once, and on a dedicated site that place is `/`. Do not set up a separate address such as `/wiki/` or `/records/wiki/`. Write the two, always together, only when it has to be built somewhere other than the place of the records. Files this tool did not make are never overwritten or deleted.
- Menus and buttons appear in the language of the project. To give only the web wiki another language, write `"lang": "en"` (`ko`, `ja`, `zh`) in `web`. Titles, text and category names appear as written in the sources.
- Values in `data`: `title`, `summary` and `categories` mix fields and text as `"{field} text"`. Without braces it is a field name (inside the `categories` list, a category name). `body` is Markdown.
- `internal`: internal documents people have no use for, `["docs/deploy-steps.md", "docs/research/"]` (see "Keeping up with the internal documents").
- `docs` are the folders searched for `publish: true` in front matter. `pages` can also have `title`, `status`, `milestone`, `related`, `files`, `keywords` and `aliases`.
- `sections`: `{"from": "docs/decisions.md", "level": 2, "match": "^D-(?P<n>\\d+) (?P<title>.+) — (?P<s>done)", "id": "d-{n}", "title": "{title}", "status": "{s}", "mention": "D-{n}", "categories": {"d-1": ["Payments"], "*": ["Other"]}}`. Named groups of `match` are used as `{name}`. Write `categories` as a group by ID or as a list.
- With `"skip": ["When to read"]`, paragraphs and quotes that start with those words are left off the web up to the blank line. Use it for text people do not need, such as guidance for AIs at the top of an internal document. Heading lines are not left out.
- The address of a section whose heading is not in Latin letters: `"ids": {"heading or title": "plain-address"}` in `sections`. An `id` without braces that is no group name is used as written.
- Documents of the same date are listed by title. To set their order, give a number in `order` (`"order": "{n}"` in `sections` and `data`, a number in `pages` and front matter). The larger number counts as later.
- `mention` is the word by which texts refer to the document. Where it is written as plain text in other documents, the first occurrence in each document is linked (`sections`, `data`).
- If a value in `facts` is a list, join it with `{"of": "parts", "each": "{name}({role})"}`.
- To point to another web document in the text, link to the file as usual. For a data row, `[text](wiki:ID)`.
- The ID is the address. Once set, do not change it. If it must change, write the old ID in `aliases`. A page pointing to the new address is made, and with `redirects` it also goes in the marked part of Cloudflare's `_redirects`. Other addresses of the site, such as `/records/old-address/`, can be written too.
- To change the look, add `"css": ["/my.css"]`. Do not edit the files that were built.

### When a hand-made list already exists

On a site with a record list and pages at `/records/`, only the list is replaced with the home page of the wiki. Files and addresses of the record pages stay as they are and appear in the wiki's lists, categories and search.

1. Write `"records": {"categories": {…}}` in `web` (`true` if categories are not decided) and check with a preview.
2. Commit the old list, then run `build --take-index` once, the first time only. If a record in the old list is missing from the wiki, it stops without replacing it. From then on use only `build`.
3. If the wiki was once at another address, connect that address. On Cloudflare, write `/records/wiki /records/ 301` and `/records/wiki/* /records/:splat 301` in `_redirects`.

`records-check.py` does not count pages the wiki made as record pages, and takes the wiki's list as the record list (it tells by `files` in `manifest.json`). A document ID that is the same as the slug of a record page cannot be used.

## Keeping up with the internal documents

Web records that were right when they were made fall behind in daily work, because the AI works from the internal documents and nobody misses the page. So every change goes through both.

1. When something is decided, finished, changed or newly found, write it in the source, and **in the same work** in the web records: the document it concerns, and the overview, timeline and current state if they change. A finished stage is added to the timeline when it is finished.
2. `python3 tools/pk_web.py pending` lists what has been left behind: internal documents of the wiki nobody decided about, and summaries and texts for people whose source changed. The `pk_docs.py` check and the commit hook show the same.
3. For a document listed as not decided, choose one. Put it on the web. Or retell it in a text for people and name it in `depends_on`. Or, if people have no use for it or must not see it, write it in `internal` of `web` (or `publish: false` in its front matter). Do not put documents in `internal` only to silence the message, and name files rather than whole folders where new decisions appear.
4. The tool cannot see a new decision added to a document that is already decided about when no text names it in `depends_on`. Judge that yourself from what changed.

## When editing

1. Find the source of the page with `pk_web.py list` and edit the source.
2. If the document has a summary, see whether the summary still fits (`pk_web.py summaries`). See that `pk_web.py pending` lists nothing from this change. `pk_web.py build` → look at the changed pages → commit the source and the result together.
3. The `pk_docs.py` check and `pk_web.py build --check` tell you about results that were not built again. In a project that builds on deployment, put `build` in the deployment command and leave `out` out of Git. The check may then say it is out of date, which is fine.

To move old `/records/` pages, do it one at a time. Confirm that all content is in a source, make it a web document, write the old address in `aliases`, and delete the old page.
