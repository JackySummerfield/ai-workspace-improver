# Skill Creation Conventions

Standards for creating new Skills through the `ai-workspace-improver` workflow.
These conventions ensure mature open-source quality, portability, and safety
for a Skill that may be published to a public repository.

This is a Skill-specific supplement, not a replacement for the Workspace-wide
README Standard at `vault/policies/readme-conventions.md`. Apply the shared
README standard first, then apply the additional Skill requirements below.
The repository-level lifecycle rules remain in
`vault/policies/repository-conventions.md`.

The system `skill-creator` is the low-level Codex Skill creation and validation
guide. This document is the higher-level product standard for a usable,
maintainable, privacy-safe, and release-ready Skill. A new Skill may incubate
in the personal workspace, but its quality target starts at the mature
open-source level.

If the system guide says that a minimal runtime Skill bundle does not need a
README, that applies to the runtime bundle itself. A Skill maintained as a
repository or prepared for public release still needs the user-facing README
required by this document and the workspace-wide standard.

## Content Safety

### Absolute Prohibitions

The following must NEVER appear in any file committed to a public skill repo:

- Employer / client / partner company names
- Company-specific tool names that reveal employer identity
- Internal project names or codenames
- Employee names, email addresses, employee IDs
- File paths containing real usernames (e.g., `C:\Users\jane.doe\...`)
- Internal URLs (intranet, SharePoint, corporate APIs)
- Real dates tied to work activities (use placeholder dates like `2026-01-15`)

### Writing Generic Examples

| Avoid (reveals identity) | Use instead (generic) |
|--------------------------|----------------------|
| A real skill name from your workplace | `api-docs-helper`, `test-runner` |
| Company-prefixed filenames (`acme-env.md`) | `dev-environment.md` |
| Vendor-specific tools as sole cause | "Corporate SSL inspection" (not a specific vendor name) |
| Real work dates (`2026-06-24`) | Placeholder dates (`2026-01-15`) |
| Company jargon / acronyms | Industry-standard terminology |

### Self-Check Before Commit

1. Search staged files for company name patterns: `git diff --cached | grep -i "company_name"`
2. Verify all example skill/file names are generic
3. Confirm dates are placeholders, not real activity dates
4. Check file paths don't contain real usernames

## SKILL.md Structure

Follow the [Agent Skills specification](https://agentskills.io/):

### Required YAML Frontmatter

```yaml
---
name: skill-name          # lowercase, hyphens only, matches directory name, max 64 chars
description: '...'        # what it does + when to use it, max 1024 chars
---
```

Keep portable Skill frontmatter to `name` and `description`. Platform-specific
fields belong only in a platform adapter or interface metadata file when that
platform explicitly supports them; do not assume they are portable across
Copilot, Codex, and other Agent Skills clients.

### Required Body Sections

1. **Role statement** — one sentence defining what the agent does
2. **Pre-requisites** — tools, files, environment needed
3. **Workflow** — numbered steps with clear entry/exit conditions
4. **Important Notes** — constraints, edge cases, known limitations

### Referencing Resources

- Use relative Markdown links from `SKILL.md`, for example
  `references/template.md`, and verify that every linked file exists.
- Link each workflow or reference directly from `SKILL.md` so the agent knows
  when it should be loaded.
- Keep resource files in a `references/` subdirectory

## Skill README requirements

Follow the Workspace-wide README Standard at the workspace canonical path
`vault/policies/readme-conventions.md` for the complete user-facing structure.
The public Skill repository must keep the applicable requirements self-contained
and must not rely on a link into the private workspace. A Skill README must
additionally make the following Skill-specific facts clear:

### Required sections

| Section | Content |
|---------|---------|
| Title + badges | Skill name, purpose, and project-relevant client/runtime/tool/version/license facts |
| About | One-paragraph purpose statement |
| Getting Started | Prerequisites, clone command, first-run instructions |
| Usage | Trigger phrases and expected behavior |
| Workflow Overview | Mermaid diagram or numbered step summary |

### Optional sections

- **Output Examples** — in collapsible `<details>` blocks
- **Roadmap** — planned improvements
- **Contributing** — if accepting PRs
- **Acknowledgments** — references and inspiration

### Skill README style rules

- Bilingual OK (separate Chinese + English README files)
- Examples show the pattern, not exhaustive cases
- Long output samples go in collapsible sections
- Keep Chinese and English README structure, capability status, triggers,
  limitations, and public-export boundary aligned.
- Use badges that are factual and relevant to the Skill. VS Code may be one
  supported client, but it is not a universal or mandatory badge.
- Keep migration history, internal implementation notes, and private workspace
  details out of the user-facing README unless they affect installation or use.

## Versioning (when publishing releases)

- [SemVer](https://semver.org/): MAJOR.MINOR.PATCH
- Git tags with `v` prefix: `v1.2.0`
- Add a public CHANGELOG only when release history is useful to users; do not
  create one as mandatory Skill runtime content.

## License

- Default: MIT for utility tools / Skills
- Include `LICENSE` file in repo root

## Git Hygiene

- `.gitignore` must exclude: `review_state.json`, `reviews/`, personal config, `*.bak`, `__pycache__/`, `node_modules/`
- Commit messages: imperative mood, 50-char subject line
- No binary files unless essential
