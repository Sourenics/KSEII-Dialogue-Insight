"""Read-only inventory of game and English TSLRCM. No dialogue text exported."""
from collections import Counter,defaultdict
from pathlib import Path
import csv,json,re,sys,struct
import installer as di
import vanilla, planets, baseline, expansion
from resources import Dlg,Key,sha,u

def write(folder,name,rows):
    if not rows:return
    with (folder/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def run(steam,folder,backups):
    game,mod=di.locations(steam)
    if di.base_present(game/'override'):
        raise ValueError('Restore Base before auditing')
    clean=all(di.digest(mod/'override'/n)==old_hash for n,old_hash in {**di.ORIGINALS,**di.REACTION}.items())
    if clean:
        generated=di.preflight(steam)[1]
        generated.update(di.expansion_inputs(game,mod)[1])
    if any((mod/'override').glob('di09_*.ncs')):
        raise ValueError('Restore 0.9 before rebuilding the baseline inventory')
    key=Key(game)
    idx=planets.index(game,mod)
    phys=[]
    catalog={'base':{},'tslrcm':{}}
    def add(layer,area,n,source,b,include=True):
        d=Dlg(b)
        row=dict(layer=layer,module=area,resource=n,source=source,sha256=sha(b),
                 entries=len(d.root['EntryList']),replies=len(d.root['ReplyList']))
        phys.append(row)
        if include:
            if (area,n) in catalog[layer] and area!='global':raise ValueError((layer,area,n))
            catalog[layer][area,n]=(source,b)
    for name,t in key.ids:
        if t==2029:add('base','global',name,'data/Dialogs.bif',key.read(name,t))
    for (n,t),items in idx.items():
        if t!=2029:continue
        for item in items:
            p=item[0]
            add('base' if p.parent.parent==game else 'tslrcm',p.stem.lower().removesuffix('_dlg'),n,p.name,planets.read(item))
    old={**di.ORIGINALS,**di.REACTION}
    outputs={**di.OUTPUTS,**di.EXTRA}
    for layer,root in [('base',game),('tslrcm',mod)]:
        for p in sorted([*root.glob('*.dlg'),*(root/'override').rglob('*.dlg')]):
            name=p.name.lower()
            raw=p.read_bytes()
            if layer=='tslrcm' and name in outputs and sha(raw)==outputs[name]:
                if name not in old:continue
                raw=next((b/name).read_bytes() for b in backups if (b/name).is_file() and sha((b/name).read_bytes())==old[name])
            add(layer,'global' if p.parent!=root else 'root',p.stem.lower(),p.relative_to(root).as_posix(),raw,p.parent!=root)
    for n,h in old.items():
        assert sha(catalog['tslrcm']['global',n[:-4]][1])==h
    layers=catalog['tslrcm']
    replaced={a for a,n in layers if a!='global'}|{p.stem.lower() for p in (mod/'modules').glob('*.mod')}
    combined={k:v for k,v in catalog['base'].items() if k[0] not in replaced}
    combined.update(layers)
    physical=Counter(x['layer'] for x in phys)
    scripts=defaultdict(set)
    action_map={201:'alignment',797:'influence',786:'feat',787:'spell'}
    actions=Counter()
    def register(layer,n,b):
        for number,typ in action_map.items():
            if b'\x05\x00'+struct.pack('>H',number)+bytes([4 if number==201 else 2]) in b:
                scripts[layer,n].add(typ)
    for n,t in key.ids:
        if t==2010:register('base',n,key.read(n,t))
    for (n,t),items in idx.items():
        if t==2010:
            for item in items:register('base' if item[0].parent.parent==game else 'tslrcm',n,planets.read(item))
    for mode,root in [('base',game),('tslrcm',mod)]:
        for p in (root/'override').glob('*.ncs'):register(mode,p.stem.lower(),p.read_bytes())
    allrows=[];choices=[];edges=[];stats={};unknowns=Counter()
    for mode,view,root in [('base',catalog['base'],game),('tslrcm',combined,mod)]:
        variant='loose' if (game/'override/handmaiden.dlg').exists() else 'packed'
        labels=vanilla.build(game,json.loads(Path(__file__).with_name('vanilla.json').read_text()),variant)[0] if mode=='base' else {}
        if mode=='tslrcm':
            for n,h in outputs.items():
                if n.endswith('.dlg'):
                    b=generated[n] if clean else (mod/'override'/n).read_bytes()
                    assert sha(b)==h
                    labels[n]=b
        tlk=(root/'dialog.tlk').read_bytes()
        totals=Counter()
        duplicates=Counter(n for area,n in view)
        for (area,n),(src,data) in sorted(view.items()):
            d=Dlg(data)
            for node in d.nodes:
                if 'Index' in node:
                    for k in ('Active','Active2'):
                        node.setdefault(k,'')
                    for k in ('Not','Not2','Param1','Param1b'):
                        node.setdefault(k,0)
                if 'Text' in node:
                    for suffix in ('','b'):
                        node.setdefault('Script2' if suffix else 'Script','')
                        for a in range(1,6):node.setdefault('ActionParam'+str(a)+suffix,0)
            patched=Dlg(labels[n+'.dlg']) if n+'.dlg' in labels else None
            if patched:assert len(patched.nodes)==len(d.nodes)
            parents=defaultdict(set)
            counts=Counter()
            def record(typ,i,l):
                edge=d.nodes[l]
                target=edge['Index']
                size=len(d.root['ReplyList' if typ=='Entry' else 'EntryList'])
                edges.append(dict(mode=mode,module=area,dialogue=n,origin=typ,index=i,
                    target=target,active=edge['Active'],negated=edge['Not'],active2=edge['Active2'],
                    negated2=edge['Not2'],valid=int(0<=target<size)))
            for l in d.root.get('StartingList',[]):
                record('Start','',l)
            for typ,links in [('Entry','RepliesList'),('Reply','EntriesList')]:
                for i,j in enumerate(d.root[typ+'List']):
                    node=d.nodes[j]
                    for slot in ('Script','Script2'):
                        if node[slot]:actions[mode,node[slot]]+=1
                    for l in node[links]:
                        record(typ,i,l)
                        edge=d.nodes[l];target=edge['Index']
                        if typ=='Entry':parents[target].add(j)
                        counts['edges']+=1
                        if edge['Active'] or edge['Active2']:counts['guarded']+=1
                        if target>=len(d.root['ReplyList' if typ=='Entry' else 'EntryList']):counts['bad_links']+=1
            for i,j in enumerate(d.root['ReplyList']):
                node=d.nodes[j]
                if not expansion.text(node,tlk).strip():continue
                counts['visible']+=1
                check,tokens=expansion.inspect(d,i,tlk)
                trace=baseline.analyze(d,i,tlk)
                events=trace['evidence']
                unknown=set(s.split()[-1] for s in trace['unknown'] if '.Script' in s)
                flags=set()
                for s in unknown:
                    if s in di.PROFILE['scripts']:continue
                    kinds=scripts['base',s]|scripts[mode,s]
                    if kinds:
                        flags.update(kinds)
                        unknowns[mode,s]+=1
                known=bool(tokens or check or events)
                changed=False
                if patched:
                    oldtext=expansion.text(node,tlk)
                    newtext=expansion.text(patched.nodes[j],tlk)
                    changed=newtext!=oldtext
                    if changed:assert newtext.endswith(oldtext)
                if changed:group='covered'
                elif not (known or flags):group='unclassified'
                elif not parents[i]:group='unlinked'
                elif (n,i) in planets.MIXED:group='mixed'
                elif not (tokens or check):group='conditional' if known else 'script_review'
                elif any(d.nodes[p]['Script2'] for p in parents[i]):group='occupied'
                elif duplicates[n]>1:group='shared'
                elif u(node['Text'],4)==0xffffffff:group='inline'
                else:group='candidate'
                counts[group]+=1
                if group!='unclassified':
                    counts['detected']+=1
                if flags:counts['script_hits']+=1
                choices.append(dict(mode=mode,module=area,dialogue=n,reply=i,
                    strref=u(node['Text'],4),status=group,incoming=len(parents[i]),
                    token_ids=' '.join(map(str,tokens)),explicit_check=int(check),
                    actions=' '.join(sorted(set(e['script'] for e in events))),
                    branches=len(trace['branches']),other_scripts=' '.join(sorted(unknown)),
                    possible_effects=' '.join(sorted(flags))))
            counts['dialogs']=1
            counts['affected']=int(counts['detected']>0)
            counts['tagged_dialogs']=int(counts['covered']>0)
            counts['replies']=len(d.root['ReplyList'])
            totals.update(counts)
            allrows.append(dict(mode=mode,module=area,dialogue=n,source=src,sha256=sha(data),
                **{k:counts[k] for k in ('replies','visible','edges','guarded','bad_links','detected','covered','candidate','occupied','shared','mixed','conditional','script_review','unlinked','inline','unclassified')}))
        stats[mode]=dict(totals)
        print(mode,stats[mode],flush=True)
    folder.mkdir(exist_ok=True,parents=True)
    write(folder,'links',edges)
    write(folder,'resources',phys)
    write(folder,'dialogues',allrows)
    write(folder,'replies',choices)
    write(folder,'scripts',[dict(mode=m,script=s,uses=k,review_hits=unknowns[m,s],signature=' '.join(sorted(scripts[m,s]|scripts['base',s]))) for (m,s),k in sorted(actions.items())])
    (folder/'summary.json').write_text(json.dumps(dict(physical=physical,profiles=stats),indent=2))
    print(physical)

if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]),[Path(p) for p in sys.argv[3:]])
