# Governance documents

Shared reference for `governance-create` and `governance-review`: the template, phase, fields and assessment criteria of each document type.

## Finding the template

1. Look in the organisation's local `templates/` folder (`$PMA_CONFIG_DIR/templates`, default `~/.portfolio-mgt-agents/templates`) for the `.docx` of this document type. If several versions exist, use the newest and name it.
2. If it is not there, ask the user for the official template. If they don't have it, use the Markdown template below and say clearly that the official template was not used.

The official template always takes precedence over the field lists in this file. An older official template can lack fields that the lists below have. Don't add those fields to the template. Name the missing information as a gap instead, because the gate will ask for it.

## Document types

| Document | Submitted for | Fallback template | Assessment criteria |
|---|---|---|---|
| Project Idea | Idea gate | `templates/Project Idea Submission Template.md` | Project Idea Advisor |
| Project Brief | Definition gate | `templates/Project Brief Template.md` | Project Brief Advisor |
| PID | Design gate | `templates/Project Initiation Document (PID) Template.md` | PID Advisor |
| PSA | Design gate, when IT architecture is relevant | `templates/Project Start Architecture Template.md` | PSA Advisor |
| Project Closure report | Closure gate | `templates/Project Closure Assessment Template.md` | Project Closure Advisor |

The assessment criteria are the sections with that name in `docs/prd/agent-specifications.md`.

## Fields

- **Project Idea:** background; objective and how success is measured; (intended) sponsor; people involved; costs including capacity; budget and its source; benefits; timelines and milestones; risks and mitigation; strategic contribution; departments involved; complexity.
- **Project Brief:** sponsor and delegated sponsor; background; objective; desired result; scope and exclusions; assumptions; dependencies; open decision points; users and stakeholders; strategic contribution (customer experience, operational efficiency, compliance, continuity, innovation); alternatives; benefits; timelines; costs; payback period; risks and mitigation; solution; approach; skills; team.
- **PID:** document history and approval; project definition; approach and timelines; updated business case; project structure; roles; risk plan; communication plan; change management; project plan; quality and acceptance; control. This is a living document, updated after every phase.
- **PSA:** project context, stakeholders and architecture drivers; business architecture; information and application architecture; technical architecture; security; management chain; design choices; open issues; architecture deviations and measures.
- **Project Closure report:** project details; conclusion; result versus plan (time, money, scope, quality); delivered products and acceptance; business case and benefits; open actions, risks and handover; lessons learned; approval.

## Markers

| Meaning | English | Dutch |
|---|---|---|
| Missing information | `[To be supplied]` | `[Nog aan te leveren]` |
| Reasonable assumption | `[Assumption - to confirm]` | `[Aanname - bevestigen]` |
