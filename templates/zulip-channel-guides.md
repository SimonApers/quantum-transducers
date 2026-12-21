# Zulip channel guides

Text to post as the first topic of each channel (topic name in the heading), and a short channel
description for each. Copy what is inside each code block. Topic links in descriptions
(`#**Channel>topic**`) must match the guide topic's name exactly.

The bots that open topics are described in MAINTAINERS.md.

---

## #Papers · topic "How to discuss a paper (read first)"

````text
**Welcome to #Papers.** Each paper gets one topic here: questions about the paper, discussion of its results, and links to QTrans problems.

**This channel is public.** Unpublished results don't belong here; ask a maintainer for a private working-group channel.

**Adding a paper: the easy way**
Fill in the [Add a paper form](https://github.com/SimonApers/quantum-transducers/issues/new?template=5-add-paper.yml) on GitHub. A bot opens the topic `[KEY] Authors: Title` here, with the title, authors, abstract and your answers, and a maintainer adds the paper to the bibliography. If the paper was proposed before, your summary and questions go to the existing topic instead.

**Adding a paper by hand** (only if GitHub is unavailable)
1. **Check first.** Search this channel for the arXiv ID, e.g. `2610.01125`. If the paper already has a topic, post there.
2. **Name the topic** `[KEY] Authors: Title`. KEY is the authors' initials plus the year, or the first three letters of the surname for a single author. Write "A and B" for two authors, "A et al." for three or more. Examples: `[Low26] Low: Multivariate Quantum Signal Processing`, `[BJY24] Belovs et al.: Taming Quantum Time Complexity`.
3. **Open with this template.** Only the title line, the one-sentence summary and one question are required. Tip: save it as a snippet in your own account.
```text
**[KEY] Authors: Title**
arXiv:<id> · bib key: KEY

**In one sentence:** <the main result, in your own words>

**Main results**
- <result 1, with its theorem number>
- <result 2>

**Relevance to QTrans:** goals <G1, ...> · problems <QT-n, ...>
**Open questions stated in the paper:** <with section numbers>
**Candidate new problems:** <none yet, or one-line drafts>

**Questions for discussion**
1. <a question about the paper itself>
2. <a question about what it means for QTrans problems>
```
4. When GitHub is back, submit the Add a paper form too, so the paper reaches the bibliography. A maintainer merges the topics if needed.

**Discussing**
- Keep each topic about its own paper.
- Write inline math as $$x$$ and displayed equations in a `math` code block. An arXiv ID like `arXiv:2311.15873` links to the abstract, and `QT-1` links to that problem's page.
- Argue with ideas, credit others' ideas, and welcome the authors if they join.
- React with :check: when you've read a paper and :book: while you're reading it.

**Recording what comes out of it**
Zulip is for talking; the GitHub registry keeps the record. When a discussion settles:
- record what it means for a problem with the [Report progress form](https://github.com/SimonApers/quantum-transducers/issues/new?template=2-report-progress.yml) (kind `literature`, or `digest` for a summary of the thread),
- propose any new problem with the [Propose a problem form](https://github.com/SimonApers/quantum-transducers/issues/new?template=1-propose-problem.yml).
````

Channel description:

```text
One topic per paper, named [KEY] Authors: Title. Add a paper with the GitHub form: https://github.com/SimonApers/quantum-transducers/issues/new?template=5-add-paper.yml · Read first: #**Papers>How to discuss a paper (read first)**
```

---

## #Problems · topic "How to discuss problems (read first)"

````text
**Welcome to #Problems.** Each open problem of the registry has one topic here, named `QT-n: <title>`, and each proposal under review has one named `Proposal: <title>`. The [problem index](https://github.com/SimonApers/quantum-transducers/blob/main/problems/INDEX.md) lists them all, with sub-problems shown under their parent.

**This channel is semi-public.** All members of the server can see this channel,however Guests cannot, thus it should be safe from AI scraping, however any member of the community can see it; if necessary ask a maintainer for a private working-group channel.

**Proposing a problem or a sub-problem**
1. **Check first** that it isn't in the [index](https://github.com/SimonApers/quantum-transducers/blob/main/problems/INDEX.md).
2. Fill in the [Propose a problem form](https://github.com/SimonApers/quantum-transducers/issues/new?template=1-propose-problem.yml). For a sub-problem, give the parent and the relation, e.g. `QT-1, special-case` (relations: special-case, lemma, relaxation, step, variant).
3. A bot opens the topic `Proposal: <title>` here. Discuss whether the statement is clear, relevant, significant and feasible: those are the curators' four criteria.
4. When curators accept it, they rename the topic `QT-n: <title>` and the bot posts the statement from the new problem page. The discussion stays in one place.

If GitHub is unavailable, open the `Proposal: <title>` topic by hand with the statement, what counts as a solution, the goal it serves, and its parent if any; file the form later.

**Discussing a problem**
- The problem page is the reference: typing `QT-1` links to it. The bot posts every status change, statement revision and new sub-problem in the problem's topic.
- Write inline math as $$x$$ and displayed equations in a `math` code block.
- Say which statement version you are talking about when it matters ("QT-1 v2").
- Argue with ideas and credit others' ideas, including ideas first shared here.

**Working on a problem**
- Say so with the [Declare work form](https://github.com/SimonApers/quantum-transducers/issues/new?template=3-declare-work.yml). Declarations are public, non-exclusive, and expire after 6 months unless renewed. Anyone may still work on any problem.
- Keep unpublished work in a private working-group channel; only the declaration (who, what, since when) is public.

**Recording progress**
Zulip is for talking; the GitHub registry keeps the record. Use the [Report progress form](https://github.com/SimonApers/quantum-transducers/issues/new?template=2-report-progress.yml) for ideas, partial results, failed attempts, reformulations and digests of a thread here. Each contribution names one responsible person and says how AI was used; failed attempts and digests are credited too.

**Claiming a solution**
1. Post a short claim in the problem's topic with a link to the write-up, then file the Report progress form with kind `solution` (or `counterexample`). The problem moves to `under-revision`.
2. **Verifiers: say here that you are starting before you check**, so the checks stay independent. File your check with kind `verification`, saying what you checked and how.
3. With two independent verifications, or a peer-reviewed paper that curators confirm, the problem becomes `solved`.

**Something wrong with a statement or a solution?** Use the [Challenge form](https://github.com/SimonApers/quantum-transducers/issues/new?template=4-challenge.yml). Finding a flaw is credited.

**Statuses:** `proposed` (not yet curated) · `open` · `under-revision` (a claim is being checked) · `solved` · `retired`. The rules are in [GOVERNANCE.md](https://github.com/SimonApers/quantum-transducers/blob/main/GOVERNANCE.md).
````

Channel description:

```text
One topic per problem (QT-n: title) and per proposal (Proposal: title). Propose with the GitHub form: https://github.com/SimonApers/quantum-transducers/issues/new?template=1-propose-problem.yml · Read first: #**Problems>How to discuss problems (read first)**
```

---

## #Goals · topic "How to discuss goals (read first)"

````text
**Welcome to #Goals.** Goals are the long-term aims that give the problem list its direction: every problem in the registry serves at least one. Each goal has one topic here, named `Gn: <title>`, opened by a bot when the goal page is added. The goal pages are [on GitHub](https://github.com/SimonApers/quantum-transducers/tree/main/goals).

**This channel is public.** All members of the server can see this channel,however Guests cannot, thus it should be safe from AI scraping, however any member of the community can see it; if necessary ask a maintainer for a private working-group channel.

**What to discuss in a goal's topic**
- Its framing: is the aim right, too broad, too narrow?
- Its milestones: what would count as real progress?
- Its problems: which ones serve it, and what is missing. The bot posts a line here whenever a new problem serving the goal is added. To fill a gap, use the [Propose a problem form](https://github.com/SimonApers/quantum-transducers/issues/new?template=1-propose-problem.yml) and name the goal.

**Objecting to a goal**
Discuss it in the goal's topic first. To record a formal objection, use the [Challenge form](https://github.com/SimonApers/quantum-transducers/issues/new?template=4-challenge.yml) with type "Objection to a goal's framing". It stays listed on the goal page until the goal is revised or the objection withdrawn.

**Proposing a new goal**
There is no form for goals: open a topic here named `Goal proposal: <title>` with this template.
```text
**Goal proposal: <title>**

**Aim:** <one paragraph: what the community wants to understand or build>
**Why it matters:** <one or two sentences>
**Milestones:** <what would count as substantial progress>
**Example problems:** <existing QT-n that would serve it, or one-line drafts>
```
If there is support, a maintainer renames the topic `Gn: <title>` and then adds the goal page; the bot's opening post lands in the same topic, so the discussion stays in one place.

**Reviews.** Goals are provisional. Each goal has one or two stewards, and goals are reviewed once a year, when objections are settled and goals are revised, merged or retired. The bot posts status changes here.

Write inline math as $$x$$ and displayed equations in a `math` code block.
````

Channel description:

```text
One topic per goal (Gn: title): framing, milestones, missing problems. Goal pages: https://github.com/SimonApers/quantum-transducers/tree/main/goals · Read first: #**Goals>How to discuss goals (read first)**
```
