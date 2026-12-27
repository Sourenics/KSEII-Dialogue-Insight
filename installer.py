"""Dialogue Insight 0.6.0 | Windows Steam, English TSLRCM."""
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
from resources import Key, sha

PROFILE = baseline.PROFILE
OUTPUTS = PROFILE['outputs']
ORIGINALS = {Path(p).name: h for p,h in PROFILE['workshop'].items() if p.endswith('.dlg')}
SCRIPTS = sorted(set(OUTPUTS) - set(ORIGINALS))
if (len(ORIGINALS)!=11 or len(SCRIPTS)!=20 or not ORIGINALS.keys() <= OUTPUTS.keys()
        or not all(re.fullmatch(r'[a-z0-9_]+\.dlg',n) for n in ORIGINALS)
        or not all(re.fullmatch(r'di0[45]_[a-z0-9_]+\.ncs',n) for n in SCRIPTS)):
    raise ValueError('Invalid release profile')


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


def check_state(dest):
    states = {}
    for n,h in OUTPUTS.items():
        value = digest(dest/n)
        if value==h:
            states[n]='installed'
        elif value==ORIGINALS.get(n):
            states[n]='original'
        else:
            raise ValueError(f'Unknown change. Preserving {dest/n}')
    return states


def save_backup(folder,dest,originals,refs):
    folder.mkdir(parents=True,exist_ok=True)
    for n,h in ORIGINALS.items():
        p=folder/n
        if not p.exists():
            with p.open('xb') as f:
                f.write(originals[n])
        verify(p,h)
    manifest=folder/'manifest.json'
    if not manifest.exists():
        with manifest.open('x',encoding='utf-8') as f:
            json.dump(dict(version='0.6.0',utc=datetime.now(timezone.utc).isoformat(),
                           target=str(dest),originals=ORIGINALS,outputs=OUTPUTS,strrefs=refs),f,indent=2)
    load_backup(folder,dest)


def load_backup(folder,dest):
    record=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    require(Path(record['target'])==dest and record['originals']==ORIGINALS and
            record['outputs']==OUTPUTS,'Backup does not match this installation')
    data={n:(folder/n).read_bytes() for n in ORIGINALS}
    require({n:sha(b) for n,b in data.items()}==ORIGINALS,'Damaged backup')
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


def transact(dest,states,files,restore=False):
    """Restore the pre-operation state on error, retaining unknown edits."""
    done=[]
    order=list(ORIGINALS)+SCRIPTS if restore else SCRIPTS+list(ORIGINALS)
    target=ORIGINALS if restore else OUTPUTS
    try:
        for n in order:
            path=dest/n
            expected=OUTPUTS[n] if states[n]=='installed' else ORIGINALS.get(n)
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
        for n in OUTPUTS:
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
    return sorted({lib/'steamapps' for lib in libraries if all(p.is_dir() for p in locations(lib/'steamapps'))})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',nargs='?',choices=['check','install','restore'])
    parser.add_argument('--steamapps',type=Path)
    args=parser.parse_args()
    print('Dialogue Insight 0.6.0 | English TSLRCM | Steam Workshop')
    require(os.name=='nt','Windows required')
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
    dest=mod/'override'
    require(steam.name.lower()=='steamapps' and dest.is_dir() and dest.resolve()==dest,
            'Expected the steamapps folder containing English Workshop item 485537937')
    backup=backup_path(dest)
    print(f'Target: {dest}\nBackup: {backup}')
    states=check_state(dest)
    installed=list(states.values()).count('installed')
    print(f'Files matching Dialogue Insight: {installed}/{len(states)}')
    action=args.action or {'1':'check','2':'install','3':'restore'}.get(
        input('1 Check only   2 Install   3 Restore   Enter Exit\n> ').strip())
    if not action:
        return
    if action=='restore':
        if not installed:
            print('Original files are already in place.')
            return
        originals=load_backup(backup,dest)
        print('Restore backed-up dialogues and remove only matching Dialogue Insight scripts.')
        print('Close the game. Keep Steam updates paused until this finishes.')
        if input('Type RESTORE to continue: ').strip()=='RESTORE':
            closed()
            transact(dest,states,originals,True)
            print('Restored and verified. Backup retained.')
        return
    if installed:
        require(installed==len(states),'Partial installation. Use Restore with the matching backup.')
        print('All 31 files match this release. No changes made.')
        if (backup/'manifest.json').exists():
            load_backup(backup,dest)
            print('Backup verified.')
        else:
            print('No installer backup found. Keep the original manual backups.')
        return
    print('Checking source files and building locally...')
    originals,files,refs=preflight(steam)
    print('Compatible. All 31 generated files verified.')
    if action=='check':
        return
    print('WARNING: 11 TSLRCM dialogues will be replaced and 20 scripts added.')
    print('Other mods can conflict. Steam updates can overwrite these changes.')
    print('Close the game and pause downloads. Backups are verified before installation.')
    print('No save files, base Override or dialog.tlk will be written.')
    if input('Type INSTALL to continue: ').strip()!='INSTALL':
        print('Cancelled.')
        return
    closed()
    save_backup(backup,dest,originals,refs)
    closed()
    transact(dest,states,files)
    print('Installed and verified. Run this tool again to restore.')


if __name__=='__main__':
    try:
        main()
    except (Exception,KeyboardInterrupt) as exc:
        print('Stopped:',exc)
        raise SystemExit(1)
