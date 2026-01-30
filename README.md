# skills

A lightweight SKILL management repository that can sync skills from many
sources and export them to multiple AI IDEs.

## Why this repo

- Sync skills from local folders, git repos, or HTTP archives.
- Keep a clean, unified skill format in one place.
- Export to different AI IDE layouts with configurable templates.

## Quick start

1. Edit `skills.config.json` to match your sources and targets.
2. Sync skills into the canonical `skills/` folder:

```bash
python skillctl.py sync
```

3. Export to a specific IDE target:

```bash
python skillctl.py export --target cursor
```

## Repo layout

```
skills/                 Canonical, unified skills
examples/               Example sources for local sync
docs/                   Format and target documentation
skillctl.py             CLI for sync/export/validate
skills.config.json      Source + target configuration
```

## Skill format

Each skill lives in a folder:

```
skills/<skill-id>/
  skill.json
  content.md
```

See `docs/SKILL_FORMAT.md` for the full schema.

## Multi-IDE export

Targets are defined in `skills.config.json`. Built-in output formats include:

- `cursor_rules` (Cursor rules style files)
- `plain_markdown` (simple Markdown)
- `json` (IDE-agnostic JSON payload)

See `docs/IDE_TARGETS.md` for details.

## Common commands

```bash
python skillctl.py sync --clean
python skillctl.py export
python skillctl.py list
python skillctl.py validate
```