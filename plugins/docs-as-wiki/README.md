# Docs as Wiki

**English** · [한국어](https://github.com/tsusaikang/docs-as-wiki/blob/main/README.ko.md) · [日本語](https://github.com/tsusaikang/docs-as-wiki/blob/main/README.ja.md) · [简体中文](https://github.com/tsusaikang/docs-as-wiki/blob/main/README.zh-CN.md)

An agent skill that keeps your project's documents short, linked and consistent, however many AI sessions work on them.

It covers two kinds of documents, and keeps both as a wiki:

1. **Project records**, for people who follow the project: what was done, what was decided and why, what was found, and where things stand. They can be published as a web wiki.
2. **Internal documents**, which AI sessions and teammates work from: instructions, status, decisions, plans and specifications.

It does not cover what your project produces for its own readers, such as a product manual, a help center or a collection of reference articles. Those keep whatever form suits them.

AI sessions tend to append. After a few weeks `CLAUDE.md` is a diary, the same rule sits in three files, and two of them disagree. This skill gives every topic one page, links the pages like a wiki, and checks them at the start of each session and at every commit.

| Without it | With it |
|---|---|
| Status notes grow by one dated section per session | Status notes hold the current state and are edited in place. History goes to commits and an archive |
| The same decision is written in several files | Each fact has one page. Other documents link to it |
| A fact changes and old copies stay behind | The skill looks up which documents and pages depend on the fact and updates them together |
| People cannot see what the project did and decided | Optional web wiki of the project's records, with categories, search and backlinks |

It works in Claude Code, Claude Cowork and Codex, and in Antigravity as a copied skill folder. Different AI apps can take turns on the same repository, because the rules and the check script live in the repository.

![Home page of a sample web wiki with categories, search and recent documents](assets/web-wiki.png)

A web wiki of one project's progress records: what was decided, released, fixed and looked into. The project, names and figures are made up.

## Install

You need Git and Python 3.

**Claude Code**

```
/plugin install docs-as-wiki --marketplace tsusaikang/docs-as-wiki
```

If your version does not accept that line, run these in a terminal:

```
claude plugin marketplace add tsusaikang/docs-as-wiki
claude plugin install docs-as-wiki@docs-as-wiki
```

**Codex**

```
codex plugin marketplace add tsusaikang/docs-as-wiki
codex plugin add docs-as-wiki@docs-as-wiki
```

**Antigravity**

Copy the folder `skills/docs-as-wiki` of this repository to `~/.gemini/config/skills/docs-as-wiki`.

## Use

Open your project folder and say one of these.

1. `Use the docs-as-wiki skill in this project.`
   Sets up the rules, the status document and the check script.
2. `Check this project's documents with docs-as-wiki.`
   Finds documents that are bloated, duplicated, outdated or contradicting, shows a plan, and fixes them after you approve.
3. `The supplier moved delivery to March 12. Record it.`
   Updates the page that owns the fact and everything that repeats it.
4. `Turn this project's progress records into a web wiki.`
   Drafts categories and a local preview. Nothing is published until you approve where.

After the first setup you do not need to name the skill again.

The AI answers in the language you use. Files the skill creates (rules, status document, check results, web wiki) can be in English, Korean, Japanese or Simplified Chinese. It follows the language of your instruction file, or `"lang": "ja"` in `.pk-docs.json` (`en`, `ko`, `ja`, `zh`). In Japanese and Chinese projects, detailed error messages appear in English.

## Before you install: what it changes

- **It converts the document structure first.** The first time it is used in a Git repository that does not have its structure yet, the AI tells you, then starts converting the documents before your other request. It works in a separate Git worktree on a branch named `docs/wiki`. Your current branch stays as it is until you approve the result. To refuse, say `Don't convert this project.` Questions, read-only requests and urgent requests come first, and a document structure that someone designed on purpose is left alone.
- **It adds files to the repository:** a marked rule block in your AI instruction file, `.pk-docs.json`, scripts in `tools/`, and a Git pre-commit hook. Later AI sessions in that repository read the rule block and follow it. The hook prints a short report and never blocks a commit. It does not overwrite a hook you already have.
- **It fetches from your Git remote** when a check starts, and fast-forwards only when nothing can be overwritten. To turn this off, put `"pull": false` in `.pk-docs.json`.
- **It writes down new facts.** If the AI confirms something new about the project while answering you, it records it. To prevent that, say `Just look, don't change anything.`

## Privacy

Everything runs on your machine. The skill has no server, account or analytics, and sends nothing to its author. Its scripts use the network only for `git fetch` from remotes your repository already has. Details: [PRIVACY.md](https://github.com/tsusaikang/docs-as-wiki/blob/main/PRIVACY.md).

## Update and remove

| | Update | Remove |
|---|---|---|
| Claude Code | `claude plugin marketplace update docs-as-wiki`, then `claude plugin update docs-as-wiki@docs-as-wiki` | `claude plugin uninstall docs-as-wiki@docs-as-wiki` |
| Codex | `codex plugin marketplace upgrade docs-as-wiki`, then `codex plugin add docs-as-wiki@docs-as-wiki` | `codex plugin remove docs-as-wiki@docs-as-wiki` |
| Antigravity | Replace the folder | Delete the folder |

Removing the skill leaves your documents as they are. To remove its parts from a project as well, delete the rule block, `.pk-docs.json`, its scripts in `tools/` (`pk_docs.py`, `pk_wiki.py`, `pk_web.py`, `pk_lang.py`, `records-check.py`) and the pre-commit hook.

## If something goes wrong

- **The skill does not start.** Name it: `Use docs-as-wiki to …`.
- **The check does not run.** Make sure `python3 --version` works. On Windows, `python` may be a Microsoft Store shortcut, in which case install Python first.
- **You do not like the converted result.** Say so before approving. Nothing has changed on your branch.
- **Anything else.** Open an [issue](https://github.com/tsusaikang/docs-as-wiki/issues) with the output of `python3 tools/pk_docs.py`, after removing private names. Report security problems [privately](https://github.com/tsusaikang/docs-as-wiki/blob/main/SECURITY.md).

[Changelog](https://github.com/tsusaikang/docs-as-wiki/blob/main/CHANGELOG.md) · [MIT License](https://github.com/tsusaikang/docs-as-wiki/blob/main/LICENSE)
