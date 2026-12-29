import sys, random, statistics
sys.path.insert(0, '' + __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))) + '')
from game.data import *
from game.combat import Battle
from game.player import stats, can_equip, abilities_for

class Inv:
    def __init__(s): s.q={}
    def has(s,u,i): return s.q.get((u,i),0)>0
    def take(s,u,i):
        if s.q.get((u,i),0)>0: s.q[(u,i)]-=1; return True
        return False

def best_gear(cls, town_idx):
    avail=set()
    for t in TOWN_ORDER[:town_idx+1]: avail|=set(TOWNS[t]['shop'])
    st=CLASSES[cls]['start']; w=st['weapon']; a=st['armor']
    for i in avail:
        it=ITEMS[i]
        if it['type']=='weapon' and can_equip(cls,i) and it['atk']+it.get('mag',0)>ITEMS[w]['atk']+ITEMS[w].get('mag',0): w=i
        if it['type']=='armor' and can_equip(cls,i) and it['def']>ITEMS[a]['def']: a=i
    return w,a

def mk(uid,cls,lvl,town_idx):
    w,a=best_gear(cls,town_idx)
    p={'user_id':uid,'name':f'{cls[:4]}{uid}','cls':cls,'level':lvl,'weapon':w,'armor':a,'hp':9999,'mp':9999}
    s=stats(p); p['hp']=s['max_hp']; p['mp']=s['max_mp']; return p

def ai(b,f,inv):
    abil=[x for x in abilities_for({'cls':f['cls'],'level':f['level']}) ]
    low=[x for x in b.alive_players() if x['hp']<x['max_hp']*0.4]
    heal=[x for x in abil if ABILITIES[x]['kind']=='heal' and ABILITIES[x]['mp']<=f['mp']]
    if low and heal: return {'type':'ability','id':heal[-1],'target':low[0]['uid']}
    if f['hp']<f['max_hp']*0.35 and inv.has(f['uid'],'hi_potion'): return {'type':'item','id':'hi_potion','target':f['uid']}
    if f['hp']<f['max_hp']*0.35 and inv.has(f['uid'],'potion'): return {'type':'item','id':'potion','target':f['uid']}
    dmg=[x for x in abil if ABILITIES[x]['kind'] in('magic','phys') and ABILITIES[x]['mp']<=f['mp'] and not ABILITIES[x].get('hp_cost')]
    if dmg and f['mp']>f['max_mp']*0.2: return {'type':'ability','id':dmg[-1],'target':0}
    if f['cls']=='dragon_knight': return {'type':'ability','id':'jump','target':0}
    return {'type':'attack','target':0}

def fight(players, enemies, inv, hp_scale=1, atk_scale=1):
    b=Battle(1,'x',players,enemies,players[0]['user_id'],hp_scale,atk_scale)
    while b.state=='fighting' and b.round<60:
        for f in b.alive_players(): b.submit(f['uid'],ai(b,f,inv))
        b.resolve(inv)
    for p in players: p['hp']=b.players[p['user_id']]['hp']; p['mp']=b.players[p['user_id']]['mp']
    return b.state, b.round

def dungeon(did, cls_list, lvl, potions=6, trials=200):
    d=DUNGEONS[did]; ti=TOWN_ORDER.index(d['town'])
    n=len(cls_list); solo=n==1
    hs=(SOLO_DUNGEON_MULT if solo else 1+PARTY_HP_PER_EXTRA*(n-1))*DUNGEON_HP_MULT; as_=(SOLO_DUNGEON_MULT if solo else 1)*DUNGEON_ATK_MULT
    wins=0; rounds=[]
    for t in range(trials):
        inv=Inv(); ps=[mk(i+1,c,lvl,ti) for i,c in enumerate(cls_list)]
        for p in ps: inv.q[(p['user_id'],'potion')]=potions; inv.q[(p['user_id'],'hi_potion')]=(potions if lvl>15 else potions//2) if lvl>8 else 0
        ok=True; R=0
        for fl in range(1,d['floors']+1):
            en=d['boss'] if fl==d['floors'] else random.choices(d['monsters'],k=random.randint(1,min(4,2+n//2)))
            # revive KO with full-ish
            for p in ps:
                if p['hp']>0: s_=stats(p); p['hp']=min(s_['max_hp'],p['hp']+s_['max_hp']//2); p['mp']=min(s_['max_mp'],p['mp']+s_['max_mp']//2)
            if fl==d['floors']:
                for p in ps:
                    if p['hp']>0: s_=stats(p); p['hp']=s_['max_hp']; p['mp']=s_['max_mp']
            alive=[p for p in ps if p['hp']>0]
            st,r=fight(alive,en,inv,hs,as_); R+=r
            if st!='won': ok=False;break
        wins+=ok; rounds.append(R)
    return wins/trials, statistics.mean(rounds)

def hunt(town, cls, lvl, trials=300):
    ti=TOWN_ORDER.index(town); z=TOWNS[town]['hunt']['monsters']
    wins=0; hpleft=[]; rs=[]
    for _ in range(trials):
        inv=Inv(); p=mk(1,cls,lvl,ti)
        en=random.choices(z,k=random.choices([1,2,3],[45,40,15])[0])
        st,r=fight([p],en,inv); wins+=st=='won'; rs.append(r)
        hpleft.append(p['hp']/stats(p)['max_hp'])
    return wins/trials, statistics.mean(hpleft), statistics.mean(rs)

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='hunt':
        for town in TOWN_ORDER:
            L=TOWNS[town]['min_level']
            row=[f"{town:15s} L{L:2d}"]
            for c in ['dark_knight','black_mage','white_mage','monk']:
                w,h,r=hunt(town,c,L+1); row.append(f"{c[:5]} w{w:.2f} hp{h:.2f} r{r:.1f}")
            print(' | '.join(row))
    else:
        for did,d in [x for x in DUNGEONS.items() if x[0] in sys.argv[2:] or len(sys.argv)<3]:
            L=d['min_level']
            for lv in (L, L+3):
                s1=dungeon(did,['dark_knight'],lv); s2=dungeon(did,['black_mage'],lv)
                p3=dungeon(did,['paladin','black_mage','white_mage'],lv,trials=100)
                print(f"{did:13s} L{lv:2d} soloDK {s1[0]:.2f}/{s1[1]:.0f}r soloBM {s2[0]:.2f}/{s2[1]:.0f}r party3 {p3[0]:.2f}/{p3[1]:.0f}r")
