"""Re-fit Ule's winter collar to the armour and the articulated head of the existing rig."""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from gltf_mesh import Geometry, export_mesh, normalized
from build_harbor_navigator import load_glb, array
from build_roman_secretary import curve, write_glb
from refine_ule import MODEL, refine

MAT=MODEL.parent/"materials"
REF=MODEL.parents[2]/"docs/art/ule-turnaround.jpg"
FUR="Winter wolfskin"
HAIR="Guard hairs"
CLOTH="Felt neckline"
BIND="Hide piping"
THROAT="Warm throat"
MATS={
    FUR:([.52,.50,.47],"materials/watch_guard_hair.jpg",.95,None),
    HAIR:([.66,.65,.63],"materials/ule_fur_lock.png",.98,None),
    CLOTH:([.82,.84,.89],"materials/ule_lapel.jpg",.91,None),
    BIND:([.046,.034,.026],"materials/tooling.png",.78,None),
    "Collar lamellae":([.81,.83,.86],"materials/ule_neck_iron.jpg",.70,None),
    "Collar lacing":([.24,.19,.14],"materials/tooling.png",.91,None),
    "Winter hands":([.86,.84,.82],"materials/ule_hand_skin.jpg",.80,None),
    THROAT:([.96,.95,.96],"materials/ule_throat_skin.jpg",.85,None),
}


def textures():
    design=Image.open(REF).convert("RGB")
    swatch=design.resize((850,425),Image.Resampling.LANCZOS).crop((219,186,234,201)).resize((96,96),Image.Resampling.BICUBIC)
    patch=np.asarray(swatch)
    strip=np.concatenate((patch,patch[:,::-1]),axis=1)
    Image.fromarray(np.concatenate((strip,strip[::-1]),axis=0)).save(MAT/"ule_hand_skin.jpg",quality=94)
    # The front turnaround supplies the neck, directly below the chin's cast shadow.
    swatch=design.resize((850,425),Image.Resampling.LANCZOS).crop((194,283,242,307))
    skin=np.asarray(swatch.resize((192,128),Image.Resampling.BICUBIC),dtype=float)
    # Keep fine grain in the cast shadow under the chin.
    cheek=np.asarray(design.resize((850,425),Image.Resampling.LANCZOS).crop((172,177,195,203)).resize((192,128)),dtype=float)
    skin=.63*skin+.37*cheek
    tile=np.concatenate([skin,skin[:,::-1]],axis=1)
    Image.fromarray(np.uint8(np.clip(tile,0,255))).save(MAT/"ule_throat_skin.jpg",quality=95)
    # Rectify the actual double felt border, from the floor of the V to the nape.
    plate=np.asarray(design.resize((1700,850),Image.Resampling.LANCZOS))
    along=np.linspace(0,1,340)
    h=np.linspace(0,1,68)[:,None,None]
    run=[0,.22,.52,.79,1.]
    inner=np.stack((np.interp(along,run,[225,207,182,160,151]),
                    np.interp(along,run,[347,331,310,290,269])),-1)
    outer=np.stack((np.interp(along,run,[222,200,169,145,137]),
                    np.interp(along,run,[350,343,329,309,283])),-1)
    pix=2*(inner[None]*(1-h)+outer[None]*h)
    x,y=pix.transpose(2,0,1).astype(int)
    Image.fromarray(plate[y,x]).save(MAT/"ule_lapel.jpg",quality=97)
    across=np.linspace(-1,1,480)[None,:]
    edge=350-23*abs(across)**1.9
    level=edge+np.linspace(0,1,72)[:,None]*(22+.9*abs(across))
    xx=np.broadcast_to(229+across*99,level.shape)
    iron=plate[np.int32(level*2),np.int32(xx*2)]
    Image.fromarray(iron).save(MAT/"ule_neck_iron.jpg",quality=96)
    rng=np.random.default_rng(382)
    lock=Image.new("RGBA",(256,384))
    brush=ImageDraw.Draw(lock)
    for _ in range(360):
        base=rng.normal(128,47)
        end=base*.23+98+rng.normal(0,8)
        length=np.clip(rng.normal(267,54),132,378)
        bend=rng.uniform(-22,24)
        c=np.clip(rng.normal(66,17),31,104)
        tone=(int(c*1.08),int(c*.99),int(c*.93),255)
        t=np.linspace(0,1,16)
        x=base*(1-t)+end*t+bend*np.sin(np.pi*t)
        for j in range(len(t)-1):
            brush.line((x[j],length*t[j],x[j+1],length*t[j+1]),fill=tone,width=max(1,round(4*(1-t[j]))))
    lock.save(MAT/"ule_fur_lock.png")


def neck():
    m=Geometry()
    a=np.linspace(-np.pi,np.pi,97)[None,:]
    t=np.linspace(0,1,40)[:,None]
    y=-.162+.227*t
    rx=np.interp(t,[0,.25,.52,.72,1],[.091,.079,.058,.054,.062])
    rz=np.interp(t,[0,.25,.52,.72,1],[.088,.081,.066,.058,.059])
    cord=.0038*np.exp(-((np.abs(a)-(.83+.31*t))/.20)**2)*np.sin(np.pi*t)
    x=(rx+cord)*np.sin(a)
    front=np.maximum(np.cos(a),0)
    chin=.038*np.exp(-((y-.023)/.020)**2)*front**3
    larynx=.004*np.exp(-((y+.014)/.018)**2)*front**6
    z=(rz+cord)*np.cos(a)-.006+chin+larynx
    p=np.stack(np.broadcast_arrays(x,y,z),-1)
    uv=np.stack(np.broadcast_arrays(.5+a/(2*np.pi),1-t),-1)
    shade=.85+.14*np.sin(t*np.pi)
    m.grid(THROAT,p,uv,np.repeat(np.broadcast_to(shade,x.shape).reshape(-1,1),3,axis=1))
    return m


def mantle(a,t):
    a,t=np.broadcast_arrays(a,t)
    front=np.maximum(np.cos(a),0.)
    inner=1.533-.020*front
    outer=1.285+.045*np.maximum(-np.cos(a),0)+.035*front
    y=inner+(outer-inner)*t**1.67+.074*np.sin(np.pi*t)
    y+=.009*np.sin(8*a+2*t)*t+.006*np.cos(17*a-2*t)*t*t
    x=(.081+.202*t)*np.sin(a)
    z=(.068+.115*t)*np.cos(a)-.010
    return np.stack((x,y,z),-1)


def cuirass_collar(m):
    """Overlapping upper lamellae enclose the felt where it meets the existing breastplate."""
    def course(a,h,inset=0.):
        rise=(1-np.cos(a))*.036
        return np.array([(.192+inset-h*.012)*np.sin(a),1.401+rise+.050*h,
                         (.159+inset-h*.019)*np.cos(a)+.001])
    for j in range(9):
        center=-1.18+j*.295
        aa=np.linspace(center-.151,center+.153,9)
        hh=np.linspace(0,1,5)
        plate=np.array([[course(a,h,.0014*np.cos((a-center)*10)**2) for a in aa] for h in hh])
        uv=np.stack(np.meshgrid(.5+.49*np.sin(aa)/np.sin(1.34),np.linspace(.98,.02,5)),-1)
        m.grid("Collar lamellae",plate,uv)
        for k in [2]:
            p=plate[:,k]
            cord=np.array([p[2]+[0,0,.0015],p[3]+[.001,0,.003],p[3]+[.003,-.002,.001]])
            m.tube("Collar lacing",cord,.0009,6)
    angles=np.linspace(-1.33,1.32,91)
    for h,r in [(1,.0021),(.06,.0014)]:
        m.tube(BIND,np.array([course(a,h,.0028) for a in angles]),r,8)


def neckline(rim):
    m=Geometry()
    # Stitch the facing to the actual unbroken top ring of the cuirass.
    # Both sides share the same seam positions, including the rear of the collar.
    a=np.linspace(-np.pi,np.pi,len(rim))[None,:]
    front=np.maximum(0,np.cos(a))
    y=1.524-.052*front**2*(1-.72*abs(np.sin(a)))
    edge=np.stack((.065*np.sin(a),y,.070*np.cos(a)-.006),-1)[0]
    v=np.linspace(0,1,23)[:,None,None]
    shell=edge[None]*(1-v)+rim[None]*v
    normal=normalized(np.stack((np.sin(a),np.zeros_like(a),np.cos(a)),-1))[0]
    crease=.004*np.sin(v*np.pi)*np.cos(v*15+.5*np.cos(a)[0,:,None])
    shell+=normal[None]*crease
    along=np.where(np.cos(a)>0,np.abs(np.sin(a)),.96)
    facing_uv=np.stack(np.broadcast_arrays(.01+.98*along,.01+.98*v[:,:,0]),-1)
    m.grid(CLOTH,shell,facing_uv,reverse=True)
    # A folded return reaches inside the moving throat at all dialogue angles.
    inner=edge-normal*.014-[0,.008,0]
    fold=np.stack((inner,edge))
    m.grid(CLOTH,fold,np.stack([facing_uv[2],facing_uv[0]]),reverse=True)
    m.tube(BIND,edge,.0012,7)
    cuirass_collar(m)
    return m


def wolfskin():
    m=Geometry()
    rows=49;cols=148
    t=np.linspace(0,1,rows)[:,None];u=np.linspace(0,1,cols)[None,:]
    lip=1.08+.16*t
    angle=lip+u*(2*np.pi-2*lip)
    points=mantle(angle,t)
    uv=np.stack(np.broadcast_arrays(u*5.7,t*1.3),-1)
    m.grid(FUR,points,uv,reverse=True)
    for col,side in [(0,1),(-1,-1)]:
        edge=points[:,col]
        radii=t[:,0]
        returns=[]
        for v0 in np.linspace(0,1,13):
            az=side*(lip[:,0]-v0*(.22+.05*radii))
            p=mantle(az,radii)
            p[:,1]-=v0*(.018+.034*radii)+.008*np.sin(np.pi*v0)
            p[:,2]+=.018*v0*np.sin(np.pi*radii)
            returns.append(p)
        fringe=np.asarray(returns)
        face_uv=np.stack(np.broadcast_arrays(t[:,0][None,:]*1.25,np.linspace(0,.92,13)[:,None]),-1)
        m.grid(FUR,fringe,face_uv,reverse=col==0)
        # Rolled hem turns inward onto the armoured shoulder.
        hem=fringe[-1]
        inside=hem.copy();inside[:,0]*=.87;inside[:,2]*=.80;inside[:,1]-=.026
        m.grid(FUR,np.stack((hem,inside)),np.stack([face_uv[-1],face_uv[-1]+[0,.17]]),reverse=col==0)
    rng=np.random.default_rng(2192)
    # Each lock follows the roll of the shoulder. Card ends and directions
    # vary independently to avoid a combed horizontal fringe at the throat.
    for i in range(2120):
        foot=rng.uniform(.015,.985)
        gap=1.08+.16*foot
        a0=rng.uniform(gap,2*np.pi-gap)
        slip=rng.uniform(.10,.24)
        sweep=rng.normal(0,.046)+.054*np.sin(5*a0+foot*2)
        h=np.linspace(0,1,6)
        tt=foot+slip*h
        aa=a0+sweep*h
        mid=mantle(aa,tt)
        if i%4==0:
            side=1 if i%8==0 else -1
            tuck=rng.uniform(.04,.97)
            aa=side*(1.08+.16*tt-tuck*(.22+.05*tt))+sweep*h*.5
            mid=mantle(aa,tt)
            mid[:,1]-=tuck*(.018+.034*tt)+.008*np.sin(np.pi*tuck)
            mid[:,2]+=.018*tuck*np.sin(np.pi*tt)
        mid[:,1]+=.0015+.007*np.sin(np.pi*h)-.010*h**2
        spread=np.stack([np.cos(aa),np.zeros(6),-np.sin(aa)],-1)
        width=rng.uniform(.0041,.0089)*np.array([.64,.96,1.,.88,.70,.60])
        sides=np.stack([mid-spread*width[:,None],mid+spread*width[:,None]],1)
        m.grid(HAIR,sides,np.stack(np.broadcast_arrays(np.array([[0.,1.]]),h[:,None]),-1),rng.uniform(.78,1.05),reverse=True)
    return m


def winter_hand(holding):
    m=Geometry()
    skin="Winter hands"
    t=np.linspace(0,1,35)[:,None]
    a=np.linspace(0,2*np.pi,49)[None,:]
    width=np.interp(t,[0,.17,.36,.66,.84,1],[.021,.027,.026,.035,.036,.026])
    depth=np.interp(t,[0,.21,.53,.77,1],[.016,.020,.020,.021,.014])
    x=.005*t+width*np.cos(a)
    z=.014*t+depth*np.sin(a)
    y=.020-.084*t+.003*np.cos(a)*t
    uv=np.stack(np.broadcast_arrays(.32+.43*a/(2*np.pi),.18+.66*t),-1)
    m.grid(skin,np.stack(np.broadcast_arrays(x,y,z),-1),uv)
    # Three fingers curl behind the cord, the index and thumb meet above its knot.
    strokes=[
        ([[-.020,-.053,.015],[-.024,-.068,.019],[-.022,-.080,.027],[-.013,-.082,.031],[-.006,-.077,.031]],.0070),
        ([[-.008,-.054,.015],[-.010,-.074,.021],[-.007,-.088,.031],[.003,-.088,.036],[.009,-.080,.034]],.0081),
        ([[.005,-.054,.017],[.004,-.077,.024],[.010,-.090,.035],[.020,-.088,.040],[.023,-.077,.037]],.0087),
        ([[.019,-.051,.018],[.021,-.068,.026],[.028,-.076,.035],[.034,-.072,.038],[.033,-.063,.034]],.0085),
        ([[.024,-.021,.016],[.036,-.031,.027],[.042,-.045,.033],[.039,-.056,.036],[.032,-.063,.035]],.0108),
    ]
    h=np.linspace(0,1,28)
    for finger,(knots,width) in enumerate(strokes):
        if not holding:
            knots=np.asarray(knots,dtype=float)
            extension=np.linspace(0.,1.,len(knots))
            knots[:,1]-=(.016 if finger==4 else .029)*extension
            knots[:,2]-=.009*extension
        radius=width*np.interp(h,[0,.24,.50,.71,.90,1],[1.12,1.,.94,.81,.66,.13])
        m.tube(skin,curve(knots,h),radius,20)
    if holding:
        return m
    mirrored=Geometry()
    for points,_,uv,tint,faces in m.parts[skin]:
        mirrored.add(skin,points*[-1,1,1],faces[:,::-1],uv,tint)
    return mirrored


def raised_mantle(rest):
    # The pelt is fastened at the neck. The lifted upper arm pushes its
    # outside hem up and forwards, gathering a fold over the shoulder plate.
    moved=Geometry()
    for material,parts in rest.parts.items():
        for points,_,uv,tint,faces in parts:
            x,y,z=points.T
            contact=np.clip((-x-.096)/.162,0.,1.)
            contact=contact**2*(3.-2.*contact)
            gather=np.exp(-((y-1.438)/.049)**2)*np.cos((y-1.438)*57+z*8)
            offset=np.stack((-.013*contact,contact*(.046+.010*gather),contact*(.021+.007*gather)),-1)
            moved.add(material,points+offset,faces,uv,tint)
    return moved


def rebuild():
    refine(MODEL)
    original,blob=load_glb(MODEL)
    textures()
    # Preserve rig nodes, original UVs, speech and blink targets in the packed
    # character. Repack only referenced geometry; repeated builds stay the same size.
    out={**original,**{k:[] for k in ["meshes","accessors","bufferViews","materials","textures","images"]}}
    packed=bytearray()
    def importer(doc,data):
        accessors={};views={};materials={}
        def accessor(old):
            if old not in accessors:
                acc=doc["accessors"][old].copy();k=acc["bufferView"]
                if k not in views:
                    view=doc["bufferViews"][k].copy()
                    pos=view.get("byteOffset",0)
                    packed.extend(b"\0"*(-len(packed)%4))
                    view["byteOffset"]=len(packed);packed.extend(data[pos:pos+view["byteLength"]])
                    views[k]=len(out["bufferViews"]);out["bufferViews"].append(view)
                acc["bufferView"]=views[k];accessors[old]=len(out["accessors"]);out["accessors"].append(acc)
            return accessors[old]
        def material(old):
            if old not in materials:
                mat=doc["materials"][old].copy()
                pbr=mat["pbrMetallicRoughness"].copy()
                for owner,key in [(mat,"normalTexture"),(pbr,"baseColorTexture")]:
                    if key not in owner:continue
                    info=owner[key];im=doc["images"][doc["textures"][info["index"]]["source"]]
                    if im not in out["images"]:
                        out["textures"].append({"source":len(out["images"])});out["images"].append(im)
                    owner[key]={**info,"index":out["images"].index(im)}
                mat["pbrMetallicRoughness"]=pbr
                materials[old]=len(out["materials"]);out["materials"].append(mat)
            return materials[old]
        def primitive(p):
            result={**p,"indices":accessor(p["indices"]),"attributes":{k:accessor(v) for k,v in p["attributes"].items()},"material":material(p["material"])}
            if "targets" in p:result["targets"]=[{k:accessor(v) for k,v in t.items()} for t in p["targets"]]
            return result
        return primitive

    plate=next(m for m in original["materials"] if m["name"]=="Laced cuirass")
    ink=plate["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    original["images"][original["textures"][ink]["source"]]={"uri":"materials/hero_ule_winter_cuirass.jpg"}
    body=next(mesh for mesh in original["meshes"] if mesh["name"]=="Robe")
    surface=next(p for p in body["primitives"] if original["materials"][p["material"]]["name"]=="Laced cuirass")
    verts=array(original,blob,surface["attributes"]["POSITION"])
    uv=array(original,blob,surface["attributes"]["TEXCOORD_0"])
    starts=np.r_[0,np.where(np.diff(uv[:,0])<-.6)[0]+1,len(uv)]
    # The surveyed body is followed by independent armour plates in the same surface.
    rings=[(lo,hi) for lo,hi in zip(starts,starts[1:]) if hi-lo==starts[1]]
    row=min(range(len(rings)),key=lambda i:abs(verts[rings[i][0],1]-1.432))
    lo,hi=rings[row]
    rim=verts[lo:hi].copy()
    faces=array(original,blob,surface["indices"]).reshape(-1,3)
    above=(faces>=hi)&(faces<rings[-1][1])
    keep=faces[~above.any(1)].ravel()
    acc=original["accessors"][surface["indices"]]
    view=original["bufferViews"][acc["bufferView"]]
    start=view.get("byteOffset",0)+acc.get("byteOffset",0)
    blob=bytearray(blob);blob[start:start+keep.nbytes]=keep.tobytes()
    acc["count"]=len(keep);view["byteLength"]=keep.nbytes
    old=importer(original,blob)
    with TemporaryDirectory() as temp:
        for mesh in original["meshes"]:
            name=mesh["name"]
            if name=="Mantle":continue
            surfaces=[]
            for prim in mesh["primitives"]:
                if name in ["LeftHand","RightHand"]:continue
                mat=original["materials"][prim["material"]]["name"]
                if name in ["Head","Robe"] and mat in {*MATS,"Pelt tips","Crossed edging"}:continue
                surfaces.append(old(prim))
            if name in ["Head","Robe","LeftHand","RightHand"]:
                part=Path(temp)/(name+".glb")
                geometry={"Head":neck,"Robe":lambda:neckline(rim),"LeftHand":lambda:winter_hand(True),"RightHand":lambda:winter_hand(False)}[name]()
                export_mesh(part,geometry,MATS,alpha_cutoffs={HAIR:.46})
                new,b=load_glb(part)
                read=importer(new,b)
                surfaces.extend(read(p) for p in new["meshes"][0]["primitives"])
            out["meshes"].append({**mesh,"primitives":surfaces})
        fur=wolfskin()
        part=Path(temp)/"mantle.glb"
        export_mesh(part,fur,MATS,alpha_cutoffs={HAIR:.46},poses={"Lift left shoulder":raised_mantle(fur)})
        new,b=load_glb(part)
        read=importer(new,b)
        mantle_mesh=new["meshes"][0]
        index=len(out["meshes"])
        out["meshes"].append({**mantle_mesh,"name":"Mantle","primitives":[read(p) for p in mantle_mesh["primitives"]]})
        mantle_node=next((n for n in out["nodes"] if n["name"]=="Mantle"),None)
        if mantle_node is None:
            robe=next(n for n in out["nodes"] if n["name"]=="Robe")
            robe["children"].append(len(out["nodes"]))
            out["nodes"].append({"name":"Mantle","mesh":index})
        else:
            mantle_node["mesh"]=index
    out["asset"].setdefault("extras",{})["winterPortrait"]=3
    out["buffers"]=[{"byteLength":len(packed)}]
    write_glb(MODEL,out,packed)


if __name__=="__main__":
    rebuild()
