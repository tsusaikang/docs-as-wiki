# Docs as Wiki

**English** · [한국어](https://github.com/tsusaikang/docs-as-wiki/blob/main/README.ko.md) · [日本語](https://github.com/tsusaikang/docs-as-wiki/blob/main/README.ja.md) · [简体中文](https://github.com/tsusaikang/docs-as-wiki/blob/main/README.zh-CN.md)

An agent skill that keeps your project's documents short, linked and consistent, however many AI sessions work on them.

It covers two kinds of documents, and keeps both as a wiki:

1. **Internal documents**, which AI sessions work from: instructions, status, decisions, plans and specifications.
2. **Web records**, which people read: how the project is organized, how it has changed, what was decided and why, and where it stands.

The files an AI writes for its own work are hard for people to follow, so people get their own content as web pages, made from the same facts. When something changes, the AI updates both in the same work, and a check names what the web records have not caught up with. Both are wikis because the things they describe are related as a network: one decision touches several parts, and one part has many decisions. Documents in that shape hold each fact once and link the rest.

It does not cover what your project produces for its own readers, such as a product manual, a help center or a collection of reference articles. Those keep whatever form suits them.

AI sessions tend to append. After a few weeks `CLAUDE.md` is a diary, the same rule sits in three files, and two of them disagree. This skill gives every topic one page, links the pages like a wiki, and checks them at the start of each session and at every commit.

| Without it | With it |
|---|---|
| Status notes grow by one dated section per session | Status notes hold the current state and are edited in place. History goes to commits and an archive |
| The same decision is written in several files | Each fact has one page. Other documents link to it |
| A fact changes and old copies stay behind | The skill looks up which documents and pages depend on the fact and updates them together |
| The project's files are written for the AI, and people cannot see what was done and decided | People read a web wiki of the project, with categories, search and backlinks |

It works in Claude Code, Claude Cowork and Codex, and in Antigravity as a copied skill folder. Different AI apps can take turns on the same repository, because the rules and the check script live in the repository.

![Home page of a sample web wiki with categories, search and recent documents](assets/web-wiki.png)

A web wiki of one project's progress records: what was decided, released, fixed and looked into. The project, names and figures are made up.

## Install

You need Git and Python 3.7 or later. Your project does not have to be a Git repository yet: the AI recommends it and can set it up for you.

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

Optional: once the internal documents are a wiki, the check can also report code files that no document mentions. Ask for it, or list the files in the `wiki` section of `.pk-docs.json`: `"inventory": ["src/**/*.js", "!src/**/*.test.js"]`. `!` leaves files out.

The AI answers in the language you use. Files the skill creates (rules, status document, check results, web wiki) can be in English, Korean, Japanese or Simplified Chinese. It follows the language of your instruction file, or `"lang": "ja"` in `.pk-docs.json` (`en`, `ko`, `ja`, `zh`). In Japanese and Chinese projects, detailed error messages appear in English.

## Before you install: what it changes

- **It asks whether to convert your document structure.** If a Git repository does not have the skill's structure yet, the AI does what you asked first, then asks. Nothing starts before you agree. The conversion runs in a separate Git worktree on a branch named `docs/wiki`, and your current branch changes only after you approve the result. You choose now, later or never. It starts only if you say now. After later it asks again in 14 days, or when you said; after never it does not ask again. If the project looks busy (commits in the last 24 hours, uncommitted changes, or a merge or rebase in progress), it still asks and tells you what it found. Other work on the project has to stop during the conversion. It cannot see work on another computer that was not pushed. If the project already has its own document structure or check tools, it tells you what they do and what is missing, and you choose whether to keep them. Check tools your project already has are replaced only if the new ones report the same things. If the project has no web records for people, it also asks whether to make them, and does not call the conversion complete until you decide.
- **It adds files to the repository:** a marked rule block in your AI instruction file, `.pk-docs.json`, scripts in `tools/`, and a Git pre-commit hook. Later AI sessions in that repository read the rule block and follow it. The hook prints a short report and never blocks a commit. It does not overwrite a hook you already have.
- **It recommends Git once.** If the folder is not under Git, the AI explains why it helps and asks. Only after you approve does it check for secrets, write `.gitignore`, and create the repository and first commit. Everything stays on your computer unless you ask for a remote, which is private by default. If you say no, it writes `"git": false` in `.pk-docs.json`, does not ask again, and leaves your document structure as it is.
- **It checks who can see the project.** Each check asks GitHub, without signing in, whether your repository is public, and opens the address you recorded for your web records to see that they stay behind the login. It reports what it finds and asks you; it never changes who can see them.
- **It fetches from your Git remote** when a check starts, and fast-forwards only when nothing can be overwritten. To only be told what is new, put `"pull": "look"` in `.pk-docs.json`; `"pull": false` turns it off.
- **It writes down new facts.** If the AI confirms something new about the project while answering you, it records it. To prevent that, say `Just look, don't change anything.`

## Privacy

Everything runs on your machine. The skill has no server, account or analytics, and sends nothing to its author. Its scripts use the network only for `git fetch` from remotes your repository already has. That command uses the Git sign-in already set up on your computer, as it does when you run it yourself. The scripts do not read, store or send the sign-in. Details: [PRIVACY.md](https://github.com/tsusaikang/docs-as-wiki/blob/main/PRIVACY.md).

## Update and remove

| | Update | Remove |
|---|---|---|
| Claude Code | `claude plugin marketplace update docs-as-wiki`, then `claude plugin update docs-as-wiki@docs-as-wiki` | `claude plugin uninstall docs-as-wiki@docs-as-wiki` |
| Codex | `codex plugin marketplace upgrade docs-as-wiki`, then `codex plugin add docs-as-wiki@docs-as-wiki` | `codex plugin remove docs-as-wiki@docs-as-wiki` |
| Antigravity | Replace the folder | Delete the folder |

After an update, the next time the skill is used in a project it also replaces the project's script copies in `tools/` with the new version and tells you. If your project has a web wiki that deploys on push, it asks before pushing the rebuilt pages.

Removing the skill leaves your documents as they are. To remove its parts from a project as well, delete the rule block, `.pk-docs.json`, its scripts in `tools/` (`pk_docs.py`, `pk_wiki.py`, `pk_web.py`, `pk_lang.py`, `records-check.py`) and the pre-commit hook.

## If something goes wrong

- **The skill does not start.** Name it: `Use docs-as-wiki to …`.
- **The check does not run.** Make sure `python3 --version` works. On Windows, `python` may be a Microsoft Store shortcut, in which case install Python first.
- **You do not like the converted result.** Say so before approving. Nothing has changed on your branch.
- **Anything else.** Open an [issue](https://github.com/tsusaikang/docs-as-wiki/issues) with the output of `python3 tools/pk_docs.py`, after removing private names. Report security problems [privately](https://github.com/tsusaikang/docs-as-wiki/blob/main/SECURITY.md).

[Changelog](https://github.com/tsusaikang/docs-as-wiki/blob/main/CHANGELOG.md) · [MIT License](https://github.com/tsusaikang/docs-as-wiki/blob/main/LICENSE)
