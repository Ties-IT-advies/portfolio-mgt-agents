# Assessment format

One assessment per submitted project idea. The ten validation rules are enforced by `scripts/validate_assessment.py`.

## Top-level keys

| Key | Type | Rule |
|-----|------|------|
| `template_version` | string | A version present in `fields.yaml` (`v9`, `v12`) |
| `language` | string | `en` or `nl` |
| `summary` | string | Rule 8 — non-empty; at most 80 words; in `language`; restates submitter content only |
| `classification` | object | Rule 9 — `level` and six `criteria` entries required; see below |
| `strategic_contribution` | list | Rule 10 — one entry per group in locale order; v9 → all `not_stated`; see below |
| `fields` | list | One entry per **body** field of that version, in registry order; header fields are not rated |
| `missing_field_questions` | list | Rule 7 — one `{id, question}` entry per body field absent from this version; empty list for the newest version |

## Classification keys (`classification`)

| Key | Type | Rule |
|-----|------|------|
| `level` | string | One of `not_a_project`, `normal_project`, `portfolio_project` |
| `criteria` | list | One entry per criterion in canonical order; see below |

Canonical criterion order: `change`, `departments`, `strategic_contribution`, `complexity`, `risk`, `investment`.

## Classification criterion entry keys (`classification.criteria[*]`)

| Key | Type | Rule |
|-----|------|------|
| `criterion` | string | One of the six canonical criterion ids |
| `finding` | string | Non-empty evidence in `language` |
| `fields` | list | Field ids the finding rests on; may be `[]` |

## Strategic contribution entry keys (`strategic_contribution[*]`)

| Key | Type | Rule |
|-----|------|------|
| `group` | string | A group id from `locales/en.yaml` `strategic_contribution.objectives` |
| `contribution` | string | One of `contributes`, `no_contribution`, `not_stated` |
| `explanation` | string or null | Non-empty text in `language`; `null` only for `not_stated` |

Groups in canonical order: `strategic_performance`, `revenue_growth`, `operational_excellence`.

## Field entry keys (`fields[*]`)

| Key | Type | Rule |
|-----|------|------|
| `id` | string | Field id from `fields.yaml` |
| `rating` | string | One of `sufficient`, `point_of_attention`, `insufficient` (the `ratings.*` locale keys) |
| `quote` | string or null | Verbatim excerpt of that field's own answer; `null` only when the answer is empty |
| `reason` | string | Non-empty explanation written in `language` |
| `question` | string or null | For `insufficient`: non-empty question in `language` asking the submitter what is missing. For every other rating: `null`. |

## Missing field question entry keys (`missing_field_questions[*]`)

| Key | Type | Rule |
|-----|------|------|
| `id` | string | Field id from `fields.yaml` — a body field present in the newest version but absent from `template_version` |
| `question` | string | Non-empty question in `language`, asking the submitter to supply that field's information |

## Answers input

The validator takes a second file — the reader output — with format:

```json
{
  "fields": {
    "<id>": "<answer text>"
  }
}
```

## Validation rules

1. **Coverage and order:** Every body field of `template_version` appears exactly once; no unknown ids; no duplicates. Wrong order is reported as a separate violation.
2. **Rating values:** `rating` is one of `sufficient`, `point_of_attention`, or `insufficient`.
3. **Verbatim quote:** After collapsing whitespace and trimming, `quote` is a substring of **that field's own** answer, not of another field's. Case-sensitive.
4. **Quote and answer agreement:** Empty answer (after trimming) → `rating` must be `insufficient`, `quote` must be `null`. Non-empty answer → `quote` must be a non-empty string.
5. **Non-empty reason:** `reason` must be a non-empty, non-whitespace string.
6. **Question field:** `question` key must be present on every field entry. For `insufficient`: `question` must be a non-empty string. For every other rating: `question` must be `null`.
7. **Missing field questions:** `missing_field_questions` key must be present. For `template_version: v9`: the list contains exactly one entry per body field present in the newest version but absent from v9, in registry order, each with a non-empty `question`. For the newest version (`v12`): the list must be empty. Field ids are derived from `fields.yaml`; the list must match exactly.
8. **Summary:** `summary` key must be present, non-empty, and at most 80 words.
9. **Classification:** `classification` key must be present with a valid `level` and all six criteria in canonical order, each with a non-empty `finding`.
10. **Strategic contribution:** `strategic_contribution` key must be present with one entry per group in canonical order. For `contributes` and `no_contribution`: `explanation` must be non-empty. For `not_stated`: `explanation` must be `null`. On v9: every group must be `not_stated`.
