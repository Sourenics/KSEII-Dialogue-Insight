"""Campaign pass. Stop at player decisions. Never overwrite an action."""
from collections import defaultdict
from pathlib import Path
import re, struct, json
from resources import Dlg, Key, sha, u
from expansion import inspect, text, PROFILE
from engine import INFLUENCE, NPC, compile_script
from writer import patch
from planets import entries, read

LABELS={v:sign+' Influence: '+NPC[n] for (n,sign),v in INFLUENCE.items()}
LABELS.update({80:'+ Light',81:'+ Dark'})
HERE=Path(__file__).parent

def effects(node):
    out=set()
    for slot,suffix in [('Script',''),('Script2','b')]:
        s=node.get(slot,'')
        p=node.get('ActionParam1'+suffix,0)
        if s in ('a_influence_inc','a_influence_dec') and p in NPC:
            out.add(INFLUENCE[p,'+' if s.endswith('_inc') else '-'])
        if s in ('a_lightsml','a_lightmed','a_lighthigh') or (s=='a_givelight' and p>0):
            out.add(80)
        if s in ('a_darksml','a_darkmed','a_darkhigh') or (s=='a_givedark' and p>0):
            out.add(81)
        if s=='a_givepower' and p>0:
            out.add('Learn Ability')
    return out

def paths(d,i,tlk):
    """Intersect certain outcomes and union reachable ones, including no-match paths."""
    budget=4096
    def visit(reply,index,seen):
        nonlocal budget
        budget-=1
        if budget<0 or len(seen)>=100 or (reply,index) in seen:
            return set(),set()
        seen=seen|{(reply,index)}
        node=d.nodes[d.root['ReplyList' if reply else 'EntryList'][index]]
        local=effects(node)
        alternatives=[]
        fallback=False
        for num in node['EntriesList' if reply else 'RepliesList']:
            link=d.nodes[num]
            nxt=link['Index']
            if not reply and text(d.nodes[d.root['ReplyList'][nxt]],tlk).strip():
                # Even a conditional visible choice owns everything after it.
                return local,local
            alternatives.append(visit(not reply,nxt,seen))
            if not any(link.get(k) for k in ('Active','Active2','Not','Not2')):
                fallback=True
                if reply:break
        if not fallback:alternatives.append((set(),set()))
        return (local|set.intersection(*(a for a,b in alternatives)),
                local|set.union(*(b for a,b in alternatives)))
    return visit(True,i,set())

def annotate(raw,tlk):
    d=Dlg(raw)
    parents=defaultdict(set)
    for j,k in enumerate(d.root['EntryList']):
        for l in d.nodes[k]['RepliesList']:
            parents[d.nodes[l]['Index']].add(j)
    for node in d.nodes:
        if 'Index' in node:
            for k in ('Active','Active2','Not','Not2'):node.setdefault(k,0)
        if 'Text' in node:
            for k in ('Script','Script2','ActionParam1','ActionParam1b'):node.setdefault(k,0)
    lines,refs,hooks,files={},{},{},{}
    menus=defaultdict(set)
    for i,k in enumerate(d.root['ReplyList']):
        node=d.nodes[k]
        old=text(node,tlk)
        if not old.strip() or not parents[i] or re.match(rb'^<CUSTOM(?:5[6-9]|6[02-9]|[78][0-9]|9[0-8])>',old) or old.startswith(b'[Influence Check]'):
            continue
        if u(node['Text'],8)>1:continue
        check,_=inspect(d,i,tlk)
        certain,possible=paths(d,i,tlk)
        if not possible and not check:continue
        locked=any('Script2' not in d.nodes[d.root['EntryList'][j]] or
                   d.nodes[d.root['EntryList'][j]].get('Script2')!= '' for j in parents[i])
        dynamic=set()
        hints=[]
        for t in sorted(possible,key=str):
            label=LABELS.get(t,t)
            opposite=any(LABELS.get(v,'')==('+' if label.startswith('-') else '-')+label[1:] for v in possible)
            if t in (80,81) and {80,81}<=possible:
                if t==80:hints.append('[Possible Light or Dark] ')
            elif t not in certain or opposite or locked:
                hints.append('[Possible '+label+'] ')
            elif isinstance(t,int):
                dynamic.add(t)
            else:
                hints.append('['+label+'] ')
        prefix=('[Influence Check] ' if check else '')+''.join('<CUSTOM%d>'%t for t in sorted(dynamic))+''.join(hints)
        lines[i]=prefix.encode()+old
        refs[i]=dict(strref=u(node['Text'],4),prefix=prefix)
        if dynamic:
            for j in parents[i]:menus[j].update(dynamic)
    for j,tokens in menus.items():
        code=compile_script(sorted(tokens))
        script='di09_'+sha(code)[:10]
        hooks[j]=script
        files[script+'.ncs']=code
    return patch(raw,lines,hooks) if lines else raw,files,refs

def rebuild(data,changes):
    """Keep resource indices stable. Redirect only the selected DLG offsets."""
    if data[:8] not in (b'MOD V1.0',b'ERF V1.0'):raise ValueError('Unsupported archive')
    count,keys,res=struct.unpack_from('<I4xII',data,16)
    out=bytearray(data)
    used=set()
    for i in range(count):
        raw,index,t=struct.unpack_from('<16sIH',data,keys+24*i)
        name=raw.rstrip(b'\0').decode('ascii').lower()
        if t!=2029 or name not in changes:continue
        if index>=count or name in used:raise ValueError('Invalid resource table')
        offset=res+index*8
        pos,size=struct.unpack_from('<II',data,offset)
        expected,new=changes[name]
        if sha(data[pos:pos+size])!=expected:raise ValueError(name)
        struct.pack_into('<II',out,offset,len(out),len(new))
        out.extend(new)
        used.add(name)
    if used!=changes.keys():raise ValueError('Missing DLG')
    return bytes(out)


TABLE=json.loads((HERE/'campaign.json').read_text())
for mode in ('base','tslrcm'):
    profile=TABLE[mode]
    for k,row in profile['sources'].items():
        if not re.fullmatch(r'[a-z0-9]+/[a-z0-9_]{1,16}',k):raise ValueError(k)
        if row['src'] not in ('key','prior') and not re.fullmatch(r'[a-zA-Z0-9_]+\.(?:mod|erf)',row['src']):
            raise ValueError(row['src'])
        for script in row['scripts']:
            if not re.fullmatch(r'di09_[0-9a-f]{10}\.ncs',script):raise ValueError(script)
    if {r['src'] for r in profile['sources'].values() if r['shared']}!=profile['modules'].keys():
        raise ValueError('Module plan mismatch')

def layout(mode,extended,previous):
    profile=TABLE[mode]
    out={'override/'+n:h for n,h in previous.items()}
    for k,row in profile['sources'].items():
        if row['shared']:
            if not extended:continue
            src=row['src']
            out['modules/'+src]=profile['modules'][src][1]
        else:
            out['override/'+k.split('/')[1]+'.dlg']=row['output']
        for n in row['scripts']:out['override/'+n]=profile['scripts'][n]
    return out

def build(game,root,mode,extended,prior):
    profile=TABLE[mode]
    key=Key(game)
    tlk=(root/'dialog.tlk').read_bytes()
    if sha(tlk)!=PROFILE['game' if mode=='base' else 'workshop']['dialog.tlk']:
        raise ValueError('Wrong English dialog.tlk')
    for s,h in {**PROFILE['scripts'],**TABLE['actions']}.items():
        if sha(key.read(s))!=h:raise ValueError('Changed script '+s)
    result={'override/'+n:b for n,b in prior.items()}
    refs={}
    changes=defaultdict(dict)
    index=defaultdict(list)
    for path in (root/'modules').iterdir():
        if path.suffix.lower() not in ('.rim','.mod','.erf'):continue
        for n,t,o,z in entries(path):
            index[n,t].append((path,o,z))
    for k,row in profile['sources'].items():
        if row['shared'] and not extended:continue
        area,n=k.split('/')
        src=row['src']
        file='override/'+n+'.dlg'
        if src=='prior':raw=result[file]
        elif src=='key':
            if (n,2029) in index:raise ValueError('Duplicate '+n)
            raw=key.read(n,2029)
        else:
            options=index[n,2029]
            if not row['shared'] and (len(options)!=1 or (n,2029) in key.ids):
                raise ValueError('Ambiguous '+k)
            item,=[a for a in options if a[0].name.lower()==src.lower()]
            raw=read(item)
        if sha(raw)!=row['original']:raise ValueError('Changed dialogue '+k)
        new,files,edits=annotate(raw,tlk)
        if sha(new)!=row['output'] or {str(i):v for i,v in edits.items()}!=row['refs']:
            raise ValueError('Unexpected edits '+k)
        refs[k]=edits
        for script,b in files.items():
            ident=(script[:-4],2010)
            if ident in index or ident in key.ids or sha(b)!=profile['scripts'][script]:
                raise ValueError('Script conflict '+script)
            result['override/'+script]=b
        if row['shared']:changes[src][n]=(sha(raw),new)
        else:result[file]=new
    for src,updates in changes.items():
        data=(root/'modules'/src).read_bytes()
        if sha(data)!=profile['modules'][src][0]:raise ValueError('Changed module '+src)
        result['modules/'+src]=rebuild(data,updates)
    return result,refs
