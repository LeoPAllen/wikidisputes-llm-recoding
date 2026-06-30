# Discourse Controls

Version: `v0.1.0`

## Definition

Discourse controls capture utterance-level discourse features that may shape the dispute but are not themselves final knowledge staking or knowledge integration labels.

Controls are coded independently so they can co-occur with theory labels. They help separate substantive knowledge work from incivility, repetition, process talk, diversion, questions, policy invocation, and exit.

## Unit of Analysis

The primary unit is one utterance/comment.

Prior utterances are interpretive context. The target utterance receives the control label only when the control feature appears in the target utterance.

## Inclusion Rules

Code the relevant control when the target utterance includes:

- `ad_hominem_ad_argument`: attacks the person, competence, motives, or standing of an interlocutor as part of an argument.
- `name_calling_personal_attack`: direct insult, name-calling, hostility, or personalization.
- `repeated_argument`: repeats a previously stated position without materially new evidence, reasoning, or integration.
- `process_complaint`: complains about procedure, conduct, tagging, mediation, consensus process, or discussion management.
- `off_topic_diversion`: moves the discussion away from the article-relevant issue without a clear bridge back.
- `rhetorical_question`: question-form utterance used mainly to assert, challenge, or dismiss rather than seek clarification.
- `genuine_clarification_question`: question that seeks information, definition, source detail, or procedural clarity.
- `policy_invocation`: invokes Wikipedia policy, guideline, norm, or community standard.
- `exit_bailing_out`: announces withdrawal, refusal to continue, or handoff without further engagement.

## Exclusion Rules

Do not code a control when:

- The feature appears only in prior context, not the target utterance.
- A question clearly advances a knowledge challenge; in that case code `rhetorical_question` only if it is not seeking an answer.
- A policy is implied but not named or clearly invoked.
- A disagreement is merely strong or direct but not personal, repetitive, process-focused, off-topic, or exit-oriented.

## Subdimensions

- `incivility`: `ad_hominem_ad_argument`, `name_calling_personal_attack`
- `argument_dynamics`: `repeated_argument`, `rhetorical_question`, `genuine_clarification_question`
- `process_dynamics`: `process_complaint`, `policy_invocation`, `exit_bailing_out`
- `scope_dynamics`: `off_topic_diversion`

## Co-occurrence Rules

Controls can co-occur with each other and with knowledge staking/integration.

Examples:

- A hostile source-based rebuttal can be `knowledge_staking` plus `ad_hominem_ad_argument`.
- A compromise proposal invoking policy can be `knowledge_integration` plus `policy_invocation`.
- A repeated source argument can be `knowledge_staking` plus `repeated_argument`.
- An exit statement that leaves a usable proposal can be `knowledge_integration` plus `exit_bailing_out`.

## Evidence-Span Requirement

Record the minimal target-utterance span that justifies each control. The evidence span must show the control feature directly.

For personal attacks, capture the minimal phrase indicating the attack. For policy invocation, capture the policy/norm phrase. For repeated argument, capture the repeated claim and reference the prior-unit identifier separately when available.

## Abstain/Unclear Policy

Use `abstain_unclear` when:

- Tone or sarcasm is ambiguous without missing context.
- It is unclear whether a question is rhetorical or a genuine clarification request.
- The utterance may be repetition, but the prior argument cannot be identified.
- The utterance may be off-topic, but the dispute object is unknown.

## Positive Examples

- `ad_hominem_ad_argument`: "Only someone unfamiliar with sourcing would make that claim, and the cited page contradicts it."
- `name_calling_personal_attack`: "That is a ridiculous edit from a biased editor."
- `repeated_argument`: "As I already said, the same source proves the same point."
- `process_complaint`: "This tag was added without proper discussion."
- `off_topic_diversion`: "Instead of this citation issue, let's talk about the editor's unrelated edits elsewhere."
- `rhetorical_question`: "How could anyone think that source supports the claim?"
- `genuine_clarification_question`: "Which page of the source supports the sentence?"
- `policy_invocation`: "This needs a reliable secondary source under Wikipedia sourcing policy."
- `exit_bailing_out`: "I am done editing this article if this continues."

Examples are hand-authored synthetic examples, not raw corpus excerpts.

## Negative Examples

- A direct but civil disagreement with evidence is not automatically incivility.
- A question requesting a page number is not rhetorical unless phrased as a dismissal.
- Mentioning consensus in passing is not a process complaint unless it complains about process or invokes a process standard.
- A short "thanks" or "done" is not exit/bailing out unless it announces withdrawal from the dispute.

## Edge Cases

- **Ad hominem plus staking:** Code both control and staking if the target utterance contains a substantive knowledge position.
- **Policy as staking:** Policy invocation can also support knowledge staking when used as a source-quality warrant.
- **Clarification versus integration:** A genuine clarification question is a control; it becomes knowledge integration only when it clarifies the dispute object or path forward.
- **Repeated but elaborated:** If the utterance adds new evidence or synthesis, do not code `repeated_argument` solely because the position has appeared before.
