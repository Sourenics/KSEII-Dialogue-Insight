"""Synthetic regressions plus an optional audit against a verified 0.8 profile."""
from types import SimpleNamespace
import re, struct, unittest, sys
from pathlib import Path
from collections import Counter
import campaign as c
from test_planets import simulate
import installer as di

class Campaign(unittest.TestCase):
    def fork(self,left,right,otherwise=True):
        nodes=[dict(EntriesList=[1,2]),dict(Index=0,Active='test'),
               dict(Index=1,Active='' if otherwise else 'test2'),
               dict(Script=left,RepliesList=[]),dict(Script=right,RepliesList=[])]
        return SimpleNamespace(nodes=nodes,root=dict(ReplyList=[0],EntryList=[3,4]))

    def test_branches(self):
        for a,b,default,certain,possible in [
            ('a_darksml','a_lightmed',True,set(),{80,81}),
            ('a_darksml','a_darkhigh',True,{81},{81}),
            ('a_lightmed','a_lighthigh',False,set(),{80}),
            ('a_darksml','',True,set(),{81})]:
            self.assertEqual(c.paths(self.fork(a,b,default),0,b''),(certain,possible))

    def test_visible_boundary(self):
        d=self.fork('','')
        d.nodes[3]['RepliesList']=[5]
        d.nodes.extend([dict(Index=1),dict(EntriesList=[],Script='a_darkmed',
            Text=struct.pack('<5I',17,0xffffffff,1,0,1)+b'x')])
        d.root['ReplyList'].append(6)
        self.assertEqual(c.paths(d,0,b''),(set(),set()))

    def test_redirect(self):
        data=bytearray(104)
        data[:8]=b'MOD V1.0'
        struct.pack_into('<I4xII',data,16,2,32,80)
        struct.pack_into('<16sIH2x16sIH2x',data,32,b'one',0,2029,b'two',1,2010)
        struct.pack_into('<IIII',data,80,96,4,100,4)
        after=c.rebuild(bytes(data),{'one':(c.sha(bytes(4)),b'updated')})
        self.assertEqual(after[:80],data[:80])
        self.assertEqual(after[88:104],data[88:])
        self.assertEqual(after[104:],b'updated')
        with self.assertRaises(ValueError):c.rebuild(bytes(data),{'one':('wrong',b'new')})

    def test_profiles(self):
        for mode,standard,extended in [('base',346,507),('tslrcm',356,554)]:
            p=c.TABLE[mode]['sources']
            self.assertEqual(sum(len(r['refs']) for r in p.values()),extended)
            self.assertEqual(sum(len(r['refs']) for r in p.values() if not r['shared']),standard)
            self.assertFalse(any(n.startswith('modules/') for n in c.layout(mode,False,{})))

def validate(mode,game,root,prior):
    files,refs=c.build(game,root,mode,True,prior)
    counts=Counter()
    tlk=(root/'dialog.tlk').read_bytes()
    for path,edits in refs.items():
        area,n=path.split('/')
        row=c.TABLE[mode]['sources'][path]
        if row['shared']:
            data=files['modules/'+row['src']]
            count,keys,res=struct.unpack_from('<I4xII',data,16)
            item,=[idx for name,idx,t in struct.iter_unpack('<16sIH2x',data[keys:keys+24*count])
                   if name.rstrip(b'\0').decode().lower()==n and t==2029]
            o,z=struct.unpack_from('<II',data,res+item*8)
            raw=data[o:o+z]
        else:raw=files['override/'+n+'.dlg']
        assert c.sha(raw)==row['output']
        d=c.Dlg(raw)
        for i,v in edits.items():
            reply=d.nodes[d.root['ReplyList'][i]]
            assert c.text(reply,tlk).startswith(v['prefix'].encode())
            tokens=set(map(int,re.findall(r'<CUSTOM(\d+)>',v['prefix'])))
            parents=[d.nodes[j] for j in d.root['EntryList'] if any(d.nodes[l]['Index']==i for l in d.nodes[j]['RepliesList'])]
            assert parents
            counts['choices']+=1
            counts['routes']+=len(parents)
            if tokens:
                for p in parents:
                    code=files['override/'+p['Script2']+'.ncs']
                    for level in (0,50,100):
                        got=simulate(code,influence=level,morality=level)
                        assert tokens<=got.keys()
                        for t in tokens:
                            if t in (80,81):assert bool(got[t])==(level!=(100 if t==80 else 0))
                            else:
                                sign=c.LABELS[t][0]
                                assert ('MAX' in got[t])==(level==100 and sign=='+')
                                assert ('MIN' in got[t])==(level==0 and sign=='-')
                        counts['simulations']+=1
    print(mode,counts)

if __name__=='__main__':
    game,mod=di.locations(Path(sys.argv[1]).resolve())
    base=di.vanilla.build(game,di.BASE,'loose' if (game/'override/handmaiden.dlg').exists() else 'packed')[0]
    validate('base',game,game,base)
    prior={n:(mod/'override'/n).read_bytes() for n in {**di.OUTPUTS,**di.EXTRA}}
    validate('tslrcm',game,mod,prior)
