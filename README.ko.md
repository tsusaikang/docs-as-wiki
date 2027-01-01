# Docs as Wiki

[English](README.md) · **한국어** · [日本語](README.ja.md) · [简体中文](README.zh-CN.md)

AI 세션이 아무리 많이 거쳐 가도 프로젝트 문서를 짧고, 서로 이어지고, 어긋나지 않게 관리하는 에이전트 스킬입니다.

두 가지 문서를 맡고, 둘 다 위키로 관리합니다.

1. **프로젝트 진행 기록**: 무엇을 했고, 무엇을 왜 정했고, 무엇을 알아냈고, 지금 어디까지 왔는지를 프로젝트를 지켜보는 사람이 읽는 기록입니다. 웹 위키로 만들어 볼 수 있습니다.
2. **내부 문서**: AI 세션과 함께 일하는 사람이 일할 때 보는 지침, 상태, 결정, 계획, 사양입니다.

제품 설명서, 도움말, 자료 모음처럼 프로젝트가 독자에게 내놓는 결과물은 맡지 않습니다. 그런 문서는 각자 알맞은 형태로 두면 됩니다.

AI는 문서에 계속 덧붙이는 버릇이 있습니다. 몇 주가 지나면 `CLAUDE.md`는 일기장이 되고, 같은 규칙이 세 파일에 적혀 있고, 그중 둘은 서로 다릅니다. 이 스킬은 주제마다 문서를 하나씩 두고 위키처럼 이은 다음, 세션을 시작할 때와 커밋할 때마다 점검합니다.

| 쓰기 전 | 쓴 뒤 |
|---|---|
| 상태 문서에 세션마다 날짜 절이 하나씩 쌓인다 | 상태 문서에는 지금 상태만 두고 그 자리에서 고친다. 경과는 커밋과 보관 문서로 간다 |
| 같은 결정이 여러 파일에 적혀 있다 | 사실마다 적는 곳이 하나이고, 다른 문서는 링크만 둔다 |
| 사실이 바뀌어도 옛 내용이 남는다 | 그 사실에 기대는 문서와 페이지를 찾아 함께 고친다 |
| 프로젝트가 무엇을 했고 정했는지 사람이 보기 어렵다 | 진행 기록을 분류·검색·역링크가 있는 웹 위키로 볼 수 있다(선택) |

Claude Code, Claude Cowork, Codex에서 쓸 수 있고, Antigravity에서는 스킬 폴더를 복사해 씁니다. 규칙과 점검 스크립트가 저장소 안에 있어서, 여러 AI 앱이 같은 저장소를 번갈아 맡아도 됩니다.

![분류, 검색, 최근 문서가 있는 웹 위키 견본의 첫 화면](assets/web-wiki.png)

한 프로젝트의 진행 기록을 담은 웹 위키입니다(영어 화면). 무엇을 정하고, 내놓고, 고치고, 조사했는지가 들어 있습니다. 프로젝트와 이름, 숫자는 모두 지어낸 것입니다.

## 설치

Git과 Python 3이 필요합니다.

**Claude Code**

```
/plugin install docs-as-wiki --marketplace tsusaikang/docs-as-wiki
```

이 명령이 듣지 않는 버전이면 터미널에서 다음을 실행합니다.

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

이 저장소의 `skills/docs-as-wiki` 폴더를 `~/.gemini/config/skills/docs-as-wiki`로 복사합니다.

## 쓰는 법

프로젝트 폴더를 열고 이렇게 말합니다.

1. `이 프로젝트는 docs-as-wiki 스킬을 쓴다.`
   규칙, 상태 문서, 점검 스크립트를 갖춥니다.
2. `docs-as-wiki로 이 프로젝트 문서를 점검해 줘.`
   길어진 곳, 중복, 낡은 내용, 모순을 찾아 계획을 보여 주고, 승인하면 고칩니다.
3. `거래처가 납품일을 3월 12일로 바꿨어. 기록해 둬.`
   그 사실을 맡은 문서와, 같은 내용이 적힌 곳을 모두 고칩니다.
4. `이 프로젝트의 진행 기록을 웹 위키로 만들어 줘.`
   분류 초안과 내 컴퓨터에서 보는 미리보기를 만듭니다. 올릴 곳을 승인하기 전에는 올리지 않습니다.

처음 갖춘 뒤에는 스킬 이름을 말하지 않아도 됩니다.

AI는 사용자가 쓰는 언어로 답합니다. 스킬이 만드는 것(규칙, 상태 문서, 점검 결과, 웹 위키)은 영어·한국어·일본어·중국어(간체)로 나옵니다. 지침 파일의 언어를 따르고, `.pk-docs.json`에 `"lang": "ja"`처럼 적어 정할 수도 있습니다(`en`, `ko`, `ja`, `zh`). 일본어와 중국어 프로젝트에서는 자세한 오류 문구가 영어로 나옵니다.

## 설치하기 전에: 무엇을 바꾸나요

- **문서 구조를 먼저 바꿉니다.** 아직 새 구조가 아닌 Git 저장소에서 처음 쓰면, AI가 먼저 알린 뒤 부탁한 일보다 문서 전환을 먼저 시작합니다. 작업은 별도 Git worktree의 `docs/wiki` 브랜치에서 하고, 결과를 승인할 때까지 지금 브랜치는 그대로입니다. 원하지 않으면 `이 프로젝트는 전환하지 마`라고 하면 됩니다. 질문, 조회만 하는 부탁, 급한 일은 먼저 처리하고, 누군가 일부러 설계한 문서 구조는 건드리지 않습니다.
- **저장소에 파일을 더합니다.** AI 지침 파일 안의 표시된 규칙 블록, `.pk-docs.json`, `tools/`의 스크립트, Git pre-commit 훅입니다. 그 저장소를 여는 다음 AI 세션도 규칙 블록을 읽고 따릅니다. 훅은 짧은 점검 결과만 보여 주고 커밋을 막지 않으며, 이미 있는 훅은 덮어쓰지 않습니다.
- **Git 원격에서 새 커밋을 받습니다.** 점검을 시작할 때 확인하고, 덮어쓸 것이 없을 때만 받아서 반영합니다. 끄려면 `.pk-docs.json`에 `"pull": false`를 적습니다.
- **새로 확인한 사실을 적습니다.** 답하는 동안 프로젝트에 관한 새 사실을 확인하면 기록합니다. 원하지 않으면 `조회만 해. 고치지 마.`라고 하면 됩니다.

## 개인 정보

모두 내 컴퓨터에서 돕니다. 이 스킬에는 서버도, 계정도, 사용 통계도 없고, 만든이에게 아무것도 보내지 않습니다. 스크립트가 네트워크를 쓰는 것은 저장소에 이미 등록된 원격에서 `git fetch`할 때뿐입니다. 자세한 내용은 [PRIVACY.md](PRIVACY.md)(영어)에 있습니다.

## 업데이트와 제거

| | 업데이트 | 제거 |
|---|---|---|
| Claude Code | `claude plugin marketplace update docs-as-wiki` 다음에 `claude plugin update docs-as-wiki@docs-as-wiki` | `claude plugin uninstall docs-as-wiki@docs-as-wiki` |
| Codex | `codex plugin marketplace upgrade docs-as-wiki` 다음에 `codex plugin add docs-as-wiki@docs-as-wiki` | `codex plugin remove docs-as-wiki@docs-as-wiki` |
| Antigravity | 폴더를 새것으로 바꿉니다 | 폴더를 지웁니다 |

스킬을 지워도 문서는 그대로 남습니다. 프로젝트에서도 걷어 내려면 규칙 블록, `.pk-docs.json`, `tools/`의 스크립트(`pk_docs.py`, `pk_wiki.py`, `pk_web.py`, `pk_lang.py`, `records-check.py`), pre-commit 훅을 지웁니다.

## 잘 안 될 때

- **스킬이 움직이지 않는다.** `docs-as-wiki로 …해 줘`처럼 이름을 넣어 말합니다.
- **점검이 돌지 않는다.** `python3 --version`이 되는지 봅니다. Windows에서는 `python`이 Microsoft Store 바로가기일 수 있으니, 그러면 Python을 먼저 설치합니다.
- **전환 결과가 마음에 들지 않는다.** 승인하기 전에 말하면 됩니다. 원래 브랜치는 바뀌지 않았습니다.
- **그 밖의 문제.** `python3 tools/pk_docs.py` 결과에서 비공개 이름을 지우고 [이슈](https://github.com/tsusaikang/docs-as-wiki/issues)로 남겨 주세요. 한국어로 써도 됩니다. 보안 문제는 [비공개로](SECURITY.md) 알려 주세요.

[바뀐 내역](CHANGELOG.md) · [MIT 라이선스](LICENSE)
