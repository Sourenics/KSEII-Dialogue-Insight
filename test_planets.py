"""Use python -B test_planets.py STEAMAPPS [ORIGINAL_000REACT] for the full local audit."""
import sys
import re
import struct
import unittest
from collections import Counter
import installer as di
from planets import *
from expansion import text
from engine import INFLUENCE

def simulate(buf, influence=92, flag=0, morality=50, learned=(), known=(), feats=(), missing=()):
    assert buf[:9] == b'NCS V1.0B' and int.from_bytes(buf[9:13], 'big') == len(buf)
    stack, calls, tokens = [], [], {}
    pc = 13
    for _ in range(500):
        start = pc
        op, kind = buf[pc:pc+2]
        pc += 2
        if op in (29, 30, 31) and kind == 0:
            delta, = struct.unpack_from('>i', buf, pc)
            pc += 4
            if op == 30:
                calls.append(pc)
            if op != 31 or not stack.pop():
                pc = start+delta
        elif (op, kind) == (32, 0):
            if not calls:
                assert not stack
                return tokens
            pc = calls.pop()
        elif op == 4 and kind in (3,6):
            stack.append(struct.unpack_from('>i', buf, pc)[0])
            pc += 4
        elif (op, kind) == (4, 5):
            n, = struct.unpack_from('>H', buf, pc)
            pc += 2
            stack.append(buf[pc:pc+n].decode('ascii'))
            pc += n
        elif op in (11, 13, 16) and kind == 32:
            b, a = stack.pop(), stack.pop()
            stack.append(int(a == b if op == 11 else a >= b if op==13 else a <= b))
        elif (op, kind) == (5, 0):
            action = struct.unpack_from('>HB', buf, pc)
            pc += 3
            fn, count = action
            args = tuple(stack.pop() for _ in range(count))
            if action == (284,2):
                tokens[args[0]] = args[1]
                continue
            if action in ((795,1),(696,1)):
                npc, = args
                result = int(npc not in missing) if fn == 696 else (
                    influence[npc] if isinstance(influence,dict) else influence)
            elif action in ((784,2),(783,2)):
                spell,target=args
                assert target in ('player','BaoDur','Mira')
                result=int(spell in (learned if target=='player' else known if fn==784 else feats))
            elif action==(200,2):
                assert args in [('BaoDur',0),('Mira',0)]
                result=args[0]
            elif action==(42,1):
                result=int(known is not None)
            elif action==(580,1):
                assert args[0] in ('000_Mira_Forms','000_Talk_Mira_Nar_XP','000_Disc_Council','000_Hand_Dad_Teach')
                result=flag
            else:
                result={(548,()):'player',(125,('player',)):morality}[fn,args]
            stack.append(result)
        else:
            raise ValueError((op,kind))
    raise ValueError('Runaway script')



class MenuTests(unittest.TestCase):
    def test_expansion_tokens(self):
        for npc,sign in ((1,'+'),(2,'-'),(3,'+'),(5,'-'),(10,'+')):
            token=INFLUENCE[npc,sign]
            self.assertNotEqual(token,61)
            code=compile_script([token])
            self.assertFalse(simulate(code,missing=[npc])[token])
            self.assertTrue(simulate(code,influence={npc:50})[token].startswith('['+sign))
    def test_cross_module(self):
        class Empty:
            ids={}
        idx={('a',2029):[(Path('301nar.mod'),0,0),(Path('301NAR_dlg.erf'),0,0)]}
        self.assertTrue(unique(idx,Empty(),'a','301nar'))
        idx['a',2029].append((Path('302nar.mod'),0,0))
        self.assertFalse(unique(idx,Empty(),'a','301nar'))


def audit(steam,original=None):
    game,mod=di.locations(steam)
    idx=index(game,mod)
    tlk=(mod/'dialog.tlk').read_bytes()
    counts=Counter()
    for name,row in di.NAR['sources'].items():
        module=row['module']
        if module=='override':
            raw=(original or mod/'override/000react.dlg').read_bytes()
        else:
            raw=read(next(it for it in idx[name,2029] if it[0]==mod/'modules'/(module+'.mod')))
        assert sha(raw)==row['sha256']
        files,refs,skipped=prepare_dialogue(name,raw,tlk)
        assert len(refs)==row['count']
        a,b=Dlg(raw),Dlg(files[name+'.dlg'])
        for n,v in files.items():
            assert sha(v)==di.EXTRA[n]
        parents=defaultdict(set)
        for e in a.root['EntryList']:
            for link in a.nodes[e]['RepliesList']:
                parents[a.nodes[link]['Index']].add(e)
        for i,r in enumerate(a.root['ReplyList']):
            if i not in refs:
                assert a.nodes[r]==b.nodes[r]
                continue
            assert parents[i] and i not in skipped
            old,new=text(a.nodes[r],tlk),text(b.nodes[r],tlk)
            assert new.endswith(old) and old.strip()
            prefix=new[:-len(old)]
            tokens=[int(t) for t in re.findall(rb'<CUSTOM([0-9]+)>',prefix)]
            assert tokens==inspect(a,i,tlk)[1] and tokens
            for e in parents[i]:
                assert not a.nodes[e]['Script2']
                code=files[b.nodes[e]['Script2']+'.ncs']
                for level in (0,50,100):
                    result=simulate(code,influence=level,morality=level)
                    assert set(tokens)<=result.keys()
                    for t in tokens:
                        label=result[t]
                        if t in (80,81):
                            assert bool(label)==(level!=(100 if t==80 else 0))
                        else:
                            assert ('MAX' in label)==(level==100 and t%2==0)
                            assert ('MIN' in label)==(level==0 and t%2==1)
                counts['incoming routes']+=1
            counts['answers']+=1
            counts.update(tokens)
    print(counts)


if __name__=='__main__':
    audit(*map(Path,sys.argv[1:]))
