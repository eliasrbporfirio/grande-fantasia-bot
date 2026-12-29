import asyncio, sys, random
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from fake_tg import *
import bot
from game.data import *

def find(uid, prefix):
    for m in reversed([m for (c,_),m in FB.msgs.items() if c==uid]):
        for t,d in buttons(m):
            if d.startswith(prefix): return m,d
    return None,None

async def autobattle(uids, max_rounds=80):
    """Each player picks a sensible action until battle ends. Returns final state text."""
    for _ in range(max_rounds):
        b = bot.battle_of(uids[0])
        if not b or b.state != 'fighting': return b.state if b else 'ended'
        for uid in uids:
            b = bot.battle_of(uid)
            if not b or b.state!='fighting': break
            f = b.players[uid]
            if f['hp']<=0 or uid in b.actions: continue
            m = FB.msgs[b.msgs[uid]]
            # heal if low and has potion
            if f['hp'] < f['max_hp']*0.35 and bot.db.qty(uid,'potion')>0:
                r0p=b.round
                await click(uid, f'b:{b.id}:it:potion', m)
                if bot.battle_of(uid) and bot.battle_of(uid).state=='fighting' and uid not in bot.battle_of(uid).actions and bot.battle_of(uid).round==r0p:
                    await click(uid, f'b:{b.id}:it:potion:p{uid}', m)
                continue
            r = random.random()
            if r < 0.3:
                r0a=b.round
                await click(uid, f'b:{b.id}:abil', m)
                opts=[d for t,d in buttons(FB.msgs[b.msgs[uid]]) if ':ab:' in d and not t.startswith('🚫')]
                if opts:
                    await click(uid, random.choice(opts), FB.msgs[b.msgs[uid]])
                    bb=bot.battle_of(uid)
                    if bb and bb.state=='fighting' and uid not in bb.actions and bb.round==r0a:
                        tg=[d for t,d in buttons(FB.msgs[bb.msgs[uid]]) if d.count(':')==4]
                        if tg: await click(uid, random.choice(tg), FB.msgs[bb.msgs[uid]])
                        else: await click(uid, f'b:{b.id}:def', FB.msgs[bb.msgs[uid]])
                    continue
                await click(uid, f'b:{b.id}:menu', FB.msgs[b.msgs[uid]])
            r0=b.round
            await click(uid, f'b:{b.id}:atk', m)
            bb=bot.battle_of(uid)
            if bb and bb.state=='fighting' and uid not in bb.actions and bb.round==r0:
                tg=[d for t,d in buttons(FB.msgs[bb.msgs[uid]]) if ':atk:' in d]
                await click(uid, tg[0], FB.msgs[bb.msgs[uid]])
    return 'timeout'

async def main():
    random.seed(3)
    A,Bp,C = 1001,1002,1003
    # create characters
    for uid,name,cls in [(A,'Bruno','dark_knight'),(Bp,'Clara','white_mage'),(C,'Tomas','bard')]:
        await text(uid,'/start'); await text(uid,name)
        await click(uid,f'c:view:{cls}'); await click(uid,'c:list:x'); await click(uid,f'c:view:{cls}'); await click(uid,f'c:ok:{cls}')
        assert bot.db.get_player(uid)['cls']==cls
    print('created:', [bot.db.get_player(u)['name'] for u in (A,Bp,C)])
    print(last_msg(A).text[:300]); print(buttons(last_msg(A)))
    # menus
    for d in ['m:status','m:inv','m:item:potion','m:shop','m:shopitem:potion','m:buy:potion:5','m:inn','m:inn:ok','m:travel','m:travel:areal','m:rank','m:dungeons','m:dg:mist_cave','m:dg:sealed_cave','m:party','m:main']:
        q=await click(A,d)
    print('after menus potion qty', bot.db.qty(A,'potion'), 'gold', bot.db.get_player(A)['gold'], 'ans', LAST_ANS.get(A))
    # hunting loop solo
    results={}
    for i in range(25):
        p=bot.db.get_player(A)
        if p['hp']<P_low(p): await click(A,'m:inn:ok')
        await click(A,'m:hunt')
        st=await autobattle([A])
        results[st]=results.get(st,0)+1
    p=bot.db.get_player(A); print('hunts',results,'Bruno lvl',p['level'],'gold',p['gold'],'kills',p['kills'],'inv',bot.db.inventory(A))
    print('--- last hunt message ---\n', last_msg(A).text[-500:])
    # equip & sell
    await click(A,'m:shop'); await click(A,'m:buy:bronze_armor:1'); await click(A,'m:equip:bronze_armor'); print('armor now', bot.db.get_player(A)['armor'], bot.db.inventory(A))
    await click(A,'m:sell:iron_armor'); print('after sell gold', bot.db.get_player(A)['gold'])
    await click(A,'m:equip:iron_armor'); print('equip missing ans:', LAST_ANS[A])
    # level others
    for uid in (Bp,C):
        for i in range(25):
            p=bot.db.get_player(uid)
            if p['hp']<P_low(p): await click(uid,'m:inn:ok')
            await click(uid,'m:hunt'); await autobattle([uid])
        print(bot.db.get_player(uid)['name'],'lvl',bot.db.get_player(uid)['level'])
    # party
    await click(A,'m:party:create'); code=bot.db.party_of(A)['code']
    await text(Bp,'/join',[code]); await text(C,'/join',[code])
    await text(Bp,'/p hello team'); print('party chat ->', last_msg(A).text)
    await click(A,'m:party'); print(last_msg(A).text)
    for uid in (A,Bp,C):
        await click(uid,'m:inn:ok'); 
        p=bot.db.get_player(uid); p['town']='valdoria'; bot.db.save_player(p)
    # non-leader tries
    await click(Bp,'m:dgo:mist_cave:party'); print('non-leader:', LAST_ANS[Bp])
    await click(A,'m:dg:mist_cave'); print(buttons(last_msg(A)))
    await click(A,'m:dgo:mist_cave:party'); print('enter ans:', LAST_ANS[A])
    b=bot.battle_of(A); print('party in dungeon', b.id, b.floor, [e['name'] for e in b.enemies], 'hpscale', b.hp_scale)
    # test timeout: A acts, others idle → job fires
    await click(A,f'b:{b.id}:def', FB.msgs[b.msgs[A]])
    await fire_jobs(); print('after timeout round', b.round, b.log[:4])
    floors=0
    while True:
        st=await autobattle([A,Bp,C])
        b2=bot.battle_of(A)
        if b2 and b2.state=='between':
            floors+=1
            # member uses potion between floors
            await click(Bp,'m:use:potion')
            await click(Bp,f'b:{b2.id}:next', FB.msgs[b2.msgs[Bp]]); assert b2.state=='between'
            await click(A,f'b:{b2.id}:next', FB.msgs[b2.msgs[A]])
            print(' floor',b2.floor,[e['name'] for e in b2.enemies])
            continue
        break
    print('dungeon end state', st, 'cleared', [bot.db.get_player(u)['cleared'] for u in (A,Bp,C)])
    print('--- final msg A ---\n', last_msg(A).text[-700:])
    print('IN_BATTLE', bot.IN_BATTLE, 'BATTLES', list(bot.BATTLES))
    # solo dungeon + flee from hunt
    await click(A,'m:inn:ok'); await click(A,'m:dgo:mist_cave:solo'); b=bot.battle_of(A); print('solo scale', b.hp_scale, b.atk_scale, b.solo)
    await click(A,f'b:{b.id}:flee', FB.msgs[b.msgs[A]]); print('flee result:', bot.battle_of(A) and bot.battle_of(A).state, last_msg(A).text[:80])
    # leave party
    if bot.battle_of(A):
        st=await autobattle([A])
    await click(A,'m:party:leave'); print('after leave leader:', bot.db.party_of(Bp)['leader_id']==Bp, last_msg(Bp).text)
    print('ALL OK')

def P_low(p):
    from game.player import stats
    return stats(p)['max_hp']*0.6

asyncio.run(main())
