"""Fit the thatch pitch, wood grain and attached tidal growth on the imported fishing pier."""
import json
import struct
import numpy as np
from build_harbor_reef import MODELS, Geometry, SHELL, WEED, export_mesh, normalized

PIER=MODELS/"harbor_fishing_pier.glb"


def linked_parts(count,faces):
    roots=list(range(count))
    def root(i):
        while i!=roots[i]:
            roots[i]=roots[roots[i]]
            i=roots[i]
        return i
    for a,b,c in faces:
        first=root(a)
        roots[root(b)]=roots[root(c)]=first
    result={}
    for i in range(count):
        result.setdefault(root(i),[]).append(i)
    return result.values()


def timber_uv(points,faces,uv):
    # Run the grain along each brace, each post and each beam, including inclined members.
    for ids in linked_parts(len(points),faces):
        xyz=points[ids].astype(float)
        center=xyz.mean(0)
        p=xyz-center
        _,axes=np.linalg.eigh(p.T@p)
        axis=axes[:,-1];cross=axes[:,1];radial=axes[:,0]
        if axis[np.argmax(abs(axis))]<0:axis=-axis
        uv[ids,0]=(p@axis)*.71+center[0]*1.37+center[2]*.92
        uv[ids,1]=(p@cross)*2.70+(p@radial)*.89+center[1]*1.07+center[0]*.49


def marine_growth(piles):
    rng=np.random.default_rng(88329);m=Geometry()
    for lower,upper in piles.reshape(-1,2,13,3):
        low=lower[:-1].mean(0);high=upper[:-1].mean(0)
        for _ in range(rng.integers(4,8)):
            az=rng.uniform(0,2*np.pi)
            y=rng.uniform(-.27,.095)
            for _ in range(rng.integers(5,10)):
                theta=az+rng.normal(0,.31)
                h=y+rng.normal(0,.022)
                relative=(h-low[1])/(high[1]-low[1])
                center=low+(high-low)*relative
                normal=np.array([np.cos(theta),0.,np.sin(theta)])
                # Upper piles have slightly thicker timbers than their driven lower sections.
                p=center+normal*(.057 if h>.04 else .052)
                radius=rng.uniform(.0035,.009)
                ring=np.arange(7)*2*np.pi/6
                side=np.cross(normal,[0,1,0])
                ribs=side*np.cos(ring[:,None])+np.sin(ring[:,None])*[0,1,0]
                shell=np.asarray([p+radius*(ribs*w+normal*h)
                                  for w,h in [(1.,-.13),(.81,.35),(.48,.69),(.28,.49)]])
                m.grid(SHELL,shell,shell[:,:,[0,2]],tint=rng.uniform(.66,.98))
            if rng.random()<.64:
                n=np.array([np.cos(az),0.,np.sin(az)]);side=np.cross(n,[0,1,0])
                t=np.linspace(0,1,8)[:,None];length=rng.uniform(.05,.14)
                c=low+(high-low)*((y-low[1])/(high[1]-low[1]))+n*.054
                spine=c+[0,-length,0]*t+side*.014*np.sin(4*t)+n*(.009+.018*np.sin(np.pi*t))
                width=.005*np.sin(np.pi*t)**.6+.0007
                leaf=np.stack([spine-width*side,spine+.0012*n,spine+width*side],1)
                m.grid(WEED,leaf,leaf[:,:,[0,2]])
    export_mesh(MODELS/"harbor_pile_growth.glb",m,{SHELL:([.34,.31,.235],None,.66,None),
                WEED:([.108,.133,.056],None,.39,None)})


def finish():
    raw=PIER.read_bytes();n=struct.unpack_from("<I",raw,12)[0]
    doc=json.loads(raw[20:20+n]);blob=bytearray(raw[28+n:])
    def data(accessor):
        a=doc["accessors"][accessor];v=doc["bufferViews"][a["bufferView"]]
        width={"SCALAR":1,"VEC2":2,"VEC3":3}[a["type"]]
        dtype={5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]]
        return np.frombuffer(blob,dtype,count=a["count"]*width,offset=v.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,width)
    finished=doc.get("extras",{}).get("saltworkGrain",False)
    for prim in doc["meshes"][0]["primitives"]:
        name=doc["materials"][prim["material"]]["name"];attrs=prim["attributes"]
        p=data(attrs["POSITION"])
        if name=="Wet pilings":marine_growth(p)
        if finished:continue
        # Keep the counter, gear, deck and working headroom, and reduce excess ridge height.
        mask=p[:,1]>1.58
        p[mask,1]=1.58+(p[mask,1]-1.58)*.66
        norm=data(attrs["NORMAL"]);norm[mask,1]/=.66;norm[mask]=normalized(norm[mask])
        a=doc["accessors"][attrs["POSITION"]];a.update(min=p.min(0).tolist(),max=p.max(0).tolist())
        if name in ["Wet pilings","Pier timber","Salted boards"]:
            timber_uv(p,data(prim["indices"]).reshape(-1,3),data(attrs["TEXCOORD_0"]))
    if finished:return
    doc.setdefault("extras",{})["saltworkGrain"]=True
    header=json.dumps(doc,separators=(",",":")).encode();header+=b" "*(-len(header)%4)
    out=PIER.with_suffix(".glb.tmp")
    out.write_bytes(b"glTF"+struct.pack("<II",2,28+len(header)+len(blob))+struct.pack("<I4s",len(header),b"JSON")+header+struct.pack("<I4s",len(blob),b"BIN\0")+blob)
    out.replace(PIER)


if __name__=="__main__":finish()
