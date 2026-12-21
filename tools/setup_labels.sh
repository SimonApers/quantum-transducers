#!/usr/bin/env bash
# Create or update the QTrans issue labels with the GitHub CLI.
# Usage: tools/setup_labels.sh ORG/qtrans      (needs: gh auth login)
set -euo pipefail
REPO="${1:?usage: tools/setup_labels.sh OWNER/REPO}"

label() { gh label create "$1" --repo "$REPO" --color "$2" --description "$3" --force; }

# What an issue is
label "proposal"          "1D76DB" "A proposed problem or sub-problem"
label "tracking"          "0E8A16" "Tracking issue of an accepted problem (title starts with QT-n)"
label "contribution"      "5319E7" "Progress report to be filed as a note"
label "solution-claim"    "B60205" "A claimed solution or counterexample"
label "verification"      "FBCA04" "An independent check of a claim"
label "declare-work"      "C5DEF5" "A public, non-exclusive work declaration"
label "challenge"         "D93F0B" "A challenge to a statement, solution or goal"
label "literature"        "BFD4F2" "A paper for the bibliography"
label "meta"              "EDEDED" "About the registry, tools or governance"
label "ai-note"           "D4C5F9" "AI-produced material for the ai/ tree"

# What it needs
label "needs-curation"            "F9D0C4" "Waiting for a curator"
label "needs-verification"        "F9D0C4" "Verifiers wanted"
label "needs-precise-statement"   "F9D0C4" "Statement must be sharpened before it can be open"
label "good-first-problem"        "7057FF" "Approachable for newcomers to transducers"

# Areas (keep in sync with registry.yml)
for area in foundations composition time-complexity space-complexity adversary error-reduction \
            quantum-walks primitives symmetry variable-time lower-bounds frameworks applications; do
  label "area: $area" "C2E0C6" "Area: $area"
done
echo "Labels ready on $REPO"
