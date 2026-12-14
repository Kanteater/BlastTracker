# Notes for Claude sessions in this project

## Codex as an outside consultant (since 2026-12-13)

The user also uses **Codex** as a consultant on all their projects, this one included. **Claude stays in charge of all
editing and implementation**; Codex gives suggestions, critique, outside perspectives, proposed solutions and code
(snippets / diffs) for Claude to review and apply. Treat its advice as input to weigh: verify against the code and
measure before acting, and tell the user where you agree or disagree and why.

**Calling Codex** (works, tested 2026-12-13): the Codex CLI is bundled in the ChatGPT app, not on PATH. Run it through
the Terminal panel (the user approves each run; the sandbox can't reach OpenAI or that path), from this folder so Codex
reads this repo:

    "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex" exec --sandbox read-only -o "$HOME/dev/Codex-Review/<reply>.md" '<prompt>'

- Always keep `--sandbox read-only`, so Codex can't change the repo.
- Shared folder `~/dev/Codex-Review/` (Claude can read and write it): put longer requests there as files, read replies
  from there. A run takes about 1-2 minutes.
- Codex's full briefing (GuitarPIG family, the user, hard rules) is in
  `~/dev/PluginMakin2/GuitarPIG/notes/CODEX_ONBOARDING.md`; it covers this drum machine only briefly (as PIGTracker,
  now BlastTracker). This repo has no `AGENTS.md` yet: the first time Codex is used here, offer the user a short one
  (Codex's consultant role, a BlastTracker summary, and a pointer to that briefing).
