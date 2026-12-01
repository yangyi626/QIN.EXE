"""Build the fractured foreshore and fit the fishing pier's pile toes. Requires NumPy and Pillow."""
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image
from gltf_mesh import Geometry, export_mesh, normalized

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models"
STEP=.048
ORIGIN=np.array([3.6,-3.7])
STONE="Reef slate"
SHELL="Limpets and barnacles"
WEED="Tide wrack"
MATERIALS={
    STONE:([.68,.68,.68],"environment/harbor_basalt.jpg",.77,"environment/harbor_basalt_n.jpg"),
    SHELL:([.56,.52,.44],None,.72,None),
    WEED:([.118,.135,.062],None,.42,None),
}


def field():
    # The survey ends at the original camera frustum. Carry its high landward edge
    # down to the seabed; the seaward edge and the approach to the berth stay surveyed.
    source=np.asarray(Image.open(Path(__file__).with_name("harbor_reef_survey.png")),dtype=float)
    base=np.where(source>0,source/32000.-1.,-1.95)
    expanded=base.copy()
    for i in range(26):
        directions=[np.roll(expanded,1,axis=0),np.roll(expanded,1,axis=1)]
        expanded=np.maximum(expanded,np.maximum(*directions)-(.029+.00085*i))
        expanded[0]=base[0];expanded[:,0]=base[:,0]
    rows,cols=np.indices(base.shape)
    x,z=ORIGIN[0]+cols*STEP,ORIGIN[1]+rows*STEP
    bank=np.clip((z-(10.5-.48*x))/.7,0,1)
    return np.maximum(base,np.minimum(expanded,base+(expanded-base)*bank))


def height(chart,xz):
    coord=np.clip((xz-ORIGIN)/STEP,0,np.array(chart.shape)[::-1]-1.001)
    ix,iz=coord.astype(int).T
    fx,fz=(coord-coord.astype(int)).T
    return (1-fz)*((1-fx)*chart[iz,ix]+fx*chart[iz,ix+1])+fz*((1-fx)*chart[iz+1,ix]+fx*chart[iz+1,ix+1])


def fractured(x,z):
    # The two head-on shelves and the lee-side spur are exposed jointed beds.
    reach=np.maximum(np.exp(-((x-10.2)/3.9)**4-((z-3.72)/2.5)**4),
                     np.exp(-((x-14.38)/2.10)**4-((z-.97)/2.4)**4))
    return np.clip((reach-.16)/.69,0,1)


def clip(poly,normal,limit):
    out=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        da=np.dot(a,normal)-limit;db=np.dot(b,normal)-limit
        if da<=0:out.append(a)
        if (da<0)!=(db<0):out.append(a+(b-a)*da/(da-db))
    return np.array(out)


def barnacle(mesh,p,normal,r,rng):
    helper=[0,1,0] if abs(normal[1])<.9 else [1,0,0]
    a=normalized(np.cross(helper,normal));b=np.cross(normal,a)
    angles=np.linspace(0,np.pi*2,10)
    rim=np.cos(angles)[:,None]*a+np.sin(angles)[:,None]*b
    rib=rng.uniform(.88,1.12,len(angles));rib[-1]=rib[0]
    rows=[]
    for wide,h in [(1.,-.09),(.88,.24),(.53,.78),(.30,.68),(.27,.37)]:
        rows.append(p+r*(rim*wide*rib[:,None]+h*normal))
    grid=np.asarray(rows)
    mesh.grid(SHELL,grid,grid[:,:,[0,2]],tint=rng.uniform(.62,1.01))
    mesh.face(SHELL,grid[-1,:-1],normal,tint=.19)


def tide_life(mesh,p,normal,rng):
    along=normalized(np.cross([0,1,0],normal))
    if np.linalg.norm(along)<.5:return
    down=normalized(np.cross(along,normal))
    for _ in range(rng.integers(4,11)):
        origin=p+along*rng.normal(0,.035)+down*rng.normal(0,.021)
        barnacle(mesh,origin,normal,rng.uniform(.006,.020),rng)
    if rng.random()<.48:
        for _ in range(rng.integers(3,7)):
            t=np.linspace(0,1,10)
            length=rng.uniform(.063,.16)
            path=p+(down[None,:]*length+along*rng.uniform(-.055,.055))*t[:,None]
            path+=normal*(.003+.012*np.sin(np.pi*t))[:,None]
            width=.008*np.sin(np.pi*t)**.65+.001
            atlas=np.stack([path-along*width[:,None],path+normal*.0017,path+along*width[:,None]],1)
            mesh.grid(WEED,atlas,atlas[:,:,[0,2]],tint=rng.uniform(.65,1.15))


def jointed_beds(mesh,chart):
    rng=np.random.default_rng(38139)
    ang=-.44
    basis=np.array([[np.cos(ang),-np.sin(ang)],[np.sin(ang),np.cos(ang)]])@np.diag([.94,.51])
    seeds={(i,j):np.array([i,j])+rng.uniform(-.35,.35,2) for i in range(-12,13) for j in range(-18,19)}
    for (i,j),seed in seeds.items():
        center=seed@basis.T+[10.4,3.7]
        weight=fractured(*center)
        y=height(chart,center[None])[0]
        if weight<.20 or y<-.39 or not (4.2<center[0]<16.5 and -1.7<center[1]<8.4):continue
        poly=np.array([[-2.,-2],[2,-2],[2,2],[-2,2]])
        for di in range(-2,3):
            for dj in range(-2,3):
                if (di,dj)==(0,0) or (i+di,j+dj) not in seeds:continue
                delta=seeds[i+di,j+dj]-seed
                poly=clip(poly,delta,delta@delta*.5)
        # Seaward beds break into shorter toes. A few joints stay open as small gutters.
        if rng.random()<.06:continue
        span=(poly@basis.T)*rng.uniform(.85,.97)
        top=y+.048*weight+rng.uniform(-.018,.072)
        local=height(chart,center+span)
        plane=np.clip((local-y)*.48,-.18,.17)+span[:,0]*.045+span[:,1]*.090
        exposed=np.clip(plane+top,-.65,.62)
        bottom=min(exposed.min()-.23,y-.34)
        outer=[]
        for scale,ys,offset in [(.76,np.full(len(span),bottom),-.035),(.83,exposed-.212,-.028),
                                (.96,exposed-.116,-.010),(1.,exposed-.034,.0),(.93,exposed,.0)]:
            xz=center+span*scale+[offset,offset*.2]
            outer.append(np.stack([xz[:,0],ys,xz[:,1]],-1))
        for band,(low,high) in enumerate(zip(outer,outer[1:])):
            for k in range(len(poly)):
                j2=(k+1)%len(poly)
                quad=np.array([low[k],low[j2],high[j2],high[k]])
                out=normalized(np.cross(high[k]-low[k],low[j2]-low[k]))
                if np.dot(out,quad.mean(0)-[center[0],quad[:,1].mean(),center[1]])<0:out=-out
                mesh.face(STONE,quad,out,tint=[.57,.73,.88,.94][band]*rng.uniform(.91,1.04))
                p=quad.mean(0)
                if band in [1,2] and -.21<p[1]<.11 and rng.random()<.25:tide_life(mesh,p,out,rng)
        crown=outer[-1]
        mid=np.array([center[0],top+.019,center[1]])
        for k in range(len(poly)):
            mesh.face(STONE,[crown[k],crown[(k+1)%len(poly)],mid],[0,1,0],tint=.98)
        mesh.face(STONE,outer[0],[0,-1,0],tint=.65)


def wash_platform(mesh):
    # Two fractured steps extend from the rock toe into the inlet. The deeper lane
    # to the harbour's south-west stays clear for the arriving flagship.
    rng=np.random.default_rng(9353)
    for x,z,rx,rz,y,angle in [(10.20,1.30,.65,.23,-.183,-.39),
            (9.67,1.37,.48,.22,-.222,-.49),(9.39,1.23,.35,.17,-.27,-.34),
            (9.78,.99,.38,.14,-.158,-.45),(10.15,.85,.25,.15,-.194,-.68),
            (9.53,.92,.25,.12,-.202,-.61),(9.26,1.76,.29,.11,-.315,-.51),
            (10.48,1.64,.36,.16,-.22,-.48)]:
        t=np.arange(13)*2*np.pi/13
        r=rng.uniform(.84,1.13,len(t))
        local=np.stack((rx*r*np.cos(t),rz*r*np.sin(t)),axis=-1)
        turn=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
        span=local@turn.T
        top=y+.068*local[:,0]+rng.uniform(-.013,.011,len(t))
        rings=[]
        for scale,dy in [(.82,-.55),(1.,-.08),(.97,-.022),(.86,0.)]:
            edge=span*scale+[x,z]
            rings.append(np.stack([edge[:,0],top+dy,edge[:,1]],axis=-1))
        for k in range(len(t)):
            ne=(k+1)%len(t)
            outward=np.array([span[k,0],0,span[k,1]])
            for a,b in zip(rings,rings[1:]):
                mesh.face(STONE,[a[k],a[ne],b[ne],b[k]],outward,tint=[.84,.92,.73])
            mesh.face(STONE,[rings[-1][k],rings[-1][ne],[x,y+.017,z]],[0,1,0],tint=[.94,1.,.80])
        mesh.face(STONE,rings[0],[0,-1,0])


def build_reef():
    chart=field();mesh=Geometry()
    iz,ix=np.indices(chart.shape);x=ORIGIN[0]+ix*STEP;z=ORIGIN[1]+iz*STEP
    floor=chart-fractured(x,z)*.20
    grid=np.stack([x,floor,z],-1)
    k=np.arange(floor.size).reshape(floor.shape)[:-1,:-1]
    stride=floor.shape[1]
    faces=np.stack([k,k+stride,k+1,k+1,k+stride,k+stride+1],-1).reshape(-1,3)
    faces=faces[floor.ravel()[faces].max(1)>-.68]
    used,remap=np.unique(faces,return_inverse=True)
    p=grid.reshape(-1,3)[used]
    mesh.add(STONE,p,remap.reshape(-1,3),p[:,[0,2]])
    wash_platform(mesh)
    jointed_beds(mesh,chart)
    export_mesh(MODELS/"harbor_tide_reef.glb",mesh,MATERIALS)


def foam_cells():
    """A periodic Voronoi film, with large draining holes and small residual bubbles."""
    rng=np.random.default_rng(1445)
    v,u=np.mgrid[:512,:512]/512.
    a,b=2*np.pi*u,2*np.pi*v
    warped_u=u+.015*np.sin(3*b+np.sin(2*a))+.009*np.cos(5*a-4*b)
    warped_v=v+.016*np.cos(2*a-b)+.006*np.sin(6*b+4*a)
    channels=[]
    for scale in [9,23]:
        xx,zz=warped_u*scale,warped_v*scale
        ix,iz=np.floor(xx).astype(int),np.floor(zz).astype(int)
        seeds=rng.uniform(.08,.92,(scale,scale,2))
        first=np.full_like(u,10.);second=first.copy()
        for dz in [-2,-1,0,1,2]:
            for dx in [-2,-1,0,1,2]:
                cell=seeds[(iz+dz)%scale,(ix+dx)%scale]
                d=(ix+dx+cell[:,:,0]-xx)**2+(iz+dz+cell[:,:,1]-zz)**2
                second=np.minimum(second,np.maximum(first,d))
                first=np.minimum(first,d)
        channels.append(np.clip((np.sqrt(second)-np.sqrt(first))*1.9,0,1))
    field=.50+.23*np.sin(2*a+b+.8*np.cos(3*b))+.17*np.cos(a-3*b)+.09*np.sin(5*a+4*b)
    Image.fromarray(np.uint8(np.clip(np.stack([*channels,field],-1),0,1)*255)).save(MODELS/"environment/harbor_foam_cells.png")


def extend_piles():
    path=MODELS/"harbor_fishing_pier.glb";raw=path.read_bytes()
    n=struct.unpack_from("<I",raw,12)[0];doc=json.loads(raw[20:20+n])
    if doc.get("extras",{}).get("drivenPileToes"):return
    blob=bytearray(raw[n+28:])
    keep=[]
    for prim in doc["meshes"][0]["primitives"]:
        material=doc["materials"][prim["material"]]["name"]
        if material=="Tide weed":continue
        keep.append(prim)
        if material!="Wet pilings":continue
        a=doc["accessors"][prim["attributes"]["POSITION"]];v=doc["bufferViews"][a["bufferView"]]
        p=np.frombuffer(blob,"<f4",count=a["count"]*3,offset=v.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,3)
        for section in p.reshape(-1,2,13,3):
            # Continue each leaning post along its surveyed centreline to below the harbour bed.
            lower,upper=section
            axis=lower[:-1].mean(0)-upper[:-1].mean(0)
            lower+=axis*((-2.17-lower[:,1].mean())/axis[1])
        a.update(min=p.min(0).tolist(),max=p.max(0).tolist())
    doc["meshes"][0]["primitives"]=keep
    doc.setdefault("extras",{})["drivenPileToes"]=True
    header=json.dumps(doc,separators=(",",":")).encode();header+=b" "*(-len(header)%4)
    out=path.with_suffix(".glb.tmp")
    out.write_bytes(b"glTF"+struct.pack("<II",2,28+len(header)+len(blob))+struct.pack("<I4s",len(header),b"JSON")+header+struct.pack("<I4s",len(blob),b"BIN\0")+blob)
    out.replace(path)


if __name__=="__main__":
    build_reef()
    foam_cells()
    extend_piles()
