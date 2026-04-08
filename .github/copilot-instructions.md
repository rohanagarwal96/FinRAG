# FinRAG — Copilot Workspace Instructions

## README Maintenance (MANDATORY)

After **every** code change request — no exceptions — update `README.md` to reflect the current state of the project.

### Rules for README updates

- **Audience is a complete beginner.** Assume zero prior knowledge. Explain every concept in plain English before introducing any technical detail. Never use jargon without first defining it.
- **No version history, changelogs, or "what changed" sections.** The git log is the source of truth for history. The README describes only the *current* state of the project.
- **Keep all existing sections accurate.** If a file is added, removed, or renamed — update the Project Structure tree. If a new endpoint is added — update the API Reference table. If a new env variable is introduced — update the Configuration Reference table.
- **Startup instructions must always work.** If a dependency, port, or command changes, the "Starting the App" and "First-Time Setup" sections must be updated to match.
- **Troubleshooting section must stay relevant.** Add a new entry whenever a bug is fixed that a beginner could plausibly encounter again.

### What triggers a README update

Any of the following requires a README update as part of the same response:

- New file created or existing file deleted
- New API endpoint added or existing one changed
- New environment variable introduced
- New npm or Python package added to dependencies
- Docker or Keycloak configuration changed
- Frontend route or UI component added/removed
- Any change to how the app is started or configured

### What does NOT trigger a README update

- Pure bug fixes that change no user-facing behaviour, no files, and no configuration
- CSS-only changes with no structural component changes
- Refactors that leave the public interface identical
