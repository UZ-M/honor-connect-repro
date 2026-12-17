"""Offline NDEF builder. No device access, default run uses synthetic inputs."""
import hashlib, re, getpass, argparse,os
from pathlib import Path
def encode(address,serial):
    if not re.fullmatch(r'[0-9A-Fa-f]{12}',address) or address.lower() in ('0'*12,'f'*12):
        raise ValueError('Expected verified 12-hex local Bluetooth address')
    if not re.fullmatch(r'[ -~]{15}',serial) or serial!=serial.strip():
        raise ValueError('Only the verified 15-byte serial layout is supported')
    uri=b'\x04www.hihonor.com/global/support/magic_link_welcome/'
    mime=b'application/vnd.huawei.handoff.ndefmsg'
    payload=b'\x00\x64'+bytes.fromhex(address)+hashlib.sha256(serial.encode('ascii')).digest()+bytes.fromhex('00000807')
    record=bytes([0x91,1,len(uri)])+b'U'+uri+bytes([0x52,len(mime),len(payload)])+mime+payload
    if len(record)!=140 or len(payload)!=44:raise ValueError('Unexpected layout')
    return record
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--local',action='store_true',help='Generate private NDEF outside this repository')
    a=p.parse_args()
    if not a.local:
        sample=encode('020000000001','SYNTHETIC000001')
        print('Synthetic self-check:',len(sample),'bytes. Nothing saved.')
    else:
        if os.name!='nt':raise SystemExit('Windows local profile required')
        output=Path(os.environ['LOCALAPPDATA'])/'HonorConnectPrivate'/'local.ndef'
        if output.resolve().is_relative_to(Path(__file__).resolve().parents[4]):
            raise SystemExit('Output must be outside the repository')
        data=encode(getpass.getpass('Bluetooth address, no separators: '),getpass.getpass('BIOS serial: '))
        output.parent.mkdir(exist_ok=True)
        with output.open('xb') as f:f.write(data)
        print('Saved private 140-byte NDEF to %LOCALAPPDATA%/HonorConnectPrivate/local.ndef. No hardware write.')
