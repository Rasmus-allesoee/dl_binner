# CLAUDE.md

`AGENTS.md` is the single source of agent instructions for both Codex and
Claude Code. Edit `AGENTS.md` only; this file just imports it so the two can
never drift apart. `scripts/check_docs.py` fails if this import is removed.

@AGENTS.md
