# Proposals format

One proposals file per submitted project idea. The validation rules are enforced by
`scripts/validate_proposals.py`.

Filename convention: `<stem>.proposals.json`, paired with `<stem>.answers.json`
(the reader output from `scripts/extract_idea.py`).

## Top-level keys

| Key | Type | Description |
|-----|------|-------------|
| `source` | string | Stem of the source document (e.g. `idea-v12-sample`) |
| `language` | string | `en` or `nl` — the language the proposals and questions are written in |
| `proposals` | list | Ordered list of text improvements; may be empty |
| `questions` | list | Questions for facts that are missing from the document; may be empty |

## Proposal entry keys (`proposals[*]`)

| Key | Type | Rule |
|-----|------|------|
| `id` | string | Unique identifier within this file (e.g. `bg-1`, `obj-1`) |
| `field` | string | Body field id from `fields.yaml` that this proposal targets |
| `original` | string | Verbatim sentence or phrase copied from that field's answer; non-empty |
| `replacement` | string | Improved text; non-empty and different from `original` |
| `reason` | string | Short explanation written in `language` for why the change improves the text; non-empty |

**Granularity:** one proposal per sentence or phrase — never a whole field. This lets each
change be accepted or rejected on its own when writing tracked changes.

## Question entry keys (`questions[*]`)

| Key | Type | Rule |
|-----|------|------|
| `field` | string | Body field id from `fields.yaml` whose answer lacks the needed fact |
| `question` | string | Non-empty question in `language` asking the submitter to supply the missing information |

## Validation rules

1. **Required keys:** `source`, `language`, `proposals`, and `questions` must be present.
2. **Language:** `language` must be `en` or `nl`.
3. **Proposal structure:** Each proposal must have `id`, `field`, `original`, `replacement`, and `reason`.
4. **Known field:** Each proposal and question `field` must be a body field in `fields.yaml`.
5. **Verbatim occurrence:** `original` must appear verbatim exactly once in that field's answer.
6. **Non-overlap:** No two proposals on the same field may refer to overlapping spans of the answer.
7. **Replacement differs:** `replacement` must not equal `original`.
8. **Non-empty strings:** `original`, `replacement`, and `reason` must be non-empty; `question` must be non-empty.
9. **Unique ids:** Proposal `id` values must be unique within the file.

## Rewrite rule

A replacement must only restructure, clarify, make objectives SMART, or correct the language of the original text. It must never introduce facts — no amounts, dates, numbers, benefits, or names absent from the source document. If the text requires a fact that the document does not supply, write a `questions` entry for that field instead.
