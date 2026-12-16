#!/usr/bin/env python3
"""Deterministic GM Engine helper CLI and Antigravity PreInvocation hook."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import secrets
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ADVENTURES_DIR = ROOT / "adventures"
TEMPLATE_DIR = ROOT / "templates" / "adventure"
OVERRIDE_TEMPLATE_DIR = ROOT / "templates" / "overrides"
ACTIVE_FILE = ROOT / ".active_adventure"
CACHE_DIR = ROOT / ".engine_cache"
HOOK_STATE_FILE = CACHE_DIR / "hook_state.json"

OVERRIDE_FILES: tuple[tuple[str, str, str], ...] = (
    ("genericCharacter", "generic-character.md", "STANDING CHARACTER OVERRIDES"),
    ("genericWorld", "generic-world.md", "STANDING WORLD OVERRIDES"),
)
SEED_OVERRIDES_FILENAME = "seed-overrides.json"
SEED_OVERRIDES_FILE = ROOT / SEED_OVERRIDES_FILENAME

RNG = secrets.SystemRandom()

SEED_TABLES: dict[str, list[str]] = {
    "genre": [
        "High Fantasy", "Low Fantasy", "Sword & Sorcery", "Dark Fantasy", "Grimdark",
        "Urban Fantasy", "Gaslamp Fantasy", "Science Fantasy", "Isekai / Portal Fantasy",
        "Progression / LitRPG", "Hard Sci-Fi", "Soft Sci-Fi", "Cyberpunk", "Biopunk",
        "Steampunk", "Dieselpunk", "Atompunk", "Solarpunk", "Post-Apocalyptic",
        "Space Opera", "Western", "Weird West", "Swashbuckling / Pirate", "Mystery",
        "Noir", "Crime / Heist", "Political Intrigue", "Espionage", "Horror",
        "Cosmic Horror", "Psychological Horror", "Survival Horror", "Folk Horror",
        "Thriller", "Action-Adventure", "Military / War", "Romance",
        "Historical Fiction", "Alternate History", "Comedy", "Slice of Life",
        "Martial Arts", "Mecha", "Superhero",
    ],
    "era": [
        "Prehistoric", "Ancient", "Classical", "Medieval", "Renaissance", "Age of Sail",
        "Industrial Revolution", "Victorian", "World War I", "Interwar",
        "World War II", "Cold War", "Modern Day", "Near Future", "Far Future",
        "Post-Apocalyptic Era",
    ],
    "locale": [
        "Standard / Grounded for Era", "Major City / Metropolis", "Small Town / Suburb",
        "Rural / Wilderness", "Isolated Outpost / Frontier", "Academy / Guildhall",
        "Prison / Penal Colony", "Underwater City", "Floating Islands / Sky City",
        "Underground Civilization", "Desert World", "Frozen World", "Jungle World",
        "Volcanic World", "Lost Continent", "Artificial World", "Space Station",
        "Generation Ship", "Colony Frontier", "Ringworld", "Dyson Sphere",
        "Parallel Dimension", "Pocket Dimension", "Dream World", "Underworld / Afterlife",
    ],
    "person_skills": [
        "Strength", "Agility", "Intelligence", "Charisma", "Dexterity", "Constitution",
        "Below Average at Everything", "Above average at everything",
        "Overpowered anime main character energy", "Absolutely useless at everything",
    ],
    "social_standing": ["Low", "Medium", "High", "Leadership"],
    "person_morality": ["Heroic", "Good", "Neutral", "Selfish", "Villainous", "Chaotic"],
    "group_morality": ["Heroic", "Good", "Neutral", "Selfish", "Villainous", "Chaotic"],
    "group_tie": [
        "Respected / Well-Integrated",
        "Ordinary Local / Rank-and-File",
        "Rising / Ambitious Insider",
        "Reluctant / Indebted Participant",
        "Outsider / Marginalized Fringe",
        "Estranged / Looking for the Exit",
    ],
    "personal_flaw": [
        "Nothing",
        "Stubborn pride — hates backing down once challenged",
        "Tunnel-vision curiosity — pokes at things better left alone",
        "Impulsive under sudden pressure",
        "Misplaced loyalty — sticks their neck out for the wrong people",
        "Guarded / cynical — assumes favors hide strings",
        "Overconfident — underestimates cautious opponents",
    ],
}

LOW_STAKES_GENRES = {"Slice of Life", "Comedy", "Romance"}
HIGH_STAKES_GENRES = {"Grimdark", "Dark Fantasy", "Horror", "Cosmic Horror", "Psychological Horror", "Survival Horror", "Folk Horror", "Post-Apocalyptic"}


def infer_stakes_for_genre(genre: str) -> str:
    if genre in LOW_STAKES_GENRES:
        return "Low-Lethality / Everyday Stakes (setbacks, social fallout, resource pressure)"
    if genre in HIGH_STAKES_GENRES:
        return "High-Lethality / Brutal (severe injury, ruin, and death are active threats)"
    return "Balanced / Real Stakes (serious consequences, defeat, and death if earned)"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or f"adventure-{secrets.token_hex(3)}"


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def get_active_slug() -> str | None:
    if not ACTIVE_FILE.exists():
        return None
    slug = ACTIVE_FILE.read_text(encoding="utf-8").strip()
    if not slug or not (ADVENTURES_DIR / slug).is_dir():
        return None
    return slug


def require_active_adventure() -> tuple[str, Path]:
    slug = get_active_slug()
    if not slug:
        raise SystemExit("No active adventure. Run `python engine/gm.py new \"Title\"` or `use <slug>` first.")
    return slug, ADVENTURES_DIR / slug


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse minimal YAML frontmatter (key: value and bracket lists)."""
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", text, flags=re.DOTALL)
    if not match:
        return {}, text
    raw_meta, body = match.group(1), match.group(2)
    meta: dict[str, Any] = {}
    for line in raw_meta.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            items = [item.strip().strip("\"'") for item in val[1:-1].split(",") if item.strip()]
            meta[key] = items
        else:
            meta[key] = val.strip("\"'")
    return meta, body.strip()


def build_triggered_entry(kind: str, file_path: Path, matched_terms: list[str], raw: str | None = None) -> dict[str, Any]:
    text = raw if raw is not None else file_path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(text)
    entry: dict[str, Any] = {
        "kind": kind,
        "file": f"{'npcs' if kind == 'npc' else 'lore'}/{file_path.name}",
        "title": meta.get("name") or meta.get("title") or file_path.stem,
        "category": meta.get("role") if kind == "npc" else meta.get("category", "lore"),
        "matched": matched_terms,
        "content": body,
        "hash": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
    }
    if kind == "npc":
        if meta.get("disposition"):
            entry["disposition"] = meta["disposition"]
        if meta.get("color"):
            entry["color"] = meta["color"]
    return entry


def match_triggered_entries(adv_dir: Path, query_text: str) -> list[dict[str, Any]]:
    """Match trigger keywords in `lore/*.md` and `npcs/npc-*.md` against `query_text`."""
    if not query_text.strip():
        return []
    haystack = query_text.lower()
    matches: list[dict[str, Any]] = []
    sources: list[tuple[str, Path]] = []
    lore_dir = adv_dir / "lore"
    if lore_dir.is_dir():
        sources.extend(("lore", p) for p in sorted(lore_dir.glob("*.md")))
    npcs_dir = adv_dir / "npcs"
    if npcs_dir.is_dir():
        sources.extend(("npc", p) for p in sorted(npcs_dir.glob("npc-*.md")))

    for kind, file_path in sources:
        if file_path.name.startswith("_"):
            continue
        raw = file_path.read_text(encoding="utf-8")
        meta, _ = parse_frontmatter(raw)
        triggers = meta.get("triggers", [])
        if isinstance(triggers, str):
            triggers = [t.strip() for t in triggers.split(",") if t.strip()]
        hit_terms = [
            term for term in triggers
            if term and re.search(rf"(?<!\w){re.escape(term.lower())}(?!\w)", haystack)
        ]
        if hit_terms:
            matches.append(build_triggered_entry(kind, file_path, hit_terms, raw=raw))
    return matches


def match_lore_entries(adv_dir: Path, query_text: str) -> list[dict[str, Any]]:
    return match_triggered_entries(adv_dir, query_text)


def ensure_override_files() -> None:
    """Copy blank override templates to repo root if missing (e.g. fresh clone)."""
    for filename in [*(f for _, f, _ in OVERRIDE_FILES), SEED_OVERRIDES_FILENAME]:
        dest = ROOT / filename
        src = OVERRIDE_TEMPLATE_DIR / filename
        if not dest.exists() and src.is_file():
            shutil.copyfile(src, dest)


def get_effective_seed_tables() -> dict[str, list[str]]:
    """Return `SEED_TABLES` merged with per-install `seed-overrides.json`."""
    ensure_override_files()
    tables: dict[str, list[str]] = {k: list(v) for k, v in SEED_TABLES.items()}
    raw_overrides = read_json(SEED_OVERRIDES_FILE, {})
    if not isinstance(raw_overrides, dict):
        raise SystemExit(f"{SEED_OVERRIDES_FILENAME} must contain a JSON object.")

    for key, spec in raw_overrides.items():
        if key not in tables:
            raise SystemExit(f"Unknown seed table '{key}' in {SEED_OVERRIDES_FILENAME}. Valid: {', '.join(tables.keys())}")
        if not isinstance(spec, dict):
            raise SystemExit(f"Override for '{key}' in {SEED_OVERRIDES_FILENAME} must be an object with add/remove/replace.")
        if "replace" in spec:
            if not isinstance(spec["replace"], list):
                raise SystemExit(f"'{key}.replace' in {SEED_OVERRIDES_FILENAME} must be a list.")
            items = [str(x).strip() for x in spec["replace"] if str(x).strip()]
        else:
            items = list(tables[key])
            remove_set = {str(x).strip().lower() for x in spec.get("remove", []) if str(x).strip()}
            if remove_set:
                items = [item for item in items if item.lower() not in remove_set]
            existing_lower = {item.lower() for item in items}
            for extra in spec.get("add", []):
                val = str(extra).strip()
                if val and val.lower() not in existing_lower:
                    items.append(val)
                    existing_lower.add(val.lower())
        if not items:
            raise SystemExit(f"Seed table '{key}' is empty after applying {SEED_OVERRIDES_FILENAME}.")
        tables[key] = items
    return tables


def read_standing_overrides() -> list[tuple[str, str, str, str]]:
    """Return non-blank (json_key, filename, header, text) entries from root override files."""
    ensure_override_files()
    entries: list[tuple[str, str, str, str]] = []
    for json_key, filename, header in OVERRIDE_FILES:
        fpath = ROOT / filename
        if not fpath.is_file():
            continue
        cleaned = re.sub(r"<!--.*?-->", "", fpath.read_text(encoding="utf-8"), flags=re.DOTALL).strip()
        if cleaned:
            entries.append((json_key, filename, header, cleaned))
    return entries


def cmd_new(args: argparse.Namespace) -> int:
    if not TEMPLATE_DIR.is_dir():
        raise SystemExit(f"Template directory missing: {TEMPLATE_DIR}")
    slug = slugify(args.slug or args.title)
    dest = ADVENTURES_DIR / slug
    if dest.exists():
        raise SystemExit(f"Adventure '{slug}' already exists at {dest}")
    ADVENTURES_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copytree(TEMPLATE_DIR, dest)

    state_path = dest / "state.json"
    state = read_json(state_path, {})
    state["slug"] = slug
    state["title"] = args.title
    state["status"] = "uninitialized"
    state["createdAt"] = utc_now_iso()
    state["updatedAt"] = state["createdAt"]

    seed_data = roll_setup_fields() if args.seed else None
    if seed_data:
        state["setup"] = seed_data
    write_json(state_path, state)
    ACTIVE_FILE.write_text(slug + "\n", encoding="utf-8")

    output: dict[str, Any] = {"slug": slug, "title": args.title, "path": str(dest), "status": "uninitialized"}
    if seed_data:
        output["setup"] = seed_data
    for json_key, _, _, content in read_standing_overrides():
        output[json_key] = content
    print(json.dumps(output, indent=2))
    return 0


def cmd_list(_: argparse.Namespace) -> int:
    active = get_active_slug()
    if not ADVENTURES_DIR.is_dir():
        print("No adventures created yet.")
        return 0
    rows = []
    for entry in sorted(ADVENTURES_DIR.iterdir()):
        if not entry.is_dir():
            continue
        state = read_json(entry / "state.json", {})
        marker = "*" if entry.name == active else " "
        title = state.get("title", entry.name)
        status = state.get("status", "unknown")
        turn = state.get("turn", 0)
        rows.append(f"{marker} {entry.name}  ({title} | {status} | turn {turn})")
    print("\n".join(rows) if rows else "No adventures created yet.")
    return 0


def cmd_use(args: argparse.Namespace) -> int:
    dest = ADVENTURES_DIR / args.slug
    if not dest.is_dir():
        raise SystemExit(f"Adventure not found: {args.slug}")
    ACTIVE_FILE.write_text(args.slug + "\n", encoding="utf-8")
    print(json.dumps({"active": args.slug, "path": str(dest)}))
    return 0


def cmd_status(_: argparse.Namespace) -> int:
    slug, adv_dir = require_active_adventure()
    state = read_json(adv_dir / "state.json", {})
    lore_count = len([p for p in (adv_dir / "lore").glob("*.md") if not p.name.startswith("_")]) if (adv_dir / "lore").is_dir() else 0
    npc_count = len([p for p in (adv_dir / "npcs").glob("npc-*.md") if not p.name.startswith("_")]) if (adv_dir / "npcs").is_dir() else 0
    session_count = len(list((adv_dir / "sessions").glob("*.md"))) if (adv_dir / "sessions").is_dir() else 0
    print(json.dumps({
        "activeSlug": slug,
        "loreEntries": lore_count,
        "npcEntries": npc_count,
        "sessions": session_count,
        "state": state,
    }, indent=2))
    return 0


def roll_dice(expr: str) -> dict[str, Any]:
    cleaned = expr.strip().lower().replace(" ", "")
    adv_match = re.fullmatch(r"(adv|dis)([+-]\d+)?", cleaned)
    if adv_match:
        mode = adv_match.group(1)
        mod = int(adv_match.group(2) or 0)
        rolls = [RNG.randint(1, 20), RNG.randint(1, 20)]
        chosen = max(rolls) if mode == "adv" else min(rolls)
        return {"expr": expr, "mode": mode, "rolls": rolls, "chosen": chosen, "modifier": mod, "total": chosen + mod}

    dice_match = re.fullmatch(r"(\d*)d(\d+)([+-]\d+)?", cleaned)
    if not dice_match:
        raise SystemExit(f"Invalid dice expression '{expr}'. Examples: 1d20+3, 2d6, d100, adv+2, dis-1")
    count = int(dice_match.group(1) or 1)
    sides = int(dice_match.group(2))
    mod = int(dice_match.group(3) or 0)
    if not (1 <= count <= 100 and 2 <= sides <= 10000):
        raise SystemExit("Dice count must be 1..100 and sides must be 2..10000.")
    rolls = [RNG.randint(1, sides) for _ in range(count)]
    return {"expr": expr, "rolls": rolls, "modifier": mod, "total": sum(rolls) + mod}


SKILL_ALIASES: dict[str, str] = {
    "str": "strength",
    "agi": "agility",
    "int": "intelligence",
    "cha": "charisma",
    "dex": "dexterity",
    "con": "constitution",
}


def resolve_skill_modifier(person_skills: str, check_skill: str | None) -> tuple[int, str]:
    """Compute d20 modifier from `setup.person_skills` and requested check domain."""
    profile = person_skills.strip().lower()
    if not profile:
        return 0, "no skill profile"
    if "overpowered" in profile:
        return 5, f"OP profile ({person_skills})"
    if "above average" in profile:
        return 1, f"above average ({person_skills})"
    if "useless" in profile:
        return -3, f"useless at everything ({person_skills})"
    if "below average" in profile:
        return -1, f"below average ({person_skills})"
    normalized_check = (check_skill or "").strip().lower()
    normalized_check = SKILL_ALIASES.get(normalized_check, normalized_check)
    if normalized_check and normalized_check == profile:
        return 3, f"proficient in {person_skills}"
    return 0, f"untrained in {check_skill or 'general'} (profile: {person_skills})"


def classify_check_margin(margin: int, natural_roll: int) -> tuple[bool, str]:
    success = margin >= 0
    if success:
        if margin >= 10 or natural_roll == 20:
            return True, "Resounding Success"
        if margin >= 5:
            return True, "Strong Success"
        return True, "Narrow Success"
    if margin <= -10 or natural_roll == 1:
        return False, "Catastrophic Failure"
    if margin <= -5:
        return False, "Hard Failure"
    return False, "Narrow Failure"


def cmd_check(args: argparse.Namespace) -> int:
    profile = ""
    if args.actor == "player":
        slug = get_active_slug()
        if slug:
            state = read_json(ADVENTURES_DIR / slug / "state.json", {})
            setup = state.get("setup") if isinstance(state, dict) else None
            if isinstance(setup, dict):
                profile = str(setup.get("person_skills") or "")

    skill_mod, mod_reason = (0, "NPC / explicit modifier only") if args.actor == "npc" else resolve_skill_modifier(profile, args.skill)
    total_mod = skill_mod + args.mod

    if args.mode in ("adv", "dis"):
        rolls = [RNG.randint(1, 20), RNG.randint(1, 20)]
        natural = max(rolls) if args.mode == "adv" else min(rolls)
    else:
        rolls = [RNG.randint(1, 20)]
        natural = rolls[0]

    total = natural + total_mod
    margin = total - args.dc
    success, outcome = classify_check_margin(margin, natural)
    print(json.dumps({
        "actor": args.actor,
        "skill": args.skill,
        "mode": args.mode,
        "dc": args.dc,
        "rolls": rolls,
        "natural": natural,
        "skillMod": skill_mod,
        "extraMod": args.mod,
        "totalMod": total_mod,
        "modReason": mod_reason,
        "total": total,
        "margin": margin,
        "success": success,
        "outcome": outcome,
    }, indent=2))
    return 0


def cmd_roll(args: argparse.Namespace) -> int:
    print(json.dumps(roll_dice(args.expr)))
    return 0


def roll_setup_fields(fields: list[str] | None = None) -> dict[str, Any]:
    tables = get_effective_seed_tables()
    keys = fields or list(tables.keys())
    unknown = [k for k in keys if k not in tables]
    if unknown:
        raise SystemExit(f"Unknown seed field(s): {', '.join(unknown)}. Valid: {', '.join(tables.keys())}")
    rolled: dict[str, Any] = {key: RNG.choice(tables[key]) for key in keys}
    if "genre" in rolled:
        rolled["stakes"] = infer_stakes_for_genre(rolled["genre"])
    return rolled


def cmd_tables(args: argparse.Namespace) -> int:
    ensure_override_files()
    if args.action == "show":
        tables = get_effective_seed_tables()
        if args.field:
            if args.field not in tables:
                raise SystemExit(f"Unknown field '{args.field}'. Valid: {', '.join(tables.keys())}")
            print(json.dumps({args.field: tables[args.field]}, indent=2))
        else:
            print(json.dumps(tables, indent=2))
        return 0

    if not args.field or args.field not in SEED_TABLES:
        raise SystemExit(f"Specify a valid field ({', '.join(SEED_TABLES.keys())}).")
    if not args.values:
        raise SystemExit("Provide at least one option value.")

    overrides = read_json(SEED_OVERRIDES_FILE, {})
    if not isinstance(overrides, dict):
        overrides = {}
    spec = overrides.setdefault(args.field, {"add": [], "remove": []})
    add_list: list[str] = list(spec.get("add", []))
    rem_list: list[str] = list(spec.get("remove", []))

    defaults_lower = {x.lower() for x in SEED_TABLES[args.field]}
    for val in args.values:
        clean = val.strip()
        if not clean:
            continue
        if args.action == "add":
            rem_list = [x for x in rem_list if x.lower() != clean.lower()]
            if clean.lower() not in defaults_lower and all(x.lower() != clean.lower() for x in add_list):
                add_list.append(clean)
        elif args.action == "remove":
            add_list = [x for x in add_list if x.lower() != clean.lower()]
            if clean.lower() in defaults_lower and all(x.lower() != clean.lower() for x in rem_list):
                rem_list.append(clean)

    spec["add"] = add_list
    spec["remove"] = rem_list
    write_json(SEED_OVERRIDES_FILE, overrides)
    effective = get_effective_seed_tables()[args.field]
    print(json.dumps({"field": args.field, "override": spec, "effectiveCount": len(effective)}, indent=2))
    return 0


def cmd_seed(args: argparse.Namespace) -> int:
    fields = args.fields if args.fields else None
    print(json.dumps(roll_setup_fields(fields), indent=2))
    return 0


def cmd_reroll(args: argparse.Namespace) -> int:
    _, adv_dir = require_active_adventure()
    state_path = adv_dir / "state.json"
    state = read_json(state_path, {})
    setup = state.get("setup") if isinstance(state.get("setup"), dict) else {}
    fields = args.fields if args.fields else None
    rolled = roll_setup_fields(fields)
    setup.update(rolled)
    state["setup"] = setup
    state["updatedAt"] = utc_now_iso()
    write_json(state_path, state)
    print(json.dumps({"rerolled": rolled, "setup": setup}, indent=2))
    return 0


def cmd_lore(args: argparse.Namespace) -> int:
    _, adv_dir = require_active_adventure()
    matches = match_lore_entries(adv_dir, args.query)
    print(json.dumps(matches, indent=2))
    return 0


def cmd_lore_add(args: argparse.Namespace) -> int:
    _, adv_dir = require_active_adventure()
    lore_dir = adv_dir / "lore"
    lore_dir.mkdir(parents=True, exist_ok=True)
    slug = slugify(args.title)
    target = lore_dir / f"{slug}.md"
    triggers = [t.strip() for t in (args.triggers or args.title).split(",") if t.strip()]
    trigger_list = ", ".join(triggers)
    body = args.body or f"# {args.title}\n\nDetails go here.\n"
    content = (
        f"---\n"
        f"title: {args.title}\n"
        f"category: {args.category}\n"
        f"triggers: [{trigger_list}]\n"
        f"---\n\n"
        f"{body.rstrip()}\n"
    )
    target.write_text(content, encoding="utf-8")
    print(json.dumps({"created": str(target), "triggers": triggers}))
    return 0


NPC_COLORS = ["sky", "amber", "emerald", "rose", "violet", "teal", "orange", "indigo"]


def assign_npc_color(name: str, npcs_dir: Path) -> str:
    """Pick a distinct readable UI accent color, cycling unused palette slots first."""
    used: set[str] = set()
    if npcs_dir.is_dir():
        for existing in npcs_dir.glob("npc-*.md"):
            if existing.name.startswith("_"):
                continue
            meta, _ = parse_frontmatter(existing.read_text(encoding="utf-8"))
            if meta.get("color"):
                used.add(str(meta["color"]).strip().lower())
    available = [c for c in NPC_COLORS if c not in used]
    if available:
        return available[0]
    digest = int(hashlib.sha256(name.encode("utf-8")).hexdigest(), 16)
    return NPC_COLORS[digest % len(NPC_COLORS)]


BANNED_NPC_NAMES = {
    "elara", "lily", "seraphina", "lyra", "kael", "aria", "elena",
    "vance", "thorne", "dorian", "kaelen", "vaelen", "alaric",
}


def cmd_npc_add(args: argparse.Namespace) -> int:
    name_tokens = set(re.findall(r"[a-z]+", args.name.lower()))
    banned_hits = sorted(name_tokens & BANNED_NPC_NAMES)
    if banned_hits and not args.allow_banned:
        raise SystemExit(
            f"Banned/generic AI-slop name '{', '.join(banned_hits)}' in '{args.name}'. "
            "Generate 5 setting-appropriate names and pick the 5th (or pass --allow-banned if player-requested)."
        )
    _, adv_dir = require_active_adventure()
    npcs_dir = adv_dir / "npcs"
    npcs_dir.mkdir(parents=True, exist_ok=True)
    slug = slugify(args.name)
    target = npcs_dir / f"npc-{slug}.md"
    color = args.color.strip().lower() if args.color else assign_npc_color(args.name, npcs_dir)
    triggers = [t.strip() for t in (args.triggers or args.name).split(",") if t.strip()]
    trigger_list = ", ".join(triggers)
    body = args.body or (
        f"# {args.name}\n\n"
        "## Identity & Culture\n"
        "- **Race / Origin:** \n"
        "- **Accent & Slang:** \n"
        "- **Cultural Beliefs & Worldview:** \n\n"
        "## Visuals\n"
        "- **Skin:** \n"
        "- **Eyes (Shape & Color):** \n"
        "- **Hair (Style & Color):** \n"
        "- **Physical Flaws:** \n"
        "- **Build:** \n"
        "- **Detailed Clothing:** \n"
        "- **Accessories:** \n\n"
        "## Voice & Unique Dialogue\n"
        "- **Speech Style / Verbal Ticks:** \n\n"
        "## Goals, Motives & Flaws\n"
        "- **Immediate Goal:** \n"
        "- **Long-Term Drive:** \n"
        "- **Personality & Flaws:** \n\n"
        "## Relationship to Protagonist\n- \n\n"
        "## Current Location & Status\n- \n"
    )
    content = (
        f"---\n"
        f"name: {args.name}\n"
        f"role: {args.role}\n"
        f"disposition: {args.disposition}\n"
        f"color: {color}\n"
        f"triggers: [{trigger_list}]\n"
        f"---\n\n"
        f"{body.rstrip()}\n"
    )
    target.write_text(content, encoding="utf-8")
    print(json.dumps({"created": str(target), "color": color, "triggers": triggers}))
    return 0


def deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for k, v in patch.items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            result[k] = deep_merge(result[k], v)
        else:
            result[k] = v
    return result


def parse_scalar_or_json(raw: str) -> Any:
    """Parse JSON primitives/objects if valid, otherwise return the plain string."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def set_dotted_key(target: dict[str, Any], dotted_key: str, value: Any) -> None:
    parts = [p for p in dotted_key.split(".") if p]
    if not parts:
        raise SystemExit(f"Invalid key: {dotted_key}")
    cursor = target
    for part in parts[:-1]:
        if not isinstance(cursor.get(part), dict):
            cursor[part] = {}
        cursor = cursor[part]
    cursor[parts[-1]] = value


def cmd_state(args: argparse.Namespace) -> int:
    _, adv_dir = require_active_adventure()
    state_path = adv_dir / "state.json"
    state = read_json(state_path, {})

    if args.action == "get":
        print(json.dumps(state, indent=2))
        return 0

    if args.action == "set":
        if not args.items:
            raise SystemExit("Provide at least one key=value pair, e.g. state set status=active turn=1")
        updated = dict(state)
        for item in args.items:
            if "=" not in item:
                raise SystemExit(f"Expected key=value, got: {item}")
            key, raw_val = item.split("=", 1)
            key = key.strip()
            parsed = parse_scalar_or_json(raw_val)
            if key == "sceneNpcs" and isinstance(parsed, str):
                inner = parsed.strip()
                if inner.startswith("[") and inner.endswith("]"):
                    inner = inner[1:-1]
                parsed = [part.strip().strip("\"'") for part in inner.split(",") if part.strip()]
            set_dotted_key(updated, key, parsed)
        updated["updatedAt"] = utc_now_iso()
        write_json(state_path, updated)
        print(json.dumps(updated, indent=2))
        return 0

    if args.action == "patch":
        raw_payload = args.items[0] if args.items else "-"
        if args.file:
            raw_payload = Path(args.file).read_text(encoding="utf-8")
        elif raw_payload == "-":
            raw_payload = sys.stdin.read()
        try:
            patch_obj = json.loads(raw_payload)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"Invalid JSON patch: {exc}") from exc
        if not isinstance(patch_obj, dict):
            raise SystemExit("Patch payload must be a JSON object.")
        merged = deep_merge(state, patch_obj)
        merged["updatedAt"] = utc_now_iso()
        write_json(state_path, merged)
        print(json.dumps(merged, indent=2))
        return 0

    raise SystemExit(f"Unknown state action: {args.action}")


def build_welcome_markdown() -> str:
    overrides = {key: content for key, _, _, content in read_standing_overrides()}
    char_status = "Configured (non-blank)" if "genericCharacter" in overrides else "Blank (edit `generic-character.md` to set defaults)"
    world_status = "Configured (non-blank)" if "genericWorld" in overrides else "Blank (edit `generic-world.md` to set defaults)"
    seed_cfg = read_json(SEED_OVERRIDES_FILE, {})
    seed_rules = sum(
        len(v.get("add", [])) + len(v.get("remove", [])) + (1 if "replace" in v else 0)
        for v in seed_cfg.values() if isinstance(v, dict)
    ) if isinstance(seed_cfg, dict) else 0
    seed_status = f"Customized ({seed_rules} rule{'s' if seed_rules != 1 else ''} active)" if seed_rules else "Default (edit `seed-overrides.json` to add/remove options)"

    active_slug = get_active_slug()
    adventures: list[str] = []
    if ADVENTURES_DIR.is_dir():
        for entry in sorted(ADVENTURES_DIR.iterdir()):
            if not entry.is_dir():
                continue
            st = read_json(entry / "state.json", {})
            title = st.get("title", entry.name)
            status = st.get("status", "unknown")
            turn = st.get("turn", 0)
            tag = " **(active)**" if entry.name == active_slug else ""
            adventures.append(f"- `{entry.name}` — {title} (`{status}`, turn {turn}){tag}")

    adv_block = "\n".join(adventures) if adventures else "- *None yet — say `Start a new adventure` or run `/new-adventure`.*"

    return "\n".join([
        "### GM Engine Ready",
        "",
        "**Adventures:**",
        adv_block,
        "",
        "**Standing Overrides** *(applied to every new adventure regardless of rolled setup)*:",
        f"- `generic-character.md`: {char_status}",
        f"- `generic-world.md`: {world_status}",
        f"- `seed-overrides.json`: {seed_status}",
        "",
        "**Quick Controls:**",
        "- `/new-adventure` (or *\"Start a new adventure\"*) — rolls `genre`, `era`, `locale`, skills, and morality for confirmation before Scene 1.",
        "- `OOC: ...` or `(( ...` — ask questions or adjust things without advancing the game.",
        "- `/session-recap` — save a handoff summary (`sessions/session-NNN.md`) before starting a fresh chat.",
        "- `python engine/gm.py use <slug>` — switch active adventure.",
    ])


def cmd_hook_session_start(_: argparse.Namespace) -> int:
    """Antigravity SessionStart hook: renders a zero-token quickstart & status card for the user."""
    _ = sys.stdin.read()
    result = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": "",
                    "metadata": {
                        "user_markdown": build_welcome_markdown(),
                    },
                }
            }
        ]
    }
    print(json.dumps(result))
    return 0


def cmd_hook_pre_invocation(_: argparse.Namespace) -> int:
    """Antigravity PreInvocation hook: injects state deltas and triggered lore once per turn."""
    raw_stdin = sys.stdin.read().strip()
    if not raw_stdin:
        print("{}")
        return 0
    try:
        payload = json.loads(raw_stdin)
    except json.JSONDecodeError:
        print("{}")
        return 0

    # Fire only once per user prompt (before the initial model call), never between tool rounds.
    if payload.get("invocationNum", 0) != 0:
        print("{}")
        return 0

    conv_id = str(payload.get("conversationId") or "default")
    user_input = str(payload.get("lastUserInput") or "")
    stripped_input = user_input.lstrip()
    is_ooc = stripped_input.lower().startswith("ooc:") or stripped_input.startswith("((")

    hook_cache = read_json(HOOK_STATE_FILE, {})
    if not isinstance(hook_cache, dict):
        hook_cache = {}
    conv_cache = hook_cache.setdefault(conv_id, {"stateHash": "", "fileHashes": {}, "loreHashes": {}})
    file_hashes: dict[str, str] = conv_cache.setdefault("fileHashes", {})

    blocks: list[str] = []
    inject_steps: list[dict[str, Any]] = []
    if not conv_cache.get("welcomeShown"):
        conv_cache["welcomeShown"] = True
        inject_steps.append({
            "systemMessage": {
                "systemMessage": "",
                "metadata": {
                    "user_markdown": build_welcome_markdown(),
                },
            }
        })

    if is_ooc:
        blocks.append(
            "[OOC TURN] The user sent an OOC (`OOC:` / `((`) message. "
            "Do NOT generate an in-game response, advance the story, or run scene prose. "
            "Respond ONLY to the OOC message."
        )

    for _, filename, header, content in read_standing_overrides():
        ohash = hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]
        key = f"override:{filename}"
        if file_hashes.get(key) != ohash:
            file_hashes[key] = ohash
            blocks.append(f"[{header}: {filename}]\n{content}")

    def emit_and_exit() -> int:
        if blocks:
            inject_steps.append({
                "systemMessage": {
                    "systemMessage": "\n\n".join(blocks),
                }
            })
        if not inject_steps:
            print("{}")
            return 0
        write_json(HOOK_STATE_FILE, hook_cache)
        print(json.dumps({"injectSteps": inject_steps, "terminationBehavior": ""}))
        return 0

    slug = get_active_slug()
    if not slug:
        return emit_and_exit()

    adv_dir = ADVENTURES_DIR / slug
    state_path = adv_dir / "state.json"
    state = read_json(state_path)
    if not isinstance(state, dict):
        return emit_and_exit()

    is_uninitialized = state.get("status") == "uninitialized"
    state_raw = json.dumps(state, sort_keys=True)
    state_hash = hashlib.sha256(state_raw.encode("utf-8")).hexdigest()[:16]
    if conv_cache.get("stateHash") != state_hash:
        conv_cache["stateHash"] = state_hash
        blocks.append(
            f"[ACTIVE ADVENTURE: {slug}]\n"
            f"State snapshot:\n```json\n{json.dumps(state, indent=2)}\n```"
        )
        if is_uninitialized and not is_ooc:
            blocks.append(
                "[SETUP / PHASE B REMINDER] This adventure is still `uninitialized`. "
                "If the user has not yet confirmed the proposed initial fields, revise/confirm them first. "
                f"Once confirmed, populate `adventures/{slug}/world.md`, `adventures/{slug}/character.md`, "
                f"`adventures/{slug}/plot/goals.md`, `adventures/{slug}/secrets.md`, `adventures/{slug}/custom.md`, "
                f"starter NPCs in `adventures/{slug}/npcs/npc-*.md`, starter lore in `adventures/{slug}/lore/`, "
                f"update `adventures/{slug}/state.json` to `\"status\": \"active\"`, and deliver the First Post "
                "(world, character's place in it, and initial setting)."
            )

    if not is_uninitialized:
        tracked_files: list[tuple[str, str]] = [
            ("world.md", f"[WORLD OVERVIEW: adventures/{slug}/world.md]"),
            ("character.md", f"[PROTAGONIST: adventures/{slug}/character.md]"),
            ("plot/goals.md", f"[ACTIVE PLOT GOALS: adventures/{slug}/plot/goals.md]"),
            ("secrets.md", f"[GM-EYES-ONLY SECRETS: adventures/{slug}/secrets.md — NEVER reveal or hint at these to the player unless in-world circumstances require it]"),
            ("custom.md", f"[CUSTOM TRACKERS: adventures/{slug}/custom.md]"),
        ]
        sessions_dir = adv_dir / "sessions"
        if sessions_dir.is_dir():
            session_files = sorted(p for p in sessions_dir.glob("*.md") if not p.name.startswith("_"))
            if session_files:
                latest_session = session_files[-1]
                tracked_files.append((
                    f"sessions/{latest_session.name}",
                    f"[LATEST SESSION RECAP: adventures/{slug}/sessions/{latest_session.name}]",
                ))

        for rel_path, header in tracked_files:
            fpath = adv_dir / rel_path
            if not fpath.is_file():
                continue
            content = fpath.read_text(encoding="utf-8").strip()
            if not content:
                continue
            fhash = hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]
            key = f"{slug}:{rel_path}"
            if file_hashes.get(key) != fhash:
                file_hashes[key] = fhash
                blocks.append(f"{header}\n{content}")

    if not is_ooc and not is_uninitialized:
        matched_entries = match_triggered_entries(adv_dir, user_input)
        matched_files = {entry["file"] for entry in matched_entries}

        # Also ensure NPCs currently present in the scene (`state.sceneNpcs`) are loaded even if not named in the prompt.
        scene_npcs = state.get("sceneNpcs") if isinstance(state.get("sceneNpcs"), list) else []
        for npc_ref in scene_npcs:
            npc_slug = slugify(str(npc_ref).removeprefix("npc-").removesuffix(".md"))
            npc_path = adv_dir / "npcs" / f"npc-{npc_slug}.md"
            rel_file = f"npcs/{npc_path.name}"
            if npc_path.is_file() and rel_file not in matched_files:
                matched_entries.append(build_triggered_entry("npc", npc_path, ["sceneNpcs"]))
                matched_files.add(rel_file)

        seen_lore: dict[str, str] = conv_cache.setdefault("loreHashes", {})
        for entry in matched_entries:
            key = f"{slug}:{entry['file']}"
            if seen_lore.get(key) != entry["hash"]:
                seen_lore[key] = entry["hash"]
                if entry["kind"] == "npc":
                    extras = [entry["category"]]
                    if entry.get("disposition"):
                        extras.append(entry["disposition"])
                    if entry.get("color"):
                        extras.append(f"color: {entry['color']}")
                    header = f"[NPC DOSSIER HIT: {entry['title']} ({' | '.join(extras)}) — matched: {', '.join(entry['matched'])}]"
                else:
                    header = f"[LOREBOOK HIT: {entry['title']} ({entry['category']}) — matched: {', '.join(entry['matched'])}]"
                blocks.append(f"{header}\n{entry['content']}")

    return emit_and_exit()


def cmd_guide(_: argparse.Namespace) -> int:
    print(f"""
============================================================
  GM Engine — Quickstart & File Guide
============================================================
Workspace path: {ROOT}

1. OPEN IN ANTIGRAVITY
   - Open this folder as your active workspace/project in Antigravity.
   - Start a new chat and type "/new-adventure" or "Start a new adventure".
   - The GM rolls random setup fields, pauses for your tweaks/confirmation,
     then generates the world and opening scene.

2. CUSTOMIZE THIS INSTALL (LOCAL & GITIGNORED)
   - generic-character.md : Standing character rules applied to every new game
                            (leave blank to let each adventure roll fresh).
   - generic-world.md     : Standing world rules applied to every new game.
   - seed-overrides.json  : Add, remove, or replace options in random tables
                            (genre, era, locale, person_skills, etc.).
   - GEMINI.md            : Core GM tone, prose craft, stakes, and plot rules.

3. WHERE ADVENTURES LIVE (adventures/<slug>/)
   - state.json           : Current turn, clock, location, sceneNpcs, inventory.
   - world.md / character.md : Setting overview & protagonist sheet.
   - plot/goals.md        : Act, Main Goal, and active threads (max ~5).
   - secrets.md           : GM-eyes-only hidden plots & ticking clocks.
   - custom.md            : Genre trackers (rations, debt, fuel, etc.).
   - npcs/npc-<name>.md   : Individual NPC dossiers (auto-loaded by name).
   - lore/*.md            : World lorebook entries (auto-loaded by triggers).
   - sessions/session-NNN.md : Recaps for resuming cleanly in a fresh chat.

4. USEFUL CHAT & CLI CONTROLS
   - OOC: ... or (( ...   : Chat out-of-character without advancing the game.
   - /session-recap       : Save a recap before starting a fresh conversation.
   - python engine/gm.py list
   - python engine/gm.py use <slug>
   - python engine/gm.py tables show genre
   - python engine/gm.py tables remove genre Romance
   - python engine/gm.py tables add genre "Cozy Mystery"
   - Mobile play: Enable Remote Control in Antigravity Settings and open
     https://antigravity.google.com on your phone.
============================================================
""".strip())
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Deterministic GM Engine CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_new = sub.add_parser("new", help="Create and activate a new blank adventure")
    p_new.add_argument("title", help="Human-readable adventure title")
    p_new.add_argument("--slug", help="Optional custom directory slug")
    p_new.add_argument("--seed", action="store_true", help="Also roll a random character/morality seed")
    p_new.set_defaults(func=cmd_new)

    p_list = sub.add_parser("list", help="List adventures")
    p_list.set_defaults(func=cmd_list)

    p_use = sub.add_parser("use", help="Switch active adventure")
    p_use.add_argument("slug", help="Adventure slug")
    p_use.set_defaults(func=cmd_use)

    p_status = sub.add_parser("status", help="Show active adventure state")
    p_status.set_defaults(func=cmd_status)

    p_roll = sub.add_parser("roll", help="Roll dice (e.g. 1d20+3, 2d6, d100, adv+2, dis)")
    p_roll.add_argument("expr", help="Dice expression")
    p_roll.set_defaults(func=cmd_roll)

    p_check = sub.add_parser("check", help="Run a standard d20 skill check with automatic setup.person_skills modifier and margin tier")
    p_check.add_argument("dc", type=int, help="Target DC (10=Easy, 12-13=Moderate, 15=Hard, 18=Very Hard, 20+=Extreme)")
    p_check.add_argument("--skill", help="Relevant stat/domain (Strength, Agility, Intelligence, Charisma, Dexterity, Constitution)")
    p_check.add_argument("--mode", choices=["normal", "adv", "dis"], default="normal", help="Roll mode")
    p_check.add_argument("--mod", type=int, default=0, help="Situational modifier")
    p_check.add_argument("--actor", choices=["player", "npc"], default="player", help="Whose check is being rolled")
    p_check.set_defaults(func=cmd_check)

    p_seed = sub.add_parser("seed", help="Roll random setup fields (genre, era, locale, person_skills, social_standing, person_morality, group_morality, etc.)")
    p_seed.add_argument("fields", nargs="*", help="Optional subset of fields to roll")
    p_seed.set_defaults(func=cmd_seed)

    p_reroll = sub.add_parser("reroll", help="Reroll all or specific setup fields on the active adventure")
    p_reroll.add_argument("fields", nargs="*", help="Optional subset of fields to reroll")
    p_reroll.set_defaults(func=cmd_reroll)

    p_tables = sub.add_parser("tables", help="View or customize per-install seed list options (seed-overrides.json)")
    p_tables.add_argument("action", nargs="?", choices=["show", "add", "remove"], default="show", help="Action")
    p_tables.add_argument("field", nargs="?", help="Seed field (genre, era, locale, person_skills, etc.)")
    p_tables.add_argument("values", nargs="*", help="Option values for add/remove")
    p_tables.set_defaults(func=cmd_tables)

    p_lore = sub.add_parser("lore", help="Match lorebook entries against query text")
    p_lore.add_argument("query", help="Text to match triggers against")
    p_lore.set_defaults(func=cmd_lore)

    p_lore_add = sub.add_parser("lore-add", help="Create a new lorebook entry in the active adventure")
    p_lore_add.add_argument("title", help="Lore entry title")
    p_lore_add.add_argument("--category", default="lore", help="Category (faction, location, rule, lore)")
    p_lore_add.add_argument("--triggers", help="Comma-separated trigger keywords")
    p_lore_add.add_argument("--body", help="Markdown body content")
    p_lore_add.set_defaults(func=cmd_lore_add)

    p_npc_add = sub.add_parser("npc-add", help="Create a new npc-<name>.md dossier in the active adventure")
    p_npc_add.add_argument("name", help="NPC display name")
    p_npc_add.add_argument("--role", default="NPC", help="NPC role or title")
    p_npc_add.add_argument("--disposition", default="Neutral", help="Disposition toward protagonist")
    p_npc_add.add_argument("--color", help="UI accent color for in-world props (auto-assigned if omitted)")
    p_npc_add.add_argument("--triggers", help="Comma-separated trigger keywords")
    p_npc_add.add_argument("--body", help="Markdown body content")
    p_npc_add.add_argument("--allow-banned", action="store_true", help="Allow banned/generic names if explicitly player-chosen")
    p_npc_add.set_defaults(func=cmd_npc_add)

    p_state = sub.add_parser("state", help="Inspect or update active state.json")
    p_state.add_argument("action", choices=["get", "set", "patch"], help="State operation")
    p_state.add_argument("items", nargs="*", help="key=value pairs for set, or JSON/'-' for patch")
    p_state.add_argument("--file", help="JSON file path for patch")
    p_state.set_defaults(func=cmd_state)

    p_guide = sub.add_parser("guide", help="Print quickstart and file structure instructions")
    p_guide.set_defaults(func=cmd_guide)

    p_hook_start = sub.add_parser("hook-session-start", help="Antigravity SessionStart hook entrypoint")
    p_hook_start.set_defaults(func=cmd_hook_session_start)

    p_hook = sub.add_parser("hook-pre-invocation", help="Antigravity PreInvocation hook entrypoint")
    p_hook.set_defaults(func=cmd_hook_pre_invocation)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
