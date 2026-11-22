"""Player stat math: derived stats, levels, equipment rules."""
from .data import CLASSES, ITEMS, ABILITIES

MAX_LEVEL = 99


def xp_to_next(level):
    return int(20 * level ** 1.8)


def base_stat(cls, stat, level):
    b, g = CLASSES[cls][stat]
    return int(b + g * (level - 1))


def stats(p):
    """Full stats including equipment."""
    cls = p["cls"]
    lv = p["level"]
    s = {k: base_stat(cls, k, lv) for k in ("hp", "mp", "atk", "def", "mag", "mdef", "agi")}
    s["max_hp"] = s.pop("hp")
    s["max_mp"] = s.pop("mp")
    s["element"] = None
    for slot in ("weapon", "armor"):
        it = ITEMS.get(p.get(slot) or "")
        if not it:
            continue
        for k in ("atk", "def", "mag", "mdef", "agi"):
            s[k] += it.get(k, 0)
        if slot == "weapon":
            s["element"] = it.get("element")
    return s


def can_equip(cls, item_id):
    it = ITEMS[item_id]
    c = CLASSES[cls]
    if it["type"] == "weapon":
        return it["cat"] in c["weapons"]
    if it["type"] == "armor":
        return it["cat"] in c["armor"]
    return False


def abilities_for(p):
    return [aid for aid, a in ABILITIES.items() if p["cls"] in a["classes"] and p["level"] >= a["level"]]


def gain_xp(p, amount):
    """Adds XP, applies level ups. Returns list of new levels reached."""
    ups = []
    p["xp"] += amount
    while p["level"] < MAX_LEVEL and p["xp"] >= xp_to_next(p["level"]):
        p["xp"] -= xp_to_next(p["level"])
        old = stats(p)
        p["level"] += 1
        new = stats(p)
        # level up grants the HP/MP growth
        if p["hp"] > 0:
            p["hp"] += new["max_hp"] - old["max_hp"]
        p["mp"] += new["max_mp"] - old["max_mp"]
        ups.append(p["level"])
    return ups


def new_abilities_at(cls, level):
    return [a["name"] for a in ABILITIES.values() if cls in a["classes"] and a["level"] == level]
