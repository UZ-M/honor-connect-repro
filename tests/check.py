"""Offline checks. --integration additionally requires the pinned official Windows install."""
import argparse,hashlib,json,os,re,runpy,subprocess,sys,tempfile
from pathlib import Path
if not __debug__: raise SystemExit('Run without -O')
root=Path(__file__).resolve().parents[1]
skills=root/'.agents/skills'
lock=json.loads((root/'baseline.json').read_text('utf8'))
parser=argparse.ArgumentParser()
parser.add_argument('--integration',action='store_true')
parser.add_argument('--source',type=Path,default=Path('C:/Program Files/Hihonornote'))
a=parser.parse_args()
assert lock['release']==lock['frontend_baseline']
for tool in ['default-entry','launch-v4','switch-archive']:
    assert lock['release'] in (root/'tools'/f'{tool}.ps1').read_text('utf8'),tool
switch=(root/'tools/switch-archive.ps1').read_text('utf8')
for name,key in [('exeHash','exe'),('official','app_asar'),('patched','v4_asar'),
                 ('previousHash','previous_asar'),('trial','trial_asar'),('v431','v431_asar')]:
    assert f"${name}='{lock[key]}'" in switch,key
print('PASS release paths and elevated archive pins')
assert len(list(skills.glob('*/SKILL.md')))==6
for file in root.rglob('*.md'):
    s=file.read_text('utf8')
    if file.name=='SKILL.md':assert s.startswith('---\nname: '+file.parent.name+'\ndescription: ')
    for ref in re.findall(r'\]\(([^)]+)\)',s):
        if ref.startswith('https://'):continue
        target=(file.parent/ref.split('#')[0]).resolve()
        assert target.is_relative_to(root) and target.exists(),ref
print('PASS skill layout and local links')
encode=runpy.run_path(str(skills/'honor-nfc/scripts/ndef.py'))['encode']
sn='SYNTHETIC000001'
b=encode('020000000001',sn)
assert len(b)==140 and b[:5]==bytes.fromhex('9101335504')
assert b[55:58]==bytes.fromhex('52262c') and b[58:96]==b'application/vnd.huawei.handoff.ndefmsg'
assert b[96:104]==bytes.fromhex('0064020000000001')
assert b[104:136]==hashlib.sha256(sn.encode()).digest() and b[-4:]==bytes.fromhex('00000807')
for addr,serial in [('no',''),('000000000000',sn),('020000000001','short')]:
    try:encode(addr,serial)
    except ValueError:continue
    raise AssertionError('Expected a rejected layout')
print('PASS synthetic NDEF layout and invalid inputs')
builder=skills/'honor-frontend/scripts/build.py'
def run(*cmd,ok=True):
    result=subprocess.run([sys.executable,'-I',str(builder),*map(str,cmd)],capture_output=True,text=True,errors='replace')
    if ok!=(result.returncode==0):raise RuntimeError(result.stderr[-500:])
    return result.stdout+result.stderr
with tempfile.TemporaryDirectory() as directory:
    tmp=Path(directory)
    fake=tmp/'unknown'
    (fake/'resources').mkdir(parents=True)
    (fake/'resources/app.asar').write_bytes(b'unsupported')
    out=tmp/'V4'
    assert 'Unsupported original' in run('build','--source',fake,'--out',out,ok=False)
    assert not out.exists()
    print('PASS unsupported build leaves no copy')
    if a.integration:
        subprocess.run(['node',str(root/'tests/first-paint.mjs')],check=True)
        args=['--source',a.source,'--out',out]
        run('build',*args)
        assert 'Output already exists' in run('build',*args,ok=False)
        assert lock['v4_asar'] in run('verify',*args)
        (out/'unexpected.txt').write_text('test')
        assert 'File list differs' in run('verify',*args,ok=False)
        print('PASS clean V4 build, digest, no overwrite and extra-file rejection')
