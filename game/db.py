"""SQLite persistence: players, inventory, parties."""
import json
import random
import sqlite3
import string
import threading

_lock = threading.Lock()


class DB:
    def __init__(self, path="grandefantasia.db"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self._init()

    def _init(self):
        c = self.conn
        c.executescript("""
        CREATE TABLE IF NOT EXISTS players (
            user_id INTEGER PRIMARY KEY,
            chat_id INTEGER NOT NULL,
            username TEXT,
            name TEXT NOT NULL,
            cls TEXT NOT NULL,
            level INTEGER NOT NULL DEFAULT 1,
            xp INTEGER NOT NULL DEFAULT 0,
            hp INTEGER NOT NULL,
            mp INTEGER NOT NULL,
            gil INTEGER NOT NULL DEFAULT 200,
            town TEXT NOT NULL DEFAULT 'baron',
            weapon TEXT,
            armor TEXT,
            cleared TEXT NOT NULL DEFAULT '[]',
            kills INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS inventory (
            user_id INTEGER NOT NULL,
            item_id TEXT NOT NULL,
            qty INTEGER NOT NULL,
            PRIMARY KEY (user_id, item_id)
        );
        CREATE TABLE IF NOT EXISTS parties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            leader_id INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS party_members (
            party_id INTEGER NOT NULL,
            user_id INTEGER PRIMARY KEY,
            joined_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        c.commit()

    # ---------- players ----------
    def get_player(self, uid):
        r = self.conn.execute("SELECT * FROM players WHERE user_id=?", (uid,)).fetchone()
        if not r:
            return None
        p = dict(r)
        p["cleared"] = json.loads(p["cleared"])
        return p

    def create_player(self, uid, chat_id, username, name, cls, hp, mp, weapon, armor):
        with _lock:
            self.conn.execute(
                "INSERT INTO players (user_id, chat_id, username, name, cls, hp, mp, weapon, armor) "
                "VALUES (?,?,?,?,?,?,?,?,?)", (uid, chat_id, username, name, cls, hp, mp, weapon, armor))
            self.conn.commit()

    def save_player(self, p):
        with _lock:
            self.conn.execute(
                "UPDATE players SET chat_id=?, username=?, level=?, xp=?, hp=?, mp=?, gil=?, town=?, weapon=?, "
                "armor=?, cleared=?, kills=? WHERE user_id=?",
                (p["chat_id"], p.get("username"), p["level"], p["xp"], p["hp"], p["mp"], p["gil"], p["town"],
                 p["weapon"], p["armor"], json.dumps(p["cleared"]), p["kills"], p["user_id"]))
            self.conn.commit()

    def name_taken(self, name):
        return self.conn.execute("SELECT 1 FROM players WHERE lower(name)=lower(?)", (name,)).fetchone() is not None

    def top_players(self, n=10):
        return [dict(r) for r in self.conn.execute(
            "SELECT name, cls, level, xp FROM players ORDER BY level DESC, xp DESC LIMIT ?", (n,))]

    # ---------- inventory ----------
    def inventory(self, uid):
        return {r["item_id"]: r["qty"] for r in
                self.conn.execute("SELECT item_id, qty FROM inventory WHERE user_id=? AND qty>0 ORDER BY item_id",
                                  (uid,))}

    def qty(self, uid, item):
        r = self.conn.execute("SELECT qty FROM inventory WHERE user_id=? AND item_id=?", (uid, item)).fetchone()
        return r["qty"] if r else 0

    def add_item(self, uid, item, n=1):
        with _lock:
            self.conn.execute(
                "INSERT INTO inventory (user_id, item_id, qty) VALUES (?,?,?) "
                "ON CONFLICT(user_id, item_id) DO UPDATE SET qty=qty+excluded.qty", (uid, item, n))
            self.conn.commit()

    def remove_item(self, uid, item, n=1):
        if self.qty(uid, item) < n:
            return False
        with _lock:
            self.conn.execute("UPDATE inventory SET qty=qty-? WHERE user_id=? AND item_id=?", (n, uid, item))
            self.conn.execute("DELETE FROM inventory WHERE qty<=0")
            self.conn.commit()
        return True

    # ---------- parties ----------
    def party_of(self, uid):
        r = self.conn.execute(
            "SELECT p.* FROM parties p JOIN party_members m ON m.party_id=p.id WHERE m.user_id=?",
            (uid,)).fetchone()
        return dict(r) if r else None

    def party_members(self, party_id):
        return [r["user_id"] for r in self.conn.execute(
            "SELECT user_id FROM party_members WHERE party_id=? ORDER BY joined_at, rowid", (party_id,))]

    def party_by_code(self, code):
        r = self.conn.execute("SELECT * FROM parties WHERE code=?", (code.upper(),)).fetchone()
        return dict(r) if r else None

    def create_party(self, leader):
        code = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
        with _lock:
            cur = self.conn.execute("INSERT INTO parties (code, leader_id) VALUES (?,?)", (code, leader))
            self.conn.execute("INSERT INTO party_members (party_id, user_id) VALUES (?,?)", (cur.lastrowid, leader))
            self.conn.commit()
        return self.party_by_code(code)

    def join_party(self, party_id, uid):
        with _lock:
            self.conn.execute("INSERT INTO party_members (party_id, user_id) VALUES (?,?)", (party_id, uid))
            self.conn.commit()

    def leave_party(self, uid):
        """Returns (party, remaining_member_ids) — disbands if empty, passes leadership if leader left."""
        party = self.party_of(uid)
        if not party:
            return None, []
        with _lock:
            self.conn.execute("DELETE FROM party_members WHERE user_id=?", (uid,))
            self.conn.commit()
        rest = self.party_members(party["id"])
        with _lock:
            if not rest:
                self.conn.execute("DELETE FROM parties WHERE id=?", (party["id"],))
            elif party["leader_id"] == uid:
                self.conn.execute("UPDATE parties SET leader_id=? WHERE id=?", (rest[0], party["id"]))
            self.conn.commit()
        return party, rest
