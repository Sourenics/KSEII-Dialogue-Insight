"""Dialogue Insight 0.8.0 | Windows Steam, English base game or TSLRCM."""
import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime, timezone

import baseline
import companions
import expansion
import planets
import vanilla
from resources import Key, sha

PROFILE = baseline.PROFILE
OUTPUTS = PROFILE['outputs']
ORIGINALS = {Path(p).name: h for p,h in PROFILE['workshop'].items() if p.endswith('.dlg')}
SCRIPTS = sorted(set(OUTPUTS) - set(ORIGINALS))
if (len(ORIGINALS)!=11 or len(SCRIPTS)!=20 or not ORIGINALS.keys() <= OUTPUTS.keys()
        or not all(re.fullmatch(r'[a-z0-9_]+\.dlg',n) for n in ORIGINALS)
        or not all(re.fullmatch(r'di0[45]_[a-z0-9_]+\.ncs',n) for n in SCRIPTS)):
    raise ValueError('Invalid release profile')


NAR=json.loads((Path(__file__).parent/'nar.json').read_text())
EXTRA=NAR['outputs']
REACTION={'000react.dlg':NAR['sources']['000react']['sha256']}
if (len(EXTRA)!=50 or EXTRA.keys() & OUTPUTS.keys() or not REACTION.keys() <= EXTRA.keys()
        or not all(re.fullmatch(r'[a-z0-9_]{1,16}\.dlg|di07_[0-9a-f]{10}\.ncs',n) for n in EXTRA)):
    raise ValueError('Unexpected expansion layout')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    require(not path.is_symlink() and path.resolve()==path.absolute(), f'Unexpected link: {path}')
    return sha(path.read_bytes()) if path.exists() else None


def verify(path, expected):
    require(digest(path)==expected, f'Unexpected or missing file: {path}')


def generate(originals, base, tlk):
    """Build the tested 0.4 core and 0.5 expansion in memory."""
    files,refs = {},{}
    for filename,h in ORIGINALS.items():
        name = Path(filename).stem
        data = originals[filename]
        require(sha(data)==h, f'Original differs: {filename}')
        if name in companions.BASE:
            intermediate,report = baseline.build(data,base,tlk)
            part,_ = companions.patch(name,intermediate)
            refs[filename] = {r['index']:r['strref'] for r in report['records'] if 'original_text_sha256' in r}
        else:
            part,report = expansion.generate(name,data,tlk)
            refs[filename] = {i:r['strref'] for i,r in report['edits'].items()}
        files.update(part)
    require({n:sha(b) for n,b in files.items()}==OUTPUTS,'Generated files differ from the tested build')
    return files,refs


def locations(steam):
    return steam/'common'/baseline.GAME, steam/'workshop/content/208580'/baseline.ITEM


def preflight(steam):
    game,mod = locations(steam)
    for folder,key in [(game,'game'),(mod,'workshop')]:
        for rel,h in PROFILE[key].items():
            verify(folder/rel,h)
    key = Key(game)
    for name,h in PROFILE['scripts'].items():
        require(sha(key.read(name))==h, f'Unsupported game script: {name}')
    blocked = set(OUTPUTS) | {s+'.ncs' for s in PROFILE['scripts']}
    blocked.update(Path(s).name for s in PROFILE['workshop'] if s.endswith(('.ncs','.2da')))
    for folder in [game/'override',*mod.parent.iterdir()]:
        if not folder.is_dir():
            continue
        for path in folder.rglob('*'):
            name = path.name.lower()
            if name not in blocked and name!='dialog.tlk':
                continue
            if folder==mod and path.relative_to(mod).as_posix().lower() in PROFILE['workshop']:
                continue
            if folder==game/'override' and name=='handmaiden.dlg' and digest(path)=='051955ee5d4da24b1ca631fee3e2b477620d8d5964ffe28fa0b115f4e98e4fe7':
                continue
            raise ValueError(f'Possible conflict: {path}')
    originals = {n:(mod/'override'/n).read_bytes() for n in ORIGINALS}
    files,refs = generate(originals,(game/'dialog.tlk').read_bytes(),(mod/'dialog.tlk').read_bytes())
    return originals,files,refs


def closed():
    shell = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
    proc = subprocess.run([str(shell),'-NoProfile','-NonInteractive','-Command',
        "if (Get-Process -Name swkotor2 -ErrorAction SilentlyContinue) { exit 1 } else { exit 0 }"])
    require(proc.returncode==0,'Close KOTOR II before making changes.')


def backup_path(dest):
    key = sha(str(dest).casefold().encode())[:16]
    return Path(os.environ['LOCALAPPDATA']).resolve()/'DialogueInsight'/'Backups'/key


def check_state(dest,outputs=OUTPUTS,originals=ORIGINALS):
    states = {}
    for n,h in outputs.items():
        value = digest(dest/n)
        if value==h:
            states[n]='installed'
        elif value==originals.get(n):
            states[n]='original'
        else:
            raise ValueError(f'Unknown change. Preserving {dest/n}')
    return states


def save_backup(folder,dest,originals,refs,outputs=OUTPUTS,source=ORIGINALS):
    folder.mkdir(parents=True,exist_ok=True)
    for n,h in source.items():
        p=folder/n
        if not p.exists():
            with p.open('xb') as f:
                f.write(originals[n])
        verify(p,h)
    manifest=folder/'manifest.json'
    if not manifest.exists():
        with manifest.open('x',encoding='utf-8') as f:
            json.dump(dict(version='0.8.0',utc=datetime.now(timezone.utc).isoformat(),
                           target=str(dest),originals=source,outputs=outputs,strrefs=refs),f,indent=2)
    load_backup(folder,dest,outputs,source)


def load_backup(folder,dest,outputs=OUTPUTS,source=ORIGINALS):
    record=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    require(Path(record['target'])==dest and record['originals']==source and
            record['outputs']==outputs,'Backup does not match this installation')
    data={n:(folder/n).read_bytes() for n in source}
    require({n:sha(b) for n,b in data.items()}==source,'Damaged backup')
    return data


def write_one(path,before,after):
    verify(path,before)
    if after is None:
        path.unlink()
        return
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,suffix='.di-tmp') as f:
        temp=Path(f.name)
        try:
            f.write(after)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        verify(temp,sha(after))
        verify(path,before)
        if before is None:
            # Windows rename refuses an existing target.
            temp.rename(path)
        else:
            temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def transact(dest,states,files,restore=False,outputs=OUTPUTS,source=ORIGINALS):
    """Restore the pre-operation state on error, retaining unknown edits."""
    done=[]
    order=sorted(outputs,key=lambda n:(not n.endswith('.ncs'),n))
    if restore:
        order.reverse()
    target=source if restore else outputs
    try:
        for n in order:
            path=dest/n
            expected=outputs[n] if states[n]=='installed' else source.get(n)
            verify(path,expected)
            if expected==target.get(n):
                continue
            old=path.read_bytes() if expected else None
            if old is not None:
                require(sha(old)==expected,f'Concurrent change: {path}')
            new=files.get(n)
            require((sha(new) if new is not None else None)==target.get(n),f'Invalid payload: {n}')
            done.append((path,old,target.get(n)))
            write_one(path,expected,new)
            verify(path,target.get(n))
        for n in outputs:
            verify(dest/n,target.get(n))
    except BaseException as error:
        failed=[]
        for path,old,h in reversed(done):
            try:
                prev=sha(old) if old is not None else None
                if digest(path)!=prev:
                    write_one(path,h,old)
                verify(path,prev)
            except Exception:
                failed.append(path.name)
        if failed:
            raise RuntimeError(f'Rollback incomplete. Keep your backup and review {failed}') from error
        raise


def discover():
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as key:
        root=Path(winreg.QueryValueEx(key,'SteamPath')[0])
    vdf=root/'steamapps/libraryfolders.vdf'
    libraries=[root]
    if vdf.exists():
        libraries.extend(Path(x.replace(chr(92)*2,chr(92))) for x in
                         re.findall(r'"path"\s+"([^"]+)"',vdf.read_text(encoding='utf-8-sig')))
    return sorted({lib/'steamapps' for lib in libraries if locations(lib/'steamapps')[0].is_dir()})


def expansion_inputs(game,mod):
    protected=set(EXTRA)|{s+'.ncs' for s in PROFILE['scripts']}
    for root in [game/'override',*mod.parent.iterdir()]:
        if not root.is_dir():
            continue
        for path in root.rglob('*'):
            if path==mod/'override'/'000react.dlg':
                continue
            if path.name.lower() in protected or (root!=mod and path.suffix.lower() in ('.mod','.rim','.erf','.tlk')):
                raise ValueError(f'Possible overlapping resource: {path}')
    data={'000react.dlg':(mod/'override/000react.dlg').read_bytes()}
    files,refs=planets.build(game,mod,NAR)
    return data,files,refs


BASE=json.loads(Path(__file__).with_name('vanilla.json').read_text())
for variant in ('loose','packed'):
    names=set(BASE[variant])
    require(len(names)==93 and names==set(BASE['packed']) and
            all(re.fullmatch(r'[a-z0-9_]{1,16}\.dlg|di08_[0-9a-f]{10}\.ncs',n) for n in names),
            'Invalid base profile')

SAVE_NOTICE="""The TSLRCM authors require a NEW game when switching from vanilla to TSLRCM.
Vanilla saves are incompatible with TSLRCM. This is a TSLRCM requirement.
Installing or updating Dialogue Insight alone does not require a new game.
https://deadlystream.com/files/file/578-tsl-restored-content-mod/"""

SWITCH="""Switching from the base game to TSLRCM?
Close the game. Run Install.cmd, choose 1 Base game, 3 Restore, type RESTORE.
Verify restoration before adding English TSLRCM (Workshop 485537937).
If already downloaded, restore Base first. Run Install.cmd again, choose
2 TSLRCM, 1 Check, then reopen and choose 2 TSLRCM, 2 Install, type INSTALL.
""" + SAVE_NOTICE


def base_present(dest):
    return any(digest(dest/n) in (h,BASE['packed'][n]) for n,h in BASE['loose'].items())


def base_mode(game,mod,action):
    dest=game/'override'
    require(dest.is_dir() and dest.resolve()==dest,'Expected a regular base Override folder')
    name='handmaiden.dlg'
    loose=digest(dest/name) in (BASE['override_hash'],BASE['loose'][name])
    variant='loose' if loose else 'packed'
    outputs=BASE[variant]
    source={name:BASE['override_hash']} if loose else {}
    states=check_state(dest,outputs,source)
    folder=backup_path(dest)/'0.8-base'/variant
    installed=list(states.values()).count('installed')
    print(f'Target: {dest}\nBackup: {folder}\nBase game: {installed}/93')
    print(SWITCH)
    if action=='restore':
        if not installed:
            print('No base changes to restore.')
            return
        originals=load_backup(folder,dest,outputs,source)
        if input('Close the game. Type RESTORE to continue: ').strip()=='RESTORE':
            closed()
            transact(dest,states,originals,True,outputs,source)
            print('Base restored and verified. Backup retained.')
        return
    require(not mod.exists() and not any((game/'modules').glob('*.mod')),
            'Workshop TSLRCM or custom modules detected. Base mode requires a clean base game.')
    protected=set(outputs)|{s+'.ncs' for s in PROFILE['scripts']}
    for root in [dest,mod.parent]:
        for path in root.rglob('*'):
            if path.parent==dest and path.name.lower() in outputs:
                continue
            require(path.name.lower() not in protected and
                    (root==dest or path.suffix.lower() not in ('.mod','.erf','.rim','.tlk')),
                    f'Possible conflict: {path}')
    if installed:
        require(installed==93,'Partial base installation. Restore first.')
        load_backup(folder,dest,outputs,source)
        print('All 93 files match. Backup verified.')
        return
    files,refs=vanilla.build(game,BASE,variant)
    print('Compatible. Verified 36 dialogues and 57 scripts.')
    if action=='check':
        return
    print(f'WARNING: replacing {len(source)} verified original(s), adding {93-len(source)} files.')
    print('Close the game and pause downloads. Saves, modules and dialog.tlk stay untouched.')
    if input('Type INSTALL to continue: ').strip()!='INSTALL':
        print('Cancelled.')
        return
    closed()
    save_backup(folder,dest,{n:(dest/n).read_bytes() for n in source},refs,outputs,source)
    closed()
    transact(dest,states,files,False,outputs,source)
    print('Base installed and verified. Keep the backup for switching to TSLRCM.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',nargs='?',choices=['check','install','restore'])
    parser.add_argument('--steamapps',type=Path)
    parser.add_argument('--mode',choices=['base','tslrcm'])
    args=parser.parse_args()
    print('Dialogue Insight 0.8.0 | Windows Steam | English')
    require(os.name=='nt','Windows required')
    profile=args.mode or {'1':'base','2':'tslrcm','3':'help'}.get(
        input('1 Base game (no TSLRCM)   2 TSLRCM Workshop   3 Switching to TSLRCM   Enter Exit\n> ').strip())
    if profile=='help':
        print(SWITCH)
        return
    if not profile:
        return
    steam=args.steamapps
    if not steam:
        try:
            options=discover()
        except OSError:
            options=[]
        if len(options)==1:
            steam=options[0]
        else:
            print(*options,sep='\n')
            steam=Path(input('Paste your steamapps folder: ').strip().strip('"'))
    steam=steam.resolve(strict=True)
    game,mod=locations(steam)
    action=args.action or {'1':'check','2':'install','3':'restore'}.get(
        input('1 Check only   2 Install   3 Restore   Enter Exit\n> ').strip())
    if not action:
        return
    require(steam.name.lower()=='steamapps' and game.is_dir(),'Expected steamapps containing KOTOR II')
    if profile=='base':
        return base_mode(game,mod,action)
    if action!='restore' and base_present(game/'override'):
        raise ValueError('Base files detected. '+SWITCH)
    print(SAVE_NOTICE)
    dest=mod/'override'
    require(steam.name.lower()=='steamapps' and dest.is_dir() and dest.resolve()==dest,
            'Expected the steamapps folder containing English Workshop item 485537937')
    backup=backup_path(dest)/'0.7'
    prior=check_state(dest)
    extra=check_state(dest,EXTRA,REACTION)
    count=list(prior.values()).count('installed')
    added=list(extra.values()).count('installed')
    print(f'Target: {dest}\nCore: {count}/31   Expansion: {added}/50')
    receipt=backup/'mode.txt'
    if action=='restore' or added:
        if not receipt.exists():
            if action=='restore' and added==0:
                print('No expansion changes to restore. Keep your previous version and backup.')
                return
            if count==31 and added==50 and action!='restore':
                print('All 81 files match. No local backup receipt available. Restore unavailable here.')
                return
            raise ValueError(f'Missing 0.7 receipt in {backup}')
        mode=receipt.read_text().strip()
        require(mode in ('upgrade','full'),'Unknown backup type')
    else:
        require(count in (0,31),'Incomplete core. Restore the earlier release before continuing.')
        mode='upgrade' if count else 'full'
    upgrade=mode=='upgrade'
    outputs=EXTRA if upgrade else {**OUTPUTS,**EXTRA}
    source=REACTION if upgrade else {**ORIGINALS,**REACTION}
    states=extra if upgrade else {**prior,**extra}
    folder=backup/mode
    print(f'Backup: {folder}')
    if action=='restore':
        if 'installed' not in states.values():
            print('Already restored.')
            return
        originals=load_backup(folder,dest,outputs,source)
        print('Restore the previous Workshop state. Existing 0.6 files are retained on upgrades.')
        if input('Close the game. Type RESTORE to continue: ').strip()=='RESTORE':
            closed()
            transact(dest,states,originals,True,outputs,source)
            print('Restored and verified. Backup retained.')
        return
    if added:
        require(count==31 and added==50,'Partial installation. Use Restore with the matching backup.')
        load_backup(folder,dest,outputs,source)
        print('All 81 files match. Backup verified.')
        return
    print('Checking source files and building locally...')
    originals,files,refs=expansion_inputs(game,mod)
    if not upgrade:
        core,generated,indices=preflight(steam)
        originals.update(core)
        files.update(generated)
        refs.update(indices)
    print(f'Compatible. Verified {len(files)} generated files.')
    if action=='check':
        return
    print(f'WARNING: Workshop dialogues to replace: {len(source)}. Adding 26 dialogue copies and {len(files)-len(source)-26} scripts.')
    print('Other mods and Steam updates may conflict. Close the game and pause downloads.')
    print('Modules, saves, base Override and dialog.tlk will remain untouched.')
    if input('Type INSTALL to continue: ').strip()!='INSTALL':
        print('Cancelled.')
        return
    closed()
    save_backup(folder,dest,originals,refs,outputs,source)
    receipt.write_text(mode)
    closed()
    require(check_state(dest)==prior,'Core changed while preparing installation')
    transact(dest,states,files,False,outputs,source)
    print('Installed and verified. Run this tool again to restore.')


if __name__=='__main__':
    try:
        main()
    except (Exception,KeyboardInterrupt) as exc:
        print('Stopped:',exc)
        raise SystemExit(1)
