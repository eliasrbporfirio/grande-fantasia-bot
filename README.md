# ⚔️ Grande Fantasia — Telegram RPG bot

A turn-based RPG played through buttons in a private chat with the bot. It has classes, towns, hunting, shops, inns, parties and 5 dungeons with bosses.

## How to run it on Windows (with VS Code)

1. **Unzip** `grande-fantasia-bot.zip`, for example into `Documents`.
2. In **VS Code**, go to **File → Open Folder…** and choose the `grande-fantasia-bot` folder.
3. **Paste your token:** open the `.env` file and replace `PASTE_YOUR_TOKEN_HERE` with the token from @BotFather. Leave out spaces and quotes:
   ```
   BOT_TOKEN=7123456789:AAH...your-token...
   ```
   Then save the file (Ctrl+S).
4. **Open the terminal** in VS Code with **Terminal → New Terminal** (or Ctrl+').
5. **Install the libraries** (you only need to do this once):
   ```
   py -m pip install -r requirements.txt
   ```
6. **Start the bot:**
   ```
   py bot.py
   ```
   When you see `Grande Fantasia bot running`, it's working. Open your bot in Telegram and send `/start`.
7. **To stop it**, press **Ctrl+C** in the terminal. The bot only answers while this window is running.

You can also double-click `start_bot.bat` to run it without VS Code.

### Common problems
| Message | Fix |
|---|---|
| `'py' is not recognized` | Use `python` instead of `py`. If that fails too, reinstall Python and tick **"Add python.exe to PATH"** |
| `BOT_TOKEN not found` | The token in `.env` wasn't saved, or the line still says `PASTE_YOUR_TOKEN_HERE` |
| `InvalidToken` / `Unauthorized` | The token was copied wrong. Copy it again from @BotFather (`/mybots` → your bot → API Token) |
| `Conflict: terminated by other getUpdates` | The bot is already running in another window. Close that one |

### Keep your token secret
Anyone with the token controls your bot. Don't post it or share the `.env` file. If it leaks, get a new token from @BotFather with `/revoke`.

### Optional: command menu in Telegram
In @BotFather, send `/setcommands`, pick your bot, and paste:
```
start - Create your hero
menu - Open the game menu
join - Join a party with a code
p - Message your party
help - How to play
```

## What's in the game
* **10 classes:** Dark Knight, Paladin, Dragoon, Monk, Ninja, White Mage, Black Mage, Summoner, Bard and Sage. Abilities unlock as you level up.
* **11 towns,** each with an inn, a shop and a hunting zone. Inn prices: Baron 50 · Kaipo 50 · Fabul 100 · Mysidia 200 · Troia 400 · Mythril 500 · Agart 50 · Dwarven Castle 600 · Cave of Eblan 700 · Tomra 300 · Feymarch 1200 gil.
* **5 dungeons:** Mist Cave, Antlion's Den, Mt. Ordeals, Tower of Zot and Sealed Cave. Each has several floors and then a boss. Going solo is harder (+25% monster HP and attack, +20% XP).
* **Parties of up to 5:** create a party and share the code. Friends join with `/join CODE`, and `/p` sends a message to the whole party.

## Changing the game
All the content is in `game/data.py`: prices, monsters, items, classes, and the difficulty settings at the bottom of the file. Save the file, stop the bot (Ctrl+C) and start it again.
Player progress is saved in `grandefantasia.db`. Delete that file to reset everything.
