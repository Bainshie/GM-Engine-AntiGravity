---
name: session-recap
description: >-
  Use this skill when the user wants to wrap up a session, save a campaign summary,
  or prepare a handoff so a fresh conversation can resume the active adventure cleanly.
---

# Session Recap & Handoff

1. Check the active adventure and existing session files:
   ```powershell
   python engine/gm.py status
   ```
2. Ensure `adventures/<slug>/state.json`, `plot/goals.md` (pruned of completed/obsolete items), `secrets.md`, and `custom.md` reflect current campaign truth.
3. Write `adventures/<slug>/sessions/session-NNN.md` (next sequential number) containing:
   - **What Happened:** Concise chronological bullet points of key scenes and choices.
   - **Relationship / Faction Shifts:** Who gained/lost trust, grudges, debts, or leverage.
   - **Open Threads & Ticking Clocks:** Immediate consequences, deadlines, or unresolved hooks.
   - **Resume Point:** Exact moment/location where the next scene picks up.
4. Tell the user the recap is saved—opening any new conversation in this workspace will automatically load `world.md`, `character.md`, `state.json`, `plot/goals.md`, `secrets.md`, `custom.md`, `sceneNpcs`, and this latest `session-NNN.md` recap on Turn 1 (or they can reference `@adventures/<slug>/sessions/session-NNN.md` explicitly).
