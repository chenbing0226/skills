# IDE targets

Targets describe how to export canonical skills into IDE-friendly files.
Configure them in `skills.config.json` under `targets`.

## Common target fields

- `name`: target identifier
- `format`: `cursor_rules`, `plain_markdown`, or `json`
- `output_dir`: directory to write exported files
- `file_extension`: output file extension (ex: `.md`, `.mdc`, `.json`)
- `include_metadata`: include metadata as a JSON comment block when supported
- `file_name_template`: optional template (default `{id}`)

## Built-in formats

### cursor_rules

Outputs Markdown content with a title header. Use `.mdc` extension by default.

### plain_markdown

Outputs the skill content as Markdown. Metadata is added as a JSON comment block
when `include_metadata` is true.

### json

Outputs a JSON object that includes the skill metadata and `content`.

## IDE notes

- **Cursor**: Use `.cursor/rules` or a custom path supported by your setup.
- **VS Code**: Export to a folder you can reference or load from extensions.
- **JetBrains**: Export to a folder your AI assistant tool can read from.

These paths are conventions, not strict requirements. Adjust `output_dir` to
match your IDE or plugin.
