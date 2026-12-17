"""Build the pinned V4 copy locally. No network, registry writes or elevation."""
import sys, pathlib, json, struct, subprocess, shutil, hashlib, argparse, tempfile
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from service_menu import add_service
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
new=add_service(old.replace(text.encode(),patch(text).encode()).decode(),once).encode()
subprocess.run(['node','--check','-'],input=new,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
diff=len(new)-len(old)
pos=8+b+int(item['offset'])
for key,v in files.items():
    if 'offset' in v and int(v['offset'])>int(item['offset']):v['offset']=str(int(v['offset'])+diff)
item['size']=len(new)
h=item['integrity'];bs=h['blockSize']
h['hash']=digest(new);h['blocks']=[digest(new[i:i+bs]) for i in range(0,len(new),bs)]
header=json.dumps(root,ensure_ascii=False,separators=(',',':')).encode()
padding=(-len(header))%4
length=len(header)+padding
updated=struct.pack('<4I',4,length+8,length+4,len(header))+header+bytes(padding)+data[8+b:pos]+new+data[pos+len(old):]

if digest(updated)!=lock['v4_asar']:raise ValueError('V4 result differs from tested baseline')
if sha(p)!=lock['app_asar']:raise ValueError('Source changed during build')
rendered=new.decode()
button=rendered[rendered.index('i.tW&&!i.M9&&le.some(x=>'):].split(']}),(0,g.jsxs)("div",{className:"settingListContainer"')[0]
state=rendered.split('D=NOHONOR$1&&!IS_MAC_VERSION$1&&t?.pageType===')[1].split(',T=f[1]')[0]
nav_test="""
const assert=require('node:assert/strict');
let i={tW:true,M9:false},localServices=false,ue=false,le=[{type:'smart',navigate:true}],_={d3:{SMART_CONNECT_KEY:'smart'}};
let nav=null, click=null;
const Kn=x=>nav=x,ir=(...args)=>click=args,g={jsx:(t,p)=>p,jsxs:(t,p)=>p};
const btn=()=>BUTTON;
const view=(t,NOHONOR$1=true,IS_MAC_VERSION$1=false,f=[0])=>NOHONOR$1&&!IS_MAC_VERSION$1&&t?.pageType===EXPR;
assert.equal(view({pageType:1}),0);btn().onClick();assert.equal(view({pageType:nav}),1);
assert.deepEqual(click,['smart',true,'none']);assert.equal(view({pageType:nav},false),0);
assert.equal(view({pageType:3}),0);assert.equal(btn().children[1].children,'服务管理');
i.M9=true;assert(!btn());i.M9=false;i.tW=false;assert(!btn());
console.log('PASS V4 third-party navigation and original platform isolation')
""".replace('BUTTON',button).replace('EXPR',state)
subprocess.run(['node','-'],input=nav_test.encode(),check=True)
assert 'if(Vn==="mi14-services")Kn(1)' in rendered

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
        elif content!=(p.parent/'app.asar.unpacked'/key).read_bytes():raise ValueError('external file differs from installed copy')
        n+=1
    for f in source.rglob('*'):
        if f.is_file() and f!=p:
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
