---
name: new-adventure
description: >-
  Use this skill when the user wants to start or scaffold a new blank RPG/RP
  adventure, roll a randomized character/morality seed, or switch to a new campaign.
---

# New Adventure Setup

1. Pick a crisp working title (if the user didn't name one, generate one or use a working title and let them rename it during confirmation).
2. Run the deterministic scaffold + seed command (rolls `genre`, `era`, `locale`, `person_skills`, `social_standing`, `person_morality`, `group_morality` [the town, nation, social circle, or organization they start in], `group_tie`, `personal_flaw`, and inferred `stakes`):
   ```powershell
   python engine/gm.py new "<Title>" --seed
   ```
3. If `generic-character.md` or `generic-world.md` contain non-blank standing overrides (`gm.py new` returns them if set), apply them on top of the rolled setup. If the user already specified overrides (e.g., a genre or skill profile), apply them via `python engine/gm.py state set setup.<field>="<value>"` or reroll individual fields via `python engine/gm.py reroll <field ...>`.
4. Present the **proposed initial fields** clearly—and if `genre × era × locale` is a wild mashup, lean into an inventive fusion pitch rather than normalizing it away. **Stop and ask the user to confirm**, tweak/reroll specific fields, or add extra specifications. Do **not** start the story yet.
5. If the user edits or rerolls fields without confirming yet, update `state.json` and confirm again.
6. Once the user confirms, execute **Phase B**:
   - Write `adventures/<slug>/world.md` and `adventures/<slug>/character.md`.
   - Populate `adventures/<slug>/plot/goals.md`, `adventures/<slug>/secrets.md` (GM-eyes-only), and `adventures/<slug>/custom.md`.
   - Create starter `adventures/<slug>/npcs/npc-<name>.md` dossiers (following the `npc-gen` skill) and 2–4 concise lore files in `adventures/<slug>/lore/` with `triggers: [...]`.
   - Set `adventures/<slug>/state.json` to `status: "active"` with starting `location`, `protagonist`, and `factions`.
   - Write the **First Post**: explain the world, establish the character's place in it, and drop into an immediate initial setting for the player to respond to (without revealing `secrets.md`).
