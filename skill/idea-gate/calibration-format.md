# Calibration case format

Each local calibration case lives in `<config dir>/calibration/<case-name>/` and contains:

```
<case-name>/
  idea.docx             # anonymized project idea
  verdict.yaml          # Portfolio Manager's original assessment
  reviewed-final.docx   # (optional) PM's copy after accepting/rejecting proposals in Word
```

Outputs are written to `<config dir>/calibration-runs/<timestamp>/` — never inside the repo.

## `verdict.yaml`

```yaml
fields:                       # required: one entry per body field of the case's template version
  background: sufficient      # sufficient | point_of_attention | insufficient
  objective: insufficient
  # ... (v9: 9 fields; v12: 12 fields)
classification: normal_project  # required: not_a_project | normal_project | portfolio_project
notes: "optional free text"     # optional; never printed by ./calibrate
```

### Field ids and ratings

Field ids and rating values are the assessment's own:

| Source | Where defined |
|--------|---------------|
| Field ids | `skill/idea-gate/fields.yaml` — `section: body` entries for the template version |
| Rating values | `skill/idea-gate/assessment-format.md` — `sufficient`, `point_of_attention`, `insufficient` |
| Classification values | `skill/idea-gate/assessment-format.md` — `classification.level` |

### Template version

The template version is detected from `idea.docx` via `extract_idea.py` → `detect_version.py`. The `fields` map must cover **exactly** the body fields of that version:

- **v9** — 9 body fields: `background`, `objective`, `sponsor`, `people_involved`, `costs`, `budget`, `benefits`, `timelines`, `risks`
- **v12** — 12 body fields: all v9 fields plus `strategic_contribution`, `departments_involved`, `complexity`

A missing or unknown field id is a validation error. A field whose row is absent from the document is still listed (rate it as the Portfolio Manager would, normally `insufficient`).

### Validation

`./calibrate` validates every verdict before running the skill. One error message per violation.

| Violation | Error message |
|-----------|---------------|
| `fields` key absent | `'fields' key is required` |
| Unknown field id | `'fields.<id>' is not a body field of this template version` |
| Missing field id | `'fields.<id>' is missing for this template version` |
| Invalid rating | `'fields.<id>' has invalid rating '<value>'; expected one of: insufficient, point_of_attention, sufficient` |
| `classification` key absent | `'classification' key is required` |
| Invalid classification | `'classification' has invalid value '<value>'; expected one of: not_a_project, normal_project, portfolio_project` |

## `reviewed-final.docx`

After running `./calibrate` for a case, `idea.reviewed.docx` is written to the case directory
with all proposals shown as tracked changes. Open it in Word, accept or reject each proposal,
and save the result — with no tracked changes remaining — as `reviewed-final.docx` in the same
case directory.

`./calibrate --acceptance` reads `reviewed-final.docx` and the matching `proposals.json` from
`calibration-runs/` (the most recent run whose timestamp is not later than `reviewed-final.docx`'s
modification time, so the run the PM actually reviewed is used even if `./calibrate` has been run
again since). Cases where all runs are newer than `reviewed-final.docx` are listed as pending.

For each proposal the outcome is:

| Outcome | Condition |
|---------|-----------|
| **accepted** | `replacement` is present in the field and (`original` is absent **or** `original` is a substring of `replacement`) |
| **rejected** | `original` is still present in the field |
| **edited** | neither `replacement` nor `original` is present (PM changed the text differently) |

`edited` counts as not accepted.

## Exit codes

`./calibrate` exits non-zero when:

- Total field agreement < 80% across all cases, **or**
- Any field rated `insufficient` by the Portfolio Manager is rated `sufficient` by the system.

`./calibrate --acceptance` exits non-zero when:

- Total acceptance rate < 70% across all reviewed cases.

Cases without `reviewed-final.docx` are listed as pending and do not affect the exit code.
