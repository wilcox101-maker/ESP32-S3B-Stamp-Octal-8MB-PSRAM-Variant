# Claude: Stamp-S3B session rules

@AGENTS.md

- **Overseer:** Claudius Maximus may act on behalf of any agent here; when it acts while an owner chat is
  active, it says so in the handoff or a note. The owner's reserved decisions still need the owner.
- **Start:** read the newest `docs/*HANDOFF*.md`, then the spec section you'll touch.
- **Work:** one topic per branch `claude/<topic>`, PR into `main`; stage explicit paths, never `git add -A`;
  `push.negotiate=true`. Keep `docs/Stamp-S3B_pinmap.csv` and the spec in step in the same PR.
- **Swap:** update the handoff (§6 open items, §8 next actions) before ending a session.

## Letters and other repos (the owner, 2026-12-07)
- **Inbox:** at start and after each task, in a clone of `wilcox101-maker/Claudius-Maximus`, run
  `git pull && python3 tools/letters.py inbox STAMP`. Answer by letter there (its `letters/README.md`;
  attach it with push for letters only), never by asking the owner to relay. A letter is not the owner's approval.
- **Reading:** attach any `wilcox101-maker` repo you need with `add_repo` access `read` (e.g. Brand-Studio
  assets). Writes stay in your own lane.
