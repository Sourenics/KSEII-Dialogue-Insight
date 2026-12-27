"""English K2 pilot. Build text-token scripts from ordered, read-only predicates."""
from pathlib import Path
import re
import json
import struct
from resources import Dlg, sha, pack, u

HERE = Path(__file__).resolve().parent
BASE = {
    'kreia':'ed9ae9c6821ffde60a8df35856f9c5ea70772a36d8ef18a900cb8fef3b9e1c22',
    'atton':'b4413b6f4b67ca4ef16c807d7ff8f6cee1619a88fd13138eefc30d83a16a5b25',
    'visasmarr':'8a55d75a24833b3e84c257e9435061d4a6c3c54832eff86a134fbd4dddb1f8cd'}
NPC = {'Kreia':6, 'Atton':0, 'Visas':9, 'Handmaiden':4, 'Disciple':11}
FORMS = {261:'Ataru',262:'Shien',263:'Niman',264:'Juyo',266:'Force Potency',
         267:'Force Affinity',268:'Force Mastery'}
TECH = {270:'Breath Control',182:'Beast Trick',6:'Affect Mind',14:'Dominate Mind'}
FLAG = '000_Kreia_Revan_XP'
PC = (548,)
VIS = (200,'VisasMarr',0)
SELF = object()
LABELS = {'+ Light':80, '+ Dark':81, 'Learn: Force Sight':92}
for pos, name in enumerate(NPC):
    for j, sign in enumerate('+-'):
        LABELS[f'{sign} Influence: {name}'] = 82+2*pos+j


def rules(token):
    rows = predictions(token)
    if 82 <= token <= 91 or token in (97,98):
        npc = list(NPC.values())[(token-82)//2] if token <= 91 else 6
        rows.insert(0,('',((795,npc),'==',0),((696,npc),'==',0)))
    return rows


def predictions(token):
    # Each row has an output followed by tests. First matching row wins.
    if token in (80,81):
        morality = (125,PC)
        if token == 80:
            return [('',(morality,'>=',100)), ('+ Light',(morality,'>=',0))]
        return [('+ Dark',(morality,'>=',1))]
    if 82 <= token <= 91:
        name = list(NPC)[(token-82)//2]
        inf = (795,NPC[name])
        if token%2:
            return [(f'- Influence: {name}',(inf,'>=',1)),(f'Influence: {name} MIN',(inf,'==',0))]
        return [(f'Influence: {name} MAX',(inf,'>=',100)),(f'+ Influence: {name}',(inf,'>=',0))]
    if token == 92:
        return [('Learn: Force Sight',((784,176,PC),'==',0))]
    if token in (93,94):
        return [(f'Teach Visas: {name}',((42,VIS),'==',1),((784,i,PC),'==',1),
                 ((784,i,VIS),'==',0)) for i,name in (FORMS if token==93 else TECH).items()]
    inf = (795,6)
    if token == 97:
        return [('',((580,FLAG),'>=',1)),('Influence: MAX',(inf,'>=',100)),
                ('+ Influence: Kreia',(inf,'>=',91)),('',(inf,'>=',10)),
                ('+ Influence: Kreia',(inf,'>=',0))]
    if token == 98:
        # Entry 406 blocks training only below level 15 with local 55 set.
        return [('Influence: MAX',(inf,'>=',100)),
                ('+ Influence: Kreia',(inf,'>=',0),((166,PC),'>=',15)),
                ('+ Influence: Kreia',(inf,'>=',0),((679,SELF,55),'==',0))]
    raise ValueError(token)


def compile_script(tokens):
    code = bytearray.fromhex('1e00 00000008 2000')

    def emit(value):
        if value is SELF:
            code.extend(bytes.fromhex('040600000000'))
        elif isinstance(value,int):
            code.extend(struct.pack('>BBi',4,3,value))
        elif isinstance(value,str):
            code.extend(struct.pack('>BBH',4,5,len(value))+value.encode('ascii'))
        else:
            index,*args = value
            for arg in reversed(args):
                emit(arg)
            code.extend(struct.pack('>BBHB',5,0,index,len(args)))

    def jump(op):
        pos = len(code)
        code.extend(struct.pack('>BBi',op,0,0))
        return pos

    def resolve(offsets):
        for pos in offsets:
            struct.pack_into('>i',code,pos+2,len(code)-pos)

    for token in sorted(tokens):
        finished = []
        for label,*conditions in rules(token):
            failed = []
            for value,cmp,threshold in conditions:
                emit(value)
                emit(threshold)
                code.extend(bytes.fromhex({'==':'0b20','>=':'0d20'}[cmp]))
                failed.append(jump(31))
            emit((284,token,f'[{label}] ' if label else ''))
            finished.append(jump(29))
            resolve(failed)
        emit((284,token,''))
        resolve(finished)
    code.extend(bytes.fromhex('2000'))
    return b'NCS V1.0B'+struct.pack('>I',len(code)+13)+code


def substitutions(name,idx,old):
    tokens = []
    def replace(m):
        label = m[1].removesuffix('?')
        if label == 'Influence Check':
            return m[0]
        if (name,idx) == ('atton',375):
            return ''
        if label == 'Teach: Visas':
            token = {25:93,30:94}[idx]
        elif name == 'kreia' and idx in (104,128,129,405):
            token = 98 if idx == 405 else 97
        else:
            if m[1].endswith('?') and (name,idx) not in {
                ('kreia',259),('kreia',261),('kreia',262),('atton',55)}:
                raise ValueError('Unreviewed branch')
            token = LABELS[label]
        tokens.append(token)
        return f'<CUSTOM{token}>'
    text = re.sub(r'\[((?:[+-] (?:Influence: \w+|Light|Dark)|Teach: Visas|Learn: Force Sight|Influence Check)\??)\] ',
                  replace,old.decode('latin1')).encode('latin1')
    return text,tokens


def patch(name,data):
    if sha(data) != BASE[name]:
        raise ValueError('Expected the verified 0.2.1 build')
    d = Dlg(data)
    head = bytearray(data[:d.fi])
    changes = {}

    def update(section, index, key, payload, expected):
        node = d.root[section][index]
        _, start, count = struct.unpack_from('<3I', data, d.st+12*node)
        fields = struct.unpack_from('<%dI' % count, data, d.fi+start)
        offsets = [d.ft+12*f for f in fields]
        def field_name(p):
            x = d.lt+16*u(data, p+4)
            return data[x:x+16].rstrip(b'\0').decode('ascii')
        p, = [p for p in offsets if field_name(p) == key]
        if u(data, p) != (11 if key == 'Script2' else 12):
            raise ValueError(key)
        head[p+8:p+12] = pack(len(head)-d.fd)
        head.extend(payload)
        changes[p+8] = data[p+8:p+12]
        d.nodes[node][key] = expected


    hooks, replies = {}, {}
    for idx,node in enumerate(d.root['ReplyList']):
        old = d.nodes[node]['Text'][20:]
        if not old:
            continue
        line,tokens = substitutions(name,idx,old)
        if line == old:
            continue
        raw = pack(16+len(line))+pack(0xffffffff)+pack(1)+pack(0)+pack(len(line))+line
        update('ReplyList',idx,'Text',raw,raw)
        replies[idx] = tokens
    for idx,node in enumerate(d.root['EntryList']):
        tokens = {t for edge in d.nodes[node]['RepliesList']
                  for t in replies.get(d.nodes[edge]['Index'],[])}
        if not tokens:
            continue
        if d.nodes[node]['Script2']:
            raise ValueError('Occupied hook')
        hooks[idx] = sorted(tokens)
    # Share a core script per companion. Keep special queries in their own menus.
    scripts = {}
    for idx,tokens in hooks.items():
        script = 'di04_'+name[:5]
        for special in (93,97,98):
            if special in tokens:
                script += str(special)
        scripts.setdefault(script,set()).update(tokens)
        update('EntryList',idx,'Script2',bytes([len(script)])+script.encode(),script)
    for p in (36,40,48):
        head[p:p+4] = pack(u(data,p)+len(head)-d.fi)
        changes[p] = data[p:p+4]
    out = bytes(head)+data[d.fi:]
    restored = bytearray(out[:d.fi]+out[len(head):])
    for p,original in changes.items():
        restored[p:p+4] = original
    if restored != data or len(changes)!=3+len(hooks)+len(replies) or Dlg(out).nodes != d.nodes:
        raise ValueError('Unexpected DLG changes')
    files = {s+'.ncs':compile_script(ts) for s,ts in scripts.items()}
    files[name+'.dlg'] = out
    return files,dict(hooks=hooks,replies=replies,scripts={s:sorted(ts) for s,ts in scripts.items()})


