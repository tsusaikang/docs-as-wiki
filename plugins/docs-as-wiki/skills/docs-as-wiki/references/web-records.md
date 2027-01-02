# Web records

Read this when dealing with introducing web records, their text, navigation, readability and deployment. For shared principles (facts belong in source documents, communication), when to apply, scope of approval, versions, finding the impact and completion criteria follow the [main instructions](../SKILL.md). For metadata and the check script see [links and checks](metadata-and-checks.md).

Web records are records of the project: how it is going and how it is run. They are not the place for what the project produces for its readers, and such a site is not converted into web records ("What it covers" in the main instructions).

**Their purpose is that a person can grasp the project without reading the AI's working files**: how it is organized, what stages it went through and how it changed, what was decided and why, and where it stands now, at any time and as far as they need. Overview first, then details by following links ("Why there are two" in the main instructions).

A record page is a screen that shows, one sheet at a time, things worth keeping and looking up again (decisions and reasons, costs and figures, procedures, maps of structures and accounts, timelines). Readers usually read it on a phone, having forgotten the conversation in which it was made.

**Contents**: 0. Look first · Introducing it for the first time · Choosing the address · Two kinds of pages · Pages and lists · Text for a first-time reader · Readability on a phone · Adding or editing a page · Each time you edit a document and commit · Protection and deployment · Choosing what to record

## 0. Look first

See whether the operating instructions (AGENTS.md, CLAUDE.md and so on) have rules for record pages, and whether the repository has a folder of record pages (for example `site/records/`, or `site/` for a dedicated site) and check scripts (`records-check.py`, `records-mobile-check.js` or equivalents). If `.pk-docs.json` has a `web` section, it is a web wiki; edit it as [web wiki](web-wiki.md) says. If there are rules for record pages, go to "Adding or editing a page" or "Each time you edit a document and commit". If the existing shared CSS is older than the readability criteria below, bring it in line only inside that project (do not edit other projects' sites in bulk). If there are none, go to "Introducing it for the first time".

## Introducing it for the first time

1. Look at the working rules, document map, related documents and data, Git remote and branches, and the existing website, domain, build and deployment settings.
2. First propose a place to publish that uses the existing environment, and if there is none, offer a new one (for example, push static pages to GitHub → automatic deployment with Cloudflare Workers; an option, not a must). Confirm service settings, prices and limits with official material and actual settings as far as needed. Choose the kind of address by what the domain is for ("Choosing the address" below).
3. For internal records, propose locking them behind a login by default. Example: `manage.<domain>` + Cloudflare Access (Google login, allowed emails only) + blocking search engines (`noindex` meta + `X-Robots-Tag` + robots.txt). If it is unclear whether it may be public, lock it and say so. `noindex` does not replace login protection.
4. Pick 2 or 3 candidates for the first records from the documents (title, content, evidence path, snapshot or current status). If the evidence is not enough, do not force the number.
5. Show what you found and your recommendation, and let the user settle the place to publish, how it is accessed, the first records and the allowed emails (do not ask again for a list already settled). The user creates accounts, logs in, pays and sets DNS and access permissions; the AI only guides through the steps.
6. Once settled, **make it a web wiki by default** ("Setting up" in [web wiki](web-wiki.md)). If it is only a few sheets to be read once, or the user wants it, make hand-made record pages: a list + one record + shared CSS (skeleton `records-base.css`) + metadata + check scripts (`affected`/`check`, phone width check), and deploy after passing `check` and the phone width check. Copy the scripts unedited from `scripts/` to the repository's `tools/`, and write the project's values in the `records` section of `.pk-docs.json` ("Using the scripts" in [links and checks](metadata-and-checks.md)).
7. Leave the actual paths, commands and what is published in one place in the project instructions, following "Connecting to the project's instructions" in the main instructions.

Finish the investigation and the proposal even before the user chooses. Ordinary building, editing, testing and later deployments within the settled scope do not need repeated approval.

### Choosing the address

| Case | Address | Example folder |
|---|---|---|
| Adding records of operation and decisions to an existing service or site, or keeping them with other functions on one domain | List (the home page, for a wiki) `/records/`, detail `/records/<slug>/` | `site/records/` |
| The domain (or subdomain) itself is a dedicated site made for browsing that project's records, output or catalog | List `/`, detail `/<slug>/` (site root) | `site/` |

- On a dedicated site, do not squeeze in `/records/` and leave only a redirect page from the root (`/`) to `/records/`. The `index.html` at the root is the list itself.
- If you cannot decide, show both options with the reasons and let the user choose. A site already running keeps its current addresses.
- Write the chosen way with the same values in the `records` section of `.pk-docs.json` (`dir`, `url_prefix`) and in the project instructions. Below, "list address" means the list of the chosen way (`/records/` or `/`).

## Two kinds of pages

| Kind | For | How it is updated |
|---|---|---|
| Snapshot | A decision, cost comparison, settled procedure or timeline as of a certain date | Show the as-of date large. Do not edit it each time the evidence document changes; **only when the conclusion changes or a pending item is finished**, first correct the evidence document and update the page in place. Only when the page as submitted or approved has to be kept, make the current version under a new slug and put "Earlier version. Latest: `<list address><new-slug>/`" at the top of the earlier page and in the list |
| Current status | Lists, balances, progress | Generated automatically by reading existing CSV, JSON or md at build time or when opened. Do not type figures again by hand in HTML. Show the basis of aggregation and the actual time the data was taken, as fits the way it is generated |

The as-of date and the last update date are different. Write both and state the time zone (for example `2026-10-21 KST`). Do not turn a judgment of a past point in time into the latest status, and when writing it up again with a new as-of date, say so. For typos and calculation errors, first correct the evidence document, then the page, keeping the as-of date and setting the update date to the day of the correction. If the evidence document has versions, write which version it is based on.

## Pages and lists

- Keep the existing site's URLs, list path and shared style. For a new setup, put `<slug>/index.html` under the list address chosen above, the list at the list address, and one shared CSS. Slugs are short words in Latin letters. Page files, shared CSS and check scripts are exceptions to date and version rules for file names because the path is the address. Their history is in Git.
- Basic order of a page: title → kind, as-of date, last update date → summary (key figures and conclusion, with important conditions and unconfirmed points right beside) → introduction (what and why, scope, premises, what is settled and what is pending) → body (concepts and conditions → tables and calculations → interpretation) → why it was decided this way → reference (only when needed) → evidence document paths at the bottom. Short pages may merge sections, and folding (`<details>`) is optional. Do not force the same number of sections or structure on every page. Do not invent reasons that are not in the evidence.
- The list holds every record without exception, with title, one-line description, kind, as-of date and update date, and a search box at the top (title, description, `data-keywords`). If there are few, newest first; beyond 10 to 15, group by categories whose names are settled with the user (criteria for dividing levels: "Categories" in [wiki](wiki.md)). Connect shared categories to list filters and category links on detail pages so that people can really reach the same category, and do not limit browsing by meaning to one main category for the menu.
- With the wiki, every document is in the automatically generated list, and the repository's document map has only the location of the wiki and the lookup commands. The older way is as follows.
- The repository's document map (the instruction file `AGENTS.md` or `CLAUDE.md`) also holds the list of pages and the evidence documents of each. A project that uses the wiki of internal documents ([wiki](wiki.md)) does not list pages one by one but only the location of the list and the lookup commands, so documents read every session do not grow as pages are added. Generate it from metadata where possible. Do not use the list to keep facts.
- On a record's detail page show why related records are linked, and backlinks. Readers browse through permitted links, categories, search and evidence guidance. An AI's lookup across documents and web uses the shared internal network of relations.

### Text for a first-time reader

How to apply the communication principle of the main instructions to record pages.

- First decide what the reader has to understand or judge with this record. State the purpose, scope, premises and current decision in the introduction, and spell out abbreviations and project-specific names at first use (for example, "DSR (debt service ratio)"). Write people with their roles.
- Write the summary at the top so that its meaning and the conditions under which it holds are clear from it alone: not "saves 35%" but "if you drive 10,000 km a year or less, buying is 35% cheaper than leasing in total cost over 3 years". Figures and conclusions in the summary must have their grounds in the body.
- Rewrite questions and answers from the conversation as explanations that stand on their own. Do not rely on the conversation or on content not yet introduced, as in "the earlier comparison", "the quote the user received", "as you asked". If a question is useful, turn it into one anyone might ask. "The table above" only when the table really is right above.
- If earlier material is needed, summarize the key premises in two or three sentences and give the title and link (`<list address><slug>/` or repository path).
- In the body, only what is needed for the judgment now. Detailed formulas, past comparisons and the history of replies go to the reference part or a link to the evidence document. Keep conditions and unconfirmed points that change the conclusion right beside it, and do not hide them by folding. Do not mix current and past conditions, or confirmed amounts and assumptions.
- **A request to add, supplement or reflect something is editing.** Do not append a new section at the end; look at the whole page and choose among inserting, replacing, merging and moving. Clean up outdated conclusions and duplicates together (do not leave history such as "it was originally A, but" in the body; history is in the evidence documents and Git).
- **Review as a first-time visitor**: after making or editing a page, read it from top to bottom: order of explanation (concepts and conditions before tables and calculations), wording that depends on a conversation, terms and pointers, duplicates, body and reference kept apart, place of conditions and unconfirmed points. If something is wrong, do not just change the wording; move it and connect what comes before and after. If possible, give only the page file to a separate agent without the context of the conversation and have it point out, "as a first-time reader, what is not understandable, what is assumed, what order is awkward". If the whole is hard to read, it is not finished even if every requested item is in.

### Readability on a phone

- Readable without zooming is the default. Body, card text, important help and table text **18px or more** (`1.125rem`); supporting explanations, notes, table details, input guidance and forms **16px or more** (`1rem`, which also prevents iOS from zooming on input); dates and badges **14px or more** (`0.875rem`). A larger size the user set and the browser's text setting come first.
- Text sizes only in rem/em, `html { font-size: 100% }`. Body line height 1.7 to 1.85, and contrast of 4.5:1 or more for body and gray supporting text in both light and dark.
- Do not shrink text on narrow screens. Adapt with margins, layout (several columns → one, wrapping buttons) and `overflow-wrap: anywhere`. Wide tables scroll sideways only inside `.table-wrap`; `pre { overflow-x: auto }`, `img { max-width: 100% }`, dates in tables in `<time>`.
- No `user-scalable=no` or `maximum-scale` in the viewport, no shrinking everything with zoom or transform, and do not block pinch zoom.
- Do not stop at enlarging the body. Find small text in cards, notices, lists, help, table cells, forms, badges, footnotes and code with `grep -rn "font-size" <site>/` and bring it in line.
- The skeleton is `records-base.css` (change colors and margins, but keep sizes, units and structure).
- **Phone width check**: when you make a page or edit the shared CSS, serve it locally (`python3 -m http.server 8000 -d <site folder>`) and run `node <path>/records-mobile-check.js <address> ...`, which looks at the computed text sizes, contrast, horizontal overflow, clipping and overlapping buttons by value at 360 and 430px × text 100 and 125% × light and dark (no output = passed). If there is no Playwright, tell the user it can be installed, and for now run the script's `check()` in the console of the browser's device mode. If you edited the shared CSS, run it again on the list, a page with a table, the longest page and so on. Do not judge only by screenshots of different sizes.

## Adding or editing a page

1. See whether all the content is already in evidence documents. Write a missing fact first in the document that deals with that topic.
2. Decide the kind (snapshot or current status) and make the page: shared CSS, viewport meta, `record-meta`, the criteria for the text above, `.table-wrap` for wide tables, evidence paths at the bottom.
3. Add one line to the list and one line to the repository's document map (page ↔ evidence; skipped with the wiki).
4. First-time visitor review → `check` (look at warnings too) → phone width check → commit and push.
5. Give the address after confirming the deployment ("Protection and deployment" below).

## Each time you edit a document and commit

Ask first what this change gives a person to know: a decision, a finished stage, a new state. If no page tells it, add or extend one in the same work (with a web wiki: "Keeping up with the internal documents" in [web wiki](web-wiki.md)). The impact tool finds only pages that already exist.

Documents and pages are not 1:1, so do not leave the impact to memory. Before committing (or right after, with `affected HEAD~1`) run `affected`, and open and judge only the pages that come up: for a snapshot, edit it as a whole and review it all again only when the conclusion changes or a pending item is finished; for a current status page, only when the generating logic cannot hold the new data. If you edited it, change the update date in `record-meta` and in the list together and commit. If you made or deleted a page or an evidence document moved, run `check`. Even with 0 candidates, review the meaning with the "search outside the registered scope" of the main instructions.

## Protection and deployment

- Do not put account numbers, national identity numbers, phone numbers, passwords or API keys even on a locked site: not in the text, HTML comments, metadata, JSON sent to the browser, images or build output. Generate current status from only the fields needed, and do not copy whole original data into the web folder.
- Do not put originals of internal documents in a static public folder. Convert and send out only the text of documents designated for publication and permitted fields. Show evidence as repository-relative paths (the web wiki does not carry paths; find them with `pk_web.py list`).
- Before deploying internal content, confirm that login protection is really on and that there is no way around it through the default deployment address, previews or data paths. Record the address with `pk_docs.py access web login "<what the user said>" --url <address>`; from then on every check opens it without signing in and says whether it stays closed. If steps for the user remain (accounts, DNS), finish the local work and say it is not deployed yet.
- Commit and push to the approved repository and branch and use the existing deployment path. Do not commit changes of other work together.
- Put the actual commit hash in a file such as `meta.json` at build time, and give the finished address after confirming the deployed hash and the actual page. Do not call it deployed just because the push succeeded. A 404 on a new page may mean it is not live yet, so check the hash first and do not conclude that it is a login problem. If it is delayed, check again at intervals, and state what you could not confirm.

## Choosing what to record

- Start from what a person would ask about the project: What is it and what is it made of? How did it get here? What was decided, and why? What does it cost, and how is it run? Where does it stand and what is open? If the records do not answer one of these although the sources do, something is missing. This is about covering the questions, not about publishing every internal document. Leave out steps that matter only to the AI's own work.
- "Write this down", "put it on the web" → record it first in the related work document, then make it a page. If there is no site, the steps for introducing it for the first time.
- In a project that has adopted it, record decisions, costs, procedures, structures and timelines people will look up for a long time within the same scope even without a request, and say so in one line. If it is the same topic as an existing record, update that as a whole; if it is an independent topic, a new page. If its value or how far to publish it is unclear, ask.
- Do not pile up fast-changing progress as snapshots. If needed, make a current status page.
