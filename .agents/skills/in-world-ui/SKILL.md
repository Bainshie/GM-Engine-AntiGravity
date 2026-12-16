---
name: in-world-ui
description: >-
  Use this skill (alongside the built-in `generative_ui` skill) when an in-game
  scene genuinely features a screen, text/chat thread, terminal, wanted poster,
  letter, map, tavern menu, or HUD that benefits from an inline HTML prop.
---

# In-World UI Props

**When to Use:** Only when the story naturally puts a **visual artifact or screen** in front of the protagonist—such as a phone screen, SMS/group chat thread, terminal readout, security camera log, ship/mech HUD, handwritten letter, receipt, dossier, wanted poster, tavern board, or when the player asks for a character/status sheet. Never generate HTML widgets for ordinary narrative/dialogue turns.

## Rules

1. **Read `generative_ui` First:** Always follow Antigravity's built-in `generative_ui` skill rules (save `.html` in the conversation's artifact directory with `ArtifactMetadata` `UserFacing: true, RequestFeedback: false`, load `https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js`, use semantic CSS variables `--foreground`, `--card`, `--card-border`, `--accent`, etc., and embed via `<agent-embed src="file:///.../prop.html"></agent-embed>`).
2. **Use Each NPC's Assigned Color:** When rendering chat bubbles, message headers, badges, or speaker tags, use the `color` from each NPC's `npcs/npc-<name>.md` frontmatter (e.g., `sky`, `amber`, `emerald`, `rose`, `violet`, `teal`, `orange`, `indigo`) so characters stay visually distinct and consistent across props.
3. **Mobile-First & Compact (`<= 450px` tall):** Keep inline embeds compact and legible at `~360px` width (no horizontal overflow, no nested scroll boxes). If a player asks for a full campaign/character dashboard, make it a standalone artifact instead of an inline `<agent-embed>`.
4. **No Redundant Prose:** Show the actual screen/document/messages inside the prop rather than repeating the surrounding narration.
