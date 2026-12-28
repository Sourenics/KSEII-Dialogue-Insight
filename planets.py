"""Read-only Odyssey archive index and audited Nar Shaddaa resources."""
import struct
from collections import defaultdict
from resources import Key, sha, Dlg, u
from expansion import inspect, text, generate, PROFILE


def entries(path):
    with path.open('rb') as f:
        header=f.read(32)
        if header[:8] in (b'MOD V1.0',b'ERF V1.0'):
            count,keys,res=struct.unpack_from('<I4xII',header,16)
            f.seek(keys)
            table=f.read(24*count)
            f.seek(res)
            offsets=f.read(8*count)
            for raw,index,t in struct.iter_unpack('<16sIH2x',table):
                if t in (2029,2010):
                    yield raw.rstrip(b'\0').decode('ascii').lower(),t,*struct.unpack_from('<2I',offsets,index*8)
        elif header[:8]==b'RIM V1.0':
            count,keys=struct.unpack_from('<2I',header,12)
            f.seek(keys)
            for raw,t,start,size in struct.iter_unpack('<16sI4xII',f.read(32*count)):
                if t in (2029,2010):
                    yield raw.rstrip(b'\0').decode('ascii').lower(),t,start,size
        else:
            raise ValueError(f'Unsupported archive {path}')


def index(game,workshop):
    result=defaultdict(list)
    for root in (game,workshop):
        for p in (root/'modules').iterdir():
            if p.suffix.lower() not in ('.rim','.erf','.mod'):
                continue
            for name,t,start,size in entries(p):
                result[name,t].append((p,start,size))
    return result


def read(item):
    path,start,size=item
    with path.open('rb') as f:
        f.seek(start)
        data=f.read(size)
        if len(data)!=size:
            raise ValueError(path)
        return data


def unique(idx,key,name,module):
    if (name,2029) in key.ids:
        return False
    return all(p.name.lower() in {module+'.mod',module+'_dlg.erf',module+'_s.rim',module+'.rim'}
               for p,_,_ in idx[name,2029])

from engine import compile_script
from writer import patch
from pathlib import Path
import json

# A later c_dark split can apply the opposite alignment before the next choice.
MIXED = {('miratch',i) for i in (11,18,19,33)}


def prepare_dialogue(name,data,tlk,vanilla=False):
    d=Dlg(data)
    parents=defaultdict(set)
    for i,e in enumerate(d.root['EntryList']):
        for link in d.nodes[e]['RepliesList']:
            parents[d.nodes[link]['Index']].add(i)
    lines,refs,hooks,files,skips={},{},{},{},{}
    menus=defaultdict(set)
    for i,r in enumerate(d.root['ReplyList']):
        node=d.nodes[r]
        ref=u(node['Text'],4)
        if ref==0xffffffff or not parents[i]:
            continue
        check,tokens=inspect(d,i,tlk)
        if vanilla:
            # Base indices verified against the English BIF and known loose Handmaiden file.
            extra={('kreia',408):98,('visasmarr',52):92,
                   ('handmaiden',229):76,('handmaiden',231):77}
            if (name,i) in extra:
                tokens.append(extra[name,i])
        if (name,i) in MIXED:
            skips[i]='mixed alignment'
            continue
        if not tokens and not check:
            continue
        if tokens and any(d.nodes[d.root['EntryList'][j]]['Script2'] for j in parents[i]):
            skips[i]='occupied hook'
            continue
        original=text(node,tlk)
        if not original.strip() or u(node['Text'],8):
            raise ValueError(f'Unsupported text: {name} {i}')
        prefix=('[Influence Check] ' if check else '')+''.join(f'<CUSTOM{t}>' for t in tokens)
        lines[i]=prefix.encode('ascii')+original
        refs[i]=ref
        if tokens:
            for j in parents[i]:
                menus[j].update(tokens)
    for j,tokens in menus.items():
        code=compile_script(tokens)
        script=('di08_' if vanilla else 'di07_')+sha(code)[:10]
        hooks[j]=script
        files[script+'.ncs']=code
    if lines:
        files[name+'.dlg']=patch(data,lines,hooks)
    return files,refs,skips


def build(game,workshop,profile):
    idx=index(game,workshop)
    key=Key(game)
    tlk=(workshop/'dialog.tlk').read_bytes()
    if sha(tlk)!=PROFILE['workshop']['dialog.tlk']:
        raise ValueError('Unsupported English TSLRCM dialog.tlk')
    for s,h in PROFILE['scripts'].items():
        if sha(key.read(s))!=h:
            raise ValueError(s)
    for item,digest in profile['modules'].items():
        if sha((workshop/'modules'/item).read_bytes())!=digest:
            raise ValueError(f'Changed module {item}')
    files,refs={},{}
    for name,row in profile['sources'].items():
        module=row['module']
        if module=='override':
            data=(workshop/'override'/(name+'.dlg')).read_bytes()
        else:
            if not unique(idx,key,name,module):
                raise ValueError(f'Ambiguous dialogue {name}')
            source, = [item for item in idx[name,2029] if item[0]==workshop/'modules'/(module+'.mod')]
            data=read(source)
        if sha(data)!=row['sha256']:
            raise ValueError(f'Changed dialogue {name}')
        part,ref,_=prepare_dialogue(name,data,tlk)
        refs[name+'.dlg']=ref
        for filename,payload in part.items():
            if filename in files and files[filename]!=payload:
                raise ValueError(filename)
            if filename.endswith('.ncs'):
                script=(Path(filename).stem,2010)
                if script in key.ids or script in idx:
                    raise ValueError(f'Existing script {filename}')
            files[filename]=payload
    if {n:sha(b) for n,b in files.items()}!=profile['outputs']:
        raise ValueError('Expansion output mismatch')
    return files,refs
