"""
Static game data, for Grande Fantasia.

* Each town has its own per-night inn price.
* Combat stats are generated from a
  monster "level" plus per-monster multipliers so the game stays balanced for
  a chat bot; tweak any number here and restart the bot.
"""

# --------------------------------------------------------------------------
# CLASSES  (base value at level 1, growth per level)
# --------------------------------------------------------------------------
CLASSES = {
    "dark_knight": {
        "name": "Cavaleiro Sombrio", "emoji": "🖤",
        "desc": "Atacante pesado. A escuridão atinge todos os inimigos ao custo de sua própria vida.",
        "hp": (62, 22), "mp": (0, 0), "atk": (13, 2.5), "def": (7, 1.3),
        "mag": (3, 0.4), "mdef": (3, 0.6), "agi": (8, 0.8),
        "weapons": ["dark_sword"], "armor": ["heavy", "any"],
        "start": {"weapon": "dark_sword", "armor": "iron_armor"},
    },
    "paladin": {
        "name": "Paladino", "emoji": "🛡️",
        "desc": "Um Cavaleiro Santo. Cobre os aliados e lança magia de cura.",
        "hp": (56, 20), "mp": (10, 1.3), "atk": (11, 2.2), "def": (8, 1.4),
        "mag": (7, 1.0), "mdef": (7, 1.1), "agi": (8, 0.8),
        "weapons": ["sword"], "armor": ["heavy", "any"],
        "start": {"weapon": "legend_sword", "armor": "iron_armor"},
    },
    "dragon_knight": {
        "name": "Cavaleiro Dragão", "emoji": "🐉",
        "desc": "Dá um salto em direção ao céu, desviando ataques e caindo com tudo no adversário.",
        "hp": (56, 20), "mp": (0, 0), "atk": (12, 2.4), "def": (7, 1.5),
        "mag": (3, 0.4), "mdef": (4, 0.7), "agi": (9, 1.0),
        "weapons": ["spear"], "armor": ["heavy", "any"],
        "start": {"weapon": "spear", "armor": "iron_armor"},
    },
    "monk": {
        "name": "Monge", "emoji": "👊",
        "desc": "Defensor das artes marciais. A habilidade Focar dobra a força do próximo ataque, enquanto Chutar acerta todos os inimigos.",
        "hp": (60, 21), "mp": (0, 0), "atk": (12, 2.9), "def": (5, 1.9),
        "mag": (3, 0.4), "mdef": (4, 0.7), "agi": (10, 1.2),
        "weapons": ["claw"], "armor": ["light", "any"],
        "start": {"weapon": "fire_claw", "armor": "kenpo_gi"},
    },
    "ninja": {
        "name": "Ninja", "emoji": "🥷",
        "desc": "A clase mais rápida. Ninjutsu ataca todos os inimigos; Fumaça garante a fuga.",
        "hp": (48, 17), "mp": (8, 1.0), "atk": (11, 2.2), "def": (5, 0.9),
        "mag": (7, 1.1), "mdef": (5, 0.9), "agi": (13, 1.4),
        "weapons": ["katana"], "armor": ["light", "any"],
        "start": {"weapon": "ashura", "armor": "leather_clothing"},
    },
    "white_mage": {
        "name": "Curandeiro", "emoji": "🤍",
        "desc": "Restaurador. Cura, traz de volta a vida e, depois, Poder Divino.",
        "hp": (42, 15), "mp": (15, 2.5), "atk": (7, 1.3), "def": (4, 0.8),
        "mag": (12, 2.4), "mdef": (9, 1.5), "agi": (9, 0.9),
        "weapons": ["staff"], "armor": ["robe", "any"],
        "start": {"weapon": "staff", "armor": "white_robe"},
    },
    "black_mage": {
        "name": "Bruxo", "emoji": "🖤🔥",
        "desc": "Usa dano mágico elemental: Fogo, Gelo, Raios e suas melhorias.",
        "hp": (38, 13), "mp": (16, 2.5), "atk": (5, 0.8), "def": (3, 0.6),
        "mag": (13, 2.7), "mdef": (8, 1.5), "agi": (8, 0.9),
        "weapons": ["rod"], "armor": ["robe", "any"],
        "start": {"weapon": "rod", "armor": "black_robe"},
    },
    "summoner": {
        "name": "Invocador", "emoji": "🌀",
        "desc": "Invoca os Espíritos — Ave Corredora, Rainha do Gelo, Espírito do Trovão, Ifrit, Titan, Leviathan, Bahamut.",
        "hp": (38, 13), "mp": (15, 2.5), "atk": (5, 0.9), "def": (3, 0.6),
        "mag": (12, 2.6), "mdef": (8, 1.4), "agi": (9, 0.9),
        "weapons": ["whip", "rod"], "armor": ["robe", "any"],
        "start": {"weapon": "whip", "armor": "cloth_robe"},
    },
    "bard": {
        "name": "Bardo", "emoji": "🎵",
        "desc": "É um suporte. Sua música cura o grupo, e a poção é compartilhada com todos.",
        "hp": (45, 16), "mp": (6, 0.8), "atk": (7, 1.3), "def": (4, 0.8),
        "mag": (8, 1.3), "mdef": (6, 1.0), "agi": (10, 1.0),
        "weapons": ["harp"], "armor": ["light", "any"],
        "start": {"weapon": "dreamer_harp", "armor": "leather_clothing"},
    },
    "sage": {
        "name": "Sábio", "emoji": "📜",
        "desc": "Possui conhecimento de magia curativa e elemental — e, no final, Meteoro.",
        "hp": (42, 14), "mp": (14, 2.5), "atk": (6, 1.0), "def": (4, 0.7),
        "mag": (12, 2.4), "mdef": (9, 1.5), "agi": (8, 0.8),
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
    "darkness": {"name": "Escuridão", "classes": ["dark_knight"], "level": 1, "mp": 0, "hp_cost": 0.08,
                 "kind": "phys", "target": "all_enemies", "mult": 1.0},
    "souleater": {"name": "Devorador de Almas", "classes": ["dark_knight"], "level": 18, "mp": 0, "hp_cost": 0.12,
                  "kind": "phys", "target": "enemy", "mult": 2.6, "drain": 0.5},
    # Paladin
    "cover": {"name": "Proteção", "classes": ["paladin"], "level": 1, "mp": 0, "kind": "buff", "target": "self",
              "buff": "cover"},
    # Dragon Knight
    "jump": {"name": "Salto", "classes": ["dragon_knight"], "level": 1, "mp": 0, "kind": "buff", "target": "enemy",
             "buff": "jump", "mult": 2.2},
    "spiral_lance": {"name": "Lança Espiral", "classes": ["dragon_knight"], "level": 15, "mp": 0, "kind": "phys", "target": "enemy",
               "mult": 1.3, "drain": 0.4},
    # Monk
    "focus": {"name": "Focar", "classes": ["monk"], "level": 1, "mp": 0, "kind": "buff", "target": "self",
              "buff": "focus"},
    "kick": {"name": "Chute", "classes": ["monk"], "level": 8, "mp": 0, "kind": "phys", "target": "all_enemies",
             "mult": 0.8},
    "chakra": {"name": "Chakra", "classes": ["monk"], "level": 15, "mp": 0, "kind": "heal", "target": "self",
               "pct": 0.30},
    # Ninja
    "flame": {"name": "Labareda", "classes": ["ninja"], "level": 5, "mp": 6, "kind": "magic", "target": "all_enemies",
              "power": 22, "element": "fire"},
    "smoke": {"name": "Fumaça", "classes": ["ninja"], "level": 10, "mp": 3, "kind": "flee", "target": "self"},
    "flood": {"name": "Inundação", "classes": ["ninja"], "level": 20, "mp": 20, "kind": "magic",
              "target": "all_enemies", "power": 70, "element": "water"},
    "blitz": {"name": "Trovoada", "classes": ["ninja"], "level": 30, "mp": 30, "kind": "magic",
              "target": "all_enemies", "power": 140, "element": "lightning"},
    # White magic
    "cure": {"name": "Cura", "classes": ["white_mage", "paladin", "sage"], "level": 1, "mp": 3, "kind": "heal",
             "target": "ally", "power": 25},
    "gust": {"name": "Rajada", "classes": ["white_mage"], "level": 4, "mp": 4, "kind": "magic", "target": "enemy",
             "power": 24, "element": "wind"},
    "greater_cure": {"name": "Super Cura", "classes": ["white_mage", "paladin", "sage"], "level": 12, "mp": 9, "kind": "heal",
             "target": "ally", "power": 90},
    "raise": {"name": "Ressureição", "classes": ["white_mage", "sage"], "level": 14, "mp": 8, "kind": "revive",
              "target": "ally", "pct": 0.25},
    "divine_cure": {"name": "Cura Divina", "classes": ["white_mage", "sage"], "level": 24, "mp": 18, "kind": "heal",
               "target": "all_allies", "power": 150},
    "holy": {"name": "Poder Divino", "classes": ["white_mage"], "level": 34, "mp": 40, "kind": "magic", "target": "enemy",
             "power": 320, "element": "holy"},
    # Black magic
    "fire": {"name": "Fogo", "classes": ["black_mage", "sage"], "level": 1, "mp": 5, "kind": "magic",
             "target": "enemy", "power": 22, "element": "fire"},
    "blizzard": {"name": "Nevasca", "classes": ["black_mage", "sage"], "level": 1, "mp": 5, "kind": "magic",
                 "target": "enemy", "power": 22, "element": "ice"},
    "thunder": {"name": "Raio", "classes": ["black_mage", "sage"], "level": 3, "mp": 5, "kind": "magic",
                "target": "enemy", "power": 22, "element": "lightning"},
    "fire_2": {"name": "Fogaréu", "classes": ["black_mage", "sage"], "level": 15, "mp": 15, "kind": "magic",
             "target": "enemy", "power": 60, "element": "fire"},
    "blizzard_2": {"name": "Tempestade de Gelo", "classes": ["black_mage", "sage"], "level": 15, "mp": 15, "kind": "magic",
                 "target": "enemy", "power": 60, "element": "ice"},
    "thunder_2": {"name": "Mega Trovão", "classes": ["black_mage", "sage"], "level": 16, "mp": 15, "kind": "magic",
                 "target": "enemy", "power": 60, "element": "lightning"},
    "fire_3": {"name": "Fogo de Dragão", "classes": ["black_mage"], "level": 30, "mp": 30, "kind": "magic",
               "target": "enemy", "power": 140, "element": "fire"},
    "blizzard_3": {"name": "Zero Absoluto!", "classes": ["black_mage"], "level": 30, "mp": 30, "kind": "magic",
                 "target": "enemy", "power": 140, "element": "ice"},
    "thunder_3": {"name": "Tempestade de Raios", "classes": ["black_mage"], "level": 31, "mp": 30, "kind": "magic",
                 "target": "enemy", "power": 140, "element": "lightning"},
    "meteor": {"name": "Meteoro", "classes": ["sage", "black_mage"], "level": 45, "mp": 99, "kind": "magic",
               "target": "all_enemies", "power": 380},
    # Summons
    "swift_bird": {"name": "Ave Corredora", "classes": ["summoner"], "level": 1, "mp": 5, "kind": "magic",
                "target": "enemy", "power": 28},
    "ice_queen": {"name": "Rainha do Gelo", "classes": ["summoner"], "level": 8, "mp": 15, "kind": "magic",
              "target": "all_enemies", "power": 40, "element": "ice"},
    "thunder_spirit": {"name": "Espírito do Trovão", "classes": ["summoner"], "level": 12, "mp": 18, "kind": "magic",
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
    "sing": {"name": "Cantar", "classes": ["bard"], "level": 1, "mp": 0, "kind": "heal", "target": "all_allies",
             "power": 12},
    "hide": {"name": "Esconder", "classes": ["bard"], "level": 3, "mp": 0, "kind": "buff", "target": "self",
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
    "potion": {"name": "Poção", "type": "consumable", "price": 30, "effect": "heal", "power": 50},
    "hi_potion": {"name": "Poção Superior", "type": "consumable", "price": 150, "effect": "heal", "power": 250},
    "x_potion": {"name": "Poção X", "type": "consumable", "price": 3000, "effect": "heal", "power": 1500},
    "ether": {"name": "Ether", "type": "consumable", "price": 1500, "effect": "mp", "power": 60},
    "dry_ether": {"name": "Ether Seco", "type": "consumable", "price": 5000, "effect": "mp", "power": 150},
    "elixir": {"name": "Elixir", "type": "consumable", "price": 20000, "effect": "full"},
    "phoenix_feather": {"name": "Pena de Fênix", "type": "consumable", "price": 100, "effect": "revive", "pct": 0.25},
    "tent": {"name": "Tenda", "type": "consumable", "price": 100, "effect": "tent", "pct": 0.5, "field_only": True},
    "cottage": {"name": "Barraca", "type": "consumable", "price": 500, "effect": "tent", "pct": 1.0,
                "field_only": True},
    "bomb_fragment": {"name": "Fragmento de Bomba", "type": "consumable", "price": 200, "effect": "damage",
                      "power": 80, "element": "fire", "target": "all_enemies"},
    "antarctic_wind": {"name": "Vento Antárctico", "type": "consumable", "price": 200, "effect": "damage",
                       "power": 80, "element": "ice", "target": "all_enemies"},
    "zeus_wrath": {"name": "Ira de Zeus", "type": "consumable", "price": 200, "effect": "damage",
                   "power": 80, "element": "lightning", "target": "all_enemies"},

    # ---- weapons ----
    # Dark swords (Dark Knight)
    "dark_sword": {"name": "Espada Sombria", "type": "weapon", "cat": "dark_sword", "atk": 5, "price": 200},
    "shadow_blade": {"name": "Lâmina Sombria", "type": "weapon", "cat": "dark_sword", "atk": 16, "price": 2500},
    "deathbringer": {"name": "Portador da Morte", "type": "weapon", "cat": "dark_sword", "atk": 34, "price": 16000},
    "ragnarok": {"name": "Ragnarok", "type": "weapon", "cat": "dark_sword", "atk": 70, "price": 60000},
    # Swords (Paladin)
    "legend_sword": {"name": "Espada Lendária", "type": "weapon", "cat": "sword", "atk": 5, "price": 200},
    "silver_sword": {"name": "Espada de Prata", "type": "weapon", "cat": "sword", "atk": 16, "price": 3000},
    "flame_sword": {"name": "Espada Flamejante", "type": "weapon", "cat": "sword", "atk": 26, "price": 9000,
                    "element": "fire"},
    "defender": {"name": "Defender", "type": "weapon", "cat": "sword", "atk": 40, "def": 6, "price": 22000},
    "excalibur": {"name": "Excalibur", "type": "weapon", "cat": "sword", "atk": 60, "price": 50000,
                  "element": "holy"},
    # Spears (Dragon Knight)
    "spear": {"name": "Lança", "type": "weapon", "cat": "spear", "atk": 6, "price": 60},
    "wind_spear": {"name": "Lança do Vento", "type": "weapon", "cat": "spear", "atk": 18, "price": 3500,
                   "element": "wind"},
    "flame_lance": {"name": "Lança Flamejante", "type": "weapon", "cat": "spear", "atk": 30, "price": 11000,
                    "element": "fire"},
    "gungnir": {"name": "Gungnir", "type": "weapon", "cat": "spear", "atk": 52, "price": 38000},
    "holy_lance": {"name": "Lança Sagrada", "type": "weapon", "cat": "spear", "atk": 68, "price": 60000,
                   "element": "holy"},
    # Claws (Monk)
    "fire_claw": {"name": "Garras de Fogo", "type": "weapon", "cat": "claw", "atk": 6, "price": 350, "element": "fire"},
    "ice_claw": {"name": "Garras de Gelo", "type": "weapon", "cat": "claw", "atk": 14, "price": 2200, "element": "ice"},
    "thunder_claw": {"name": "Garras de Trovão", "type": "weapon", "cat": "claw", "atk": 24, "price": 8000,
                     "element": "lightning"},
    "cat_claw": {"name": "Garras de Felino", "type": "weapon", "cat": "claw", "atk": 40, "price": 25000},
    "dragon_claw": {"name": "Garras de Dragão", "type": "weapon", "cat": "claw", "atk": 62, "price": 55000},
    # Katanas (Ninja)
    "ashura": {"name": "Ashura", "type": "weapon", "cat": "katana", "atk": 6, "price": 400},
    "kotetsu": {"name": "Kotetsu", "type": "weapon", "cat": "katana", "atk": 16, "price": 3200},
    "kikuichimonji": {"name": "Kikuichimonji", "type": "weapon", "cat": "katana", "atk": 30, "price": 12000},
    "murasame": {"name": "Murasame", "type": "weapon", "cat": "katana", "atk": 48, "price": 34000},
    "masamune": {"name": "Masamune", "type": "weapon", "cat": "katana", "atk": 66, "price": 60000},
    # Staves (White Mage / Sage)
    "staff": {"name": "Cajado", "type": "weapon", "cat": "staff", "atk": 3, "mag": 2, "price": 160},
    "healing_staff": {"name": "Cajado Curativo", "type": "weapon", "cat": "staff", "atk": 6, "mag": 6, "price": 480},
    "silver_staff": {"name": "Cajado de Prata", "type": "weapon", "cat": "staff", "atk": 10, "mag": 12, "price": 4000},
    "power_staff": {"name": "Cajado do Poder", "type": "weapon", "cat": "staff", "atk": 18, "mag": 20, "price": 15000},
    "sage_staff": {"name": "Cajado do Sábio", "type": "weapon", "cat": "staff", "atk": 24, "mag": 32, "price": 40000},
    "rod": {"name": "Cetro", "type": "weapon", "cat": "rod", "atk": 2, "mag": 3, "price": 100},
    "flame_rod": {"name": "Cetro de Fogo", "type": "weapon", "cat": "rod", "atk": 6, "mag": 8, "price": 700,
                  "element": "fire"},
    "ice_rod": {"name": "Cetro de Gelo", "type": "weapon", "cat": "rod", "atk": 6, "mag": 8, "price": 700,
                "element": "ice"},
    "thunder_rod": {"name": "Cetro de Trovão", "type": "weapon", "cat": "rod", "atk": 8, "mag": 14, "price": 4500,
                    "element": "lightning"},
    "stardust_rod": {"name": "Cetro de Estrelas", "type": "weapon", "cat": "rod", "atk": 14, "mag": 34,
                     "price": 42000},
    # Whips (Summoner)
    "whip": {"name": "Chicote", "type": "weapon", "cat": "whip", "atk": 5, "mag": 1, "price": 300},
    "chain_whip": {"name": "Chicote de Corrente", "type": "weapon", "cat": "whip", "atk": 14, "mag": 4, "price": 3000},
    "blitz_whip": {"name": "Chicote de Blitz", "type": "weapon", "cat": "whip", "atk": 26, "mag": 10, "price": 10000,
                   "element": "lightning"},
    "dragon_whip": {"name": "Chicote de Dragão", "type": "weapon", "cat": "whip", "atk": 40, "mag": 18, "price": 30000},
    # Harps (Bard)
    "dreamer_harp": {"name": "Harpa do Sonhador", "type": "weapon", "cat": "harp", "atk": 6, "mag": 2, "price": 300},
    "lamia_harp": {"name": "Harpa Lamia", "type": "weapon", "cat": "harp", "atk": 16, "mag": 8, "price": 3800},
    "apollo_harp": {"name": "Harpa de Apolo", "type": "weapon", "cat": "harp", "atk": 34, "mag": 16,
                    "price": 20000},

    # ---- armor ----
    "clothing": {"name": "Roupa", "type": "armor", "cat": "any", "def": 1, "price": 10},
    "leather_clothing": {"name": "Roupa de Couro", "type": "armor", "cat": "any", "def": 2, "price": 50},
    "cloth_robe": {"name": "Vestido de Chita", "type": "armor", "cat": "robe", "def": 2, "mdef": 2, "price": 100},
    "white_robe": {"name": "Vestido Branco", "type": "armor", "cat": "robe", "def": 3, "mdef": 3, "mag": 1,
                   "price": 300},
    "black_robe": {"name": "Vestido Preto", "type": "armor", "cat": "robe", "def": 2, "mdef": 2, "mag": 3,
                   "price": 300},
    "gaia_gear": {"name": "Equipamento Gaia", "type": "armor", "cat": "robe", "def": 8, "mdef": 10, "mag": 6,
                  "price": 3500},
    "sage_surplice": {"name": "Suplício do Sábio", "type": "armor", "cat": "robe", "def": 14, "mdef": 18,
                      "mag": 12, "price": 15000},
    "luminous_robe": {"name": "Vestido Luminoso", "type": "armor", "cat": "robe", "def": 22, "mdef": 28, "mag": 20,
                      "price": 40000},
    "kenpo_gi": {"name": "Roupa de Kung-Fu", "type": "armor", "cat": "light", "def": 4, "price": 300},
    "black_belt_gi": {"name": "Cinturão Preto Gi", "type": "armor", "cat": "light", "def": 12, "atk": 4,
                      "price": 6000},
    "ninja_gear": {"name": "Equipamento Ninja", "type": "armor", "cat": "light", "def": 20, "agi": 4, "price": 18000},
    "power_sash": {"name": "Faixa Poderosa", "type": "armor", "cat": "light", "def": 30, "atk": 10, "price": 42000},
    "bronze_armor": {"name": "Armadura de Bronze", "type": "armor", "cat": "heavy", "def": 3, "price": 70},
    "iron_armor": {"name": "Armadura de Ferro", "type": "armor", "cat": "heavy", "def": 4, "price": 150},
    "silver_armor": {"name": "Armadura de Prata", "type": "armor", "cat": "heavy", "def": 12, "price": 3500},
    "flame_mail": {"name": "Armadura de Fogo", "type": "armor", "cat": "heavy", "def": 20, "mdef": 6, "price": 10000},
    "ice_armor": {"name": "Armadura de Gelo", "type": "armor", "cat": "heavy", "def": 24, "mdef": 8, "price": 15000},
    "dragon_mail": {"name": "Armadura de Dragão", "type": "armor", "cat": "heavy", "def": 34, "mdef": 12,
                     "price": 32000},
    "crystal_mail": {"name": "Armadura de Cristal", "type": "armor", "cat": "heavy", "def": 46, "mdef": 20,
                     "price": 60000},
}

# --------------------------------------------------------------------------
# MONSTERS
# lvl drives the base stats; hp/atk/def/mag/xp/gold multiply them.
# weak: elements that deal double damage. undead: healing hurts it.
# specials: {"name", "power", "target": one|all|heal_ally, "element", "chance", "ramp"}
# drops: [(item_id, chance)]
# --------------------------------------------------------------------------
def M(name, lvl, hp=1.0, atk=1.0, df=1.0, mag=1.0, xp=1.0, gold=1.0, weak=(), undead=False,
      specials=(), drops=(), boss=False, agi=None):
    return {"name": name, "lvl": lvl, "hp_m": hp, "atk_m": atk, "def_m": df, "mag_m": mag,
            "xp_m": xp, "gold_m": gold, "weak": list(weak), "undead": undead, "specials": list(specials),
            "drops": list(drops), "boss": boss, "agi": agi}

MONSTERS = {
    # Valdória region
    "goblin": M("Goblin", 1, drops=[("potion", 0.15)]),
    "floating_eye": M("Olho Flutuante", 2, hp=0.8, weak=["wind"], drops=[("potion", 0.1)]),
    "sword_rat": M("Gabiru", 2, atk=1.1, hp=0.9),
    "larva": M("Larva", 1, hp=0.8, atk=0.8, weak=["fire"]),
    "imp": M("Demonio Inferior", 3, specials=[{"name": "Fogo", "power": 12, "target": "one", "element": "fire", "chance": 0.2}]),
    # Mist Cave
    "mist_dragon": M("Dragão da Névoa", 5, hp=2.6, atk=0.95, df=1.1, mag=1.1, xp=8, gold=8, boss=True, weak=["fire"],
                     specials=[{"name": "Névoa Fria", "power": 22, "target": "all", "element": "ice",
                                "chance": 0.35}],
                     drops=[("hi_potion", 1.0), ("phoenix_feather", 0.6)]),
    # Areal desert
    "sandman": M("Homem de Areia", 4, weak=["water"]),
    "sand_worm": M("Verme do Deserto", 5, hp=1.3, atk=1.1, weak=["ice"]),
    "giant_bird": M("Ave Gigante", 5, hp=1.1, atk=1.2, weak=["wind"]),
    "desert_fishman": M("Homem-Peixe do Deserto", 4, weak=["lightning"], drops=[("potion", 0.2)]),
    # Antlion's Den
    "basilisk": M("Basilisco", 7, hp=1.0, atk=1.1, drops=[("hi_potion", 0.05)]),
    "cream": M("Pudim", 6, hp=0.9, df=2.5, weak=["fire"]),
    "tiny_mage": M("Pequeno Mago", 7, hp=0.8, atk=0.6,
                   specials=[{"name": "Nevasca", "power": 22, "target": "one", "element": "ice",
                              "chance": 0.5}]),
    "antlion": M("Formiga-Leão", 10, hp=2.8, atk=1.0, df=1.2, xp=8, gold=8, boss=True, weak=["ice"],
                 specials=[{"name": "Tempestade de Areia", "power": 30, "target": "all", "element": "earth",
                            "chance": 0.3}],
                 drops=[("bomb_fragment", 1.0), ("wind_spear", 0.15), ("ice_claw", 0.15)]),
    # Serrana / Mt. Ventania
    "bomb": M("Bombardeiro", 9, hp=0.9, weak=["ice"],
              specials=[{"name": "Auto-destruição", "power": 45, "target": "one", "element": "fire",
                         "chance": 0.15}],
              drops=[("bomb_fragment", 0.15)]),
    "gray_bomb": M("Bombardeiro Cinza", 10, hp=1.1, weak=["ice"], drops=[("bomb_fragment", 0.12)]),
    "spirit": M("Espírito", 9, hp=0.8, undead=True, weak=["fire", "holy"]),
    "skeleton": M("Esqueleto", 10, hp=1.1, atk=1.1, undead=True, weak=["fire", "holy"]),
    "gargoyle": M("Gárgula", 11, hp=1.2, df=1.3, weak=["lightning"]),
    # Arcânia region
    "cockatrice": M("Cocatriz", 13, hp=1.0, atk=1.1, weak=["wind"]),
    "mad_ogre": M("Ogro Putasso", 14, hp=1.4, atk=1.3, df=0.8),
    "lilith": M("Lilith", 13, hp=0.9, specials=[{"name": "Raio", "power": 30, "target": "one",
                                                 "element": "lightning", "chance": 0.35}]),
    # Mt. Trials
    "zombie": M("Zumbi", 15, hp=1.2, undead=True, weak=["fire", "holy"], drops=[("potion", 0.2)]),
    "ghoul": M("Infectado", 16, hp=1.2, atk=1.2, undead=True, weak=["fire", "holy"]),
    "revenant": M("Assombração", 17, hp=1.3, undead=True, weak=["fire", "holy"], drops=[("phoenix_feather", 0.08)]),
    "soul": M("Alma sombria", 16, hp=0.8, undead=True, weak=["fire", "holy"],
              specials=[{"name": "Nevasca", "power": 34, "target": "one", "element": "ice", "chance": 0.4}]),
    "skull": M("Zé Caveira", 17, hp=1.1, atk=1.2, undead=True, weak=["fire", "holy"]),
    "corpse_king": M("Rei Cadáver", 18, hp=3.0, atk=1.0, df=1.1, mag=1.1, xp=8, gold=8, boss=True, undead=True,
                      weak=["fire", "holy"],
                      specials=[{"name": "Tempestade de Gelo", "power": 60, "target": "one", "element": "ice",
                                 "chance": 0.35},
                                {"name": "Boquinha de cemitério", "power": 36, "target": "all", "chance": 0.2}],
                      drops=[("hi_potion", 1.0), ("silver_armor", 0.25), ("gaia_gear", 0.25)]),
    # Silvânia region
    "treant": M("Barbárvore", 18, hp=1.4, weak=["fire"]),
    "alligator": M("Crocodilo", 18, hp=1.3, atk=1.2, weak=["lightning"]),
    "hydra": M("Hidra", 20, hp=1.4, specials=[{"name": "Bafo de fogo", "power": 50, "target": "all",
                                               "element": "fire", "chance": 0.2}], weak=["ice"]),
    # Storm Tower
    "flame_hound": M("Cão das profundezas", 23, hp=1.1, weak=["ice"],
                     specials=[{"name": "Bafo de fogo", "power": 55, "target": "all", "element": "fire",
                                "chance": 0.25}]),
    "ice_lizard": M("Calango de Gelo", 23, hp=1.1, weak=["fire"],
                    specials=[{"name": "Bafo de gelo", "power": 55, "target": "all", "element": "ice",
                               "chance": 0.25}]),
    "black_knight": M("Cavaleiro Negro", 24, hp=1.3, atk=1.3, df=1.3, weak=["holy"], drops=[("hi_potion", 0.15)]),
    "marionette": M("Marionete", 24, hp=0.9, atk=1.1),
    "puppeteer": M("Manipulador", 25, hp=1.0, specials=[{"name": "Fogaréu", "power": 60, "target": "one",
                                                       "element": "fire", "chance": 0.4}]),
    "sister_iris": M("Irmã Íris", 25, hp=1.0, atk=0.6, mag=0.9, xp=4, gold=4, boss=True,
               specials=[{"name": "Fogaréu", "power": 50, "target": "one", "element": "fire", "chance": 0.4}],
               drops=[("ether", 1.0)]),
    "sister_flora": M("Irmã Flora", 25, hp=1.2, atk=0.7, xp=4, gold=4, boss=True,
               specials=[{"name": "Ataque Triplo", "power": 55, "target": "all", "chance": 0.2}],
               drops=[("x_potion", 0.5), ("power_staff", 0.15)]),
    "sister_luna": M("Irmã Luna", 25, hp=0.9, atk=0.6, mag=0.9, xp=4, gold=4, boss=True,
               specials=[{"name": "Cura", "power": 160, "target": "heal_ally", "chance": 0.35},
                         {"name": "Mega Trovão", "power": 50, "target": "one", "element": "lightning",
                          "chance": 0.3}],
               drops=[("thunder_rod", 0.2), ("ninja_gear", 0.1)]),
    # Argenta region
    "chimera": M("Quimera", 24, hp=1.3, atk=1.2, specials=[{"name": "Fogaréu", "power": 60, "target": "all",
                                                            "element": "fire", "chance": 0.2}], weak=["ice"]),
    "medusa": M("Medusa", 23, hp=1.0, specials=[{"name": "Olhar Petrificante", "power": 55, "target": "one", "chance": 0.3}]),
    # Underworld: Fornalha / Dwarven Castle / Shadow Cave
    "ironback": M("CostaFerrosa", 27, hp=1.4, df=1.6, weak=["lightning"]),
    "mind_flayer": M("Devorador de Mentes", 28, hp=1.0, mag=1.4,
                     specials=[{"name": "Explosão Mental", "power": 70, "target": "all", "chance": 0.3}]),
    "red_giant": M("Gigante Vermelho", 31, hp=1.6, atk=1.4, weak=["ice"]),
    "black_lizard": M("Calango Negro", 30, hp=1.2, weak=["fire"]),
    "clay_golem": M("Golem de Argila", 33, hp=1.6, df=1.4, weak=["water"]),
    "ghost_knight": M("Cavaleiro Fantasma", 34, hp=1.3, atk=1.3, undead=True, weak=["holy", "fire"]),
    # Pedraluz / Sealed Cave
    "trap_door": M("Porta Armadilha", 37, hp=1.2, atk=1.3, df=1.4, drops=[("ether", 0.1)]),
    "mimic": M("Mimico", 38, hp=1.4, atk=1.4, gold=3, drops=[("x_potion", 0.15)]),
    "dark_grenade": M("Granada Sombria", 38, hp=1.0, weak=["ice"],
                      specials=[{"name": "Explodir", "power": 110, "target": "one", "element": "fire",
                                 "chance": 0.2}]),
    "evil_mask": M("Máscara Maligna", 39, hp=1.1, specials=[{"name": "Olhar Maldito", "power": 90, "target": "one",
                                                       "chance": 0.3}]),
    "demon_wall": M("Muralha Demoníaca", 41, hp=3.4, atk=1.0, df=1.3, mag=1.0, xp=8, gold=8, boss=True,
                    specials=[{"name": "Esmagamento", "power": 60, "target": "all", "chance": 0.4, "ramp": 12}],
                    drops=[("elixir", 1.0), ("dragon_mail", 0.25), ("murasame", 0.15),
                           ("stardust_rod", 0.15), ("gungnir", 0.15)]),
    # Etéria region
    "red_dragon": M("Dragão Vermelho", 44, hp=1.6, atk=1.4, weak=["ice"],
                    specials=[{"name": "Bafo de Fogo", "power": 120, "target": "all", "element": "fire",
                               "chance": 0.2}]),
    "blue_dragon": M("Dragão Azul", 45, hp=1.6, atk=1.4, weak=["fire"],
                     specials=[{"name": "Bafo de Raio", "power": 120, "target": "all",
                                "element": "lightning", "chance": 0.2}]),
    "behemoth": M("Behemoth", 48, hp=2.0, atk=1.6, xp=1.5, gold=1.5, drops=[("elixir", 0.03)]),
    "swamp_maw": M("Boca do Pântano", 46, hp=1.5, specials=[{"name": "Mau Hálito", "power": 100, "target": "all",
                                                   "chance": 0.25}], weak=["fire"],
                 drops=[("dry_ether", 0.05)]),
    "static_panther": M("Pantera Estática", 46, hp=1.2, atk=1.3, agi=70, weak=["wind"]),
}

# --------------------------------------------------------------------------
# TOWNS — inn price is the per-night price.
# --------------------------------------------------------------------------
TOWNS = {
    "valdoria": {"name": "Valdória", "inn": 25, "min_level": 1,
              "shop": ["potion", "phoenix_feather", "tent", "spear", "dark_sword", "legend_sword", "rod", "staff",
                       "whip", "dreamer_harp", "fire_claw", "ashura", "clothing", "leather_clothing",
                       "bronze_armor", "iron_armor", "cloth_robe", "kenpo_gi"],
              "hunt": {"name": "Planície de Valdória", "monsters": ["goblin", "floating_eye", "sword_rat", "larva", "imp"]},
              "dungeon": "mist_cave"},
    "areal": {"name": "Areal", "inn": 45, "min_level": 4,
              "shop": ["potion", "phoenix_feather", "tent", "healing_staff", "flame_rod", "ice_rod", "white_robe",
                       "black_robe"],
              "hunt": {"name": "Deserto do Areal", "monsters": ["sandman", "sand_worm", "giant_bird", "desert_fishman"]},
              "dungeon": "antlion_den"},
    "serrana": {"name": "Serrana", "inn": 80, "min_level": 8,
              "shop": ["potion", "hi_potion", "phoenix_feather", "tent", "bomb_fragment", "antarctic_wind",
                       "zeus_wrath", "ice_claw", "chain_whip", "kotetsu", "lamia_harp"],
              "hunt": {"name": "Trilha do Monte Ventania", "monsters": ["bomb", "gray_bomb", "spirit", "skeleton",
                                                              "gargoyle"]}},
    "arcania": {"name": "Arcânia", "inn": 150, "min_level": 12,
                "shop": ["potion", "hi_potion", "phoenix_feather", "tent", "cottage", "shadow_blade",
                         "silver_sword", "wind_spear", "silver_staff", "silver_armor", "gaia_gear"],
                "hunt": {"name": "Costa de Arcânia", "monsters": ["cockatrice", "mad_ogre", "lilith", "zombie"]},
                "dungeon": "mt_trials"},
    "silvania": {"name": "Silvânia", "inn": 250, "min_level": 17,
              "shop": ["hi_potion", "phoenix_feather", "cottage", "ether", "thunder_rod", "black_belt_gi",
                       "blitz_whip"],
              "hunt": {"name": "Floresta de Silvânia", "monsters": ["treant", "alligator", "hydra"]},
              "dungeon": "storm_tower"},
    "argenta": {"name": "Argenta", "inn": 350, "min_level": 21,
                "shop": ["hi_potion", "phoenix_feather", "cottage", "ether", "flame_sword", "flame_lance",
                         "thunder_claw", "kikuichimonji", "flame_mail"],
                "hunt": {"name": "Cordilheira de Argenta", "monsters": ["chimera", "medusa", "black_knight"]}},
    "fornalha": {"name": "Fornalha", "inn": 50, "min_level": 24,
              "shop": ["hi_potion", "phoenix_feather", "cottage", "ether", "ice_armor", "power_staff",
                       "sage_surplice", "apollo_harp"],
              "hunt": {"name": "Cratera da Fornalha", "monsters": ["ironback", "mind_flayer", "chimera"]}},
    "dwarven_castle": {"name": "Castelo dos Anões", "inn": 500, "min_level": 28,
                       "shop": ["hi_potion", "x_potion", "phoenix_feather", "cottage", "ether", "deathbringer",
                                "defender", "cat_claw", "murasame", "ninja_gear", "dragon_whip"],
                       "hunt": {"name": "Terras Infernais", "monsters": ["red_giant", "black_lizard",
                                                                          "ironback", "mind_flayer"]}},
    "shadow_cave": {"name": "Caverna das Sombras", "inn": 700, "min_level": 32,
                   "shop": ["x_potion", "phoenix_feather", "cottage", "ether", "dry_ether", "gungnir",
                            "dragon_mail"],
                   "hunt": {"name": "Passagem das Sombras", "monsters": ["clay_golem", "ghost_knight", "red_giant"]}},
    "pedraluz": {"name": "Pedraluz", "inn": 300, "min_level": 36,
              "shop": ["potion", "hi_potion", "x_potion", "phoenix_feather", "cottage", "dry_ether",
                       "stardust_rod", "sage_staff", "power_sash"],
              "hunt": {"name": "Campos de Pedraluz", "monsters": ["trap_door", "dark_grenade", "evil_mask"]},
              "dungeon": "sealed_cave"},
    "eteria": {"name": "Etéria", "inn": 1000, "min_level": 42,
                 "shop": ["x_potion", "phoenix_feather", "cottage", "dry_ether", "excalibur", "holy_lance",
                          "ragnarok", "masamune", "dragon_claw", "crystal_mail", "luminous_robe"],
                 "hunt": {"name": "Terra dos Invocadores", "monsters": ["red_dragon", "blue_dragon", "behemoth",
                                                                  "swamp_maw", "static_panther"]}},
}
TOWN_ORDER = list(TOWNS.keys())

# --------------------------------------------------------------------------
# DUNGEONS — floors of random fights, then the boss floor.
# --------------------------------------------------------------------------
DUNGEONS = {
    "mist_cave": {"name": "Caverna da Névoa", "town": "valdoria", "min_level": 3, "floors": 3,
                  "monsters": ["goblin", "floating_eye", "sword_rat", "imp"], "boss": ["mist_dragon"]},
    "antlion_den": {"name": "Esconderijo da Formiga-Leão", "town": "areal", "min_level": 7, "floors": 4,
                    "monsters": ["basilisk", "cream", "tiny_mage", "sand_worm"], "boss": ["antlion"]},
    "mt_trials": {"name": "Monte das Provações", "town": "arcania", "min_level": 15, "floors": 4,
                   "monsters": ["zombie", "ghoul", "revenant", "soul", "skull"], "boss": ["corpse_king"]},
    "storm_tower": {"name": "Torre das Tempestades", "town": "silvania", "min_level": 22, "floors": 5,
                     "monsters": ["flame_hound", "ice_lizard", "black_knight", "marionette", "puppeteer"],
                     "boss": ["sister_iris", "sister_flora", "sister_luna"]},
    "sealed_cave": {"name": "Caverna Selada", "town": "pedraluz", "min_level": 38, "floors": 5,
                    "monsters": ["trap_door", "mimic", "dark_grenade", "evil_mask"], "boss": ["demon_wall"]},
}

# Difficulty knobs
DUNGEON_HP_MULT = 1.25       # dungeon monsters (solo and party): extra HP
DUNGEON_ATK_MULT = 1.20      # dungeon monsters (solo and party): extra attack
SOLO_DUNGEON_MULT = 1.15     # solo: monsters in dungeons get +15% HP and attack
SOLO_DUNGEON_XP_BONUS = 1.20  # solo: +20% XP as compensation
PARTY_HP_PER_EXTRA = 0.6      # party: monster HP x (1 + 0.6 per extra member)
PARTY_MAX = 5                 # max party size
ROUND_TIMEOUT = 60            # seconds before an AFK party member auto-defends
MONSTER_DAMAGE_MULT = 1.0     # monster damage multiplier (1.0 = full damage, 0.6 = 60%)
MONSTER_HP_MULT = 1.3         # monster HP multiplier (1.0 = normal HP)
DEATH_GOLD_LOSS = 0.10         # lose 10% gold on a party wipe
