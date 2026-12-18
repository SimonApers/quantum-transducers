---
id: QT-1
title: Quantum Counting
status: proposed
kind: question
statement_version: 1
goals:
  - G1
parent:
relation:
areas:
  - Primitives
related:
  - id: QT-2
    type: see-also
posed_by: []
source:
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

Transducers are unitary, so an algorithm that measures in the middle of its run is turned into a
transducer by deferring its measurements. The elfs process transducer of [ARZ26] works this way, and its
space grows with the number of elfs steps composed. [ARZ26, Sec. 1.7] asks whether there is a
space-efficient way to simulate measurements in the transducer framework.

**Draft question.** Is there a general construction that turns an algorithm with $k$ intermediate
measurements into a transducer whose space does not grow linearly in $k$, at a transduction and time
complexity comparable to the deferred-measurement construction?

## What counts as a solution

- **Positive resolution:** a construction with an explicit space bound sublinear in $k$, and explicit
  transduction and time overheads (to be fixed by the curator).
- **Negative resolution:** a lower bound showing that some family of algorithms needs space linear in $k$
  for any transducer with comparable complexity.
- **Partial progress:** the special case of the elfs process ([QT-5](../QT-5/)); constructions under
  additional assumptions, such as a bounded number of distinct measurement outcomes.

## Motivation

Space is one of the gaps between quantum and classical composition named in [G1](../../goals/G1.md).
The question arises directly in quantum walk applications [ARZ26].

## Known results

| Result | Reference | Notes |
| --- | --- | --- |
| Zero-error transducer for elfs, space growing with the number of composed elfs | [ARZ26] | Defers measurements |
| Space-efficient error reduction without log factors | [BJ25] | Related space question for purifiers |

## Approaches and obstacles

None recorded yet.

## Progress log

<!-- qtrans:begin notes -->
*No notes yet.*
<!-- qtrans:end notes -->

## Sub-problems

<!-- qtrans:begin subproblems -->
- [QT-5](../QT-5/) Space-efficient elfs process transducer · *special-case* · `proposed`
<!-- qtrans:end subproblems -->

## References

- [ARZ26] S. Apers, J. Roland, Y. Zhang. Elfs, transducers and quantum walks. [arXiv:2605.30013](https://arxiv.org/abs/2605.30013)
- [BJ25] A. Belovs, S. Jeffery. Space-efficient quantum error reduction without log factors. [arXiv:2502.09249](https://arxiv.org/abs/2502.09249)

## Statement history

- v1 (2026-12-17): seed draft.
