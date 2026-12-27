from pathlib import Path
import struct,json,hashlib
HERE=Path(__file__).resolve().parent
W=HERE.parents[1]/'calibration'
buf=next((W/'HW303_1812'/'Reference').glob('*.bin')).read_bytes()
assert hashlib.sha256(buf).hexdigest()=='7b8161b0187d2e5478d73c1e828f3677dce9b3cd03c3bd4e0851fe7d98b1f983'
items={'rpm':(0x4a622,24),'map':(0x4a6c2,12),'load':(0x4a5fa,12),'air':(0x4a702,16),'water':(0x4a732,16),'fill':(0x497e2,288),'slope':(0x49a22,288),'iat':(0x49c62,16),'ect':(0x49c82,192),'spark':(0x4440c,288),'fuel':(0x46ba0,288),'coeff':(0x497a0,6),'obd':(0x4940a,1)}
data={k:struct.unpack_from('<%d%s'%(n,'h'if k=='spark'else 'H'),buf,off) for k,(off,n) in items.items()}
assert data['coeff']==(1060,8897,80,45,310,4) and data['obd']==(1712,)
if __name__=='__main__':
 html=(HERE/'template.html').read_text().replace('/*DATA*/',json.dumps(data,separators=(',',':'))).replace('/*MODEL*/',(HERE/'calc.js').read_text())
 (HERE.parent/'59F_HW303_Load.html').write_text(html,encoding='utf-8')
