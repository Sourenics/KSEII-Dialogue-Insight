from engine import HERE, Path, json, sha, u, Dlg, compile_script, NPC
from resources import Key
from writer import patch

NONE = 0xffffffff
PROFILE = json.loads((HERE/'profile.json').read_text())
def line(tlk, ref):
    if tlk[:8] != b'TLK V3.0' or u(tlk, 8) or ref >= u(tlk, 12):
        raise ValueError('Invalid English TLK or reference')
    p = 20+40*ref
    start, length = u(tlk, 16)+u(tlk, p+28), u(tlk, p+32)
    if start+length > len(tlk):
        raise ValueError('Invalid TLK offset')
    return tlk[start:start+length]


from engine import INFLUENCE

LESSONS = {('baodur',6):72,('baodur',10):70,('baodur',15):71,
           ('mira',3):73,('mira',286):75,**{('mira',i):74 for i in (4,5,8,9)}}
SPECIAL = {('handmaiden',228):76,('handmaiden',230):77,('disciple',200):79,
           **{('mira',i):78 for i in (175,196,197)}}


def text(node,tlk):
    raw=node['Text']
    ref=u(raw,4)
    if ref!=NONE:
        return line(tlk,ref)
    return raw[20:] if len(raw)>=20 and u(raw,8)==1 and u(raw,12)==0 else b''


def inspect(d,idx,tlk):
    # Follow mandatory silent transitions only. A second visible choice owns its effects.
    tokens, seen = [], set()
    check = False
    kind = 'Reply'
    while (kind,idx) not in seen:
        seen.add((kind,idx))
        node=d.nodes[d.root[kind+'List'][idx]]
        for slot,suffix in [('Script',''),('Script2','b')]:
            action=node[slot]
            param=node['ActionParam1'+suffix]
            if action in ('a_influence_inc','a_influence_dec') and param in NPC:
                tokens.append(INFLUENCE[param,'+' if action.endswith('inc') else '-'])
            elif action in ('a_lightsml','a_lightmed') or (action=='a_givelight' and param>0):
                tokens.append(80)
            elif action in ('a_darksml','a_darkmed','a_darkhigh') or (action=='a_givedark' and param>0):
                tokens.append(81)
        if kind=='Entry':
            kind='Reply'
            links=[d.nodes[l] for l in node['RepliesList']]
            if len(links)!=1 or text(d.nodes[d.root['ReplyList'][links[0]['Index']]],tlk):
                break
        else:
            kind='Entry'
            links=[d.nodes[l] for l in node['EntriesList']]
            for pos,link in enumerate(links):
                if any(link[s] in ('c_influence_bet','c_influence_gt','c_influence_lt') for s in ('Active','Active2')):
                    candidates=[link]
                    if pos+1<len(links) and not links[pos+1]['Active'] and not links[pos+1]['Active2']:
                        candidates.append(links[pos+1])
                    for edge in candidates:
                        msg=text(d.nodes[d.root['EntryList'][edge['Index']]],tlk).lower()
                        if b'[influence: success]' in msg or b'[influence: failure]' in msg:
                            check=True
                if not link['Active'] and not link['Active2']:
                    break
        if not links or any(links[0][key] for key in ('Active','Active2','Not','Not2')):
            break
        idx=links[0]['Index']
    return check,list(dict.fromkeys(tokens))


def generate(name,data,tlk):
    d=Dlg(data)
    incoming={}
    for i,e in enumerate(d.root['EntryList']):
        for l in d.nodes[e]['RepliesList']:
            incoming.setdefault(d.nodes[l]['Index'],set()).add(i)
    lines,edits,groups,skipped={},{},{},{}
    for i,r in enumerate(d.root['ReplyList']):
        node=d.nodes[r]
        ref=u(node['Text'],4)
        if ref==NONE or not incoming.get(i):
            continue
        check,tokens=inspect(d,i,tlk)
        for mapping in (LESSONS,SPECIAL):
            if (name,i) in mapping:
                tokens.append(mapping[name,i])
        if tokens and any(d.nodes[d.root['EntryList'][j]]['Script2'] for j in incoming[i]):
            skipped[i]=tokens
            tokens=[]
        if not tokens and not check:
            continue
        old=text(node,tlk)
        if not old.strip() or u(node['Text'],8):
            raise ValueError((name,i))
        prefix=('[Influence Check] ' if check else '')+''.join(f'<CUSTOM{t}>' for t in tokens)
        lines[i]=prefix.encode()+old
        edits[i]=dict(strref=ref,tokens=tokens,check=check)
        if tokens:
            for j in incoming[i]:
                groups.setdefault(j,set()).update(tokens)
    hooks,scripts={},{}
    for j,ts in groups.items():
        # Keep menu-specific globals and teaching queries local.
        script='di05_'+name[:5]+('_'+str(j) if any(70<=t<=79 for t in ts) else '')
        hooks[j]=script
        scripts.setdefault(script,set()).update(ts)
    files={s+'.ncs':compile_script(ts) for s,ts in scripts.items()}
    if lines:
        files[name+'.dlg']=patch(data,lines,hooks)
    return files,dict(edits=edits,hooks=hooks,occupied=skipped,scripts={s:sorted(ts) for s,ts in scripts.items()})


