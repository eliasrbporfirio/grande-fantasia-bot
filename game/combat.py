"""
Turn-based battle engine (no Telegram code here, so it can be tested alone).

Every round, each living party member picks one action. When all have chosen
(or the round timer runs out) the round resolves in agility order, like the classic games'
turn order. Defend / Cover / Hide / Jump take effect at the start of the round.
"""
import random

from .data import MONSTERS, ABILITIES, ITEMS, MONSTER_DAMAGE_MULT, MONSTER_HP_MULT
from .player import stats

# keys must match the element names used in data.py
ELEMENT_ICON = {"fire": "🔥", "ice": "❄️", "lightning": "⚡", "water": "💧", "wind": "🌪️", "holy": "✨",
                "earth": "🪨", None: ""}


def make_enemy(mid, hp_scale=1.0, atk_scale=1.0):
    m = MONSTERS[mid]
    L = m["lvl"]
    hp = int((16 + 7 * L) * m["hp_m"] * hp_scale * MONSTER_HP_MULT)
    return {
        "id": mid, "name": m["name"], "lvl": L, "hp": hp, "max_hp": hp,
        "atk": (8 + 2.2 * L) * m["atk_m"] * atk_scale,
        "def": (2 + 0.9 * L) * m["def_m"],
        "mag": (4 + 1.6 * L) * m["mag_m"] * atk_scale,
        "mdef": 2 + 0.8 * L,
        "agi": m["agi"] or (5 + L),
        "xp": int((3 + 3 * L ** 1.4) * m["xp_m"]),
        "gold": int((3 + 3 * L) * m["gold_m"]),
        "weak": m["weak"], "undead": m["undead"], "specials": m["specials"], "drops": m["drops"],
        "boss": m["boss"],
    }


def fighter_from_player(p):
    s = stats(p)
    return {"uid": p["user_id"], "name": p["name"], "cls": p["cls"], "level": p["level"],
            "hp": min(p["hp"], s["max_hp"]), "mp": min(p["mp"], s["max_mp"]), **s, "flags": {}}


def _rnd(a=0.9, b=1.1):
    return random.uniform(a, b)


class Battle:
    def __init__(self, bid, kind, players, enemy_ids, leader_id, hp_scale=1.0, atk_scale=1.0,
                 dungeon=None, floor=0, solo=True):
        self.id = bid
        self.kind = kind              # "hunt" | "dungeon"
        self.leader_id = leader_id
        self.dungeon = dungeon
        self.floor = floor
        self.solo = solo
        self.hp_scale, self.atk_scale = hp_scale, atk_scale
        self.players = {p["user_id"]: fighter_from_player(p) for p in players}
        self.order = [p["user_id"] for p in players]
        self.enemies = [make_enemy(e, hp_scale, atk_scale) for e in enemy_ids]
        self._dedupe_names()
        self._one_at_a_time()
        self.actions = {}
        self.round = 1
        self.state = "fighting"       # fighting | won | lost | fled | between
        self.log = []
        self.msgs = {}                # uid -> (chat_id, message_id)
        self.job = None

    def new_wave(self, players, enemy_ids, floor):
        """Next dungeon floor with the same party (HP/MP re-read from storage)."""
        self.players = {p["user_id"]: fighter_from_player(p) for p in players}
        self.enemies = [make_enemy(e, self.hp_scale, self.atk_scale) for e in enemy_ids]
        self._dedupe_names()
        self._one_at_a_time()
        self.floor = floor
        self.actions, self.round, self.state, self.log = {}, 1, "fighting", []

    def _one_at_a_time(self):
        """Monsters enter the fight one by one: the rest wait in a queue."""
        self.fallen = []                 # monsters already defeated in this fight
        self.queue = self.enemies[1:]    # monsters still waiting to come in
        self.enemies = self.enemies[:1]  # the monster being fought now

    def all_enemies(self):
        return self.fallen + self.enemies + self.queue

    def _dedupe_names(self):
        counts = {}
        for e in self.enemies:
            counts[e["name"]] = counts.get(e["name"], 0) + 1
        seen = {}
        for e in self.enemies:
            if counts[e["name"]] > 1:
                seen[e["name"]] = seen.get(e["name"], 0) + 1
                e["name"] = f"{e['name']} {chr(64 + seen[e['name']])}"

    # ---------------- helpers ----------------
    def alive_players(self):
        return [f for f in self.players.values() if f["hp"] > 0]

    def alive_enemies(self):
        return [e for e in self.enemies if e["hp"] > 0]

    def waiting_for(self):
        return [f for f in self.alive_players() if f["uid"] not in self.actions]

    def has_boss(self):
        return any(e["boss"] for e in self.all_enemies())

    def submit(self, uid, action):
        """Store an action. Returns True when every living member has acted."""
        if self.state != "fighting" or uid not in self.players or self.players[uid]["hp"] <= 0:
            return False
        self.actions[uid] = action
        return not self.waiting_for()

    def try_flee(self, uid, guaranteed=False):
        if self.has_boss():
            return False
        if guaranteed:
            return True
        me = self.players[uid]
        foes = self.alive_enemies()
        avg = sum(e["agi"] for e in foes) / max(1, len(foes))
        chance = max(0.2, min(0.95, 0.6 + (me["agi"] - avg) * 0.02))
        return random.random() < chance

    # ---------------- damage math ----------------
    @staticmethod
    def phys_damage(atk, df, mult=1.0):
        dmg = (atk * random.uniform(1.0, 1.25) - df * 0.5) * mult
        crit = random.random() < 0.05
        if crit:
            dmg *= 2
        return max(1, int(dmg)), crit

    @staticmethod
    def magic_damage(power, mag, mdef):
        return max(1, int((power + mag * 1.5) * _rnd() - mdef * 0.5))

    def _elem(self, dmg, element, enemy):
        if element and element in enemy["weak"]:
            return dmg * 2, " (weak!)"
        return dmg, ""

    def _pick_enemy(self, idx):
        alive = self.alive_enemies()
        if not alive:
            return None
        if idx is not None and 0 <= idx < len(self.enemies) and self.enemies[idx]["hp"] > 0:
            return self.enemies[idx]
        return random.choice(alive)

    def _hit_enemy(self, e, dmg, L, src, verb, suffix=""):
        e["hp"] = max(0, e["hp"] - dmg)
        line = f"{src} {verb} {e['name']} e deu <b>{dmg}</b> de dano{suffix}"
        if e["hp"] == 0:
            line += f" — {e['name']} foi derrotado!"
        L.append(line)

    # ---------------- round resolution ----------------
    def resolve(self, inv):
        """inv: object with has(uid, item)->bool and take(uid, item)->bool"""
        L = []
        # auto-defend for anyone who did not act in time
        for f in self.alive_players():
            if f["uid"] not in self.actions:
                self.actions[f["uid"]] = {"type": "defend", "auto": True}

        # instant effects
        for uid, a in self.actions.items():
            f = self.players[uid]
            if f["hp"] <= 0:
                continue
            if a["type"] == "defend":
                f["flags"]["defend"] = True
                L.append(f"🛡️ {f['name']} " + ("está inativo e se defende." if a.get("auto") else "se defende."))
            elif a["type"] == "ability" and ABILITIES[a["id"]]["kind"] == "buff":
                buff = ABILITIES[a["id"]]["buff"]
                if buff == "cover":
                    f["flags"]["cover"] = True
                    L.append(f"🛡️ {f['name']} faz um garrote no braço do grupo.")
                elif buff == "hide":
                    f["flags"]["hide"] = True
                    L.append(f"🎵 {f['name']} sumiu! Cadê ele?")
                elif buff == "jump":
                    f["flags"]["jump"] = a.get("target")
                    L.append(f"🐉 {f['name']} dá um twist carpado no ar!")

        actors = [("p", f) for f in self.alive_players()] + [("e", e) for e in self.alive_enemies()]
        actors.sort(key=lambda x: x[1]["agi"] + random.uniform(0, x[1]["agi"] * 0.3 + 2), reverse=True)

        for side, who in actors:
            if not self.alive_enemies() or not self.alive_players():
                break
            if who["hp"] <= 0:
                continue
            if side == "p":
                self._player_act(who, self.actions.get(who["uid"]), inv, L)
            else:
                self._enemy_act(who, L)

        # Jump landings
        for f in self.alive_players():
            if "jump" in f["flags"]:
                e = self._pick_enemy(f["flags"]["jump"])
                if e:
                    dmg, crit = self.phys_damage(f["atk"], e["def"], ABILITIES["jump"]["mult"])
                    dmg, sfx = self._elem(dmg, f["element"], e)
                    self._hit_enemy(e, dmg, L, f"🐉 {f['name']}", "caiu com tudo em", sfx + (" (crítico!)" if crit else ""))

        for f in self.players.values():
            for k in ("defend", "cover", "hide", "jump"):
                f["flags"].pop(k, None)

        if not self.alive_enemies() and self.queue and self.alive_players():
            self.fallen += self.enemies          # next monster steps in
            nxt = self.queue.pop(0)
            self.enemies = [nxt]
            left = f" (faltam {len(self.queue)})" if self.queue else " (último!)"
            L.append(f"⚠️ <b>{nxt['name']}</b> entra na batalha!{left}")
        elif not self.alive_enemies():
            self.state = "won"
            L.append("🎉 <b>Vitória!</b>")
        elif not self.alive_players():
            self.state = "lost"
            L.append("💀 <b>E todo mundo morreu... Acabou!</b>")
        self.round += 1
        self.actions = {}
        self.log = L
        return L

    def _player_act(self, f, a, inv, L):
        if not a or a["type"] == "defend":
            return
        if a["type"] == "noop":
            L.append(f"💨 {f['name']} não conseguiu fugir!")
            return
        if a["type"] == "attack":
            e = self._pick_enemy(a.get("target"))
            if not e:
                return
            mult = 1.0
            if f["flags"].pop("focus", False):
                mult = 2.5
            dmg, crit = self.phys_damage(f["atk"], e["def"], mult)
            dmg, sfx = self._elem(dmg, f["element"], e)
            self._hit_enemy(e, dmg, L, f"⚔️ {f['name']}", "acertou", sfx + (" (crítico!)" if crit else ""))
        elif a["type"] == "ability":
            self._ability(f, a, L, inv)
        elif a["type"] == "item":
            self._item(f, a, inv, L)

    def _ally(self, target, need_alive=True):
        f = self.players.get(target)
        if not f:
            return None
        if need_alive and f["hp"] <= 0:
            return None
        return f

    def _ability(self, f, a, L, inv=None):
        ab = ABILITIES[a["id"]]
        if ab["kind"] == "buff" and ab["buff"] != "focus":
            return  # already applied at start of round
        if f["mp"] < ab["mp"]:
            L.append(f"❌ {f['name']} não tem mana suficiente para usar {ab['name']}.")
            return
        f["mp"] -= ab["mp"]
        if ab.get("hp_cost"):
            f["hp"] = max(1, f["hp"] - int(f["max_hp"] * ab["hp_cost"]))
        icon = ELEMENT_ICON.get(ab.get("element"), "") or "✨"
        kind = ab["kind"]
        if kind == "buff":  # focus
            f["flags"]["focus"] = True
            L.append(f"👊 {f['name']} está focando para o próximo ataque!")
        elif kind in ("phys", "magic"):
            targets = self.alive_enemies() if ab["target"] == "all_enemies" else [self._pick_enemy(a.get("target"))]
            for e in [t for t in targets if t]:
                if kind == "phys":
                    dmg, crit = self.phys_damage(f["atk"], e["def"], ab["mult"])
                    dmg, sfx = self._elem(dmg, f["element"], e)
                    sfx += (" (crítico!)" if crit else "")
                else:
                    dmg = self.magic_damage(ab["power"], f["mag"], e["mdef"])
                    dmg, sfx = self._elem(dmg, ab.get("element"), e)
                self._hit_enemy(e, dmg, L, f"{icon} {f['name']} ({ab['name']})", "acertou", sfx)
                if ab.get("drain"):
                    gain = int(dmg * ab["drain"])
                    f["hp"] = min(f["max_hp"], f["hp"] + gain)
                    L.append(f"   ↳ {f['name']} drains {gain} HP.")
        elif kind == "heal":
            if ab["target"] == "all_allies":
                targets = self.alive_players()
            elif ab["target"] == "self":
                targets = [f]
            else:
                targets = [self._ally(a.get("target")) or f]
            amounts = []
            for t in targets:
                amt = int(t["max_hp"] * ab["pct"]) if "pct" in ab else int((ab["power"] + f["mag"] * 2) * _rnd())
                t["hp"] = min(t["max_hp"], t["hp"] + amt)
                amounts.append(amt)
            if len(targets) == 1:
                L.append(f"💚 {f['name']}'s {ab['name']} restores <b>{amounts[0]}</b> HP to {targets[0]['name']}.")
            elif targets:
                L.append(f"💚 {f['name']}'s {ab['name']} restores ~<b>{sum(amounts) // len(amounts)}</b> HP "
                         f"to the whole party.")
        elif kind == "revive":
            t = self._ally(a.get("target"), need_alive=False)
            if t and t["hp"] <= 0:
                t["hp"] = max(1, int(t["max_hp"] * ab["pct"]))
                L.append(f"🌟 {f['name']} casts {ab['name']} — {t['name']} is back on their feet!")
            else:
                L.append(f"🌟 {f['name']}'s {ab['name']} had no effect.")
        elif kind == "salve":
            if inv is None or not inv.take(f["uid"], "potion"):
                L.append(f"❌ {f['name']} não tem poção para dividir.")
                return
            L.append(f"🎵 {f['name']} dividiu uma opção com todo mundo (Salve).")
            for t in self.alive_players():
                amt = ITEMS["potion"]["power"]
                t["hp"] = min(t["max_hp"], t["hp"] + amt)
            L.append(f"   ↳ O grupo restaurou {ITEMS['potion']['power']} de HP cada.")

    def _item(self, f, a, inv, L):
        it = ITEMS[a["id"]]
        if not inv.take(f["uid"], a["id"]):
            L.append(f"❌ {f['name']} não possui {it['name']} disponível.")
            return
        eff = it["effect"]
        if eff == "damage":
            for e in self.alive_enemies():
                dmg = int(it["power"] * _rnd())
                dmg, sfx = self._elem(dmg, it.get("element"), e)
                self._hit_enemy(e, dmg, L, f"{ELEMENT_ICON.get(it.get('element'))} {f['name']} ({it['name']})",
                                "atingiu", sfx)
            return
        t = self._ally(a.get("target"), need_alive=(eff != "revive")) or f
        if eff == "heal":
            t["hp"] = min(t["max_hp"], t["hp"] + it["power"])
            L.append(f"🧪 {f['name']} usou {it['name']} em {t['name']} (+{it['power']} HP).")
        elif eff == "mp":
            t["mp"] = min(t["max_mp"], t["mp"] + it["power"])
            L.append(f"🔷 {f['name']} usou {it['name']} em {t['name']} (+{it['power']} MP).")
        elif eff == "full":
            t["hp"], t["mp"] = t["max_hp"], t["max_mp"]
            L.append(f"🌈 {f['name']} usou {it['name']} — {t['name']} está restaurado!")
        elif eff == "revive":
            if t["hp"] <= 0:
                t["hp"] = max(1, int(t["max_hp"] * it["pct"]))
                L.append(f"🪶 {f['name']} usou Pena de Fênix — {t['name']} revive!")
            else:
                L.append(f"🪶 {f['name']} usou Pena de Fênix! E não teve efeito.")

    def _targetable(self):
        return [p for p in self.alive_players() if "hide" not in p["flags"] and "jump" not in p["flags"]]

    def _enemy_act(self, e, L):
        tgts = self._targetable()
        if not tgts:
            L.append(f"❓ {e['name']} não conseguiu encontrar um alvo.")
            return
        for sp in e["specials"]:
            if random.random() >= sp.get("chance", 0):
                continue
            power = sp["power"] + sp.get("ramp", 0) * (self.round - 1)
            if sp["target"] == "heal_ally":
                hurt = [x for x in self.alive_enemies() if x["hp"] < x["max_hp"] * 0.7]
                if not hurt:
                    continue
                t = min(hurt, key=lambda x: x["hp"] / x["max_hp"])
                amt = int((power + e["mag"]) * _rnd())
                t["hp"] = min(t["max_hp"], t["hp"] + amt)
                L.append(f"💚 {e['name']} casts {sp['name']} on {t['name']} (+{amt} HP).")
                return
            icon = ELEMENT_ICON.get(sp.get("element"), "") or "💥"
            victims = tgts if sp["target"] == "all" else [self._cover(random.choice(tgts))]
            if sp["target"] == "all":
                L.append(f"{icon} {e['name']} usa <b>{sp['name']}</b>!")
            for v in victims:
                dmg = max(1, int((power + e["mag"] * 0.8) * _rnd() - v["mdef"] * 0.5))
                if sp["target"] == "all" and len(victims) > 1:
                    dmg = int(dmg * 0.8)
                if v["flags"].get("defend"):
                    dmg //= 2
                self._hit_player(v, dmg, L, f"{icon} {e['name']}" if sp["target"] != "all"
                                 else "   ↳")
            return
        v = self._cover(random.choice(tgts))
        dmg, crit = self.phys_damage(e["atk"], v["def"])
        if v["flags"].get("defend") or v["flags"].get("cover"):
            dmg = max(1, dmg // 2)
        self._hit_player(v, dmg, L, f"👹 {e['name']}", crit=crit)

    def _cover(self, target):
        for p in self.alive_players():
            if p["flags"].get("cover") and p is not target and target["hp"] < target["max_hp"] * 0.6:
                return p
        return target

    def _hit_player(self, v, dmg, L, src, crit=False):
        dmg = max(1, int(dmg * MONSTER_DAMAGE_MULT))  # every monster hit and spell passes through here
        v["hp"] = max(0, v["hp"] - dmg)
        line = f"{src} mira em {v['name']} e acerta <b>{dmg}</b> de dano" + (" (crítico!)" if crit else "")
        if v["hp"] == 0:
            line += f" — {v['name']} está desmaiado!"
        L.append(line)

    # ---------------- rewards ----------------
    def rewards(self):
        beaten = self.fallen + self.enemies
        xp = sum(e["xp"] for e in beaten)
        gold = sum(e["gold"] for e in beaten)
        drops = []
        for e in beaten:
            for item, ch in e["drops"]:
                if random.random() < ch:
                    drops.append(item)
        return xp, gold, drops
