# Privacy

Docs as Wiki is a set of instructions and local scripts. It has no server and no account.

- **What the author receives:** nothing. There is no analytics, telemetry or error reporting.
- **What the skill reads:** documents, data and Git history in the project you use it in, to do what you ask.
- **What it stores:** only files inside your repository and your local Git settings. You can read and delete all of them.
- **Network use:** when a check starts, and while a document conversion is under way, the scripts run `git fetch` and `git ls-remote` against remotes your repository already has. Git uses the sign-in already set up on your computer for this, as it does when you run the command yourself. The scripts do not read, store or send it. Setting `"pull": false` in `.pk-docs.json` turns that off. Pushing and publishing happen only when you or your project's instructions ask for it.
- **Your AI app:** Claude, Codex or Antigravity processes your documents under its own terms and privacy policy. This skill does not change that.
- **Web wiki:** pages are built on your machine. The builder stops when it finds text that looks like a Korean resident registration number, a Korean mobile number, a card number or an API key. It cannot recognise every kind of personal data, so review the pages before you publish them.

Questions: open an [issue](https://github.com/tsusaikang/docs-as-wiki/issues). Do not include personal data.
