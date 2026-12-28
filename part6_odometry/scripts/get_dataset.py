# Pull only V1_01_easy.bag out of ETH's 6 GB vicon_room1.zip using HTTP ranges, resume-safe, CRC checked.
import struct,subprocess,sys,os,zlib
from concurrent.futures import ThreadPoolExecutor
U="https://www.research-collection.ethz.ch/server/api/core/bitstreams/02ecda9a-298f-498b-970c-b7c44334d880/content"
out=sys.argv[1]; os.makedirs(out+"/parts",exist_ok=True)
def rng(a,b): return subprocess.run(["curl","-sfL","--retry","5","-r",f"{a}-{b}",U],capture_output=True,check=True).stdout
T=6042263426; tail=rng(T-65536,T-1); i=0; hit=None
while (i:=tail.find(b"PK\x01\x02",i))>=0:
    f=struct.unpack("<IHHHHHHIIIHHHHHII",tail[i:i+46]); name=tail[i+46:i+46+f[10]].decode()
    if name.endswith("V1_01_easy.bag"):
        off=f[16]; ex=tail[i+46+f[10]:i+46+f[10]+f[11]]
        if off==0xffffffff: off=struct.unpack("<Q",ex[4:12])[0]
        hit=(f[4],f[7],f[8],f[9],off)
    i+=46
meth,crc,cs,us,off=hit; h=rng(off,off+29); assert h[:4]==b"PK\x03\x04"
start=off+30+sum(struct.unpack("<HH",h[26:30])); print("method",meth,"start",start,"size",cs,flush=True)
C=32<<20; parts=[(k,start+k*C,min(start+cs,start+(k+1)*C)-1) for k in range((cs+C-1)//C)]
def get(p):
    k,a,b=p; fn=f"{out}/parts/{k:03d}"
    for _ in range(6):
        if os.path.exists(fn) and os.path.getsize(fn)==b-a+1: return
        subprocess.run(["curl","-sfL","--retry","3","--speed-limit","2000","--speed-time","30","-r",f"{a}-{b}","-o",fn,U])
    raise SystemExit(f"part {k} failed")
with ThreadPoolExecutor(6) as e: list(e.map(get,parts))
d=zlib.decompressobj(-15); c=n=0
with open(out+"/V1_01_easy.bag","wb") as w:
    for k,_,_ in parts:
        x=d.decompress(open(f"{out}/parts/{k:03d}","rb").read()); w.write(x); c=zlib.crc32(x,c); n+=len(x)
    x=d.flush(); w.write(x); c=zlib.crc32(x,c); n+=len(x)
assert (c,n)==(crc,us),"CRC/size mismatch"; print("OK",n,"bytes, CRC verified")
