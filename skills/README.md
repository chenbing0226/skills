# Agent skills (vendored)

This directory contains **SKILL.md** files copied from upstream repositories for local use with AI coding agents.

## Skills index

| Skill | Description | Source |
|-------|-------------|--------|
| `engineering/to-prd` | Turn conversation and repo context into a PRD (problem, solution, user stories, modules) and publish it to the project issue tracker. | [mattpocock/skills](https://github.com/mattpocock/skills/blob/main/skills/engineering/to-prd/SKILL.md) |
| `productivity/write-a-skill` | Create new agent skills with clear structure, optional reference files and scripts, and a review loop with the user. | [mattpocock/skills](https://github.com/mattpocock/skills/blob/main/skills/productivity/write-a-skill/SKILL.md) |
| `productivity/grill-me` | Stress-test a plan or design with one question at a time (plus suggested answers) until the decision tree is aligned. | [mattpocock/skills](https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me/SKILL.md) |
| `api-and-interface-design` | Design stable, hard-to-misuse APIs and public interfaces: contract-first, versioning, REST/GraphQL, and module boundaries. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/blob/main/skills/api-and-interface-design/SKILL.md) (examples: TypeScript/JavaScript) |
| `ci-cd-and-automation` | Automate CI/CD and quality gates: pipelines, lint/type/test/build, releases, and debugging CI failures. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/blob/main/skills/ci-cd-and-automation/SKILL.md) (examples: Node/npm/GitHub Actions) |
| `code-review-and-quality` | Review changes across correctness, readability, architecture, security, and performance before merge. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/blob/main/skills/code-review-and-quality/SKILL.md) |
| `code-simplification` | Simplify code for clarity without changing behavior: less nesting, duplication, and accidental complexity. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/blob/main/skills/code-simplification/SKILL.md) |

## Layout

Each skill lives in its own folder with a single `SKILL.md` (frontmatter `name` + `description` + body), matching common agent skill conventions.
