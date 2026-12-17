"""Build the pinned V4 copy locally. No network, registry writes or elevation."""
import sys, pathlib, json, struct, subprocess, shutil, hashlib, argparse, tempfile
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
if sys.version_info < (3,12) or not __debug__:
    raise SystemExit("Use Python 3.12+ without -O")
repo=base.parents[3]
lock=json.loads((repo/'baseline.json').read_text('utf8'))
parser=argparse.ArgumentParser()
parser.add_argument('mode',choices=['check','build','verify'])
parser.add_argument('--source',type=Path,default=Path('C:/Program Files/Hihonornote'))
parser.add_argument('--out',type=Path)
args=parser.parse_args()
source=args.source.resolve(strict=True)
target=args.out.resolve() if args.out else None
if args.mode!='check' and not target: parser.error('--out is required')
if target:
    if target.is_relative_to(source) or source.is_relative_to(target) or target.is_relative_to(repo):
        parser.error('Use a separate directory outside the source and repository')
    if args.mode=='build' and target.exists(): parser.error('Output already exists')
    if args.mode=='verify' and not target.is_dir(): parser.error('Missing build')
def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def validate_tree(folder):
    if any(f.is_symlink() or f.is_junction() for f in folder.rglob('*')):
        raise ValueError('Unexpected link or junction in tree')
p=source/'resources/app.asar'
if (source==Path('C:/Program Files/Hihonornote') and p.is_file()
    and sha(p) in (lock['previous_asar'],lock['trial_asar'],lock['v431_asar'],lock['v4_asar'])):
    p=source.parent/'HonorConnectRepro-5.5.1.104-631bd0de.asar.bak'
if sha(p)!=lock['app_asar'] or sha(source/'Hihonornote.exe')!=lock['exe']:
    raise SystemExit('Unsupported original build. Stop and review the version. No output written.')
validate_tree(source)
with p.open('rb') as f:
    _,size,_,length=struct.unpack('<4I',f.read(16))
    node=json.loads(f.read(length))
    for part in 'node_modules/@honor/app-suits/js/1486.js'.split('/'):
        node=node['files'][part]
    f.seek(8+size+int(node['offset']))
    js=f.read(node['size']).decode()
def cut(start,end):
    if js.count(start)!=1:raise ValueError(start)
    i=js.index(start)+len(start)
    return js[i:js.index(end,i)]
def function(name):
    # These TypeScript helper functions have balanced braces and no regex literals.
    first=js.index('function '+name+'(')
    level=0
    for i in range(first,first+4000):
        if js[i]=='{':level+=1
        elif js[i]=='}':
            level-=1
            if not level:return js[first:i+1]
    raise ValueError(name)
def once(text,old,new):
    if text.count(old)!=1:raise ValueError(old)
    return text.replace(old,new)
def patch(text):
    prefix='var MessageManager$1=function(){function e(){var e=this;'
    text=once(text,prefix,prefix+(base/'peer-refresh.js').read_text(encoding='utf8')+
              'Logger$1$2.info("[peer-lab] ready");const peerRefresh=makePeerRefresh(()=>{Logger$1$2.info("[peer-lab] refresh");return e.getDeviceListWithExtra()});')
    text=once(text,'this.getDeviceListWithExtra=function(){','this.getDeviceListWithExtra=function(){const ticket=peerRefresh.begin();')
    text=once(text,'(store$4.dispatch(setPeerDeviceInfo(e)),[3,3])',
      '(peerRefresh.current(ticket)&&peerRefresh.list(e)&&store$4.dispatch(setPeerDeviceInfo(e)),[3,3])')
    marker='case SubscribeMessageDefine$1.SUBSCRIBE_MSG_PEER_DEVICE_WITH_EXTRA_INFO:'
    text=once(text,marker,'case SubscribeMessageDefine$1.SUBSCRIBE_MSG_PEER_DEVICE_INFO:peerRefresh.peer(r.data);break;'+marker+'peerRefresh.list(r.data);')
    text=once(text,'this.onRecvAccountStatus=function(t){var n=parseInt(t);',
       'this.onRecvAccountStatus=function(t){var n=parseInt(t);peerRefresh.account(n===AccountStatus.LOGIN_SUCCESS||n===AccountStatus.OFF_LINE);')
    text=once(text,'case"getUserId":var r=parseInt(n.accStatus);',
       'case"getUserId":var r=parseInt(n.accStatus);peerRefresh.account(r===AccountStatus.LOGIN_SUCCESS||r===AccountStatus.OFF_LINE);')
    return text
start='var MessageManager$1=function(){function e(){var e=this;'
text=start+cut(start,'}var t;return e.prototype.init=')+'}return e}();'
reducer=cut('setPeerDeviceInfo:function e(t,n){try{var r=convertData(n.payload,[]),o=Array.',',setSupportDevices:function')
helpers=';'.join(function(n) for n in ['__awaiter$4','__generator$1','__spreadArray$1'])
payload=dict(original=text,patched=patch(text),helpers=helpers,
    reducer='function e(t,n){try{var r=convertData(n.payload,[]),o=Array.'+reducer)
subprocess.run(['node',str(base/'peer-replay.mjs')],input=json.dumps(payload),text=True,check=True)
data=p.read_bytes()
_,b,_,d=struct.unpack_from('<4I',data)
root=json.loads(data[16:16+d])
name='node_modules/@honor/app-suits/js/1486.js'
def entries(node,path=''):
    for key,val in node['files'].items():
        if 'files' in val:yield from entries(val,path+key+'/')
        else:yield path+key,val
def digest(data):return hashlib.sha256(data).hexdigest()
def check(content,meta):
    h=meta['integrity']
    if len(content)!=meta['size'] or digest(content)!=h['hash'] or h['algorithm']!='SHA256':raise ValueError('integrity')
def read(archive,header_size,meta):
    pos=8+header_size+int(meta['offset'])
    return archive[pos:pos+meta['size']]
files=dict(entries(root))
item=files[name]
old=read(data,b,item)
check(old,item)
text=text.removesuffix('}return e}();')
if old.count(text.encode())!=1:raise ValueError('target mismatch')
new=old.replace(text.encode(),patch(text).encode())
subprocess.run(['node','--check','-'],input=new,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
diff=len(new)-len(old)
main='dist/ElectronAppWrapper.js'
bootstrap=read(data,b,files[main])
check(bootstrap,files[main])
wrapper=bootstrap.decode()
helper=(base/'first-paint.js').read_text('utf8').strip()
normal='!isCommandMode && !isAiWriteMode && !isAiReadMode && !isFastReadPaper && !preRun && !isSearchMode && !isCollectStart'
guard="process.platform === 'win32' && "+normal
wrapper=once(wrapper,"show: skeletonShown && "+normal+",","show: process.platform !== 'win32' && skeletonShown && "+normal+",")
wrapper=once(wrapper," : '#EDEEF1',"," : '#171D26',")
warm=(base/'warm-window.js').read_text('utf8').strip()
close="this._mainWindow.on('close', (event) => {"
wrapper=once(wrapper,close,'const parkWorkspace = ('+guard+') ? ('+warm+
    ')(this._mainWindow, () => global.isQuiting) : null;\n'+close+
    '\nif (parkWorkspace && parkWorkspace()) { event.preventDefault(); return; }')
anchor='this._mainWindow.show();'
start=wrapper.index("['ready-to-show',")
end=wrapper.index("['did-finish-load',",start)
wrapper=wrapper[:start]+once(wrapper[start:end],anchor,
    'if ('+guard+') { ('+helper+')(this._mainWindow); } else { '+anchor+' }')+wrapper[end:]
subprocess.run(['node','--check','-'],input=wrapper.encode(),check=True)
payload_bytes=bytearray(data[8+b:])
shift=0
changes={name:new,main:wrapper.encode()}
for key,v in sorted(files.items(),key=lambda kv:int(kv[1].get('offset',0))):
    if 'offset' not in v:continue
    pos=int(v['offset'])+shift
    v['offset']=str(pos)
    if key not in changes:continue
    replacement=changes[key]
    payload_bytes[pos:pos+v['size']]=replacement
    shift+=len(replacement)-v['size']
    v['size']=len(replacement)
    h=v['integrity'];bs=h['blockSize']
    h['hash']=digest(replacement)
    h['blocks']=[digest(replacement[i:i+bs]) for i in range(0,len(replacement),bs)]
header=json.dumps(root,ensure_ascii=False,separators=(',',':')).encode()
padding=(-len(header))%4
length=len(header)+padding
updated=struct.pack('<4I',4,length+8,length+4,len(header))+header+bytes(padding)+payload_bytes

if digest(updated)!=lock['v4_asar']:raise ValueError('V4 result differs from tested baseline')
if sha(p)!=lock['app_asar']:raise ValueError('Source changed during build')
if b'mi14-services' in new or b'localServices=' in new:
    raise ValueError('Unexpected service navigation override')
print('PASS device center only, no added service menu')

if args.mode=='check':
    print('V4 dry run PASS',digest(updated))
    sys.exit(0)
def verify(target):
    validate_tree(target)
    dest=target/'resources/app.asar'
    if sha(dest)!=lock['v4_asar']:raise ValueError('unexpected archive')
    if {x.relative_to(source) for x in source.rglob('*') if x.is_file()}!={x.relative_to(target) for x in target.rglob('*') if x.is_file()}:
        raise ValueError('File list differs')
    archive=dest.read_bytes()
    _,b2,_,d2=struct.unpack_from('<4I',archive)
    n=0
    for key,v in entries(json.loads(archive[16:16+d2])):
        content=read(archive,b2,v) if 'offset' in v else (target/'resources/app.asar.unpacked'/key).read_bytes()
        if 'offset' in v:check(content,v)
        elif content!=(source/'resources/app.asar.unpacked'/key).read_bytes():raise ValueError('external file differs from installed copy')
        n+=1
    for f in source.rglob('*'):
        if f.is_file() and f!=source/'resources/app.asar':
            if digest(f.read_bytes())!=digest((target/f.relative_to(source)).read_bytes()):raise ValueError(f.name)
    print(n,'entries checked, renderer delta',diff,'test digest',digest(archive))




if args.mode=='verify':
    verify(target)
else:
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage=Path(tmp)/'V4'
        shutil.copytree(source,stage)
        (stage/'resources/app.asar').write_bytes(updated)
        verify(stage)
        if target.exists(): raise FileExistsError(target)
        stage.rename(target)
print('PASS',args.mode)
