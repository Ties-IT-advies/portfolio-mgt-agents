# Idea Gate — Rating Rubric

This rubric defines the three rating values and the rules for selecting quotes
and writing reasons. It applies to all body fields regardless of template
version or document language.

---

## Ratings

### Core principle

A project idea does not need to be complete. A field is `sufficient` when the
submitter has visibly put significant thought into it. Further investigation in
the definition and design phases is expected and is not a shortcoming.

A field is rated on what is written **in that field**. Information that appears
only elsewhere does not make a field `sufficient`; mention in the `reason`
where it was found. Answers belong in the field where they are asked — Board
members must not have to piece the idea together from other fields.

Example: people involved described only as "see the suppliers and colleagues
mentioned earlier" → `insufficient`.

This principle applies to **field ratings only**. The `strategic_contribution`
classification criterion on v9 still reads strategic aims stated anywhere in
the document — see *Criterion: `strategic_contribution`* under Classification.

### `sufficient`

The answer addresses the field's guidance. A reviewer would not hold back the
submission on this field's account.

### `point_of_attention`

An open point that genuinely needs follow-up. Something useful is present, but
at least one element is missing or unclear. A reviewer would flag this field
but would not block the submission on it alone.

### `insufficient`

The field shows no real thought, or breaks one of the explicit field rules
below. This rating applies when:

- the answer is empty,
- the answer is a placeholder ("TBD", "nader te bepalen", "n.v.t." without
  further explanation), unless a field rule accepts it (e.g. project manager
  listed as TBD),
- the answer is a copy of the guidance text itself (the reader script strips
  recognised guidance strings; check the extracted answer, not the raw cell),
- or the answer is so vague that no real information is conveyed.

---

## Field rules

These rules apply per field and take precedence over all other sections in
this rubric, including the general rating guidance and the uncertainty rule.

**Sponsor:** A role or function is sufficient. Names are normally given but
may be removed by anonymization.

**People involved:** A project manager listed as TBD is normal — project
managers are assigned after the idea phase is approved.

**Objective / Benefits:** A clear goal with indicators is sufficient. Targets,
baselines, and benefit downsides are not required at idea stage.

**Costs:** A partial estimate is sufficient. No amount at all →
`point_of_attention`.

**Budget:** Must be specified or at least estimated. Approval means approval
by the Portfolio Board; verbal approval by an individual, even a board member,
is `insufficient`.

**Timelines:** Milestones are sufficient. A start date or certainty estimate
is not required.

**Risks:** Described risks with mitigations are sufficient. An owner per risk
is not required.

---

## Uncertainty rule

Apply this rule when an answer contains an estimate, a range, or an
acknowledged gap in knowledge. It determines whether the field is
`point_of_attention` or `insufficient`; it does not override a `sufficient`
rating.

Open points that are normal at idea stage — a project manager listed as TBD,
an approximate cost range, milestones pending a future decision — are not
unexplained gaps.

### Explained uncertainty → `point_of_attention`

Rate `point_of_attention` when the answer gives an estimate, range, or
provisional value **and** states why the value is uncertain or when it will
be settled.

Examples:
- "€40–60k; vendor quote expected in March" ← estimate + reason
- "Three months, pending final scope sign-off by end of Q1" ← range + condition

The `reason` names what is confirmed and what is still open.

### Unexplained gap → `insufficient`

Rate `insufficient` when the answer has one of these patterns:

- empty or placeholder text ("TBD", "nader te bepalen")
- uncertainty stated without an estimate ("costs are still unknown")
- an estimate or range given without any explanation of why it is uncertain
  or when it will be resolved — unless a field rule accepts a partial estimate
  for that field (for Costs, a bare estimate is `sufficient`; for Budget, a
  bare estimate is at least `point_of_attention`)

A number without context is an unexplained gap if no reasoning accompanies it.

---

## Picking the quote

The `quote` is evidence, not a summary. Its purpose is to anchor the rating to
the actual text so a reviewer can verify it.

- Pick the **shortest continuous excerpt** from the answer that carries the
  evidence for the rating decision.
- The excerpt must be a **verbatim substring** of that field's own answer,
  case-sensitive. Do not quote from another field.
- When checking containment, collapse runs of whitespace (spaces, newlines,
  tabs) to a single space in both the quote and the answer. Store the original
  text, not the collapsed version.
- When the answer is empty after trimming, set `quote` to `null`.
- For `insufficient` ratings on non-empty answers, quote the part of the
  answer that most clearly shows the deficiency — typically the placeholder
  phrase or the vague claim being rated.

---

## Writing the reason

Write `reason` in the **language of the document** — the `language` value
determined in Step 2 (`en` or `nl`).

A good reason:
- names specifically what is present or absent,
- ties the finding to the guidance criterion (not to the rating label),
- is one to three sentences.

It does not repeat the rating word or restate the guidance verbatim.

**For `sufficient`:** name the evidence that satisfies the criterion.
**For `point_of_attention`:** name what is present and what is missing or unclear.
**For `insufficient`:** name what is absent or why the answer fails the criterion.

---

## Classification

The agent produces a classification *recommendation* — the Portfolio Manager
confirms or overrides it (DEC-001, DEC-010). Write the recommendation as
`classification.level`; write per-criterion evidence as `classification.criteria`.

### Level values

| Value | Meaning |
|-------|--------|
| `not_a_project` | Work that fits within a department's line responsibility or an existing supplier contract, or regular development or maintenance work with a small team, limited budget, and low risk. This holds even when the work involves preparation, planning, and realisation. Also covers an intent without a defined start, end, and deliverables. |
| `normal_project` | The submission describes a bounded initiative, but no primary indicator reaches portfolio level. |
| `portfolio_project` | Strategic contribution combined with high complexity or high risk. |

### Criterion: `change`

Apply as a gate first. The decisive factor is whether the work falls under an
**existing line responsibility** or an **existing (supplier) contract** —
small size alone is not decisive. Regular development or maintenance work with
a small team, limited budget, and low risk also qualifies.

An initiative with a defined start, end, and deliverables is still
`not_a_project` if it fits the patterns above.

An intent without a defined start, end, and deliverables is also
`not_a_project`.

If the document indicates that the work falls under an existing line
responsibility or contract, recommend `not_a_project`. If it is plausible but
cannot be determined from the document, recommend the level the other criteria
give, and state explicitly in the `change` finding that the Portfolio Manager
should check whether this falls under an existing line responsibility or
contract — that determination depends on the organisation and cannot always be
read from the document.

### Criterion: `departments`

Note the number of departments named in the `departments_involved` field.
Cross-functional scope is a supporting indicator but does not on its own
determine portfolio level.

### Criterion: `strategic_contribution` (primary)

Rate as portfolio-level when the idea addresses multiple objectives across
groups, or when a single objective is central to the organisation's current
strategic direction.

**On v9:** The per-group entries are all `not_stated` (see
[Strategic contribution](#strategic-contribution)); nothing is inferred from
them. The criterion itself is still judged from strategic aims stated anywhere
in the document — for example, revenue growth targets or strategic themes the
submitter names. The `not_stated` entries apply to the per-group breakdown
only, not to this classification criterion.

### Criterion: `complexity` (primary)

Rate as portfolio-level when several departments must change together, there
are several systems or integrations with organisation-wide impact, or there is
high uncertainty. Dependencies on external suppliers alone do not make
complexity high.

### Criterion: `risk` (primary)

Rate as portfolio-level when the submission identifies risks that could affect
other initiatives, require executive escalation, or have organisation-wide
impact. "High" is judged, not thresholded.

### Criterion: `investment` (secondary)

Read the threshold via `local_config.investment_threshold_eur()`. If a
threshold is configured, compare the submitted cost estimate to it and state
whether it is above or below. If no threshold is configured, state so
explicitly — do not infer a default.

An investment above the configured threshold counts towards `portfolio_project`
only when the idea also involves high risk, several departments working
together, and significant resources (people, time, budget). On its own, or
with only one of these, it does not change the recommendation.

### Unclear scope

When the end goal or current state has to be determined internally, recommend
`normal_project`. Breadth alone is not a reason to escalate to
`portfolio_project`. Note in the finding that re-classification may follow
after the discovery phase.

### Recommendation logic

If `change` criterion shows the submission is not a project → `not_a_project`.

If `strategic_contribution` is portfolio-level and at least one of `complexity`
or `risk` is portfolio-level → `portfolio_project`. Investment above the
configured threshold, combined with high risk, cross-department scope, and
significant resources, strengthens the case but is not decisive alone.

Otherwise → `normal_project`.

---

## Strategic contribution

Write one entry per group in `strategic_contribution.objectives` order from
`locales/en.yaml`. Groups: `strategic_performance`, `revenue_growth`,
`operational_excellence`.

**On v9:** Every group is `not_stated` and `explanation` is `null`. The v9
template lacks the strategic contribution field; nothing is inferred from
other fields.

**On v12:** Assess each group from the `strategic_contribution` field answer:

- `contributes` — the submitter ticked at least one objective in this group
  and provided a specific explanation.
- `no_contribution` — the submitter explicitly indicated no objectives in this
  group apply, or the explanation clearly excludes this group.
- `not_stated` — the submitter left this group blank or provided no
  information about it.

`explanation` must be non-empty text in `language` for `contributes` and
`no_contribution`. Use `null` only for `not_stated`.

---

## Rewrite rule

This rule applies when writing proposals in Step 9.

A replacement must only restructure, clarify, make objectives SMART, or correct the
language of the original text. It must never introduce facts absent from the source
document.

**Permitted changes:**
- Restructure for clarity (passive → active voice, run-on sentence → shorter)
- Make objectives SMART using only measures already stated in the source
- Correct grammar, spelling, punctuation, and register (informal → formal)
- Improve sentence rhythm and word order

**Never introduce:**
- Amounts (€, EUR, k, mln, %)
- Dates (months, years, specific periods)
- Numbers (counts, durations, volumes, percentages)
- Benefits or business outcomes not stated in the source
- Names of organisations, persons, or products absent from the source

If improving a field would require a fact that the document does not supply, write a
`questions` entry for that field instead — never invent the fact. The fact check
(`check_no_new_facts.py`) is the final arbiter; any flagged proposal is converted to a
question automatically in Step 9.
