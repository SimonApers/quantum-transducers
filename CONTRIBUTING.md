# Contributing to QTrans

Everything below can be done without git, through the issue forms under **Issues → New issue**.
Git users can open pull requests instead; CI checks them with `python tools/qtrans.py check`.

Two habits keep the registry useful:

- **Talk in Zulip, record in GitHub.** Conversation belongs in the Zulip topic of the problem
  (`#problems`, topic `QT-7: ...`). When it produces something worth keeping, record it as a note.
- **One human answers for every contribution,** and every contribution says how AI was used.

## 1. Propose a problem

- **Web:** "Propose a problem" form. Fill in the statement, what counts as a solution, the goal it
  serves and the four curation criteria.
- **Git:** copy `templates/problem.md` to `problems/QT-NEW/README.md` and open a pull request. A curator assigns the number (or run `python tools/qtrans.py new-problem --title "..." --goal G1`).
- **Sub-problem:** same form, with the parent's ID and the relation (special-case, lemma, relaxation,  step or variant).

A curator checks the criteria within two weeks, assigns `QT-n`, creates the page and the Zulip topic, and turns your issue into the problem's tracking issue. Curators do not judge correctness at this stage.

## 2. Discuss

Post in the problem's Zulip topic. Inline math is `$$x$$` in Zulip and `$x$` on GitHub; display math in a ```` ```math ```` block works in both. To paste a Zulip message into a note, convert it first:
`python tools/qtrans.py from-zulip message.md`.

## 3. Declare work

- **Web:** "Declare work on a problem" form.
- **Git:** add an entry to `working_on` in the problem's front matter.

Declarations are public, non-exclusive and expire after 6 months unless renewed. They say who works on what, never what has been found. Ask in `#meta` for a private working-group channel if you want one.

## 4. Record progress

- **Web:** "Report progress" form, choosing the kind: idea, partial-result, solution, counterexample,
  verification, failed-attempt, reformulation, literature, digest or challenge.
- **Git:** `python tools/qtrans.py new-note QT-7 --slug short-name --kind partial-result`, fill it in, open  a pull request.

Notes are never rewritten after merging; corrections go in a new note. Failed attempts and digests of
Zulip threads are credited like any other contribution.

Material produced with AI that you have not fully checked goes in an AI note instead (section 7).

## 5. Claim and verify a solution

1. File a note of kind `solution` (or `counterexample`) with `understanding: full`. The problem moves to    `under-revision`.
2. Announce it in the problem's Zulip topic and in `#announcements`.
3. Verifiers say in the topic that they are starting, so their checks stay independent, then each file a   `verification` note saying what they checked and how (`verifies` and `method` fields).
4. With 2 independent verifications and no open challenge, or a peer-reviewed paper that curators confirm settles it, a curator marks the problem `solved`.

## 6. Challenge

Use the "Challenge" form for an ambiguous or false statement, a gap in a claimed or accepted solution, an objection to a goal, or a duplicate. Whoever finds a flaw in a statement is credited when the
statement is revised.

## 7. Share AI material

AI notes hold what an AI produced about a problem: attempts, proof sketches, searches, computations,
formalizations, transcripts. They live in `ai/QT-n/`, next to the problem tree rather than in it, and are
listed in [ai/INDEX.md](ai/INDEX.md) and at the bottom of each problem page.

- **Web:** "Add an AI note" form. Drag code, notebooks, Lean files, PDFs or transcripts into its
  attachments box (up to 10 MB each). A bot opens a pull request; a maintainer merges it.
- **Git:** `python tools/qtrans.py new-ai-note QT-7 --slug short-name --kind attempt`; attachments go in the
  folder of the same name.

Say which tools you used and how much you have checked (`none`, `skimmed`, `partial`, `full`). Maintainers
check the format and disclosure, not the correctness. An AI note changes no status and earns no credit
by itself: when you or someone else checks it and records the result as a note (section 4), set the AI note's
`promoted_to` to that note. Details: [ai/README.md](ai/README.md).

## Notation and references

Use the keys in [literature/references.bib](literature/references.bib). 
