# Knowledge Integration

Version: `v0.1.0`

## Definition

Knowledge integration labels an utterance that tries to clarify, reconcile, synthesize, scope, coordinate, concede, or convert competing positions into an artifact-relevant path forward.

The construct captures moves that reduce ambiguity or conflict by connecting knowledge positions to a feasible article edit, shared standard, revised scope, compromise, or next step.

## Unit of Analysis

The primary unit is one utterance/comment.

Prior utterances are interpretive context. The target utterance receives the label. A prior proposal does not make a later utterance integrative unless the later utterance itself clarifies, aligns, synthesizes, scopes, coordinates, concedes, or proposes a path forward.

## Inclusion Rules

Label knowledge integration when the target utterance does at least one of the following:

- Clarifies what is actually at issue so competing claims can be evaluated.
- Reconciles or synthesizes competing positions into a combined interpretation, edit, structure, or standard.
- Scopes the dispute by narrowing what should be changed, deferred, removed, or moved.
- Coordinates concrete article work, such as proposing who will edit, what section should change, or what source should be added.
- Concedes, partially concedes, or accepts another position while identifying the consequence for the article.
- Converts disagreement into a specific compromise, edit proposal, tagging plan, rewrite plan, or article-relevant next step.

## Exclusion Rules

Do not label knowledge integration when the utterance only:

- States a position without attempting to connect it to a shared path forward.
- Adds evidence without clarifying how it reconciles or coordinates competing positions.
- Agrees or disagrees without specifying what should happen next.
- Complains about process without proposing a clarification, reconciliation, or article-relevant action.
- Exits the dispute without leaving a usable next step or synthesis.

## Subdimensions

- `integration_clarification`: clarifies terms, dispute object, source relationship, or misunderstanding.
- `integration_reconciliation`: aligns or reconciles competing claims or standards.
- `integration_synthesis`: combines multiple positions into a broader or revised account.
- `integration_scope`: narrows, moves, defers, or bounds the disputed material.
- `integration_coordination`: organizes labor, sequencing, or article-work steps.
- `integration_concession`: accepts, partially accepts, or yields on a point and makes its implication clear.
- `integration_compromise`: proposes or accepts a compromise/edit path.

## Co-occurrence Rules

Knowledge integration can co-occur with:

- Knowledge staking, when the same utterance both advances/defends a knowledge position and translates conflict into a path forward.
- Discourse controls, when an integrative proposal is accompanied by process complaint, policy invocation, rhetorical question, personal attack, repetition, or exit.
- WikiTactics bridge labels, which remain bridge/benchmark labels and do not substitute for final integration labels.

If an utterance proposes an edit based on a source-quality argument, label both knowledge staking and knowledge integration.

## Evidence-Span Requirement

Record the smallest text span that shows the integrative move in the target utterance. The span should identify the clarification, reconciliation, concession, coordination, or proposed path forward.

Do not store full raw comments when a short phrase or sentence is enough.

## Abstain/Unclear Policy

Use `abstain_unclear` when:

- The target utterance implies agreement or coordination but does not state enough to identify the integrative move.
- The utterance depends on missing prior context and the path forward cannot be recovered from the target.
- The utterance could be a rhetorical dismissal rather than a genuine clarification or proposal.

Prefer abstain over treating all agreement or politeness as integration.

## Positive Examples

- A user proposes revised wording that keeps a sourced claim but narrows its scope.
- A user accepts another editor's point and says how the article section should be moved or rewritten.
- A user suggests adding citation-needed tags rather than deleting all disputed material.
- A user says a proposed change is an improvement and identifies the next section to revisit.

These examples are paraphrased patterns informed by prior project materials; they are not copied raw paper examples.

## Negative Examples

- "That source proves my point" without a bridge to the article or competing view.
- "You are wrong" without clarification, reconciliation, concession, or next step.
- "I agree" without specifying what agreement changes.
- A complaint about another editor's behavior with no article-relevant path forward.

## Edge Cases

- **Edit proposal with evidence:** Label both staking and integration if the utterance gives a source-based rationale and a concrete edit path.
- **Tentative language:** Tentative proposals can be integration if they create a plausible article-relevant next step.
- **Exit plus handoff:** An exit can still be integration if the speaker leaves a clear path for others to implement.
- **Policy invocation:** Policy-based procedural guidance can be integration if it clarifies how competing edits should be handled.
