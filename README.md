# Grande Fantasia

A multiplayer turn-based RPG played inside Telegram, written in Python. Players create a hero, travel between towns, hunt monsters and clear dungeons alone or in a party of up to five. The game text is in Brazilian Portuguese.

## Features

- 10 classes with abilities that unlock by level, 11 towns, 57 monsters and 5 dungeons with bosses
- Solo and party battles: a party member who takes too long defends automatically
- Three character slots per player, with progress saved in SQLite
- Optional pictures for towns, monsters and dungeons. Without them the bot uses text only
- A flow test that plays the game through a fake Telegram client, with no network or token

## Run it

You need Python 3.13 and a bot token from [@BotFather](https://t.me/BotFather).

```
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`, paste your token after `BOT_TOKEN=`, and start the bot:

```
python bot.py
```

Open your bot in Telegram and send `/start`. On Windows you can also double-click `start_bot.bat`.

Never commit `.env`: anyone with the token controls the bot. If it leaks, revoke it in @BotFather.

## Test it

```
python tools/test_flow.py
```

It creates three characters, shops, hunts, forms a party and enters a dungeon. The last line should be `ALL OK`. `tools/sim.py` simulates battles to help balance the difficulty.

## Project structure

| Path | What it does |
| --- | --- |
| `bot.py` | Telegram handlers, menus, pictures and battle screens |
| `game/data.py` | Classes, items, monsters, towns, dungeons and difficulty settings |
| `game/combat.py` | Turn-based battle engine |
| `game/player.py` | Stats and levels |
| `game/db.py` | SQLite storage |
| `tools/` | Flow test, fake Telegram client and balance simulator |

## How it was built

This is a personal learning project by Elias Porfirio, built with AI-assisted development. Claude wrote most of the code. Elias defined the game rules, wrote the prompts, edited content, tested the builds in Telegram, reported bugs and adjusted the balance.

Version 0.1.0 and 0.2.0 were imported from saved copies made before the project used Git. Their commits keep the original file dates. See [CHANGELOG.md](CHANGELOG.md).

## Credits

The game is inspired by classic Japanese RPGs. Versions before 0.4.0 used placeholder names from Final Fantasy IV, which belongs to Square Enix. They were replaced with original names in 0.4.0. This is a non-commercial study project, and no game art is included here.
