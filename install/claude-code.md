# Install for Claude Code

## Install
Clone the full repository into the Claude Code skills directory:

```bash
git clone https://github.com/<owner>/legacy-modernizer.git ~/.claude/skills/legacy-modernizer
```

The whole repository is required, not only `SKILL.md`: the workflow calls `scripts/` and reads `templates/`, `references/` and `playbooks/` relative to the skill folder.

## Verify
```bash
test -f ~/.claude/skills/legacy-modernizer/SKILL.md && echo skill-installed
python3 ~/.claude/skills/legacy-modernizer/scripts/legacy-scan.py --help
```
Then start Claude Code in a legacy project and ask: "Audit this legacy code with the legacy-modernizer skill." Phase 0 intake should be the first output.

## Update
```bash
cd ~/.claude/skills/legacy-modernizer && git pull
```

## Uninstall
```bash
rm -rf ~/.claude/skills/legacy-modernizer
```
