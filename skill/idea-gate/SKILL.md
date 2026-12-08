---
name: idea-gate
description: Assess a submitted Project Idea .docx — rate every field against the rubric and field guidance, write a validated assessment JSON next to the input, and show the user a summary table.
---

# Idea Gate Skill

Assess a submitted Project Idea document. Never edit the input `.docx`.

All scripts live in `skill/idea-gate/scripts/`. Install dependencies if needed:
`python -m pip install -r requirements-dev.txt`.

Run each command exactly as written; the eval harness only permits these command shapes.

---

## Step 1 — Extract answers

For input `<dir>/<stem>.docx`, the output paths are:
- answers file: `<dir>/<stem>.answers.json`
- assessment file: `<dir>/<stem>.assessment.json`

Both are the input path with `.docx` replaced, including the directory.

**Worked example:** `tests/fixtures/idea-v12-weak.docx` → `tests/fixtures/idea-v12-weak.answers.json` and `tests/fixtures/idea-v12-weak.assessment.json`.

Run:

```bash
python skill/idea-gate/scripts/extract_idea.py <dir>/<stem>.docx --out <dir>/<stem>.answers.json
```

This writes a JSON object — `project_name`, `fields` (id → answer text),
`unmatched_labels`, and `missing_fields` — to `<dir>/<stem>.answers.json`.

---

## Step 2 — Detect language

Run `detect_language.py` on the answers JSON:

```bash
python skill/idea-gate/scripts/detect_language.py <dir>/<stem>.answers.json
```

Capture the output as `lang` (`nl`, `en`, or `unknown`).

An empty document (all answers blank or whitespace) is assessed in English:
`detect_language.py` returns `en` automatically — no question needed.

If `lang` is `unknown`, ask the user:
> "Could not detect the document language automatically. Is this English (`en`) or Dutch (`nl`)?"

Re-run with the confirmed value:

```bash
python skill/idea-gate/scripts/detect_language.py <dir>/<stem>.answers.json --override en
```

Use the final output as `language` in the assessment.

---

## Step 3 — Determine template version

Run:

```bash
python skill/idea-gate/scripts/detect_version.py <dir>/<stem>.answers.json
```

Capture the output as `template_version` (`v9` or `v12`).

---

## Step 4 — Rate each body field

**Load reference cases.** Run:

```bash
python skill/idea-gate/scripts/reference_cases.py --exclude-doc <dir>/<stem>.docx
```

If the output shows reference cases, use them as examples of the Portfolio Manager's standard — they show how the PM rates answers like those in the document being assessed. The rubric still governs. **Never** copy facts, names or amounts from a reference case into the assessment, summary, Board advice or proposals.

Load `skill/idea-gate/fields.yaml`. Filter to body fields (`section: body`) for
the detected `template_version`, in registry order.

For each body field, following `skill/idea-gate/rubric.md`:

1. Read the field's `guidance` from `fields.yaml`.
2. Read the field's answer from the answers object (empty string if absent).
3. Apply the rubric to choose a rating key: `sufficient`, `point_of_attention`,
   or `insufficient`. For answers that contain estimates, ranges, or
   acknowledged gaps, also apply the **Uncertainty rule** in
   `skill/idea-gate/rubric.md`.
4. Select the **shortest verbatim excerpt** from the answer that carries the
   evidence for the rating. This is `quote`. Set `quote` to `null` only when
   the answer is empty.
5. Write `reason` in the document's language. One to three sentences naming
   what is present or absent relative to the guidance criterion.
6. Write `question` in the document's language. For `insufficient` ratings:
   ask the submitter exactly what is missing. For every other rating: set
   `question` to `null`.

Store the rating as a locale key — `sufficient`, `point_of_attention`, or
`insufficient` — never as the display string.

If `template_version` is not the newest version, also build `missing_field_questions`:
load `fields.yaml` and collect all body fields present in the newest version but
absent from `template_version`, in registry order. For each such field, write one
question in `language`, grounded in that field's `guidance`, asking the submitter
to provide exactly that information. These questions will be surfaced to the
submitter; make them concrete and actionable.

---

## Step 5 — Write assessment JSON

Write the assessment to `<dir>/<stem>.assessment.json`:

```json
{
  "template_version": "<v9 or v12>",
  "language": "<en or nl>",
  "summary": "<at most 80 words in language; restates submitter content only>",
  "classification": {
    "level": "<not_a_project | normal_project | portfolio_project>",
    "criteria": [
      {
        "criterion": "<change | departments | strategic_contribution | complexity | risk | investment>",
        "finding": "<evidence in language>",
        "fields": ["<field_id>", ...]
      }
    ]
  },
  "strategic_contribution": [
    {
      "group": "<strategic_performance | revenue_growth | operational_excellence>",
      "contribution": "<contributes | no_contribution | not_stated>",
      "explanation": "<text in language, or null for not_stated>"
    }
  ],
  "missing_field_questions": [
    {"id": "<field_id>", "question": "<question in document language>"}
  ],
  "fields": [
    {
      "id": "<field_id>",
      "rating": "<sufficient | point_of_attention | insufficient>",
      "quote": "<verbatim excerpt, or null>",
      "reason": "<explanation in the document language>",
      "question": "<question in the document language for insufficient; null otherwise>"
    }
  ]
}
```

For the newest template version (`v12`), `missing_field_questions` is `[]`.

Fields must appear in registry order (the order they appear in `fields.yaml`
for the detected version).

**Writing `summary`:** At most 80 words in `language`. Restate what the
submitter wrote — do not add facts. The no-invented-facts rule applies.

**Writing `classification`:** Follow the Classification section in
`skill/idea-gate/rubric.md`. For the `investment` criterion, run
`python skill/idea-gate/scripts/local_config.py --investment-threshold`
to retrieve the configured threshold. The command prints the threshold as
an integer, or `none` when unset or the config file is absent. If a threshold
is set, state whether the submitted cost estimate is above or below it. If
none is configured, state so explicitly in the `finding`.

**Writing `strategic_contribution`:** Follow the Strategic contribution
section in `skill/idea-gate/rubric.md`. Groups must appear in
`strategic_contribution.objectives` order from `locales/en.yaml`. On v9,
every group is `not_stated` with `explanation: null`.

---

## Step 6 — Validate and self-correct

```bash
python skill/idea-gate/scripts/validate_assessment.py <dir>/<stem>.assessment.json <dir>/<stem>.answers.json
```

If validation reports violations, fix the assessment JSON and re-run. Attempt
at most **2 retries** (3 total runs). If violations remain after the second
retry, stop: report every violation to the user and do not write a final result.

---

## Step 7 — Show results

Present a Markdown table — one row per rated field.

| Field | Rating | Quote | Reason |
|-------|--------|-------|--------|

- **Field**: run `python skill/idea-gate/scripts/i18n.py fields.<id>.label <language>`.
- **Rating**: run `python skill/idea-gate/scripts/i18n.py ratings.<rating> <language>`.
- **Quote**: the verbatim excerpt, or `—` when null.
- **Reason**: the reason from the assessment.

All user-visible labels and rating names must go through the locale loader.
No display strings hard-coded here.

Below the ratings table, show the classification recommendation and strategic contribution:

**Classification:** `<level display label>` — followed by one sentence summarising the strongest evidence.

**Strategic contribution:**

| Group | Contribution | Explanation |
|-------|-------------|-------------|

- **Group**: run `python skill/idea-gate/scripts/i18n.py fields.strategic_contribution.objectives.<group>.label <language>`.
- **Contribution**: run `python skill/idea-gate/scripts/i18n.py classification.contribution.<contribution> <language>`.
- **Explanation**: the explanation from the assessment, or `—` when null.

If `missing_field_questions` is non-empty, add a section below the ratings table:

**Questions for the submitter** (fields not present in this template version):

| Field | Question |
|-------|----------|

- **Field**: run `python skill/idea-gate/scripts/i18n.py fields.<id>.label <language>`.
- **Question**: the question from `missing_field_questions`.

---

## Step 8 — Render Board advice

Run the board advice renderer:

```bash
python skill/idea-gate/scripts/render_board_advice.py <dir>/<stem>.assessment.json <dir>/<stem>.answers.json --out <dir>/<stem>.board-advice.md
```

If the renderer exits 1 (advice exceeds 400 words), shorten `summary` (staying within
80 words) and trim `finding` values in `classification.criteria` to remove filler, then
re-validate (Step 6) and re-render. At most 2 retries.

If the advice still exceeds 400 words after 2 retries, stop and report the word count
to the user. Do not write a partial result.

---

## Step 9 — Write proposals

Output path: `<dir>/<stem>.proposals.json`

For each body field in the assessment with a non-empty answer, consider whether the
text can be improved. Apply the **Rewrite rule** in `skill/idea-gate/rubric.md`:
restructure, clarify, make objectives SMART, or correct the language of the original
text. Work at sentence level — one proposal per sentence or phrase, never a whole
field, so each change can be accepted or rejected on its own. Write every proposal in
the document's `language` from the assessment.

If a fact would be needed to improve the text but is absent from the source, write a
`questions` entry for that field instead of a proposal. Do not invent amounts, dates,
numbers, benefits, or names.

Write the proposals file following `skill/idea-gate/proposals-format.md`. Then
validate:

```bash
python skill/idea-gate/scripts/validate_proposals.py <dir>/<stem>
```

If violations are reported, correct the proposals file and re-run. At most **2
retries** (3 total runs). If violations remain after the second retry, stop and report
every violation to the user.

Run the fact check:

```bash
python skill/idea-gate/scripts/check_no_new_facts.py <dir>/<stem> --json
```

Read the JSON output. For each result with `"status": "flagged"`: remove that proposal
from `proposals` and add an entry to `questions` for its `field`, asking the submitter
to supply the missing information. Record how many proposals were converted. After any
removals, re-validate:

```bash
python skill/idea-gate/scripts/validate_proposals.py <dir>/<stem>
```

---

## Step 10 — Write reviewed document

```bash
python skill/idea-gate/scripts/write_tracked_docx.py <dir>/<stem>.docx <dir>/<stem>
```

This writes `<dir>/<stem>.reviewed.docx` next to the input. The original `.docx` is
never modified.

If the writer exits 1 and reports `Unplaced proposals: <ids>` on stderr: for each
unplaced ID, remove that proposal from `proposals` and add a `questions` entry for its
`field`, asking the submitter to provide the missing information. Record the count of
removed proposals. Re-validate:

```bash
python skill/idea-gate/scripts/validate_proposals.py <dir>/<stem>
```

Then re-run the writer once. If it exits 1 again, stop and report the unplaced
proposal IDs to the user.

Report to the user, resolving each label via the locale loader:

- **`python skill/idea-gate/scripts/i18n.py review_summary.tracked_changes <language>`:** number of proposals in the final proposals file
- **`python skill/idea-gate/scripts/i18n.py review_summary.comments <language>`:** number of `questions` entries in the proposals file, plus the count of `insufficient` and `point_of_attention` fields in `assessment.json`, plus the count of entries in `missing_field_questions` in `assessment.json`
- **`python skill/idea-gate/scripts/i18n.py review_summary.converted <language>`:** total number of proposals removed by the fact check and by unplaced recovery combined
