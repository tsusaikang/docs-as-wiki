# Using the skill in an orchestrator setup

Read this only when the project runs with an orchestrator: one session (the orchestrator) talks with the user, hands work to other sessions (threads, workers), gathers and passes on the results, and several sessions may edit the same documents. It applies if the project instructions or the session guidance say so, or if this session hands out work or was handed work. It does not apply to projects where one session works from start to end (including different AIs taking over in turn).

The rule block, status document sections, check script, and the principles and completion criteria of the [main instructions](../SKILL.md) stay as they are. This file adds only **who writes what, where and when**. For shared principles and scope of approval follow the main instructions, and for setting up follow [setting up and checking documents](doc-check.md).

## 1. The source is the documents in the project folder, memory is a guide

- The source of facts, decisions, statuses and open items is the Markdown in the project folder (instruction files, status document, topic documents). Other AIs (Codex, Antigravity and so on) must be able to take over, so keep the source folder where those AIs open it too (the repository on the user's computer and its remote). A fact that exists only in a space visible inside one AI product (its shared folder, project memory, conversations) does not exist for other AIs.
- "Documents read every session" (the instructions, current state and open items the rule block speaks of) are these source documents. If there is a memory index that is read automatically when a session starts, that index serves only as the entrance to the source.
- Keep only two things in project memory (notes read and written only with the product's own tools).
  1. Guide: the location of the source folder, the paths of the instructions and status document to read first, the check command.
  2. Notes on running the orchestration: things that mean something only inside that product, such as how work is divided and how to use its tools.
- Do not write the project's facts, decisions, statuses or open items in memory. If they are already there, move them to the source documents and leave only a one-line link in memory. If memory and documents disagree, follow the documents and correct the memory.

## 2. What the orchestrator does

The orchestrator does not edit documents itself. It delegates the recording so that nothing is missed, and checks.

- **Delegate recording.** When a fact to record comes up in the conversation, such as the user's decision, a reply received or a checked result (including rule 8 of the rule block), pass it to a thread with the user's own words, the source and how far it was checked. If a thread is responsible for that topic, send it there; if not, open a new thread to record it. Until the thread reports that it wrote it down, tell the user "I have passed it on to be recorded", not "I recorded it".
- **What to hand over.** The location of the source folder, the instructions and status document to read first, the documents this thread will edit (its writing scope), which items of the status document it is responsible for, the commit and push rules, and documents other threads are editing now.
- **Do not give the same document to two or more at once.** If overlap cannot be avoided, hand it out in turn. Several threads edit the status document, but each edits only the lines of its own items, so that may be handed out at the same time (section 3). The category table of the wiki is the same: edit only the rows of the categories you add or correct.
- **Check both halves.** When a thread reports that it recorded something, see that it names the web record too, or says why people do not need it.
- **Be ready for a change of orchestrator.** The only thing the orchestrator may hold is the state of the orchestration (threads in progress, what is waiting for the user's answer). Before the context grows large, hand out everything that still has to be recorded, and keep the orchestration state in the memory notes. Do not write the orchestration state in the project's status document (it means nothing to other AIs). The project's handover already happens as threads update the sections of the status document.
- When answering the user about the state, read the source status document and answer. Do not answer from memory or a summary alone.

## 3. What a thread does

- **Start.** Read the instructions and the status document by way of the memory guide. A thread that will edit documents runs the check command as rule 1 of the rule block says.
- **Web records.** The thread that changes a fact also updates what people see of it on the web, in the same work (`pk_web.py pending`). If another thread is in charge of those pages, report what has to change there. Overview, timeline and current state are shared: edit only the sentences about your work.
- **Writing scope.** Edit the documents assigned to you, and documents affected by your change that no other thread is editing (the unit of completion is still the range of meaning affected). If a document you were told another thread is editing is affected, do not edit it; put it in the report.
- **Do not overwrite each other.** Read the file again right before editing, and change only the part to be changed. Do not rewrite a whole file from what you remember. After editing, read it again or use `git diff` to see that only your change went in and no one else's change disappeared.
- **Status document.** Edit only the lines of your own work: the sentences about it in "Current state", adding and deleting its items in "Open items", and "Decisions still in force" settled in that work. Do not rewrite a whole section or other people's items. Updating it before finishing is that thread's handover. What the thread did stays in commit messages and the report to the orchestrator.
- **Commit.** Stage only the paths you edited (`git add <path>`). Do not use `git add -A` or `git commit -a`, which also take in files others have half edited. If it fails because of `.git/index.lock`, try again after a moment, and do not delete the lock file. If there is a remote, push when the work is done, and if it is rejected, bring in the changes (`git pull --rebase`) and push again. Report a conflict you cannot resolve.
- **Report.** The documents edited, whether committed and pushed, the lines edited in the status document, effects found outside the writing scope, and what could not be recorded.

## 4. When the shared folder is slow

If the shared folder downloads files each time they are first read, like a network mount, follow the document map, links, backlinks and `affected` to find the affected range and open only the files needed. Search the whole repository only when really necessary, such as repairing accumulated problems or checking old paths after a rename or deletion, and narrow the folder.

## 5. Handing over to another AI and coming back

- Before handing over: see that no project fact exists only in memory, that all commits are pushed to the remote, and that "Next starting point" in the status document is right now. Another AI cannot read the memory or this product's conversations.
- When coming back after another AI worked: bring in the remote changes and read the source documents first. Correct the memory guide and orchestration notes where they disagree with the documents.
