# Changelog

## 3.1.0 (2027-01-01)

- The skill's instructions are now in English. Rule block, status template, check results and web wiki screens are available in English, Korean, Japanese and Simplified Chinese.
- The language follows the project's instruction file. `"lang"` in `.pk-docs.json` overrides it. Existing Korean projects stay in Korean.
- The scope is stated clearly: a project's progress records and its internal documents, not the content the project produces for its readers.
- Known limit: in Japanese and Chinese projects, detailed error messages appear in English.
- README in four languages, and privacy, security and contribution notes.

## 3.0.0 (2027-01-01)

First public release. The skill was developed privately under another name before this.

- Internal documents as a wiki: one page per topic, lookup of what depends on a page, structure checks.
- Web wiki of the project's records for people, with categories, search and backlinks.
- Conversion of existing projects in a separate worktree, applied only after approval.
- Check script and commit hook that report growth, duplicates, dated sections and broken links.
