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
- **Git:** copy `templates/problem.md` to `problems/QT-NEW/README.md` and open a pull request. A curator
  assigns the number (or run `python tools/qtrans.py new-problem --title "..." --goal G1`).
- **Sub-problem:** same form, with the parent's ID and the relation (special-case, lemma, relaxation,
  step or variant).

A curator checks the criteria within two weeks, assigns `QT-n`, creates the page and the Zulip topic,
and turns your issue into the problem's tracking issue. Curators do not judge correctness at this stage.

## 2. Discuss

Post in the problem's Zulip topic. Inline math is `$$x$$` in Zulip and `$x$` on GitHub; display math in
a ```` ```math ```` block works in both. To paste a Zulip message into a note, convert it first:
`python tools/qtrans.py from-zulip message.md`.

## 3. Declare work

- **Web:** "Declare work on a problem" form.
- **Git:** add an entry to `working_on` in the problem's front matter.

Declarations are public, non-exclusive and expire after 6 months unless renewed. They say who works on
what, never what has been found. Ask in `#meta` for a private working-group channel if you want one.

## 4. Record progress

- **Web:** "Report progress" form, choosing the kind: idea, partial-result, solution, counterexample,
  verification, failed-attempt, reformulation, literature, digest or challenge.
- **Git:** `python tools/qtrans.py new-note QT-7 --slug short-name --kind partial-result`, fill it in, open
  a pull request.

Notes are never rewritten after merging; corrections go in a new note. Failed attempts and digests of
Zulip threads are credited like any other contribution.

## 5. Claim and verify a solution

1. File a note of kind `solution` (or `counterexample`) with `understanding: full`. The problem moves to
   `under-revision`.
2. Announce it in the problem's Zulip topic and in `#announcements`.
3. Verifiers say in the topic that they are starting, so their checks stay independent, then each file a
   `verification` note saying what they checked and how (`verifies` and `method` fields).
4. With 2 independent verifications and no open challenge, or a peer-reviewed paper that curators
   confirm settles it, a curator marks the problem `solved`.

## 6. Challenge

Use the "Challenge" form for an ambiguous or false statement, a gap in a claimed or accepted solution,
an objection to a goal, or a duplicate. Whoever finds a flaw in a statement is credited when the
statement is revised.

## Notation and references

Use [glossary/notation.md](glossary/notation.md) and the keys in
[literature/references.bib](literature/references.bib). Propose changes to notation in Zulip `#meta`.
