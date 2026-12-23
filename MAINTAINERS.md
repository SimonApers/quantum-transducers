# Maintainer guide

How to run the QTrans registry day to day. Rules (statuses, verification, credit, AI use) are in
[GOVERNANCE.md](GOVERNANCE.md); this file is the how-to.

- Repository: https://github.com/SimonApers/quantum-transducers
- Zulip: https://qutra.zulipchat.com, channels `#Papers`, `#Problems`, `#Goals`
- AI notes: `ai/QT-n/`, a tree parallel to `problems/`; rules in [ai/README.md](ai/README.md)
- Bots post to Zulip as the Zulip bot whose email and key are stored as GitHub secrets (see "Automation").

## 1. One-time setup on your computer

```bash
git clone https://github.com/SimonApers/quantum-transducers.git
cd quantum-transducers
python3 -m venv .venv && source .venv/bin/activate      # run `source .venv/bin/activate` again in new terminals
pip install -r tools/requirements.txt
python3 tools/qtrans.py check                            # should report 0 errors
```

Optional: the GitHub CLI (`gh`), needed only to recreate labels with `tools/setup_labels.sh`. Install the
official package from https://cli.github.com, not your distribution's, then `gh auth login` (browser).

**Editing in Obsidian** works, with one limit: its properties panel cannot edit lists of objects
(`related`, `working_on`, `resolution`). Edit those in Source mode. Write lists as real lists:
`areas: [primitives, symmetry]`, not one item containing the whole text, and keep a space after every colon.

## 2. Git habits

- `git pull` before you start: the bots commit too (the index regenerates after every push).
- `git commit -am "..."` stages files git already tracks. New files need `git add <path>` first.
- Put `closes #N` in a commit message to close issue N when the commit reaches `main`.
- `git diff` opens a pager: press `q` to leave it.
- If a pull says "skipped previously applied commit", the bot already made the same change: nothing is lost.

## 3. Automation

| Workflow | Runs when | Does |
| --- | --- | --- |
| `validate` | A pull request is opened or updated | `qtrans.py check`: front matter, IDs, statuses, verification rules |
| `regenerate` | A push to `main` | Rebuilds `problems/INDEX.md`, `CREDITS.md` and the generated tables in problem and goal pages, and commits them |
| `paper-to-zulip` | An "Add a paper" issue is opened | Opens `#Papers > [KEY] Authors: Title`, renames the issue `[Paper] Title (Author)`, replies with the link. Repeats of an earlier issue go to the existing topic and the new issue is closed as a duplicate |
| `registry-to-zulip` | A "Propose a problem" issue is opened, or problem, goal or AI-note pages change on `main` | Opens `#Problems > Proposal: <title>`; opens `#Problems > QT-n: <title>` and `#Goals > Gn: <title>` for new pages; posts status, statement-version and title changes; announces new AI notes, and their promotion, in the problem's topic |
| `ai-note-to-pr` | An "Add an AI note" issue is opened | Writes `ai/QT-n/<date>-<slug>.md` with the transcript and attachments, runs the check, opens a pull request that closes the issue, and replies on the issue |

Never edit the text between `<!-- qtrans:begin ... -->` and `<!-- qtrans:end ... -->`: it is regenerated.
Keep the marker lines themselves, or the tables stop updating.

**Secrets and variables** (Settings → Secrets and variables → Actions; on a personal-account repository only the owner can edit them):

| Name | Kind | Value |
| --- | --- | --- |
| `ZULIP_BOT_EMAIL` | Secret | The Zulip bot's email |
| `ZULIP_BOT_API_KEY` | Secret | The Zulip bot's API key. If it leaks: Zulip → Personal settings → Bots → generate a new key, then update this secret |
| `ZULIP_PAPERS_CHANNEL_ID` | Variable | `#Papers` channel ID (from its Zulip URL, `#narrow/channel/<ID>-Papers`) |
| `ZULIP_PROBLEMS_CHANNEL_ID` | Variable | `#Problems` channel ID |

The bot can only do what its Zulip owner can: post and start topics in the three channels. Zulip site and
channel names are set at the top of the two `*-to-zulip.yml` workflow files.

**Re-running a bot:** Actions → the workflow → Run workflow. `paper-to-zulip` takes an issue number.
`registry-to-zulip` takes `proposal` (with an issue number) or `bootstrap` (opens topics for every existing
problem and goal: run it once only, at setup). `ai-note-to-pr` takes an issue number: use it after the author
has fixed an issue the bot rejected.

**For `ai-note-to-pr`** the repository owner must allow it once: Settings → Actions → General → Workflow
permissions → tick "Allow GitHub Actions to create and approve pull requests".

## 4. Handling issues

Assign the issue to yourself first, so two maintainers don't do the same work.

### "Add a paper"

The bot has already opened the Zulip topic (or, for a repeat, closed the issue as a duplicate).

1. Check the bot replied on the issue and the topic exists. If not, read the `paper-to-zulip` run in Actions,
   fix the cause, and re-run it with the issue number.
2. Out of scope? Explain kindly and close as "not planned".
3. If the bot's reply says the paper is already in `references.bib`, skip to step 6.
4. Add the BibTeX entry at the end of `literature/references.bib`, under the key the bot suggested. Copy the
   format of the existing entries (`@misc` with `eprint` and `archivePrefix` for arXiv papers). Check the key
   is unused. For journal papers decide the year (the bot uses the arXiv year: `BJY23` vs the journal's `BJY24`);
   if you change the key, rename the Zulip topic to match.
5. Add a line to `literature/README.md` under the right heading:
   `- [KEY] Authors. *Title.* [arXiv:ID](https://arxiv.org/abs/ID). One-line note.`
6. If the issue names related problems, add the paper to their References (and Known results if relevant).
7. `git commit -am "Add KEY to the bibliography (closes #N)"` and `git push`.

### "Propose a problem"

The bot has opened `#Problems > Proposal: <title>` for discussion.

1. Check the four criteria in GOVERNANCE.md (clarity, relevance, significance, feasibility) and for duplicates
   in `problems/INDEX.md`. You judge the statement, not its correctness. Unclear: add the label
   `needs-precise-statement` and ask the proposer on the issue.
2. Create the page: `python3 tools/qtrans.py new-problem --title "..." --goal G1`
   (sub-problem: add `--parent QT-m --relation special-case`; relations: special-case, lemma, relaxation, step,
   variant). Copy the form's answers into the page. Set `posed_by`, `source`, `curators` (you), `ai_use`
   (the form's "no AI used" is `none`), `tracking_issue` (the issue number).
3. Set `status: open` if all four criteria hold, otherwise leave `proposed`.
4. **Before pushing**, rename the Zulip topic `Proposal: <title>` to `QT-n: <title>`, with the title exactly as
   in the page (cut at 60 characters). The bot's opening post then lands after the earlier discussion.
5. `python3 tools/qtrans.py check`, then `git add problems/QT-n && git commit -m "Add QT-n (refs #N)"`, push.
6. On GitHub: retitle the issue `QT-n: <title>`, replace the label `proposal` by `tracking`, add `area: ...`
   labels. Keep it open: it is the problem's tracking issue (people subscribe to it). For a sub-problem, add it
   as a sub-issue of the parent's tracking issue.

### "Report progress"

1. `python3 tools/qtrans.py new-note QT-n --slug short-name --kind <kind>`.
2. Copy the form's answers. For text written in Zulip, convert the math first:
   `python3 tools/qtrans.py from-zulip message.md`.
3. Required: `responsible` (one human), `ai_use` (+ `ai_details` if not none), `understanding` for partial
   results, solutions, counterexamples and verifications. A verification needs `verifies` (the file name of the
   checked note) and `method`.
4. Notes are never rewritten after merging; corrections go in a new note.
5. Commit with `closes #N`.

### "Declare work"

Add to the problem's front matter (Source mode in Obsidian):

```yaml
working_on:
  - who: "Name or group"
    since: 2027-01
    contact: "Zulip @Name"
```

Declarations are non-exclusive; the validator warns after 6 months. If a private channel was requested,
create `#wg-<name>` (private, protected history) and invite the members.

### "Add an AI note"

The bot does the filing. If it rejects the issue (unknown problem, no tools listed), it says why on the issue;
once the author has edited it, re-run `ai-note-to-pr` with the issue number. Otherwise it opens a pull request
`AI note for QT-n: <title>` with a checklist. Review it for format, scope and disclosure, **not** correctness:

1. It is about the problem, and the statement version is right.
2. Tools and the level of human checking are stated honestly. A long argument marked `full` deserves a question.
3. Nothing confidential, no one else's unpublished results, nothing copied from a paper beyond short quotes.
4. Attachments are what they claim to be. Do not run attached code to review it.

Then merge it ("Squash and merge"); the issue closes by itself and the Zulip bot announces the note.
To ask for changes, comment on the pull request: you or the author can edit the files on its branch.

The `validate` check does not run on the bot's pull requests (GitHub does not let a bot's pull request
start other workflows), but the bot ran the same check before opening it. To run it anyway, close the pull
request and reopen it.

**Promotion.** When someone checks an AI note and records the result as a note in `problems/QT-n/notes/`,
set `promoted_to:` in the AI note to that note's path. That is the one edit allowed to a merged AI note,
besides fixing typos. The Zulip bot announces it.

### "Challenge"

Discuss with the other curators first. Outcomes:

- Statement flawed: bump `statement_version`, add a line under "Statement history" crediting who found it.
- Gap in a claimed solution: set the status back to `open`.
- Substantiated challenge to a solved problem, seconded by an independent researcher: set `under-revision`.

## 5. Status changes

| Change | What to do |
| --- | --- |
| Solution or counterexample claimed | Merge the claim note, set `under-revision`, label the tracking issue `needs-verification`, ask for verifiers in the problem's topic |
| Verified | Two independent verification notes (not the claimant, co-authors or their students). Fill `resolution` (answer, route: verification, evidence: the claim note's path, date), set `solved` |
| Settled by a peer-reviewed paper | Two curators agree. `resolution` with route `publication` and the DOI as evidence, set `solved` |
| Claim withdrawn or gap found | Set `open` again; leave the notes |
| Retire | Set `retired`, give the reason as the first line of the page |

The validator refuses `solved` without a resolution block or without enough verifications. The
`registry-to-zulip` bot announces every status change in the problem's topic. When a problem is solved or
retired, mark its Zulip topic resolved (✔).

## 6. Zulip conventions

| Channel | Topic name | Who opens it |
| --- | --- | --- |
| `#Papers` | `[KEY] Authors: Title` | The bot, from "Add a paper" |
| `#Problems` | `Proposal: <title>`, renamed `QT-n: <title>` when accepted | The bot |
| `#Goals` | `Gn: <title>` | The bot, when a goal page is added |

- Zulip writes inline math `$$x$$`; GitHub writes `$x$`. Display math in a `math` code block works on both.
- Renaming a topic in Zulip keeps its messages; the bots keep posting to the name they compute from the
  repository, so rename to the name the bot will use.
- Nothing moves from a private channel to a public one without the consent of everyone in it.

## 7. When something breaks

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `regenerate` fails at the check step | Invalid front matter: missing space after a colon, a list written as one item | Run `python3 tools/qtrans.py check` locally; it names the file and the problem |
| `regenerate` fails at the index step with `FileNotFoundError` | A folder was renamed (`problems/` must keep its name) | Rename it back |
| An issue form disappeared from "New issue" | Invalid form YAML; for example a dropdown option `none` (a reserved word) | Fix the form file |
| A bot run fails with "not set" | Missing secret | Ask the repository owner to add it |
| A bot run fails with "Zulip refused the message" | The bot's owner cannot post or start topics in that channel | Fix the channel permissions in Zulip, then re-run |
| A paper topic says "(title not found)" | arXiv or Crossref was unreachable | Re-run the workflow with the issue number |
| Issue labels are not applied | The labels don't exist | `bash tools/setup_labels.sh SimonApers/quantum-transducers` |
| `ai-note-to-pr` fails with "not permitted to create pull requests" | The repository setting is off | Settings → Actions → General → tick "Allow GitHub Actions to create and approve pull requests", then re-run with the issue number |
| An AI note lacks an attachment the author dragged in | Wrong file type, over 10 MB, or the download failed | The bot lists skipped files on the issue; the author can zip the file, or link to it |

## 8. Command cheat sheet

```bash
python3 tools/qtrans.py check                       # validate everything
python3 tools/qtrans.py index                       # rebuild generated files (CI does this after each push)
python3 tools/qtrans.py new-problem --title "..." --goal G1 [--parent QT-1 --relation special-case]
python3 tools/qtrans.py new-note QT-1 --slug short-name --kind partial-result
python3 tools/qtrans.py new-ai-note QT-1 --slug short-name --kind attempt
python3 tools/qtrans.py from-zulip message.md       # Zulip markdown -> GitHub markdown
```
