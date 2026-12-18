---
# ---- identity ----
id: QT-NEW                 # assigned by a curator: QT-<next number>, never reused
title: "Short descriptive title"
status: proposed           # proposed | open | under-revision | solved | retired
kind: question             # question | conjecture | task
statement_version: 1       # bump when the meaning of the statement changes

# ---- place in the map ----
goals: []                  # e.g. [G1]; at least one before the problem can be open
parent: null               # QT-<n> if this is a sub-problem
relation: null             # with a parent: special-case | lemma | relaxation | step | variant
areas: []                  # keys from registry.yml, e.g. [composition, time-complexity]
related: []                # e.g. - {id: QT-4, type: implies}
                           # types: implies | implied-by | equivalent | generalizes | special-case-of | uses | see-also

# ---- provenance and credit ----
posed_by: []               # who posed it here: "Name (ORCID or @github)"
source: null               # where it first appeared, e.g. "[BJY24, Sec. 3.5]" or "Zulip #problems"
curators: []
ai_use: none               # none | assisted | substantial | generated (drafting of this page)

# ---- coordination ----
tracking_issue: null       # GitHub issue number
zulip: null                # link to the Zulip topic "#problems > QT-<n>: ..."
working_on: []             # public, non-exclusive declarations; the work itself stays private
#  - who: "Name or group"
#    since: 2026-12
#    contact: "Zulip @Name"
created: YYYY-MM-DD
last_reviewed: YYYY-MM-DD

# ---- resolution (filled in only when status becomes solved) ----
resolution: null
#  answer: positive        # positive | negative | other
#  route: verification     # publication | verification
#  evidence: notes/2027-03-01-proof.md   # or "doi:..." for a peer-reviewed publication
#  date: 2027-05-01
---

# QT-NEW · Short descriptive title

## Statement

State the problem so that a solution is unambiguous. Define every object here or point
to [glossary/notation.md](../../glossary/notation.md). On GitHub, inline math is `$W(S,\xi)$`
and display math is a `math` code block:

```math
S(\xi \oplus v) = \tau \oplus v
```

## What counts as a solution

- **Positive resolution:** what must be constructed or proved.
- **Negative resolution:** what counterexample or lower bound settles it the other way.
- **Partial progress:** which special cases, weaker bounds or conditional results count.

## Motivation

Why it matters and which goal it advances, in one paragraph.

## Known results

| Result | Reference | Notes |
| --- | --- | --- |
|  |  |  |

## Approaches and obstacles

What has been tried, what fails and why. Link the notes that record failed attempts.

## Progress log

<!-- qtrans:begin notes -->
<!-- qtrans:end notes -->

## Sub-problems

<!-- qtrans:begin subproblems -->
<!-- qtrans:end subproblems -->

## References

Keys from [literature/references.bib](../../literature/references.bib), with links.

## Statement history

- v1 (YYYY-MM-DD): initial statement.
