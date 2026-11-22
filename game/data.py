"""
Static game data, for Grande Fantasia.

* Inn prices are the classic per-night prices for each town.
* Monster/boss/item/class names follow the classic game. Combat stats are generated from a
  monster "level" plus per-monster multipliers so the game stays balanced for
  a chat bot; tweak any number here and restart the bot.
"""

# --------------------------------------------------------------------------
# CLASSES  (base value at level 1, growth per level)
# --------------------------------------------------------------------------
CLASSES = {
    "dark_knight": {
        "name": "Dark Knight", "emoji": "🖤",
        "desc": "Heavy hitter. Darkness strikes every enemy at the cost of his own HP.",
        "hp": (62, 22), "mp": (0, 0), "atk": (13, 2.4), "def": (7, 1.2),
        "mag": (3, 0.4), "mdef": (3, 0.6), "agi": (8, 0.8),
        "weapons": ["dark_sword"], "armor": ["heavy", "any"],
        "start": {"weapon": "dark_sword", "armor": "iron_armor"},
    },
    "paladin": {
        "name": "Paladin", "emoji": "🛡️",
        "desc": "Holy knight. Covers allies and casts healing magic.",
        "hp": (56, 20), "mp": (10, 1.3), "atk": (11, 2.1), "def": (8, 1.3),
        "mag": (7, 1.0), "mdef": (7, 1.1), "agi": (8, 0.8),
        "weapons": ["sword"], "armor": ["heavy", "any"],
        "start": {"weapon": "legend_sword", "armor": "iron_armor"},
    },
    "dragoon": {
        "name": "Dragoon", "emoji": "🐉",
        "desc": "Leaps into the sky with Jump, dodging attacks and landing a crushing blow.",
        "hp": (56, 20), "mp": (0, 0), "atk": (12, 2.3), "def": (7, 1.2),
        "mag": (3, 0.4), "mdef": (4, 0.7), "agi": (9, 1.0),
        "weapons": ["spear"], "armor": ["heavy", "any"],
        "start": {"weapon": "spear", "armor": "iron_armor"},
    },
    "monk": {
        "name": "Monk", "emoji": "👊",
        "desc": "Martial artist. Focus doubles the next blow, Kick hits all foes.",
        "hp": (60, 21), "mp": (0, 0), "atk": (12, 2.4), "def": (5, 0.9),
        "mag": (3, 0.4), "mdef": (4, 0.7), "agi": (10, 1.1),
        "weapons": ["claw"], "armor": ["light", "any"],
        "start": {"weapon": "fire_claw", "armor": "kenpo_gi"},
    },
    "ninja": {
        "name": "Ninja", "emoji": "🥷",
        "desc": "Fastest class. Ninjutsu hits all enemies; Smoke guarantees escape.",
        "hp": (48, 17), "mp": (8, 1.0), "atk": (11, 2.1), "def": (5, 0.9),
        "mag": (7, 1.1), "mdef": (5, 0.9), "agi": (13, 1.4),
        "weapons": ["katana"], "armor": ["light", "any"],
        "start": {"weapon": "ashura", "armor": "leather_clothing"},
    },
    "white_mage": {
        "name": "White Mage", "emoji": "🤍",
        "desc": "Healer. Cure, Raise and, later, Holy.",
        "hp": (42, 15), "mp": (15, 2.0), "atk": (7, 1.3), "def": (4, 0.8),
        "mag": (12, 2.2), "mdef": (9, 1.5), "agi": (9, 0.9),
        "weapons": ["staff"], "armor": ["robe", "any"],
        "start": {"weapon": "staff", "armor": "white_robe"},
    },
    "black_mage": {
        "name": "Black Mage", "emoji": "🖤🔥",
        "desc": "Elemental damage: Fire, Blizzard, Thunder and their upgrades.",
        "hp": (38, 13), "mp": (16, 2.2), "atk": (5, 0.8), "def": (3, 0.6),
        "mag": (13, 2.4), "mdef": (8, 1.4), "agi": (8, 0.9),
        "weapons": ["rod"], "armor": ["robe", "any"],
        "start": {"weapon": "rod", "armor": "black_robe"},
    },
    "summoner": {
        "name": "Summoner", "emoji": "🌀",
        "desc": "Calls Eidolons — Chocobo, Shiva, Ramuh, Ifrit, Titan, Leviathan, Bahamut.",
        "hp": (38, 13), "mp": (15, 2.1), "atk": (5, 0.9), "def": (3, 0.6),
        "mag": (12, 2.3), "mdef": (8, 1.4), "agi": (9, 0.9),
        "weapons": ["whip", "rod"], "armor": ["robe", "any"],
        "start": {"weapon": "whip", "armor": "cloth_robe"},
    },
    "bard": {
        "name": "Bard", "emoji": "🎵",
        "desc": "Support. Sing heals the party, Salve shares a Potion with everyone.",
        "hp": (45, 16), "mp": (6, 0.8), "atk": (7, 1.3), "def": (4, 0.8),
        "mag": (8, 1.3), "mdef": (6, 1.0), "agi": (10, 1.0),
        "weapons": ["harp"], "armor": ["light", "any"],
        "start": {"weapon": "dreamer_harp", "armor": "leather_clothing"},
    },
    "sage": {
        "name": "Sage", "emoji": "📜",
        "desc": "Knows both white and black magic — and, at the end, Meteor.",
        "hp": (42, 14), "mp": (14, 2.0), "atk": (6, 1.0), "def": (4, 0.7),
        "mag": (12, 2.2), "mdef": (9, 1.5), "agi": (8, 0.8),
        "weapons": ["staff", "rod"], "armor": ["robe", "any"],
        "start": {"weapon": "staff", "armor": "cloth_robe"},
    },
}

# --------------------------------------------------------------------------
# ABILITIES
# kind: phys | magic | heal | revive | flee | buff | salve
# target: enemy | all_enemies | ally | all_allies | self
# --------------------------------------------------------------------------
ABILITIES = {
    # Dark Knight
    "darkness": {"name": "Darkness", "classes": ["dark_knight"], "level": 1, "mp": 0, "hp_cost": 0.08,
                 "kind": "phys", "target": "all_enemies", "mult": 1.0},
    "souleater": {"name": "Souleater", "classes": ["dark_knight"], "level": 18, "mp": 0, "hp_cost": 0.12,
                  "kind": "phys", "target": "enemy", "mult": 2.6, "drain": 0.5},
    # Paladin
    "cover": {"name": "Cover", "classes": ["paladin"], "level": 1, "mp": 0, "kind": "buff", "target": "self",
              "buff": "cover"},
    # Dragoon
    "jump": {"name": "Jump", "classes": ["dragoon"], "level": 1, "mp": 0, "kind": "buff", "target": "enemy",
             "buff": "jump", "mult": 2.2},
    "lancet": {"name": "Lancet", "classes": ["dragoon"], "level": 15, "mp": 0, "kind": "phys", "target": "enemy",
               "mult": 1.3, "drain": 0.4},
    # Monk
    "focus": {"name": "Focus", "classes": ["monk"], "level": 1, "mp": 0, "kind": "buff", "target": "self",
              "buff": "focus"},
    "kick": {"name": "Kick", "classes": ["monk"], "level": 8, "mp": 0, "kind": "phys", "target": "all_enemies",
             "mult": 0.8},
    "chakra": {"name": "Chakra", "classes": ["monk"], "level": 15, "mp": 0, "kind": "heal", "target": "self",
               "pct": 0.30},
    # Ninja
    "flame": {"name": "Flame", "classes": ["ninja"], "level": 5, "mp": 6, "kind": "magic", "target": "all_enemies",
              "power": 22, "element": "fire"},
    "smoke": {"name": "Smoke", "classes": ["ninja"], "level": 10, "mp": 3, "kind": "flee", "target": "self"},
    "flood": {"name": "Flood", "classes": ["ninja"], "level": 20, "mp": 20, "kind": "magic",
              "target": "all_enemies", "power": 70, "element": "water"},
    "blitz": {"name": "Blitz", "classes": ["ninja"], "level": 30, "mp": 30, "kind": "magic",
              "target": "all_enemies", "power": 140, "element": "lightning"},
    # White magic
    "cure": {"name": "Cure", "classes": ["white_mage", "paladin", "sage"], "level": 1, "mp": 3, "kind": "heal",
             "target": "ally", "power": 25},
    "aero": {"name": "Aero", "classes": ["white_mage"], "level": 4, "mp": 4, "kind": "magic", "target": "enemy",
             "power": 24, "element": "wind"},
    "cura": {"name": "Cura", "classes": ["white_mage", "paladin", "sage"], "level": 12, "mp": 9, "kind": "heal",
             "target": "ally", "power": 90},
    "raise": {"name": "Raise", "classes": ["white_mage", "sage"], "level": 14, "mp": 8, "kind": "revive",
              "target": "ally", "pct": 0.25},
    "curaga": {"name": "Curaga", "classes": ["white_mage", "sage"], "level": 24, "mp": 18, "kind": "heal",
               "target": "all_allies", "power": 150},
    "holy": {"name": "Holy", "classes": ["white_mage"], "level": 34, "mp": 40, "kind": "magic", "target": "enemy",
             "power": 320, "element": "holy"},
    # Black magic
    "fire": {"name": "Fire", "classes": ["black_mage", "sage"], "level": 1, "mp": 5, "kind": "magic",
             "target": "enemy", "power": 22, "element": "fire"},
    "blizzard": {"name": "Blizzard", "classes": ["black_mage", "sage"], "level": 1, "mp": 5, "kind": "magic",
                 "target": "enemy", "power": 22, "element": "ice"},
    "thunder": {"name": "Thunder", "classes": ["black_mage", "sage"], "level": 3, "mp": 5, "kind": "magic",
                "target": "enemy", "power": 22, "element": "lightning"},
    "fira": {"name": "Fira", "classes": ["black_mage", "sage"], "level": 15, "mp": 15, "kind": "magic",
             "target": "enemy", "power": 60, "element": "fire"},
    "blizzara": {"name": "Blizzara", "classes": ["black_mage", "sage"], "level": 15, "mp": 15, "kind": "magic",
                 "target": "enemy", "power": 60, "element": "ice"},
    "thundara": {"name": "Thundara", "classes": ["black_mage", "sage"], "level": 16, "mp": 15, "kind": "magic",
                 "target": "enemy", "power": 60, "element": "lightning"},
    "firaga": {"name": "Firaga", "classes": ["black_mage"], "level": 30, "mp": 30, "kind": "magic",
               "target": "enemy", "power": 140, "element": "fire"},
    "blizzaga": {"name": "Blizzaga", "classes": ["black_mage"], "level": 30, "mp": 30, "kind": "magic",
                 "target": "enemy", "power": 140, "element": "ice"},
    "thundaga": {"name": "Thundaga", "classes": ["black_mage"], "level": 31, "mp": 30, "kind": "magic",
                 "target": "enemy", "power": 140, "element": "lightning"},
    "meteor": {"name": "Meteor", "classes": ["sage", "black_mage"], "level": 45, "mp": 99, "kind": "magic",
               "target": "all_enemies", "power": 380},
    # Summons
    "chocobo": {"name": "Chocobo", "classes": ["summoner"], "level": 1, "mp": 5, "kind": "magic",
                "target": "enemy", "power": 28},
    "shiva": {"name": "Shiva", "classes": ["summoner"], "level": 8, "mp": 15, "kind": "magic",
              "target": "all_enemies", "power": 40, "element": "ice"},
    "ramuh": {"name": "Ramuh", "classes": ["summoner"], "level": 12, "mp": 18, "kind": "magic",
              "target": "all_enemies", "power": 55, "element": "lightning"},
    "ifrit": {"name": "Ifrit", "classes": ["summoner"], "level": 16, "mp": 20, "kind": "magic",
              "target": "all_enemies", "power": 70, "element": "fire"},
    "titan": {"name": "Titan", "classes": ["summoner"], "level": 22, "mp": 28, "kind": "magic",
              "target": "all_enemies", "power": 100, "element": "earth"},
    "leviathan": {"name": "Leviathan", "classes": ["summoner"], "level": 32, "mp": 40, "kind": "magic",
                  "target": "all_enemies", "power": 160, "element": "water"},
    "bahamut": {"name": "Bahamut", "classes": ["summoner"], "level": 42, "mp": 55, "kind": "magic",
                "target": "all_enemies", "power": 260},
    # Bard
    "sing": {"name": "Sing", "classes": ["bard"], "level": 1, "mp": 0, "kind": "heal", "target": "all_allies",
             "power": 12},
    "hide": {"name": "Hide", "classes": ["bard"], "level": 3, "mp": 0, "kind": "buff", "target": "self",
             "buff": "hide"},
    "salve": {"name": "Salve", "classes": ["bard"], "level": 10, "mp": 0, "kind": "salve", "target": "all_allies"},
}

# --------------------------------------------------------------------------
# ITEMS
# type: consumable | weapon | armor
# sell price = half of buy price.
# --------------------------------------------------------------------------
ITEMS = {
    # consumables (battle: heal / mp / revive / damage ; field: tent / cottage)
    "potion": {"name": "Potion", "type": "consumable", "price": 30, "effect": "heal", "power": 50},
    "hi_potion": {"name": "Hi-Potion", "type": "consumable", "price": 150, "effect": "heal", "power": 250},
    "x_potion": {"name": "X-Potion", "type": "consumable", "price": 3000, "effect": "heal", "power": 1500},
    "ether": {"name": "Ether", "type": "consumable", "price": 1500, "effect": "mp", "power": 60},
    "dry_ether": {"name": "Dry Ether", "type": "consumable", "price": 5000, "effect": "mp", "power": 150},
    "elixir": {"name": "Elixir", "type": "consumable", "price": 20000, "effect": "full"},
    "phoenix_down": {"name": "Phoenix Down", "type": "consumable", "price": 100, "effect": "revive", "pct": 0.25},
    "tent": {"name": "Tent", "type": "consumable", "price": 100, "effect": "tent", "pct": 0.5, "field_only": True},
    "cottage": {"name": "Cottage", "type": "consumable", "price": 500, "effect": "tent", "pct": 1.0,
                "field_only": True},
    "bomb_fragment": {"name": "Bomb Fragment", "type": "consumable", "price": 200, "effect": "damage",
                      "power": 80, "element": "fire", "target": "all_enemies"},
    "antarctic_wind": {"name": "Antarctic Wind", "type": "consumable", "price": 200, "effect": "damage",
                       "power": 80, "element": "ice", "target": "all_enemies"},
    "zeus_wrath": {"name": "Zeus's Wrath", "type": "consumable", "price": 200, "effect": "damage",
                   "power": 80, "element": "lightning", "target": "all_enemies"},

    # ---- weapons ----
    # Dark swords (Dark Knight)
    "dark_sword": {"name": "Dark Sword", "type": "weapon", "cat": "dark_sword", "atk": 5, "price": 200},
    "shadow_blade": {"name": "Shadow Blade", "type": "weapon", "cat": "dark_sword", "atk": 16, "price": 2500},
    "deathbringer": {"name": "Deathbringer", "type": "weapon", "cat": "dark_sword", "atk": 34, "price": 16000},
    "ragnarok": {"name": "Ragnarok", "type": "weapon", "cat": "dark_sword", "atk": 70, "price": 60000},
    # Swords (Paladin)
    "legend_sword": {"name": "Legend Sword", "type": "weapon", "cat": "sword", "atk": 5, "price": 200},
    "mythril_sword": {"name": "Mythril Sword", "type": "weapon", "cat": "sword", "atk": 16, "price": 3000},
    "flame_sword": {"name": "Flame Sword", "type": "weapon", "cat": "sword", "atk": 26, "price": 9000,
                    "element": "fire"},
    "defender": {"name": "Defender", "type": "weapon", "cat": "sword", "atk": 40, "def": 6, "price": 22000},
    "excalibur": {"name": "Excalibur", "type": "weapon", "cat": "sword", "atk": 60, "price": 50000,
                  "element": "holy"},
    # Spears (Dragoon)
    "spear": {"name": "Spear", "type": "weapon", "cat": "spear", "atk": 6, "price": 60},
    "wind_spear": {"name": "Wind Spear", "type": "weapon", "cat": "spear", "atk": 18, "price": 3500,
                   "element": "wind"},
    "flame_lance": {"name": "Flame Lance", "type": "weapon", "cat": "spear", "atk": 30, "price": 11000,
                    "element": "fire"},
    "gungnir": {"name": "Gungnir", "type": "weapon", "cat": "spear", "atk": 52, "price": 38000},
    "holy_lance": {"name": "Holy Lance", "type": "weapon", "cat": "spear", "atk": 68, "price": 60000,
                   "element": "holy"},
    # Claws (Monk)
    "fire_claw": {"name": "Fire Claw", "type": "weapon", "cat": "claw", "atk": 6, "price": 350, "element": "fire"},
    "ice_claw": {"name": "Ice Claw", "type": "weapon", "cat": "claw", "atk": 14, "price": 2200, "element": "ice"},
    "thunder_claw": {"name": "Thunder Claw", "type": "weapon", "cat": "claw", "atk": 24, "price": 8000,
                     "element": "lightning"},
    "cat_claw": {"name": "Cat Claw", "type": "weapon", "cat": "claw", "atk": 40, "price": 25000},
    "dragon_claw": {"name": "Dragon Claw", "type": "weapon", "cat": "claw", "atk": 62, "price": 55000},
    # Katanas (Ninja)
    "ashura": {"name": "Ashura", "type": "weapon", "cat": "katana", "atk": 6, "price": 400},
    "kotetsu": {"name": "Kotetsu", "type": "weapon", "cat": "katana", "atk": 16, "price": 3200},
    "kikuichimonji": {"name": "Kikuichimonji", "type": "weapon", "cat": "katana", "atk": 30, "price": 12000},
    "murasame": {"name": "Murasame", "type": "weapon", "cat": "katana", "atk": 48, "price": 34000},
    "masamune": {"name": "Masamune", "type": "weapon", "cat": "katana", "atk": 66, "price": 60000},
    # Staves (White Mage / Sage)
    "staff": {"name": "Staff", "type": "weapon", "cat": "staff", "atk": 3, "mag": 2, "price": 160},
    "healing_staff": {"name": "Healing Staff", "type": "weapon", "cat": "staff", "atk": 6, "mag": 6, "price": 480},
    "mythril_staff": {"name": "Mythril Staff", "type": "weapon", "cat": "staff", "atk": 10, "mag": 12, "price": 4000},
    "power_staff": {"name": "Power Staff", "type": "weapon", "cat": "staff", "atk": 18, "mag": 20, "price": 15000},
    "sage_staff": {"name": "Sage's Staff", "type": "weapon", "cat": "staff", "atk": 24, "mag": 32, "price": 40000},
    # Rods (Black Mage / Summoner / Sage)
    "rod": {"name": "Rod", "type": "weapon", "cat": "rod", "atk": 2, "mag": 3, "price": 100},
    "flame_rod": {"name": "Flame Rod", "type": "weapon", "cat": "rod", "atk": 6, "mag": 8, "price": 700,
                  "element": "fire"},
    "ice_rod": {"name": "Ice Rod", "type": "weapon", "cat": "rod", "atk": 6, "mag": 8, "price": 700,
                "element": "ice"},
    "thunder_rod": {"name": "Thunder Rod", "type": "weapon", "cat": "rod", "atk": 8, "mag": 14, "price": 4500,
                    "element": "lightning"},
    "stardust_rod": {"name": "Stardust Rod", "type": "weapon", "cat": "rod", "atk": 14, "mag": 34,
                     "price": 42000},
    # Whips (Summoner)
    "whip": {"name": "Whip", "type": "weapon", "cat": "whip", "atk": 5, "mag": 1, "price": 300},
    "chain_whip": {"name": "Chain Whip", "type": "weapon", "cat": "whip", "atk": 14, "mag": 4, "price": 3000},
    "blitz_whip": {"name": "Blitz Whip", "type": "weapon", "cat": "whip", "atk": 26, "mag": 10, "price": 10000,
                   "element": "lightning"},
    "dragon_whip": {"name": "Dragon Whip", "type": "weapon", "cat": "whip", "atk": 40, "mag": 18,
                    "price": 30000},
    # Harps (Bard)
    "dreamer_harp": {"name": "Dreamer Harp", "type": "weapon", "cat": "harp", "atk": 6, "mag": 2, "price": 300},
    "lamia_harp": {"name": "Lamia Harp", "type": "weapon", "cat": "harp", "atk": 16, "mag": 8, "price": 3800},
    "apollo_harp": {"name": "Apollo's Harp", "type": "weapon", "cat": "harp", "atk": 34, "mag": 16,
                    "price": 20000},

    # ---- armor ----
    "clothing": {"name": "Clothing", "type": "armor", "cat": "any", "def": 1, "price": 10},
    "leather_clothing": {"name": "Leather Clothing", "type": "armor", "cat": "any", "def": 2, "price": 50},
    "cloth_robe": {"name": "Cloth Robe", "type": "armor", "cat": "robe", "def": 2, "mdef": 2, "price": 100},
    "white_robe": {"name": "White Robe", "type": "armor", "cat": "robe", "def": 3, "mdef": 4, "mag": 2,
                   "price": 300},
    "black_robe": {"name": "Black Robe", "type": "armor", "cat": "robe", "def": 3, "mdef": 4, "mag": 3,
                   "price": 300},
    "gaia_gear": {"name": "Gaia Gear", "type": "armor", "cat": "robe", "def": 8, "mdef": 10, "mag": 6,
                  "price": 3500},
    "sage_surplice": {"name": "Sage's Surplice", "type": "armor", "cat": "robe", "def": 14, "mdef": 18,
                      "mag": 12, "price": 15000},
    "luminous_robe": {"name": "Luminous Robe", "type": "armor", "cat": "robe", "def": 22, "mdef": 28, "mag": 20,
                      "price": 40000},
    "kenpo_gi": {"name": "Kenpo Gi", "type": "armor", "cat": "light", "def": 4, "price": 300},
    "black_belt_gi": {"name": "Black Belt Gi", "type": "armor", "cat": "light", "def": 12, "atk": 4,
                      "price": 6000},
    "ninja_gear": {"name": "Ninja Gear", "type": "armor", "cat": "light", "def": 20, "agi": 4, "price": 18000},
    "power_sash": {"name": "Power Sash", "type": "armor", "cat": "light", "def": 30, "atk": 10, "price": 42000},
    "bronze_armor": {"name": "Bronze Armor", "type": "armor", "cat": "heavy", "def": 3, "price": 70},
    "iron_armor": {"name": "Iron Armor", "type": "armor", "cat": "heavy", "def": 4, "price": 150},
    "mythril_armor": {"name": "Mythril Armor", "type": "armor", "cat": "heavy", "def": 12, "price": 3500},
    "flame_mail": {"name": "Flame Mail", "type": "armor", "cat": "heavy", "def": 20, "mdef": 6, "price": 10000},
    "ice_armor": {"name": "Ice Armor", "type": "armor", "cat": "heavy", "def": 24, "mdef": 8, "price": 15000},
    "dragon_mail": {"name": "Dragon Mail", "type": "armor", "cat": "heavy", "def": 34, "mdef": 12,
                    "price": 32000},
    "crystal_mail": {"name": "Crystal Mail", "type": "armor", "cat": "heavy", "def": 46, "mdef": 20,
                     "price": 60000},
}

# --------------------------------------------------------------------------
# MONSTERS
# lvl drives the base stats; hp/atk/def/mag/xp/gil multiply them.
# weak: elements that deal double damage. undead: healing hurts it.
# specials: {"name", "power", "target": one|all|heal_ally, "element", "chance", "ramp"}
# drops: [(item_id, chance)]
# --------------------------------------------------------------------------
def M(name, lvl, hp=1.0, atk=1.0, df=1.0, mag=1.0, xp=1.0, gil=1.0, weak=(), undead=False,
      specials=(), drops=(), boss=False, agi=None):
    return {"name": name, "lvl": lvl, "hp_m": hp, "atk_m": atk, "def_m": df, "mag_m": mag,
            "xp_m": xp, "gil_m": gil, "weak": list(weak), "undead": undead, "specials": list(specials),
            "drops": list(drops), "boss": boss, "agi": agi}

MONSTERS = {
    # Baron region
    "goblin": M("Goblin", 1, drops=[("potion", 0.15)]),
    "floating_eye": M("Floating Eye", 2, hp=0.8, weak=["wind"], drops=[("potion", 0.1)]),
    "sword_rat": M("Sword Rat", 2, atk=1.1, hp=0.9),
    "larva": M("Larva", 1, hp=0.8, atk=0.8, weak=["fire"]),
    "imp": M("Imp", 3, specials=[{"name": "Fire", "power": 12, "target": "one", "element": "fire", "chance": 0.2}]),
    # Mist Cave
    "mist_dragon": M("Mist Dragon", 5, hp=2.6, atk=0.95, df=1.1, mag=1.1, xp=8, gil=8, boss=True, weak=["fire"],
                     specials=[{"name": "Cold Mist", "power": 22, "target": "all", "element": "ice",
                                "chance": 0.35}],
                     drops=[("hi_potion", 1.0), ("phoenix_down", 0.6)]),
    # Kaipo desert
    "sandman": M("Sandman", 4, weak=["water"]),
    "sand_worm": M("Sand Worm", 5, hp=1.3, atk=1.1, weak=["ice"]),
    "zu": M("Zu", 5, hp=1.1, atk=1.2, weak=["wind"]),
    "desert_sahagin": M("Desert Sahagin", 4, weak=["lightning"], drops=[("potion", 0.2)]),
    # Antlion's Den
    "basilisk": M("Basilisk", 7, hp=1.0, atk=1.1, drops=[("hi_potion", 0.05)]),
    "cream": M("Cream", 6, hp=0.9, df=2.5, weak=["fire"]),
    "tiny_mage": M("Tiny Mage", 7, hp=0.8, atk=0.6,
                   specials=[{"name": "Blizzard", "power": 22, "target": "one", "element": "ice",
                              "chance": 0.5}]),
    "antlion": M("Antlion", 10, hp=2.8, atk=1.0, df=1.2, xp=8, gil=8, boss=True, weak=["ice"],
                 specials=[{"name": "Sand Storm", "power": 30, "target": "all", "element": "earth",
                            "chance": 0.3}],
                 drops=[("bomb_fragment", 1.0), ("wind_spear", 0.15), ("ice_claw", 0.15)]),
    # Fabul / Mt. Hobs
    "bomb": M("Bomb", 9, hp=0.9, weak=["ice"],
              specials=[{"name": "Self-Destruct", "power": 45, "target": "one", "element": "fire",
                         "chance": 0.15}],
              drops=[("bomb_fragment", 0.15)]),
    "gray_bomb": M("Gray Bomb", 10, hp=1.1, weak=["ice"], drops=[("bomb_fragment", 0.12)]),
    "spirit": M("Spirit", 9, hp=0.8, undead=True, weak=["fire", "holy"]),
    "skeleton": M("Skeleton", 10, hp=1.1, atk=1.1, undead=True, weak=["fire", "holy"]),
    "gargoyle": M("Gargoyle", 11, hp=1.2, df=1.3, weak=["lightning"]),
    # Mysidia region
    "cockatrice": M("Cockatrice", 13, hp=1.0, atk=1.1, weak=["wind"]),
    "mad_ogre": M("Mad Ogre", 14, hp=1.4, atk=1.3, df=0.8),
    "lilith": M("Lilith", 13, hp=0.9, specials=[{"name": "Thunder", "power": 30, "target": "one",
                                                 "element": "lightning", "chance": 0.35}]),
    # Mt. Ordeals
    "zombie": M("Zombie", 15, hp=1.2, undead=True, weak=["fire", "holy"], drops=[("potion", 0.2)]),
    "ghoul": M("Ghoul", 16, hp=1.2, atk=1.2, undead=True, weak=["fire", "holy"]),
    "revenant": M("Revenant", 17, hp=1.3, undead=True, weak=["fire", "holy"], drops=[("phoenix_down", 0.08)]),
    "soul": M("Soul", 16, hp=0.8, undead=True, weak=["fire", "holy"],
              specials=[{"name": "Blizzard", "power": 34, "target": "one", "element": "ice", "chance": 0.4}]),
    "skull": M("Skull", 17, hp=1.1, atk=1.2, undead=True, weak=["fire", "holy"]),
    "scarmiglione": M("Scarmiglione", 18, hp=3.0, atk=1.0, df=1.1, mag=1.1, xp=8, gil=8, boss=True, undead=True,
                      weak=["fire", "holy"],
                      specials=[{"name": "Blizzara", "power": 60, "target": "one", "element": "ice",
                                 "chance": 0.35},
                                {"name": "Cursed Breath", "power": 36, "target": "all", "chance": 0.2}],
                      drops=[("hi_potion", 1.0), ("mythril_armor", 0.25), ("gaia_gear", 0.25)]),
    # Troia region
    "treant": M("Treant", 18, hp=1.4, weak=["fire"]),
    "alligator": M("Alligator", 18, hp=1.3, atk=1.2, weak=["lightning"]),
    "hydra": M("Hydra", 20, hp=1.4, specials=[{"name": "Fire Breath", "power": 50, "target": "all",
                                               "element": "fire", "chance": 0.2}], weak=["ice"]),
    # Tower of Zot
    "flame_hound": M("Flame Hound", 23, hp=1.1, weak=["ice"],
                     specials=[{"name": "Fire Breath", "power": 55, "target": "all", "element": "fire",
                                "chance": 0.25}]),
    "ice_lizard": M("Ice Lizard", 23, hp=1.1, weak=["fire"],
                    specials=[{"name": "Cold Breath", "power": 55, "target": "all", "element": "ice",
                               "chance": 0.25}]),
    "black_knight": M("Black Knight", 24, hp=1.3, atk=1.3, df=1.3, weak=["holy"], drops=[("hi_potion", 0.15)]),
    "marionette": M("Marionette", 24, hp=0.9, atk=1.1),
    "puppeteer": M("Puppeteer", 25, hp=1.0, specials=[{"name": "Fira", "power": 60, "target": "one",
                                                       "element": "fire", "chance": 0.4}]),
    "sandy": M("Sandy", 25, hp=1.0, atk=0.6, mag=0.9, xp=4, gil=4, boss=True,
               specials=[{"name": "Fira", "power": 50, "target": "one", "element": "fire", "chance": 0.4}],
               drops=[("ether", 1.0)]),
    "cindy": M("Cindy", 25, hp=1.2, atk=0.7, xp=4, gil=4, boss=True,
               specials=[{"name": "Delta Attack", "power": 55, "target": "all", "chance": 0.2}],
               drops=[("x_potion", 0.5), ("power_staff", 0.15)]),
    "mindy": M("Mindy", 25, hp=0.9, atk=0.6, mag=0.9, xp=4, gil=4, boss=True,
               specials=[{"name": "Cura", "power": 160, "target": "heal_ally", "chance": 0.35},
                         {"name": "Thundara", "power": 50, "target": "one", "element": "lightning",
                          "chance": 0.3}],
               drops=[("thunder_rod", 0.2), ("ninja_gear", 0.1)]),
    # Mythril region
    "chimera": M("Chimera", 24, hp=1.3, atk=1.2, specials=[{"name": "Blaze", "power": 60, "target": "all",
                                                            "element": "fire", "chance": 0.2}], weak=["ice"]),
    "medusa": M("Medusa", 23, hp=1.0, specials=[{"name": "Gaze", "power": 55, "target": "one", "chance": 0.3}]),
    # Underworld: Agart / Dwarven Castle / Cave of Eblan
    "ironback": M("Ironback", 27, hp=1.4, df=1.6, weak=["lightning"]),
    "mind_flayer": M("Mind Flayer", 28, hp=1.0, mag=1.4,
                     specials=[{"name": "Mind Blast", "power": 70, "target": "all", "chance": 0.3}]),
    "red_giant": M("Red Giant", 31, hp=1.6, atk=1.4, weak=["ice"]),
    "black_lizard": M("Black Lizard", 30, hp=1.2, weak=["fire"]),
    "clay_golem": M("Clay Golem", 33, hp=1.6, df=1.4, weak=["water"]),
    "ghost_knight": M("Ghost Knight", 34, hp=1.3, atk=1.3, undead=True, weak=["holy", "fire"]),
    # Tomra / Sealed Cave
    "trap_door": M("Trap Door", 37, hp=1.2, atk=1.3, df=1.4, drops=[("ether", 0.1)]),
    "mimic": M("Mimic", 38, hp=1.4, atk=1.4, gil=3, drops=[("x_potion", 0.15)]),
    "dark_grenade": M("Dark Grenade", 38, hp=1.0, weak=["ice"],
                      specials=[{"name": "Explode", "power": 110, "target": "one", "element": "fire",
                                 "chance": 0.2}]),
    "evil_mask": M("Evil Mask", 39, hp=1.1, specials=[{"name": "Doom Gaze", "power": 90, "target": "one",
                                                       "chance": 0.3}]),
    "demon_wall": M("Demon Wall", 41, hp=3.4, atk=1.0, df=1.3, mag=1.0, xp=8, gil=8, boss=True,
                    specials=[{"name": "Crush", "power": 60, "target": "all", "chance": 0.4, "ramp": 12}],
                    drops=[("elixir", 1.0), ("dragon_mail", 0.25), ("murasame", 0.15),
                           ("stardust_rod", 0.15), ("gungnir", 0.15)]),
    # Feymarch / Land of Summons
    "red_dragon": M("Red Dragon", 44, hp=1.6, atk=1.4, weak=["ice"],
                    specials=[{"name": "Fire Breath", "power": 120, "target": "all", "element": "fire",
                               "chance": 0.2}]),
    "blue_dragon": M("Blue Dragon", 45, hp=1.6, atk=1.4, weak=["fire"],
                     specials=[{"name": "Lightning Breath", "power": 120, "target": "all",
                                "element": "lightning", "chance": 0.2}]),
    "behemoth": M("Behemoth", 48, hp=2.0, atk=1.6, xp=1.5, gil=1.5, drops=[("elixir", 0.03)]),
    "malboro": M("Malboro", 46, hp=1.5, specials=[{"name": "Bad Breath", "power": 100, "target": "all",
                                                   "chance": 0.25}], weak=["fire"],
                 drops=[("dry_ether", 0.05)]),
    "coeurl": M("Coeurl", 46, hp=1.2, atk=1.3, agi=70, weak=["wind"]),
}

# --------------------------------------------------------------------------
# TOWNS — inn price is the per-night price.
# --------------------------------------------------------------------------
TOWNS = {
    "baron": {"name": "Baron", "inn": 50, "min_level": 1,
              "shop": ["potion", "phoenix_down", "tent", "spear", "dark_sword", "legend_sword", "rod", "staff",
                       "whip", "dreamer_harp", "fire_claw", "ashura", "clothing", "leather_clothing",
                       "bronze_armor", "iron_armor", "cloth_robe", "kenpo_gi"],
              "hunt": {"name": "Baron Plains", "monsters": ["goblin", "floating_eye", "sword_rat", "larva", "imp"]},
              "dungeon": "mist_cave"},
    "kaipo": {"name": "Kaipo", "inn": 50, "min_level": 4,
              "shop": ["potion", "phoenix_down", "tent", "healing_staff", "flame_rod", "ice_rod", "white_robe",
                       "black_robe"],
              "hunt": {"name": "Kaipo Desert", "monsters": ["sandman", "sand_worm", "zu", "desert_sahagin"]},
              "dungeon": "antlion_den"},
    "fabul": {"name": "Fabul", "inn": 100, "min_level": 8,
              "shop": ["potion", "hi_potion", "phoenix_down", "tent", "bomb_fragment", "antarctic_wind",
                       "zeus_wrath", "ice_claw", "chain_whip", "kotetsu", "lamia_harp"],
              "hunt": {"name": "Mt. Hobs Trail", "monsters": ["bomb", "gray_bomb", "spirit", "skeleton",
                                                              "gargoyle"]}},
    "mysidia": {"name": "Mysidia", "inn": 200, "min_level": 12,
                "shop": ["potion", "hi_potion", "phoenix_down", "tent", "cottage", "shadow_blade",
                         "mythril_sword", "wind_spear", "mythril_staff", "mythril_armor", "gaia_gear"],
                "hunt": {"name": "Mysidian Coast", "monsters": ["cockatrice", "mad_ogre", "lilith", "zombie"]},
                "dungeon": "mt_ordeals"},
    "troia": {"name": "Troia", "inn": 400, "min_level": 17,
              "shop": ["hi_potion", "phoenix_down", "cottage", "ether", "thunder_rod", "black_belt_gi",
                       "blitz_whip"],
              "hunt": {"name": "Troian Forest", "monsters": ["treant", "alligator", "hydra"]},
              "dungeon": "tower_of_zot"},
    "mythril": {"name": "Mythril", "inn": 500, "min_level": 21,
                "shop": ["hi_potion", "phoenix_down", "cottage", "ether", "flame_sword", "flame_lance",
                         "thunder_claw", "kikuichimonji", "flame_mail"],
                "hunt": {"name": "Mythril Hills", "monsters": ["chimera", "medusa", "black_knight"]}},
    "agart": {"name": "Agart", "inn": 50, "min_level": 24,
              "shop": ["hi_potion", "phoenix_down", "cottage", "ether", "ice_armor", "power_staff",
                       "sage_surplice", "apollo_harp"],
              "hunt": {"name": "Agart Crater", "monsters": ["ironback", "mind_flayer", "chimera"]}},
    "dwarven_castle": {"name": "Dwarven Castle", "inn": 600, "min_level": 28,
                       "shop": ["hi_potion", "x_potion", "phoenix_down", "cottage", "ether", "deathbringer",
                                "defender", "cat_claw", "murasame", "ninja_gear", "dragon_whip"],
                       "hunt": {"name": "Underworld Wastes", "monsters": ["red_giant", "black_lizard",
                                                                          "ironback", "mind_flayer"]}},
    "cave_eblan": {"name": "Cave of Eblan", "inn": 700, "min_level": 32,
                   "shop": ["x_potion", "phoenix_down", "cottage", "ether", "dry_ether", "gungnir",
                            "dragon_mail"],
                   "hunt": {"name": "Eblan Passage", "monsters": ["clay_golem", "ghost_knight", "red_giant"]}},
    "tomra": {"name": "Tomra", "inn": 300, "min_level": 36,
              "shop": ["potion", "hi_potion", "x_potion", "phoenix_down", "cottage", "dry_ether",
                       "stardust_rod", "sage_staff", "power_sash"],
              "hunt": {"name": "Tomra Fields", "monsters": ["trap_door", "dark_grenade", "evil_mask"]},
              "dungeon": "sealed_cave"},
    "feymarch": {"name": "Feymarch", "inn": 1200, "min_level": 42,
                 "shop": ["x_potion", "phoenix_down", "cottage", "dry_ether", "excalibur", "holy_lance",
                          "ragnarok", "masamune", "dragon_claw", "crystal_mail", "luminous_robe"],
                 "hunt": {"name": "Land of Summons", "monsters": ["red_dragon", "blue_dragon", "behemoth",
                                                                  "malboro", "coeurl"]}},
}
TOWN_ORDER = list(TOWNS.keys())

# --------------------------------------------------------------------------
# DUNGEONS — floors of random fights, then the boss floor.
# --------------------------------------------------------------------------
DUNGEONS = {
    "mist_cave": {"name": "Mist Cave", "town": "baron", "min_level": 3, "floors": 3,
                  "monsters": ["goblin", "floating_eye", "sword_rat", "imp"], "boss": ["mist_dragon"]},
    "antlion_den": {"name": "Antlion's Den", "town": "kaipo", "min_level": 7, "floors": 4,
                    "monsters": ["basilisk", "cream", "tiny_mage", "sand_worm"], "boss": ["antlion"]},
    "mt_ordeals": {"name": "Mt. Ordeals", "town": "mysidia", "min_level": 15, "floors": 4,
                   "monsters": ["zombie", "ghoul", "revenant", "soul", "skull"], "boss": ["scarmiglione"]},
    "tower_of_zot": {"name": "Tower of Zot", "town": "troia", "min_level": 22, "floors": 5,
                     "monsters": ["flame_hound", "ice_lizard", "black_knight", "marionette", "puppeteer"],
                     "boss": ["sandy", "cindy", "mindy"]},
    "sealed_cave": {"name": "Sealed Cave", "town": "tomra", "min_level": 38, "floors": 5,
                    "monsters": ["trap_door", "mimic", "dark_grenade", "evil_mask"], "boss": ["demon_wall"]},
}

# Difficulty knobs
SOLO_DUNGEON_MULT = 1.25      # solo: monsters in dungeons get +25% HP and attack
SOLO_DUNGEON_XP_BONUS = 1.20  # solo: +20% XP as compensation
PARTY_HP_PER_EXTRA = 0.6      # party: monster HP x (1 + 0.6 per extra member)
PARTY_MAX = 5                 # max party size
ROUND_TIMEOUT = 60            # seconds before an AFK party member auto-defends
DEATH_GIL_LOSS = 0.10         # lose 10% gil on a party wipe
