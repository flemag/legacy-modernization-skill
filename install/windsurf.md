# Install for Windsurf

## Install
Generate Windsurf rules from the standalone `AGENTS.md`:

```bash
cp /path/to/legacy-modernizer/AGENTS.md ./.windsurfrules
```

For the full workflow, also copy `templates/`, `references/`, `playbooks/` and `scripts/` into the project.

## Verify
Open Windsurf rules for the workspace and confirm the legacy-modernizer content is loaded. Ask the agent to "audit this legacy module following the legacy-modernizer workflow" and check the first step is intake plus the scan, not code edits.

## Update
Re-copy `AGENTS.md` to `.windsurfrules` from a fresh clone.

## Uninstall
```bash
rm ./.windsurfrules
```
