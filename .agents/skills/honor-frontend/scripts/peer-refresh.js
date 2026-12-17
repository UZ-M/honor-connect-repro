/* A peer event is a hint, not an authoritative list. Reconcile known
 * devices and empty notifications via the full-list API as well. */
function makePeerRefresh(query) {
  let timer, last = -Infinity, version = 0, running = false, enabled = true;
  const reconcile = Symbol("membership");
  const known = new Set(), pending = new Map();
  const parse = data => {
    try { return typeof data === "string" ? JSON.parse(data) : data; }
    catch { return null; }
  };
  function cancel() {
    if (timer !== undefined) clearTimeout(timer);
    timer = undefined;
  }
  function schedule() {
    if (!enabled || running || timer !== undefined || !pending.size) return;
    timer = setTimeout(run, Math.max(1500, last + 5000 - Date.now()));
  }
  async function run() {
    timer = undefined;
    if (!enabled || running || !pending.size) return;
    running = true;
    last = Date.now();
    const batch = [...pending.keys()];
    for (const id of batch) pending.set(id,pending.get(id)+1);
    const before = version;
    let timeout;
    try {
      const request = query();
      await Promise.race([request, new Promise(resolve => {
        timeout = setTimeout(() => {
          if (version === before+1) ++version;
          resolve();
        }, 8000);
      })]);
    } catch { /* one bounded retry, no payload logging */ }
    finally {
      clearTimeout(timeout);
      running = false;
      for (const id of batch) if (pending.get(id)>=2) pending.delete(id);
      schedule();
    }
  }
  return {
    begin() {return ++version;},
    current(token) {return enabled && token===version;},
    account(active) {
      if(active && enabled)return;
      enabled=active; ++version; cancel(); known.clear(); pending.clear();
    },
    list(raw) {
      const list=parse(raw);
      if (!Array.isArray(list) || !list.every(x=>x && typeof x.id==='string' && x.id.trim())) return false;
      ++version;
      known.clear();
      pending.delete(reconcile);
      for (const item of list) if (item && typeof item.id==='string') {
        known.add(item.id);pending.delete(item.id);
      }
      if (!pending.size) cancel();
      return true;
    },
    peer(raw) {
      if (!enabled) return;
      const data=parse(raw);
      const items=Array.isArray(data)?data:[data];
      if (!items.length && !known.size && !running) return;
      if (!items.every(x=>typeof x?.id==='string' && x.id.trim() && x.id.length<=512)) return;
      // Changes while a query is outstanding need another pass.
      if (running) ++version;
      if ((known.size || running) && !pending.has(reconcile)) pending.set(reconcile,0);
      for (const {id} of items) {
        if (!known.has(id) && !pending.has(id) && pending.size<64) pending.set(id,0);
      }
      schedule();
    }
  };
}
