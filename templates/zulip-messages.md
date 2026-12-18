# Zulip message templates

Copy these into Zulip. Zulip writes inline math as `$$x$$`; GitHub writes it as `$x$`.
Display math in a ` ```math ` block works on both. To move a Zulip message into the repository,
run `python tools/qtrans.py from-zulip message.md`.

## First message of a problem topic

Channel `#problems`, topic `QT-7: <short title>`:

```text
**QT-7: <title>** (status: open, statement v1)
Page: QT-7 · Goal: G1 · Tracking issue: qtrans#12

<two-sentence plain-language version of the statement>

This topic is for public discussion of QT-7. When something here is worth keeping,
anyone may write it up as a note (kind: digest): open the "Report progress" form on GitHub.
```

## Declaring work

In the problem's topic:

```text
Declaring work on QT-7: <names>, since <month>. Non-exclusive; happy to coordinate.
Contact: @**Name**. (Curators: please add this to working_on.)
```

## Claiming a solution

In the problem's topic, then file the "Report progress" form with kind = solution:

```text
Solution claim for QT-7 (statement v1): <one sentence>.
Write-up: <link>. Responsible: <name>, understanding: full. AI use: <none | assisted | ...>.
Verifiers welcome: please reply here before you start, so verifications stay independent.
```

## Asking for a working-group channel

In `#meta`:

```text
Request: private working-group channel for QT-7.
Members: @**A**, @**B**. Expected duration: <months>.
```

## Weekly digest (curators, in #announcements)

```text
**QTrans week <n>**
- New problems: QT-9, QT-10
- Status changes: QT-4 open → under-revision
- New notes: QT-2 (literature), QT-7 (partial result)
- Verifiers wanted: QT-4 solution claim
- Papers discussed in #papers: arXiv:XXXX.XXXXX
```
