"""Install the campaign as one reversible transaction, including optional archives."""
import json
from pathlib import Path
import campaign as c
from resources import sha
import installer as di

def maps(mode,variant,origin,extended):
    if mode=='base':
        old=di.BASE[variant]
        clean={'handmaiden.dlg':di.BASE['override_hash']} if variant=='loose' else {}
    else:
        old={**di.OUTPUTS,**di.EXTRA}
        clean={**di.ORIGINALS,**di.REACTION}
    prior=old if origin=='upgrade' else clean
    if origin=='core':prior={**di.OUTPUTS,**di.REACTION}
    source={'override/'+n:h for n,h in prior.items()}
    if extended:source.update({'modules/'+n:h[0] for n,h in c.TABLE[mode]['modules'].items()})
    return old,source,c.layout(mode,extended,old)

def check_conflicts(game,mod,mode,outputs):
    names={Path(p).name for p in outputs if p.startswith('override/')}
    names.update(k.split('/')[1]+'.dlg' for k,r in c.TABLE[mode]['sources'].items() if r['shared'])
    names.update(s+'.ncs' for s in {**di.PROFILE['scripts'],**c.TABLE['actions']})
    target=(game if mode=='base' else mod)/'override'
    for folder in [game/'override',*(mod.parent.iterdir() if mod.parent.exists() else [])]:
        if not folder.is_dir():continue
        for p in folder.rglob('*'):
            n=p.name.lower()
            if p.parent==target and 'override/'+n in outputs:continue
            if folder==game/'override' and n=='handmaiden.dlg' and di.digest(p)==di.BASE['override_hash']:continue
            if n in names or (folder!=mod and folder!=game/'override' and p.suffix.lower() in ('.mod','.erf','.rim','.tlk')):
                raise ValueError(f'Possible overlapping resource: {p}')

def run(steam,mode,action,scope):
    game,mod=di.locations(steam)
    root=game if mode=='base' else mod
    dest=root/'override'
    di.require(dest.is_dir() and dest.resolve()==dest and (root/'modules').resolve()==root/'modules',
               'Expected a regular Override and Modules directory in the selected profile.')
    backup=di.backup_path(dest)/'0.9'
    receipt=backup/'active.json'
    if action!='restore':
        if mode=='base':
            di.require(not mod.exists() and not any((game/'modules').glob('*.mod')),
                       'Base mode requires the unmodified base game. '+di.SWITCH)
        else:
            di.require(not di.base_present(game/'override'),'Base files detected. '+di.SWITCH)
    print('Target:',root)
    di.require(backup.resolve()==backup and not receipt.is_symlink(),'Unexpected backup path')
    if receipt.exists():
        variant,origin,extended=json.loads(receipt.read_text())
        di.require(variant in (('loose','packed') if mode=='base' else ('workshop',))
                   and origin in ('clean','upgrade','core') and type(extended)==bool,'Invalid receipt')
        old,source,outputs=maps(mode,variant,origin,extended)
        folder=backup/(variant+'-'+origin+('-modules' if extended else '-standard'))
        states=di.check_state(root,outputs,source)
        originals=di.load_backup(folder,root,outputs,source)
        print('Backup:',folder)
        if action=='restore':
            print('Restore the exact files from before 0.9. Previous Dialogue Insight versions are retained.')
            if input('Close the game. Type RESTORE to continue: ').strip()=='RESTORE':
                di.closed()
                di.transact(root,states,originals,True,outputs,source)
                receipt.unlink()
                print('Restored and verified. Backup retained.')
                if origin!='clean':print('Run Restore again to remove the previous version before switching profiles.')
            return True
        di.require(all(s=='installed' for s in states.values()),'Interrupted installation. Restore first.')
        print('0.9 verified.',len(outputs),'files. Optional module edits:',extended)
        if scope and (scope=='modules')!=extended:print('Restore 0.9 before changing scope.')
        return True
    if action=='restore':
        di.require(not any(dest.glob('di09_*.ncs')),'Missing 0.9 backup receipt. Use the original Windows account and backup.')
        return False
    if scope is None:
        scope='standard'
        if action in ('install','check'):
            print('1 Standard (Override only, default)   2 Include shared dialogues inside module archives')
            print('Optional module edits require verified backups. Steam updates can overwrite changes.')
            selection=input('Choose 1 or 2: ').strip()
            di.require(selection in ('','1','2'),'Cancelled')
            if selection=='2':scope='modules'
    extended=scope=='modules'
    hand=di.digest(dest/'handmaiden.dlg')
    variant=('loose' if hand in (di.BASE['override_hash'],di.BASE['loose']['handmaiden.dlg']) else 'packed') if mode=='base' else 'workshop'
    old,_,outputs=maps(mode,variant,'clean',extended)
    di.require(not any(dest.glob('di09_*.ncs')),'0.9 files without local receipt. Preserve your existing backup.')
    origin='clean'
    if all(di.digest(dest/n)==h for n,h in old.items()):origin='upgrade'
    elif mode=='tslrcm' and all(di.digest(dest/n)==h for n,h in di.OUTPUTS.items()):origin='core'
    old,source,outputs=maps(mode,variant,origin,extended)
    states=di.check_state(root,outputs,source)
    # Only an exact source layout may become a new restore point.
    for n in outputs:di.verify(root/n,source.get(n))
    check_conflicts(game,mod,mode,outputs)
    refs={}
    if origin=='upgrade':
        prior={n:(dest/n).read_bytes() for n in old}
    elif mode=='base':
        prior,refs=di.vanilla.build(game,di.BASE,variant)
    else:
        _,prior,refs=di.expansion_inputs(game,mod)
        if origin=='core':prior.update({n:(dest/n).read_bytes() for n in di.OUTPUTS})
        else:
            _,core,indices=di.preflight(steam)
            prior.update(core)
            refs.update(indices)
    di.require({n:sha(b) for n,b in prior.items()}==old,'Prior profile mismatch')
    files,edits=c.build(game,root,mode,extended,prior)
    di.require({n:sha(b) for n,b in files.items()}==outputs,'Campaign output mismatch')
    refs['campaign']=edits
    folder=backup/(variant+'-'+origin+'-'+scope)
    print('Backup:',folder)
    print('Verified',len(outputs),'files.',sum(map(len,edits.values())),'new annotations beyond 0.8.')
    print('Previous state:',origin,'| Module archives to update:',sum(n.startswith('modules/') for n in outputs))
    if action=='check':return True
    print('WARNING: close the game and pause downloads. Saves and dialog.tlk remain untouched.')
    if extended:
        print('The following archives will be backed up and modified:',', '.join(c.TABLE[mode]['modules']))
    if input('Type INSTALL to continue: ').strip()!='INSTALL':
        print('Cancelled.')
        return True
    di.closed()
    for sub in ('override','modules'):
        part=folder/sub
        di.require(part.resolve()==part,'Unexpected backup link')
        part.mkdir(parents=True,exist_ok=True)
    originals={n:(root/n).read_bytes() for n in source}
    di.save_backup(folder,root,originals,refs,outputs,source)
    di.closed()
    with receipt.open('x') as f:json.dump([variant,origin,extended],f)
    di.transact(root,states,files,False,outputs,source)
    print('0.9 installed and verified. Keep the backup for restoration.')
    return True
