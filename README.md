# docs-as-wiki

A skill that keeps a project's working documents usable while AI sessions keep adding to them. It is written in Korean and works best in Korean-language projects.

- Keeps the files an AI reads every session (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, status notes) short, by moving history out and giving each fact one home.
- Connects internal documents like a wiki, so a change can be traced to every document and page that depends on it.
- Builds a readable web wiki for people from the same documents and data, if you want one.
- Works in Claude Code, Claude Cowork, Codex and Antigravity on the same repository.

**한국어 안내는 [아래](#한국어-안내)에 있습니다.**

## Install

### Claude Code

```
/plugin install docs-as-wiki --marketplace tsusaikang/docs-as-wiki
```

On versions that do not accept this one-line form, run these two commands in a terminal:

```
claude plugin marketplace add tsusaikang/docs-as-wiki
claude plugin install docs-as-wiki@docs-as-wiki
```

To update later: `claude plugin marketplace update docs-as-wiki`, then `claude plugin update docs-as-wiki@docs-as-wiki`.

### Codex and Antigravity

Copy the folder `skills/docs-as-wiki` of this repository to `~/.agents/skills/docs-as-wiki`. Both apps read that folder. In Antigravity, a copy in `~/.gemini/config/skills/` takes precedence. To update, replace the folder with the new one.

### Requirements

Git and Python 3. The optional phone-width check of web pages also needs Node.js and Playwright, which you install yourself.

## Examples

1. `Use the docs-as-wiki skill in this project.` Sets up the rules, the status document and the check script.
2. `Check this project's documents with docs-as-wiki.` Finds bloated, duplicated, outdated or contradicting documents, shows a plan, and fixes them after you approve.
3. `The supplier moved delivery to March 12. Record it.` Updates the document that owns the fact and everything that repeats it.
4. `Turn this project's records into a web wiki.` Drafts categories and a local preview. It is published only where and when you approve.

## What it does in your repository

Read this before you install. The skill does more than answer questions.

- **It converts the document structure first.** When it is first used in a Git repository that does not have its structure yet, the AI tells you so and starts converting the documents before your other request. It works in a separate Git worktree on a branch named `docs/wiki`. Your current branch does not change until you approve the result. Say "don't convert this project" to stop it for good. Questions, read-only requests and urgent requests are handled first, and a document structure that someone designed on purpose is left alone.
- **It adds files to the repository**: a marked rule block in your AI instruction file, `.pk-docs.json`, scripts in `tools/`, and a Git pre-commit hook. The rule block affects later AI sessions in that repository, because they read it. The hook only prints a short report and never blocks a commit. An existing hook is not overwritten.
- **It fetches from your Git remote** when a check starts, and fast-forwards only when nothing can be overwritten. Turn this off with `"pull": false` in `.pk-docs.json`.
- **It records new facts.** In a project that uses the skill, the AI also writes down project facts it confirms while answering. Say "just look" or "don't change anything" to prevent that.

To remove it, uninstall the plugin, then delete the rule block, `.pk-docs.json`, the copied `tools/` scripts and the pre-commit hook.

## Privacy

The skill is text and local scripts. It has no server, no account, no analytics, and sends nothing to its author. The only network access in its scripts is `git fetch` from the remotes your repository already has. Your AI app processes your documents under its own terms. Web pages are built locally, and the builder stops when it finds patterns that look like resident registration numbers, mobile numbers or similar secrets.

## Help

Report problems and security concerns in [GitHub Issues](https://github.com/tsusaikang/docs-as-wiki/issues). Do not include private project content. If a check reports a problem, run `python3 tools/pk_docs.py` in the project and include its output with private names removed.

MIT License.

---

## 한국어 안내

AI와 오래 일할수록 불어나고 어긋나는 프로젝트 문서를 계속 쓸 수 있는 상태로 유지하는 스킬입니다.

- AI가 매번 읽는 문서(`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, 상태 문서)에는 지금 필요한 것만 두고, 한 사실은 한 곳에만 적습니다.
- 내부 문서를 위키처럼 연결해, 하나를 고치면 함께 고칠 곳을 찾습니다.
- 원하면 같은 문서와 데이터로 사람이 보는 웹 위키를 만듭니다.

### 설치

- **Claude Code**: `/plugin install docs-as-wiki --marketplace tsusaikang/docs-as-wiki`
- **Codex·Antigravity**: 이 저장소의 `skills/docs-as-wiki` 폴더를 `~/.agents/skills/docs-as-wiki`로 복사합니다. 새 판이 나오면 폴더를 통째로 바꿉니다.
- Git과 Python 3가 필요합니다.

### 쓰는 법

- 「이 프로젝트는 docs-as-wiki 스킬을 쓴다」: 규칙, 상태 문서, 점검 스크립트를 넣습니다.
- 「docs-as-wiki로 문서 점검해 줘」: 불어나거나 겹치거나 어긋난 문서를 찾아 계획을 보여 주고, 승인받은 뒤 고칩니다.
- 「이 프로젝트 웹 기록을 위키로 만들어 줘」: 분류 초안과 미리보기를 먼저 보여 줍니다.

### 설치하기 전에 알아 둘 것

- **문서 구조를 먼저 바꿉니다.** 아직 이 스킬의 구조가 아닌 Git 저장소에서 처음 쓰면, AI가 그 사실을 알리고 부탁한 일보다 먼저 전환을 시작합니다. 따로 만든 복사본(`docs/wiki` 브랜치)에서 바꾸므로 지금 브랜치는 승인하기 전까지 그대로입니다. 원하지 않으면 「이 프로젝트는 바꾸지 마」라고 하면 됩니다.
- **저장소에 파일을 넣습니다.** AI 지침 파일의 규칙 블록, `.pk-docs.json`, `tools/`의 스크립트, 커밋 훅입니다. 규칙 블록은 그 저장소에서 일하는 다음 AI 세션에도 적용됩니다. 훅은 결과만 보여 주고 커밋을 막지 않습니다.
- **점검을 시작할 때 Git 원격의 새 커밋을 받아 옵니다.** 덮어쓸 위험이 없을 때만 받고, `.pk-docs.json`에 `"pull": false`를 적으면 꺼집니다.
- **새로 확인한 사실을 문서에 적습니다.** 원하지 않으면 「조회만 해」라고 합니다.
- 만든 사람에게 보내는 정보는 없습니다.
