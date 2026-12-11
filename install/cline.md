# Install for Cline

## Install
Copy the standalone instructions to the project root:

```bash
cp /path/to/legacy-modernizer/AGENTS.md ./AGENTS.md
```

For the full workflow, also copy `templates/`, `references/`, `playbooks/` and `scripts/` into the project (or clone the skill repository alongside and adjust the script paths in `AGENTS.md`).

## Verify
Start Cline in the project and ask it to plan a legacy modernization. It should begin with intake questions (boundary, owners, target stack) and propose the scan command before reading source files.

## Update
Re-copy `AGENTS.md` (and the supporting folders) from a fresh clone.

## Uninstall
```bash
rm ./AGENTS.md
```
