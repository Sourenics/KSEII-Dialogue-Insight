"""Base-game profile. Build exclusively from the English game's own resources."""
from pathlib import Path
import json
from resources import Dlg,Key,sha
from planets import entries,read,prepare_dialogue
from expansion import PROFILE


def catalog(game):
    out={}
    for path in sorted((game/'modules').iterdir()):
        if path.suffix.lower() not in ('.rim','.erf','.mod'):
            continue
        for n,t,o,z in entries(path):
            out.setdefault((n,t),[]).append((path,o,z))
    return out


def build(game,profile,variant):
    key=Key(game)
    tlk=(game/'dialog.tlk').read_bytes()
    if sha(tlk)!=PROFILE['game']['dialog.tlk']:
        raise ValueError('Expected English Steam dialog.tlk')
    for s,h in PROFILE['scripts'].items():
        if sha(key.read(s))!=h:
            raise ValueError('Unexpected base action '+s)
    index=catalog(game)
    files,refs={},{}
    for name,row in profile['sources'].items():
        loc=row['location']
        if name=='handmaiden' and variant=='loose':
            raw=(game/'override/handmaiden.dlg').read_bytes()
            expected=profile['override_hash']
        elif loc=='key':
            if (name,2029) in index:
                raise ValueError('Duplicate base name '+name)
            raw=key.read(name,2029)
            expected=row['sha256']
        else:
            item,=index[name,2029]
            if item[0].name.lower()!=loc or (name,2029) in key.ids:
                raise ValueError('Wrong source '+name)
            raw=read(item)
            expected=row['sha256']
        if sha(raw)!=expected:
            raise ValueError('Unexpected base dialogue '+name)
        block,identifiers,_=prepare_dialogue(name,raw,tlk,vanilla=True)
        for file,data in block.items():
            ident=(Path(file).stem,2010)
            if file.endswith('.ncs') and (ident in index or ident in key.ids):
                raise ValueError(file)
            if file in files and files[file]!=data:
                raise ValueError(file)
            files[file]=data
        refs[name+'.dlg']=identifiers
    if {n:sha(b) for n,b in files.items()}!=profile[variant]:
        raise ValueError('Base output mismatch')
    return files,refs

