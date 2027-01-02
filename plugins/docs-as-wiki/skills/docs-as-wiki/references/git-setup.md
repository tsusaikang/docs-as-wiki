# Managing a project with Git

Read this when the check prints a `[git]` line, or the user asks about managing the project with Git. This skill leans on Git: it compares with earlier versions, keeps history out of the documents, and lets any change be taken back. So **recommend Git to the user, and set it up once they approve.** Do not run `git init` before they approve.

**Contents**: Recommending it · Where the repository goes · Setting it up after approval · A copy somewhere else · When the user says no

## Recommending it

1. Say it **once**, in two or three sentences, in the user's language: that this folder has no history now, what Git gives (see what changed and when, go back to any earlier state, hand the work to another AI or computer), that it stays on this computer unless they choose otherwise, and that you will do the setup. Ask whether to set it up.
2. Do not hold up the request for this. If the request only needs an answer or a small edit, do it and add the recommendation at the end. If it will create or reorganize many files, recommend first, because the state before the work is worth keeping.
3. Do not recommend it for a one-off question or for a folder that is not a project, such as Downloads or the whole home folder. If you were told to only look, do not set anything up.

## Where the repository goes

| Where the files are | What to do |
|---|---|
| A folder on the user's computer that they chose for this project | The best place. Recommend setting it up there |
| A temporary or working folder the AI app gave, because the user did not choose a folder | First recommend choosing a folder on the computer, and say that files here may disappear when the conversation ends. If they choose one, copy the files there and set it up there. If they want to go on as it is, Git is still useful here: changes can be compared and taken back while the folder exists. Say clearly that it does not protect against the folder itself disappearing, and hand over the files or push to a remote before the work ends |
| A cloud container whose folder is discarded later | The same as above. Without a remote, the repository disappears with the container |
| A folder kept in sync by a service such as iCloud Drive, OneDrive, Dropbox or Google Drive, or a network drive | It works, but syncing the inside of `.git` from two computers can damage it. Say so, and suggest a folder outside the synced area with a remote for the second computer. The user decides |
| A folder inside another repository | Do not create a second one inside. Show which repository it belongs to and ask whether to use that |

Find out which one it is from the path and what the app says about the folder. If you cannot tell, ask the user instead of guessing.

## Setting it up after approval

1. **Look first.** Run `git --version` and `git rev-parse --show-toplevel`. If Git is not installed, tell the user how to install it on that system (the official installer on Windows, `xcode-select --install` on macOS) and go on after that. Look at the list of files, their sizes and what they are.
2. **Write `.gitignore` before the first commit.** Leave out passwords, API keys and `.env` files, caches, dependencies, build results that can be made again, and files of the operating system. Search the remaining files for keys and passwords too. What once went into a commit stays in the history even after it is deleted.
3. **Ask about what is not clear**: personal information or contracts, originals of tens of megabytes or more, and folders that look unrelated. Show them in one list and ask once.
4. **Create it**: `git init -b main`. If `user.name` and `user.email` are not set, ask the user which to use and set them for this repository only. Do not invent them and do not change the global settings.
5. **First commit**: add the files by path, look at `git status`, and commit the files as they are now, before changing any of them. Say in one line how many files went in and what was left out.
6. If the user is setting this skill up, go on with [setting up and checking documents](doc-check.md) or [moving to the new structure](move.md). The first commit is the state to go back to.

From then on commit each finished change with a message that says what changed and why. Follow the project's own rules for versions and pushing if it has any. With a remote, see "Keeping the folder and GitHub in step" in [links and checks](metadata-and-checks.md).

## A copy somewhere else

A repository on one computer is a history, not a backup. Once it is set up, tell the user in one sentence that a private remote, such as a private GitHub repository, adds a copy and lets other computers continue the work. Create or connect a remote only when they say so, **private by default**. The check asks about it while there is no remote: record "later" or "no" with `pk_docs.py access repo later|none "<what the user said>"`. What goes up is the whole project folder except what `.gitignore` leaves out. After the first push run the check again, so that it is seen to be private. They sign in and give permissions themselves. Before the first push, look once more for secrets and personal information.

## When the user says no

Do the request without Git. Write `"git": false` in `.pk-docs.json` in that folder (create the file with only this if there is none), so that the check does not recommend it again. If they do not want a file added, leave it out and do not bring it up again in this conversation. If they change their mind later, remove that line and set it up.

Without Git, do not start moving to the new structure. Organizing documents is still possible: keep a copy of the files before the work as [managing documents](documents.md) says.
