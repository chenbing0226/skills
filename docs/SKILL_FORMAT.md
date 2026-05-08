# SKILL format

Each SKILL is stored as a folder with two core files:

```
skills/<skill-id>/
  skill.json
  content.md
```

## skill.json

Required fields:

- `id` (string): stable identifier, kebab-case recommended
- `name` (string): human-friendly name

Optional fields:

- `description` (string)
- `tags` (array of strings)
- `version` (string, semver-like recommended)
- `updated_at` (string, ISO8601 timestamp)
- `authors` (array of strings)
- `links` (array of strings)
- `deprecated` (boolean)

Example:

```json
{
  "id": "code-review-checklist",
  "name": "Code Review Checklist",
  "description": "Repeatable steps for PR review",
  "tags": ["quality", "review"],
  "version": "1.1.0",
  "updated_at": "2026-01-30T00:00:00Z"
}
```

## content.md

The skill content itself. Keep it concise and action-oriented:

- Use headings and bullet lists.
- Include do/don't guidance.
- Add examples when needed.

## Assets (optional)

You can store additional files alongside the skill:

```
skills/<skill-id>/assets/
  example.png
```

Reference assets from `content.md` using relative paths.
