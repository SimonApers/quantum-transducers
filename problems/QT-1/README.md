---
id: QT-1
title: Optimal transducers for quantum counting
status: proposed
kind: question
statement_version: 1
goals:
  - G1
parent:
relation:
areas:
  - "areas: [primitives, symmetry, adversary]"
related:
  - id: QT-2
    type: see-also
posed_by: []
source: Gap left by [DLR26], which treats search, amplitude amplification and estimation but not counting
curators: []
ai_use: substantial
tracking_issue:
zulip:
working_on: []
created: 2026-12-17
last_reviewed: 2026-12-17
resolution:
---

# QT-1 · Space-efficient simulation of measurements in transducers

> Seed draft from the literature, labelled `needs-precise-statement`. A curator must sharpen the statement
> and the solution criteria before this problem can be open.

## Statement

Let $x \in \{0,1\}^N$ be accessed through the standard oracle $O_x : |i\rangle|b\rangle \mapsto |i\rangle|b \oplus x_i\rangle$, and let $t = |x|$ be the number of marked elements. Counting asks for $t$.

**Exact counting** is the state-conversion problem that maps a fixed initial state to $|t\rangle$, in the formulation of [BJY24, Sec. 8.1]:

$$\bigl\{\, (\,|0\rangle,\ |\,|x|\,\rangle,\ O_x \,) \,\bigr\}_{x \in \{0,1\}^N}.$$

**Approximate counting** with relative error $\varepsilon$ replaces $|t\rangle$ by target states $|f_t\rangle$ whose overlaps encode the precision,

$$\langle f_t \,|\, f_{t'} \rangle = g(t, t'),$$

with $g(t,t')$ close to $1$ when $|t-t'| \le \varepsilon t$ and close to $0$ when $t$ and $t'$ differ by much more. Measuring $|f_t\rangle$ then returns an estimate of $t$. This mirrors the estimation problem $\mathrm{Est}_g$ of [DLR26, Sec. IV C], whose oracle $O_\theta = I - 2|\theta\rangle\langle\theta|$ acts on $\mathbb{C}^2$ in place of $O_x$.

The optimal transduction complexity of a state-conversion problem equals its adversary bound [BY23, BJY24]. Since counting is invariant under permutations of $[N]$, the complexity on input $x$ depends only on $t$.

**Draft questions.**

- **(a) Exact counting.** Determine the optimal transduction complexity of exact counting as a function of $N$ and $t$, with exact constants, and give an explicit transducer that attains it.
- **(b) Approximate counting.** Do the same for a natural family $g$ of relative-precision targets, and compare with the known query complexity $\Theta\bigl(\varepsilon^{-1}\sqrt{N/t}\bigr)$.
- **(c) Reduction to estimation.** Is a counting transducer built by composing the $\mathrm{Est}_g$ transducer of [DLR26] with a Grover-type reduction optimal, constant included? Or does a direct $S_N$-symmetric construction do strictly better?
- **(d) Implementation.** Give a time- and space-efficient implementation (finite-dimensional catalyst, explicit gate cost) of an optimal or near-optimal counting transducer.

## What counts as a solution

- **Positive resolution:** for (a) or (b), a closed-form optimal transduction complexity with a matching transducer and a matching adversary lower bound, constants included.
- **Negative resolution:** a proof that the optimum needs an infinite-dimensional catalyst for every reasonable $g$, or that the composition in (c) is strictly suboptimal, with the gap quantified.
- **Partial progress:** the leading constant as $N \to \infty$ for fixed $t/N$ or fixed $t$; the special cases $t \in \{0, 1\}$ or $t$ known up to a factor 2; any one of (a) to (d); upper bounds with explicit constants that improve on composing known primitives.

## Motivation

Counting is the standard estimation primitive and is called inside larger algorithms, so its constant factor compounds under composition, which is the concern of G2. Transducers measure cost per input, which suits counting, whose cost depends on $t$. [DLR26] gives optimal transducers, with optimal constants, for search, amplitude amplification and amplitude estimation, but leaves counting out.

## Known results

|Result|Reference|Notes|
|---|---|---|
|Approximate counting with relative error $\varepsilon$ in $O\bigl(\varepsilon^{-1}\sqrt{N/t}\bigr)$ queries|[BHT98, BHMT02]|Grover iterations plus phase estimation|
|Matching lower bound|[NW99]|Polynomial method; optimality as stated in [AR20]|
|Same query complexity with Grover iterations only, no QFT|[AR20]|Gate cost exceeds query cost by an $O(\log N)$ factor|
|Nonadaptive Grover iterations: $O(\sqrt{N}/\varepsilon)$ queries, tight for that model|[VO20]||
|Classical query complexity $\Theta\bigl(\varepsilon^{-2} N/t\bigr)$|as stated in [AR20]||
|Tight lower bounds for approximate counting when inputs are quantum states|[BR20]|Adversary bound for general unitary oracles plus representation theory of the symmetric group|
|Transducers for search with $M$ marked elements: $W = \sqrt{(N-M)/(4M)}$|[DLR26, Prop. 8]|Las Vegas setting; smaller constant than Zalka's bound|
|Transducer for amplitude estimation $\mathrm{Est}_g$: $W = \sum_{n \in 2\mathbb{Z}+1} \lvert\hat h_n\rvert$|[DLR26, Prop. 12]|Reflection oracle on $\mathbb{C}^2$; $\Theta(\delta^{-1})$ for a smooth window with precision $\delta$|
|Exact counting|[BHMT02]|Curator: copy the exact-counting bound and its reference|

## Approaches and obstacles

- **Reduction to $\mathrm{Est}_g$.** Restricted to the plane spanned by the uniform superposition and its image under $O_x$, the problem looks like estimating an angle $\theta_t$ with $\sin^2\theta_t = t/N$. That plane depends on $x$, though, so whether this gives an exact transducer reduction, and whether it keeps the optimal constant under exact composition [BJY24], has to be checked.
- **Symmetry.** [DLR26] builds optimal transducers from symmetries, and [BR20] uses representation theory of the symmetric group for counting lower bounds. Combining the two approaches is natural for (a) and (b).
- **Obstacle: infinite-dimensional catalysts.** Some optimal estimation transducers in [DLR26] need registers such as $L^2(\mathbb{R})$. Turning them into practical algorithms, with time and space bounds, is open [DLR26, Sec. I]. This is the core difficulty of (d).

## Progress log

<!-- qtrans:begin notes -->

_No notes yet._

<!-- qtrans:end notes -->

## Sub-problems

<!-- qtrans:begin subproblems -->

_None yet._

<!-- qtrans:end subproblems -->

## References

- [AR20] S. Aaronson, P. Rall. Quantum approximate counting, simplified. SOSA 2020. [arXiv:1908.10846](https://arxiv.org/abs/1908.10846)
- [BHT98] G. Brassard, P. Høyer, A. Tapp. Quantum counting. ICALP 1998. [arXiv:quant-ph/9805082](https://arxiv.org/abs/quant-ph/9805082)
- [BHMT02] G. Brassard, P. Høyer, M. Mosca, A. Tapp. Quantum amplitude amplification and estimation. Contemp. Math. 305 (2002). [arXiv:quant-ph/0005055](https://arxiv.org/abs/quant-ph/0005055)
- [BJY24] A. Belovs, S. Jeffery, D. Yolcu. Taming quantum time complexity. Quantum 8, 1444 (2024). [arXiv:2311.15873](https://arxiv.org/abs/2311.15873)
- [BR20] A. Belovs, A. Rosmanis. Tight quantum lower bound for approximate counting with quantum states. [arXiv:2002.06879](https://arxiv.org/abs/2002.06879)
- [BY23] A. Belovs, D. Yolcu. One-way ticket to Las Vegas and the quantum adversary. [arXiv:2301.02003](https://arxiv.org/abs/2301.02003)
- [DLR26] B. Dubus, J. Ladeuze, J. Roland. Optimal transducers using symmetries. [arXiv:2610.02133](https://arxiv.org/abs/2610.02133)
- [NW99] A. Nayak, F. Wu. The quantum query complexity of approximating the median and related statistics. STOC 1999. [arXiv:quant-ph/9804066](https://arxiv.org/abs/quant-ph/9804066)
- [VO20] R. Venkateswaran, R. O'Donnell. Quantum approximate counting with nonadaptive Grover iterations. [arXiv:2010.04370](https://arxiv.org/abs/2010.04370)

## Statement history

- v1 (2026-12-18): draft statement.