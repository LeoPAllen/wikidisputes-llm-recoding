# Knowledge Staking

Version: `v0.1.0`

## Definition

Knowledge staking labels an utterance that publicly advances, defends, specifies, challenges, or substantiates a knowledge position.

The construct captures moves where a speaker places a claim, evidentiary standard, interpretation, source assessment, factual correction, or challenge into the dispute as something that should matter for the article or discussion.

## Unit of Analysis

The primary unit is one utterance/comment.

Prior utterances are interpretive context. The target utterance receives the label. Do not transfer a label from prior context unless the target utterance itself performs the staking move.

## Inclusion Rules

Label knowledge staking when the target utterance does at least one of the following:

- Advances a factual, interpretive, sourcing, policy, or article-content position.
- Defends a position by giving evidence, reasoning, source interpretation, or policy/norm support.
- Specifies a claim more precisely, including scope, source quality, article section, causal pathway, or relevant standard.
- Challenges another knowledge position by contesting its factual accuracy, source basis, inference, or relevance.
- Substantiates a position with a citation, quote, paraphrased source detail, policy norm, or reasoned warrant.
- Maintains a standard of evidence or article quality and explains why that standard matters.

## Exclusion Rules

Do not label knowledge staking when the utterance only:

- Expresses agreement, thanks, frustration, or process preference without a knowledge position.
- Coordinates labor without advancing or defending a claim.
- Makes a personal attack with no substantive claim, evidence, or challenge.
- Asks a purely procedural question that does not seek or challenge knowledge content.
- Announces exit from the dispute without preserving a knowledge position.

## Subdimensions

- `staking_claim`: advances a position, interpretation, or article-content claim.
- `staking_evidence`: cites, quotes, links, summarizes, or invokes evidence.
- `staking_warrant`: explains why evidence, policy, or reasoning supports the position.
- `staking_challenge`: contests another position, inference, source, or standard.
- `staking_specification`: narrows scope, clarifies object, defines terms, or identifies what exactly is disputed.
- `staking_quality`: evaluates source reliability, neutrality, weight, factuality, or article quality.

## Co-occurrence Rules

Knowledge staking can co-occur with:

- Knowledge integration, when the utterance both stakes a position and tries to reconcile, synthesize, scope, coordinate, concede, or move toward an article-relevant path forward.
- Discourse controls, when a substantive staking move appears alongside incivility, repetition, process complaint, policy invocation, or exit.
- WikiTactics bridge labels, which remain benchmark/proxy labels rather than final theory labels.

If an utterance contains an ad hominem plus a substantive source-based claim, label both knowledge staking and the relevant control.

## Evidence-Span Requirement

Record the smallest text span that justifies the label. The span may be a phrase, clause, or sentence, but it must show the staking move in the target utterance.

Evidence spans must not include full raw source records. Store only the minimal phrase needed for adjudication in downstream outputs.

## Abstain/Unclear Policy

Use `abstain_unclear` when:

- The target utterance depends on missing prior context and does not independently reveal a staking move.
- The utterance is too fragmentary to determine whether a position is being advanced.
- The utterance contains only ambiguous sarcasm or shorthand without a recoverable knowledge position.

Prefer abstain over guessing. Record a short note explaining what context is missing.

## Positive Examples

- A user says a claim is factually wrong and points to a source section that contradicts it.
- A user argues that a primary source is insufficient for an article claim and requests secondary sourcing.
- A user says an article sentence overstates consensus and explains which source does not support it.
- A user challenges another editor's interpretation while giving a reasoned alternative interpretation.

These examples are paraphrased patterns informed by prior project materials; they are not copied raw paper examples.

## Negative Examples

- "Thanks, that works for me."
- "Please stop editing this page."
- "I am done with this discussion."
- "Can someone else take a look?" when no knowledge claim, source, or standard is named.

## Edge Cases

- **Hostile but substantive:** If an utterance insults another user and also makes a source-based or policy-based argument, label knowledge staking plus the relevant control.
- **Repeated argument:** If the repeated point still advances or defends a knowledge position, label knowledge staking plus `repeated_argument`.
- **Policy invocation:** Policy invocation counts as staking when used to defend or challenge article content or source standards. It is only a control when invoked procedurally without a knowledge position.
- **Question form:** A question can be staking if it challenges a claim or asks for evidence in a way that advances a standard.
