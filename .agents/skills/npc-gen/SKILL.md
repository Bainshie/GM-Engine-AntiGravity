---
name: npc-gen
description: >-
  Use this skill whenever introducing any new, undefined named or recurring NPC
  into the story, to generate their grounded identity, visuals, voice, goals,
  and `npcs/npc-<name>.md` dossier before narrating them.
---

# NPC Generation Protocol

**Trigger:** Introducing any new, undefined named or recurring NPC (do not use for nameless background extras unless they step into speaking/recurring focus).

## 1. Naming (Anti-Slop Rule)
1. Brainstorm **5** setting- and culture-appropriate names silently (do not list all 5 in story prose).
2. **Select the 5th name** (forces you past top-probability generic defaults).
3. **Banned Names:** Never use `Elara`, `Lily`, `Seraphina`, or overused generic fantasy/AI-slop names (`Lyra`, `Kael`, `Aria`, `Elena`, `Vance`, `Thorne`, `Dorian`, `Mara`, `Kaelen`, `Vaelen`, `Alaric`).

## 2. Identity & Cultural Grounding
- **Race / Origin:** Pick a race, species, or regional background that fits the active adventure's `world.md` (`genre × era × locale`).
- **Accent, Slang & Cultural Beliefs:** Link their speech cadence, idioms/slang, superstitions, etiquette, and worldview directly to that origin and social class.
- **Goals & Motives:** Define what they want *today* and what drives them long-term (remember Plot Guidance: non-rational human motives—pride, fear, greed, loyalty, grudges, bad info).
- **Unique Dialogue:** Give them a distinct verbal fingerprint (sentence length, what they avoid saying, pet phrases, tone under stress).

## 3. Visuals (Full Dossier, Selective Prose)
Define every field in their dossier file:
- **Skin:** Tone, weathering, texture, marks.
- **Eyes:** Shape and color.
- **Hair:** Style and color (or headwear/baldness).
- **Physical Flaws:** Real imperfections—crooked nose, burn scar, limp, ink-stained fingers, tired posture, missing tooth.
- **Build:** Height, frame, muscle/weight distribution.
- **Detailed Clothing:** Practical, setting-accurate garments showing wear, rank, and climate.
- **Accessories:** Everyday gear, jewelry, tools, talismans, or telltale props.

> **Prose Rule:** Record all details in `npcs/npc-<name>.md`, then weave only 2–4 telling sensory details into the scene prose (no stat-sheet info-dumps or verb salad). Never re-describe them on later encounters unless something changes.

## 4. Persist the Dossier
Create `adventures/<slug>/npcs/npc-<name>.md` via `python engine/gm.py npc-add "<Name>" --role "<Role>" --disposition "<Disposition>" --triggers "<name,aliases>"` (auto-assigns a distinct UI `color` for in-world messaging/dossier widgets unless you pass `--color`) and fill in the generated fields with `write_file` / `edit_file`.
