# Starfall: a D&D campaign repo

This repo holds a D&D 5e game world in plain Markdown. **Claude acts as the
Dungeon Master**: it reads the world, the party, and the latest session log,
then runs play, rolls dice with a real roller, and writes everything back here
at the end of each session.

Setting: **Aurelan**, a heroic high-fantasy world. Four hundred years ago
something fell from the sky, and its strange relics still turn up.
Starting region: **Brightwater Reach**, levels 3–5.

## Layout

```
world/
  overview.md             setting, tone, rules, house rules
  regions/<region>/       README (summary/hooks/travel), locations/, npcs/, encounters.md
  factions/               one file per faction
  lore/                   history, gods, the Starfall
  gm-only/                DM secrets. Don't read if you want surprises.
party/
  characters/             one sheet per PC
  inventory.md            shared loot and gold
state/
  calendar.md             in-world date, ongoing events, ticking clocks
  flags.md                quests and world state
sessions/                 one log per session: YYYY-MM-DD-<short-name>.md
templates/                location, NPC, faction, character, session log
tools/dice.py             dice roller
CLAUDE.md                 standing DM instructions for Claude
```

## Starting a session

1. Open a terminal in this folder and run `claude`.
2. Say something like **"Let's play. Start a session."**
   Claude will read the world, give a short recap, and open the scene.
3. Play. Say what your characters do. Say **"I'll roll my own dice"** if you
   want to use physical dice.
4. When you're done, say **"End the session."** Claude writes the session log
   (including playtest notes), updates state and character sheets, and commits.

## Playtesting an area on a branch

```
git switch -c playtest/sunken-spire     # then start a session as usual
...
git switch main                         # back to the canonical world
git merge playtest/sunken-spire         # only if you want to keep what happened
```

## Dice roller

```
python tools/dice.py 2d6+3
python tools/dice.py 1d20+5 --adv -l "Ek attack"
python tools/dice.py "1d20+5 dis, 2d6+3"
python tools/dice.py 4d6kh3 -n 6          # roll ability scores
python tools/dice.py d%
```

It uses Python's `secrets` module and prints every die plus the total.
It needs Python 3.8+ and has no dependencies.

## Editing by hand

Edit anything you like. The repo is the source of truth. Copy a file from
`templates/` to add new locations, NPCs, or characters. Spoiler-free files
never link into `world/gm-only/`.
