"""
Grande Fantasia — RPG for Telegram.

Put your token in the .env file (BOT_TOKEN=...) and run:  python bot.py
"""
import html
import logging
import os
import random
import re

from dotenv import load_dotenv

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as KB, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler,
                          filters)

from game import player as P
from game.combat import Battle
from game.data import (ABILITIES, CLASSES, DEATH_GIL_LOSS, DUNGEONS, ITEMS, MONSTERS, PARTY_HP_PER_EXTRA,
                       PARTY_MAX, ROUND_TIMEOUT, SOLO_DUNGEON_MULT, SOLO_DUNGEON_XP_BONUS, TOWN_ORDER, TOWNS)
from game.db import DB

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))  # reads BOT_TOKEN from .env

logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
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


async def safe_edit(q, text, kb=None):
    try:
        await q.edit_message_text(text, parse_mode=H, reply_markup=kb, disable_web_page_preview=True)
    except BadRequest as e:
        if "not modified" not in str(e).lower():
            await q.message.reply_text(text, parse_mode=H, reply_markup=kb)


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
        text += f"\n\n⚔️ You are currently in <b>{where}</b>."
        rows = [[B("⚔️ Return to battle", callback_data=f"b:{b.id}:show")],
                [B("🎒 Inventory", callback_data="m:inv"), B("📊 Status", callback_data="m:status")]]
        return text, KB(rows)
    rows = [[B(f"⚔️ Hunt · {t['hunt']['name']}", callback_data="m:hunt")],
            [B("🏰 Dungeons", callback_data="m:dungeons"), B("🗺️ Travel", callback_data="m:travel")],
            [B(f"🏨 Inn · {t['inn']} gil", callback_data="m:inn"), B("🛒 Shop", callback_data="m:shop")],
            [B("🎒 Inventory", callback_data="m:inv"), B("📊 Status", callback_data="m:status")],
            [B("👥 Party", callback_data="m:party"), B("🏆 Ranking", callback_data="m:rank")]]
    return text, KB(rows)


BACK = [B("⬅️ Back", callback_data="m:main")]


# ============================================================ character creation
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.message.reply_text("⚔️ Send me a private message to play! Use /p in DM to talk to your party.")
        return
    u = update.effective_user
    p = db.get_player(u.id)
    if p:
        p["chat_id"], p["username"] = update.effective_chat.id, u.username
        db.save_player(p)
        text, kb = main_menu(p)
        await update.message.reply_text(text, parse_mode=H, reply_markup=kb)
        return
    ctx.user_data["await"] = "name"
    await update.message.reply_text(
        "⚔️ <b>GRANDE FANTASIA</b> ⚔️\n\n🌙 <b>The Red Wings return to Baron…</b>\n\n"
        "A new hero is needed. What is your name, adventurer?\n<i>(2–12 letters/numbers)</i>", parse_mode=H)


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
    if ctx.user_data.get("await") == "name":
        name = update.message.text.strip()
        if not re.fullmatch(r"[\w ]{2,12}", name):
            await update.message.reply_text("Please use 2–12 letters, numbers or spaces.")
            return
        if db.name_taken(name):
            await update.message.reply_text("That name is already taken. Try another.")
            return
        ctx.user_data["new_name"] = name
        ctx.user_data["await"] = None
        await update.message.reply_text(f"Welcome, <b>{esc(name)}</b>. Choose your class:", parse_mode=H,
                                        reply_markup=class_picker())
        return
    if db.get_player(update.effective_user.id):
        await update.message.reply_text("Use /menu to open the game menu, /p &lt;text&gt; to talk to your party.",
                                        parse_mode=H)


async def on_class_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    _, action, cid = q.data.split(":")
    u = q.from_user
    if db.get_player(u.id):
        await safe_edit(q, "You already have a character. Use /menu.")
        return
    if "new_name" not in ctx.user_data:
        await safe_edit(q, "Send /start to begin.")
        return
    if action == "list" or cid not in CLASSES:
        await safe_edit(q, "Choose your class:", class_picker())
        return
    c = CLASSES[cid]
    if action == "view":
        lv1 = {k: c[k][0] for k in ("hp", "mp", "atk", "def", "mag", "agi")}
        abil = [f"{a['name']} (Lv {a['level']})" for a in ABILITIES.values() if cid in a["classes"]]
        text = (f"{c['emoji']} <b>{c['name']}</b>\n<i>{c['desc']}</i>\n\n"
                f"HP {lv1['hp']} · MP {lv1['mp']} · ATK {lv1['atk']} · DEF {lv1['def']} · "
                f"MAG {lv1['mag']} · AGI {lv1['agi']}\n"
                f"Starts with: {ITEMS[c['start']['weapon']]['name']}, {ITEMS[c['start']['armor']]['name']}\n\n"
                f"<b>Abilities:</b> {', '.join(abil)}")
        await safe_edit(q, text, KB([[B("✅ Choose this class", callback_data=f"c:ok:{cid}")],
                                     [B("⬅️ Other classes", callback_data="c:list:x")]]))
    elif action == "ok":
        name = ctx.user_data.pop("new_name")
        start = c["start"]
        tmp = {"cls": cid, "level": 1, "weapon": start["weapon"], "armor": start["armor"]}
        s = P.stats(tmp)
        db.create_player(u.id, q.message.chat.id, u.username, name, cid, s["max_hp"], s["max_mp"],
                         start["weapon"], start["armor"])
        db.add_item(u.id, "potion", 3)
        db.add_item(u.id, "phoenix_down", 1)
        p = db.get_player(u.id)
        text, kb = main_menu(p)
        await safe_edit(q, f"✨ <b>{esc(name)} the {c['name']}</b> arrives in Baron with 200 gil, "
                           f"3 Potions and a Phoenix Down.\n\n" + text, kb)


# ============================================================ commands
async def cmd_menu(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p = db.get_player(update.effective_user.id)
    if not p:
        await update.message.reply_text("Send /start to create your hero.")
        return
    p["chat_id"] = update.effective_chat.id
    db.save_player(p)
    text, kb = main_menu(p)
    await update.message.reply_text(text, parse_mode=H, reply_markup=kb)


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "⚔️ <b>Grande Fantasia</b>\n\n<b>Commands</b>\n"
        "/start – create your hero\n/menu – open the game menu\n"
        "/join CODE – join a party\n/p text – message your party\n/help – this help\n\n"
        "<b>How to play</b>\nHunt around each town for XP, gil and items. Rest at the inn. "
        "Buy gear in shops. Travel to new towns as you level up. Clear the 5 dungeons solo (harder) "
        f"or in a party of up to {PARTY_MAX}.", parse_mode=H)


async def cmd_join(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p = db.get_player(uid)
    if not p:
        await update.message.reply_text("Send /start to create your hero first.")
        return
    if not ctx.args:
        await update.message.reply_text("Usage: /join CODE")
        return
    if db.party_of(uid):
        await update.message.reply_text("You're already in a party. Leave it first (👥 Party menu).")
        return
    if battle_of(uid):
        await update.message.reply_text("Finish your current battle first.")
        return
    party = db.party_by_code(ctx.args[0])
    if not party:
        await update.message.reply_text("No party with that code.")
        return
    members = db.party_members(party["id"])
    if len(members) >= PARTY_MAX:
        await update.message.reply_text(f"That party is full ({PARTY_MAX} members).")
        return
    db.join_party(party["id"], uid)
    for m in members:
        await notify(ctx.bot, m, f"👥 <b>{esc(p['name'])}</b> ({cls_name(p['cls'])} Lv {p['level']}) "
                                 f"joined the party!")
    await update.message.reply_text("👥 You joined the party! Open /menu → Party to see your companions.")


async def cmd_party_chat(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    p = db.get_player(uid)
    party = db.party_of(uid) if p else None
    if not party:
        await update.message.reply_text("You're not in a party.")
        return
    msg = " ".join(ctx.args)
    if not msg:
        await update.message.reply_text("Usage: /p your message")
        return
    for m in db.party_members(party["id"]):
        if m != uid:
            await notify(ctx.bot, m, f"💬 <b>{esc(p['name'])}</b>: {esc(msg)}")
    await update.message.reply_text("💬 Sent to your party.")


# ============================================================ menu callbacks
async def on_menu_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    uid = q.from_user.id
    p = db.get_player(uid)
    if not p:
        await q.answer("Send /start first", show_alert=True)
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
    text, kb = main_menu(p)
    await safe_edit(q, text, kb)


async def m_status(q, ctx, p):
    await q.answer()
    s = P.stats(p)
    abil = [ABILITIES[a]["name"] + (f" ({ABILITIES[a]['mp']} MP)" if ABILITIES[a]["mp"] else "")
            for a in P.abilities_for(p)]
    cleared = [DUNGEONS[d]["name"] for d in p["cleared"] if d in DUNGEONS]
    text = (f"📊 <b>{esc(p['name'])}</b> — {cls_name(p['cls'])} Lv {p['level']}\n\n"
            f"❤️ HP {p['hp']}/{s['max_hp']}\n🔷 MP {p['mp']}/{s['max_mp']}\n"
            f"⚔️ ATK {s['atk']}   🛡️ DEF {s['def']}\n✨ MAG {s['mag']}   🔰 MDEF {s['mdef']}\n💨 AGI {s['agi']}\n\n"
            f"🗡️ {ITEMS[p['weapon']]['name'] if p['weapon'] else '—'}\n"
            f"🥋 {ITEMS[p['armor']]['name'] if p['armor'] else '—'}\n\n"
            f"<b>Abilities:</b> {', '.join(abil) or '—'}\n"
            f"<b>Dungeons cleared:</b> {', '.join(cleared) or '—'}\n"
            f"<b>Monsters defeated:</b> {p['kills']}")
    await safe_edit(q, text, KB([BACK]))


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
    text = "🎒 <b>Inventory</b>\n" + ("Tap an item." if inv else "Empty.") + \
           f"\n\nEquipped: 🗡️ {ITEMS[p['weapon']]['name']} · 🥋 {ITEMS[p['armor']]['name']}"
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
            rows.append([B("🛡️ Equip", callback_data=f"m:equip:{iid}")])
    rows.append([B(f"💰 Sell for {it['price'] // 2} gil", callback_data=f"m:sell:{iid}")])
    rows.append([B("⬅️ Inventory", callback_data="m:inv")])
    extra = ""
    if it["type"] in ("weapon", "armor"):
        extra = f"\nUsable by: {users_for(it['type'], it['cat'])}"
    await safe_edit(q, f"<b>{it['name']}</b> ×{n}\n{item_desc(iid)}{extra}", KB(rows))


async def m_use(q, ctx, p, iid):
    if busy_fighting(p["user_id"]):
        await q.answer("Use items from the battle menu during a fight.", show_alert=True)
        return
    it = ITEMS[iid]
    s = P.stats(p)
    eff = it["effect"]
    if p["hp"] <= 0 and eff != "revive":
        await q.answer("You're KO'd! Use a Phoenix Down or rest at the inn.", show_alert=True)
        return
    if eff == "revive" and p["hp"] > 0:
        await q.answer("You're not KO'd.", show_alert=True)
        return
    if not db.remove_item(p["user_id"], iid):
        await q.answer("You don't have that.", show_alert=True)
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
    await q.answer(f"Used {it['name']}. HP {p['hp']}/{s['max_hp']} · MP {p['mp']}/{s['max_mp']}", show_alert=True)
    await m_item(q, ctx, p, iid)


async def m_equip(q, ctx, p, iid):
    if busy_fighting(p["user_id"]):
        await q.answer("Not during a fight!", show_alert=True)
        return
    it = ITEMS[iid]
    if not P.can_equip(p["cls"], iid) or not db.remove_item(p["user_id"], iid):
        await q.answer("Can't equip that.", show_alert=True)
        return
    slot = it["type"]
    old = p[slot]
    if old:
        db.add_item(p["user_id"], old)
    p[slot] = iid
    s = P.stats(p)
    p["hp"], p["mp"] = min(p["hp"], s["max_hp"]), min(p["mp"], s["max_mp"])
    db.save_player(p)
    await q.answer(f"Equipped {it['name']}!")
    await m_inv(q, ctx, p)


async def m_sell(q, ctx, p, iid):
    if busy_fighting(p["user_id"]):
        await q.answer("Not during a fight!", show_alert=True)
        return
    if not db.remove_item(p["user_id"], iid):
        await q.answer("You don't have that.", show_alert=True)
        return
    price = ITEMS[iid]["price"] // 2
    p["gil"] += price
    db.save_player(p)
    await q.answer(f"Sold for {price} gil.")
    await m_item(q, ctx, p, iid) if db.qty(p["user_id"], iid) else await m_inv(q, ctx, p)


# ---------------- inn ----------------
async def m_inn(q, ctx, p, confirm=None):
    if battle_of(p["user_id"]):
        await q.answer("You can't rest while in battle or inside a dungeon.", show_alert=True)
        return
    t = TOWNS[p["town"]]
    s = P.stats(p)
    if confirm != "ok":
        await q.answer()
        text = (f"🏨 <b>Inn of {t['name']}</b>\n\n“Welcome! A night's stay is <b>{t['inn']} gil</b>.”\n\n"
                f"❤️ {p['hp']}/{s['max_hp']}  🔷 {p['mp']}/{s['max_mp']}  💰 {p['gil']} gil")
        await safe_edit(q, text, KB([[B(f"🛏️ Stay the night ({t['inn']} gil)", callback_data="m:inn:ok")], BACK]))
        return
    if p["gil"] < t["inn"]:
        # never soft-lock a broke hero: a free night in the stable restores half
        p["hp"] = max(p["hp"], s["max_hp"] // 2)
        p["mp"] = max(p["mp"], s["max_mp"] // 2)
        db.save_player(p)
        await q.answer("“No gil? You can sleep in the stable for free.” HP/MP restored to half.", show_alert=True)
    else:
        p["gil"] -= t["inn"]
        p["hp"], p["mp"] = s["max_hp"], s["max_mp"]
        db.save_player(p)
        await q.answer("🎶 You slept well. HP and MP fully restored!", show_alert=True)
    text, kb = main_menu(p)
    await safe_edit(q, text, kb)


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
    await safe_edit(q, f"🛒 <b>{t['name']} Shop</b>\n💰 You have {p['gil']} gil\n✅ = your class can equip it",
                    KB(rows))


async def m_shopitem(q, ctx, p, iid):
    await q.answer()
    it = ITEMS[iid]
    text = f"<b>{it['name']}</b> — {it['price']} gil\n{item_desc(iid)}"
    if it["type"] in ("weapon", "armor"):
        text += f"\nUsable by: {users_for(it['type'], it['cat'])}"
    text += f"\n\nYou own: {db.qty(p['user_id'], iid)} · 💰 {p['gil']} gil"
    buy = [B("Buy ×1", callback_data=f"m:buy:{iid}:1")]
    if it["type"] == "consumable":
        buy += [B("×5", callback_data=f"m:buy:{iid}:5"), B("×10", callback_data=f"m:buy:{iid}:10")]
    await safe_edit(q, text, KB([buy, [B("⬅️ Shop", callback_data="m:shop")]]))


async def m_buy(q, ctx, p, iid, n):
    n = int(n)
    if iid not in TOWNS[p["town"]]["shop"]:
        await q.answer("Not sold here.", show_alert=True)
        return
    cost = ITEMS[iid]["price"] * n
    if p["gil"] < cost:
        await q.answer(f"Not enough gil ({cost} needed).", show_alert=True)
        return
    p["gil"] -= cost
    db.save_player(p)
    db.add_item(p["user_id"], iid, n)
    await q.answer(f"Bought {n}× {ITEMS[iid]['name']}!")
    await m_shopitem(q, ctx, p, iid)


# ---------------- travel ----------------
async def m_travel(q, ctx, p, dest=None):
    if battle_of(p["user_id"]):
        await q.answer("You can't travel right now.", show_alert=True)
        return
    if dest:
        t = TOWNS[dest]
        if p["level"] < t["min_level"]:
            await q.answer(f"Too dangerous! Reach Lv {t['min_level']} first.", show_alert=True)
            return
        p["town"] = dest
        db.save_player(p)
        await q.answer(f"You arrive in {t['name']}.")
        text, kb = main_menu(p)
        await safe_edit(q, text, kb)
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
    await safe_edit(q, "🗺️ <b>World Map</b>\nWhere to?", KB(rows))


# ---------------- ranking ----------------
async def m_rank(q, ctx, p):
    await q.answer()
    lines = [f"{i + 1}. <b>{esc(r['name'])}</b> — {CLASSES[r['cls']]['name']} Lv {r['level']}"
             for i, r in enumerate(db.top_players())]
    await safe_edit(q, "🏆 <b>Top adventurers</b>\n\n" + "\n".join(lines), KB([BACK]))


# ---------------- party ----------------
async def m_party(q, ctx, p, sub=None):
    uid = p["user_id"]
    party = db.party_of(uid)
    if sub == "create":
        if party:
            await q.answer("Already in a party.")
        else:
            db.create_party(uid)
            await q.answer("Party created!")
        party = db.party_of(uid)
    elif sub == "leave":
        if battle_of(uid):
            await q.answer("You can't leave the party during a battle.", show_alert=True)
            return
        old, rest = db.leave_party(uid)
        await q.answer("You left the party.")
        if old:
            new_leader = db.party_by_code(old["code"])
            for m in rest:
                extra = ""
                if new_leader and new_leader["leader_id"] == m and old["leader_id"] == uid:
                    extra = " You are now the party leader. 👑"
                await notify(ctx.bot, m, f"👥 {esc(p['name'])} left the party.{extra}")
        party = None
    else:
        await q.answer()
    if not party:
        text = ("👥 <b>Party</b>\n\nYou're adventuring alone.\n\n"
                "• Create a party and share its code, or\n• join a friend with <code>/join CODE</code>.\n\n"
                f"Parties hold up to {PARTY_MAX} heroes and tackle dungeons together.")
        await safe_edit(q, text, KB([[B("➕ Create party", callback_data="m:party:create")], BACK]))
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
    text = (f"👥 <b>Party</b> · code <code>{party['code']}</code>\n"
            f"Friends join with <code>/join {party['code']}</code>\n\n" + "\n".join(lines) +
            "\n\n💬 Chat with <code>/p message</code>. The 👑 leader starts dungeons from 🏰 Dungeons; "
            "everyone must be in the dungeon's town.")
    await safe_edit(q, text, KB([[B("🔄 Refresh", callback_data="m:party")],
                                 [B("🚪 Leave party", callback_data="m:party:leave")], BACK]))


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
    await safe_edit(q, "🏰 <b>Dungeons</b>\nEach has several floors and a boss. Solo runs are harder "
                       f"(monsters +{int((SOLO_DUNGEON_MULT - 1) * 100)}% HP & attack, "
                       f"+{int((SOLO_DUNGEON_XP_BONUS - 1) * 100)}% XP).", KB(rows))


async def m_dg(q, ctx, p, did):
    await q.answer()
    d = DUNGEONS[did]
    boss = ", ".join(MONSTERS[b]["name"] for b in d["boss"])
    mons = ", ".join(MONSTERS[m]["name"] for m in d["monsters"])
    text = (f"🏰 <b>{d['name']}</b>\nNear {TOWNS[d['town']]['name']} · recommended Lv {d['min_level']}+\n"
            f"Floors: {d['floors']} (last floor = boss)\n\n👹 Monsters: {mons}\n💀 Boss: <b>{boss}</b>")
    rows = []
    if p["town"] != d["town"]:
        text += f"\n\n📍 You must be in <b>{TOWNS[d['town']]['name']}</b> to enter."
        if p["level"] >= TOWNS[d["town"]]["min_level"]:
            rows.append([B(f"🗺️ Travel to {TOWNS[d['town']]['name']}", callback_data=f"m:travel:{d['town']}")])
    else:
        rows.append([B("🧍 Enter solo (harder)", callback_data=f"m:dgo:{did}:solo")])
        party = db.party_of(p["user_id"])
        if party and party["leader_id"] == p["user_id"]:
            rows.append([B("👥 Enter with party", callback_data=f"m:dgo:{did}:party")])
        elif party:
            text += "\n\nOnly the 👑 party leader can lead the party in."
    rows.append([B("⬅️ Dungeons", callback_data="m:dungeons")])
    await safe_edit(q, text, KB(rows))


def floor_enemies(d, floor, n):
    if floor >= d["floors"]:
        return list(d["boss"])
    k = random.randint(1, min(4, 2 + n // 2))
    return random.choices(d["monsters"], k=k)


async def m_dgo(q, ctx, p, did, mode):
    uid = p["user_id"]
    d = DUNGEONS[did]
    if battle_of(uid):
        await q.answer("You're already in a battle.", show_alert=True)
        return
    if mode == "party":
        party = db.party_of(uid)
        if not party or party["leader_id"] != uid:
            await q.answer("Only the party leader can do that.", show_alert=True)
            return
        members = [db.get_player(m) for m in db.party_members(party["id"])]
    else:
        members = [p]
    problems = []
    for m in members:
        if m["town"] != d["town"]:
            problems.append(f"{m['name']} is not in {TOWNS[d['town']]['name']}")
        if m["hp"] <= 0:
            problems.append(f"{m['name']} is KO'd")
        if battle_of(m["user_id"]):
            problems.append(f"{m['name']} is in another battle")
        if m["level"] < d["min_level"]:
            problems.append(f"{m['name']} is below Lv {d['min_level']}")
    if problems:
        await q.answer("Can't enter:\n" + "\n".join(problems)[:190], show_alert=True)
        return
    n = len(members)
    solo = n == 1
    hp_scale = SOLO_DUNGEON_MULT if solo else 1 + PARTY_HP_PER_EXTRA * (n - 1)
    atk_scale = SOLO_DUNGEON_MULT if solo else 1.0
    b = new_battle("dungeon", members, floor_enemies(d, 1, n), uid, hp_scale, atk_scale, did, 1, solo)
    await q.answer()
    await safe_edit(q, f"🏰 Entering <b>{d['name']}</b>…")
    for m in members:
        if m["user_id"] != uid:
            await notify(ctx.bot, m["user_id"], f"🏰 {esc(p['name'])} leads the party into <b>{d['name']}</b>!")
    await push_battle(ctx, b, intro=True)


# ---------------- hunting ----------------
async def m_hunt(q, ctx, p):
    uid = p["user_id"]
    if battle_of(uid):
        await q.answer("You're already in a battle.", show_alert=True)
        return
    if p["hp"] <= 0:
        await q.answer("You're KO'd! Rest at the inn or use a Phoenix Down.", show_alert=True)
        return
    zone = TOWNS[p["town"]]["hunt"]
    k = random.choices([1, 2, 3], weights=[45, 40, 15])[0]
    b = new_battle("hunt", [p], random.choices(zone["monsters"], k=k), uid)
    await q.answer()
    await safe_edit(q, f"🌾 You head out into <b>{zone['name']}</b>…")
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
    for pl in players:
        IN_BATTLE[pl["user_id"]] = bid
    return b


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
            lines.append("\n💀 You are KO'd. Wait for an ally to revive you.")
        elif uid in b.actions:
            waiting = ", ".join(esc(f["name"]) for f in b.waiting_for())
            lines.append(f"\n✅ Action chosen. Waiting for: {waiting}" +
                         (f" (auto-defend after {ROUND_TIMEOUT}s)" if len(b.players) > 1 else ""))
        else:
            lines.append("\n▶️ <b>Choose your action</b>")
            rows = battle_keyboard(b, me, sub)
    elif b.state == "between":
        d = DUNGEONS[b.dungeon]
        nxt = "the BOSS" if b.floor + 1 >= d["floors"] else f"floor {b.floor + 1}"
        if uid == b.leader_id:
            lines.append(f"\nFloor cleared! Continue to {nxt}? You can use items from 🎒 Inventory first.")
            rows = [[B(f"⬇️ Go to {nxt}", callback_data=f"b:{b.id}:next")],
                    [B("🎒 Inventory", callback_data="m:inv"), B("🚪 Leave dungeon", callback_data=f"b:{b.id}:leave")]]
        else:
            lines.append("\nFloor cleared! Waiting for the leader. You can use items from 🎒 Inventory.")
            rows = [[B("🎒 Inventory", callback_data="m:inv")]]
    return "\n".join(lines), KB(rows) if rows else None


def battle_keyboard(b, me, sub):
    bid = b.id
    back = [B("⬅️ Back", callback_data=f"b:{bid}:menu")]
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
    rows = [[B("⚔️ Attack", callback_data=f"b:{bid}:atk"), B("✨ Abilities", callback_data=f"b:{bid}:abil")],
            [B("🎒 Item", callback_data=f"b:{bid}:item"), B("🛡️ Defend", callback_data=f"b:{bid}:def")]]
    can_flee = not b.has_boss() and (b.kind == "hunt" or me["uid"] == b.leader_id)
    if can_flee:
        rows.append([B("🏃 Flee" if b.kind == "hunt" else "🏃 Flee dungeon", callback_data=f"b:{bid}:flee")])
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
            text = f"⚠️ <b>{names}</b> appeared!\n\n" + text
        sent = False
        if uid in b.msgs and not intro:
            chat_id, mid = b.msgs[uid]
            try:
                await ctx.bot.edit_message_text(text, chat_id=chat_id, message_id=mid, parse_mode=H, reply_markup=kb)
                sent = True
            except BadRequest as e:
                sent = "not modified" in str(e).lower()
        if not sent:
            try:
                m = await ctx.bot.send_message(pl["chat_id"], text, parse_mode=H, reply_markup=kb)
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
        p["kills"] += len(b.enemies)
        if f["hp"] > 0:            # only standing members earn XP
            ups = P.gain_xp(p, xp)
            out.insert(0, f"⭐ +{xp} XP")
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
            out.append(f"🏆 <b>{d['name']} cleared!</b>")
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
            kb = KB([[B("⚔️ Hunt again", callback_data="m:hunt"), B("🏘️ Town", callback_data="m:main")]])
        elif last_floor:
            text += f"\n\n🎉 The party returns to {TOWNS[d['town']]['name']} victorious!"
            kb = KB([[B("🏘️ Town", callback_data="m:main")]])
        await edit_or_send(ctx, uid, msgs.get(uid), text, kb)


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
        text += (f"\n\n☠️ You wake up in {TOWNS[p['town']]['name']} with 1 HP. "
                 f"You dropped {lost} gil while fleeing.")
        await edit_or_send(ctx, uid, msgs.get(uid), text, KB([[B("🏘️ Town", callback_data="m:main")]]))


async def edit_or_send(ctx, uid, msg, text, kb):
    if msg:
        try:
            await ctx.bot.edit_message_text(text, chat_id=msg[0], message_id=msg[1], parse_mode=H, reply_markup=kb)
            return
        except BadRequest as e:
            if "not modified" in str(e).lower():
                return
    await notify(ctx.bot, uid, text, kb)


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
            text, kb = main_menu(p)
            await safe_edit(q, text, kb)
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
            await push_battle(ctx, b, intro=True)
        elif action == "leave":
            msgs = dict(b.msgs)
            end_battle(b)
            for u in b.players:
                await edit_or_send(ctx, u, msgs.get(u), f"🚪 The party leaves {DUNGEONS[b.dungeon]['name']}.",
                                   KB([[B("🏘️ Town", callback_data="m:main")]]))
        return

    if b.state != "fighting" or me["hp"] <= 0 or uid in b.actions:
        await q.answer("Waiting for the round to finish…")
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
                await q.answer("Not enough MP!", show_alert=True)
                return
            if a["kind"] == "flee":
                return await do_flee(q, ctx, b, uid, guaranteed=True)
        else:
            if db.qty(uid, xid) <= 0:
                await q.answer("None left!", show_alert=True)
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
            await q.answer("Nobody to revive.", show_alert=True)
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
        await q.answer("You can't escape from a boss!", show_alert=True)
        return
    if b.kind == "dungeon" and uid != b.leader_id:
        await q.answer("Only the leader can retreat from the dungeon.", show_alert=True)
        return
    await q.answer()
    if b.try_flee(uid, guaranteed):
        if guaranteed:
            ab = ABILITIES["smoke"]
            b.players[uid]["mp"] -= ab["mp"]
        sync_players(b)
        msgs = dict(b.msgs)
        end_battle(b)
        where = f" and leaves {DUNGEONS[b.dungeon]['name']}" if b.dungeon else ""
        for u in b.players:
            await edit_or_send(ctx, u, msgs.get(u), f"🏃 The party escaped{where}!",
                               KB([[B("🏘️ Town", callback_data="m:main")]]))
        return
    if b.submit(uid, {"type": "noop"}):
        await resolve_and_push(ctx, b)
    else:
        await push_battle(ctx, b)


# ============================================================ app
def main():
    token = os.environ.get("BOT_TOKEN", "").strip()
    if not token or token.startswith("PASTE"):
        raise SystemExit("BOT_TOKEN not found. Open the .env file and paste your token from @BotFather after BOT_TOKEN=")
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("menu", cmd_menu))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("join", cmd_join))
    app.add_handler(CommandHandler("p", cmd_party_chat))
    app.add_handler(CallbackQueryHandler(on_class_cb, pattern=r"^c:"))
    app.add_handler(CallbackQueryHandler(on_menu_cb, pattern=r"^m:"))
    app.add_handler(CallbackQueryHandler(on_battle_cb, pattern=r"^b:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    log.info("Grande Fantasia bot running")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
