#!/usr/bin/env python3
"""Use an exact same-device Android runtime RAM map in the author's U-Boot DTB.
No device operations. Output is for offline inspection, not a flashable image."""
import struct, pathlib, importlib.util, sys
spec=importlib.util.spec_from_file_location('inspect_fdt',pathlib.Path(__file__).with_name('inspect-fdt.py'))
fdt=importlib.util.module_from_spec(spec);spec.loader.exec_module(fdt)
stock,ported,out=map(pathlib.Path,sys.argv[1:])
a=fdt.parse(stock.read_bytes()); original=ported.read_bytes(); b=fdt.parse(original)
assert a['/']['qcom,board-id']==b['/']['qcom,board-id']
assert b['/']['compatible'].split(b'\0')[0]==b'xiaomi,ishtar'
assert a['/']['#address-cells']==b['/']['#address-cells']==b'\0\0\0\2'
assert a['/']['#size-cells']==b['/']['#size-cells']==b'\0\0\0\2'
reg=a['/memory']['reg']
assert len(reg)%16==0
banks=sorted((i,s) for i,s in struct.iter_unpack('>QQ',reg) if s)
assert len(banks)==8 and sum(s for _,s in banks)>15*2**30
assert all(p+s<=q for (p,s),(q,t) in zip(banks,banks[1:]))
newreg=b''.join(struct.pack('>QQ',*t) for t in banks)
assert len(newreg)==len(b['/memory@80000000']['reg'])
assert b['/memory@a0000000']['reg']==struct.pack('>QQ',0xa0000000,0)
# Preserve original byte positions and strings by overwriting same-size reg and marking
# the empty memory node's entire structure block with valid FDT_NOP tokens.
data=bytearray(original); h=struct.unpack_from('>10I',original)
p=h[2]; strings=original[h[3]:h[3]+h[8]]; stack=[]; deleted=updated=0
while p<h[2]+h[9]:
 start=p; tag=struct.unpack_from('>I',original,p)[0];p+=4
 if tag==1:
  e=original.index(0,p);name=original[p:e].decode();p=(e+4)&~3
  stack.append((name,start))
 elif tag==2:
  path='/'.join(x[0] for x in stack);name,node_begin=stack.pop()
  if path=='/memory@a0000000':
   assert (p-node_begin)%4==0
   data[node_begin:p]=struct.pack('>I',4)*((p-node_begin)//4);deleted+=1
 elif tag==3:
  l,o=struct.unpack_from('>II',original,p);p+=8; name=strings[o:strings.index(0,o)].decode()
  path='/'.join(x[0] for x in stack)
  if path=='/memory@80000000' and name=='reg':
   assert l==len(newreg);data[p:p+l]=newreg;updated+=1
  p=(p+l+3)&~3
 elif tag==4: pass
 elif tag==9: break
 else: raise ValueError(tag)
assert deleted==updated==1
q=fdt.parse(bytes(data)); expected={k:dict(v) for k,v in b.items() if k!='/memory@a0000000'}
expected['/memory@80000000']['reg']=newreg
assert q==expected
assert q['/chosen/framebuffer@b8000000'].get('status',b'okay\0') in (b'okay\0',b'ok\0')
out.write_bytes(data)
print('Verified exact 16GB RAM map, no other tree properties changed; removed zero-size placeholder.')
