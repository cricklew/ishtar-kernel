import struct, pathlib, sys
def parse(blob):
 h=struct.unpack_from('>10I',blob); assert h[0]==0xd00dfeed and h[1]<=len(blob)
 _,_,off,strings,_,_,_,_,szstr,szstruct=h
 s=blob[strings:strings+szstr]; nodes={}; stack=[]; p=off
 while p<off+szstruct:
  tag=struct.unpack_from('>I',blob,p)[0]; p+=4
  if tag==1:
   end=blob.index(0,p); name=blob[p:end].decode(errors='replace'); p=(end+4)&~3
   stack.append(name); nodes['/'.join(stack) or '/']={}
  elif tag==2: stack.pop()
  elif tag==3:
   l,o=struct.unpack_from('>2I',blob,p); p+=8; end=s.index(0,o); name=s[o:end].decode(); nodes['/'.join(stack) or '/'][name]=blob[p:p+l]; p=(p+l+3)&~3
  elif tag==4: pass
  elif tag==9: break
  else: raise ValueError(tag)
 return nodes
def words(b): return [hex(v) for v in struct.unpack('>'+str(len(b)//4)+'I',b)] if len(b)%4==0 else []
def show(path):
 n=parse(pathlib.Path(path).read_bytes()); print(path)
 for k in ('model','compatible','qcom,msm-id','qcom,board-id','#address-cells','#size-cells'):
  v=n.get('/',{}).get(k,b''); print(k, v.rstrip(b'\0').decode(errors='replace') if k in ('model','compatible') else words(v))
 for name,props in n.items():
  if name.startswith('/memory') and name.count('/')==1: print(name,words(props.get('reg',b'')))
  if name.startswith('/chosen/framebuffer') or name.startswith('/reserved-memory/splash') or name.startswith('/reserved-memory/cont_splash'):
   print(name, {k:words(v) if k in ('reg','width','height','stride') else v.rstrip(b'\0').decode(errors='replace') for k,v in props.items() if k in ('reg','width','height','stride','status','format')})
if __name__=='__main__':
 for p in sys.argv[1:]: show(p)
