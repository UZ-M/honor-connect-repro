import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const code=readFileSync(new URL('../.agents/skills/honor-frontend/scripts/first-paint.js',import.meta.url),'utf8');
async function replay({cards=80,mode='normal'}={}) {
  let time=0,next=1,shows=[],alpha=[],queue=new Map();
  const clock={
    Date:{now:()=>time},
    setTimeout(fn,ms){queue.set(++next,{fn,at:time+ms});return next},
    clearTimeout(id){queue.delete(id)}
  };
  const win={
    isDestroyed:()=>mode==='destroyed',
    isMinimized:()=>mode==='minimized',
    isVisible:()=>mode==='visible',
    show:()=>shows.push(time),
    setOpacity:v=>alpha.push(v),
    webContents:{executeJavaScriptInIsolatedWorld(id,[script]){
      assert.equal(id,1001);
      if(mode==='timeout') return new Promise(()=>{});
      if(mode==='failure') throw new Error('unavailable');
      return vm.runInNewContext(script.code,{document:{querySelector(sel){
        const nav=sel.includes('.appName');
        if(!nav && time<cards)return null;
        return {getBoundingClientRect:()=>({width:nav&&time<40?0:20,height:20})};
      }}});
    }}
  };
  const start=vm.runInNewContext(code+'\nrevealWorkspace',clock);
  start(win);
  for(let count=0;count<150;count++){
    await new Promise(resolve=>setImmediate(resolve));
    if(!queue.size)break;
    const [id,job]=[...queue].sort((a,b)=>a[1].at-b[1].at)[0];
    queue.delete(id);time=job.at;job.fn();
  }
  assert.equal(queue.size,0);
  if(shows.length){
    assert.equal(alpha[0],0);assert.equal(alpha.at(-1),1);
    assert.ok(alpha.every((v,i)=>v>=0&&v<=1&&(!i||v>=alpha[i-1])));
  }
  return shows;
}
assert.deepEqual(await replay(),[160]);
assert.deepEqual(await replay({cards:0}),[120]);
assert.deepEqual(await replay({cards:Infinity}),[1850]);
for(const mode of ['timeout','failure'])assert.deepEqual(await replay({mode}),[1850]);
for(const mode of ['destroyed','minimized','visible'])assert.deepEqual(await replay({mode}),[]);
console.log('PASS main-window layout, delayed cards, fallback, fade and window lifecycle');
const install=vm.runInNewContext(readFileSync(new URL('../.agents/skills/honor-frontend/scripts/warm-window.js',import.meta.url),'utf8')+'\ninstallWarmWindow');
for (const mode of ['normal','shutdown','quit','hidden','inactive','minimized','loading','crashed','destroyed','throw','noop']){
  let visible=mode!=='hidden', quitting=mode==='quit', calls=0;
  const events={};
  const win={on:(k,v)=>events[k]=v,isVisible:()=>visible,isFocused:()=>mode!=='inactive',
    isMinimized:()=>mode==='minimized',isDestroyed:()=>mode==='destroyed',
    webContents:{isLoadingMainFrame:()=>mode==='loading',isCrashed:()=>mode==='crashed'},
    hide(){
      calls++;
      if(mode==='throw')throw Error('hide failed');
      if(mode!=='noop')visible=false;
    },
    show(){visible=true}
  };
  const park=install(win,()=>quitting);
  if(mode==='shutdown')events['query-session-end']();
  if(mode==='normal'){
    for(let i=0;i<20;i++){
      assert.equal(park(),true);
      assert.equal(visible,false);
      assert.equal(park(),false);
      win.show();
    }
    quitting=true;
    assert.equal(park(),false);
    assert.equal(calls,20);
  }else{
    assert.equal(park(),false,mode);
    assert.equal(calls,['throw','noop'].includes(mode)?1:0,mode);
  }
}
console.log('PASS hide/show x20, hidden close, failed hide and quit/session exceptions');
