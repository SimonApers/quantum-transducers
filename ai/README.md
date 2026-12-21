# AI notes

This tree holds material produced with AI tools about QTrans problems: attempts, proof sketches,
counterexample searches, computations, formalizations, transcripts. It mirrors the problem tree:
the AI notes for `problems/QT-7/` live in `ai/QT-7/`. The [index](INDEX.md) lists them all.

AI notes are shared **as they are**. Maintainers check their format, scope and disclosure, not their
correctness. They are kept apart from the curated notes in `problems/QT-n/notes/`, so that readers always
know which material a human has understood and stands behind.

## Layout

```text
ai/
├── README.md                        this file
├── INDEX.md                         generated: every AI note, by problem
└── QT-7/                            same name as problems/QT-7/
    ├── 2027-01-10-gram-matrix.md    the AI note (front matter + write-up)
    └── 2027-01-10-gram-matrix/      optional attachments, same name as the note
        ├── transcript.md
        ├── search.py
        └── proof.lean
```

Accepted attachment types: `.md .txt .pdf .py .ipynb .lean .tex .json .csv .zip .png .jpg .jpeg .svg .jl .m .nb .sage`,
up to 10 MB each. For anything larger, put it elsewhere and link to it.

## Adding an AI note

- **Without git:** fill in the "Add an AI note" form under Issues → New issue. Drag files into its
  attachments box. A bot turns the issue into a pull request, and a maintainer merges it after a light check.
- **With git:** `python3 tools/qtrans.py new-ai-note QT-7 --slug short-name --kind attempt`, fill it in,
  put attachments in the folder of the same name, list them under `attachments:`, and open a pull request.

Every AI note says who ran the AI (`submitted_by`), which tools were used (`tools`), and how much a human
has checked the output (`human_check`: none, skimmed, partial or full).

## What maintainers check

- The problem exists and the statement version is right.
- The front matter is complete and honest about tools and the level of human checking.
- The material is about the problem, and contains nothing confidential and no one else's unpublished work.
- Attachments are of an accepted type and size.

Maintainers do **not** judge correctness.

## From AI note to progress

An AI note never changes a problem's status and is not counted in [CREDITS.md](../CREDITS.md). It becomes
progress when a human takes it up:

1. The human checks the material, and writes a note in `problems/QT-n/notes/` with the "Report progress" form
   or `qtrans.py new-note`. That note names them as `responsible`, states `understanding` and
   `ai_use: substantial` or `generated`, and links to the AI note.
2. In the AI note, set `promoted_to:` to the path of that note, so readers can follow the trail.

The usual rules then apply: a solution needs full understanding by its responsible person and independent
verification (see [GOVERNANCE.md](../GOVERNANCE.md)).
