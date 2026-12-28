"""English K2 pilot. Build text-token scripts from ordered, read-only predicates."""
from pathlib import Path
import re
import json
import struct
from resources import Dlg, sha, pack, u

HERE = Path(__file__).resolve().parent
FORMS = {261:'Ataru',262:'Shien',263:'Niman',264:'Juyo',266:'Force Potency',
         267:'Force Affinity',268:'Force Mastery'}
TECH = {270:'Breath Control',182:'Beast Trick',6:'Affect Mind',14:'Dominate Mind'}

PC = (548,)
SELF = object()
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
                code.extend(bytes.fromhex({'==':'0b20','<=':'1020','>=':'0d20'}[cmp]))
                failed.append(jump(31))
            emit((284,token,f'[{label}] ' if label else ''))
            finished.append(jump(29))
            resolve(failed)
        emit((284,token,''))
        resolve(finished)
    code.extend(bytes.fromhex('2000'))
    return b'NCS V1.0B'+struct.pack('>I',len(code)+13)+code


NPC = {6:'Kreia',0:'Atton',9:'Visas',4:'Handmaiden',11:'Disciple',1:'Bao-Dur',
       2:'Mandalore',3:'G0-T0',5:'HK-47',7:'Mira',8:'T3-M4',10:'Hanharr'}
INFLUENCE = {(npc,sign):base+j for npc,base in zip(NPC,[82,84,86,88,90,56,58,60,62,64,66,68])
             for j,sign in enumerate('+-')}
# CUSTOM61 belongs to the TSLRCM security console. Use a separate pair for G0-T0.
INFLUENCE[3,'+'] = 95
INFLUENCE[3,'-'] = 96
POWERS = {176:'Force Sight',**TECH}
MIRA = {50:'Wound',9:'Choke',32:'Kill',45:'Slow',7:'Affliction',38:'Plague',**POWERS}
LESSONS = {
    70:('BaoDur',784,FORMS),71:('BaoDur',784,POWERS),
    72:('BaoDur',783,{3:'Two-Weapon Fighting',9:'Improved Two-Weapon Fighting',85:'Master Two-Weapon Fighting'}),
    73:('Mira',784,FORMS),74:('Mira',784,MIRA),
    75:('Mira',783,{36:'Weapon Focus: Lightsaber',50:'Weapon Specialization: Lightsaber'})}


def rules(token):
    if token in (92,98):
        from companions import rules as core_rules, SELF as core_self
        # The lesson tests use the OBJECT_SELF sentinel of this emitter.
        return [(label,*[(tuple(SELF if x is core_self else x for x in call),op,arg)
                         for call,op,arg in tests]) for label,*tests in core_rules(token)]
    if token in LESSONS:
        tag,action,options = LESSONS[token]
        target = (200,tag,0)
        rows = [('',((42,target),'==',0))]
        if token==73:
            rows.append(('',((580,'000_Mira_Forms'),'>=',4)))
        for i,name in options.items():
            tests = [((action,i,target),'==',0)]
            if action==784:
                tests.append(((action,i,PC),'==',1))
            rows.append(('Teach '+('Bao-Dur' if tag=='BaoDur' else tag)+': '+name,*tests))
        return rows
    if token in (76,77):
        return [('',((795,4),'>=',26),((795,4),'<=',74)),
                ('',((580,'000_Hand_Dad_Teach'),'==',0))]+rules(81 if token==76 else 80)
    if token==78:
        return [('',((580,'000_Talk_Mira_Nar_XP'),'>=',1))]+rules(64)
    if token==79:
        return [('',((795,11),'>=',21),((795,11),'<=',79)),
                ('',((580,'000_Disc_Council'),'>=',1))]+rules(91)
    if token==80:
        return [('',((125,PC),'>=',100)),('+ Light',((125,PC),'>=',0))]
    if token==81:
        return [('+ Dark',((125,PC),'>=',1))]
    (npc,sign), = [key for key,v in INFLUENCE.items() if v==token]
    inf = (795,npc)
    name = NPC[npc]
    rows = [('',((696,npc),'==',0))]
    if sign=='+':
        rows.extend([(f'Influence: {name} MAX',(inf,'>=',100)),(f'+ Influence: {name}',(inf,'>=',0))])
    else:
        rows.extend([(f'- Influence: {name}',(inf,'>=',1)),(f'Influence: {name} MIN',(inf,'==',0))])
    return rows


