# GM Engine — AI Gamemaster Framework for Antigravity

> [!IMPORTANT]
> ## **GOOGLE ToS COMPLIANT — READ BEFORE USING**
>
> **THIS PROJECT IS DESIGNED TO FOLLOW GOOGLE'S TERMS OF SERVICE.**
> - **ALLOWED CONTENT:** *Game of Thrones* / *The Sopranos* / TV-level drama, intrigue, moral complexity, and dark themes are fine.
> - **DO NOT USE FOR NSFW.**
> - **THERE ARE NO JAILBREAKS IN THIS SYSTEM.**

A generic, multi-adventure interactive fiction and tabletop RPG framework built for **Google Antigravity** (Desktop, IDE, CLI, and mobile Remote Control).

Instead of stuffing everything into a single giant chat prompt, **GM Engine** splits responsibilities cleanly between **deterministic Python scripts** (RNG, state deltas, lorebook/NPC trigger matching, and per-install config) and **Antigravity rules/skills** (novel-grade prose, NPC acting, pacing, and unbiased refereeing).

---

## Key Features

- **Unbiased Referee & Real Stakes:** Setbacks, failure, capture, and character death are all valid outcomes. Reasonable player story pitches can be accepted; reality-breaking wish fulfillment gets pushed back on.
- **Genre-Faithful Tone:** Calibrates lethality and stakes to each adventure (`Slice of Life` stays cozy; `Grimdark` or `Survival Horror` plays rough)—never forces one fixed mood onto every run.
- **Wild Mashup Setup + Confirmation Gate:** Independently rolls `genre`, `era`, `locale`, `person_skills`, `social_standing`, `person_morality`, `group_morality`, `group_tie`, and `personal_flaw` using `secrets.SystemRandom()`, lets you tweak or reroll any field first, and then builds the world and Scene 1.
- **Zero-Tool Dialogue Turns (`PreInvocation` Hook):** Tracks SHA-256 hashes per conversation so only *changed* campaign files (`state.json`, `world.md`, `character.md`, `plot/goals.md`, `secrets.md`, `custom.md`, latest `sessions/session-*.md`) and keyword-matched `lore/*.md` / `npcs/npc-*.md` dossiers are injected—no wasted tool calls on pure dialogue.
- **GM-Eyes-Only Secrets (`secrets.md`):** Hidden plots and ticking clocks stay on disk and out of prose until in-world investigation or events uncover them.
- **Grounded `d20` Skill Checks (`gm.py check`):** Computes modifiers automatically from `person_skills` (`+5` OP, `+3` specialized, `+1` above average, `-1` below average, `-3` useless, `0` untrained) and grades margin of success/failure while keeping NPC reactions realistic (low persuasion rolls don't make NPCs deaf to strong logic).
- **Anti-Slop NPC Generation & Craft Rules:** Progressive-disclosure `npc-gen` skill with a 5-name rule (`#5` picked), hard-banned generic AI names (`Elara`, `Lily`, `Seraphina`, etc.), cultural voice/visuals, and strict anti-AI-slop prose rules.
- **In-World HTML Props (`in-world-ui` + `generative_ui`):** Renders compact inline phone/SMS threads, terminals, letters, and HUDs using each NPC's assigned accent `color`.
- **Clean Git Sharing:** Personal saves (`adventures/`) and personal overrides (`generic-character.md`, `generic-world.md`, `seed-overrides.json`) are gitignored and bootstrapped from `templates/overrides/` on fresh clones.

---

## Architecture: Scripts vs. AI

| Responsibility | Handled By | Why |
| :--- | :--- | :--- |
| Adventure scaffolding, active pointer, guide | `engine/gm.py` | Zero-token directory setup & template copying |
| Dice rolls, `d20` checks, random setup seeds | `engine/gm.py` | True `SystemRandom` instead of LLM number/hero bias |
| Welcome card, state-delta sync, lore/NPC matching | `engine/gm.py` + `.agents/hooks.json` | Zero-token `user_markdown` card on Turn 1; injects changed files, `sceneNpcs`, & keyword hits on `PreInvocation` |
| Narrative prose, NPC voices, pacing, worldgen | Gemini (`GEMINI.md` + `.agents/skills/`) | Creative writing & referee judgment |

---

## Quickstart

### Prerequisites
- **[Google Antigravity](https://antigravity.google)** (Desktop, IDE, or `agy` CLI)
- **Python 3.10+** (standard library only—no `pip install` needed)

### 1. Clone & Run Setup
```bash
git clone <your-repo-url> gm-engine
cd gm-engine
```

- **Windows:** Double-click `setup.bat` (or run `setup.bat` in a terminal)
- **macOS / Linux:**
  ```bash
  chmod +x setup.sh
  ./setup.sh
  ```

The setup script verifies Python 3.10+ (offering/running an install via `winget`, `brew`, `apt`, `dnf`, `pacman`, `zypper`, or `apk` if missing), compile-checks `engine/gm.py`, creates your blank local override files from `templates/overrides/`, and prints the quickstart guide.

### 2. Open in Antigravity
1. Open the `gm-engine` folder as your **active workspace / project** in Antigravity.
2. Start a new chat and type **`/new-adventure`** (or `"Start a new adventure"`).
   - *Tip:* On the first message of any new chat, a **"GM Engine Ready"** card appears showing active adventures, override status, and quick controls. To test without touching a campaign, start a chat with `OOC: test`.

---

## The Play Cycle

1. **Phase A — Blank Adventure & Proposal:**
   `/new-adventure` runs `python engine/gm.py new "<Title>" --seed` and displays the rolled `genre`, `era`, `locale`, skills, standing, morality, flaw, and inferred stakes (incorporating any `generic-character.md` / `generic-world.md` overrides). The GM **waits** for you to confirm, edit, or reroll specific fields (`gm.py reroll genre era`).
2. **Phase B — First Post:**
   Once confirmed, the GM populates `world.md`, `character.md`, `plot/goals.md`, `secrets.md`, `custom.md`, starter `npcs/npc-*.md` dossiers, and `lore/*.md` entries, flips `state.json` to `"active"`, and opens Scene 1 (explaining the world, your character's place in it, and the immediate opening situation).
3. **Phase C — Back-and-Forth Gameplay:**
   - Short prompts (e.g., `"I go to the bar and ask for job leads"`) are expanded into action, character-accurate internal monologue, and spoken dialogue without hijacking major decisions.
   - Start any message with **`OOC:`** or **`((`** to pause in-game prose and talk out-of-character only.
   - Uncertain or contested actions run `python engine/gm.py check <dc> --skill <Domain>`.
4. **Phase D — Session Handoff:**
   Run **`/session-recap`** when a chat gets long to save `adventures/<slug>/sessions/session-NNN.md`. Opening a brand-new conversation automatically reloads `world.md`, `character.md`, `state.json`, `plot/goals.md`, `secrets.md`, `custom.md`, `sceneNpcs`, and the latest session recap on Turn 1.

---

## Customization (Per-Install & Gitignored)

Edit these local root files to customize your setup without modifying tracked repo files:

- **`generic-character.md`** — Standing character rules applied to every new adventure regardless of what was rolled (leave blank to disable).
- **`generic-world.md`** — Standing world/population rules applied to every new adventure regardless of what was rolled (leave blank to disable).
- **`seed-overrides.json`** — Add, remove, or replace options in any random setup table (`genre`, `era`, `locale`, `person_skills`, `social_standing`, `person_morality`, `group_morality`, `group_tie`, `personal_flaw`):
  ```json
  {
    "genre": {
      "add": ["Cozy Mystery"],
      "remove": ["Romance"]
    }
  }
  ```
  Or manage it via CLI:
  ```bash
  python engine/gm.py tables show genre
  python engine/gm.py tables remove genre Romance
  python engine/gm.py tables add genre "Cozy Mystery"
  ```
- **`GEMINI.md`** — Core GM rules, prose craft, banned AI-slop tropes, skill checks, and 3-act plot guidance.

---

## Playing on Mobile (Android / iOS)

Antigravity runs locally on your desktop workspace, and you can play from your phone on the go using **Antigravity Remote Control**:
1. Keep your PC on (enable **Keep computer awake** in Antigravity App Settings if needed) with `gm-engine` open.
2. Enable **Enable Remote Control** under **Settings → Application** (or `/remote-control` in `agy` CLI).
3. Open **`https://antigravity.google.com`** on your phone, sign in with the same Google account, select your PC, and **Add to Home Screen** as a PWA.

---

## Directory Layout

```text
gm-engine/
├── GEMINI.md                     # Core GM rules, prose craft, plot guidance, play cycle
├── README.md                     # Project documentation
├── setup.bat / setup.sh          # Cross-platform Python 3.10+ check/install & bootstrap
├── generic-character.md          # Local (gitignored) standing character overrides
├── generic-world.md              # Local (gitignored) standing world overrides
├── seed-overrides.json           # Local (gitignored) per-install seed table overrides
├── engine/
│   └── gm.py                     # Deterministic CLI + PreInvocation hook
├── templates/
│   ├── adventure/                # Blank starter template copied per adventure
│   │   ├── state.json            # Structured state, turn, clock, sceneNpcs, setup
│   │   ├── world.md              # Genre, era, locale, stakes, factions
│   │   ├── character.md          # Protagonist identity, morality, flaw, skills
│   │   ├── custom.md             # Story-specific trackers (rations, debt, fuel, etc.)
│   │   ├── secrets.md            # GM-eyes-only hidden threads & ticking clocks
│   │   ├── plot/goals.md         # Current act, verbatim Main Goal, & curated threads
│   │   ├── npcs/                 # npc-<name>.md dossiers (auto-loaded by trigger/sceneNpcs)
│   │   ├── lore/                 # World lore entries (auto-loaded by trigger keywords)
│   │   └── sessions/             # session-NNN.md handoff recaps
│   └── overrides/                # Blank default override files copied on fresh clones
├── adventures/                   # Local (gitignored) saved campaigns
└── .agents/
    ├── hooks.json                # PreInvocation hook entrypoint
    └── skills/
        ├── in-world-ui/SKILL.md  # Inline HTML props (phone screens, terminals, HUDs)
        ├── new-adventure/SKILL.md
        ├── npc-gen/SKILL.md      # 5-name rule, banned AI names, culture & full visuals
        └── session-recap/SKILL.md
```

---

## CLI Reference (`engine/gm.py`)

```bash
python engine/gm.py guide                       # Print quickstart & file reference
python engine/gm.py new "Neon Harbor" --seed    # Create adventure + roll setup fields
python engine/gm.py list                        # List adventures (* = active)
python engine/gm.py use neon-harbor             # Switch active adventure
python engine/gm.py status                      # Show active adventure state & counts
python engine/gm.py seed [fields...]            # Preview random setup roll without saving
python engine/gm.py reroll [fields...]          # Reroll specific fields on active adventure
python engine/gm.py tables [show|add|remove]    # View or edit seed-overrides.json
python engine/gm.py check 15 --skill Charisma   # Roll d20 check with automatic modifier & margin
python engine/gm.py roll 2d6+1                  # Roll custom dice (NdM+K, adv, dis)
python engine/gm.py lore "Blackbriar dock"      # Test trigger matching against lore & NPCs
python engine/gm.py lore-add "Blackbriar" --category faction --triggers "blackbriar,syndicate"
python engine/gm.py npc-add "Bramwell Holt" --role "Chandler" --disposition Guarded --triggers "bramwell,holt"
python engine/gm.py state set status=active location="Dock 7" clock.phase=Night
```
