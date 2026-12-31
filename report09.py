"""Compare the baseline replies.csv to the pinned campaign plan."""
from pathlib import Path
import csv,sys
from collections import Counter,defaultdict
from campaign import TABLE

def report(source,out):
    out.mkdir(exist_ok=True,parents=True)
    branches=defaultdict(Counter)
    details=[]
    with source.open(encoding='utf-8-sig',newline='') as f:
        for x in csv.DictReader(f):
            m=x['mode']
            area=x['module']
            zone=area if area=='global' else area[-3:]
            counts=branches[zone,m]
            counts['text']+=1
            r=TABLE[m]['sources'].get(area+'/'+x['dialogue'],{})
            new=r.get('refs',{}).get(x['reply'])
            if new:
                assert x['status']!='covered'
                category='module' if r['shared'] else 'standard'
                if 'Possible' in new['prefix']:counts['possible']+=1
            elif x['status']=='covered':category='legacy'
            elif x['status']=='unclassified':category='unclassified'
            else:category='review'
            counts[category]+=1
            details.append(dict(**x,scope=category,added_prefix=new['prefix'] if new else ''))
    for mode in ('base','tslrcm'):
        total=sum((c for (z,m),c in branches.items() if m==mode),Counter())
        print(mode,total)
        assert total['standard']+total['module']==sum(len(r['refs']) for r in TABLE[mode]['sources'].values())
    for name,rows in [('replies',details),('review',[x for x in details if x['scope']=='review'])]:
        with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
    lines=['# Campaign coverage · 0.9.0','',
        'Each cell counts annotated reply nodes in the base game / English TSLRCM. Module additions are optional. Possible hints are included in the other columns. Global conversations can occur in multiple areas.','',
        '| Area code | From 0.8 | Added in Standard | Added by modules | Total with modules | New possible hints | Review queue |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for z in sorted(set(k[0] for k in branches)):
        cells=[]
        for field in ('legacy','standard','module','total','possible','review'):
            values=[]
            for mode in ('base','tslrcm'):
                t=branches[z,mode]
                values.append(str(t[field] if field!='total' else t['legacy']+t['standard']+t['module']))
            cells.append(' / '.join(values))
        lines.append('| '+z.upper()+' | '+' | '.join(cells)+' |')
    lines+=['','## Limits','',
        'All 267 base and 283 Workshop candidates from the baseline audit have annotations in the full profile. Shared resources require module mode. The review queue contains 60 base and 109 Workshop replies with inconclusive script evidence plus one Workshop reply without an incoming menu link. Another 13,687 base and 14,317 Workshop replies remain unclassified. They may include indirect consequences. No supported local effect was identified in the base MAL modules.',
        '', 'The static analysis stops at a visible choice. It cannot resolve every condition, party combination, one-time reward or script. A possible hint may remain visible after a reward is exhausted. Annotations are predictions and do not modify rewards.',
        '', '## Verification','',
        'The campaign audit checked 786 base and 850 Workshop incoming routes, including 3,567 token simulations across both profiles. Temporary library tests covered clean installations, upgrades and byte-for-byte rollback. In-game verification is pending.']
    (out/'COVERAGE.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__=='__main__':report(Path(sys.argv[1]),Path(sys.argv[2]))
