# Governance

QTrans adapts the methodology proposed for the OpenContexts database
([Wagner et al., arXiv:2612.13799](https://arxiv.org/abs/2612.13799)) to the transducer community.
These rules are provisional and are reviewed after the first year.

## Roles

| Role         | Who                                       | Does                                                                                                  |
| ------------ | ----------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Member       | Anyone who joins the Zulip                | Discusses, proposes, contributes, verifies, challenges                                                |
| Curator      | Appointed by the maintainers; listed here | Checks proposals, assigns IDs, files notes from forms, applies status rules, writes the weekly digest |
| Goal steward | One or two per goal                       | Keeps the goal's problem list coherent; leads its yearly review                                       |
| Maintainer   | Two or three people with admin rights     | Repository, Zulip settings, tools, appointments                                                       |

Curators: *to be listed*. Maintainers: *to be listed*.

## Curation criteria

A proposal joins the main list (status `open`) when a curator finds that it meets all four:

1. **Clarity:** assumptions and objective are fixed, so a solution would be unambiguous.
2. **Relevance:** it is motivated by the literature and serves at least one goal.
3. **Significance:** solving it would move that goal forward.
4. **Feasibility:** it looks within reach of current techniques, though not necessarily easy.

Curators check these criteria only; they do not judge correctness at intake.

## Status rules

| From | To | When |
| --- | --- | --- |
| proposed | open | A curator confirms the four criteria and links a goal |
| open | under-revision | A `solution` or `counterexample` note is merged |
| under-revision | solved | A peer-reviewed paper that curators confirm settles it; or the claimant states full understanding, 2 independent people file verification notes, and no challenge is open |
| under-revision | open | The claim is withdrawn or a gap is found |
| solved | under-revision | A substantiated challenge, seconded by an independent researcher |
| any | retired | Curators record the reason (duplicate, ill-posed, superseded, withdrawn) |

- **Independent** means: not the claimant, not a co-author of the claim, not supervised by the claimant,
  and each verifier says how they checked (line by line, numerics, formal proof).
- A claim nobody fully understands does not count, however it was produced. Formal verification helps but
  does not replace a human verifier.
- A proof of a weaker or modified statement is a partial result. It is logged as a note and may become a
  solved sub-problem.
- If a statement turns out to be flawed, it is revised with a new `statement_version`. The old wording
  stays in the page's statement history, and whoever found the flaw is credited.
- The required number of verifiers is set in `registry.yml` (2; OpenContexts uses 3).

## Credit

Each of these is credited separately in [CREDITS.md](CREDITS.md), generated from the pages: posing,
curating, stewarding a goal, ideas, partial results, solutions, counterexamples, verifications, failed
attempts, reformulations, literature notes, digests of discussions, and challenges.

- Notes are timestamped by git and never rewritten after merging, so the history records priority.
- Credit goes mainly to those who understand and verify a result. Being first with an unverified claim
  carries less weight.
- Papers that grow out of QTrans problems are encouraged to cite the problem (ID and statement version)
  and to acknowledge the contributors listed on its page.

## AI use

Every contribution states `ai_use` (none, assisted, substantial or generated) and, if not none, what the
AI did. Every contribution names one human who answers for it. AI-generated material counts as progress
only after human scrutiny. Good practice: claim only the understanding you have, cite sources, keep logs
of AI sessions you relied on.

AI-produced material that no human has fully checked can be shared as an AI note in `ai/QT-n/`, a tree
parallel to `problems/` (see [ai/README.md](ai/README.md)). Maintainers check AI notes for format, scope and
disclosure, not correctness. An AI note changes no status and earns no credit by itself: it counts once a human
checks it and records the result as a note in the problem's `notes/` folder, which then links back to it.

## Confidentiality

- The repository is public. Anything merged into it is published.
- Unpublished work stays in private Zulip working-group channels. Only a work declaration (who, what,
  since when, contact) appears publicly.
- Nothing from a private channel moves to a public channel or to the repository without the consent of
  everyone in that channel. Only Zulip administrators can move messages between channels.

## Conduct and disputes

Everyone follows [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). Disputes over credit or status go to the
curators in the private `#curators` channel; a curator involved in a dispute steps aside.

## Review after one year

After twelve months the maintainers publish a short report: number of contributors and institutions,
problems curated, partial and full solutions (by human, AI-assisted and joint work), time to resolution,
and verification counts. The curation criteria, status rules, verifier count and credit conventions are
then revised.
