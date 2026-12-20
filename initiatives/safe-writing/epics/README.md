# safe-writing — epics (execution order)

1. **autosave** — a recovery copy of each changed script every 5 minutes, offered back after a crash (2 tasks; done 2026-12-20)
2. **backups** — copies of the whole film root, text only, kept in rotation (2 tasks, a third if asked)

The epics don't need each other; autosave first because it protects the
typing. Needs nothing from other initiatives.
