"""
Grande Fantasia — RPG for Telegram.

Put your token in the .env file (BOT_TOKEN=...) and run:  python bot.py
"""
import html
import json
import logging
import os
import random
import re

from dotenv import load_dotenv

import unicodedata

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as KB, InputMediaPhoto, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden, NetworkError
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler,
                          filters)

from game import player as P
from game.combat import Battle, fighter_from_player
from game.data import (DUNGEON_ATK_MULT, DUNGEON_HP_MULT, ABILITIES, CLASSES, DEATH_GIL_LOSS, DUNGEONS, ITEMS, MONSTERS, PARTY_HP_PER_EXTRA,
                       PARTY_MAX, ROUND_TIMEOUT, SOLO_DUNGEON_MULT, SOLO_DUNGEON_XP_BONUS, TOWN_ORDER, TOWNS)
from game.db import DB

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))  # reads BOT_TOKEN from .env

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO,
    handlers=[logging.StreamHandler(),
              logging.FileHandler(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot.log"),
                                  encoding="utf-8")])
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("grandefantasia")

db = DB(os.environ.get("DB_PATH", "grandefantasia.db"))
BATTLES: dict[int, Battle] = {}
IN_BATTLE: dict[int, int] = {}      # user_id -> battle id
_next_bid = [1]
H = ParseMode.HTML
esc = html.escape


class Inv:
    """Inventory adapter used by the combat engine."""
    def has(self, uid, item):
        return db.qty(uid, item) > 0

    def take(self, uid, item):
        return db.remove_item(uid, item)


INV = Inv()


# ============================================================ helpers
def bar(cur, mx, n=8):
    f = 0 if mx <= 0 else max(0, min(n, round(n * cur / mx)))
    if cur > 0 and f == 0:
        f = 1
    return "▰" * f + "▱" * (n - f)


def cls_name(cls):
    c = CLASSES[cls]
    return f"{c['emoji']} {c['name']}"


def battle_of(uid):
    bid = IN_BATTLE.get(uid)
    return BATTLES.get(bid) if bid else None


def busy_fighting(uid):
    b = battle_of(uid)
    return b is not None and b.state == "fighting"


def item_desc(iid):
    it = ITEMS[iid]
    if it["type"] == "consumable":
        e = it["effect"]
        if e == "heal":
            return f"Restores {it['power']} HP"
        if e == "mp":
            return f"Restores {it['power']} MP"
        if e == "full":
            return "Fully restores HP and MP"
        if e == "revive":
            return "Revives a KO'd ally"
        if e == "tent":
            return f"Outside battle: restores {int(it['pct'] * 100)}% HP/MP"
        return f"Deals ~{it['power']} {it.get('element', '')} damage to all enemies"
    parts = []
    for k, lab in (("atk", "ATK"), ("def", "DEF"), ("mag", "MAG"), ("mdef", "MDEF"), ("agi", "AGI")):
        if it.get(k):
            parts.append(f"{lab}+{it[k]}")
    if it.get("element"):
        parts.append(it["element"].title())
    return " ".join(parts)


def users_for(cat_type, cat):
    key = "weapons" if cat_type == "weapon" else "armor"
    return ", ".join(CLASSES[c]["name"] for c in CLASSES if cat in CLASSES[c][key])


# ============================================================ images
# images/<City>.jpg            -> the city picture (file name just has to contain the city name)
# images/monsters/**/<monster> -> one picture per monster, named after the monster in English or Portuguese
#                                 (e.g. "goblin.png", "Sword Rat.jpg", "Gabiru.jpg"); sub-folders are free
# images/monsters/victory.jpg / defeat.jpg -> shown after winning / losing a battle
IMAGES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
MONSTERS_DIR = os.path.join(IMAGES_DIR, "monsters")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")
TOWN_ALIASES = {"dwarven_castle": ["Dwarven Castle", "Castelo dos Anoes", "Castelo Anao"],
                "cave_eblan": ["Cave of Eblan", "Caverna de Eblan", "Eblan"],
                "mythril": ["Mithril"], "feymarch": ["Feymarch", "Terra dos Eidolons"]}
DUNGEON_ALIASES = {"mist_cave": "Mist Cave", "antlion_den": "Antlion's Den", "mt_ordeals": "Mt Ordeals",
                   "tower_of_zot": "Tower of Zot", "sealed_cave": "Sealed Cave"}
IMAGES: dict[str, str] = {}     # key -> file path. Keys: "<town id>", "mon:<monster id>", "victory", "defeat"
FILE_IDS: dict[str, str] = {}   # key -> Telegram file_id, so each picture is uploaded only once
FILE_ID_CACHE = os.path.join(IMAGES_DIR, ".telegram_cache.json")


def _norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def _stem(path):
    return _norm(os.path.splitext(os.path.basename(path))[0])


def load_city_images():
    """Index every picture in the images folder (cities, monsters, victory, defeat)."""
    IMAGES.clear()
    if not os.path.isdir(IMAGES_DIR):
        log.info("No images folder — the bot will use text only.")
        return
    # cities: only the top level of images/
    cities = [os.path.join(IMAGES_DIR, n) for n in os.listdir(IMAGES_DIR) if n.lower().endswith(IMAGE_EXT)]
    for tid, t in TOWNS.items():
        keys = {_norm(tid), _norm(t["name"])} | {_norm(a) for a in TOWN_ALIASES.get(tid, [])}
        exact = [f for f in cities if _stem(f) in keys]
        loose = [f for f in cities if any(k and k in _stem(f) for k in keys)]
        found = (exact or loose or [None])[0]
        if found:
            IMAGES[tid] = found
    # monsters (+ victory/defeat): anywhere under images/monsters/
    files = []
    for root, _, names in os.walk(MONSTERS_DIR):
        files += [os.path.join(root, n) for n in sorted(names) if n.lower().endswith(IMAGE_EXT)]
    by_stem = {}
    for f in files:
        by_stem.setdefault(_stem(f), f)
    for key in ("victory", "defeat"):
        if key in by_stem:
            IMAGES[key] = by_stem[key]
    # dungeons: anywhere under images/, named "dungeon_<id>", "<id>" or the dungeon's name
    every = {}
    for root, _, names in os.walk(IMAGES_DIR):
        for nme in sorted(names):
            if nme.lower().endswith(IMAGE_EXT):
                every.setdefault(_stem(nme), os.path.join(root, nme))
    for did, d in DUNGEONS.items():
        for cand in ("dungeon_" + did, did, d["name"], DUNGEON_ALIASES.get(did, "")):
            if cand and _norm(cand) in every:
                IMAGES["dg:" + did] = every[_norm(cand)]
                break
    for mid, m in MONSTERS.items():
        for name in (mid, m["name"]):   # the id is the English name ("sword_rat" = "Sword Rat")
            if name and _norm(name) in by_stem:
                IMAGES["mon:" + mid] = by_stem[_norm(name)]
                break
    n_dg = sum(1 for d in DUNGEONS if "dg:" + d in IMAGES)
    log.info("Dungeon images: %d/%d", n_dg, len(DUNGEONS))
    n_city = sum(1 for t in TOWNS if t in IMAGES)
    n_mon = sum(1 for k in IMAGES if k.startswith("mon:"))
    log.info("Images: %d/%d cities, %d/%d monsters, victory %s, defeat %s", n_city, len(TOWNS), n_mon,
             len(MONSTERS), "ok" if "victory" in IMAGES else "missing", "ok" if "defeat" in IMAGES else "missing")
    missing = [MONSTERS[m]["name"] for m in MONSTERS if "mon:" + m not in IMAGES]
    if missing:
        log.info("Monsters without a picture: %s", ", ".join(missing))
    _load_file_ids()


def _file_sig(path):
    st = os.stat(path)
    return f"{os.path.relpath(path, IMAGES_DIR)}|{st.st_size}|{int(st.st_mtime)}"


def _load_file_ids():
    """Reuse uploads from earlier runs: a picture is only uploaded again if the file changed."""
    FILE_IDS.clear()
    try:
        with open(FILE_ID_CACHE, encoding="utf-8") as fh:
            saved = json.load(fh)
    except (OSError, ValueError):
        return
    for key, path in IMAGES.items():
        fid = saved.get(_file_sig(path))
        if fid:
            FILE_IDS[key] = fid


def _save_file_ids():
    try:
        data = {_file_sig(IMAGES[k]): v for k, v in FILE_IDS.items() if k in IMAGES}
        with open(FILE_ID_CACHE, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
    except OSError as e:
        log.warning("could not save image cache: %s", e)


def _photo_bytes(path, max_side=1000):
    """Shrink big pictures before uploading (faster). Needs Pillow; without it the original is sent."""
    try:
        from PIL import Image
    except ImportError:
        return open(path, "rb")
    if os.path.getsize(path) < 300_000:
        return open(path, "rb")
    import io
    im = Image.open(path).convert("RGB")
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82, optimize=True)
    buf.seek(0)
    return buf


def image_input(key):
    """What to give Telegram for this picture: its file_id if already uploaded, else the file. None if no picture."""
    if not key or key not in IMAGES:
        return None
    return FILE_IDS.get(key) or _photo_bytes(IMAGES[key])


PHOTO_MSGS: dict[tuple, str] = {}   # (chat_id, message_id) -> image key that message is showing


def _remember_photo(key, msg):
    if msg is not None and getattr(msg, "photo", None):
        PHOTO_MSGS[(msg.chat_id, msg.message_id)] = key
        if key and FILE_IDS.get(key) != msg.photo[-1].file_id:
            FILE_IDS[key] = msg.photo[-1].file_id
            _save_file_ids()


def _tg_len(s):
    return len(s.encode("utf-16-le")) // 2   # Telegram counts UTF-16 units


def fit_caption(text, limit=1000):
    """Photo captions are limited to 1024 characters: trim the longest block (the battle log) from its top."""
    if _tg_len(text) <= limit:
        return text
    parts = text.split("\n\n")
    while _tg_len("\n\n".join(parts)) > limit:
        i = max(range(len(parts)), key=lambda k: parts[k].count("\n"))
        lines = parts[i].split("\n")
        if len(lines) <= 1:
            break
        parts[i] = "\n".join(lines[1:])
    text = "\n\n".join(parts)
    if _tg_len(text) > limit:
        text = re.sub(r"<[^>]+>", "", text)[: limit - 1] + "…"
    return text


async def _delete(bot, chat_id, message_id):
    PHOTO_MSGS.pop((chat_id, message_id), None)
    try:
        await bot.delete_message(chat_id, message_id)
    except (BadRequest, Forbidden):
        pass


async def edit_any(bot, chat_id, mid, text, kb):
    """Edit a message in place, whether it is plain text or a picture with a caption.
    Returns False if it could not be edited (then the caller sends a new one)."""
    try:
        if (chat_id, mid) in PHOTO_MSGS:
            await bot.edit_message_caption(chat_id=chat_id, message_id=mid, caption=fit_caption(text),
                                           parse_mode=H, reply_markup=kb)
        else:
            await bot.edit_message_text(text, chat_id=chat_id, message_id=mid, parse_mode=H, reply_markup=kb,
                                        disable_web_page_preview=True)
        return True
    except BadRequest as e:
        err = str(e).lower()
        if "not modified" in err:
            return True
        if "no text in the message" in err:   # it was a picture we didn't know about
            PHOTO_MSGS[(chat_id, mid)] = None
            return await edit_any(bot, chat_id, mid, text, kb)
        log.warning("edit failed: %s", e)
        return False


async def send_screen(bot, chat_id, text, kb, image=None):
    """Send a new message: a picture with the text as caption when there is a picture, else plain text."""
    photo = image_input(image)
    if photo is not None:
        try:
            m = await bot.send_photo(chat_id, photo, caption=fit_caption(text), parse_mode=H, reply_markup=kb)
            _remember_photo(image, m)
            return m
        except (BadRequest, NetworkError) as e:
            log.warning("image %s failed (%s), showing text instead", image, e)
    return await bot.send_message(chat_id, text, parse_mode=H, reply_markup=kb, disable_web_page_preview=True)


async def show_screen(bot, chat_id, mid, text, kb, image=None):
    """Show a screen in an existing message, in place whenever Telegram allows.
    image = picture key to show (None = keep whatever picture is there).
    Returns (chat_id, message_id) of the message now showing the screen, or None if it failed."""
    is_photo = (chat_id, mid) in PHOTO_MSGS
    photo = image_input(image) if image and PHOTO_MSGS.get((chat_id, mid)) != image else None
    if photo is not None:
        try:
            if is_photo:   # swap the picture in place
                m = await bot.edit_message_media(InputMediaPhoto(photo, caption=fit_caption(text), parse_mode=H),
                                                 chat_id=chat_id, message_id=mid, reply_markup=kb)
                _remember_photo(image, m if hasattr(m, "photo") else None)
                PHOTO_MSGS[(chat_id, mid)] = image
                return chat_id, mid
            # a text message can't become a picture: send the picture, then remove the old message
            m = await send_screen(bot, chat_id, text, kb, image)
            await _delete(bot, chat_id, mid)
            return m.chat_id, m.message_id
        except (BadRequest, NetworkError) as e:
            if "not modified" in str(e).lower():
                return chat_id, mid
            log.warning("image %s failed (%s), showing text instead", image, e)
    if await edit_any(bot, chat_id, mid, text, kb):
        return chat_id, mid
    return None


async def safe_edit(q, text, kb=None, town=None, image=None):
    """Show a screen in the message the button belongs to. town/image = picture to show."""
    bot, msg = q.get_bot(), q.message
    chat_id, mid = msg.chat.id, msg.message_id
    if msg.photo and (chat_id, mid) not in PHOTO_MSGS:
        PHOTO_MSGS[(chat_id, mid)] = None
    if not await show_screen(bot, chat_id, mid, text, kb, image or town):
        await send_screen(bot, chat_id, text, kb)


async def send_main_menu(bot, chat_id, p, prefix=""):
    """Send the town menu as a new message (with the city picture when there is one)."""
    text, kb = main_menu(p)
    await send_screen(bot, chat_id, prefix + text, kb, p["town"])


async def show_main(q, p, prefix=""):
    text, kb = main_menu(p)
    await safe_edit(q, prefix + text, kb, town=p["town"])


async def notify(bot, uid, text, kb=None):
    p = db.get_player(uid)
    if not p:
        return
    try:
        await bot.send_message(p["chat_id"], text, parse_mode=H, reply_markup=kb)
    except (Forbidden, BadRequest) as e:
        log.warning("notify %s failed: %s", uid, e)


# ============================================================ main menu
def main_menu(p):
    s = P.stats(p)
    t = TOWNS[p["town"]]
    hp_line = f"❤️ {p['hp']}/{s['max_hp']} {bar(p['hp'], s['max_hp'])}"
    if p["hp"] <= 0:
        hp_line += "  <b>KO</b> — rest at the inn or use a Phoenix Down"
    text = (f"🏘️ <b>{t['name']}</b>\n"
            f"<b>{esc(p['name'])}</b> — {cls_name(p['cls'])} · Lv {p['level']}\n"
            f"{hp_line}\n"
            f"🔷 {p['mp']}/{s['max_mp']}   💰 {p['gil']} gil\n"
            f"⭐ XP {p['xp']}/{P.xp_to_next(p['level'])}")
    b = battle_of(p["user_id"])
    if b:
        where = DUNGEONS[b.dungeon]["name"] if b.dungeon else "the field"
        text += f"\n\n⚔️ Você se encontra em <b>{where}</b>."
        rows = [[B("⚔️ Retornar a batalha", callback_data=f"b:{b.id}:show")],
                [B("🎒 Inventário", callback_data="m:inv"), B("👤 Perfil", callback_data="m:status")]]
        return text, KB(rows)
    rows = [[B(f"⚔️ Caçar · {t['hunt']['name']}", callback_data="m:hunt")],
            [B("🏰 Masmorras", callback_data="m:dungeons"), B("🗺️ Viajar", callback_data="m:travel")],
            [B(f"🏨 Hotel · {t['inn']} gil", callback_data="m:inn"), B("🛒 Compras", callback_data="m:shop")],
            [B("🎒 Inventário", callback_data="m:inv"), B("👤 Perfil", callback_data="m:status")],
            [B("👥 Grupo", callback_data="m:party"), B("🏆 Ranking", callback_data="m:rank")]]
    return text, KB(rows)


BACK = [B("⬅️ Voltar", callback_data="m:main")]


# ============================================================ character creation
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.message.reply_text("⚔️ Me envie uma mensagem privada para jogar! Use /p em DM para falar com seu grupo.")
        return
    u = update.effective_user
    p = db.get_player(u.id)
    if p:
        p["chat_id"], p["username"] = update.effective_chat.id, u.username
        db.save_player(p)
        await send_main_menu(ctx.bot, update.effective_chat.id, p)
        return
    if db.stored_slots(u.id):
        text, kb = slots_screen(u.id)
        await update.message.reply_text(text, parse_mode=H, reply_markup=kb)
        return
    ctx.user_data["await"] = "name"
    ctx.user_data["new_slot"] = 1
    await update.message.reply_text(
        "⚔️ <b>MEME FANTASIA</b> ⚔️\n\n🌙 <b>Os cacetinhos voadores retornam a Baron…</b>\n\n"
        "Um novo herói é chamado. Diga o nome de vossa desgracença, aventureiro?\n<i>(2–20 letters/numbers)</i>", parse_mode=H)


def class_picker():
    rows, row = [], []
    for cid, c in CLASSES.items():
        row.append(B(f"{c['emoji']} {c['name']}", callback_data=f"c:view:{cid}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return KB(rows)


async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        return
    if ctx.user_data.get("await") == "delete":
        await confirm_delete(update, ctx)
        return
    if ctx.user_data.get("await") == "name":
        name = update.message.text.strip()
        if not re.fullmatch(r"[\w ]{2,20}", name):
            await update.message.reply_text("Por favor use de 2 a 20 letras, números ou espaços.")
            return
        if db.name_taken(name):
            await update.message.reply_text("Esse nome já existe, meu amigo. Tente outro.")
            return
        ctx.user_data["new_name"] = name
        ctx.user_data["await"] = None
        await update.message.reply_text(f"Bem-vindo, <b>{esc(name)}</b>. Escolha sua classe:", parse_mode=H,
                                        reply_markup=class_picker())
        return
    if db.get_player(update.effective_user.id):
        await update.message.reply_text("Use /menu para abrir o menu do jogo, /p &lt;text&gt; para falar com seu grupo.",
                                        parse_mode=H)


async def on_class_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    _, action, cid = q.data.split(":")
    u = q.from_user
    if db.get_player(u.id):
        await safe_edit(q, "Você já tem um personagem. Use /menu.")
        return
    if "new_name" not in ctx.user_data:
        await safe_edit(q, "Envie /start para começar.")
        return
    if action == "list" or cid not in CLASSES:
        await safe_edit(q, "Escolha sua classe:", class_picker())
        return
    c = CLASSES[cid]
    if action == "view":
        lv1 = {k: c[k][0] for k in ("hp", "mp", "atk", "def", "mag", "agi")}
        abil = [f"{a['name']} (Lv {a['level']})" for a in ABILITIES.values() if cid in a["classes"]]
        text = (f"{c['emoji']} <b>{c['name']}</b>\n<i>{c['desc']}</i>\n\n"
                f"HP {lv1['hp']} · MP {lv1['mp']} · ATK {lv1['atk']} · DEF {lv1['def']} · "
                f"MAG {lv1['mag']} · AGI {lv1['agi']}\n"
                f"Inicia com: {ITEMS[c['start']['weapon']]['name']}, {ITEMS[c['start']['armor']]['name']}\n\n"
                f"<b>Habilidades:</b> {', '.join(abil)}")
        await safe_edit(q, text, KB([[B("✅ Escolher essa classe", callback_data=f"c:ok:{cid}")],
                                     [B("⬅️ Ta indeciso? Temos outras classes", callback_data="c:list:x")]]))
    elif action == "ok":
        name = ctx.user_data.pop("new_name")
        start = c["start"]
        tmp = {"cls": cid, "level": 1, "weapon": start["weapon"], "armor": start["armor"]}
        s = P.stats(tmp)
        slot = ctx.user_data.pop("new_slot", None) or free_slot(u.id) or 1
        db.create_player(u.id, q.message.chat.id, u.username, name, cid, s["max_hp"], s["max_mp"],
                         start["weapon"], start["armor"], slot)
        db.add_item(u.id, "potion", 3)
        db.add_item(u.id, "phoenix_down", 1)
        p = db.get_player(u.id)
        await show_main(q, p, f"✨ <b>{esc(name)} E então {c['name']}</b> chegou em Baron com suas 200 gil, "
                              f"3 Poção e uma Phoenix Down. Mas que liso, hein? \n\n")


# ============================================================ commands
async def cmd_menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p = db.get_player(update.effective_user.id)
    if not p:
        if db.stored_slots(update.effective_user.id):
            text, kb = slots_screen(update.effective_user.id)
            await update.message.reply_text(text, parse_mode=H, reply_markup=kb)
        else:
            await update.message.reply_text("Envie /start para criar seu herói.")
        return
    p["chat_id"] = update.effective_chat.id
    db.save_player(p)
    await send_main_menu(ctx.bot, update.effective_chat.id, p)


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "⚔️ <b>Grande Meme Fantasia</b>\n\n<b>Commands</b>\n"
        "/start – crie o seu herói\n/menu – abra o menu do jogo\n"
        "/join CODE – junte-se a um grupo\n/p text – envie uma mensagem para sua party\n/help – por favor me ajuda\n\n"
        "<b>How to play</b>\nHunt around each town for XP, gil and items. Rest at the inn. "
        "Buy gear in shops. Travel to new towns as you level up. Clear the 5 dungeons solo (harder) "
        f"or in a party of up to {PARTY_MAX}.", parse_mode=H)


async def cmd_join(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p = db.get_player(uid)
    if not p:
        await update.message.reply_text("Envie /start para criar seu herói primeiro.")
        return
    if not ctx.args:
        await update.message.reply_text("Uso: /join CÓDIGO")
        return
    if db.party_of(uid):
        await update.message.reply_text("Você já está em um grupo. Saia primeiro (👥 Menu do Grupo).")
        return
    if battle_of(uid):
        await update.message.reply_text("Finalize sua batalha atual primeiro.")
        return
    party = db.party_by_code(ctx.args[0])
    if not party:
        await update.message.reply_text("ERROU! Confirme o código com seus companheiros.")
        return
    members = db.party_members(party["id"])
    if len(members) >= PARTY_MAX:
        await update.message.reply_text(f"O grupo está cheio! Temos ({PARTY_MAX} membros).")
        return
    db.join_party(party["id"], uid)
    for m in members:
        await notify(ctx.bot, m, f"👥 <b>{esc(p['name'])}</b> ({cls_name(p['cls'])} Lv {p['level']}) "
                                 f"se juntou ao grupo!")
    await update.message.reply_text("👥 Você entrou no grupo! Abra /menu → Grupo para ver seus companheiros.")


async def cmd_party_chat(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p = db.get_player(uid)
    party = db.party_of(uid) if p else None
    if not party:
        await update.message.reply_text("Você não está em um grupo.")
        return
    msg = " ".join(ctx.args)
    if not msg:
        await update.message.reply_text("Uso: /p sua mensagem")
        return
    for m in db.party_members(party["id"]):
        if m != uid:
            await notify(ctx.bot, m, f"💬 <b>{esc(p['name'])}</b>: {esc(msg)}")
    await update.message.reply_text("💬 Envie para seu grupo!")


# ============================================================ menu callbacks
async def on_menu_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    uid = q.from_user.id
    p = db.get_player(uid)
    if not p:
        await q.answer("Envie /start primeiro", show_alert=True)
        return
    parts = q.data.split(":")
    action, args = parts[1], parts[2:]
    handler = MENU.get(action)
    if not handler:
        await q.answer()
        return
    await handler(q, ctx, p, *args)


async def m_main(q, ctx, p):
    await q.answer()
    await show_main(q, p)


async def m_status(q, ctx, p):
    await q.answer()
    s = P.stats(p)
    abil = [ABILITIES[a]["name"] + (f" ({ABILITIES[a]['mp']} MP)" if ABILITIES[a]["mp"] else "")
            for a in P.abilities_for(p)]
    nxt = sorted((ab["level"], ab["name"]) for ab in ABILITIES.values()
                 if p["cls"] in ab["classes"] and ab["level"] > p["level"])
    nxt_txt = ", ".join(f"{n} (Lv {lv})" for lv, n in nxt) or "todas desbloqueadas! 🎉"
    cleared = [DUNGEONS[d]["name"] for d in p["cleared"] if d in DUNGEONS]
    text = (f"👤 <b>Perfil</b> · Slot {p.get('slot', 1)}/{MAX_SLOTS}\n"
            f"<b>{esc(p['name'])}</b> — {cls_name(p['cls'])} Lv {p['level']}\n\n"
            f"❤️ HP {p['hp']}/{s['max_hp']}\n🔷 MP {p['mp']}/{s['max_mp']}\n"
            f"⚔️ ATK {s['atk']}   🛡️ DEF {s['def']}\n✨ MAG {s['mag']}   🔰 MDEF {s['mdef']}\n💨 AGI {s['agi']}\n\n"
            f"🗡️ {ITEMS[p['weapon']]['name'] if p['weapon'] else '—'}\n"
            f"🥋 {ITEMS[p['armor']]['name'] if p['armor'] else '—'}\n\n"
            f"<b>Habilidades:</b> {', '.join(abil) or '—'}\n"
            f"<b>Próximas habilidades:</b> {nxt_txt}\n"
            f"<b>Masmorras limpas:</b> {', '.join(cleared) or '—'}\n"
            f"<b>Monstros derrotados:</b> {p['kills']}")
    await safe_edit(q, text, KB([[B("🔄 Trocar personagem", callback_data="s:list")],
                                 [B("🗑️ Excluir personagem", callback_data="s:delask")], BACK]))


# ---------------- character slots ----------------
MAX_SLOTS = 3


def free_slot(uid):
    used = db.all_slots(uid)
    return next((n for n in range(1, MAX_SLOTS + 1) if n not in used), None)


def slots_screen(uid, note=""):
    slots = db.all_slots(uid)
    rows = []
    for n in range(1, MAX_SLOTS + 1):
        c = slots.get(n)
        if not c:
            rows.append([B(f"➕ Slot {n}: criar novo personagem", callback_data=f"s:pick:{n}")])
        elif c["active"]:
            rows.append([B(f"✅ Slot {n}: {c['name']} — {CLASSES[c['cls']]['name']} Lv {c['level']} (atual)",
                           callback_data=f"s:pick:{n}")])
        else:
            rows.append([B(f"🔁 Slot {n}: {c['name']} — {CLASSES[c['cls']]['name']} Lv {c['level']}",
                           callback_data=f"s:pick:{n}")])
    if any(c["active"] for c in slots.values()):
        rows.append([B("⬅️ Perfil", callback_data="m:status")])
    text = (f"{note}🔄 <b>Seus personagens</b> ({len(slots)}/{MAX_SLOTS})\n\n"
            "Toque em um personagem para jogar com ele, ou em um slot vazio para criar um novo. "
            "Cada personagem guarda seu próprio nível, itens e gil.")
    return text, KB(rows)


async def on_slot_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Slot actions work even when no hero is active (e.g. right after a delete)."""
    q = update.callback_query
    uid = q.from_user.id
    parts = q.data.split(":")
    action = parts[1]
    if action in ("pick", "delask") and battle_of(uid):
        await q.answer("Termine a batalha (ou saia da masmorra) antes.", show_alert=True)
        return
    if action == "list":
        await q.answer()
        await safe_edit(q, *slots_screen(uid))
        return
    if action == "pick":
        n = int(parts[2])
        slots = db.all_slots(uid)
        c = slots.get(n)
        if c and c["active"]:
            await q.answer("Você já está jogando com esse personagem.")
            return
        ctx.user_data.pop("await", None)
        db.stash_active(uid)
        if c:   # switch to an existing hero
            db.activate_slot(uid, n)
            p = db.get_player(uid)
            p["chat_id"] = q.message.chat.id
            db.save_player(p)
            await q.answer(f"Agora jogando com {p['name']}!")
            await show_main(q, p, f"🔄 Você trocou para <b>{esc(p['name'])}</b>.\n\n")
        else:   # empty slot: create a new hero there
            await q.answer()
            ctx.user_data["await"] = "name"
            ctx.user_data["new_slot"] = n
            await safe_edit(q, f"➕ <b>Novo personagem — slot {n}</b>\n\n"
                               "Diga o nome do novo herói <i>(2–20 letras/números)</i>.\n"
                               "Para voltar a um personagem existente, use /start.")
        return
    p = db.get_player(uid)
    if not p:
        await q.answer()
        await safe_edit(q, *slots_screen(uid))
        return
    if action == "delask":
        await q.answer()
        ctx.user_data["await"] = "delete"
        await safe_edit(q, f"🗑️ <b>Excluir {esc(p['name'])}?</b>\n\n"
                           f"{cls_name(p['cls'])} Lv {p['level']} · {p['gil']} gil · todos os itens.\n"
                           "⚠️ Isso <b>não pode ser desfeito</b>.\n\n"
                           "Para confirmar, <b>digite</b> a palavra <code>delete</code> e envie.",
                        KB([[B("❌ Cancelar", callback_data="s:delcancel")]]))
        return
    if action == "delcancel":
        ctx.user_data.pop("await", None)
        await q.answer("Exclusão cancelada.")
        await m_status(q, ctx, p)


async def confirm_delete(update, ctx):
    uid = update.effective_user.id
    ctx.user_data.pop("await", None)
    p = db.get_player(uid)
    if not p:
        return
    if update.message.text.strip().lower() != "delete":
        await update.message.reply_text("❌ Exclusão cancelada (a palavra não foi <code>delete</code>).",
                                        parse_mode=H)
        await send_main_menu(ctx.bot, update.effective_chat.id, p)
        return
    if battle_of(uid):
        await update.message.reply_text("Termine a batalha antes de excluir o personagem.")
        return
    db.delete_active(uid)
    log.info("user %s deleted character %s (slot %s)", uid, p["name"], p.get("slot"))
    others = db.stored_slots(uid)
    note = f"🗑️ <b>{esc(p['name'])}</b> foi excluído.\n\n"
    if others:
        text, kb = slots_screen(uid, note)
        await update.message.reply_text(text, parse_mode=H, reply_markup=kb)
    else:
        ctx.user_data["await"] = "name"
        ctx.user_data["new_slot"] = 1
        await update.message.reply_text(note + "Diga o nome do seu novo herói <i>(2–20 letras/números)</i>.",
                                        parse_mode=H)


# ---------------- inventory ----------------
async def m_inv(q, ctx, p):
    await q.answer()
    inv = db.inventory(p["user_id"])
    rows, row = [], []
    for iid, n in inv.items():
        row.append(B(f"{ITEMS[iid]['name']} ×{n}", callback_data=f"m:item:{iid}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append(BACK)
    text = "🎒 <b>Inventário</b>\n" + ("Pressione o item." if inv else "Empty.") + \
           f"\n\nEquipado com: 🗡️ {ITEMS[p['weapon']]['name']} · 🥋 {ITEMS[p['armor']]['name']}"
    await safe_edit(q, text, KB(rows))


async def m_item(q, ctx, p, iid):
    await q.answer()
    n = db.qty(p["user_id"], iid)
    if n <= 0:
        return await m_inv(q, ctx, p)
    it = ITEMS[iid]
    rows = []
    if it["type"] == "consumable" and it["effect"] != "damage":
        rows.append([B("✨ Use", callback_data=f"m:use:{iid}")])
    if it["type"] in ("weapon", "armor"):
        if P.can_equip(p["cls"], iid):
            rows.append([B("🛡️ Equipamento", callback_data=f"m:equip:{iid}")])
    rows.append([B(f"💰 Vende-se por {it['price'] // 2} gil", callback_data=f"m:sell:{iid}")])
    rows.append([B("⬅️ Inventário", callback_data="m:inv")])
    extra = ""
    if it["type"] in ("weapon", "armor"):
        extra = f"\nEssas são as classes que podem usar: {users_for(it['type'], it['cat'])}"
    await safe_edit(q, f"<b>{it['name']}</b> ×{n}\n{item_desc(iid)}{extra}", KB(rows))


async def m_use(q, ctx, p, iid):
    if busy_fighting(p["user_id"]):
        await q.answer("Items utilizados no menu de batalha durante uma luta.", show_alert=True)
        return
    it = ITEMS[iid]
    s = P.stats(p)
    eff = it["effect"]
    if p["hp"] <= 0 and eff != "revive":
        await q.answer("Você está desmaiado! Use uma Phoenix Down ou vai descansar no hotel.", show_alert=True)
        return
    if eff == "revive" and p["hp"] > 0:
        await q.answer("Mas você não está desmaiado.", show_alert=True)
        return
    if not db.remove_item(p["user_id"], iid):
        await q.answer("Você não tem isso.", show_alert=True)
        return
    if eff == "heal":
        p["hp"] = min(s["max_hp"], p["hp"] + it["power"])
    elif eff == "mp":
        p["mp"] = min(s["max_mp"], p["mp"] + it["power"])
    elif eff == "full":
        p["hp"], p["mp"] = s["max_hp"], s["max_mp"]
    elif eff == "revive":
        p["hp"] = max(1, int(s["max_hp"] * it["pct"]))
    elif eff == "tent":
        p["hp"] = min(s["max_hp"], p["hp"] + int(s["max_hp"] * it["pct"]))
        p["mp"] = min(s["max_mp"], p["mp"] + int(s["max_mp"] * it["pct"]))
    db.save_player(p)
    await q.answer(f"Usou {it['name']}. HP {p['hp']}/{s['max_hp']} · MP {p['mp']}/{s['max_mp']}", show_alert=True)
    await m_item(q, ctx, p, iid)


async def m_equip(q, ctx, p, iid):
    if busy_fighting(p["user_id"]):
        await q.answer("Not during a fight!", show_alert=True)
        return
    it = ITEMS[iid]
    if not P.can_equip(p["cls"], iid) or not db.remove_item(p["user_id"], iid):
        await q.answer("Tira a mão dai, você não pode equipar isso.", show_alert=True)
        return
    slot = it["type"]
    old = p[slot]
    if old:
        db.add_item(p["user_id"], old)
    p[slot] = iid
    s = P.stats(p)
    p["hp"], p["mp"] = min(p["hp"], s["max_hp"]), min(p["mp"], s["max_mp"])
    db.save_player(p)
    await q.answer(f"Equipou {it['name']}!")
    await m_inv(q, ctx, p)


async def m_sell(q, ctx, p, iid):
    if busy_fighting(p["user_id"]):
        await q.answer("Quer me ferrar, Marreco? Durante a luta, não pode vender itens.", show_alert=True)
        return
    if not db.remove_item(p["user_id"], iid):
        await q.answer("Você não tem isso.", show_alert=True)
        return
    price = ITEMS[iid]["price"] // 2
    p["gil"] += price
    db.save_player(p)
    await q.answer(f"Vendeu por {price} gil. Ta ricão!")
    await m_item(q, ctx, p, iid) if db.qty(p["user_id"], iid) else await m_inv(q, ctx, p)


# ---------------- inn ----------------
async def m_inn(q, ctx, p, confirm=None):
    if battle_of(p["user_id"]):
        await q.answer("Ta lascado! Não pode descansar enquanto estiver em batalha ou dentro de uma masmorra.", show_alert=True)
        return
    t = TOWNS[p["town"]]
    s = P.stats(p)
    if confirm != "ok":
        await q.answer()
        text = (f"🏨 <b>Hotel {t['name']}</b>\n\n“Bem vindo, chuchuzinho! Pra descansar aqui, uma noite custa <b>{t['inn']} gil</b>.”\n\n"
                f"❤️ {p['hp']}/{s['max_hp']}  🔷 {p['mp']}/{s['max_mp']}  💰 {p['gil']} gil")
        await safe_edit(q, text, KB([[B(f"🛏️ Descansar por ({t['inn']} gil)", callback_data="m:inn:ok")], BACK]))
        return
    if p["gil"] < t["inn"]:
        # never soft-lock a broke hero: a free night in the stable restores half
        p["hp"] = max(p["hp"], s["max_hp"] // 2)
        p["mp"] = max(p["mp"], s["max_mp"] // 2)
        db.save_player(p)
        await q.answer("“Ta liso? Ta bom, eu vou te ajudar. Você pode dormir com o Luva de Pedreiro de graça.” HP/MP restored to half.", show_alert=True)
    else:
        p["gil"] -= t["inn"]
        p["hp"], p["mp"] = s["max_hp"], s["max_mp"]
        db.save_player(p)
        await q.answer("🎶 Que sono do djabo!! HP e MP restaurados!", show_alert=True)
    await show_main(q, p)


# ---------------- shop ----------------
async def m_shop(q, ctx, p):
    await q.answer()
    t = TOWNS[p["town"]]
    rows = []
    for iid in t["shop"]:
        it = ITEMS[iid]
        mark = ""
        if it["type"] in ("weapon", "armor"):
            mark = " ✅" if P.can_equip(p["cls"], iid) else " ✖️"
        rows.append([B(f"{it['name']} — {it['price']} gil{mark}", callback_data=f"m:shopitem:{iid}")])
    rows.append(BACK)
    await safe_edit(q, f"🛒 <b>{t['name']} Shop</b>\n💰 Você tem {p['gil']} gil\n✅ = sua classe pode equipar",
                    KB(rows))


async def m_shopitem(q, ctx, p, iid):
    await q.answer()
    it = ITEMS[iid]
    text = f"<b>{it['name']}</b> — {it['price']} gil\n{item_desc(iid)}"
    if it["type"] in ("weapon", "armor"):
        text += f"\nQuem pode usar: {users_for(it['type'], it['cat'])}"
    text += f"\n\nVocê tem: {db.qty(p['user_id'], iid)} · 💰 {p['gil']} gil"
    buy = [B("Comprar ×1", callback_data=f"m:buy:{iid}:1")]
    if it["type"] == "consumable":
        buy += [B("×5", callback_data=f"m:buy:{iid}:5"), B("×10", callback_data=f"m:buy:{iid}:10")]
    await safe_edit(q, text, KB([buy, [B("⬅️ Loja", callback_data="m:shop")]]))


async def m_buy(q, ctx, p, iid, n):
    n = int(n)
    if iid not in TOWNS[p["town"]]["shop"]:
        await q.answer("Não é vendido aqui.", show_alert=True)
        return
    cost = ITEMS[iid]["price"] * n
    if p["gil"] < cost:
        await q.answer(f"Não tem gil suficiente ({cost} necessário).", show_alert=True)
        return
    p["gil"] -= cost
    db.save_player(p)
    db.add_item(p["user_id"], iid, n)
    await q.answer(f"Bought {n}× {ITEMS[iid]['name']}!")
    await m_shopitem(q, ctx, p, iid)


# ---------------- travel ----------------
async def m_travel(q, ctx, p, dest=None):
    if battle_of(p["user_id"]):
        await q.answer("Você é fraco, não pode viajar agora.", show_alert=True)
        return
    if dest:
        t = TOWNS[dest]
        if p["level"] < t["min_level"]:
            await q.answer(f"Perigoso demais, amigo! Chegue ao nível {t['min_level']} primeiro.", show_alert=True)
            return
        p["town"] = dest
        db.save_player(p)
        await q.answer(f"Você chegou em {t['name']}.")
        await show_main(q, p)
        return
    await q.answer()
    rows = []
    for tid in TOWN_ORDER:
        t = TOWNS[tid]
        if tid == p["town"]:
            label = f"📍 {t['name']} (here)"
        elif p["level"] >= t["min_level"]:
            label = f"🗺️ {t['name']} · Lv {t['min_level']}+"
        else:
            label = f"🔒 {t['name']} · Lv {t['min_level']}"
        rows.append([B(label, callback_data=f"m:travel:{tid}")])
    rows.append(BACK)
    await safe_edit(q, "🗺️ <b>Mapa Mundi</b>\nPra onde vamos?", KB(rows))


# ---------------- ranking ----------------
async def m_rank(q, ctx, p):
    await q.answer()
    lines = [f"{i + 1}. <b>{esc(r['name'])}</b> — {CLASSES[r['cls']]['name']} Lv {r['level']}"
             for i, r in enumerate(db.top_players())]
    await safe_edit(q, "🏆 <b>Top aventureiros</b>\n\n" + "\n".join(lines), KB([BACK]))


# ---------------- party ----------------
async def m_party(q, ctx, p, sub=None):
    uid = p["user_id"]
    party = db.party_of(uid)
    if sub == "create":
        if party:
            await q.answer("Já está em um grupo.")
        else:
            db.create_party(uid)
            await q.answer("Grupo criado!")
        party = db.party_of(uid)
    elif sub == "leave":
        if battle_of(uid):
            await q.answer("Você não pode sair do grupo durante uma batalha.", show_alert=True)
            return
        old, rest = db.leave_party(uid)
        await q.answer("Você saiu do grupo.")
        if old:
            new_leader = db.party_by_code(old["code"])
            for m in rest:
                extra = ""
                if new_leader and new_leader["leader_id"] == m and old["leader_id"] == uid:
                    extra = " Você é o novo líder do grupo. 👑"
                await notify(ctx.bot, m, f"👥 {esc(p['name'])} saiu do grupo.{extra}")
        party = None
    else:
        await q.answer()
    if not party:
        text = ("👥 <b>Grupo</b>\n\nVocê está se aventurando sozinho.\n\n"
                "• Crie um grupo e compartilhe o código, ou\n• junte-se a um grupo com <code>/join CODE</code>.\n\n"
                f"Grupos podem ter até {PARTY_MAX} heróis e enfrentar masmorras juntos.")
        await safe_edit(q, text, KB([[B("➕ Criar grupo", callback_data="m:party:create")], BACK]))
        return
    lines = []
    for m in db.party_members(party["id"]):
        mp_ = db.get_player(m)
        s = P.stats(mp_)
        crown = "👑 " if m == party["leader_id"] else ""
        state = "KO" if mp_["hp"] <= 0 else f"❤️ {mp_['hp']}/{s['max_hp']}"
        fight = " ⚔️" if battle_of(m) else ""
        lines.append(f"{crown}<b>{esc(mp_['name'])}</b> — {cls_name(mp_['cls'])} Lv {mp_['level']} · "
                     f"{TOWNS[mp_['town']]['name']} · {state}{fight}")
    text = (f"👥 <b>Grupo</b> · code <code>{party['code']}</code>\n"
            f"Amigos entram com <code>/join {party['code']}</code>\n\n" + "\n".join(lines) +
            "\n\n💬 Chat com <code>/p message</code>. O 👑 líder inicia masmorras a partir de 🏰 Masmorras; "
            "todos devem estar na cidade da masmorra.")
    await safe_edit(q, text, KB([[B("🔄 Atualizar", callback_data="m:party")],
                                 [B("🚪 Sair do grupo", callback_data="m:party:leave")], BACK]))


# ---------------- dungeons ----------------
async def m_dungeons(q, ctx, p):
    await q.answer()
    rows = []
    for did, d in DUNGEONS.items():
        done = "✅ " if did in p["cleared"] else ""
        lock = "" if p["level"] >= d["min_level"] else "🔒 "
        rows.append([B(f"{done}{lock}{d['name']} · Lv {d['min_level']}+ · {TOWNS[d['town']]['name']}",
                       callback_data=f"m:dg:{did}")])
    rows.append(BACK)
    await safe_edit(q, "🏰 <b>Masmorras</b>\nCada uma tem vários andares e um chefe. Ir sozinho vai ser mais difícil, mas dá mais XP.\n\n"
                       f"(monstros +{int((SOLO_DUNGEON_MULT - 1) * 100)}% HP & ataque, "
                       f"+{int((SOLO_DUNGEON_XP_BONUS - 1) * 100)}% XP).", KB(rows), town=p["town"])


async def m_dg(q, ctx, p, did):
    await q.answer()
    d = DUNGEONS[did]
    boss = ", ".join(MONSTERS[b]["name"] for b in d["boss"])
    mons = ", ".join(MONSTERS[m]["name"] for m in d["monsters"])
    text = (f"🏰 <b>{d['name']}</b>\nMasmorra próxima a {TOWNS[d['town']]['name']} · nível recomendado {d['min_level']}+\n"
            f"Andares: {d['floors']} (last floor = boss)\n\n👹 Monstros: {mons}\n💀 Chefão: <b>{boss}</b>")
    rows = []
    if p["town"] != d["town"]:
        text += f"\n\n📍 Você precisa estar em <b>{TOWNS[d['town']]['name']}</b> para entrar."
        if p["level"] >= TOWNS[d["town"]]["min_level"]:
            rows.append([B(f"🗺️ Viajar para {TOWNS[d['town']]['name']}", callback_data=f"m:travel:{d['town']}")])
    else:
        rows.append([B("🧍 Entrar sozinho (mais difícil)", callback_data=f"m:dgo:{did}:solo")])
        party = db.party_of(p["user_id"])
        if party and party["leader_id"] == p["user_id"]:
            rows.append([B("👥 Entrar com grupo", callback_data=f"m:dgo:{did}:party")])
        elif party:
            text += "\n\nApenas o 👑 líder do grupo pode liderar a party."
    rows.append([B("⬅️ Masmorras", callback_data="m:dungeons")])
    await safe_edit(q, text, KB(rows), image="dg:" + did)   # the dungeon's picture, when there is one


def floor_enemies(d, floor, n):
    if floor >= d["floors"]:
        return list(d["boss"])
    k = random.randint(1, min(4, 2 + n // 2))
    return random.choices(d["monsters"], k=k)


async def m_dgo(q, ctx, p, did, mode):
    uid = p["user_id"]
    d = DUNGEONS[did]
    if battle_of(uid):
        await q.answer("Você já está em uma batalha.", show_alert=True)
        return
    if mode == "party":
        party = db.party_of(uid)
        if not party or party["leader_id"] != uid:
            await q.answer("Apenas o líder do grupo pode fazer isso.", show_alert=True)
            return
        members = [db.get_player(m) for m in db.party_members(party["id"])]
    else:
        members = [p]
    problems = []
    for m in members:
        if m["town"] != d["town"]:
            problems.append(f"{m['name']} não está em {TOWNS[d['town']]['name']}")
        if m["hp"] <= 0:
            problems.append(f"{m['name']} está desmaiado! Use uma Phoenix Down ou vá descansar no hotel.")
        if battle_of(m["user_id"]):
            problems.append(f"{m['name']} está em outra batalha")
        if m["level"] < d["min_level"]:
            problems.append(f"{m['name']} está abaixo do nível recomendado {d['min_level']}")
    if problems:
        await q.answer("Não pode se juntar:\n" + "\n".join(problems)[:190], show_alert=True)
        return
    n = len(members)
    solo = n == 1
    hp_scale = (SOLO_DUNGEON_MULT if solo else 1 + PARTY_HP_PER_EXTRA * (n - 1)) * DUNGEON_HP_MULT
    atk_scale = (SOLO_DUNGEON_MULT if solo else 1.0) * DUNGEON_ATK_MULT
    b = new_battle("dungeon", members, floor_enemies(d, 1, n), uid, hp_scale, atk_scale, did, 1, solo)
    await q.answer()
    b.msgs[uid] = (q.message.chat.id, q.message.message_id)  # leader's menu message becomes the battle
    for m in members:
        if m["user_id"] != uid:
            await notify(ctx.bot, m["user_id"], f"🏰 {esc(p['name'])} lidera o grupo na masmorra <b>{d['name']}</b>!")
    await push_battle(ctx, b, intro=True)


# ---------------- hunting ----------------
async def m_hunt(q, ctx, p):
    uid = p["user_id"]
    if battle_of(uid):
        await q.answer("Você já está em uma batalha.", show_alert=True)
        return
    if p["hp"] <= 0:
        await q.answer("Você está desmaiado! Descanse no hotel ou use uma Phoenix Down.", show_alert=True)
        return
    zone = TOWNS[p["town"]]["hunt"]
    b = new_battle("hunt", [p], [random.choice(zone["monsters"])], uid)   # one monster at a time
    await q.answer()
    b.msgs[uid] = (q.message.chat.id, q.message.message_id)  # reuse this message for the battle
    await push_battle(ctx, b, intro=True)


MENU = {"main": m_main, "status": m_status, "inv": m_inv, "item": m_item, "use": m_use, "equip": m_equip,
        "sell": m_sell, "inn": m_inn, "shop": m_shop, "shopitem": m_shopitem, "buy": m_buy,
        "travel": m_travel, "rank": m_rank, "party": m_party, "dungeons": m_dungeons, "dg": m_dg,
        "dgo": m_dgo, "hunt": m_hunt}


# ============================================================ battle
def new_battle(kind, players, enemies, leader, hp_scale=1.0, atk_scale=1.0, dungeon=None, floor=0, solo=True):
    bid = _next_bid[0]
    _next_bid[0] += 1
    b = Battle(bid, kind, players, enemies, leader, hp_scale, atk_scale, dungeon, floor, solo)
    BATTLES[bid] = b
    b.image = battle_image(b)
    for pl in players:
        IN_BATTLE[pl["user_id"]] = bid
    return b


def battle_image(b):
    """Picture shown during a fight: the first monster that has one (None keeps the current picture)."""
    for e in b.enemies:
        if "mon:" + e["id"] in IMAGES:
            return "mon:" + e["id"]
    return None


def end_battle(b):
    if b.job:
        b.job.schedule_removal()
        b.job = None
    for uid in list(b.players):
        if IN_BATTLE.get(uid) == b.id:
            IN_BATTLE.pop(uid, None)
    BATTLES.pop(b.id, None)


def battle_title(b):
    if b.dungeon:
        d = DUNGEONS[b.dungeon]
        fl = "BOSS" if b.floor >= d["floors"] else f"Floor {b.floor}/{d['floors']}"
        return f"🏰 <b>{d['name']}</b> — {fl}"
    town = TOWNS[db.get_player(b.leader_id)["town"]]
    return f"🌾 <b>{town['hunt']['name']}</b>"


def render_battle(b, uid, sub=None):
    """Returns (text, keyboard) for a given viewer. sub = None|'atk'|'abil'|'item'|('ab',id)|('it',id)"""
    lines = [battle_title(b)]
    if b.state == "fighting":
        lines[0] += f" · Round {b.round}"
    lines.append("")
    for i, e in enumerate(b.enemies):
        if e["hp"] > 0:
            lines.append(f"👹 {e['name']}  {bar(e['hp'], e['max_hp'])} {e['hp']}/{e['max_hp']}")
        else:
            lines.append(f"💀 <s>{e['name']}</s>")
    if b.queue and b.state == "fighting":
        lines.append(f"⏳ Ainda vêm: {len(b.queue)} monstro(s)")
    lines.append("")
    for f in b.players.values():
        mark = ""
        if b.state == "fighting" and f["hp"] > 0 and len(b.players) > 1:
            mark = " ✅" if f["uid"] in b.actions else " ⏳"
        hp = "KO" if f["hp"] <= 0 else f"❤️ {f['hp']}/{f['max_hp']}"
        mp = f" 🔷 {f['mp']}/{f['max_mp']}" if f["max_mp"] else ""
        lines.append(f"{CLASSES[f['cls']]['emoji']} <b>{esc(f['name'])}</b> {hp}{mp}{mark}")
    if b.log:
        lines.append("\n" + "\n".join(b.log[-12:]))

    me = b.players.get(uid)
    rows = []
    if b.state == "fighting":
        if me["hp"] <= 0:
            lines.append("\n💀 Foste de arrasta! Espere que um aliado te reviva.")
        elif uid in b.actions:
            waiting = ", ".join(esc(f["name"]) for f in b.waiting_for())
            lines.append(f"\n✅ Ação selecionada. Esperando: {waiting}" +
                         (f" (auto-defend after {ROUND_TIMEOUT}s)" if len(b.players) > 1 else ""))
        else:
            lines.append("\n▶️ <b>Escolha sua ação</b>")
            rows = battle_keyboard(b, me, sub)
    elif b.state == "between":
        d = DUNGEONS[b.dungeon]
        nxt = "the BOSS" if b.floor + 1 >= d["floors"] else f"floor {b.floor + 1}"
        if uid == b.leader_id:
            lines.append(f"\nAndar limpo! Vai continuar para {nxt}? Você pode usar itens do 🎒 Inventário antes.")
            rows = [[B(f"⬇️ Ir para o andar {nxt}", callback_data=f"b:{b.id}:next")],
                    [B("🎒 Inventário", callback_data="m:inv"), B("🚪 Sair", callback_data=f"b:{b.id}:leave")]]
        else:
            lines.append("\nAndar limpo! Esperando pelo líder. Você pode usar itens do 🎒 Inventário.")
            rows = [[B("🎒 Inventário", callback_data="m:inv")]]
    return "\n".join(lines), KB(rows) if rows else None


def battle_keyboard(b, me, sub):
    bid = b.id
    back = [B("⬅️ Voltar", callback_data=f"b:{bid}:menu")]
    if sub == "atk":
        return [[B(f"🎯 {e['name']}", callback_data=f"b:{bid}:atk:{i}")]
                for i, e in enumerate(b.enemies) if e["hp"] > 0] + [back]
    if sub == "abil":
        pl = {"cls": me["cls"], "level": me["level"]}
        rows = []
        for aid in P.abilities_for(pl):
            a = ABILITIES[aid]
            cost = f" ({a['mp']} MP)" if a["mp"] else (" (HP)" if a.get("hp_cost") else "")
            ok = me["mp"] >= a["mp"]
            rows.append([B(("" if ok else "🚫 ") + a["name"] + cost, callback_data=f"b:{bid}:ab:{aid}")])
        return rows + [back]
    if sub == "item":
        inv = db.inventory(me["uid"])
        rows = [[B(f"{ITEMS[i]['name']} ×{n}", callback_data=f"b:{bid}:it:{i}")]
                for i, n in inv.items() if ITEMS[i]["type"] == "consumable" and not ITEMS[i].get("field_only")]
        return (rows or [[B("(no usable items)", callback_data=f"b:{bid}:menu")]]) + [back]
    if isinstance(sub, tuple):
        kind, xid = sub
        tgt = target_type(kind, xid)
        if tgt == "enemy":
            return [[B(f"🎯 {e['name']}", callback_data=f"b:{bid}:{kind}:{xid}:e{i}")]
                    for i, e in enumerate(b.enemies) if e["hp"] > 0] + [back]
        dead_ok = tgt == "ko_ally"
        return [[B(f"💚 {f['name']}", callback_data=f"b:{bid}:{kind}:{xid}:p{f['uid']}")]
                for f in b.players.values() if (f["hp"] <= 0) == dead_ok] + [back]
    rows = [[B("⚔️ Atacar", callback_data=f"b:{bid}:atk"), B("✨ Habilidades", callback_data=f"b:{bid}:abil")],
            [B("🎒 Item", callback_data=f"b:{bid}:item"), B("🛡️ Defender", callback_data=f"b:{bid}:def")]]
    can_flee = not b.has_boss() and (b.kind == "hunt" or me["uid"] == b.leader_id)
    if can_flee:
        rows.append([B("🏃 Fugir" if b.kind == "hunt" else "🏃 Corre galera!", callback_data=f"b:{bid}:flee")])
    return rows


def target_type(kind, xid):
    if kind == "ab":
        a = ABILITIES[xid]
        if a["kind"] == "revive":
            return "ko_ally"
        return {"enemy": "enemy", "ally": "ally"}.get(a["target"])
    it = ITEMS[xid]
    if it["effect"] == "revive":
        return "ko_ally"
    if it["effect"] in ("heal", "mp", "full"):
        return "ally"
    return None


async def push_battle(ctx, b, intro=False):
    """Send/edit the battle screen for every member."""
    for uid in list(b.players):
        text, kb = render_battle(b, uid)
        pl = db.get_player(uid)
        if intro and b.round == 1 and not b.log:
            names = ", ".join(e["name"] for e in b.enemies)
            text = f"⚠️ <b>{names}</b> apareceu!\n\n" + text
        sent = False
        if uid in b.msgs:  # always reuse the same message, so screens don't pile up
            chat_id, mid = b.msgs[uid]
            where = await show_screen(ctx.bot, chat_id, mid, text, kb, battle_image(b))
            if where:
                b.msgs[uid] = where
                sent = True
            else:
                await _delete(ctx.bot, chat_id, mid)
        if not sent:
            try:
                m = await send_screen(ctx.bot, pl["chat_id"], text, kb, battle_image(b))
                b.msgs[uid] = (m.chat_id, m.message_id)
            except (Forbidden, BadRequest) as e:
                log.warning("battle push to %s failed: %s", uid, e)
    schedule_timeout(ctx, b)


def schedule_timeout(ctx, b):
    if b.state != "fighting" or len(b.players) < 2 or ctx.job_queue is None:
        return
    if b.job and b.job.data.get("round") == b.round:
        return
    if b.job:
        b.job.schedule_removal()
    b.job = ctx.job_queue.run_once(round_timeout, ROUND_TIMEOUT, data={"bid": b.id, "round": b.round})


async def round_timeout(ctx: ContextTypes.DEFAULT_TYPE):
    data = ctx.job.data
    b = BATTLES.get(data["bid"])
    if not b or b.state != "fighting" or b.round != data["round"]:
        return
    b.job = None
    await resolve_and_push(ctx, b)


def sync_players(b):
    for uid, f in b.players.items():
        p = db.get_player(uid)
        p["hp"], p["mp"] = f["hp"], f["mp"]
        db.save_player(p)


async def resolve_and_push(ctx, b):
    b.resolve(INV)
    sync_players(b)
    if b.state == "won":
        await on_victory(ctx, b)
    elif b.state == "lost":
        await on_defeat(ctx, b)
    else:
        await push_battle(ctx, b)


async def on_victory(ctx, b):
    xp, gil, _ = b.rewards()
    if b.kind == "dungeon" and b.solo:
        xp = int(xp * SOLO_DUNGEON_XP_BONUS)
    d = DUNGEONS.get(b.dungeon) if b.dungeon else None
    last_floor = d is not None and b.floor >= d["floors"]
    reward_lines = {}
    for uid, f in b.players.items():
        p = db.get_player(uid)
        out = [f"💰 +{gil} gil"]
        p["gil"] += gil
        p["kills"] += len(b.fallen) + len(b.enemies)
        if f["hp"] > 0:            # only standing members earn XP
            ups = P.gain_xp(p, xp)
            out.insert(0, f"⭐ +{xp} XP")
            if ups:
                # keep the fighter in step for the next dungeon floor
                f.update({k: v for k, v in fighter_from_player(p).items() if k != "flags"})
                out.append("💖 HP e MP totalmente restaurados!")
            for lv in ups:
                out.append(f"🆙 <b>Level {lv}!</b>")
                for ab in P.new_abilities_at(p["cls"], lv):
                    out.append(f"✨ Learned <b>{ab}</b>!")
        else:
            out.insert(0, "⭐ No XP (KO'd)")
        _, _, drops = b.rewards()   # each member rolls their own drops
        for it in drops:
            db.add_item(uid, it)
            out.append(f"🎁 {ITEMS[it]['name']}")
        if last_floor and b.dungeon not in p["cleared"]:
            p["cleared"].append(b.dungeon)
            out.append(f"🏆 <b>{d['name']} limpo!</b>")
        db.save_player(p)
        reward_lines[uid] = out

    if last_floor or b.kind == "hunt":
        msgs = dict(b.msgs)
        end_battle(b)
    else:
        b.state = "between"
        msgs = b.msgs

    for uid in b.players:
        text, kb = render_battle(b, uid)
        text += "\n\n" + "\n".join(reward_lines[uid])
        if b.kind == "hunt":
            kb = KB([[B("⚔️ Caçar", callback_data="m:hunt"), B("🏘️ Cidade", callback_data="m:main")]])
        elif last_floor:
            text += f"\n\n🎉 O grupo vitorioso retornou para {TOWNS[d['town']]['name']} !"
            kb = KB([[B("🏘️ Cidade", callback_data="m:main")]])
        where = await edit_or_send(ctx, uid, msgs.get(uid), text, kb, image="victory")
        if where and b.state == "between":
            b.msgs[uid] = where


async def on_defeat(ctx, b):
    msgs = dict(b.msgs)
    end_battle(b)
    for uid in b.players:
        p = db.get_player(uid)
        lost = int(p["gil"] * DEATH_GIL_LOSS)
        p["gil"] -= lost
        p["hp"] = 1
        db.save_player(p)
        text, _ = render_battle(b, uid)
        text += (f"\n\n☠️ Você foi arrastado por um aventureiro e está em {TOWNS[p['town']]['name']} com 1 HP. "
                 f"Seu bolso furou e você perdeu {lost} gil enquanto fugia.")
        await edit_or_send(ctx, uid, msgs.get(uid), text, KB([[B("🏘️ Cidade", callback_data="m:main")]]),
                           image="defeat")


async def edit_or_send(ctx, uid, msg, text, kb, image=None):
    """Show a screen in the player's battle message (or a new one). Returns where it is shown."""
    if msg:
        where = await show_screen(ctx.bot, msg[0], msg[1], text, kb, image)
        if where:
            return where
        await _delete(ctx.bot, msg[0], msg[1])
    p = db.get_player(uid)
    if p:
        try:
            m = await send_screen(ctx.bot, p["chat_id"], text, kb, image)
            return m.chat_id, m.message_id
        except (Forbidden, BadRequest) as e:
            log.warning("notify %s failed: %s", uid, e)
    return None


async def on_battle_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    uid = q.from_user.id
    parts = q.data.split(":")
    bid, action, args = int(parts[1]), parts[2], parts[3:]
    b = BATTLES.get(bid)
    if not b or uid not in b.players:
        await q.answer("This battle is over.", show_alert=False)
        p = db.get_player(uid)
        if p:
            await show_main(q, p)
        return
    b.msgs[uid] = (q.message.chat.id, q.message.message_id)
    me = b.players[uid]

    if action == "show":
        await q.answer()
        text, kb = render_battle(b, uid)
        await safe_edit(q, text, kb)
        return

    if b.state == "between":
        await q.answer()
        if uid != b.leader_id:
            return
        if action == "next":
            d = DUNGEONS[b.dungeon]
            alive = [db.get_player(u) for u in b.order]
            floor = b.floor + 1
            b.new_wave(alive, floor_enemies(d, floor, len(alive)), floor)
            b.image = battle_image(b)
            await push_battle(ctx, b, intro=True)
        elif action == "leave":
            msgs = dict(b.msgs)
            end_battle(b)
            for u in b.players:
                await edit_or_send(ctx, u, msgs.get(u), f"🚪 O grupo deixa {DUNGEONS[b.dungeon]['name']} com o rabo entre as pernas.",
                                   KB([[B("🏘️ Cidade", callback_data="m:main")]]))
        return

    if b.state != "fighting" or me["hp"] <= 0 or uid in b.actions:
        await q.answer("Aguardando o turno para finalizar…")
        return

    action_obj = None
    if action == "menu":
        await q.answer()
        return await safe_edit(q, *render_battle(b, uid))
    if action in ("atk", "abil", "item") and not args:
        if action == "atk" and len(b.alive_enemies()) == 1:
            action_obj = {"type": "attack", "target": b.enemies.index(b.alive_enemies()[0])}
        else:
            await q.answer()
            return await safe_edit(q, *render_battle(b, uid, sub=action))
    elif action == "atk":
        action_obj = {"type": "attack", "target": int(args[0])}
    elif action == "def":
        action_obj = {"type": "defend"}
    elif action in ("ab", "it"):
        xid = args[0]
        if action == "ab":
            a = ABILITIES[xid]
            if me["mp"] < a["mp"]:
                await q.answer("Ta sem mana!", show_alert=True)
                return
            if a["kind"] == "flee":
                return await do_flee(q, ctx, b, uid, guaranteed=True)
        else:
            if db.qty(uid, xid) <= 0:
                await q.answer("Nada restou para o beta!", show_alert=True)
                return
        tgt = target_type(action, xid)
        target = None
        if len(args) > 1:
            t = args[1]
            target = int(t[1:])
        elif tgt == "enemy" and len(b.alive_enemies()) > 1:
            await q.answer()
            return await safe_edit(q, *render_battle(b, uid, sub=(action, xid)))
        elif tgt == "enemy":
            target = b.enemies.index(b.alive_enemies()[0])
        elif tgt in ("ally", "ko_ally") and len(b.players) > 1:
            await q.answer()
            return await safe_edit(q, *render_battle(b, uid, sub=(action, xid)))
        elif tgt == "ko_ally":
            await q.answer("Ninguém para reviver, ainda bem.", show_alert=True)
            return
        elif tgt == "ally":
            target = uid
        action_obj = {"type": "ability" if action == "ab" else "item", "id": xid, "target": target}
    elif action == "flee":
        return await do_flee(q, ctx, b, uid)

    if not action_obj:
        await q.answer()
        return
    await q.answer()
    if b.submit(uid, action_obj):
        await resolve_and_push(ctx, b)
    else:
        await push_battle(ctx, b)


async def do_flee(q, ctx, b, uid, guaranteed=False):
    if b.has_boss():
        await q.answer("Se ferrou, não da pra fugir de um chefão!", show_alert=True)
        return
    if b.kind == "dungeon" and uid != b.leader_id:
        await q.answer("Apenas o líder pode escolher fugir da masmorra com o grupo.", show_alert=True)
        return
    await q.answer()
    if b.try_flee(uid, guaranteed):
        if guaranteed:
            ab = ABILITIES["smoke"]
            b.players[uid]["mp"] -= ab["mp"]
        sync_players(b)
        msgs = dict(b.msgs)
        end_battle(b)
        where = f" e saiu da {DUNGEONS[b.dungeon]['name']}" if b.dungeon else ""
        for u in b.players:
            await edit_or_send(ctx, u, msgs.get(u), f"🏃 O grupo escapou{where}!",
                               KB([[B("🏘️ Cidade", callback_data="m:main")]]))
        return
    if b.submit(uid, {"type": "noop"}):
        await resolve_and_push(ctx, b)
    else:
        await push_battle(ctx, b)


# ============================================================ app
async def on_error(update, ctx: ContextTypes.DEFAULT_TYPE):
    """Any unexpected error: write it to bot.log and tell the player instead of going silent."""
    log.error("Unhandled error", exc_info=ctx.error)
    if isinstance(ctx.error, NetworkError) and not isinstance(ctx.error, BadRequest):
        return   # temporary connection problem; Telegram will deliver the next tap normally
    try:
        chat = update.effective_chat if isinstance(update, Update) else None
        if chat:
            await ctx.bot.send_message(chat.id, "⚠️ Ops, algo deu errado. Use /menu para continuar.")
    except Exception:
        pass


def main():
    token = os.environ.get("BOT_TOKEN", "").strip()
    if not token or token.startswith("PASTE"):
        raise SystemExit("BOT_TOKEN not found. Open the .env file and paste your token from @BotFather after BOT_TOKEN=")
    load_city_images()
    app = (Application.builder().token(token)
           .read_timeout(30).write_timeout(30).media_write_timeout(90).connect_timeout(15).build())
    app.add_error_handler(on_error)
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("menu", cmd_menu))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("join", cmd_join))
    app.add_handler(CommandHandler("p", cmd_party_chat))
    app.add_handler(CallbackQueryHandler(on_class_cb, pattern=r"^c:"))
    app.add_handler(CallbackQueryHandler(on_slot_cb, pattern=r"^s:"))
    app.add_handler(CallbackQueryHandler(on_menu_cb, pattern=r"^m:"))
    app.add_handler(CallbackQueryHandler(on_battle_cb, pattern=r"^b:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    log.info("Grande Fantasia bot running")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
