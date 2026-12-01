"""Portrait, articulated sleeves and two prop-specific grips for the first Qin audience."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

from gltf_mesh import Geometry, export_mesh, normalized
from build_core_vestments import torso, MATERIALS, DRAGON, HEM, GOLD, INK, LINING, coords
from build_council_witnesses import ellipsoid
from build_harbor_navigator import array, load_glb
from build_roman_secretary import curve, eyelids, sections

MODELS=Path(__file__).resolve().parents[2]/"assets/models"
TAU=2*np.pi
SKIN,NAIL,BEARD="Wrist and knuckles","Nail bed","Beard strands"
FACE,EYES="Imperial portrait","Imperial eyes"
MATS={**MATERIALS,
      "Cloud collar":([.86,.86,.82],"materials/xianyang_cloud_collar.jpg",.83,None),
      "Corded silk":([.057,.044,.037],None,.74,None),"Flax facing":([.56,.46,.36],None,.88,None),SKIN:([.67,.71,.74],"materials/xianyang_hand_skin.jpg",.79,None),
      NAIL:([.65,.42,.34],None,.56,None),BEARD:([.041,.034,.031],None,.83,None),
      FACE:([.98,.95,.92],"materials/xianyang_facial_skin.jpg",.82,None),
      EYES:([1,1,1],"materials/xianyang_iris.jpg",.30,None)}

def fitted(points):
    x,y,z=points.T
    level=np.interp(y,[1.45,1.5,1.526,1.554,1.575,1.597,1.615,1.66,1.68,1.72,1.75,1.79],
                    [-.063,-.034,.011,.034,.060,.081,.095,.147,.164,.192,.219,.259])
    width=np.interp(y,[1.45,1.54,1.61,1.66,1.74,1.79],[.87,.92,.97,.93,.94,.97])
    prominence=.008*np.exp(-((y-1.62)/.030)**2-(x/.024)**2)*np.clip(z/.08,0,1)
    front=np.clip((z-.043)/.05,0,1)
    cheek=np.exp(-((abs(x)-.055)/.026)**2-((level-.119)/.035)**2)*front
    jaw=np.exp(-((level-.051)/.034)**2)*front
    return np.stack([x*width*(1+.048*cheek-.075*jaw),level,
                     z*.94+.003+prominence+.003*cheek-.002*jaw],-1)

def portrait_uv(p):
    x,y,z=p.T
    az=np.arctan2(x/.095,(z+.005)/.112)
    return np.stack([.5+az/TAU,np.clip((.266-y)/.282,0,1)],-1)

def hairline(p):
    x,y,z=p.T
    a=np.arctan2(x/.097,(z+.005)/.114)
    front=.5+.5*np.cos(a)
    return -.009+.235*front**2-.024*np.sin(a)**4

def face_margin(p):
    """Signed distance inside the cheek patch, including its junction with the goatee."""
    x,y,z=p.T
    angle=np.abs(np.arctan2(x,z+.005))
    return np.minimum.reduce([hairline(p)-y, y-.012, (1.36-angle)*.095])


def scalp_survey(points, uv):
    """Densify the ears and build a polar lookup from the original turnaround survey."""
    order=np.lexsort((uv[:,0],uv[:,1]))
    source=points[order].reshape(len(np.unique(uv[:,1])),-1,3)
    u=np.unique(uv[:,0]);v=np.unique(uv[:,1])
    inserts=[]
    for a,b in zip(u,u[1:]):
        if .18<min(a,1-b)<.29:
            inserts.extend([a+(b-a)/3,b-(b-a)/3])
    u2=np.sort(np.r_[u,inserts])
    rows=np.array([np.stack([np.interp(u2,u,coord) for coord in ring.T],-1) for ring in source])
    U,V=np.meshgrid(u2,v)
    # Helix, concha, antihelix and tragus read in both profile and three-quarter light.
    eu=(np.minimum(U,1-U)-.242)/.027
    ev=(V-.475)/.133
    contour=np.hypot(eu+.19*ev,ev)
    rim=.0058*np.exp(-((contour-.80)/.16)**2)
    bowl=.0028*np.exp(-((eu+.02)/.38)**2-((ev+.04)/.55)**2)
    fold=.0033*np.exp(-((eu+.27+.19*ev)/.18)**2-((ev+.13)/.56)**2)
    tragus=.0042*np.exp(-((eu-.48)/.22)**2-((ev-.14)/.27)**2)
    rows[:,:,0]+=np.sign(rows[:,:,0])*(rim+fold+tragus-bowl)
    uvgrid=np.stack((U,V),-1)
    return rows,uvgrid


def attach_face(q, rows, uvgrid):
    """Join the retopologised face to the measured skull in position and atlas coordinates."""
    levels=rows[:,0,1]
    rr=np.interp(q[:,1],levels[::-1],np.arange(len(levels))[::-1])
    row=np.minimum(rr.astype(int),len(rows)-2)
    angle=np.arctan2(q[:,0],q[:,2]+.005)
    angles=np.unwrap(np.arctan2(rows[:,:,0],rows[:,:,2]+.005),axis=1)
    # Near the crown or beard tip the survey rings no longer enclose the neck axis.
    # Only the middle rings require radial matching; the extremes use the nearest
    # measured point at the same horizontal bearing from that ring's own centre.
    uv=portrait_uv(q)
    polar=rows[:,:,2].mean(axis=1)
    for r in np.unique(row):
        group=row==r
        if np.any(np.diff(angles[r])<-.001) or np.any(np.diff(angles[r+1])<-.001):
            aa=np.arctan2(q[group,0],q[group,2]-polar[r])
            az=np.unwrap(np.arctan2(rows[r,:,0],rows[r,:,2]-polar[r]))
            select=np.interp(aa,az,uvgrid[r,:,0])
        else:
            select=np.interp(angle[group],angles[r],uvgrid[r,:,0])
        uv[group,0]=select
    u=uvgrid[0,:,0]
    col=np.clip(np.searchsorted(u,uv[:,0])-1,0,len(u)-2)
    t=((uv[:,0]-u[col])/(u[col+1]-u[col]))[:,None]
    s=(rr-row)[:,None]
    target=((1-t)*rows[row,col]+t*rows[row,col+1])*(1-s)+((1-t)*rows[row+1,col]+t*rows[row+1,col+1])*s
    w=np.clip((.030-face_margin(q))/.032,0,1)
    w=(w*w*(3-2*w))[:,None]
    face_uv=portrait_uv(q)
    uv[:,1]=rr/(len(rows)-1)
    # A submillimetre lap keeps neighbouring triangles watertight at the cut edge.
    normal=normalized(q*[1,0,1])
    return q*(1-w)+w*(target+normal*.00035),face_uv*(1-w)+w*uv


def audience_collar(m, photo):
    # Unwrap the cloud-scroll border from the three-quarter costume plate.
    scan=np.asarray(photo.resize((1672,941),Image.Resampling.LANCZOS))
    t=np.linspace(0,1,320)[:,None,None]
    width=np.linspace(0,1,85)[None,:,None]
    inner=np.array([151,118])*(1-t)+np.array([318,277])*t
    outer=np.array([132,180])*(1-t)+np.array([247,318])*t
    pixel=((inner*(1-width)+outer*width)/2.5+[622,246])*[1672/900,941/507]
    x,y=pixel.transpose(2,0,1).astype(int)
    strip=Image.fromarray(scan[y,x]).transpose(Image.Transpose.TRANSPOSE)
    atlas=Image.new("RGB",(640,85))
    atlas.paste(strip);atlas.paste(ImageOps.mirror(strip),(320,0))
    atlas.save(MODELS/"materials/xianyang_cloud_collar.jpg",quality=95)
    # Each facing turns over the nape and continues to the chest overlap.
    for side in [-1,1]:
        path=[(0,1.550,-.084),(.054,1.549,-.061),(.081,1.537,-.023),
              (.085,1.516,.025),(.072,1.481,.068),(.047,1.445,.101),
              (.014,1.399,.122),(-.025,1.347,.132),(-.068,1.288,.126)]
        if side>0:path=path[:7]+[(-.013,1.36,.124)]
        at=curve(np.array(path)*[side,1,1],np.linspace(0,1,76))
        tangent=normalized(np.gradient(at,axis=0))
        normal=normalized(at*[1,0,1]+[0,.012,.009])
        down=normalized(np.cross(tangent,normal))*side
        w=np.linspace(-1,1,11)[None,:,None]
        fabric=at[:,None]+w*down[:,None]*.027+(.002-.0018*w*w)*normal[:,None]
        # Raise the inner leaf over the crossing seam.
        if side<0:fabric[:,:,2]+=.003*np.clip((1.42-at[:,1])/.05,0,1)[:,None]
        length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(at,axis=0),axis=1))]
        uv=coords(length[:,None]/.189,.5+.5*w[0,:,0][None,:])
        m.grid("Cloud collar",fabric,uv,reverse=side<0)
        for j in [0,-1]:
            m.tube("Corded silk",fabric[:,j],.0022,8)
        m.tube("Flax facing",fabric[:,0]+normal*.0011-down*.0017,.0013,8)


def coat():
    garment=Geometry()
    torso(garment)
    photo=Image.open(MODELS.parents[1]/"docs/art/emperor-turnaround.jpg").convert("RGB")
    costume=photo
    photo=photo.resize((845,475),Image.Resampling.LANCZOS)
    photo.crop((0,272,310,464)).resize((620,384),Image.Resampling.LANCZOS).save(MODELS/"materials/xianyang_front_brocade.jpg",quality=96)
    m=Geometry()
    for name,parts in garment.parts.items():
        for p,_,uv,tint,f in parts:
            if name in [GOLD,HEM] and p[:,1].min()>1.15:
                continue
            if name==INK:
                x,y,z=p.T
                row=np.interp(y,[.85,1.04,1.12,1.23,1.32,1.39,1.45,1.50,1.534],
                              [459,453,444,427,409,391,365,337,301])
                col=153+x*np.interp(y,[1.03,1.34,1.51],[401,404,429])
                opening=np.interp(y,[1.398,1.445,1.481,1.516],[0,.042,.069,.081])
                cut=(y>1.399)&(abs(x)<opening)&(z>.007)
                m.add("Front brocade",p,f[~cut[f].all(1)],coords(col/310,(row-272)/192),tint)
            else:m.add(name,p,f,uv,tint)
    audience_collar(m,costume)
    return m

def beard(g):
    """Root short, tapered whiskers in the actual merged cheek and chin surfaces."""
    rng=np.random.default_rng(2076)
    patches=g.parts[FACE]+g.parts["Face and swept hair"]
    tris=np.concatenate([p[f] for p,_,_,_,f in patches])
    # Bin actual triangles in cylindrical coordinates. This part of the face
    # lies entirely in front of the neck, away from the polar seam.
    ts=np.stack([np.arctan2(tris[:,:,0],tris[:,:,2]+.005),tris[:,:,1]],-1)
    area=(ts[:,1,0]-ts[:,0,0])*(ts[:,2,1]-ts[:,0,1])-(ts[:,2,0]-ts[:,0,0])*(ts[:,1,1]-ts[:,0,1])
    select=(ts[:,:,1].min(1)<.092)&(ts[:,:,1].max(1)>-.020)&(np.abs(area)>1e-8)&(np.ptp(ts[:,:,0],axis=1)<1)
    tris=tris[select];ts=ts[select];area=area[select]
    scale=np.array([20,300])
    bins={}
    low=np.floor(ts.min(1)*scale).astype(int)
    high=np.floor(ts.max(1)*scale).astype(int)
    for i,((a0,h0),(a1,h1)) in enumerate(zip(low,high)):
        for a in range(a0,a1+1):
            for h in range(h0,h1+1):bins.setdefault((a,h),[]).append(i)

    def anchor(a,h):
        field=np.array([a,h])
        ids=bins.get(tuple(np.floor(field*scale).astype(int)))
        if not ids:return None
        v=ts[ids]
        delta=field-v[:,0]
        ab=v[:,1]-v[:,0];ac=v[:,2]-v[:,0]
        b=(delta[:,0]*ac[:,1]-delta[:,1]*ac[:,0])/area[ids]
        c=(ab[:,0]*delta[:,1]-ab[:,1]*delta[:,0])/area[ids]
        use=(b>=-.001)&(c>=-.001)&(b+c<=1.001)
        if not np.any(use):return None
        weights=np.stack((1-b-c,b,c),-1)
        points=(tris[ids][use]*weights[use,:,None]).sum(1)
        return points[np.argmax(points@np.array([np.sin(a),0.,np.cos(a)]))]

    for i in range(1350):
        a=rng.uniform(-1.24,1.24)
        # Longer tufts cluster at the chin; the beard thins as it climbs to the ear.
        lower=.003+.055*(abs(a)/1.24)**1.27
        h=lower+rng.uniform(-.009,.014)
        direction=-np.sign(a)
        if i%5==0:
            a=rng.uniform(-.51,.51)
            h=.077-.015*(abs(a)/.51)**1.45+rng.uniform(-.002,.002)
        root=anchor(a,h)
        if root is None:continue
        outward=np.array([np.sin(a),0,np.cos(a)])
        along=np.array([np.cos(a),0,-np.sin(a)])
        if i%5:
            length=rng.uniform(.005,.0155)*(.60+.55*np.exp(-(a/.50)**2))
            offset=along*(direction*rng.uniform(.001,.005))+[0,-length,0]
        else:
            offset=along*(-direction*rng.uniform(.003,.009))+[0,-.003,0]
        sweep=root+offset*.55+outward*.0015
        tip=root+offset+outward*rng.uniform(.0001,.0031)
        thick=rng.uniform(.00015,.00034)
        g.tube("Trimmed whiskers",[root-outward*.00028,sweep,tip],[thick*.86,thick,.000045],4)


def portrait_details(skin):
    # Sample iris fibres below the upper lid of the front design plate.
    yy,xx=np.indices((192,192));x=(xx-95.5)/91.;y=(yy-95.5)/91.
    radius=np.hypot(x,y);theta=np.arctan2(y,x)
    sx=np.rint(568+10*np.cos(theta)*np.clip(radius,.37,.92)).astype(int)
    sy=np.rint(295+8*np.abs(np.sin(theta))*np.clip(radius,.37,.92)).astype(int)
    pigment=skin[sy,sx].astype(float)
    pigment=np.clip(pigment,[49,34,26],[115,82,63])
    fibre=.96+.062*np.sin(theta*77+radius*11)+.032*np.sin(theta*119-radius*23)
    pigment*=fibre[:,:,None]
    pigment*=1.-.52*np.clip((radius-.77)/.19,0,1)[:,:,None]
    pupil=np.clip((radius-.32)/.09,0,1)[:,:,None]
    pigment=pigment*pupil+np.array([22,18,17])*(1-pupil)
    iris=Image.fromarray(pigment.astype("uint8")).resize((104,104),Image.Resampling.LANCZOS)
    atlas=Image.new("RGB",(256,256),(198,184,175))
    iy,ix=np.indices((104,104))
    mask=Image.fromarray(np.uint8(255*np.clip((50-np.hypot(ix-51.5,iy-51.5))/2,0,1)))
    atlas.paste(iris,(76,76),mask)
    atlas.save(MODELS/"materials/xianyang_iris.jpg",quality=97)
    # Under the jaw, carry the colour and grain of the outer cheek onto the throat.
    patch=Image.fromarray(skin).crop((466,342,505,397)).resize((128,128),Image.Resampling.LANCZOS)
    tile=Image.new("RGB",(256,256));tile.paste(patch);tile.paste(ImageOps.mirror(patch),(128,0))
    tile.paste(ImageOps.flip(tile.crop((0,0,256,128))),(0,128))
    Image.fromarray((np.asarray(tile)*[.83,.87,.91]).astype("uint8")).save(MODELS/"materials/xianyang_throat.jpg",quality=93)


def portrait():
    skin=np.array(Image.open(MODELS/"materials/hero_emperor_head.jpg").convert("RGB"))
    portrait_details(skin)
    h,w=skin.shape[:2]
    # Remove the two photographed irises underneath the moving lids.
    for u in [.439,.563]:
        cx=round(u*w);cy=round(.423*h)
        for x in range(cx-31,cx+32):
            span=round(10*np.sqrt(max(0,1-((cx-x)/32)**2)))
            for dy in range(-span,span+1):
                frac=(dy+span)/max(1,2*span)
                skin[cy+dy,x]=(1-frac)*skin[cy-span-2,x]+frac*skin[cy+span+2,x]
    Image.fromarray(skin).save(MODELS/"materials/xianyang_facial_skin.jpg",quality=96)
    doc,blob=load_glb(MODELS/"hero_emperor.glb")
    node=next(n for n in doc["nodes"] if n.get("name")=="Head")
    m=Geometry();mats=MATS.copy()
    for prim in doc["meshes"][node["mesh"]]["primitives"]:
        material=doc["materials"][prim["material"]];name=material["name"];pbr=material["pbrMetallicRoughness"]
        image=None
        if "baseColorTexture" in pbr:
            image=doc["images"][doc["textures"][pbr["baseColorTexture"]["index"]]["source"]]["uri"]
        mats[name]=(pbr.get("baseColorFactor",[1]*4)[:3],image,pbr.get("roughnessFactor",.76),None)
        att=prim["attributes"];pts=array(doc,blob,att["POSITION"]);faces=array(doc,blob,prim["indices"]).reshape(-1,3)
        if name=="Face and swept hair":
            rows,uvgrid=scalp_survey(pts,array(doc,blob,att["TEXCOORD_0"]))
            scalp=Geometry()
            scalp.grid(FACE,rows,uvgrid,reverse=True)
            verts,_,uv,_,tri=scalp.parts[FACE][0]
            skin_edge=face_margin(verts)
            keep=skin_edge[tri].min(1)<.001
            mats[name]=mats[FACE]
            m.add(name,verts,tri[keep],uv)
            continue
        if name=="Neck":
            mats[name]=([.90,.91,.93],"materials/xianyang_throat.jpg",.84,None)
            pts=pts.copy()
            x,y,z=pts.T
            # The lower neck tucks inside the robe throughout the seated head turn.
            lower=np.clip((.013-y)/.078,0,1)
            line=np.exp(-((abs(x)-(.031+.27*y))/.013)**2)*np.clip(z/.055,0,1)
            pts[:,0]*=.82+.14*lower
            pts[:,2]+=.0032*line-.006*lower
            pts[:,1]-=.062*lower**2
        m.add(name,pts,faces,array(doc,blob,att["TEXCOORD_0"]))
    doc,blob=load_glb(MODELS/"harbor_quay_hand.glb")
    for prim in doc["meshes"][0]["primitives"]:
        source=doc["materials"][prim["material"]]["name"]
        if source not in ["Painted skin","Eyes"]:continue
        att=prim["attributes"];p=array(doc,blob,att["POSITION"])*[-1.,1.,-1.]
        q=fitted(p);f=array(doc,blob,prim["indices"]).reshape(-1,3)
        if source=="Painted skin":
            trim=(q[:,1]>hairline(q)+.018) | ((p[:,1]<1.514)&((abs(p[:,0])>.055)|(abs(p[:,2])>.066)))
            f=f[~trim[f].all(1)]
            f=f[(face_margin(q)[f].max(1)>-.004)]
            q,uv=attach_face(q,rows,uvgrid)
        else:
            iris_xy=q[:,:2]-np.stack([np.sign(q[:,0])*.036,np.full(len(q),.1472)],-1)
            uv=np.clip(.5+iris_xy*[1,-1]*(.19/.0064),.002,.998)
        m.add(FACE if source=="Painted skin" else EYES,q,f,uv)
    beard(m)
    mats["Trimmed whiskers"]=([.036,.028,.023],None,.84,None)
    export_mesh(MODELS/"xianyang_sovereign_head.glb",m,mats)
    def lid(blink):
        mesh=Geometry()
        for name,parts in eyelids(blink).parts.items():
            for pos,_,_,tint,faces in parts:
                q=fitted(pos+[0,1.5,0])
                uv=portrait_uv(q)
                # As the lid descends, expose the eyelid pigment rather than the eye below it.
                uv[:,1]=np.minimum(uv[:,1],.401)
                mesh.add(FACE if name=="Upper eyelid" else BEARD,q,faces,uv,tint)
        return mesh
    export_mesh(MODELS/"xianyang_sovereign_lids.glb",lid(0),mats,poses={"Blink":lid(1)})

def bead_curtain():
    """One curtain hangs from each end of the flat board, on separate suspension lines."""
    m=Geometry()
    for x in np.linspace(-.09,.09,12):
        end=-.166-.007*(1-(x/.09)**2)
        y=np.linspace(0,end,22)
        # A gentle bow in the silk is smallest where it ties to the board.
        path=np.stack((x+.0008*np.sin(np.pi*y/end),y,.0017*np.sin(np.pi*y/end)),-1)
        m.tube("Twisted silk",path,.00046,6)
        for j in range(1,12):
            t=j/12
            xx,yy,zz=x+.0008*np.sin(np.pi*t),end*t,.0017*np.sin(np.pi*t)
            m.lathe("Smoky jade" if j%3 else "Gilt wire",xx,zz,
                    [(.0005,yy-.00165),(.00125,yy-.001),(.0014,yy+.00055),(.0007,yy+.0016)],8)
        m.lathe("Gilt wire",x,0,[(.0006,end-.0035),(.0026,end-.0018),
                                 (.0029,end+.0002),(.00175,end+.0022),(.0007,end+.0031)],10)
    return m


def sleeve(side,amount):
    m=Geometry()
    lean=.34
    shoulder=np.array([side*.198,.99+.473*np.cos(lean)+.014*np.sin(lean),
                       .473*np.sin(lean)-.014*np.cos(lean)])
    if side<0:
        wrist=np.array([-.174,1.412,.464])*(1-amount)+np.array([.015,1.077,.301])*amount
        pole=np.array([-.54,1.19,.194])*(1-amount)+np.array([-.44,1.01,.238])*amount
    else:
        wrist=np.array([.172-.013*amount,1.229-.058*amount,.299+.047*amount])
        pole=np.array([.44,1.13,.04])
    delta=wrist-shoulder;distance=np.linalg.norm(delta);axis=delta/distance
    first,second=np.linalg.norm([.058,.286,.022]),np.linalg.norm([.014,.222,.061])
    along=(first**2-second**2+distance**2)/(2*distance)
    elbow=shoulder+along*axis+normalized(pole-shoulder-axis*np.dot(pole-shoulder,axis))*np.sqrt(max(0,first**2-along**2))
    axis=normalized(wrist-elbow)
    t=np.linspace(0,1,73);a=np.linspace(0,TAU,85)[None,:]
    path=curve([shoulder-[side*.055,.019,0],shoulder+[side*.041,-.018,0],
                shoulder*.43+elbow*.57,elbow,elbow*.59+wrist*.41,wrist-.020*axis,wrist+.013*axis],t)
    tangent=normalized(np.gradient(path,axis=0))
    sideward=normalized(np.cross(tangent,np.broadcast_to([0,1.,0],path.shape)))
    vertical=normalized(np.cross(sideward,tangent))
    outward=np.array([side,.27,.14])
    bearing=np.unwrap(np.arctan2(vertical@outward,sideward@outward))
    theta=a+np.expand_dims(bearing-np.pi,1)
    section=t[:,None]
    radius=np.interp(t,[0,.12,.32,.50,.70,.86,1],[.078,.100,.084,.070,.061,.054,.042])[:,None]
    # Silk lies against the top of the arm. The free panel hangs below it,
    # widening towards the wrist, with diagonal compression at the bent elbow.
    underside=np.maximum(-np.sin(theta),0)
    free_edge=np.interp(t,[0,.26,.51,.78,.94,1],[0,.022,.063,.094,.073,.035])[:,None]
    elbow_folds=np.exp(-((section-.53)/.16)**2)
    grain=theta+.73*section+.21*np.sin(4.2*section)
    folds=.0030*np.cos(5*grain)+.0052*underside*np.cos(4*grain-.45)
    folds+=.0075*elbow_folds*np.cos(35*section+2.9*np.cos(theta))
    radial=radius+folds
    cloth=path[:,None,:]+sideward[:,None,:]*(radial*np.cos(theta))[:,:,None]
    cloth+=vertical[:,None,:]*(radial*np.sin(theta))[:,:,None]
    cloth[:,:,1]-=free_edge*underside**1.3
    # The sleeve flattens over the lacquer edge and spreads sideways under its own weight.
    # The bamboo memorial sits six millimetres above the desk in actor-local coordinates.
    overlap=np.clip((cloth[:,:,2]-.089)/.038,0,1)
    paper=(cloth[:,:,0]>-.040)&(cloth[:,:,0]<.325)&(cloth[:,:,2]>.245)&(cloth[:,:,2]<.465)
    level=1.0555+.006*paper
    compressed=np.maximum(level-cloth[:,:,1],0.)*overlap
    cloth[:,:,0]+=side*.45*compressed
    cloth[:,:,1]+=compressed
    split=42
    m.grid(DRAGON,cloth[:split],coords(a/TAU,t[:split,None]/t[split-1]),reverse=True)
    m.grid(INK,cloth[split-1:],coords(a/TAU,t[split-1:,None]*2),reverse=True)
    facing=cloth[-8:]+.0013*normalized(cloth[-8:]-path[-8:,None])
    m.grid(HEM,facing,coords(a/TAU*2.4,np.linspace(0,1,8)[:,None]),reverse=True)
    for edge in [facing[0],facing[-1]]:m.tube(GOLD,edge,.0011,7)
    inside=wrist+(facing[-1]-wrist)*.77
    m.grid(LINING,np.stack([facing[-1],inside,inside-axis*.043]),coords(a/TAU,np.array([[0],[.1],[.5]])),reverse=True)
    return m

def digit(m,path,widths):
    t=np.linspace(0,1,24);spine=curve(path,t)
    radius=np.interp(t,np.linspace(0,1,len(path)),widths)
    tangent=normalized(np.gradient(spine,axis=0))
    right=normalized(np.cross(tangent,np.broadcast_to([1.,.20,-.11],spine.shape)))
    upper=normalized(np.cross(right,tangent))
    a=np.linspace(0,TAU,19)[None,:]
    surf=spine[:,None,:]+right[:,None,:]*(radius[:,None]*np.cos(a))[:,:,None]+upper[:,None,:]*(radius[:,None]*.82*np.sin(a))[:,:,None]
    m.grid(SKIN,surf,coords(.31+.28*a/TAU,.12+.74*t[:,None]))
    nail=spine[-6]+upper[-6]*radius[-6]*.79
    ellipsoid(m,NAIL,nail,[.0038,.00145,.0031],14)

def sealing_hand():
    side=1
    m=Geometry()
    # Wrist to palm is a single tapered skin surface. The four fingers close
    # around the jade handle or beneath the lower edge of the bamboo slips.
    t=np.linspace(0,1,31)
    path=curve([[0,.031,-.019],[.001,.002,-.012],[side*.003,-.023,-.005],[side*.006,-.044,.008],[side*.006,-.051,.012]],t)
    widths=np.interp(t,[0,.29,.64,.93,1],[.024,.027,.036,.031,.019])
    a=np.linspace(0,TAU,41)[None,:]
    xx=path[:,0,None]+widths[:,None]*np.cos(a)
    yy=path[:,1,None]+.004*np.sin(a)
    zz=path[:,2,None]+(.014+.008*np.sin(np.pi*t))[:,None]*np.sin(a)
    m.grid(SKIN,np.stack([xx,yy,zz],-1),coords(.23+.51*a/TAU,.13+.70*t[:,None]))
    for j in range(4):
        x=.024-j*.014
        end=np.array([.006-j*.0084,-.074+.0025*j,.020+.004*np.sin(.95*j)])
        digit(m,[[x,-.039,.010],[x+.006,-.051,.023],[x+.003,-.062,.032],end+[.002,-.001,.006],end],
              [.009,.0086,.0076,.0065,.0024])
    digit(m,[[-.018,-.017,.001],[-.033,-.035,.002],[-.040,-.050,.013],[-.035,-.063,.017],[-.030,-.065,.012]],
          [.0105,.010,.0089,.0075,.0026])
    return m

def addressing_hand(steady):
    # Top/back of the near hand faces the aisle while addressing the minister.
    # It rolls onto its palm when the reader steadies the slips for the impression.
    m=Geometry()
    t=np.linspace(0,1,42)[:,None];a=np.linspace(0,TAU,49)[None,:]
    z=-.032+.111*t
    width=np.interp(t[:,0],[0,.25,.52,.76,.91,1],[.022,.026,.036,.039,.035,.024])[:,None]
    depth=np.interp(t[:,0],[0,.23,.54,.78,1],[.016,.017,.020,.019,.011])[:,None]
    x=width*np.cos(a)+.003*t
    y=.007+depth*np.sin(a)-.005*t+.0018*np.maximum(np.sin(a),0)*np.cos(8*a+3*t)
    m.grid(SKIN,np.stack(np.broadcast_arrays(x,y,z),-1),coords(.18+.64*a/TAU,.16+.66*t))
    for j in range(4):
        x=-.026+.017*j
        length=[.060,.073,.081,.076][j]
        bend=([.047,.036,.023,-.002][j])*(1.-steady)
        base=np.array([x,.003,.064+.005*np.sin(j)])
        digit(m,[base,base+[.002,.002,.019],base+[.002,-.002-bend*.26,.036],
                 base+[(j-1)*.003,-.009-bend*.80,length*.90],base+[(j-1)*.003,-.015-bend,length]],
             [.0085,.0082,.0071,.0058,.0025])
    digit(m,[[.022,.0,.016],[.041,.006,.030],[.050,.008+.029*(1-steady),.052],
             [.053,.003+.048*(1-steady),.065],[.051,-.005+.062*(1-steady),.074]],
         [.012,.011,.010,.0075,.003])
    roll=-.60*(1-steady);pitch=-.48*(1-steady)
    result=Geometry()
    for mat,parts in m.parts.items():
        for p,_,uv,tint,faces in parts:
            x,y,z=p.T
            xx=np.cos(roll)*x-np.sin(roll)*y;yy=np.sin(roll)*x+np.cos(roll)*y
            q=np.stack([xx,yy*np.cos(pitch)-z*np.sin(pitch),yy*np.sin(pitch)+z*np.cos(pitch)],-1)
            yaw=.98*(1.-steady)
            xx,yy,zz=q.T
            q=np.stack([np.cos(yaw)*xx+np.sin(yaw)*zz,yy,-np.sin(yaw)*xx+np.cos(yaw)*zz],-1)
            result.add(mat,q,faces,uv,tint)
    return result

if __name__=="__main__":
    portrait()
    ref=Image.open(MODELS/"materials/core_emperor_hand.jpg")
    ref.crop((int(ref.width*.36),int(ref.height*.57),int(ref.width*.61),int(ref.height*.76))).save(MODELS/"materials/xianyang_hand_skin.jpg",quality=95)
    weave=Image.open(MODELS/"environment/harbor_pilot_weave.jpg").convert("L")
    ImageOps.colorize(ImageOps.autocontrast(weave),"#1b232b","#374249").save(MODELS/"materials/xianyang_ink_silk.jpg",quality=94)
    MATS[INK]=([.63,.68,.75],"materials/xianyang_ink_silk.jpg",.83,None)
    MATS["Front brocade"]=([.83,.85,.87],"materials/xianyang_front_brocade.jpg",.82,None)
    MATS[LINING]=([.39,.43,.48],"materials/xianyang_ink_silk.jpg",.92,None)
    MATS[DRAGON]=([.72,.75,.78],"materials/imperial_couched_dragon.jpg",.80,"materials/imperial_couching_n.jpg")
    MATS["Twisted silk"]=([.14,.102,.061],None,.75,None)
    MATS["Smoky jade"]=([.26,.25,.19],None,.36,None)
    export_mesh(MODELS/"xianyang_crown_curtain.glb",bead_curtain(),MATS,metallic={GOLD:.55})
    for side,label in [(-1,"reading"),(1,"sealing")]:
        export_mesh(MODELS/("xianyang_"+label+"_sleeve.glb"),sleeve(side,0),MATS,poses={"Reach":sleeve(side,1),"Elbow bend":sleeve(side,.5)})
    export_mesh(MODELS/"xianyang_reading_hand.glb",addressing_hand(0),MATS,poses={"Steady":addressing_hand(1)})
    export_mesh(MODELS/"xianyang_sealing_hand.glb",sealing_hand(),MATS)
    export_mesh(MODELS/"xianyang_audience_coat.glb",coat(),MATS)
