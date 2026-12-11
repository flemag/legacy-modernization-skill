# Install for Cursor

## Install
Cursor consumes project rules. Generate the rule file from the standalone `AGENTS.md`:

```bash
mkdir -p .cursor/rules
cp /path/to/legacy-modernizer/AGENTS.md .cursor/rules/legacy-modernizer.mdc
```

For full fidelity (templates, references, scripts), also clone the repository next to the project and reference its `scripts/` paths, or copy `templates/`, `references/`, `playbooks/` and `scripts/` into the project.

## Verify
Open Cursor rules for the project and confirm `legacy-modernizer` is listed. Ask the agent to "start Phase 0 intake for modernizing this legacy module" and check it names owners and constraints before reading code.

## Update
Re-copy the new `AGENTS.md` over the rule file, and refresh the copied folders if present.

## Uninstall
```bash
rm .cursor/rules/legacy-modernizer.mdc
```
