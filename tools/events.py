"""Show only allowlisted event classes. Run immediately after the test."""
from datetime import datetime,timedelta
from pathlib import Path
import argparse,re,os
p=argparse.ArgumentParser()
p.add_argument('--minutes',type=int,choices=range(1,61),default=5,metavar='1..60')
args=p.parse_args()
root=Path(os.environ.get('ProgramData','C:/ProgramData'))/'Comms/PCManager/log/usr'
now=datetime.now()
since=(now-timedelta(minutes=args.minutes)).strftime('%Y-%m-%d %H:%M:%S')
events=set()
for name,pat in {
 'ControlCenterUI':r'Unsupported message type: peerDeviceInfo|useDeviceData peerDeviceInfo = \[\]',
 'ControlCenterNapi':r'GetDeviceListWithExtra size = \d{1,3}\b|onlineStatus = [012]\b|SendIpcMsg fail'
}.items():
 try:
  with (root/(name+'.log')).open(encoding='utf-8',errors='ignore') as f:
   for line in f:
    if not since<=line[:19]<=now.strftime('%Y-%m-%d %H:%M:%S'):continue
    if not re.match(r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d[.,]\d{3}',line):continue
    m=re.search(pat,line)
    if m:events.add((line[:23],name,m[0]))
 except OSError:print(name,'unavailable')
for event in sorted(events)[-80:]:print(*event)
if not events:print('No matching events. Device count unknown.')
