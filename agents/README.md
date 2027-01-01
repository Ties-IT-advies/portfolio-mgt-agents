# Role agents

One folder per organisational role (DEC-013). A role agent holds the role's responsibilities, boundaries and routing. The work itself lives in skills under `skill/`, so several roles can use the same skill.

| Role agent | Supports | Skills | Status |
|---|---|---|---|
| [`project-manager`](project-manager/AGENT.md) | Project managers and initiators who write governance documents | `governance-create`, `governance-review` | First version |

The gate skills (`idea-gate`, and `definition-gate` in Saga 2) assess a document that has been submitted. The Portfolio Manager runs them. They are not part of the Project Manager agent: a project manager checks their own draft with `governance-review` before submitting it.

## Starting a role agent

Open this repo in Claude Code and start the session in the role:

```bash
claude --agent project-manager
```

`.claude/agents/<role>.md` is a stub that points to `agents/<role>/AGENT.md`, the same pattern the skills use.

## Organisation files

Official Word templates and strategy documents are organisation data and never go in this repo. Put them in the local config folder (`$PMA_CONFIG_DIR`, default `~/.portfolio-mgt-agents`):

| Folder | Content |
|---|---|
| `templates/` | The organisation's official `.docx` templates |
| `context/` | Vision, mission and strategy documents |

Without them, the agents fall back to the Markdown templates in `templates/` and say so.

## Adding a role

1. Create `agents/<role>/AGENT.md`: responsibilities, what the role does not do, and which skill handles which request.
2. Add the stub `.claude/agents/<role>.md`.
3. Reuse skills from `skill/`. Add a new skill only when no existing one fits.
4. Add the role to the table above. Use the role names from [`roles-and-personas.md`](../docs/decisions/roles-and-personas.md).
