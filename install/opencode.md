# Install for OpenCode

## Install
Clone the full repository into the OpenCode skill directory:

```bash
mkdir -p ~/.config/opencode/skill
git clone https://github.com/<owner>/legacy-modernizer.git ~/.config/opencode/skill/legacy-modernizer
```

The whole repository is required: `SKILL.md` dispatches to `references/`, `templates/`, `playbooks/` and `scripts/` by relative path.

## Verify
```bash
test -f ~/.config/opencode/skill/legacy-modernizer/SKILL.md && echo skill-installed
python3 ~/.config/opencode/skill/legacy-modernizer/scripts/legacy-scan.py --help
```
Restart OpenCode, open a legacy project, and invoke the modernization workflow by describing the migration.

## Update
```bash
cd ~/.config/opencode/skill/legacy-modernizer && git pull
```

## Uninstall
```bash
rm -rf ~/.config/opencode/skill/legacy-modernizer
```
