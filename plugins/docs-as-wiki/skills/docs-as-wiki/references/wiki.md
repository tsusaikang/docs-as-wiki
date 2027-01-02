# Wiki of internal documents

Read this when linking and categorizing, like a wiki, the internal documents (.md) that are looked up when needed. That includes deciding whether to start a new document or merge, deciding on categories, and introducing the wiki in an existing project. For shared principles, scope of approval and completion criteria follow the [main instructions](../SKILL.md), and for how to use the script in detail follow [links and checks](metadata-and-checks.md).

This is for documents the project works from, not for what it produces for its readers ("What it covers" in the main instructions).

The reason for the wiki form is not the number of documents. A decision, a part, a cost and an event are related to each other in many directions, and documents in folders or in one long file cannot show that without writing the same thing several times. In a wiki each has one place and the relations are links, the same shape as the relations themselves ("Why there are two" in the main instructions).

Do not split documents that are read every session (instructions, current state, open items) into the wiki. They are read in one place as now, and hold only the location of the wiki and its lookup commands. The wiki is the layer of documents that follows from there.

**Contents**: When to use the wiki form · Structure · What should be a document and what should not · What to write at the head of a document · Categories · Order for finding and editing · Setting up in an existing project · Projects that already manage a list of document links

## When to use the wiki form

**Convert one project at once, to the end.** Do not move bit by bit starting with new topics. When new and old documents are mixed, the same rule stays in two places, and once only one is corrected, no one can tell which is right. Having few documents now is not a reason to put it off.

1. **Do it in a copy.** Leave the original as it is until approval. If work went on in the original during the conversion, merge it into the copy before applying.
2. **Read everything, including the instructions, status document, handovers and README.** Old sentences survive most in these documents. **Read also what only one AI product can see** (project memory, project instructions and files in the app), as far as you can open it. Move facts, decisions and procedures of the project that exist only there into the document for that topic, with the source and date, and after the result is applied leave only the location there. If the two disagree, treat it as in 4. Do not move personal details or secrets.
3. **Decide on one place for the content of each topic, and turn the same content elsewhere into links.** Splitting documents alone does not reduce contradictions. The place for rules that apply to all work is the instructions read every session.
4. **For content that contradicts, look for evidence.** If a commit or a completion record confirms which side is right, bring it in line with that side and write it in the report. If it cannot be confirmed, do not choose; ask the user.
5. **Correct the places that use old names and paths.** Look as far as tools, code comments, error messages, check scripts and the evidence lists of web records. Write old section names used by past records that cannot be edited in `aliases` of the new document.
6. **Check.** Look for missing content, remaining duplicates, broken links and the checks the project already had. Of the text taken out, keep past events word for word in an archive document.
7. **Bring the web records people read in line with the organized documents.** Change evidence links to the new places and correct content that disagrees. Do not merge the documents AIs read and the web people read into one.
8. **Show the result, get approval, and apply it at once.**

After converting, decide the place of a new topic by "What should be a document" below, and each time a rule changes, search in several wordings whether the same content is written elsewhere. If an old sentence remains even in one place, a wiki contradicts itself too. Do not change the meaning of rules the user set when moving them. If the meaning changes, show the old and new sentences and get approval.

In a project that is not converted yet, ask the user once whether to convert, and start only after they approve ([moving to the new structure](move.md)). Until the move is applied, work in the original the current way, and do not move only part of it in advance.

## Structure

- **One topic per document.** One decision, spec, procedure, event or piece of research is one document. When a new fact comes up, look with `find` whether there is a document for this topic; if there is, edit it, and if not, create one by the criteria below.
- **Categories are one table.** Keep each category's name, parent, scope and lead document in `docs/categories.md`. Do not create a file per category; the script computes the list of members.
- **Backlinks and uses of files are computed.** Write only forward links in documents. Leave evidence, data and image files alone, and see who uses them with `show <file path>`.
- **Do not write current status and totals by hand.** Take lists of unsolved items and figures from source data and fields such as `status`.
- **Do not create an index file.** It is computed each time you ask, so it never gets outdated and never conflicts when several sessions edit.
- **Write links as standard relative Markdown links.** Environments that cannot run the script and other AIs can follow them by reading the files alone. Paths already written only as text, like `` `notes/rules.md` ``, do not have to be rewritten: if they match an actual file exactly, they are read as reference links. Turn on the `wikilinks` setting only in projects that already use `[[ ]]`.

## What should be a document and what should not

Keep it separate only when all four are met.

1. It is not a fact whose source is already code, settings or data. For such facts only link the location, and write in the document only reasons and conditions that are not in the code.
2. It is one topic whose title alone says what it deals with.
3. It changes separately from other content, or is referred to separately from two or more places.
4. It has at least one of reason, condition or exception, so one line is not enough.

| If the content is | Where it goes |
|---|---|
| Repeated cases of the same shape (transactions, inspections, inquiries) | One row of a CSV or JSON. With `data` in the settings, each row can be found and linked |
| A decision that fits in one line | "Decisions still in force" in the status document, or one line in a topic document |
| Environment variables, schema, API format | The source is code and settings. The document holds only why |
| Two documents where editing one always means editing the other, or that are always opened together in one task | Merge into one |
| A fragment that cannot be understood without another document | Put it back as a section of the original document |
| A document mixing sections with different categories or dependencies | Split |

- Do not split or merge by number of characters.
- **Keep overview documents.** Create one only when it has a question of its own, such as how several documents relate and the overall conclusion (for example, why the payment structure is the way it is), and link individual facts without writing them again. Do not create summaries that bundle several topics for convenience.
- Before splitting, merging or moving many documents at once, show the plan first as "Scope of approval" in the main instructions says.

## What to write at the head of a document

Only two things are required: role and categories. Do not write what the text or Git already tells (title, update date, simple references).

```yaml
---
role: decision
categories: [Payments, External services]
asof: 2026-12-31
depends_on:
  - ../data/fees.csv | used to calculate the fee
  - settlement.md#closing-time | follows the closing time
---
```

| Field | When to write it |
|---|---|
| `role` | Always. One of decision, spec, procedure, event, research, overview (add more with `roles` in the settings). The Korean, Japanese and Chinese names work too: 결정, 사양, 절차, 사건, 조사, 개요 / 決定, 仕様, 手順, 出来事, 調査, 概要 / 决定, 规格, 流程, 事件, 调研, 概览 |
| `categories` | Always. Only names in the category table, several allowed |
| `asof` | For facts that differ by point in time. It is the as-of date of the content, not the day it was edited |
| `depends_on` | When this document may become wrong if the target changes. `path#section \| reason`. For further reading, a link in the text is enough |
| `status`, `milestone` | When people look at them together, such as unsolved or replaced |
| `id`, `aliases` | When an ID different from the file name is needed, or it must also be found by an old name or abbreviation. The default ID is the file name, and it must be unique in the wiki |
| `publish` | `true` publishes it as it is in the [web wiki](web-wiki.md) (default is private). Links to private documents are checked too |

Use only three shapes: `name: value`, `[list]` and `- item`. Do not put front matter in originals, evidence or generated output. Link such files from the documents that refer to them.

## Categories

```markdown
| Category | Parent | Scope | Lead document |
|---|---|---|---|
| Payments | - | Structure and policy of money received from customers | [Payments overview](payments-overview.md) |
| Settlement | Payments | Money paid to sellers | |
```

(The column names also work in Korean `분류 | 상위 | 범위 | 대표 문서`, Japanese `分類 | 上位 | 範囲 | 代表文書` and Chinese `分类 | 上级 | 范围 | 代表文档`.)

- Categories cover only membership that rarely changes: functional area, technical layer, parties involved. **Values that change with time, such as status or milestone, are fields, not categories.**
- Several parents can be written with commas. A cycle is an error.
- Put a document only in the most specific category. Putting a document of a subcategory in its ancestor category as well is an error. The only exception is the lead document of that ancestor category.
- **Decide on levels not by the number of documents, but by whether several different subjects can appear in that place.** A subject is a unit for which records pile up separately, such as a client, a product, a site or a supplier. If it is a distinction that will really come up in this project, add the level even if there is only 1 record now. If there is one subject with merely many records, do not divide. **Even with several subjects, do not divide if most records concern several subjects together.** Divide only when records arise separately for each subject.
  - Example: a project that serves several client companies has `Client requests > company` even if there is only one request from one client now. A project for a single client has just `Client requests` even with 200 records. Four screen themes are different subjects, but if the records of changes usually concern all four together, keep one category `Themes`.
  - Judge whether it is likely to come up by the project's purpose and scope, and ask the user if it is not clear. Settle only the levels in advance, and do not create categories for subjects that have no record yet.
  - Do not make levels from dates or statuses. Find such values by fields.
- When more than `split_hint` (default 40) documents belong directly to a category, a warning appears. It does not mean "divide"; it is a signal to see whether a distinction is missing by the criteria above. If none is missing, leave it.
- Use these criteria in the same way for the categories of internal documents and of web records people read.
- Create a new category only when existing ones cannot hold the document or a level by the criteria above is missing, and write its scope in one sentence. Do not take the same category as a dependency or the same event.

## Order for finding and editing

1. Find documents with `python3 tools/pk_wiki.py find <word>`, look at links and backlinks with `show <document>`, and open only the documents needed. Do not wander by opening documents one by one.
2. Edit the source document. For a new document, look at the category table and choose categories.
3. Find dependent documents and record pages, including indirect ones, with `affected` and judge the real impact. Documents that only link to it as a reference and changed files no one links to are listed separately.
4. Correct structure errors with `check` and commit together.

Where Python cannot be used, read the category table, search with `grep -rn '<word>' docs/` and follow links. Grepping for a document's name gives its backlinks. State in the report the structure checks that could not be done then.

## Setting up in an existing project

Do it at once, in the order of "When to use the wiki form" above. For starting, taking over and approval follow [moving to the new structure](move.md). The scope is the internal documents and the web records for people. If there are no web records, the user decides whether to make them ("Projects without web records for people" in the same file). Do not put it into a project the user said not to convert.

In the copy, put `"wiki": {"docs": ["docs/"]}` in `.pk-docs.json` and add the scripts with `python3 <skill>/scripts/pk_docs.py sync --write`. Documents not divided yet are counted as uncategorized and are not errors, so the number of uncategorized documents shows what is left.

- The archive folders (`archive` in `.pk-docs.json`) and `exclude` are left out of the wiki. If such documents hold the same word, `find` gives their paths separately.
- If documents contain link lists a tool inserted, write their start and end text in `generated`. Left as they are, backlinks would be misread as forward links. `check` points out places that look like such blocks.
- `tools/records-check.py` is needed even in a project without web records, because `pk_wiki.py` uses its functions for reading Git changes and sections. Leave it in place; it checks no pages without a `records` section.
- **If code files must each be written in a document**, list them in `inventory`, and `check` reports as an error every file that no document in use links to or names: `"inventory": ["src/**/*.js", "tools/*.py", "!tools/pk_*.py"]`. `*` stays inside one folder, `**/` covers the folders below, and `!` leaves files out. Write each file, with one line on what it does, in the document that explains that part; naming only its folder does not count. Use this when the project had such a check or the user wants it, not by default. **A project converted with a version before 3.3.0 may have lost such a check**: when `sync` says so, look in the Git history for a removed tool or file table. If there was one, turn `inventory` on with the same files, add the files it reports to the documents, and tell the user in one line.
- Make the first category table by going through the actual document titles and the subjects the project deals with, and settle the names with the user. Do not fix a number, and decide levels by the criteria in "Categories" above. Do not create in advance categories without a clear use.
- Leave web record pages (`/records/` and so on) as they are. If the settings have `records`, the evidence of pages is also in the graph and shows up in `affected`.
- In the document map of the instructions write only the location of the wiki and the commands `find`, `affected` and `check`. Do not copy a list of documents.

## Projects that already manage a list of document links

In a project that has kept the roles, categories and relations of documents in one JSON file (a document map, a ledger of relations), do not move that file; read it. **That file stays the source**, and the script only reads it. Create new topic documents by the same criteria, but register them in that file, and do not write role and categories again in the front matter. If they are in both places, `check` reports an error.

```json
"wiki": {"docs": ["."],
         "maps": ["notes/doc-map.json", {"file": "ledger/relations.json", "topics": "ledger/topics.json"}],
         "data": [{"file": "web/catalog.json", "list": "records", "id": "slug", "categories": "topics",
                   "sources": "sources", "related": "related_records"}],
         "generated": [["[relations-start]: #", "[relations-end]: # (generated-relations-end)"]],
         "history_roles": ["archived history", "research history"]}
```

- Shapes `maps` reads: documents are in a `docs` or `nodes` list (`path`, `id`, `title`, `role`, `scope`, `topics`), relations in `links` inside a document or in separate `edges` (`from`, `to`, `kind` or `type`, `why` or `reason`, `when`). Categories are read from `topics` in the same file or from the file given as `topics`. Kinds of relations are `depends`, `depends_on` (dependency), `refers`, `references` (reference) and `conflicts` (conflict). Other names are reported as errors.
- A site that builds its web pages from a JSON list has that list read as `data`. If each row has its own page file, write the location as `"page": "web/pages/{id}.js"`. `sources` is evidence (dependency), `related` is related pages (reference).
- An .md inside `docs` that is not in the list is an error (except beginnings listed in `exclude` of the list). If the list covers only some documents, write `"partial": true` in that `maps` entry. Registering twice is also an error, and a title different from the document, an empty reason, role, scope or category, and web evidence pointing to a file not in the list are warnings. To replace a check that blocked these too, turn them into errors with `"strict": true`. For a project that writes different titles on purpose, `"titles": false`.
- A role that is not in the list's `roles` and a relation pointing to a file that does not exist are errors. If files other than .md must be registered, write them in that `maps` entry like `"inventory": ["notes/*.json"]` (looks only inside one folder).
- If several entries (screens) use one file, tell them apart by `id`, and they show separately as `file#id`.
- Write the role names of past records in `history_roles`, and they go to the end of `find` results and only their number shows in the reference list of `affected`. Documents in archive folders (`archive`) are treated so without being listed.
- `find` also searches the text of data and code files registered in the list and shows them separately below the documents. It does not search what is not registered.
- A file registered in the list is in the graph even if it is an archive document, data or code. For generated documents in `exclude`, only the links in their text are not read.
- To replace a tool in use with this script, first compare the two in a copy: whether all links the existing tool knows are there, and whether, over the last few dozen commits, every dependent document the existing tool found appears in `affected --base <commit>~1 --head <commit>`. This script does not replace features that build maps or link blocks from the list, or checks unique to that tool, so keep the tool or that part of it for them.
