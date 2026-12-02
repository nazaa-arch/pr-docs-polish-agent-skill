---
name: pr-docs-polish
description: Lint, redact secrets, strip AI-slop phrasing, preview locally, and format coding-agent PR descriptions and docs before publishing to GitHub or Slack.
---

# PR & Docs Polish Agent Skill

Use this skill whenever a coding agent has drafted a Pull Request description, changelog, or technical documentation and you want to review, sanitize, and preview it before sending it to GitHub or Slack.

## Workflow

1. **Run the linter & polish preview** on the draft Markdown file:
   ```bash
   python -m pr_polish.cli check pr_draft.md --format json
   ```
2. **Inspect flagged issues**:
   - **Secret / Token leaks**: API keys (`sk-`, `ghp_`, `AIza`, AWS keys, Bearer tokens) are flagged as critical and redacted.
   - **AI-slop & filler**: Overused LLM cliches (e.g., "delve into", "comprehensive tapestry", "testament to", "in today's fast-paced") are highlighted with concise replacements.
   - **Missing PR hygiene**: Checks for Summary, Verification/Testing evidence, and Risk/Rollback notes.
3. **Generate clean GitHub or Slack output**:
   ```bash
   python -m pr_polish.cli polish pr_draft.md --target github
   python -m pr_polish.cli polish pr_draft.md --target slack
   ```
4. **Open local web preview** (Next.js UI or zero-dep Python preview server):
   ```bash
   python -m pr_polish.cli serve --port 8765
   ```
