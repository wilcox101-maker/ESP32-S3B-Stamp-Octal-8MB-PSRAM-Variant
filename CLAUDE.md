# Claude: Stamp-S3B session rules

@AGENTS.md

- **Start:** read the newest `docs/*HANDOFF*.md`, then the spec section you'll touch.
- **Work:** one topic per branch `claude/<topic>`, PR into `main` (git: agent-rules §6). Keep `docs/Stamp-S3B_pinmap.csv` and the spec in step in the same PR.
- **Swap:** update the handoff (§6 open items, §8 next actions) before ending a session.

- **Letters:** at start and after each task, `python3 tools/letters.py inbox STAMP` in a Claudius-Maximus clone;
  procedure in agent-rules §5.
