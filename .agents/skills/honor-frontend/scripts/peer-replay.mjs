import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const code=JSON.parse(fs.readFileSync(0,'utf8'));
const phone={id:'phone',supportServices:['cast'],potentialServices:['share']};
const pad={id:'pad',supportServices:['extend'],potentialServices:[]};
function make(mode='patched'){
  let time=0,count=0,serial=0;
  const tasks=new Map(),answers=[],errors=[],state={peerDeviceInfo:[]};
  const ctx=vm.createContext({
    window:{bridgeApi:{invoke(type){assert.equal(type,'full');count++;return answers.shift()??'[]'}}},
    Date:{now:()=>time},setTimeout(fn,delay){tasks.set(++serial,{fn,when:time+delay});return serial},
    clearTimeout(id){tasks.delete(id)},
    Logger$1$2:{info(){},error(x){errors.push(x)}},
    MessageDefine$1:{MSG_GET_DEVICE_LIST_WITH_EXTRA:'full'},
    SubscribeMessageDefine$1:{SUBSCRIBE_MSG_PEER_DEVICE_INFO:'peerDeviceInfo',
      SUBSCRIBE_MSG_PEER_DEVICE_WITH_EXTRA_INFO:'peerDeviceWithExtraInfo'},
    AccountStatus:{LOGIN_SUCCESS:1,OFF_LINE:2},setLogin:()=>null,setAccountHeadPic:()=>null,
    store$4:{dispatch(action){if(action)ctx.reducer(state,action)}},
    setPeerDeviceInfo:payload=>({payload}),mergeArray:a=>[...new Set(a)],
    convertData:x=>typeof x==='string'?JSON.parse(x):x,_assign3:Object.assign,
  });
  vm.runInContext(code.helpers+';var reducer='+code.reducer+';'+code[mode]+';var mgr=new MessageManager$1();',ctx,{timeout:1000});
  const tick=()=>new Promise(r=>setImmediate(r));
  return {mgr:ctx.mgr,state,answers,errors,get count(){return count},
    ids:()=>Array.from(state.peerDeviceInfo,x=>x.id),
    send(data,msgType='peerDeviceInfo'){ctx.mgr.receiveMessage(null,JSON.stringify({msgType,data:JSON.stringify(data)}))},
    async advance(to){
      await tick();
      for(let i=0;i<50;i++){
        const next=[...tasks].sort((a,b)=>a[1].when-b[1].when)[0];
        if(!next||next[1].when>to){time=to;return}
        tasks.delete(next[0]);time=next[1].when;next[1].fn();await tick();
      }
      throw Error('unbounded timer loop');
    }
  }
}
for(const mode of ['original','patched']){
  const a=make(mode);
  for(let i=0;i<4;i++)await a.mgr.getDeviceListWithExtra();
  a.send([]);a.send([]);await a.advance(8000);
  assert.equal(a.count,4);
  a.answers.push(JSON.stringify([phone,pad]));
  for(let i=0;i<500;i++)a.send({id:'phone'});
  await a.advance(9499);assert.equal(a.count,4);
  await a.advance(9500);
  if(mode==='original'){assert.equal(a.count,4);assert.deepEqual(a.ids(),[]);assert(a.errors.length)}
  else{
    assert.equal(a.count,5);assert.deepEqual(a.ids(),['phone','pad']);
    assert.deepEqual(Array.from(a.state.supportServices.phone),['cast','share']);
    a.answers.push(JSON.stringify([phone,pad]));a.send({id:'pad'});await a.advance(60000);assert.equal(a.count,6);assert.equal(a.errors.length,0);
  }
  console.log(mode,a.count,a.ids());
}
{
 const a=make();a.send({id:'phone'});a.send([phone],'peerDeviceWithExtraInfo');
 await a.advance(30000);assert.equal(a.count,0);assert.deepEqual(a.ids(),['phone']);
}
{
 const a=make();a.send({id:'phone'});await a.advance(60000);assert.equal(a.count,2);
 a.send({id:'pad'});a.answers.push(JSON.stringify([pad]));await a.advance(62000);assert.deepEqual(a.ids(),['pad']);
}
{
 let finish;const a=make();a.answers.push(new Promise(r=>finish=r));a.send({id:'phone'});
 await a.advance(2000);a.mgr.onRecvAccountStatus('3');finish(JSON.stringify([phone]));
 await a.advance(20000);assert.deepEqual(a.ids(),[]);assert.equal(a.count,1);
}
{
 let finish;const a=make();a.answers.push(new Promise(r=>finish=r),JSON.stringify([pad]));
 a.send({id:'pad'});await a.advance(12000);finish(JSON.stringify([phone]));
 await a.advance(20000);assert.deepEqual(a.ids(),['pad']);assert.equal(a.count,2);
}
{
 const a=make();a.answers.push(Promise.resolve('[]'));a.send(null);a.send({});a.send({id:''});
 await a.advance(30000);assert.equal(a.count,0)
}
console.log('PASS v3 original handler + original reducer, mock bridge, delayed peer, burst, push, bounded retry, logout, timeout, malformed events');
{
 const a=make();let done;
 a.answers.push(new Promise(r=>done=r));
 const req=a.mgr.getDeviceListWithExtra();
 a.mgr.updateAccountHeadPic=()=>{};
 a.mgr.onRecvAccountInfo(JSON.stringify({status:0,method:'getUserId',accStatus:1}));
 done(JSON.stringify([phone]));await req;
 assert.deepEqual(a.ids(),['phone']);
}
{
 const a=make();let done;
 a.answers.push(new Promise(r=>done=r));a.send({id:'phone'});await a.advance(1600);
 a.send([phone,pad],'peerDeviceWithExtraInfo');done('[]');await a.advance(60000);
 assert.deepEqual(a.ids(),['phone','pad']);assert.equal(a.count,1);
}
{
 const a=make();a.send([phone],'peerDeviceWithExtraInfo');a.send({id:'pad'});
 a.answers.push('{"error":"busy"}','[null]');await a.advance(60000);
 assert.deepEqual(a.ids(),['phone']);assert.equal(a.count,2);
}
console.log('PASS initial account, newer push wins, invalid bridge response preserves cards');

for(const event of [{id:'phone',onlineStatus:2},[pad],[]]){
 const a=make();a.send([phone,pad],'peerDeviceWithExtraInfo');
 a.answers.push(JSON.stringify([pad]));
 for(let i=0;i<500;i++)a.send(event);
 await a.advance(1499);assert.deepEqual(a.ids(),['phone','pad']);
 await a.advance(1500);assert.deepEqual(a.ids(),['pad']);assert.equal(a.count,1);
 a.answers.push(JSON.stringify([phone,pad]));a.send({id:'phone'});
 await a.advance(60000);assert.deepEqual(a.ids(),['phone','pad']);assert.equal(a.count,2);
}
{
 const a=make(); let finish;
 a.send([phone,pad],'peerDeviceWithExtraInfo');
 a.answers.push(new Promise(r=>finish=r),JSON.stringify([phone,pad]));
 a.send([pad]);await a.advance(1600);a.send([phone,pad]);
 finish(JSON.stringify([pad]));await a.advance(20000);
 assert.deepEqual(a.ids(),['phone','pad']);assert.equal(a.count,2);
}
console.log('PASS offline known ID / shorter list / empty hint / reconnect during query');

{
 const a=make();a.send([phone,pad],'peerDeviceWithExtraInfo');
 a.send([pad]);let first,second;
 a.answers.push(new Promise(r=>first=r),new Promise(r=>second=r));
 await a.advance(1600);a.send([pad]);first('[]');
 await a.advance(6600);a.send([pad]);second('[]');
 await a.advance(60000);assert.equal(a.count,2);assert.deepEqual(a.ids(),['phone','pad']);
}
console.log('PASS bounded overlapping peer hints');
