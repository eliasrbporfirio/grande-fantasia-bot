"""Drive bot.py handlers with fake Telegram objects (no network)."""
import asyncio, os, sys, re, random
sys.path.insert(0, '' + __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))) + '')
os.environ['DB_PATH'] = '/tmp/ff4test.db'
if os.path.exists('/tmp/ff4test.db'): os.remove('/tmp/ff4test.db')
import bot
from telegram.error import BadRequest

class Msg:
    _id = [100]
    def __init__(s, chat_id, text, kb):
        Msg._id[0] += 1; s.message_id = Msg._id[0]; s.chat_id = chat_id
        s.chat = type('C', (), {'id': chat_id, 'type': 'private'})(); s.text = text; s.kb = kb; s.photo = None
    async def reply_text(s, text, parse_mode=None, reply_markup=None, **k):
        return FB.send(s.chat_id, text, reply_markup)

class FakeBot:
    def __init__(s): s.msgs = {}
    def send(s, chat_id, text, kb):
        m = Msg(chat_id, text, kb); s.msgs[(chat_id, m.message_id)] = m; return m
    async def send_message(s, chat_id, text, parse_mode=None, reply_markup=None, **k):
        assert len(text) < 4096, len(text)
        return s.send(chat_id, text, reply_markup)
    async def send_photo(s, chat_id, photo, caption=None, parse_mode=None, reply_markup=None, **k):
        assert len(caption) <= 1024
        m = s.send(chat_id, caption, reply_markup); m.photo = [type('P', (), {'file_id': f'FID-{m.message_id}'})()]
        PHOTO_LOG.append(getattr(photo, 'name', photo)); CALLS.append('send_photo'); return m
    async def edit_message_caption(s, chat_id=None, message_id=None, caption=None, parse_mode=None, reply_markup=None, **k):
        m = s.msgs[(chat_id, message_id)]
        if not m.photo: raise BadRequest("Message has no caption")
        assert len(caption.encode('utf-16-le'))//2 <= 1024, len(caption)
        if m.text == caption and m.kb == reply_markup: raise BadRequest("Message is not modified")
        m.text, m.kb = caption, reply_markup; CALLS.append('caption'); return m
    async def delete_message(s, chat_id, message_id):
        CALLS.append('delete')
        s.msgs.pop((chat_id, message_id), None)
    async def edit_message_media(s, media, chat_id=None, message_id=None, reply_markup=None, **k):
        m = s.msgs[(chat_id, message_id)]
        if not m.photo: raise BadRequest("Message has no media")
        m.text, m.kb = media.caption, reply_markup; CALLS.append('edit_media'); PHOTO_LOG.append(getattr(media.media, 'name', media.media)); return m
    async def edit_message_text(s, text, chat_id=None, message_id=None, parse_mode=None, reply_markup=None, **k):
        m = s.msgs[(chat_id, message_id)]
        if m.photo: raise BadRequest("There is no text in the message to edit")
        if m.text == text and m.kb == reply_markup: raise BadRequest("Message is not modified")
        m.text, m.kb = text, reply_markup
FB = FakeBot()
PHOTO_LOG = []
CALLS = []

class Job:
    def __init__(s, cb, data): s.callback=cb; s.data=data; s.removed=False
    def schedule_removal(s): s.removed=True
class JQ:
    def __init__(s): s.jobs=[]
    def run_once(s, cb, when, data=None):
        j=Job(cb,data); s.jobs.append(j); return j
JOBQ = JQ()

class Ctx:
    def __init__(s, uid): s.bot = FB; s.job_queue = JOBQ; s.user_data = UD.setdefault(uid, {}); s.args = []
UD = {}
class User:
    def __init__(s, uid): s.id = uid; s.username = f'u{uid}'

class Q:
    def __init__(s, uid, msg, data): s.from_user = User(uid); s.message = msg; s.data = data; s.answers=[]
    async def answer(s, text=None, show_alert=False): s.answers.append(text); LAST_ANS[s.from_user.id] = text
    def get_bot(s): return FB
    async def edit_message_media(s, media, reply_markup=None, **k):
        return await FB.edit_message_media(media, chat_id=s.message.chat_id, message_id=s.message.message_id, reply_markup=reply_markup)
    async def edit_message_text(s, text, parse_mode=None, reply_markup=None, **k):
        await FB.edit_message_text(text, chat_id=s.message.chat_id, message_id=s.message.message_id, reply_markup=reply_markup)
LAST_ANS = {}

class Upd:
    def __init__(s, uid, text=None, q=None):
        s.effective_user = User(uid); s.effective_chat = type('C', (), {'id': uid, 'type': 'private'})()
        s.message = Msg(uid, text, None) if text is not None else None
        if s.message: s.message.text = text
        s.callback_query = q

def last_msg(uid):
    ms = [m for (c, _), m in FB.msgs.items() if c == uid]
    return ms[-1]

def buttons(m):
    if not m.kb: return []
    return [(b.text, b.callback_data) for row in m.kb.inline_keyboard for b in row]

async def text(uid, t, args=None):
    u = Upd(uid, t); c = Ctx(uid); c.args = args or []
    if t.startswith('/'):
        cmd = t.split()[0][1:]
        h = {'start': bot.cmd_start, 'menu': bot.cmd_menu, 'join': bot.cmd_join, 'p': bot.cmd_party_chat, 'help': bot.cmd_help}[cmd]
        await h(u, c)
    else:
        await bot.on_text(u, c)

async def click(uid, data, msg=None):
    msg = msg or last_msg(uid)
    q = Q(uid, msg, data); u = Upd(uid, q=q); c = Ctx(uid)
    if data.startswith('c:'): await bot.on_class_cb(u, c)
    elif data.startswith('m:'): await bot.on_menu_cb(u, c)
    elif data.startswith('b:'): await bot.on_battle_cb(u, c)
    return q

async def fire_jobs():
    jobs=[j for j in JOBQ.jobs if not j.removed]; JOBQ.jobs=[]
    for j in jobs[:1]:
        c = Ctx(0); c.job = j
        await j.callback(c)
