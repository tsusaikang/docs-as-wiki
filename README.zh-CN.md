# Docs as Wiki

[English](README.md) · [한국어](README.ko.md) · [日本語](README.ja.md) · **简体中文**

一个智能体技能:无论经过多少次 AI 会话,都让项目文档保持简短、相互链接、前后一致。

它负责两类文档,并都以维基的形式管理:

1. **项目进展记录**:供关注项目的人阅读,记录做了什么、决定了什么及其原因、发现了什么、目前进展到哪里。可以发布为网页维基。
2. **内部文档**:AI 会话和协作者工作时使用的指令、状态、决定、计划和规格。

产品手册、帮助中心、资料汇编等项目向读者提供的成果不在范围之内,保持各自合适的形式即可。

AI 习惯不断往文档里追加内容。几周之后,`CLAUDE.md` 变成了日记,同一条规则写在三个文件里,其中两个还互相矛盾。这个技能让每个主题只有一个页面,像维基一样把页面链接起来,并在每次会话开始和每次提交时进行检查。

| 使用前 | 使用后 |
|---|---|
| 状态文档每次会话都多出一个带日期的小节 | 状态文档只保留当前状态,直接在原处修改。经过写进提交记录和归档文档 |
| 同一个决定写在多个文件里 | 每个事实只写在一处,其他文档只放链接 |
| 事实变了,旧内容还留着 | 查出依赖该事实的文档和页面,一并更新 |
| 人很难看清项目做了什么、决定了什么 | 可以把进展记录做成带分类、搜索和反向链接的网页维基(可选) |

可在 Claude Code、Claude Cowork 和 Codex 中使用;在 Antigravity 中需要复制技能文件夹。规则和检查脚本都放在仓库里,因此不同的 AI 应用可以轮流处理同一个仓库。

![网页维基示例的首页,包含分类、搜索和最近的文档](assets/web-wiki.png)

一个项目的进展记录网页维基(英文界面),记录了决定、发布、修复和调研的内容。项目、姓名和数字均为虚构。

## 安装

需要 Git 和 Python 3.7 或更高版本。项目还不是 Git 仓库也没关系:AI 会建议用 Git 管理,经你同意后帮你完成设置。

**Claude Code**

```
/plugin install docs-as-wiki --marketplace tsusaikang/docs-as-wiki
```

如果你的版本不支持这条命令,请在终端中运行:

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

把本仓库的 `skills/docs-as-wiki` 文件夹复制到 `~/.gemini/config/skills/docs-as-wiki`。

## 使用方法

打开项目文件夹,然后这样说:

1. `这个项目使用 docs-as-wiki 技能。`
   准备好规则、状态文档和检查脚本。
2. `用 docs-as-wiki 检查这个项目的文档。`
   找出过长、重复、过时和矛盾的内容,先给出计划,经你同意后再修改。
3. `供应商把交货日期改到了 3 月 12 日,记录一下。`
   更新负责该事实的页面,以及所有写着相同内容的地方。
4. `把这个项目的进展记录做成网页维基。`
   生成分类草案和本地预览。在你同意发布位置之前不会发布。

首次设置之后,不需要再说出技能的名字。

可选:把内部文档转换成维基之后,检查还可以报告没有写进任何文档的代码文件。可以让 AI 开启,或在 `.pk-docs.json` 的 `wiki` 部分列出文件:`"inventory": ["src/**/*.js", "!src/**/*.test.js"]`。`!` 表示排除的文件。

AI 会用你使用的语言回答。技能生成的内容(规则、状态文档、检查结果、网页维基)支持英语、韩语、日语和简体中文。默认跟随指令文件的语言,也可以在 `.pk-docs.json` 中写入 `"lang": "ja"` 这样的设置来指定(`en`、`ko`、`ja`、`zh`)。在日语和中文项目中,详细的错误信息以英文显示。

## 安装之前:它会改变什么

- **询问是否转换文档结构。** 如果 Git 仓库还没有采用这个技能的结构,AI 会先完成你的请求,然后再询问。在你同意之前不会开始任何操作。转换在单独的 Git worktree 的 `docs/wiki` 分支上进行,只有在你认可结果之后才会合入当前分支。你可以选择「现在」「以后」或「不转换」,只有选择「现在」才会开始。选择「以后」,会在 14 天后或你指定的时间再问;选择「不转换」,就不会再问。如果项目看起来正在使用(最近 24 小时内有提交、有未提交的更改,或者正在进行合并或变基),它仍会询问,并告诉你发现了什么。转换期间,该项目的其他工作需要暂停。它无法看到其他电脑上尚未推送的工作。有人特意设计过的文档结构不会被改动。项目原有的检查工具,只有在新工具能报告同样的内容时才会被替换。
- **在仓库中添加文件。** 包括 AI 指令文件中带标记的规则块、`.pk-docs.json`、`tools/` 中的脚本,以及 Git pre-commit 钩子。之后打开该仓库的 AI 会话也会读取并遵守规则块。钩子只显示简短的检查结果,不会阻止提交,也不会覆盖已有的钩子。
- **建议一次使用 Git。** 如果文件夹没有用 Git 管理,AI 会说明好处并询问你。只有在你同意之后,才会检查是否含有机密信息、编写 `.gitignore`,并创建仓库和第一次提交。在你要求连接远程仓库之前,一切都只保存在你的电脑上,远程仓库默认为私有。如果你拒绝,就在 `.pk-docs.json` 中写入 `"git": false`,不再询问,也不改变文档结构。
- **从 Git 远程仓库获取新提交。** 检查开始时会查看远程,只有在不会覆盖任何内容时才合入。要关闭此功能,请在 `.pk-docs.json` 中写入 `"pull": false`。
- **记录新确认的事实。** 如果 AI 在回答过程中确认了与项目有关的新事实,就会记录下来。如果不需要,请说 `只查看,不要修改。`

## 隐私

一切都在你的电脑上运行。这个技能没有服务器、账号或使用统计,也不会向作者发送任何内容。脚本只在对仓库中已登记的远程执行 `git fetch` 时使用网络。此时 Git 会像平常一样使用你电脑上已经设置好的登录信息。脚本不会读取、保存或发送这些信息。详情见 [PRIVACY.md](PRIVACY.md)(英文)。

## 更新与卸载

| | 更新 | 卸载 |
|---|---|---|
| Claude Code | 先运行 `claude plugin marketplace update docs-as-wiki`,再运行 `claude plugin update docs-as-wiki@docs-as-wiki` | `claude plugin uninstall docs-as-wiki@docs-as-wiki` |
| Codex | 先运行 `codex plugin marketplace upgrade docs-as-wiki`,再运行 `codex plugin add docs-as-wiki@docs-as-wiki` | `codex plugin remove docs-as-wiki@docs-as-wiki` |
| Antigravity | 用新文件夹替换 | 删除文件夹 |

更新之后,下次在项目中使用本技能时,它也会把 `tools/` 中的脚本副本换成新版本并告诉你。如果项目的网页 wiki 在 push 后会自动部署,它会在 push 重新生成的页面之前先询问。

卸载技能后,你的文档保持原样。如果也想从项目中移除,请删除规则块、`.pk-docs.json`、`tools/` 中的脚本(`pk_docs.py`、`pk_wiki.py`、`pk_web.py`、`pk_lang.py`、`records-check.py`)以及 pre-commit 钩子。

## 遇到问题时

- **技能没有启动。** 请说出它的名字,例如 `用 docs-as-wiki ……`。
- **检查无法运行。** 请确认 `python3 --version` 可以执行。在 Windows 上,`python` 可能只是 Microsoft Store 的快捷方式,这时请先安装 Python。
- **对转换结果不满意。** 在同意之前告诉 AI 即可。原来的分支没有任何变化。
- **其他问题。** 请先从 `python3 tools/pk_docs.py` 的输出中删去不便公开的名称,再提交 [Issue](https://github.com/tsusaikang/docs-as-wiki/issues),可以使用中文。安全问题请[私下报告](SECURITY.md)。

[更新日志](CHANGELOG.md) · [MIT 许可证](LICENSE)
